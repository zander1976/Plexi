"""./plexi test lab     examples/lab: 4096 carts learn to keep a pole up, with a network (policy gradient, the slope by the compiler) and without (cross-entropy),
and 4096 cars learn to stay in their lane with the same network. The worlds are those of packages/worlds, that examples/pole plays"""
import re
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


def learned_after(said, name):
    line = next(line for line in said.split("\n") if line.startswith(name))
    return int(re.search(r"all up after round (\d+)", line).group(1))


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
        """A seeded run that has to get better: from poles that fall at once to all 4096 up for 20 seconds, and the same for the cars"""
        said, wrong = run(read_files(LAB), LAB, ["-fsanitize=address,undefined"])
        self.assertEqual(wrong, "")
        self.assertEqual(seconds(said, "by hand"), 20)                  # the controller of examples/pole keeps all 4096 up for 20 seconds
        learned = rounds(said, "policy,")
        self.assertLess(learned[0], 1)                                  # before it learned, every pole falls within a second
        self.assertLess(learned[1], 5)                                  # and after 5 rounds still within seconds
        self.assertEqual(seconds(said, "policy "), 20)                  # then none falls any more
        self.assertLessEqual(learned_after(said, "policy "), 30)
        playing = [line for line in said.split("\n") if line.endswith("degrees") or line.endswith("fell")]
        self.assertEqual(len(playing), 40)                              # the network plays one cart for 20 seconds, and is shoved twice
        self.assertFalse(any("fell" in line for line in playing))
        self.assertEqual(seconds(said, "evolve "), 20)
        self.assertEqual(rounds(said, "evolve,")[-1], 20)
        on_road = rounds(said, "road,")
        self.assertLess(on_road[0], 1)
        self.assertEqual(seconds(said, "road "), 20)
        self.assertLessEqual(learned_after(said, "road "), 30)

    def test_the_same_every_time(self):
        """Luck has a key, so two runs are the same to the last digit. And on one core the same as on all. PLEXI_THREADS=0 never uses more
        than one core, =1 always uses all of them (python/compiler/threads.c), and without it plexi picks"""
        first, _ = run(read_files(LAB), LAB)
        again, _ = run(read_files(LAB), LAB)
        alone, _ = run(read_files(LAB), LAB, ["-DPLEXI_THREADS=0"])
        all_cores, _ = run(read_files(LAB), LAB, ["-DPLEXI_THREADS=1"])
        clean = lambda said: [line for line in said.split("\n") if " ms" not in line]
        self.assertEqual(clean(first), clean(again))
        self.assertEqual(clean(first), clean(alone))
        self.assertEqual(clean(first), clean(all_cores))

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

    def test_pole_starts_again(self):
        """R in examples/pole calls cart.again(): every cart stands in the middle again, and the controllers keep their numbers"""
        main = """use page

constant step = 0.0166667

def start() {
    cart.tune(80, 20)
    count t below 200 {
        cart.push_all(9)
        cart.go_to(1)
        cart.move()
    }
    page.number(cart.carts.1440.place, 2, 0)
    page.next()
    cart.again()
    shown = cart.carts.1440
    page.number(shown.place, 2, 0)
    page.number(shown.lean, 2, 10)
    page.number(cart.goal, 2, 20)
    page.number(cart.tunes.1440.for_lean, 2, 30)
    page.show()
}
"""
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "main.plexi").write_text(main)
            (Path(folder) / "cart.plexi").write_text((HERE / "examples/pole/cart.plexi").read_text())
            program = play.build_plain(read_files(Path(folder)), "it", Path(folder) / "built", Path(folder))
            done = subprocess.run([program], capture_output=True, text=True)
        self.assertEqual(done.stderr, "")
        before, after = done.stdout.strip().split("\n")
        self.assertNotEqual(before.strip(), "0.00")
        self.assertEqual(after.split(), ["0.00", "0.05", "0.00", "80.00"])


if __name__ == "__main__":
    unittest.main()
