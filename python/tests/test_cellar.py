"""./plexi test cellar     the bot plays the cellar and wins, alone and with two, and it is always exactly the same game"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import selfhost
from compiler import read_files
from play import HERE, build, with_tape

CELLAR = HERE / "examples/cellar"
SAVES = """    when ticks == 2500 { save trace to "saved/", me, "" otherwise { stop "cannot save" } }
    score = heroes.carried
"""


class Cellar(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.home = Path(self.folder.name) / "cellar"
        shutil.copytree(CELLAR, self.home)
        (self.home / "other.txt").unlink(missing_ok=True)
        (self.home / "saved").mkdir(exist_ok=True)
        self.change("bot", "is_on    = bool\n", "is_on = bool(true)\n")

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
        return re.fullmatch(r"score (\d+), checksum (\w+)", done.stdout.strip()).groups()

    def test_the_bot_wins(self):
        self.change("main", "    when heroes.is_done > 240 { begin() }\n", "")               # so the last picture stays
        fast = self.build("fast")
        kegs = (self.home / "level.plexi").read_text().split("table plan")[1].split("}")[0].count("k")
        won = self.run_it(fast, 5000)
        self.assertEqual(int(won[0]), kegs)
        self.assertEqual(self.run_it(self.build("one_core", "-DPLEXI_THREADS=0"), 5000), won)
        self.assertEqual(self.run_it(self.build("careful", "-fsanitize=address,undefined"), 1500), self.run_it(fast, 1500))

    def test_plexi_in_plexi(self):
        """The compiler that is written in plexi makes the same game, to the last bit."""
        own = selfhost.build_game(read_files(self.home), self.home / "built_own", self.home, True)
        self.assertEqual(self.run_it(own, 5000), self.run_it(self.build("fast"), 5000))

    def test_a_tape(self):
        tape = self.home / "tape"
        self.run_it(self.build("fast"), 900, PLEXI_RECORD=str(tape))
        self.assertIn("all the same", with_tape(self.home, "replay", tape)[0])

    def test_two_players(self):
        self.change("main", "    score = heroes.carried\n", SAVES)
        self.change("main", ", 7200", ", 7340")
        (self.home / "other.txt").write_text("127.0.0.1\n")
        program = self.build("both")
        both = [subprocess.Popen([program, "9000"], cwd=self.home, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for _ in range(2)]
        said = [one.communicate(timeout=200)[0] for one in both]
        self.assertEqual([one.returncode for one in both], [0, 0], said)
        first, second = ((self.home / "saved" / str(who)).read_bytes() for who in range(2))
        self.assertGreater(len(first), 2000 * 4)
        self.assertEqual(first, second)
        self.assertGreater(len({first[i:i + 4] for i in range(100, len(first), 4)}), 1900)      # something happened in each step


if __name__ == "__main__":
    unittest.main()
