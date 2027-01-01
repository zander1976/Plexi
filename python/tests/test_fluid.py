"""./plexi test fluid     examples/fluid: a lattice gas keeps its particles and momentum, and lattice Boltzmann past a post makes von Karman's
street, with a Strouhal number near 0.2. The same bits on one core, all cores, the GPU, and by our own compiler. A small channel, so it is quick"""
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
FLUID = HERE / "examples/fluid"

# Half the size: a post of 10 in a channel of 50, Reynolds 100 still (relax 1 / 0.53)
SMALL = {
    "flow": [("constant wide   = 400", "constant wide   = 200"), ("constant high   = 100", "constant high   = 50"),
             ("constant across = 20", "constant across = 10"), ("constant at_x   = 80", "constant at_x   = 40")],
    "main": [("constant steps     = 24000", "constant steps     = 12000")],
}


def small_copy(folder):
    home = Path(folder) / "fluid"
    shutil.copytree(FLUID, home, ignore=shutil.ignore_patterns("build"))
    for name, changes in SMALL.items():
        path = home / f"{name}.plexi"
        text = path.read_text()
        for old, new in changes:
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        path.write_text(text)
    (home / "build").mkdir()
    return home


def without_time(said):
    return "\n".join(line for line in said.splitlines() if not line.startswith("took "))


def run(flags=()):
    with tempfile.TemporaryDirectory() as folder:
        home = small_copy(folder)
        program = play.build_plain(read_files(home), "fluid", Path(folder) / "built", home, [*flags])
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        assert done.returncode == 0, done.stdout + done.stderr
        return done.stdout, (home / "build/vorticity.pgm").read_bytes()


class Fluid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.said, cls.picture = run(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=1"])

    def test_the_gas_keeps_what_it_should(self):
        """Every meeting of the lattice gas keeps the particles and the momentum, exactly, and the puff in the middle spreads out"""
        start = re.search(r"4 bits a cell: (\d+) particles, momentum (-?\d+) (-?\d+)", self.said)
        after = re.search(r"steps: (\d+) particles, momentum (-?\d+) (-?\d+)", self.said)
        self.assertEqual(start.groups(), after.groups(), self.said)
        blocks = [[float(v) for v in line.split()] for line in self.said.splitlines() if line.startswith("    ")]
        self.assertEqual(len(blocks), 16)
        before, later = blocks[:8], blocks[8:]
        self.assertGreater(before[3][3], 2.5)                           # four times as full in the middle
        self.assertLess(later[3][3], before[3][3] - 0.5)                 # and it has spread

    def test_a_street_at_strouhal_two_tenths(self):
        """At Reynolds 100 the lift swings, more at the end than at the beginning, and the Strouhal number is about 0.2 (a narrow channel: a little more)"""
        swings = [float(m) for m in re.findall(r"^  \d+\s+(\S+)$", self.said, re.M)]
        self.assertEqual(len(swings), 8, self.said)
        self.assertGreater(swings[-1], 0.2)                             # the lift coefficient swings by some tenths
        self.assertGreater(swings[-1], 5 * swings[0])                   # the street appeared
        st = float(re.search(r"Strouhal ([\d.]+)", self.said).group(1))
        self.assertGreater(st, 0.15, self.said)
        self.assertLess(st, 0.3, self.said)
        drag = float(re.search(r"drag ([\d.]+)", self.said).group(1))
        self.assertGreater(drag, 1.0)
        self.assertLess(drag, 3.0)

    def test_a_picture_of_the_vorticity(self):
        """build/vorticity.pgm: a PGM of the channel, with both ways of turning in it"""
        head = b"P5\n200 50\n255\n"
        self.assertTrue(self.picture.startswith(head))
        dots = self.picture[len(head):]
        self.assertEqual(len(dots), 200 * 50)
        self.assertLess(min(dots), 100)
        self.assertGreater(max(dots), 156)

    def test_the_same_bits_everywhere(self):
        """One core, all cores and the GPU: the same lift at every look, and the same bits in every cell"""
        self.assertEqual(without_time(run(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"])[0]), without_time(self.said))
        if sys.platform == "darwin":
            self.assertEqual(without_time(run(["-DPLEXI_GPU=1"])[0]), without_time(self.said))

    def test_both_compilers(self):
        """Built by selfhost/build.sh alone: it says the same, and keeps the same picture"""
        with tempfile.TemporaryDirectory() as folder:
            home = small_copy(folder)
            program = Path(folder) / "ours.program"
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(home), str(program)], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            own = subprocess.run([program], cwd=home, capture_output=True, text=True)
            self.assertEqual(own.returncode, 0, own.stderr)
            self.assertEqual(without_time(own.stdout), without_time(self.said))
            self.assertEqual((home / "build/vorticity.pgm").read_bytes(), self.picture)


if __name__ == "__main__":
    unittest.main()
