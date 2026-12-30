"""./plexi test report     does the report count what really happens? (macOS only)"""
import re
import tempfile
import unittest
from pathlib import Path

from report import Report

GAME = """layout buttons { int left
 int right
 int up
 int down
 int fire
 vec3 luck }
layout box { float x
 float y
 float width
 float height
 vec3 color }
layout thing { vec3 place
 vec3 speed
 int kind
 float weight
 vec3 never }
memory { controls = buttons
 boxes = inbox for 10 box
 score = int
 far   = 4000000 int
 things = 1000 thing, packed by PACK }
def start() { score = 0 }
def update(float dt) {
 things.place = things.place + things.speed * dt
 things.weight = things.weight * 0.5 where kind == 0
 far.0 = far.0 + 1
}
"""


class Counting(unittest.TestCase):
    def test_every_access(self):
        for packing in ("field", "item"):
            with self.subTest(packing=packing), tempfile.TemporaryDirectory() as name:
                folder = Path(name)
                (folder / "t.plexi").write_text(GAME.replace("PACK", packing))
                report = Report(folder / "t.plexi", 100)
                report.say = lambda words="": report.out.append(words)
                report.part_time(report.build(folder))
                report.part_memory(folder)
                text = "\n".join(report.out)
                fields = {m[2]: (m[0], m[1]) for m in re.findall(r"([\d,]+) +([\d,]+) +[\d,]+ +[\d,]+   things\.(\w+)", text)}
                self.assertEqual(fields, {"place": ("3,000", "3,000"), "speed": ("3,000", "0"), "kind": ("1,000", "0"),
                                          "weight": ("1,000", "1,000")})
                self.assertRegex(text, r"9,00\d +[\d,]+ +\d+   t?m?a?i?n?.plexi:\d+ +things.place = things.place")

    def test_lines(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "t.plexi").write_text(GAME.replace("PACK", "field").replace("1000 thing", "1000000 thing"))
            report = Report(folder / "t.plexi", 300)
            report.say = lambda words="": report.out.append(words)
            report.part_lines(report.build(folder), folder)
            text = "\n".join(report.out)
            if "Nothing measured" in text:
                self.skipTest("no Xcode")
            shares = [float(s) for s in re.findall(r"([\d.]+)%  main.plexi:\d+ +things", text)]
            self.assertEqual(len(shares), 2, text)
            self.assertGreater(sum(shares), 80, text)


if __name__ == "__main__":
    unittest.main()
