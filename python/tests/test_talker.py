"""The language model. Its words have to be the ones that MLX of Apple gives, and the file of 0.7 GB is not in git. So without it only the small part is tested."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).parents[2]
TALKER = HERE / "examples/talker"
# What mlx-lm says to the same with the same file, when it always takes the best word
ASKED = "Why is the sky blue? Answer in two sentences."
ANSWER = ("The sky appears blue because of a phenomenon called scattering, where sunlight is broken into its individual colors "
          "(red, orange, yellow, green, blue, and violet) and is scattered in all directions by the tiny molecules of gases in the "
          "atmosphere. The blue color is then what we see as the sky appears blue to our eyes.")


def run(files, home, flags=(), typed=""):
    with tempfile.TemporaryDirectory() as folder:
        program = play.build_plain(files, "talker", Path(folder) / "b", Path(folder), ["-w", *flags])
        return subprocess.run([program], cwd=home, input=typed, capture_output=True, text=True)


class Talker(unittest.TestCase):
    def test_json(self):
        with tempfile.TemporaryDirectory() as folder:
            thing = {"a": [1, 2.5, -3e-05], "b": {"c": "x\"y", "d": True}, "long name": 128000, "last": None}
            (Path(folder) / "a.json").write_text(json.dumps(thing))
            source = """use json
use page
def start() {
    json.open("a.json")
    list = json.of(0, "a")
    k = json.first(list)
    repeat until k < 0 {
        page.number(json.number(k) * 100000, 1, 0)
        page.words(" ")
        k = json.next(k)
    }
    page.whole(json.whole_of(0, "long name"), 0)
    page.words(" ")
    page.whole(json.of(json.of(0, "b"), "nobody"), 0)
    page.next()
    page.show()
}
"""
            (Path(folder) / "main.plexi").write_text(source)
            done = run(read_files(Path(folder)), folder)
        self.assertEqual((done.stdout.split(), done.stderr), (["100000.0", "250000.0", "-3.0", "128000", "-1"], ""))

    @unittest.skipUnless((TALKER / "model/model.safetensors").exists(), "no model here: sh examples/talker/get.sh")
    def test_same_words_as_mlx(self):
        done = run(read_files(TALKER), TALKER, typed=ASKED + "\n\n")
        self.assertEqual(done.stderr, "")
        self.assertIn(ANSWER, done.stdout)


if __name__ == "__main__":
    unittest.main()
