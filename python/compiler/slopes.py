"""Step 1a, before rates.py: the slope of a function. How fast does the answer change, if this changes?

    def cost(float damper) -> float { return damper * damper + 1 / damper }

    d cost(3) / d damper            the slope at 3
    d2 cost(3) / d damper2          the slope of the slope
    d cost(spring, 3) / d damper    by which one, if it has more than one number that can change a little
    d height(place) / d place       with a vec3 it is three slopes at once: which way is up, and how steep

That is how people write it. leibniz.py makes those the words that this step reads: cost'damper(3), cost'damper'damper(3), and cost'(3) by the only one.

Words in, words out. Next to the function comes another one, that is ordinary Plexi. Everything that depends on damper gets a partner that says how fast it changes, one line
before the line itself, and for each + - * / and root there is a rule from school:

    def rated_cost_1(float damper, float slope_of_damper) -> float {
        return (slope_of_damper * damper + damper * slope_of_damper) + (0 - (1 / damper) * slope_of_damper) / damper
    }
    def slope_of_cost_by_damper(float damper) -> float { return rated_cost_1(damper, 1) }

So `when`, `count` and other functions simply go along: it is the slope of what really happens, and not of a formula, and nothing is worked out twice with a small step in between.
Others call that forward mode automatic differentiation. selfhost/slopes.plexi does the same job in plexi itself."""
from dataclasses import dataclass

from .checker import MATHS
from .errors import CompileError
from .lexer import Token, in_place_of, lex

PASSES = ("as_float", "as_double", "vec3", "vec4")      # the slope goes through as it is: as_float(x) of a float or double is the same number
SMOOTH = {"float": 1, "double": 1, "vec3": 3, "vec4": 4}
FLOATY = ("float", "vec3", "vec4")    # of two functions with one name, the one of these has the slope
ONE = ("float", "double")           # one number, so one slope
CUTS = {"as_int", "as_byte", "as_bits", "from_bits", "luck", "rest", "bit", "shifted", "both_bits", "different_bits", "count", "sum", "part", "zero_of_sum"}      # a small change does nothing here
NO_NUMBER = {"<", "<=", ">", ">=", "==", "!=", "and", "or", "not", "has"}


@dataclass
class Known:
    tokens: list            # of its file, or its own
    begins: int             # the word def
    opens: int
    closes: int
    params: list            # (word, type, many or not)
    returns: str
    is_twice: bool = False
    twin: object = None     # the same function for doubles, which gets a slope too
    plain: list = None      # others with this name, without a float

    def __post_init__(self):
        self.plain = self.plain or []


def is_name(token):
    return token.kind in ("name", "keyword")


def is_symbol(token, text):
    return token.kind == "symbol" and token.text == text


def said(text, line):
    words = lex(text)[:-1]
    if words and words[-1].kind == "newline" and not text.endswith("\n"):
        words.pop()
    return [Token(t.kind, t.text, line) for t in words]


def functions_of(file, tokens, known):
    for at, token in enumerate(tokens[:-3]):
        if token.kind == "keyword" and token.text == "def" and is_name(tokens[at + 1]) and is_symbol(tokens[at + 2], "("):
            k, params, returns = at + 3, [], ""
            while not is_symbol(tokens[k], ")") and tokens[k].kind != "end":
                is_many = tokens[k].text == "many" and is_name(tokens[k + 2])
                k += is_many
                if is_name(tokens[k]) and is_name(tokens[k + 1]):
                    params.append((tokens[k + 1].text, str(tokens[k].text), is_many))
                    k += 2
                else:
                    k += 1
            if is_symbol(tokens[k + 1], "->"):
                returns = str(tokens[k + 2].text)
                k += 2
            opens = k + 1
            if not is_symbol(tokens[opens], "{"):
                continue                            # outside, or something that is not finished
            closes, deep = opens, 0
            while tokens[closes].kind != "end":
                deep += is_symbol(tokens[closes], "{") - is_symbol(tokens[closes], "}")
                if deep == 0:
                    break
                closes += 1
            key = file, str(tokens[at + 1].text)
            smooth = returns in FLOATY or any(kind in FLOATY for _, kind, _ in params)
            here = Known(tokens, at, opens, closes, params, returns)
            if key in known and not smooth:
                known[key].plain.append(here)
                if not known[key].twin and (known[key].returns in FLOATY or any(kind in FLOATY for _, kind, _ in known[key].params)):
                    known[key].twin = is_twin(known[key], here)         # log of a double, next to log of a float: both get a slope
                continue
            before = known.get(key)
            here.is_twice = before is not None and (before.returns in FLOATY or any(kind in FLOATY for _, kind, _ in before.params))
            if before and not here.is_twice:
                here.plain = [before] + before.plain
                here.twin = next((one for one in here.plain if is_twin(here, one)), None)
            known[key] = here


def is_twin(smooth, other):
    """The same function for doubles: the same names, and double where the smooth one has float"""
    same = lambda a, b: a == b or a == "float" and b == "double"
    return bool(other.returns) and len(smooth.params) == len(other.params) and same(smooth.returns, other.returns) and "double" in [k for _, k, _ in other.params] + [other.returns] and \
        all(p == q and m == n and same(k, l) for (p, k, m), (q, l, n) in zip(smooth.params, other.params)) and other or None


def refuse_without_slope(inside, name):
    """A slope of a function that has `without slope` in it: that part would be 0 here, but this way is not written yet, so it says so"""
    for a, b in zip(inside, inside[1:]):
        if a.kind == "keyword" and a.text == "without" and b.text == "slope":
            raise CompileError(a.line, "this function has 'without slope' in it, and its slope is asked for. That works in think() (d mistake / d w after think()), "
                                       "not yet in a function of its own: write 'without slope' where it is called")


def take_slopes(files, look_around, same):
    if not any(is_symbol(b, "'") and is_name(a) and (is_symbol(c, "(") or is_symbol(c, "'") or is_name(c)) for tokens in files.values() for a, b, c in zip(tokens, tokens[1:], tokens[2:])):
        return files
    return Slopes(files, look_around(files)[0], same).run()


class Slopes:
    def __init__(self, files, memories, same):
        self.files, self.memories, self.same = files, memories, same
        self.known, self.more, self.waiting = {}, {file: [] for file in files}, []
        for file, tokens in files.items():
            functions_of(file, tokens, self.known)

    def run(self):
        out = {}
        for file, tokens in self.files.items():
            try:
                out[file] = self.renamed(file, tokens)
            except CompileError as error:
                error.file = file
                raise
        self.known = {}
        for file, tokens in out.items():
            functions_of(file, tokens, self.known)
        done = set()
        while self.waiting:
            file, name, by, line = one = self.waiting.pop(0)
            if one[:3] not in done:
                done.add(one[:3])
                try:
                    self.make_slope(file, name, by, line) if isinstance(by, str) else self.make_rated(file, name, by, line)
                except CompileError as error:
                    error.file = file
                    raise
        for file, tokens in out.items():
            tokens[-1:-1] = self.more[file]
        return out

    def renamed(self, file, tokens):
        """cost'damper(...) is a call of slope_of_cost_by_damper"""
        out, at = [], 0
        while at < len(tokens):
            token = tokens[at]
            k, by = at + 1, []
            while is_name(token) and is_symbol(tokens[k], "'"):
                k += 1
                has_name = is_name(tokens[k]) and (is_symbol(tokens[k + 1], "(") or is_symbol(tokens[k + 1], "'"))
                by.append(tokens[k] if has_name else None)
                k += has_name
            if not by or not is_symbol(tokens[k], "("):
                out.append(token)
                at += 1
                continue
            home = str(tokens[at - 2].text) if at > 1 and is_symbol(tokens[at - 1], ".") else self.home_of(file, str(token.text))
            f = self.known.get((home, str(token.text)))
            if not f:
                raise CompileError(token.line, f"there is no function called '{token.text}' in Plexi, so nobody knows its slope")
            if f.is_twice:
                raise CompileError(token.line, f"there is more than one function called '{token.text}', so it is not clear which slope that is")
            name = str(token.text)
            can = [p for p, kind, is_many in f.params if kind in SMOOTH and not is_many]
            ones = [p for p, kind, is_many in f.params if kind in ONE and is_many]          # f'ys(ys, k): by ys.k, the one that is given last
            if len(by) > 1 and any(word is not None and word.text in ones for word in by):
                raise CompileError(token.line, "a slope by one of many goes alone: d cost(ys) / d ys.k")
            can_named = can + ones
            for word in by:
                if word is None and len(can) != 1:
                    raise CompileError(token.line, f"'{token.text}' has no float, double, vec3 or vec4 that can change" if not can else
                                       f"the slope by which one? {' or '.join(f'd {token.text}(...) / d {p}' for p in can)}")
                if word is not None and word.text not in can_named:
                    raise CompileError(word.line, f"'{token.text}' has no float, double, vec3 or vec4 called '{word.text}'")
                param = can[0] if word is None else next(p for p in can_named if p == word.text)
                if word is not None:
                    self.same.append((word.text, param))
                self.waiting.append((home, name, str(param), token.line))
                name = f"slope_of_{name}_by_{param}"
            if any(word is not None and word.text in ones for word in by) and self.given(tokens, k) <= len(f.params):
                raise CompileError(token.line, "a slope by one of many says which one: d cost(ys) / d ys.k")
            if not any(word is not None and word.text in ones for word in by) and self.given(tokens, k) > len(f.params):
                raise CompileError(token.line, "only a slope by one of many has a dot at the bottom, as d rates(y, t) / d y.j. A part of a vec3 is (d f(v) / d v).x")
            self.same.append((token.text, f.tokens[f.begins + 1].text))
            if home != file and not (at > 1 and is_symbol(tokens[at - 1], ".")):
                out += said(f"{home}.", token.line)        # tanh'(x) with use maths is maths.slope_of_tanh_by_x(x)
            out.append(Token("name", in_place_of(token.text, name), token.line))
            at = k
        return out

    def given(self, tokens, opens):
        """How many are given in the ( ) at opens"""
        deep, many, k = 0, 0, opens
        while True:
            deep += is_symbol(tokens[k], "(") - is_symbol(tokens[k], ")")
            many += deep == 1 and is_symbol(tokens[k], ",") or k == opens + 1 and not is_symbol(tokens[k], ")")
            if deep == 0 or tokens[k].kind == "end":
                return many
            k += 1

    def add(self, file, tokens):
        self.more[file] += tokens
        functions_of(file, tokens + [Token("end", "", 0)] * 3, self.known)

    def make_slope(self, file, name, by, line):
        f = self.known[file, name]
        for one in [f] + [f.twin] * bool(f.twin):
            self.make_slope_of(file, name, by, line, one)

    def make_slope_of(self, file, name, by, line, f):
        kind, is_one_of_many = next((k, m) for p, k, m in f.params if p == by)
        if f.returns not in SMOOTH:
            raise CompileError(line, f"'{name}' says {f.returns or 'nothing'}, and only a float, double, vec3 or vec4 has a slope")
        if kind not in ONE and f.returns not in ONE:
            raise CompileError(line, f"'{name}' makes a {f.returns} of a {kind}. That would be a slope for each of both, so ask for one float at a time")
        if f is self.known[file, name]:
            self.waiting.insert(0, (file, name, (by,), line))
        given = ", ".join([f"{'many ' * is_many}{k} {p}" for p, k, is_many in f.params] + ["int slope_by_one"] * is_one_of_many)
        names = ", ".join(p for p, _, _ in f.params)
        calls = [f"rated_{name}_{self.mask(f, (by,))}({names}, {way})" for way in
                 (["slope_by_one"] if is_one_of_many else ["1"] if kind in ONE else [f"{kind}({', '.join(str(int(i == k)) for k in range(SMOOTH[kind]))})" for i in range(SMOOTH[kind])])]
        answer = calls[0] if kind in ONE else f"{kind}({', '.join(calls)})"
        self.add(file, said(f"\ndef slope_of_{name}_by_{by}({given}) -> {f.returns if kind in ONE else kind} {{ return {answer} }}\n", f.tokens[f.begins].line))

    def mask(self, f, moving):
        return "".join(str(int(p in moving)) for p, _, _ in f.params)

    def make_rated(self, file, name, moving, line):
        """The same function, that also gets how fast `moving` change, and says how fast its answer does. For log of a float and log of a double both"""
        f = self.known[file, name]
        for one in [f] + [f.twin] * bool(f.twin):
            self.make_rated_of(file, name, moving, line, one)

    def make_rated_of(self, file, name, moving, line, f):
        self.file, self.f = file, f
        inside = f.tokens[f.begins:f.closes]
        if any(t.text == "mat4" or is_name(t) and self.memories.get(file, {}).get(t.text, ("", ""))[1] == "mat4" for t in inside):
            raise CompileError(line, f"there is a mat4 in '{name}', and the slope through that is not known yet")
        refuse_without_slope(inside, name)
        self.taken = {str(t.text) for t in inside if is_name(t)}
        self.partner = {}                       # variable: how fast it changes
        self.moving = set(moving)
        self.one_of = {p: k for p, k, is_many in f.params if p in moving and is_many}       # a slope by one of many: its partner says which one
        self.loops = self.loops_by_one(f.tokens, f.opens + 1, f.closes)
        lines = list(self.lines(f.tokens, f.opens + 1, f.closes))
        size = -1
        while size != len(self.moving):         # a loop can bring it back to an earlier line
            size = len(self.moving)
            for begins, value, ends in lines:
                if f.tokens[begins].text != "return" and self.moves(f.tokens, value, ends):
                    self.moving.add(str(f.tokens[begins].text))
        given = ", ".join([f"{'many ' * is_many}{k} {p}" for p, k, is_many in f.params] + [f"{'int' if is_many else k} {self.slope_of(p)}" for p, k, is_many in f.params if p in moving])
        out = said(f"\ndef rated_{name}_{self.mask(f, moving)}({given}) -> {f.returns} {{\n", f.tokens[f.begins].line)
        for p, _, _ in f.params:
            if p in self.moving and p not in moving:                # it changes later on, in the function
                out += said(f"{self.slope_of(p)} = {p} * 0\n", f.tokens[f.begins].line)
        at = f.opens + 1
        for begins, value, ends in lines + [(f.closes, f.closes, f.closes)]:
            out += self.copied(f.tokens, at, begins)
            at = ends
            words = f.tokens[begins:ends]
            if not words:
                break
            here = words[0].line
            if words[0].text in ("expects", "promises"):
                continue
            if words[0].text == "return":
                out += [words[0]] + self.derived(f.tokens, value, ends)
                continue
            variable = str(words[0].text)
            if variable in self.moving:
                path = said(self.slope_of(variable), here) + f.tokens[begins + 1:value - 1]
                if self.moves(f.tokens, value, ends):
                    fast = self.derived(f.tokens, value, ends)
                    if [t.text for t in fast] != [t.text for t in path]:            # x = x + 1 goes as fast as before
                        out += path + said(" = ", here) + fast + said("\n", here)
                    out += words
                else:
                    out += words + said("\n", here) + path + said(" = ", here) + f.tokens[begins:value - 1] + said(" * 0", here)
                continue
            out += words
        self.add(file, out + said("}\n", f.tokens[f.closes].line))

    def loops_by_one(self, tokens, a, b):
        """in order zs as z { ... } with a slope by one of zs: z moves too, by 1 where its place is the one, and 0 elsewhere.
        {the word that the words go in front of, or behind (-1 - it): words}. Without at i, it gets one"""
        loops = {}
        for k in range(a, b - 4):
            if not (tokens[k].kind == "keyword" and tokens[k].text == "in" and tokens[k + 1].text == "order" and str(tokens[k + 2].text) in self.one_of and tokens[k + 3].text == "as"):
                continue
            many, item, place, put_at, j, deep = str(tokens[k + 2].text), str(tokens[k + 4].text), None, None, k + 5, 0
            while j < b and not (deep == 0 and is_symbol(tokens[j], "{")):
                deep += is_symbol(tokens[j], "(") - is_symbol(tokens[j], ")")
                if deep == 0 and tokens[j].kind == "keyword" and tokens[j].text == "at" and place is None:
                    place = str(tokens[j + 1].text)
                if deep == 0 and tokens[j].kind == "keyword" and tokens[j].text in ("where", "nearest") and put_at is None:
                    put_at = j
                j += 1
            line = tokens[k].line
            if place is None:
                place = f"slope_at_{item}"
                loops[put_at or j] = said(f"at {place} ", line)
            self.moving.add(item)
            loops[-1 - j] = said(f"\n{self.slope_of(item)} = as_{self.one_of[many]}(as_int({place} == {self.slope_of(many)}))\n", line)
        return loops

    def copied(self, tokens, a, b):
        out = []
        for k in range(a, b):
            out += self.loops.get(k, []) + [tokens[k]] + self.loops.get(-1 - k, [])
        return out

    def slope_of(self, variable):
        if variable not in self.partner:
            name, number = f"slope_of_{variable}", 2
            while name in self.taken:
                name, number = f"slope_{number}_of_{variable}", number + 1
            self.taken.add(name)
            self.partner[variable] = name
        return self.partner[variable]

    def lines(self, tokens, at, closes):
        """(where it begins, where its value begins, where it ends) of every x = ..., return, and promise"""
        while at < closes:
            is_first = tokens[at - 1].kind == "newline" or is_symbol(tokens[at - 1], "{") or is_symbol(tokens[at - 1], "}")
            if is_first and is_name(tokens[at]):
                k = at + 1
                while is_symbol(tokens[k], "."):
                    k += 2
                is_alone = tokens[at].text in ("return", "expects", "promises") and tokens[at].kind == "keyword"
                if is_symbol(tokens[k], "=") or is_alone and k == at + 1:
                    value = k if is_alone else k + 1
                    end, deep = value, 0
                    while end < closes and not (deep == 0 and (tokens[end].kind == "newline" or is_symbol(tokens[end], "}"))):
                        deep += is_symbol(tokens[end], "(") - is_symbol(tokens[end], ")")
                        end += 1
                    yield at, value, end
                    at = end
                    continue
            at += 1

    # From here on: tokens from a to b are a value

    def after(self, tokens, k):
        """The one behind the ) of this ("""
        deep = 0
        while True:
            deep += is_symbol(tokens[k], "(") - is_symbol(tokens[k], ")")
            k += 1
            if deep == 0:
                return k

    def home_of(self, file, name):
        """With use maths, sin(x) is maths.sin(x), if the file has no sin of its own"""
        return "maths" if name in MATHS and (file, name) not in self.known and ("maths", name) in self.known and file != "maths" else file

    def called(self, tokens, k):
        """The function that is called here, and the file it is in"""
        home = str(tokens[k - 2].text) if is_symbol(tokens[k - 1], ".") else self.home_of(self.file, str(tokens[k].text))
        return home, self.known.get((home, str(tokens[k].text)))

    def moves(self, tokens, a, b):
        """Does this change, if they change?"""
        k, found = a, False
        while k < b:
            if tokens[k].kind != "text" and tokens[k].text in NO_NUMBER:
                return False                    # yes or no. That jumps, and it has no slope
            if is_symbol(tokens[k], "("):
                found = found or any(self.moves(tokens, *part) for part in self.parts(tokens, k))     # g(x, x > 1): a question only cuts its own part
                k = self.after(tokens, k)
                continue
            if is_name(tokens[k]):
                is_field = is_symbol(tokens[k - 1], ".")
                if is_symbol(tokens[k + 1], "("):
                    f = self.called(tokens, k)[1]
                    if not is_field and tokens[k].text == "sum" and self.moves(tokens, k + 2, self.after(tokens, k + 1) - 1):
                        found = True
                        k = self.after(tokens, k + 1)
                        continue
                    if not is_field and tokens[k].text in CUTS or f and f.returns not in SMOOTH:
                        k = self.after(tokens, k + 1)
                        continue
                elif not is_field and tokens[k].text in self.moving:
                    found = True
            k += 1
        return found

    def parts(self, tokens, opens):
        """(from, to) of each value in the ( ) at opens"""
        parts, k, begins, closes = [], opens + 1, opens + 1, self.after(tokens, opens) - 1
        while k <= closes:
            if k < closes and is_symbol(tokens[k], "("):
                k = self.after(tokens, k)
                continue
            if k == closes or is_symbol(tokens[k], ","):
                parts.append((begins, k))
                begins = k + 1
            k += 1
        return parts

    def split(self, tokens, a, b, signs):
        """Where the last one of these stands between two values, and not in ( )"""
        found, k = None, a
        while k < b:
            if is_symbol(tokens[k], "("):
                k = self.after(tokens, k)
                continue
            if tokens[k].kind == "symbol" and tokens[k].text in signs and k > a and not (tokens[k - 1].kind == "symbol" and tokens[k - 1].text in "+-*/"):
                found = k
            k += 1
        return found

    def derived(self, tokens, a, b):
        """How fast that changes. Always something that can stand anywhere"""
        line = tokens[a].line
        s = lambda text: said(text, line)
        if not self.moves(tokens, a, b):
            return s("0") if b == a + 1 and tokens[a].kind in ("int", "float") else s("((") + tokens[a:b] + s(") * 0)")
        k = self.split(tokens, a, b, "+-")
        if k:
            if not self.moves(tokens, k + 1, b):
                return self.derived(tokens, a, k)
            if not self.moves(tokens, a, k):
                return self.derived(tokens, k + 1, b) if tokens[k].text == "+" else s("(-") + self.derived(tokens, k + 1, b) + s(")")
            return s("(") + self.derived(tokens, a, k) + [tokens[k]] + self.derived(tokens, k + 1, b) + s(")")
        k = self.split(tokens, a, b, "*/")
        if k:
            left, right = self.moves(tokens, a, k), self.moves(tokens, k + 1, b)
            if tokens[k].text == "*":
                first = self.derived(tokens, a, k) + s("*") + tokens[k + 1:b] if left else []
                second = tokens[a:k] + s("*") + self.derived(tokens, k + 1, b) if right else []
                return s("(") + first + s("+") * (left and right) + second + s(")")
            if not right:
                return s("(") + self.derived(tokens, a, k) + s("/") + tokens[k + 1:b] + s(")")
            loses = s("(") + tokens[a:b] + s(") *") + self.derived(tokens, k + 1, b)
            return s("((") + (self.derived(tokens, a, k) + s("-") if left else s("-")) + loses + s(") /") + tokens[k + 1:b] + s(")")
        if is_symbol(tokens[a], "-"):
            return s("(-") + self.derived(tokens, a + 1, b) + s(")")
        if is_symbol(tokens[a], "("):
            return self.derived(tokens, a + 1, b - 1)
        k = a
        while is_symbol(tokens[k + 1], ".") and k + 2 < b:
            k += 2
        if k + 1 < b and is_symbol(tokens[k + 1], "("):
            return self.derived_call(tokens, a, k, b, s)
        if str(tokens[a].text) in self.one_of and b > a + 2:                    # ys.k: 1 if k is the one, or else 0
            return s(f"as_{self.one_of[str(tokens[a].text)]}(as_int((") + tokens[a + 2:b] + s(f") == {self.slope_of(str(tokens[a].text))}))")
        return s(self.slope_of(str(tokens[a].text))) + tokens[a + 1:b]          # speed.x

    def derived_call(self, tokens, a, name, b, s):
        parts, k, begins = [], name + 2, name + 2
        while k < b:
            if is_symbol(tokens[k], "("):
                k = self.after(tokens, k)
                continue
            if is_symbol(tokens[k], ",") or k == b - 1:
                parts.append((begins, k))
                begins = k + 1
            k += 1
        called = str(tokens[name].text)
        if a == name and called == "root":
            return s("(") + self.derived(tokens, *parts[0]) + s("/ (2 *") + tokens[a:b] + s("))")
        if a == name and called == "sum":
            many = str(tokens[name + 2].text)
            if len(parts) != 1 or parts[0] != (name + 2, name + 3) or many not in self.one_of:
                raise CompileError(tokens[a].line, "the slope through sum( ) is known only of a many that is given, by one of it: sum(ys) and d f(ys) / d ys.k. Else add it up with in order")
            slope = self.slope_of(many)
            return s(f"as_{self.one_of[many]}(as_int({slope} >= 0 and {slope} < count({many})))")
        if a == name and called in PASSES:
            out = [tokens[a], tokens[a + 1]]
            for n, part in enumerate(parts):
                out += s(",") * (n > 0) + self.derived(tokens, *part)
            return out + s(")")
        home, f = self.called(tokens, name)
        if not f or f.is_twice:
            raise CompileError(tokens[a].line, f"'{called}' is not one function in Plexi, so nobody knows its slope")
        moving = tuple(str(p) for (p, _, _), part in zip(f.params, parts) if self.moves(tokens, *part))
        self.waiting.append((home, called, moving, tokens[a].line))
        out = tokens[a:name] + s(f"{home}." * (a == name and home != self.file)) + s(f"rated_{called}_{self.mask(f, moving)}") + tokens[name + 1:b - 1]
        for part in parts:
            if self.moves(tokens, *part):
                out += s(",") + self.derived(tokens, *part)
        return out + s(")")
