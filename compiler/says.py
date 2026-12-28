"""How one thing is told in words: says "gnome {number} {job: rests, walks, chops} at {place}"

{health} is the field health. In a message, {from} and {to} are the files. says "" means that this is not worth telling. {job: rests, walks} is the word for a number: rests for 0, walks for 1. For a bool that is no, yes.
This is only for reading a game (read.py). In a game that is played, there is nothing of it.
"""
import re

from .errors import CompileError


FROM, TO = ["from"], ["to"]          # who sends a message, and who gets it


def pieces(text):
    """["gnome ", (["number"], []), " ", (["job"], ["rests", "walks"])]"""
    out = []
    for at, part in enumerate(re.split(r"\{([^{}]*)\}", text)):
        if at % 2 == 0:
            out += [part] * bool(part)
            continue
        path, colon, words = part.partition(":")
        out.append(([p.strip() for p in path.split(".")], [w.strip() for w in words.split(",")] if colon else []))
    return out


def check(layouts, fields, text, line):
    for piece in pieces(text):
        if isinstance(piece, str):
            if "{" in piece or "}" in piece:
                raise CompileError(line, "here a { without a } does not mean anything")
            continue
        path, words = piece
        here, kind = fields, None
        if path in (FROM, TO) and not words and not any(f.name == path[0] for f in fields):
            continue
        for name in path:
            kind = next((f.type for f in here if f.name == name), None)
            if kind is None:
                raise CompileError(line, f"there is no field '{'.'.join(path)}' to say something about")
            here = layouts.get(kind, [])
        if words and kind not in ("int", "bool"):
            raise CompileError(line, f"words for a number only work for an int or a bool, and '{'.'.join(path)}' is {kind}")


def shown(value):
    return f"{value:.1f}".removesuffix(".0") if isinstance(value, float) else str(value)


def spoken(text, values):
    """values has what every path is, like {("place", "x"): 1.5}"""
    out = ""
    for piece in pieces(text):
        if isinstance(piece, str):
            out += piece
            continue
        path, words = piece
        found = [value for name, value in values.items() if name[:len(path)] == tuple(path)]
        if words and 0 <= found[0] < len(words):
            out += words[found[0]]
        else:
            out += shown(found[0]) if len(found) == 1 else f"({', '.join(map(shown, found))})"
    return out
