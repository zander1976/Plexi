"""python3 test_evolve.py     finding what fits a game best, without ever changing the game"""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from choices import Choices
from compiler import CompileError
from evolve import Arena
from play import HERE, build


class Evolving(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.game = Path(self.temporary.name) / "flies"
        shutil.copytree(HERE / "packages/crowd/example", self.game)
        (self.game / "chosen.toml").unlink(missing_ok=True)
        main = self.game / "main.tiny"
        main.write_text(main.read_text().replace("constant fireflies = 6000", "constant fireflies = 900"))
        shutil.copytree(HERE / "packages/crowd", self.game / "packages/crowd")
        self.said = []

    def tearDown(self):
        self.temporary.cleanup()

    def rehearse(self, chosen):
        folder = Path(self.temporary.name) / "built"
        program = build(chosen.files(self.game), "flies", folder, chosen.flags(), self.game, True, chosen.change)
        return subprocess.run([program, "300"], check=True, capture_output=True, text=True, cwd=self.game).stdout

    def test_finds_something_better_and_the_game_stays_the_same(self):
        chosen, times = Arena(self.game, "fast", self.said.append).run()
        self.assertIn(chosen.ways.get("crowd"), ("grid", "strips", "mixed", "lists"), self.said)
        self.assertLess(times[1], times[0] * 0.7)
        chosen.write(self.game, ["a test"])
        again = Choices.read(self.game)
        self.assertEqual(again, chosen)
        self.assertEqual(self.rehearse(again), self.rehearse(Choices()))

    def test_a_cheat_is_thrown_out(self):
        """Never looking is the fastest way of all."""
        for way in (self.game / "packages/crowd/ways").iterdir():
            way.unlink()
        simple = (self.game / "packages/crowd/crowd.tiny").read_text()
        cheat = simple.replace("find people as it where kind == wanted nearest apart(here, it.place) { best = it }", "")
        self.assertNotEqual(cheat, simple)
        (self.game / "packages/crowd/ways/cheat.tiny").write_text(cheat)
        with self.assertRaisesRegex(CompileError, "this changed the game.*crowd works by cheat"):
            Arena(self.game, "fast", self.said.append).run()

    def test_only_ways_with_the_same_answer(self):
        about = self.game / "packages/crowd/package.toml"
        about.write_text(about.read_text().replace("same_answer = true", "same_answer = false"))
        self.assertFalse([name for name, _ in Arena(self.game, "fast").genes if "works by" in name])
        with self.assertRaisesRegex(CompileError, "could change the game"):
            Choices(ways={"crowd": "grid"}).files(self.game)

    def test_bad_files(self):
        for text in ("oops", "[ways]\n[ways]", "colour = 1", '[switches]\nthreads = 7', '[switches]\nspeed = 1', 'optimize = "-fplugin=x"',
                     '[packing]\n"a.b" = "bag"', '[ways]\ncrowd = "nothing"', '[ways]\ncrowd = "../../crowd"'):
            (self.game / "chosen.toml").write_text(text)
            with self.subTest(text=text), self.assertRaisesRegex(CompileError, "chosen.toml"):
                Choices.read(self.game).files(self.game)
        (self.game / "chosen.toml").write_text('[packing]\n"gone.long_ago" = "item"\n')      # that does not matter
        self.assertTrue(self.rehearse(Choices.read(self.game)))


if __name__ == "__main__":
    unittest.main()
