"""./plexi test fireworks     the show plays the same every time, from a tape too, and a shell without air goes as high as the book says"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from compiler import read_files
from play import HERE, build, with_tape

FIREWORKS = HERE / "examples/fireworks"


class Fireworks(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.home = Path(self.folder.name) / "fireworks"
        shutil.copytree(FIREWORKS, self.home)

    def tearDown(self):
        self.folder.cleanup()

    def change(self, file, old, new):
        path = self.home / f"{file}.plexi"
        self.assertEqual(path.read_text().count(old), 1, old)
        path.write_text(path.read_text().replace(old, new))

    def build(self, name, *flags):
        return build(read_files(self.home), name, self.home / f"built_{name}", list(flags), self.home, True, tapes=True)

    def run_it(self, program, frames, **env):
        done = subprocess.run([program, str(frames)], cwd=self.home, env={**os.environ, **env}, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return re.fullmatch(r"score (-?\d+), checksum (\w+)", done.stdout.strip()).groups()

    def test_the_same_every_time(self):
        """Past midnight (a rehearsal begins 65 s before it): the same frames, again, on one core, and from a tape."""
        fast = self.build("fast")
        first = self.run_it(fast, 4200)
        self.assertGreater(int(first[0]), 20000)                # stars were made
        self.assertEqual(self.run_it(fast, 4200), first)
        self.assertEqual(self.run_it(self.build("one_core", "-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"), 4200), first)
        tape = self.home / "tape"
        self.run_it(fast, 1200, PLEXI_RECORD=str(tape))
        said = with_tape(self.home, "replay", tape)[0]
        self.assertIn("tape: 1201 frames, all the same", said)

    def without_air(self, score):
        self.change("shells", "constant with_air = 1.0", "constant with_air = 0.0")
        self.change("main", "    score = stars.made\n", f"    score = {score}\n")
        return int(self.run_it(self.build("no_air"), 900)[0])

    def test_a_shell_without_air(self):
        """Without air a shell is at 0.5 + v t - g t^2 / 2 (the mortar is 0.5 m high), in millimetres."""
        t, v = "shells.first_age", "shells.first_speed"
        self.assertLessEqual(abs(self.without_air(f"as_int((shells.first_height - 0.5 - ({v} * {t} - 4.905 * {t} * {t})) * 1000)")), 20)

    def test_the_top_without_air(self):
        """And the fuse, cut to v / g, bursts it at the top: v * v / (2 g), to a few centimetres."""
        v = "shells.first_speed"
        self.assertLessEqual(abs(self.without_air(f"as_int((shells.first_height - 0.5 - {v} * {v} / (2 * 9.81)) * 1000)")), 50)


if __name__ == "__main__":
    unittest.main()
