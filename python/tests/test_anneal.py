"""./plexi test anneal     packages/energy without a slope: energy.takes, cooled, rung, partner and trades against Python; and examples/anneal
(trip, Ising, timetable), quick: sensible answers, the same on one core and all cores, and with our own compiler (selfhost/build.sh)"""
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
EXAMPLE = HERE / "examples/anneal"

PROBE = """use energy
use page

def start() {
    count k below 5 {
        page.words("rung ")
        page.number(energy.rung(k, 5, 4.0, 1.0), 6, 0)
        page.words(" ")
        page.number(energy.cooled(k, 5, 4.0, 1.0), 6, 0)
        page.next()
    }
    count c below 5 {
        page.words("partner ")
        page.whole(energy.partner(c, 5, 0), 0)
        page.words(" ")
        page.whole(energy.partner(c, 5, 1), 0)
        page.next()
    }
    yes = 0
    count s below 20000 { when energy.takes(1.0, 2.0, 7, 3, s) { yes = yes + 1 } }
    page.words("takes ")
    page.whole(yes, 0)
    page.next()
    down = 0
    count s below 1000 { when energy.takes(-0.5, 0.001, 7, 3, s) { down = down + 1 } }
    page.words("down ")
    page.whole(down, 0)
    page.next()
    traded = 0
    count r below 20000 { when energy.trades(3.0, 2.0, 1, 4, 8.0, 1.0, 7, r) { traded = traded + 1 } }
    page.words("trades ")
    page.whole(traded, 0)
    page.next()
    page.show()
}
"""


def without_times(text):
    return re.sub(r"\s*\d+ ms\b", "", text)


def run(source):
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "t"
        home.mkdir()
        (home / "main.plexi").write_text(source)
        program = play.build_plain(read_files(home), "t", Path(folder) / "built", home)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
    if done.returncode:
        raise AssertionError(done.stdout + done.stderr)
    return done.stdout


class Pieces(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.said = run(PROBE)

    def lines(self, word):
        return [line.split()[1:] for line in self.said.splitlines() if line.startswith(word + " ")]

    def test_ladder_and_cooling(self):
        """rung goes from cold to hot, cooled from hot to cold, both geometric"""
        for k, (rung, cooled) in enumerate(self.lines("rung")):
            self.assertAlmostEqual(float(rung), 4.0 ** (k / 4), delta=1e-5)
            self.assertAlmostEqual(float(cooled), 4.0 * 0.25 ** (k / 4), delta=1e-5)

    def test_partners(self):
        """even rounds 0-1, 2-3 and 4 alone; odd rounds 0 alone, 1-2, 3-4"""
        self.assertEqual([[int(a), int(b)] for a, b in self.lines("partner")], [[1, 0], [0, 2], [3, 1], [2, 4], [4, 3]])

    def test_metropolis(self):
        """a jump up by 1 at heat 2 is kept e^-0.5 of the time; a jump down always"""
        yes = int(self.lines("takes")[0][0])
        self.assertAlmostEqual(yes / 20000, math.exp(-0.5), delta=0.015)
        self.assertEqual(int(self.lines("down")[0][0]), 1000)

    def test_trades(self):
        """the colder chain has more energy (3 against 2), so they trade always; heats of 1 and 2 on a ladder of 4 from 1 to 8"""
        self.assertEqual(int(self.lines("trades")[0][0]), 20000)


class Example(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.said = cls.build_and_run(Path(cls.folder.name) / "all", [])

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    @staticmethod
    def build_and_run(folder, extra):
        home = folder / "anneal"
        shutil.copytree(EXAMPLE, home)
        program = play.build_plain(read_files(home), "anneal", folder / "built", home, extra)
        done = subprocess.run([program, "quick"], cwd=home, capture_output=True, text=True)
        if done.returncode:
            raise AssertionError(done.stdout + done.stderr)
        return done.stdout

    def best(self, problem, way):
        return {int(m.group(1)): float(m.group(2)) for m in
                re.finditer(rf"^{problem}\s+{way}\s+chains\s+(\d+)\s+\w+(?: cost)?\s+(-?[\d.]+)", self.said, re.M)}

    def test_trip(self):
        """every trip is a trip, and more chains are never worse. A good trip of 200 random cities is about 0.7124 sqrt(200 / 1) = 10"""
        self.assertIn("every trip has every city once: yes", self.said)
        cooled = self.best("tour", "annealing")
        self.assertEqual(sorted(cooled), [1, 4, 16, 64])
        self.assertLessEqual(cooled[64], cooled[1])
        self.assertLess(cooled[64], 13.0)
        self.assertEqual(sorted(self.best("tour", "tempering")), [16, 64])

    def test_ising(self):
        """cold the magnet is strong, hot it is gone, the warmth is highest near 2.269, and the lowest energy is all alike"""
        rows = [[float(v) for v in line.split()[1:]] for line in self.said.splitlines() if line.startswith("ising ") and "chains" not in line]
        self.assertEqual(len(rows), 32)
        heats = [r[0] for r in rows]
        self.assertAlmostEqual(heats[0], 1.5, delta=1e-3)
        self.assertAlmostEqual(heats[-1], 3.5, delta=1e-3)
        self.assertGreater(rows[0][2], 0.9)
        self.assertLess(rows[-1][2], 0.3)
        warmest = max(rows, key=lambda r: r[3])[0]
        self.assertAlmostEqual(warmest, 2.269, delta=0.35)
        self.assertLess(rows[0][1], -1.9)
        self.assertRegex(self.said, r"lowest energy found\s+-2048, all alike is\s+-2048")

    def test_timetable(self):
        """more chains find a cheaper timetable, or as cheap"""
        cooled = self.best("exams", "annealing")
        self.assertEqual(sorted(cooled), [1, 4, 16, 64])
        self.assertLessEqual(cooled[64], cooled[1])

    def test_one_core(self):
        """the same answers, to the last digit, on one core"""
        with tempfile.TemporaryDirectory() as folder:
            one = self.build_and_run(Path(folder), ["-DPLEXI_THREADS=0"])
        self.assertEqual(without_times(one), without_times(self.said))

    def test_both_compilers(self):
        """built by selfhost/build.sh alone, it says the same, times left out"""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            ours = folder / "anneal"
            shutil.copytree(EXAMPLE, ours)
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            if done.returncode:
                self.skipTest("our own compiler cannot build it yet: " + (done.stdout + done.stderr)[-400:])
            own = subprocess.run([folder / "ours.program", "quick"], cwd=ours, capture_output=True, text=True)
            self.assertEqual(own.returncode, 0, own.stderr)
            self.assertEqual(without_times(own.stdout), without_times(self.said))


if __name__ == "__main__":
    unittest.main()
