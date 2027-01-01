"""./plexi test shannon     examples/shannon: entropy of the book, Huffman's code there and back, Hamming (7,4) through a noisy line,
and the capacity of that line. The same words on one core, all cores and our own compiler, and the numbers are what Python works out"""
import collections
import math
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent


def place(folder):
    """The example reads ../../docs/REFERENCE.md, so it gets the same two folders around it"""
    home = folder / "examples/shannon"
    if not home.exists():
        shutil.copytree(HERE / "examples/shannon", home)
        (folder / "docs").mkdir(exist_ok=True)
        shutil.copy(HERE / "docs/REFERENCE.md", folder / "docs/REFERENCE.md")
    return home


def number_after(said, name):
    line = next(line for line in said.splitlines() if line.strip().startswith(name))
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", line[line.index(name) + len(name):])]


class Shannon(unittest.TestCase):
    def run_it(self, folder, flags):
        home = place(folder)
        program = play.build_plain(read_files(home), "shannon", folder / "built", home, flags)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_the_same_everywhere(self):
        """One core, all cores and our own compiler say the same, to the last letter"""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            alone = self.run_it(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            all_cores = self.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"])
            self.assertEqual(alone, all_cores)
            ours = place(folder / "ours")
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            said = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
            self.assertEqual(said.stdout, alone)
        self.check_numbers(alone)

    def check_numbers(self, said):
        book = (HERE / "docs/REFERENCE.md").read_bytes()
        seen = collections.Counter(book)
        n = len(book)
        h = -sum(c / n * math.log2(c / n) for c in seen.values())
        self.assertEqual(number_after(said, "letters (bytes)")[0], n)
        self.assertEqual(number_after(said, "different letters in it")[0], len(seen))
        self.assertAlmostEqual(number_after(said, "entropy H, the fewest there can be")[0], h, delta=0.0005)
        self.assertIn("every letter the same", said)
        self.assertTrue(said.split("every letter the same")[1].split()[0] == "yes")

        # Huffman's total length is the same for every optimal tree: the sum of the weights of the joined nodes
        import heapq
        heap = list(seen.values())
        heapq.heapify(heap)
        total = 0
        while len(heap) > 1:
            a, b = heapq.heappop(heap), heapq.heappop(heap)
            total += a + b
            heapq.heappush(heap, a + b)
        self.assertAlmostEqual(number_after(said, "Huffman's code")[0], total / n, delta=0.0005)
        self.assertEqual(number_after(said, "the book in Huffman's code, bytes")[0], (total + 7) // 8)
        self.assertTrue(h <= total / n < h + 1)

        # The line: capacity is 1 - H(p); without a code about p go wrong, Hamming helps while p is small
        rows = [line.split() for line in said.splitlines() if re.match(r"^0\.\d{3}\s", line)]
        self.assertEqual(len(rows), 4)
        for p, capacity, plain, coded, spoilt, fits in rows:
            p, capacity, plain, coded = float(p), float(capacity), float(plain), float(coded)
            self.assertAlmostEqual(capacity, 1 + p * math.log2(p) + (1 - p) * math.log2(1 - p), delta=0.00006)
            self.assertLess(abs(plain - p), 5 * math.sqrt(p * (1 - p) / (4 * 215000)) + 0.000002)
            self.assertEqual(fits, "yes" if capacity > 4 / 7 else "no")
            if p <= 0.05:
                self.assertLess(coded, plain / 2)


if __name__ == "__main__":
    unittest.main()
