"""./plexi test hopfield    examples/hopfield: a Hopfield net that recalls letters by going down its energy, how many fit (about 0.14 N),
and a restricted Boltzmann machine that learns the letters by contrastive divergence. One core, all cores and our own compiler say the same"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
EXAMPLE = HERE / "examples/hopfield"


def build_and_run(folder, way=()):
    home = folder / "hopfield"
    shutil.copytree(EXAMPLE, home)
    program = play.build_plain(read_files(home), "hopfield", folder / "built", home, list(way))
    done = subprocess.run([program], cwd=home, capture_output=True, text=True)
    if done.returncode:
        raise AssertionError(done.stdout + done.stderr)
    return done.stdout


class Hopfield(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            cls.said = build_and_run(Path(folder))

    def test_energy_only_goes_down(self):
        """One cell at a time, E never goes up, for each of the four letters"""
        part = self.said.split("it only goes down")[1].split("cells wrong")[0]
        rows = [[float(v) for v in line.split()] for line in part.splitlines() if line.strip() and line.split()[0].isdigit()]
        self.assertEqual(len(rows), 9)
        for letter in range(1, 5):
            column = [r[letter] for r in rows]
            self.assertTrue(all(b <= a + 1e-4 for a, b in zip(column, column[1:])), column)
            self.assertLess(column[-1], column[0])

    def test_letters_come_back(self):
        """Four letters, a fifth of each turned: most come back whole"""
        wrong = [int(n) for n in re.search(r"cells wrong at the end:\s*(.*)", self.said).group(1).split()]
        self.assertEqual(len(wrong), 4)
        self.assertGreaterEqual(sum(1 for w in wrong if w <= 2), 3, self.said)
        taught, noise = map(float, re.search(r"a taught letter itself\s+(\S+), of a random picture\s+(\S+)", self.said).groups())
        self.assertLess(taught, noise)

    def test_how_many_fit(self):
        """Random pictures: almost all come back up to a few, and few after 0.2 N"""
        rows = {int(m.group(1)): (int(m.group(3)), int(m.group(4)))
                for m in re.finditer(r"^\s+(\d+)\s+(0\.\d\d)\s+(\d+)\s+(\d+)", self.said, re.M)}
        self.assertEqual(sorted(rows), list(range(1, 31)))
        rate = {p: back / asked for p, (back, asked) in rows.items()}
        self.assertEqual(rows[30][1], 120)
        self.assertGreater(min(rate[p] for p in range(1, 6)), 0.9, rate)
        self.assertLess(sum(rate[p] for p in range(25, 31)) / 6, 0.5, rate)
        self.assertGreater(sum(rate[p] for p in range(1, 8)), sum(rate[p] for p in range(20, 27)))

    def test_the_boltzmann_machine_learns(self):
        """F of the letters goes down as it learns, and ends below F of noise; the one-step mistake shrinks"""
        rows = [line.split() for line in self.said.split("one-step mistake")[1].split("the letters sink")[0].splitlines() if line.strip()]
        self.assertEqual([int(r[0]) for r in rows], list(range(0, 3001, 300)))
        letters = [float(r[1]) for r in rows]
        noise = [float(r[2]) for r in rows]
        mistake = [float(r[3]) for r in rows]
        self.assertLess(letters[-1], letters[0] - 10)
        self.assertLess(letters[-1], noise[-1])
        self.assertLess(mistake[-1], mistake[0] / 2)
        dreams = re.search(r"nearest (.*)", self.said).group(1)
        self.assertEqual(len(re.findall(r"[TXOLHZ]\s*\d+ off", dreams)), 6, dreams)

    def test_one_core_and_all(self):
        """The same letters, the same energies, the same dreams on one core"""
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(build_and_run(Path(folder), ["-DPLEXI_THREADS=0"]), self.said)

    def test_our_own_compiler(self):
        """Built by selfhost/build.sh alone, it says the same"""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            ours = folder / "ours" / "hopfield"
            shutil.copytree(EXAMPLE, ours)
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")],
                                  capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            own = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
            self.assertEqual(own.returncode, 0, own.stderr)
            self.assertEqual(own.stdout, self.said)


if __name__ == "__main__":
    unittest.main()
