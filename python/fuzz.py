"""Differential fuzzing: random small programs, run every way Plexi can run them, and the bits compared (docs/PLAN.md 82, docs/FUZZ.md)

./plexi fuzz 200                  200 programs from seed 1, 3 at a time
./plexi fuzz 500 7                500 programs from seed 7
./plexi fuzz 500 7 --helpers 2    with 2 at a time
./plexi fuzz show 123             the program of seed 123, and what each way saved
./plexi fuzz file F.plexi         one program of your own (a folder or a file), every way

A program is well typed by the way it is made: ints, floats, doubles, + - * /, maths.sin, exp and log, root, comparisons, when, count,
memory with rows, each over rows, sum, and slopes (d f(x) / d x). At the end it writes every variable and all of memory to out as raw
bits (as_bits), and one line of text ("${x, 6}"), and saves it. Each way must save the same bytes.

The ways. Python's compiler: its slow machine (py-vm), its C on one core (py-c1), on all cores (py-cores), with memory on the Metal
GPU (py-metal). Ours (selfhost, built natively once in build/fuzz): the slow machine on our middle (own-vm), our C on one core with
the address and undefined sanitizers (own-c1), on all cores (own-cores), our WebAssembly (wasm), and the slow machine written in
Plexi, as WebAssembly (run.plexi, for every 4th program, and never with doubles). Vulkan (own-vulkan) when selfhost.vulkan() finds it.

A difference is made small on its own: statements go, blocks are opened, expressions become a constant or one of their parts, as
long as the same two ways still differ. What is left goes in python/tests/fuzz_found/.
"""
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "python"))

import play                                              # noqa: E402
import selfhost                                          # noqa: E402
import vm                                                # noqa: E402
from compiler import CompileError, emit, middle, read_files, understand          # noqa: E402

TOOLS = HERE / "build" / "fuzz"
FOUND = HERE / "python" / "tests" / "fuzz_found"
OWN_PARTS = {"to_c": ("middle", "kernels", "to_c"), "to_wasm": ("middle", "to_wasm"), "to_spirv": ("middle", "kernels", "to_spirv")}
PYTHON_WAYS = ("py-vm", "py-c1", "py-cores", "py-metal")
OWN_WAYS = ("own-vm", "own-c1", "own-cores", "wasm", "run.plexi", "own-vulkan")
ALL_WAYS = PYTHON_WAYS + OWN_WAYS
SECONDS = 60                                              # a program that runs longer is stuck: that is a difference too
VULKAN = selfhost.vulkan()
MATHS = (HERE / "packages/maths/maths.plexi").read_text()


# ---------------------------------------------------------------- our compiler, as programs of C

def tools():
    """plexi, to_c, to_wasm (and to_spirv with Vulkan) as programs, made by the seed from today's source, as selfhost/build.sh does. Made again when a source is newer"""
    TOOLS.mkdir(parents=True, exist_ok=True)
    sources = [HERE / name for name in selfhost.BEHIND_EACH_OTHER[0]] + list((HERE / "selfhost").glob("*.plexi")) + list((HERE / "selfhost").glob("*.h"))
    newest = max(p.stat().st_mtime for p in sources)
    wanted = ["plexi", "to_c", "to_wasm", "run.wasm"] + (["to_spirv"] if VULKAN else [])
    if all((TOOLS / w).exists() and (TOOLS / w).stat().st_mtime > newest for w in wanted):
        return
    seed = HERE / "selfhost" / "seed"

    def to_program(c, program):
        subprocess.run(["nice", "cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-w", f"-I{HERE / 'selfhost'}", str(c), "-lm", "-o", str(program)], check=True)

    def through(compiler, writer, text, name):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "program.plexi").write_text(text)
            subprocess.run(["nice", str(compiler)], cwd=folder, check=True)
            said = (Path(folder) / "program.middle").read_text()
            if not said.startswith("middle"):
                raise SystemExit(f"our compiler says no to itself: {said[:300]}")
            subprocess.run(["nice", str(writer)], cwd=folder, check=True)
            return (Path(folder) / name).read_bytes()

    to_program(seed / "plexi.c", TOOLS / "seed_plexi")
    to_program(seed / "to_c.c", TOOLS / "seed_to_c")
    (TOOLS / "new_plexi.c").write_bytes(through(TOOLS / "seed_plexi", TOOLS / "seed_to_c", selfhost.source(), "program.c"))
    to_program(TOOLS / "new_plexi.c", TOOLS / "plexi")
    parts = lambda name: "".join((HERE / f"selfhost/{f}.plexi").read_text() for f in OWN_PARTS.get(name, ("middle", name)))
    for name in ["to_c", "to_wasm"] + (["to_spirv"] if VULKAN else []):
        (TOOLS / f"new_{name}.c").write_bytes(through(TOOLS / "plexi", TOOLS / "seed_to_c", parts(name), "program.c"))
        to_program(TOOLS / f"new_{name}.c", TOOLS / name)
    (TOOLS / "run.wasm").write_bytes(through(TOOLS / "plexi", TOOLS / "to_wasm", parts("run"), "program.wasm"))


def own_middle(files):
    """What our compiler makes of it: (middle, None), or (None, what it says)"""
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "program.plexi").write_text(selfhost.together(files))
        subprocess.run(["nice", str(TOOLS / "plexi")], cwd=folder, capture_output=True, timeout=SECONDS)
        said = (Path(folder) / "program.middle").read_text() if (Path(folder) / "program.middle").exists() else "(nothing)"
        return (said, None) if said.startswith("middle") else (None, said.strip())


def own_written(writer, text, name, folder):
    (folder / "program.middle").write_text(text)
    subprocess.run(["nice", str(TOOLS / writer)], cwd=folder, capture_output=True, timeout=SECONDS, check=True)
    return folder / name


# ---------------------------------------------------------------- running it

def run_program(command, folder):
    try:
        done = subprocess.run(["nice", *map(str, command)], cwd=folder, capture_output=True, text=True, timeout=SECONDS,
                              env={**os.environ, "MVK_CONFIG_LOG_LEVEL": "1"})
        return done.stderr.strip() or ("" if done.returncode == 0 else f"ended with {done.returncode}")
    except subprocess.TimeoutExpired:
        return f"still running after {SECONDS} s"


TRIPS = """#include <stdatomic.h>
#include <stdio.h>
extern atomic_int gpu_trips_;
__attribute__((destructor)) static void trips_told_(void) { FILE *f = fopen("trips", "w"); if (f) { fprintf(f, "%d", (int)gpu_trips_); fclose(f); } }
"""


def one_way(way, files, module, text, folder):
    """What this way said went wrong ("" if nothing). What it saved is in folder/out"""
    if way in ("py-vm", "own-vm"):
        try:
            vm.Machine(module[0] if way == "py-vm" else text, home=folder, saves=True).call("start")
            return ""
        except vm.Wrong as error:
            return str(error)
    if way in ("py-c1", "py-cores", "py-metal"):
        flags = {"py-c1": ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"], "py-cores": ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"], "py-metal": ["-DPLEXI_GPU=1"]}[way]
        header, code = module[1]
        (folder / "p.h").write_text(header)
        (folder / "p.c").write_text(code)
        gpu = play.on_gpu(folder / "p.c")
        if way == "py-metal":
            (folder / "trips.c").write_text(TRIPS)
            flags = flags + [str(folder / "trips.c")]
        subprocess.run(["nice", "cc", *play.FLAGS, "-w", "-DGAME=p", f'-DGAME_HEADER="{folder / "p.h"}"', "-iquote", str(folder), f"-I{HERE / 'host'}", str(folder / "p.c"),
                        *gpu, "-O2", *flags, str(HERE / "host/run.c"), "-o", str(folder / "p")], check=True, capture_output=True)
        said = run_program([folder / "p"], folder)
        if way == "py-metal" and not said and int((folder / "trips").read_text() or 0) == 0:
            return "nothing went to the GPU"
        return said
    if way in ("own-c1", "own-cores", "own-vulkan"):
        c = own_written("to_c", text, "program.c", folder)
        flags = {"own-c1": ["-DPLEXI_THREADS=0", "-fsanitize=address,undefined"], "own-cores": ["-DPLEXI_THREADS=1", "-pthread"], "own-vulkan": []}[way]
        if way == "own-vulkan":
            own_written("to_spirv", text, "program_spirv.h", folder)
            (folder / "trips.c").write_text(TRIPS)
            flags = ["-DPLEXI_GPU_HERE", "-DPLEXI_GPU=1", f"-I{folder}", f"-I{HERE / 'host'}", str(HERE / "host/gpu_vulkan.c"), str(folder / "trips.c"), *VULKAN]
        subprocess.run(["nice", "cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-w", *flags, f"-I{HERE / 'selfhost'}", str(c), "-lm", "-o", str(folder / "p")],
                       check=True, capture_output=True)
        return run_program([folder / "p"], folder)
    if way == "wasm":
        program = own_written("to_wasm", text, "program.wasm", folder)
        return run_program(wasm_command(program, folder), folder)
    if way == "run.plexi":
        (folder / "run.middle").write_text(text)
        return run_program(wasm_command(TOOLS / "run.wasm", folder), folder)
    raise ValueError(way)


def wasm_command(program, folder):
    node = shutil.which("node")
    return [node, HERE / "selfhost/host.js", program, folder] if node else [selfhost.JSC, HERE / "selfhost/host.js", "--", program, folder]


def ways_for(files, number):
    """The ways that make sense for this program"""
    text = files["main"] if isinstance(files, dict) else files         # packages (maths) have doubles of their own, and that is fine
    ways = ["py-vm", "py-c1", "py-cores", "own-vm", "own-c1", "own-cores", "wasm"]
    if "on gpu" in text and sys.platform == "darwin":
        ways.append("py-metal")
    if "on gpu" in text and VULKAN:
        ways.append("own-vulkan")
    if number % 4 == 0 and "double" not in text:
        ways.append("run.plexi")
    return ways


def run_all(files, ways):
    """{way: (what it saved, or None, what it said)}, or ("refused", python says, we say)"""
    python_said = own_said = module = text = None
    try:
        module = understand(files)
        module = (middle.lower(module), emit(module, "p"))
    except CompileError as error:
        python_said = str(error)
    except RecursionError:
        python_said = "(Python's compiler went too deep)"
    except Exception as error:                              # not a refusal: the compiler itself broke
        python_said = f"(Python's compiler broke: {type(error).__name__}: {error})"
    try:
        text, own_said = own_middle(files)
    except subprocess.TimeoutExpired:
        own_said = "(our compiler is still thinking)"
    if python_said or own_said:
        return ("refused", python_said, own_said)
    found = {}
    for way in ways:
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            try:
                said = one_way(way, files, module, text, folder)
            except subprocess.CalledProcessError as error:
                said = f"could not be built: {(error.stderr or b'').decode(errors='replace')[-400:]}"
            except subprocess.TimeoutExpired:
                said = "a step took too long"
            out = folder / "out"
            found[way] = (out.read_bytes() if out.exists() and not said else None, said)
    return found


def outcome(found):
    """A short name for each different thing that was saved or said"""
    return {way: ("saved " + hashlib.sha256(out).hexdigest()[:12]) if out is not None else "stops" for way, (out, said) in found.items()}


def differs(found):
    seen = outcome(found)
    return len(set(seen.values())) > 1


# ---------------------------------------------------------------- random programs

class E:
    """An expression: a form with holes ({0}, {1}) and the expressions in them, and its type"""
    def __init__(self, form, kind, *parts):
        self.form, self.kind, self.parts = form, kind, list(parts)

    def __str__(self):
        return self.form.format(*map(str, self.parts))

    def all(self):
        yield self
        for p in self.parts:
            yield from p.all()


CONSTANT = {"float": "1.5", "int": "2", "double": "as_double(1.5)", "bool": "true"}


class S:
    """A statement: a form with holes for expressions, and maybe a block inside"""
    def __init__(self, form, parts=(), inside=None, defines=None):
        self.form, self.parts, self.inside, self.defines = form, list(parts), inside, defines

    def lines(self, depth):
        pad = "    " * depth
        head = pad + self.form.format(*map(str, self.parts))
        if self.inside is None:
            return [head]
        return [head + " {"] + [line for s in self.inside for line in s.lines(depth + 1)] + [pad + "}"]


class Program:
    def __init__(self):
        self.memory, self.functions, self.body, self.shown = {}, [], [], []
        self.uses_maths = True

    def files(self):
        uses = "use maths\n" if self.uses_maths else ""
        layout = "layout pt {\n    float a\n    float b\n    int n\n}\n" if any(" pt" in m for m in self.memory.values()) else ""
        memory = "memory {\n    out = room for 200000 byte\n" + "".join(f"    {name} = {what}\n" for name, what in self.memory.items()) + "}\n"
        writers = ("def wi(int n) { add n as int to out }\n"
                   "def wf(float x) {\n    n = as_bits(x)\n    when x != x { n = 2143289344 }\n    when x > -1.17549435e-38 and x < 1.17549435e-38 { n = 0 }\n    wi(n)\n}\n"
                   + ("def wd(double d) {\n    f = as_float(d)\n    wf(f)\n    wf(as_float(d - as_double(f)))\n}\n" if "ds" in self.memory else ""))
        functions = "".join(f"def {name}({kind} {arg}) -> {kind} {{ return {body} }}\n" for name, kind, arg, body in self.functions)
        lines = [line for s in self.body + self.shown for line in s.lines(1)]
        main = uses + layout + memory + writers + functions + "def start() {\n" + "\n".join(lines) + "\n    save out to \"out\" otherwise { stop \"cannot save\" }\n}\n"
        return {"main": main, **({"maths": MATHS} if self.uses_maths else {})}

    def statements(self):
        """Every list of statements, with the statements in it: what can go"""
        lists = []

        def walk(items):
            lists.append(items)
            for s in items:
                if s.inside is not None:
                    walk(s.inside)
        walk(self.body)
        walk(self.shown)
        return lists

    def expressions(self):
        for items in self.statements():
            for s in items:
                for i, p in enumerate(s.parts):
                    yield s.parts, i
                    for e in p.all():
                        for j in range(len(e.parts)):
                            yield e.parts, j
        for k, f in enumerate(self.functions):
            yield self.functions, k


class Maker:
    """Random programs that are right, from a small grammar"""
    N = 16                                          # rows of each table

    def __init__(self, seed):
        self.luck = random.Random(seed)
        self.names = 0
        self.doubles = seed % 4 != 0                # every 4th has none, so the slow machine of run.plexi can run it too

    def name(self, start):
        self.names += 1
        return f"{start}{self.names}"

    def literal(self, kind):
        luck = self.luck
        if kind == "int":
            return E(luck.choice(["0", "1", "2", "3", "7", "-3", "100", "65535", "2147483647", "-2147483647", "46341"]), "int")
        if kind == "bool":
            return E(luck.choice(["true", "false"]), "bool")
        text = luck.choice(["0.5", "-2.25", "3.0", "0.1", "1e-3", "2.5e3", "6.674e-11", "100.0", "0.0", "-0.0", "1.0e20", "0.3333333"])
        if kind == "double":                    # 1.0e20 next to a double is refused (docs/FUZZ.md), so it is not made there
            text = text if text != "1.0e20" else "2.5e3"
        return E(f"as_double({text})" if kind == "double" else text, kind)

    def expression(self, kind, scope, depth, inside_each=False):
        """scope: [(name, kind)]. Doubles only where a double is wanted; a bare literal there is a double"""
        luck = self.luck
        e = lambda k, d=depth - 1: self.expression(k, scope, d, inside_each)
        names = [n for n, k in scope if k == kind]
        if depth <= 0 or luck.random() < 0.2:
            if names and luck.random() < 0.6:
                return E(luck.choice(names), kind)
            return self.literal(kind)
        if kind == "float":
            choices = [lambda: E("({0} + {1})", kind, e("float"), e("float")), lambda: E("({0} - {1})", kind, e("float"), e("float")),
                       lambda: E("({0} * {1})", kind, e("float"), e("float")), lambda: E("({0} / {1})", kind, e("float"), e("float")),
                       lambda: E("maths.sin({0})", kind, e("float")), lambda: E("maths.exp({0})", kind, e("float")),
                       lambda: E("maths.log({0})", kind, e("float")), lambda: E("root({0})", kind, e("float")),
                       lambda: E("as_float({0})", kind, e("int")), lambda: E("-({0})", kind, e("float")),
                       lambda: E("xs.{0}", kind, E(str(luck.randrange(self.N)), "int")), lambda: E("ps.{0}.a", kind, E(str(luck.randrange(self.N)), "int"))]
            if not inside_each and self.doubles:
                choices.append(lambda: E("as_float({0})", kind, e("double")))
            elif any(n == "i" for n, _ in scope):        # another row: of another table, or of its own
                choices.append(lambda: E(luck.choice(["xs", "ys"]) + ".(rest(i + {0}, " + str(self.N) + "))", kind, E(str(luck.randrange(1, 4)), "int")))
            for name, arg_kind, _, _ in self.functions_now:
                if arg_kind == "float":
                    choices.append(lambda name=name: E(name + "({0})", kind, e("float")))
            return luck.choice(choices)()
        if kind == "int":
            return luck.choice([lambda: E("({0} + {1})", kind, e("int"), e("int")), lambda: E("({0} - {1})", kind, e("int"), e("int")),
                                lambda: E("({0} * {1})", kind, e("int"), e("int")), lambda: E("({0} / {1})", kind, e("int"), E(luck.choice(["2", "3", "7", "-5"]), "int")),
                                lambda: E("rest({0}, {1})", kind, e("int"), E(luck.choice(["2", "5", "16", "1000"]), "int")),
                                lambda: E("as_int({0})", kind, e("float")), lambda: E("as_bits({0})", kind, e("float")),
                                lambda: E("ns.{0}", kind, E(str(luck.randrange(self.N)), "int")), lambda: E("ps.{0}.n", kind, E(str(luck.randrange(self.N)), "int"))])()
        if kind == "double":
            return luck.choice([lambda: E("({0} + {1})", kind, e("double"), e("double")), lambda: E("({0} - {1})", kind, e("double"), e("double")),
                                lambda: E("({0} * {1})", kind, e("double"), e("double")), lambda: E("({0} / {1})", kind, e("double"), e("double")),
                                lambda: E("root({0})", kind, e("double")), lambda: E("as_double({0})", kind, e("float")),
                                lambda: E("as_double({0})", kind, e("int")), lambda: E("maths.sin({0})", kind, e("double")),
                                lambda: E("maths.exp({0})", kind, e("double")), lambda: E("ds.{0}", kind, E(str(luck.randrange(4)), "int"))])()
        compare = luck.choice(["<", "<=", ">", ">=", "==", "!="])
        kinds = ["int", "float"] + ([] if inside_each or not self.doubles else ["double"])
        return luck.choice([lambda: (lambda k: E("({0} " + compare + " {1})", "bool", e(k), e(k)))(luck.choice(kinds)),
                            lambda: E("({0} and {1})", "bool", e("bool"), e("bool")), lambda: E("({0} or {1})", "bool", e("bool"), e("bool")),
                            lambda: E("not ({0})", "bool", e("bool"))])()

    def function(self, p):
        """def fK(float x) -> float, of x alone, maybe through another one before it"""
        name = self.name("f")
        body = self.expression("float", [("x", "float")], 3)
        p.functions.append((name, "float", "x", body))
        self.functions_now.append((name, "float", "x", body))

    def each(self, scope):
        """each over a table: its row changes, reading the row, i, other tables, and what was outside"""
        luck = self.luck
        inner = [(n, k) for n, k in scope if k in ("float", "int", "bool")]
        table = luck.choice(["xs", "ys", "ns", "ps"])
        where = f" where {self.expression('bool', inner + [('i', 'int')], 1, True)}" if luck.random() < 0.3 else ""
        if table == "ps":
            here = inner + [("i", "int"), ("p.a", "float"), ("p.b", "float"), ("p.n", "int")]
            items = [S("a = {0}", [self.expression("float", here, 3, True)])]
            if luck.random() < 0.6:
                items.append(S("n = {0}", [self.expression("int", here, 2, True)]))
            if luck.random() < 0.4:
                items.append(S("b = {0}", [self.expression("float", here, 2, True)]))
            return S("each ps as p at i" + where.replace("{", "{{").replace("}", "}}"), [], items)
        kind = "int" if table == "ns" else "float"
        here = inner + [("i", "int"), ("x", kind)]
        items = []
        if luck.random() < 0.4:
            local = self.name("t")
            items.append(S(local + " = {0}", [self.expression("float", here, 2, True)]))
            here = here + [(local, "float")]
        if luck.random() < 0.3:
            items.append(S("when {0}", [self.expression("bool", here, 1, True)], [S("x = {0}", [self.expression(kind, here, 2, True)])]))
        items.append(S("x = {0}", [self.expression(kind, here, 3, True)]))
        return S(f"each {table} as x at i" + where.replace("{", "{{").replace("}", "}}"), [], items)

    def statement(self, scope, depth, top):
        """One statement. At the top it may make a new variable (it goes in scope)"""
        luck = self.luck
        kinds = ["float", "float", "int", "bool"] + (["double"] if self.doubles else [])
        roll = luck.random()
        if top and (roll < 0.3 or not scope):
            kind = luck.choice(kinds)
            name = self.name({"float": "v", "int": "k", "double": "w", "bool": "b"}[kind])
            s = S(name + " = {0}", [self.expression(kind, scope, 3)], defines=(name, kind))
            scope.append((name, kind))
            return s
        changeable = [(n, k) for n, k in scope if not n.startswith("j")]
        if roll < 0.45 and changeable:
            name, kind = luck.choice(changeable)
            return S(name + " = {0}", [self.expression(kind, scope, 3)])
        if roll < 0.55 and depth < 2:
            return S("when {0}", [self.expression("bool", scope, 2)], [self.statement(scope, depth + 1, False) for _ in range(luck.randint(1, 2))])
        if roll < 0.65 and depth < 2:
            counter = self.name("j")
            inner = scope + [(counter, "int")]
            items = [self.statement(inner, depth + 1, False) for _ in range(luck.randint(1, 2))]
            if luck.random() < 0.5:
                table, kind = luck.choice([("xs", "float"), ("ns", "int")])
                items.append(S(f"{table}.({counter}) = {{0}}", [self.expression(kind, inner, 2)]))
            return S(f"count {counter} below {luck.choice([1, 3, 5, self.N])}", [], items)
        if roll < 0.78 and top:
            return self.each(scope)
        if roll < 0.84 and top:
            kind, total = luck.choice([("float", "sum(xs)"), ("float", "sum(ys)"), ("int", "sum(ns)"), ("float", "sum(ps.a)"), ("int", "sum(ps.n)")])
            name = self.name("v" if kind == "float" else "k")
            scope.append((name, kind))
            return S(f"{name} = {total}", defines=(name, kind))
        if roll < 0.92 and top and self.functions_now:
            f = luck.choice(self.functions_now)
            name = self.name("s")
            scope.append((name, "float"))
            return S(f"{name} = d {f[0]}({{0}}) / d x", [self.expression("float", scope[:-1], 2)], defines=(name, "float"))
        if roll < 0.96 and self.doubles:
            return S(f"ds.{luck.randrange(4)} = {{0}}", [self.expression("double", scope, 2)])
        return S(f"ps.{luck.randrange(self.N)}.b = {{0}}", [self.expression("float", scope, 2)])

    def program(self):
        luck, p = self.luck, Program()
        self.functions_now = []
        gpu = luck.random() < 0.6
        on = ", on gpu" if gpu else ""
        self.N = luck.choice([16, 16, 16, 100, 1000])
        p.memory = {"xs": f"{self.N} float{on}", "ys": f"{self.N} float{on}", "ns": f"{self.N} int{on}", "ps": f"{self.N} pt{on}", **({"ds": "4 double"} if self.doubles else {})}
        for _ in range(luck.randint(0, 2)):
            self.function(p)
        scope = []
        p.body.append(S("each xs as x at i {{ x = as_float(i) * 0.37 - 2.0 }}"))
        p.body.append(S("each ns as x at i {{ x = i * 7 - 40 }}"))
        p.body.append(S("each ps as p at i {{ a = as_float(i) * 0.5\n        b = 1.0 - as_float(i) * 0.125\n        n = i * i }}"))
        for _ in range(luck.randint(3, 10)):
            p.body.append(self.statement(scope, 0, True))
        p.shown = self.shown(scope)
        return p

    def shown(self, scope):
        """Everything it has, as bits, and some text"""
        write = {"float": "wf({0})", "int": "wi({0})", "double": "wd({0})", "bool": "when {0} {{ wi(1) }}"}
        out = [S(write[kind].format(name).replace("{", "{{").replace("}", "}}")) for name, kind in scope]
        out += [S(f"count i below {self.N} {{{{ wf(xs.i)\n        wf(ys.i)\n        wi(ns.i)\n        wf(ps.i.a)\n        wf(ps.i.b)\n        wi(ps.i.n) }}}}"),
                *([S("count i below 4 {{ wd(ds.i) }}")] if self.doubles else [])]
        floats = [name for name, kind in scope if kind == "float"][:2]
        if floats:
            out.append(S("add \"" + " ".join(f"${{{{{n}, 6}}}}" for n in floats) + "\", newline to out"))
        return out


# ---------------------------------------------------------------- making it small

def shrink(p, first, second, budget=250):
    """Take away what does not matter, as long as first and second still save different things"""
    import copy
    tries = [0]

    def still(candidate):
        if tries[0] >= budget:
            return False
        files = candidate.files()
        if any(w not in ways_for(files, 0) for w in (first, second)):       # no memory on gpu left, or a double for run.plexi
            return False
        tries[0] += 1
        found = run_all(files, [first, second])
        if isinstance(found, tuple) or any(said.startswith("could not be built") for _, said in found.values()):
            return False
        return outcome(found)[first] != outcome(found)[second]

    changed = True
    while changed and tries[0] < budget:
        changed = False
        # statements go, from the end; a block may become what is inside it
        for path in range(len(p.statements())):
            items = p.statements()[path] if path < len(p.statements()) else []
            k = len(items) - 1
            while k >= 0 and tries[0] < budget:
                kept = items[k]
                del items[k]
                if still(p):
                    changed = True
                else:
                    items.insert(k, kept)
                    if kept.inside:
                        items[k:k + 1] = kept.inside
                        if still(p):
                            changed = True
                        else:
                            items[k:k + len(kept.inside)] = [kept]
                k -= 1
        # functions that are not needed
        for k in range(len(p.functions) - 1, -1, -1):
            kept = p.functions.pop(k)
            if still(p):
                changed = True
            else:
                p.functions.insert(k, kept)
        # expressions: a constant, or one of their parts of the same type
        for holder, i in list(p.expressions()):
            if tries[0] >= budget:
                break
            if holder is p.functions:
                name, kind, arg, body = holder[i]
                options = [E(CONSTANT["float"], "float"), E(arg, "float")] + [q for q in body.parts if getattr(q, "kind", "") == "float"]
                for o in options:
                    if str(o) != str(body):
                        holder[i] = (name, kind, arg, o)
                        if still(p):
                            changed = True
                            break
                        holder[i] = (name, kind, arg, body)
                continue
            e = holder[i]
            if not isinstance(e, E) or str(e) in CONSTANT.values():
                continue
            options = [q for q in e.parts if q.kind == e.kind] + [E(CONSTANT[e.kind], e.kind)]
            for o in options:
                holder[i] = o
                if still(p):
                    changed = True
                    break
                holder[i] = e
        # memory on gpu or not
        for name, what in list(p.memory.items()):
            if ", on gpu" in what:
                p.memory[name] = what.replace(", on gpu", "")
                if still(p):
                    changed = True
                else:
                    p.memory[name] = what
        if p.uses_maths:
            p.uses_maths = False
            if still(p):
                changed = True
            else:
                p.uses_maths = True
    return p, tries[0]


# ---------------------------------------------------------------- the whole run

def look(number):
    """One random program, every way. Returns a short story of it, for the main process"""
    p = Maker(number).program()
    files = p.files()
    ways = ways_for(files, number)
    found = run_all(files, ways)
    if isinstance(found, tuple):
        _, python_said, own_said = found
        return {"seed": number, "refused": True, "python": python_said, "own": own_said, "source": files["main"]}
    seen = outcome(found)
    story = {"seed": number, "ways": ways, "seen": seen, "said": {w: s for w, (_, s) in found.items() if s}}
    if len(set(seen.values())) > 1:
        groups = {}
        for way, what in seen.items():
            groups.setdefault(what, []).append(way)
        big = max(groups.values(), key=len)
        odd = next(ws for ws in groups.values() if ws is not big)
        first, second = big[0], odd[0]
        small, tries = shrink(p, first, second)
        files = small.files()
        again = run_all(files, [w for w in ways if w in ways_for(files, number)] + [w for w in (first, second) if w not in ways_for(files, number)])
        known = "on gpu" in p.files()["main"] and all(w in ("wasm", "run.plexi") for ws in groups.values() if ws is not big for w in ws)
        story.update(known="small numbers: 0 with memory on gpu, but not in WebAssembly (docs/REFERENCE.md)" if known else None)
        story.update(differs=True, first=first, second=second, groups=list(groups.values()), tries=tries, small=files["main"],
                     small_seen=outcome(again) if not isinstance(again, tuple) else None,
                     small_said={w: s for w, (_, s) in again.items() if s} if not isinstance(again, tuple) else None, source=p.files()["main"])
    return story


def main(args):
    if not args:
        print(__doc__, end="")
        return 0
    if args[:1] == ["show"]:
        number = int(args[1])
        files = Maker(number).program().files()
        print(files["main"])
        found = run_all(files, ways_for(files, number) if len(args) < 3 else args[2].split(","))
        print(found if isinstance(found, tuple) else json.dumps({w: [o, found[w][1]] for w, o in outcome(found).items()}, indent=1))
        return 0
    if args[:1] == ["file"]:
        path = Path(args[1])
        files = read_files(path) if path.is_dir() else {"main": path.read_text()}
        tools()
        found = run_all(files, ways_for(files, 0))
        print(found if isinstance(found, tuple) else json.dumps({w: [o, found[w][1]] for w, o in outcome(found).items()}, indent=1))
        return 1 if isinstance(found, tuple) or differs(found) else 0
    helpers = 3
    if "--helpers" in args:
        at = args.index("--helpers")
        helpers = int(args[at + 1])
        args = args[:at] + args[at + 2:]
    many = int(args[0]) if args else 200
    first = int(args[1]) if len(args) > 1 else 1
    tools()
    FOUND.mkdir(parents=True, exist_ok=True)
    runs = refused = 0
    disagree, differences, odd_refusals = [], [], []
    log = open(TOOLS / f"log_{first}.jsonl", "a")
    with ProcessPoolExecutor(helpers) as pool:
        for story in pool.map(look, range(first, first + many)):
            log.write(json.dumps(story) + "\n")
            log.flush()
            if story.get("refused"):
                refused += 1
                if bool(story["python"]) != bool(story["own"]):
                    disagree.append(story)
                    name = FOUND / f"refused_by_one_{story['seed']}.plexi"
                    name.write_text(f"// seed {story['seed']}: Python says: {story['python']}\n// ours says: {story['own']}\n" + story["source"])
                elif len(odd_refusals) < 20:
                    odd_refusals.append(story)
                print(f"{story['seed']}: refused. Python: {story['python']}. Ours: {story['own']}", flush=True)
                continue
            runs += 1
            if story.get("differs"):
                differences.append(story)
                name = FOUND / f"differs_{story['seed']}.plexi"
                name.write_text(f"// seed {story['seed']}: {story['first']} and {story['second']} save different things\n// ways that agree: {story['groups']}\n"
                                f"// made small in {story['tries']} tries: {json.dumps(story['small_seen'])}\n// said: {json.dumps(story['small_said'])}\n" + story["small"])
                print(f"{story['seed']}: DIFFERS {story['groups']} {story['said']}" + (f" (known: {story['known']})" if story.get("known") else ""), flush=True)
            else:
                print(f"{story['seed']}: same on {len(story['ways'])} ways", flush=True)
    known = sum(1 for s in differences if s.get("known"))
    print(f"\n{runs} programs ran, {refused} refused ({len(disagree)} by one compiler only), {len(differences)} with a difference ({known} of a known kind)")
    if refused:
        messages = {}
        for s in odd_refusals:
            messages.setdefault(re.sub(r"^line \d+: ", "", s["python"] or "")[:100], []).append(s["seed"])
        for said, seeds in messages.items():
            print(f"    both refuse, {len(seeds)}x: {said}  (seeds {seeds[:5]})")
    return 1 if differences or disagree else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
