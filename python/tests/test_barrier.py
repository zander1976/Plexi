"""./plexi test barrier     examples/barrier: a control barrier function safety filter with packages/qp. The robot alone hits a rock, with the
filter it never does, and alpha changes how close it comes. Adaptive cruise control the same. One core, all cores and our own compiler say the same"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
EXAMPLE = HERE / "examples/barrier"
PICTURES = ("paths.svg", "cruise.svg")


def after(line, words):
    found = re.search(re.escape(words) + r"\s*(-?[\d.]+)", line)
    return float(found.group(1)) if found else None


def line_of(said, start):
    return next(line for line in said.splitlines() if line.startswith(start))


class Barrier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            cls.alone = cls.run_it(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            cls.all_cores = cls.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"])
        cls.said = cls.alone[0]

    @staticmethod
    def run_it(folder, flags):
        home = folder / "barrier"
        shutil.copytree(EXAMPLE, home, ignore=shutil.ignore_patterns("*.svg"))
        program = play.build_plain(read_files(home), "barrier", folder / "built", home, flags)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        if done.returncode:
            raise AssertionError(done.stdout + done.stderr)
        return (done.stdout, *((home / name).read_bytes() for name in PICTURES))

    def test_the_nominal_controller_hits_a_rock(self):
        line = line_of(self.said, "nominal alone")
        self.assertLess(after(line, "least h"), 0, line)
        self.assertIsNotNone(after(line, "hits a rock after"), line)

    def test_the_filter_never_hits(self):
        """Every alpha keeps h above 0 (the least h is printed). Alpha 1, 3 and 10 get to the goal in 20 s, sooner for bigger alpha; alpha 0.3 is
        safe but too slow for 20 s. That is the barrier, not a bug: h'' + 2 alpha h' + alpha^2 h >= 0 lets h fall no faster than (1 + alpha t) e^(-alpha t),
        so with h'' about 0 the robot may come at a rock no faster than about alpha (d^2 - r^2) / (4 d) m/s. At 0.3 that is about 0.14 m/s two
        meters from the second rock, and the nominal push, clipped in x and in y, points nearly at that rock's centre, so qp takes away almost all of it
        and the robot creeps around. The goal is also only 1 m from the third rock. Given 50 s, alpha 0.3 gets there after 46 s"""
        times = []
        for alpha in ("0.3", "1.0", "3.0", "10.0"):
            line = next(line for line in self.said.splitlines() if line.startswith("filter, alpha") and re.search(rf"alpha\s+{re.escape(alpha)}\b", line))
            self.assertGreater(after(line, "least h"), 0, line)
            self.assertGreater(after(line, "closest gap m"), 0, line)
            self.assertIsNone(after(line, "hits a rock after"), line)
            if alpha == "0.3":
                self.assertIn("not at the goal in 20 s", line)
            else:
                times.append(after(line, "at the goal after"))
                self.assertIsNotNone(times[-1], line)
        self.assertEqual(times, sorted(times, reverse=True), times)

    def test_alpha_small_is_careful(self):
        """Small alpha keeps further from the rocks than big alpha"""
        lines = [line for line in self.said.splitlines() if line.startswith("filter, alpha")]
        gaps = [after(line, "closest gap m") for line in lines]
        self.assertEqual(len(gaps), 4)
        self.assertGreater(gaps[0], gaps[-1], lines)

    def test_adaptive_cruise_control(self):
        alone = line_of(self.said, "cruise control alone")
        self.assertIsNotNone(after(alone, "hits the car in front after"), alone)
        kept = line_of(self.said, "with the barrier")
        self.assertGreater(after(kept, "least h"), -0.01, kept)
        self.assertGreater(after(kept, "closest m"), 0, kept)
        self.assertAlmostEqual(after(kept, "at the end: speed"), 8.0, delta=0.5)      # it follows the car in front
        self.assertGreater(after(kept, "behind by"), 1.7, kept)

    def test_the_same_everywhere(self):
        """The same words and pictures on one core, on all cores and from our own compiler"""
        self.assertEqual(self.alone, self.all_cores)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            ours = folder / "ours"
            shutil.copytree(EXAMPLE, ours, ignore=shutil.ignore_patterns("*.svg"))
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            said = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
            self.assertEqual(said.returncode, 0, said.stderr)
            self.assertEqual((said.stdout, *((ours / name).read_bytes() for name in PICTURES)), self.alone)


if __name__ == "__main__":
    unittest.main()
