"""./plexi test equilibrium     examples/equilibrium: learning without the way back (PLAN 47). Equilibrium propagation learns XOR and two moons, the same net by
the compiler's slopes is compared, and the words are the same on one core, on all cores and from our own compiler"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
EXAMPLE = HERE / "examples/equilibrium"
LINE = re.compile(r"(\w+) by (settling|slopes): right (\d+) of (\d+) learned, (\d+) of (\d+) asked; mistake ([\d.]+); there after (-?\d+) steps")


def run(flags=()):
    with tempfile.TemporaryDirectory() as folder:
        program = play.build_plain(read_files(EXAMPLE), "equilibrium", Path(folder) / "built", EXAMPLE, [*flags])
        done = subprocess.run([program], cwd=folder, capture_output=True, text=True)
    if done.returncode:
        raise AssertionError(done.stdout + done.stderr)
    return done.stdout


def results(said):
    """{(set, way): (right learned, of, right asked, of, mistake, steps)}"""
    found = {}
    for line in said.splitlines():
        m = LINE.fullmatch(line.strip())
        if m:
            found[m.group(1), m.group(2)] = tuple(int(v) for v in m.groups()[2:6]) + (float(m.group(7)), int(m.group(8)))
    return found


class Equilibrium(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.alone = run(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"])
        cls.found = results(cls.alone)

    def test_all_four_said(self):
        self.assertEqual(set(self.found), {(s, w) for s in ("xor", "moons") for w in ("settling", "slopes")}, self.alone)

    def test_settling_learns_xor(self):
        """No way back: settle, nudge by +beta and -beta, and each weight changes by its own two ends. All four corners right"""
        learned, of, asked, _, mistake, steps = self.found["xor", "settling"]
        self.assertEqual((learned, asked), (4, 4))
        self.assertLess(mistake, 0.05)
        self.assertGreater(steps, 0)

    def test_settling_learns_the_moons(self):
        """The hook of the two moons: nearly all of the 200 it never learned from"""
        learned, _, asked, _, _, steps = self.found["moons", "settling"]
        self.assertGreaterEqual(learned, 190)
        self.assertGreaterEqual(asked, 190)
        self.assertGreater(steps, 0)

    def test_slopes_learn_too(self):
        """The same net, forward, by d mistake / d w.is after think(): what settling is compared with"""
        for name, least in (("xor", 4), ("moons", 190)):
            learned, _, asked, _, _, _ = self.found[name, "slopes"]
            self.assertGreaterEqual(learned, least, name)

    def test_the_same_on_all_cores(self):
        self.assertEqual(run(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=1"]), self.alone)

    def test_both_compilers(self):
        """Built by selfhost/build.sh alone, it says the same, to the last digit"""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            ours = folder / "ours" / "equilibrium"
            shutil.copytree(EXAMPLE, ours)
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            own = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
            self.assertEqual(own.returncode, 0, own.stderr)
            self.assertEqual(own.stdout, self.alone)


if __name__ == "__main__":
    unittest.main()
