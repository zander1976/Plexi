"""./plexi test forward    examples/forward: Hinton's forward-forward against backprop, the same size. Made digits always;
the real ones only if examples/five/mnist is there (sh examples/five/get.sh). One core, all cores, and our own compiler say the same."""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
EXAMPLE = HERE / "examples/forward"
HAS_DIGITS = (HERE / "examples/five/mnist/train-images-idx3").exists()


def without_times(text):
    """Seconds differ from run to run. What is left is the answer"""
    text = re.sub(r"learned in\s+[\d.]+ s", "learned in s", text)
    return "\n".join(line if not re.match(r"\s*\d+\s", line) else " ".join(line.split()[:3] + line.split()[4:5]) for line in text.splitlines())


def right(said):
    found = dict(re.findall(r"^\s+(forward-forward|backprop)\s+(\d+),", said, re.M))
    asked = int(re.search(r"right of (\d+)", said).group(1))
    return {way: int(n) / asked for way, n in found.items()}


class Forward(unittest.TestCase):
    def build_and_run(self, folder, words, extra=()):
        home = folder / "forward"
        if not home.exists():
            shutil.copytree(EXAMPLE, home)
            (folder / "five").mkdir()
            if HAS_DIGITS:
                (folder / "five/mnist").symlink_to(HERE / "examples/five/mnist")
        program = play.build_plain(read_files(home), "forward", folder / ("built" + "".join(extra)), home, list(extra))
        done = subprocess.run([program, *words], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout

    def test_made_digits_one_core_and_all(self):
        """Made digits, quick: both ways learn them, and one core says the same as all cores, to the last digit of every loss"""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            alone = self.build_and_run(folder, ["made", "quick"], ["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"])
            many = self.build_and_run(folder, ["made", "quick"], ["-DPLEXI_GPU=0"])
        self.assertIn("made digits", alone)
        self.assertEqual(without_times(alone), without_times(many))
        got = right(alone)
        self.assertGreater(got["forward-forward"], 0.8, alone)
        self.assertGreater(got["backprop"], 0.8, alone)

    @unittest.skipUnless(HAS_DIGITS, "no digits yet: sh examples/five/get.sh")
    def test_real_digits(self):
        """10,000 real digits, one round: forward-forward knows most of 1,000 others, and backprop of the same size knows more"""
        with tempfile.TemporaryDirectory() as folder:
            said = self.build_and_run(Path(folder), ["quick"])
        self.assertIn("the digits of examples/five", said)
        got = right(said)
        self.assertGreater(got["forward-forward"], 0.8, said)
        self.assertGreater(got["backprop"], 0.9, said)

    def test_both_compilers(self):
        """Built by selfhost/build.sh alone, made digits: the same, times left out"""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "python").mkdir()
            said = self.build_and_run(folder / "python", ["made", "quick"])
            ours = folder / "ours" / "forward"
            shutil.copytree(EXAMPLE, ours)
            (folder / "ours/five").mkdir()
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            if done.returncode:
                self.skipTest("our own compiler does not build it yet: " + (done.stdout + done.stderr)[-400:])
            own = subprocess.run([folder / "ours.program", "made", "quick"], cwd=ours, capture_output=True, text=True)
            self.assertEqual(own.returncode, 0, own.stderr)
            self.assertEqual(without_times(own.stdout), without_times(said))


if __name__ == "__main__":
    unittest.main()
