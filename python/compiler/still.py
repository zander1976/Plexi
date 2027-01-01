"""After blames.py and slopes.py: `without slope x` is the value of x, and the way back does not go through it.

    target = without slope encoder(frame, slow)

blames.py has already read it (as ("un", "still", x), which never moves), so here the two words only go away, and what is left is x itself. Others call
this stop-gradient, or detach. It is like a minus in front: `without slope a * b` is (without slope a) * b, so write `without slope (a * b)` for more.

`x without bit(3)` stays as it was: there `without` comes behind a value. selfhost/still.plexi does the same."""
from .errors import CompileError

ENDS_VALUE = ("name", "int", "float", "text")
NOTHING_BEHIND = (")", "}", ",", "]")


def is_without_slope(tokens, at):
    return (tokens[at].kind == "keyword" and tokens[at].text == "without" and at + 1 < len(tokens) and tokens[at + 1].kind == "name"
            and tokens[at + 1].text == "slope" and not (at > 0 and ends_value(tokens[at - 1])))


def ends_value(token):
    return token.kind in ENDS_VALUE or token.kind == "symbol" and token.text in (")", "]")


def take_stills(files):
    if not any(is_without_slope(tokens, at) for tokens in files.values() for at in range(len(tokens))):
        return files
    out = {}
    for file, tokens in files.items():
        try:
            out[file] = dropped(tokens)
        except CompileError as error:
            error.file = file
            raise
    return out


def dropped(tokens):
    out, at = [], 0
    while at < len(tokens):
        if not is_without_slope(tokens, at):
            out.append(tokens[at])
            at += 1
            continue
        line = tokens[at].line
        after = tokens[at + 2] if at + 2 < len(tokens) else None
        if after is None or after.kind in ("newline", "end") or after.kind == "symbol" and after.text in NOTHING_BEHIND:
            raise CompileError(line, "without slope of what? Write the value behind it: target = without slope encoder(frame, slow)")
        if not out or out[-1].kind == "newline" or out[-1].kind == "symbol" and out[-1].text in ("{", "}"):
            raise CompileError(line, "without slope is a value, not a place to write to or a line of its own. Write it on the right: target = without slope x")
        at += 2
    return out
