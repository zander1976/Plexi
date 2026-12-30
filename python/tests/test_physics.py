"""./plexi test physics     does packages/physics do what the laws of physics say?"""
import ctypes
import math
import subprocess
import tempfile
import unittest
from pathlib import Path

from compiler import compile_text, read_files

MAIN = """use physics
constant step = 0.0083333333
def listen() { }
def put(int n, vec3 place, vec3 speed, float size, float weight, float bounce) { tell physics appear(ball(1, n, place, speed, size, weight, bounce)) }
def tie_to(int a, int b, float long, float strong, float slow) { tell physics tie(spring(1, a, 1, b, long, strong, slow)) }
def gravity(float g) { tell physics fall(vec3(0, g, 0)) }
def shove(int n, vec3 how_much) { tell physics push(1, n, how_much) }
def gone(int n) { tell physics leave(1, n) }
def clean() { count n below 200 { tell physics leave(1, n) } }
"""


class V(ctypes.Structure):
    _fields_ = [(n, ctypes.c_float) for n in "xyz"]


class Known(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_int32), ("number", ctypes.c_int32), ("place", V), ("speed", V), ("half", V), ("light", ctypes.c_float), ("bounce", ctypes.c_float)]


class Physics(unittest.TestCase):
    STEP = 1 / 120

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        home = Path(self.folder.name)
        (home / "main.plexi").write_text(MAIN)
        header, code = compile_text(read_files(home), "p")
        (home / "p.h").write_text(header)
        (home / "p.c").write_text(code)
        subprocess.run(["cc", "-std=gnu11", "-O1", "-ffp-contract=off", "-fwrapv", "-w", "-DPLEXI_THREADS=0", "-shared", "-fPIC", str(home / "p.c"), "-o", str(home / "p.so")], check=True)
        self.lib = ctypes.CDLL(str(home / "p.so"))
        f, i = ctypes.c_float, ctypes.c_int32
        for name, kinds in (("put", [i, V, V, f, f, f]), ("tie_to", [i, i, f, f, f]), ("gravity", [f]), ("shove", [i, V]), ("gone", [i]), ("one_step", []), ("physics_balls_get", [i])):
            getattr(self.lib, "p_" + name).argtypes = kinds
        self.lib.p_physics_balls_get.restype = Known
        self.lib.p_start()

    def tearDown(self):
        self.folder.cleanup()

    def put(self, n, place, speed=(0, 0, 0), size=0.5, weight=1, bounce=1):
        self.lib.p_put(n, V(*place), V(*speed), size, weight, bounce)

    def steps(self, many):
        for _ in range(many):
            self.lib.p_one_step()

    def balls(self):
        return {b.number: b for b in (self.lib.p_physics_balls_get(i) for i in range(self.lib.p_physics_balls_count()))}

    def test_a_throw(self):
        self.lib.p_gravity(-9.81)
        self.steps(1)
        self.put(1, (0, 10, 0), (3, 4, 0))
        self.steps(121)                                             # told in one step, there in the next
        b, t = self.balls()[1], self.balls()[1].place.x / 3
        self.assertAlmostEqual(t, 1, delta=0.02)
        self.assertAlmostEqual(b.place.y, 10 + 4 * t - 9.81 / 2 * t * t, delta=0.001)
        self.assertAlmostEqual(b.speed.y, 4 - 9.81 * t, delta=0.001)

    def test_two_that_bump(self):
        """What they weigh times how fast they go stays the same together, always. With full bounce also the energy."""
        for bounce in (1, 0.5, 0):
            self.lib.p_clean()
            self.steps(2)
            self.put(1, (0, 0, 0), (3, 0.2, 0.1), 0.5, 1, bounce)
            self.put(2, (4, 0.3, 0), (-1, 0, 0), 0.7, 5, 1)
            self.steps(240)
            a, b = self.balls()[1], self.balls()[2]
            self.assertLess(a.speed.x, 0)
            for axis, before in (("x", 3 - 5), ("y", 0.2), ("z", 0.1)):
                self.assertAlmostEqual(getattr(a.speed, axis) + 5 * getattr(b.speed, axis), before, delta=1e-4)
            energy = sum(w * (s.x ** 2 + s.y ** 2 + s.z ** 2) for w, s in ((1, a.speed), (5, b.speed)))
            before = 9 + 0.04 + 0.01 + 5
            self.assertAlmostEqual(energy, before, delta=1e-3) if bounce == 1 else self.assertLess(energy, before - 1)

    def test_a_spring(self):
        """It swings as often as the root of strength divided by weight says."""
        self.put(1, (0, 0, 0), weight=0, size=0.01)
        self.put(2, (3, 0, 0), weight=2, size=0.01)
        self.lib.p_tie_to(1, 2, 2, 50, 0)
        self.steps(1)
        seen, wanted = [], 2 * math.pi * math.sqrt(2 / 50)
        for _ in range(1200):
            self.steps(1)
            seen.append(self.balls()[2].place.x)
        crossings = [i for i in range(1, len(seen)) if seen[i - 1] < 2 <= seen[i]]
        self.assertAlmostEqual((crossings[-1] - crossings[0]) / (len(crossings) - 1) * self.STEP, wanted, delta=0.01)
        self.assertAlmostEqual(max(seen[-300:]), 3, delta=0.01)     # and does not get tired
        self.assertAlmostEqual(self.balls()[1].place.x, 0, delta=1e-6)

    def test_a_pile(self):
        """Balls on a very big held one come to rest, and stay out of each other."""
        self.lib.p_gravity(-9.81)
        self.put(0, (0, -1000, 0), size=1000, weight=0)
        for n in range(1, 6):
            self.put(n, (0, n * 1.2, 0), size=0.5, weight=1, bounce=0.2)
        self.steps(1500)
        all_ = self.balls()
        for n in range(1, 6):
            self.assertAlmostEqual(all_[n].place.y, n - 0.5, delta=0.06)
            self.assertLess(abs(all_[n].speed.y), 0.2)           # it trembles, see physics.plexi

    def test_told(self):
        self.put(1, (0, 0, 0), weight=4)
        self.put(2, (9, 0, 0))
        self.steps(1)
        self.lib.p_shove(1, V(0, 8, 0))
        self.steps(2)
        self.assertAlmostEqual(self.balls()[1].speed.y, 2, delta=1e-6)
        self.lib.p_gone(1)
        self.steps(2)
        self.assertEqual(list(self.balls()), [2])


if __name__ == "__main__":
    unittest.main()
