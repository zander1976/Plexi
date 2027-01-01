"""./plexi test elements     examples/elements: finite elements for a rod in heat (error as h^2), a cantilever (PL^3/3EI), and a plate with a hole
(about 3 at the hole). The same words on one core, all cores and our own compiler"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
EXAMPLE = HERE / "examples/elements"


def rows(said, word):
    """The numbers of each line that begins with word; a word among them (yes, no) is left out"""
    number = re.compile(r"-?\d+(\.\d+)?$")
    return [[float(v) for v in line.split()[1:] if number.match(v)] for line in said.splitlines() if line.startswith(word + " ")]


class Elements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.said = cls.run_it(Path(cls.folder.name) / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    @staticmethod
    def run_it(folder, flags):
        home = folder / "elements"
        shutil.copytree(EXAMPLE, home)
        program = play.build_plain(read_files(home), "elements", folder / "built", home, flags)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        if done.returncode:
            raise AssertionError(done.stdout + done.stderr)
        return done.stdout

    def test_rod(self):
        """8 rods, 4 to 512 elements: exact on the nodes, the mean error falls as h^2 and that of the slope as h"""
        table = rows(self.said, "rod")
        self.assertEqual([int(r[0]) for r in table], [4, 8, 16, 32, 64, 128, 256, 512])
        for r in table:
            self.assertLess(r[2], 1e-8, r)
        for r in table[1:]:
            self.assertAlmostEqual(r[4], 2.0, delta=0.05, msg=r)              # mean off
            self.assertAlmostEqual(r[6], 1.0, delta=0.05, msg=r)              # slope off
        self.assertLess(table[-1][3], table[0][3] / 10000)

    def test_cantilever(self):
        """PL^3/3EI = 30.476190 mm from one element on; under q the tip is qL^4/8EI, and between the nodes the error falls as h^4"""
        self.assertIn("PL^3/3EI = 30.476190 mm", self.said)
        self.assertIn("qL^4/8EI = 11.428571 mm", self.said)
        table = rows(self.said, "beam")
        self.assertEqual([int(r[0]) for r in table], [1, 2, 4, 8, 16])
        for r in table:
            self.assertAlmostEqual(r[1], 30.476190476, delta=1e-7, msg=r)
            self.assertLess(abs(r[2]), 1e-8, r)
            self.assertAlmostEqual(r[3], 11.428571429, delta=1e-7, msg=r)
            self.assertLess(abs(r[4]), 1e-8, r)
        for r in table[1:4]:
            self.assertAlmostEqual(r[6], 4.0, delta=0.1, msg=r)

    def test_plate_with_a_hole(self):
        """The stress at the hole rises to about 3 times the pull as the triangles get smaller (above 2.5 from 16 around on), and the finest is within 3% of Howland there"""
        table = rows(self.said, "plate")
        self.assertEqual([int(r[0]) for r in table], [8, 16, 32, 64])
        concentrations = [r[4] for r in table]
        for before, c in zip(concentrations, concentrations[1:]):
            self.assertGreater(c, before)                                  # it rises as the triangles get smaller
        for c in concentrations[1:]:                                       # 8 around is too coarse: triangles of a constant stress miss the peak
            self.assertGreater(c, 2.5)
        for c in concentrations:
            self.assertLess(c, 3.3)
        self.assertLess(abs(concentrations[-1] - 3.02), abs(concentrations[0] - 3.02) + 1e-9)
        self.assertAlmostEqual(concentrations[-1], 3.02, delta=0.08)
        self.assertNotIn(" no\n", self.said)
        along = rows(self.said, "along")
        self.assertGreater(len(along), 4)
        self.assertAlmostEqual(along[0][1], along[0][2], delta=0.1)          # next to the hole: as Kirsch
        for r in along:
            self.assertAlmostEqual(r[1], r[2], delta=0.15, msg=r)

    def test_the_same_everywhere(self):
        """All cores, and our own compiler, say the same, to the last digit"""
        folder = Path(self.folder.name)
        self.assertEqual(self.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"]), self.said)
        ours = folder / "ours"
        shutil.copytree(EXAMPLE, ours)
        done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        own = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
        self.assertEqual(own.returncode, 0, own.stderr)
        self.assertEqual(own.stdout, self.said)


if __name__ == "__main__":
    unittest.main()
