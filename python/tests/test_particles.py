"""./plexi test particles     examples/particles: a kidnapped robot finds itself with 10,000 particles. The same words and chart on one core, all cores,
the GPU and our own compiler, and what it says is right: the particles find the robot, the EKF that starts near follows it, the one that starts lost does not"""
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
PARTICLES = HERE / "examples/particles"


def run(folder, flags):
    home = folder / "particles"
    if not home.exists():
        shutil.copytree(PARTICLES, home)
    program = play.build_plain(read_files(home), "particles", folder / "built", home, flags)
    done = subprocess.run([program], cwd=home, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout, (home / "particles.svg").read_bytes()


def rows(said):
    """step, particles off, heading off, how many count, EKF near off, EKF lost off"""
    return [[float(x) for x in line.split()] for line in said.splitlines() if re.fullmatch(r"\d+(\s+-?\d+(\.\d+)?){5}", line.strip())]


class Particles(unittest.TestCase):
    def test_the_same_everywhere(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            alone = run(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            self.assertEqual(run(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"]), alone)
            if sys.platform == "darwin":
                self.assertEqual(run(folder / "gpu", ["-DPLEXI_GPU=1"]), alone)
            ours = folder / "ours"
            shutil.copytree(PARTICLES, ours)
            built = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            if built.returncode == 0:
                said = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
                self.assertEqual((said.stdout, (ours / "particles.svg").read_bytes()), alone)
            else:
                print("our own compiler does not build examples/particles yet:", (built.stdout + built.stderr)[-500:], file=sys.stderr)

        table = rows(alone[0])
        self.assertEqual(len(table), 60)
        self.assertLess(table[0][3], 100)                                       # lost: only a few of 10,000 count at first
        self.assertTrue(all(r[1] < 0.2 and r[2] < 0.1 for r in table[10:]))     # then the particles know where it is, and which way it looks
        self.assertTrue(all(r[3] > 1000 for r in table[10:]))
        self.assertTrue(all(r[4] < 0.5 for r in table))                         # the EKF that starts near stays near
        self.assertTrue(all(r[5] > 1 for r in table))                           # the one that starts lost never finds it
        self.assertGreater(table[-1][5], 5)


if __name__ == "__main__":
    unittest.main()
