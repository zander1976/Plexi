"""./plexi test five     examples/five: one network in five ways, after a short time of learning. It needs the digits: sh examples/five/get.sh"""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import play
import selfhost
import vm
from compiler import middle, read_files, understand

FIVE = selfhost.HERE / "examples/five"
HAS_DIGITS = (FIVE / "mnist/train-images-idx3").exists()


class Five(unittest.TestCase):
    def test_the_smallest_pieces(self):
        """A gate against its own list of four answers, and counting bits"""
        source = {name: text for name, text in read_files(FIVE).items() if name in ("gates", "signs", "numbers", "digits", "net", "voting")}
        source["main"] = "def one_gate(int a, int b, int t) -> int { return gates.gate(a, b, t) }\ndef bits_of(int n) -> int { return signs.how_many(n) }\ndef start() { }\n"
        machine = vm.Machine(middle.lower(understand(source)), home="/dev/null")
        for t in range(16):
            a, b = 0b1100, 0b1010
            wanted = sum((t >> ((a >> k & 1) * 2 + (b >> k & 1)) & 1) << k for k in range(4))
            self.assertEqual(machine.call("one_gate", a, b, t) & 15, wanted, t)
        for n in (0, 1, -1, 5, 0x7fffffff, -2147483648, 0x55555555, 123456789):
            self.assertEqual(machine.call("bits_of", n), bin(n & 0xffffffff).count("1"), n)

    @unittest.skipUnless(HAS_DIGITS, "sh examples/five/get.sh")
    def test_it_knows_digits(self):
        """On the cores and on the GPU. What is only whole numbers after learning, may not lose more than a little"""
        found = {}
        with tempfile.TemporaryDirectory() as name:
            home = Path(name) / "five"
            shutil.copytree(FIVE, home, ignore=shutil.ignore_patterns("mnist"))
            (home / "mnist").symlink_to(FIVE / "mnist")
            main = (home / "main.plexi").read_text()
            for old, new in (("net.learn(10)", "net.learn(1)"), ("net.learn(20)", "net.learn(1)"), ("gates.learn(40)", "gates.learn(1)"), ("voting.learn(100)", "voting.learn(3)")):
                self.assertEqual(main.count(old), 1)
                main = main.replace(old, new)
            (home / "main.plexi").write_text(main)
            for way in (0, 1) if sys.platform == "darwin" else (0,):
                program = play.build_plain(read_files(home), "five", home / f"built{way}", home, [f"-DPLEXI_GPU={way}"])
                done = subprocess.run([program], cwd=home, capture_output=True, text=True)
                found[way] = re.findall(r"^(\S.*?)  +[\d.]+ +[\d.]+ +(\d+) +\d+$", done.stdout, re.M)
                self.assertGreaterEqual(len(found[way]), 5, done.stdout + done.stderr)
        for rows in found.values():
            self.assertEqual(rows, found[0])
            right = {name: int(n) for name, n in rows}
            self.assertGreater(min(right.values()), 8800, right)
            self.assertLess(abs(right["floats of 32 bits"] - right["8 bits, one size for a cell"]), 60, right)


if __name__ == "__main__":
    unittest.main()
