"""./plexi test quant     examples/quant and packages/finance: Black-Scholes against an independent closed form, the Monte Carlo within 3 standard
errors, the Greeks from the compiler's slopes against the textbook, pathwise delta, the Asian and the barrier, Euler-Maruyama and Milstein with their
strong orders, and the same page, to the last bit, on one core, all cores and the GPU. PLAN 63"""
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
WAYS = {"one core": ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"], "all cores": ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"], "the GPU": ["-DPLEXI_GPU=1"]}
S, K, R, V, T, H, STEPS = 100.0, 100.0, 0.05, 0.2, 1.0, 130.0, 64


def N(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


def n(x):
    return math.exp(-x * x / 2) / math.sqrt(2 * math.pi)


def black_scholes(s, k, r, v, t):
    d1 = (math.log(s / k) + (r + v * v / 2) * t) / (v * math.sqrt(t))
    d2 = d1 - v * math.sqrt(t)
    call = s * N(d1) - k * math.exp(-r * t) * N(d2)
    return call, call - s + k * math.exp(-r * t), d1, d2


def numbers_on(said, name):
    """The numbers on the line with this name, and only numbers after it"""
    line = next(line for line in said.splitlines() if line.startswith(name) and re.match(r"\s+-?\d", line[len(name):]))
    return [float(x) for x in re.findall(r"-?\d+\.\d+", line[len(name):])]


class Quant(unittest.TestCase):
    said = None

    @classmethod
    def setUpClass(cls):
        cls.pages = {}
        ways = WAYS if sys.platform == "darwin" else {k: v for k, v in WAYS.items() if k != "the GPU"}
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            home = folder / "quant"
            shutil.copytree(HERE / "examples/quant", home)
            for way, flags in ways.items():
                program = play.build_plain(read_files(home), "quant", folder / way.replace(" ", "_"), home, flags)
                done = subprocess.run([program], cwd=home, capture_output=True, text=True)
                assert done.returncode == 0, done.stderr
                cls.pages[way] = done.stdout
        cls.said = cls.pages["one core"]

    def test_the_same_bits_everywhere(self):
        """One core, all cores and the GPU: the same page, fingerprints of every row included"""
        for way, page in self.pages.items():
            self.assertEqual(page, self.said, way)
        self.assertEqual(len(re.findall(r"^(call payoffs|put payoffs|pathwise deltas|Asian payoffs|barrier payoffs|SDE errors).*\s-?\d+$", self.said, re.M)), 6)

    def test_closed_form(self):
        call, put, _, _ = black_scholes(S, K, R, V, T)
        self.assertAlmostEqual(numbers_on(self.said, "call price")[0], call, delta=1e-9)
        self.assertAlmostEqual(numbers_on(self.said, "put price")[0], put, delta=1e-9)
        self.assertAlmostEqual(call, 10.4505835722, delta=1e-6)             # Hull's numbers, for r and vol as written
        self.assertLess(abs(numbers_on(self.said, "        difference")[0]), 1e-12)

    def test_monte_carlo_within_three_errors(self):
        call, put, _, _ = black_scholes(S, K, R, V, T)
        for name, exact in (("call", call), ("put", put)):
            mean, error, reference, off = numbers_on(self.said, name)
            self.assertLess(abs(mean - exact), 3 * error, name)
            self.assertLess(error, 0.02)
        self.assertGreater(numbers_on(self.said, "variance reduction of the pairs")[0], 1.5)

    def test_greeks(self):
        """The compiler's slopes agree with the textbook to 1e-9, and the finite differences are close"""
        _, _, d1, d2 = black_scholes(S, K, R, V, T)
        disc = K * math.exp(-R * T)
        book = {"call delta": N(d1), "call gamma": n(d1) / (S * V * math.sqrt(T)), "call vega": S * n(d1) * math.sqrt(T),
                "call rho": T * disc * N(d2), "call theta": -S * n(d1) * V / (2 * math.sqrt(T)) - R * disc * N(d2),
                "put delta": N(d1) - 1, "put gamma": n(d1) / (S * V * math.sqrt(T)), "put vega": S * n(d1) * math.sqrt(T),
                "put rho": -T * disc * N(-d2), "put theta": -S * n(d1) * V / (2 * math.sqrt(T)) + R * disc * N(-d2)}
        for name, right in book.items():
            line = next(line for line in self.said.splitlines() if line.startswith(name + " "))
            slope, textbook, close, gap = [float(x) for x in re.findall(r"-?\d+\.\d+", line)][-4:]
            self.assertAlmostEqual(slope, right, delta=1e-8 * max(1, abs(right)), msg=name)
            self.assertAlmostEqual(textbook, right, delta=1e-8 * max(1, abs(right)), msg=name)
            self.assertAlmostEqual(close, right, delta=1e-5 * max(1, abs(right)), msg=name)

    def test_pathwise(self):
        _, _, d1, _ = black_scholes(S, K, R, V, T)
        for name in ("delta, pathwise (slope)", "delta, bumped S +- 1"):
            mean, error, reference, off = numbers_on(self.said, name)
            self.assertLess(abs(mean - N(d1)), 3 * error + 1e-4, name)    # the bump has a bias of about h^2
        self.assertEqual(numbers_on(self.said, "gamma, pathwise: WRONG")[0], 0.0)
        mean, error, reference, off = numbers_on(self.said, "gamma, pathwise delta bumped")
        self.assertLess(abs(mean - n(d1) / (S * V)), 3 * error + 1e-4)

    def test_exotics(self):
        m = STEPS
        mid = math.log(S) + (R - V * V / 2) * T * (m + 1) / (2 * m)
        spread = V * math.sqrt(T * (m + 1) * (2 * m + 1) / (6 * m * m))
        geometric = math.exp(-R * T) * (math.exp(mid + spread * spread / 2) * N((mid - math.log(K)) / spread + spread) - K * N((mid - math.log(K)) / spread))
        mean, error, reference, off = numbers_on(self.said, "geometric Asian")
        self.assertAlmostEqual(reference, geometric, delta=1e-6)
        self.assertLess(abs(mean - geometric), 3 * error)
        plain = numbers_on(self.said, "Asian, mean price")
        control = numbers_on(self.said, "Asian, geometric as control")
        self.assertLess(abs(plain[0] - control[0]), 3 * plain[1])
        self.assertLess(control[1] * 10, plain[1])                          # a control variate that is worth it
        self.assertGreater(control[0], geometric)                           # the mean is never below the geometric mean
        barrier = numbers_on(self.said, "up-and-out call, H 130 (vs BGK)")
        self.assertLess(abs(barrier[3]), 2.0)                               # within 2% of Broadie, Glasserman and Kou
        self.assertLess(barrier[0], black_scholes(S, K, R, V, T)[0])

    def test_strong_orders(self):
        em, milstein = numbers_on(self.said, "strong order, slope of log error by log dt")
        self.assertAlmostEqual(em, 0.5, delta=0.1)
        self.assertAlmostEqual(milstein, 1.0, delta=0.15)
        rows = [numbers_on(self.said, f"{8 << k:5d}") for k in range(6)]
        for k in range(6):
            self.assertLess(rows[k][2], rows[k][1])                         # Milstein is better at every step


if __name__ == "__main__":
    unittest.main()
