"""./plexi test tictactoe     examples/tictactoe: perfect play found twice, and two learners that play themselves until nobody can beat them. And examples/gates"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
import selfhost
from compiler import read_files

HERE = selfhost.HERE


def run(name):
    """Build the example in a folder of its own, run it there, and give what it wrote"""
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / name
        shutil.copytree(HERE / "examples" / name, home, ignore=shutil.ignore_patterns("*.svg"))
        program = play.build_plain(read_files(home), name, home / "built", home)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True, timeout=600)
        return done.stdout + done.stderr, (home / "learned.svg").exists()


class TicTacToe(unittest.TestCase):
    def test_nobody_can_beat_them(self):
        """Solved backwards and searched with alpha-beta: the same on all 5,478 boards. Both learners lose no board as X or as O, against every answer there is"""
        said, has_chart = run("tictactoe")
        self.assertIn("5478 boards a game can reach", said)
        self.assertIn("they differ on 0.", said)
        self.assertIn("The empty board is worth 0", said)
        learners = {m[0]: [int(x) for x in m[1:]] for m in re.findall(r"^(notebook|network) +(\d+) +[\d.]+ +(\d+) +(\d+) +(\d+) of (\d+)$", said, re.M)}
        self.assertEqual(set(learners), {"notebook", "network"}, said)
        for name, (games, as_x, as_o, best, boards) in learners.items():
            self.assertEqual((as_x, as_o), (0, 0), name)
            self.assertEqual(boards, 4520)
        self.assertEqual(learners["notebook"][3], 4520)            # the notebook knows every board
        self.assertGreater(learners["network"][3], 4300)            # the network a few less, and still nobody beats it
        games = {m[0]: [int(x) for x in m[1:]] for m in re.findall(r"^(perfect|notebook|network|random) +(\d+) +(\d+) +(\d+) +(\d+) +(\d+) +(\d+)$", said, re.M)}
        for name in ("perfect", "notebook", "network"):
            self.assertEqual(games[name], [0, 1000, 0, 0, 1000, 0], name)           # against perfect play, only draws
        self.assertGreater(games["random"][2] + games["random"][5], 1500)          # and luck loses
        self.assertTrue(has_chart)

    def test_and_or_xor(self):
        said, _ = run("gates")
        rows = re.findall(r"^(\d) (\d) +([\d.]+) +([\d.]+) +([\d.]+)$", said, re.M)
        self.assertEqual(len(rows), 4, said)
        for a, b, *outs in rows:
            a, b = int(a), int(b)
            for out, right in zip((float(x) for x in outs), (a and b, a or b, a != b)):
                self.assertEqual(out > 0.5, bool(right), (a, b, outs))


if __name__ == "__main__":
    unittest.main()
