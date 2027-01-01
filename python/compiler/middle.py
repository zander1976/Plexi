"""Our language in the middle: below plexi, above every processor. Meaning in, a program out that can be written down as text and read back.

    def map.look(i steps) -> () in main
      @31
        check map i                         // stops if there is no such row
        %1 = get map.far i                  // this is a fetch, and vm.py shows what it costs
        %2 = eq %1 -1
        unless %2 go L1

It is flat: one small step on each line, and all steps work on registers. A register holds one number of 32 bits, so a vec3 is three of them.
`each trip map L1` may begin a trip to the GPU, `each gpu` goes along in the one before, and `each again` brings the new values back.
Two things are kept that other languages in the middle lose. Memory has a name, a row and a field instead of an address, so how it is packed
can change without compiling again. And `each ... done` says that all rows happen at once, so it can go to one core, to many, or to a GPU.

A function never calls itself, so each has registers of its own, for ever. There is no stack.
"""
import json
import struct
import re
from dataclasses import dataclass, field

from . import matrix, meaning
from .checker import TOUCHING, find_all

# What each step looks like: what comes before the = and what comes after its name.
#   r register or number, f memory.field, m memory, l label, n function, s text in quotes, w word, * any number of registers
STEPS = {
    "mov": ("r", "r"), "add": ("r", "rr"), "sub": ("r", "rr"), "mul": ("r", "rr"), "div": ("r", "rr"), "rest": ("r", "rr"),
    "both": ("r", "rr"), "either": ("r", "rr"), "differ": ("r", "rr"), "shift": ("r", "rr"),      # bits. A shift by less than 0 goes down
    "addf": ("r", "rr"), "subf": ("r", "rr"), "mulf": ("r", "rr"), "divf": ("r", "rr"), "negf": ("r", "r"), "root": ("r", "r"),
    "lt": ("r", "rr"), "le": ("r", "rr"), "eq": ("r", "rr"), "ne": ("r", "rr"),
    "ltf": ("r", "rr"), "lef": ("r", "rr"), "eqf": ("r", "rr"), "nef": ("r", "rr"),
    "not": ("r", "r"), "and": ("r", "rr"), "or": ("r", "rr"), "choose": ("r", "rrr"),       # choose a b c is b if a, and c if not
    # a double is two registers: the low 32 bits and the high 32 bits. decimal a b k is (a * 1000000000 + b) / 10 to the power k, as a double
    "addd": ("rr", "rrrr"), "subd": ("rr", "rrrr"), "muld": ("rr", "rrrr"), "divd": ("rr", "rrrr"), "negd": ("rr", "rr"), "rootd": ("rr", "rr"),
    "ltd": ("r", "rrrr"), "led": ("r", "rrrr"), "eqd": ("r", "rrrr"), "ned": ("r", "rrrr"),
    "dfloat": ("rr", "r"), "dint": ("rr", "r"), "floatd": ("r", "rr"), "intd": ("r", "rr"), "decimal": ("rr", "rrr"),
    # an int64 is two registers too, a whole number of 64 bits. divl and restl round down, as div and rest. lint: an int64 of an int, intl: the nearest int of one
    "addl": ("rr", "rrrr"), "subl": ("rr", "rrrr"), "mull": ("rr", "rrrr"), "divl": ("rr", "rrrr"), "restl": ("rr", "rrrr"), "negl": ("rr", "rr"),
    "ltl": ("r", "rrrr"), "lel": ("r", "rrrr"), "eql": ("r", "rrrr"), "nel": ("r", "rrrr"),
    "lint": ("rr", "r"), "intl": ("r", "rr"), "ldouble": ("rr", "rr"), "doublel": ("rr", "rr"),
    "luck": ("r", "rr"), "float": ("r", "r"), "int": ("r", "r"), "byte": ("r", "r"),
    "get": ("r", "fr"), "put": ("", "frr"), "spill": ("", "frr"), "count": ("r", "m"), "setcount": ("", "mr"), "check": ("", "mr"),
    "append": ("", "m*"), "addtext": ("", "mrr"), "reset": ("", "m"), "copy": ("", "mm"), "mail": ("", "mm"), "samecount": ("", "mm"),
    "sametext": ("r", "rrrr"), "words": ("rr", "s"), "part": ("rr", "mrr"),
    "go": ("", "l"), "if": ("", "rl"), "unless": ("", "rl"), "label": ("", "l"), "call": ("*", "n*"), "ret": ("", "*"),
    "each": ("r", "ml"), "done": ("", "l"), "core": ("", "r"),
    "search": ("", "m"), "touching": ("r", "mrr"),                                          # the k-th that touches this row, or -1
    "begin": ("", "w"), "give": ("", "wrr"), "sort": ("", "w"), "turn": ("r", "wr"),        # in order ... nearest: who comes first
    "piece": ("", "w*"), "load": ("r", "m*"), "save": ("r", "m"),                                               # a file name, piece by piece. Then 1 if it was read
    "ahead": ("", "m*"), "landed": ("r", "m"),          # load ... meanwhile: the name and where it begins are known here, and the memory has it at landed
    "inside": ("", "rrs"), "stop": ("", "s"), "stopwith": ("", "m"), "tell": ("", "ws*"), "broken": ("", "ws"), "outside": ("*", "s*"), "cannot": ("", "s"),
}
# Nobody notices if these did not happen, as long as nobody uses what comes out.
PURE = {"mov", "add", "sub", "mul", "addf", "subf", "mulf", "divf", "negf", "root", "lt", "le", "eq", "ne", "ltf", "lef", "eqf", "nef", "not", "and", "or",
        "both", "either", "differ", "shift", "choose", "luck", "float", "int", "byte", "get", "count", "words", "sametext"}
BITS = {"with": "either", "both_bits": "both", "different_bits": "differ", "shifted": "shift"}
LONG = {"as_int64": "lint", "double_as_int64": "ldouble", "int64_as_double": "doublel", "int64_divided": "divl", "int64_rest": "restl"}     # what gives an int64, or a double of one
FLOAT = {"add": "addf", "sub": "subf", "mul": "mulf", "lt": "ltf", "le": "lef", "eq": "eqf", "ne": "nef"}


@dataclass
class Step:
    op: str
    to: list
    args: list
    line: int = 0


@dataclass
class Memory:
    name: str
    shown: str
    owner: str
    room: int
    packing: str
    fields: list                    # (path, "int" "float" "bool" or "byte") for each number of an item, in order
    is_room: bool = False           # begins empty
    on_gpu: bool = False
    start: str = "0"
    box: list = field(default_factory=list)         # middle and half, if it can be asked what touches
    values: list = field(default_factory=list)      # of a table: every number, item after item


@dataclass
class Function:
    name: str
    shown: str
    file: str
    params: list
    returns: list                   # of "int", "float" ...
    steps: list = field(default_factory=list)


@dataclass
class Program:
    memories: dict = field(default_factory=dict)
    functions: dict = field(default_factory=dict)
    looks_at_all: list = field(default_factory=list)        # (file, line): here the real program has notes to find things quickly
    small_is_zero: bool = False

    def text(self):
        return write(self)


def flat_rows(rows):
    for one in rows:
        if isinstance(one, list):
            yield from flat_rows(one)
        else:
            yield one


def words_of_const(one):
    """A number of a table as the registers it has: an int64 has two, low and high"""
    if one.type == "int64":
        return [str(v) for v in struct.unpack("<ii", struct.pack("<q", int(one.text)))]
    return [{"true": "1", "false": "0"}.get(one.text, one.text)]


def is_number(word):
    return re.fullmatch(r"-?(\d.*|inf|nan)", word) is not None


# Meaning in

class Lowerer:
    def __init__(self, module):
        self.module, self.program = module, Program()
        self.functions = {f.name: f for f in module.functions}
        self.program.small_is_zero = any(g.on_gpu for g in module.groups.values())
        self.can_go = set()
        if self.program.small_is_zero:
            from .report import trips_begin, who_goes
            self.can_go, self.begins = set(who_goes(module)[0]), trips_begin(module)
        self.turns = 0
        for name, group in module.groups.items():
            start = module.starts[name]
            self.memory(name, module.shown[name], module.owners[name], group.count or 1, group.packing, group.type, group.is_room, group.on_gpu,
                        {"true": "1", "false": "0"}.get(start.text, start.text) if start else "0", list(group.box or []))
            if group.rows:
                self.program.memories[name].values = [v for one in flat_rows(group.rows) for v in words_of_const(one)]

    def memory(self, name, shown, owner, room, packing, kind, is_room=False, on_gpu=False, start="0", box=()):
        fields = [(path, prim) for path, prim in self.flat(kind)]
        self.program.memories[name] = Memory(name, shown, owner, room, packing or "item", fields, is_room, on_gpu, start, list(box))

    def flat(self, kind):
        """[(path, number type)] of all numbers in a thing like this, in the order of memory."""
        if kind == "text":
            return [("start", "int"), ("count", "int")]
        if kind in ("double", "int64"):
            return [("low", "int"), ("high", "int")]
        if kind not in self.module.layouts and kind not in matrix.LAYOUTS:
            return [("", kind)] if kind else []
        fields = self.module.layouts.get(kind) or matrix.LAYOUTS[kind]
        return [(f"{f.name}.{path}".rstrip("."), prim) for f in fields for path, prim in self.flat(f.type)]

    def run(self):
        for function in self.module.functions:
            self.program.functions[function.name] = Lower(self, function).run()
        self.program.looks_at_all = sorted(set(self.program.looks_at_all))
        return self.program


class Lower:
    """One function."""

    def __init__(self, whole, function):
        self.whole, self.module, self.function = whole, whole.module, function
        self.out, self.pre = [], None           # pre: where to do what is the same for all rows
        self.temps = self.labels = 0
        self.at = function.line
        self.scope, self.kinds = {}, {}         # name -> its registers, and what each name was used for
        self.row = self.other = None
        self.add_lines = None

    # Small things

    def step(self, op, args, to=(), line=None):
        self.out.append(Step(op, list(to), [str(a) for a in args], self.at if line is None else line))

    def one(self, op, *args):
        """A step that gives one number."""
        name = self.temp()
        self.step(op, args, [name])
        return name

    def temp(self):
        self.temps += 1
        return f"%{self.temps}"

    def label(self):
        self.labels += 1
        return f"L{self.labels}"

    def put_label(self, name):
        self.step("label", [name])

    def new(self, name, kind):
        """Registers for a new name."""
        taken = name
        while taken in self.kinds and (self.kinds[taken] != kind or any(regs and regs[0].split(".")[0] == taken for regs in self.scope.values())):
            stem, _, number = taken.partition("~")
            taken = f"{stem}~{int(number or 1) + 1}"
        self.kinds[taken] = kind
        self.scope[name] = [f"{taken}.{path}".rstrip(".") for path, _ in self.whole.flat(kind)]
        return self.scope[name]

    def range(self, kind, path):
        """Which of the numbers of this kind are in this field."""
        path = ".".join(path)
        return [i for i, (p, _) in enumerate(self.whole.flat(kind)) if not path or p == path or p.startswith(path + ".")]

    def refs(self, memory, path=()):
        kind = self.module.groups[memory].type if memory in self.module.groups else None
        fields = self.whole.program.memories[memory].fields
        at = self.range(kind, path) if kind else [i for i, (p, _) in enumerate(fields) if p.split(".")[0] in path]
        return [f"{memory}.{fields[i][0]}".rstrip(".") for i in at]

    def fit(self, values, have, want):
        """A whole number that is used as a float."""
        out = []
        for value, (_, a), (_, b) in zip(values, have, want):
            if b == "float" and a != "float":
                value = value + ".0" if is_number(value) else self.one("float", value)
            out.append(value)
        return out

    def move(self, to, values):
        """to = values, all at the same time."""
        tail = self.out[-len(values):] if values else []
        if len(tail) == len(values) and all(s.to == [v] and v.startswith("%") for s, v in zip(tail, values)) and len(set(values)) == len(values) and \
                not any(a in to[:i] for i, s in enumerate(tail) for a in s.args):
            for one, name in zip(tail, to):             # they were made for this
                one.to = [name]
            return
        if any(v in to and v != t for t, v in zip(to, values)):
            values = [self.one("mov", v) if v in to and v != t else v for t, v in zip(to, values)]
        for name, value in zip(to, values):
            if name != value:
                self.step("mov", [value], [name])

    def item(self, memory, row, names):
        for name, ref in zip(names, self.refs(memory)):
            self.step("get", [ref, row], [name])

    def write(self, memory, row, values, path=()):
        for ref, value in zip(self.refs(memory, path), values):
            self.step("put", [ref, row, value])

    # The function

    def run(self):
        function = self.function
        params = [r for p in function.params for r in self.new(p.name, p.type)]
        made = Function(function.name, self.module.shown.get(function.name, function.name), function.file, params,
                        [prim for _, prim in self.whole.flat(function.returns)])
        if function.promises:
            self.promised()
        else:
            self.block(function.body)
        if not self.out or self.out[-1].op != "ret":
            self.step("ret", [])
        made.steps = shorter(self.out)
        return made

    def promised(self):
        function = self.function
        self.check([p for p in function.promises if p.is_expected])
        for before in function.before:
            self.statements([before])
        asked, changed = dict(self.scope), {n.name for n in find_all(function.body, meaning.SetLocal) if not n.is_new}
        for p in function.params:                   # promises are about what came in
            if p.name in changed:
                self.move(self.new(p.name, p.type), asked[p.name])
        self.statements(function.body)
        result = self.out.pop().args if function.returns else []
        self.scope = asked
        if function.returns:
            self.move(self.new("result", function.returns), result)
        self.check([p for p in function.promises if not p.is_expected])
        self.step("ret", self.scope.get("result", []) if function.returns else [])

    def original(self):
        name = self.function.name
        return name[:-len("_turn_")] if name.endswith(("_turn_", "_past_")) else name

    def check(self, promises):
        for promise in promises:
            outer, self.at, good = self.at, promise.line, self.label()
            wrong = None
            if promise.value.group:
                wrong = self.temp()
                self.step("mov", ["-1"], [wrong])

                def look(_, leave):
                    fine, outside = self.label(), self.out
                    self.step("if", [self.value(promise.value)[0], fine])
                    self.step("mov", [self.row], [wrong])
                    self.step("go", [leave])
                    self.put_label(fine)
                self.rows(promise.value.group, look)
                self.step("if", [self.one("lt", wrong, "0"), good])
                self.step("tell", ["int", "the item of " + self.module.shown[promise.value.group].removesuffix(" "), wrong])
            else:
                self.step("if", [self.value(promise.value)[0], good])
            for words, value in promise.shown:
                self.step("tell", [value.type, words, *self.value(value)])
            shown = self.module.shown.get(self.original(), self.original())
            self.step("broken", ["expects" if promise.is_expected else "promises",
                                 f"{shown} {'expects' if promise.is_expected else 'promises'} {promise.words}"])
            self.put_label(good)
            self.at = outer

    # Statements

    def block(self, nodes):
        outside = dict(self.scope)
        self.statements(nodes)
        self.scope = outside

    def statements(self, nodes):
        for node in nodes:
            outer, self.at = self.at, getattr(node, "line", 0) or self.at
            getattr(self, "do_" + type(node).__name__.lower())(node)
            self.at = outer

    def do_return(self, node):
        self.step("ret", self.fit(self.value(node.value), self.whole.flat(node.value.type), self.whole.flat(self.function.returns)))

    def do_run(self, node):
        self.value(node.call)

    def do_setlocal(self, node):
        values = self.fit(self.value(node.value), self.whole.flat(node.value.type), self.whole.flat(node.type))
        if node.is_new:
            self.move(self.new(node.name, node.type), values)
            return
        names = self.scope[node.name]
        path = ".".join(node.fields)
        stem = names[0].split(".")[0]
        self.move([n for n in names if not path or n == f"{stem}.{path}" or n.startswith(f"{stem}.{path}.")], values)

    do_setmine = lambda self, node: self.do_setlocal(meaning.SetLocal(node.item, node.type, node.value, False, node.fields))

    def do_setplace(self, node):
        target = node.target
        if target.group is not None:
            self.set_each(node)
            return
        values = self.fit(self.value(node.value), self.whole.flat(node.value.type), self.whole.flat(target.type))
        self.write(target.memory, self.index(target), values, target.fields)

    def do_spill(self, node):
        row = self.index(meaning.Place(node.memory, node.index, node.fields, "int", None, node.line))
        self.step("spill", [self.refs(node.memory, node.fields)[0], row, self.value(node.value)[0]])

    def do_droplast(self, node):
        self.step("setcount", [node.memory, self.one("sub", self.one("count", node.memory), "1")])

    def do_clear(self, node):
        self.step("setcount", [node.memory, "0"])

    def do_reset(self, node):
        self.step("reset", [node.memory])

    def do_stop(self, node):
        self.step("stop", [node.message]) if node.memory is None else self.step("stopwith", [node.memory])

    def do_load(self, node):
        if node.memory not in self.whole.program.memories or self.module.groups[node.memory].type != "byte" and node.after is None:
            self.step("cannot", ["load anything but bytes"])
            return
        self.file(node, "load", [] if node.after is None else self.value(node.after))

    def do_ahead(self, node):
        """What happens in between cannot change this memory, so a machine of one core may also read it at landed"""
        for part in node.path:
            self.step("piece", ["text" if part.type == "text" else "int", *self.value(part)])
        self.step("ahead", [node.memory, *self.value(node.after)])

    def do_landed(self, node):
        good = self.label()
        self.step("if", [self.one("landed", node.memory), good])
        self.block(node.otherwise)
        self.put_label(good)

    def file(self, node, what, after=()):
        for part in node.path:
            self.step("piece", ["text" if part.type == "text" else "int", *self.value(part)])
        good = self.label()
        self.step("if", [self.one(what, node.memory, *after), good])
        self.block(node.otherwise)
        self.put_label(good)

    def can_save(self, kind):
        """Bytes, ints and floats, and layouts of only ints and floats: the machine writes those as python/compiler/files.c does"""
        fields = self.module.layouts.get(kind)
        return kind in ("byte", "int", "float") or fields is not None and all(f.type in ("int", "float") for f in fields)

    def do_save(self, node):
        if node.memory not in self.whole.program.memories or not self.can_save(self.module.groups[node.memory].type):
            self.step("outside", ["save"])          # it only says that it did
            return
        self.file(node, "save")

    def do_add(self, node):
        line = node.line
        if self.add_lines is not None:              # they are added when all rows are done, and then it is about the first of these lines
            line = self.add_lines.setdefault(node.memory, line)
        kind = self.module.groups[node.memory].type
        values = self.fit(self.value(node.value), self.whole.flat(node.value.type), self.whole.flat(kind))
        self.step("append", [node.memory, *values], line=line)

    def do_addtext(self, node):
        self.step("addtext", [node.memory, *self.value(node.value)])

    def do_together(self, node):
        for copy, original in node.copies:
            self.step("copy", [copy, original])
        for k, name in enumerate(node.turns):
            self.step("core", [k])
            self.step("call", [name])
        self.step("core", ["-1"])                   # wait for all of them
        for outbox, mailbox in node.mail:
            self.step("mail", [outbox, mailbox])

    def inside(self, end, work):
        """In this loop, leave goes to end"""
        self.ends = [*getattr(self, "ends", []), end]
        work()
        self.ends = self.ends[:-1]

    def do_leave(self, node):
        self.step("go", [self.ends[-1]])

    def do_repeat(self, node):
        top, end = self.label(), self.label()
        self.put_label(top)
        self.step("if", [self.value(node.until)[0], end])
        self.inside(end, lambda: self.block(node.body))
        self.step("go", [top])
        self.put_label(end)

    def do_countup(self, node):
        """It never counts past the last one, so that may be the biggest int there is."""
        top, end = self.label(), self.label()
        last, at = self.temp(), self.temp()
        self.step("mov", self.value(node.last), [last])
        self.step("mov", self.value(node.first), [at])
        self.step("unless", [self.one("lt" if node.is_below else "le", at, last), end])
        self.put_label(top)
        outside = dict(self.scope)
        self.move(self.new(node.name, "int"), [at])
        self.inside(end, lambda: self.statements(node.body))
        self.scope = outside
        if node.is_below:
            self.step("add", [at, "1"], [at])
            self.step("if", [self.one("lt", at, last), top])
        else:
            self.step("if", [self.one("eq", at, last), end])
            self.step("add", [at, "1"], [at])
            self.step("go", [top])
        self.put_label(end)

    def do_choose(self, node):
        end = self.label()
        for i, (question, body) in enumerate(node.cases):
            if question == meaning.Const("true", "bool"):
                self.block(body)
                break
            after = self.label()
            self.step("unless", [self.value(question)[0], after])
            self.block(body)
            if i < len(node.cases) - 1 or node.otherwise:
                self.step("go", [end])
            self.put_label(after)
        else:
            self.block(node.otherwise)
        self.put_label(end)

    def loop(self, memory, row, body):
        """All rows of a group, one after the other. How many there are can change on the way."""
        top, after, test, end = (self.label() for _ in range(4))
        self.step("mov", ["0"], [row])
        self.step("go", [test])
        self.put_label(top)
        body(after, end)
        self.put_label(after)
        self.step("add", [row, "1"], [row])
        self.put_label(test)
        self.step("if", [self.one("lt", row, self.one("count", memory)), top])
        self.put_label(end)

    def equally_long(self, node):
        for other in node.others:
            if not other.is_sure:
                self.step("samecount", [node.memory, other.memory], line=other.line)

    def items(self, node, row):
        self.item(node.memory, row, self.new(node.item, node.type))
        for other in getattr(node, "others", []):
            self.item(other.memory, row, self.new(other.item, other.type))

    def do_inorder(self, node):
        outside = dict(self.scope)
        self.equally_long(node)
        if node.nearest:
            end = self.label()
            self.inside(end, lambda: self.in_turns(node))
            self.put_label(end)
        else:
            row = self.new(node.place, "int")[0] if node.place else self.temp()

            def body(after, end):
                self.items(node, row)
                if node.where:
                    self.step("unless", [self.value(node.where)[0], after])
                self.inside(end, lambda: self.block(node.body))
            self.loop(node.memory, row, body)
        self.scope = outside

    def near(self, nearest):
        """(where, how far at most as a square)"""
        here = [self.one("mov", v) for v in self.value(nearest.place)]
        if nearest.within is None:
            return here, None
        far = self.fit(self.value(nearest.within), self.whole.flat(nearest.within.type), [("", "float")])[0]
        return here, self.one("choose", self.one("lef", "0.0", far), self.one("mulf", far, far), "-1.0")

    def distance(self, item, there, here):
        path = [f"{item}.{there}.{axis}" for axis in "xyz"]
        gap = [self.one("subf", a, b) for a, b in zip(path, here)]
        square = [self.one("mulf", g, g) for g in gap]
        return self.one("addf", self.one("addf", square[0], square[1]), square[2])

    def in_turns(self, node):
        """Who comes and who comes first is decided before the first one comes."""
        near = node.nearest if isinstance(node.nearest, meaning.NearestTo) else None
        self.whole.turns += 1
        turns, row = f"turns{self.whole.turns}", self.new(node.place, "int")[0] if node.place else self.temp()
        if near:
            here, limit = self.near(near)
            self.slow(node)
        self.step("begin", [turns])

        def look(after, _):
            self.items(node, row)
            if node.where:
                self.step("unless", [self.value(node.where)[0], after])
            if near:
                far = self.distance(self.scope[node.item][0].split(".")[0], near.field, here)
                if limit:
                    self.step("unless", [self.one("lef", far, limit), after])
            else:
                far = self.fit(self.value(node.nearest), self.whole.flat(node.nearest.type), [("", "float")])[0]
            self.step("give", [turns, far, row])
        kept = dict(self.scope)
        self.loop(node.memory, row, look)
        self.scope = kept
        self.step("sort", [turns])
        k, top, end = self.temp(), self.label(), self.label()
        self.step("mov", ["0"], [k])
        self.put_label(top)
        self.step("turn", [turns, k], [row])
        self.step("if", [self.one("lt", row, "0"), end])
        self.items(node, row)
        self.block(node.body)
        self.step("add", [k, "1"], [k])
        self.step("go", [top])
        self.put_label(end)

    def slow(self, node):
        near = getattr(node, "nearest", None)
        if getattr(node, "names", None) or isinstance(node, (meaning.InPairs, meaning.Sum)) or \
                isinstance(near, meaning.NearestTo) and self.module.groups[node.memory].near:
            self.whole.program.looks_at_all.append((self.function.file, self.at))

    def same_name(self, memory, names):
        """Values that are worked out once. Then a function that says if this row has that name."""
        kept = [self.one("mov", *self.value(v)) for v in names]
        fields = self.module.groups[memory].names

        def same(row, after):
            for name, value in zip(fields, kept):
                self.step("unless", [self.one("eq", self.one("get", f"{memory}.{name}", row), value), after])
        return same

    def do_find(self, node):
        """Look first, and only then do something."""
        outside, found, best = dict(self.scope), self.temp(), self.temp()
        near = node.nearest if isinstance(node.nearest, meaning.NearestTo) else None
        self.slow(node)
        self.step("mov", ["-1"], [found])
        limit = None
        if near:
            here, limit = self.near(near)
        self.step("mov", [(limit or "inf") if near else "0.0"], [best])
        same = self.same_name(node.memory, node.names) if node.names else None
        row = self.new(node.place, "int")[0] if node.place else self.temp()

        def look(after, end):
            if same:
                same(row, after)
            self.items(node, row)
            if near:
                far = self.distance(self.scope[node.item][0].split(".")[0], near.field, here)
                first = self.one("and", self.one("eqf", far, best), self.one("or", self.one("lt", found, "0"), self.one("lt", row, found)))
                self.step("unless", [self.one("or", self.one("ltf", far, best), first), after])
            if node.where:
                self.step("unless", [self.value(node.where)[0], after])
            if node.nearest and not near:
                far = self.fit(self.value(node.nearest), self.whole.flat(node.nearest.type), [("", "float")])[0]
                self.step("unless", [self.one("or", self.one("lt", found, "0"), self.one("ltf", far, best)), after])
            if node.nearest:
                self.step("mov", [far], [best])
            self.step("mov", [row], [found])
            if not node.nearest:
                self.step("go", [end])
        kept = dict(self.scope)
        self.loop(node.memory, row, look)
        self.scope = kept
        otherwise, end = self.label(), self.label()
        self.step("if", [self.one("lt", found, "0"), otherwise])
        self.step("mov", [found], [row])
        self.items(node, row)
        self.block(node.body)
        self.scope = dict(outside)
        self.step("go", [end])
        self.put_label(otherwise)
        self.block(node.otherwise or [])
        self.put_label(end)
        self.scope = outside

    def do_inpairs(self, node):
        outside = dict(self.scope)
        one, other = (self.new(p, "int")[0] if p else self.temp() for p in node.places)
        self.slow(node)
        self.step("search", [node.memory])

        def look(after, _):
            k, top = self.temp(), self.label()
            self.step("mov", ["0"], [k])
            self.put_label(top)
            self.step("touching", [node.memory, one, k], [other])
            self.step("if", [self.one("lt", other, "0"), after])
            self.step("add", [k, "1"], [k])
            self.step("if", [self.one("lt", other, one), top])
            for item, row in zip(node.items, (one, other)):
                self.item(node.memory, row, self.new(item, node.type))
            self.block(node.body)
            self.step("go", [top])
        self.loop(node.memory, one, look)
        self.scope = outside

    def do_remove(self, node):
        memory, kept, row, outer = node.memory, self.temp(), self.temp(), self.out
        self.step("mov", ["0"], [kept])
        same = self.same_name(memory, node.names) if node.names else None
        self.pre, self.out, outside = self.out, [], (self.pre, self.row)
        self.row = row

        def look(after, _):
            stays, still = self.label(), self.label()
            if same:
                same(row, stays)
            if node.where:
                self.step("unless", [self.value(node.where)[0], stays])
            self.step("go", [after])
            self.put_label(stays)
            self.step("if", [self.one("eq", kept, row), still])
            for ref in self.refs(memory):
                self.step("put", [ref, kept, self.one("get", ref, row)])
            self.put_label(still)
            self.step("add", [kept, "1"], [kept])
        self.loop(memory, row, look)
        outer += self.out
        self.out, (self.pre, self.row) = outer, outside
        self.step("setcount", [memory, kept])

    # All rows at once

    def rows(self, memory, body, is_each=False, line=None):
        """Something for all rows. What is the same for all of them goes before it."""
        outer, kept = self.out, (self.pre, self.row)
        self.pre, self.out, self.row = outer, [], self.temp()
        if is_each:
            end = self.label()
            body(end, end)
            inside = self.out
            self.out = outer
            self.step("each", [memory, end], [self.row])
            self.out += inside
            self.step("done", [end])
        else:
            self.loop(memory, self.row, body)
            outer += self.out
            self.out = outer
        self.pre, self.row = kept

    def new_values(self, memory, fields):
        """Memory for what is new until everyone is done. The program in C has it too."""
        program, old = self.whole.program, self.whole.program.memories[memory]
        name = f"{memory}_new{sum(m.startswith(memory + '_new') for m in program.memories) + 1}_"
        wanted = [(p, k) for p, k in old.fields if not fields or p.split(".")[0] in fields]
        program.memories[name] = Memory(name, f"{old.shown}, new", old.owner, old.room, "item", wanted)
        return name

    def set_each(self, node):
        target, memory = node.target, node.target.memory
        kind, group = self.whole.flat(target.type), memory
        looks_around = any(n.group == memory for n in find_all(node.value, meaning.Sum))
        same = self.same_name(memory, node.names) if node.names else None
        fresh = self.new_values(memory, target.fields[:1]) if looks_around else None
        if fresh:
            refs = self.refs(memory, target.fields)
            new_refs = [fresh + r[len(memory):] for r in refs]

        def body(after, _):
            question = self.out
            value, self.out = [], []
            given = self.fit(self.value(node.value), self.whole.flat(node.value.type), kind)        # C works this out first too
            value, self.out = self.out, question
            skip = self.label()
            if fresh:
                old = [self.one("get", ref, self.row) for ref in refs]
                for new, o in zip(new_refs, old):
                    self.step("put", [new, self.row, o])
            if same:
                same(self.row, skip)
            if node.where:
                self.step("unless", [self.value(node.where)[0], skip])
            self.out += value
            for ref, v in zip(new_refs if fresh else self.refs(memory, target.fields), given):
                self.step("put", [ref, self.row, v])
            self.put_label(skip)
        if looks_around:
            self.whole.program.looks_at_all.append((self.function.file, self.at))
        self.rows(memory, body, True)
        if fresh:
            self.rows(memory, lambda *_: [self.step("put", [ref, self.row, self.one("get", new, self.row)]) for ref, new in zip(refs, new_refs)], True)

    def reached(self, value):
        waiting, seen = [value], set()
        while waiting:
            for node in find_all(waiting.pop(), object):
                yield node
                if isinstance(node, meaning.Call) and node.name not in seen:
                    seen.add(node.name)
                    waiting.append(self.whole.functions[node.name])

    def do_each(self, node):
        memory, outside = node.memory, dict(self.scope)
        self.equally_long(node)
        fields = list(dict.fromkeys((n.fields or [""])[0] for n in find_all(node.body, meaning.SetMine)))
        look = (meaning.Place, meaning.InOrder, meaning.Find, meaning.InPairs, meaning.Part)
        is_apart = bool(fields) and any(isinstance(n, look) and n.memory == memory for n in self.reached([node.where, node.body]))
        fresh = self.new_values(memory, [f for f in fields if f]) if is_apart else None
        row, end = self.new(node.place, "int")[0] if node.place else self.temp(), self.label()
        self.add_lines = {}
        self.step("each", [memory, end], [row])
        self.items(node, row)
        names = self.scope[node.item]
        skip = self.label()
        if node.where:
            self.step("unless", [self.value(node.where)[0], skip])
        self.block(node.body)
        stem = names[0].split(".")[0]
        mine = lambda f: names if not f else [n for n in names if n == f"{stem}.{f}" or n.startswith(f"{stem}.{f}.")]
        if is_apart:
            self.put_label(skip)
        for f in fields:
            refs = self.refs(memory, [f] * bool(f))
            for ref, name in zip(refs, mine(f)):
                self.step("put", [fresh + ref[len(memory):] if fresh else ref, row, name])
        if not is_apart:
            self.put_label(skip)
        self.step("done", [end])
        self.add_lines = None
        if fresh:
            self.rows(memory, lambda *_: [self.step("put", [ref, self.row, self.one("get", fresh + ref[len(memory):], self.row)])
                                          for f in fields for ref in self.refs(memory, [f] * bool(f))], True)
        self.scope = outside

    # Values. Each gives a list of registers and numbers, one for each number that is in it

    def value(self, node):
        if self.pre is not None and self.row and node.group is None and not isinstance(node, (meaning.Const, meaning.Local)):
            here, kept = self.out, (self.pre, self.row, self.other)         # the same for all rows, so once is enough
            self.out, self.pre, self.row, self.other = self.pre, None, None, None
            out = self.value(node)
            self.out, (self.pre, self.row, self.other) = here, kept
            return out
        outer, self.at = self.at, getattr(node, "line", 0) or self.at
        out = getattr(self, "of_" + type(node).__name__.lower())(node)
        self.at = outer
        return out

    def of_const(self, node):
        if node.type == "double":                                   # the 64 bits as two whole numbers
            low, high = struct.unpack("<ii", struct.pack("<d", float(node.text)))
            return [str(low), str(high)]
        if node.type == "int64":
            low, high = struct.unpack("<ii", struct.pack("<q", int(node.text)))
            return [str(low), str(high)]
        return [{"true": "1", "false": "0"}.get(node.text, node.text)]

    def two(self, op, *args):
        out = [self.temp(), self.temp()]
        self.step(op, list(args), out)
        return out

    def of_local(self, node):
        return list(self.scope[node.name])

    def of_inside(self, node):
        values = self.value(node.value)
        return [values[i] for i in self.range(node.value.type, node.fields)]

    def index(self, place):
        row = self.value(place.index)[0]
        if not isinstance(place.index, meaning.Const) or place.memory in self.module.varies:
            self.step("check", [place.memory, row], line=place.line or self.at)
        return row

    def of_place(self, node):
        if node.group is None:
            row = self.index(node)
        else:
            row = self.other if node.group.startswith(TOUCHING) else self.row
        return [self.one("get", ref, row) for ref in self.refs(node.memory, node.fields)]

    def of_text(self, node):
        out = [self.temp(), self.temp()]
        self.step("words", [node.text], out)
        return out

    def of_count(self, node):
        return [self.one("count", node.memory)]

    def of_part(self, node):
        out = [self.temp(), self.temp()]
        start, length = self.value(node.start)[0], self.value(node.length)[0]
        self.step("part", [node.memory, start, length], out)
        return out

    def of_call(self, node):
        function = self.whole.functions[node.name]
        args = [v for a, p in zip(node.args, function.params) for v in self.fit(self.value(a), self.whole.flat(a.type), self.whole.flat(p.type))]
        out = [self.temp() for _ in self.whole.flat(node.type)]
        self.step("call", [node.name, *args], out)
        return out

    def of_wholegroup(self, node):
        return []

    def of_outside(self, node):
        args = [v for a in node.args for v in self.value(a)]
        out = [self.temp() for _ in self.whole.flat(node.type)]
        self.step("outside", [node.name, *args], out)
        return out

    def of_make(self, node):
        have = [f for a in node.args for f in self.whole.flat(a.type)]
        return self.fit([v for a in node.args for v in self.value(a)], have, self.whole.flat(node.type))

    def of_basic(self, node):
        args, name = [self.value(a) for a in node.args], node.name
        if name in LONG:
            return self.two(LONG[name], *[v for a in args for v in a])
        if name == "int64_as_int":
            return [self.one("intl", *args[0])]
        if name in ("luck", "root", "divided", "rest", "as_float", "as_int", "as_byte"):
            return [self.one({"divided": "div", "as_float": "float", "as_int": "int", "as_byte": "byte"}.get(name, name), *[a[0] for a in args])]
        if name == "as_double":
            return self.two("dfloat" if node.args[0].type == "float" else "dint", args[0][0])
        if name in ("double_as_float", "double_as_int"):
            return [self.one("floatd" if name == "double_as_float" else "intd", *args[0])]
        if name == "double_root":
            return self.two("rootd", *args[0])
        if name in ("byte_as_int", "bool_as_int", "as_bits", "from_bits"):
            return args[0]
        if name == "letters":                                       # a text is where it begins, and how long it is
            return args[0][1:]
        if name in BITS:
            return [self.one(BITS[name], *[a[0] for a in args])]
        if name == "has":
            return [self.one("eq", self.one("both", args[0][0], args[1][0]), args[1][0])]
        if name == "without":
            return [self.one("both", args[0][0], self.one("differ", args[1][0], "-1"))]
        if name == "bit":                                           # below 0 there is none, and a shift of 0 stays 0
            return [self.one("shift", self.one("le", "0", args[0][0]), args[0][0])]
        if name == "vec3_of":
            return args[0][:3]
        if name in ("vec4_of", "mat4_of"):
            return [v for a in args for v in a]
        if name.startswith("within:"):                             # cells.i.j: each number by itself
            if not is_number(args[0][0]):
                self.step("inside", [args[0][0], args[1][0], name.split(":", 1)[1]])
            return args[0]
        kind, what = name.rsplit("_", 1)                            # a part of a vector, and which one is only known now
        whole, at, size = args[0], args[1][0], matrix.SIZES[kind]
        wide = len(whole) // size
        parts = [whole[i * wide:(i + 1) * wide] for i in range(size)]
        if not is_number(at):
            self.step("inside", [at, size, kind])
        if what == "part":
            if is_number(at):
                return parts[int(at)]
            out = parts[0]
            for k in range(1, size):
                here = self.one("eq", at, k)
                out = [self.one("choose", here, new, old) for new, old in zip(parts[k], out)]
            return out
        out = []
        for k, part in enumerate(parts):
            here = str(int(int(at) == k)) if is_number(at) else self.one("eq", at, k)
            out += (args[2] if here == "1" else part) if is_number(here) else [self.one("choose", here, new, old) for new, old in zip(args[2], part)]
        return out

    def of_sum(self, node):
        flat = self.whole.flat(node.type)
        total = [self.temp() for _ in flat]
        ops = ["addf" if prim == "float" else "add" for _, prim in flat]
        for name, (_, prim) in zip(total, flat):
            self.step("mov", ["0.0" if prim == "float" else "0"], [name])

        def more(*_):
            for op, name, v in zip(ops, total, self.fit(self.value(node.value), self.whole.flat(node.value.type), flat)):
                self.step(op, [name, v], [name])
        if not node.value.group.startswith(TOUCHING):
            self.rows(node.value.group, more)
            return total
        self.slow(node)
        self.pre.append(Step("search", [], [node.group], self.at))
        k, top, end, outer, self.other = self.temp(), self.label(), self.label(), self.other, self.temp()
        self.step("mov", ["0"], [k])
        self.put_label(top)
        self.step("touching", [node.group, self.row, k], [self.other])
        self.step("if", [self.one("lt", self.other, "0"), end])
        more()
        self.step("add", [k, "1"], [k])
        self.step("go", [top])
        self.put_label(end)
        self.other = outer
        return total

    def of_unary(self, node):
        value = self.value(node.value)
        if node.op == "not":
            return [self.one("not", value[0])]
        if node.type in matrix.VECTORS:
            return [self.one("mulf", v, "-1.0") for v in value]
        if node.type == "double":
            return self.two("negd", *value)
        if node.type == "int64":
            return self.two("negl", *value)
        return [self.one("negf", value[0]) if node.type == "float" else self.one("sub", "0", value[0])]

    def add_up(self, products):
        out = products[0]
        for p in products[1:]:
            out = self.one("addf", out, p)
        return out

    def of_binary(self, node):
        if node.op in ("and", "or"):
            return [self.early(node)]
        left, right = self.value(node.left), self.value(node.right)
        a, b = node.left.type, node.right.type
        if a == "mat4":
            column = lambda i: [left[c * 4 + i] for c in range(4)]       # one row of the matrix
            out = []
            for v in ([right] if b != "mat4" else [right[c * 4:c * 4 + 4] for c in range(4)]):
                for i in range(3 if b == "vec3" else 4):
                    out.append(self.add_up([self.one("mulf", m, x) for m, x in zip(column(i), v)] + ([left[12 + i]] if b == "vec3" else [])))
            return out
        if node.type in matrix.VECTORS:
            if a == "float" or a == "int":
                left, right, a, b = right, left, b, a
            if b not in matrix.VECTORS:
                right = self.fit(right, [("", b)], [("", "float")]) * len(left)
            op = {"+": "addf", "-": "subf", "*": "mulf", "/": "divf"}[node.op]
            return [self.one(op, x, y) for x, y in zip(left, right)]
        if a == "text":
            same = self.one("sametext", *left, *right)
            return [self.one("not", same) if node.op == "!=" else same]
        if a == "double":
            x, y = (left, right) if node.op not in (">", ">=") else (right, left)
            op = {"+": "addd", "-": "subd", "*": "muld", "/": "divd", "<": "ltd", ">": "ltd", "<=": "led", ">=": "led", "==": "eqd", "!=": "ned"}[node.op]
            return self.two(op, *x, *y) if op in ("addd", "subd", "muld", "divd") else [self.one(op, *x, *y)]
        if a == "int64":
            x, y = (left, right) if node.op not in (">", ">=") else (right, left)
            op = {"+": "addl", "-": "subl", "*": "mull", "<": "ltl", ">": "ltl", "<=": "lel", ">=": "lel", "==": "eql", "!=": "nel"}[node.op]
            return self.two(op, *x, *y) if op in ("addl", "subl", "mull") else [self.one(op, *x, *y)]
        is_float = "float" in (a, b)
        if is_float:
            left, right = (self.fit(v, [("", k)], [("", "float")]) for v, k in ((left, a), (right, b)))
        x, y = left[0], right[0]
        if node.op == "/":
            return [self.one("divf", x, y)]
        op = {"+": "add", "-": "sub", "*": "mul", "<": "lt", ">": "lt", "<=": "le", ">=": "le", "==": "eq", "!=": "ne"}[node.op]
        if node.op in (">", ">="):
            x, y = y, x
        return [self.one(FLOAT[op] if is_float else op, x, y)]

    def early(self, node):
        """and, or: the right side is only looked at when that matters. If it is small and cannot go wrong, a jump is slower."""
        left, outer = self.value(node.left)[0], self.out
        self.out = []
        right = self.value(node.right)[0]
        more, self.out = self.out, outer
        if len(more) <= 4 and all(s.op in PURE and s.op != "get" for s in more):
            self.out += more
            return self.one(node.op, left, right)
        out, end = self.temp(), self.label()
        self.step("mov", [left], [out])
        self.step("unless" if node.op == "and" else "if", [out, end])
        self.out += more
        self.step("mov", [right], [out])
        self.put_label(end)
        return out


def without_idle(steps):
    """Leave out what nobody uses, like the fields of an item that nobody asks for. A compiler for a real processor does that too."""
    while True:
        used = {a for s in steps for a in s.args} | set()
        jumps = {a for s in steps if s.op in ("go", "if", "unless") for a in s.args[-1:]}
        kept = [s for i, s in enumerate(steps) if not (
            s.op in PURE and not any(t in used for t in s.to) or
            s.op == "label" and s.args[0] not in jumps or
            s.op == "go" and i + 1 < len(steps) and steps[i + 1].op == "label" and steps[i + 1].args == s.args)]
        if len(kept) == len(steps):
            return kept
        steps = kept


def once(steps):
    """What is already known is not asked again, as long as nothing in between can have changed it."""
    out, known = [], {}
    for s in steps:
        op, memory = s.op, s.args[0].split(".")[0] if s.args else None
        if op == "label":
            known = {}                                              # it can come here from somewhere else
        key = (op, *s.args)
        if (op in PURE and op not in ("mov", "words") or op == "check") and key in known:
            if op == "check":
                continue
            s = Step("mov", s.to, [known[key]], s.line)
        elif op in ("put", "spill"):
            known = {k: v for k, v in known.items() if not (k[0] == "get" and k[1] == s.args[0])}
        elif op in ("call", "core", "done", "each"):
            known = {k: v for k, v in known.items() if k[0] not in ("get", "count", "check", "sametext")}
        elif op in ("append", "addtext", "setcount", "reset", "copy", "mail", "load", "landed"):
            touched = {memory, *s.args[:2]}
            known = {k: v for k, v in known.items() if not (k[0] in ("get", "count", "check") and k[1].split(".")[0] in touched or k[0] == "sametext")}
        for name in s.to:
            known = {k: v for k, v in known.items() if name not in k[1:] and v != name}
        if (op in PURE and op not in ("mov", "words") or op == "check") and s.op == op and not any(name in s.args for name in s.to):
            known[key] = s.to[0] if s.to else ""
        out.append(s)
    return out


def without_small_jumps(steps):
    """`when b < a { a = b }` needs no jump. A core that guesses a jump wrong loses more time than this takes."""
    jumps = {}
    for s in steps:
        if s.op in ("go", "if", "unless"):
            jumps[s.args[-1]] = jumps.get(s.args[-1], 0) + 1
    made_here = {}
    for s in steps:
        for name in s.to:
            made_here[name] = made_here.get(name, 0) + 1
    out, at, made = [], 0, 0
    while at < len(steps):
        s = steps[at]
        end = next((i for i in range(at + 1, min(at + 6, len(steps))) if steps[i].op == "label"), None)
        inside = steps[at + 1:end] if end else []
        if not (s.op == "unless" and inside and steps[end].args == s.args[1:] and all(b.op in PURE - {"get", "words"} for b in inside)):
            out.append(s)
            at += 1
            continue
        new = {}
        for b in inside:
            made += 1
            args = [new.get(a, a) for a in b.args]
            if b.to[0].startswith("%") and made_here[b.to[0]] == 1:         # nobody else can miss what was in it
                out.append(Step(b.op, b.to, args, b.line))
            elif b.op == "mov":
                new[b.to[0]] = args[0]
            else:
                out.append(Step(b.op, [f"%w{made}"], args, b.line))
                new[b.to[0]] = f"%w{made}"
        if len(new) > 1:                                        # the new values of one can be the old values of another
            kept = {}
            for name, value in new.items():
                made += 1
                kept[name] = f"%w{made}"
                out.append(Step("choose", [kept[name]], [s.args[0], value, name], s.line))
            out += [Step("mov", [name], [value], s.line) for name, value in kept.items()]
        else:
            out += [Step("choose", [name], [s.args[0], value, name], s.line) for name, value in new.items()]
        jumps[s.args[1]] -= 1
        at = end + (jumps[s.args[1]] == 0)
    return out


def shorter(steps):
    """What every compiler does, but only the part that matters for what is fetched and guessed."""
    steps = without_idle(steps)
    return renamed(without_idle(once(without_small_jumps(without_idle(once(steps))))))


def renamed(steps):
    """The names for what is in between start at %1 again, without holes."""
    names = {}
    new = lambda word: names.setdefault(word, f"%{len(names) + 1}") if word.startswith("%") else word
    for s in steps:
        marks = STEPS[s.op.split()[0]][1]
        s.args = [a if marks[min(i, len(marks) - 1)] == "s" else new(a) for i, a in enumerate(s.args)]
        s.to = [new(t) for t in s.to]
    return steps


def lower(module):
    whole = Lowerer(module)
    program = whole.run()
    for function in program.functions.values():
        back = last = None
        for step in function.steps:
            if step.op == "each" and (function.file, step.line) in whole.can_go:
                step.op = "each again" if back and back == (step.line, step.args[0]) else "each trip" if (function.file, step.line) in whole.begins else "each gpu"
            back = (step.line, last) if step.op == "done" else None         # the new values go back in the same trip
            last = step.args[0] if step.op.startswith("each") else last
    return program


# Text

def write(program):
    out = ["middle 1" + ", small is zero" * program.small_is_zero, ""]
    for m in program.memories.values():
        more = " room" * m.is_room + " gpu" * m.on_gpu + (f" start {m.start}" if m.start != "0" else "") + (f" box {' '.join(m.box)}" if m.box else "")
        out += [f"memory {m.name} {json.dumps(m.shown, ensure_ascii=False)} of {m.owner} = {m.room} by {m.packing}{more}"]
        out += [f"    {kind} {path}".rstrip() for path, kind in m.fields]
        wide = len(m.fields) if len(m.fields) > 1 else 20
        out += ["    = " + " ".join(m.values[at:at + wide]) for at in range(0, len(m.values), wide)]
    out += [""] + [f"looks at all {file} {line}" for file, line in program.looks_at_all]
    for f in program.functions.values():
        out += ["", f"def {f.name} {json.dumps(f.shown, ensure_ascii=False)} ({' '.join(f.params)}) -> ({' '.join(f.returns)}) in {f.file}"]
        line = None
        for step in f.steps:
            if step.line != line:
                line = step.line
                out.append(f"  @{line}")
            out.append("    " + words_of(step))
    return "\n".join(out) + "\n"


def words_of(step):
    if step.op == "label":
        return f"{step.args[0]}:"
    if step.op in ("if", "unless"):
        return f"{step.op} {step.args[0]} go {step.args[1]}"
    marks = STEPS[step.op.split()[0]][1]
    args = [json.dumps(a, ensure_ascii=False) if marks[min(i, len(marks) - 1)] == "s" else a for i, a in enumerate(step.args)]
    return " ".join([*step.to, *["="] * bool(step.to), step.op, *args])


def read(text):
    program, memory, function, line = Program(), None, None, 0
    for number, row in enumerate(text.splitlines(), 1):
        row = row.split("//")[0].rstrip() if '"' not in row else row.rstrip()
        try:
            if not row.strip():
                continue
            if row.startswith("middle 1"):
                program.small_is_zero = row.endswith("small is zero")
            elif row.startswith("memory "):
                name, shown, rest = re.fullmatch(r'memory (\S+) ("(?:[^"\\]|\\.)*") of (.*)', row).groups()
                owner, _, room, _, packing, *more = rest.split()
                memory = Memory(name, json.loads(shown), owner, int(room), packing, [], "room" in more, "gpu" in more,
                                more[more.index("start") + 1] if "start" in more else "0", more[more.index("box") + 1:] if "box" in more else [])
                program.memories[name], function = memory, None
            elif row.startswith("outside "):            # only for who makes C of it: see selfhost/to_c.plexi
                continue
            elif row.startswith("looks at all "):
                file, at = row.split()[3:]
                program.looks_at_all.append((file, int(at)))
            elif row.startswith("def "):
                name, shown, params, returns, file = re.fullmatch(r'def (\S+) ("(?:[^"\\]|\\.)*") \((.*)\) -> \((.*)\) in (\S+)', row).groups()
                function, line = Function(name, json.loads(shown), file, params.split(), returns.split()), 0
                program.functions[name] = function
            elif function is None:
                kind, *path = row.split()
                if kind == "=":
                    memory.values += path
                    continue
                memory.fields.append((path[0] if path else "", kind))
            elif row.strip().startswith("@"):
                line = int(row.strip()[1:])
            else:
                function.steps.append(read_step(row.strip(), line))
        except (AttributeError, ValueError, IndexError, KeyError) as error:
            raise ValueError(f"line {number} of the middle language is not right: {row.strip()} ({error})") from None
    return program


def read_step(row, line):
    words = re.findall(r'"(?:[^"\\]|\\.)*"|\S+', row)
    if len(words) == 1 and row.endswith(":"):
        return Step("label", [], [row[:-1]], line)
    if words[0] in ("if", "unless") and words[2] == "go":
        return Step(words[0], [], [words[1], words[3]], line)
    to = []
    if "=" in words:
        to, words = words[:words.index("=")], words[words.index("=") + 1:]
    op, args = words[0], words[1:]
    if op == "each" and args[0] in ("gpu", "trip", "again") and len(args) == 3:
        op, args = f"each {args[0]}", args[1:]
    marks_to, marks = STEPS[op.split()[0]]
    for have, wanted in ((to, marks_to), (args, marks)):
        if len(have) != len(wanted) and not (wanted.endswith("*") and len(have) >= len(wanted) - 1):
            raise ValueError(f"{op} wants {len(wanted)}, and here are {len(have)}")
    return Step(op, to, [json.loads(a) if a.startswith('"') else a for a in args], line)
