"""./plexi test lagrange     examples/lagrange: Newton on (x, lambda) with the compiler's slopes of slopes, the box, a portfolio against Python's own
KKT solve, a hanging chain against cosh, and an augmented Lagrangian against Newton. The same words on one core, all cores and our own compiler"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
EXAMPLE = HERE / "examples/lagrange"

MU = [0.05, 0.08, 0.12, 0.15]
SPREAD = [0.10, 0.15, 0.22, 0.30]
GOES = [[1, 0.3, 0.2, 0.1], [0.3, 1, 0.5, 0.3], [0.2, 0.5, 1, 0.6], [0.1, 0.3, 0.6, 1]]
RISK = [[GOES[i][j] * SPREAD[i] * SPREAD[j] for j in range(4)] for i in range(4)]


def solve(a, b):
    n = len(a)
    t = [list(row) + [b[i]] for i, row in enumerate(a)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(t[r][i]))
        t[i], t[p] = t[p], t[i]
        t[i] = [v / t[i][i] for v in t[i]]
        for r in range(n):
            if r != i:
                t[r] = [x - t[r][i] * y for x, y in zip(t[r], t[i])]
    return [t[i][n] for i in range(n)]


def portfolio(r, held=False):
    """The KKT system of min w'Sw with mu'w = r, 1'w = 1 (and w.0 = 0): it is linear, so one solve. (w, lambda of return, of budget, of w.0)"""
    n = 7 if held else 6
    k = [[0.0] * n for _ in range(n)]
    for i in range(4):
        for j in range(4):
            k[i][j] = 2 * RISK[i][j]
        k[i][4], k[i][5] = -MU[i], -1
        k[4][i], k[5][i] = MU[i], 1
    if held:
        k[0][6], k[6][0] = -1, 1
    return solve(k, [0, 0, 0, 0, r, 1] + [0] * (n - 6))


class Lagrange(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            cls.alone = cls.run_it(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            cls.all_cores = cls.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"])
            ours = folder / "ours"
            shutil.copytree(EXAMPLE, ours)
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            cls.ours = (done.returncode, done.stdout + done.stderr,
                        subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True).stdout if done.returncode == 0 else None)

    @staticmethod
    def run_it(folder, flags):
        program = play.build_plain(read_files(EXAMPLE), "lagrange", folder / "built", EXAMPLE, flags)
        done = subprocess.run([program], cwd=EXAMPLE, capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        return done.stdout

    def numbers(self, start):
        line = next(line for line in self.alone.splitlines() if line.startswith(start))
        return [float(x) for x in re.findall(r"-?\d+\.\d+", line[len(start):])]

    def test_the_same_everywhere(self):
        """One core, all cores and our own compiler say the same, to the last digit"""
        self.assertEqual(self.alone, self.all_cores)
        code, said, out = self.ours
        self.assertEqual(code, 0, said)
        self.assertEqual(out, self.alone)

    def test_box(self):
        """The cube of side 2 from 24, and lambda = dV/dS = side / 4 = 0.5"""
        self.assertEqual(self.numbers("sides"), [2.0])
        self.assertEqual(self.numbers("volume"), [8.0])
        self.assertEqual(self.numbers("lambda of the card"), [0.5])

    def test_portfolio(self):
        """The same as the KKT solve in Python, and lambda of the return is the slope of the variance along the frontier"""
        right = portfolio(0.10)
        for i in range(4):
            self.assertAlmostEqual(self.numbers(f"how much of {i + 1}")[0], right[i], delta=1e-8)
        self.assertAlmostEqual(self.numbers("lambda of the return")[0], right[4], delta=1e-8)
        self.assertAlmostEqual(self.numbers("lambda of the budget")[0], right[5], delta=1e-8)
        frontier = [[float(x) for x in line.split()] for line in self.alone.splitlines() if re.match(r"\s+0\.\d\d\s+\d\.\d{9}\s+-?\d\.\d{9}\s+\d\.\d{9}$", line)]
        self.assertEqual([round(row[0], 2) for row in frontier], [0.06, 0.08, 0.10, 0.12, 0.14])
        for k in range(1, 4):
            slope = (frontier[k + 1][1] - frontier[k - 1][1]) / 0.04          # the variance is a parabola in r, so this is exact
            self.assertAlmostEqual(frontier[k][2], slope, delta=1e-6)

    def test_chain(self):
        """Off cosh by less each time, about 4 times less for twice the links. The sideways pull is the same in every link and close to a"""
        rows = [[float(x) for x in line.split()] for line in self.alone.splitlines() if re.match(r"\s+(8|16|32)\s+\d\.\d{9}", line)]
        self.assertEqual([int(row[0]) for row in rows], [8, 16, 32])
        for row in rows:
            links, off, least, most, a, top, bottom, rounds = row
            self.assertAlmostEqual(least, most, delta=1e-9)
            self.assertLess(abs(least - a), 0.01)
            self.assertGreater(top, bottom)
            self.assertLess(rounds, 30)
        for a, b in zip(rows, rows[1:]):
            self.assertGreater(a[1] / b[1], 3)
        self.assertLess(rows[-1][1], 0.001)

    def test_augmented_lagrangian(self):
        """No selling short: the same as Newton with the first held at 0, and Python's solve. Only the first limit presses"""
        right = portfolio(0.13, held=True)
        lines = [line for line in self.alone.splitlines()]
        at = next(i for i, line in enumerate(lines) if line.startswith("4."))
        part = "\n".join(lines[at:])
        get = lambda start: [float(x) for x in re.findall(r"-?\d+\.\d+", next(l for l in part.splitlines() if l.startswith(start))[len(start):])]
        for i in range(4):
            augmented, held = get(f"how much of {i + 1}")
            self.assertAlmostEqual(held, right[i], delta=1e-8)
            self.assertAlmostEqual(augmented, held, delta=1e-6)
        for name, k in (("lambda of the return", 4), ("lambda of the budget", 5)):
            augmented, held = get(name)
            self.assertAlmostEqual(held, right[k], delta=1e-8)
            self.assertAlmostEqual(augmented, held, delta=1e-5)
        augmented, held = get("lambda of w >= 0, of 1")
        self.assertAlmostEqual(held, right[6], delta=1e-8)
        self.assertAlmostEqual(augmented, held, delta=1e-6)
        self.assertGreater(held, 0)
        for i in range(2, 5):
            self.assertEqual(get(f"lambda of w >= 0, of {i}"), [0.0])


if __name__ == "__main__":
    unittest.main()
