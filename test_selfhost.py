"""python3 test_selfhost.py     the compiler written in tiny compiles itself, and says the same as the one in Python"""
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

import selfhost
import vm
from compiler import CompileError, middle, understand
from contestants import PROBLEMS


def expression(luck, kind, depth):
    """Something random that is right, so both compilers have to agree what it is."""
    if depth == 0 or luck.random() < 0.15:
        return luck.choice({"int": ["n", "m", "7", "0", "-3", "all.k.number", "one.number", "alone", "twice(n)", "count(all)", "as_int(letters.k)", "big"],
                            "float": ["x", "0.1", "-2.5", "all.2.real", "one.real", "tiny_bit", "half(x)", "(3 * x)", "(x - 2)", "luck(n, 4)"],
                            "bool": ["true", "all.k.yes", "one.yes", 'is_word("ab")', 'letters.k == "c"', 'part(letters, 0, 2) == "ab"']}[kind])
    e = lambda k: expression(luck, k, depth - 1)
    if kind == "bool":
        return luck.choice([lambda: f"({e('int')} {luck.choice(['<', '<=', '>', '>=', '==', '!='])} {e('int')})",
                            lambda: f"({e('float')} {luck.choice(['<', '<=', '>', '>=', '==', '!='])} {e('float')} + x)",
                            lambda: f"({e('bool')} and {e('bool')} or {e('bool')})", lambda: f"not ({e('bool')})",
                            lambda: f"(n != 0 and {e('int')} / n > 3 or {e('bool')})"])()
    if kind == "int":
        return luck.choice([lambda: f"{e('int')} {luck.choice('+-*')} {e('int')} {luck.choice('+-*')} {e('int')}", lambda: f"({e('int')} - {e('int')}) * {e('int')}",
                            lambda: f"rest({e('int')}, 9)", lambda: f"({e('int')}) / 5", lambda: f"-({e('int')})", lambda: f"as_int({e('float')} * 1.0)",
                            lambda: f"more({e('int')}, {e('float')}, letters.k)"])()
    return luck.choice([lambda: f"{e('float')} {luck.choice('+-*/')} {e('float')} {luck.choice('+-*/')} x", lambda: f"(x - {e('float')}) * {e('float')}",
                        lambda: f"as_float({e('int')})", lambda: f"root({e('float')} * 1.0)", lambda: f"-(x + {e('float')})"])()


BEGIN = """constant big = 70000
constant tiny_bit = 0.001
layout thing { int number
    float real
    bool yes }
memory { all = 9 thing, packed by field
    alone = int(5)
    letters = room for 40 byte
    ints = 40 int
    floats = 40 float
    bools = 40 bool
    more_things = room for 90 thing }
def twice(int a) -> int { return a * 2 }
def half(float a) -> float { return a / 2 }
def is_word(text word) -> bool { return part(letters, 0, 2) == word }
def more(int a, float b, byte c) -> int {
    when b > 0 { a = a + as_int(c) }
    return a }
def start() {
    add "abcdefghijkl" to letters
    each all as me at i { number = i * 77 - 200
        real = luck(i, 3) * 9 - 4
        yes = luck(i, 5) < 0.5 }
}
"""


def program(luck):
    lines = []
    for at in range(12):
        lines += [f"    ints.{at} = {expression(luck, 'int', 3)}", f"    floats.{at} = {expression(luck, 'float', 3)}", f"    bools.{at} = {expression(luck, 'bool', 3)}"]
        if at % 3 == 0:
            lines += [f"    when {expression(luck, 'bool', 2)} {{", f"        m = {expression(luck, 'int', 2)}", f"        one.real = {expression(luck, 'float', 1)} * 1.0", "    }"]
        if at % 4 == 1:
            lines += [f"    count j from {luck.randrange(-2, 3)} to {luck.randrange(0, 6)} {{ m = m + j * {expression(luck, 'int', 1)} }}",
                      f"    in order all as it at p where it.number > {expression(luck, 'int', 1)} {{ m = m - it.number + p", "        add it to more_things }",
                      f"    choose {{ when m > n {{ n = n + 1 }}\n when {expression(luck, 'bool', 1)} {{ n = n + 2 }}\n otherwise {{ n = n + 3 }} }}",
                      f"    each all as me at i where me.number > m {{ number = me.number + all.k.number - i\n when me.yes {{ real = real + {expression(luck, 'float', 1).replace('luck(n', 'luck(i').replace('half(x)', 'half(me.real)')} }} }}"]
        if at == 6:
            lines += ["    all.k = one", "    ints.20 = count(more_things)", "    alone = m", "    all.yes = false", "    add part(letters, 1, 3) to letters"]
    return BEGIN + "def go(int n, float x, int k) {\n    m = n - 1\n    one = all.k\n" + "\n".join(lines) + "\n    ints.30 = n\n    ints.31 = m\n    floats.30 = one.real\n}\n"


class SelfHost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.b, cls.c, _ = selfhost.chain()

    def made(self, text):
        return selfhost.compiled(self.b, text)[0]

    def test_itself(self):
        self.assertTrue(self.b.startswith("middle 1"))
        self.assertGreater(len(self.b.splitlines()), 5000)
        self.assertEqual(self.b, self.c)

    def test_same_as_python(self):
        """Random programs. Both compilers make something that does exactly the same."""
        luck, done = random.Random(8), 0
        while done < 150:
            source = program(luck)
            try:
                theirs = vm.Machine(middle.lower(understand(source)))
            except CompileError as error:
                self.fail(f"{error}\n{source}")
            text = self.made(source)
            self.assertTrue(text.startswith("middle"), text + source)
            mine, said = vm.Machine(text), []
            for machine in (theirs, mine):
                try:
                    machine.call("start")
                    for n, x in ((3, 0.5), (-40, -7.25), (0, 1e20), (123456789, 0.0)):
                        machine.call("go", n, x, abs(n) % 9)
                    said.append("")
                except vm.Wrong as error:
                    said.append(str(error))
            self.assertEqual(*said, source)
            for name in ("all", "alone", "letters", "ints", "floats", "bools", "more_things"):
                plain = lambda values: [0x7fc00000 if v & 0x7fffffff > 0x7f800000 else v for v in values]
                self.assertEqual(plain(mine.raw(name)), plain(theirs.raw(name)), (name, source))
            done += 1

    def test_contests(self):
        """Contracts and the programs that won, compiled by tiny in tiny."""
        for name, size, recipes in (("sort", 3000, [r for r in PROBLEMS["sort"].guests() if "own" in r] + [{"method": m, "cut": 16, "helpers": 1, "looks": False, "home": False, "bits": [11, 11, 10],
                                                                                "divide": "pieces"} for m in ("digits", "quick", "heap", "shell", "runs")]),
                                    ("way", 32, [r for r in PROBLEMS["way"].guests() if "own" in r] + [{"method": m, "helpers": 1, "packed": "field", "turns": 8, "gpu": False} for m in ("flood", "sweep", "wave")])):
            problem = PROBLEMS[name]
            for recipe in recipes:
                source = problem.source(recipe, size)
                self.assertEqual(list(source), ["main"])
                text = self.made(source["main"])
                self.assertTrue(text.startswith("middle"), (text[:200], recipe))
                machine = vm.Machine(text)
                for kind in range(len(problem.kinds)):
                    machine.call("fill", kind, 5)
                    machine.call(name)
                    self.assertTrue(machine.call("is_right"), (recipe, kind))

    def test_as_c(self):
        """The same random programs as C, made by tiny. They write what they found in a file, and so does the slow machine."""
        luck, writer = random.Random(3), selfhost.c_writer(self.b)
        for at in range(25):
            source = program(luck).replace("def start()", "def ready()") + """
memory { out = room for 90000 byte }
def show(int n) {
    when n < 0 { add "-" to out }
    size = 1
    repeat until n / size / 10 == 0 or n < 0 and n / size / 10 == -1 { size = size * 10 }
    repeat until size == 0 { digit = rest(n / size, 10)
        add as_byte(48 + digit) to out
        size = size / 10 }
    add " " to out
}
def start() {
    ready()
    go(NUMBER, 0.75, WHICH)
    in order ints as one { show(one) }
    in order floats as one { show(as_int(one * 1000)) }
    in order bools as one { when one { add "yes " to out } }
    in order more_things as one { show(one.number) }
    add part(letters, 0, count(letters)) to out
    save out to "out", 1, ".txt" otherwise { stop "no" }
}
""".replace("NUMBER", str(luck.randrange(-99, 99))).replace("WHICH", str(at % 12))            # from 9 on there is no such row
            text = self.made(source)
            self.assertTrue(text.startswith("middle"), text)
            with tempfile.TemporaryDirectory() as folder:
                folder, said = Path(folder), ""
                (folder / "p.c").write_text(selfhost.as_c(writer, text))
                subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-w", "-fsanitize=address", f"-I{selfhost.HERE / 'selfhost'}", str(folder / "p.c"), "-o",
                                str(folder / "p")], check=True)
                done = subprocess.run([folder / "p"], cwd=folder, capture_output=True, text=True)
                found = (folder / "out1.txt").read_bytes() if not done.stderr else b""
                (folder / "out1.txt").unlink(missing_ok=True)
                try:
                    vm.Machine(text, home=folder, saves=True).call("start")
                except vm.Wrong as error:
                    said = f"{error}\n"
                self.assertEqual(done.stderr, said)
                self.assertEqual((folder / "out1.txt").read_bytes() if not said else b"", found)
                self.assertEqual(bool(said), at % 12 >= 9, said)

    def test_without_python(self):
        """The seed is what the source makes, and with it a C compiler is enough."""
        for name, text in selfhost.seed().items():
            self.assertEqual(text, (selfhost.HERE / "selfhost/seed" / name).read_text(), "python3 selfhost.py seed")
        done = subprocess.run(["/bin/sh", str(selfhost.HERE / "selfhost/build.sh")], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"})
        self.assertIn("it is the same.\nThe seed is up to date.", done.stdout, done.stderr)

    def test_says_no(self):
        """What is wrong is never compiled quietly, and Python says no at the same line."""
        good = "layout p { int far\n int n }\nmemory { map = 9 p\n t = int\n r = room for 3 int }\ndef f(int a) -> int { return a }\n"
        elsewhere = 0
        for line, code in ((6, "def g() { x = f(1, 2) }"), (6, "def g() { x = nothing }"), (6, "def g() { x = f(0.5) }"), (6, "def g() -> int { t = 1\n return 1 }"),
                           (6, "def g() { h() }\ndef h() { g() }"), (6, "def g() -> int { return g() }"), (6, "def g() { map.3.nope = 1 }"), (6, "def g() { when 1 { } }"),
                           (7, "def g() -> int {\n t = 5\n return 1 }"), (6, "def g() { add 0.5 to r }"), (6, "def g() { add 1 to map }"), (6, "def g() { t = 1 + true }"),
                           (6, "def g() { x = (1 + 2 }"), (6, "def g() { t = 1 +* 2 }"), (6, "def g() { map = 3 }"), (6, "def f(int b) -> int { return b }"), (6, "def g() { each map as me { t = 1 } }"),
                           (6, "def g() -> int { x = 1 }"), (6, "hello"), (6, "def g() { stop 3 }"), (6, "def g() {"), (6, "def g() { t = \"a\" }"), (6, "def g() { $ }"), (7, "def g() { when true { z = 1 }\n t = z }"), (6, "def g() { when = 1 }"), (6, "layout q { int memory }")):
            text = self.made(good + code + "\n")
            self.assertRegex(text, r"^line \d+: \w", code)
            with self.assertRaises(CompileError, msg=code) as theirs:
                understand(good + code + "\n")
            if int(text.split(":")[0][5:]) != theirs.exception.line:
                elsewhere += 1
        self.assertLessEqual(elsewhere, 1)          # of two functions that call each other, both can be the wrong one

    def test_damaged(self):
        """Take words out of its own source, or put others in. It always comes to an end, with an answer or with a no, and never stops halfway."""
        luck, words = random.Random(2), selfhost.source().split(" ")
        for _ in range(60):
            broken = list(words)
            for _ in range(luck.choice([1, 1, 3])):
                at = luck.randrange(len(broken))
                broken[at] = luck.choice(["", "{", "}", "(", ")", "def", "=", broken[at] + " " + broken[at], luck.choice(words), "when", "."])
            text = self.made(" ".join(broken))
            self.assertRegex(text, r"^(middle 1|line \d+: \w)")


if __name__ == "__main__":
    unittest.main()
