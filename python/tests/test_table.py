"""./plexi test table     packages/table, packages/page and packages/chart, and examples/survey against Python: a program that is not a game"""
import csv
import io
import random
import re
import statistics
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
SHOW = """use table
use page
def start() {
    table.open("t.csv")
    page.whole(table.rows(), 0)
    page.words(" ")
    page.whole(table.across, 0)
    page.next()
    count r from 0 to table.rows() { count c below table.across {
        it = table.cell_at(r, c)
        page.words("<")
        page.piece(table.letters, it.from, it.long)
        page.words(">")
        when table.is_number(r, c) { page.number(table.number(r, c), 3, 0) }
        page.next()
    } }
    page.show()
}
"""


def run(source, files=None, at=None, extra=("-fsanitize=address,undefined",)):
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        for name, text in (files or {}).items():
            (folder / name).write_bytes(text.encode())
        if isinstance(source, str):
            (folder / "main.plexi").write_text(source)
            source = read_files(folder)
        program = play.build_plain(source, "it", folder / "built", at or folder, [*extra])
        done = subprocess.run([program], cwd=at or folder, capture_output=True, text=True)
        return done.stdout, done.stderr


class Table(unittest.TestCase):
    def test_all_kinds_of_files(self):
        for text in ("a,b\n1,2\n", "a,b\n1,2", "a;b;c\n1.5; x y ;-3\n\n4;5;6\n", 'name,n\n"Bob, B.",7\n"",8\n', "a\tb\r\n1\t2,5\r\n", "a,b\n,\n , \n", "one\n1\n2\n", "a,b,c\n1,,3\n", "a\r\n7\r\n\r\n8\r\n"):
            with self.subTest(text=text):
                between = max(",;\t", key=lambda c: text.split("\n")[0].count(c))
                rows = [[cell.strip() for cell in row] for row in csv.reader(io.StringIO(text, newline=""), delimiter=between, skipinitialspace=False) if row]
                said, wrong = run(SHOW, {"t.csv": text})
                self.assertEqual(wrong, "")
                lines = said.split("\n")
                self.assertEqual(lines[0], f"{len(rows) - 1} {len(rows[0])}")
                for cell, line in zip([c for row in rows for c in row], lines[1:]):
                    is_number = cell.replace("-", "", 1).replace(".", "", 1).isdigit()
                    self.assertEqual(line, f"<{cell}>" + (f"{float(cell):.3f}" if is_number else ""))

    def test_what_is_wrong(self):
        self.assertIn("equally long", run(SHOW, {"t.csv": "a,b\n1,2\n3\n"})[1])
        self.assertIn("no such table", run(SHOW)[1])
        self.assertIn("no column", run(SHOW.replace("page.show()", 'x = table.column("c")\n page.whole(x, 0)'), {"t.csv": "a,b\n1,2\n"})[1])

    def test_numbers_on_a_page(self):
        luck = random.Random(4)
        cases = [(0.0, 0), (0.0, 2), (-0.001, 2), (0.05, 1), (9.99, 1), (-9.96, 1), (99.5, 0), (123456, 2), (-0.5, 0), (1e12, 1)] + [(luck.uniform(-3000, 3000), luck.randrange(4)) for _ in range(60)]
        text = "use page\ndef start() {\n" + "".join(f"page.number({x:.6f}, {digits}, 12)\n page.next()\n" for x, digits in cases) + \
            "".join(f"page.whole({n}, 12)\n page.next()\n" for n in (0, -7, 10, -10, 99, 2147483647)) + "page.whole(-2147483647 - 1, 12)\n page.next()\n page.show()\n}\n"
        said, wrong = run(text)
        self.assertEqual(wrong, "")
        for (x, digits), line in zip(cases, said.split("\n")):
            self.assertEqual(len(line), 12)
            if x > 1e9:
                self.assertEqual(line.strip(), "too big")
            else:
                self.assertLessEqual(abs(float(line) - x), 0.5001 / 10 ** digits + 0.0002, (x, digits, line))
                self.assertEqual(len(line.strip().partition(".")[2]), digits)
                self.assertNotIn("-0.00", [line.strip()])
        self.assertEqual([int(line) for line in said.split("\n")[len(cases):-1]], [0, -7, 10, -10, 99, 2147483647, -2147483648])

    def test_doubles_on_a_page(self):
        """page.precise: a double with up to 15 digits behind the dot"""
        luck = random.Random(5)
        written = lambda x: (lambda t: t + "0" if t.endswith(".") else t)(f"{x:.10f}".rstrip("0"))
        cases = [(0.0, 0), (-0.0000001, 3), (0.1, 15), (2.5, 0), (-1234.5678, 2), (3e9, 1)] + [(round(luck.uniform(-3000, 3000), luck.randrange(10)), luck.randrange(13)) for _ in range(60)]
        text = "use page\ndef start() {\n" + "".join(f"page.precise(as_double({written(x)}), {digits}, 24)\n page.next()\n" for x, digits in cases)
        text += "page.precise(as_double(0.1) + 0.2, 15, 24)\n page.next()\n f = 0.1\n f = f + 0.2\n page.precise(as_double(f), 15, 24)\n page.next()\n page.show()\n}\n"
        said, wrong = run(text.replace("as_double(-", "-as_double("))
        self.assertEqual(wrong, "")
        lines = said.split("\n")
        for (x, digits), line in zip(cases, lines):
            self.assertEqual(len(line), 24, line)
            if x > 1e9:
                self.assertEqual(line.strip(), "too big")
            else:
                self.assertLessEqual(abs(float(line) - x), 0.5 / 10 ** digits + abs(x) * 1e-15, (x, digits, line))
                self.assertEqual(len(line.strip().partition(".")[2]), digits)
                self.assertNotIn("-0.000", [line.strip()])
        self.assertEqual([line.strip() for line in lines[len(cases):len(cases) + 2]], ["0.300000000000000", "0.300000011920929"])

    def test_charts(self):
        """What is in the picture has to be what was in the numbers: where each dot is, how long each bar is, and no letter that breaks the file."""
        xs, ys = [0.5, -3, 7.25, 1e6 / 3e5], [2, 900, -40.5, 13]
        for size in (1, 0.001, 5e7):
            with self.subTest(size=size), tempfile.TemporaryDirectory() as folder:
                source = "use chart\nmemory {\n    xs = 6 float\n    ys = 6 float\n}\ndef start() {\n"
                source += "".join(f"    xs.{i} = {x!r}\n    ys.{i} = {y * size:.9f}\n" for i, (x, y) in enumerate(zip(xs, ys))).replace("= -", "= 0.0 - ")
                source += "    ys.4 = xs.4 / xs.4\n    xs.5 = 1 / ys.5\n"            # no number, and one without an end: those two are not in the picture
                source += """    chart.begin("a < b & c > d", "x", "y")
    chart.dots("one", xs, ys)
    chart.straight("two", 1, 0.5)
    chart.keep("dots.svg")
    chart.begin("bars", "", "")
    chart.bar("up", 30)
    chart.bar("down", 0.0 - 15)
    chart.keep("bars.svg")
}
"""
                said, wrong = run(source, at=folder, extra=["-fsanitize=address"])
                self.assertEqual((said, wrong), ("", ""))
                top = ElementTree.parse(Path(folder) / "dots.svg").getroot()
                name = "{http://www.w3.org/2000/svg}"
                self.assertEqual(top.find(name + "title").text, "a < b & c > d")
                dots = [(float(c.get("cx")), float(c.get("cy"))) for c in top.iter(name + "circle") if c.get("r") == "4"]
                self.assertEqual(len(dots), 4)
                for (x, y), (at_x, at_y) in zip(zip(xs, ys), dots):         # two known ones say how the sides are cut
                    self.assertAlmostEqual((at_x - dots[1][0]) / (dots[2][0] - dots[1][0]), (x - xs[1]) / (xs[2] - xs[1]), delta=0.002)
                    self.assertAlmostEqual((at_y - dots[2][1]) / (dots[1][1] - dots[2][1]), (y - ys[2]) / (ys[1] - ys[2]), delta=0.002)
                    self.assertTrue(70 <= at_x <= 610 and 80 <= at_y <= 350, (at_x, at_y))
                bars = [re.findall(r"M([\d.]+) .*?Q([\d.]+)", p.get("d"))[0] for p in ElementTree.parse(Path(folder) / "bars.svg").getroot().iter(name + "path")]
                (zero, up), (also, down) = [(float(a), float(b)) for a, b in bars]
                self.assertEqual(zero, also)
                self.assertAlmostEqual((up - zero) / (zero - down), 2, delta=0.01)

    def test_by_tens(self):
        """1, 10 and 100 are equally far from each other, and 0 is nowhere"""
        with tempfile.TemporaryDirectory() as folder:
            source = "use chart\nmemory {\n    xs = 5 float\n}\ndef start() {\n" + "".join(f"    xs.{i} = {x}\n" for i, x in enumerate((0.03, 1, 10, 100, 0)))
            source += """    chart.begin("tens", "x", "y")
    chart.by_tens(true, true)
    chart.dots("one", xs, xs)
    chart.keep("tens.svg")
}
"""
            self.assertEqual(run(source, at=folder, extra=["-fsanitize=address"]), ("", ""))
            top, name = ElementTree.parse(Path(folder) / "tens.svg").getroot(), "{http://www.w3.org/2000/svg}"
            dots = [(float(c.get("cx")), float(c.get("cy"))) for c in top.iter(name + "circle") if c.get("r") == "4"]
            self.assertEqual(len(dots), 4)
            for one, from_x in ((0, 70), (1, 350)):
                size = (610 - 70, 80 - 350)[one] / 4                        # from 0.01 to 100
                for dot, power in zip(dots, (0.47712, 2, 3, 4)):
                    self.assertAlmostEqual(dot[one], from_x + size * power, delta=0.11)
            words = [t.text for t in top.iter(name + "text")]
            for word in ("0.01", "0.1", "1", "10", "100"):
                self.assertEqual(words.count(word), 2, words)

    def test_a_line_that_grows(self):
        """packages/trace: 512 places are enough for as long as you like. Every place is the average of as many steps as every other one"""
        source = """use trace
use page
def start() {
    trace.begin()
    count k below 5000 { trace.put(2, as_float(k)) }
    me = trace.lines.2
    page.number(as_float(me.many), 0, 10)
    page.number(as_float(me.steps), 0, 20)
    off = 0.0
    count i below me.many {
        k = 1024 + i
        gap = trace.places.k - (as_float(i * 16) + 7.5)
        off = off + gap * gap
    }
    page.number(off, 3, 30)
    page.show()
}
"""
        said, wrong = run(source, extra=["-fsanitize=address"])
        self.assertEqual((said.split(), wrong), (["312", "15", "0.000"], ""))

    def test_survey(self):
        at = HERE / "examples/survey"
        said, wrong = run(read_files(at), at=at)
        self.assertEqual(wrong, "")
        people = list(csv.DictReader((at / "people.csv").read_text().splitlines()))
        of = lambda name, which=lambda p: True: [float(p[name]) for p in people if which(p)]
        for town in dict.fromkeys(p["town"] for p in people):
            is_here = lambda p: p["town"] == town
            wanted = [len(of("age", is_here)), *(statistics.mean(of(name, is_here)) for name in ("age", "beers", "mood"))]
            found = next(line for line in said.split("\n") if line.startswith(town)).split()[1:]
            for a, b, near in zip(map(float, found), wanted, (0, 0.051, 0.051, 0.0051)):
                self.assertLessEqual(abs(a - b), near)
        over = lambda p: float(p["age"]) > 60
        for words, wanted in (("they go together", statistics.correlation(of("beers"), of("mood"))), ("each beer more", statistics.linear_regression(of("beers"), of("mood")).slope),
                              ("only people over 60", statistics.correlation(of("beers", over), of("mood", over)))):
            self.assertAlmostEqual(float(next(line for line in said.split("\n") if words in line).split()[-1]), wanted, delta=0.0051)
        from test_fit import exactly
        _, explains, _, columns = exactly([[float(p[name]) for name in ("age", "beers", "mood")] for p in people])
        for words, at_word, wanted in (("ten years older", 3, columns[0][0] * 10), ("  each beer more ", 3, columns[1][0]), ("how much of the mood", -1, explains)):
            line = [line for line in said.split("\n") if words in line][-1]
            self.assertAlmostEqual(float(line.split()[at_word]), wanted, delta=0.0051)


if __name__ == "__main__":
    unittest.main()
