"""./plexi test vm     the slow machine gives the same bits and the same words as the program in C, and counts fetches right"""
import random
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import vm
from compiler import emit, middle, read_files, understand
from compiler.emit_c import away_from_c, kept_type, outside_signatures
from contestants import PROBLEMS
from play import FLAGS
from test_gpu import MOVES, THINGS

HERE = Path(__file__).resolve().parent.parent.parent


def in_c(module, calls, home):
    """({memory: its numbers as bits}, what was wrong). calls: (function, arguments as C, how often)"""
    header, code = emit(module, "t")
    stubs, groups = '#include "t.h"\n#include <stdio.h>\n', [g for g in module.groups if g not in module.hidden]
    for library in module.outside:
        for sig in outside_signatures(module, library):
            kind = sig[:sig.index("(")].rsplit(" ", 1)[0].strip()
            stubs += sig.rstrip(";") + (" { }\n" if kind == "void" else f" {{ return ({kind}){{0}}; }}\n")
    show = "".join(f'for (int i = 0; i < t_{g}_count(); i++) {{ {kept_type(module.groups[g].type)} it = t_{g}_get(i); see(&it, sizeof it); }} puts("");\n' for g in groups)
    run = "".join(f"for (int n = 0; n < {n}; n++) t_{name}({args});\n" for name, args, n in calls)
    see = 'static void see(const void *p, size_t n) { for (size_t i = 0; i < n; i++) printf("%02x", ((const unsigned char *)p)[i]); }\n'
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "t.h").write_text(header)
        (folder / "t.c").write_text(code)
        (folder / "main.c").write_text(away_from_c(module, f"{stubs}{see}int main(void) {{\n{run}{show}return 0; }}\n"))
        subprocess.run(["cc", *FLAGS, "-w", "-O2", "-DPLEXI_THREADS=0", f"-I{folder}", str(folder / "t.c"), str(folder / "main.c"), "-o", str(folder / "run")], check=True)
        done = subprocess.run([folder / "run"], capture_output=True, text=True, cwd=home)
    return dict(zip(groups, map(bytes.fromhex, done.stdout.splitlines()))), done.stderr


SPILL = """layout ant { int at
    int carries }
layout ground { int smell
    int food
    float warm }
memory { ants = 600 ant, packed by PACKING
    field = 5000 ground, packed by PACKING
    small = 7 int
    one = int }
def start() {
    each ants at i { at = i * 7919
        carries = rest(i, 5) }
    each ants as a { at = rest(a.at, 5000) }
}
def go() {
    each ants as a at i {
        here = a.at
        spill a.carries - 1 into field.here.smell
        when field.here.warm == 0 { spill 1 into field.here.food }
        digit = rest(a.at, 7)
        spill 1 into small.digit
        spill i into one
        at = rest(a.at + 17, 5000)
    }
    spill 5 into small.3
}
"""


def plain(value):               # what is not a number can have different bits, and nobody can see that in plexi
    return 0x7fc00000 if value & 0x7fffffff > 0x7f800000 else value


class Vm(unittest.TestCase):
    def same(self, source, calls, home=HERE, ways=({}, {"cores": 5})):
        module = understand(source)
        wanted, wrong = in_c(module, calls, home)
        program = middle.lower(module)
        text = program.text()
        self.assertEqual(middle.read(text), program)
        for way in ways:
            machine, said = vm.Machine(text, home=home, **way), ""
            try:
                for name, args, times in calls:
                    for _ in range(times):
                        machine.call(name, *[float(a.rstrip("f")) if "." in a else int(a) for a in args.split(",") if a.strip()])
            except vm.Wrong as error:
                said = f"{error}\n"
            self.assertEqual(said, wrong)
            for name, found in wanted.items() if not wrong else ():
                shape = "<" + "".join("B" if kind == "byte" else "I" for _, kind in machine.memories[name][2].fields)
                self.assertEqual([plain(v) for v in machine.raw(name)], [plain(v) for row in struct.iter_unpack(shape, found) for v in row], (name, way))
        return machine

    def test_games(self):
        for game, calls in (("meadow", [("start", "", 1), ("one_step", "", 150)]), ("jam", [("start", "", 1), ("one_step", "", 100)]),
                            ("village", [("start", "", 1), ("one_step", "", 100)]), ("orcs", [("start", "", 1), ("one_step", "", 100)]),
                            ("keg", [("start", "", 1), ("one_step", "", 60)]), ("pong", [("start", "", 1), ("update", "0.016f", 200)]),
                            ("crates", [("start", "", 1), ("update", "0.016f", 5)]), ("learn", [("start", "", 1), ("one_step", "", 1)]),
                            ("writer", [("start", "", 1)]), ("galaxy", [("start", "", 1)])):
            with self.subTest(game):
                self.same(read_files(HERE / "examples" / game), calls, HERE / "examples" / game)

    def test_everything_in_memory(self):
        """The program of test_gpu.py has nearly everything there is. And however it is packed, the answer is the same."""
        source, bits = (THINGS + MOVES).replace("5000", "300").replace("PACKING", "item"), []
        for step in ("item", "field"):
            machine = self.same(source.replace("packed by item", f"packed by {step}"), [("start", "", 1), *[("step", str(k), 1) for k in range(4)]],
                                ways=({}, {"cores": 7}, {"gpu": True}, {"packing": {"all": "field"}}))
            bits.append(machine.raw("all"))
        self.assertEqual(*bits)
        machine = vm.Machine(middle.lower(understand(source)), gpu=True)
        machine.call("start")
        machine.forget()
        machine.call("step", 1)
        s = machine.summary()
        self.assertEqual((s["gpu_trips"], s["could_go_to_gpu"]), (3, 8))        # as many as host/gpu.m counts for this

    def test_spill(self):
        for packing in ("item", "field"):
            self.same(SPILL.replace("PACKING", packing), [("start", "", 1), ("go", "", 3)])

    def test_numbers(self):
        code = re.search(r'CODE = """(.*?)"""', (HERE / "python/tests/test_prove.py").read_text(), re.DOTALL)[1]
        names = re.findall(r"^def ([fi]\d+)\(float x, float y, int n\) -> (\w+)", code, re.MULTILINE)
        self.assertGreater(len(names), 8)
        luck, calls = random.Random(5), []
        body = "memory {\n" + "".join(f"    out_{n} = {kind}\n" for n, kind in names) + "}\n"
        body += "def go(float x, float y, int n) {\n" + "".join(f"    out_{n} = {n}(x, y, n)\n" for n, _ in names) + "}\n"
        for _ in range(12):
            x, y = (luck.choice([0.1, -2.5, 3e9, -0.0, 1e-39, 7.0, luck.uniform(-99, 99)]) for _ in range(2))
            calls = [("go", f"{x!r}f, {y!r}f, {luck.choice([1, -1, 7, -2147483647, luck.randrange(-10**6, 10**6)])}".replace("e+", "e"), 1)]
            calls[0] = (calls[0][0], re.sub(r"(?<![\d.])(\d+)e", r"\1.0e", calls[0][1]), 1)
            self.same(code + body, calls)

    def test_what_goes_wrong(self):
        begin = "layout dot { float x\n int n }\nmemory { all = 9 dot\n few = room for 3 int\n one = 4 float\n bytes = 5 byte\n way = vec3\n more = room for 3 int }\n" \
                "def sure(int n, float x, vec3 v) -> int {\n expects n < 7 and x < 2\n promises result != 5\n return n }\ndef go(int n) { "
        for code in ("one.n = 1", "add 1 to few\n add 2 to few\n add 3 to few\n add n to few", "n = 5 / (n - 8)", "n = rest(n, n - 8)", "a = sure(n, 0.1, vec3(1, 2.5, 3))",
                     "a = sure(5, 0.1, vec3(1, 2, 3))", 'when n > 3 { stop "enough" }', "w = way\n w.n = 3.0", "each all as me at i { x = one.i }", "add 1 to few\n in order few as a, more as b { n = 1 }",
                     "each all as me at i { add i to few }"):
            with self.subTest(code):
                self.same(begin + code + " }", [("go", "8", 1)], ways=({},))

    def test_contests(self):
        """Programs that nobody wrote, under a contract."""
        for name, size in (("sort", 2000), ("way", 24), ("pull", 96)):
            problem, luck = PROBLEMS[name], random.Random(4)
            for recipe in problem.guests() + [problem.any_recipe(luck, size) for _ in range(12)]:
                machine = vm.Machine(middle.lower(understand(problem.source(recipe, size))), cores=3)
                for kind in range(len(problem.kinds)):
                    machine.call("fill", kind, 5)
                    machine.call(name)
                    self.assertTrue(machine.call("is_right"), (name, recipe, kind))

    def test_fetches(self):
        """1 MB read in a row is 8192 lines. The second time they are still in the big cache, because the small one has room for 1024."""
        source = "layout big { float a\n float b\n vec3 c\n vec3 d\n vec3 e\n vec3 f\n vec3 g\n float h }\nmemory { row = 262144 int\n bigs = 4096 big\n sum = int\n all = float }\n" \
                 "def read() { total = 0\n in order row as x { total = total + x }\n sum = total }\n" \
                 "def first() { total = 0.0\n in order bigs as b { total = total + b.a }\n all = total }\n" \
                 "def jump() { total = 0\n count k below 5000 { i = rest(k * 7919, 8192) * 32\n total = total + row.i }\n sum = total }"
        machine = vm.Machine(middle.lower(understand(source)))
        machine.call("read")
        row = machine.summary()["memory"]["row"]
        self.assertEqual((row["reads"], row["far"], row["near"]), (262144, 8192, 0))
        self.assertLess(row["surprise"], 4)
        machine.forget()
        machine.call("read")
        row = machine.summary()["memory"]["row"]
        self.assertEqual((row["far"], row["near"]), (0, 8192))
        fresh = vm.Machine(middle.lower(understand(source)), fetches=3)
        fresh.call("jump")
        row = fresh.summary()["memory"]["row"]
        self.assertEqual(row["far"], 5000)
        self.assertGreater(row["surprise"], 4900)
        self.assertEqual([f[1:4] for f in fresh.fetches()][0], ("row", 0, "from memory, by surprise"))
        for packing, lines, used in (("item", 4096 * 72 // 128, 4 / 72), ("field", 4096 * 4 // 128, 1)):       # only what is asked for comes along
            machine = vm.Machine(middle.lower(understand(source)), packing={"bigs": packing})
            machine.call("first")
            s = machine.summary()
            self.assertEqual(s["memory"]["bigs.a"]["far"], lines)
            self.assertAlmostEqual(s["lines_brought"]["bigs"]["used_bytes"] / s["lines_brought"]["bigs"]["brought_bytes"], used, places=2)

    def test_waiting(self):
        """The same number of far fetches. But in one of them each has to wait for the one before, and that is what costs."""
        source = "memory { next = 8388608 int\n sum = int }\ndef fill() { count i below 8388608 { next.i = rest(i * 1664525 + 1013904223, 8388608) } }\n" \
                 "def chase() { x = 1\n count k below 100000 { x = next.x }\n sum = x }\n" \
                 "def jump() { x = 0\n count k below 100000 { a = rest(k * 1664525 + 7, 8388608)\n x = x + next.a }\n sum = x }"
        machine, took = vm.Machine(middle.lower(understand(source))), {}
        for name in ("chase", "jump"):
            machine.call("fill")
            machine.forget()
            machine.call(name)
            took[name] = machine.summary()["ns"]
        self.assertGreater(took["chase"], took["jump"] * 5)

    def test_guesses(self):
        source = "memory { sum = int }\ndef go(float often) { n = 0\n count i below 10000 { when luck(i, 3) < often { sum = sum + i } } }"
        wrong = []
        for often in (0.0, 0.5):
            machine = vm.Machine(middle.lower(understand(source)))
            machine.call("go", often)
            wrong.append(machine.summary()["guessed"])
        self.assertLess(wrong[0], 10)
        self.assertGreater(wrong[1], 3500)

    def test_two_at_once(self):
        """Each has 12 MB, and six cores share 16. So in one half they throw each other out, and each in its own half they do not."""
        source = "memory { row = 3145728 int\n sum = int }\ndef read() { total = 0\n count again below 3 { in order row as x { total = total + x } }\n sum = total }"
        run = (middle.lower(understand(source)), [("read", []), ("read", [])], {})
        found = vm.beside([run, run], ["one", "other"], None)
        self.assertEqual(found["ways"]["alone"]["one"]["far"], 0)
        self.assertEqual(found["ways"]["each its own half"]["one"]["far"], 0)
        self.assertGreater(found["ways"]["in one half"]["one"]["far"], 50000)
        self.assertGreater(found["pushed_out"]["one by other"], 50000)

    def test_stop_and_change(self):
        """What an AI does: stop somewhere, look around, and change the program in the middle."""
        source = "memory { sum = int }\ndef go(int n) {\n    twice = n * 2\n    sum = twice\n    sum = sum + 1\n}"
        program = middle.lower(understand(source))
        machine = vm.Machine(program)
        machine.begin("go", 21)
        machine.m.stop_line = machine.lines["main", 4]
        machine.run()
        self.assertEqual((machine.m.status, machine.names_now()["twice"]), (vm.AT_LINE, 42))
        machine.run()
        self.assertEqual(machine.items("sum"), [[43]])
        text = program.text()
        self.assertIn("mul n 2", text)
        other = vm.Machine(text.replace("mul n 2", "mul n 3"))
        other.call("go", 21)
        self.assertEqual(other.items("sum"), [[64]])
        with self.assertRaisesRegex(ValueError, "line 1 of the middle language"):
            middle.read("middle 1\nmemory".replace("middle 1\n", ""))

    def test_words(self):
        done = subprocess.run(["python3", str(HERE / "python/vm.py"), str(HERE / "contest/way.plexi"), "fill(0, 1)", "is_right()"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("it gives back False", done.stdout)

    def test_saves_numbers(self):
        """Ints, floats and their layouts are saved as the program in C saves them (python/compiler/files.c), not only bytes"""
        source = ("layout pair {\n    int a\n    float b\n}\nmemory {\n    pairs = room for 4 pair\n    fs = room for 4 float\n}\n"
                  "def start() {\n    add pair(2, 0.5) to pairs\n    add pair(2, 0.5) to pairs\n    add 1.5 to fs\n"
                  '    save pairs to "pairs" otherwise { }\n    save fs to "fs" otherwise { }\n}\n')
        with tempfile.TemporaryDirectory() as folder:
            vm.Machine(middle.lower(understand(source)), home=Path(folder), saves=True).call("start")
            self.assertEqual((Path(folder) / "pairs").read_bytes(), b"made by plexi\n{int a, float b}\n" + struct.pack("<iifif", 2, 2, 0.5, 2, 0.5))
            self.assertEqual((Path(folder) / "fs").read_bytes(), b"made by plexi\nfloat\n" + struct.pack("<if", 1, 1.5))


if __name__ == "__main__":
    unittest.main()
