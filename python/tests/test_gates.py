"""./plexi test gates     packages/gates and examples/gatenet: nets of logic gates. The 16 smooth gates against Python, a small net that is asked every input
of 12 bits, one input at a time and 32 at once, kept and taken back; and the digits (sh examples/five/get.sh) as bits, as floats of 0 and 1, on one core and all"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
GATENET = HERE / "examples/gatenet"
HAS_DIGITS = (HERE / "examples/five/mnist/train-images-idx3").exists()

GATES = {                                   # bit j of k is what gate k says when j = 2 a + b; the smooth forms of the paper
    0: lambda a, b: 0.0, 1: lambda a, b: 1 - (a + b - a * b), 2: lambda a, b: b - a * b, 3: lambda a, b: 1 - a,
    4: lambda a, b: a - a * b, 5: lambda a, b: 1 - b, 6: lambda a, b: a + b - 2 * a * b, 7: lambda a, b: 1 - a * b,
    8: lambda a, b: a * b, 9: lambda a, b: 1 - (a + b - 2 * a * b), 10: lambda a, b: b, 11: lambda a, b: 1 - a + a * b,
    12: lambda a, b: a, 13: lambda a, b: 1 - b + a * b, 14: lambda a, b: a + b - a * b, 15: lambda a, b: 1.0,
}

SMOOTH = """use gates
use page
memory { line = room for 400 byte }
def start() {
    count k below 16 {
        count i below 5 {
            count j below 5 {
                a = as_float(i) / 4
                b = as_float(j) / 4
                q0 = as_float(rest(k, 2))
                q1 = as_float(rest(k / 2, 2))
                q2 = as_float(rest(k / 4, 2))
                q3 = as_float(rest(k / 8, 2))
                bits = gates.gate(i == 4, j == 4, gates.form_of(k))
                add "${k} ${i} ${j} ${gates.relaxed(k, a, b), 6} ${gates.mixed(a, b, q0, q1, q2, q3), 6} ${as_int(bits)}" to line
                page.piece(line, 0, count(line))
                page.next()
                clear line
            }
        }
    }
    page.show()
}
"""

SLOPES = """use gates
use page
constant gates.most_gates = 4000
constant gates.most_inputs = 64
constant gates.lanes = 1024
memory { line = room for 300 byte }
def bit_of(int row, int c) -> bool { return luck(row * 64 + c, 3) < 0.5 }
def kind_of(int row) -> int { return rest(row, 3) }
def start() {
    gates.make(16, 3, 30, 3, 4)
    count s below 50 { gates.learn(bit_of, kind_of, 300, s, 0.05) }
    count t below 12 {
        k = rest(t * 97 + 5, 3 * 30 * 16)
        gates.check_slope(bit_of, kind_of, 300, k, 0.01)
        add "${k} ${gates.slope_by_compiler, 7} ${gates.slope_by_nudge, 7}" to line
        page.piece(line, 0, count(line))
        page.next()
        clear line
    }
    page.show()
}
"""


def build(folder, name, files, extra=()):
    return play.build_plain(files, name, folder / name, folder, list(extra))


class Gates(unittest.TestCase):
    def test_the_sixteen(self):
        """Every smooth gate is the paper's, its mix with a q of 0 and 1 is the same number, and as bits it is its own truth table"""
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "smooth").mkdir()
            (folder / "smooth/main.plexi").write_text(SMOOTH)
            program = build(folder, "smooth", read_files(folder / "smooth"))
            said = subprocess.run([program], cwd=folder, capture_output=True, text=True, check=True).stdout.split("\n")
        rows = [line.split() for line in said if line.strip()]
        self.assertEqual(len(rows), 16 * 25)
        for k, i, j, relaxed, mixed, bit in rows:
            k, a, b = int(k), int(i) / 4, int(j) / 4
            self.assertAlmostEqual(float(relaxed), GATES[k](a, b), places=5, msg=(k, a, b))
            self.assertAlmostEqual(float(mixed), GATES[k](a, b), places=5, msg=(k, a, b))
            if int(i) in (0, 4) and int(j) in (0, 4):
                self.assertEqual(int(bit), k >> (int(i) // 4 * 2 + int(j) // 4) & 1, (k, i, j))

    def test_slopes(self):
        """What the compiler says a weight matters, in every layer, is what moving it does"""
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "slopes").mkdir()
            (folder / "slopes/main.plexi").write_text(SLOPES)
            program = build(folder, "slopes", read_files(folder / "slopes"))
            said = subprocess.run([program], cwd=folder, capture_output=True, text=True, check=True).stdout.split("\n")
        rows = [[float(x) for x in line.split()] for line in said if line.strip()]
        self.assertEqual(len(rows), 12)
        for k, by_compiler, by_nudge in rows:
            self.assertLess(abs(by_compiler - by_nudge), 0.00005 + abs(by_nudge) * 0.05, (k, by_compiler, by_nudge))
        self.assertTrue(any(k < 480 and abs(c) > 0.0005 for k, c, _ in rows))          # the first layer hears something too

    def test_every_input(self):
        """A net learns a > b for two numbers of 6 bits; all 4,096 inputs 32 at once, one by one, and after keeping it, say the same"""
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            program = build(folder, "compare", read_files(HERE / "packages/gates/example"))
            said = subprocess.run([program], cwd=folder, capture_output=True, text=True, check=True).stdout
        wrong, first = map(int, re.search(r"wrong of 4096: (\d+), the first (-?\d+)", said).groups())
        self.assertLess(wrong, 300, said)
        self.assertIn(f"one by one, right: {4096 - wrong}\n", said)
        self.assertIn(f"taken back, wrong of 4096: {wrong}, the first {first}\n", said)
        one, many = re.search(r"77 one by one: (.*)\n", said).group(1), re.search(r"77 as bits: (.*)\n", said).group(1)
        self.assertEqual(one, many)

    @unittest.skipUnless(HAS_DIGITS, "sh examples/five/get.sh")
    def test_digits(self):
        """examples/gatenet short: bits and floats of 0 and 1 give the same votes, the Tsetlin machine as bits and as counters too,
        and one core gives what all cores give"""
        found = []
        with tempfile.TemporaryDirectory() as name:
            home = Path(name) / "gatenet"
            shutil.copytree(GATENET, home)
            (Path(name) / "five").symlink_to(HERE / "examples/five")
            for way in ([], ["-DPLEXI_THREADS=0"]):
                program = build(home, "gatenet" + "".join(way).replace("-", "_").replace("=", ""), read_files(home), way)
                done = subprocess.run([program, "short"], cwd=home, capture_output=True, text=True)
                self.assertEqual(done.stderr, "")
                found.append(re.sub(r"\d+ us|[\d.]+ s\b|\d+ pictures a second|the gates \d+|the votes \d+", "#", done.stdout))
        said = found[0]
        self.assertEqual(found[0], found[1])
        self.assertIn("0 of 100,000 votes not as the bits", said)
        bits = re.search(r"snapped, bits: (\d+) right", said).group(1)
        self.assertIn(f"floats of 0 and 1: {bits} right", said)
        self.assertIn("tsetlin, bits and counters differ in 0 of 2,000 votes", said)
        chosen = [int(n) for n in re.findall(r"^    (\d+) ", said, re.M)]
        self.assertEqual(sum(chosen), 4 * 8000)


if __name__ == "__main__":
    unittest.main()
