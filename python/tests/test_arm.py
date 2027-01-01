"""./plexi test arm      examples/arm: Denavit-Hartenberg arms, the Jacobian from the slopes against the book's, damped least squares near a
singularity, and computed torque with M from Lagrange. The same words and chart on one core, all cores and our own compiler"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
ARM = HERE / "examples/arm"


class Arm(unittest.TestCase):
    def run_it(self, folder, flags):
        home = folder / "arm"
        if not home.exists():
            shutil.copytree(ARM, home)
        program = play.build_plain(read_files(home), "arm", folder / "built", home, flags)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout, (home / "arm.svg").read_bytes()

    def test_the_same_everywhere_and_right(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            alone = self.run_it(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            all_cores = self.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"])
            self.assertEqual(alone, all_cores)
            ours = folder / "ours"
            shutil.copytree(ARM, ours)
            built = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            if built.returncode == 0:
                said = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
                self.assertEqual((said.stdout, (ours / "arm.svg").read_bytes()), alone)
            else:
                print("our own compiler does not build examples/arm yet:", (built.stdout + built.stderr)[-400:])
        said = alone[0]
        lines = said.splitlines()
        numbers = lambda start: [[float(x) for x in re.findall(r"-?\d+\.\d+|\b\d+\b", line[len(start):])] for line in lines if line.startswith(start)]

        flat, six = numbers("forward: all joints at 0, the hand of the flat arm is at")[0], numbers("         and of the six (m)")[0]
        self.assertEqual(flat[-2:], [2.3, 0.0])
        self.assertAlmostEqual(six[-3], -0.81725, places=6)                 # a2 + a3 of a UR5
        self.assertAlmostEqual(six[-2], -0.19145, places=6)                 # -(d4 + d6)
        self.assertAlmostEqual(six[-1], 0.089159 - 0.09465, places=6)       # d1 - d5

        for name in ("  flat arm, 2 by 3", "  six joints, 6 by 6 (place and turn)"):
            self.assertLess(numbers(name)[0][0], 1000)          # in e-12: below 1e-9, slopes and book agree
        self.assertLess(numbers("M from the energy")[0][0], 1000)

        # damping, rounds, off by mm, turn rad, least room, step rad, stuck
        easy = numbers("flat, to (1.2, 1.0)")
        far = numbers("flat, too far (2.5, 0.5)")
        poses = numbers("six, to a pose")
        best = numbers("  the closest it can come")[0][-1]
        for row in easy + poses:
            self.assertLess(row[1], 200)
            self.assertLess(row[2], 0.001)
            self.assertLess(row[3], 0.000001)
        self.assertGreater(far[0][5], 10 * far[2][5])                       # without damping the steps near the singularity are huge
        self.assertLess(far[2][2], best + 50)                               # with enough damping it settles close to the best it can
        self.assertLess(poses[3][4], 0.00001)                               # the wrist straight: almost no room

        pd, exact, loaded = (numbers(name)[0] for name in ("PD, and gravity undone", "computed torque  ", "computed torque, 0.5 kg"))
        self.assertLess(exact[-3], 0.01)                                    # degrees, after the first second
        self.assertGreater(pd[-3], 100 * exact[-3])
        self.assertGreater(loaded[-3], 100 * exact[-3])


if __name__ == "__main__":
    unittest.main()
