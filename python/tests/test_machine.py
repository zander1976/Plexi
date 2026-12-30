"""./plexi test machine     machine.py says what clang really made. Needs clang."""
import tempfile
import unittest
from pathlib import Path

from machine import Machine, is_many, meaning_of, take_apart
from play import HERE

GAME = """layout dot { float x
    float speed }
memory { dots = 4096 dot, packed by field
    levels = room for 10 int
    total = float
    n = int }
def start() { }
def update(float dt) {
    dots.x = dots.x + dots.speed
    total = root(total)
    n = n + 1
    in order dots as d nearest d.x { n = n + 1 }
    save levels to "nowhere" otherwise { }
}
memory { boxes = room for 1 box
    controls = buttons
    score = int }
layout box { float x
    float y
    float width
    float height
    vec3 color }
layout buttons { int left
    int right
    int up
    int down
    int fire
    vec3 luck }
"""


class Machines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = Path(tempfile.mkdtemp())
        (folder / "small.plexi").write_text(GAME)
        cls.machine = Machine(folder / "small.plexi")

    def at(self, text):
        return "main", next(i for i, line in enumerate(GAME.splitlines(), 1) if text in line)

    def test_finds_the_line(self):
        self.assertTrue(any("sqrt" in text for text in sum(self.machine.of_line(self.at("root")).values(), [])))
        self.assertEqual(self.machine.words_of(self.at("root"))[3], 1)
        self.assertGreater(self.machine.words_of(self.at("dots.speed"))[5], 0)          # many at once
        self.assertEqual(self.machine.words_of(self.at("layout dot"))[0], 0)
        self.assertIn("It never asks the system for anything", self.machine.one_line(self.at("n = n + 1")))

    def test_what_goes_to_the_system(self):
        self.assertEqual(self.machine.asked_by(self.at("n = n + 1")), set())
        self.assertEqual(self.machine.asked_by(self.at("nearest d.x")), {"memory from the heap"})
        self.assertIn("files", self.machine.asked_by(self.at("save levels")))
        self.assertIn("other cores", self.machine.asked_by(self.at("dots.speed")))

    def test_the_c_in_between(self):
        text = self.machine.one_line(self.at("root"))
        self.assertIn("In C", text)
        self.assertLess(text.index("In C"), text.index("root_("))
        self.assertLess(text.index("root_("), text.index("For the processor"))
        self.assertNotIn("n_data", text.partition("For the processor")[0])         # nothing of another line

    def test_words(self):
        for text, kind, many in (("ldr s0, [x8]", "read", False), ("ldp q0, q1, [x8]", "read", True), ("fadd.4s v0, v0, v1", "math", True),
                                 ("fdiv s1, s2, s3", "slow", False), ("b.ne LBB1_2", "jump", False), ("bl _malloc", "call", False),
                                 ("movups %xmm0, (%rax)", "move", True), ("vaddps %ymm0, %ymm1, %ymm2", "math", True), ("mov w0, #1", "move", False)):
            with self.subTest(text=text):
                self.assertEqual((meaning_of(text)[0], is_many(text)), (kind, many))

    def test_code_inside_other_code(self):
        found = take_apart("_a:\n\t.loc\t1 5 0 ; near.c:5:1 @[ orcs.plexi:7:2 @[ main.plexi:9:1 ] ]\n\tadd\tx0, x0, #1\n\tbl\t_b\n")
        self.assertEqual(dict(found["a"].lines), {("orcs", 7): ["add x0, x0, #1", "bl _b"]})

    def test_every_line_of_a_game(self):
        text = Machine(HERE / "examples/jam").one_file("jam")
        self.assertEqual(len(text.splitlines()), len((HERE / "examples/jam/jam.plexi").read_text().splitlines()) + 2)


if __name__ == "__main__":
    unittest.main()
