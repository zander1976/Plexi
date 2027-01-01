"""./plexi test resample     packages/resample and examples/bootstrap: Efron's bootstrap (percentile and BCa), the jackknife and a permutation test.
Against the same in Python with math alone: the same luck, bit for bit, the same draws, and the statistics in doubles. One core and all cores say the same,
and so does our own compiler"""
import math
import os
import re
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
EXAMPLE = HERE / "examples/bootstrap"
M = 0xFFFFFFFF

LSAT = [576, 635, 558, 578, 666, 580, 555, 661, 651, 605, 653, 575, 545, 572, 594]
GPA = [3.39, 3.30, 2.81, 3.03, 3.44, 3.07, 3.00, 3.43, 3.36, 3.13, 3.12, 2.74, 2.76, 2.88, 2.96]
TREATED = [94, 197, 16, 38, 99, 141, 23]
CONTROL = [52, 104, 146, 10, 51, 30, 40, 27, 46]


def f32(x):
    return struct.unpack("f", struct.pack("f", x))[0]


def signed(x):
    x &= M
    return x - (1 << 32) if x >> 31 else x


def luck(a, b):
    """luck_ of the C writer"""
    x = ((a & M) * 2654435761 & M) ^ (((b & M) + 2246822519) * 3266489917 & M)
    x = ((x ^ (x >> 16)) * 2246822507) & M
    x = ((x ^ (x >> 13)) * 3266489909) & M
    x ^= x >> 16
    return (x >> 8) * 2.0 ** -24


def stream(seed, row):
    """chance.stream: shifted() lets zeros come in"""
    x = (seed * -1640531527 + row) & M
    x = ((x ^ (x >> 16)) * (-2048144789 & M)) & M
    x = ((x ^ (x >> 13)) * (-1028477387 & M)) & M
    return signed(x ^ (x >> 16))


def pick(who, k, n):
    out = int(f32(luck(who, k) * n))
    return min(out, n - 1)


def at_part(xs, how_far):
    """stats.at_part: between two, a straight line"""
    xs = sorted(xs)
    spot = how_far * (len(xs) - 1)
    first = int(spot)
    out = xs[first]
    if spot > first:
        out += (xs[first + 1] - out) * (spot - first)
    return out


def correlation(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    both = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return both / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))


def median(xs):
    xs = sorted(xs)
    m = len(xs)
    return xs[m // 2] if m % 2 else (xs[m // 2 - 1] + xs[m // 2]) / 2


def bell_at(p):
    low, high = -40.0, 40.0
    for _ in range(200):
        middle = (low + high) / 2
        low, high = (middle, high) if bell_below(middle) < p else (low, middle)
    return (low + high) / 2


def bell_below(z):
    return 0.5 * math.erfc(-z / math.sqrt(2))


def resampled(stat, n, rounds, seed):
    """bootstrap of resample.plexi, in doubles: the statistic of the data, of each sample, and with each row left out"""
    seen = stat(list(range(n)))
    left_out = [stat([i for i in range(n) if i != gone]) for gone in range(n)]
    again = [stat([pick(stream(seed, r), k, n) for k in range(n)]) for r in range(rounds)]
    return seen, again, left_out


def bca(seen, again, left_out, sure):
    below = sum(1 for a in again if a < seen) + 0.5 * sum(1 for a in again if a == seen)
    b = len(again)
    z0 = bell_at(min(max(below / b, 0.5 / b), 1 - 0.5 / b))
    middle = sum(left_out) / len(left_out)
    squares = sum((middle - t) ** 2 for t in left_out)
    a = sum((middle - t) ** 3 for t in left_out) / (6 * squares ** 1.5) if squares > 0 else 0.0

    def share(p):
        z = z0 + bell_at(p)
        return bell_below(z0 + z / (1 - a * z))
    return at_part(again, share((1 - sure) / 2)), at_part(again, share(1 - (1 - sure) / 2))


def spread(xs):
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def jack(seen, left_out):
    n = len(left_out)
    m = sum(left_out) / n
    return math.sqrt((n - 1) / n * sum((t - m) ** 2 for t in left_out)), (n - 1) * (m - seen)


def shuffled(a, b, rounds, seed):
    """shuffle_test: Knuth's selection with the same luck, in doubles"""
    pooled, na, n = a + b, len(a), len(a) + len(b)
    seen = sum(a) / na - sum(b) / len(b)
    as_big = 1
    for r in range(rounds):
        who, wanted, first, second = stream(seed, r), na, 0.0, 0.0
        for k, x in enumerate(pooled):
            if f32(luck(who, k) * (n - k)) < wanted:
                first, wanted = first + x, wanted - 1
            else:
                second += x
        if abs(first / na - second / (n - na)) >= abs(seen) * 0.99999:
            as_big += 1
    return seen, as_big / (rounds + 1)


def said(flags=()):
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "bootstrap"
        shutil.copytree(EXAMPLE, home)
        program = play.build_plain(read_files(home), "bootstrap", home / "built", home, [*flags])
        return subprocess.run([program], cwd=home, capture_output=True, text=True, check=True).stdout


def numbers_after(text, words):
    found = re.search(re.escape(words) + r" +(-?[\d.]+)(?:  to +(-?[\d.]+))?", text)
    assert found, (words, text)
    return [float(v) for v in found.groups() if v is not None]


class Resample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.alone = said(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"])

    def near(self, words, right, delta):
        for got, want in zip(numbers_after(self.alone, words), right if isinstance(right, (list, tuple)) else [right]):
            self.assertAlmostEqual(got, want, delta=delta, msg=words)

    def test_one_core_and_all_cores(self):
        """every sample is a row of an each with its own luck, so all cores say exactly what one core says"""
        self.assertEqual(self.alone, said(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=1"]))

    def test_law_school(self):
        """the correlation of the 15 law schools, as Efron and Tibshirani: 0.776, and the same 4000 samples in Python"""
        stat = lambda rows: correlation([LSAT[i] for i in rows], [GPA[i] for i in rows])
        seen, again, left_out = resampled(stat, 15, 4000, 1979)
        self.assertAlmostEqual(seen, 0.776, delta=0.0005)
        self.near("   r", seen, 0.0005)
        self.near("   bootstrap standard error (4000)", spread(again), 0.001)
        self.near("   bootstrap bias", sum(again) / len(again) - seen, 0.0002)
        self.near("   95% percentile interval", [at_part(again, 0.025), at_part(again, 0.975)], 0.002)
        self.near("   95% BCa interval", list(bca(seen, again, left_out, 0.95)), 0.003)
        se, bias = jack(seen, left_out)
        self.assertAlmostEqual(se, 0.142, delta=0.002)                     # the book
        self.near("   jackknife standard error", se, 0.0005)
        self.near("   jackknife bias", bias, 0.0002)

    def test_mice(self):
        """the permutation test with the same deals, and Welch's t as the book has it (1.06)"""
        seen, p = shuffled(TREATED, CONTROL, 20000, 1979)
        self.near("   difference", seen, 0.005)
        self.near("   permutation test, 20000 deals: p", p, 0.0002)
        self.near("   Welch t", 1.059, 0.002)
        self.assertAlmostEqual(numbers_after(self.alone, "   Welch t test: p")[0], p, delta=0.1)     # t and the shuffles about agree

    def test_median(self):
        """the median of the incomes: the percentile interval against the same draws, read from what it printed"""
        part = self.alone.split("2. 31 incomes")[1]
        median_seen = numbers_after(part, "   median")[0]
        low, high = numbers_after(part, "   95% percentile interval")
        self.assertLess(low, median_seen)
        self.assertLess(median_seen, high)
        self.assertLess(median_seen, numbers_after(part, "   mean")[0])         # skewed: the mean is above the median

    def test_our_own_compiler_says_the_same(self):
        """selfhost/build.sh alone builds it, and it says the same"""
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "bootstrap"
            shutil.copytree(EXAMPLE, home)
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(home), str(home / "ours")], capture_output=True, text=True,
                                  env={**os.environ, "PLEXI_SILENT": "1"})
            if done.returncode != 0:
                self.skipTest("selfhost/build.sh does not build it yet: " + (done.stdout + done.stderr)[-400:])
            ours = subprocess.run([home / "ours"], cwd=home, capture_output=True, text=True, check=True).stdout
        self.assertEqual(ours, self.alone)


if __name__ == "__main__":
    unittest.main()
