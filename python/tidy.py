"""./plexi tidy slopes FILE...: writes the old slopes by a name as on paper, as Leibniz did. The rest of the text stays as it is.

    cost'(3)                        d cost(3) / d damper           the name of its input comes from the function
    cost''(3)                       d2 cost(3) / d damper2
    comfort'damper(spring, 3)       d comfort(spring, 3) / d damper
    rates'y(y, t, i, j)             d rates(y, t, i) / d y.j       by one number of many: the last one says which
    place'(3)                       d place(3) / dt                an input called t
    mistake'w.is after think()      d mistake / d w.is after think()

Changes in time, `place' = speed`, stay as they are: they are good. FILE can be a .plexi file, a folder, or text with Plexi in it (.md, .py):
there only what looks like a slope is touched. Without --write it only says what it would do."""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SMOOTH = ("float", "double", "vec3", "vec4")
ONE = ("float", "double")
WORDS = {"for", "in", "and", "or", "not", "when", "as", "at", "to", "from", "by", "is", "the"}      # never what a slope goes by


def words_of(text, mode, comments=False):
    """(kind, text, begins, ends) for every word and sign. Forgiving: it reads Plexi in any text"""
    out, at, n = [], 0, len(text)
    while at < n:
        c = text[at]
        if text.startswith("//", at) and comments:
            at += 2
            continue
        if text.startswith("//", at):
            at = text.find("\n", at)
            at = n if at < 0 else at
            continue
        if mode == "plexi" and c == '"':
            ends = text.find('"', at + 1)
            at = n if ends < 0 else ends + 1
            continue
        if mode == "py" and c == "\\" and at + 1 < n:
            at += 2
            continue
        if c.isspace():
            at += 1
            continue
        m = re.match(r"[A-Za-z_][A-Za-z0-9_]*", text[at:at + 200])
        if m:
            out.append(("name", m.group(), at, at + len(m.group())))
            at += len(m.group())
            continue
        m = re.match(r"[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?", text[at:at + 60])
        if m:
            out.append(("number", m.group(), at, at + len(m.group())))
            at += len(m.group())
            continue
        out.append(("sign", c, at, at + 1))
        at += 1
    out.append(("end", "", n, n))
    return out


def closing(words, k):
    deep = 0
    while words[k][0] != "end":
        deep += (words[k][1] == "(") - (words[k][1] == ")")
        if deep == 0:
            return k
        k += 1
    return None


def params_at(words, k):
    """The inputs of the def whose ( is at k: [(name, type, is many)]"""
    closes = closing(words, k)
    if closes is None:
        return None
    parts, part, deep = [], [], 0
    for w in words[k + 1:closes]:
        if w[1] == "," and deep == 0:
            parts.append(part)
            part = []
            continue
        deep += (w[1] == "(") - (w[1] == ")")
        part.append(w[1])
    if part:
        parts.append(part)
    out = []
    for p in parts:
        many = p[:1] == ["many"]
        p = p[1:] if many else p
        if len(p) >= 2:
            out.append((p[1], p[0], many))
    return out


def defs_in(text, mode, comments=False):
    """{name: [(where, inputs)]}. With comments: also a def that a comment shows, as a function given to a function"""
    words, found = words_of(text, mode, comments), {}
    for k in range(len(words) - 2):
        if words[k][1] == "def" and words[k + 1][0] == "name" and words[k + 2][1] == "(":
            params = params_at(words, k + 2)
            if params is not None:
                found.setdefault(words[k + 1][1], []).append((words[k][2], params))
    return found


class Known:
    """Functions of the packages, and of the files next to the one that is tidied"""
    def __init__(self):
        self.packages = {}
        for path in sorted((HERE / "packages").glob("*/*.plexi")):
            self.packages[path.stem] = defs_in(path.read_text(), "plexi")

    def inputs(self, name, home, text_defs, where, folder):
        if home:
            if folder is not None and (folder / f"{home}.plexi").exists():
                found = defs_in((folder / f"{home}.plexi").read_text(), "plexi").get(name)
                if found:
                    return found[0][1]
            found = self.packages.get(home, {}).get(name)
            return found[0][1] if found else None
        mine = text_defs.get(name)
        if mine:
            before = [p for at, p in mine if at < where]
            return before[-1] if before else mine[0][1]
        if folder is not None:
            for path in sorted(folder.glob("*.plexi")):
                found = defs_in(path.read_text(), "plexi").get(name)
                if found:
                    return found[0][1]
        found = self.packages.get("maths", {}).get(name)           # tanh'(x) with use maths
        return found[0][1] if found else None


def split_args(words, a, b):
    """The places of the commas of the top level between a and b"""
    commas, deep = [], 0
    for k in range(a, b):
        deep += (words[k][1] == "(") - (words[k][1] == ")")
        if words[k][1] == "," and deep == 0:
            commas.append(k)
    return commas


def bottom(p, second):
    if p == "t":
        return "dt2" if second else "dt"
    return f"d {p}2" if second else f"d {p}"


def one_old(text, mode, known, folder, said):
    """The first old slope in text, written anew: (begins, ends, new words), or None"""
    words = words_of(text, mode)
    defs = defs_in(text, mode)
    for k in range(1, len(words) - 2):
        if not (words[k][0] == "name" and words[k + 1][1] == "'" and words[k + 1][2] == words[k][3] and words[k + 2][2] == words[k + 1][3]):
            continue
        if mode == "py" and words[k][1] in ("f", "r", "b", "rf", "fr", "br", "rb"):
            continue                        # f'...' is Python
        top = k
        while top >= 2 and words[top - 1][1] == "." and words[top - 2][0] == "name" and words[top - 1][2] == words[top - 2][3]:
            top -= 2
        if top and words[top - 1][1] == "'":
            continue                        # two'a'b: the b of one that is there already
        j, bys = k + 2, []
        blame = None
        if words[j][1] == "(":
            bys = [None]
        elif words[j][1] == "'" and words[j + 1][1] == "(":
            bys, j = [None, None], j + 1
        elif words[j][0] == "name" and (words[j][1] not in WORDS or words[j][1] == "at" and words[j + 1][1] == "("):
            x = words[j][1]
            if words[j + 1][1] == "(":
                bys, j = [x], j + 1
            elif words[j + 1][1] == "'" and words[j + 2][0] == "name" and words[j + 3][1] == "(":
                bys, j = [x, words[j + 2][1]], j + 3
            else:
                ends = j + 1
                while words[ends][1] == "." and words[ends + 1][0] == "name":
                    ends += 2
                if words[ends][1] == "after":
                    blame = (j, ends)
                else:
                    continue
        else:
            continue
        begins = words[top][2]
        name = text[begins:words[k][3]]
        if blame is not None:
            a, b = blame
            new = f"d {name} / d {text[words[a][2]:words[b - 1][3]]}"
            return begins, words[b - 1][3], new
        closes = closing(words, j)
        if closes is None:
            continue
        args = text[words[j][2] + 1:words[closes][2]]
        home = text[begins:words[k - 2][3]] if top < k else ""
        params = known.inputs(words[k][1], home.split(".")[-1] if home else "", defs, begins, folder)
        old = text[begins:words[closes][3]]
        if params is None and bys[0] is not None:
            shown = defs_in(text, mode, True).get(words[k][1])             # def rates: given to the function, and shown in a comment
            params = shown[0][1] if shown else [(bys[0], "float", False)]
        if params is None:
            said.append(f"not known: {old}")
            continue
        can = [p for p, kind, many in params if kind in SMOOTH and not many]
        ones = [p for p, kind, many in params if kind in ONE and many]
        if len(bys) == 2 and bys[0] != bys[1]:
            new = f"d2 {name}({args}) / {bottom(bys[0], False)} {bottom(bys[1], False)}"
            return begins, words[closes][3], f"({new})" if (top and words[top - 1][1] == "/") or words[closes + 1][1] == "/" else new
        p = bys[0]
        if p is None:
            if len(can) != 1:
                said.append(f"which input? {old}")
                continue
            p = can[0]
        if p in ones:
            commas = split_args(words, j + 1, closes)
            if not commas:
                said.append(f"one of many without which one: {old}")
                continue
            last = text[words[commas[-1]][2] + 1:words[closes][2]].strip()
            which = last if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*|[0-9]+", last) else f"({last})"
            args = text[words[j][2] + 1:words[commas[-1]][2]]
            new = f"d {name}({args}) / d {p}.{which}"
        else:
            new = f"d{'2' if len(bys) == 2 else ''} {name}({args}) / {bottom(p, len(bys) == 2)}"
        before = words[top - 1][1] if top else ""
        if before == "/" or words[closes + 1][1] in ("/", "."):            # (d g(x) / d q).x: a part of it
            new = f"({new})"
        return begins, words[closes][3], new
    return None


def tidy_text(text, mode, known, folder=None):
    said, done = [], []
    while True:
        found = one_old(text, mode, known, folder, said)
        if found is None:
            break
        begins, ends, new = found
        done.append((text[begins:ends], new))
        text = text[:begins] + new + text[ends:]
    return text, done, said


def main(args):
    if not args or args[0] != "slopes":
        print(__doc__)
        return 1
    write = "--write" in args
    paths = [Path(a) for a in args[1:] if not a.startswith("--")]
    known = Known()
    files = []
    for path in paths:
        files += sorted(path.rglob("*.plexi")) if path.is_dir() else [path]
    total = 0
    for path in files:
        mode = "py" if path.suffix == ".py" else "md" if path.suffix == ".md" else "plexi"
        text = path.read_text()
        new, done, said = tidy_text(text, mode, known, path.parent if mode == "plexi" else None)
        for old, made in done:
            print(f"{path}: {old}  ->  {made}")
        for one in dict.fromkeys(said):
            print(f"{path}: {one}")
        total += len(done)
        if write and new != text:
            path.write_text(new)
    print(f"{total} slopes {'written' if write else 'to write (add --write)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
