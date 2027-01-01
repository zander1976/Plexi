"""./plexi test quantum    packages/quantum: every gate against a small simulator in Python, measuring, and examples/quantum
(Bell, Grover, Shor for 15 and 21) on one core, all cores and from our own compiler"""
import cmath
import math
import random
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
EXAMPLE = HERE / "examples/quantum"
QUBITS = 5

GATES = [("h", 1), ("x", 1), ("z", 1), ("s", 1), ("t", 1), ("phase", 1), ("cnot", 2), ("cphase", 2), ("swap", 2)]


def circuit(seed, steps=60):
    """Random gates on 5 qubits, as (name, qubits, angle)"""
    luck = random.Random(seed)
    made = []
    for _ in range(steps):
        name, many = luck.choice(GATES)
        qubits = luck.sample(range(QUBITS), many)
        made.append((name, qubits, round(luck.uniform(-3, 3), 3)))
    return made


def as_plexi(gates):
    lines = []
    for name, qubits, angle in gates:
        args = ", ".join(str(q) for q in qubits)
        if name in ("phase", "cphase"):
            args += f", {angle}"
        lines.append(f"    quantum.{name}({args})")
    return "\n".join(lines)


def simulate(gates, n=QUBITS):
    """The same in Python, with complex doubles"""
    state = [0j] * (1 << n)
    state[0] = 1
    one = lambda i, q: (i >> q) & 1
    for name, qubits, angle in gates:
        new = list(state)
        q = qubits[-1]
        for i in range(len(state)):
            j = i ^ (1 << q)
            if name == "h":
                new[i] = (state[i] + state[j]) / math.sqrt(2) if not one(i, q) else (state[j] - state[i]) / math.sqrt(2)
            elif name == "x":
                new[i] = state[j]
            elif name == "z":
                new[i] = -state[i] if one(i, q) else state[i]
            elif name in ("s", "t", "phase"):
                turn = {"s": math.pi / 2, "t": math.pi / 4}.get(name, angle)
                new[i] = state[i] * cmath.exp(1j * turn) if one(i, q) else state[i]
            elif name == "cnot":
                new[i] = state[j] if one(i, qubits[0]) else state[i]
            elif name == "cphase":
                new[i] = state[i] * cmath.exp(1j * angle) if one(i, qubits[0]) and one(i, q) else state[i]
            elif name == "z_all":
                new[i] = -state[i] if i & qubits[0] == qubits[0] else state[i]
            elif name == "swap":
                p = qubits[0]
                new[i] = state[i ^ (1 << p) ^ (1 << q)] if one(i, p) != one(i, q) else state[i]
        state = new
    return state


PROBE = """use quantum
use page

def say() {
    count i below quantum.size() {
        page.words("amp ")
        page.whole(i, 0)
        page.number(quantum.amps.i.x, 6, 20)
        page.number(quantum.amps.i.y, 6, 32)
        page.next()
    }
}

def start() {
    quantum.begin(QUBITS)
GATES
    say()
    page.words("total ")
    page.number(quantum.total(), 6, 0)
    page.next()
    quantum.begin(4)
    quantum.x(1)
    count q below 4 { quantum.h(q) }
    quantum.z_all(10)
    count q below 4 { quantum.h(q) }
    say()
    quantum.begin(8)
    quantum.x(0)
    quantum.h(4)
    quantum.times_mod(4, 7, 15, 0, 4)
    say()
    quantum.begin(3)
    count q below 3 { quantum.h(q) }
    quantum.t(2)
    ones = 0
    count k below 2000 {
        quantum.begin(3)
        count q below 3 { quantum.h(q) }
        quantum.measure(1, 5, k)
        ones = ones + quantum.measured
        off = quantum.chance_of_one(1) - as_float(quantum.measured)
        when off * off > 0.0000000001 { ones = -100000 }
    }
    page.words("ones ")
    page.whole(ones, 0)
    page.next()
    page.show()
}
"""


def run(source):
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "t"
        home.mkdir()
        (home / "main.plexi").write_text(source)
        program = play.build_plain(read_files(home), "t", Path(folder) / "built", home)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
    if done.returncode:
        raise AssertionError(done.stdout + done.stderr)
    return done.stdout


def amplitudes(said):
    return [complex(float(a), float(b)) for _, a, b in (line.split()[1:] for line in said.splitlines() if line.startswith("amp "))]


class Package(unittest.TestCase):
    def test_gates_against_python(self):
        """60 random gates on 5 qubits, three times: every amplitude as the Python simulator says, and all chances add up to 1"""
        for seed in (1, 2, 3):
            gates = circuit(seed)
            said = run(PROBE.replace("QUBITS", str(QUBITS)).replace("GATES", as_plexi(gates)))
            found = amplitudes(said)[:1 << QUBITS]
            for i, (ours, real) in enumerate(zip(found, simulate(gates))):
                self.assertAlmostEqual(ours.real, real.real, delta=2e-5, msg=f"seed {seed}, row {i}")
                self.assertAlmostEqual(ours.imag, real.imag, delta=2e-5, msg=f"seed {seed}, row {i}")
            self.assertAlmostEqual(float(re.search(r"total\s+(\S+)", said).group(1)), 1.0, delta=1e-5)

    def test_z_all_times_mod_and_measure(self):
        """H on all, a Z with the controls 1010, H on all, from 0010: as Python says; 7 times 1 mod 15 where qubit 4 is 1; a measurement
        says 1 about half the time, and after it the chance of 1 is what it said"""
        said = run(PROBE.replace("QUBITS", "1").replace("GATES", ""))
        found = amplitudes(said)
        grover = found[2:18]
        hs = [("h", [q], 0) for q in range(4)]
        real = simulate([("x", [1], 0), *hs, ("z_all", [10], 0), *hs], 4)
        for ours, wanted in zip(grover, real):
            self.assertAlmostEqual(ours.real, wanted.real, delta=1e-5)
            self.assertAlmostEqual(ours.imag, wanted.imag, delta=1e-5)
        self.assertGreater(max(abs(a) for a in real[:]) - min(abs(a) for a in real), 0.1)
        moved = found[18:18 + 256]
        self.assertAlmostEqual(moved[1].real, math.sqrt(0.5), delta=1e-6)          # qubit 4 is 0: y = 1 stays
        self.assertAlmostEqual(moved[16 + 7].real, math.sqrt(0.5), delta=1e-6)     # qubit 4 is 1: y = 7
        self.assertAlmostEqual(sum(abs(a) ** 2 for a in moved), 1.0, delta=1e-6)
        ones = int(re.search(r"ones\s+(-?\d+)", said).group(1))
        self.assertGreater(ones, 900)
        self.assertLess(ones, 1100)


def without_times(text):
    return re.sub(r"took \d+ us", "took # us", text)


class Example(unittest.TestCase):
    def build_and_run(self, folder, extra=()):
        home = folder / "quantum"
        shutil.copytree(EXAMPLE, home)
        program = play.build_plain(read_files(home), "quantum", folder / "built", home, extra)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout

    def test_what_it_says(self):
        """Bell: only 00 and 11. Grover: 0.96 after 3 rounds. Shor: four peaks of 0.25 for 15, the factors 3 x 5 and 3 x 7.
        And one core says the same, to the last digit"""
        with tempfile.TemporaryDirectory() as folder:
            said = self.build_and_run(Path(folder) / "all")
            one = self.build_and_run(Path(folder) / "one", ["-DPLEXI_THREADS=0"])
        self.assertEqual(without_times(one), without_times(said))
        seen = dict(re.findall(r"(\d\d) (\d+)", re.search(r"    00 \d+, 01 \d+, 10 \d+, 11 \d+", said).group(0)))
        self.assertEqual((seen["01"], seen["10"]), ("0", "0"))
        self.assertEqual(int(seen["00"]) + int(seen["11"]), 1000)
        self.assertGreater(int(seen["00"]), 430)
        rounds = {int(r): float(p) for r, p in re.findall(r"^\s+(\d)\s+(0\.\d+)\s+0\.\d+", said, re.M)}
        self.assertAlmostEqual(rounds[3], 0.9613, delta=0.0002)
        self.assertEqual(max(rounds, key=rounds.get), 3)
        peaks = re.findall(r"^\s+(\d+) = \S+ x 2\^8\s+(\S+)", said, re.M)
        self.assertEqual(peaks, [("0", "0.250"), ("64", "0.250"), ("128", "0.250"), ("192", "0.250")])
        self.assertIn("so 15 = 3 x 5", said)
        self.assertRegex(said, r"so 21 = (3 x 7|7 x 3)")
        self.assertIn("gives the period 6: 2^6 mod 21 = 1", said)

    def test_both_compilers(self):
        """Built by selfhost/build.sh alone: it says the same, times left out"""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            said = self.build_and_run(folder / "python")
            ours = folder / "ours" / "quantum"
            shutil.copytree(EXAMPLE, ours)
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            own = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
            self.assertEqual(own.returncode, 0, own.stderr)
            self.assertEqual(without_times(own.stdout), without_times(said))


if __name__ == "__main__":
    unittest.main()
