"""./plexi test package     packages, and whether a wrong way to do something is really found"""
import ctypes
import math
import random
import shutil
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


if __name__ == "__main__":
    unittest.main()
