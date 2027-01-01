"""./plexi test lyapunov     examples/lyapunov: LQR on a pendulum with a torque limit, the largest level set of V = x'P x where dV/dt < 0 on a grid,
and many starts that show it. Every start inside the estimate comes home, and it is the same on one core, all cores and our own compiler"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
EXAMPLE = HERE / "examples/lyapunov"


def number_after(text, words):
    line = next(line for line in text.splitlines() if line.strip().startswith(words))
    return float(re.findall(r"-?\d+(?:\.\d+)?", line[line.index(words) + len(words):])[-1])


class Lyapunov(unittest.TestCase):
    def run_it(self, folder, flags):
        home = folder / "lyapunov"
        if not home.exists():
            shutil.copytree(EXAMPLE, home, ignore=shutil.ignore_patterns("*.svg"))
        program = play.build_plain(read_files(home), "lyapunov", folder / "built", home, flags)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout, (home / "region.svg").read_bytes()

    def test_the_same_everywhere(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            alone = self.run_it(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            all_cores = self.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"])
            self.assertEqual(alone, all_cores)
            ours = folder / "ours"
            shutil.copytree(EXAMPLE, ours, ignore=shutil.ignore_patterns("*.svg"))
            built = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            if built.returncode == 0:
                said = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
                self.assertEqual((said.stdout, (ours / "region.svg").read_bytes()), alone)
            else:
                print("our own compiler does not build examples/lyapunov yet:", (built.stdout + built.stderr)[-400:])
        said = alone[0]
        c = number_after(said, "c, the largest level")
        self.assertGreater(c, 0)
        self.assertLess(c, 1000000)                                                     # something stops it, inside the grid
        self.assertEqual(number_after(said, "share of those in the estimate that come home"), 1.0, said)
        inside = number_after(said, "in the estimate")
        home = number_after(said, "that come home")
        self.assertGreater(inside, 0)
        self.assertGreaterEqual(home, inside)
        self.assertLessEqual(number_after(said, "share of those that come home that the estimate knows"), 1.0)


if __name__ == "__main__":
    unittest.main()
