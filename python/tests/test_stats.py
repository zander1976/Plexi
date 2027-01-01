"""./plexi test stats     packages/numbers and packages/stats against Python, that counts with twice as many digits"""
import ctypes
import math
import random
import statistics
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from compiler import compile_text, read_files

HERE = Path(__file__).resolve().parent.parent.parent
MAIN = """use numbers
use stats
layout thing { int kind
    float a
    float b
    int x }
memory { things = room for 5000 thing, packed by PACKING
    others = room for 5000 float
    found = 40 float }
def put(int kind, float a, float b) { add thing(kind, a, b, 0) to things }
def other(float a) { add a to others }
def start_again() { clear things
    clear others }
def ask(int kinds) {
    found.0 = stats.mean(things.a)
    found.1 = stats.variance(things.a)
    found.2 = stats.middle(things.a)
    found.3 = stats.at_part(things.a, 0.9)
    found.4 = stats.least(things.a)
    found.5 = stats.most(things.a)
    found.6 = stats.goes_with(things.a, things.b)
    found.7 = stats.slope(things.a, things.b)
    found.8 = stats.start_of_line(things.a, things.b)
    found.9 = stats.line_by_chance(things.a, things.b)
    found.10 = stats.t_of(things.a, others)
    found.11 = stats.different_by_chance(things.a, others)
    found.12 = stats.kinds_by_chance(things.a, things.kind, kinds)
    found.13 = as_float(stats.how_many_between(things.a, 0, 1))
    found.14 = stats.spread(others)
}
"""
as_float = lambda x: struct.unpack("f", struct.pack("f", x))[0]


def area(curve, low, high, steps=4000):
    """Simpson"""
    h = (high - low) / steps
    return h / 3 * sum((1 if i in (0, steps) else 4 if i % 2 else 2) * curve(low + i * h) for i in range(steps + 1))


def chance_t(t, left):
    c = math.exp(math.lgamma((left + 1) / 2) - math.lgamma(left / 2)) / math.sqrt(left * math.pi)
    return 1 - 2 * area(lambda a: c * (1 + math.tan(a) ** 2 / left) ** (-(left + 1) / 2) / math.cos(a) ** 2, 0, math.atan(abs(t)))


def chance_f(f, top, bottom):
    """As a beta curve, with u * u instead of x, so it does not go up without an end at 0 or 1"""
    a, b, x = bottom / 2, top / 2, bottom / (bottom + top * f)
    c = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b))
    return area(lambda u: 2 * c * math.sin(u) ** (2 * a - 1) * math.cos(u) ** (2 * b - 1), 0, math.asin(math.sqrt(x)))


class Stats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.made = {}
        for packing in ("item", "field"):
            home = Path(cls.folder.name) / packing
            home.mkdir()
            (home / "main.plexi").write_text(MAIN.replace("PACKING", packing))
            header, code = compile_text(read_files(home), "s")
            (home / "s.h").write_text(header)
            (home / "s.c").write_text(code)
            subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-Wall", "-Wextra", "-Werror", "-shared", "-fPIC", str(home / "s.c"), "-o", str(home / "s.so")], check=True)
            cls.made[packing] = ctypes.CDLL(str(home / "s.so"))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def function(self, name, many=1, packing="item", kinds=None):
        one = getattr(self.made[packing], "s_" + name)
        one.restype, one.argtypes = ctypes.c_float, kinds or [ctypes.c_float] * many
        return one

    def close(self, mine, right, off=1e-5, little=1e-6):
        self.assertLessEqual(abs(mine - right), max(abs(right) * off, little), (mine, right))

    def test_numbers(self):
        luck = random.Random(4)
        for name, right, low, high in (("grown", math.exp, -80, 88), ("log", math.log, 1e-9, 50), ("down", math.floor, -9e5, 9e5), ("log_of_product", math.lgamma, 0.01, 90)):
            one = self.function("numbers_" + name)
            for _ in range(20000):
                x = as_float(luck.uniform(low, high))
                self.close(one(x), right(x), 4e-6, 4e-6 if name != "grown" else 0)
        power, turns = self.function("numbers_power", 2), self.function("numbers_turns_of", 2)
        for _ in range(20000):
            x, y = as_float(luck.uniform(0.1, 20)), as_float(luck.uniform(-8, 8))
            self.close(power(x, y), x ** y, 6e-6, 0)
            x, y = as_float(luck.uniform(-9, 9)), as_float(luck.uniform(-9, 9))
            self.close(turns(x, y), math.atan2(y, x) / 2 / math.pi % 1, 1e-6, 1e-6)
        self.assertEqual([power(-2, 3), power(-2, 63), power(0, 2), power(5, 0), power(2, -1)], [-8, -(2.0 ** 63), 0, 1, 0.5])
        self.assertEqual([turns(x, y) for x, y in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1), (1, 1))], [0, 0, 0.25, 0.5, 0.75, 0.125])

    def test_a_bell(self):
        bell = self.function("numbers_bell", kinds=[ctypes.c_int32] * 2)
        many = [bell(i, k) for i in range(300) for k in range(300)]
        self.close(statistics.fmean(many), 0, 0, 0.015)
        self.close(statistics.pstdev(many), 1, 0.01)
        for wide, part in ((1, 0.6827), (2, 0.9545), (3, 0.9973)):
            self.close(sum(abs(x) < wide for x in many) / len(many), part, 0, 0.004)

    def test_chances(self):
        """What stands in every table, and what an area counted in small pieces says"""
        t, f, squares, bell = (self.function("stats_chance_" + n, many) for n, many in (("t", 2), ("f", 3), ("squares", 2), ("bell", 1)))
        for mine, right in ((t(2.228139, 10), 0.05), (t(12.7062, 1), 0.05), (t(-2.75, 30), 0.01), (f(3.325835, 5, 10), 0.05), (squares(3.841459, 1), 0.05), (squares(18.30704, 10), 0.05),
                            (squares(23.20925, 10), 0.01), (bell(1.959964), 0.05), (bell(3.290527), 0.001)):
            self.close(mine, right, 2e-5)
        luck = random.Random(6)
        for _ in range(150):
            x, left, top = as_float(luck.uniform(0, 5)), luck.randrange(2, 60), luck.randrange(2, 12)
            self.close(t(x, left), chance_t(x, left), 1e-4, 2e-6)
            self.close(f(x, top, left), chance_f(x, top, left), 1e-4, 2e-6)
            self.close(bell(x), math.erfc(x / math.sqrt(2)), 1e-4, 2e-6)

    def test_groups(self):
        luck = random.Random(9)
        for size in (3, 4, 10, 999, 5000):
            for scale, away in ((1, 0), (0.001, 100), (1000, -5)):
                kinds = min(3, size - 1)
                a = [as_float(luck.gauss(0, 1) * scale + away + (i % kinds) * 0.1 * scale) for i in range(size)]
                b = [as_float(x * 0.5 + luck.gauss(0, 1) * scale) for x in a]
                c = [as_float(luck.gauss(0.2, 2) * scale + away) for _ in range(max(size // 2, 2))]
                answers = []
                for packing, made in self.made.items():
                    made.s_start_again()
                    for i, (x, y) in enumerate(zip(a, b)):
                        self.function("put", packing=packing, kinds=[ctypes.c_int32, ctypes.c_float, ctypes.c_float])(i % kinds, x, y)
                    for x in c:
                        self.function("other", packing=packing)(x)
                    made.s_ask(kinds)
                    answers.append([self.function("found_get", packing=packing, kinds=[ctypes.c_int32])(i) for i in range(15)])
                self.assertEqual(*answers)
                got, mean, line = answers[0], statistics.fmean, statistics.linear_regression(a, b)
                r = statistics.correlation(a, b)
                va, vc = statistics.variance(a) / size, statistics.variance(c) / len(c)
                welch, left = (mean(a) - mean(c)) / math.sqrt(va + vc), (va + vc) ** 2 / (va ** 2 / (size - 1) + vc ** 2 / (len(c) - 1))
                groups = [a[k::kinds] for k in range(kinds)]
                between = sum(len(g) * (mean(g) - mean(a)) ** 2 for g in groups) / (kinds - 1)
                inside = sum((x - mean(g)) ** 2 for g in groups for x in g) / (size - kinds)
                self.close(got[0], mean(a), 1e-6, scale * 1e-6)
                self.close(got[1], statistics.variance(a), 1e-5)
                ordered = sorted(a)
                self.close(got[2], statistics.median(a), 1e-7, scale * 1e-7)
                at = 0.9 * (size - 1)
                self.close(got[3], ordered[int(at)] + (ordered[min(int(at) + 1, size - 1)] - ordered[int(at)]) * (at - int(at)), 1e-6, scale * 1e-3)
                self.assertEqual(got[4:6], [min(a), max(a)])
                self.close(got[6], r, 2e-5, 2e-5)
                self.close(got[7], line.slope, 3e-5, 3e-5)
                self.close(got[8], line.intercept, 1e-3, scale * 1e-3 + abs(away) * 1e-3)
                self.close(got[9], chance_t(r * math.sqrt((size - 2) / (1 - r * r)), size - 2), 1e-2, 1e-4)
                self.close(got[10], welch, 1e-4, 1e-3)
                self.close(got[11], chance_t(welch, left), 1e-2, 1e-3)
                self.close(got[12], chance_f(between / inside, kinds - 1, size - kinds), 1e-2, 1e-3)
                self.assertEqual(got[13], sum(0 <= x < 1 for x in a))



TESTS = """use stats
memory { a = room for 100 float
    b = room for 100 float
    found = 18 float }
def put(float x, float y) { add x to a
    add y to b }
def keep(int at, t_test it) {
    found.at = it.t
    found.(at + 1) = it.df
    found.(at + 2) = it.p
    found.(at + 3) = it.difference
    found.(at + 4) = it.low
    found.(at + 5) = it.high
}
def ask() {
    keep(0, stats.welch(a, b))
    keep(6, stats.student(a, b))
    keep(12, stats.paired_sure(a, b, 0.95))
}
"""


class WholeTests(unittest.TestCase):
    """R's t.test on its own sleep data (Student, 1908), as R prints it"""

    def test_sleep(self):
        one = [0.7, -1.6, -0.2, -1.2, -0.1, 3.4, 3.7, 0.8, 0.0, 2.0]
        two = [1.9, 0.8, 1.1, 0.1, -0.1, 4.4, 5.5, 1.6, 4.6, 3.4]
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            (home / "main.plexi").write_text(TESTS)
            header, code = compile_text(read_files(home), "w")
            (home / "w.h").write_text(header)
            (home / "w.c").write_text(code)
            subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", str(home / "w.c"), "-o", str(home / "w.so")], check=True)
            made = ctypes.CDLL(str(home / "w.so"))
            made.w_put.argtypes = [ctypes.c_float, ctypes.c_float]
            for x, y in zip(one, two):
                made.w_put(x, y)
            made.w_ask()
            get = made.w_found_get
            get.restype, get.argtypes = ctypes.c_float, [ctypes.c_int32]
            got = [get(i) for i in range(18)]
        welch = [-1.860813, 17.77647, 0.07939414, -1.58, -3.3654832, 0.2054832]            # t.test(extra ~ group, data = sleep)
        student = [-1.860813, 18, 0.07918671, -1.58, -3.363874, 0.203874]                  # var.equal = TRUE
        paired = [-4.062128, 9, 0.002832890, -1.58, -2.4598858, -0.7001142]                 # paired = TRUE
        for mine, right in zip(got, welch + student + paired):
            self.assertLessEqual(abs(mine - right), max(abs(right) * 2e-4, 2e-5), (got, mine, right))
        # and the way a book writes them, in Python
        va, vb = statistics.variance(one) / 10, statistics.variance(two) / 10
        self.assertAlmostEqual(got[1], (va + vb) ** 2 / (va ** 2 / 9 + vb ** 2 / 9), 3)
        d = [x - y for x, y in zip(one, two)]
        self.assertAlmostEqual(got[12], statistics.fmean(d) / (statistics.stdev(d) / math.sqrt(10)), 4)


if __name__ == "__main__":
    unittest.main()
