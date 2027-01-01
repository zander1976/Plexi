"""./plexi test causal     examples/causal: Pearl's back door, front door, Simpson's kidney stones and an instrument. Each estimate against the true
effect from the equations, the kidney stones against the 1986 table worked out here, and one core, all cores and our own compiler give the same"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
import selfhost
from compiler import read_files

EXAMPLE = selfhost.HERE / "examples/causal"

# small A, small B, large A, large B (Charig and others, 1986)
WELL = [81, 234, 192, 55]
TREATED = [87, 270, 263, 80]


def run(flags=()):
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "causal"
        shutil.copytree(EXAMPLE, home)
        program = play.build_plain(read_files(home), "causal", home / "built", home, [*flags])
        return subprocess.run([program], cwd=home, capture_output=True, text=True, check=True).stdout


def effect(text, words):
    """The effect on the line that begins with these words"""
    return float(re.search(re.escape(words) + r".*?(-?\d+\.\d+) +(-?\d+\.\d+)\s*$", text, re.M).group(1))


class Causal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.said = run(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"])

    def test_the_back_door(self):
        """Counting says the pill helps (+0.2), it hurts (-0.1): adjusted by age it is -0.1 again"""
        pill = self.said.split("1. ")[1].split("2. ")[0]
        self.assertAlmostEqual(effect(pill, "the truth, from the equations"), -0.1, places=3)
        self.assertAlmostEqual(effect(pill, "the truth, by doing"), -0.1, delta=0.01)
        self.assertAlmostEqual(effect(pill, "counted:"), 0.2, delta=0.01)
        self.assertAlmostEqual(effect(pill, "weighed as the town is"), -0.1, delta=0.01)

    def test_the_front_door(self):
        """The gene is hidden, counting says 0.48, the front door says 0.24 as the equations do"""
        smoke = self.said.split("2. ")[1].split("3. ")[0]
        self.assertAlmostEqual(effect(smoke, "the truth, from the equations"), 0.24, places=3)
        self.assertAlmostEqual(effect(smoke, "counted:"), 0.48, delta=0.01)
        self.assertAlmostEqual(effect(smoke, "the back door, if we could see"), 0.24, delta=0.01)
        self.assertAlmostEqual(effect(smoke, "the two together"), 0.24, delta=0.015)

    def test_simpson(self):
        """The kidney stones: A better in each size, B better for all, and the adjusted effect is the formula worked out here"""
        stones = self.said.split("3. ")[1].split("4. ")[0]
        rate = [w / n for w, n in zip(WELL, TREATED)]
        large = (TREATED[2] + TREATED[3]) / sum(TREATED)
        truth = (1 - large) * (rate[0] - rate[1]) + large * (rate[2] - rate[3])
        overall = (WELL[0] + WELL[2]) / (TREATED[0] + TREATED[2]) - (WELL[1] + WELL[3]) / (TREATED[1] + TREATED[3])
        self.assertAlmostEqual(effect(stones, "the truth, from the equations"), truth, delta=6e-4)
        self.assertAlmostEqual(effect(stones, "the 700: A for small"), rate[0] - rate[1], delta=6e-4)
        self.assertAlmostEqual(effect(stones, "A for large stones"), rate[2] - rate[3], delta=6e-4)
        self.assertAlmostEqual(effect(stones, "A for all, less B: B looks better"), overall, delta=6e-4)
        self.assertLess(overall, 0)
        self.assertGreater(truth, 0)
        self.assertAlmostEqual(effect(stones, "the truth, by doing"), truth, delta=0.005)
        self.assertAlmostEqual(effect(stones, "the 700,000: A for all"), overall, delta=0.005)
        self.assertAlmostEqual(effect(stones, "by size, weighed (adjusted)"), truth, delta=0.005)

    def test_the_instrument(self):
        """The line through hours and fitness says 1.6 (0.5 + 2 / 1.8125), the instrument 0.5"""
        gym = self.said.split("4. ")[1]
        self.assertAlmostEqual(effect(gym, "the line through"), 0.5 + 2 / 1.8125, delta=0.02)
        self.assertAlmostEqual(effect(gym, "the back door, if we could see"), 0.5, delta=0.01)
        self.assertAlmostEqual(effect(gym, "the one over the other"), 0.5, delta=0.02)

    def test_the_same_on_all_cores(self):
        self.assertEqual(self.said, run(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=1"]))

    def test_our_own_compiler_says_the_same(self):
        """selfhost/build.sh alone builds it, and it says the same, to the last digit"""
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "causal"
            shutil.copytree(EXAMPLE, home)
            done = subprocess.run(["/bin/sh", str(selfhost.HERE / "selfhost/build.sh"), str(home), str(home / "ours")], capture_output=True, text=True,
                                  env={**os.environ, "PLEXI_SILENT": "1"})
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            said = subprocess.run([home / "ours"], cwd=home, capture_output=True, text=True, check=True).stdout
        self.assertEqual(said, self.said)


if __name__ == "__main__":
    unittest.main()
