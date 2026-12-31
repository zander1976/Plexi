"""The language models. Their words have to be the ones that MLX of Apple gives, and the files (0.7 and 2.3 GB) are not in git. So without them only the small part is tested."""
import json
import os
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
# The same question to Qwen3 4B (mlx_lm 0.32, greedy). MLX works in bfloat16 and Plexi in float32, and still every word is the same
QWEN_ANSWER = ("The sky appears blue because molecules in the atmosphere scatter blue light more than other colors due to its shorter "
               "wavelength. This scattered blue light reaches our eyes from all directions, making the sky appear blue during the day.")


def family(model):
    """llama or qwen3, as config.json says. None when there is no model"""
    try:
        return json.loads((model / "config.json").read_text())["model_type"]
    except (OSError, ValueError, KeyError):
        return None


def qwen():
    """Qwen3 4B: the one examples/talker/model points at, or one that Hugging Face keeps on this computer"""
    places = [TALKER / "model"]
    hub = Path(os.environ.get("HF_HOME", Path.home() / ".cache/huggingface")) / "hub/models--mlx-community--Qwen3-4B-Instruct-2507-4bit/snapshots"
    if hub.is_dir():
        places += sorted(hub.iterdir())
    return next((p for p in places if family(p) == "qwen3" and (p / "model.safetensors").exists()), None)


def run(files, home, flags=(), typed=""):
    with tempfile.TemporaryDirectory() as folder:
        program = play.build_plain(files, "talker", Path(folder) / "b", Path(folder), ["-w", *flags])
        return subprocess.run([program], cwd=home, input=typed, capture_output=True, text=True)


class Talker(unittest.TestCase):
    def test_json(self):
        with tempfile.TemporaryDirectory() as folder:
            thing = {"a": [1, 2.5, -3e-05], "b": {"c": "x\"y", "d": True}, "long name": 128000, "far": 2262920192, "last": None}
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
    page.words(" ")
    page.whole(json.whole_by(json.of(0, "far"), 4), 0)
    page.next()
    page.show()
}
"""
            (Path(folder) / "main.plexi").write_text(source)
            done = run(read_files(Path(folder)), folder)
        self.assertEqual((done.stdout.split(), done.stderr), (["100000.0", "250000.0", "-3.0", "128000", "-1", "565730048"], ""))

    @unittest.skipUnless(family(TALKER / "model") == "llama" and (TALKER / "model/model.safetensors").exists(), "no Llama here: sh examples/talker/get.sh")
    def test_same_words_as_mlx(self):
        done = run(read_files(TALKER), TALKER, typed=ASKED + "\n\n")
        self.assertEqual(done.stderr, "")
        self.assertIn(ANSWER, done.stdout)

    @unittest.skipUnless(qwen(), "no Qwen3 4B here: sh examples/talker/get.sh qwen")
    def test_qwen_same_words_as_mlx(self):
        """2.26 GB: more than an int can count in bytes, so places are kept in ints and halves. Scales in bfloat16, and each head made equally loud"""
        with tempfile.TemporaryDirectory() as home:
            (Path(home) / "model").symlink_to(qwen())
            done = run(read_files(TALKER), home, typed=ASKED + "\n\n")
        self.assertEqual(done.stderr, "")
        self.assertIn(QWEN_ANSWER, done.stdout)


if __name__ == "__main__":
    unittest.main()
