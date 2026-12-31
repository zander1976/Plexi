"""./plexi test lab     examples/lab: 256 carts learn to keep a pole up, with a network (policy gradient, the slope by the compiler) and without (cross-entropy)"""
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
LAB = HERE / "examples/lab"


def run(source, at, extra=()):
    with tempfile.TemporaryDirectory() as folder:
        program = play.build_plain(source, "it", Path(folder) / "built", at, [*extra])
        done = subprocess.run([program], cwd=folder, capture_output=True, text=True)
        return done.stdout, done.stderr


def seconds(said, name):
    line = next(line for line in said.split("\n") if line.startswith(name))
    return float(next(word for word in line.split() if "." in word))


def rounds(said, after):
    lines = said.split("\n")
    at = next(i for i, line in enumerate(lines) if line.startswith(after))
    out = []
    for line in lines[at + 1:]:
        if not line.startswith("  round"):
            break
        out.append(float(line.split()[2]))
    return out


class Lab(unittest.TestCase):
    def test_learns_to_balance(self):
        said, wrong = run(read_files(LAB), LAB, ["-fsanitize=address,undefined"])
        self.assertEqual(wrong, "")
        self.assertEqual(seconds(said, "by hand"), 20)                  # the controller of examples/pole keeps all 256 up for 20 seconds
        learned = rounds(said, "policy,")
        self.assertLess(learned[0], 5)                                  # after 5 rounds it still falls within seconds
        self.assertEqual(seconds(said, "policy "), 20)                  # and after 60 none falls
        tried = rounds(said, "evolve,")
        self.assertEqual(seconds(said, "evolve "), 20)
        self.assertEqual(tried[-1], 20)

    def test_the_same_every_time(self):
        """Luck has a key, so two runs are the same to the last digit. And on one core the same as on all"""
        first, _ = run(read_files(LAB), LAB)
        again, _ = run(read_files(LAB), LAB)
        alone, _ = run(read_files(LAB), LAB, ["-DPLEXI_THREADS=1"])
        clean = lambda said: [line for line in said.split("\n") if " ms" not in line]
        self.assertEqual(clean(first), clean(again))
        self.assertEqual(clean(first), clean(alone))

    def test_a_group_with_an_each(self):
        """A function that takes a whole group, with an `each` inside that writes fields without a dot. Its names stay as they are"""
        source = """layout cart {
    float wanted
    float place
}
memory {
    all = 4 cart
    told = 4 float
}
use page
def step(many float given) {
    each all as it at i { wanted = given.i }
    each all as it for 0.5 { place' = it.wanted }
}
def start() {
    each told as x at i { x = as_float(i) }
    step(told)
    page.number(all.3.place, 2, 0)
    page.show()
}
"""
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "main.plexi").write_text(source)
            program = play.build_plain(read_files(Path(folder)), "it", Path(folder) / "built", Path(folder))
            done = subprocess.run([program], capture_output=True, text=True)
        self.assertEqual(done.stderr, "")
        self.assertEqual(done.stdout.split(), ["1.50"])


if __name__ == "__main__":
    unittest.main()
