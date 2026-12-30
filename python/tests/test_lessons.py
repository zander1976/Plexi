"""./plexi test lessons     the lessons run, both ways give the same answer, and what they say about plexi is true"""
import tempfile
import unittest
from pathlib import Path

from compiler import understand
from lessons import lessons, measure, verdict
from machine import Machine, is_many


class Lessons(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual([one.number for one in lessons()], list(range(1, len(lessons()) + 1)))

    def test_every_lesson(self):
        """Not which way is faster, because that is a question for each computer. That is what lessons.py is for."""
        for one in lessons():
            with self.subTest(lesson=one.title):
                self.assertEqual(set(one.code), {"setup", "a", "b", "plexi"})
                self.assertIn("**Take this to C:**", one.why)
                understand(one.code["plexi"])
                a, b, answer_a, answer_b = measure(one)
                self.assertGreater(min(a, b), 0)
                if one.number == 5:
                    self.assertNotEqual(answer_a, answer_b)             # that is what it is about
                    self.assertAlmostEqual(answer_a / answer_b, 1, 4)
                else:
                    self.assertEqual(answer_a, answer_b)

    def test_words(self):
        self.assertEqual(verdict(1, 1.05)[0], None)
        self.assertEqual(verdict(1, 3), ("a", "a is 3.0 times faster."))
        self.assertEqual(verdict(4, 2), ("b", "b is 2.0 times faster."))

    def test_where_needs_no_jump(self):
        """Lesson 4 says when clang can do this without one, and when not."""
        code = next(one for one in lessons() if one.number == 4).code["plexi"]
        more = ("\ndef start() { }\ndef update(float dt) { burn() }\nmemory { boxes = room for 1 box\n controls = buttons\n score = int }\n"
                "layout box { float x\n float y\n float width\n float height\n vec3 color }\n"
                "layout buttons { int left\n int right\n int up\n int down\n int fire\n vec3 luck }\n")
        line = next(i for i, text in enumerate(code.splitlines(), 1) if "where life" in text)
        for packing, at_once in (("field", True), ("item", False)):
            with self.subTest(packing=packing), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "small.plexi"
                path.write_text(code.replace("packed by field", f"packed by {packing}") + more)
                found = Machine(path).of_line(("main", line))
                self.assertEqual(any(sum(map(is_many, lines)) > 4 for lines in found.values()), at_once, found)


if __name__ == "__main__":
    unittest.main()
