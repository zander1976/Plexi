"""./plexi test math     waves (Fourier), the poles of packages/system (Laplace), Hamilton's way with slopes, stats.count_in and the chances, and judge.
Against what Python works out by itself, with twice the digits: a sum for every frequency, roots that were chosen first, math.erf and math.lgamma, and pairs counted one by one.
And the MATLAB side: packages/linear against fractions and Hilbert tables, packages/ode against Van der Pol and what the books say, packages/lowest against Rosenbrock,
and the heat of examples/workshop against the exact answer of its grid."""
import cmath
import ctypes
import math
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

from fractions import Fraction

import play
from compiler import compile_text, read_files
from package import HERE

MAIN = """use waves
use system
use stats
use judge
use space

layout planet {
    vec3 q
    vec3 p
}

memory {
    sound = room for 65536 float
    side  = room for 65536 float
    truth = room for 100000 int
    guess = room for 100000 int
    score = room for 100000 float
    tried = room for 1 planet
    leapt = room for 1 planet
}

def put(float x, float y) {
    add x to sound
    add y to side
}
def again() {
    clear sound
    clear side
    clear truth
    clear guess
    clear score
}
def split() {
    waves.take(sound)
    waves.split()
}
def split_pairs() {
    waves.take_pairs(sound, side)
    waves.split()
}
def slow() {
    waves.take(sound)
    waves.slow()
}
def back() { waves.back() }
def hann_split() {
    waves.take(sound)
    waves.hann()
    waves.split()
}
def loudest_ones(float rate, int many) { waves.loudest_ones(rate, many) }
def out_x(int k) -> float { return waves.out.k.x }
def out_y(int k) -> float { return waves.out.k.y }
def again_x(int k) -> float { return waves.again.k.x }
def again_y(int k) -> float { return waves.again.k.y }
def loudest(float rate) -> float { return waves.loudest(rate) }

def start_system() { system.begin() }
def over(float x) { system.over(x) }
def under(float x) { system.under(x) }
def poles() { system.find_poles() }
def knocked(float s) { system.knocked(s) }
def exactly(float push, float s) { system.exactly(push, s) }
def pole_x(int i) -> float { return system.poles.i.x }
def pole_y(int i) -> float { return system.poles.i.y }
def zero_x(int i) -> float { return system.zeros.i.x }
def zero_y(int i) -> float { return system.zeros.i.y }
def part_x(int i) -> float { return system.parts.i.x }
def part_y(int i) -> float { return system.parts.i.y }
def steady() -> bool { return system.is_steady }
def answer(int i) -> float { return system.answers.i }
def time_at(int i) -> float { return system.times.i }

def histogram(float low, float high, int n) { stats.count_in(sound, low, high, n) }
def counted(int k) -> int { return stats.counted.k }
def bell_below(float x, float m, float s) -> float { return stats.bell_below(x, m, s) }
def bell_height(float x, float m, float s) -> float { return stats.bell_height(x, m, s) }
def even_below(float x, float a, float b) -> float { return stats.even_below(x, a, b) }
def tries_exactly(int k, int n, float p) -> float { return stats.tries_exactly(k, n, p) }
def tries_up_to(int k, int n, float p) -> float { return stats.tries_up_to(k, n, p) }
def times_exactly(int k, float m) -> float { return stats.times_exactly(k, m) }
def times_up_to(int k, float m) -> float { return stats.times_up_to(k, m) }
def bell_luck(int w, int t) -> float { return stats.bell_luck(w, t, 3, 2) }
def tries_luck(int w, int t) -> int { return stats.tries_luck(w, t, 30, 0.3) }
def times_luck(int w, int t) -> int { return stats.times_luck(w, t, 4.5) }

def put_guess(int t, int g, float s) {
    add t to truth
    add g to guess
    add s to score
}
def confusion(int k) { judge.confusion(truth, guess, k) }
def curves() { judge.curves(truth, score) }
def cell(int t, int g) -> int { return judge.cell(t, g) }
def right() -> float { return judge.right() }
def precision(int k) -> float { return judge.precision(k) }
def recall(int k) -> float { return judge.recall(k) }
def f1(int k) -> float { return judge.f1(k) }
def f1_of_all() -> float { return judge.f1_of_all() }
def f1_by_many() -> float { return judge.f1_by_many() }
def many(int k) -> int { return judge.many(k) }
def report() { judge.report() }
def report_long() -> int { return count(judge.words) }
def report_letter(int k) -> int { return as_int(judge.words.k) }
def area() -> float { return judge.area }
def exact_area() -> float { return judge.exact_area }
def curve_points() -> int { return count(judge.found) }

// Hamilton: only the energy is written. The slopes say how it moves
def spring(float q, float p) -> float { return p * p / 2 + 3 * q * q / 2 }
def spring_moves(float q, float p) -> float { return d spring(q, p) / d p }
def spring_pulled(float q, float p) -> float { return 0 - d spring(q, p) / d q }
def orbit(vec3 q, vec3 p) -> float { return space.along(p, p) / 2 - 1 / space.length(q) }
def orbit_pulled_x(float x, float y) -> float { return 0 - (d orbit(vec3(x, y, 0), vec3(0, 0, 0)) / d q).x }
def orbit_start() {
    clear tried
    clear leapt
    add planet(vec3(1, 0, 0), vec3(0, 0.8, 0)) to tried
    add planet(vec3(1, 0, 0), vec3(0, 0.8, 0)) to leapt
}
def orbit_steps(int n, float dt) {
    count k below n {
        each tried as it for dt {
            q' = d orbit(it.q, it.p) / d p
            p' = vec3(0, 0, 0) - d orbit(it.q, it.p) / d q
        }
        each leapt as it {
            half = it.p - d orbit(it.q, it.p) / d q * (dt / 2)
            q = it.q + d orbit(it.q, half) / d p * dt
            p = half - d orbit(q, half) / d q * (dt / 2)
        }
    }
}
def tried_energy() -> float { return orbit(tried.0.q, tried.0.p) }
def leapt_energy() -> float { return orbit(leapt.0.q, leapt.0.p) }
"""

as_float = lambda x: ctypes.c_float(x).value
I, F = ctypes.c_int32, ctypes.c_float


def fourier(xs):
    n = len(xs)
    return [sum(x * cmath.exp(-2j * cmath.pi * k * i / n) for i, x in enumerate(xs)) for k in range(n)]


def polynomial(roots, first):
    out = [first]
    for r in roots:
        out = [a - r * b for a, b in zip(out + [0], [0] + out)]
    return [c.real for c in out]


def value(numbers, s):
    out = 0
    for n in numbers:
        out = out * s + n
    return out


class Math(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        home = Path(cls.folder.name)
        (home / "main.plexi").write_text(MAIN)
        header, code = compile_text(read_files(home), "s")
        (home / "s.c").write_text(code)
        (home / "s.h").write_text(header)
        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-Wall", "-Wextra", "-Werror", "-shared", "-fPIC", str(home / "s.c"), "-o", str(home / "s.so")], check=True)
        cls.made = ctypes.CDLL(str(home / "s.so"))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def f(self, name, kinds=(), back=F):
        one = getattr(self.made, "s_" + name)
        one.argtypes, one.restype = list(kinds), back
        return one

    def fill(self, xs, ys=None):
        self.made.s_again()
        put = self.f("put", (F, F), None)
        for i, x in enumerate(xs):
            put(x, ys[i] if ys else 0)

    def spectrum(self, n, name="out"):
        x, y = self.f(name + "_x", (I,)), self.f(name + "_y", (I,))
        return [complex(x(k), y(k)) for k in range(n)]

    def test_waves(self):
        """The trick gives what a sum for each frequency gives, for real rows and rows with a side, and back() brings the sound back"""
        luck = random.Random(1)
        for n in (2, 4, 8, 16, 128, 512):
            xs = [as_float(luck.gauss(0, 1)) for _ in range(n)]
            ys = [as_float(luck.gauss(0, 1)) for _ in range(n)]
            big = max(map(abs, fourier(xs)))
            self.fill(xs)
            self.made.s_split()
            self.assertLess(max(abs(a - b) for a, b in zip(self.spectrum(n), fourier(xs))), 2e-6 * big * math.log2(n + 1), n)
            self.made.s_back()
            self.assertLess(max(abs(a - b) for a, b in zip(self.spectrum(n, "again"), xs)), 3e-6 * max(map(abs, xs)), n)
            self.made.s_slow()
            self.assertLess(max(abs(a - b) for a, b in zip(self.spectrum(n), fourier(xs))), 2e-6 * big * math.log2(n + 1), n)
            self.fill(xs, ys)
            self.made.s_split_pairs()
            both = fourier([complex(a, b) for a, b in zip(xs, ys)])
            self.assertLess(max(abs(a - b) for a, b in zip(self.spectrum(n), both)), 2e-6 * max(map(abs, both)) * math.log2(n + 1), n)

    def test_notes(self):
        """Three notes in noise, between two frequencies of the trick: found to a tenth of a time in a second"""
        rate, n = 44100.0, 16384
        luck = random.Random(2)
        notes = [(440, 1), (659.26, 0.5), (1046.5, 0.25)]
        self.fill([as_float(sum(loud * math.sin(2 * math.pi * often * i / rate + often) for often, loud in notes) + luck.gauss(0, 0.1)) for i in range(n)])
        self.made.s_hann_split()
        self.assertLess(abs(self.f("loudest", (F,))(rate) - 440), 0.1)
        self.f("loudest_ones", (F, I), None)(rate, 3)
        found = self.f("waves_found_get", (I,))
        for k, (often, _) in enumerate(notes):
            self.assertLess(abs(found(k) - often), 0.1, (k, found(k)))

    def test_poles(self):
        """Systems made of roots that were chosen first: the poles are those roots, the parts are what the book says, and knocked() and exactly() are the sum of e^(p t)"""
        luck = random.Random(3)
        for size in (1, 2, 3, 4, 5, 6, 8):
            for _ in range(3):
                roots = []
                while len(roots) < size:
                    if size - len(roots) >= 2 and luck.random() < 0.6:
                        r = complex(-luck.uniform(0.2, 2), luck.uniform(0.5, 6))
                        roots += [r, r.conjugate()]
                    else:
                        roots.append(complex(-luck.uniform(0.2, 3), 0))
                under = [as_float(c) for c in polynomial(roots, luck.uniform(0.5, 3))]
                over = [as_float(luck.uniform(0.5, 3)) for _ in range(luck.randrange(1, size + 1))]
                self.made.s_start_system()
                for c in over:
                    self.f("over", (F,), None)(c)
                for c in under:
                    self.f("under", (F,), None)(c)
                self.made.s_poles()
                self.assertTrue(self.f("steady", (), ctypes.c_bool)())
                poles = [complex(self.f("pole_x", (I,))(i), self.f("pole_y", (I,))(i)) for i in range(size)]
                for r in roots:
                    self.assertLess(min(abs(p - r) for p in poles), 1e-4 * (1 + abs(r)), (roots, poles))
                slope = lambda s: sum(c * (len(under) - 1 - j) * s ** (len(under) - 2 - j) for j, c in enumerate(under[:-1]))
                for i, p in enumerate(poles):
                    part = complex(self.f("part_x", (I,))(i), self.f("part_y", (I,))(i))
                    right = value(over, p) / slope(p)
                    self.assertLess(abs(part - right), 1e-3 * (1 + abs(right)))
                knock = lambda t: sum(value(over, p) / slope(p) * cmath.exp(p * t) for p in poles).real
                push = lambda t: value(over, 0) / value(under, 0) + sum(value(over, p) / (slope(p) * p) * cmath.exp(p * t) for p in poles).real
                for name, right in (("knocked", knock), ("exactly", push)):
                    if name == "knocked":
                        self.f("knocked", (F,), None)(5)
                    else:
                        self.f("exactly", (F, F), None)(1, 5)
                    found = [(self.f("time_at", (I,))(i), self.f("answer", (I,))(i)) for i in range(0, 1001, 10)]
                    big = max(abs(right(t)) for t, _ in found)
                    self.assertLess(max(abs(a - right(t)) for t, a in found), 5e-4 * big, (name, roots))     # the poles of the book are floats here too
        self.made.s_start_system()
        for c in (1,):
            self.f("over", (F,), None)(c)
        for c in (1, -1, 4):
            self.f("under", (F,), None)(c)
        self.made.s_poles()
        self.assertFalse(self.f("steady", (), ctypes.c_bool)())

    def test_hamilton(self):
        """The slopes of the energy are how it moves. By tries the planet leaks energy, by leaps it keeps it"""
        moves, pulled = self.f("spring_moves", (F, F)), self.f("spring_pulled", (F, F))
        self.assertEqual((moves(0.5, 2), pulled(0.5, 2)), (2, -1.5))
        x, y = 0.6, -0.8                                            # 1 from the sun: pulled with 1, towards it
        self.assertAlmostEqual(self.f("orbit_pulled_x", (F, F))(x, y), -0.6, 6)
        self.made.s_orbit_start()
        first = self.f("tried_energy")()
        self.f("orbit_steps", (I, F), None)(40 * 300, 0.1)           # 300 rounds
        tried, leapt = self.f("tried_energy")(), self.f("leapt_energy")()
        self.assertGreater(abs(tried - first), 0.05 * abs(first))
        self.assertLess(abs(leapt - first), 0.02 * abs(first))

    def test_counting(self):
        luck = random.Random(4)
        xs = [as_float(luck.gauss(0, 1)) for _ in range(5000)]
        self.fill(xs)
        self.f("histogram", (F, F, I), None)(-2, 2, 13)
        edges = [-2 + 4 * k / 13 for k in range(14)]
        for k in range(13):
            self.assertEqual(self.f("counted", (I,), I)(k), sum(edges[k] <= x < edges[k + 1] for x in xs if -2 <= x < 2), k)

    def test_chances(self):
        luck = random.Random(5)
        exact = lambda lg: math.exp(lg)
        for _ in range(2000):
            x, m, s = luck.uniform(-6, 6), luck.uniform(-2, 2), luck.uniform(0.2, 3)
            self.assertAlmostEqual(self.f("bell_below", (F, F, F))(x, m, s), 0.5 * (1 + math.erf((x - m) / s / math.sqrt(2))), delta=1e-6)
            height = math.exp(-((x - m) / s) ** 2 / 2) / s / math.sqrt(2 * math.pi)
            self.assertAlmostEqual(self.f("bell_height", (F, F, F))(x, m, s), height, delta=max(height * 1e-4, 1e-30))
            self.assertAlmostEqual(self.f("even_below", (F, F, F))(x, -1, 2), min(max((x + 1) / 3, 0), 1), delta=1e-6)
            n, p = luck.randrange(1, 300), luck.uniform(0.01, 0.99)
            k = luck.randrange(0, n + 1)
            pmf = lambda j: exact(math.lgamma(n + 1) - math.lgamma(j + 1) - math.lgamma(n - j + 1) + j * math.log(p) + (n - j) * math.log(1 - p))
            self.assertAlmostEqual(self.f("tries_exactly", (I, I, F))(k, n, p), pmf(k), delta=4e-4 * pmf(k) + 1e-7)        # log_of_product of 300 is 1400, and a float of that is only right to 0.0001
            self.assertAlmostEqual(self.f("tries_up_to", (I, I, F))(k, n, p), sum(pmf(j) for j in range(k + 1)), delta=3e-4)
            mean, k = luck.uniform(0.1, 60), luck.randrange(0, 120)
            poisson = lambda j: exact(j * math.log(mean) - mean - math.lgamma(j + 1))
            self.assertAlmostEqual(self.f("times_exactly", (I, F))(k, mean), poisson(k), delta=4e-4 * poisson(k) + 1e-7)
            self.assertAlmostEqual(self.f("times_up_to", (I, F))(k, mean), sum(poisson(j) for j in range(k + 1)), delta=1e-4)
        bells = [self.f("bell_luck", (I, I))(i, j) for i in range(100) for j in range(100)]
        tries = [self.f("tries_luck", (I, I), I)(i, 1) for i in range(10000)]
        times = [self.f("times_luck", (I, I), I)(i, 2) for i in range(10000)]
        for many, mean, variance in ((bells, 3, 4), (tries, 9, 6.3), (times, 4.5, 4.5)):
            m = sum(many) / len(many)
            self.assertAlmostEqual(m, mean, delta=0.05 * math.sqrt(variance) * 2)
            self.assertAlmostEqual(sum((x - m) ** 2 for x in many) / len(many), variance, delta=0.05 * variance)

    def test_judge(self):
        """Counted one by one in Python: the area under the ROC curve is how often a yes has a higher score than a no, with half for the same"""
        luck = random.Random(6)
        for n, kinds, digits in ((40, 2, 1), (300, 3, 2), (2000, 5, 1), (3000, 2, 3)):
            truth = [luck.randrange(kinds) for _ in range(n)]
            guess = [t if luck.random() < 0.7 else luck.randrange(kinds) for t in truth]
            self.made.s_again()
            for t, g in zip(truth, guess):
                self.f("put_guess", (I, I, F), None)(t, g, 0)
            self.f("confusion", (I,), None)(kinds)
            cells = [[sum(t == a and g == b for t, g in zip(truth, guess)) for b in range(kinds)] for a in range(kinds)]
            for a in range(kinds):
                for b in range(kinds):
                    self.assertEqual(self.f("cell", (I, I), I)(a, b), cells[a][b])
            self.assertAlmostEqual(self.f("right")(), sum(cells[k][k] for k in range(kinds)) / n, 6)
            f1s = []
            for k in range(kinds):
                p = cells[k][k] / max(1, sum(cells[a][k] for a in range(kinds)))
                r = cells[k][k] / max(1, sum(cells[k]))
                f1s.append(2 * p * r / (p + r) if p + r else 0)
                self.assertAlmostEqual(self.f("precision", (I,))(k), p, 6)
                self.assertAlmostEqual(self.f("recall", (I,))(k), r, 6)
                self.assertAlmostEqual(self.f("f1", (I,))(k), f1s[-1], 6)
            self.assertAlmostEqual(self.f("f1_of_all")(), sum(f1s) / kinds, 6)
            support = [sum(row) for row in cells]
            self.assertEqual([self.f("many", (I,), I)(k) for k in range(kinds)], support)
            self.assertAlmostEqual(self.f("f1_by_many")(), sum(f * m for f, m in zip(f1s, support)) / n, 6)
            self.made.s_report()                                            # as sklearn's classification_report, with 3 digits
            text = bytes(self.f("report_letter", (I,), I)(k) for k in range(self.f("report_long", (), I)())).decode()
            lines = text.splitlines()
            self.assertEqual(lines[0].split(), ["kind", "precision", "recall", "f1", "many"])
            for k in range(kinds):
                p = cells[k][k] / max(1, sum(cells[a][k] for a in range(kinds)))
                r = cells[k][k] / max(1, sum(cells[k]))
                self.assertEqual(len(lines[1 + k]), 43)                     # in columns
                said = [float(x) for x in lines[1 + k].split()]
                self.assertEqual(said[0], k)
                self.assertEqual(said[4], support[k])
                for got, want in zip(said[1:4], (p, r, f1s[k])):
                    self.assertLessEqual(abs(got - want), 0.0005 + 1e-6)     # 0.8125 is 0.813 here, and 0.812 in Python, which rounds to even
            self.assertEqual(lines[kinds + 2].split()[::2], ["right", str(n)])
            self.assertLessEqual(abs(float(lines[kinds + 2].split()[1]) - sum(cells[k][k] for k in range(kinds)) / n), 0.0005 + 1e-6)
            self.assertEqual(len(lines), kinds + 5)
            yes = [int(luck.random() < 0.2) for _ in range(n)]
            score = [as_float(round(y * 1.2 + luck.gauss(0, 1), digits)) for y in yes]
            self.made.s_again()
            for y, s in zip(yes, score):
                self.f("put_guess", (I, I, F), None)(y, 0, s)
            self.made.s_curves()
            ups = [s for y, s in zip(yes, score) if y]
            downs = [s for y, s in zip(yes, score) if not y]
            auc = sum((a > b) + 0.5 * (a == b) for a in ups for b in downs) / len(ups) / len(downs)
            self.assertAlmostEqual(self.f("area")(), auc, delta=1e-5)
            pairs = sorted(zip(score, yes), reverse=True)
            precision, found, seen, total = [], 0, 0, 0.0
            levels = sorted(set(score), reverse=True)
            for level in levels:
                here = [y for s, y in pairs if s == level]
                before = found
                found += sum(here)
                seen += len(here)
                total += (found - before) / len(ups) * found / seen
            self.assertAlmostEqual(self.f("exact_area")(), total, delta=1e-5)
            self.assertEqual(self.f("curve_points", (), I)(), len(levels) + 1)


SOLVERS = """use linear
use ode
use lowest

memory {
    a = 16384 double
    b = 16384 double
    zeros = 16384 double
    first = 64 double
    strength = double
    size = int
}

def put(int i, double x) { a.i = x }
def put_b(int i, double x) { b.i = x }
def lu(int n) { linear.lu(a, n) }
def solve() { linear.solve(b) }
def answer(int i) -> double { return linear.answer.i }
def determinant() -> double { return linear.determinant() }
def invert() { linear.invert() }
def inverse(int i) -> double { return linear.inverse.i }
def is_one() -> bool { return linear.is_one }
def how_sure() -> double { return linear.how_sure }
def qr(int m, int w) { linear.qr(a, m, w) }
def q(int i) -> double { return linear.orthogonal.i }
def r(int i) -> double { return linear.triangle.i }
def least(int m, int w) { linear.least(a, b, m, w) }
def left_over() -> double { return linear.left_over }
def cholesky(int n) { linear.cholesky(a, n) }
def lower(int i) -> double { return linear.lower.i }
def solve_cholesky() { linear.solve_cholesky(b) }
def eigen(int n) { linear.eigen(a, n) }
def value(int i) -> double { return linear.values.i }
def vector(int i) -> double { return linear.vectors.i }
def svd(int m, int w) { linear.svd(a, m, w) }
def singular(int i) -> double { return linear.singular.i }
def u(int i) -> double { return linear.u_side.i }
def v(int i) -> double { return linear.v_side.i }
def poisson(many double x, int i) -> double {
    out = x.i * 2.0
    when i > 0 { out = out - x.(i - 1) }
    when i < size - 1 { out = out - x.(i + 1) }
    return out
}
def conjugate(int n) {
    size = n
    linear.conjugate(poisson, b, zeros, n, 0.000000000001, 1000)
}
def found(int i) -> double { return linear.found.i }
def rounds() -> int { return linear.rounds }

def spring(many double y, double t, int i) -> double {
    out = y.1
    when i == 1 { out = 0 - y.0 }
    return out
}
def vdp(many double y, double t, int i) -> double {
    out = y.1
    when i == 1 { out = strength * (1.0 - y.0 * y.0) * y.1 - y.0 }
    return out
}
def begin(double y0, double y1) {
    clear zeros
    add y0 to zeros
    add y1 to zeros
    ode.begin(zeros, as_double(0))
    clear zeros
    count i below 16384 { add as_double(0) to zeros }
}
def rk4_spring(double dt, int many) { ode.rk4(spring, dt, many) }
def rk4_vdp(double mu, double dt, int many) {
    strength = mu
    ode.rk4(vdp, dt, many)
}
def rk45_vdp(double mu, double until, double sure) {
    strength = mu
    ode.rk45(vdp, until, sure)
}
def stiff_vdp(double mu, double until, double sure) {
    strength = mu
    ode.stiff(vdp, until, sure)
}
def y(int i) -> double { return ode.y.i }
def t() -> double { return ode.t }
def steps() -> int { return ode.steps }
def rejected() -> int { return ode.rejected }
def is_done() -> bool { return ode.is_done }
def times() -> int { return count(ode.times) }
def time_at(int k) -> double { return ode.times.k }
def seen_at(int k) -> double { return ode.seen.k }

def rosenbrock(many double x) -> double { return (1.0 - x.0) * (1.0 - x.0) + 100.0 * (x.1 - x.0 * x.0) * (x.1 - x.0 * x.0) }
def bowl(many double x) -> double {
    total = as_double(0)
    count i below count(x) {
        total = total + as_double(i + 1) * (x.i - as_double(i)) * (x.i - as_double(i))
        when i > 0 { total = total + x.i * x.(i - 1) }
    }
    return total
}
def from_here(int n, double x0, double x1) {
    clear zeros
    add x0 to zeros
    add x1 to zeros
    count i from 2 to n - 1 { add as_double(0) to zeros }
    lowest.begin(zeros)
    clear zeros
    count i below 16384 { add as_double(0) to zeros }
}
def lbfgs(bool is_bowl) {
    choose {
        when is_bowl { lowest.lbfgs(bowl, 0.0000000001, 1000) }
        otherwise { lowest.lbfgs(rosenbrock, 0.0000000001, 1000) }
    }
}
def descent() { lowest.descent(rosenbrock, 0.00001, 100000) }
def simplex(bool is_bowl) {
    choose {
        when is_bowl { lowest.simplex(bowl, 0.5, 0.00000000001, 100000) }
        otherwise { lowest.simplex(rosenbrock, 0.1, 0.00000000001, 100000) }
    }
}
def low_x(int i) -> double { return lowest.x.i }
def low_value() -> double { return lowest.value }
def low_rounds() -> int { return lowest.rounds }
def low_done() -> bool { return lowest.is_done }
"""
SOLVERS_ZEROS = "    zeros = room for 16384 double"


def exact_solve(lines, goal):
    """In fractions: Gauss, with any line that is not 0"""
    n = len(goal)
    rows = [[Fraction(x) for x in line] + [Fraction(g)] for line, g in zip(lines, goal)]
    for c in range(n):
        best = next(r for r in range(c, n) if rows[r][c])
        rows[c], rows[best] = rows[best], rows[c]
        for r in range(n):
            if r != c and rows[r][c]:
                k = rows[r][c] / rows[c][c]
                rows[r] = [x - k * y for x, y in zip(rows[r], rows[c])]
    return [rows[i][n] / rows[i][i] for i in range(n)]


def exact_determinant(lines):
    rows, out, n = [[Fraction(x) for x in line] for line in lines], Fraction(1), len(lines)
    for c in range(n):
        best = next((r for r in range(c, n) if rows[r][c]), None)
        if best is None:
            return Fraction(0)
        if best != c:
            rows[c], rows[best], out = rows[best], rows[c], -out
        out *= rows[c][c]
        for r in range(c + 1, n):
            k = rows[r][c] / rows[c][c]
            rows[r] = [x - k * y for x, y in zip(rows[r], rows[c])]
    return out


def symmetric_values(lines, sweeps=60):
    """Jacobi in Python's doubles, the way numpy.linalg.eigvalsh would be checked by hand"""
    a, n = [list(map(float, line)) for line in lines], len(lines)
    for _ in range(sweeps):
        if sum(a[p][q] ** 2 for p in range(n) for q in range(p + 1, n)) < 1e-300:
            break
        for p in range(n):
            for q in range(p + 1, n):
                if a[p][q] == 0:
                    continue
                theta = (a[q][q] - a[p][p]) / (2 * a[p][q])
                t = math.copysign(1, theta) / (abs(theta) + math.sqrt(theta * theta + 1))
                c = 1 / math.sqrt(t * t + 1)
                s = t * c
                for k in range(n):
                    a[k][p], a[k][q] = c * a[k][p] - s * a[k][q], s * a[k][p] + c * a[k][q]
                for k in range(n):
                    a[p][k], a[q][k] = c * a[p][k] - s * a[q][k], s * a[p][k] + c * a[q][k]
    return sorted(a[i][i] for i in range(n))


HILBERT_CONDITION = {4: 1.6e4, 6: 1.5e7, 8: 1.5e10, 10: 1.6e13}
D, I32, B = ctypes.c_double, ctypes.c_int32, ctypes.c_bool


class Solvers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        home = Path(cls.folder.name)
        files = {"main": SOLVERS, **{name: (HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("linear", "ode", "lowest", "maths")}}
        header, code = compile_text(files, "v")
        (home / "v.c").write_text(code)
        (home / "v.h").write_text(header)
        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", "-pthread", str(home / "v.c"), "-o", str(home / "v.so")], check=True)
        cls.made = ctypes.CDLL(str(home / "v.so"))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def f(self, name, kinds=(), back=D):
        one = getattr(self.made, "v_" + name)
        one.argtypes, one.restype = list(kinds), back
        return one

    def table(self, lines, b=()):
        put, put_b = self.f("put", (I32, D), None), self.f("put_b", (I32, D), None)
        wide = len(lines[0])
        for r, line in enumerate(lines):
            for c, x in enumerate(line):
                put(r * wide + c, float(x))
        for i, x in enumerate(b):
            put_b(i, float(x))

    def read(self, name, n):
        one = self.f(name, (I32,))
        return [one(i) for i in range(n)]

    def test_hilbert(self):
        """1 / (r + c + 1): x all 1 comes back as well as the condition allows, det(H4) is 1/6048000, and inv(H) has whole numbers that a book knows"""
        for n in (4, 6, 8, 10):
            with self.subTest(n=n):
                h = [[Fraction(1, r + c + 1) for c in range(n)] for r in range(n)]
                b = [sum(line) for line in h]
                self.table(h, b)
                self.f("lu", (I32,), None)(n)
                self.f("solve", (), None)()
                self.assertTrue(self.f("is_one", (), B)())
                for x in self.read("answer", n):
                    self.assertAlmostEqual(x, 1, delta=HILBERT_CONDITION[n] * 1e-15 * n)
                self.assertAlmostEqual(self.f("determinant")() / float(exact_determinant(h)), 1, delta=HILBERT_CONDITION[n] * 1e-15)
                self.f("invert", (), None)()
                inverse = self.read("inverse", n * n)
                for i in range(n):
                    for j in range(n):          # Choi (1983): (-1)^(i+j) (i+j+1) C(n+i, n-j-1) C(n+j, n-i-1) C(i+j, i)^2
                        right = (-1) ** (i + j) * (i + j + 1) * math.comb(n + i, n - j - 1) * math.comb(n + j, n - i - 1) * math.comb(i + j, i) ** 2
                        self.assertAlmostEqual(inverse[i * n + j] / right, 1, delta=HILBERT_CONDITION[n] * 1e-14)
        h = [[1 / (r + c + 1) for c in range(14)] for r in range(14)]
        self.table(h)
        self.f("lu", (I32,), None)(14)
        self.assertFalse(self.f("is_one", (), B)())           # 1e18: as good as the same lines
        self.assertLess(self.f("how_sure")(), 1e-15)

    def test_lu(self):
        luck = random.Random(11)
        for n in (1, 2, 3, 5, 9, 16, 40):
            with self.subTest(n=n):
                lines = [[luck.randint(-50, 50) / 8 for _ in range(n)] for _ in range(n)]
                goal = [luck.randint(-50, 50) / 4 for _ in range(n)]
                if exact_determinant(lines) == 0:
                    continue
                self.table(lines, goal)
                self.f("lu", (I32,), None)(n)
                self.f("solve", (), None)()
                right = [float(x) for x in exact_solve(lines, goal)]
                big = max(map(abs, right))
                for a, b in zip(self.read("answer", n), right):
                    self.assertAlmostEqual(a, b, delta=big * 1e-11)
                det = float(exact_determinant(lines))
                self.assertAlmostEqual(self.f("determinant")() / det, 1, delta=1e-11)
        self.table([[1, 2, 3], [4, 5, 6], [7, 8, 9]])
        self.f("lu", (I32,), None)(3)
        self.assertFalse(self.f("is_one", (), B)())
        self.table([[0, 1], [1, 0]], [3, 4])
        self.f("lu", (I32,), None)(2)
        self.f("solve", (), None)()
        self.assertEqual(self.read("answer", 2), [4, 3])
        self.assertEqual(self.f("determinant")(), -1)

    def test_qr_and_least_squares(self):
        """Q R is A, Q has columns of length 1 that stand square on each other, R has only 0 under the slope. Least squares: what A'A x = A'b says, in fractions"""
        luck = random.Random(12)
        for m, w in ((3, 3), (6, 2), (20, 5), (100, 8)):
            with self.subTest(m=m, w=w):
                a = [[luck.randint(-20, 20) / 4 for _ in range(w)] for _ in range(m)]
                b = [luck.randint(-40, 40) / 4 for _ in range(m)]
                self.table(a, b)
                self.f("qr", (I32, I32), None)(m, w)
                q, r = self.read("q", m * w), self.read("r", w * w)
                for i in range(m):
                    for j in range(w):
                        self.assertAlmostEqual(sum(q[i * w + k] * r[k * w + j] for k in range(w)), a[i][j], delta=1e-12 * 20)
                for j in range(w):
                    for k in range(w):
                        self.assertAlmostEqual(sum(q[i * w + j] * q[i * w + k] for i in range(m)), float(j == k), delta=1e-13)
                        if k < j:
                            self.assertEqual(r[j * w + k], 0)
                self.f("least", (I32, I32), None)(m, w)
                normal = [[sum(Fraction(a[i][j]) * Fraction(a[i][k]) for i in range(m)) for k in range(w)] for j in range(w)]
                right = exact_solve(normal, [sum(Fraction(a[i][j]) * Fraction(b[i]) for i in range(m)) for j in range(w)])
                for x, y in zip(self.read("answer", w), right):
                    self.assertAlmostEqual(x, float(y), delta=1e-11)
                left = math.sqrt(float(sum((sum(Fraction(a[i][j]) * y for j, y in enumerate(right)) - Fraction(b[i])) ** 2 for i in range(m))))
                self.assertAlmostEqual(self.f("left_over")(), left, delta=1e-10 * (1 + left))

    def test_cholesky(self):
        luck = random.Random(13)
        for n in (1, 3, 7, 20):
            with self.subTest(n=n):
                m = [[Fraction(luck.randint(-9, 9), 4) for _ in range(n)] for _ in range(n)]
                a = [[sum(m[i][k] * m[j][k] for k in range(n)) + (i == j) for j in range(n)] for i in range(n)]
                b = [luck.randint(-20, 20) for _ in range(n)]
                self.table(a, b)
                self.f("cholesky", (I32,), None)(n)
                self.assertTrue(self.f("is_one", (), B)())
                low = self.read("lower", n * n)
                for i in range(n):
                    for j in range(n):
                        self.assertAlmostEqual(sum(low[i * n + k] * low[j * n + k] for k in range(n)), float(a[i][j]), delta=1e-12 * float(max(max(line) for line in a)))
                        if j > i:
                            self.assertEqual(low[i * n + j], 0)
                self.f("solve_cholesky", (), None)()
                right = exact_solve(a, b)
                for x, y in zip(self.read("answer", n), right):
                    self.assertAlmostEqual(x, float(y), delta=1e-10 * (1 + abs(float(y))))
        self.table([[1, 2], [2, 1]])
        self.f("cholesky", (I32,), None)(2)
        self.assertFalse(self.f("is_one", (), B)())

    def test_eigen_and_svd(self):
        """2 on the slope and -1 next to it: 2 - 2 cos(k pi / (n + 1)). Random ones: A v = value v, and what Jacobi in Python says. The SVD: U S V' is A, and S squared are the values of A'A"""
        for n in (2, 5, 12, 30):
            lines = [[2 if i == j else -1 if abs(i - j) == 1 else 0 for j in range(n)] for i in range(n)]
            self.table(lines)
            self.f("eigen", (I32,), None)(n)
            for k, x in enumerate(self.read("value", n)):
                self.assertAlmostEqual(x, 2 - 2 * math.cos((k + 1) * math.pi / (n + 1)), delta=1e-14 * n)
        luck = random.Random(14)
        for n in (3, 8, 20):
            with self.subTest(n=n):
                m = [[luck.uniform(-3, 3) for _ in range(n)] for _ in range(n)]
                a = [[(m[i][j] + m[j][i]) / 2 for j in range(n)] for i in range(n)]
                self.table(a)
                self.f("eigen", (I32,), None)(n)
                values, vectors = self.read("value", n), self.read("vector", n * n)
                for got, right in zip(values, symmetric_values(a)):
                    self.assertAlmostEqual(got, right, delta=1e-12)
                for k in range(n):
                    for i in range(n):
                        self.assertAlmostEqual(sum(a[i][j] * vectors[j * n + k] for j in range(n)), values[k] * vectors[i * n + k], delta=1e-12)
        for m_, w in ((3, 3), (10, 4), (40, 12)):
            with self.subTest(m=m_, w=w):
                a = [[luck.uniform(-2, 2) for _ in range(w)] for _ in range(m_)]
                self.table(a)
                self.f("svd", (I32, I32), None)(m_, w)
                s, u, v = self.read("singular", w), self.read("u", m_ * w), self.read("v", w * w)
                self.assertEqual(s, sorted(s, reverse=True))
                for i in range(m_):
                    for j in range(w):
                        self.assertAlmostEqual(sum(u[i * w + k] * s[k] * v[j * w + k] for k in range(w)), a[i][j], delta=1e-12)
                ata = [[sum(a[i][j] * a[i][k] for i in range(m_)) for k in range(w)] for j in range(w)]
                for got, right in zip(sorted(x * x for x in s), symmetric_values(ata)):
                    self.assertAlmostEqual(got, right, delta=1e-11 * (1 + right))

    def test_conjugate_gradients(self):
        """-1 2 -1 on a line, as heat along a rod: what fractions say"""
        for n in (5, 50, 400):
            b = [math.sin(i) for i in range(n)]
            self.table([[0]], b)
            self.f("conjugate", (I32,), None)(n)
            exact = [float(x) for x in exact_solve([[2 if i == j else -1 if abs(i - j) == 1 else 0 for j in range(n)] for i in range(n)], [Fraction(x) for x in b])] if n <= 50 else None
            found = self.read("found", n)
            if exact:
                for x, y in zip(found, exact):
                    self.assertAlmostEqual(x, y, delta=1e-9 * max(map(abs, exact)))
            for i in range(n):
                said = 2 * found[i] - (found[i - 1] if i else 0) - (found[i + 1] if i < n - 1 else 0)
                self.assertAlmostEqual(said, b[i], delta=1e-9)
            self.assertLessEqual(self.f("rounds", (), I32)(), n + 2)

    def test_steps(self):
        """A spring: cos t exactly. rk4 is right to dt^4, rk45 to what it was asked, and both agree with each other on Van der Pol"""
        begin = self.f("begin", (D, D), None)
        begin(1, 0)
        self.f("rk4_spring", (D, I32), None)(0.01, 1000)
        self.assertAlmostEqual(self.f("t")(), 10, delta=1e-12)
        self.assertAlmostEqual(self.f("y", (I32,))(0), math.cos(10), delta=1e-8)
        self.assertAlmostEqual(self.f("y", (I32,))(1), -math.sin(10), delta=1e-8)
        begin(2, 0)
        self.f("rk4_vdp", (D, D, I32), None)(1, 0.0005, 40000)
        fine = [self.f("y", (I32,))(i) for i in range(2)]
        for sure in (1e-6, 1e-9):
            begin(2, 0)
            self.f("rk45_vdp", (D, D, D), None)(1, 20, sure)
            self.assertTrue(self.f("is_done", (), B)())
            self.assertEqual(self.f("t")(), 20)
            for i in range(2):
                self.assertAlmostEqual(self.f("y", (I32,))(i), fine[i], delta=sure * 200)
        self.assertLess(self.f("steps", (), I32)(), 2000)

    def period(self):
        times, seen = self.f("time_at", (I32,)), self.f("seen_at", (I32,))
        downs = []
        for k in range(1, self.f("times", (), I32)()):
            a, b = seen(2 * k - 2), seen(2 * k)
            if a > 0 >= b:
                downs.append(times(k - 1) + (times(k) - times(k - 1)) * a / (a - b))
        return [b - a for a, b in zip(downs, downs[1:])]

    def test_stiff(self):
        """Van der Pol: with 1 a swing takes 6.6632868593 (once it is on its way), with 1000 it is (3 - 2 log 2) 1000 + 3 * 2.338 / 10 - ... = 1614.4 (Grasman). rk45 would need millions of steps for that"""
        begin = self.f("begin", (D, D), None)
        begin(2, 0)
        self.f("stiff_vdp", (D, D, D), None)(1, 30, 1e-9)
        self.assertTrue(self.f("is_done", (), B)())
        for one in self.period()[1:]:                       # the first is not quite on the way that it keeps
            self.assertAlmostEqual(one, 6.6632868593, delta=1e-5)
        begin(2, 0)
        self.f("stiff_vdp", (D, D, D), None)(1000, 3000, 1e-8)
        self.assertTrue(self.f("is_done", (), B)())
        self.assertAlmostEqual(self.period()[0], 1614.4, delta=0.05)
        self.assertLess(self.f("steps", (), I32)(), 30000)
        begin(2, 0)
        self.f("rk45_vdp", (D, D, D), None)(1000, 30, 1e-6)
        self.assertGreater(self.f("steps", (), I32)(), 20000)          # for only 30 seconds

    def test_lowest(self):
        """Rosenbrock is lowest at (1, 1), and a bowl where Fractions know the lowest place: there all slopes are 0, which is equations"""
        here = self.f("from_here", (I32, D, D), None)
        here(2, -1.2, 1)
        self.f("lbfgs", (B,), None)(False)
        self.assertTrue(self.f("low_done", (), B)())
        self.assertLess(self.f("low_rounds", (), I32)(), 60)
        for i in range(2):
            self.assertAlmostEqual(self.f("low_x", (I32,))(i), 1, delta=1e-8)
        here(2, -1.2, 1)
        self.f("simplex", (B,), None)(False)
        for i in range(2):
            self.assertAlmostEqual(self.f("low_x", (I32,))(i), 1, delta=1e-5)
        here(2, -1.2, 1)
        self.f("descent", (), None)()
        self.assertTrue(self.f("low_done", (), B)())
        for i in range(2):
            self.assertAlmostEqual(self.f("low_x", (I32,))(i), 1, delta=1e-3)
        n = 10                                  # sum (i + 1) (x_i - i)^2 + x_i x_(i-1): its slope is 0 where A x = c
        a = [[2 * (i + 1) if i == j else 1 if abs(i - j) == 1 else 0 for j in range(n)] for i in range(n)]
        right = [float(x) for x in exact_solve(a, [2 * (i + 1) * i for i in range(n)])]
        for is_simplex in (False, True):
            here(n, 0, 0)
            self.f("simplex" if is_simplex else "lbfgs", (B,), None)(True)
            for x, y in zip(self.read("low_x", n), right):
                self.assertAlmostEqual(x, y, delta=1e-4 if is_simplex else 1e-9)

    def test_heat(self):
        """examples/workshop: a plate that begins as sin(pi x) sin(pi y) keeps that shape on its grid too, and each step makes it 1 + dt times
        -8 sin(pi h / 2)^2 / h^2 as warm, or 1 / (1 - that) for the step that solves. So the middle is known to the last digits"""
        with tempfile.TemporaryDirectory() as folder:
            path = HERE / "examples/workshop"
            program = play.build_plain(read_files(path), "workshop", Path(folder), path)
            said = subprocess.run([program], cwd=folder, capture_output=True, text=True, check=True).stdout
            self.assertTrue((Path(folder) / "heat.svg").exists())
        lines = {line.strip().split("  ")[0]: line.split()[-1] for line in said.splitlines() if line.strip()}
        h = 1 / 32
        rate = -8 * math.sin(math.pi * h / 2) ** 2 / h ** 2
        self.assertAlmostEqual(float(lines["explicit, 1000 steps"]), (1 + 0.0001 * rate) ** 1000, delta=1e-6)
        self.assertAlmostEqual(float(lines["implicit, 100 steps"]), (1 / (1 - 0.001 * rate)) ** 100, delta=1e-6)
        self.assertAlmostEqual(float(lines["the book, e^(-2 pi^2 t)"]), math.exp(-2 * math.pi ** 2 * 0.1), delta=1e-6)
        self.assertAlmostEqual(float(lines["one swing, s"]), 1614.4, delta=0.05)


SLOPES = """use maths
def slope_of(int which, float a, float b) -> float {
    out = d maths.sin(a) / d x
    when which == 1 { out = d maths.cos(a) / d x }
    when which == 2 { out = d maths.tan(a) / d x }
    when which == 3 { out = d maths.erf(a) / d x }
    when which == 4 { out = d maths.pow(a, b) / d x }
    when which == 5 { out = d maths.pow(a, b) / d y }
    when which == 6 { out = d maths.atan2(a, b) / d y }
    when which == 7 { out = d maths.atan2(a, b) / d x }
    when which == 8 { out = d maths.asin(a) / d x }
    return out
}
def value_of(int which, float a, float b) -> float {
    out = maths.sin(a)
    when which == 1 { out = maths.cos(a) }
    when which == 2 { out = maths.tan(a) }
    when which == 3 { out = maths.erf(a) }
    when which == 4 or which == 5 { out = maths.pow(a, b) }
    when which == 6 or which == 7 { out = maths.atan2(a, b) }
    when which == 8 { out = maths.asin(a) }
    return out
}
def slope_of_double(int which, double a, double b) -> double {
    out = d maths.sin(a) / d x
    when which == 1 { out = d maths.cos(a) / d x }
    when which == 2 { out = d maths.tan(a) / d x }
    when which == 4 { out = d maths.pow(a, b) / d x }
    when which == 5 { out = d maths.pow(a, b) / d y }
    when which == 6 { out = d maths.atan2(a, b) / d y }
    when which == 7 { out = d maths.atan2(a, b) / d x }
    when which == 8 { out = d maths.asin(a) / d x }
    return out
}
def value_of_double(int which, double a, double b) -> double {
    out = maths.sin(a)
    when which == 1 { out = maths.cos(a) }
    when which == 2 { out = maths.tan(a) }
    when which == 4 or which == 5 { out = maths.pow(a, b) }
    when which == 6 or which == 7 { out = maths.atan2(a, b) }
    when which == 8 { out = maths.asin(a) }
    return out
}
"""


class SlopesOfMaths(unittest.TestCase):
    """d maths.sin(x) / d x and the others where they used to be wrong: far away (worked out with ints), and where the answer is known (erf at 0, pow at x = 1 or y = 0,
    atan2 on the lines). Against a finite difference of Python's own, for floats and doubles, and the numbers themselves stay the same bits"""
    POINTS = [(0, 10000.5, 0), (1, 10000.5, 0), (2, 10000.5, 0), (0, -20000.25, 0), (0, 3000000.5, 0), (1, -3000000.25, 0), (2, 3000000.5, 0),
              (3, 0, 0), (4, 1, 2.5), (5, 3, 0), (4, 0, 1), (4, -0.0, 1), (6, 0, 2), (6, 0, -1), (7, 2, 0), (7, -2, 0)]
    RIGHT = [math.sin, math.cos, math.tan, math.erf, lambda a, b: a ** b if a or b != 1 else a, lambda a, b: a ** b, math.atan2, math.atan2, math.asin]

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        home = Path(cls.folder.name)
        header, code = compile_text({"main": SLOPES, "maths": (HERE / "packages/maths/maths.plexi").read_text()}, "d")
        (home / "d.c").write_text(code)
        (home / "d.h").write_text(header)
        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", "-pthread", str(home / "d.c"), "-o", str(home / "d.so")], check=True)
        cls.made = ctypes.CDLL(str(home / "d.so"))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def f(self, name, kind):
        one = getattr(self.made, "d_" + name)
        one.argtypes, one.restype = [ctypes.c_int32, kind, kind], kind
        return one

    def finite(self, which, a, b, h=1e-6):
        f, by_b = self.RIGHT[which], which in (5, 7)
        one = (lambda t: f(t)) if which < 4 or which == 8 else (lambda t: f(a, t)) if by_b else (lambda t: f(t, b))
        at = b if by_b else a
        if which == 4 and a == 0:
            return 1.0                                  # 0 to the power 1 from the right and the left: 1
        if which == 6 and b < 0:
            return (one(h) - one(0)) / h                # atan2 jumps from pi to -pi there: from above
        if which < 3:                                   # far away a difference is lost in the digits: the rule from school
            return [math.cos(a), -math.sin(a), 1 / math.cos(a) ** 2][which]
        return (one(at + h) - one(at - h)) / (2 * h)

    def test_slopes(self):
        for kind, tail, far, rel in ((ctypes.c_float, "", 1e5, 2e-4), (ctypes.c_double, "_double", 1e9, 1e-6)):
            slope, value = self.f("slope_of" + tail, kind), self.f("value_of" + tail, kind)
            for which, a, b in self.POINTS:
                if abs(a) > 1e6 and kind is ctypes.c_float or which == 3 and tail:
                    continue
                with self.subTest(kind=kind, which=which, a=a, b=b):
                    right = self.finite(which, a, b)
                    self.assertAlmostEqual(slope(which, a, b), right, delta=rel * max(1, abs(right)))
                    self.assertEqual(math.copysign(1, value(which, a, b)), math.copysign(1, self.RIGHT[which](a, b) if which >= 4 and which != 8 else self.RIGHT[which](a)))
            self.assertEqual(slope(8, 1, 0), math.inf)              # asin at 1: no slope, it is infinite
            self.assertEqual(value(8, 1, 0), kind(math.pi / 2).value)


if __name__ == "__main__":
    unittest.main()
