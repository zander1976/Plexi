"""A constant may be worked out:   constant step = 1.0 / 60     constant small_step = step / 4     constant dots = 1920 * 1080

Words in, words out, before anything else: the line gets the number that comes out, so the rest of the compiler only ever sees a plain number.
It is made of numbers and of constants above it in the same file, with + - * / and ( ). It is worked out exactly, as one whole number over
another one, and only then written with 15 digits that count, as in units.py. So 1.0 / 3 * 3 is 1.0, and both compilers write the same.
selfhost/worked_out.plexi takes the same steps, with the same limit. A line with a unit or a size letter (2.6 m, 100k) stays as it is.
"""
from dataclasses import dataclass
from math import gcd

from .errors import CompileError
from .lexer import Token
from .units import shown

MOST = 900000000000000000           # of both whole numbers. Times 10 it still fits in an int64
WORDS = ("name", "keyword")
MADE_OTHERWISE = ("bit", "vec3", "vec4", "true", "false")
HOW = "a constant is a number, or worked out from numbers and the constants above it in its file, with + - * / and ( )"


@dataclass
class Number:
    top: int
    under: int
    is_float: bool


def too_long(line):
    return CompileError(line, "this takes more digits than can be worked out exactly. Write the number itself")


def checked(top, under, is_float, line):
    if abs(top) > MOST or under > MOST:
        raise too_long(line)
    g = gcd(top, under)
    return Number(top // g, under // g, is_float)


def written(token):
    """A number of the source, exactly"""
    digits, _, power = token.text.replace("E", "e").partition("e")
    whole, _, after = digits.partition(".")
    top, power = int(whole + after), int(power or 0) - len(after)
    if top > MOST or abs(power) > 17:
        raise too_long(token.line)
    return checked(top * 10 ** max(power, 0), 10 ** max(-power, 0), token.kind == "float", token.line)


def applied(op, a, b, line):
    if op in "+-":
        g, sign = gcd(a.under, b.under), 1 if op == "+" else -1
        left, right, under = a.top * (b.under // g), b.top * (a.under // g), a.under // g * b.under
        if abs(left) > MOST or abs(right) > MOST or under > MOST:
            raise too_long(line)
        top = left + sign * right
        g = gcd(top, under)
        return checked(top // g, under // g, a.is_float or b.is_float, line)
    if op == "/":
        if b.top == 0:
            raise CompileError(line, "nothing can be divided by 0")
        b = Number(b.under if b.top > 0 else -b.under, abs(b.top), b.is_float)
    g, h = gcd(a.top, b.under), gcd(b.top, a.under)
    made = checked((a.top // g) * (b.top // h), (a.under // h) * (b.under // g), a.is_float or b.is_float, line)
    if op == "/" and made.under != 1 and not made.is_float:
        raise CompileError(line, "this / is in whole numbers and something is left over. Write one of them with a point, like 1.0 / 60")
    return made


class Line:
    def __init__(self, tokens, known):
        self.tokens, self.known, self.at = tokens, known, 0

    def is_here(self, *symbols):
        return self.at < len(self.tokens) and self.tokens[self.at].kind == "symbol" and self.tokens[self.at].text in symbols

    def all(self):
        made = self.terms()
        if self.at < len(self.tokens):
            raise CompileError(self.tokens[0].line, HOW)
        return made

    def terms(self):
        made = self.parts()
        while self.is_here("+", "-"):
            self.at += 1
            made = applied(self.tokens[self.at - 1].text, made, self.parts(), self.tokens[0].line)
        return made

    def parts(self):
        made = self.one()
        while self.is_here("*", "/"):
            self.at += 1
            made = applied(self.tokens[self.at - 1].text, made, self.one(), self.tokens[0].line)
        return made

    def one(self):
        if self.at >= len(self.tokens):
            raise CompileError(self.tokens[0].line, HOW)
        token = self.tokens[self.at]
        self.at += 1
        if token.kind in ("int", "float"):
            return written(token)
        if token.kind in WORDS:
            if str(token.text) not in self.known:
                raise CompileError(token.line, f"there is no constant '{token.text}' above this line that is a number. {HOW[0].upper()}{HOW[1:]}")
            made = self.known[str(token.text)]
            if made == "unit":
                raise CompileError(token.line, f"'{token.text}' has a unit or a size letter, and a constant cannot be worked out from that yet")
            if made == "long":
                raise too_long(token.line)
            return made
        if token.text == "-" and token.kind == "symbol":
            made = self.one()
            return Number(-made.top, made.under, made.is_float)
        if token.text == "(" and token.kind == "symbol":
            made = self.terms()
            if not self.is_here(")"):
                raise CompileError(self.tokens[0].line, HOW)
            self.at += 1
            return made
        raise CompileError(self.tokens[0].line, HOW)


def is_ours(tokens, known):
    """Is there something to work out behind the = ?"""
    first = tokens[0]
    if first.kind in WORDS and first.text in MADE_OTHERWISE or any(t.kind == "text" for t in tokens):
        return False
    if any(a.kind in (*WORDS, "int", "float") and b.kind in WORDS for a, b in zip(tokens, tokens[1:])):         # 2.6 m, 100k, mass in g
        return False
    if len(tokens) == 1:
        return first.kind in WORDS and str(first.text) in known
    if first.text == "-" and len(tokens) == 2:
        return tokens[1].kind in WORDS
    return any(t.kind == "symbol" and t.text in "+-*/(" for t in tokens[1:]) or first.text == "("


def noted(tokens):
    """What a line that stays as it is says, for the lines below it: a Number, "unit", "long", or None"""
    minus = tokens[0].text == "-"
    rest = tokens[minus:]
    if not rest:
        return None
    if rest[0].text == "bit" and len(rest) == 4 and rest[2].kind == "int" and not minus and len(rest[2].text) <= 2 and int(rest[2].text) <= 31:
        return Number(-(1 << 31) if int(rest[2].text) == 31 else 1 << int(rest[2].text), 1, False)
    if rest[0].kind not in ("int", "float"):
        return None
    if len(rest) > 1:
        return "unit"
    try:
        made = written(rest[0])
    except CompileError:
        return "long"
    return Number(-made.top if minus else made.top, made.under, made.is_float)


def as_tokens(made, line):
    text = shown(abs(made.top), made.under, False) if made.is_float else str(abs(made.top))
    return [Token("symbol", "-", line)] * (made.top < 0) + [Token("float" if made.is_float else "int", text, line)]


def with_constants_worked_out(words, lenient=False):
    """words: {file: tokens}. lenient: a line that is wrong stays as it is, for who only wants to know what there is"""
    return {file: in_file(tokens, file, lenient) for file, tokens in words.items()}


def in_file(tokens, file, lenient):
    out, known, i = [], {}, 0
    while i < len(tokens):
        if not (tokens[i].kind == "keyword" and tokens[i].text == "constant" and (i == 0 or tokens[i - 1].kind == "newline")
                and i + 3 < len(tokens) and tokens[i + 1].kind in WORDS and tokens[i + 2].text == "="):
            out.append(tokens[i])
            i += 1
            continue
        ends = i + 3
        while tokens[ends].kind not in ("newline", "end"):
            ends += 1
        name, behind = str(tokens[i + 1].text), tokens[i + 3:ends]
        out += tokens[i:i + 3]
        i = ends
        if behind and is_ours(behind, known):
            try:
                known[name] = Line(behind, known).all()
                behind = as_tokens(known[name], behind[0].line)
            except CompileError as error:
                if not lenient:
                    error.file = file
                    raise
        elif behind and noted(behind):
            known[name] = noted(behind)
        out += behind
    return out
