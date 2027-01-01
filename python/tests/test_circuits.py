"""examples/circuits: an RC charge, RLC ringing, a Bode plot from a state-space model and Heaviside's step two ways. The same words and charts on one core,
on all cores and from our own compiler, and what they say is what the books say"""
import math
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files
from package import HERE

CHARTS = ("bode.svg", "phase.svg", "step.svg")


class Circuits(unittest.TestCase):
    def run_it(self, folder, flags):
        home = folder / "circuits"
        if not home.exists():
            shutil.copytree(HERE / "examples/circuits", home)
        program = play.build_plain(read_files(home), "circuits", folder / "built", home, flags)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout, tuple((home / name).read_bytes() for name in CHARTS)

    def test_the_same_everywhere(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            alone = self.run_it(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            all_cores = self.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"])
            self.assertEqual(alone, all_cores)
            ours = folder / "ours"
            shutil.copytree(HERE / "examples/circuits", ours)
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            said = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
            self.assertEqual((said.stdout, tuple((ours / name).read_bytes() for name in CHARTS)), alone)
        self.check_the_physics(alone[0])

    def check_the_physics(self, said):
        lines = said.splitlines()
        # 1. RC: within 20 uV of E (1 - e^(-t/RC)), and 63.2 % at t = RC
        rc = [[float(x) for x in re.findall(r"-?\d+\.\d+", line)] for line in lines if re.match(r"\s+\d+ ms\s+\d\.\d{6} V\s+\d\.\d{6} V", line)]
        self.assertEqual(len(rc), 4)
        for ms, (stepped, book, _) in zip((100, 200, 300, 500), rc):
            self.assertAlmostEqual(book, 5 * (1 - math.exp(-ms / 100)), delta=1e-6)
            self.assertAlmostEqual(stepped, book, delta=2e-5)
        self.assertAlmostEqual(rc[0][0], 3.1606, delta=1e-4)              # 63.2 % at t = RC
        worst = float(re.search(r"at most off by (\d+\.\d+) uV", said).group(1))
        self.assertLess(worst, 20)
        # 2. RLC: the first top and how far over, read off the run, agree with the book's formulas
        ringing = [line for line in lines if re.match(r"\s+\d+ ohm\s*\d\.\d{3}\s+\d+\.\d Hz", line)]
        self.assertEqual(len(ringing), 3)
        for line in ringing:
            numbers = [float(x) for x in re.findall(r"\d+\.\d+", line)]
            zeta, hz, top, top_book, over, over_book = numbers
            self.assertAlmostEqual(hz, 1591.549 * math.sqrt(1 - zeta ** 2), delta=0.1)
            self.assertAlmostEqual(top, top_book, delta=0.0015)             # one tick is 1 us
            self.assertAlmostEqual(over, over_book, delta=0.05)
            self.assertAlmostEqual(over_book, 100 * math.exp(-math.pi * zeta / math.sqrt(1 - zeta ** 2)), delta=0.01)
        self.assertIn("does not ring", said)
        # 3. The Bode plot of the Butterworth: -3.01 dB and -90 deg at f0, flat low, -40 dB a decade high
        bode = {float(f): (float(db), float(deg)) for f, db, deg in re.findall(r"^\s+(\d+(?:\.\d)?) Hz\s*(-?\d+\.\d\d) dB\s+(-?\d+\.\d) deg", said, re.M)}
        self.assertAlmostEqual(bode[1591.5][0], -3.01, delta=0.01)
        self.assertAlmostEqual(bode[1591.5][1], -90.0, delta=0.1)
        self.assertAlmostEqual(bode[10][0], 0, delta=0.01)
        self.assertAlmostEqual(bode[1000000][0] - bode[100000][0], -40, delta=0.05)
        for f, (db, deg) in bode.items():
            w = f / 1591.549
            self.assertAlmostEqual(db, -10 * math.log10(1 + w ** 4), delta=0.01)
        # 4. Heaviside's step two ways: the ODE in floats within 0.1 mV of the expansion theorem, rk4 in doubles within 10 nV
        steps = [line for line in lines if re.search(r"uV\s+\d+\.\d{4} nV$", line)]
        self.assertEqual(len(steps), 4)
        for line in steps:
            floats, doubles = (float(x) for x in re.findall(r"(\d+\.\d+) [un]V", line))
            self.assertLess(floats, 100)
            self.assertLess(doubles, 10)


if __name__ == "__main__":
    unittest.main()
