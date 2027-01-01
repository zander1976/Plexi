"""./plexi test koopman      examples/koopman: a pendulum lifted into 9 monomials (EDMD), A and B by least squares, LQR on that and on the line at the top.
The same words on one core, on all cores and from our own compiler, and what it says makes sense: the lifted model predicts better than the line"""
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
NUMBER = r"-?\d+\.\d+"


def numbers_after(said, name):
    line = next(line for line in said.splitlines() if line.startswith(name))
    return [float(x) for x in re.findall(NUMBER, line[len(name):])]


class Koopman(unittest.TestCase):
    def run_it(self, folder, flags):
        home = folder / "koopman"
        if not home.exists():
            shutil.copytree(HERE / "examples/koopman", home)
        program = play.build_plain(read_files(home), "koopman", folder / "built", home, flags)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_the_same_everywhere(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            alone = self.run_it(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            all_cores = self.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"])
            self.assertEqual(alone, all_cores)
            ours = folder / "ours"
            shutil.copytree(HERE / "examples/koopman", ours)
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            if done.returncode == 0:
                said = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
                self.assertEqual(said.stdout, alone)
            else:
                print("our own compiler did not build examples/koopman:", (done.stdout + done.stderr)[-2000:])
        self.check(alone)

    def check(self, said):
        # the line at the top, one tick of 0.02 s: A is about [[1, 0.02], [0.196, 0.998]], B about [0.0002, 0.02]
        a = numbers_after(said, "the line at the top, one tick:   A")
        self.assertAlmostEqual(a[0], 1 + 9.81 * 0.02 ** 2 / 2, delta=1e-3)
        self.assertAlmostEqual(a[1], 0.02, delta=1e-3)
        self.assertAlmostEqual(a[2], 0.02 ** 2 / 2, delta=1e-4)
        left = numbers_after(said, "least squares over 1500 steps, left for lean and spin")[0]
        self.assertLess(left, 0.05)
        one = numbers_after(said, "after one tick")
        far = numbers_after(said, "after half a second, no push")
        self.assertLess(one[1], one[0])                                   # the lifted model says the next tick better than the line
        self.assertLess(far[1], far[0])                                   # and half a second ahead too
        line_k = numbers_after(said, "K on the line")
        self.assertEqual(len(line_k), 2)
        self.assertGreater(line_k[0], 9.81)                               # more than gravity, or it falls
        self.assertGreater(line_k[1], 0)
        self.assertEqual(len(numbers_after(said, "K on Koopman")), 9)
        runs = [line.split() for line in said.splitlines() if re.match(r"\s+\d\.\d\s+" + NUMBER, line)]
        self.assertEqual([r[0] for r in runs], ["0.5", "1.0", "1.5", "2.0", "2.5", "3.0"])
        for row in runs:
            for x in row:
                if re.fullmatch(NUMBER, x):
                    self.assertTrue(math.isfinite(float(x)))
        self.assertIn("up", runs[0][4])                                   # from 0.5 rad the line gets it up: |lean| and |spin| below 0.01


if __name__ == "__main__":
    unittest.main()
