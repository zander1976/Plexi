"""./plexi test examples     an example is found by its name, wherever it is, and under its old name too (python/where.py)"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import where

HERE = Path(__file__).resolve().parent.parent.parent
PROGRAM = 'use page\n\ndef start() {\n    page.words("this is NAME")\n    page.show()\n}\n'
GAME = "use raylib\n\nmemory {\n    over = bool\n    frames = int\n}\n\ndef listen() {\n    frames = frames + 1\n    over = frames > 5\n}\n\ndef draw() {\n    raylib.begin(80, 60, \"NAME\", vec3(0, 0, 0))\n    raylib.show()\n}\n"


class Where(unittest.TestCase):
    """Made-up examples: curb at the top, lqr and two times twin in folders of a field, and ball, a game"""
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name).resolve()
        self.home = self.top / "examples"
        for name in ("curb", "control/lqr", "control/twin", "physics/twin"):
            self.make(name, PROGRAM)
        self.make("games/ball", GAME)
        (self.home / "control/lqr/model.plexi").write_text("def one() -> int { return 1 }\n")
        (self.home / "games/alone.plexi").write_text(PROGRAM.replace("NAME", "alone"))
        before = os.getcwd()
        os.chdir(self.top)
        self.addCleanup(os.chdir, before)
        self.old = dict(where.NEW_NAMES), dict(where.GONE)
        self.addCleanup(lambda: (where.NEW_NAMES.clear(), where.NEW_NAMES.update(self.old[0]), where.GONE.clear(), where.GONE.update(self.old[1])))
        where.NEW_NAMES.update({"control": "lqr", "older": "control"})
        where.GONE["steps_"] = "Now: ./plexi other"

    def make(self, name, text):
        (self.home / name).mkdir(parents=True)
        (self.home / name / "main.plexi").write_text(text.replace("NAME", Path(name).name))

    def found(self, text):
        return Path(where.program(text, self.home)).absolute()

    def test_every(self):
        self.assertEqual([p.relative_to(self.home).as_posix() for p in where.every(self.home)],
                         ["control/lqr", "control/twin", "curb", "games/alone.plexi", "games/ball", "physics/twin"])

    def test_by_name(self):
        lqr = self.home / "control/lqr"
        for text in ("lqr", "examples/lqr", "./examples/lqr", "examples/control/lqr", "examples/physics/lqr", "examples/control", "examples/control/", "control", "examples/older", self.home / "lqr", self.home / "control"):
            with self.subTest(text=text):
                self.assertEqual(self.found(str(text)), lqr)
        self.assertEqual(self.found("examples/control/model.plexi"), lqr / "model.plexi")
        self.assertEqual(self.found("examples/alone.plexi"), self.home / "games/alone.plexi")
        self.assertEqual(self.found("examples/curb"), self.home / "curb")

    def test_what_is_not_an_example(self):
        for text in ("nothing", "examples/nothing", "examples", "my/curb", "/curb", str(self.top), str(self.home), "examples/curb/nothing.plexi"):
            with self.subTest(text=text):
                self.assertEqual(where.program(text, self.home), text)

    def test_two_of_one_name(self):
        with self.assertRaises(where.NotFound) as wrong:
            where.program("examples/twin", self.home)
        self.assertEqual(str(wrong.exception), "there are 2 examples called twin: examples/control/twin, examples/physics/twin. Write which one")
        self.assertEqual(self.found(str(self.home / "physics/twin")), self.home / "physics/twin")

    def test_gone(self):
        with self.assertRaises(where.NotFound) as wrong:
            where.program("examples/steps_", self.home)
        self.assertEqual(str(wrong.exception), "examples/steps_ is not there any more. Now: ./plexi other")

    def plexi(self, *words):
        return subprocess.run([HERE / "plexi", *map(str, words)], capture_output=True, text=True, cwd=self.top, env={**os.environ, "PLEXI_SILENT": "1", "PLEXI_EXAMPLES": str(self.home)}, timeout=100)

    def test_the_commands(self):
        """The front door itself, started in the folder of the made-up examples"""
        done = self.plexi("run", "examples/lqr")
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "this is lqr"), done.stderr)
        self.assertIn("examples/lqr is examples/control/lqr now", done.stderr)
        self.assertEqual(self.plexi("run", "examples/control/lqr").stderr, "")
        for words in (("check", "examples/lqr"), ("check", "lqr"), ("check", "examples/curb")):
            self.assertEqual(self.plexi(*words).stdout.strip(), "Nothing is wrong.", words)
        done = self.plexi("run", "examples/twin")
        self.assertEqual(done.returncode, 1)
        self.assertIn("examples/control/twin, examples/physics/twin", done.stdout)
        for words in (("see", "--cores", "2", "examples/lqr", "start()", "--no-try"), ("vm", "examples/lqr", "start()"), ("contract", "examples/lqr"), ("machine", "examples/ball"), ("layout", "examples/alone.plexi")):
            with self.subTest(words=words):
                done = self.plexi(*words)
                self.assertEqual(done.returncode, 0, done.stdout[-800:] + done.stderr[-800:])
        for words in (("play", "examples/ball", 20, self.top / "a.png"), ("record", "examples/ball", self.top / "a.tape"), ("read", "examples/ball", 1)):
            with self.subTest(words=words):
                self.assertIn("examples/ball is examples/games/ball now", self.plexi(*words).stderr)


class Ours(unittest.TestCase):
    def test_no_two_have_one_name(self):
        names = [path.name for path in where.every()]
        self.assertEqual(sorted(names), sorted(set(names)))
        self.assertGreaterEqual(len(names), 78)

    def test_new_names(self):
        """Every old name leads to one that is there"""
        for old in where.NEW_NAMES:
            self.assertTrue(where.is_program(where.example(old)), old)
            self.assertNotIn(old, [path.name for path in where.every()])


class Filters(unittest.TestCase):
    def test_the_notes(self):
        """examples/filters: the three notes in the noise (tones.plexi), and each filter keeps its own"""
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "filters"
            shutil.copytree(where.example("filters"), home)
            done = subprocess.run([HERE / "plexi", "run", home], capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            self.assertTrue((home / "tones.svg").exists() and (home / "filters.svg").exists())
        notes = [float(line) for line in done.stdout.splitlines() if re.fullmatch(r" +[\d.]+", line)]
        kept = [float(x) for x in re.findall(r"^(?:low|high|band) pass.* ([\d.]+) +0\.0000000$", done.stdout, re.M)]
        for found, right in ((notes, (440, 659.26, 1046.5)), (kept, (440, 1046.5, 659.26))):
            self.assertEqual(len(found), 3, done.stdout)
            for a, b in zip(found, right):
                self.assertAlmostEqual(a, b, delta=0.1)


if __name__ == "__main__":
    unittest.main()
