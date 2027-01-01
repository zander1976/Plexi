"""./plexi test smoother     packages/state over a whole run: the Kalman filter, the Rauch-Tung-Striebel smoother, EM for Q and R (Shumway and Stoffer)
and the information filter, against the same in Python written by hand. And examples/smoother: one core, all cores and our own compiler say the same"""
import ctypes
import math
import os
import random
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
import selfhost
from compiler import compile_text, read_files
from package import HERE

EXAMPLE = HERE / "examples/smoother"

MAIN = """use state
use linear
use maths
def begin(int n, int m, int p, double t) { state.begin_discrete(n, m, p, t) }
def put_a(int i, int j, double v) { state.put_a(i, j, v) }
def put_c(int i, int j, double v) { state.put_c(i, j, v) }
def put_qn(int i, int j, double v) { state.put_qn(i, j, v) }
def put_rn(int i, int j, double v) { state.put_rn(i, j, v) }
def put_start(int i, int j, double v) { state.put_start(i, j, v) }
def put_start_info(int i, int j, double v) { state.put_start_info(i, j, v) }
def put_estimate(int i, double v) { state.put_estimate(i, v) }
def look(int k, int i, double v) { state.look(k, i, v) }
def filter_all() { state.filter_all() }
def smooth() { state.smooth() }
def learn_noise(int k) { state.learn_noise(k) }
def inform_all() { state.inform_all() }
def likelihood() -> double { return state.likelihood }
def likelihoods(int k) -> double { return state.likelihoods.k }
def kept(int k, int i) -> double { return state.kept.k.i }
def kept_p(int k, int i, int j) -> double { return state.kept_p.k.i.j }
def smoothed(int k, int i) -> double { return state.smoothed.k.i }
def smoothed_p(int k, int i, int j) -> double { return state.smoothed_p.k.i.j }
def lagged_p(int k, int i, int j) -> double { return state.lagged_p.k.i.j }
def informed(int k, int i) -> double { return state.informed.k.i }
def informed_from() -> int { return state.informed_from }
def qn(int i, int j) -> double { return state.qn.i.j }
def rn(int i, int j) -> double { return state.rn.i.j }
"""

D, I32 = ctypes.c_double, ctypes.c_int32


# ---- Python by hand, in lists

def zeros(r, c):
    return [[0.0] * c for _ in range(r)]


def eye(n):
    return [[float(i == j) for j in range(n)] for i in range(n)]


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]


def turned(a):
    return [list(r) for r in zip(*a)]


def plus(a, b, s=1.0):
    return [[x + s * y for x, y in zip(p, q)] for p, q in zip(a, b)]


def inverse(a):
    n = len(a)
    m = [list(map(float, r)) + e for r, e in zip(a, eye(n))]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c:
                f = m[r][c] / m[c][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [[m[i][n + j] / m[i][i] for j in range(n)] for i in range(n)]


def determinant(a):
    m, out = [list(map(float, r)) for r in a], 1.0
    for c in range(len(m)):
        p = max(range(c, len(m)), key=lambda r: abs(m[r][c]))
        if p != c:
            m[c], m[p] = m[p], m[c]
            out = -out
        out *= m[c][c]
        for r in range(c + 1, len(m)):
            f = m[r][c] / m[c][c]
            m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return out


def column(v):
    return [[x] for x in v]


def even(p):
    return [[(p[i][j] + p[j][i]) / 2 for j in range(len(p))] for i in range(len(p))]


def filter_all(a, c, q, r, looks, x0, p0):
    """The Kalman filter as a book writes it: x̂ and P after each look, x̂⁻ and P⁻ before it, and log p(all the looks)"""
    kept, kept_p, ahead, ahead_p, likely = [], [], [], [], 0.0
    x, p = column(x0), p0
    for t, y in enumerate(looks):
        if t:
            x, p = mul(a, x), plus(mul(mul(a, p), turned(a)), q)
        ahead.append(x)
        ahead_p.append(p)
        e = plus(column(y), mul(c, x), -1)
        s = plus(mul(mul(c, p), turned(c)), r)
        si = inverse(s)
        k = mul(mul(p, turned(c)), si)
        likely -= 0.5 * (math.log(determinant(s)) + mul(mul(turned(e), si), e)[0][0] + len(y) * math.log(2 * math.pi))
        x, p = plus(x, mul(k, e)), even(plus(p, mul(mul(k, c), p), -1))
        kept.append(x)
        kept_p.append(p)
    return kept, kept_p, ahead, ahead_p, likely


def smooth(a, c, q, r, looks, x0, p0):
    """Rauch, Tung and Striebel: back from the last tick, and the lag Ps(t + 1) J(t)'"""
    kept, kept_p, ahead, ahead_p, likely = filter_all(a, c, q, r, looks, x0, p0)
    n = len(looks)
    sx, sp, lag = kept[:], kept_p[:], [zeros(len(a), len(a))] * n
    for t in range(n - 2, -1, -1):
        j = mul(mul(kept_p[t], turned(a)), inverse(ahead_p[t + 1]))
        sx[t] = plus(kept[t], mul(j, plus(sx[t + 1], ahead[t + 1], -1)))
        sp[t] = plus(kept_p[t], mul(mul(j, plus(sp[t + 1], ahead_p[t + 1], -1)), turned(j)))
        lag[t + 1] = mul(sp[t + 1], turned(j))
    return kept, sx, sp, lag, likely


def em(a, c, q, r, looks, x0, p0, rounds):
    """Shumway and Stoffer 1982, with A and C known: Q and R after each round, and the log-likelihood before it"""
    n, m, ticks = len(a), len(c), len(looks)
    said = []
    for _ in range(rounds):
        _, sx, sp, lag, likely = smooth(a, c, q, r, looks, x0, p0)
        said.append(likely)
        total = zeros(m, m)
        for t in range(ticks):
            e = plus(column(looks[t]), mul(c, sx[t]), -1)
            total = plus(total, plus(mul(e, turned(e)), mul(mul(c, sp[t]), turned(c))))
        r = [[v / ticks for v in row] for row in total]
        s11, s10, s00 = zeros(n, n), zeros(n, n), zeros(n, n)
        for t in range(1, ticks):
            s11 = plus(s11, plus(sp[t], mul(sx[t], turned(sx[t]))))
            s10 = plus(s10, plus(lag[t], mul(sx[t], turned(sx[t - 1]))))
            s00 = plus(s00, plus(sp[t - 1], mul(sx[t - 1], turned(sx[t - 1]))))
        q = plus(plus(s11, mul(a, turned(s10)), -1), plus(mul(s10, turned(a)), mul(mul(a, s00), turned(a)), -1), -1)
        q = even([[v / (ticks - 1) for v in row] for row in q])
    said.append(filter_all(a, c, q, r, looks, x0, p0)[4])
    return q, r, said


TICK = 0.1
A = [[1, 0, TICK, 0], [0, 1, 0, TICK], [0, 0, 1, 0], [0, 0, 0, 1]]
C = [[1, 0, 0, 0], [0, 1, 0, 0]]
Q = [[0.01 * (i == j) * (1 + 3 * (i >= 2)) for j in range(4)] for i in range(4)]
R = [[1.0, 0.1], [0.1, 0.25]]


def the_run(ticks, seed=3):
    luck = random.Random(seed)
    x, looks = [0.0, 0.0, 1.0, 0.5], []
    for t in range(ticks):
        if t:
            x = [sum(A[i][k] * x[k] for k in range(4)) + math.sqrt(Q[i][i]) * luck.gauss(0, 1) for i in range(4)]
        looks.append([x[0] + luck.gauss(0, 1), x[1] + 0.5 * luck.gauss(0, 1)])
    return looks


def build(folder):
    home = Path(folder)
    files = {"main": MAIN, **{name: (HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("state", "linear", "maths", "ode", "system", "numbers", "space")}}
    header, code = compile_text(files, "v")
    (home / "v.c").write_text(code)
    (home / "v.h").write_text(header)
    subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", "-pthread", str(home / "v.c"), "-o", str(home / "v.so")], check=True)
    return ctypes.CDLL(str(home / "v.so"))


class Package(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.made = build(cls.folder.name)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def f(self, name, kinds=(), back=None):
        one = getattr(self.made, "v_" + name)
        one.argtypes, one.restype = list(kinds), back
        return one

    def call(self, name, *args):
        self.f(name, tuple(I32 if isinstance(x, int) else D for x in args))(*args)

    def number(self, name, *args):
        return self.f(name, (I32,) * len(args), D)(*args)

    def model(self, looks, q, r, unsure=10.0):
        self.call("begin", 4, 1, 2, TICK)
        for i in range(4):
            for j in range(4):
                if A[i][j]:
                    self.call("put_a", i, j, float(A[i][j]))
                self.call("put_qn", i, j, float(q[i][j]))
            self.call("put_start", i, i, unsure)
            self.call("put_estimate", i, 0.0)
        self.call("put_c", 0, 0, 1.0)
        self.call("put_c", 1, 1, 1.0)
        for i in range(2):
            for j in range(2):
                self.call("put_rn", i, j, float(r[i][j]))
        for t, y in enumerate(looks):
            for i, v in enumerate(y):
                self.call("look", t, i, v)

    def near(self, found, right, delta, what=""):
        self.assertAlmostEqual(found, right, delta=delta * max(1, abs(right)), msg=what)

    def test_filter_and_smoother_are_the_book(self):
        """60 ticks: x̂ and P of the filter, x̂s, Ps and the lag of the smoother, and the log-likelihood, as the Python says"""
        looks = the_run(60)
        self.model(looks, Q, R)
        self.call("smooth")
        kept, sx, sp, lag, likely = smooth(A, C, Q, R, looks, [0.0] * 4, [[10.0 * (i == j) for j in range(4)] for i in range(4)])
        self.near(self.number("likelihood"), likely, 1e-10)
        for t in range(60):
            for i in range(4):
                self.near(self.number("kept", t, i), kept[t][i][0], 1e-9, (t, i))
                self.near(self.number("smoothed", t, i), sx[t][i][0], 1e-9, (t, i))
                for j in range(4):
                    self.near(self.number("smoothed_p", t, i, j), sp[t][i][j], 1e-9, (t, i, j))
                    if t:
                        self.near(self.number("lagged_p", t, i, j), lag[t][i][j], 1e-9, (t, i, j))
        # the smoother knows more: its P is never more than the filter's
        for t in range(60):
            for i in range(4):
                self.assertLessEqual(sp[t][i][i], self.number("kept_p", t, i, i) * (1 + 1e-12))

    def test_em_is_the_book_and_only_goes_up(self):
        """5 rounds of EM from a bad start: the same Q and R as the Python, and the likelihood goes up each round"""
        looks = the_run(80)
        bad_q, bad_r = [[float(i == j) for j in range(4)] for i in range(4)], [[10.0, 0.0], [0.0, 10.0]]
        self.model(looks, bad_q, bad_r)
        self.call("learn_noise", 5)
        q, r, said = em(A, C, bad_q, bad_r, looks, [0.0] * 4, [[10.0 * (i == j) for j in range(4)] for i in range(4)], 5)
        for k in range(6):
            self.near(self.number("likelihoods", k), said[k], 1e-9, k)
            if k:
                self.assertGreater(self.number("likelihoods", k), self.number("likelihoods", k - 1))
        for i in range(4):
            for j in range(4):
                self.near(self.number("qn", i, j), q[i][j], 1e-8, (i, j))
        for i in range(2):
            for j in range(2):
                self.near(self.number("rn", i, j), r[i][j], 1e-8, (i, j))

    def test_em_finds_the_noise(self):
        """600 ticks and 150 rounds: R comes back within a third, and the likelihood never goes down"""
        looks = the_run(600, seed=5)
        self.model(looks, [[float(i == j) for j in range(4)] for i in range(4)], [[10.0, 0.0], [0.0, 10.0]])
        self.call("learn_noise", 150)
        said = [self.number("likelihoods", k) for k in range(151)]
        self.assertTrue(all(b >= a - 1e-9 * abs(a) for a, b in zip(said, said[1:])))
        self.near(self.number("rn", 0, 0), R[0][0], 0.35)
        self.near(self.number("rn", 1, 1), R[1][1], 0.35)
        self.assertLess(self.number("qn", 2, 2), 0.2)             # from 1 down near 0.04

    def test_information_filter(self):
        """Started from P: the same x̂ as the Kalman filter, to rounding. Started from nothing (Y = 0): a Kalman filter from P0 comes near it like 1/P0"""
        looks = the_run(50)

        def gap(unsure, told):
            self.model(looks, Q, R, unsure=unsure)
            if told:
                for i in range(4):
                    self.call("put_start_info", i, i, 1 / unsure)
            self.call("filter_all")
            self.call("inform_all")
            start = self.f("informed_from", (), I32)()
            ticks = range(start if told else 3, 50)
            return start, max(abs(self.number("informed", t, i) - self.number("kept", t, i)) / max(1, abs(self.number("kept", t, i)))
                              for t in ticks for i in range(4))

        # Y = P0^-1 is the same filter written another way: only rounding between them
        start, most = gap(10.0, True)
        self.assertEqual(start, 0)
        self.assertLess(most, 1e-12)
        # Y = 0 is the Kalman filter with P0 = infinity, which no Kalman filter can start from. P0 = 1e6 is still 2e-5 away
        # at tick 3, so no fixed tolerance is honest: check instead that each 100 times on P0 takes the gap 100 times down
        start, far = gap(1e4, False)
        self.assertEqual(start, 1)                                  # 2 sensors on 4 states: the first look is not enough
        _, near = gap(1e6, False)
        _, nearer = gap(1e8, False)
        self.assertLess(far, 1e-2)
        self.assertTrue(50 < far / near < 200, (far, near))
        self.assertTrue(50 < near / nearer < 200, (near, nearer))

def number_after(text, words):
    return float(re.search(re.escape(words) + r" +(-?[\d.]+)", text).group(1))


def small(flags=()):
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "smoother"
        shutil.copytree(EXAMPLE, home)
        program = play.build_plain(read_files(home), "smoother", home / "built", home, [*flags])
        return subprocess.run([program, "small"], cwd=home, capture_output=True, text=True, check=True).stdout


class Example(unittest.TestCase):
    def test_the_same_everywhere(self):
        """examples/smoother small: the smoother beats the filter, which beats the camera; EM never goes down; one core and all cores, the same bits"""
        alone = small(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"])
        self.assertEqual(alone, small(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=1"]))
        first = alone.split("2. EM")[0]
        self.assertLess(number_after(first, "the smoother (m)"), number_after(first, "the Kalman filter (m)"))
        self.assertLess(number_after(first, "the Kalman filter (m)"), number_after(first, "the camera alone (m)"))
        self.assertEqual(number_after(alone, "rounds where it went down"), 0)
        rounds = [float(v) for v in re.findall(r"round +\d+ +(-?[\d.]+)", alone)]
        self.assertEqual(len(rounds), 21)
        self.assertTrue(all(b > a for a, b in zip(rounds, rounds[1:])))
        self.assertLess(number_after(alone, "most apart from the unsure Kalman filter (m)"), 0.001)

    def test_our_own_compiler_says_the_same(self):
        """selfhost/build.sh builds it, and it says the same"""
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "smoother"
            shutil.copytree(EXAMPLE, home)
            done = subprocess.run(["/bin/sh", str(selfhost.HERE / "selfhost/build.sh"), str(home), str(home / "ours")], capture_output=True, text=True,
                                  env={**os.environ, "PLEXI_SILENT": "1"})
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            said = subprocess.run([home / "ours", "small"], cwd=home, capture_output=True, text=True, check=True).stdout
        self.assertEqual(said, small())


if __name__ == "__main__":
    unittest.main()
