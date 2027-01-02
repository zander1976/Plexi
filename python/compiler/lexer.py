"""Step 1: text in, list of tokens out. examples/lexer.plexi does the same job in plexi itself."""
import re
from dataclasses import dataclass

from . import habits
from .errors import CompileError

KEYWORDS = {"layout", "memory", "def", "return", "remove", "where", "sum", "packed", "by",
            "and", "or", "not", "many", "constant", "room", "for", "load", "save", "from", "otherwise",
            "stop", "in", "order", "as", "at", "choose", "when", "add", "to", "count", "part",
            "repeat", "until", "clear", "inbox",
            "tell", "told", "announce", "announces", "together", "touching", "expects", "promises", "find", "nearest", "named",
            "use", "outside", "has", "with", "without"}
# These mean something wherever they are. All other words above can also be a name, where only a name makes sense.
ALWAYS = {"and", "or", "not", "where", "when", "otherwise", "return", "layout", "memory", "def", "constant", "choose"}
LIKE_CALLS = {"count", "part", "sum", "add", "expects", "promises"}       # with a ( behind them these are never a function of yours
SYMBOLS = ["->", "<=", ">=", "==", "!=", "{", "}", "(", ")", ",", ".", "=", "+", "-", "*", "/", "<", ">", "'"]
NO_END = "this [ has no ]"


class Place(int):
    """The number of a line, that also knows where on that line, and how long what is there is. Everywhere else it is only a number."""
    def __new__(cls, line, column=0, length=1, file=None):
        place = int.__new__(cls, line)
        place.column, place.length, place.file = column, length, file
        return place

    def __deepcopy__(self, _):
        return self


class Word(str):
    """A name that knows where it was written, only for who asks (an editor). Everywhere else it is only text."""
    file = None         # no file: nobody wrote it like this
    place = None
    words = ()          # ball.middle is made of two others

    def __new__(cls, text, file=None, place=None, words=()):
        word = str.__new__(cls, text)
        word.file, word.place, word.words = file, place, words
        return word

    def __deepcopy__(self, _):
        return self


def dotted(parts):
    """ball.middle as one name, that still knows its words"""
    if len(parts) == 1:
        return parts[0]
    text = ".".join(map(str, parts))
    return Word(text, words=tuple(parts)) if any(isinstance(p, Word) for p in parts) else text


def words_of(name):
    return list(getattr(name, "words", ())) or (name.split(".") if "." in name else [name])


def place_of(name, line):
    """Exactly where this name is, if it knows that"""
    return getattr(words_of(name)[-1], "place", None) or line


def in_place_of(old, new):
    """Another name, where the old one was"""
    return Word(new, old.file, old.place) if isinstance(old, Word) else new


@dataclass
class Token:
    kind: str       # name, keyword, int, float, text, symbol, newline, end
    text: str
    line: int


def lex(source, file=None):
    """With the name of a file, names know where they were written."""
    lines = source.split("\n")
    if lines[-1] == "":
        lines.pop()             # the last line break ends a line, it does not start one
    tokens = []
    depth = 0                   # inside ( ) a line break means nothing
    square = None               # the [ of a matrix, A = [0, 1; 2, 3], and how deep it is. Anywhere else a [ is another language
    for line, text in enumerate(lines, start=1):
        at = 0
        while at < len(text) and not text.startswith("//", at):
            if text[at] in " \t\r":
                at += 1
                continue
            token = None
            if text[at] == "[" and square is None and tokens and tokens[-1].kind == "symbol" and tokens[-1].text == "=" and text[at + 1:at + 2] != "]":
                token, square = Token("symbol", "[", Place(line, at, file=file)), (line, depth)
                depth += 1
            elif square and text[at] in "];" and depth == square[1] + 1:
                token = Token("symbol", text[at], Place(line, at, file=file))
                if text[at] == "]":
                    depth, square = square[1], None
            elif square and text[at] in "{}":
                raise CompileError(square[0], NO_END)
            token = token or read_token(text, at, Place(line, at, file=file), tokens)
            token.line.length = len(token.text) + (2 if token.kind == "text" else 0)        # 2 for the quotes
            if file and token.kind in ("name", "keyword"):
                token.text = Word(token.text, file, token.line)
            if token.kind == "symbol":
                depth += {"(": 1, ")": -1}.get(token.text, 0)
            tokens.append(token)
            at += token.line.length
        if depth <= 0:
            tokens.append(Token("newline", "end of line", Place(line, len(text), file=file)))
    if square:
        raise CompileError(square[0], NO_END)
    tokens.append(Token("end", "end of file", Place(len(lines) + 1, file=file)))
    return tokens


def read_token(text, at, line, before):
    if text[at] == '"':
        return Token("text", read_text(text, at + 1, line), line)
    word = re.match(r"[A-Za-z][A-Za-z0-9_]*", text[at:])
    if word:
        name = word.group()
        if name.endswith("_"):
            raise CompileError(line, f"'{name}': names cannot end with an underscore")
        return Token("keyword" if name in KEYWORDS else "name", name, line)
    # In living.0.health the 0 is an index, so never read "0.5" as a fraction after a dot. 1e-5 and 2.5e3 are floats, as in Python
    after_dot = bool(before) and before[-1].kind == "symbol" and before[-1].text == "."
    number = re.match(r"[0-9]+" if after_dot else r"[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?", text[at:])
    if number:
        return Token("int" if number.group().isdigit() else "float", number.group(), line)
    for symbol in SYMBOLS:
        if text.startswith(symbol, at):
            if len(symbol) == 1 and habits.symbols(text, at):
                raise CompileError(line, habits.symbols(text, at))
            return Token("symbol", symbol, line)
    raise CompileError(line, habits.character(text, at) or f"unexpected character '{text[at]}'")


def read_text(text, start, line):
    for at in range(start, len(text)):
        if text[at] == '"':
            return text[start:at]
        if not (" " <= text[at] <= "~" or text[at] >= "\x80"):      # any letter of UTF-8, but no tab or newline
            raise CompileError(line, "text can only hold plain characters for now")
    raise CompileError(line, "this text has no closing quote")
