"""./plexi test jepa     examples/jepa: JEPA on made-up moving dots. From frames 1 to 3 guess the summary of frame 4, which a slow copy of the encoder
(teach.follow) makes, with `without slope` on it and VICReg (teach.vicreg) on the guesses. The loss falls, the summaries stay spread, and a straight
line from them finds where the dot is and how fast it goes better than from the encoder it began with. Without `without slope`, and the same weights on
both sides, it collapses, and teach.watch says so"""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
JEPA = HERE / "examples/jepa"


def run(main, extra=()):
    files = {**read_files(JEPA), "main": main}
    with tempfile.TemporaryDirectory() as folder:
        program = play.build_plain(files, "it", Path(folder) / "built", JEPA, [*extra])
        done = subprocess.run([program], cwd=folder, capture_output=True, text=True)
        return done.stdout, done.stderr


def steps(said):
    return [tuple(float(x) for x in found) for found in re.findall(r"^step \d+: guessing ([\d.]+), vicreg ([\d.]+), spread of the target ([\d.]+)", said, re.M)]


def probe(said, name):
    line = next(line for line in said.split("\n") if line.startswith(name + " "))
    return [float(x) for x in line.split()[1:]]


class Jepa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.main = (JEPA / "main.plexi").read_text()
        cls.said, cls.wrong = run(cls.main)

    def test_learns_without_collapse(self):
        self.assertEqual(self.wrong, "")
        got = steps(self.said)
        self.assertEqual(len(got), 7)
        self.assertLess(got[-1][0], got[0][0] / 10)                     # the guess of the summary of frame 4 gets 10 times better
        self.assertTrue(all(spread > 0.15 for _, _, spread in got))     # and the summaries stay apart
        self.assertGreater(got[-1][2], got[0][2])
        self.assertNotIn("collapse", self.said)

    def test_probe_beats_random(self):
        learned, random = probe(self.said, "learned"), probe(self.said, "random")
        self.assertEqual(len(learned), 4)
        for one, other in zip(learned, random, strict=True):            # x, y, speed x, speed y: R squared on rows it never saw
            self.assertGreater(one, other + 0.03)
        self.assertGreater(min(learned[:2]), 0.9)

    def test_the_same_on_one_core_and_all(self):
        """PLEXI_THREADS=0 never uses more than one core, =1 always all of them"""
        alone, _ = run(self.main, ["-DPLEXI_THREADS=0"])
        all_cores, _ = run(self.main, ["-DPLEXI_THREADS=1"])
        self.assertEqual(self.said, alone)
        self.assertEqual(self.said, all_cores)

    def test_without_slope_is_what_keeps_it_apart(self):
        """The target by the encoder itself, not the slow copy, and no VICReg. With without slope it learns as with a copy that keeps nothing of itself
        (keep = 0). Without it the slope pulls both sides to one point: teach.watch says so, with the step, and the probe finds little"""
        same = self.main.replace("constant spread_weight = 0.1 ", "constant spread_weight = 0.0 ").replace("slow.(k * 65", "enc.(k * 65")
        stopped, _ = run(same)
        copy, _ = run(self.main.replace("constant spread_weight = 0.1 ", "constant spread_weight = 0.0 ").replace("constant keep = 0.99 ", "constant keep = 0.0  "))
        self.assertEqual(stopped, copy)
        self.assertNotIn("collapse", stopped)
        loose, wrong = run(same.replace("without slope target", "target"))
        self.assertEqual(wrong, "")
        self.assertRegex(loose, r"step \d+: the embeddings collapse")
        self.assertLess(steps(loose)[-1][2], 0.05)
        self.assertLess(probe(loose, "learned")[0], probe(loose, "random")[0])

    def test_the_slope_of_vicreg(self):
        """teach.vicreg_slope against a difference of teach.vicreg: 6 rows of 4, spread under 1 and going together, so both parts count"""
        main = """use teach
use page
memory {
    z = 24 float
    pull = 24 float
    moved = 24 float
    lines = room for 4000 byte
}
def start() {
    each z as x at i { x = luck(i, 3) * 2 - 1 + luck(i / 4, 4) }
    teach.vicreg_slope(z, 6, 4, into pull)
    count i below 24 {
        each moved as m at j { m = z.j }
        moved.i = z.i + 0.005
        up = teach.vicreg(moved, 6, 4)
        moved.i = z.i - 0.005
        down = teach.vicreg(moved, 6, 4)
        add "${pull.i, 5} ${(up - down) / 0.01, 5}", newline to lines
    }
    page.piece(lines, 0, count(lines))
    page.show()
}"""
        said, wrong = run(main)
        self.assertEqual(wrong, "")
        pairs = [[float(x) for x in line.split()] for line in said.strip().split("\n")]
        self.assertEqual(len(pairs), 24)
        self.assertGreater(max(abs(a) for a, _ in pairs), 0.01)
        for a, b in pairs:
            self.assertAlmostEqual(a, b, delta=0.002)


if __name__ == "__main__":
    unittest.main()
