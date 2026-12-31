"""./plexi test lora     thin tables (LoRA) in examples/writer: the brain stays, only a small change learns the tutorial, and only that change is kept. Needs a Mac."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import test_writer

HERE = test_writer.HERE


def surprise(out, when):
    return [float(x) for x in re.search(when + r" +programs ([\d.]+) +tutorial ([\d.]+)", out).groups()]


@unittest.skipUnless(sys.platform == "darwin", "it takes far too long without a GPU")
class Thin(unittest.TestCase):
    def test_learn_keep_and_take_the_change(self):
        with tempfile.TemporaryDirectory() as place:
            place = Path(place)
            for name in ("text.txt", "tune.txt"):
                shutil.copy(HERE / "examples/writer" / name, place / name)
            program = test_writer.Writer.build(None, place, HERE / "bench/tune_writer.c", ["-DPLEXI_GPU=1"])
            run = lambda *what: subprocess.run([program, *what], cwd=place, capture_output=True, text=True)
            first = run("learn", "300")
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            brain = (place / "brain.safetensors").read_bytes()
            tuned = run("thin", "4", "200")
            self.assertEqual(tuned.returncode, 0, tuned.stdout + tuned.stderr)
            self.assertEqual((place / "brain.safetensors").read_bytes(), brain)        # the brain itself did not change
            change = (place / "thin.safetensors").stat().st_size
            self.assertLess(change * 8, len(brain))                                    # the change is small
            taken = run("take_thin")
            self.assertEqual(taken.returncode, 0, taken.stdout + taken.stderr)
        learned = surprise(first.stdout, "after the programs")
        after = surprise(tuned.stdout, "after the tutorial")
        self.assertEqual(surprise(tuned.stdout, "taken from the file"), learned)       # thin tables begin at 0: the old brain
        self.assertLess(after[1], learned[1] - 0.1)                                    # the tutorial is less of a surprise
        self.assertLess(after[0], learned[0] + 0.2)                                    # and it did not forget the programs
        self.assertEqual(surprise(taken.stdout, "taken with thin tables"), after)      # the brain and the change: the same as it was


if __name__ == "__main__":
    unittest.main()
