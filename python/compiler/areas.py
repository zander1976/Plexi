"""Step 1a, before slopes.py: what something adds up to over time. The area under it, as a book says.

    distance = area(speed(t) for t from 0 to 3)             the area under the speed is how far it went
    speed = area(9.81 + push * t for t from 0 to time)      any float that t is in, and numbers from around it

Words in, words out. The part in front of `for` becomes a function of t of its own, and the line calls another one, that asks it 160 times: 32 pieces of
the way, and in each piece 5 times, at the places that Gauss found in 1814. With those 5 places and their weights, a piece is exactly right for every
polynomial up to t^9, and very close for anything that is smooth. So

    a = area(t * t for t from 0 to 3)

becomes

    a = area_of_1(0, 3)
    ...
    def inside_area_1(float t) -> float { return t * t }
    def area_of_1(float low, float high) -> float { ... 32 pieces of 5 ... }

What it uses from around it, that is not memory or a constant, it gets with it, as floats. One area in another is an area of an area: from the push to the
speed and then to the place. And a slope goes the other way: `d place(t) / dt` is the speed again, `d2 place(t) / dt2` how fast that changes.
selfhost/areas.plexi does the same in Plexi, with the same words."""
from .errors import CompileError
from .lexer import KEYWORDS, Token, in_place_of
from .slopes import said

PIECES = 32
GAUSS = [(0.0, 0.5688888888888889), (0.5384693101056831, 0.4786286704993665), (0.9061798459386640, 0.2369268850561891)]
KNOWN = {"root", "as_float", "as_int", "true", "false"}


def is_name(token):
    return token.kind in ("name", "keyword")


def is_symbol(token, text):
    return token.kind == "symbol" and token.text == text


def take_areas(files, same):
    if not any(t.kind == "name" and t.text == "area" and is_symbol(b, "(") for tokens in files.values() for t, b in zip(tokens, tokens[1:])):
        return files
    return Areas(files, same).run()


class Areas:
    def __init__(self, files, same):
        self.files, self.same, self.made = files, same, 0
        self.kept = {file: self.names_of(tokens) for file, tokens in files.items()}

    def names_of(self, tokens):
        """Memory and constants of a file: those a function of the file sees anyway"""
        out, depth, inside = set(), 0, False
        for at, token in enumerate(tokens[:-1]):
            if is_symbol(token, "{") or is_symbol(token, "}"):
                depth += 1 if token.text == "{" else -1
                inside = inside and depth > 0
            elif depth == 0 and token.kind == "keyword" and token.text == "memory":
                inside = True
            elif depth == 0 and token.kind == "keyword" and token.text == "constant" and is_name(tokens[at + 1]):
                out.add(str(tokens[at + 1].text))
            elif inside and depth == 1 and is_name(token) and is_symbol(tokens[at + 1], "="):
                out.add(str(token.text))
        return out

    def run(self):
        out = {}
        for file, tokens in self.files.items():
            more = []
            try:
                while (found := self.innermost(tokens)) is not None:
                    tokens = self.rewrite(file, tokens, found, more)
            except CompileError as error:
                error.file = file
                raise
            out[file] = tokens[:-1] + more + tokens[-1:]
        return out

    def innermost(self, tokens):
        """Where an area( begins that has no other one in it, and where its ) is"""
        best = None
        for at, token in enumerate(tokens[:-1]):
            if token.kind == "name" and token.text == "area" and is_symbol(tokens[at + 1], "(") and not (at and is_symbol(tokens[at - 1], ".")):
                deep, k = 0, at + 1
                while tokens[k].kind != "end":
                    deep += is_symbol(tokens[k], "(") - is_symbol(tokens[k], ")")
                    if deep == 0:
                        break
                    k += 1
                inside = tokens[at + 2:k]
                if any(t.kind == "keyword" and t.text == "for" for t in inside) and not any(t.text == "area" and is_symbol(n, "(") for t, n in zip(inside, inside[1:])):
                    best = (at, k)
                    break
        return best

    def rewrite(self, file, tokens, found, more):
        at, closes = found
        line = tokens[at].line
        inside = tokens[at + 2:closes]
        deep, split = 0, None
        for k, t in enumerate(inside):
            deep += is_symbol(t, "(") - is_symbol(t, ")")
            if deep == 0 and t.kind == "keyword" and t.text == "for":
                split = k
        if split is None or split + 3 >= len(inside) or not is_name(inside[split + 1]) or inside[split + 2].text != "from":
            raise CompileError(line, "an area is said like this: area(speed(t) for t from 0 to 3)")
        what, by = inside[:split], inside[split + 1]
        if not what:
            raise CompileError(line, "an area of what? area(speed(t) for t from 0 to 3)")
        rest = inside[split + 3:]
        deep, to = 0, None
        for k, t in enumerate(rest):
            deep += is_symbol(t, "(") - is_symbol(t, ")")
            if deep == 0 and t.kind == "keyword" and t.text == "to":
                to = k
                break
        if to is None or to == 0 or to + 1 >= len(rest):
            raise CompileError(line, "from where to where? area(speed(t) for t from 0 to 3)")
        low, high = rest[:to], rest[to + 1:]
        if any(t.kind == "newline" for t in what):
            what = [t for t in what if t.kind != "newline"]
        taken = []                          # names from around it
        for k, t in enumerate(what):
            if not is_name(t) or t.text == by.text or t.text in KEYWORDS or t.text in KNOWN or str(t.text) in self.kept[file]:
                continue
            after = what[k + 1] if k + 1 < len(what) else Token("end", "", line)
            before = what[k - 1] if k else Token("end", "", line)
            if is_symbol(after, "(") or is_symbol(before, "."):
                continue
            if is_symbol(after, "."):
                if str(t.text) in self.files:
                    continue
                raise CompileError(t.line, f"put what is in '{t.text}' in a float of its own first, and use that in the area")
            if str(t.text) not in taken:
                taken.append(str(t.text))
        self.made += 1
        n = f"{self.made}" if file == "main" else f"{file}_{self.made}"
        given = "".join(f", float {name}" for name in taken)
        names = "".join(f", {name}" for name in taken)
        more += said(f"\ndef inside_area_{n}(float {by.text}{given}) -> float {{ return ", line) + what + said(" }\n", line)
        asks = []
        for x, w in GAUSS:
            places = ["0"] if x == 0 else [f"-{x:.16f}", f"{x:.16f}"]
            for p in places:
                asks.append(f"{w:.16f} * inside_area_{n}(area_middle + {p} * area_half{names})")
        more += said(f"""
def area_of_{n}(float area_low, float area_high{given}) -> float {{
    area_half = (area_high - area_low) / {2 * PIECES}
    area_total = 0.0
    count area_k below {PIECES} {{
        area_middle = area_low + (as_float(area_k) * 2 + 1) * area_half
        area_total = area_total + {' + '.join(asks)}
    }}
    return area_total * area_half
}}
""", line)
        if self.same is not None:
            self.same.append(("area", f"area_of_{n}"))
        call = [Token("name", in_place_of(tokens[at].text, f"area_of_{n}"), line), Token("symbol", "(", line)] + low + [Token("symbol", ",", line)] + high
        for name in taken:
            call += [Token("symbol", ",", line), Token("name", name, line)]
        return tokens[:at] + call + [Token("symbol", ")", line)] + tokens[closes + 1:]
