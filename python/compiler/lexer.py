"""Step 1: text in, list of tokens out. examples/lexer.plexi does the same job in plexi itself."""
import re
from dataclasses import dataclass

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
SYMBOLS = ["->", "<=", ">=", "==", "!=", "{", "}", "(", ")", ",", ".", "=", "+", "-", "*", "/", "<", ">"]


@dataclass
class Token:
    kind: str       # name, keyword, int, float, text, symbol, newline, end
    text: str
    line: int


def lex(source):
    lines = source.split("\n")
    if lines[-1] == "":
        lines.pop()             # the last line break ends a line, it does not start one
    tokens = []
    depth = 0                   # inside ( ) a line break means nothing
    for line, text in enumerate(lines, start=1):
        at = 0
        while at < len(text) and not text.startswith("//", at):
            if text[at] in " \t\r":
                at += 1
                continue
            token = read_token(text, at, line, tokens)
            if token.kind == "symbol":
                depth += {"(": 1, ")": -1}.get(token.text, 0)
            tokens.append(token)
            at += len(token.text) + (2 if token.kind == "text" else 0)     # 2 for the quotes
        if depth <= 0:
            tokens.append(Token("newline", "end of line", line))
    tokens.append(Token("end", "end of file", len(lines) + 1))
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
    # In living.0.health the 0 is an index, so never read "0.5" as a fraction after a dot.
    after_dot = bool(before) and before[-1].kind == "symbol" and before[-1].text == "."
    number = re.match(r"[0-9]+" if after_dot else r"[0-9]+(\.[0-9]+)?", text[at:])
    if number:
        return Token("float" if "." in number.group() else "int", number.group(), line)
    for symbol in SYMBOLS:
        if text.startswith(symbol, at):
            return Token("symbol", symbol, line)
    raise CompileError(line, f"unexpected character '{text[at]}'")


def read_text(text, start, line):
    for at in range(start, len(text)):
        if text[at] == '"':
            return text[start:at]
        if not " " <= text[at] <= "~":
            raise CompileError(line, "text can only hold plain characters for now")
    raise CompileError(line, "this text has no closing quote")
