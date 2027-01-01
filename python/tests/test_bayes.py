"""./plexi test bayes     packages/bayes: curves of chance as values, what you saw in one call, naive Bayes, a grid, a walk and a roll.
Against Python with math alone: the formulas, sums over many draws, and naive Bayes written again by hand"""
import ctypes
import math
import random
import statistics
import subprocess
import tempfile
import unittest
from pathlib import Path

from compiler import compile_text

HERE = Path(__file__).resolve().parent.parent.parent

MAIN = """use bayes
use stats
memory {
    xs     = room for 200000 float
    ints   = room for 200000 int
    truth  = room for 20000 int
    counts = room for 64 float
    first  = room for 8 float
    letters = room for 4000 byte
    found  = 8 float
}
def clear_all() {
    clear xs
    clear ints
    clear truth
    clear counts
    clear first
    clear letters
}
def put(float x) { add x to xs }
def put_int(int k) { add k to ints }
def put_truth(int k) { add k to truth }
def put_count(float c) { add c to counts }
def put_first(float x) { add x to first }
def put_letter(int b) { add as_byte(b) to letters }
def xs_mean() -> float { return stats.mean(xs) }
def xs_variance() -> float { return stats.variance(xs) }
def found_at(int k) -> float { return found.k }

// kind 0 normal, 1 beta, 2 gamma
def log_of(int kind, float a, float b, float x) -> float {
    out = 0.0
    choose {
        when kind == 0 { out = normal(a, b).log_height(x) }
        when kind == 1 { out = beta(a, b).log_height(x) }
        otherwise { out = gamma(a, b).log_height(x) }
    }
    return out
}
def height_of(int kind, float a, float b, float x) -> float {
    out = 0.0
    choose {
        when kind == 0 { out = normal(a, b).height(x) }
        when kind == 1 { out = beta(a, b).height(x) }
        otherwise { out = gamma(a, b).height(x) }
    }
    return out
}
def below_of(int kind, float a, float b, float x) -> float {
    out = 0.0
    choose {
        when kind == 0 { out = normal(a, b).below(x) }
        when kind == 1 { out = beta(a, b).below(x) }
        otherwise { out = gamma(a, b).below(x) }
    }
    return out
}
def at_of(int kind, float a, float b, float p) -> float {
    out = 0.0
    choose {
        when kind == 0 { out = normal(a, b).at(p) }
        when kind == 1 { out = beta(a, b).at(p) }
        otherwise { out = gamma(a, b).at(p) }
    }
    return out
}
// kind 3 bernoulli, 4 binomial (a throws), 5 poisson
def mean_of(int kind, float a, float b) -> float {
    out = 0.0
    choose {
        when kind == 0 { out = normal(a, b).mean() }
        when kind == 1 { out = beta(a, b).mean() }
        when kind == 2 { out = gamma(a, b).mean() }
        when kind == 3 { out = bernoulli(a).mean() }
        when kind == 4 { out = binomial(as_int(a), b).mean() }
        otherwise { out = poisson(a).mean() }
    }
    return out
}
def variance_of(int kind, float a, float b) -> float {
    out = 0.0
    choose {
        when kind == 0 { out = normal(a, b).variance() }
        when kind == 1 { out = beta(a, b).variance() }
        when kind == 2 { out = gamma(a, b).variance() }
        when kind == 3 { out = bernoulli(a).variance() }
        when kind == 4 { out = binomial(as_int(a), b).variance() }
        otherwise { out = poisson(a).variance() }
    }
    return out
}
def one_sample(int kind, float a, float b, int i) -> float {
    out = 0.0
    choose {
        when kind == 0 { out = normal(a, b).sample(77, i) }
        when kind == 1 { out = beta(a, b).sample(77, i) }
        when kind == 2 { out = gamma(a, b).sample(77, i) }
        when kind == 3 { out = as_float(bernoulli(a).sample(77, i)) }
        when kind == 4 { out = as_float(binomial(as_int(a), b).sample(77, i)) }
        otherwise { out = as_float(poisson(a).sample(77, i)) }
    }
    return out
}
def samples(int kind, float a, float b, int n) {
    clear xs
    count i below n { add 0 to xs }
    each xs as x at i { x = one_sample(kind, a, b, i) }
}
def count_height(int kind, float a, float b, int k) -> float {
    out = 0.0
    choose {
        when kind == 3 { out = bernoulli(a).height(k) }
        when kind == 4 { out = binomial(as_int(a), b).height(k) }
        otherwise { out = poisson(a).height(k) }
    }
    return out
}
def count_log(int kind, float a, float b, int k) -> float {
    out = 0.0
    choose {
        when kind == 3 { out = bernoulli(a).log_height(k) }
        when kind == 4 { out = binomial(as_int(a), b).log_height(k) }
        otherwise { out = poisson(a).log_height(k) }
    }
    return out
}
def count_below(int kind, float a, float b, int k) -> float {
    out = 0.0
    choose {
        when kind == 3 { out = bernoulli(a).below(k) }
        when kind == 4 { out = binomial(as_int(a), b).below(k) }
        otherwise { out = poisson(a).below(k) }
    }
    return out
}

def beta_after(float a, float b) {
    one = beta(a, b).after_throws(ints)
    found.0 = one.yes
    found.1 = one.no
    two = beta(a, b).after(3, 4)
    found.2 = two.yes
    found.3 = two.no
}
def normal_after(float m, float s, float noise) {
    all = normal(m, s).after_measures(xs, noise)
    found.0 = all.mean
    found.1 = all.spread
    one = normal(m, s)
    in order xs as x { one = one.after(x, noise) }
    found.2 = one.mean
    found.3 = one.spread
}
def gamma_after(float shape, float rate) {
    g = gamma(shape, rate).after_counts(ints)
    found.0 = g.shape
    found.1 = g.rate
}
def dirichlet() { bayes.dirichlet_after(into counts, ints) }
def count_at(int k) -> float { return counts.k }
def dirichlet_mean(int k) -> float { return bayes.dirichlet_mean(counts, k) }
def dirichlet_variance(int k) -> float { return bayes.dirichlet_variance(counts, k) }
def dirichlet_samples(int k, int n) {
    clear xs
    count i below n { add 0 to xs }
    each xs as x at i { x = bayes.dirichlet_sample(counts, 5, i, k) }
}
def dirichlet_sum(int i) -> float {
    out = 0.0
    count k below count(counts) { out = out + bayes.dirichlet_sample(counts, 5, i, k) }
    return out
}
def dirichlet_log(float a, float b, float c) {
    clear first
    add a to first
    add b to first
    add c to first
}
def dirichlet_log_of() -> float { return bayes.dirichlet_log_height(counts, first) }
def categorical(int n) {
    clear ints
    count i below n { add 0 to ints }
    each ints as k at i { k = bayes.categorical_sample(counts, 9, i) }
}
def categorical_height(int k) -> float { return bayes.categorical_height(counts, k) }
def given(float a, float b, float c) -> float { return bayes.given(a, b, c) }

def log_coin(float p) -> float { return beta(15, 27).log_height(p) }
def grid(int n) {
    bayes.grid(log_coin, 0, 1, n)
    found.0 = bayes.grid_mean()
    found.1 = bayes.grid_spread()
    found.2 = bayes.grid_most()
    sure = bayes.grid_between(0.95)
    found.3 = sure.low
    found.4 = sure.high
}

// Two numbers that go together: means 1 and -2, spreads 1 and 3, and 0.9 alike
def log_two(many float x) -> float {
    a = x.0 - 1
    b = (x.1 + 2) / 3
    return 0 - (a * a - 1.8 * a * b + b * b) / (2 * 0.19)
}
def walk(int keep, int warm, int seed) {
    clear first
    add 5 to first
    add 5 to first
    bayes.walk(log_two, first, 1, keep, warm, seed)
}
def roll(int keep, int warm, int seed) {
    clear first
    add 5 to first
    add 5 to first
    bayes.roll(log_two, first, 0.2, 10, keep, warm, seed)
}
def taken() -> int { return bayes.taken }
def place(int k, int j) -> float { return bayes.walked.(k * bayes.dims + j) }
def pick(int j) { bayes.pick(j) }
def column_mean() -> float { return bayes.column_mean() }
def column_spread() -> float { return bayes.column_spread() }
def column_independent() -> float { return bayes.column_independent() }
def column_low() -> float { return bayes.column_between(0.95).low }
def kind_at(int i) -> int { return ints.i }

def learn_gaussian(int across, int kinds) { bayes.learn_gaussian(xs, across, truth, kinds) }
def guess_gaussian(int across, int row) -> int { return bayes.guess_gaussian(xs, across, row) }
def gaussian_chance(int across, int row, int k) -> float { return bayes.gaussian_chance(xs, across, row, k) }
def gaussian_score(int across, int row, int k) -> float { return bayes.gaussian_score(xs, across, row, k) }
def learn_words(int slots, int kinds, float smooth) { bayes.learn_words(xs, slots, truth, kinds, smooth) }
def guess_words(int slots, int row) -> int { return bayes.guess_words(xs, slots, row) }
def words_chance(int slots, int row, int k) -> float { return bayes.words_chance(xs, slots, row, k) }
def words_in(int slots, int slot) -> float { return bayes.words_in(letters, 0, count(letters), slots, slot) }
"""


def fnv_slots(text, slots):
    """The slot of each word, as words_in finds them"""
    out, word = [], []
    for ch in text.encode() + b" ":
        is_letter = 48 <= ch <= 57 or 65 <= ch <= 90 or 97 <= ch <= 122 or ch == 39 or ch >= 128
        if is_letter:
            word.append(ch + 32 if 65 <= ch <= 90 else ch)
        elif word:
            h = 2166136261
            for b in word:
                h = ((h ^ b) * 16777619) & 0xFFFFFFFF
            out.append(h & (slots - 1))
            word = []
    return out


def simpson(f, low, high, steps=20000):
    h = (high - low) / steps
    return h / 3 * sum(f(low + i * h) * (1 if i in (0, steps) else 4 if i % 2 else 2) for i in range(steps + 1))


class Bayes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        home = Path(cls.folder.name)
        files = {"main": MAIN, **{name: (HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("bayes", "chance", "stats", "numbers", "maths")}}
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

    def fill(self, xs=(), ints=(), truth=(), counts=()):
        self.made.c_clear_all()
        for x in xs:
            self.f("put", (ctypes.c_float,), None)(x)
        for k in ints:
            self.f("put_int", (ctypes.c_int,), None)(k)
        for k in truth:
            self.f("put_truth", (ctypes.c_int,), None)(k)
        for c in counts:
            self.f("put_count", (ctypes.c_float,), None)(c)

    def test_curves(self):
        """The log of each curve as the book writes it, the area below it, and where the area is p"""
        I, F = ctypes.c_int, ctypes.c_float
        log_of, height_of, below_of, at_of = (self.f(n, (I, F, F, F)) for n in ("log_of", "height_of", "below_of", "at_of"))
        books = {
            0: lambda a, b, x: -0.5 * ((x - a) / b) ** 2 - math.log(b) - 0.5 * math.log(2 * math.pi),
            1: lambda a, b, x: math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + (a - 1) * math.log(x) + (b - 1) * math.log(1 - x),
            2: lambda a, b, x: a * math.log(b) - math.lgamma(a) + (a - 1) * math.log(x) - b * x,
        }
        cases = {0: ((0, 1), (170, 10), (-3, 0.2)), 1: ((1, 1), (2, 5), (15, 27), (0.7, 0.9)), 2: ((1, 1), (3, 2), (14, 4), (0.8, 0.5))}
        for kind, pairs in cases.items():
            for a, b in pairs:
                if kind == 0:
                    places = [a - 2 * b, a - 0.3 * b, a, a + 1.5 * b]
                elif kind == 1:
                    places = [0.05, 0.3, 0.5, 0.9]
                else:
                    places = [0.1, a / b, 2 * a / b + 1]
                for x in places:
                    right = books[kind](a, b, x)
                    self.assertAlmostEqual(log_of(kind, a, b, x), right, delta=3e-5 * (1 + abs(right)), msg=(kind, a, b, x))
                    self.assertAlmostEqual(height_of(kind, a, b, x), math.exp(right), delta=1e-4 * (1 + math.exp(right)), msg=(kind, a, b, x))
                    low = a - 12 * b if kind == 0 else 1e-9
                    area = simpson(lambda t: math.exp(books[kind](a, b, t)), low, x) if kind != 1 or a >= 1 else None
                    if area is not None and (kind != 2 or a >= 1):
                        self.assertAlmostEqual(below_of(kind, a, b, x), area, delta=2e-4, msg=(kind, a, b, x))
                for p in (0.025, 0.3, 0.5, 0.975):
                    self.assertAlmostEqual(below_of(kind, a, b, at_of(kind, a, b, p)), p, delta=2e-4, msg=(kind, a, b, p))
        self.assertLess(log_of(1, 2, 2, 1.5), -1e29)
        self.assertLess(log_of(2, 2, 2, -1), -1e29)

    def test_counted_curves(self):
        """Bernoulli, binomial and Poisson: how likely each k is, and k or fewer"""
        I, F = ctypes.c_int, ctypes.c_float
        height, log, below = (self.f(n, (I, F, F, I)) for n in ("count_height", "count_log", "count_below"))
        for p in (0.2, 0.9):
            self.assertAlmostEqual(height(3, p, 0, 1), p, places=6)
            self.assertAlmostEqual(height(3, p, 0, 0), 1 - p, places=6)
            self.assertEqual(height(3, p, 0, 2), 0)
            self.assertAlmostEqual(below(3, p, 0, 0), 1 - p, places=6)
        for n, p in ((10, 0.3), (40, 0.75), (1, 0.5)):
            total = 0.0
            for k in range(n + 1):
                right = math.comb(n, k) * p ** k * (1 - p) ** (n - k)
                total += right
                self.assertAlmostEqual(height(4, n, p, k), right, delta=1e-5 * (1 + right))
                self.assertAlmostEqual(log(4, n, p, k), math.log(right), delta=1e-4 * (1 + abs(math.log(right))))
                self.assertAlmostEqual(below(4, n, p, k), total, delta=1e-4)
        for m in (0.5, 4.5, 30):
            total = 0.0
            for k in range(60):
                right = math.exp(k * math.log(m) - m - math.lgamma(k + 1))
                total += right
                self.assertAlmostEqual(height(5, m, 0, k), right, delta=1e-5 * (1 + right))
                self.assertAlmostEqual(log(5, m, 0, k), math.log(right), delta=2e-4 * (1 + abs(math.log(right))))
                self.assertAlmostEqual(below(5, m, 0, k), total, delta=1e-4)

    def test_samples(self):
        """100,000 samples of each lie where the mean and the variance say. The same who and time give the same"""
        I, F = ctypes.c_int, ctypes.c_float
        samples, mean_of, variance_of = self.f("samples", (I, F, F, I), None), self.f("mean_of", (I, F, F)), self.f("variance_of", (I, F, F))
        books = {(0, 2, 3): (2, 9), (1, 2, 5): (2 / 7, 10 / (49 * 8)), (1, 0.5, 0.5): (0.5, 0.125), (2, 3, 2): (1.5, 0.75), (2, 0.4, 1): (0.4, 0.4),
                 (3, 0.3, 0): (0.3, 0.21), (4, 20, 0.35): (7, 4.55), (5, 4.5, 0): (4.5, 4.5), (5, 180, 0): (180, 180)}
        n = 100000
        for (kind, a, b), (mean, variance) in books.items():
            self.assertAlmostEqual(mean_of(kind, a, b), mean, delta=1e-5 * (1 + mean))
            self.assertAlmostEqual(variance_of(kind, a, b), variance, delta=1e-5 * (1 + variance))
            samples(kind, a, b, n)
            got_mean, got_variance = self.f("xs_mean")(), self.f("xs_variance")()
            self.assertLess(abs(got_mean - mean), 5 * math.sqrt(variance / n), (kind, a, b, got_mean))
            self.assertLess(abs(got_variance - variance), 0.03 * variance, (kind, a, b, got_variance))
        one = self.f("one_sample", (I, F, F, I))
        self.assertEqual([one(2, 0.7, 1, i) for i in range(50)], [one(2, 0.7, 1, i) for i in range(50)])

    def test_after(self):
        """A conjugate pair in one call: the curve after is the one the book says"""
        self.fill(ints=[1, 0, 1, 1, 0, 1, 1])
        self.f("beta_after", (ctypes.c_float,) * 2, None)(2, 3)
        found = self.f("found_at", (ctypes.c_int,))
        self.assertEqual([found(k) for k in range(4)], [7, 5, 5, 7])
        xs = [3.1, 2.7, 3.6, 2.9, 3.3]
        self.fill(xs=xs)
        self.f("normal_after", (ctypes.c_float,) * 3, None)(0, 10, 0.5)
        a, b = 1 / 10 ** 2, len(xs) / 0.5 ** 2
        mean, spread = sum(xs) / len(xs) * b / (a + b), 1 / math.sqrt(a + b)
        for k, right in enumerate((mean, spread, mean, spread)):
            self.assertAlmostEqual(found(k), right, delta=1e-5 * (1 + right))
        self.fill(ints=[3, 0, 5, 2])
        self.f("gamma_after", (ctypes.c_float,) * 2, None)(1, 0.5)
        self.assertEqual((found(0), found(1)), (11, 4.5))
        self.assertAlmostEqual(self.f("given", (ctypes.c_float,) * 3)(0.01, 0.95, 0.05), 0.0095 / (0.0095 + 0.0495), places=6)

    def test_dirichlet_and_categorical(self):
        """Counts go up by what was seen. Samples add up to 1 and lie around the mean. Kinds come as often as their weights"""
        self.fill(ints=[0, 2, 2, 1, 2], counts=[1, 1, 1])
        self.made.c_dirichlet()
        count_at = self.f("count_at", (ctypes.c_int,))
        self.assertEqual([count_at(k) for k in range(3)], [2, 2, 4])
        mean, variance = self.f("dirichlet_mean", (ctypes.c_int,)), self.f("dirichlet_variance", (ctypes.c_int,))
        self.assertAlmostEqual(mean(2), 0.5, places=6)
        self.assertAlmostEqual(variance(2), 4 * 4 / (64 * 9), places=6)
        self.f("dirichlet_samples", (ctypes.c_int, ctypes.c_int), None)(2, 50000)
        self.assertAlmostEqual(self.f("xs_mean")(), 0.5, delta=0.005)
        self.assertAlmostEqual(self.f("xs_variance")(), 4 * 4 / (64 * 9), delta=0.002)
        for i in range(20):
            self.assertAlmostEqual(self.f("dirichlet_sum", (ctypes.c_int,))(i), 1, places=5)
        self.f("dirichlet_log", (ctypes.c_float,) * 3, None)(0.2, 0.3, 0.5)
        right = math.lgamma(8) - 2 * math.lgamma(2) - math.lgamma(4) + math.log(0.2) + math.log(0.3) + 3 * math.log(0.5)
        self.assertAlmostEqual(self.f("dirichlet_log_of")(), right, delta=1e-4)
        self.fill(counts=[1, 3, 6])
        self.assertAlmostEqual(self.f("categorical_height", (ctypes.c_int,))(1), 0.3, places=6)
        self.f("categorical", (ctypes.c_int,), None)(30000)
        kinds = [self.f("kind_at", (ctypes.c_int,), ctypes.c_int)(i) for i in range(30000)]
        for k, share in enumerate((0.1, 0.3, 0.6)):
            self.assertLess(abs(kinds.count(k) / 30000 - share), 4 * math.sqrt(share * (1 - share) / 30000), k)

    def test_grid(self):
        """A grid of the log of beta(15, 27) finds what the beta says"""
        self.f("grid", (ctypes.c_int,), None)(4001)
        found = self.f("found_at", (ctypes.c_int,))
        a, b = 15, 27
        self.assertAlmostEqual(found(0), a / (a + b), delta=2e-5)
        self.assertAlmostEqual(found(1), math.sqrt(a * b / ((a + b) ** 2 * (a + b + 1))), delta=2e-5)
        self.assertAlmostEqual(found(2), (a - 1) / (a + b - 2), delta=3e-4)
        I, F = ctypes.c_int, ctypes.c_float
        below = self.f("below_of", (I, F, F, F))
        self.assertAlmostEqual(below(1, a, b, found(3)), 0.025, delta=0.002)
        self.assertAlmostEqual(below(1, a, b, found(4)), 0.975, delta=0.002)

    def check_two(self, name, keep, warm, taken_between):
        """Means 1 and -2, spreads 1 and 3, as many taken as the warm up aimed for, and the same seed the same places"""
        go = self.f(name, (ctypes.c_int,) * 3, None)
        go(keep, warm, 11)
        taken = self.f("taken", (), ctypes.c_int)() / keep
        self.assertTrue(taken_between[0] < taken < taken_between[1], (name, taken))
        pick, mean, spread, alone = self.f("pick", (ctypes.c_int,), None), self.f("column_mean"), self.f("column_spread"), self.f("column_independent")
        place = self.f("place", (ctypes.c_int, ctypes.c_int))
        xs = [place(k, 0) for k in range(keep)]
        ys = [place(k, 1) for k in range(keep)]
        pick(0)
        self.assertAlmostEqual(mean(), statistics.mean(xs), delta=1e-4)
        independent = alone()
        self.assertTrue(20 < independent < 3 * keep, (name, independent))
        sure = 4 * 1 / math.sqrt(independent)
        self.assertLess(abs(mean() - 1), sure, name)
        self.assertLess(abs(spread() - 1), 0.1, name)
        pick(1)
        self.assertLess(abs(mean() + 2), 3 * sure, name)
        self.assertLess(abs(spread() - 3), 0.3, name)
        mx, my = statistics.mean(xs), statistics.mean(ys)
        alike = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
        self.assertLess(abs(alike - 0.9), 0.03, name)
        go(keep, warm, 11)
        self.assertEqual(xs[:100], [place(k, 0) for k in range(100)])
        return independent

    def test_walk_and_roll(self):
        """A walk and a roll over two numbers that go together, from far away"""
        walked = self.check_two("walk", 60000, 4000, (0.12, 0.4))
        rolled = self.check_two("roll", 6000, 1000, (0.6, 0.98))
        self.assertGreater(rolled / 6000, walked / 60000)           # each roll is worth more than each step of a walk

    def test_gaussian(self):
        """Naive Bayes with bells: the same scores as GaussianNB, written again here"""
        luck = random.Random(8)
        centres = [(0, 5, 1), (2, 4, 0), (1, 7, 3)]
        rows, truth = [], []
        for i in range(600):
            k = luck.randrange(3)
            truth.append(k)
            rows.append([luck.gauss(centres[k][j], 0.5 + j * 0.4) for j in range(3)])
        self.fill(xs=[x for row in rows for x in row], truth=truth)
        self.f("learn_gaussian", (ctypes.c_int,) * 2, None)(3, 3)
        stored = [[ctypes.c_float(x).value for x in row] for row in rows]
        smallest = 1e-9 * max(statistics.pvariance([row[j] for row in stored]) for j in range(3))
        means = [[statistics.mean([stored[r][j] for r in range(600) if truth[r] == k]) for j in range(3)] for k in range(3)]
        variances = [[statistics.pvariance([stored[r][j] for r in range(600) if truth[r] == k]) + smallest for j in range(3)] for k in range(3)]
        firsts = [math.log(truth.count(k) / 600) for k in range(3)]
        score = self.f("gaussian_score", (ctypes.c_int,) * 3)
        guess = self.f("guess_gaussian", (ctypes.c_int,) * 2, ctypes.c_int)
        chance = self.f("gaussian_chance", (ctypes.c_int,) * 3)
        right = 0
        for r in range(0, 600, 7):
            scores = [firsts[k] + sum(-0.5 * math.log(2 * math.pi * variances[k][j]) - (stored[r][j] - means[k][j]) ** 2 / (2 * variances[k][j]) for j in range(3)) for k in range(3)]
            for k in range(3):
                self.assertAlmostEqual(score(3, r, k), scores[k], delta=2e-4 * (1 + abs(scores[k])))
            best = max(range(3), key=lambda k: scores[k])
            self.assertEqual(guess(3, r), best)
            top = max(scores)
            total = sum(math.exp(s - top) for s in scores)
            for k in range(3):
                self.assertAlmostEqual(chance(3, r, k), math.exp(scores[k] - top) / total, delta=1e-4)
            right += best == truth[r]
        self.assertGreater(right / len(range(0, 600, 7)), 0.8)

    def test_words(self):
        """Naive Bayes with words: the slots are FNV-1a, and the scores are those of MultinomialNB with alpha 1"""
        texts = ["The cat sat on the mat", "Rain, RAIN and more rain!", "don't stop ... 42 times", "éclair au café"]
        slots = 64
        for text in texts:
            self.fill()
            for b in text.encode():
                self.f("put_letter", (ctypes.c_int,), None)(b)
            wanted = fnv_slots(text, slots)
            got = [self.f("words_in", (ctypes.c_int,) * 2)(slots, v) for v in range(slots)]
            self.assertEqual(got, [float(wanted.count(v)) for v in range(slots)], text)
        luck = random.Random(9)
        likes = [[luck.random() ** 3 for _ in range(slots)] for _ in range(3)]
        counted, truth = [], []
        for i in range(300):
            k = luck.randrange(3)
            truth.append(k)
            row = [0] * slots
            for _ in range(12):
                row[luck.choices(range(slots), likes[k])[0]] += 1
            counted.append(row)
        self.fill(xs=[c for row in counted for c in row], truth=truth)
        self.f("learn_words", (ctypes.c_int, ctypes.c_int, ctypes.c_float), None)(slots, 3, 1)
        sums = [[sum(counted[r][v] for r in range(300) if truth[r] == k) + 1 for v in range(slots)] for k in range(3)]
        logs = [[math.log(s / sum(row)) for s in row] for row in sums]
        firsts = [math.log(truth.count(k) / 300) for k in range(3)]
        guess, chance = self.f("guess_words", (ctypes.c_int,) * 2, ctypes.c_int), self.f("words_chance", (ctypes.c_int,) * 3)
        right = 0
        for r in range(300):
            scores = [firsts[k] + sum(counted[r][v] * logs[k][v] for v in range(slots)) for k in range(3)]
            best = max(range(3), key=lambda k: scores[k])
            ordered = sorted(scores)
            if ordered[-1] - ordered[-2] > 1e-3:
                self.assertEqual(guess(slots, r), best)
            top = max(scores)
            total = sum(math.exp(s - top) for s in scores)
            self.assertAlmostEqual(chance(slots, r, best), math.exp(scores[best] - top) / total, delta=1e-4)
            right += best == truth[r]
        self.assertGreater(right / 300, 0.8)


class Example(unittest.TestCase):
    def test_example(self):
        """examples/bayes: the coin and the test as the book says, the guessers better than throwing dice, and the walk and the roll where the exact line is"""
        import play
        from compiler import read_files
        home = HERE / "examples/bayes"
        with tempfile.TemporaryDirectory() as folder:
            program = play.build_plain(read_files(home), "bayes_example", Path(folder), home, [])
            for name in ("messages.csv", "new.csv"):
                (Path(folder) / name).write_bytes((home / name).read_bytes())
            said = subprocess.run([program], cwd=folder, capture_output=True, text=True)
            self.assertEqual(said.returncode, 0, said.stdout + said.stderr)
            lines = said.stdout.splitlines()
            for name in ("belief.svg", "words.svg", "fruit.svg", "line.svg"):
                self.assertTrue((Path(folder) / name).exists(), name)
        numbers = lambda start: [float(w) for w in next(l for l in lines if l.strip().startswith(start)).split() if w.replace(".", "").replace("-", "").isdigit()]
        heads = numbers("200")
        self.assertEqual(heads[:2], [200, 137])
        self.assertAlmostEqual(heads[2], 138 / 202, delta=6e-4)
        self.assertAlmostEqual(numbers("after a yes")[-1], 0.0095 / (0.0095 + 0.0495), delta=1e-4)
        self.assertAlmostEqual(numbers("counted in")[-1], 0.161, delta=0.01)
        rights = [float(l.split()[1]) for l in lines if l.strip().startswith("right")]
        self.assertEqual(len(rights), 2)
        self.assertGreater(min(rights), 0.6)
        for start in ("start", "slope", "how far off"):
            exact, walk, roll = numbers(start)[-3:]
            self.assertLess(abs(walk - exact), 0.05 * abs(exact) + 0.01, start)
            self.assertLess(abs(roll - exact), 0.05 * abs(exact) + 0.01, start)
        taken = numbers("taken")[-2:]
        self.assertTrue(0.1 < taken[0] < 0.4 and 0.6 < taken[1] < 0.98, taken)


if __name__ == "__main__":
    unittest.main()
