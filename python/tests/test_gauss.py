"""./plexi test gauss      what Gauss left us: least squares with weights and beliefs (packages/fit), curves by Gauss-Newton with the compiler's slopes,
slopes through maths for doubles, Gauss's points (packages/calculus), and examples/brake the same on one core, all cores and our own compiler"""
import ctypes
import math
import os
import random
import re
import shutil
import struct
import subprocess
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import play
from compiler import compile_text, read_files

HERE = Path(__file__).resolve().parent.parent.parent
D, F, I32, B = ctypes.c_double, ctypes.c_float, ctypes.c_int32, ctypes.c_bool

LINES = """use fit
memory { out = 45 float }
def begin(int n) { fit.begin(n) }
def put(int c, float x) { fit.put(c, x) }
def row(float y, float w) { fit.weighted(y, w) }
def believe(int c, float guess, float spread) { fit.believe(c, guess, spread) }
def ridge(float strength) { fit.ridge(strength) }
def ask(int n) {
    fit.solve()
    out.0 = fit.start
    out.1 = fit.explains
    out.2 = fit.off_by
    count c below n { i = 3 + c * 3
        out.i = fit.columns.c.slope
        a = i + 1
        out.a = fit.columns.c.unsure }
}
def read(int i) -> float { return out.i }"""

CURVES = """use fit
use maths
use calculus
memory {
    xs = 400 double
    ys = room for 400 double
    ws = room for 400 double
    begin_at = room for 16 double
    kind = int
    power = int
}
def clear_all(int k) {
    kind = k
    clear ys
    clear ws
    clear begin_at
}
def put(int i, double x, double y, double w) {
    xs.i = x
    add y to ys
    add w to ws
}
def from(double x) { add x to begin_at }
def model(many double x, int i) -> double {
    t = xs.i
    out = x.0 * t / (x.1 + t)                                           // Michaelis and Menten
    when kind == 1 { out = x.0 * maths.exp(0.0 - x.1 * t) + x.2 }      // a decay to a level
    when kind == 2 {                                                    // Rosenbrock's valley, as two rows
        out = 10.0 * (x.1 - x.0 * x.0)
        when i == 1 { out = 1.0 - x.0 }
    }
    when kind == 3 { out = x.0 * maths.sin(x.1 * t + x.2) + maths.log(x.3 + t) }
    return out
}
def believe(int j, double guess, double spread) { fit.believe_unknown(j, guess, spread) }
def go(bool is_weighted) {
    choose {
        when is_weighted { fit.curve_weighted(model, ys, ws, begin_at) }
        otherwise { fit.curve(model, ys, begin_at) }
    }
}
def best(int j) -> double { return fit.best.j }
def unsure(int j) -> double { return fit.unsure.j }
def off_by() -> double { return fit.curve_off_by }
def rounds() -> int { return fit.rounds }
def is_sure() -> bool { return fit.is_sure }
def unsure_at(int i) -> double { return fit.unsure_at(model, i) }

def slope_of(int which, double x) -> double {
    out = d maths.exp(x) / d x
    when which == 1 { out = d maths.log(x) / d x }
    when which == 2 { out = d maths.sin(x) / d x }
    when which == 3 { out = d maths.cos(x) / d x }
    when which == 4 { out = d maths.tan(x) / d x }
    when which == 5 { out = d maths.atan(x) / d x }
    when which == 6 { out = d maths.tanh(x) / d x }
    when which == 7 { out = d maths.asin(x) / d x }
    return out
}
def float_slope_of(float x) -> float { return d maths.exp(x) / d x }

def set_power(int k) { power = k }
def curve_of(double t) -> double {
    out = as_double(1)
    count k below power { out = out * t }
    return out
}
def bump(double t) -> double { return 1.0 / (1.0 + t * t) }
def area(int n, double a, double b, bool is_bump) -> double {
    out = calculus.area_by_gauss(curve_of, a, b, n)
    when is_bump { out = calculus.area_by_gauss(bump, a, b, n) }
    return out
}
def node(int n, int i) -> double { return calculus.gauss_node(n, i) }
def weight(int n, int i) -> double { return calculus.gauss_weight(n, i) }
"""


def library(folder, main, packages, name="g"):
    files = {"main": main} | {p: (HERE / f"packages/{p}/{p}.plexi").read_text() for p in packages}
    header, code = compile_text(files, name)
    (folder / f"{name}.c").write_text(code)
    (folder / f"{name}.h").write_text(header)
    subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", "-pthread", str(folder / f"{name}.c"), "-o", str(folder / f"{name}.so")], check=True)
    return ctypes.CDLL(str(folder / f"{name}.so"))


def call(made, name, kinds=(), back=None, prefix="g_"):
    one = getattr(made, prefix + name)
    one.argtypes, one.restype = list(kinds), back
    return one


def single(x):
    return struct.unpack("f", struct.pack("f", x))[0]


def solve(a, b):
    """a x = b, in whatever numbers a and b are (Fractions here)"""
    n = len(a)
    t = [list(row) + [b[i]] for i, row in enumerate(a)]
    for i in range(n):
        p = next(r for r in range(i, n) if t[r][i])
        t[i], t[p] = t[p], t[i]
        t[i] = [v / t[i][i] for v in t[i]]
        for r in range(n):
            if r != i:
                t[r] = [x - t[r][i] * y for x, y in zip(t[r], t[i])]
    return [t[i][n] for i in range(n)]


def inverse(a):
    n = len(a)
    columns = [solve(a, [type(a[0][0])(int(i == j)) for i in range(n)]) for j in range(n)]
    return [[columns[j][i] for j in range(n)] for i in range(n)]


def line_by_hand(rows, weights, beliefs):
    """Least squares with weights and beliefs, in fractions: the start, off_by and (slope, unsure) of each column. A belief (c, guess, spread) is a row"""
    xs = [[Fraction(1)] + [Fraction(single(v)) for v in row[:-1]] for row in rows]
    ys = [Fraction(single(row[-1])) for row in rows]
    ws = [Fraction(single(w)) for w in weights]
    n = len(xs[0])
    a = [[sum(w * x[i] * x[j] for x, w in zip(xs, ws)) for j in range(n)] for i in range(n)]
    b = [sum(w * x[i] * y for x, y, w in zip(xs, ys, ws)) for i in range(n)]
    for c, guess, spread in beliefs:
        strength = 1 / Fraction(single(spread)) ** 2
        a[c + 1][c + 1] += strength
        b[c + 1] += strength * Fraction(single(guess))
    found = solve(a, b)
    left = sum(w * (y - sum(p * q for p, q in zip(x, found))) ** 2 for x, y, w in zip(xs, ys, ws))
    left += sum((Fraction(single(g)) - found[c + 1]) ** 2 / Fraction(single(s)) ** 2 for c, g, s in beliefs)
    each = left / (len(rows) - n)
    back = inverse(a)
    return float(found[0]), float(each) ** 0.5, [(float(found[i]), float(each * back[i][i]) ** 0.5) for i in range(1, n)]


def curve_by_hand(model, slopes, xs, ys, ws, start, beliefs=()):
    """Gauss-Newton in Python floats, with slopes written by hand, until it stands still. Then (J'WJ + beliefs)^-1 times the misses squared per row left"""
    x = list(start)
    n, m = len(x), len(xs)

    def misses(x):
        out = [(y - model(x, t)) * w ** 0.5 for t, y, w in zip(xs, ys, ws)]
        return out + [(g - x[j]) / s for j, g, s in beliefs]

    def jacobian(x):
        out = [[g * w ** 0.5 for g in slopes(x, t)] for t, w in zip(xs, ws)]
        return out + [[float(k == j) / s for k in range(n)] for j, _, s in beliefs]

    damping = 1e-3
    cost = sum(r * r for r in misses(x))
    for _ in range(500):
        j, r = jacobian(x), misses(x)
        a = [[sum(row[p] * row[q] for row in j) + damping * (p == q) * sum(row[p] ** 2 for row in j) for q in range(n)] for p in range(n)]
        step = solve(a, [sum(row[p] * e for row, e in zip(j, r)) for p in range(n)])
        tried = [u + v for u, v in zip(x, step)]
        new = sum(e * e for e in misses(tried))
        if new < cost:
            x, cost, damping = tried, new, damping / 10
        else:
            damping *= 10
        if max(abs(s) for s in step) < 1e-15 * (1 + max(map(abs, x))) or damping > 1e20:
            break
    j = jacobian(x)
    a = [[sum(row[p] * row[q] for row in j) for q in range(n)] for p in range(n)]
    each = cost / (m - n) if m > n else 0
    back = inverse(a)
    return x, [(each * back[i][i]) ** 0.5 for i in range(n)], each ** 0.5, [[each * v for v in row] for row in back]


class Gauss(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        home = Path(cls.folder.name)
        cls.lines = library(home, LINES, ("fit", "stats", "numbers", "linear", "maths"), "l")
        cls.curves = library(home, CURVES, ("fit", "stats", "numbers", "linear", "maths", "calculus"), "g")

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def line(self, rows, weights, beliefs=(), ridge=None):
        f = lambda name, kinds=(), back=None: call(self.lines, name, kinds, back, "l_")
        n = len(rows[0]) - 1
        f("begin", (I32,))(n)
        for c, guess, spread in beliefs:
            f("believe", (I32, F, F))(c, guess, spread)
        if ridge is not None:
            f("ridge", (F,))(ridge)
        for row, w in zip(rows, weights):
            for c in range(n):
                f("put", (I32, F))(c, row[c])
            f("row", (F, F))(row[-1], w)
        f("ask", (I32,))(n)
        return [f("read", (I32,), F)(i) for i in range(3 + 3 * n)]

    def test_weights(self):
        """A weight per row: the same as fractions that minimize the sum of weight times miss squared. A weight of 2 is the same as the row twice"""
        luck = random.Random(1809)
        for n, many in ((1, 20), (2, 60), (4, 300)):
            with self.subTest(columns=n, rows=many):
                real = [luck.uniform(-3, 3) for _ in range(n)]
                rows, weights = [], []
                for _ in range(many):
                    xs = [luck.gauss(0, 2) for _ in range(n)]
                    noise = luck.uniform(0.2, 3)
                    rows.append([*xs, 5 + sum(a * b for a, b in zip(xs, real)) + luck.gauss(0, noise)])
                    weights.append(1 / noise ** 2)
                got = self.line(rows, weights)
                start, off_by, columns = line_by_hand(rows, weights, ())
                self.assertAlmostEqual(got[2], off_by, delta=off_by * 1e-3)
                for c, (slope, unsure) in enumerate(columns):
                    self.assertAlmostEqual(got[3 + 3 * c], slope, delta=unsure * 0.01)
                    self.assertAlmostEqual(got[4 + 3 * c], unsure, delta=unsure * 2e-3)
                self.assertAlmostEqual(got[0], start, delta=0.01 * sum(u for _, u in columns))
        rows = [[x, 2 * x + (x * 7919 % 5) - 2] for x in range(1, 12)]
        twice = self.line(rows + rows[:1], [1] * 12)
        weighed = self.line(rows, [2] + [1] * 10)
        for a, b in zip(twice[:1] + twice[3:5:2], weighed[:1] + weighed[3:5:2]):
            self.assertAlmostEqual(a, b, delta=1e-5 * (1 + abs(a)))

    def test_beliefs_and_ridge(self):
        """A belief is a row: the same as fractions with guess and 1 / spread^2 on the slope. Ridge is a belief of 0 for every slope, as scikit-learn's Ridge,
        and it keeps two columns that say almost the same calm"""
        luck = random.Random(1821)
        rows = []
        for _ in range(25):
            a = luck.gauss(0, 1)
            rows.append([a, a + luck.gauss(0, 0.01), luck.gauss(0, 1), 1 + a + luck.gauss(0, 0.5)])
        weights = [1] * len(rows)
        for beliefs, ridge in (([(0, 0.5, 0.2)], None), ([(2, -1, 0.1), (1, 0.3, 1.5)], None), ([], 2.0), ([], 0.01)):
            with self.subTest(beliefs=beliefs, ridge=ridge):
                said = beliefs + ([(c, 0, 1 / math.sqrt(single(ridge))) for c in range(3)] if ridge is not None else [])
                got = self.line(rows, weights, beliefs, ridge)
                start, off_by, columns = line_by_hand(rows, weights, said)
                self.assertAlmostEqual(got[2], off_by, delta=off_by * 2e-3)
                for c, (slope, unsure) in enumerate(columns):
                    self.assertAlmostEqual(got[3 + 3 * c], slope, delta=max(unsure, 1e-3) * 0.02)
                    self.assertAlmostEqual(got[4 + 3 * c], unsure, delta=unsure * 5e-3)
        plain = line_by_hand(rows, weights, [])[2]
        calm = self.line(rows, weights, ridge=2.0)
        self.assertGreater(plain[0][1], 10 * calm[4])           # alone, the two that say the same are very unsure
        self.assertAlmostEqual(calm[3] + calm[6], 1, delta=0.2)  # with ridge they share the one, half each

    def curve(self, kind, data, start, weighted=False, beliefs=()):
        f = lambda name, kinds=(), back=None: call(self.curves, name, kinds, back)
        f("clear_all", (I32,))(kind)
        for i, (t, y, w) in enumerate(data):
            f("put", (I32, D, D, D))(i, t, y, w)
        for x in start:
            f("from", (D,))(x)
        for j, g, s in beliefs:
            f("believe", (I32, D, D))(j, g, s)
        f("go", (B,))(weighted)
        n = len(start)
        return ([f("best", (I32,), D)(j) for j in range(n)], [f("unsure", (I32,), D)(j) for j in range(n)], f("off_by", (), D)(), f("rounds", (), I32)(),
                f("is_sure", (), B)(), [f("unsure_at", (I32,), D)(i) for i in range(len(data))])

    def test_michaelis_menten(self):
        """The example of Gauss-Newton in the books (Wikipedia too): 0.362 and 0.556, with unsure from (J'J)^-1"""
        conc = [0.038, 0.194, 0.425, 0.626, 1.253, 2.5, 3.74]
        rate = [0.05, 0.127, 0.094, 0.2122, 0.2729, 0.2665, 0.3317]
        best, unsure, off_by, rounds, sure, at = self.curve(0, [(c, r, 1) for c, r in zip(conc, rate)], [0.9, 0.2])
        model = lambda x, t: x[0] * t / (x[1] + t)
        slopes = lambda x, t: [t / (x[1] + t), -x[0] * t / (x[1] + t) ** 2]
        right, right_unsure, right_off, cov = curve_by_hand(model, slopes, conc, rate, [1] * 7, [0.9, 0.2])
        self.assertTrue(sure)
        self.assertLess(rounds, 30)
        self.assertAlmostEqual(best[0], 0.362, delta=5e-4)
        self.assertAlmostEqual(best[1], 0.556, delta=5e-4)
        for a, b in zip(best + unsure + [off_by], right + right_unsure + [right_off]):
            self.assertAlmostEqual(a, b, delta=1e-9 * abs(b))
        for i, t in enumerate(conc):
            g = slopes(right, t)
            self.assertAlmostEqual(at[i], math.sqrt(sum(g[p] * cov[p][q] * g[q] for p in range(2) for q in range(2))), delta=1e-9)

    def test_rosenbrock(self):
        """Rosenbrock's valley as least squares: from (-1.2, 1) to (1, 1), where nothing is missed"""
        best, unsure, off_by, rounds, sure, _ = self.curve(2, [(0, 0, 1), (0, 0, 1)], [-1.2, 1])
        self.assertTrue(sure)
        self.assertAlmostEqual(best[0], 1, delta=1e-10)
        self.assertAlmostEqual(best[1], 1, delta=1e-10)
        self.assertEqual(off_by, 0)
        self.assertLess(rounds, 100)

    def test_decay_with_weights_and_a_belief(self):
        """a e^(-b t) + c through maths.exp of a double, whose slope the compiler now knows too. With a weight per row, and then a belief about c"""
        luck = random.Random(1795)
        ts = [i * 0.25 for i in range(60)]
        noises = [0.02 + 0.01 * (i % 7) for i in range(60)]
        ys = [2.5 * math.exp(-1.3 * t) + 0.4 + luck.gauss(0, s) for t, s in zip(ts, noises)]
        ws = [1 / s ** 2 for s in noises]
        model = lambda x, t: x[0] * math.exp(-x[1] * t) + x[2]
        slopes = lambda x, t: [math.exp(-x[1] * t), -x[0] * t * math.exp(-x[1] * t), 1]
        for weighted, beliefs in ((False, ()), (True, ()), (True, ((2, 0.5, 0.01),))):
            with self.subTest(weighted=weighted, beliefs=beliefs):
                best, unsure, off_by, _, sure, _ = self.curve(1, list(zip(ts, ys, ws)), [1, 0.5, 0], weighted, beliefs)
                right, right_unsure, right_off, _ = curve_by_hand(model, slopes, ts, ys, ws if weighted else [1] * 60, [1, 0.5, 0], beliefs)
                self.assertTrue(sure)
                for a, b in zip(best + unsure + [off_by], right + right_unsure + [right_off]):
                    self.assertAlmostEqual(a, b, delta=1e-8 * abs(b))
                self.assertAlmostEqual(best[1], 1.3, delta=4 * unsure[1])

    def test_sine_and_log(self):
        """Four unknowns in sin and log of doubles"""
        ts = [i * 0.1 for i in range(80)]
        model = lambda x, t: x[0] * math.sin(x[1] * t + x[2]) + math.log(x[3] + t)
        slopes = lambda x, t: [math.sin(x[1] * t + x[2]), x[0] * t * math.cos(x[1] * t + x[2]), x[0] * math.cos(x[1] * t + x[2]), 1 / (x[3] + t)]
        ys = [model([1.5, 2.0, 0.3, 2.0], t) + 0.05 * math.sin(37 * t) for t in ts]
        best, unsure, _, _, sure, _ = self.curve(3, [(t, y, 1) for t, y in zip(ts, ys)], [1, 1.9, 0, 1])
        right, right_unsure, _, _ = curve_by_hand(model, slopes, ts, ys, [1] * 80, [1, 1.9, 0, 1])
        self.assertTrue(sure)
        for a, b in zip(best + unsure, right + right_unsure):
            self.assertAlmostEqual(a, b, delta=1e-8 * abs(b))

    def test_slopes_of_doubles(self):
        """d maths.exp(x) / d x and the others, for a double: the rule from school, to the last digits or so"""
        f = call(self.curves, "slope_of", (I32, D), D)
        rules = [math.exp, lambda x: 1 / x, math.cos, lambda x: -math.sin(x), lambda x: 1 / math.cos(x) ** 2, lambda x: 1 / (1 + x * x),
                 lambda x: 1 - math.tanh(x) ** 2, lambda x: 1 / math.sqrt(1 - x * x)]
        for which, rule in enumerate(rules):
            for x in (0.05, 0.3, 0.7, 0.93) + ((2.5, 7.0, 30.0) if which in (0, 1, 2, 3, 5, 6) else ()):
                with self.subTest(which=which, x=x):
                    self.assertAlmostEqual(f(which, x), rule(x), delta=4e-15 * max(1, abs(rule(x))))
        self.assertAlmostEqual(call(self.curves, "float_slope_of", (F,), F)(0.5), math.exp(0.5), delta=1e-6)        # the float one is still there

    def test_gauss_points(self):
        """n points are exact for t^k up to k = 2n - 1, and not for t^(2n). The places are where P_n is 0, the weights add up to 2, and 3 points are
        -sqrt(3/5), 0, sqrt(3/5) with 5/9, 8/9, 5/9"""
        set_power = call(self.curves, "set_power", (I32,))
        area = call(self.curves, "area", (I32, D, D, B), D)
        node, weight = call(self.curves, "node", (I32, I32), D), call(self.curves, "weight", (I32, I32), D)
        for n in range(1, 21):
            with self.subTest(n=n):
                for k in range(2 * n + 1):
                    set_power(k)
                    right = (2 ** (k + 1) - (-1) ** (k + 1)) / (k + 1)             # from -1 to 2
                    missed = 0 if k < 2 * n else 3 ** (2 * n + 1) * Fraction(math.factorial(n) ** 4, (2 * n + 1) * math.factorial(2 * n) ** 2)      # the book's mistake
                    self.assertAlmostEqual(area(n, -1, 2, False), right - float(missed), delta=1e-13 * max(1, abs(right)))
                    self.assertTrue(k < 2 * n or n > 12 or missed > 1e-11 * abs(right))
                self.assertAlmostEqual(sum(weight(n, i) for i in range(n)), 2, delta=1e-14)
                places = [node(n, i) for i in range(n)]
                self.assertEqual(places, sorted(places, reverse=True))
                for i in range(n):
                    self.assertAlmostEqual(places[i], -places[n - 1 - i], delta=1e-15)
        for got, right in zip([node(3, i) for i in range(3)] + [weight(3, i) for i in range(3)], [math.sqrt(0.6), 0, -math.sqrt(0.6), 5 / 9, 8 / 9, 5 / 9]):
            self.assertAlmostEqual(got, right, delta=1e-15)
        self.assertAlmostEqual(area(20, 0, 1, True), math.pi / 4, delta=1e-15)


class Brake(unittest.TestCase):
    def run_it(self, folder, flags):
        home = folder / "brake"
        if not home.exists():
            shutil.copytree(HERE / "examples/brake", home)
        program = play.build_plain(read_files(home), "brake", folder / "built", home, flags)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout, (home / "brake.svg").read_bytes()

    def test_the_same_everywhere(self):
        """The same words and the same chart on one core, on all cores and from our own compiler. And what it says is right: the data finds the road"""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            alone = self.run_it(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            all_cores = self.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"])
            self.assertEqual(alone, all_cores)
            ours = folder / "ours"
            shutil.copytree(HERE / "examples/brake", ours)
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            said = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
            self.assertEqual((said.stdout, (ours / "brake.svg").read_bytes()), alone)
        said = alone[0]
        numbers = lambda name: [float(x) for x in re.findall(r"-?\d+\.\d+", next(line for line in said.splitlines() if line.startswith(name))[len(name):])]
        book, alone_x, alone_u, with_x, with_u, really = numbers("reaction time, s")
        self.assertLess(abs(with_x - really), 3 * with_u)
        self.assertGreater(abs(book - really), 3 * with_u)                  # the book alone is off, the data says by how much
        book, alone_x, alone_u, with_x, with_u, really = numbers("friction")
        self.assertLess(abs(with_x - really), 3 * with_u)
        self.assertGreater(abs(book - really), 3 * with_u)
        air = numbers("air, per km")
        self.assertGreater(air[2], 5 * air[4])                              # the data alone hardly sees the air, with the book's bell it is much surer
        table = [line.split() for line in said.splitlines() if re.match(r"\s+\d+\s+\d+\.\d\s+\d+\.\d ±", line)]
        self.assertEqual(len(table), 6)
        for speed, book, fitted, _, unsure, really in table:
            self.assertLess(abs(float(fitted) - float(really)), 3 * float(unsure) + 0.15)
        gauss = [line.split() for line in said.splitlines() if re.match(r"\s+\d+\s+-?\d+\.\d{12}\s+\d+\s+-?\d+\.\d{12}$", line)]
        self.assertEqual([int(row[0]) for row in gauss], [1, 2, 3, 5, 8])
        self.assertLess(abs(float(gauss[2][1])), 1e-6)                     # 3 points of Gauss are as good as 1000 numbers and a straight line between them
        self.assertLess(abs(float(gauss[4][1])), 1e-11)


if __name__ == "__main__":
    unittest.main()
