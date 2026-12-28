"""python3 test_package.py     packages, and whether a wrong way to do something is really found"""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import package
from package import HERE, Trouble

CROWD = HERE / "packages/crowd"

# (way, what to break, what it becomes)
BREAKS = [
    ("grid", "or (far == how_far and i < best)", ""),                                   # equally close
    ("grid", "(as_float(ring) - 1.01) * size", "(as_float(ring) + 0.5) * size"),        # stops too soon
    ("grid", "when whole == 0 { x = x + 1 }", "when whole == 0 { x = x + 2 }"),         # leaves out squares
    ("grid", "cell = column(people.i.place.x) + row", "cell = column(people.i.place.y) + row"),
    ("strips", "when middle + ring < strips_across and ring > 0", "when middle + ring < strips_across and ring > 1"),
    ("strips", "    first = -1\n", ""),                                                 # remembers the crowd before
    ("strips", "(as_float(ring) - 1.01) * size", "as_float(ring) * size"),
    ("mixed", "when size_of_list == 0 { }", "when size_of_list < 2 { }"),
    ("lists", "after.i = -1", "after.i = i - 1"),
    ("lists", "when people.i.kind == wanted {", "when people.i.kind >= wanted {"),
    ("lists", "when best < 0 or far < how_far {", "when best < 0 or far <= how_far {"),
]


class Trials(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.folder = Path(self.temporary.name) / "crowd"
        shutil.copytree(CROWD, self.folder)
        self.said = []

    def tearDown(self):
        self.temporary.cleanup()

    def test_all_are_right(self):
        self.assertTrue(package.try_ways(self.folder, say=self.said.append), self.said)
        self.assertEqual(len(self.said), 5)

    def test_every_planted_bug_is_found(self):
        for way, old, new in BREAKS:
            with self.subTest(way=way, old=old):
                text = (CROWD / f"ways/{way}.tiny").read_text()
                self.assertEqual(text.count(old), 1)
                for path in (self.folder / "ways").iterdir():
                    path.unlink()
                (self.folder / f"ways/{way}.tiny").write_text(text.replace(old, new))
                self.assertFalse(package.try_ways(self.folder, say=self.said.append), "this bug was not found")


class Adding(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.place = Path(self.temporary.name)
        self.game = self.place / "game"
        self.game.mkdir()
        self.said = []

    def tearDown(self):
        self.temporary.cleanup()

    def say(self, words):
        self.said.append(words)

    def git(self, *words):
        subprocess.run(["git", "-C", str(self.place / "dice"), "-c", "user.name=t", "-c", "user.email=t@example.com",
                        "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *words], check=True, capture_output=True)

    def dice(self, sides):
        folder = self.place / "dice"
        folder.mkdir(exist_ok=True)
        (folder / "dice.tiny").write_text(f"def roll(int who, int now) -> int {{ return as_int(luck(who, now) * {sides}) + 1 }}\n")
        return folder

    def test_a_folder(self):
        package.add(self.game, str(CROWD), say=self.say)
        self.assertTrue(package.check(self.game, self.say))
        file = self.game / "packages/crowd/ways/grid.tiny"
        file.write_text(file.read_text() + "\n// only a comment\n")
        self.assertFalse(package.check(self.game, self.say))
        self.assertIn("CHANGED", self.said[-1])
        with self.assertRaisesRegex(Trouble, "somebody changed it"):        # so their work is not thrown away
            package.add(self.game, str(CROWD), say=self.say)

    def test_versions_from_git(self):
        folder = self.dice(6)
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "six")
        self.git("tag", "v1")
        self.dice(20)
        self.git("commit", "-qam", "twenty")
        inside = self.game / "packages/dice/dice.tiny"
        package.add(self.game, str(folder), say=self.say)
        self.assertIn("* 20", inside.read_text())
        package.add(self.game, str(folder), "v1", say=self.say)
        self.assertIn("* 6", inside.read_text())
        self.assertFalse((self.game / "packages/dice/.git").exists())
        lock = package.read_lock(self.game)["dice"]
        self.assertRegex(lock["version"], "^[0-9a-f]{40}$")
        self.assertTrue(package.check(self.game, self.say))
        with self.assertRaisesRegex(Trouble, "git"):
            package.add(self.game, str(folder), "v7", say=self.say)

    def test_what_is_refused(self):
        folder = self.dice(6)
        for source, version in (("--upload-pack=x", None), (str(folder), "--force"), (str(folder), "v1")):
            with self.subTest(source=source, version=version), self.assertRaises(Trouble):
                package.add(self.game, source, version, say=self.say)
        (folder / "secret").symlink_to("/etc/hosts")
        with self.assertRaisesRegex(Trouble, "is a link"):
            package.add(self.game, str(folder), say=self.say)
        self.assertFalse((self.game / "packages").exists())

    def test_what_it_can_reach(self):
        cases = {"def f() -> int { return 1 }": [],
                 "memory { a = room for 9 byte }\ndef f() { load a from \"x\" otherwise { } }": ["reads files"],
                 "memory { a = room for 9 byte }\ndef f() { save a to \"x\" otherwise { stop \"no\" } }": ["writes files", "can stop the game"],
                 "outside gl { def f() }": ["runs C code (gl), which can do anything"]}
        for text, wanted in cases.items():
            self.assertEqual(package.reaches(text), wanted)


if __name__ == "__main__":
    unittest.main()
