"""Step 1a, first of all: numbers of a few bits, with a point in them.     weights = 200704 bits 8/2

8 bits, and 2 of them stand before the point: from -2 up to 1.984, in steps of 1/64. It is written like the mask of an address on a network, that says how many bits are the
street and how many are the house. The mask is known when the program is built, so nobody has to carry it along.

It means exactly the same as a float that is rounded when it is written down. So here every one of them becomes a byte (or an int, if it has more than 8 bits), and

    weights.i               out_of_8_2(weights.i)
    weights.i = x           weights.i = into_8_2(x)             the closest one there is, and at the ends it stops

Words in, words out, as in bits.py. selfhost/points.plexi does the same job in plexi itself.

And then, when everything is checked, count_whole() looks for sums like

    total = 0.0
    count j below 784 { total = total + weights.a * seen.b }

Here the biggest that total can ever be is known: 784 * 128 * 128 steps of 1/4096. That is less than 2 to the power of 24, so a float has room for every one of those steps, and
nothing is ever rounded. Then whole numbers give the same answer, to the last bit, and a core can add 16 of those at once and in any order. If it does not fit, it stays a sum
of floats. So this is never about the answer, only about how long it takes."""
from dataclasses import fields, is_dataclass

from . import meaning
from .errors import CompileError
from .lexer import Token, lex

MOST_BITS = 24              # a float has room for so many
ROOM = 1 << 24


def is_name(token):
    return token.kind in ("name", "keyword")


def is_sign(token, text):
    return token.kind == "symbol" and token.text == text


def said(text, line):
    words = lex(text)[:-1]
    if words and words[-1].kind == "newline" and not text.endswith("\n"):
        words.pop()
    return [Token(t.kind, t.text, line) for t in words]


def is_kind(tokens, k):
    """bits 8/2, behind a number, `for` or ="""
    return tokens[k].text == "bits" and is_name(tokens[k]) and k > 1 and k + 3 < len(tokens) and tokens[k + 1].kind == "int" and is_sign(tokens[k + 2], "/") and tokens[k + 3].kind == "int"


def with_points(files, same=None):
    if not any(is_kind(tokens, k) for tokens in files.values() for k in range(len(tokens))):
        return files
    memories, out = {}, {}              # {file: {memory: (bits, before the point)}}
    for file, tokens in files.items():
        try:
            out[file], memories[file] = found_in(tokens)
        except CompileError as error:
            error.file = file
            raise
    for file, tokens in out.items():
        try:
            out[file] = One(file, tokens, memories, same if same is not None else []).run()
        except CompileError as error:
            error.file = file
            raise
    return out


def found_in(tokens):
    """The same with byte or int for it, and which memories those are"""
    out, mine, k, deep, is_memory = [], {}, 0, 0, False
    while k < len(tokens):
        token = tokens[k]
        if token.kind == "symbol" and token.text in "{}":
            deep += 1 if token.text == "{" else -1
            is_memory = is_memory and deep > 0
        elif deep == 0 and token.kind == "keyword" and token.text == "memory":
            is_memory = True
        if not is_kind(tokens, k):
            out.append(token)
            k += 1
            continue
        many, before = int(tokens[k + 1].text), int(tokens[k + 3].text)
        if not is_memory or deep != 1:
            raise CompileError(token.line, "a number with a point in its bits is only for memory. Everywhere else it is a float: weights = 784 bits 8/2")
        if not (2 <= many <= MOST_BITS and before <= many):
            raise CompileError(token.line, f"bits {many}/{before}: from 2 to {MOST_BITS} bits, and not more of them before the point than there are")
        begins = k
        while tokens[begins - 1].kind != "newline" and not is_sign(tokens[begins - 1], "{"):
            begins -= 1
        mine[str(tokens[begins].text)] = many, before
        out.append(Token("name", "byte" if many <= 8 else "int", token.line))
        k += 4
    return out, mine


def helpers(many, before, line):
    """Two functions for each mask that a file uses"""
    name, steps = f"{many}_{before}", 1 << (many - before)
    half = 1 << (many - 1)
    if many <= 8:
        # 255 is -1, so a memory full of zeros is really 0
        out = f"different_bits(both_bits(as_int(b_x), {half * 2 - 1}), {half}) - {half}" if many < 8 else "different_bits(as_int(b_x), 128) - 128"
        back = "as_byte(both_bits(b_n, 255))"
    else:
        out, back = "b_x", "b_n"
    kind = "byte" if many <= 8 else "int"
    return said(f"""def out_of_{name}({kind} b_x) -> float {{ return as_float({out}) / {steps} }}
def into_{name}(float b_x) -> {kind} {{ b_x = b_x * {steps} + 0.5
when b_x < {-half} {{ b_x = {-half} }}
when b_x > {half - 1} {{ b_x = {half - 1} }}
b_n = as_int(b_x)
when as_float(b_n) > b_x {{ b_n = b_n - 1 }}
return {back} }}
""", line)


class One:
    def __init__(self, file, tokens, memories, same):
        self.file, self.tokens, self.memories, self.same = file, tokens, memories, same
        self.used = {}

    def memory_at(self, k):
        """(which mask, where its name ends), if one of these memories is written here"""
        tokens = self.tokens
        if not is_name(tokens[k]) or is_sign(tokens[k - 1], "."):
            return None
        mine = self.memories[self.file].get(str(tokens[k].text))
        if mine:
            return mine, k + 1
        if is_sign(tokens[k + 1], ".") and is_name(tokens[k + 2]) and str(tokens[k].text) in self.memories and str(tokens[k].text) != self.file:
            theirs = self.memories[str(tokens[k].text)].get(str(tokens[k + 2].text))
            if theirs:
                return theirs, k + 3
        return None

    def end_of(self, k):
        """Where this value ends: with the line, or with the } around it"""
        deep = 0
        while not (deep <= 0 and (self.tokens[k].kind in ("newline", "end") or is_sign(self.tokens[k], "}"))):
            deep += is_sign(self.tokens[k], "(") - is_sign(self.tokens[k], ")")
            k += 1
        return k

    def run(self):
        tokens, out, items, deep, k = self.tokens, [], [], 0, 0        # items: (name, mask, may it change, how deep its { is)
        ends = []                                                   # where a ) has to come: behind the value of weights.i = ...
        coming, is_memory = [], False
        while k < len(tokens):
            token = tokens[k]
            while ends and ends[-1] == k:
                ends.pop()
                out += said(")", tokens[k - 1].line)
            is_first = k == 0 or tokens[k - 1].kind == "newline" or is_sign(tokens[k - 1], "{") or is_sign(tokens[k - 1], "}")
            if deep == 0 and token.kind == "keyword" and token.text == "memory":
                is_memory = True
            if is_sign(token, "{"):
                deep += 1
                items += [(*one, deep) for one in coming]
                coming = []
            if is_sign(token, "}"):
                items = [one for one in items if one[3] < deep]
                deep -= 1
                is_memory = is_memory and deep > 0
            if is_memory:
                out.append(token)
                k += 1
                continue
            found = self.memory_at(k)
            if found and not (is_name(token) and any(token.text == one[0] for one in items) and not is_sign(tokens[found[1]], ".")):
                mask, end = found
                if is_sign(tokens[end], "."):                       # weights.i
                    call = "out_of"
                    if is_first and is_sign(tokens[end + 2], "="):
                        out += tokens[k:end + 3] + self.call("into", mask, token.line)
                        ends.append(self.end_of(end + 3))
                        k = end + 3
                        continue
                    out += self.call(call, mask, token.line) + tokens[k:end + 2] + said(")", token.line)
                    k = end + 2
                    continue
                if tokens[end].text == "as" and is_name(tokens[end + 1]):
                    changes = any(tokens[j].text == "each" for j in range(k - 1, max(k - 2, -1), -1))
                    coming.append((str(tokens[end + 1].text), mask, changes))
                    out += tokens[k:end + 2]
                    k = end + 2
                    continue
                out += tokens[k:end]
                k = end
                if not (is_sign(tokens[k], ")") and is_sign(tokens[k - 2], "(") and tokens[k - 3].text == "count" or out[-2].text in ("clear", "save", "load", "to", "remove") or tokens[k].text in ("from", "to", "where")):
                    raise CompileError(token.line, f"'{token.text}' has bits with a point, so ask for one at a time: {token.text}.i, or each {token.text} as x")
                continue
            item = next((one for one in [*items, *((*one, 0) for one in coming)] if is_name(token) and token.text == one[0] and not is_sign(tokens[k - 1], ".")), None)
            if item:
                if is_first and is_sign(tokens[k + 1], "="):
                    if not item[2]:
                        raise CompileError(token.line, f"'{token.text}' can only change in an each")
                    out += [token, tokens[k + 1]] + self.call("into", item[1], token.line)
                    ends.append(self.end_of(k + 2))
                    k += 2
                    continue
                out += self.call("out_of", item[1], token.line) + [token] + said(")", token.line)
                k += 1
                continue
            if is_first and token.text == "add" and token.kind == "keyword":
                end = self.end_of(k)                                # add x to weights
                to = next((j for j in range(end - 1, k, -1) if tokens[j].text == "to" and tokens[j].kind == "keyword"), None)
                into = self.memory_at(to + 1) if to else None
                if into:
                    out += [token] + self.call("into", into[0], token.line)
                    ends.append(to)
                    k += 1
                    continue
            out.append(token)
            k += 1
        line = tokens[-1].line
        out[-1:-1] = [t for mask in self.used for t in said("\n", line) + helpers(*mask, line)]
        return out

    def call(self, what, mask, line):
        self.used[mask] = True
        return said(f"{what}_{mask[0]}_{mask[1]}(", line)


# The second half: sums that can be counted with whole numbers

class No(Exception):
    pass


def lists_in(node):
    """Every list of statements right in this one"""
    for part in fields(node) if is_dataclass(node) else ():
        value = getattr(node, part.name)
        if part.name == "cases":
            yield from (body for _, body in value)
        elif isinstance(value, list) and value and all(is_dataclass(v) for v in value) and part.name in ("body", "otherwise"):
            yield value


def replaced(value, change):
    """The same, with change(node) for every node where that says something"""
    if isinstance(value, list):
        return [replaced(v, change) for v in value]
    if isinstance(value, tuple):
        return tuple(replaced(v, change) for v in value)
    if is_dataclass(value) and not isinstance(value, type):
        new = change(value)
        if new is not None:
            return new
        for part in fields(value):
            old = getattr(value, part.name)
            if isinstance(old, (list, tuple)) or is_dataclass(old):
                setattr(value, part.name, replaced(old, change))
    return value


def steps_of(text):
    """(whole number, how many bits behind the point) of 0.375"""
    x = float(text)
    for behind in range(21):
        if x * (1 << behind) == int(x * (1 << behind)):
            return int(x * (1 << behind)), behind
    raise No


def number(n):
    return meaning.Const(str(n), "int")


def times(value, much):
    return value if much == 1 else meaning.Binary("*", value, number(much), "int", None)


def negated(value):
    return number(-int(value.text)) if isinstance(value, meaning.Const) else meaning.Unary("-", value, "int", None)


def count_whole(module):
    for function in module.functions:
        Whole(module).look(function.body)
    return module


class Whole:
    def __init__(self, module):
        self.module, self.inserted = module, []     # inserted: every w = ... that has a w_in_steps behind it

    def look(self, body):
        for at, node in enumerate(body):
            if isinstance(node, meaning.SetLocal) and node.is_new and node.type == "float" and not node.fields and isinstance(node.value, meaning.Const):
                try:
                    self.one(body, at)
                except No:
                    pass
            for inside in lists_in(node):
                self.look(inside)

    def one(self, body, at):
        """total = 0.0, and everything behind that in the same { }"""
        birth, self.name = body[at], body[at].name
        self.known, self.sites, self.partners = {}, [], []
        first, behind = steps_of(birth.value.text)
        ends = len(body)
        for k in range(at + 1, len(body)):                          # total = total * 0.3, and from there on it is a float again
            if isinstance(body[k], meaning.SetLocal) and body[k].name == self.name:
                try:
                    self.grows(body[k], 1)
                except No:
                    ends = k
                    break
        self.known, self.sites, self.partners = {}, [], []
        self.visit(body, 1, at + 1, ends)
        if not any(many > 1 and is_small for *_, many, is_small in self.sites):
            raise No
        behind = max([behind, *(b for _, _, b, *_ in self.sites)])
        most = abs(first) << (behind - steps_of(birth.value.text)[1])
        for _, _, b, big, many, _ in self.sites:
            most += (big << (behind - b)) * many
        if most >= ROOM or behind > 20:
            raise No
        name = f"{self.name}_in_steps"
        for site, whole, b, *_ in self.sites:
            site.type, begins_again = "int", isinstance(site.value, meaning.Const)
            whole = number(int(whole.text) << (behind - b)) if begins_again else times(whole, 1 << (behind - b))
            site.value = whole if begins_again else meaning.Binary("+", meaning.Local(name, "int"), whole, "int", None)
            site.name = name
        done = {id(site) for site, *_ in self.sites}
        as_float = lambda: meaning.Binary("/", meaning.Basic("as_float", [meaning.Local(name, "int")], "float", None), meaning.Const(f"{1 << behind}.0", "float"), "float", None)
        if ends < len(body):
            body.insert(ends, meaning.SetLocal(self.name, "float", as_float(), True))
        last = body[ends] if ends < len(body) else None
        for where, node, partner in self.partners:
            if not any(one is node for one in self.inserted):
                where.insert(next(i for i, n in enumerate(where) if n is node) + 1, partner)
                self.inserted.append(node)

        def change(node):
            if id(node) in done or any(node is p for *_, p in self.partners):
                return node
            if isinstance(node, meaning.Local) and node.name == self.name:
                return as_float()
        birth.name, birth.type, birth.value = name, "int", number(first << (behind - steps_of(birth.value.text)[1]))
        ends = next(i for i, n in enumerate(body) if n is last) if last else len(body)
        body[at + 1:ends] = replaced(body[at + 1:ends], change)

    def visit(self, body, many, begins=0, ends=None):
        """How often is each of these done, and does total only grow by steps that we know?"""
        for node in body[begins:ends]:
            if isinstance(node, meaning.SetLocal) and not node.fields:
                if node.name == self.name:
                    self.grows(node, many)
                elif node.is_new and node.type == "float":
                    try:                                            # w = weights.a, and that can be part of a sum later
                        whole, behind, most, is_small = self.whole(node.value)
                        self.known[node.name] = [meaning.Local(f"{node.name}_in_steps", "int"), behind, most, is_small, (body, node, whole)]
                    except No:
                        self.known.pop(node.name, None)
                else:
                    self.known.pop(node.name, None)
                continue
            inner = many
            if isinstance(node, meaning.CountUp):
                try:
                    inner = None if many is None else many * max(0, int(node.last.text) - int(node.first.text) + (not node.is_below))
                except (AttributeError, ValueError):
                    inner = None
            elif not isinstance(node, meaning.Choose):
                inner = None                                        # nobody knows how often
            for part in lists_in(node):
                kept = dict(self.known)
                for changed in find_sets(part):
                    self.known.pop(changed, None)                   # it can come back to the beginning with another one in it
                self.visit(part, inner)
                self.known = kept
                for changed in find_sets(part):
                    self.known.pop(changed, None)

    def grows(self, node, many):
        parts, value = [], node.value
        if isinstance(value, meaning.Const):
            n, behind = steps_of(value.text)
            self.sites.append((node, number(n), behind, abs(n), 1, False))
            return
        while isinstance(value, meaning.Binary) and value.op in "+-" and value.type == "float":
            if value.op == "+" and isinstance(value.right, meaning.Local) and value.right.name == self.name:
                parts.append(("+", value.left))
                value = value.right
                break
            parts.append((value.op, value.right))
            value = value.left
        if not (isinstance(value, meaning.Local) and value.name == self.name) or not parts or many is None:
            raise No
        wholes = [(sign, *self.whole(part)) for sign, part in reversed(parts)]
        behind = max(b for _, _, b, *_ in wholes)
        out = None
        for sign, whole, b, _, _ in wholes:
            whole = times(whole, 1 << (behind - b))
            out = (whole if sign == "+" else negated(whole)) if out is None else meaning.Binary(sign, out, whole, "int", None)
        self.sites.append((node, out, behind, sum(most << (behind - b) for _, _, b, most, _ in wholes), many, any(small for *_, small in wholes)))

    def whole(self, node):
        """(the same as a whole number of steps, bits behind the point, the most it can be, is there one from memory in it)"""
        if isinstance(node, meaning.Const) and node.type == "float":
            n, behind = steps_of(node.text)
            out = number(n), behind, abs(n), False
        elif isinstance(node, meaning.Local) and node.name in self.known:
            local, behind, most, is_small, (body, birth, whole) = self.known[node.name]
            if not any(one is birth for _, one, _ in self.partners):
                self.partners.append((body, birth, meaning.SetLocal(local.name, "int", whole, True)))
            out = local, behind, most, is_small
        elif isinstance(node, meaning.Call) and "out_of_" in node.name and len(node.args) == 1 and node.name.split("out_of_")[-1].replace("_", "").isdigit():
            many, before = map(int, node.name.split("out_of_")[-1].split("_"))
            half, one = 1 << (many - 1), node.args[0]
            if many <= 8:
                one = meaning.Basic("byte_as_int", [one], "int", None)
                if many < 8:
                    one = meaning.Basic("both_bits", [one, number(half * 2 - 1)], "int", None)
                one = meaning.Binary("-", meaning.Basic("different_bits", [one, number(half)], "int", None), number(half), "int", None)
            out = one, many - before, half, True
        elif isinstance(node, meaning.Basic) and node.name == "as_float" and isinstance(node.args[0], meaning.Basic) and node.args[0].name == "byte_as_int":
            out = node.args[0], 0, 255, True
        elif isinstance(node, meaning.Unary) and node.op == "-":
            whole, behind, most, is_small = self.whole(node.value)
            out = negated(whole), behind, most, is_small
        elif isinstance(node, meaning.Binary) and node.type == "float" and node.op in "+-*":
            (left, a, big, one), (right, b, wide, two) = self.whole(node.left), self.whole(node.right)
            if node.op == "*":
                out = meaning.Binary("*", left, right, "int", None), a + b, big * wide, one or two
            else:
                behind = max(a, b)
                out = meaning.Binary(node.op, times(left, 1 << (behind - a)), times(right, 1 << (behind - b)), "int", None), behind, (big << (behind - a)) + (wide << (behind - b)), one or two
        elif isinstance(node, meaning.Binary) and node.op == "/" and isinstance(node.right, meaning.Const) and float(node.right.text) >= 1 and float(node.right.text).hex().startswith("0x1.0000000000000p"):
            whole, behind, most, is_small = self.whole(node.left)
            out = whole, behind + int(float(node.right.text)).bit_length() - 1, most, is_small
        else:
            raise No
        if out[2] >= ROOM or out[1] > 20:
            raise No
        return out


def find_sets(body):
    for node in body:
        if isinstance(node, meaning.SetLocal):
            yield node.name
        for part in lists_in(node):
            yield from find_sets(part)
