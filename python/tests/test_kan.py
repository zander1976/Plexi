"""./plexi test kan       packages/kan: the hill against B-splines in Python, the slopes against finite differences, a curve that is learned and named,
and examples/kan (both experiments, and both compilers)"""
import math
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
EXAMPLE = HERE / "examples/kan"

# Heights, slant and grid of one curve, and a KAN of 1 -> 2 -> 1 to ask the way back. page.number prints 7 digits behind the point
PROBE = """use kan
use page

constant pieces = 5
constant per    = 9
constant rows   = 16

layout cell {
    float out
}
layout weight {
    float is
    float matters
}

memory {
    heights = room for 9 float
    seen    = rows float
    wanted  = rows float
    middle  = rows * 2 cell
    outs    = rows cell
    losses  = rows float
    inner   = 18 weight, packed by field
    outer   = 18 weight, packed by field
    mistake = float
}

def say(text what, float a, float b, float c) {
    page.words(what)
    page.number(a, 7, 0)
    page.words(" ")
    page.number(b, 7, 0)
    page.words(" ")
    page.number(c, 7, 0)
    page.next()
}

def answer() {
    each middle as me at i {
        r = i / 2
        j = rest(i, 2)
        x = seen.r
        at = j * per
        total = inner.at.is * x
        u = kan.place(x, -1, 1, pieces)
        count m below pieces + 3 {
            w = at + 1 + m
            total = total + inner.w.is * kan.hill(u - as_float(m) + 1)
        }
        out = total
    }
    each outs as me at r {
        total = 0.0
        count j below 2 {
            a = r * 2 + j
            x = middle.a.out
            at = j * per
            total = total + outer.at.is * x
            u = kan.place(x, -1.5, 1.5, pieces)
            count m below pieces + 3 {
                w = at + 1 + m
                total = total + outer.w.is * kan.hill(u - as_float(m) + 1)
            }
        }
        out = total
    }
}
def measure() {
    each losses as me at r {
        d = outs.r.out - wanted.r
        me = d * d
    }
    total = 0.0
    in order losses as it { total = total + it }
    mistake = total / as_float(rows)
}
def think() {
    answer()
    measure()
}

def start() {
    count k below 161 {
        u = as_float(k) / 20 - 4
        say("hill ", u, kan.hill(u), d kan.hill(u) / d u)
    }
    count m below 9 { add maths_free(m) to heights }
    count k below 61 {
        x = as_float(k) / 20 - 1.5
        say("curve ", x, kan.curve(heights, 0, -1, 2, 5, x), 0)
    }
    each seen as x at r { x = luck(r, 4) * 2 - 1 }
    each wanted as y at r { y = seen.r * seen.r }
    each inner as me at i { is = (luck(i, 5) - 0.5) * 1.5 }
    each outer as me at i { is = (luck(i, 6) - 0.5) * 1.5 }
    inner.matters = d mistake / d inner.is after think()
    outer.matters = d mistake / d outer.is after think()
    count i below 18 {
        keep = inner.i.is
        inner.i.is = keep + 0.002
        think()
        up = mistake
        inner.i.is = keep - 0.002
        think()
        down = mistake
        inner.i.is = keep
        say("inner ", as_float(i), inner.i.matters, (up - down) / 0.004)
        keep = outer.i.is
        outer.i.is = keep + 0.002
        think()
        up = mistake
        outer.i.is = keep - 0.002
        think()
        down = mistake
        outer.i.is = keep
        say("outer ", as_float(i), outer.i.matters, (up - down) / 0.004)
    }
    page.show()
}

def maths_free(int m) -> float { return as_float(rest(m * 7 + 3, 11)) / 5 - 1 }
"""

# One edge learns a known curve, and kan.name says what it is
LEARNS = """use kan
use page

constant pieces = 6
constant per    = 10
constant rows   = 200

layout cell {
    float out
}
layout weight {
    float is
    float matters
    float went
    float size
}

memory {
    seen    = rows float
    wanted  = rows float
    outs    = rows cell
    losses  = rows float
    edge    = 10 weight, packed by field
    copied  = room for 10 float
    mistake = float
}

def answer() {
    each outs as me at r {
        x = seen.r
        total = edge.0.is * x
        u = kan.place(x, -1, 1, pieces)
        count m below pieces + 3 {
            w = 1 + m
            total = total + edge.w.is * kan.hill(u - as_float(m) + 1)
        }
        out = total
    }
}
def measure() {
    each losses as me at r {
        d = outs.r.out - wanted.r
        me = d * d
    }
    total = 0.0
    in order losses as it { total = total + it }
    mistake = total / as_float(rows)
}
def think() {
    answer()
    measure()
}
def better(weight w, float how_much) -> weight {
    w.went = w.went * 0.9 + w.matters * 0.1
    w.size = w.size * 0.999 + w.matters * w.matters * 0.001
    w.is = w.is - how_much * w.went / (root(w.size) + 0.00000001)
    return w
}

def start() {
    each seen as x at r { x = as_float(r) / as_float(rows - 1) * 2 - 1 }
    each wanted as y at r { y = WANTED }
    each edge as me at i {
        is = 0
        went = 0
        size = 0
    }
    count s below 1500 {
        edge.matters = d mistake / d edge.is after think()
        edge = better(edge, 0.02 * (1 - as_float(s) / 1500))
    }
    think()
    page.words("off by ")
    page.number(root(mistake), 6, 0)
    page.next()
    count i below 10 { add edge.i.is to copied }
    kan.draw(copied, 0, -1, 1, pieces, -1, 1)
    kan.name(1)
    page.words("named ")
    kan.say(kan.named)
    page.words(", a ")
    page.number(kan.named_a, 5, 0)
    page.words(", b ")
    page.number(kan.named_b, 5, 0)
    page.words(", explains ")
    page.number(kan.named_explains, 6, 0)
    page.next()
    page.show()
}
"""


def run(source, *words):
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "t"
        home.mkdir()
        (home / "main.plexi").write_text(source)
        program = play.build_plain(read_files(home), "t", Path(folder) / "built", home)
        done = subprocess.run([program, *words], cwd=home, capture_output=True, text=True)
    if done.returncode:
        raise AssertionError(done.stdout + done.stderr)
    return done.stdout


def b_spline(knots, j, x, k=3):
    """Cox and de Boor: the B-spline j of order k + 1 on these knots"""
    if k == 0:
        return 1.0 if knots[j] <= x < knots[j + 1] else 0.0
    left = (x - knots[j]) / (knots[j + k] - knots[j]) * b_spline(knots, j, x, k - 1)
    right = (knots[j + k + 1] - x) / (knots[j + k + 1] - knots[j + 1]) * b_spline(knots, j + 1, x, k - 1)
    return left + right


def numbers(said, word):
    return [[float(v) for v in line.split()[1:]] for line in said.splitlines() if line.startswith(word + " ")]


class Kan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.probe = run(PROBE)

    def test_the_hill_is_a_b_spline(self):
        """kan.hill(u) is the cubic B-spline on the knots -2 -1 0 1 2, and 1 at the middle of all four that touch a place"""
        knots = [-2, -1, 0, 1, 2]
        hills = numbers(self.probe, "hill")
        self.assertEqual(len(hills), 161)
        for u, value, _ in hills:
            self.assertAlmostEqual(value, b_spline(knots, 0, u), delta=2e-7, msg=u)
            if -1 <= u <= 1:
                self.assertAlmostEqual(sum(b_spline(knots, 0, u - m) for m in range(-3, 4)), 1.0, places=12)

    def test_a_curve_against_de_boor(self):
        """kan.curve with a slant of heights.0 and 8 heights on 5 pieces of -1 to 2: the B-splines on knots -1 + (j - 3) 0.6, and outside only the slant"""
        heights = [(m * 7 + 3) % 11 / 5 - 1 for m in range(9)]
        knots = [-1 + (j - 3) * 0.6 for j in range(12)]
        for x, value, _ in numbers(self.probe, "curve"):
            real = heights[0] * x + sum(heights[1 + m] * b_spline(knots, m, x) for m in range(8))
            self.assertAlmostEqual(value, real, delta=3e-6, msg=x)

    def test_slopes_of_the_hill(self):
        """d kan.hill(u) / d u from the compiler: as the slope of the B-spline, and as a finite difference of it"""
        knots = [-2, -1, 0, 1, 2]
        for u, _, slope in numbers(self.probe, "hill"):
            h = 1e-6
            finite = (b_spline(knots, 0, u + h) - b_spline(knots, 0, u - h)) / (2 * h)
            self.assertAlmostEqual(slope, finite, delta=2e-5, msg=u)

    def test_the_way_back_through_curves(self):
        """d mistake / d inner.is and d mistake / d outer.is after think(), through two layers of curves: as far as a finite difference of mistake says"""
        for word in ("inner", "outer"):
            rows = numbers(self.probe, word)
            self.assertEqual(len(rows), 18)
            self.assertGreater(max(abs(m) for _, m, _ in rows), 0.01)
            for i, matters, finite in rows:
                self.assertAlmostEqual(matters, finite, delta=2e-3 + 0.01 * abs(finite), msg=f"{word} {i}")

    def test_learns_and_names_a_square(self):
        """One edge learns x^2 - 0.3 from 200 places, is off by little, and kan.name says it is a square: a -0.3, b 1"""
        said = run(LEARNS.replace("WANTED", "seen.r * seen.r - 0.3"))
        off = float(re.search(r"off by\s+([\d.]+)", said).group(1))
        self.assertLess(off, 0.01, said)
        named = re.search(r"named (.+), a\s+(\S+), b\s+(\S+), explains\s+(\S+)", said)
        self.assertEqual(named.group(1), "a square", said)
        self.assertAlmostEqual(float(named.group(2)), -0.3, delta=0.02)
        self.assertAlmostEqual(float(named.group(3)), 1.0, delta=0.03)
        self.assertGreater(float(named.group(4)), 0.999)

    def test_learns_and_names_a_sine(self):
        """And 0.8 sin(2 x): a sine of 2x"""
        said = run(LEARNS.replace("WANTED", "0.8 * maths.sin(2 * seen.r)").replace("use kan\n", "use kan\nuse maths\n"))
        named = re.search(r"named (.+), a\s+(\S+), b\s+(\S+), explains\s+(\S+)", said)
        self.assertEqual(named.group(1), "a sine of 2x", said)
        self.assertAlmostEqual(float(named.group(3)), 0.8, delta=0.03)


class Example(unittest.TestCase):
    def build_and_run(self, folder, *words):
        home = folder / "kan"
        shutil.copytree(EXAMPLE, home, ignore=shutil.ignore_patterns("*.svg"))
        (folder / "five").mkdir()
        (folder / "five/mnist").symlink_to(HERE / "examples/five/mnist")
        program = play.build_plain(read_files(home), "kan", folder / "built", home)
        done = subprocess.run([program, *words], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout, home

    def test_laws(self):
        """Experiment A: the KAN is as close as the noise for the pendulum and the energy, and its curves are read back as the law.
        For the product (how far a ball is thrown) a KAN with one cell in the middle fails: the test says so too"""
        with tempfile.TemporaryDirectory() as folder:
            said, home = self.build_and_run(Path(folder))
            for name in ("pendulum", "energy", "thrown"):
                self.assertTrue(all((home / f"{name}_{e}.svg").read_text().startswith("<svg") for e in range(3)), name)
        off = {m.group(1): (float(m.group(2)), float(m.group(3)), float(m.group(4))) for m in
               re.finditer(r"^(\w+)\s+KAN off by\s+(\S+).*MLP off by\s+(\S+).*the noise alone\s+(\S+)", said, re.M)}
        self.assertLess(off["pendulum"][0], off["pendulum"][2] * 1.2)
        self.assertLess(off["pendulum"][0], off["pendulum"][1])
        self.assertLess(off["energy"][0], off["energy"][2] * 1.2)
        self.assertGreater(off["thrown"][0], off["thrown"][1] * 3)          # where it fails
        laws = dict(re.findall(r"^(\w+)\s+KAN off by.*\n((?:    .*\n|        .*\n)*)", said, re.M))
        along = {(law, m.group(1)): (m.group(2), float(m.group(4))) for law, lines in laws.items()
                 for m in re.finditer(r"^    KAN along (.+?):\s+(.+?) a\s+(\S+)\s+b\s+(\S+)", lines, re.M)}
        self.assertEqual(along["pendulum", "length m"][0], "a root")
        self.assertAlmostEqual(along["pendulum", "length m"][1], 2 * math.pi / math.sqrt(9.81), delta=0.02)    # T = 2 pi sqrt(L / g)
        self.assertEqual(along["pendulum", "mass kg"][0], "flat")
        self.assertEqual(along["energy", "height m"][0], "a line")
        self.assertAlmostEqual(along["energy", "height m"][1], 9.81, delta=0.1)
        self.assertEqual(along["energy", "speed m/s"][0], "a square")
        self.assertAlmostEqual(along["energy", "speed m/s"][1], 0.5, delta=0.01)
        edges = re.findall(r"^    (height m|speed m/s|mass kg) -> middle:\s+(.+?) a ", laws["pendulum"] + laws["energy"], re.M)
        self.assertIn(("mass kg", "flat"), edges)
        self.assertIn(("height m", "a line"), edges)
        self.assertIn(("speed m/s", "a square"), edges)

    @unittest.skipUnless((HERE / "examples/five/mnist/train-images-idx3").exists(), "no digits yet: sh examples/five/get.sh")
    def test_a_kan_head_learns_digits(self):
        """Experiment B, short: the conv net with a KAN head learns 3 rounds of 40 batches, and knows most of 2,000 digits"""
        with tempfile.TemporaryDirectory() as folder:
            said, _ = self.build_and_run(Path(folder), "digits", "quick")
        rounds = [line.split() for line in said.splitlines() if len(line.split()) >= 7 and line.split()[0].isdigit()]
        self.assertEqual([int(r[0]) for r in rounds], [1, 2, 3])
        right = float(re.search(r"nobody looked at:\s*([\d.]+) percent", said).group(1))
        self.assertGreater(right, 90)
        self.assertIn("numbers that learn: 21354, of them in the head: 17930", said)

    def test_both_compilers(self):
        """Experiment A, built by selfhost/build.sh alone: it says the same, times left out, and writes the same pictures"""
        without_times = lambda text: re.sub(r"\s*\d+ ms\b", "", text)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            said, home = self.build_and_run(folder / "python")
            ours = folder / "ours" / "kan"
            shutil.copytree(EXAMPLE, ours, ignore=shutil.ignore_patterns("*.svg"))
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            own = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
            self.assertEqual(own.returncode, 0, own.stderr)
            self.assertEqual(without_times(own.stdout), without_times(said))
            for picture in sorted(home.glob("*.svg")):
                self.assertEqual((ours / picture.name).read_bytes(), picture.read_bytes(), picture.name)


if __name__ == "__main__":
    unittest.main()
