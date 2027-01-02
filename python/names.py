"""What does every name in a program mean, also while somebody is still writing it? For editors, see server.py.

The compiler itself says what a name is, so an editor can never think something else than what is built. Halfway a line nothing is right,
so a line that cannot be read is left out (only its { and } stay), and we look again. The first mistakes are what the writer gets to see.
"""
import difflib
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

from compiler import CompileError, find_files, tree
from compiler.checker import Checker, Note, find_all
from compiler.clock import add_clock
from compiler.c_names import give_c_names
from compiler.givens import end_of, given_functions, is_name, is_symbol, opens_call, pieces
from compiler.in_files import spell_out
from compiler.said import said
from compiler.sizes import constants_of, sizes_in
from compiler.units import unit_words
from compiler.lexer import Word, lex, words_of
from compiler.parser import parse
from compiler.picks import pick
from compiler.said import said
from compiler.sizes import constants_of, is_setting, sizes_from_constants
from compiler.together import arrange

HERE = Path(__file__).resolve().parent.parent
LOCAL = ("given", "variable", "item", "number")
TRIES = 12


@dataclass
class Mistake:
    path: Path
    line: int           # from 1
    column: int
    length: int
    message: str
    is_doubt: bool = False      # it can be built, but it is probably not what somebody wanted


@dataclass
class Known:
    places: dict                                    # file -> [paths]: nearly always one
    texts: dict                                     # path -> text
    mistakes: list = field(default_factory=list)
    names: dict = field(default_factory=dict)       # path -> {(line, column): Note}
    made: dict = field(default_factory=dict)        # which thing -> [Note where it is made]
    used: dict = field(default_factory=dict)        # which thing -> [Note], also where it is made
    checker: object = None

    def file_of(self, path):
        return next((name for name, paths in self.places.items() if path in paths), None)

    def at(self, path, line, column):
        """The name that is here. Right behind its last letter counts too."""
        for (row, begin), note in self.names.get(path, {}).items():
            if row == line and begin <= column <= begin + len(note.word):
                return note
        return None


def which(note):
    """The same for all names that are the same thing"""
    if note.what in LOCAL:
        return "local", note.of.file, int(note.of.place), note.of.place.column
    return ("function" if note.what in ("story", "outside") else note.what), note.of


def program_of(path, now=None):
    """The whole program that this file is part of: ({file: [paths]}, {path: text})"""
    from selfhost import BEHIND_EACH_OTHER
    now, folder = now or {}, path.parent
    if path not in now and not path.exists():
        raise CompileError(1, f"there is no {path}")
    for row in BEHIND_EACH_OTHER:
        paths = [HERE / name for name in row]
        if path in paths and path != HERE / "examples/lexer.plexi":         # that one is also a program by itself
            return {"main": paths}, {p: now[p] if p in now else p.read_text() for p in paths}
    if (folder / "main.plexi").exists() or folder / "main.plexi" in now:
        files, places = find_files(folder, now)
    elif path.stem == folder.name:                                          # a package: as if a game uses only that
        user = folder / "a game that uses it"
        files, places = find_files(user, {**now, user: f"use {path.stem}\n"}) if find_package_at(path) else find_files(path, now)
    else:
        files, places = find_files(path, now)
    return {name: [place] for name, place in places.items()}, {places[name]: text for name, text in files.items()}


def find_package_at(path):
    from compiler import PACKAGES
    return path.parent.parent == PACKAGES


def without(text, line):
    """This line is not there, only its { and }"""
    lines = text.split("\n")
    code = re.sub(r'"[^"]*"|//.*', "", lines[line - 1])
    lines[line - 1] = re.sub(r"[^{}]", "", code) if code.count("{") != code.count("}") else ""
    return "\n".join(lines)


def tokens_of(path, text):
    return lex(text, path)


def tokens_or_none(path, text):
    try:
        return tokens_of(path, text)
    except CompileError:                            # half a file
        return []


def is_copy_of(word, first):
    """A name that was written in another place by a step before: a function that takes a whole group gives its own a new name, but it stays where it was"""
    place, other = getattr(first, "place", None), getattr(word, "place", None)
    return place is not None and other == place and other.column == place.column and getattr(word, "file", None) == getattr(first, "file", None)


def parsed(places, texts, same):
    words, programs = {}, {}
    names = sorted(places, key=lambda n: (n != "main", n))
    for name in names:
        words[name] = []
        for path in places[name]:
            words[name] = words[name][:-1] + tokens_of(path, texts[path])
    sized, said_texts = size_names(words), []
    try:
        words = pick(sizes_from_constants(words, same, said_texts), same)            # sizes of constants, and what main sets of another file
    except CompileError as error:
        error.file = error.file or "main"
        raise
    for name in names:
        try:
            programs[name] = parse(words[name])            # with text made of values and sizes, as when it is compiled
        except CompileError as error:
            error.file = name
            raise
    return programs, sized, said_texts


def field_loop_names(places, texts):
    """each field of thing as f at k { ... f.name ... k }: these words are written out before anything else sees them"""
    notes = []
    for paths in places.values():
        for path in paths:
            tokens = tokens_of(path, texts[path])
            for at in range(len(tokens) - 6):
                if not (tokens[at].text == "each" and tokens[at + 1].text == "field" and tokens[at + 2].text == "of" and tokens[at + 4].text == "as"):
                    continue
                kind, word, number = tokens[at + 3].text, tokens[at + 5].text, tokens[at + 7].text if tokens[at + 6].text == "at" else None
                notes += [Note(kind, "layout", str(kind), "", False), Note(word, "item", word, "", True)] + ([Note(number, "number", number, "int", True)] if number else [])
                opens = at + (8 if number else 6)
                deep, k = 0, opens
                while k < len(tokens):
                    deep += (tokens[k].text == "{" and tokens[k].kind == "symbol") - (tokens[k].text == "}" and tokens[k].kind == "symbol")
                    if deep == 0:
                        break
                    one = tokens[k]
                    if one.kind == "name" and str(one.text) == str(word) and tokens[k + 1].text == "." and tokens[k + 2].text in ("name", "kind"):
                        notes += [Note(one.text, "item", word, "", False), Note(tokens[k + 2].text, "item", word, "", False)]
                    elif number and one.kind == "name" and str(one.text) == str(number):
                        notes.append(Note(one.text, "number", number, "int", False))
                    k += 1
    return [note for note in notes if isinstance(note.word, Word)]


def size_names(words):
    """The constants in sizes of memory, room for most float, as (the file of the constant, the word): they become a number before anything else sees them"""
    constants, found = constants_of(words), []
    for file, tokens in words.items():
        deep, inside = 0, False
        for at, token in enumerate(tokens):
            if token.kind == "symbol" and token.text in "{}":
                deep += 1 if token.text == "{" else -1
                inside = inside and deep > 0
            elif deep == 0 and token.kind == "keyword" and token.text == "memory":
                inside = True
            elif inside and deep == 1 and token.kind == "name" and at > 0 and tokens[at - 1].text in ("for", "*", "+", "-", "by", "=") and tokens[at + 1].text != "=":
                owners = [file] if str(token.text) in constants.get(file, {}) else [f for f, own in constants.items() if str(token.text) in own]
                if len(owners) == 1 and constants[owners[0]][str(token.text)][1] == "int":
                    found.append((owners[0], token))
    return found


def where(error, places):
    path = getattr(error.line, "file", None) or places.get(error.file or "main", places["main"])[0]
    return path, max(int(error.line), 1)


def mistake(error, places, texts):
    path, line = where(error, places)
    lines = texts[path].split("\n")
    line = min(line, len(lines))
    text = lines[line - 1]
    column, length = getattr(error.line, "column", None), getattr(error.line, "length", 1)
    named = re.search(r"'([A-Za-z][A-Za-z0-9_.]*)'", error.message)
    spot = re.search(rf"(?<![\w.]){re.escape(named.group(1))}\b", text[column or 0:]) if named else None
    if spot:                                    # the message is about this name, and the statement began before it
        column, length = (column or 0) + spot.start(), len(named.group(1))
    elif column is None or column >= len(text):
        column = len(text) - len(text.lstrip())
        length = max(len(text.split("//")[0].rstrip()) - column, 1)
    return Mistake(path, line, column, length, error.message)


def look(path, now=None, leave_out=None):
    """Everything about the program that this file is part of. leave_out: a line of it that is only half there."""
    path = Path(path)
    try:
        places, texts = program_of(path, now)
    except CompileError as error:               # a package that is not there
        path = path.parent / f"{error.file}.plexi" if error.file and error.file != "main" and (path.parent / f"{error.file}.plexi").exists() else \
            path.parent / "main.plexi" if (path.parent / "main.plexi").exists() else path
        texts = {path: (now or {}).get(path) if path in (now or {}) else path.read_text() if path.exists() else ""}
        known = Known({"main": [path]}, texts)
        known.mistakes.append(mistake(CompileError(error.line, error.message), known.places, texts))
        return known
    known, mended, stage, tried = Known(places, texts), dict(texts), None, set()
    if leave_out:
        mended[path] = without(mended[path], leave_out)
    for _ in range(TRIES):
        notes, errors, same, now_at, checker = [], [], [], "reading", None
        try:
            programs, sized, said_texts = parsed(places, mended, same)
            now_at = "checking"
            notes += in_file_names(programs)
            checker = Checker(spell_out(add_clock(programs)), notes, errors)
            module = checker.run()
            notes += [Note(token.text, "constant", checker.full_name(file, str(token.text)), "int", False) for file, token in sized if isinstance(token.text, Word)]
            for owner, (*file, word) in said_texts:             # constant dog = "dog": a text before the compiler looks
                notes += [Note(one, "file", str(one), "", False) for one in file if isinstance(one, Word)]
                notes += [Note(word, "constant", checker.full_name(owner, str(word)), "text", False)] if isinstance(word, Word) else []
            notes += field_loop_names(places, mended)
            if not errors:
                give_c_names(arrange(module))
        except CompileError as error:
            errors.insert(0, error)
        except Exception:
            if not errors and stage is None:    # with a mistake in it, what comes after can be anything. Without one it is a mistake of ours
                raise
        if checker:
            keep(known, checker, notes, mended, same)
        if errors and stage in (None, now_at) and (stage is None or stage == "reading"):
            known.mistakes += [mistake(error, places, texts) for error in errors]
        stage = stage or now_at
        # Mistakes in functions do not stop the checker. All others do, so look again without that line.
        if not errors or len(known.used) and checker and len(checker.done) and now_at == "checking" and all(e in checker.errors for e in errors):
            break
        spot = where(errors[0], places)
        spot = before(mended, *spot, tried)
        if spot is None:
            break
        tried.add(spot)
        mended[spot[0]] = without(mended[spot[0]], spot[1])
    for path, text in mended.items():               # units: they are gone before the compiler looks
        try:
            units = unit_words(lex(text, path))
        except CompileError:                        # half a file
            units = []
        for token, size in units:
            known.names.setdefault(path, {})[int(token.line), token.line.column] = Note(Word(token.text, path, token.line), "unit", token.text, f"unit: {size}", False)
    for file, paths in places.items():              # constants in the size of memory: a number before the compiler looks
        for path in paths:
            try:
                tokens = tokens_of(path, mended[path])
            except CompileError:
                continue
            own = constants_of({file: tokens})[file]
            found = known.names.setdefault(path, {})
            for t in tokens:
                if t.kind == "name" and t.text in own and (int(t.line), t.line.column) not in found:
                    found[int(t.line), t.line.column] = Note(Word(t.text, path, t.line), "constant", t.text if file == "main" else f"{file}_{t.text}", own[t.text][1], False)
    for path in known.names:                        # physics.spring is one word by then, and the editor still wants the file
        for t, dot, name in zip(tokens := tokens_or_none(path, mended[path]), tokens[1:], tokens[2:]):
            at = int(name.line), name.line.column
            if t.kind == "name" and t.text in places and dot.text == "." and at in known.names[path] and known.names[path][at].what == "layout":
                known.names[path].setdefault((int(t.line), t.line.column), Note(Word(t.text, path, t.line), "file", t.text, "", False))
    for path in places.get("main", []):             # constant pictures.most_dots = 1920 * 1080: gone before the compiler looks too
        try:
            tokens = tokens_of(path, mended[path])
        except CompileError:
            tokens = []
        for i in range(len(tokens)):
            if is_setting(tokens, i) and tokens[i + 1].kind == "name" and tokens[i + 3].kind == "name":
                other, name = tokens[i + 1], tokens[i + 3]
                found = known.names.setdefault(path, {})
                found[int(other.line), other.line.column] = Note(Word(other.text, path, other.line), "file", other.text, "", False)
                found[int(name.line), name.line.column] = Note(Word(name.text, path, name.line), "constant", f"{other.text}_{name.text}", "int", False)
    for one in known.mistakes:
        one.message += meant(known, one)
    known.mistakes = list({(m.path, m.line, m.message): m for m in known.mistakes}.values())
    if not known.mistakes:
        known.mistakes = never_used(known)
    return known


def meant(known, one):
    """Did somebody type it a little wrong?"""
    named = re.match(r"(?:unknown name|unknown type|there is no function called|'\w+' has no field called|\w+ has no field called|there is no layout called) '(\w+)'", one.message)
    if not named:
        return ""
    have = {str(note.word) for rows in known.names.values() for note in rows.values()} - {named.group(1)}
    close = difflib.get_close_matches(named.group(1), sorted(have), 1, 0.75)
    return f". Did you mean '{close[0]}'?" if close else ""


def never_used(known):
    """health = 3, but helth = 3 is good plexi too: a new variable. If nobody ever looks at it, that is probably not what was meant"""
    out = []
    for thing, notes in known.used.items():
        first = notes[0]
        if thing[0] != "local" or first.what != "variable" or len(notes) > 1:
            continue
        if "take last of" in known.texts[first.word.file].split("\n")[int(first.word.place) - 1]:      # that has to give it a name
            continue
        have = {n.of[1] for n in known.names[first.word.file].values() if n.what == "field"} | {str(n.word) for n in known.names[first.word.file].values() if n.what == "memory"}
        close = difflib.get_close_matches(str(first.word), sorted(have), 1, 0.75)
        out.append(Mistake(first.word.file, int(first.word.place), first.word.place.column, len(first.word),
                           f"'{first.word}' is a new variable, and nothing ever looks at it" + (f". Did you mean '{close[0]}'?" if close else ""), True))
    return out


def before(texts, path, line, tried):
    """The line to leave out. If the one above it was not finished, that one is the reason."""
    lines = texts[path].split("\n")
    line = min(line, len(lines))
    above = next((n for n in range(line - 1, 0, -1) if lines[n - 1].split("//")[0].strip()), None)
    if above and re.search(r"(->|[-+*/<>=,.]|\b(and|or|not))$", lines[above - 1].split("//")[0].rstrip()) and (path, above) not in tried:
        return path, above
    return None if (path, line) in tried or not lines[line - 1].strip("{} ") else (path, line)



def in_file_names(programs):
    """read cut from bytes, and add it as cut to out, become something else before the checker comes"""
    notes = []
    for node in find_all(list(programs.values()), (tree.Read, tree.AddAs, tree.RowsIn)):
        if isinstance(node.kind, Word):
            notes.append(Note(node.kind, "layout", str(node.kind), "", False))
    return notes


def size_notes(checker, sizes):
    """batch in seen = batch * dots float is the constant batch, and model in model.size the file"""
    notes, home = [], None
    for file, word in sizes:
        if word in checker.programs and word != file:
            notes.append(Note(word, "file", str(word), "", False))
            home = str(word)
            continue
        full = checker.full_name(home or file, word)
        if full in checker.constants:
            notes.append(Note(word, "constant", full, checker.constants[full].type, False))
        home = None
    return notes


def keep(known, checker, notes, texts, same=()):
    known.checker = checker
    known.names, known.made, known.used = {}, {}, {}
    for name, program in checker.programs.items():
        for node in find_all([program.functions, program.stories, program.listeners, program.meetings], tree.Read):
            pass
        for function in program.functions:
            if isinstance(function.name, Word) and any(p.is_many for p in function.params):
                notes = notes + whole_groups(function, texts[function.name.file])
    notes = notes + [replace(note, word=again) for again, first in same for note in notes if note.word is first or is_copy_of(note.word, first)]
    for note in notes:
        if note.what in LOCAL and not isinstance(note.of, Word):
            continue
        known.names.setdefault(note.word.file, {})[int(note.word.place), note.word.place.column] = note
    for note in given_names(known.places, texts, checker):
        known.names.setdefault(note.word.file, {})[int(note.word.place), note.word.place.column] = note
    for rows in known.names.values():
        for note in rows.values():
            known.used.setdefault(which(note), []).append(note)
            if note.is_made:
                known.made.setdefault(which(note), []).append(note)


def given_names(places, texts, checker):
    """Of a function that is given something (def leap(def energy, ...), def dot(table double p, ...)) the compiler only sees copies, see givens.py: leap_with_bob, and
    bob where energy was. Here each word is what somebody wrote: energy is an input of leap, everywhere in it, leap is leap, and bob in leap(bob, ...) is the function bob"""
    notes, all_tokens, generic = [], [], {}
    for file, paths in places.items():
        for path in paths:
            tokens = tokens_or_none(path, texts[path])
            try:
                found = given_functions({file: tokens})
            except CompileError:                    # half a file
                found = {}
            generic.update(found)
            all_tokens.append((file, tokens, found))
    if not generic:
        return []
    for file, tokens, found in all_tokens:
        inputs = {}                                 # {where a given word is: its note}
        for (_, name), (at, opens, givens) in found.items():
            closes = end_of(tokens, opens, "(", ")")
            parts = pieces(tokens, opens, closes)
            notes.append(Note(tokens[at + 1].text, "function", checker.full_name(file, name), "", True))
            words = {word: (tokens[parts[place][1] - 1].text, kind) for place, kind, word in givens}
            for k in range(opens + 1, end_of(tokens, closes, "{", "}")):
                if is_name(tokens[k]) and str(tokens[k].text) in words and not is_symbol(tokens[k - 1], "."):
                    first, kind = words[str(tokens[k].text)]
                    inputs[k] = Note(tokens[k].text, "given", first, kind, tokens[k].text is first)
        notes += inputs.values()
        for k, token in enumerate(tokens):
            opens = None if k in inputs else opens_call(tokens, k)
            home = str(tokens[k - 2].text) if opens and k > 1 and is_symbol(tokens[k - 1], ".") else file
            if not opens or (home, str(token.text)) not in generic:
                continue
            notes.append(Note(token.text, "function", checker.full_name(home, str(token.text)), "", False))
            if home != file and k - 2 not in inputs:
                notes.append(Note(tokens[k - 2].text, "file", home, "", False))
            parts = pieces(tokens, opens, end_of(tokens, opens, "(", ")"))
            for place, kind, _ in generic[home, str(token.text)][2]:
                a, b = parts[place] if place < len(parts) else (0, 0)
                if b - a > 1 and tokens[a].text == "into":
                    a += 1
                if b - a not in (1, 3) or a in inputs or not is_name(tokens[b - 1]):
                    continue                        # an input that is given on is an input here
                what, owner = str(tokens[b - 1].text), str(tokens[a].text) if b - a == 3 else file
                if b - a == 3:
                    notes.append(Note(tokens[a].text, "file", owner, "", False))
                full = checker.function_named(file, what if owner == file else f"{owner}.{what}") if kind == "def" else checker.full_name(owner, what)
                if kind == "def" and full in checker.sources:
                    notes.append(Note(tokens[b - 1].text, "function", full, "", False))
                elif kind.startswith("table") and full in checker.groups:
                    notes.append(Note(tokens[b - 1].text, "memory", full, checker.groups[full].type, False))
                elif kind == "file" and what in places:
                    notes.append(Note(tokens[b - 1].text, "file", what, "", False))
    return [note for note in notes if isinstance(note.word, Word) and note.word.file]


def whole_groups(function, text):
    """Of a function that takes a whole group only versions are made, see many.py. So what the group is called there we look up ourselves."""
    names, notes, depth, before, opens, one_line = {p.name: p for p in function.params if p.is_many}, [], 0, None, 0, None
    for param in names.values():
        notes.append(Note(param.name, "given", param.name, f"many {param.type}", True))
    for token in lex(text, function.name.file):
        if token.line < function.name.place:
            continue
        if one_line is not None and int(token.line) > one_line:      # -> double = frame(arm, q): the body is the rest of the line
            break
        if token.kind == "symbol" and token.text in "()":
            opens += 1 if token.text == "(" else -1
        if not depth and not opens and one_line is None and token.text == "=" and before not in (None, "def"):
            one_line, depth = int(token.line), 1
            before = token.text
            continue
        if token.kind == "symbol" and token.text in "{}":
            depth += 1 if token.text == "{" else -1
            if depth == 0:
                break
        if depth and token.text in names and isinstance(token.text, Word) and before != ".":
            param = names[token.text]
            notes.append(Note(token.text, "given", param.name, f"many {param.type}", False))
        before = token.text
    return notes
