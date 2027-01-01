"""./plexi test nets     packages/nets: Adam against three steps worked out by hand in plain floats, SGD with momentum and AdamW the same,
losses from logits that stay finite for big logits, accuracy and counts, the same bits on one core, all cores and the GPU,
and the net of the review learning with it"""
import math
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent

STEPS = """use nets
use page

layout weight {
    float is
    float matters
    float m
    float v
}

memory {
    a    = 3 weight
    b    = 3 weight
    c    = 3 weight
    out  = room for 8000 byte
}

def start() {
    each a as w at i { is = 0.5 - as_float(i) }
    each b as w at i { is = 0.5 - as_float(i) }
    each c as w at i { is = 0.5 - as_float(i) }
    count t from 1 to 3 {
        each a as w at i { matters = 2 * (is - as_float(i)) }
        each b as w at i { matters = 2 * (is - as_float(i)) }
        each c as w at i { matters = 2 * (is - as_float(i)) }
        nets.adam(weight, into a, t, 0.1)
        nets.momentum(weight, into b, 0.1, 0.9)
        nets.adamw(weight, into c, t, 0.1, 0.5)
        add "adam ${t} ${a.0.is, 7} ${a.1.is, 7} ${a.2.is, 7}", newline to out
        add "momentum ${t} ${b.0.is, 7} ${b.1.is, 7} ${b.2.is, 7}", newline to out
        add "adamw ${t} ${c.0.is, 7} ${c.1.is, 7} ${c.2.is, 7}", newline to out
    }
    page.piece(out, 0, count(out))
    page.show()
}
"""

LOSSES = """use nets
use page

memory {
    z    = 8 float
    ys   = 8 float
    kind = 4 int
    out  = room for 8000 byte
}

def start() {
    z.0 = 1000.0
    z.1 = -1000.0
    z.2 = 90.0
    z.3 = -90.0
    z.4 = 0.0
    z.5 = 3.0
    z.6 = -2.0
    z.7 = 0.25
    count i below 8 { ys.i = as_float(rest(i + 1, 2)) }
    count i below 8 { add "bce ${i} ${nets.bce(z.i, ys.i), 6} ${nets.bce_slope(z.i, ys.i), 6} ${nets.sigmoid(z.i), 6}", newline to out }
    count k below 4 { add "softmax ${k} ${nets.softmax_loss(z, 0, 4, k), 6} ${nets.softmax_slope(z, 0, 4, k, 0), 6} ${nets.softmax_slope(z, 0, 4, k, 2), 6}", newline to out }
    add "squared ${nets.mean_squared(z, ys, 4, 4), 6}", newline to out
    add "right ${nets.right(z, ys, 0, 8, 0.0), 6}", newline to out
    kind.0 = 0
    kind.1 = 0
    kind.2 = 1
    kind.3 = 0
    add "kinds right ${nets.right_kind(z, 2, kind, 0, 4), 6}", newline to out
    nets.counts(z, ys, 0, 8, 0.0)
    add "counts ${nets.yes_right} ${nets.yes_wrong} ${nets.no_right} ${nets.no_wrong}", newline to out
    page.piece(out, 0, count(out))
    page.show()
}
"""

# 4096 weights on the GPU, slopes by the compiler, 20 steps of each kind
SAME = """use nets
use maths
use page

layout weight {
    float is
    float matters
    float m
    float v
}

memory {
    w    = 4096 weight, on gpu
    loss = float
    out  = room for 2000 byte
}

def think() {
    total = 0.0
    count i below 4096 { total = total + nets.bce(w.i.is * 3 - 1, as_float(rest(i, 2))) + 0.1 * maths.sin(w.i.is) }
    loss = total
}

def bits() -> int {
    all = 0
    count i below 4096 { all = all * 31 + as_bits(w.i.is) + as_bits(w.i.m) * 7 + as_bits(w.i.v) * 13 }
    return all
}

def start() {
    each w as one at i { is = luck(i, 3) * 2 - 1 }
    count t from 1 to 20 {
        w.matters = d loss / d w.is after think()
        nets.adamw(weight, into w, t, 0.01, 0.1)
    }
    count t from 1 to 20 {
        w.matters = d loss / d w.is after think()
        nets.momentum(weight, into w, 0.01, 0.9)
        nets.sgd(weight, into w, 0.01)
    }
    think()
    add "bits ${bits()} loss ${loss, 4}", newline to out
    page.piece(out, 0, count(out))
    page.show()
}
"""


def numbers(said, name):
    return [[float(x) for x in line.split()[len(name.split()):]] for line in said.splitlines() if line.startswith(name + " ")]


def adam_by_hand(start, rate, decay, steps):
    is_, m, v = list(start), [0.0] * len(start), [0.0] * len(start)
    out = []
    for t in range(1, steps + 1):
        for i in range(len(is_)):
            g = 2 * (is_[i] - i)
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            m_hat, v_hat = m[i] / (1 - 0.9 ** t), v[i] / (1 - 0.999 ** t)
            is_[i] = is_[i] * (1 - rate * decay) - rate * m_hat / (math.sqrt(v_hat) + 1e-8)
        out.append([t, *is_])
    return out


def momentum_by_hand(start, rate, keep, steps):
    is_, m = list(start), [0.0] * len(start)
    out = []
    for t in range(1, steps + 1):
        for i in range(len(is_)):
            m[i] = keep * m[i] + 2 * (is_[i] - i)
            is_[i] -= rate * m[i]
        out.append([t, *is_])
    return out


def bce(z, y):
    return max(z, 0) - z * y + math.log1p(math.exp(-abs(z)))


def sigmoid(z):
    return 1 / (1 + math.exp(-z)) if z >= 0 else math.exp(z) / (1 + math.exp(z))


class Nets(unittest.TestCase):
    def run_it(self, folder, source, flags=()):
        home = folder / "p"
        home.mkdir(parents=True)
        (home / "main.plexi").write_text(source)
        program = play.build_plain(read_files(home), "p", folder / "built", home, list(flags))
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_steps_against_the_hand(self):
        with tempfile.TemporaryDirectory() as folder:
            said = self.run_it(Path(folder), STEPS)
        start = [0.5, -0.5, -1.5]
        for name, want in (("adam", adam_by_hand(start, 0.1, 0.0, 3)), ("momentum", momentum_by_hand(start, 0.1, 0.9, 3)),
                           ("adamw", adam_by_hand(start, 0.1, 0.5, 3))):
            got = numbers(said, name)
            self.assertEqual(len(got), 3, said)
            for row, hand in zip(got, want):
                for a, b in zip(row, hand):
                    self.assertAlmostEqual(a, b, delta=1e-5, msg=(name, row, hand))
        # the first step of Adam is rate times the sign, whatever the size of the slope
        first = numbers(said, "adam")[0]
        self.assertAlmostEqual(first[1], 0.4, delta=1e-6)
        self.assertAlmostEqual(first[3], -1.4, delta=1e-6)

    def test_losses_stay_finite(self):
        with tempfile.TemporaryDirectory() as folder:
            said = self.run_it(Path(folder), LOSSES)
        self.assertNotRegex(said.lower(), r"nan|inf")
        z = [1000.0, -1000.0, 90.0, -90.0, 0.0, 3.0, -2.0, 0.25]
        ys = [(i + 1) % 2 for i in range(8)]
        for i, loss, slope, s in numbers(said, "bce"):
            i = int(i)
            self.assertAlmostEqual(loss, bce(z[i], ys[i]), delta=1e-4 * max(1, abs(z[i])))
            self.assertAlmostEqual(slope, sigmoid(z[i]) - ys[i], delta=1e-5)
            self.assertAlmostEqual(s, sigmoid(z[i]), delta=1e-5)
        row = z[:4]
        top = max(row)
        lse = top + math.log(sum(math.exp(x - top) for x in row))
        for k, loss, slope0, slope2 in numbers(said, "softmax"):
            k = int(k)
            self.assertAlmostEqual(loss, lse - row[k], delta=1e-3)
            self.assertAlmostEqual(slope0, math.exp(row[0] - lse) - (k == 0), delta=1e-5)
            self.assertAlmostEqual(slope2, math.exp(row[2] - lse) - (k == 2), delta=1e-5)
        self.assertAlmostEqual(numbers(said, "squared")[0][0], sum((z[i] - ys[i]) ** 2 for i in range(4, 8)) / 4, delta=1e-4)
        hits = sum((z[i] > 0) == (ys[i] > 0.5) for i in range(8))
        self.assertAlmostEqual(numbers(said, "right")[0][0], hits / 8, delta=1e-6)
        self.assertAlmostEqual(numbers(said, "kinds right")[0][0], 0.75, delta=1e-6)     # the best of (1000, -1000), (90, -90), (0, 3), (-2, 0.25): 0 0 1 1
        tp = sum(z[i] > 0 and ys[i] for i in range(8))
        fp = sum(z[i] > 0 and not ys[i] for i in range(8))
        tn = sum(z[i] <= 0 and not ys[i] for i in range(8))
        self.assertEqual(numbers(said, "counts")[0], [tp, fp, tn, 8 - tp - fp - tn])

    def test_the_same_bits_everywhere(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            alone = self.run_it(folder / "one", SAME, ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            self.assertEqual(self.run_it(folder / "all", SAME, ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"]), alone)
            if sys.platform == "darwin":
                self.assertEqual(self.run_it(folder / "gpu", SAME, ["-DPLEXI_GPU=1"]), alone)
        self.assertNotRegex(alone.lower(), r"nan|inf")

    def test_four_ways_down_the_valley(self):
        """examples/optimisers: Rosenbrock from (-1.5, 2). Adam gets to (1, 1), momentum near, AdamW a little short, SGD with a rate that does not jump out far"""
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "optimisers"
            shutil.copytree(HERE / "examples/optimisers", home)
            program = play.build_plain(read_files(home), "optimisers", Path(folder) / "built", home)
            said = subprocess.run([program], cwd=home, capture_output=True, text=True, check=True).stdout
        height = {line.split()[0]: float(line.split()[-1]) for line in said.splitlines() if "height" in line}
        self.assertLess(height["adam"], 1e-4)
        self.assertLess(height["adamw"], 0.01)
        self.assertLess(height["momentum"], 0.01)
        self.assertGreater(height["sgd"], height["momentum"])

    def test_the_review_net_learns(self):
        """docs/review-jan1/programs/net with nets.adam, nets.bce and nets.right: the same numbers as the net that wrote them by hand"""
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "net"
            shutil.copytree(HERE / "docs/review-jan1/programs/net", home)
            program = play.build_plain(read_files(home), "net", Path(folder) / "built", home)
            said = subprocess.run([program], cwd=home, capture_output=True, text=True, check=True).stdout
        last = re.search(r"step 2000: loss (\d+\.\d+), train (\d+\.\d) %, test (\d+\.\d) %", said)
        self.assertIsNotNone(last, said)
        self.assertLess(float(last.group(1)), 0.06)
        self.assertGreater(float(last.group(3)), 90)


if __name__ == "__main__":
    unittest.main()
