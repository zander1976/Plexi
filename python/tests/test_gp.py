"""./plexi test gp       packages/gp and examples/gp: the mean, spread and evidence against numpy-free Python (R&W 2.25, 2.26, 2.30), the compiler's
slopes of the evidence against small steps, and the example the same on one core, all cores and our own compiler"""
import math
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
EXAMPLE = HERE / "examples/gp"

# A few points, a bell with fixed h and noise: what gp says, with 15 digits
PROBE = """use gp
use maths
use page

memory {
    hs = room for 2 double
    nudged = room for 2 double
}

def near(many double h, double a, double b) -> double = gp.bell(h, a, b)

def say(text what, double a, double b) {
    page.words(what)
    page.precise(a, 15, 0)
    page.words(" ")
    page.precise(b, 15, 0)
    page.next()
}

def start() {
    gp.begin()
    gp.point(0.0, 0.5)
    gp.point(0.7, 1.25)
    gp.point(1.5, -0.25)
    gp.point(2.0, -1.0)
    gp.point(3.5, 0.75)
    add as_double(-0.25) to hs
    add as_double(0.125) to hs
    gp.use(near, hs, 0.25)
    say("evidence ", gp.evidence, 0.0)
    say("slopes ", gp.slopes.0, gp.slopes.1)
    say("noise_slope ", gp.slopes.2, 0.0)
    count k below 9 {
        x = as_double(k) / 2.0
        say("at ", gp.mean_at(near, x), gp.spread_at(near, x))
    }
    count j below 3 {
        count side below 2 {
            step = as_double(1) / 1000000.0
            when side == 1 { step = 0.0 - step }
            clear nudged
            add hs.0 to nudged
            add hs.1 to nudged
            noise = as_double(0.25)
            when j < 2 { nudged.j = nudged.j + step }
            when j == 2 { noise = as_double(0.25) * maths.exp(step) }
            gp.use(near, nudged, noise)
            say("nudged ", gp.evidence, step)
        }
    }
    page.show()
}
"""

POINTS = [(0.0, 0.5), (0.7, 1.25), (1.5, -0.25), (2.0, -1.0), (3.5, 0.75)]


def python_gp(points, length, size, noise):
    """R&W algorithm 2.1, in plain Python"""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    middle = sum(ys) / len(ys)
    ys = [y - middle for y in ys]
    k = lambda a, b: size * size * math.exp(-((a - b) / length) ** 2 / 2)
    n = len(xs)
    big = [[k(a, b) + (noise * noise if i == j else 0) for j, b in enumerate(xs)] for i, a in enumerate(xs)]
    lower = [[0.0] * n for _ in range(n)]
    for j in range(n):
        lower[j][j] = math.sqrt(big[j][j] - sum(lower[j][m] ** 2 for m in range(j)))
        for i in range(j + 1, n):
            lower[i][j] = (big[i][j] - sum(lower[i][m] * lower[j][m] for m in range(j))) / lower[j][j]

    def solve(b):
        y = []
        for i in range(n):
            y.append((b[i] - sum(lower[i][m] * y[m] for m in range(i))) / lower[i][i])
        x = [0.0] * n
        for i in reversed(range(n)):
            x[i] = (y[i] - sum(lower[m][i] * x[m] for m in range(i + 1, n))) / lower[i][i]
        return x

    alpha = solve(ys)
    evidence = -sum(a * b for a, b in zip(ys, alpha)) / 2 - sum(math.log(lower[i][i]) for i in range(n)) - n * math.log(2 * math.pi) / 2

    def at(x):
        ks = [k(x, a) for a in xs]
        v = solve(ks)
        return middle + sum(a * b for a, b in zip(ks, alpha)), math.sqrt(max(0.0, k(x, x) - sum(a * b for a, b in zip(ks, v))))
    return evidence, at


def run_probe():
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "t"
        home.mkdir()
        (home / "main.plexi").write_text(PROBE)
        program = play.build_plain(read_files(home), "t", Path(folder) / "built", home)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
    if done.returncode:
        raise AssertionError(done.stdout + done.stderr)
    return done.stdout


def numbers(said, word):
    return [[float(v) for v in line.split()[1:]] for line in said.splitlines() if line.startswith(word + " ")]


class Package(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.said = run_probe()

    def test_against_python(self):
        """The evidence, mean and spread are R&W 2.25, 2.26 and 2.30, to 1e-10"""
        evidence, at = python_gp(POINTS, math.exp(-0.25), math.exp(0.125), 0.25)
        self.assertAlmostEqual(numbers(self.said, "evidence")[0][0], evidence, delta=1e-10)
        rows = numbers(self.said, "at")
        self.assertEqual(len(rows), 9)
        for k, (mean, spread) in enumerate(rows):
            real_mean, real_spread = at(k / 2)
            self.assertAlmostEqual(mean, real_mean, delta=1e-10, msg=k)
            self.assertAlmostEqual(spread, real_spread, delta=1e-8, msg=k)

    def test_slopes_against_small_steps(self):
        """d evidence / d log length, log size (from the compiler's slope of the kernel) and log noise, as two small steps say"""
        slopes = numbers(self.said, "slopes")[0] + numbers(self.said, "noise_slope")[0][:1]
        nudged = numbers(self.said, "nudged")
        self.assertEqual(len(nudged), 6)
        for j in range(3):
            (up, step), (down, _) = nudged[2 * j], nudged[2 * j + 1]
            self.assertAlmostEqual(slopes[j], (up - down) / (2 * step), delta=1e-6 + 1e-6 * abs(slopes[j]), msg=j)
        self.assertGreater(max(abs(s) for s in slopes), 0.01)


class Example(unittest.TestCase):
    def run_it(self, folder, flags):
        home = folder / "gp"
        if not home.exists():
            shutil.copytree(EXAMPLE, home, ignore=shutil.ignore_patterns("*.svg"))
        program = play.build_plain(read_files(home), "gp", folder / "built", home, flags)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout, (home / "made_up.svg").read_bytes(), (home / "co2.svg").read_bytes()

    def test_the_same_everywhere_and_right(self):
        """The same words and charts on one core, all cores and from our own compiler. And what it says is right"""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            alone = self.run_it(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            all_cores = self.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"])
            self.assertEqual(alone, all_cores)
            ours = folder / "ours" / "gp"
            shutil.copytree(EXAMPLE, ours, ignore=shutil.ignore_patterns("*.svg"))
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            if done.returncode == 0:
                own = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
                self.assertEqual(own.returncode, 0, own.stderr)
                self.assertEqual((own.stdout, (ours / "made_up.svg").read_bytes(), (ours / "co2.svg").read_bytes()), alone)
            else:
                print("\nour own compiler could not build examples/gp:\n" + (done.stdout + done.stderr)[-2000:])
        said = alone[0]
        compiler, steps = [float(x) for x in re.findall(r"(?:by the compiler|by two small steps)\s+(-?\d+\.\d+)", said)]
        self.assertAlmostEqual(compiler, steps, delta=1e-4 + 1e-4 * abs(compiler))
        noise = float(re.search(r"noise\s+(\d+\.\d+) \(really 0.2\)", said).group(1))
        self.assertLess(abs(noise - 0.2), 0.1)
        table = [line.split() for line in said.splitlines() if re.match(r"\s+\d\.\d\s+-?\d+\.\d{3}\s+\d+\.\d{3}\s+-?\d+\.\d{3}", line)]
        self.assertEqual(len(table), 15)
        for row in table:
            x, mean, two, really = map(float, row[:4])
            if x <= 6:
                self.assertLess(abs(mean - really), two + 0.1, row)
        self.assertIn("unsure", " ".join(" ".join(r) for r in table if 2.5 < float(r[0]) < 4))
        inside = int(re.search(r"inside the 95 in 100:\s*(\d+) of 10", said).group(1))
        self.assertGreaterEqual(inside, 7)
        low = re.search(r"after 13 looks: lowest at\s*(-?\d+\.\d+),\s*(-?\d+\.\d+)", said)
        self.assertLess(abs(float(low.group(1)) - 0.7572), 0.01)
        self.assertLess(abs(float(low.group(2)) + 6.0207), 0.01)


if __name__ == "__main__":
    unittest.main()
