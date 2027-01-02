"""plexi in an editor: mistakes while you type, what everything is, and where it comes from.

  ./plexi server          an editor starts this, and talks to it over stdin and stdout. See editors/README.md

This is a language server: the way that Zed, VS Code, Neovim, Helix and others ask a language what they need to know. It knows nothing
about plexi itself. names.py asks the compiler, so the editor and the compiler can never think something else.

The protocol counts places in a line in units of UTF-16. In plexi only comments can hold other letters than plain ones, and nothing comes
behind a comment. So for every name that is simply how many letters are before it.
"""
import json
import os
import queue
import re
import sys
import threading
import traceback
from pathlib import Path
from urllib.parse import unquote, urlparse

import names
import words
from compiler import PACKAGES, CompileError
from compiler.errors import ITS_OWN
from compiler.lexer import ALWAYS, KEYWORDS, lex
from compiler.report import size_of

PAUSE = 0.15            # so long nobody typed anything. Then look for mistakes
KINDS = ["namespace", "type", "property", "variable", "parameter", "function", "enumMember", "keyword"]
WAYS = ["declaration", "readonly", "static"]
COLORS = {"file": "namespace", "layout": "type", "field": "property", "memory": "variable", "variable": "variable", "item": "variable", "number": "variable",
          "given": "parameter", "function": "function", "story": "function", "outside": "function", "constant": "enumMember"}
SYMBOLS = {"layout": 23, "field": 8, "memory": 13, "function": 12, "story": 12, "outside": 12, "constant": 14}
ICONS = {"file": 9, "layout": 22, "field": 5, "memory": 6, "variable": 6, "item": 6, "number": 6, "given": 6, "function": 3, "story": 3, "outside": 3, "constant": 21}


def path_of(uri):
    return Path(unquote(urlparse(uri).path))


def spot(line, column, length=0):
    """Lines begin at 0 there, and at 1 here"""
    return {"start": {"line": line - 1, "character": column}, "end": {"line": line - 1, "character": column + length}}


def place(note):
    return {"uri": note.word.file.as_uri(), "range": spot(int(note.word.place), note.word.place.column, len(note.word))}


def bare(text):
    """A line without its comment, and with spaces for what is in quotes. So counting { and ( is safe"""
    return re.sub(r'"[^"]*"?|//.*', lambda m: " " * len(m.group()) if m.group()[0] == '"' else "", text)


def comment_at(lines, line):
    """What is written about this: behind it, or right above it"""
    behind = re.search(r'^(?:[^"/]|"[^"]*"|/(?!/))*//\s?(.*)$', lines[line - 1])
    above, at = [], line - 1
    while at > 0 and lines[at - 1].strip().startswith("//"):
        above.insert(0, lines[at - 1].strip()[2:].strip())
        at -= 1
    return " ".join([*above, *([behind.group(1).strip()] if behind else [])])


def end_of(lines, line):
    """The line where what begins here is over"""
    depth = 0
    for at in range(line, len(lines) + 1):
        text = bare(lines[at - 1])
        depth += text.count("{") - text.count("}")
        if depth <= 0:
            return at
    return len(lines)


def tidy(text):
    """The same words, and each line begins where it should. What goes on in the next line, or stands under what is behind a {, is left alone: how
    that looks best, people know better."""
    out, blocks, round_, goes_on, base = [], [], 0, False, 0         # blocks: (where the line with the { began, where what is in it begins or None)
    for line in text.split("\n"):
        code, first = bare(line), bare(line).strip()
        begins = base if goes_on or round_ > 0 else len(line) - len(line.lstrip())
        if goes_on or round_ > 0 or not line.strip() or blocks and blocks[-1][1] is None:
            out.append(line.rstrip())
        else:
            closing = len(first) - len(first.lstrip("} ")) and first[:len(first) - len(first.lstrip("} "))].count("}")
            wanted = blocks[max(len(blocks) - closing, 0)][0] if closing and blocks else blocks[-1][1] if blocks else 0
            begins = begins if not first and begins > wanted else wanted            # a comment may stand further to the right
            out.append(" " * begins + line.strip())
        base = begins                       # what goes on in the next lines still begins here
        for at, letter in enumerate(code):
            if letter == "{":
                hangs = code[at + 1:].strip() and code.count("{") > code.count("}") and "{" not in code[at + 1:]
                blocks.append((begins, None if hangs else begins + 4))
            elif letter == "}" and blocks:
                blocks.pop()
        round_ += code.count("(") - code.count(")")
        goes_on = bool(re.search(r"(->|[-+*/<>=,.]|\b(and|or|not))$", first)) if first else goes_on
    return "\n".join(out)


class Server:
    def __init__(self, out):
        self.out = out
        self.now = {}           # path -> text, of what is open
        self.known = {}         # path -> names.Known
        self.told = {}          # path -> the files that showed mistakes for its program
        self.waiting = set()    # changed, and nobody looked for mistakes yet
        self.done = False

    # Talking

    def send(self, **message):
        body = json.dumps({"jsonrpc": "2.0", **message}).replace(ITS_OWN, ".").encode()        # physics.spring, see compiler/homes.py
        self.out.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        self.out.flush()

    def serve(self, source):
        inbox = queue.Queue()

        def listen():
            while True:
                size = None
                while (line := source.readline()) not in (b"\r\n", b"\n", b""):
                    if line.lower().startswith(b"content-length:"):
                        size = int(line.split(b":")[1])
                if line == b"" or size is None:
                    return inbox.put(None)
                inbox.put(json.loads(source.read(size)))
        threading.Thread(target=listen, daemon=True).start()
        while not self.done:
            try:
                message = inbox.get(timeout=PAUSE if self.waiting else None)
            except queue.Empty:
                self.look_at_all()
                continue
            if message is None:
                return
            self.handle(message)

    def handle(self, message):
        what, about, number = message.get("method"), message.get("params") or {}, message.get("id")
        answer = getattr(self, "on_" + what.replace("/", "_").replace("$", "").lower(), None) if what else None
        if answer is None:
            if number is not None and what:
                self.send(id=number, error={"code": -32601, "message": f"plexi does not know {what}"})
            return
        try:
            result = answer(about)
            if number is not None:
                self.send(id=number, result=result)
        except Refused as no:
            self.send(id=number, error={"code": -32803, "message": str(no)})
        except Exception as error:              # one bad answer is no reason to stop
            traceback.print_exc(file=sys.stderr)
            if number is not None:
                self.send(id=number, error={"code": -32603, "message": f"{type(error).__name__}: {error}"})

    def on_initialize(self, about):
        return {"serverInfo": {"name": "plexi"}, "capabilities": {
            "textDocumentSync": {"openClose": True, "change": 1, "save": True},
            "hoverProvider": True, "definitionProvider": True, "referencesProvider": True, "documentHighlightProvider": True,
            "typeDefinitionProvider": True, "documentSymbolProvider": True, "workspaceSymbolProvider": True, "documentFormattingProvider": True,
            "inlayHintProvider": True, "renameProvider": {"prepareProvider": True}, "completionProvider": {"triggerCharacters": ["."]},
            "signatureHelpProvider": {"triggerCharacters": ["(", ","]},
            "semanticTokensProvider": {"legend": {"tokenTypes": KINDS, "tokenModifiers": WAYS}, "full": True}}}

    def on_shutdown(self, about):
        return None

    def on_exit(self, about):
        self.done = True

    # What is written

    def on_textdocument_didopen(self, about):
        path = path_of(about["textDocument"]["uri"])
        self.now[path] = about["textDocument"]["text"]
        self.changed(path)

    def on_textdocument_didchange(self, about):
        path = path_of(about["textDocument"]["uri"])
        self.now[path] = about["contentChanges"][-1]["text"]
        self.changed(path)

    def on_textdocument_didsave(self, about):
        self.changed(path_of(about["textDocument"]["uri"]))

    def on_textdocument_didclose(self, about):
        path = path_of(about["textDocument"]["uri"])
        self.now.pop(path, None)
        self.waiting.discard(path)
        self.known.clear()
        if not self.now:
            self.show(path, [])

    def changed(self, path):
        self.known.clear()                      # another file of the same program is different too now
        self.waiting |= set(self.now) | {path}

    def look(self, path):
        """What we know about the program of this file. Looked up once for all files of it"""
        if path not in self.known:
            known = names.look(path, self.now)
            for paths in known.places.values():
                for one in paths:
                    if self.belongs(one, path):
                        self.known[one] = known
            self.known[path] = known
        return self.known[path]

    @staticmethod
    def belongs(one, path):
        return one.parent == path.parent and (path.parent / "main.plexi").exists()

    def look_at_all(self):
        waiting, self.waiting, shown = self.waiting, set(), set()
        for path in sorted(waiting):
            if path not in self.now:
                continue
            try:
                known = self.look(path)
            except Exception:
                traceback.print_exc(file=sys.stderr)
                continue
            if id(known) not in shown:
                shown.add(id(known))
                self.show(path, known.mistakes)

    def show(self, path, mistakes):
        by_file = {}
        for one in mistakes:
            by_file.setdefault(one.path, []).append({"range": spot(one.line, one.column, one.length), "severity": 2 if one.is_doubt else 1, "source": "plexi", "message": one.message})
        home = path.parent if (path.parent / "main.plexi").exists() else path
        for file in {*by_file, *self.told.get(home, ()), path}:
            if file.exists() or file in self.now:
                self.send(method="textDocument/publishDiagnostics", params={"uri": file.as_uri(), "diagnostics": by_file.get(file, [])})
        self.told[home] = set(by_file)

    def here(self, about):
        """(path, line from 1, column, what we know, the name that is here or None)"""
        path, at = path_of(about["textDocument"]["uri"]), about["position"]
        known = self.look(path)
        return path, at["line"] + 1, at["character"], known, known.at(path, at["line"] + 1, at["character"])

    def text(self, path):
        return self.now[path] if path in self.now else path.read_text()

    # What is this?

    def on_textdocument_hover(self, about):
        path, line, column, known, note = self.here(about)
        if note:
            return {"contents": {"kind": "markdown", "value": self.tell(known, note)}, "range": place(note)["range"]}
        text = self.text(path).split("\n")[line - 1]
        found = next((m for m in re.finditer(r"[A-Za-z][A-Za-z0-9_]*", bare(text)) if m.start() <= column <= m.end()), None)
        if not found:
            return None
        word = found.group()
        if word in words.WORDS:
            how, what = words.WORDS[word]
        elif word in words.BUILT_IN:
            how, what = words.BUILT_IN[word]
        elif word in words.KINDS:
            how, what = word, words.KINDS[word]
        else:
            return None
        return {"contents": {"kind": "markdown", "value": f"```plexi\n{how}\n```\n{what}"}, "range": spot(line, found.start(), len(word))}

    def tell(self, known, note):
        """Everything worth knowing about one name"""
        checker, made = known.checker, known.made.get(names.which(note), [])
        kind = note.kind or (made[0].kind if made else "")
        about = []
        if note.what in names.LOCAL:
            title = f"{kind} {note.word}"
        elif note.what == "field":
            title = f"{kind} {note.word}"
            about.append(f"A field of `{note.of[0]}`.")
        elif note.what == "file":
            title = f"{note.of}.plexi"
            first = known.texts.get(known.places.get(note.of, [None])[0], "").split("\n")[0]
            about.append(first[2:].strip() if first.startswith("//") else "")
        elif note.what == "layout":
            title = self.layout(checker, note.of)
            about.append(words.KINDS.get(note.of, ""))
            if note.of in checker.layouts and note.of not in words.KINDS:
                about.append(f"One is {size_of(note.of, checker.layouts)} bytes.")
        elif note.what == "unit":
            title = str(note.word)
            about.append(f"A unit: {note.kind[6:]}. It is there to check that units fit; the number itself is plain SI.")
        elif not made:
            title = str(note.word)
            about.append(words.KINDS.get(str(note.word), ""))
        else:
            word = made[0].word
            lines = known.texts[word.file].split("\n")
            title = "\n".join(self.head(lines, int(one.word.place)) for one in made[:4])
        if made:
            word = made[0].word
            about.append(comment_at(known.texts[word.file].split("\n"), int(word.place)))
        if note.what == "memory" and checker and note.of in checker.groups:
            about += self.about_memory(known, note.of)
        if made and made[0].word.file != note.word.file:
            about.append(f"From `{made[0].word.file.name}`.")
        return f"```plexi\n{title}\n```\n" + "\n\n".join(part for part in about if part)

    @staticmethod
    def layout(checker, name):
        fields = checker.layouts.get(name) if checker else None
        return f"layout {name} {{\n" + "\n".join(f"    {f.type} {f.name}" for f in fields if not f.name.endswith("_")) + "\n}" if fields else f"layout {name}"

    @staticmethod
    def head(lines, line):
        """def hurt(orc it) -> int, and what it promises"""
        first = lines[line - 1]
        code = first[:len(bare(first))].rstrip()
        out = [re.sub(r"\s*\{$", "", code if code.count("{") <= code.count("}") or code.endswith("{") else code).strip()]
        for text in lines[line:]:
            if not re.match(r"\s*(expects|promises)\b", text):
                break
            out.append("    " + text.strip())
        return "\n".join(out)

    @staticmethod
    def about_memory(known, name):
        checker = known.checker
        group, owner = checker.groups[name], checker.owners[name]
        each = size_of(group.type, checker.layouts)
        count = group.count or 1
        out = [f"{count:,} × {each} bytes = {count * each:,} bytes" + (f", packed by {group.packing}" if group.type in checker.layouts and count > 1 else "") + "."]
        readers = sorted({known.file_of(note.word.file) or "" for note in known.used.get(("memory", name), [])} - {owner, ""})
        out.append(("Nobody can change it." if group.rows else f"Only `{owner}` can change it.") + (f" Read by {', '.join(f'`{r}`' for r in readers)}." if readers else ""))
        return out

    def on_textdocument_definition(self, about):
        path, _, _, known, note = self.here(about)
        if note is None:
            return None
        if note.what == "file":
            where = known.places.get(note.of)
            return [{"uri": where[0].as_uri(), "range": spot(1, 0)}] if where else None
        return [place(one) for one in known.made.get(names.which(note), [])]

    def on_textdocument_typedefinition(self, about):
        path, _, _, known, note = self.here(about)
        kind = note and (note.kind or next((m.kind for m in known.made.get(names.which(note), [])), ""))
        return [place(one) for one in known.made.get(("layout", kind.split()[-1]), [])] if kind else None

    def on_textdocument_references(self, about):
        path, _, _, known, note = self.here(about)
        if note is None:
            return None
        with_first = about.get("context", {}).get("includeDeclaration", True)
        return [place(one) for one in known.used.get(names.which(note), []) if with_first or not one.is_made]

    def on_textdocument_documenthighlight(self, about):
        path, _, _, known, note = self.here(about)
        return [{"range": place(one)["range"]} for one in known.used.get(names.which(note), []) if one.word.file == path] if note else None

    # Another name

    def on_textdocument_preparerename(self, about):
        path, _, _, known, note = self.here(about)
        self.may_rename(known, note)
        return {"range": place(note)["range"], "placeholder": str(note.word)}

    @staticmethod
    def may_rename(known, note):
        if note is None or not known.made.get(names.which(note)):
            raise Refused("this is a word of plexi itself" if note is None or note.what != "file" else "to rename a file, rename the file")
        if any(not one.is_doubt for one in known.mistakes):
            raise Refused("first repair what is wrong, or some places could be missed")
        home = known.places["main"][0].parent
        for one in known.made[names.which(note)]:
            if PACKAGES in one.word.file.parents and one.word.file.parent != home and note.word.file != one.word.file:
                raise Refused(f"'{note.word}' is from the package {one.word.file.stem}, and other games use that too")

    def on_textdocument_rename(self, about):
        path, _, _, known, note = self.here(about)
        self.may_rename(known, note)
        new, notes = about["newName"], known.used[names.which(note)]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", new) or new.endswith("_") or new in ALWAYS | set(words.KINDS):
            raise Refused(f"'{new}' cannot be a name")
        changed = dict(self.now)
        for file in {one.word.file for one in notes}:
            lines = known.texts[file].split("\n")
            for one in sorted((n for n in notes if n.word.file == file), key=lambda n: -n.word.place.column):
                row, begin = int(one.word.place) - 1, one.word.place.column
                lines[row] = lines[row][:begin] + new + lines[row][begin + len(one.word):]
            changed[file] = "\n".join(lines)
        after = names.look(path, changed)               # the compiler says if that is still a good program, and the same one
        wrong = next((one for one in after.mistakes if not one.is_doubt), None)
        if wrong:
            raise Refused(f"then {wrong.path.name}, line {wrong.line}: {wrong.message}")
        if sorted(map(len, after.used.values())) != sorted(map(len, known.used.values())):
            raise Refused(f"'{new}' would mean something else in some places")
        edits = {}
        for one in notes:
            edits.setdefault(one.word.file.as_uri(), []).append({"range": place(one)["range"], "newText": new})
        return {"changes": edits}

    # What is in here

    def on_textdocument_documentsymbol(self, about):
        path = path_of(about["textDocument"]["uri"])
        known, lines, out, layouts = self.look(path), self.text(path).split("\n"), [], {}
        for (line, column), note in sorted(known.names.get(path, {}).items()):
            if not note.is_made or note.what not in SYMBOLS:
                continue
            one = {"name": str(note.word), "detail": note.kind, "kind": SYMBOLS[note.what], "selectionRange": spot(line, column, len(note.word)), "children": []}
            last = end_of(lines, line) if note.what in ("layout", "function", "story") else line
            one["range"] = {"start": {"line": line - 1, "character": 0}, "end": {"line": last - 1, "character": len(lines[min(last, len(lines)) - 1])}}
            if note.what == "layout":
                layouts[note.of] = one
            home = layouts.get(note.of[0]) if note.what == "field" else None
            (home["children"] if home else out).append(one)
        return out

    def on_workspace_symbol(self, about):
        asked, out = about.get("query", "").lower(), []
        for known in {id(k): k for k in self.known.values()}.values():
            for made in known.made.values():
                out += [{"name": str(n.word), "kind": SYMBOLS[n.what], "location": place(n), "containerName": n.word.file.stem} for n in made
                        if n.what in SYMBOLS and asked in n.word.lower()]
        return out[:300]

    def on_textdocument_inlayhint(self, about):
        """Nobody writes what kind of thing a variable is, so say it"""
        path, out = path_of(about["textDocument"]["uri"]), []
        known, first, last = self.look(path), about["range"]["start"]["line"] + 1, about["range"]["end"]["line"] + 1
        for (line, column), note in known.names.get(path, {}).items():
            if note.is_made and note.what in ("variable", "item") and first <= line <= last and note.kind:
                out.append({"position": {"line": line - 1, "character": column + len(note.word)}, "label": f": {note.kind}", "kind": 1})
        return out

    def on_textdocument_semantictokens_full(self, about):
        path = path_of(about["textDocument"]["uri"])
        known, spots = self.look(path), {}
        try:
            for token in lex(self.text(path)):
                if token.kind == "keyword" or token.kind == "name" and token.text in words.WORDS:
                    spots[int(token.line), token.line.column] = len(token.text), "keyword", 0
        except CompileError:
            pass
        for at, note in known.names.get(path, {}).items():
            ways = note.is_made | (note.what == "constant") << 1 | (note.what == "memory") << 2
            spots[at] = len(note.word), COLORS[note.what], ways
        data, row, column = [], 1, 0
        for (line, begin), (length, kind, ways) in sorted(spots.items()):
            data += [line - row, begin - (column if line == row else 0), length, KINDS.index(kind), int(ways)]
            row, column = line, begin
        return {"data": data}

    def on_textdocument_formatting(self, about):
        path = path_of(about["textDocument"]["uri"])
        old = self.text(path)
        new = tidy(old)
        lines = old.split("\n")
        return [] if new == old else [{"range": {"start": {"line": 0, "character": 0}, "end": {"line": len(lines), "character": 0}}, "newText": new}]

    # While somebody writes

    def on_textdocument_completion(self, about):
        path, at = path_of(about["textDocument"]["uri"]), about["position"]
        line, text = at["line"] + 1, self.text(path).split("\n")[at["line"]][:at["character"]]
        if len(bare(text)) < len(text) or re.search(r'"', text) and bare(text).endswith(" ") and not text.endswith(" "):
            return []                           # in a comment, or in quotes
        known = self.look(path)
        dotted = re.search(r"((?:[A-Za-z][A-Za-z0-9_]*|\d+)(?:\.(?:[A-Za-z][A-Za-z0-9_]*|\d+))*)\.\w*$", text)
        if known.mistakes or dotted:
            known = names.look(path, self.now, leave_out=line)
        here = self.visible(known, path, line)
        if dotted:
            return self.behind_dot(known, path, dotted.group(1).split("."), here)
        out, file = {}, known.file_of(path)
        for note in here.values():
            out[str(note.word)] = self.offer(note.word, note.what, note.kind, "0")
        for note in here.values():              # after where, and in each, a field needs nothing before it
            if note.what == "item" and known.checker and note.kind in known.checker.layouts:
                for field in known.checker.layouts[note.kind]:
                    out.setdefault(str(field.name), self.offer(field.name, "field", f"{field.type}, of {note.word}", "1"))
        for made in known.made.values():
            note = made[0]
            mine = known.file_of(note.word.file) == file
            if note.what == "layout" or note.what in ("memory", "function", "story", "outside", "constant") and (mine or note.what == "constant"):
                out.setdefault(str(note.word), self.offer(note.word, note.what, self.short(known, note), "1" if mine else "3"))
        for name in known.places:
            if name not in ("main", file):
                out.setdefault(name, self.offer(name, "file", f"{name}.plexi", "2"))
        for name, (how, what) in words.BUILT_IN.items():
            out.setdefault(name, {**self.offer(name, "function", how, "4"), "documentation": what})
        for name, what in words.KINDS.items():
            out.setdefault(name, {**self.offer(name, "layout", "", "4"), "documentation": what})
        for name, (how, what) in words.WORDS.items():
            out.setdefault(name, {"label": name, "kind": 14, "detail": how, "documentation": what, "sortText": "5" + name})
        for name, snippet in words.SNIPPETS.items():
            out[name + " { }"] = {"label": name + " { }", "filterText": name, "kind": 15, "insertText": snippet, "insertTextFormat": 2, "sortText": "6" + name}
        return list(out.values())

    @staticmethod
    def offer(name, what, detail, order):
        return {"label": str(name), "kind": ICONS[what], "detail": detail, "sortText": order + str(name)}

    def short(self, known, note):
        if note.what in ("function", "story", "outside"):
            return self.head(known.texts[note.word.file].split("\n"), int(note.word.place)).split("\n")[0]
        return note.kind

    @staticmethod
    def visible(known, path, line):
        """{name: Note} of all variables that are there in this line"""
        lines, begin = known.texts[path].split("\n"), line
        while begin > 1 and not re.match(r"(def|story|when)\b", lines[begin - 1]):
            begin -= 1
        depths, depth = {}, 0
        for at in range(begin, line + 1):
            code = bare(lines[at - 1])
            before = depth
            depth += code.count("{") - code.count("}")
            # } otherwise { ends one and begins another, and { ... } in one line is over at once
            low = before - 1 if re.match(r"\s*\}", code) else min(before, depth) if at < line else before
            depths[at] = low, depth
        out = {}
        for (row, _), note in sorted(known.names.get(path, {}).items()):
            if note.is_made and note.what in names.LOCAL and begin <= row <= line:
                needs = depths[row][1] if row < line else 0
                if all(depths[at][0] >= needs for at in range(row + 1, line + 1)):
                    out[str(note.word)] = note
        return out

    def behind_dot(self, known, path, chain, here):
        checker, first = known.checker, chain[0]
        if checker is None:
            return []
        file, rest, group = known.file_of(path), chain[1:], None
        if first in here:
            kind = here[first].kind
        elif checker.full_name(file, first) in checker.groups:
            group = checker.groups[checker.full_name(file, first)]
        elif first in checker.programs:
            if not rest:
                return [self.offer(n.word, n.what, self.short(known, n), "0") for made in known.made.values() for n in made[:1]
                        if n.what in ("memory", "function", "story", "outside", "constant") and known.file_of(n.word.file) == first]
            group, rest = checker.groups.get(checker.full_name(first, rest[0])), rest[1:]
            if group is None:
                return []
        else:
            field = next((f.type for note in here.values() if note.what == "item" for f in checker.layouts.get(note.kind, []) if f.name == first), None)
            if field is None:
                return []
            kind = field
        if group:
            kind = group.type
            if rest and rest[0] not in {f.name for f in checker.layouts.get(kind, [])}:
                rest = rest[1:]                 # the number of an item
        for part in rest:
            kind = next((f.type for f in checker.layouts.get(kind, []) if f.name == part), None)
        out = [self.offer(f.name, "field", f.type, "0") for f in checker.layouts.get(kind, []) if not f.name.endswith("_")]
        for made in known.made.values():        # here.length() is length(here)
            note = made[0]
            source = checker.sources.get(note.of) if note.what == "function" else None
            if source and source.params and source.params[0].type == kind and not source.params[0].is_many and source.returns:
                out.append(self.offer(note.word, "function", self.short(known, note), "1"))
        return out

    def on_textdocument_signaturehelp(self, about):
        path, at = path_of(about["textDocument"]["uri"]), about["position"]
        text, depth, comma, spot_ = bare(self.text(path).split("\n")[at["line"]][:at["character"]]), 0, 0, None
        for i in range(len(text) - 1, -1, -1):
            if text[i] == ")":
                depth += 1
            elif text[i] == "(":
                if depth == 0:
                    spot_ = i
                    break
                depth -= 1
            elif text[i] == "," and depth == 0:
                comma += 1
        name = re.search(r"([A-Za-z][A-Za-z0-9_.]*)$", text[:spot_]) if spot_ is not None else None
        if not name:
            return None
        *before, last = name.group(1).split(".")
        known = names.look(path, self.now, leave_out=at["line"] + 1)
        checker, file, signs = known.checker, known.file_of(path), []
        if checker is None:
            return None
        if last in words.BUILT_IN and not before:
            signs = [(words.BUILT_IN[last][0], re.findall(r"\((.*)\)", words.BUILT_IN[last][0])[0].split(", "))]
        elif last in checker.layouts and not before:
            fields = [f"{f.type} {f.name}" for f in checker.layouts[last] if not f.name.endswith("_")]
            signs = [(f"{last}({', '.join(fields)})", fields)]
        else:
            is_file = bool(before) and before[0] in checker.programs
            for made in known.made.values():
                for note in made:
                    if note.word != last or note.what not in ("function", "story", "outside") or known.file_of(note.word.file) != (before[0] if is_file else file) and not (before and not is_file):
                        continue
                    line = self.head(known.texts[note.word.file].split("\n"), int(note.word.place)).split("\n")[0]
                    inside = re.search(r"\((.*?)\)", line)
                    signs.append((re.sub(r"^(def|story) ", "", line), [p for p in inside.group(1).split(", ") if p] if inside else []))
            comma += bool(before) and not is_file       # here.moved(3): the first one is before the dot
        return {"signatures": [{"label": label, "parameters": [{"label": p} for p in given]} for label, given in signs], "activeParameter": comma} if signs else None


class Refused(Exception):
    """Something the editor asked for that would be wrong. It shows why"""


def main():
    Server(sys.stdout.buffer).serve(sys.stdin.buffer)
    sys.stdout.flush()
    os._exit(0)             # somebody is still listening to stdin, and Python would wait for that


if __name__ == "__main__":
    sys.exit(main())
