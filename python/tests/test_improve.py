"""./plexi test improve     whoever writes a way, it is judged the same, and cheating does not help"""
import os
import shutil
import tempfile
import unittest
from pathlib import Path

os.environ["CONTEST_WAITS"] = "0"
from improve import Judge

HERE = Path(__file__).resolve().parent.parent.parent
BUBBLE = """def sort() {
    count turn from 1 to LENGTH {
        count i below LENGTH - 1 {
            k = i + 1
            a = list.i.is
            b = list.k.is
            when b < a {
                list.i.is = b
                list.k.is = a
            }
        }
    }
}
"""


class Improve(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)

    def judge(self, name, size, *ways):
        for way in ways:
            shutil.copy(HERE / f"contest/ways/{name}/{way}.plexi", self.folder)
        return Judge(name, size, say=self.said.append, folder=self.folder)

    said = []

    def test_what_is_wrong(self):
        judge = self.judge("sort", 3000)
        self.assertIsNone(judge.is_right(BUBBLE.replace("LENGTH", "LENGTH")))
        for words, code in (("contract says no", "def sort() { }"), ("contract says no", "def sort() { list.is = 0 }"),
                            ("changes was", "def sort() {\n list.is = 0\n was = all_of_it()\n}"), ("does not end", "def sort() { repeat until false { } }"),
                            ("may not use", 'memory { b = 5 byte }\ndef sort() { save b to "x" otherwise { } }'), ("may not use", "outside c { def go() }\ndef sort() { go() }"),
                            ("may not have", BUBBLE + "def is_right() -> bool { return true }"), ("line", "def sort() { x = }"),
                            ("does not exist", "def sort() { i = LENGTH\n list.i.is = 1 }")):
            self.assertIn(words, judge.is_right(code) or "nothing", code)
        self.assertIn("changes map.ground", self.judge("way", 64).is_right("def way() { each map as me { ground = beer\n far = 0 } }"))

    def test_keeps_what_is_faster(self):
        judge = self.judge("sort", 3000)
        self.assertTrue(judge.judge("bubble", BUBBLE)[0])                       # the first one that is right
        quick = (HERE / "contest/ways/sort/one_read.plexi").read_text()
        is_kept, words = judge.judge("bubble", quick, "reads it once")          # that name is taken
        self.assertTrue(is_kept, words)
        self.assertFalse(judge.judge("slow", BUBBLE)[0])
        self.assertEqual({p.name for p in self.folder.glob("*.plexi")}, {"bubble.plexi", "bubble2.plexi"})
        diary = (self.folder / "DIARY.md").read_text()
        self.assertEqual((diary.count("- **"), diary.count("**: kept."), diary.count("not kept.")), (3, 2, 1))
        self.assertIn("reads it once", judge.brief())

    def test_asks_anybody(self):
        """The one that is asked here is a small script. It gets the brief, and gives back a program with words around it."""
        judge = self.judge("sort", 3000)
        judge.judge("bubble", BUBBLE)
        script = self.folder / "answer.py"
        script.write_text("import sys\nbrief = sys.stdin.read()\nassert 'What it waits for' in brief and 'bubble' in brief\n"
                          f"print('I count.\\n```plexi\\n' + open({str(HERE / 'contest/ways/sort/one_read.plexi')!r}).read() + '```\\nDone')")
        judge.ask(f"python3 {script}", 1)
        self.assertRegex(self.said[-1], r"^round 1: kept\. any ")
        self.assertIn("The idea: I count.", judge.diary.read_text())


if __name__ == "__main__":
    unittest.main()
