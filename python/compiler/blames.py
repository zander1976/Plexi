"""Step 1a, before slopes.py: how much does one number change, for each number of a memory?   The backward pass of a network, written by the compiler.

    to_first.matters = d mistake / d to_first.is after think()

think() works out mistake (one float in memory) from to_first.is and from everything else, through `each`, `in order`, `count` and functions. This line runs think()
once, and then fills to_first.matters with how much mistake changes if that weight changes a little: for every weight at once. Lines like it right behind each other,
with the same mistake and the same think(), share that one run. Others call this the backward pass, or reverse mode automatic differentiation.

Words in, words out. Next to think() comes a function blame_of_1() that is ordinary Plexi:

    1. what think() does, again, so that memory has the forward values. Variables get a number for every new value: total_v3, so that every value stays there
    2. one blame for everything that was worked out: a float memory next to each memory that think() writes (back_first_out), and b_total_v3 for a variable
    3. then the same steps backwards. For a = b * c: b gets the blame of a times c, and c gets it times b. For `when total < 0 { total = 0 }` what was cut off
       gets nothing. A function of ours, like bent(total), sends blame through its slope: bent'(total), which slopes.py then writes
    4. each row of an `each` is worked out again, alone, and sends its blame to all that it read. Two rows may send to the same weight, so this is written one row
       after the other. pulls.py then turns it around where it can see that it is right: every weight adds up what its rows send, in the same order as before, as an
       `each` on all cores or the GPU. Where it cannot see that, it stays one row after the other, on one core

What it cannot follow, it says, and does not guess: a `choose`, a loop that does more than add up, the biggest of a row, vec3 in between, and a function of ours
that reads a weight itself (reads_blamed). selfhost/blames.plexi does the same in Plexi."""
import re
from dataclasses import dataclass, field

from .errors import CompileError
from .lexer import Token
from .pulls import MARK, turn_around
from .slopes import functions_of, said

SMOOTH = ("float",)
INTS = {"as_int", "rest", "count", "shifted", "both_bits", "different_bits", "bit", "as_bits"}
FLOATS = {"as_float", "luck", "root", "from_bits"}
COMPARE = ("<", "<=", ">", ">=", "==", "!=", "has")
LEVELS = [["or"], ["and"], list(COMPARE), ["+", "-"], ["*", "/"]]


def is_name(token):
    return token.kind in ("name", "keyword")


def is_sign(token, text):
    return token.kind == "symbol" and token.text == text


def is_without_slope(tokens, at):
    """`without slope x`: the value of x, and the way back stops there. ("un", "still", x), which never moves"""
    return tokens[at].kind == "keyword" and tokens[at].text == "without" and at + 1 < len(tokens) and tokens[at + 1].text == "slope"


# A small reader of what the forward function says

@dataclass
class Assign:
    path: list
    value: object
    line: int


@dataclass
class When:
    test: object
    body: list
    line: int


@dataclass
class Count:
    name: str
    first: object           # count j below N: first is None
    last: object
    is_below: bool
    body: list
    line: int


@dataclass
class Rows:                 # each, or in order
    is_each: bool
    memory: str
    item: str
    place: str
    where: object
    body: list
    line: int


@dataclass
class Call:
    name: str
    line: int
    args: list = field(default_factory=list)       # block(l): what it is given, put in its place with its names (helper_of)


class Reader:
    def __init__(self, tokens, at, end):
        self.tokens, self.at, self.end = tokens, at, end

    def now(self, ahead=0):
        return self.tokens[self.at + ahead]

    def text(self, ahead=0):
        return str(self.now(ahead).text)

    def skip_lines(self):
        while self.at < self.end and self.now().kind == "newline":
            self.at += 1

    def block(self):
        """From behind a { up to its }"""
        out = []
        while True:
            self.skip_lines()
            if self.at >= self.end:
                return out
            if is_sign(self.now(), "}"):
                self.at += 1
                return out
            out.append(self.statement())

    def expect(self, text):
        if self.text() != text:
            raise CompileError(self.now().line, f"a function that is learned from cannot have '{self.text()}' here, it expected '{text}'")
        self.at += 1

    def statement(self):
        token, line = self.now(), self.now().line
        word = self.text()
        if word == "each" or word == "in" and self.text(1) == "order":
            is_each = word == "each"
            self.at += 1 if is_each else 2
            memory = self.text()
            self.at += 1
            item = place = where = None
            if self.text() == "as":
                item = self.text(1)
                self.at += 2
            if self.text() == "at":
                place = self.text(1)
                self.at += 2
            if self.text() == "where":
                self.at += 1
                where = self.expression()
            self.expect("{")
            return Rows(is_each, memory, item, place, where, self.block(), line)
        if word == "when":
            self.at += 1
            test = self.expression()
            self.expect("{")
            return When(test, self.block(), line)
        if word == "count":
            name = self.text(1)
            self.at += 2
            first = None
            is_below = self.text() == "below"
            if is_below:
                self.at += 1
            else:
                self.expect("from")
                first = self.expression()
                self.expect("to")
            last = self.expression()
            self.expect("{")
            return Count(name, first, last, is_below, self.block(), line)
        if is_name(token) and is_sign(self.now(1), "(") and is_sign(self.now(2), ")"):
            self.at += 3
            return Call(word, line)
        if is_name(token) and is_sign(self.now(1), "("):
            self.at += 2
            args = [self.expression()]
            while is_sign(self.now(), ","):
                self.at += 1
                args.append(self.expression())
            self.expect(")")
            return Call(word, line, args)
        if is_name(token) and (is_sign(self.now(1), "=") or is_sign(self.now(1), ".")):
            path = self.path()
            if self.text() == "=":
                self.at += 1
                return Assign(path, self.expression(), line)
        raise CompileError(line, f"a function that is learned from cannot do '{word}' yet. It can do each, in order, count, when, x = ..., and call another one of this file")

    def path(self):
        out = [self.text()]
        self.at += 1
        while is_sign(self.now(), ".") and (is_name(self.now(1)) or self.now(1).kind == "int"):
            out.append(self.text(1))
            self.at += 2
        return out

    def expression(self, level=0):
        if level == len(LEVELS):
            return self.unary()
        left = self.expression(level + 1)
        while self.now().kind in ("symbol", "keyword") and self.text() in LEVELS[level]:
            op = self.text()
            self.at += 1
            left = ("bin", op, left, self.expression(level + 1))
        return left

    def unary(self):
        if is_sign(self.now(), "-"):
            self.at += 1
            return ("un", "-", self.unary())
        if self.text() == "not" and self.now().kind == "keyword":
            self.at += 1
            return ("un", "not", self.unary())
        if is_without_slope(self.tokens, self.at):
            self.at += 2
            return ("un", "still", self.unary())
        return self.atom()

    def atom(self):
        token = self.now()
        self.at += 1
        if token.kind in ("int", "float"):
            return ("num", str(token.text), "float" if token.kind == "float" else "int")
        if is_sign(token, "("):
            inside = self.expression()
            self.expect(")")
            return inside
        if is_name(token):
            self.at -= 1
            path = self.path()
            if is_sign(self.now(), "("):
                self.at += 1
                args = []
                while not is_sign(self.now(), ")"):
                    if args:
                        self.expect(",")
                    args.append(self.expression())
                self.at += 1
                return ("call", path, args)
            return ("path", path)
        raise CompileError(token.line, f"a function that is learned from cannot have '{token.text}' in a value yet")


def matching_paren(tokens, opens):
    deep = 0
    for k in range(opens, len(tokens)):
        deep += is_sign(tokens[k], "(") - is_sign(tokens[k], ")")
        if deep == 0:
            return k
    raise CompileError(tokens[opens].line, "this ( has no )")


def matching(tokens, opens):
    deep = 0
    for k in range(opens, len(tokens)):
        deep += is_sign(tokens[k], "{") - is_sign(tokens[k], "}")
        if deep == 0:
            return k
    raise CompileError(tokens[opens].line, "this { has no }")


def memories_of(tokens):
    """{name: (how many, or None for one, its type)}, {constant: its type}, and {name: its sizes}: cells = 20 by 30 cell is [20, 30]"""
    out, constants, sizes_of, deep, inside = {}, {}, {}, 0, False
    for k, token in enumerate(tokens):
        if is_sign(token, "{") or is_sign(token, "}"):
            deep += 1 if token.text == "{" else -1
            inside = inside and deep > 0
        elif deep == 0 and token.kind == "keyword" and token.text == "memory":
            inside = True
        elif deep == 0 and token.kind == "keyword" and token.text == "constant" and k + 3 < len(tokens):
            value = tokens[k + 3]
            constants[str(tokens[k + 1].text)] = "float" if value.kind == "float" else "int" if value.kind == "int" else "bool" if value.text in ("true", "false") else "?"
        elif inside and deep == 1 and is_name(token) and is_sign(tokens[k + 1], "=") and (tokens[k - 1].kind == "newline" or is_sign(tokens[k - 1], "{")):
            j = k + 2
            if tokens[j].text in ("room", "inbox"):
                j += 2
            if tokens[j].kind == "int":
                many, sizes = int(tokens[j].text), [int(tokens[j].text)]
                while tokens[j + 1].text == "by" and tokens[j + 2].kind == "int":     # cells = 20 by 30 cell
                    j += 2
                    sizes.append(int(tokens[j].text))
                    many *= sizes[-1]
                out[str(token.text)] = (many, str(tokens[j + 1].text))
                sizes_of[str(token.text)] = sizes
            elif is_name(tokens[j]):
                out[str(token.text)] = (None, str(tokens[j].text))
    return out, constants, sizes_of


def gpu_memories(tokens):
    """The memories of a file that say `on gpu`"""
    out, k = set(), 0
    while k < len(tokens):
        if is_name(tokens[k]) and k + 1 < len(tokens) and is_sign(tokens[k + 1], "=") and (k == 0 or tokens[k - 1].kind == "newline"):
            j = k + 2
            while j + 1 < len(tokens) and tokens[j].kind != "newline":
                if tokens[j].text == "on" and tokens[j + 1].text == "gpu":
                    out.add(str(tokens[k].text))
                j += 1
            k = j
        k += 1
    return out


# Writing it backwards

@dataclass
class Scope:
    names: dict = field(default_factory=dict)       # variable -> what it is called now
    row: object = None                              # (memory, place, item, fields) of the rows we are in


class Blames:
    def __init__(self, files, layouts):
        self.files, self.layouts = files, layouts
        self.known = {}
        for file, tokens in files.items():
            functions_of(file, tokens, self.known)
        self.memory, self.constants = {}, {}
        self.values, self.on_gpu, self.sizes = {}, {}, {}
        for file, tokens in files.items():
            self.on_gpu[file] = gpu_memories(tokens)
            self.memory[file], self.constants[file], self.sizes[file] = memories_of(tokens)
            self.values[file] = {str(tokens[k + 1].text): int(tokens[k + 3].text) for k in range(len(tokens) - 3)
                                 if tokens[k].kind == "keyword" and tokens[k].text == "constant" and tokens[k + 2].text == "=" and tokens[k + 3].kind == "int"
                                 and (k + 4 >= len(tokens) or tokens[k + 4].kind == "newline")}
        self.made = 0
        self.declared = set()                       # (file, back_...) already in a memory: a second blame_of_ shares it

    # what things are

    def fields_of(self, memory):
        return self.layouts.get(self.memory[self.file][memory][1], {}) if memory in self.memory[self.file] else {}

    def path_of(self, segs, scope):
        """(the same, as it is called now, what it is: local / mem / other, (memory, field) or None, its type)"""
        first, rest = segs[0], list(segs[1:])
        rename = lambda parts: [scope.names[p][0] if p in scope.names else p for p in parts]
        is_row = scope.row and (first == scope.row[2] or first in scope.row[3] and first not in scope.names)
        self.own_place = None
        if is_row:
            memory, place, item, fields = scope.row
            segs = [memory, *self.row_parts(memory, place)] + (rest if first == item else [first] + rest)
            first, rest = segs[0], segs[1:]
            self.own_place = place
        if first in scope.names:
            name, kind = scope.names[first]
            if rest:
                kind = "float" if kind in ("vec3", "vec4") else self.layouts.get(kind, {}).get(rest[0], "?")
            return [name] + rename(rest), "local", None, kind
        mine = self.memory[self.file]
        if first in mine:
            many, kind = mine[first]
            rest = rename(rest)
            n = 0 if many is None else len(self.sizes[self.file].get(first, [0]))
            index, fields = rest[:n], rest[n:]
            self.numbers = n
            if len(index) < n:
                raise CompileError(self.line, f"'{first}' has many, so it needs a row here: {first}.{'.'.join('ijklmn'[:n])}")
            name = None
            for f in fields:
                name = f if name is None else name
                kind = self.layouts.get(kind, {}).get(f, "float" if kind in ("vec3", "vec4") else "?")
            key = (first, fields[0] if fields else None) if len(fields) <= 1 and kind == "float" else None
            return [first] + rest, "mem", key, kind
        if first in self.constants[self.file]:
            return segs, "other", None, self.constants[self.file][first]
        if first in self.files and rest and rest[0] in self.constants[first]:
            return segs, "other", None, self.constants[first][rest[0]]
        return [first] + rename(rest), "other", None, "?"

    def kind_of(self, node, scope):
        kind = node[0]
        if kind == "num":
            return node[2]
        if kind == "path":
            return self.path_of(node[1], scope)[3]
        if kind == "un":
            return "bool" if node[1] == "not" else self.kind_of(node[2], scope)
        if kind == "bin":
            if node[1] in COMPARE or node[1] in ("and", "or"):
                return "bool"
            a, b = self.kind_of(node[2], scope), self.kind_of(node[3], scope)
            return "float" if "float" in (a, b) else a if a == b else "vec3" if "vec3" in (a, b) else a
        name = ".".join(node[1])
        if name in INTS:
            return "int"
        if name in FLOATS:
            return "float"
        if name in ("vec3", "vec4"):
            return name
        f = self.function(node[1])
        return f.returns if f else "?"

    def function(self, path):
        home, name = (path[0], path[1]) if len(path) == 2 else (self.file, path[0])
        return self.known.get((home, name))

    def text(self, node, scope):
        kind = node[0]
        if kind == "num":
            return node[1]
        if kind == "path":
            return ".".join(self.path_of(node[1], scope)[0])
        if kind == "un":
            sign = {"not": "not ", "still": ""}.get(node[1], "-")
            return f"({sign}{self.text(node[2], scope)})"
        if kind == "bin":
            return f"({self.text(node[2], scope)} {node[1]} {self.text(node[3], scope)})"
        return f"{'.'.join(node[1])}({', '.join(self.text(a, scope) for a in node[2])})"

    # what changes

    def moves(self, node, scope):
        kind = node[0]
        if kind == "path":
            segs, what, key, of = self.path_of(node[1], scope)
            return what == "local" and of == "float" or what == "mem" and key in self.blames
        if kind == "un":
            return node[1] == "-" and self.moves(node[2], scope)
        if kind == "bin":
            return node[1] in "+-*/" and (self.moves(node[2], scope) or self.moves(node[3], scope))
        if kind == "call":
            name = ".".join(node[1])
            home, short = (node[1][0], node[1][1]) if len(node[1]) == 2 else (self.file, node[1][0])
            reads = self.reads_blamed(home, short)
            if reads:
                raise CompileError(self.line, f"'{name}' reads {reads} itself, and the blame cannot go into a function yet. Write that part in think(), "
                                              f"or give it what it needs as a number")
            return name not in INTS and name not in ("luck", "from_bits", "zero_of_sum") and any(self.moves(a, scope) for a in node[2])      # as_float of a float is the same number
        return False

    def reads_key(self, node, key, scope):
        """Does this value read the memory of key: the row's own field, in g = g + x"""
        if node[0] == "path":
            return self.path_of(node[1], scope)[2] == key
        if node[0] in ("bin", "un"):
            return any(self.reads_key(n, key, scope) for n in node[2:] if isinstance(n, tuple))
        return node[0] == "call" and any(self.reads_key(n, key, scope) for n in node[2])

    def reads_blamed(self, home, name, seen=()):
        """A memory that the blame goes into, if this function of ours, or one it calls, looks at it. Else None"""
        f = self.known.get((home, name))
        if not f or (home, name) in seen:
            return None
        blamed = {memory for memory, _ in self.blames} if home == self.file else set()
        tokens = f.tokens
        for k in range(f.opens, f.closes):
            t = tokens[k]
            if not is_name(t) or is_sign(tokens[k - 1], "."):
                continue
            if is_sign(tokens[k + 1], ".") and is_name(tokens[k + 2]) and (t.text, tokens[k + 2].text) in self.known:
                found = self.reads_blamed(t.text, tokens[k + 2].text, (*seen, (home, name)))
            elif is_sign(tokens[k + 1], ".") and t.text == self.file and tokens[k + 2].text in {memory for memory, _ in self.blames}:
                found = f"{t.text}.{tokens[k + 2].text}"
            elif is_sign(tokens[k + 1], "("):
                found = self.reads_blamed(home, t.text, (*seen, (home, name)))
            else:
                found = t.text if t.text in blamed else None
            if found:
                return found
        return None

    def blame_of(self, node, scope):
        """Where the blame of this goes, or None"""
        segs, what, key, of = self.path_of(node[1], scope)
        if what == "local" and of == "float" and len(segs) == 1:
            return f"b_{segs[0]}"
        if what == "local" and of == "float":
            raise CompileError(self.line, f"'{'.'.join(node[1])}' is a part of something, and the blame of that is not known yet")
        if what == "mem" and key in self.blames:
            memory, place = self.blames[key]
            index = [self.own_place] if self.own_place else segs[1:1 + self.numbers]
            if len(index) > 1 and len(self.sizes[self.file].get(memory, [])) != len(index):
                index = [self.flat(segs[0], index)]                     # back_pool = 400 float has one number in a row
            return ".".join([memory, *index, *([place] if place else [])])
        return None

    def row_parts(self, memory, place):
        """Row i of outs = 4 by 2 float is outs.(i / 2).(rest(i, 2))"""
        shape = self.sizes[self.file].get(memory, [0])
        if len(shape) < 2:
            return [place]
        parts, step = [], 1
        for size in shape[1:]:
            step *= size
        for n, size in enumerate(shape):
            parts.append(f"({place} / {step})" if n == 0 else f"(rest({place}, {size}))" if n == len(shape) - 1 else f"(rest({place} / {step}, {size}))")
            step //= shape[n + 1] if n + 1 < len(shape) else 1
        return parts

    def flat(self, memory, index):
        """pool.k.c.y.x as one number: ((((((k * 4) + c) * 10) + y) * 10) + x)"""
        text = index[0]
        for size, one in zip(self.sizes[self.file][memory][1:], index[1:]):
            text = f"(({text} * {size}) + {one})"
        return text

    def temp(self, value, out):
        if all(c.isalnum() or c in "_." for c in value):
            return value
        self.made += 1
        name = f"d_{self.made}"
        out.append(f"{name} = {value}")
        return name

    def back(self, node, blame, scope, out):
        """Send this much blame to everything in node"""
        if not self.moves(node, scope):
            return
        kind = node[0]
        if kind == "path":
            to = self.blame_of(node, scope)
            if to:
                out.append(f"{to} = {to} + {blame}")
            return
        if kind == "un":
            self.back(node[2], self.temp(f"(0 - {blame})", out), scope, out)
            return
        if kind == "bin" and node[1] == "-" and not self.moves(node[3], scope):
            self.back(node[2], blame, scope, out)
            return
        if kind == "bin":
            op, a, b = node[1:]
            if op == "+":
                self.back(a, blame, scope, out)
                self.back(b, blame, scope, out)
            elif op == "-":
                self.back(a, blame, scope, out)
                self.back(b, self.temp(f"(0 - {blame})", out), scope, out)
            elif op == "*":
                if self.moves(a, scope):
                    self.back(a, self.temp(f"{blame} * {self.text(b, scope)}", out), scope, out)
                if self.moves(b, scope):
                    self.back(b, self.temp(f"{self.text(a, scope)} * {blame}", out), scope, out)
            elif op == "/":
                if self.moves(a, scope):
                    self.back(a, self.temp(f"{blame} / {self.text(b, scope)}", out), scope, out)
                if self.moves(b, scope):
                    self.back(b, self.temp(f"(0 - {blame} * {self.text(a, scope)} / ({self.text(b, scope)} * {self.text(b, scope)}))", out), scope, out)
            return
        name, args = ".".join(node[1]), node[2]
        if name == "root":
            self.back(args[0], self.temp(f"{blame} / (2 * {self.text(node, scope)})", out), scope, out)
            return
        if name == "as_float":
            self.back(args[0], blame, scope, out)
            return
        f = self.function(node[1])
        if not f:
            raise CompileError(self.line, f"the blame cannot go through '{name}' yet")
        smooth = [p for p, kind, many in f.params if kind in SMOOTH and not many]
        for (param, kind, _), arg in zip(f.params, args):
            if self.moves(arg, scope):
                if kind not in SMOOTH:
                    raise CompileError(self.line, f"'{name}' gets a {kind} here, and the blame of that is not known yet")
                by = "" if len(smooth) == 1 else param
                inside = ", ".join(self.text(a, scope) for a in args)
                self.back(arg, self.temp(f"{blame} * {name}'{by}({inside})", out), scope, out)

    # forward again, and back

    def version(self, name, kind, scope, decls):
        if kind == "int" and scope.names.get(name, (0, ""))[1] == "float":
            kind = "float"
        self.made += 1
        new = f"{name}_v{self.made}"
        scope.names[name] = (new, kind)
        zero = {"float": "0.0", "int": "0", "bool": "false", "vec3": "vec3(0, 0, 0)"}.get(kind)
        if zero is None:
            raise CompileError(self.line, f"'{name}' is a {kind}, and a function that is learned from can only have int, float, bool and vec3 in between yet")
        decls.append(f"{new} = {zero}")
        if kind == "float":
            decls.append(f"b_{new} = 0.0")
        return new

    def is_own_write(self, path, scope):
        if not scope.row:
            return False
        memory, place, item, fields = scope.row
        return path[0] == item or path[0] in fields and path[0] not in scope.names

    def own_key(self, path, scope):
        memory, place, item, fields = scope.row
        part = path[1:] if path[0] == item else path
        return (memory, part[0] if part else None)

    def adds_up(self, node, name):
        """total = total + x, or total - x: then (sign, x)"""
        if node[0] == "bin" and node[1] in "+-" and node[2] != ("path", [name]) and not self.mentions(node[3], name):
            inner = self.adds_up(node[2], name)          # total + a - b
            if inner:
                sign, value = inner
                return "+", ("bin", node[1], value if sign == "+" else ("un", "-", value), node[3])
        if node[0] == "bin" and node[1] in "+-" and node[2] == ("path", [name]) and not self.mentions(node[3], name):
            return node[1], node[3]
        if node[0] == "bin" and node[1] == "+" and node[3] == ("path", [name]) and not self.mentions(node[2], name):
            return "+", node[2]
        return None

    def mentions(self, node, name):
        if node[0] == "path":
            return node[1][0] == name
        return any(self.mentions(n, name) for n in (node[2:] if node[0] in ("bin", "un") else node[2] if node[0] == "call" else []) if isinstance(n, tuple))

    def forward(self, body, scope, decls, out, notes, sums=(), skip=(), write_own=False):
        """Do it again. Every new value gets a new name. In notes is what the way back needs to know"""
        for one in body:
            self.line = one.line
            if isinstance(one, Assign):
                name = one.path[0]
                if name in sums and len(one.path) == 1:
                    sign, value = self.adds_up(one.value, name) or (None, None)
                    if sign is None:
                        raise CompileError(one.line, f"in a loop '{name}' can only be added up, like {name} = {name} + x, to be learned from")
                    notes.append(("sum", name, scope.names[name][0], sign, value, dict(scope.names)))
                    if name not in skip:
                        out.append(f"{scope.names[name][0]} = {scope.names[name][0]} {sign} {self.text(value, scope)}")
                    continue
                if self.is_own_write(one.path, scope):
                    notes.append(("own", self.own_key(one.path, scope), one.value, dict(scope.names)))
                    if write_own:
                        out.append(f"{'.'.join(one.path)} = {self.text(one.value, scope)}")
                    continue
                segs, what, key, kind = self.path_of(one.path, scope) if one.path[0] in scope.names or one.path[0] in self.memory[self.file] else (one.path, "new", None, None)
                if what == "mem":
                    if key != (self.loss, None):
                        raise CompileError(one.line, f"only '{self.loss}' can be written here, and the rows of an each. '{one.path[0]}' is not yet")
                    notes.append(("loss", one.value, dict(scope.names)))
                    out.append(f"{'.'.join(segs)} = {self.text(one.value, scope)}")
                    continue
                if len(one.path) > 1:
                    raise CompileError(one.line, "a part of a variable cannot change in a function that is learned from yet")
                value = self.text(one.value, scope)
                before = dict(scope.names)                  # total = total + x: the blame of x goes to the total before
                new = self.version(name, self.kind_of(one.value, scope), scope, decls)
                out.append(f"{new} = {value}")
                notes.append(("set", new, one.value, before, scope.names[name][1]))
            elif isinstance(one, When):
                self.made += 1
                flag = f"took_{self.made}"
                decls.append(f"{flag} = false")
                out.append(f"{flag} = {self.text(one.test, scope)}")
                changed = sorted({a.path[0] for a in walk(one.body) if isinstance(a, Assign) and len(a.path) == 1 and a.path[0] in scope.names and a.path[0] not in sums})
                before = dict(scope.names)
                merged = {}
                for name in changed:
                    merged[name] = self.version(name, before[name][1], scope, decls)
                    out.append(f"{merged[name]} = {before[name][0]}")
                inner_scope = Scope(dict(before), scope.row)
                inner, inner_notes = [], []
                self.forward(one.body, inner_scope, decls, inner, inner_notes, sums, skip, write_own)
                for name in changed:
                    inner.append(f"{merged[name]} = {inner_scope.names[name][0]}")
                out.append(f"when {flag} {{")
                out += inner
                out.append("}")
                for name, (new, kind) in inner_scope.names.items():
                    if name not in before and name not in changed:
                        scope.names[name] = (new, kind)          # made in there: not to be seen after it, but nobody writes that
                notes.append(("when", flag, inner_notes, {n: (before[n][0], merged[n], inner_scope.names[n][0]) for n in changed}))
            elif isinstance(one, Count):
                head = self.count_head(one, scope)
                ahead = dict(scope.names)                # where the count begins and stops, as they were before it
                outer = [a.path[0] for a in walk(one.body) if isinstance(a, Assign) and len(a.path) == 1 and a.path[0] in scope.names]
                adds = {}
                for name in dict.fromkeys(outer):
                    if name in sums:
                        continue
                    old = scope.names[name][0]
                    adds[name] = (old, self.version(name, scope.names[name][1], scope, decls))
                    out.append(f"{adds[name][1]} = {old}")
                notes.append(("count", one, head, adds, dict(scope.names), sums, ahead))
                inner_scope = Scope(dict(scope.names), scope.row)
                inner_scope.names[one.name] = (one.name, "int")
                inner_decls, inner = [], []
                self.forward(one.body, inner_scope, inner_decls, inner, [], tuple(sums) + tuple(adds), skip, write_own)
                out.append(head + " {")
                out += inner_decls + inner
                out.append("}")
            elif isinstance(one, Rows):
                if scope.row:
                    raise CompileError(one.line, "an each in an each cannot be learned from yet")
                self.rows_forward(one, scope, decls, out, notes)
            else:
                raise CompileError(one.line, "only a function of this file can be called here")

    def count_head(self, one, scope):
        if one.is_below:
            return f"count {one.name} below {self.text(one.last, scope)}"
        return f"count {one.name} from {self.text(one.first, scope)} to {self.text(one.last, scope)}"

    def rows_forward(self, one, scope, decls, out, notes):
        mine = self.memory[self.file].get(one.memory)
        if not mine or mine[0] is None:
            raise CompileError(one.line, f"'{one.memory}' should be a memory of this file with many in it")
        place = one.place or "b_row"
        item = one.item or "b_item"
        row = (one.memory, place, item, set(self.fields_of(one.memory)))
        outer = [a.path[0] for a in walk(one.body) if isinstance(a, Assign) and len(a.path) == 1 and a.path[0] in scope.names]
        if one.is_each and outer:
            raise CompileError(one.line, f"an each cannot change '{outer[0]}', only its own row")
        adds = {}
        for name in dict.fromkeys(outer):
            adds[name] = (scope.names[name][0], self.version(name, scope.names[name][1], scope, decls))
            out.append(f"{adds[name][1]} = {adds[name][0]}")
        for a in walk(one.body):
            if isinstance(a, Assign) and one.is_each and (a.path[0] == item or a.path[0] in row[3]):
                key = (one.memory, a.path[1] if a.path[0] == item and len(a.path) > 1 else None if a.path[0] == item else a.path[0])
                self.written.add(key)
        notes.append(("rows", one, row, adds, dict(scope.names)))
        inner_scope = Scope(dict(scope.names), row)
        inner_scope.names[place] = (place, "int")
        test = f"when {self.text(one.where, inner_scope)} {{" if one.where else None
        inner_decls, inner = [], []
        self.forward(one.body, inner_scope, inner_decls, inner, [], tuple(adds), (), True)
        if one.is_each:          # as it was written, on all cores or the GPU
            out.append(f"each {one.memory} as {item} at {place}" + (f" where {self.text(one.where, Scope(dict(scope.names), row))}" if one.where else "") + " {")
            # In an each a field is written without its row
            out += inner_decls + [line_of_own(l, row, self.row_parts(one.memory, place)) for l in inner]
            out.append("}")
        else:
            out.append(f"count {place} below count({one.memory}) {{")
            out += [test] if test else []
            out += inner_decls + inner
            out += ["}"] if test else []
            out.append("}")

    def backward(self, notes, scope, out):
        for note in reversed(notes):
            kind = note[0]
            if kind == "set":
                _, new, value, names, kind = note
                if kind == "float":
                    self.back(value, f"b_{new}", Scope(names, scope.row), out)
            elif kind == "loss":
                self.back(note[1], "b_loss", Scope(note[2], scope.row), out)
            elif kind == "own":
                _, key, value, names = note
                if key in self.blames:
                    memory, place = self.blames[key]
                    row = scope.row
                    to = ".".join([memory, row[1], *([place] if place else [])])
                    blame = to
                    if self.reads_key(value, key, Scope(names, row)):       # g = g + x: the g before gets the blame of the new g through x, and not twice
                        self.made += 1
                        blame = f"d_{self.made}"
                        out += [f"{blame} = {to}", f"{to} = 0.0"]
                    self.back(value, blame, Scope(names, row), out)
            elif kind == "sum":
                _, name, total, sign, value, names = note
                blame = f"b_{total}" if sign == "+" else self.temp(f"(0 - b_{total})", out)
                self.back(value, blame, Scope(names, scope.row), out)
            elif kind == "when":
                _, flag, inner_notes, changed = note
                out.append(f"when {flag} {{")
                for name, (old, merged, last) in changed.items():
                    out.append(f"b_{last} = b_{last} + b_{merged}")
                self.backward(inner_notes, scope, out)
                out.append("}")
                if changed:
                    out.append(f"when not {flag} {{")
                    for name, (old, merged, last) in changed.items():
                        out.append(f"b_{old} = b_{old} + b_{merged}")
                    out.append("}")
            elif kind == "count":
                _, one, head, adds, names, sums, ahead = note
                inner_scope = Scope(dict(names), scope.row)
                inner_scope.names[one.name] = (one.name, "int")
                # A step that writes rows may be read by the next step (layer after layer): then the way back goes from the last step to the first
                backwards = any(isinstance(a, Rows) for a in walk(one.body))
                if backwards:
                    self.made += 1
                    step, at = f"{one.name}_v{self.made}", f"b_step_{self.made}"
                    inner_scope.names[one.name] = (step, "int")
                    last = self.text(one.last, Scope(ahead, scope.row))
                    if one.is_below:
                        head, first_line = f"count {at} below {last}", f"{step} = {last} - 1 - {at}"
                    else:
                        first = self.text(one.first, Scope(ahead, scope.row))
                        head, first_line = f"count {at} below {last} - {first} + 1", f"{step} = {last} - {at}"
                inner_decls, inner, inner_notes = [], [], []
                self.forward(one.body, inner_scope, inner_decls, inner, inner_notes, tuple(sums) + tuple(adds), set(sums) | set(adds))
                back = []
                self.backward(inner_notes, inner_scope, back)
                out.append(head + " {")
                out += ([first_line] if backwards else []) + inner_decls + inner + back
                out.append("}")
                for name, (old, total) in adds.items():
                    out.append(f"b_{old} = b_{old} + b_{total}")
            elif kind == "rows":
                _, one, row, adds, names = note
                inner_scope = Scope(dict(names), row)
                inner_scope.names[row[1]] = (row[1], "int")
                inner_decls, inner, inner_notes = [], [], []
                self.forward(one.body, inner_scope, inner_decls, inner, inner_notes, tuple(adds), set(adds))
                back = []
                self.backward(inner_notes, inner_scope, back)
                if one.is_each:
                    out.append(MARK)                        # pulls.py may turn this around, so it goes on all cores
                out.append(f"count {row[1]} below count({one.memory}) {{")
                if one.where:
                    out.append(f"when {self.text(one.where, inner_scope)} {{")
                out += inner_decls + inner + back
                out += ["}"] if one.where else []
                out.append("}")
                for name, (old, total) in adds.items():
                    out.append(f"b_{old} = b_{old} + b_{total}")

    def plain_paths(self, body):
        """The words of a function, from behind its { to its }, where every number of a row of memory is one name or number: in pool.k.c.(y + dy).(x + dx)
        and xs.(k + 1), what is in ( ) gets a name of its own, the line before: b_ix1 = (y + dy), and then pool.k.c.b_ix1.b_ix2.
        each conv as c at k, y, x { } is each conv as c at b_at2 { }, with k = b_at2 / 100, y = rest(b_at2 / 10, 10) and x = rest(b_at2, 10) inside"""
        sizes = self.sizes[self.file]
        out, start, k, waiting, head = [], 0, 0, [], None             # head: where the each or in order begins that is being read
        while k < len(body):
            t = body[k]
            if t.kind == "newline" or is_sign(t, "{") or is_sign(t, "}"):
                out.append(t)
                k += 1
                if is_sign(t, "{"):
                    out += waiting
                    waiting = []
                start, head = len(out), None
                continue
            if len(out) == start and (t.text == "each" or t.text == "in" and body[k + 1].text == "order"):
                head = k
            if head is not None and t.text == "at" and k + 2 < len(body) and is_sign(body[k + 2], ","):
                memory = body[head + 1 if body[head].text == "each" else head + 2].text
                names, j = [body[k + 1].text], k + 2
                while is_sign(body[j], ",") and is_name(body[j + 1]):
                    names.append(body[j + 1].text)
                    j += 2
                shape = sizes.get(memory, [])
                if len(shape) != len(names):
                    raise CompileError(t.line, f"'{memory}' has {len(shape)} numbers in a row, so it needs as many names after at, not {len(names)}")
                self.pieces += 1
                row, line = f"b_at{self.pieces}", t.line
                out += said(f"at {row}", line)
                for n, name in enumerate(names):
                    step = 1
                    for size in shape[n + 1:]:
                        step *= size
                    value = f"{row} / {step}" if n == 0 else f"rest({row}, {shape[n]})" if n == len(names) - 1 else f"rest({row} / {step}, {shape[n]})"
                    waiting += said(f"{name} = {value}\n", line)
                k = j
                continue
            if not (is_name(t) and t.text in sizes and k + 1 < len(body) and is_sign(body[k + 1], ".") and (k == 0 or not is_sign(body[k - 1], "."))):
                out.append(t)
                k += 1
                continue
            shape, index, j = sizes[t.text], [], k + 1
            while len(index) < len(shape) and is_sign(body[j], ".") and (is_name(body[j + 1]) or body[j + 1].kind == "int" or is_sign(body[j + 1], "(")):
                if is_sign(body[j + 1], "("):
                    ends = matching_paren(body, j + 1)
                    index.append(body[j + 1:ends + 1])
                    j = ends + 1
                else:
                    index.append([body[j + 1]])
                    j += 2
            if all(len(part) == 1 for part in index):
                out.append(t)
                k += 1
                continue
            if head is not None:
                raise CompileError(t.line, "a row of memory with ( ) cannot be learned from in the head of an each yet. Say it inside")
            out.append(t)
            for part in index:
                out.append(Token("symbol", ".", t.line))
                if len(part) == 1:
                    out.append(part[0])
                    continue
                for q, one in enumerate(part):
                    if is_sign(one, "(") and q > 0 and is_sign(part[q - 1], "."):
                        raise CompileError(t.line, "a row of memory with ( ) inside the ( ) of another cannot be learned from yet. Give it a name of its own, the line before")
                self.pieces += 1
                name = f"b_ix{self.pieces}"
                more = said(f"{name} = {' '.join(str(one.text) for one in part)}\n", t.line)
                out[start:start] = more
                start += len(more)
                out.append(Token("name", name, t.line))
            k = j
        return out

    def inline(self, name, line, seen=(), args=None):
        f = self.known.get((self.file, name))
        if not f or f.returns:
            raise CompileError(line, f"'{name}' should be a function of this file that says nothing back")
        if name in seen:
            raise CompileError(line, f"'{name}' calls itself")
        plain = self.plain_paths(f.tokens[f.opens + 1:f.closes + 1])
        body = Reader(plain + f.tokens[f.closes + 1:], 0, len(plain)).block()
        return (self.helper_of(f, name, args, line) if args is not None else []) + self.inline_all(body, (*seen, name))

    def inline_all(self, body, seen):
        """Every call in these steps, also inside a count, a when or an each, put in its place"""
        out = []
        for one in body:
            if isinstance(one, Call):
                out += self.inline(one.name, one.line, seen, one.args)
                continue
            if isinstance(one, (When, Count, Rows)):
                one.body = self.inline_all(one.body, seen)
            out.append(one)
        return out

    def helper_of(self, f, name, args, line):
        """block(l) of def block(int layer): the steps begin with layer = l, so the blame goes through a helper that reads weights itself"""
        if len(args) != len(f.params):
            raise CompileError(line, f"'{name}' is given {len(args)}, and it wants {len(f.params)}")
        out = []
        for n, ((param, kind, many), arg) in enumerate(zip(f.params, args)):
            if many or kind not in ("int", "float", "bool"):
                raise CompileError(line, f"'{name}' gets a {'many ' if many else ''}{kind} here, and a function that is learned from can only be given int, float and bool yet")
            if any(self.mentions(arg, other) for other, _, _ in f.params[:n]):
                raise CompileError(line, f"what '{name}' is given names '{param}' of its own, so it cannot be put in its place. Give that a name of its own, the line before")
            out.append(Assign([param], ("call", ["as_float"], [arg]) if kind == "float" else arg, line))
        return out

    def make(self, file, lines_at, wanted, loss, function, number):
        """wanted: [(path of what is learned, path where it goes)]. Returns the words of the function"""
        self.file, self.loss, self.line = file, loss, lines_at
        if self.memory[file].get(loss, (0,))[0] is not None or self.memory[file].get(loss, (None, ""))[1] != "float":
            raise CompileError(lines_at, f"'{loss}' should be one float in memory of this file: {loss} = float")
        self.pieces = 0
        body = self.inline(function, lines_at)
        self.blames, self.written, extra = {}, set(), []
        for by, into in wanted:
            for path in (by, into):
                if path[0] not in self.memory[file] or self.memory[file][path[0]][0] is None or len(path) > 2:
                    raise CompileError(lines_at, f"'{'.'.join(path)}' should be a memory of this file with many floats, or one float field of that: weights.is")
                kind = self.memory[file][path[0]][1]
                kind = ("float" if kind in ("vec3", "vec4") else self.layouts.get(kind, {}).get(path[1])) if len(path) > 1 else kind
                if kind != "float":
                    raise CompileError(lines_at, f"'{'.'.join(path)}' is {kind or 'not a float'}, and only a float has a slope: make it a memory of many floats, or one float field of that: weights.is")
            self.blames[(by[0], by[1] if len(by) > 1 else None)] = (into[0], into[1] if len(into) > 1 else None)
        # What is worked out gets a blame of its own, if it can matter
        probe = Scope()
        self.forward(body, probe, [], [], [])
        read = set()
        for one in walk(body):
            for node in values_of(one):
                read |= words_in(node)
        for key in sorted(self.written, key=str):
            memory, part = key
            if part and part not in read:
                continue                                    # written and never read: nobody blames it
            many, kind = self.memory[file][memory]
            if (self.layouts.get(kind, {}).get(part) if part else kind) == "float":
                name = f"back_{memory}" + (f"_{part}" if part else "")
                self.blames[key] = (name, None)
                if (file, name) in self.declared:
                    continue                                # blame_of_ functions run one after the other, so they can share it
                self.declared.add((file, name))
                extra.append(f"    {name} = {many} float" + (", on gpu" if memory in self.on_gpu[file] else ""))
        self.made = 0
        decls, ahead, notes = [], [], []
        self.forward(body, Scope(), decls, ahead, notes)
        clean = [f"each {memory} as b_clear {{ {part + ' = 0.0' if part else 'b_clear = 0.0'} }}" for memory, part in dict.fromkeys(self.blames.values())]
        back = []
        self.backward(notes, Scope(), back)
        text = [f"def blame_of_{number}() {{", *decls, *ahead, *clean, "b_loss = 1.0", *back, "}"]
        memory = ["memory {", *extra, "}"] if extra else []
        said_text = "\n".join(memory + text)
        counts = {name: (n, kind) for name, (n, kind) in self.memory[file].items()}
        said_text = turn_around(said_text, counts, self.values[file], list(dict.fromkeys(self.blames.values())), set(self.files), self.on_gpu[file],
                                self.sizes[file])
        return "\n" + said_text + "\n"


def line_of_own(text, row, parts):
    """In the each itself the rows are not written with their place: me.sum is sum"""
    memory, place, item, fields = row
    whole = re.escape(".".join([memory, *parts]))
    text = re.sub(rf"(?<![\w.]){whole}\.", "", text)
    return re.sub(rf"(?<![\w.]){whole}(?![\w.])", item, text)


def values_of(one):
    if isinstance(one, Assign):
        return [one.value]
    if isinstance(one, When):
        return [one.test]
    if isinstance(one, Count):
        return [n for n in (one.first, one.last) if n]
    return [one.where] if isinstance(one, Rows) and one.where else []


def words_in(node):
    if node[0] == "path":
        return set(node[1])
    if node[0] in ("bin", "un"):
        return set().union(*(words_in(n) for n in node[2:]))
    if node[0] == "call":
        return set().union(set(), *(words_in(n) for n in node[2]))
    return set()


def walk(body):
    for one in body:
        yield one
        if isinstance(one, (When, Count, Rows)):
            yield from walk(one.body)


def wanted_at(tokens, k):
    """to_first.matters = d mistake / d to_first.is after think()   -> (into, loss, by, function, where the line ends), or None"""
    if not (k == 0 or tokens[k - 1].kind == "newline" or is_sign(tokens[k - 1], "{")) or not is_name(tokens[k]):
        return None
    j, into = k + 1, [str(tokens[k].text)]
    while is_sign(tokens[j], ".") and is_name(tokens[j + 1]):
        into.append(str(tokens[j + 1].text))
        j += 2
    if not (is_sign(tokens[j], "=") and is_name(tokens[j + 1]) and is_sign(tokens[j + 2], "'") and is_name(tokens[j + 3])):
        return None
    loss, j = str(tokens[j + 1].text), j + 3
    by = [str(tokens[j].text)]
    j += 1
    while is_sign(tokens[j], ".") and is_name(tokens[j + 1]):
        by.append(str(tokens[j + 1].text))
        j += 2
    if tokens[j].text != "after" or not is_name(tokens[j + 1]) or not is_sign(tokens[j + 2], "(") or not is_sign(tokens[j + 3], ")"):
        return None
    return into, loss, by, str(tokens[j + 1].text), j + 4, k


def sizes_of(tokens, name):
    """How many numbers a row of this memory has: 2 for w = 16 by 3 weight"""
    for k in range(len(tokens) - 2):
        if tokens[k].text == name and is_sign(tokens[k + 1], "=") and (k == 0 or tokens[k - 1].kind == "newline" or is_sign(tokens[k - 1], "{")):
            j, many = k + 2, 1
            while j < len(tokens) and tokens[j].kind not in ("newline", "end") and not is_sign(tokens[j], "}"):
                many += tokens[j].text == "by" and tokens[j - 1].text != "packed"
                j += 1
            return many
    return 1


def stand_in(tokens, found):
    """For an editor: the same words, where the checker can see them. think()  each into as b_into at b_k { matters = mistake + by.b_k.is }"""
    start, end = found[5], found[4]
    equal = next(k for k in range(start, end) if is_sign(tokens[k], "="))
    after = next(k for k in range(equal, end) if tokens[k].text == "after")
    into, by, line = tokens[start:equal], tokens[equal + 3:after], tokens[start].line
    sizes = sizes_of(tokens, str(by[0].text))                  # w1 = 16 by 3 weight: w1.b_k.b_k2.is
    names = ["b_k"] + [f"b_k{n}" for n in range(2, sizes + 1)]
    row = said("".join(f".{n}" for n in names), line)
    return ([tokens[after + 1], *said("()\neach", line), into[0], *said(f"as b_into at {', '.join(names)} {{", line), *(into[2:] or said("b_into", line)), tokens[equal],
             tokens[equal + 1], *said("+", line), by[0], *row, *by[1:], *said("}\n", line)])


def take_blames(files, look_around, same=None):
    if not any(wanted_at(tokens, k) for tokens in files.values() for k in range(len(tokens) - 6) if tokens[k + 1].text in ("=", ".")):
        return files
    blames = Blames(files, look_around(files)[1])
    out = {}
    number = 0                              # over all files, as selfhost/blames.plexi counts: b_kept_103 is a layout, and a layout has one name in all files
    for file, tokens in files.items():
        try:
            new, more, k = [], [], 0
            while k < len(tokens):
                found = wanted_at(tokens, k) if k + 6 < len(tokens) else None
                if not found:
                    new.append(tokens[k])
                    k += 1
                    continue
                line, group = tokens[k].line, []
                while found and (not group or found[1:4:2] == group[0][1:4:2]):
                    group.append(found)
                    k = found[4]
                    while k < len(tokens) and tokens[k].kind == "newline":
                        k += 1
                    found = wanted_at(tokens, k) if k + 6 < len(tokens) else None
                number += 1
                more += said(blames.make(file, line, [(by, into) for into, _, by, _, _, _ in group], group[0][1], group[0][3], number), line)
                if same is None:
                    new += said(f"blame_of_{number}()\n", line)
                else:                       # an editor wants to see what was written
                    more = []
                    for one in group:
                        new += stand_in(tokens, one)
            new[-1:-1] = more
            out[file] = new
        except CompileError as error:
            error.file = file
            raise
    return out
