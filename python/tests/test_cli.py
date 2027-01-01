"""./plexi test cli     does the front door work?"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent.parent


class FrontDoor(unittest.TestCase):
    def plexi(self, *words):
        return subprocess.run([HERE / "plexi", *map(str, words)], capture_output=True, text=True, env={**os.environ, "PLEXI_SILENT": "1"})

    def test_a_new_game(self):
        with tempfile.TemporaryDirectory() as folder:
            game = Path(folder) / "mygame"
            self.assertEqual(self.plexi("new", game).returncode, 0)
            self.assertEqual(self.plexi("new", game).returncode, 1)              # it never writes over a game
            self.assertIn("Nothing is wrong", self.plexi("check", game).stdout)
            self.assertIn("checksum", self.plexi("play", game, 60, Path(folder) / "a.png").stdout)
            self.assertEqual(self.plexi("add", game, "stats").returncode, 0)
            self.assertTrue((game / "packages/stats/stats.plexi").exists())
            (game / "main.plexi").write_text("def listen() { x = }")
            wrong = self.plexi("check", game)
            self.assertEqual(wrong.returncode, 1)
            self.assertIn("main.plexi, line 1", wrong.stdout)

    def test_run_with_arguments(self):
        """./plexi run prog a b: the program can load given from arguments"""
        with tempfile.TemporaryDirectory() as folder:
            program = Path(folder) / "echo.plexi"
            program.write_text('memory {\n    given = room for 100 byte\n}\ndef start() {\n    load given from arguments otherwise { }\n    stop given\n}\n')
            done = self.plexi("run", program, "hello", "two words")
            self.assertEqual((done.returncode, done.stderr), (1, "line 6: hello\ntwo words\n\n"))

    def test_run_says_where(self):
        """./plexi run says it as ./plexi check does: the file, the line, and a ^ under the place"""
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "main.plexi").write_text("def start() {\n    speed = 3\n    if speed > 2 { speed = 1 }\n}\n")
            done = self.plexi("run", folder)
            self.assertEqual(done.returncode, 1)
            self.assertEqual(done.stdout, "main.plexi, line 3: Plexi says `when`, not `if`: when speed > 3 { ... }\n\n        if speed > 2 { speed = 1 }\n        ^^\n\n")

    def test_names_of_the_system(self):
        """A program in a folder called time or stdio: its time.h must not stand in for the system's"""
        with tempfile.TemporaryDirectory() as folder:
            for name in ("time", "stdio"):
                (Path(folder) / name).mkdir()
                (Path(folder) / name / "main.plexi").write_text("use page\n\ndef start() {\n    page.whole(7, 0)\n    page.show()\n}\n")
                done = self.plexi("run", Path(folder) / name)
                self.assertEqual((done.returncode, done.stdout.strip()), (0, "7"), done.stderr[-2000:])

    def test_run_of_a_game(self):
        """./plexi run of a game used to say nothing: now it names play"""
        game = HERE / "examples/pole"
        done = self.plexi("run", game)
        self.assertEqual(done.returncode, 1)
        self.assertIn(f"{game} is a game", done.stdout)
        self.assertIn(f"./plexi play {game}", done.stdout)

    def test_words(self):
        self.assertIn("./plexi play", self.plexi().stdout)
        self.assertEqual(self.plexi("nonsense").returncode, 1)
        self.assertIn("raylib", self.plexi("packages").stdout)

    def test_every_example(self):
        for game in sorted((HERE / "examples").iterdir()):
            if game.name == "detector" and not (game / "model.plexi").exists():
                continue                                # its model.plexi is made of a model that is not part of Plexi: get.sh
            self.assertIn("Nothing is wrong", self.plexi("check", game).stdout, game)


if __name__ == "__main__":
    unittest.main()
