"""A layout belongs to its file. A file's own one comes first, and other.pair is the one of another file, also as a type:

    memory { bends = 20 physics.spring }        def force(physics.spring it) -> physics.spring { ... }        physics.spring(1, 2)

Words in, words out, before all other steps. Behind this, layouts are one list for all files, as they always were. So where two files have a layout
with one name, or main calls something else like that, the one of physics becomes physics_its_own_spring, everywhere it is meant. In what the compiler
says that is physics.spring again, see errors.py. A bare name that only one file has still means that one, so most programs pass here as they are.

What is given to C keeps its name, because that C is written by hand. So does a file layout, and the one of main. selfhost/homes.plexi does the same."""
from .errors import ITS_OWN, CompileError
from .lexer import Token, in_place_of

WORDS = ("name", "keyword")
BEFORE_NAME = ("def", "story")


def is_symbol(token, *texts):
    return token.kind == "symbol" and token.text in texts


def is_word(token, *texts):
    return token.kind in WORDS and token.text in texts


class File:
    """What we have to know of one: its layouts, which of those are file layouts, its functions, all other names, and the words in its outside blocks"""
    def __init__(self, tokens):
        self.layouts, self.of_files, self.functions, self.others, self.to_c, self.given = [], set(), set(), set(), set(), {}
        deep = parens = 0
        top = ""
        for k, token in enumerate(tokens[:-1]):
            begins = k == 0 or tokens[k - 1].kind == "newline" or is_symbol(tokens[k - 1], "{", "}")
            name = str(tokens[k + 1].text) if tokens[k + 1].kind in WORDS else ""
            if deep == 0 and parens == 0 and begins:
                top = str(token.text)
            if token.kind in WORDS and begins and name:
                if deep == 0 and token.text == "layout":
                    self.layouts.append(name)
                elif deep == 0 and token.text == "file" and name == "layout":
                    self.layouts.append(str(tokens[k + 2].text))
                    self.of_files.add(str(tokens[k + 2].text))
                elif token.text in BEFORE_NAME and deep == (top == "outside"):
                    self.functions.add(name)
                    self.look_given(tokens, k + 2, name)
                elif deep == 0 and token.text in ("constant", "table"):
                    self.others.add(name)
            elif top == "memory" and deep == 1 and begins and token.kind in WORDS and is_symbol(tokens[k + 1], "="):
                self.others.add(str(token.text))
            if top == "outside" and deep and token.kind in WORDS:
                self.to_c.add(str(token.text))
            deep += is_symbol(token, "{") - is_symbol(token, "}")
            parens += is_symbol(token, "(") - is_symbol(token, ")")

    def look_given(self, tokens, opens, name):
        """def drawn(layout thing, ...): at which places it is given the name of a layout"""
        place, k = 0, opens
        while k + 1 < len(tokens) and not is_symbol(tokens[k], ")"):
            place += is_symbol(tokens[k], ",")
            if is_symbol(tokens[k], "(", ",") and is_word(tokens[k + 1], "layout"):
                self.given.setdefault(name, set()).add(place)
            k += 1


class Homes:
    def __init__(self, files):
        self.files = {str(file): File(tokens) for file, tokens in files.items()}
        self.owners = {}
        for file, one in self.files.items():
            for name in dict.fromkeys(one.layouts):
                self.owners.setdefault(name, []).append(file)
        self.given = {}
        for one in self.files.values():
            for name, places in one.given.items():
                self.given.setdefault(name, set()).update(places)
        self.asked = {(file, str(tokens[k].text), str(tokens[k + 2].text)) for file, tokens in files.items() for k in range(len(tokens) - 2)
                      if self.is_dotted(tokens, k)}
        main = self.files.get("main")
        self.taken = main.functions | main.others if main else set()
        self.new = {}                   # (file, layout) -> the name it gets
        for name, owners in self.owners.items():
            fixed = [f for f in owners if name in self.files[f].of_files or name in self.files[f].to_c]
            for file in owners:
                meets = len(owners) > 1 or file != "main" and name in self.taken or \
                    any(other != file and name in one.functions and (other, file, name) in self.asked for other, one in self.files.items())
                if meets and file != "main" and file not in fixed or meets and file == "main" and fixed and file not in fixed:
                    self.new[file, name] = f"{file}{ITS_OWN}{name}"

    def is_dotted(self, tokens, k):
        """physics.spring, where physics is a file with that layout"""
        return k + 2 < len(tokens) and tokens[k].kind in WORDS and is_symbol(tokens[k + 1], ".") and tokens[k + 2].kind in WORDS and \
            str(tokens[k].text) in self.owners.get(str(tokens[k + 2].text), ()) and not (k and is_symbol(tokens[k - 1], "."))

    def name_of(self, file, name, line):
        """The layout that this file means with a bare name"""
        owners = self.owners[name]
        if file not in owners and len(owners) > 1:
            raise CompileError(line, f"{' and '.join(owners)} each have a layout '{name}', so write which one: {' or '.join(f'{one}.{name}' for one in owners)}")
        home = file if file in owners else owners[0]
        return self.new.get((home, name), name)


def take_homes(files, same=None):
    if len(files) == 1:
        return files
    homes = Homes(files)
    if not homes.new and not homes.asked:
        return files
    out = {}
    for file, tokens in files.items():
        try:
            out[file] = rewritten(tokens, str(file), homes, same)
        except CompileError as error:
            error.file = file
            raise
    return out


def rewritten(tokens, file, homes, same):
    out, k = [], 0
    deep = parens = 0
    top = first = ""                    # the first word of the block that we are in, and of this line
    calls = []                          # of each ( that is open: [what is called, how many , there were]
    in_inputs = has_kind = False        # between the ( ) of a def, and behind the type of a memory
    while k < len(tokens):
        token = tokens[k]
        before = tokens[k - 1] if k else Token("newline", "", token.line)
        begins = before.kind == "newline" or is_symbol(before, "{", "}")
        if begins and parens == 0:
            first, has_kind = str(token.text), False
            top = top if deep else first
        dotted = homes.is_dotted(tokens, k)
        ends = k + 3 if dotted else k + 1
        name = tokens[ends - 1]
        if (dotted or token.kind in WORDS and str(token.text) in homes.owners and not is_symbol(before, ".")) and ends < len(tokens):
            after, by = tokens[ends], tokens[k - 2] if k > 1 else before
            what = str(name.text)
            at_type = after.kind in WORDS
            is_it = (
                deep == 0 and parens == 0 and is_word(before, "layout") and not dotted or
                top == "layout" and deep == 1 and at_type and (begins or is_symbol(before, ",")) or
                in_inputs and at_type and (is_symbol(before, "(", ",") or is_word(before, "many", "table")) or
                is_symbol(before, "->") or
                top == "memory" and deep == 1 and parens == 0 and not begins and not has_kind and (after.kind in ("newline", "end") or is_symbol(after, "}", ",", "(")) or
                top == "table" and deep == 0 and is_word(before, "of") or
                top == "when" and deep == 0 and is_word(before, "told", "announces") or
                top == "contract" and deep == 1 and first in ("told", "announces") and not begins or
                is_word(before, "of") and is_word(by, "field") or
                is_symbol(after, "(") and not is_word(before, *BEFORE_NAME) and
                (dotted or what not in homes.files[file].functions or is_word(before, "announce") or is_word(by, "tell")) or
                bool(calls) and calls[-1][1] in homes.given.get(calls[-1][0], ()) and is_symbol(before, "(", ",") and is_symbol(after, ")", ","))
            if is_it:
                new = homes.new.get((str(token.text), what), what) if dotted else homes.name_of(file, what, name.line)
                if new == what:
                    out.append(name)
                else:
                    out.append(Token("name", in_place_of(name.text, new), name.line))
                    if same is not None:            # for an editor: what somebody wrote, and what came in its place
                        same.append((name.text, out[-1].text))
                has_kind = True
                k = ends
                continue
        if is_symbol(token, "("):
            in_inputs = in_inputs or parens == 0 and k > 1 and is_word(tokens[k - 2], *BEFORE_NAME) and deep == (top == "outside")
            calls.append([str(before.text), 0])
            parens += 1
        elif is_symbol(token, ")"):
            parens -= 1
            in_inputs = in_inputs and parens > 0
            calls = calls[:-1]
        elif is_symbol(token, ","):
            has_kind = has_kind or parens == 0
            if calls:
                calls[-1][1] += 1
        deep += is_symbol(token, "{") - is_symbol(token, "}")
        out.append(token)
        k += 1
    return out
