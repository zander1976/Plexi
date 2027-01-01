"""./plexi test state     packages/state against the books and against Python written by hand (no numpy or scipy here).
The double integrator (K = [1, √3]), the cart and pendulum of the Michigan control tutorials (their lqr gains to 4 digits), Ogata's Ackermann example (K = [199 55 8]),
the DC motor (2 / (s^2 + 12 s + 20.02)), a mass on a spring (its step exactly), the Kalman gain of a random walk, and random systems of 1 to 12 states."""
import cmath
import ctypes
import math
import random
import re
import shutil
import subprocess
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import play
from compiler import compile_text, read_files
from package import HERE

MAIN = """use state
use linear
use ode
use system
memory {
    pushes = room for 4000 double
    tops   = room for 13 float
    lows   = room for 13 float
    first  = 12 double
}
def begin(int n, int m, int p) { state.begin(n, m, p) }
def begin_discrete(int n, int m, int p, double t) { state.begin_discrete(n, m, p, t) }
def put_a(int i, int j, double v) { state.put_a(i, j, v) }
def put_b(int i, int j, double v) { state.put_b(i, j, v) }
def put_c(int i, int j, double v) { state.put_c(i, j, v) }
def put_d(int i, int j, double v) { state.put_d(i, j, v) }
def put_q(int i, int j, double v) { state.put_q(i, j, v) }
def put_r(int i, int j, double v) { state.put_r(i, j, v) }
def put_qn(int i, int j, double v) { state.put_qn(i, j, v) }
def put_rn(int i, int j, double v) { state.put_rn(i, j, v) }
def put_x(int i, double v) { state.put_x(i, v) }
def put_u(int j, double v) { state.put_u(j, v) }
def measured(int i, double v) { state.measured(i, v) }
def a(int i, int j) -> double { return state.a.i.j }
def b(int i, int j) -> double { return state.b.i.j }
def c(int i, int j) -> double { return state.c.i.j }
def d(int i, int j) -> double { return state.d.i.j }
def gain(int j, int i) -> double { return state.gain.j.i }
def observer(int i, int k) -> double { return state.observer.i.k }
def current(int i, int k) -> double { return state.current.i.k }
def riccati(int i, int j) -> double { return state.riccati.i.j }
def rounds() -> int { return state.rounds }
def find_poles() { state.find_poles() }
def poles_with_gain() { state.poles_with_gain() }
def poles_with_observer() { state.poles_with_observer() }
def poles_with_both() { state.poles_with_both() }
def poles() -> int { return count(state.poles) }
def pole_x(int k) -> double { return state.poles.k.x }
def pole_y(int k) -> double { return state.poles.k.y }
def is_stable() -> bool { return state.is_stable }
def controllability() { state.controllability() }
def observability() { state.observability() }
def rank() -> int { return state.rank }
def is_controllable() -> bool { return state.is_controllable }
def is_observable() -> bool { return state.is_observable }
def wanted_poles() { state.wanted_poles() }
def wanted_pole(double x, double y) { state.wanted_pole(x, y) }
def place() { state.place() }
def place_observer() { state.place_observer() }
def lqr() { state.lqr() }
def kalman() { state.kalman() }
def to_discrete(double t) { state.to_discrete(t) }
def step(int j, double seconds) { state.step(j, seconds) }
def taken() -> int { return state.taken }
def seen(int k, int i) -> double { return state.seen.k.i }
def path(int k, int i) -> double { return state.path.k.i }
def time(int k) -> float { return state.times.k }
def answers_of(int k) { state.answers_of(k) }
def answer(int k) -> float { return state.answers.k }
def clear_pushes() { clear pushes }
def push(double v) { add v to pushes }
def simulate(double gap) { state.simulate(pushes, gap) }
def clear_transfer() {
    clear tops
    clear lows
}
def top(float v) { add v to tops }
def low(float v) { add v to lows }
def from_transfer() { state.from_transfer(tops, lows) }
def to_transfer(int j, int k) { state.to_transfer(j, k) }
def overs() -> int { return count(state.over) }
def unders() -> int { return count(state.under) }
def over(int k) -> double { return state.over.k }
def under(int k) -> double { return state.under.k }
def correct() { state.correct() }
def control() { state.control() }
def predict() { state.predict() }
def observe() { state.observe() }
def estimate(int i) -> double { return state.estimate.i }
def u(int j) -> double { return state.u.j }
def by_ode(int n, double dt, int steps) {
    count i below 12 { first.i = as_double(0) }
    clear pushes
    count i below n { add as_double(0) to pushes }
    ode.begin(pushes, as_double(0))
    ode.rk4(state.rates, dt, steps)
}
def ode_y(int i) -> double { return ode.y.i }
def through_system(double seconds) {
    state.to_transfer(0, 0)
    system.take(state.over, state.under)
    system.pushed(1, as_float(seconds))
}
def system_answer(int k) -> float { return system.answers.k }
def put_gain(int j, int i, double v) { state.put_gain(j, i, v) }
def closed_loop() { state.closed_loop() }
def reference(int i, int j) -> double { return state.reference.i.j }
def step_info(int k) -> float {
    it = state.step_info()
    out = it.overshoot
    when k == 1 { out = it.rise }
    when k == 2 { out = it.settling }
    when k == 3 { out = it.peak }
    when k == 4 { out = it.peak_time }
    when k == 5 { out = it.final }
    return out
}
"""

D, I32, B, F = ctypes.c_double, ctypes.c_int32, ctypes.c_bool, ctypes.c_float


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


def expm(m, terms=30, halvings=12):
    """e^M as a sum of powers of M / 2^12, squared back 12 times"""
    n = len(m)
    small = [[x / 2 ** halvings for x in row] for row in m]
    out, term = eye(n), eye(n)
    for k in range(1, terms):
        term = [[x / k for x in row] for row in mul(term, small)]
        out = plus(out, term)
    for _ in range(halvings):
        out = mul(out, out)
    return out


def c2d(a, b, t):
    n, m = len(a), len(b[0])
    big = [[a[i][j] * t for j in range(n)] + [b[i][j] * t for j in range(m)] for i in range(n)] + [[0.0] * (n + m) for _ in range(m)]
    e = expm(big)
    return [row[:n] for row in e[:n]], [row[n:] for row in e[:n]]


def dare_by_steps(a, b, q, r, rounds=20000):
    """P = A'P A - A'P B (R + B'P B)^-1 B'P A + Q, one step at a time until it stands still: the slow way that always works"""
    p = [list(map(float, row)) for row in q]
    for _ in range(rounds):
        s = inverse(plus(r, mul(mul(turned(b), p), b)))
        nxt = plus(plus(q, mul(mul(turned(a), p), a)), mul(mul(mul(mul(turned(a), p), b), s), mul(mul(turned(b), p), a)), -1)
        if max(abs(x - y) for u, v in zip(nxt, p) for x, y in zip(u, v)) < 1e-15 * max(1, max(abs(x) for row in nxt for x in row)):
            return nxt
        p = nxt
    return p


def characteristic(a):
    """det(sI - A) in fractions, by Faddeev and LeVerrier: s^n + c1 s^(n-1) + ..."""
    n = len(a)
    a = [[Fraction(x) for x in row] for row in a]
    m = [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]
    out = [Fraction(1)]
    for k in range(1, n + 1):
        am = [[sum(a[i][l] * m[l][j] for l in range(n)) for j in range(n)] for i in range(n)]
        ck = -sum(am[i][i] for i in range(n)) / k
        out.append(ck)
        m = [[am[i][j] + (ck if i == j else 0) for j in range(n)] for i in range(n)]
    return out


def roots(coefficients, rounds=3000):
    """Where the polynomial is 0: all together, Durand and Kerner in Python's complex numbers"""
    c = [complex(x) / complex(coefficients[0]) for x in coefficients]
    n = len(c) - 1
    guess = [(0.4 + 0.9j) ** k * (1 + max(abs(x) for x in c[1:])) for k in range(n)]
    for _ in range(rounds):
        for i in range(n):
            value = 0
            for x in c:
                value = value * guess[i] + x
            below = 1
            for k in range(n):
                if k != i:
                    below *= guess[i] - guess[k]
            guess[i] -= value / below
    return guess


def matched(found, right):
    """How far the poles are from the right ones, taken in pairs that are closest"""
    right = list(right)
    worst = 0
    for f in found:
        best = min(right, key=lambda z: abs(z - f))
        worst = max(worst, abs(best - f) / max(1, abs(best)))
        right.remove(best)
    return worst


class State(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        home = Path(cls.folder.name)
        files = {"main": MAIN, **{name: (HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("state", "linear", "ode", "maths", "system", "numbers", "space")}}
        header, code = compile_text(files, "v")
        (home / "v.c").write_text(code)
        (home / "v.h").write_text(header)
        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", "-pthread", str(home / "v.c"), "-o", str(home / "v.so")], check=True)
        cls.made = ctypes.CDLL(str(home / "v.so"))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def f(self, name, kinds=(), back=None):
        one = getattr(self.made, "v_" + name)
        one.argtypes, one.restype = list(kinds), back
        return one

    def call(self, name, *args):
        kinds = tuple(I32 if isinstance(x, int) and not isinstance(x, bool) else D for x in args)
        self.f(name, kinds)(*args)

    def number(self, name, *args):
        return self.f(name, (I32,) * len(args), D)(*args)

    def whole(self, name):
        return self.f(name, (), I32)()

    def yes(self, name):
        return self.f(name, (), B)()

    def model(self, a, b, c=None, d=None):
        n, m = len(a), len(b[0])
        c = c or [[1.0] + [0.0] * (n - 1)]
        p = len(c)
        self.call("begin", n, m, p)
        for i in range(n):
            for j in range(n):
                if a[i][j]:
                    self.call("put_a", i, j, float(a[i][j]))
            for j in range(m):
                if b[i][j]:
                    self.call("put_b", i, j, float(b[i][j]))
        for i in range(p):
            for j in range(n):
                if c[i][j]:
                    self.call("put_c", i, j, float(c[i][j]))
        for i, row in enumerate(d or []):
            for j, v in enumerate(row):
                self.call("put_d", i, j, float(v))

    def weights(self, q, r, put_q="put_q", put_r="put_r"):
        for i, row in enumerate(q):
            for j, v in enumerate(row):
                if v:
                    self.call(put_q, i, j, float(v))
        for i, row in enumerate(r):
            for j, v in enumerate(row):
                if v:
                    self.call(put_r, i, j, float(v))

    def table(self, name, lines, wide):
        return [[self.number(name, i, j) for j in range(wide)] for i in range(lines)]

    def poles(self, which="find_poles"):
        self.call(which)
        return [complex(self.number("pole_x", k), self.number("pole_y", k)) for k in range(self.whole("poles"))]

    def close(self, found, right, delta, what=""):
        for f, g in zip(sum(found, []), sum(right, [])):
            self.assertAlmostEqual(f, g, delta=delta * max(1, abs(g)), msg=what)

    # ---- the books

    def test_double_integrator(self):
        """x'' = u, Q = I, R = 1: K = [1, √3], P = [√3 1; 1 √3], and the loop has -√3/2 ± i/2. The same by hand on paper"""
        self.model([[0, 1], [0, 0]], [[0], [1]])
        self.weights(eye(2), [[1]])
        self.call("lqr")
        self.close(self.table("gain", 1, 2), [[1, math.sqrt(3)]], 1e-13)
        self.close(self.table("riccati", 2, 2), [[math.sqrt(3), 1], [1, math.sqrt(3)]], 1e-13)
        self.assertLess(matched(self.poles("poles_with_gain"), [complex(-math.sqrt(3) / 2, 0.5), complex(-math.sqrt(3) / 2, -0.5)]), 1e-13)
        self.assertTrue(self.yes("is_stable"))
        self.assertEqual(self.poles(), [0, 0])
        self.assertFalse(self.yes("is_stable"))
        self.call("to_discrete", 0.1)                                   # c2d: [1 T; 0 1] and [T^2 / 2; T]
        self.close(self.table("a", 2, 2), [[1, 0.1], [0, 1]], 1e-15)
        self.close(self.table("b", 2, 1), [[0.005], [0.1]], 1e-15)
        self.call("lqr")                                                # dlqr, against the slow way
        self.close(self.table("riccati", 2, 2), dare_by_steps([[1, 0.1], [0, 1]], [[0.005], [0.1]], eye(2), [[1]]), 1e-11)

    def test_cart_and_pendulum(self):
        """The inverted pendulum of the Michigan control tutorials (ctms.engin.umich.edu): M 0.5, m 0.2, b 0.1, I 0.006, l 0.3.
        Their poles 0, -0.1428, -5.6041, 5.5651, and lqr with Q = C'C: K = [-1.0000 -1.6567 18.6854 3.4594], with Q(1,1) = 5000 and Q(3,3) = 100:
        K = [-70.7107 -37.8345 105.5298 20.9238]"""
        big_m, m, b, inertia, g, l = 0.5, 0.2, 0.1, 0.006, 9.8, 0.3
        p = inertia * (big_m + m) + big_m * m * l * l
        a = [[0, 1, 0, 0], [0, -(inertia + m * l * l) * b / p, m * m * g * l * l / p, 0], [0, 0, 0, 1], [0, -m * l * b / p, m * g * l * (big_m + m) / p, 0]]
        bb = [[0], [(inertia + m * l * l) / p], [0], [m * l / p]]
        c = [[1, 0, 0, 0], [0, 0, 1, 0]]
        self.model(a, bb, c)
        self.assertLess(matched(self.poles(), [0, -0.142831635694778, -5.604094125554720, 5.565107579431317]), 1e-12)
        self.call("controllability")
        self.assertEqual(self.whole("rank"), 4)
        self.assertTrue(self.yes("is_controllable"))
        self.call("observability")
        self.assertTrue(self.yes("is_observable"))
        self.weights(mul(turned(c), c), [[1]])
        self.call("lqr")
        self.close(self.table("gain", 1, 4), [[-1.0000, -1.6567, 18.6854, 3.4594]], 1e-4)
        self.call("put_q", 0, 0, 5000.0)
        self.call("put_q", 2, 2, 100.0)
        self.call("lqr")
        k = self.table("gain", 1, 4)
        self.close(k, [[-70.7107, -37.8345, 105.5298, 20.9238]], 1e-5)
        self.assertLess(self.whole("rounds"), 30)
        # the Riccati equation holds: A'P + P A - P B R^-1 B'P + Q = 0
        q = eye(4)
        q[0][0], q[2][2] = 5000.0, 100.0
        q[1][1] = q[3][3] = 0.0
        pp = self.table("riccati", 4, 4)
        left = plus(plus(plus(mul(turned(a), pp), mul(pp, a)), mul(mul(pp, mul(bb, turned(bb))), pp), -1), q)
        self.assertLess(max(abs(v) for row in left for v in row), 1e-9 * 5000)
        # an observer ten times as fast as the loop, as the tutorial does: place(A', C', P)'
        loop = self.poles("poles_with_gain")
        self.call("wanted_poles")
        for z in loop:
            if z.imag >= 0:
                self.call("wanted_pole", 10 * z.real, 10 * z.imag)
        self.call("place_observer")
        self.assertLess(matched(self.poles("poles_with_observer"), [10 * z for z in loop]), 1e-8)
        self.assertLess(matched(self.poles("poles_with_both"), loop + [10 * z for z in loop]), 1e-7)

    def test_riccati_of_any_system(self):
        """lqr of random systems of 2 to 12 states, most of them falling by themselves: the Riccati equation holds, the loop is stable,
        and dlqr of the same, looked at every 0.1 s, is what the slow way gives"""
        luck = random.Random(3)
        for n in range(2, 13):
            a = [[luck.uniform(-1, 1) for _ in range(n)] for _ in range(n)]
            b = [[luck.uniform(-1, 1)] for _ in range(n)]
            self.model(a, b)
            self.weights(eye(n), [[1]])
            self.call("lqr")
            p = self.table("riccati", n, n)
            left = plus(plus(plus(mul(turned(a), p), mul(p, a)), mul(mul(p, mul(b, turned(b))), p), -1), eye(n))
            self.assertLess(max(abs(v) for row in left for v in row), 1e-8 * max(abs(v) for row in p for v in row), n)
            self.assertLess(self.whole("rounds"), 12)
            self.poles("poles_with_gain")
            self.assertTrue(self.yes("is_stable"), n)
            self.call("to_discrete", 0.1)
            ad, bd = self.table("a", n, n), self.table("b", n, 1)
            self.call("lqr")
            self.close(self.table("riccati", n, n), dare_by_steps(ad, bd, eye(n), [[1]]), 1e-9, n)
            self.assertLess(self.whole("rounds"), 16)

    def test_duality(self):
        """kalman of (A, C) with qn and rn is lqr of the mirror (A', C') with Q = qn and R = rn: the same P to the last bit, continuous and discrete.
        And x'P x is a Lyapunov energy of the loop: it only goes down, by x'(Q + K'R K) x each step"""
        luck = random.Random(9)
        for is_discrete in (False, True):
            n, p = 5, 2
            a = [[luck.uniform(-1, 1) * (0.5 if is_discrete else 1) for _ in range(n)] for _ in range(n)]
            c = [[luck.uniform(-1, 1) for _ in range(n)] for _ in range(p)]
            qn = [[(i == j) * luck.uniform(0.1, 2) for j in range(n)] for i in range(n)]
            rn = [[0.5, 0.1], [0.1, 0.3]]
            begin = (lambda n, m, p: self.call("begin_discrete", n, m, p, 0.1)) if is_discrete else (lambda n, m, p: self.call("begin", n, m, p))
            begin(n, 1, p)
            for i in range(n):
                for j in range(n):
                    self.call("put_a", i, j, a[i][j])
            for i in range(p):
                for j in range(n):
                    self.call("put_c", i, j, c[i][j])
            self.weights(qn, rn, "put_qn", "put_rn")
            self.call("kalman")
            by_kalman = self.table("riccati", n, n)
            begin(n, p, 1)
            for i in range(n):
                for j in range(n):
                    self.call("put_a", i, j, a[j][i])
                for j in range(p):
                    self.call("put_b", i, j, c[j][i])
            self.weights(qn, rn)
            self.call("lqr")
            self.assertEqual(self.table("riccati", n, n), by_kalman, is_discrete)
            # the energy: V(x) = x'P x goes down along the loop, by x'(Q + K'R K) x
            pp, k = by_kalman, self.table("gain", p, n)
            bt = turned(c)
            at = [[a[j][i] for j in range(n)] for i in range(n)]
            closed = plus(at, mul(bt, k), -1)
            lost = plus(qn, mul(mul(turned(k), rn), k))
            if is_discrete:
                change = plus(mul(mul(turned(closed), pp), closed), pp, -1)         # V+ - V
            else:
                change = plus(mul(turned(closed), pp), mul(pp, closed))            # V'
            self.close(change, [[-v for v in row] for row in lost], 1e-8, is_discrete)

    def test_ackermann(self):
        """Ogata, Modern Control Engineering, Example 10-1: A = [0 1 0; 0 0 1; -1 -5 -6], poles at -2 ± 4i and -10: K = [199 55 8]"""
        self.model([[0, 1, 0], [0, 0, 1], [-1, -5, -6]], [[0], [0], [1]])
        self.call("wanted_poles")
        self.call("wanted_pole", -2.0, 4.0)
        self.call("wanted_pole", -10.0, 0.0)
        self.call("place")
        self.close(self.table("gain", 1, 3), [[199, 55, 8]], 1e-12)

    def test_place_with_more_inputs(self):
        """Two carts that do not touch, each with its own push. A has the same pole four times, so no single mix of the pushes can reach all of it,
        and K0 comes first. Poles anywhere: eig(A - B K) is where they were wanted. And one cart with the push of the other is not controllable"""
        a = [[0, 1, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1], [0, 0, 0, 0]]
        self.model(a, [[0, 0], [1, 0], [0, 0], [0, 1]], [[1, 0, 0, 0], [0, 0, 1, 0]])
        self.call("controllability")
        self.assertEqual(self.whole("rank"), 4)
        for wanted in ([-1, -2, -3, -4], [complex(-1, 1), complex(-1, -1), complex(-2, 0.5), complex(-2, -0.5)], [-1, -1, -2, -2]):
            self.call("wanted_poles")
            for z in wanted:
                z = complex(z)
                if z.imag >= 0:
                    self.call("wanted_pole", z.real, z.imag)
            self.call("place")
            self.assertLess(matched(self.poles("poles_with_gain"), wanted), 1e-6, wanted)
        self.model(a, [[0], [1], [0], [0]])
        self.call("controllability")
        self.assertEqual(self.whole("rank"), 2)
        self.assertFalse(self.yes("is_controllable"))
        self.call("observability")
        self.assertEqual(self.whole("rank"), 2)

    def test_dc_motor(self):
        """The motor of the Michigan tutorials: J 0.01, b 0.1, K 0.01, R 1, L 0.5. From volts to speed: 2 / (s^2 + 12 s + 20.02), poles -2.0025 and -9.9975"""
        a = [[-10, 1], [-0.02, -2]]
        self.model(a, [[0], [2]])
        self.call("to_transfer", 0, 0)
        self.assertEqual((self.whole("overs"), self.whole("unders")), (1, 3))
        self.close([[self.number("over", 0)], [self.number("under", k) for k in range(3)]], [[2], [1, 12, 20.02]], 1e-14)
        self.assertLess(matched(self.poles(), [-6 + math.sqrt(36 - 20.02), -6 - math.sqrt(36 - 20.02)]), 1e-14)
        self.call("step", 0, 10.0)                                      # a step of 1 V ends at 2 / 20.02 rad/s
        self.assertAlmostEqual(self.number("seen", 1000, 0), 2 / 20.02, delta=1e-6)
        self.call("through_system", 10.0)                               # and packages/system, with its own small steps, says the same
        answer = self.f("system_answer", (I32,), F)
        self.assertLess(max(abs(answer(k) - self.number("seen", k, 0)) for k in range(1001)), 1e-5)

    def test_transfer_functions(self):
        """tf2ss in MATLAB's own form, and back. Random ones with 1 to 12 poles: the same fraction again"""
        self.call("clear_transfer")
        for v in (1, 3):
            self.f("top", (F,))(v)
        for v in (1, 2, 5):
            self.f("low", (F,))(v)
        self.call("from_transfer")
        self.close(self.table("a", 2, 2), [[-2, -5], [1, 0]], 0)
        self.close(self.table("b", 2, 1), [[1], [0]], 0)
        self.close(self.table("c", 1, 2), [[1, 3]], 0)
        self.close(self.table("d", 1, 1), [[0]], 0)
        luck = random.Random(4)
        for n in range(1, 13):
            low = [1.0] + [luck.choice((1, 2, 3, 4)) for _ in range(n)]
            top = [float(luck.choice((1, 2, 3, -1))) for _ in range(luck.randint(1, n + 1))]
            self.call("clear_transfer")
            for v in top:
                self.f("top", (F,))(v)
            for v in low:
                self.f("low", (F,))(v)
            self.call("from_transfer")
            self.call("to_transfer", 0, 0)
            self.assertEqual(self.whole("unders"), n + 1)
            under = [self.number("under", k) for k in range(n + 1)]
            over = [self.number("over", k) for k in range(self.whole("overs"))]
            self.close([under], [low], 1e-12, n)
            self.close([over], [top], 1e-12, n)

    def test_spring(self):
        """A mass on a spring with a damper: x'' + 2 ζ ω x' + ω^2 x = ω^2 u, ω = 3, ζ = 0.2. step() is exact at every point: the book's
        1 - e^(-ζ ω t) (cos(ωd t) + ζ / √(1 - ζ^2) sin(ωd t)). And ode.rk4 with state.rates comes to the same"""
        w, zeta = 3.0, 0.2
        self.model([[0, 1], [-w * w, -2 * zeta * w]], [[0], [w * w]])
        self.call("step", 0, 6.0)
        self.assertEqual(self.whole("taken"), 1000)
        wd = w * math.sqrt(1 - zeta * zeta)
        worst = 0
        for k in range(1001):
            t = 6.0 * k / 1000
            right = 1 - math.exp(-zeta * w * t) * (math.cos(wd * t) + zeta / math.sqrt(1 - zeta * zeta) * math.sin(wd * t))
            worst = max(worst, abs(self.number("seen", k, 0) - right))
        self.assertLess(worst, 1e-13)
        self.assertAlmostEqual(self.f("time", (I32,), F)(1000), 6.0, delta=1e-6)
        self.call("answers_of", 0)
        self.assertAlmostEqual(self.f("answer", (I32,), F)(500), self.number("seen", 500, 0), delta=1e-6)
        self.call("put_u", 0, 1.0)
        self.call("by_ode", 2, 0.001, 6000)
        self.assertAlmostEqual(self.number("ode_y", 0), self.number("path", 1000, 0), delta=1e-10)
        self.assertAlmostEqual(self.number("ode_y", 1), self.number("path", 1000, 1), delta=1e-10)

    def test_step_info(self):
        """stepinfo of the same kind of spring, ω = 2, ζ = 0.5, against the book: overshoot e^(-ζπ/√(1-ζ²)) = 16.3 %, peak at π / ωd, and the rise
        (10 to 90 %) and 2 % settling of the formula, found by halving in Python"""
        w, zeta = 2.0, 0.5
        self.model([[0, 1], [-w * w, -2 * zeta * w]], [[0], [w * w]])
        self.call("step", 0, 20.0)
        wd = w * math.sqrt(1 - zeta * zeta)
        y = lambda t: 1 - math.exp(-zeta * w * t) * (math.cos(wd * t) + zeta / math.sqrt(1 - zeta * zeta) * math.sin(wd * t))

        def first(level, low=0.0, high=1.5):
            for _ in range(60):
                low, high = (low, (low + high) / 2) if y((low + high) / 2) >= level else ((low + high) / 2, high)
            return low
        rise = first(0.9) - first(0.1)
        last_out = max(k * 0.001 for k in range(20000) if abs(y(k * 0.001) - 1) > 0.02)
        info = [self.f("step_info", (I32,), F)(k) for k in range(6)]
        self.assertAlmostEqual(info[0], 100 * math.exp(-zeta * math.pi / math.sqrt(1 - zeta * zeta)), delta=0.01)      # 16.303 %
        self.assertAlmostEqual(info[1], rise, delta=1e-3)                  # a line between samples 0.02 s apart
        self.assertAlmostEqual(info[2], last_out, delta=0.021)                  # one sample of 0.02 s
        self.assertAlmostEqual(info[3], 1 + math.exp(-zeta * math.pi / math.sqrt(1 - zeta * zeta)), delta=1e-4)
        self.assertAlmostEqual(info[4], math.pi / wd, delta=0.011)
        self.assertAlmostEqual(info[5], 1, delta=1e-6)

    def test_closed_loop(self):
        """A mass on a spring, m 1, c 1, k 10, with K = [990.05, 44.62]: A - B K = [0 1; -1000.05 -45.62], N = k + K0 = 1000.05, and the step ends at 1.
        Discrete too: N from (I - (A - B K))^-1"""
        self.model([[0, 1], [-10, -1]], [[0], [1]])
        self.call("put_gain", 0, 0, 990.05)
        self.call("put_gain", 0, 1, 44.62)
        self.call("closed_loop")
        self.close(self.table("a", 2, 2), [[0, 1], [-1000.05, -45.62]], 1e-12)
        self.close(self.table("b", 2, 1), [[0], [1000.05]], 1e-12)
        self.assertAlmostEqual(self.number("reference", 0, 0), 1000.05, delta=1e-9)
        self.close(self.table("gain", 1, 2), [[0, 0]], 0)
        self.call("step", 0, 2.0)
        self.assertAlmostEqual(self.number("seen", 1000, 0), 1, delta=1e-9)
        self.model([[0, 1], [0, 0]], [[0], [1]])                                # the double integrator, discrete, with dlqr
        self.call("to_discrete", 0.1)
        self.weights(eye(2), [[1]])
        self.call("lqr")
        self.call("closed_loop")
        self.call("step", 0, 30.0)
        self.assertAlmostEqual(self.number("seen", self.whole("taken"), 0), 1, delta=1e-9)

    def test_c2d_and_simulate(self):
        """c2d against e^M in Python, for random systems; lsim against the same steps by hand"""
        luck = random.Random(7)
        for n, m in ((1, 1), (3, 2), (5, 1), (8, 4), (12, 3)):
            a = [[luck.uniform(-2, 2) for _ in range(n)] for _ in range(n)]
            b = [[luck.uniform(-1, 1) for _ in range(m)] for _ in range(n)]
            self.model(a, b)
            self.call("to_discrete", 0.05)
            ad, bd = c2d(a, b, 0.05)
            self.close(self.table("a", n, n), ad, 1e-12, n)
            self.close(self.table("b", n, m), bd, 1e-12, n)
            ad, bd = self.table("a", n, n), self.table("b", n, m)
            x = [luck.uniform(-1, 1) for _ in range(n)]
            for i, v in enumerate(x):
                self.call("put_x", i, v)
            self.call("clear_pushes")
            pushes = [[luck.uniform(-1, 1) for _ in range(m)] for _ in range(50)]
            for line in pushes:
                for v in line:
                    self.call("push", v)
            self.call("simulate", 0.0)
            for k, line in enumerate(pushes):
                x = [sum(ad[i][j] * x[j] for j in range(n)) + sum(bd[i][j] * line[j] for j in range(m)) for i in range(n)]
            self.assertEqual(self.whole("taken"), 50)
            big = max(1, max(map(abs, x)))
            self.assertLess(max(abs(self.number("path", 50, i) - x[i]) for i in range(n)), 1e-12 * big, (n, big))
            self.assertAlmostEqual(self.number("seen", 50, 0), x[0], delta=1e-12 * big)

    def test_poles_of_any_table(self):
        """eig of random tables of 1 to 12, some with numbers from 0.01 to 100, against the roots of det(sI - A) in fractions. The sum is the trace"""
        luck = random.Random(11)
        for n in list(range(1, 13)) + [12, 12, 7, 9]:
            spread = luck.random() < 0.4
            a = [[luck.uniform(-1, 1) * (10 ** luck.uniform(-2, 2) if spread else 1) for _ in range(n)] for _ in range(n)]
            self.model(a, [[1]] * n)
            found = self.poles()
            right = roots([float(v) for v in characteristic(a)])
            self.assertLess(matched(found, right), 1e-7, n)
            self.assertAlmostEqual(sum(found).real, sum(a[i][i] for i in range(n)), delta=1e-10 * (1 + sum(abs(a[i][i]) for i in range(n))))
            self.assertAlmostEqual(sum(found).imag, 0, delta=1e-12)
        self.model([[0, 1], [-1, 0]], [[1], [0]])                       # a turn: ±i
        self.assertLess(matched(self.poles(), [1j, -1j]), 1e-15)
        self.model([[2, 1, 0], [0, 2, 1], [0, 0, 2]], [[0], [0], [1]])     # one pole three times
        self.assertLess(matched(self.poles(), [2, 2, 2]), 1e-5)

    def test_kalman(self):
        """A random walk seen with noise: x+ = x + w, y = x + v. The book: P = (q + √(q^2 + 4 q r)) / 2 before the look, M = P / (P + r).
        Continuous, x' = w: P = √(q r), L = √(q / r). And the Kalman gain of the pendulum against the slow way, as the mirror of dlqr"""
        for q, r in ((1.0, 1.0), (0.01, 4.0), (3.0, 0.2)):
            self.model([[0]], [[1]])
            self.call("put_qn", 0, 0, q)
            self.call("put_rn", 0, 0, r)
            self.call("kalman")
            self.assertAlmostEqual(self.number("riccati", 0, 0), math.sqrt(q * r), delta=1e-12)
            self.assertAlmostEqual(self.number("observer", 0, 0), math.sqrt(q / r), delta=1e-12)
            self.call("to_discrete", 1.0)                               # e^0 = 1: the random walk
            self.call("kalman")
            p = (q + math.sqrt(q * q + 4 * q * r)) / 2
            self.assertAlmostEqual(self.number("riccati", 0, 0), p, delta=1e-12 * p)
            self.assertAlmostEqual(self.number("current", 0, 0), p / (p + r), delta=1e-12)
        # the pendulum, looked at 100 times a second, with noise on everything
        a = [[0, 1, 0, 0], [0, -0.1818, 2.6727, 0], [0, 0, 0, 1], [0, -0.4545, 31.1818, 0]]
        bb = [[0], [1.8182], [0], [4.5455]]
        c = [[1, 0, 0, 0], [0, 0, 1, 0]]
        self.model(a, bb, c)
        self.call("to_discrete", 0.01)
        ad, bd = self.table("a", 4, 4), self.table("b", 4, 1)
        qn = [[0.001 * (i == j) * (1 + i) for j in range(4)] for i in range(4)]
        rn = [[0.0001, 0], [0, 0.0004]]
        self.weights(qn, rn, "put_qn", "put_rn")
        self.call("kalman")
        p = dare_by_steps(turned(ad), turned(c), qn, rn)
        self.close(self.table("riccati", 4, 4), p, 1e-9)
        m = mul(mul(p, turned(c)), inverse(plus(mul(mul(c, p), turned(c)), rn)))
        self.close(self.table("current", 4, 2), m, 1e-9)
        self.close(self.table("observer", 4, 2), mul(ad, m), 1e-9)
        self.assertTrue(all(abs(z) < 1 for z in self.poles("poles_with_observer")))
        # dlqr on it, and LQG: the 8 poles are those of the loop and of the filter
        self.weights([[10 * (i == j) for j in range(4)] for i in range(4)], [[1]])
        self.call("lqr")
        self.close(self.table("riccati", 4, 4), dare_by_steps(ad, bd, [[10 * (i == j) for j in range(4)] for i in range(4)], [[1]]), 1e-9)
        loop, seeing = self.poles("poles_with_gain"), self.poles("poles_with_observer")
        self.assertLess(matched(self.poles("poles_with_both"), loop + seeing), 1e-6)
        self.assertTrue(self.yes("is_stable"))

    def test_running_it(self):
        """correct, control and predict, tick after tick, against the same lines in Python: the filter finds a state that it was not told"""
        a = [[1, 0.1], [0, 1]]
        self.model([[0, 1], [0, 0]], [[0], [1]])
        self.call("to_discrete", 0.1)
        self.call("put_qn", 0, 0, 0.0001)
        self.call("put_qn", 1, 1, 0.0001)
        self.call("put_rn", 0, 0, 0.01)
        self.call("kalman")
        self.call("put_q", 0, 0, 1.0)
        self.call("put_q", 1, 1, 1.0)
        self.call("put_r", 0, 0, 1.0)
        self.call("lqr")
        m = self.table("current", 2, 1)
        k = self.table("gain", 1, 2)
        luck = random.Random(2)
        x, guess, u = [1.0, 0.5], [0.0, 0.0], 0.0
        for tick in range(80):
            seen = x[0] + luck.gauss(0, 0.1)
            self.call("measured", 0, seen)
            self.call("correct")
            self.call("control")
            self.call("predict")
            off = seen - guess[0]
            guess = [guess[0] + m[0][0] * off, guess[1] + m[1][0] * off]
            u = -(k[0][0] * guess[0] + k[0][1] * guess[1])
            self.assertAlmostEqual(self.number("u", 0), u, delta=1e-12)
            self.assertAlmostEqual(self.number("estimate", 1), guess[1], delta=1e-12)
            x = [x[0] + 0.1 * x[1] + 0.005 * u, x[1] + 0.1 * u]
            guess = [guess[0] + 0.1 * guess[1] + 0.005 * u, guess[1] + 0.1 * u]
        self.assertLess(abs(x[0]) + abs(x[1]), 0.1)


def number_after(text, words):
    found = re.search(re.escape(words) + r"[^\d-]*(-?[\d.]+)(?:[ \t]+(-?[\d.]+))?", text)
    return [float(v) for v in found.groups() if v is not None]


class Example(unittest.TestCase):
    def test_the_pole_stays_up(self):
        """examples/control: the cart of examples/pole, its model from the compiler's slopes, LQR and Kalman, on the real cart with noisy sensors"""
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "control"
            shutil.copytree(HERE / "examples/control", home, ignore=shutil.ignore_patterns("*.svg"))
            program = play.build_plain(read_files(home), "control", home / "built", home)
            said = subprocess.run([program], cwd=home, capture_output=True, text=True, check=True).stdout
            for name in ("pole.svg", "both.svg", "cart.svg", "push.svg"):
                self.assertTrue((home / name).exists(), name)
        self.assertEqual(number_after(said, "rank of ctrb"), [5])
        self.assertEqual(number_after(said, "rank of obsv, with a sensor on place and lean"), [5])
        self.assertRegex(said, r"all 10 poles in the circle +yes")
        falls = math.sqrt(9.81 / (0.6 * (1.3333333 - 0.2 / 1.2)))       # the book, for a pole of 0.6 m to its middle on a cart of 1 kg: it falls with e^(3.74 t)
        self.assertIn(f"{falls:.4f}", said)
        shove, hand = number_after(said, "most lean from 2 to 8 s, with the shove (rad)")
        self.assertLess(shove, hand)                                    # with noisy sensors it leans less than examples/pole told the truth
        self.assertLess(number_after(said, "most lean on the way to 1 m (rad)")[0], 0.3)
        self.assertAlmostEqual(number_after(said, "where it is at the end (m)")[0], 1, delta=0.05)
        self.assertLess(number_after(said, "the filter, how far off how fast it leans (rad/s)")[0], 0.5)


if __name__ == "__main__":
    unittest.main()
