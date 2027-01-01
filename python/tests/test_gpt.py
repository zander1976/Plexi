"""./plexi test gpt     examples/gpt: a small GPT trained from scratch. The loss falls by a clear margin, one core and all cores learn the same bits,
and the slope that the compiler writes through the helpers (attention, the MLP, the norms) is what moving a weight a little does"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
import selfhost
from compiler import read_files

EXAMPLE = selfhost.HERE / "examples/gpt"

NUDGE = """
def nudge(int which, int k, float by) {
    when which == 0 { wqkv.k.is = wqkv.k.is + by }
    when which == 1 { wo.k.is = wo.k.is + by }
    when which == 2 { w1.k.is = w1.k.is + by }
    when which == 3 { emb.k.is = emb.k.is + by }
}
def matters(int which, int k) -> float {
    out = wqkv.k.matters
    when which == 1 { out = wo.k.matters }
    when which == 2 { out = w1.k.matters }
    when which == 3 { out = emb.k.matters }
    return out
}
"""

# Weights of the attention (q and k of both layers, v, the way out), of the MLP, and a letter: which memory, which weight
WEIGHTS = [(0, 5), (0, 40 * 32 + 3), (0, 3072 + 7 * 32 + 1), (0, 3072 + 33 * 32 + 30), (0, 70 * 32 + 9), (1, 100), (1, 1024 + 517), (2, 1234), (3, 11 * 32 + 4)]

SLOPES = """use page

memory { pages = room for 100000 byte }

def start() {
    load pages from "made_up.txt" otherwise { stop "no text" }
    net.tokenize(pages)
    net.begin()
    count s below 30 {
        net.pick(s, 0, net.length)
        net.learn(0.003)
    }
    net.pick(77, 0, net.length)
    net.blames()
    WEIGHTS
}

def one(int which, int k) {
    said = net.matters(which, k)
    net.nudge(which, k, 0.01)
    net.think()
    more = net.mistake
    net.nudge(which, k, -0.02)
    net.think()
    less = net.mistake
    net.nudge(which, k, 0.01)
    page.number(said, 7, 0)
    page.words(" ")
    page.number((more - less) / 0.02, 7, 0)
    page.next()
    page.show()
}
"""


def run(home, flags=(), arguments=("small",)):
    program = play.build_plain(read_files(home), "gpt", home / "built", home, [*flags])
    return subprocess.run([program, *arguments], cwd=home, capture_output=True, text=True, errors="replace", check=True).stdout


def small(flags=(), ours=False):
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "examples/gpt"
        shutil.copytree(EXAMPLE, home)
        (Path(folder) / "docs").mkdir()
        shutil.copy(selfhost.HERE / "docs/REFERENCE.md", Path(folder) / "docs")
        if not ours:
            return run(home, flags)
        done = subprocess.run(["/bin/sh", str(selfhost.HERE / "selfhost/build.sh"), str(home), str(home / "ours")], capture_output=True, text=True,
                              env={**os.environ, "PLEXI_SILENT": "1"})
        assert done.returncode == 0, done.stdout + done.stderr
        return subprocess.run([home / "ours", "small"], cwd=home, capture_output=True, text=True, errors="replace", check=True).stdout


def number_after(text, words):
    return float(re.search(re.escape(words) + r" +(-?[\d.]+)", text).group(1))


class Gpt(unittest.TestCase):
    def test_it_learns_the_same_everywhere(self):
        """40 steps of Adam: the loss on text it never learned from falls from about ln 128 by more than 1.5 nats, and one core and all cores
        learn the same weights, to the last bit, and write the same text"""
        alone = small(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"])
        self.assertEqual(alone, small(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=1"]))
        start, end = number_after(alone, "held out at the start"), number_after(alone, "held out at the end")
        self.assertGreater(start, 4.5, alone)
        self.assertLess(end, start - 1.5, alone)
        self.assertLess(number_after(alone, "step    40  loss"), number_after(alone, "step     1  loss") - 1.5, alone)
        self.assertIn("weights hash ", alone)
        self.assertGreater(len(alone.split("it writes:\n")[1].strip()), 150)

    def test_our_own_compiler_says_the_same(self):
        """selfhost/build.sh alone builds it, helpers and all, and it learns the same weights, to the last bit, and writes the same text"""
        self.assertEqual(small(ours=True), small())

    def test_the_slope_through_attention(self):
        """After 30 steps, the blame that the compiler writes through block(l), attention(l) and mlp(l) is what moving a weight by 0.01 does:
        weights of q and k (the way back goes through the softmax of the scores), of v, of the way out of the attention, of the MLP and of a letter"""
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "slopes"
            home.mkdir()
            calls = "\n    ".join(f"one({which}, {k})" for which, k in WEIGHTS)
            (home / "main.plexi").write_text(SLOPES.replace("WEIGHTS", calls))
            (home / "net.plexi").write_text((EXAMPLE / "net.plexi").read_text() + NUDGE)
            (home / "made_up.txt").write_text("the cat sat on the mat. the dog sat on the log. a cat and a dog met on a mat by a log.\n" * 40)
            said = run(home, ["-DPLEXI_GPU=0"], ())
        pairs = [[float(x) for x in line.split()] for line in said.strip().split("\n")]
        self.assertEqual(len(pairs), len(WEIGHTS), said)
        self.assertGreater(sum(abs(blame) > 1e-3 for blame, _ in pairs), 5, said)
        for blame, real in pairs:
            self.assertAlmostEqual(blame, real, delta=3e-4 + 0.05 * abs(real), msg=said)


if __name__ == "__main__":
    unittest.main()
