"""./plexi test many     Training on many machines with the same bits as on one (docs/MANY.md, examples/many).
Real processes that only talk through files: 1, 2, 3, 4 and 8 machines, and a checkpoint that moves from 2 machines to 1 halfway, all give the
weights of one program alone, to the last bit. Adding by machine, not by chunk, does not."""
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
import vm
from compiler import middle, read_files, understand

HERE = Path(__file__).resolve().parents[2]
EXAMPLE = HERE / "examples/many"
ROUNDS = 20


def train(program, folder, first, then):
    """machines.sh in Python: every round the machines run at the same time, then one step adds their chunks in order"""
    subprocess.run([program, "begin"], cwd=folder, check=True, capture_output=True)
    for round in range(ROUNDS):
        many = first if round < ROUNDS // 2 else then
        for old in folder.glob("slope_*"):
            old.unlink()
        workers = [subprocess.Popen([program, "work", str(m), str(many)], cwd=folder) for m in range(many)]
        assert all(w.wait(timeout=120) == 0 for w in workers)
        subprocess.run([program, "step"], cwd=folder, check=True, capture_output=True)
    return (folder / "weights").read_bytes()


class Many(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temp.name)
        cls.program = play.build_plain(read_files(EXAMPLE), "many", cls.folder / "build", EXAMPLE)
        alone = cls.folder / "alone_run"
        alone.mkdir()
        cls.said = subprocess.run([cls.program, "alone"], cwd=alone, capture_output=True, text=True, check=True).stdout
        cls.alone = (alone / "alone").read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def check(self, first, then):
        folder = self.folder / f"run_{first}_{then}"
        folder.mkdir()
        self.assertEqual(train(self.program, folder, first, then), self.alone, f"{first} then {then} machines")

    def test_one_machine(self):
        self.check(1, 1)

    def test_two_machines(self):
        self.check(2, 2)

    def test_three_machines(self):
        """3 does not divide the 8 chunks: one machine gets 3, the others 2 or 3. The bits do not care"""
        self.check(3, 3)

    def test_eight_machines(self):
        self.check(8, 8)

    def test_checkpoint_moves(self):
        """Stopped after 10 rounds on 2 machines, the file weights goes on on 1 machine, or from 4 to 8"""
        self.check(2, 1)
        self.check(4, 8)

    def test_it_learns(self):
        """The line it should find is -0.875, -0.625, ... 0.875 and 0.5: after 20 rounds it is on the way there"""
        w = [float(v) for v in re.findall(r"^  (-?\d+\.\d+)$", self.said, re.M)]
        self.assertEqual(len(w), 9)
        self.assertTrue(all(a < b for a, b in zip(w[:8], w[1:8])))
        self.assertGreater(w[8], 0.2)

    def test_the_wrong_cut_gives_other_bits(self):
        """Adding all rows of a machine and then the machines: 1, 2 and 4 machines all differ, and none is the chunked sum"""
        prints = [int(p) for p in re.findall(r":\s+(-?\d+)$", self.said, re.M)]
        self.assertEqual(len(prints), 4)
        self.assertEqual(len(set(prints)), 4, self.said)

    def test_the_slow_machine_agrees(self):
        """The slow machine (host/vm.c) trains alone to the same bits as C on all cores. It is read from memory: python/vm.py only writes files of bytes"""
        with tempfile.TemporaryDirectory() as folder:
            machine = vm.Machine(middle.lower(understand(read_files(EXAMPLE))), home=Path(folder), saves=True, arguments=("alone",))
            machine.call("start")
            self.assertEqual(struct.pack("<9f", *(row[0] for row in machine.items("w"))), self.alone[-36:])                # behind the few words in front of a file


if __name__ == "__main__":
    unittest.main()
