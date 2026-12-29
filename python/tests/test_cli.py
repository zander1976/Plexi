"""./tiny test cli     does the front door work?"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent.parent


class FrontDoor(unittest.TestCase):
    def tiny(self, *words):
        return subprocess.run([HERE / "tiny", *map(str, words)], capture_output=True, text=True, env={**os.environ, "TINY_SILENT": "1"})

    def test_a_new_game(self):
        with tempfile.TemporaryDirectory() as folder:
            game = Path(folder) / "mygame"
            self.assertEqual(self.tiny("new", game).returncode, 0)
            self.assertEqual(self.tiny("new", game).returncode, 1)              # it never writes over a game
            self.assertIn("Nothing is wrong", self.tiny("check", game).stdout)
            self.assertIn("checksum", self.tiny("play", game, 60, Path(folder) / "a.png").stdout)
            self.assertEqual(self.tiny("add", game, "stats").returncode, 0)
            self.assertTrue((game / "packages/stats/stats.tiny").exists())
            (game / "main.tiny").write_text("def listen() { x = }")
            wrong = self.tiny("check", game)
            self.assertEqual(wrong.returncode, 1)
            self.assertIn("main.tiny, line 1", wrong.stdout)

    def test_words(self):
        self.assertIn("./tiny play", self.tiny().stdout)
        self.assertEqual(self.tiny("nonsense").returncode, 1)
        self.assertIn("raylib", self.tiny("packages").stdout)

    def test_every_example(self):
        for game in sorted((HERE / "examples").iterdir()):
            self.assertIn("Nothing is wrong", self.tiny("check", game).stdout, game)


if __name__ == "__main__":
    unittest.main()
