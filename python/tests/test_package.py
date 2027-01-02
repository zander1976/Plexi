"""./plexi test package     packages, and whether a wrong way to do something is really found"""
import ctypes
import math
import random
import shutil
import statistics
import subprocess
import tempfile
import unittest
from pathlib import Path

import package
from compiler import compile_text
from package import HERE, Trouble

CROWD = HERE / "packages/crowd"

# (way, what to break, what it becomes)
BREAKS = [
    ("grid", "or (far == how_far and i < best)", ""),                                   # equally close
    ("grid", "(as_float(ring) - 1.01) * size", "(as_float(ring) + 0.5) * size"),        # stops too soon
    ("grid", "when whole == 0 { x = x + 1 }", "when whole == 0 { x = x + 2 }"),         # leaves out squares
    ("grid", "cell = column(people.i.place.x) + row", "cell = column(people.i.place.y) + row"),
    ("strips", "when middle + ring < strips_across and ring > 0", "when middle + ring < strips_across and ring > 1"),
    ("strips", "    first = -1\n", ""),                                                 # remembers the crowd before
    ("strips", "(as_float(ring) - 1.01) * size", "as_float(ring) * size"),
    ("mixed", "when size_of_list == 0 { }", "when size_of_list < 2 { }"),
    ("lists", "after.i = -1", "after.i = i - 1"),
    ("lists", "when people.i.kind == wanted {", "when people.i.kind >= wanted {"),
    ("lists", "when best < 0 or far < how_far {", "when best < 0 or far <= how_far {"),
]


class Trials(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.folder = Path(self.temporary.name) / "crowd"
        shutil.copytree(CROWD, self.folder)
        self.said = []

    def tearDown(self):
        self.temporary.cleanup()

    def test_all_are_right(self):
        self.assertTrue(package.try_ways(self.folder, say=self.said.append), self.said)
        self.assertEqual(len(self.said), 5)

    def test_every_planted_bug_is_found(self):
        for way, old, new in BREAKS:
            with self.subTest(way=way, old=old):
                text = (CROWD / f"ways/{way}.plexi").read_text()
                self.assertEqual(text.count(old), 1)
                for path in (self.folder / "ways").iterdir():
                    path.unlink()
                (self.folder / f"ways/{way}.plexi").write_text(text.replace(old, new))
                self.assertFalse(package.try_ways(self.folder, say=self.said.append), "this bug was not found")


class Space(unittest.TestCase):
    """The package space, next to what mathematics says."""

    def test_like_mathematics(self):
        main = """use space
        memory { m = mat4 }
        def sine(float x) -> float { return space.sine(x) }
        def cosine(float x) -> float { return space.cosine(x) }
        def turn(vec3 axis, float x) { m = space.turned(axis, x) }
        def look(vec3 eye, vec3 goal) { m = space.facing(eye, goal) }
        def see(vec3 eye, vec3 goal) { m = space.seen_from(eye, goal) }
        def both(vec3 a, vec3 b, float x, vec3 size) { n = space.moved(a) * space.turned(b, x) * space.sized(size)
            m = space.undone(n) * n }
        def lens(float turns, float shape, float near, float far) { m = space.lens(turns, shape, near, far) }
        def number(int i, int j) -> float { return m.i.j }"""
        header, source = compile_text({"main": main, "space": (HERE / "packages/space/space.plexi").read_text()}, "t")
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "t.h").write_text(header)
            (folder / "t.c").write_text(source)
            subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", f"-I{folder}", str(folder / "t.c"),
                            "-o", str(folder / "t.so")], check=True)
            t = ctypes.CDLL(str(folder / "t.so"))
        real = ctypes.c_float

        class Vec3(ctypes.Structure):
            _fields_ = [(axis, real) for axis in "xyz"]

        for name in ("sine", "cosine", "number"):
            getattr(t, f"t_{name}").restype = real
        t.t_sine.argtypes = t.t_cosine.argtypes = [real]
        t.t_turn.argtypes, t.t_lens.argtypes = [Vec3, real], [real] * 4
        t.t_look.argtypes = t.t_see.argtypes = [Vec3, Vec3]
        t.t_both.argtypes = [Vec3, Vec3, real, Vec3]
        now = lambda: [[t.t_number(i, j) for j in range(4)] for i in range(4)]
        through = lambda m, v: [sum(m[i][j] * v[i] for i in range(4)) for j in range(4)]
        luck = random.Random(1)
        some = lambda: [luck.uniform(-5, 5) for _ in range(3)]
        long = lambda v: math.sqrt(sum(x * x for x in v))
        for i in range(-4000, 4001):
            x = real(i / 1000).value
            self.assertAlmostEqual(t.t_sine(x), math.sin(x * math.tau), delta=1e-6)
            self.assertAlmostEqual(t.t_cosine(x), math.cos(x * math.tau), delta=1e-6)
        for _ in range(300):
            axis, v, x = some(), some(), luck.uniform(-3, 3)
            t.t_turn(Vec3(*axis), x)
            k, s, c = [a / long(axis) for a in axis], math.sin(x * math.tau), math.cos(x * math.tau)
            kv = sum(a * b for a, b in zip(k, v))
            square = [k[1] * v[2] - k[2] * v[1], k[2] * v[0] - k[0] * v[2], k[0] * v[1] - k[1] * v[0]]
            for got, wanted in zip(through(now(), v + [1]), [v[i] * c + square[i] * s + k[i] * kv * (1 - c) for i in range(3)] + [1]):
                self.assertAlmostEqual(got, wanted, delta=1e-4)
            t.t_both(Vec3(*some()), Vec3(*axis), x, Vec3(*[luck.uniform(0.2, 3) for _ in range(3)]))
            for i, column in enumerate(now()):
                for j, number in enumerate(column):
                    self.assertAlmostEqual(number, float(i == j), delta=1e-4)
            eye, goal = some(), some()
            t.t_see(Vec3(*eye), Vec3(*goal))        # the goal is straight ahead, and what is above it is above it
            view = now()
            far = long([a - b for a, b in zip(eye, goal)])
            for got, wanted in zip(through(view, goal + [1]), [0, 0, -far, 1]):
                self.assertAlmostEqual(got, wanted, delta=1e-4)
            above = through(view, [goal[0], goal[1] + 1, goal[2], 1])
            self.assertAlmostEqual(above[0], 0, delta=1e-4)
            self.assertGreater(above[1], 0)
        t.t_look(Vec3(1, 2, 3), Vec3(1, -5, 3))     # straight down
        self.assertEqual([c[:3] for c in now()], [[1, 0, 0], [0, 0, -1], [0, 1, 0], [1, 2, 3]])
        t.t_lens(0.25, 2, 1, 9)                     # the edges of what you see are the edges of the screen
        for v, wanted in (([2, 1, -1, 1], [1, 1, -1]), ([-18, -9, -9, 1], [-1, -1, 1])):
            x, y, z, w = through(now(), v)
            for got, right in zip((x / w, y / w, z / w), wanted):
                self.assertAlmostEqual(got, right, delta=1e-5)


class Adding(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.place = Path(self.temporary.name)
        self.game = self.place / "game"
        self.game.mkdir()
        self.said = []

    def tearDown(self):
        self.temporary.cleanup()

    def say(self, words):
        self.said.append(words)

    def git(self, *words):
        subprocess.run(["git", "-C", str(self.place / "dice"), "-c", "user.name=t", "-c", "user.email=t@example.com",
                        "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *words], check=True, capture_output=True)

    def dice(self, sides):
        folder = self.place / "dice"
        folder.mkdir(exist_ok=True)
        (folder / "dice.plexi").write_text(f"def roll(int who, int now) -> int {{ return as_int(luck(who, now) * {sides}) + 1 }}\n")
        return folder

    def test_a_folder(self):
        package.add(self.game, str(CROWD), say=self.say)
        self.assertTrue(package.check(self.game, self.say))
        file = self.game / "packages/crowd/ways/grid.plexi"
        file.write_text(file.read_text() + "\n// only a comment\n")
        self.assertFalse(package.check(self.game, self.say))
        self.assertIn("CHANGED", self.said[-1])
        with self.assertRaisesRegex(Trouble, "somebody changed it"):        # so their work is not thrown away
            package.add(self.game, str(CROWD), say=self.say)

    def test_versions_from_git(self):
        folder = self.dice(6)
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "six")
        self.git("tag", "v1")
        self.dice(20)
        self.git("commit", "-qam", "twenty")
        inside = self.game / "packages/dice/dice.plexi"
        package.add(self.game, str(folder), say=self.say)
        self.assertIn("* 20", inside.read_text())
        package.add(self.game, str(folder), "v1", say=self.say)
        self.assertIn("* 6", inside.read_text())
        self.assertFalse((self.game / "packages/dice/.git").exists())
        lock = package.read_lock(self.game)["dice"]
        self.assertRegex(lock["version"], "^[0-9a-f]{40}$")
        self.assertTrue(package.check(self.game, self.say))
        with self.assertRaisesRegex(Trouble, "git"):
            package.add(self.game, str(folder), "v7", say=self.say)

    def test_back_and_newer(self):
        folder = self.dice(6)
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "six")
        said, name = [], "dice"
        package.add(self.game, str(folder), say=said.append)
        goal = self.game / "packages" / name
        before = package.fingerprint(goal)
        shutil.rmtree(goal)
        self.assertTrue(package.get(self.game, said.append))
        self.assertEqual((package.fingerprint(goal), said[-1]), (before, f"{name} is back"))
        package.update(self.game, said.append)
        self.assertEqual(said[-1], f"{name} was the newest already")
        code = folder / f"{name}.plexi"
        code.write_text(code.read_text() + "\n// newer\n")
        self.git("commit", "-qam", "newer")
        shutil.rmtree(goal)
        package.get(self.game, said.append)                         # get is about what was, and update about what is
        self.assertEqual(package.fingerprint(goal), before)
        package.update(self.game, said.append)
        self.assertIn(" went from ", said[-1])
        self.assertIn("// newer", (goal / f"{name}.plexi").read_text())
        lock = self.game / "packages/lock.toml"
        lock.write_text(lock.read_text().replace(package.read_lock(self.game)[name]["fingerprint"], "0" * 64))
        shutil.rmtree(goal)
        self.assertFalse(package.get(self.game, said.append))       # somebody changed what is there: it stays away
        self.assertFalse(goal.exists())

    def test_what_is_refused(self):
        folder = self.dice(6)
        for source, version in (("--upload-pack=x", None), (str(folder), "--force"), (str(folder), "v1")):
            with self.subTest(source=source, version=version), self.assertRaises(Trouble):
                package.add(self.game, source, version, say=self.say)
        (folder / "secret").symlink_to("/etc/hosts")
        with self.assertRaisesRegex(Trouble, "is a link"):
            package.add(self.game, str(folder), say=self.say)
        self.assertFalse((self.game / "packages").exists())

    def test_what_it_can_reach(self):
        cases = {"def f() -> int { return 1 }": [],
                 "memory { a = room for 9 byte }\ndef f() { load a from \"x\" otherwise { } }": ["reads files"],
                 "memory { a = room for 9 byte }\ndef f() { save a to \"x\" otherwise { stop \"no\" } }": ["writes files", "can stop the game"],
                 "outside gl { def f() }": ["runs C code (gl), which can do anything"]}
        for text, wanted in cases.items():
            self.assertEqual(package.reaches(text), wanted)


RANDOM = """use random
memory { got = random_four }
def philox(int a, int b, int c, int d, int key, int key2) { got = random.philox(a, b, c, d, key, key2) }
def one(int which) -> int { return random.one_of(got, which) }
def high(int a, int b) -> int { return random.high(a, b) }
def bits(int seed, int row, int k) -> int { return random.bits(seed, row, k) }
def even(int seed, int row, int k) -> float { return random.even(seed, row, k) }
def even_double(int seed, int row, int k) -> double { return random.even_double(seed, row, k) }
def even_double_in(int seed, int part, int row, int k) -> double { return random.even_double_in(seed, part, row, k) }
def bell(int seed, int row, int k) -> float { return random.bell(seed, row, k) }
def bell_double(int seed, int row, int k) -> double { return random.bell_double(seed, row, k) }
def pick(int seed, int row, int k, int n) -> int { return random.pick(seed, row, k, n) }
def as_bell(int a, int b) -> float { return random.as_bell(a, b) }
"""
# philox4x32 with 10 rounds: counter, key, answer. From tests/kat_vectors of the authors' own code, github.com/DEShawResearch/random123
PHILOX = """00000000 00000000 00000000 00000000 00000000 00000000 6627e8d5 e169c58d bc57ac4c 9b00dbd8
ffffffff ffffffff ffffffff ffffffff ffffffff ffffffff 408f276d 41c83b0e a20bc7c6 6d5451fd
243f6a88 85a308d3 13198a2e 03707344 a4093822 299f31d0 d16cfe09 94fdcceb 5001e420 24126ea1"""


class Random(unittest.TestCase):
    """packages/random: Philox4x32-10 next to the known answers of its authors, and next to the same written in Python"""

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        home = Path(cls.folder.name)
        header, source = compile_text({"main": RANDOM, **{name: (HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("random", "maths")}}, "r")
        (home / "r.h").write_text(header)
        (home / "r.c").write_text(source)
        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", "-pthread", f"-I{home}", str(home / "r.c"), "-o", str(home / "r.so")], check=True)
        cls.made = ctypes.CDLL(str(home / "r.so"))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def f(self, name, many, back):
        one = getattr(self.made, "r_" + name)
        one.argtypes, one.restype = [ctypes.c_int32] * many, back
        return one

    @staticmethod
    def philox(a, b, c, d, key, key2):
        for _ in range(10):
            p, q = a * 0xD2511F53, c * 0xCD9E8D57
            a, b, c, d = q >> 32 ^ b ^ key, q & 0xFFFFFFFF, p >> 32 ^ d ^ key2, p & 0xFFFFFFFF
            key, key2 = (key + 0x9E3779B9) & 0xFFFFFFFF, (key2 + 0xBB67AE85) & 0xFFFFFFFF
        return [a, b, c, d]

    def test_known_answers(self):
        run, one = self.f("philox", 6, None), self.f("one", 1, ctypes.c_uint32)
        for line in PHILOX.splitlines():
            numbers = [int(x, 16) for x in line.split()]
            run(*numbers[:6])
            self.assertEqual([one(k) for k in range(4)], numbers[6:])
            self.assertEqual(self.philox(*numbers[:6]), numbers[6:])
        high, some = self.f("high", 2, ctypes.c_uint32), [0, 1, 0xFFFF, 0x10000, 0x7FFFFFFF, 0x80000000, 0xFFFF0001, 0xFFFFFFFF, 0xD2511F53]
        for a in some:
            for b in some:
                self.assertEqual(high(a, b), a * b >> 32)

    def test_questions(self):
        """Each question asks Philox what the package says it does: (block, row, part, kind), and the seed as the key"""
        C, M = ctypes, 0xFFFFFFFF
        bits, even, double = self.f("bits", 3, C.c_uint32), self.f("even", 3, C.c_float), self.f("even_double", 3, C.c_double)
        apart, bell, bell_double = self.f("even_double_in", 4, C.c_double), self.f("bell", 3, C.c_float), self.f("bell_double", 3, C.c_double)
        for seed in (0, 1, -5, 2027):
            for row in (0, 1, -1, 999999):
                for k in (0, 1, 2, 3, 4, 7, 1001, -1, -2147483648):
                    ask = lambda kind, block, part=0: self.philox(block, row & M, part, kind, seed & M, 0)
                    u = k & M
                    self.assertEqual(bits(seed, row, k), ask(0, u >> 2)[u & 3])
                    self.assertEqual(even(seed, row, k), (ask(1, u >> 2)[u & 3] >> 8) / 2 ** 24)
                    for part, found in ((0, double(seed, row, k)), (9, apart(seed, 9, row, k))):
                        a, b = ask(2, u >> 1, part)[u % 2 * 2:][:2]
                        self.assertEqual(found, ((a >> 5) * 2 ** 26 + (b >> 6)) / 2 ** 53)
                    a, b = ask(3, u >> 1)[u % 2 * 2:][:2]
                    self.assertAlmostEqual(bell(seed, row, k), math.sqrt(-2 * math.log((a + 0.5) / 2 ** 32)) * math.cos(2 * math.pi * (b >> 8) / 2 ** 24), delta=3e-6)
                    a, b, c, d = ask(4, u)
                    far, turn = 1 - ((a >> 5) * 2 ** 26 + (b >> 6)) / 2 ** 53, ((c >> 5) * 2 ** 26 + (d >> 6)) / 2 ** 53
                    self.assertAlmostEqual(bell_double(seed, row, k), math.sqrt(-2 * math.log(far)) * math.cos(2 * math.pi * turn), delta=1e-14)
        as_bell = self.f("as_bell", 2, C.c_float)
        self.assertAlmostEqual(as_bell(0, 0), 6.7637, delta=1e-4)
        self.assertEqual(as_bell(-1, 0), 0)

    def test_shape(self):
        """100,000 of each: the mean, the spread and the fourth power of a bell, and every number of a pick about as often. Each bound is 5 spreads wide"""
        n = 100000
        for name, back in (("bell", ctypes.c_float), ("bell_double", ctypes.c_double)):
            f = self.f(name, 3, back)
            xs = [f(7, i, 0) for i in range(n)]
            for power, mean, spread in ((1, 0, 1), (2, 1, 2 ** 0.5), (4, 3, 96 ** 0.5)):
                self.assertAlmostEqual(sum(x ** power for x in xs) / n, mean, delta=5 * spread / n ** 0.5, msg=f"{name} {power}")
        pick, seen = self.f("pick", 4, ctypes.c_int32), [0] * 7
        for i in range(n):
            seen[pick(7, 3, i, 7)] += 1
        self.assertLess(sum((s - n / 7) ** 2 / (n / 7) for s in seen), 35)        # chi-square with 6 left: more than 35 about 4 times in a million
        self.assertEqual({pick(1, 1, i, 1) for i in range(20)}, {0})


CHANCE = """use chance
use stats
use numbers
use waves
memory {
    xs = room for 1000 float
    sound = room for 4096 float
    rows = room for 100000 int
    heads = int
    throws = int
    kept = chance_range
}
def put(float x) { add x to xs }
def again() { clear xs }
def stream(int seed, int row) -> int { return chance.stream(seed, row) }
def bell_at(float p) -> float { return chance.bell_at(p) }
def t_at(float p, float left) -> float { return chance.t_at(p, left) }
def share(int yes, int n, float sure) { kept = chance.share_between(yes, n, sure) }
def mean_sure(float sure) { kept = chance.mean_between(xs, sure) }
def bootstrap(int rounds, int seed) {
    chance.bootstrap(xs, rounds, seed)
    kept = chance.again_between(0.95)
}
def drawn(int k) -> float { return chance.again.k }
def drawn_count() -> int { return count(chance.again) }
def beta(float a, float b, float sure) { kept = chance.beta_between(chance_beta(a, b), sure) }
def beta_below(float a, float b, float x) -> float { return chance.beta_below(chance_beta(a, b), x) }
def beta_height(float a, float b, float x) -> float { return chance.beta_height(chance_beta(a, b), x) }
def beta_after_mean(float a, float b, int yes, int no) -> float { return chance.beta_mean(chance.beta_after(chance_beta(a, b), yes, no)) }
def bell_after(float m, float s, float noise) -> float {
    now = chance.bell_after(chance_bell(m, s), xs, noise)
    return now.mean * 1000 + now.spread
}
def bell_after_one(float m, float s, float seen, float noise) -> float {
    now = chance.bell_after_one(chance_bell(m, s), seen, noise)
    return now.mean * 1000 + now.spread
}
def likely(float p, float seen) -> float {
    r = 1 - p
    when seen > 0.5 { r = p }
    return r
}
def log_likely(float p) -> float {
    r = -1000000.0
    when p > 0 and p < 1 { r = as_float(heads) * numbers.log(p) + as_float(throws - heads) * numbers.log(1 - p) }
    return r
}
def grid(int yes, int no, int n) {
    heads = yes
    throws = yes + no
    chance.grid(0, 1, n)
    count k below yes { chance.grid_times(likely, 1) }
    count k below no { chance.grid_times(likely, 0) }
    kept = chance.grid_between(0.95)
}
def grid_mean() -> float { return chance.grid_mean() }
def grid_most() -> float { return chance.grid_most() }
def walk(int keep, int seed) {
    chance.walk(log_likely, 0.5, 0.15, keep, 1000, seed)
    kept = chance.walked_between(0.95)
}
def walked_mean() -> float { return stats.mean(chance.walked) }
def taken() -> int { return chance.taken }
def walks(int walkers, int steps, int seed) { chance.walks(log_likely, 0.5, 0.15, walkers, steps, seed) }
def ends_mean() -> float { return stats.mean(chance.ends) }
def low() -> float { return kept.low }
def high() -> float { return kept.high }
def darts(int seed, int row) -> int {
    who = chance.stream(seed, row)
    n = 0
    count k below 1000 {
        x = luck(who, 2 * k)
        y = luck(who, 2 * k + 1)
        when x * x + y * y < 1 { n = n + 1 }
    }
    return n
}
def pi(int many, int seed) {
    clear rows
    count i below many { add 0 to rows }
    each rows as r at i { r = darts(seed, i) }
    total = 0
    in order rows as r { total = total + r }
    heads = total
}
def hits() -> int { return heads }
def put_sound(float x) { add x to sound }
def clear_sound() { clear sound }
def low_pass(float rate, float edge, float q) { waves.low_pass(rate, edge, q) }
def high_pass(float rate, float edge, float q) { waves.high_pass(rate, edge, q) }
def band_pass(float rate, float edge, float q) { waves.band_pass(rate, edge, q) }
def filter() { waves.filter(sound) }
def quiet() { waves.quiet() }
def filtered(int k) -> float { return waves.filtered.k }
def gain(float f, float rate) -> float { return waves.gain(f, rate) }
"""


def beta_below(a, b, x, steps=20000):
    """The area below a beta curve from 0 to x, by Simpson"""
    log_front = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    height = lambda t: math.exp(log_front + (a - 1) * math.log(max(t, 1e-300)) + (b - 1) * math.log(1 - t))
    h = x / steps
    return h / 3 * sum(height(i * h) * (1 if i in (0, steps) else 4 if i % 2 else 2) for i in range(steps + 1))


def biquad(kind, rate, edge, q, xs):
    """The Audio EQ Cookbook in doubles"""
    w = 2 * math.pi * edge / rate
    c, a = math.cos(w), math.sin(w) / (2 * q)
    b = {"low": ((1 - c) / 2, 1 - c, (1 - c) / 2), "high": ((1 + c) / 2, -(1 + c), (1 + c) / 2), "band": (a, 0, -a)}[kind]
    a0, a1, a2 = 1 + a, -2 * c, 1 - a
    out, x1, x2, y1, y2 = [], 0.0, 0.0, 0.0, 0.0
    for x in xs:
        y = (b[0] * x + b[1] * x1 + b[2] * x2 - a1 * y1 - a2 * y2) / a0
        x1, x2, y1, y2 = x, x1, y, y1
        out.append(y)
    at = lambda f: complex(math.cos(2 * math.pi * f / rate), -math.sin(2 * math.pi * f / rate))
    return out, lambda f: abs((b[0] + b[1] * at(f) + b[2] * at(f) ** 2) / (a0 + a1 * at(f) + a2 * at(f) ** 2))


class Chance(unittest.TestCase):
    """packages/chance: luck with a seed, how sure, Bayes and walks, next to what the books say. And the filters of waves"""

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        home = Path(cls.folder.name)
        files = {"main": CHANCE, **{name: (HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("chance", "stats", "numbers", "waves", "space", "maths")}}
        header, source = compile_text(files, "c")
        (home / "c.h").write_text(header)
        (home / "c.c").write_text(source)
        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", "-pthread", f"-I{home}", str(home / "c.c"), "-o", str(home / "c.so")], check=True)
        cls.made = ctypes.CDLL(str(home / "c.so"))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def f(self, name, kinds=(), back=ctypes.c_float):
        one = getattr(self.made, "c_" + name)
        one.argtypes, one.restype = list(kinds), back
        return one

    def kept(self):
        return self.f("low")(), self.f("high")()

    def fill(self, xs):
        self.made.c_again()
        put = self.f("put", (ctypes.c_float,), None)
        for x in xs:
            put(x)

    def test_named_like_a_package(self):
        """A program called chance that uses chance, with memory of the same names: in C the names of the program and of the package stay apart"""
        main = "use chance\nmemory {\n    walked = room for 10 float\n    ends = int\n}\ndef bell(float x) -> float {\n    return 0 - x * x\n}\n" \
               "def go() {\n    chance.walk(bell, 0, 1, 1000, 10, 3)\n    add 2.5 to walked\n    ends = count(chance.walked)\n}\n"
        files = {"main": main, **{name: (HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("chance", "stats", "numbers", "maths")}}
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            header, source = compile_text(files, "chance")
            (home / "chance.h").write_text(header)
            (home / "chance.c").write_text(source)
            subprocess.run(["cc", "-std=gnu11", "-O2", "-fwrapv", "-shared", "-fPIC", "-pthread", f"-I{home}", str(home / "chance.c"), "-o", str(home / "chance.so")], check=True)
            made = ctypes.CDLL(str(home / "chance.so"))
            made.chance_go()
            for name, wanted in (("walked_count", 1), ("chance_walked_count", 1000), ("ends_get", 1000)):
                one = getattr(made, "chance_" + name)
                one.restype = ctypes.c_int32
                self.assertEqual(one(*[0] * name.endswith("get")), wanted, name)

    def test_streams(self):
        """Every row of a seed its own who, the same as Murmur's last steps say, and the same seed the same darts"""
        I = ctypes.c_int32
        stream = self.f("stream", (I, I), I)

        def murmur(seed, row):
            x = (seed * 0x9E3779B9 + row) & 0xFFFFFFFF
            x = ((x ^ (x >> 16)) * 0x85EBCA6B) & 0xFFFFFFFF
            x = ((x ^ (x >> 13)) * 0xC2B2AE35) & 0xFFFFFFFF
            x ^= x >> 16
            return x - (1 << 32) if x >= 1 << 31 else x
        for seed in (0, 1, 7, -3, 2026):
            whos = [stream(seed, row) for row in range(20000)]
            self.assertEqual(len(set(whos)), 20000)
            self.assertEqual(whos[:50], [murmur(seed, row) for row in range(50)])
        pi, hits = self.f("pi", (I, I), None), self.f("hits", (), I)
        pi(100000, 5)
        first = hits()
        pi(100000, 5)
        self.assertEqual(first, hits())
        pi(100000, 6)
        self.assertNotEqual(first, hits())
        share = first / 1e8
        self.assertLess(abs(share - math.pi / 4), 4 * math.sqrt(share * (1 - share) / 1e8))

    def test_how_sure(self):
        """z and t where the tables have them, Wilson's interval, and t for a mean"""
        F = ctypes.c_float
        bell_at, t_at = self.f("bell_at", (F,)), self.f("t_at", (F, F))
        for p in (0.000001, 0.001, 0.01, 0.025, 0.1, 0.3, 0.5, 0.7, 0.9, 0.975, 0.99, 0.999):
            self.assertAlmostEqual(bell_at(p), statistics.NormalDist().inv_cdf(p), delta=3e-5 * (1 + abs(bell_at(p))) / min(1, 20 * min(p, 1 - p)), msg=p)
        for p, left, right in ((0.975, 1, 12.7062047), (0.975, 4, 2.7764451), (0.975, 10, 2.2281389), (0.975, 30, 2.0422725), (0.995, 5, 4.0321430), (0.05, 7, -1.8945786)):
            self.assertAlmostEqual(t_at(p, left), right, delta=2e-4 * abs(right))
        for yes, n in ((0, 10), (3, 10), (10, 10), (150, 200), (785000, 1000000)):
            self.f("share", (ctypes.c_int, ctypes.c_int, F), None)(yes, n, 0.95)
            z, p = statistics.NormalDist().inv_cdf(0.975), yes / n
            middle, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
            low, high = self.kept()
            self.assertAlmostEqual(low, max(0, middle - half), delta=2e-5)
            self.assertAlmostEqual(high, min(1, middle + half), delta=2e-5)
        luck = random.Random(4)
        xs = [luck.gauss(10, 3) for _ in range(5)]
        self.fill(xs)
        self.f("mean_sure", (F,), None)(0.95)
        low, high = self.kept()
        half = 2.7764451 * statistics.stdev(xs) / math.sqrt(5)
        self.assertAlmostEqual(low, statistics.mean(xs) - half, delta=1e-4)
        self.assertAlmostEqual(high, statistics.mean(xs) + half, delta=1e-4)

    def test_bootstrap(self):
        """The means of 4000 rounds lie around the mean, as far as the spread over the root of n says, and the same seed draws the same"""
        luck = random.Random(5)
        xs = [luck.expovariate(0.1) for _ in range(40)]
        self.fill(xs)
        self.f("bootstrap", (ctypes.c_int, ctypes.c_int), None)(4000, 3)
        drawn = self.f("drawn", (ctypes.c_int,))
        means = [drawn(k) for k in range(4000)]
        self.assertEqual(self.f("drawn_count", (), ctypes.c_int)(), 4000)
        self.assertAlmostEqual(statistics.mean(means), statistics.mean(xs), delta=0.05 * statistics.mean(xs))
        self.assertAlmostEqual(statistics.stdev(means), statistics.pstdev(xs) / math.sqrt(40), delta=0.06 * statistics.pstdev(xs) / math.sqrt(40))
        low, high = self.kept()
        ordered = sorted(means)
        self.assertAlmostEqual(low, ordered[99] + (ordered[100] - ordered[99]) * 0.975, delta=1e-4 * high)
        self.f("bootstrap", (ctypes.c_int, ctypes.c_int), None)(4000, 3)
        self.assertEqual(means, [drawn(k) for k in range(4000)])

    def test_bayes(self):
        """A beta, the same on a grid and in a walk. A bell after a bell"""
        F = ctypes.c_float
        for a, b in ((1, 1), (3, 9), (15, 9), (40.5, 60)):
            self.f("beta", (F, F, F), None)(a, b, 0.95)
            low, high = self.kept()
            self.assertAlmostEqual(beta_below(a, b, low), 0.025, delta=2e-5)
            self.assertAlmostEqual(beta_below(a, b, high), 0.975, delta=2e-5)
            for x in (0.1, 0.35, 0.6):
                self.assertAlmostEqual(self.f("beta_below", (F, F, F))(a, b, x), beta_below(a, b, x), delta=2e-6)
                height = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + (a - 1) * math.log(x) + (b - 1) * math.log(1 - x))
                self.assertAlmostEqual(self.f("beta_height", (F, F, F))(a, b, x), height, delta=1e-5 * (1 + height))
        self.assertAlmostEqual(self.f("beta_after_mean", (F, F, ctypes.c_int, ctypes.c_int))(1, 1, 7, 3), 8 / 12, places=6)
        self.f("grid", (ctypes.c_int,) * 3, None)(14, 26, 2001)
        low, high = self.kept()
        self.assertAlmostEqual(self.f("grid_mean")(), 15 / 42, delta=2e-5)
        self.assertAlmostEqual(self.f("grid_most")(), 14 / 40, delta=1e-6)
        self.assertLess(abs(beta_below(15, 27, low) - 0.025), 0.004)
        self.assertLess(abs(beta_below(15, 27, high) - 0.975), 0.004)
        self.f("walk", (ctypes.c_int, ctypes.c_int), None)(400000, 8)
        self.assertAlmostEqual(self.f("walked_mean")(), 15 / 42, delta=0.003)
        low, high = self.kept()
        self.assertLess(abs(beta_below(15, 27, low) - 0.025), 0.005)
        self.assertLess(abs(beta_below(15, 27, high) - 0.975), 0.005)
        self.assertTrue(0.2 * 400000 < self.f("taken", (), ctypes.c_int)() < 0.8 * 400000)
        walks, ends_mean = self.f("walks", (ctypes.c_int,) * 3, None), self.f("ends_mean")
        walks(20000, 200, 8)
        self.assertAlmostEqual(ends_mean(), 15 / 42, delta=0.003)
        walks(500, 50, 9)
        first = ends_mean()
        walks(500, 50, 9)
        self.assertEqual(first, ends_mean())
        xs = [3.1, 2.7, 3.6, 2.9]
        self.fill(xs)
        a, b = 1 / 10 ** 2, len(xs) / 0.5 ** 2
        both = self.f("bell_after", (F, F, F))(0, 10, 0.5)
        right = ((sum(xs) / len(xs)) * b / (a + b)) * 1000 + 1 / math.sqrt(a + b)
        self.assertAlmostEqual(both, right, delta=1e-3 * right)
        one = self.f("bell_after_one", (F, F, F, F))(2, 1, 4, 1)
        self.assertAlmostEqual(one, 3 * 1000 + 1 / math.sqrt(2), delta=1e-3)

    def test_filters(self):
        """A low, high and band pass: what the Audio EQ Cookbook gives in doubles, how much of a wave comes through, and in two pieces as at once"""
        luck = random.Random(6)
        xs = [luck.gauss(0, 1) + math.sin(i * 0.05) for i in range(4096)]
        F = ctypes.c_float
        self.made.c_clear_sound()
        put = self.f("put_sound", (F,), None)
        for x in xs:
            put(x)
        filtered = self.f("filtered", (ctypes.c_int,))
        for kind, edge, q in (("low", 500, 0.7071), ("high", 2000, 0.7071), ("band", 1000, 4), ("low", 60, 2)):
            self.f(kind + "_pass", (F, F, F), None)(44100, edge, q)
            self.made.c_filter()
            right, gain = biquad(kind, 44100, edge, q, xs)
            biggest = max(map(abs, right))
            close = 2e-4 if edge > 200 else 1e-3              # a float has too few digits for a bend at 60 of 44100: the six numbers alone are 1 in 2000 off
            self.assertLess(max(abs(filtered(k) - right[k]) for k in range(4096)), close * biggest, (kind, edge))
            for f in (20, 100, edge, 3000, 15000):
                self.assertAlmostEqual(self.f("gain", (F, F))(f, 44100), gain(f), delta=close / 2 * (1 + gain(f)), msg=(kind, edge, f))
            at_once = [filtered(k) for k in range(4096)]
            self.made.c_quiet()
            self.made.c_clear_sound()
            for x in xs[:1000]:
                put(x)
            self.made.c_filter()
            pieces = [filtered(k) for k in range(1000)]
            self.made.c_clear_sound()
            for x in xs[1000:]:
                put(x)
            self.made.c_filter()
            pieces += [filtered(k) for k in range(3096)]
            self.assertEqual(pieces, at_once)
            self.made.c_clear_sound()
            for x in xs:
                put(x)
            self.made.c_quiet()


TEACH = """use teach
def speed(int at, int all, int warm, float top) -> float { return teach.warm_then_cosine(at, all, warm, top) }
def down(int round, int every, float times, float top) -> float { return teach.step_down(round, every, times, top) }
def begin(int patience) { teach.begin(patience) }
def after(float a, float b, float c, float d) { teach.after_round(a, b, c, d) }
def is_best() -> bool { return teach.is_best }
def is_tired() -> bool { return teach.is_tired }
def best_round() -> int { return teach.best_round }
def rounds() -> int { return count(teach.rounds) }
def draw() { teach.draw("loss.svg", "right.svg") }
"""


class Teach(unittest.TestCase):
    """packages/teach: how fast to learn at each step, and when to stop"""

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        home = Path(cls.folder.name)
        files = {"main": TEACH, **{name: (HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("teach", "maths", "chart", "numbers", "page")}}
        header, source = compile_text(files, "c")
        (home / "c.h").write_text(header)
        (home / "c.c").write_text(source)
        (home / "page.c").write_text("#include <stdint.h>\nvoid page_print(const void *p, int32_t n) { (void)p; (void)n; }\nint32_t page_next_letter(void) { return -1; }\nint32_t page_milliseconds(void) { return 0; }\nint32_t page_microseconds(void) { return 0; }\n")
        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", "-pthread", f"-I{home}", str(home / "c.c"), str(home / "page.c"), "-o", str(home / "c.so")], check=True)
        cls.made = ctypes.CDLL(str(home / "c.so"))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def f(self, name, kinds=(), back=ctypes.c_float):
        one = getattr(self.made, "c_" + name)
        one.argtypes, one.restype = list(kinds), back
        return one

    def test_speed(self):
        """Up in a straight line, then half a cosine down to 0, as PyTorch's LinearLR and CosineAnnealingLR one after the other. And StepLR"""
        I, F = ctypes.c_int32, ctypes.c_float
        speed, down = self.f("speed", (I, I, I, F)), self.f("down", (I, I, F, F))
        for step in range(0, 1100, 7):
            want = 0.002 * (step + 1) / 100 if step < 100 else 0.0 if step >= 1000 else 0.001 * (1 + math.cos(math.pi * (step - 100) / 900))
            self.assertAlmostEqual(speed(step, 1000, 100, 0.002), want, delta=2e-9)
        for round in range(30):
            self.assertAlmostEqual(down(round, 5, 0.5, 0.1), 0.1 * 0.5 ** (round // 5), delta=1e-8)

    def test_stop_when_tired(self):
        """The best round is the one with the lowest loss to check. After `patience` rounds without a better one it is tired"""
        F = ctypes.c_float
        after = self.f("after", (F, F, F, F), None)
        is_best, is_tired = self.f("is_best", (), ctypes.c_bool), self.f("is_tired", (), ctypes.c_bool)
        self.f("begin", (ctypes.c_int32,), None)(2)
        said = []
        for loss in (0.9, 0.5, 0.6, 0.4, 0.45, 0.41, 0.3):
            after(1.0, 0.5, loss, 0.8)
            said.append((is_best(), is_tired()))
        self.assertEqual(said, [(True, False), (True, False), (False, False), (True, False), (False, False), (False, True), (True, False)])
        self.assertEqual(self.f("best_round", (), ctypes.c_int32)(), 7)
        self.assertEqual(self.f("rounds", (), ctypes.c_int32)(), 7)
        here = Path.cwd()
        try:
            import os
            os.chdir(self.folder.name)
            self.made.c_draw()
            for name in ("loss.svg", "right.svg"):
                self.assertEqual((Path(self.folder.name) / name).read_text().count("<polyline"), 2)
        finally:
            os.chdir(here)


if __name__ == "__main__":
    unittest.main()
