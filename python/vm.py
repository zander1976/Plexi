"""The slow machine: runs plexi one small step at a time, and shows every fetch. For you, and for an AI that wants to know why.

./plexi vm PROGRAM "fill(0, 1)" "sort()"          run these functions, one after the other, and tell what the last one did
    --text                  only show the program in our language in the middle. That can be changed, and vm.py runs FILE.middle too
    --cores 6               pretend that each row of an `each` may be done by one of this many cores
    --gpu                   pretend that what can go to the GPU goes there
    --pack list by field    try another packing, without compiling again
    --fetches 20            the first 20 times that something came from far away, one by one
    --stop main:12          stop at this line, and show all names and what they are
    --beside PROGRAM "f()"  run a second program at the same time, and tell what they do to each other
    --save                  let it write files. Without this it only says that it did
    --json                  the same, for a program that reads it

PROGRAM is a .plexi file, a folder with a game, or a .middle file.
"""
import ctypes as c
import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

from compiler import CompileError, middle, read_files, understand

HERE = Path(__file__).resolve().parent.parent
LINE, KB, MB = 128, 1024, 1024 * 1024
L1, L2 = 128 * KB, 16 * MB              # of a fast core of an M4 Max, and of six of them together
RUNNING, FINISHED, WRONG, AT_LINE, ASKS = range(5)
MOST_CORES, MOST_TOLD = 16, 64


class StepC(c.Structure):
    _fields_ = [(n, c.c_int32) for n in ("op", "d", "a", "b", "c", "line")]


class ColumnC(c.Structure):
    _fields_ = [("at", c.c_int64)] + [(n, c.c_int32) for n in ("next", "size", "memory", "is_float")]


class MemoryC(c.Structure):
    _fields_ = [("at", c.c_int64), ("size", c.c_int64)] + [(n, c.c_int32) for n in ("count", "room", "columns", "first_column", "tray", "is_room")] + [
        ("start", c.c_uint32), ("box", c.c_int32 * 6), ("begins", c.c_void_p), ("found", c.c_void_p), ("found_room", c.c_int64)]


COUNTS = ("steps", "reads", "writes", "near", "far", "surprise", "near_puts", "far_puts", "taken", "jumps", "guessed", "gpu", "time", "for_far", "for_near", "for_guess", "for_write")


class CountsC(c.Structure):
    _fields_ = [(n, c.c_int64) for n in COUNTS]


class BroughtC(c.Structure):
    _fields_ = [("brought", c.c_int64), ("used", c.c_int64)]


class FetchC(c.Structure):
    _fields_ = [(n, c.c_int32) for n in ("step", "column", "row", "level", "core")]


class SeenC(c.Structure):
    _fields_ = [(n, c.c_int32) for n in ("step", "core", "row", "level")] + [("retired", c.c_int64)]


class ToldC(c.Structure):
    _fields_ = [("words", c.c_int32), ("kind", c.c_int32), ("values", c.c_uint32 * 3)]


class TurnsC(c.Structure):
    _fields_ = [("items", c.c_void_p), ("count", c.c_int32), ("room", c.c_int32)]


class SpeedsC(c.Structure):
    _fields_ = [(n, c.c_int32) for n in ("width", "window", "wrong_guess", "first", "near", "far", "near_line", "far_line")]


class MachineC(c.Structure):
    _fields_ = [("steps", c.c_void_p), ("columns", c.c_void_p), ("memories", c.c_void_p), ("of_line", c.c_void_p), ("of_column", c.c_void_p),
                ("of_memory", c.c_void_p), ("data", c.c_void_p), ("registers", c.c_void_p), ("turns", c.c_void_p), ("world", c.c_void_p),
                ("asked", c.c_void_p), ("answers", c.c_void_p), ("texts", c.c_void_p), ("text_sizes", c.c_void_p), ("log", c.c_void_p), ("timings", c.c_void_p),
                ("ready", c.c_void_p), ("speeds", SpeedsC), ("habits", c.c_void_p)] + [
        (n, c.c_int32) for n in ("lines", "column_count", "memory_count", "register_count", "step_count", "turns_count", "me", "first_core", "cores",
                                 "watches", "uses_gpu", "small_is_zero", "log_room", "log_all", "stop_line")] + [
        (n, c.c_int64) for n in ("log_count", "total", "trips", "gpu_rows", "could_go", "could_trips")] + [("core_steps", c.c_int64 * MOST_CORES)] + [
        (n, c.c_int32) for n in ("at", "status", "core", "home", "last_line", "on_trip", "could_trip", "busy", "each_step", "each_ways", "each_turn",
                                 "each_gpu", "each_could", "level", "expected", "wrong_guess", "turning", "did", "asker")] + [
        ("touched", c.c_int64),
        ("each_row", c.c_int32 * MOST_CORES), ("each_end", c.c_int32 * MOST_CORES), ("each_registers", c.c_void_p), ("added", c.c_void_p),
        ("added_count", c.c_int32), ("added_room", c.c_int32), ("told", ToldC * MOST_TOLD), ("told_count", c.c_int32), ("wrong", c.c_int32 * 4),
        ("trace", c.c_void_p), ("trace_from", c.c_int64), ("trace_count", c.c_int64), ("trace_room", c.c_int32), ("each_rows", c.c_int32),
        ("each_began", c.c_int64), ("each_waits", c.c_void_p), ("of_step", c.c_void_p)]


def library():
    source = HERE / "host/vm.c"
    file = HERE / "build" / f"vm_{hashlib.sha1(source.read_bytes()).hexdigest()[:12]}.dylib"
    if not file.exists():
        file.parent.mkdir(exist_ok=True)
        fresh = file.with_suffix(f".{id(source)}")
        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", "-o", str(fresh), str(source), "-lm"], check=True)
        fresh.rename(file)
    lib = c.CDLL(str(file))
    lib.vm_name.restype, lib.vm_name.argtypes = c.c_char_p, [c.c_int32]
    lib.vm_world.restype, lib.vm_world.argtypes = c.c_void_p, [c.c_int32, c.c_int64, c.c_int64]
    lib.vm_drop_world.argtypes = [c.c_void_p]
    lib.vm_pushed.restype, lib.vm_pushed.argtypes = c.c_int64, [c.c_void_p, c.c_int32, c.c_int32]
    lib.vm_time.restype, lib.vm_time.argtypes = c.c_int64, [c.POINTER(MachineC)]
    lib.vm_run.argtypes = [c.POINTER(MachineC), c.c_int64]
    lib.vm_count_what_is_left.argtypes = [c.POINTER(MachineC)]
    lib.vm_get.restype, lib.vm_get.argtypes = c.c_uint32, [c.POINTER(MachineC), c.c_int32, c.c_int32]
    lib.vm_put.argtypes = [c.POINTER(MachineC), c.c_int32, c.c_int32, c.c_uint32]
    if lib.vm_size() != c.sizeof(MachineC):
        raise RuntimeError("vm.py and host/vm.c do not agree about how a machine looks")
    return lib


LIB = library()
# How fast a fast core of an M4 Max is. Time goes in sixteenths of a turn, and 4.5 turns take a billionth of a second.
TURN, TURNS_PER_NS = 16, 4.5
in_ns = lambda time: time / TURN / TURNS_PER_NS
turns = lambda ns: round(ns * TURNS_PER_NS * TURN)
SPEEDS = (2, 1024, 13 * TURN, 3 * TURN + 6, turns(7.2), turns(110), turns(0.5), turns(2.4))     # see `speeds` in vm.c, and bench/waiting.c for the last ones
OPS = {}
while LIB.vm_name(len(OPS)):
    OPS[LIB.vm_name(len(OPS)).decode()] = len(OPS)
to_float = c.CDLL(None).strtof                                  # C reads a number in one go, and Python would round it twice
to_float.restype, to_float.argtypes = c.c_float, [c.c_char_p, c.c_void_p]


def bits(word):
    """A number in the program, as 32 bits."""
    if re.fullmatch(r"-?\d+", word):
        return int(word) & 0xffffffff
    return struct.unpack("<I", struct.pack("<f", to_float(word.encode(), None)))[0]


def number(value, kind):
    if kind == "float":
        return struct.unpack("<f", struct.pack("<I", value))[0]
    return bool(value) if kind == "bool" else value if kind == "byte" else value - (value >> 31 << 32)


def words_of(value, kind):
    """As short as possible, but never so short that it is another number. The same as in promises.c."""
    if kind != "float":
        return str(value).lower()
    short = f"{value:g}"
    return short if to_float(short.encode(), None) == value or value != value else f"{value:.9g}"


WIDE = ["addd", "subd", "muld", "divd", "negd", "rootd", "ltd", "led", "eqd", "ned", "dfloat", "dint", "floatd", "intd", "decimal",       # doubles, in this order in vm.c
        "addl", "subl", "mull", "divl", "restl", "negl", "ltl", "lel", "eql", "nel", "lint", "intl", "ldouble", "doublel"]                  # and int64s


class Wrong(Exception):
    """The program stopped, and this is what it said."""


class World:
    """The caches. Two machines can live in one."""

    def __init__(self, cores=12, l1=L1, l2=L2):
        self.at, self.cores, self.machines = LIB.vm_world(cores, l1, l2), cores, 0

    def __del__(self):
        LIB.vm_drop_world(self.at)

    def pushed(self, whose, by):
        """How many lines of one machine another one threw out of the big cache."""
        return LIB.vm_pushed(self.at, whose.me, by.me)


class Machine:
    def __init__(self, program, cores=1, gpu=False, packing=(), world=None, first_core=0, watches=True, fetches=0, sources=None, answers=(), home=".", saves=False, arguments=()):
        """program is our language in the middle, as text or as middle.Program. packing: {memory: "item" or "field"}.
        arguments: what load given from arguments finds, each with a newline behind it."""
        self.arguments = b"".join(a.encode() + b"\n" for a in arguments)
        self.program = middle.read(program) if isinstance(program, str) else program
        self.packing, self.sources, self.answers = dict(packing), sources or {}, dict(answers)
        self.home, self.saves = Path(home), saves               # where files are, and if it may write them. If not, it only says that it did
        for name in self.packing:
            if name not in self.program.memories:
                raise Wrong(f"there is no memory called {name}")
        self.world = world or World()
        self.me = self.world.machines
        self.world.machines += 1
        if first_core + cores > self.world.cores:
            raise Wrong(f"this world has {self.world.cores} cores")
        self.columns, self.memories, self.addresses = [], {}, {}
        self.numbers, self.strings, self.lines, self.turns = {}, {}, {(None, 0): 0}, {}
        self.first = [0]                                        # what is in each register at the start. Register 0 is for nobody
        self.steps, self.starts, self.names, self.results, self.back = [(OPS["halt"], 0, 0, 0, 0, 0)], {}, {}, {}, {}
        self.place_memory()
        self.assemble()
        self.build(cores, gpu, first_core, watches, fetches)

    # Memory gets its place

    def place_memory(self):
        at = 0
        for index, m in enumerate(self.program.memories.values()):
            if len(m.fields) > 62:
                raise Wrong(f"an item of {m.shown} has more than 62 numbers, and that is too many for the slow machine")
            packing = self.packing.get(m.name, m.packing)
            page = 16384 if m.on_gpu else LINE
            at = -(-at // page) * page
            sizes = [1 if kind == "byte" else 4 for _, kind in m.fields]
            item, first = sum(sizes), len(self.columns)
            tops = [path.split(".")[0] for path, _ in m.fields]
            inside = 0
            for (path, kind), size, top in zip(m.fields, sizes, tops):
                if packing == "field":
                    before = sum(s for s, t in zip(sizes, tops) if tops.index(t) < tops.index(top))
                    wide = sum(s for s, t in zip(sizes, tops) if t == top)
                    place, following = at + before * m.room + (inside - before), wide
                else:
                    place, following = at + inside, item
                self.columns.append((f"{m.name}.{path}".rstrip("."), kind, place, following, size, index))
                inside += size
            self.memories[m.name] = (index, first, m)
            self.addresses[m.name] = (at, item * m.room)
            at += item * m.room
        self.data_size = -(-at // LINE) * LINE
        self.column = {name: i for i, (name, *_) in enumerate(self.columns)}

    # Steps with names become steps with numbers

    def assemble(self):
        trays = {}
        for name, (_, _, m) in self.memories.items():
            trays[name] = self.registers(len(m.fields))
        self.trays = trays
        for f in self.program.functions.values():
            self.names[f.name] = {}
            self.back[f.name] = self.registers(1)
            self.results[f.name] = self.registers(max(1, len(f.returns)))
            for p in f.params:
                self.register(f.name, p)
        jumps, calls = [], []
        for f in self.program.functions.values():
            self.starts[f.name], labels = len(self.steps), {}
            reg = lambda word: self.register(f.name, word)
            line_of = lambda s: self.lines.setdefault((f.file, s.line), len(self.lines))
            for s in f.steps:
                line, op, args = line_of(s), s.op, s.args
                add = lambda name, d=0, a=0, b=0, e=0: self.steps.append([OPS[name], d, a, b, e, line])
                to = [reg(t) for t in s.to]
                if op == "label":
                    labels[args[0]] = len(self.steps)
                elif op in ("go", "if", "unless"):
                    jumps.append((len(self.steps), labels, args[-1]))
                    add(op, 0, reg(args[0]) if op != "go" else 0)
                elif op == "call":
                    other = self.program.functions.get(args[0])
                    if other is None or len(args) - 1 != len(other.params) or len(to) not in (0, len(other.returns)):
                        raise Wrong(f"{f.name} calls {args[0]}, and that is not there or wants something else")
                    for a, p in zip(args[1:], other.params):
                        add("more", self.register(other.name, p), reg(a))
                    calls.append((len(self.steps), other.name))
                    add("call", self.back[other.name])
                    for k, t in enumerate(to):
                        add("more", t, self.results[other.name] + k)
                elif op == "ret":
                    for k, a in enumerate(args):
                        add("more", self.results[f.name] + k, reg(a))
                    add("ret", 0, self.back[f.name])
                elif op.startswith("each"):
                    jumps.append((len(self.steps), labels, args[1] + " after"))
                    add("each", to[0], self.memory(args[0]), 0, ("each", "each gpu", "each trip", "each again").index(op))
                elif op == "done":
                    add("done")
                    labels[args[0] + " after"] = len(self.steps)
                    labels[args[0]] = len(self.steps) - 1
                elif op == "get":
                    add("get", to[0], self.field(args[0]), reg(args[1]))
                elif op == "spill":
                    add("spill", 0, self.field(args[0]), reg(args[1]), reg(args[2]))
                elif op == "put":
                    add("put", 0, self.field(args[0]), reg(args[1]), reg(args[2]))
                elif op == "count":
                    add("count", to[0], self.memory(args[0]))
                elif op in ("setcount", "check"):
                    add(op, 0, self.memory(args[0]), reg(args[1]))
                elif op == "append":
                    for k, a in enumerate(args[1:]):
                        add("more", trays[args[0]] + k, reg(a))
                    add("append", 0, self.memory(args[0]))
                elif op in ("reset", "search"):
                    add(op, 0, self.memory(args[0]))
                elif op in ("copy", "mail", "samecount"):
                    add(op, 0, *map(self.memory, args))
                elif op == "sametext":
                    add(op, to[0], *map(reg, args[:3]))
                    add("more", 0, reg(args[3]))
                elif op == "words":
                    add(op, to[0], self.string(args[0]), 0, to[1])
                elif op == "part":
                    add(op, to[0], self.memory(args[0]), reg(args[1]), to[1])
                    add("more", 0, reg(args[2]))
                elif op == "touching":
                    add(op, to[0], self.memory(args[0]), reg(args[1]), reg(args[2]))
                elif op in ("begin", "give", "sort", "turn"):
                    add(op, to[0] if to else 0, self.turns.setdefault(args[0], len(self.turns)), *map(reg, args[1:]))
                elif op == "inside":
                    add(op, 0, reg(args[0]), reg(args[1]), self.string(args[2]))
                elif op == "tell":
                    add(op, 0, self.string(args[1]), self.string(args[0]))
                    add("more", 0, *map(reg, args[2:5]))
                elif op == "piece":
                    add(op, 0, reg(args[1]), reg(args[2]) if len(args) > 2 else 0, len(args) - 1)
                elif op == "addtext":
                    add(op, 0, self.memory(args[0]), reg(args[1]), reg(args[2]))
                elif op == "landed":
                    add(op, to[0], self.memory(args[0]))
                elif op in ("load", "save", "ahead"):
                    add(op, to[0] if to else 0, self.memory(args[0]), reg(args[1]) if args[1:] else 0, len(args) - 1)
                    if len(args) > 2:                               # after an int64: its high half
                        add("more", 0, reg(args[2]))
                elif op == "broken":
                    add(op, 0, self.string(args[1]), self.back[f.name] if args[0] == "expects" else 0)
                elif op in ("stop", "cannot"):
                    add(op, 0, self.string(args[0]))
                elif op == "stopwith":
                    add(op, 0, self.memory(args[0]))
                elif op in WIDE:                                    # see OP_wide in vm.c
                    a = [reg(x) for x in args] + [0] * (4 - len(args))
                    add("wide", to[0], a[0], a[1], a[2])
                    add("more", to[1] if len(to) > 1 else 0, a[3], WIDE.index(op))
                elif op == "outside":
                    for t in to[1:]:
                        add("more", t, reg("0"))
                    add(op, to[0] if to else 0, self.string(args[0]))
                else:
                    add(op, to[0] if to else 0, *map(reg, args))
        for at, labels, name in jumps:
            if name not in labels:
                raise Wrong(f"there is no {name} to go to")
            self.steps[at][3] = labels[name]
        for at, name in calls:
            self.steps[at][3] = self.starts[name]

    def registers(self, count):
        self.first += [0] * count
        return len(self.first) - count

    def register(self, function, word):
        if middle.is_number(word):
            value = bits(word)
            if value not in self.numbers:
                self.numbers[value] = self.registers(1)
                self.first[self.numbers[value]] = value
            return self.numbers[value]
        mine = self.names[function]
        if word not in mine:
            mine[word] = self.registers(1)
        return mine[word]

    def memory(self, name):
        if name not in self.memories:
            raise Wrong(f"there is no memory called {name}")
        return self.memories[name][0]

    def field(self, name):
        if name not in self.column:
            raise Wrong(f"there is no {name} in memory")
        return self.column[name]

    def string(self, words):
        return self.strings.setdefault(words, len(self.strings))

    def build(self, cores, gpu, first_core, watches, fetches):
        """Everything as C wants it. self.keep holds on to it, because C does not."""
        memories = (MemoryC * max(1, len(self.memories)))()
        for name, (index, first, m) in self.memories.items():
            box = [self.column[f"{name}.{part}.{axis}"] for part in m.box for axis in "xyz"] or [-1] * 6
            memories[index] = MemoryC(*self.addresses[name], 0 if m.is_room else m.room, m.room, len(m.fields), first, self.trays[name], m.is_room,
                                      bits(m.start), (c.c_int32 * 6)(*box))
        texts = [w.encode() for w in self.strings]
        places, at = [], self.data_size
        for t in texts:
            places.append(at)
            at += len(t)
        data = (c.c_uint8 * (at + 8))()
        for place, t in zip(places, texts):
            c.memmove(c.addressof(data) + place, t, len(t))
        columns = (ColumnC * max(1, len(self.columns)))(*[ColumnC(place, following, size, m, kind == "float") for _, kind, place, following, size, m in self.columns])
        steps = (StepC * len(self.steps))(*[StepC(*s) for s in self.steps])
        many = lambda kind, n: (kind * max(1, n))()
        self.of_line, self.of_column, self.of_memory = many(CountsC, len(self.lines)), many(CountsC, len(self.columns)), many(BroughtC, len(self.memories))
        self.values, self.log = (c.c_uint32 * len(self.first))(*self.first), many(FetchC, fetches)
        self.asked = many(c.c_int64, len(texts))
        answers = (c.c_uint32 * max(1, len(texts)))(*[bits(str(self.answers.get(w, 0))) for w in self.strings])
        more = many(c.c_uint32, len(self.first) * cores)
        turns, starts = many(TurnsC, len(self.turns)), (c.c_int64 * max(1, len(texts)))(*places)
        sizes = (c.c_int32 * max(1, len(texts)))(*map(len, texts))
        timings, ready = (c.c_uint8 * (LIB.vm_timing_size() * cores))(), (c.c_int64 * (len(self.first) * cores))()
        habits = (c.c_int64 * (2 << 14))()
        self.keep = [habits, timings, ready, memories, data, columns, steps, answers, more, turns, starts, sizes]
        self.c_memories = memories
        self.ahead = {}                 # load ... meanwhile: memory -> (name, after), until it has landed
        p = lambda thing: c.cast(thing, c.c_void_p)
        self.m = MachineC(p(steps), p(columns), p(memories), p(self.of_line), p(self.of_column), p(self.of_memory), p(data), p(self.values), p(turns),
                          self.world.at, p(self.asked), p(answers), p(starts), p(sizes), p(self.log), p(timings), p(ready), SpeedsC(*SPEEDS), p(habits), len(self.lines), len(self.columns), len(self.memories),
                          len(self.first), len(self.steps), len(self.turns), self.me, first_core, cores, watches, gpu, self.program.small_is_zero, fetches)
        self.m.each_registers, self.m.stop_line, self.m.last_line = p(more), -1, -1
        for name, (_, first, m) in self.memories.items():
            if m.start != "0":
                for row in range(m.room):
                    LIB.vm_put(self.m, first, row, bits(m.start))
            for at, value in enumerate(m.values):
                LIB.vm_put(self.m, first + at % len(m.fields), at // len(m.fields), bits(value))
        self.where_of = {index: where for where, index in self.lines.items()}

    # Running

    def begin(self, name, *args):
        f = self.program.functions.get(name.replace(".", "_"))
        if f is None:
            raise Wrong(f"there is no function called {name}")
        if len(args) != len(f.params):
            raise Wrong(f"{name} wants {len(f.params)} numbers: {', '.join(f.params) or 'none'}")
        for p, a in zip(f.params, args):
            self.values[self.register(f.name, p)] = struct.unpack("<I", struct.pack("<f", a))[0] if isinstance(a, float) else int(a) & 0xffffffff
        self.values[self.back[f.name]] = 0
        self.from_time = LIB.vm_time(self.m)
        self.m.at, self.m.status, self.running, self.m.told_count = self.starts[f.name], RUNNING, f, 0

    def run(self, steps=1 << 62):
        """At most this many steps. True if there is more to do."""
        status = LIB.vm_run(self.m, steps)
        while status == ASKS:
            self.load_file()
            status = LIB.vm_run(self.m, steps)
        if status == WRONG:
            raise Wrong(self.message())
        return status != FINISHED

    def file_of(self, index, memory):
        """What save writes, as python/compiler/files.c does: bytes as they are, or made by plexi, the shape, how many, and the items"""
        name, (_, _, m) = next((name, one) for name, one in self.memories.items() if one[0] == index)
        if m.fields[0][1] == "byte":
            return c.string_at(self.m.data + memory.at, memory.count)
        shape = m.fields[0][1] if len(m.fields) == 1 and not m.fields[0][0] else "{" + ", ".join(f"{kind} {field}" for field, kind in m.fields) + "}"
        raw = self.raw(name)
        return f"made by plexi\n{shape}\n".encode() + struct.pack(f"<i{len(raw)}I", memory.count, *raw)

    def load_file(self):
        name = b""
        for piece in self.m.told[:self.m.told_count]:
            start, count = piece.values[0], piece.values[1]
            name += str(number(start, "int")).encode() if piece.kind == 1 else c.string_at(self.m.data + start, count)
        op, to, index, after, is_after, *_ = self.steps[self.m.at]
        if is_after:
            after = number(self.current()[after], "int")
            if is_after == 2:                           # an int64: the high half is in the next step
                after = (after & 0xffffffff) + number(self.current()[self.steps[self.m.at + 1][2]], "int") * 2 ** 32
        if op == OPS["ahead"]:                          # load ... meanwhile: nothing in between can change this memory, so it is read at landed
            self.ahead[index] = name, after
            self.m.told_count, self.m.status = 0, RUNNING
            self.m.at += 1 + (is_after == 2)
            return
        if op == OPS["landed"]:
            (name, after), is_after = self.ahead.pop(index), 1
        memory, file = self.c_memories[index], self.home / name.decode()
        if op == OPS["save"]:
            good = bool(name)                           # an empty name is the arguments, and they are only read
            if self.saves and good:
                try:
                    fresh = file.with_name(file.name + ".new")
                    fresh.write_bytes(self.file_of(index, memory))
                    fresh.rename(file)
                except OSError:
                    good = False
            self.current()[to] = good
            self.m.told_count, self.m.status = 0, RUNNING
            self.m.at += 1
            return
        if is_after and (file.is_file() if name else True):     # as many as there are, or as fit. Only that part is read, so a file can be bigger than memory
            each = 1 if next(m for i, _, m in self.memories.values() if i == index).fields[0][1] == "byte" else 4
            size = file.stat().st_size if name else len(self.arguments)
            many = min(memory.room, (size - after) // each) if 0 <= after <= size else -1
            if many >= 0:
                if name:
                    with file.open("rb") as opened:
                        opened.seek(after)
                        found = opened.read(many * each)
                else:
                    found = self.arguments[after:after + many * each]
                c.memmove(self.m.data + memory.at, found, many * each)
                memory.count = many if memory.is_room else memory.count
            self.current()[to] = many >= 0
            self.m.told_count, self.m.status = 0, RUNNING
            self.m.at += 1 + (is_after == 2)
            return
        found = file.read_bytes() if name and file.is_file() else None if name else self.arguments
        good = found is not None and (len(found) <= memory.room if memory.is_room else len(found) == memory.room)
        if good:
            c.memmove(self.m.data + memory.at, found, len(found))
            memory.count = len(found)
        self.current()[to] = good
        self.m.told_count, self.m.status = 0, RUNNING
        self.m.at += 1 + (is_after == 2)

    def call(self, name, *args):
        self.begin(name, *args)
        self.run()
        out = [number(self.values[self.results[self.running.name] + k], kind) for k, kind in enumerate(self.running.returns)]
        return out[0] if len(out) == 1 else out or None

    def forget(self):
        """Start counting again. What is in the caches stays there."""
        LIB.vm_count_what_is_left(self.m)
        for table in (self.of_line, self.of_column, self.of_memory, self.asked):
            c.memset(table, 0, c.sizeof(table))
        for name in ("total", "trips", "gpu_rows", "could_go", "could_trips", "log_count"):
            setattr(self.m, name, 0)
        c.memset(self.m.core_steps, 0, c.sizeof(self.m.core_steps))

    def where(self, at=None, line=None):
        file, number = self.where_of[self.steps[self.m.at if at is None else at][5]]
        return f"line {number}" if file == "main" else f"{file}.plexi, line {number}"

    def message(self):
        """The same words as the program in C."""
        _, a, b, e = self.m.wrong
        op, *_ = self.steps[self.m.at]
        op = next(n for n, i in OPS.items() if i == op)
        where, strings = self.where(), list(self.strings)
        shown = [m.shown for _, _, m in self.memories.values()]
        if op == "check":
            return f"{where}: {shown[a]}.{b} does not exist, {shown[a]} has {e} items"
        if op in ("append", "mail", "addtext"):
            return f"{'delivering messages' if op == 'mail' else where}: {shown[a]} is full, it has room for {b}"
        if op in ("div", "rest", "wide"):                  # wide: divl or restl
            return f"{where}: this divides by 0"
        if op == "samecount":
            counts = [self.c_memories[i].count for i in (a, b)]
            return f"{where}: {shown[a]} has {counts[0]} items and {shown[b]} has {counts[1]}, so they cannot go together"
        if op == "part":
            return f"{where}: part({shown[a]}, {b}, {e}) goes outside {shown[a]}, which has {self.c_memories[a].count} bytes"
        if op == "inside":
            return f"{where}: a {strings[e]} has no part {a}, the last one is {b - 1}"
        if op == "stop":
            return f"{where}: {strings[a]}"
        if op == "stopwith":
            name = next(n for n, (i, _, _) in self.memories.items() if i == a)
            return f"{where}: " + bytes(self.raw(name)).decode("utf-8", "replace")
        if op == "broken":
            if self.steps[self.m.at][3]:                    # expects: it is about who asked
                back = self.current()[self.steps[self.m.at][3]]
                where = self.where(back - 1) if back else "C code"
            told = []
            for one in self.m.told[:self.m.told_count]:
                kind = strings[one.kind]
                values = [words_of(number(v, "float" if kind == "vec3" else kind), "float" if kind == "vec3" else kind) for v in one.values]
                told.append(f"{strings[one.words]} is " + (f"vec3({', '.join(values)})" if kind == "vec3" else values[0]))
            return f"{where}: {strings[a]}" + (f", but {', '.join(told)}" if told else "")
        if op == "cannot":
            return f"{where}: the slow machine cannot {strings[a]} yet"
        return f"{where}: the slow machine does not know what to do with {op}"

    # Looking

    def current(self):
        """The registers of the core that is at work."""
        if self.m.busy and self.m.each_turn:
            return (c.c_uint32 * len(self.first)).from_address(self.m.each_registers + self.m.each_turn * len(self.first) * 4)
        return self.values

    def function_at(self, at=None):
        at = self.m.at if at is None else at
        return max((n for n in self.starts if self.starts[n] <= at), key=self.starts.get, default=None)

    def names_now(self):
        """{name: number} for the function where it is. A register does not know what kind of number it holds, so both ways to read it are there."""
        values, out = self.current(), {}
        for name, at in self.names[self.function_at()].items():
            if not name.startswith("%"):
                value = values[at]
                whole, real = number(value, "int"), number(value, "float")
                out[name] = whole if abs(whole) < 1 << 23 or real != real or not 1e-9 < abs(real) < 1e12 else real
        return out

    def items(self, memory, most=None):
        """What is in memory: a list with a list for each item."""
        _, first, m = self.memories[memory]
        count = self.c_memories[self.memories[memory][0]].count
        return [[number(LIB.vm_get(self.m, first + k, row), kind) for k, (_, kind) in enumerate(m.fields)] for row in range(count if most is None else min(most, count))]

    def raw(self, memory):
        """The same as items, but as bits."""
        index, first, m = self.memories[memory]
        return [LIB.vm_get(self.m, first + k, row) for row in range(self.c_memories[index].count) for k in range(len(m.fields))]

    def set(self, memory, row, field, value):
        LIB.vm_put(self.m, self.field(f"{memory}.{field}".rstrip(".")), row, bits(str(value)))

    def summary(self):
        """Everything that was counted, as plain numbers."""
        LIB.vm_count_what_is_left(self.m)
        get = lambda one: {n: getattr(one, n) for n in COUNTS}
        ns = lambda one: {n: round(in_ns(one[n])) if n in ("time", "for_far", "for_near", "for_guess", "for_write") else one[n] for n in one}
        lines = [{"file": self.where_of[i][0], "line": self.where_of[i][1], **ns(get(one))} for i, one in enumerate(self.of_line) if one.steps or one.reads]
        memory = {}
        for i, (name, kind, *_) in enumerate(self.columns):
            one = ns(get(self.of_column[i]))
            one = {n: one[n] for n in ("reads", "writes", "near", "far", "surprise", "near_puts", "far_puts", "taken", "gpu", "time")}
            if one["reads"] or one["writes"]:
                memory[name] = one
        used = {}
        for name, (index, _, m) in self.memories.items():
            b = self.of_memory[index]
            if b.brought:
                used[name] = {"brought_bytes": b.brought * 4, "used_bytes": b.used * 4, "packing": self.packing.get(name, m.packing)}
        whole = {n: sum(line[n] for line in lines) for n in COUNTS}
        slow = [f"{file}:{line}" for file, line in self.program.looks_at_all if any(r["file"] == file and r["line"] == line for r in lines)]
        return {"steps": self.m.total, **{n: whole[n] for n in COUNTS[1:]}, "ns": round(in_ns(LIB.vm_time(self.m) - self.from_time)), "cores": list(self.m.core_steps[:self.m.cores]),
                "gpu_trips": self.m.trips, "gpu_rows": self.m.gpu_rows, "could_go_to_gpu": self.m.could_go, "could_trips": self.m.could_trips,
                "lines": sorted(lines, key=lambda r: (-r["time"], -r["steps"])), "memory": memory, "lines_brought": used,
                "outside": {w: n for w, n in zip(self.strings, self.asked) if n}, "looks_at_all": slow}

    def fetches(self):
        """[(where, memory, row, how far, core)] of what was written down."""
        far = ("in the small cache", "from the big cache", "from memory, in a row", "from memory, by surprise")
        return [(self.where(f.step), self.columns[f.column][0], f.row, far[f.level], f.core) for f in self.log[:self.m.log_count]]


def load(path):
    """(program, {file: source})"""
    path = Path(path)
    if path.suffix == ".middle":
        return middle.read(path.read_text()), {}
    files = read_files(path)
    return middle.lower(understand(files)), files


# Two programs at once

def side_by_side(runs, cores=1, first_cores=(0, 1), slice_=200):
    """Each run is (program, [(function, args)], options). All but the last function are done before, alone. Returns the machines after that."""
    world, machines = World(), []
    for (program, calls, options), first in zip(runs, first_cores):
        machine = Machine(program, cores=cores, world=world, first_core=first, **options)
        for name, args in calls[:-1]:
            machine.call(name, *args)
        machines.append(machine)
    for machine, (_, calls, _) in zip(machines, runs):
        machine.forget()
        machine.begin(calls[-1][0], *calls[-1][1])
    busy = list(machines)
    while busy:
        busy = [m for m in busy if m.run(slice_)]
    return machines


# In words

def many(n):
    return f"{n / 1e9:.2f} billion" if n >= 1e9 else f"{n / 1e6:.2f} million" if n >= 1e6 else f"{n:,}"


def time_of(ns):
    return f"{ns / 1e6:.2f} ms" if ns >= 1e5 else f"{ns / 1e3:.1f} us" if ns >= 100 else f"{ns:.0f} ns"


def source_line(sources, file, line):
    rows = sources.get(file, "").splitlines()
    return rows[line - 1].split("//")[0].strip() if 0 < line <= len(rows) else ""


def told(machine, name, most=12):
    s, out = machine.summary(), []
    out.append(f"{name}: about {time_of(s['ns'])}, by a clock that is a guess. {many(s['steps'])} small steps")
    on_cores, misses = s["reads"] + s["writes"] - s["gpu"], s["near"] + s["far"] + s["near_puts"] + s["far_puts"]
    if s["gpu"]:
        out.append(f"  {many(s['gpu'])} reads and writes on the GPU, in {s['gpu_trips']} trips. How long the GPU takes is not known here, and not in that time")
    if on_cores:
        out.append(f"  it read {many(s['reads'])} and wrote {many(s['writes'])} times. {(on_cores - misses) / on_cores:.1%} was there already, "
                   f"{many(s['near'] + s['near_puts'])} came from the big cache, {many(s['far'] + s['far_puts'])} from memory")
    if s["jumps"]:
        out.append(f"  it jumped or not {many(s['jumps'])} times, and guessed wrong {many(s['guessed'])} times")
    if s["taken"]:
        out.append(f"  {many(s['taken'])} times another core had just written the line, so it had to come from there")
    if len(s["cores"]) > 1:
        out.append(f"  steps by core: {', '.join(many(n) for n in s['cores'])}")
    if s["could_go_to_gpu"] and not s["gpu"]:
        out.append(f"  {s['could_go_to_gpu']} times something could go to the GPU, in {s['could_trips']} trips. See --gpu")
    whole = max(1, sum(r["time"] for r in s["lines"]))
    out += ["", f"{'what takes the time':<62}{'time':>6}  because of"]
    for r in s["lines"][:most]:
        place = f"{r['file']}:{r['line']}" if r["line"] else "made by plexi"
        why = [(r["for_far"], "memory"), (r["for_near"], "the big cache"), (r["for_guess"], "wrong guesses"), (r["for_write"], "a number that was still being written")]
        why = [(t, w) for t, w in why + [(r["time"] - sum(t for t, _ in why), "work")] if t > r["time"] * 0.1]
        out.append(f"{place + '  ' + source_line(machine.sources, r['file'], r['line']):<62.60}{r['time'] / whole:>6.1%}  "
                   + ", ".join(f"{w} {t / r['time']:.0%}" for t, w in sorted(why, reverse=True)))
    out += ["", f"{'memory':<28}{'read':>14}{'written':>14}{'big cache':>14}{'far, in a row':>15}{'far, surprise':>15}{'far, written':>14}{'held up':>10}"]
    for name, r in sorted(s["memory"].items(), key=lambda pair: (-pair[1]["time"], -pair[1]["reads"] - pair[1]["writes"]))[:most]:
        out.append(f"{name:<28}{many(r['reads']):>14}{many(r['writes']):>14}{many(r['near'] + r['near_puts']):>14}{many(r['far'] - r['surprise']):>15}"
                   f"{many(r['surprise']):>15}{many(r['far_puts']):>14}{time_of(r['time']):>10}")
    waste = [(n, u) for n, u in s["lines_brought"].items() if u["brought_bytes"] >= 64 * KB and u["used_bytes"] < u["brought_bytes"] * 0.7]
    out += [""] * bool(waste)
    for n, u in sorted(waste, key=lambda pair: pair[1]["used_bytes"] - pair[1]["brought_bytes"])[:most]:
        out.append(f"of what came along from {n}, packed by {u['packing']}, only {u['used_bytes'] / u['brought_bytes']:.0%} was used before it was thrown out")
    if s["looks_at_all"]:
        out += ["", f"At {', '.join(s['looks_at_all'])} the real program finds things with notes. Here it looks at all of them, so those lines look worse than they are"]
    if s["outside"]:
        out += ["", "asked outside, and the answer was always 0: " + ", ".join(f"{w} {n}x" for w, n in s["outside"].items())]
    return "\n".join(out)


def calls_of(words):
    out = []
    for word in words:
        found = re.fullmatch(r"\s*([\w.]+)\s*(?:\((.*)\))?\s*", word)
        if not found:
            raise Wrong(f"'{word}' should look like sort() or fill(0, 1)")
        out.append((found[1], [float(a) if re.search(r"[.e]", a) else int(a) for a in re.findall(r"[^\s,]+", found[2] or "")]))
    return out


def beside(runs, names, out=print):
    """Alone, then together in one half of the processor, then each in its own half."""
    ways = {"alone": [side_by_side([run])[0] for run in runs], "in one half": side_by_side(runs), "each its own half": side_by_side(runs, first_cores=(0, 6))}
    found = {way: [m.summary() for m in machines] for way, machines in ways.items()}
    together = ways["in one half"]
    result = {"ways": {way: dict(zip(names, [{k: s[k] for k in ("ns", "steps", "near", "far", "surprise", "far_puts")} for s in all_])) for way, all_ in found.items()},
              "pushed_out": {f"{names[a]} by {names[b]}": together[0].world.pushed(together[a], together[b]) for a, b in ((0, 1), (1, 0))}}
    if out:
        out(f"{'':<34}{'way':<20}{'time':>12}{'big cache':>14}{'read far':>14}{'written far':>14}")
        for k, name in enumerate(names):
            for way, all_ in found.items():
                s = all_[k]
                out(f"{name if way == 'alone' else '':<34.32}{way:<20}{time_of(s['ns']):>12}{many(s['near'] + s['near_puts']):>14}{many(s['far']):>14}{many(s['far_puts']):>14}")
        for words, n in result["pushed_out"].items():
            out(f"in one half, lines of {words} thrown out of the big cache: {many(n)}")
    return result


def main():
    words, options = [], {"cores": 1, "gpu": False, "pack": {}, "fetches": 0, "stop": None, "beside": None, "json": False, "text": False, "save": False}
    args = sys.argv[1:]
    while args:
        word = args.pop(0)
        if word in ("--gpu", "--json", "--text", "--save"):
            options[word[2:]] = True
        elif word in ("--cores", "--fetches"):
            options[word[2:]] = int(args.pop(0))
        elif word == "--pack":
            name, _, how = args.pop(0), args.pop(0), args.pop(0)
            options["pack"][name] = how
        elif word == "--stop":
            file, line = args.pop(0).split(":")
            options["stop"] = file.removesuffix(".plexi"), int(line)
        elif word == "--beside":
            options["beside"], args = args, []
        else:
            words.append(word)
    if not words:
        print(__doc__)
        return 1
    try:
        program, sources = load(words[0])
        home = Path(words[0]) if Path(words[0]).is_dir() else Path(words[0]).parent
        if options["text"]:
            print(program.text(), end="")
            return 0
        calls = calls_of(words[1:]) or [("start", [])]
        if options["beside"]:
            other, _ = load(options["beside"][0])
            runs = [(program, calls, {}), (other, calls_of(options["beside"][1:]), {})]
            result = beside(runs, [f"{Path(p).stem} {w[-1][0]}" for p, w in ((words[0], calls), (options["beside"][0], runs[1][1]))], None if options["json"] else print)
            if options["json"]:
                print(json.dumps(result, indent=1))
            return 0
        machine = Machine(program, options["cores"], options["gpu"], options["pack"], fetches=options["fetches"], sources=sources, home=home, saves=options["save"])
        for name, values in calls[:-1]:
            machine.call(name, *values)
        machine.forget()
        machine.begin(calls[-1][0], *calls[-1][1])
        if options["stop"]:
            if options["stop"] not in machine.lines:
                raise Wrong(f"nothing happens at {options['stop'][0]}:{options['stop'][1]}")
            machine.m.stop_line = machine.lines[options["stop"]]
        machine.run()
        if machine.m.status == AT_LINE:
            print(f"at {machine.where()}, after {many(machine.m.total)} steps, in {machine.program.functions[machine.function_at()].shown}")
            for name, value in machine.names_now().items():
                print(f"    {name} = {words_of(value, 'float' if isinstance(value, float) else 'int')}")
            return 0
        result = [number(machine.values[machine.results[machine.running.name] + k], kind) for k, kind in enumerate(machine.running.returns)]
        if options["json"]:
            print(json.dumps({"result": result, **machine.summary(), "fetches": machine.fetches()}, indent=1))
            return 0
        print(told(machine, calls[-1][0]))
        if result:
            print("\nit gives back", *result)
        for where, name, row, far, core in machine.fetches():
            print(f"    {where:<28} {name}[{row}] {far}")
    except (Wrong, CompileError, ValueError, OSError) as error:
        print(error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
