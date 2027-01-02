"""A constant may be a text:   constant dog = "dog"     constant pet = dog

Words in, words out, before anything else: where a text in quotes can stand, `dog` and `names.dog` become "dog", so the rest of the compiler only
ever sees the text. Also alone in a text made of values: add "a ${dog}!" to out is add "a ", "dog", "!" to out. The line of the constant itself
stays, so the checker knows that the name is taken. A name of this file comes first, or else the only one there is, and then not when something in
this file is called that too. Such a name stays as it is, and the checker says what to write. selfhost/text_constants.plexi takes the same steps.
"""
from .errors import CompileError
from .lexer import Place, Token, Word
from .said import statement_at

WORDS = ("name", "keyword")
BEFORE = {"and", "or", "not", "return", "when", "until", "where", "stop", "add", "from", "to", "expects", "promises"}       # words with a text behind them
SIGNS_BEFORE = {"(", ",", "=", "==", "!="}
SIGNS_BEHIND = {"{", "}", ")", ",", "==", "!="}
WORDS_BEHIND = {"after", "meanwhile"}               # load xs from dog after 3. Any other name behind it: dog is a layout there
NAMES_NEXT = {"as", "at", "count", "def", "layout"}
SHARED = {"memory", "constant", "table"}            # what begins with this is for the whole file, and a name in a function only for that function


def is_sign(token, signs):
    return token.kind == "symbol" and token.text in signs


def is_constant(tokens, k):
    return (tokens[k].kind == "keyword" and tokens[k].text == "constant" and (k == 0 or tokens[k - 1].kind == "newline") and k + 3 < len(tokens)
            and tokens[k + 1].kind in WORDS and is_sign(tokens[k + 2], "="))


def is_last(token):
    return token.kind in ("newline", "end")


class TextConstants:
    def __init__(self, words, found):
        self.words, self.found = words, found
        self.texts, self.owners, self.items = {}, {}, {}        # {(file, name): text}, {name: the files with a constant of that name}, {file: [(from, to)]}
        self.fields = set()                                     # names of layouts and their fields, in all files
        for file, tokens in words.items():
            self.look(file, tokens)

    def look(self, file, tokens):
        deep, begins = 0, [0]
        for k, t in enumerate(tokens):
            if deep == 0 and k > 0 and tokens[k - 1].kind == "newline" and t.kind != "newline":
                begins.append(k)
            deep += is_sign(t, "{") - is_sign(t, "}")
            if not is_constant(tokens, k):
                continue
            name, value = str(tokens[k + 1].text), tokens[k + 3]
            self.owners.setdefault(name, set()).add(file)
            if not is_last(tokens[k + 4]) or (file, name) in self.texts:
                continue
            if value.kind == "text":
                if "${" in value.text:
                    raise self.wrong(file, value.line, "a constant text is the same everywhere, so it cannot have a ${ } in it")
                self.texts[file, name] = value.text
            elif value.kind in WORDS and (file, str(value.text)) in self.texts:
                self.texts[file, name] = self.texts[file, str(value.text)]
        self.items[file] = list(zip(begins, [*begins[1:], len(tokens)]))
        for a, b in self.items[file]:
            if tokens[a].text == "layout":
                self.fields |= {str(tokens[k].text) for k in range(a, b) if self.is_made(tokens, k)}

    @staticmethod
    def wrong(file, line, message):
        error = CompileError(line, message)
        error.file = file
        return error

    @staticmethod
    def is_made(tokens, k):
        """Does something get its name here: dog = 3, float dog, as dog, count dog below 9"""
        if tokens[k].kind not in WORDS:
            return False
        return is_sign(tokens[k + 1], "=") or k > 0 and (tokens[k - 1].kind == "name" or tokens[k - 1].kind == "keyword" and tokens[k - 1].text in NAMES_NEXT)

    def is_taken(self, file, name, item):
        """Is something else called this, in this function or in the whole file?"""
        tokens = self.words[file]
        for a, b in self.items[file]:
            if tokens[a].text == "def" and str(tokens[a + 1].text) == name:
                return True
            if ((a, b) == item or tokens[a].text in SHARED) and any(str(tokens[k].text) == name and self.is_made(tokens, k) for k in range(a, b)):
                return True
        return name in self.fields

    def owner_of(self, file, parts, item):
        """The file whose constant text is meant, or None"""
        if len(parts) == 2:
            return parts[0] if tuple(parts) in self.texts and not self.is_taken(file, parts[0], item) else None
        if (file, parts[0]) in self.texts:
            return file
        owners = self.owners.get(parts[0], ())
        owner = next(iter(owners)) if len(owners) == 1 else None
        return owner if (owner, parts[0]) in self.texts and not self.is_taken(file, parts[0], item) else None

    def can_stand(self, tokens, k, behind):
        """Could a text in quotes stand here, from k up to behind?"""
        before = k - 1
        while before >= 0 and tokens[before].kind == "newline":
            before -= 1
        fits = before >= 0 and (is_sign(tokens[before], SIGNS_BEFORE) or tokens[before].kind == "keyword" and tokens[before].text in BEFORE)
        t = tokens[behind]
        if not fits:                # the first in a row of a table
            return before >= 0 and (before < k - 1 or is_sign(tokens[before], "{")) and (is_last(t) or is_sign(t, {",", "}"}))
        return is_last(t) or is_sign(t, SIGNS_BEHIND) or t.kind == "keyword" or t.kind == "name" and t.text in WORDS_BEHIND

    def note(self, parts, owner):
        if self.found is not None:
            self.found.append((owner, parts))

    def in_text(self, file, token, item, line):
        """a ${dog}! as its pieces: "a ", "dog", "!". A ${ } with something else in it stays in its piece"""
        out, plain, k, text = [], "", 0, token.text
        while k < len(text):
            end = text.find("}", k) if text.startswith("${", k) else -1
            inside = text[k + 2:end] if end >= 0 else ""
            parts = inside.strip(" ").split(".")
            owner = self.owner_of(file, parts, item) if len(parts) <= 2 and all(parts) else None
            if owner is None:
                plain, k = plain + text[k:max(end, k) + 1], max(end, k) + 1
                continue
            if plain:
                out.append(Token("text", plain, token.line))
            out.append(Token("text", self.texts[owner, parts[-1]], token.line))
            if getattr(token.line, "file", None):
                at, known = token.line.column + 1 + k + 2 + len(inside) - len(inside.lstrip(" ")), []
                for part in parts:
                    known.append(Word(part, token.line.file, Place(int(token.line), at, len(part), token.line.file)))
                    at += len(part) + 1
                self.note(known, owner)
            plain, k = "", end + 1
        if plain or not out:
            out.append(Token("text", plain, token.line))
        return [one for n, piece in enumerate(out) for one in ([Token("symbol", ",", line)] if n else []) + [piece]]

    def file(self, file):
        tokens, out = self.words[file], []
        for a, b in self.items[file]:
            if is_constant(tokens, a):
                value = tokens[a + 3]
                is_other = value.kind in WORDS and (file, str(tokens[a + 1].text)) in self.texts
                out += tokens[a:a + 3] + ([Token("text", self.texts[file, str(tokens[a + 1].text)], value.line)] if is_other else [value]) + tokens[a + 4:b]
                if is_other:
                    self.note([value.text], file)
                continue
            k, alone = a, set()
            while k < b:
                t = tokens[k]
                if t.kind == "keyword" and t.text == "add":
                    added = statement_at(tokens, k)
                    alone |= {id(piece[0]) for piece in added[0] if len(piece) == 1} if added else set()
                if t.kind == "text" and id(t) in alone and "${" in t.text:
                    out += self.in_text(file, t, (a, b), t.line)
                elif t.kind in WORDS and not (k > 0 and is_sign(tokens[k - 1], ".")):
                    parts = [t.text]
                    if k + 2 < b and is_sign(tokens[k + 1], ".") and tokens[k + 2].kind in WORDS:
                        parts.append(tokens[k + 2].text)
                    behind = k + 2 * len(parts) - 1
                    owner = self.owner_of(file, [str(p) for p in parts], (a, b)) if behind < len(tokens) and self.can_stand(tokens, k, behind) else None
                    if owner is not None:
                        out.append(Token("text", self.texts[owner, str(parts[-1])], t.line))
                        self.note(parts, owner)
                        k = behind
                        continue
                    out.append(t)
                else:
                    out.append(t)
                k += 1
        return out


def with_text_constants(words, found=None):
    """words: {file: tokens}. In found come (the file of the constant, the words that were there), for an editor"""
    if not any(is_constant(tokens, k) and tokens[k + 3].kind == "text" for tokens in words.values() for k in range(len(tokens))):
        return words
    all_of_them = TextConstants(words, found)
    return {file: all_of_them.file(file) for file in words}
