"""Meaning in, a question for a solver out: is there any input that breaks a promise?

This follows a function without running it, with unknown values for what goes in. Everything works like in the C
that emit_c.py writes: floats of 32 bits that round, ints of 32 bits that wrap around. So a proof is about
the real program, not about numbers as we learn them at school.

Ordinary numbers go in: not infinite, and not `not a number`. What comes out of a sum can be both.
Works for functions that only look at what goes in. Memory and loops are for later."""
import z3

from . import matrix, meaning

LONGEST_LOOP = 100
FLOAT, NEAREST = z3.Float32(), z3.RNE()


class CannotFollow(Exception):
    """Why this function is too much for the proof."""


def number(text, kind):
    if kind == "float":
        return z3.simplify(z3.fpToFP(NEAREST, z3.RealVal(text), FLOAT))
    if kind == "bool":
        return z3.BoolVal(text == "true")
    return z3.BitVecVal(int(text), 8 if kind == "byte" else 32)


def unknown(kind, name, layouts):
    """Something that can be anything. A layout is a dict, with one of these for every field."""
    if kind == "float":
        return z3.FP(name, FLOAT)
    if kind == "int":
        return z3.BitVec(name, 32)
    if kind == "bool":
        return z3.Bool(name)
    if kind in layouts:
        return {f.name: unknown(f.type, f"{name}.{f.name}", layouts) for f in layouts[kind]}
    raise CannotFollow(f"{kind} goes in")


def leaves(value):
    if isinstance(value, dict):
        for part in value.values():
            yield from leaves(part)
    else:
        yield value


def choose(question, yes, no):
    if isinstance(yes, dict):
        return {name: choose(question, yes[name], no[name]) for name in yes}
    return yes if yes is no else z3.If(question, yes, no)


class Follower:
    """Follows one function. Collects everything that must be true on the way."""

    def __init__(self, module, function):
        self.module, self.function = module, function
        self.functions = {f.name: f for f in module.functions}
        self.known = []             # what we may count on
        self.duties = []            # (words, when we get there, what must be true then)
        self.inputs = {p.name: unknown(p.type, p.name, module.layouts) for p in function.params}
        for value in leaves(self.inputs):
            if z3.is_fp(value):
                self.known.append(z3.Not(z3.Or(z3.fpIsInf(value), z3.fpIsNaN(value))))
        for promise in function.promises:
            if promise.is_expected:
                self.known.append(self.value(promise.value, self.inputs, z3.BoolVal(True), function))
        self.result = self.follow(function, dict(self.inputs), z3.BoolVal(True), True)

    def follow(self, function, names, here, is_ours):
        """What this function gives back. `here` is when we get to this place at all."""
        came_in = dict(names)
        for before in function.before:
            came_in[before.name] = self.value(before.value, came_in, here, function)
        result = self.statements(function.body, names, here, function)
        came_in["result"] = result
        for promise in function.promises:
            if is_ours and not promise.is_expected:
                true = self.value(promise.value, came_in, here, function)
                self.duties.append((f"promises {promise.words}", here, true))
        return result

    def statements(self, body, names, here, function):
        """Changes names. Gives back what is returned."""
        for node in body:
            if isinstance(node, meaning.Return):
                return self.value(node.value, names, here, function)
            if isinstance(node, meaning.SetLocal):
                new = self.value(node.value, names, here, function)
                names[node.name] = self.changed(names[node.name], node.fields, new) if node.fields else new
            elif isinstance(node, meaning.CountUp):
                self.count_up(node, names, here, function)
            elif isinstance(node, meaning.Choose):
                self.choices(node.cases, node.otherwise, names, here, function)
            else:
                raise CannotFollow({"InOrder": "it goes through memory", "Repeat": "it has a loop",
                                    "Stop": "it can stop the program"}.get(type(node).__name__, "it changes memory"))
        return None

    def changed(self, whole, fields, new):
        return {**whole, fields[0]: self.changed(whole[fields[0]], fields[1:], new)} if fields else new

    def count_up(self, node, names, here, function):
        """If the source says how often, this can go through all of them."""
        if not (isinstance(node.first, meaning.Const) and isinstance(node.last, meaning.Const)):
            raise CannotFollow("it has a loop, and how long that takes depends on something")
        numbers = range(int(node.first.text), int(node.last.text) + (not node.is_below))
        if len(numbers) > LONGEST_LOOP:
            raise CannotFollow(f"it has a loop of more than {LONGEST_LOOP} rounds")
        for i in numbers:
            names[node.name] = number(str(i), "int")
            self.statements(node.body, names, here, function)

    def choices(self, cases, otherwise, names, here, function):
        if not cases:
            self.statements(otherwise, names, here, function)
            return
        question, body = cases[0]
        yes = self.value(question, names, here, function)
        one, other = dict(names), dict(names)
        self.statements(body, one, z3.And(here, yes), function)
        self.choices(cases[1:], otherwise, other, z3.And(here, z3.Not(yes)), function)
        for name in names:
            names[name] = choose(yes, one[name], other[name])

    # Values

    def value(self, node, names, here, function):
        work = getattr(self, "value_" + type(node).__name__.lower(), None)
        if work is None:
            raise CannotFollow("it looks at memory")
        return work(node, names, here, function)

    def value_const(self, node, *_):
        return number(node.text, node.type)

    def value_local(self, node, names, *_):
        return names[node.name]

    def value_inside(self, node, *rest):
        value = self.value(node.value, *rest)
        for name in node.fields:
            value = value[name]
        return value

    def value_make(self, node, *rest):
        return {f.name: self.value(a, *rest) for f, a in zip(self.module.layouts[node.type], node.args)}

    def value_unary(self, node, *rest):
        value = self.value(node.value, *rest)
        if node.op == "not":
            return z3.Not(value)
        if node.type in matrix.VECTORS:
            return {axis: z3.fpMul(NEAREST, v, number("-1", "float")) for axis, v in value.items()}
        return -value

    def value_binary(self, node, names, here, function):
        left = self.value(node.left, names, here, function)
        if node.op in ("and", "or"):        # the right side is only looked at if the left side did not decide
            there = z3.And(here, left if node.op == "and" else z3.Not(left))
            right = self.value(node.right, names, there, function)
            return (z3.And if node.op == "and" else z3.Or)(left, right)
        right = self.value(node.right, names, here, function)
        if node.left.type == "mat4":
            return self.times(left, right, node.right.type)
        if node.type in matrix.VECTORS:
            if node.left.type == "float":
                left, right = right, left
            return {axis: self.sum(node.op, v, right[axis] if isinstance(right, dict) else right) for axis, v in left.items()}
        return self.sum(node.op, left, right, is_byte=node.left.type == "byte")

    # A vec4 or mat4 as lists, and back

    @staticmethod
    def columns(m):
        return [[*m[name].values(), m[name + "_w"]] for name in matrix.COLUMNS]

    @staticmethod
    def from_columns(columns):
        out = {}
        for name, column in zip(matrix.COLUMNS, columns):
            out |= {name: dict(zip("xyz", column)), name + "_w": column[3]}
        return out

    def times(self, m, right, kind):
        """In the same order as matrix.c, because floats round."""
        columns, one = self.columns(m), number("1.0", "float")
        if kind == "mat4":
            return self.from_columns([list(self.times(m, dict(zip("xyzw", c)), "vec4").values()) for c in self.columns(right)])
        given, out = list(right.values()), {}
        for row, axis in enumerate("xyz" if kind == "vec3" else "xyzw"):
            parts = [z3.fpMul(NEAREST, columns[i][row], v) for i, v in enumerate(given)] + [columns[3][row]] * (kind == "vec3")
            total = parts[0]
            for part in parts[1:]:
                total = z3.fpAdd(NEAREST, total, part)
            out[axis] = total
        return out

    def part_of(self, node, values, here):
        """m.i, and m after a change there."""
        kind, what = node.name.split("_")
        whole, at, size = values[0], values[1], matrix.SIZES[kind]
        if not isinstance(node.args[1], meaning.Const):
            self.duties.append((f"line {node.line}: a {kind} has this part", here, z3.And(at >= 0, at < size)))
        parts = [dict(zip("xyzw", c)) for c in self.columns(whole)] if kind == "mat4" else list(whole.values())
        if what == "with":
            parts = [choose(at == i, values[2], part) for i, part in enumerate(parts)]
            return self.from_columns([list(p.values()) for p in parts]) if kind == "mat4" else dict(zip("xyzw", parts))
        found = parts[-1]
        for i in range(size - 2, -1, -1):
            found = choose(at == i, parts[i], found)
        return found

    @staticmethod
    def sum(op, a, b, is_byte=False):
        if op in ("+", "-", "*", "/"):
            if z3.is_fp(a):
                return {"+": z3.fpAdd, "-": z3.fpSub, "*": z3.fpMul, "/": z3.fpDiv}[op](NEAREST, a, b)
            return {"+": a + b, "-": a - b, "*": a * b}[op]
        if op in ("==", "!="):
            same = z3.fpEQ(a, b) if z3.is_fp(a) else a == b
            return same if op == "==" else z3.Not(same)
        if is_byte:
            return {"<": z3.ULT, "<=": z3.ULE, ">": z3.UGT, ">=": z3.UGE}[op](a, b)
        return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]

    def value_basic(self, node, *rest):
        values = [self.value(a, *rest) for a in node.args]
        if node.name in ("divided", "rest"):
            self.duties.append((f"line {node.line}: never divides by 0", rest[1], values[1] != 0))
            a, b = values
            left = z3.SRem(a, b)
            is_below = z3.And(left != 0, (left ^ b) < 0)
            return z3.If(is_below, left + b, left) if node.name == "rest" else z3.If(is_below, a / b - 1, a / b)
        if node.name in matrix.PARTS:
            return self.part_of(node, values, rest[1])
        if node.name == "vec3_of":
            return {axis: values[0][axis] for axis in "xyz"}
        if node.name == "vec4_of":
            return {**values[0], "w": values[1]}
        if node.name == "mat4_of":
            return self.from_columns([list(v.values()) for v in values])
        if node.name == "root":
            return z3.fpSqrt(NEAREST, values[0])
        if node.name == "as_float":
            return z3.fpSignedToFP(NEAREST, values[0], FLOAT)
        if node.name == "byte_as_int":
            return z3.ZeroExt(32 - values[0].size(), values[0])
        if node.name == "as_byte":
            byte = lambda n: z3.BitVecVal(n, 8)
            return z3.If(values[0] < 0, byte(0), z3.If(values[0] > 255, byte(255), z3.Extract(7, 0, values[0])))
        if node.name == "luck":             # the same as luck_ in emit_c.py
            big = lambda n: z3.BitVecVal(n, 32)
            x = values[0] * big(2654435761) ^ (values[1] + big(2246822519)) * big(3266489917)
            x = (x ^ z3.LShR(x, 16)) * big(2246822507)
            x = (x ^ z3.LShR(x, 13)) * big(3266489909)
            x = x ^ z3.LShR(x, 16)
            return z3.fpMul(NEAREST, z3.fpSignedToFP(NEAREST, z3.LShR(x, 8), FLOAT), z3.FPVal(2.0 ** -24, FLOAT))
        x, most, least = values[0], z3.BitVecVal(2**31 - 1, 32), z3.BitVecVal(-2**31, 32)       # as_int
        edge = z3.FPVal(2.0 ** 31, FLOAT)
        return z3.If(z3.fpIsNaN(x), z3.BitVecVal(0, 32), z3.If(x >= edge, most, z3.If(
            x <= z3.fpNeg(edge), least, z3.fpToSBV(z3.RTZ(), x, z3.BitVecSort(32)))))

    def value_call(self, node, names, here, function):
        called = self.functions[node.name]
        values = {p.name: self.value(a, names, here, function) for p, a in zip(called.params, node.args)}
        for promise in called.promises:
            if promise.is_expected:
                true = self.value(promise.value, values, here, called)
                shown = self.module.shown[called.name]
                self.duties.append((f"line {node.line}: {shown} expects {promise.words}", here, true))
        return self.follow(called, values, here, False)


def text_of(value):
    """A value from the solver as C can read it, exactly."""
    if z3.is_fp(value):
        bits = z3.simplify(z3.fpToIEEEBV(value)).as_long()
        return f"0x{bits:08x}"
    if z3.is_bool(value):
        return "1" if z3.is_true(value) else "0"
    return str(value.as_signed_long())


def prove(module, function, seconds):
    """Return ("proven", None), ("broken", inputs) or ("unknown", why)."""
    try:
        follower = Follower(module, function)
    except CannotFollow as reason:
        return "unknown", str(reason)
    for words, here, true in follower.duties:
        solver = z3.SolverFor("QF_FPBV")
        solver.set("timeout", int(seconds * 1000))
        solver.add(*follower.known, here, z3.Not(true))
        answer = solver.check()
        if answer == z3.sat:
            model = solver.model()
            return "broken", [text_of(model.eval(v, model_completion=True)) for v in leaves(follower.inputs)]
        if answer == z3.unknown:
            return "unknown", f"no answer in {seconds:g} seconds about: {words}"
    return "proven", None
