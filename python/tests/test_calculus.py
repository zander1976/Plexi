"""./plexi test calculus     area(... for t from a to b), slopes back, and packages/calculus for measured numbers, against the exact answer"""
import math
import struct
import unittest

import selfhost
import vm
from compiler import CompileError, middle, understand

PACKAGES = {name: (selfhost.HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("calculus", "space", "numbers", "maths")}


def run(source, names, more=("space", "numbers", "maths")):
    files = {"main": source} | {name: PACKAGES[name] for name in more}
    machine = vm.Machine(middle.lower(understand(files)))
    machine.call("start")
    floats = lambda name: [struct.unpack("f", struct.pack("I", word & 0xffffffff))[0] for word in machine.raw(name)]
    return {name: floats(name) for name in names}


class Areas(unittest.TestCase):
    def test_exact(self):
        """Up to t^9 a piece is exact, so these are right to the digits a float has"""
        found = run("""
use space
memory {
    a = float
    b = float
    c = float
    d = float
    e = float
    f = float
}
def speed(float t) -> float { return 2 * t }
def start() {
    push = 1.5
    a = area(t * t for t from 0 to 3)
    b = area(speed(t) for t from 0 to 4)
    c = area(push * t for t from 0 to 2)
    d = area(space.sine(t) for t from 0 to 0.5)
    e = area(t * t * t * t * t * t * t * t * t for t from -1 to 2)
    f = area(1 / (1 + t * t) for t from 0 to 1)
}
""", "abcdef")
        for name, right in zip("abcdef", [9, 16, 3, 1 / math.pi, (2 ** 10 - 1) / 10, math.pi / 4]):
            self.assertAlmostEqual(found[name][0], right, delta=2e-6 * max(1, abs(right)), msg=name)

    def test_from_push_to_place_and_back(self):
        """A push of 1.5: the speed is 1.5 t, and the place 0.75 t^2. And back with slopes: place' is the speed, place'' the push"""
        found = run("""
memory {
    speed = float
    place = float
    speed_again = float
    push_again = float
    falls = float
}
def push(float t) -> float { return 1.5 }
def place_at(float t) -> float { return area(area(push(u) for u from 0 to s) for s from 0 to t) }
def start() {
    speed = area(push(t) for t from 0 to 2)
    place = place_at(2)
    speed_again = d place_at(2) / dt
    push_again = d2 place_at(2) / dt2
    g = 9.81
    falls = area(area(g for u from 0 to s) for s from 0 to 3)
}
""", ["speed", "place", "speed_again", "push_again", "falls"], ())
        self.assertAlmostEqual(found["speed"][0], 3, delta=1e-5)
        self.assertAlmostEqual(found["place"][0], 3, delta=1e-5)
        self.assertAlmostEqual(found["speed_again"][0], 3, delta=1e-5)
        self.assertAlmostEqual(found["push_again"][0], 1.5, delta=1e-5)
        self.assertAlmostEqual(found["falls"][0], 9.81 * 9 / 2, delta=1e-4)

    def test_said_wrong(self):
        for source, says in (("def start() { a = area(for t from 0 to 3) }", "of what"),
                             ("def start() { a = area(t for t from 0) }", "from where to where"),
                             ("def start() {\n    p = vec3(1, 2, 3)\n    a = area(p.x * t for t from 0 to 3)\n}", "float of its own")):
            with self.subTest(source=source):
                with self.assertRaises(CompileError) as caught:
                    understand({"main": source})
                self.assertIn(says, str(caught.exception))

    def test_a_function_called_area(self):
        """area is no word of the language: without `for` it is an ordinary function"""
        found = run("""
memory { a = float }
def area(float w, float h) -> float { return w * h }
def start() { a = area(2, 3) }
""", ["a"], ())
        self.assertEqual(found["a"][0], 6)


class Measured(unittest.TestCase):
    SOURCE = """
use calculus
use space
constant many = 401
constant step = 0.005
memory {
    places = 401 float
    speeds = 401 float
    pushes = 401 float
    speeds_back = 401 float
    places_back = 401 float
    far = float
}
def start() {
    each places as p at i { p = shape(as_float(i) * step) }
    each speeds as v at i { v = calculus.change_at(places, step, i) }
    each pushes as a at i { a = calculus.twice_at(places, step, i) }
    calculus.add_up(pushes, step, speeds.0)
    each speeds_back as v at i { v = calculus.added.i }
    calculus.add_up(speeds_back, step, places.0)
    each places_back as p at i { p = calculus.added.i }
    far = calculus.area_of(speeds, step)
}
"""

    def check(self, shape, place, speed, push, close):
        found = run(self.SOURCE + shape, ["places", "speeds", "pushes", "speeds_back", "places_back", "far"], ("calculus", "space", "numbers", "maths"))
        times = [i * 0.005 for i in range(401)]
        for name, right in (("speeds", speed), ("pushes", push), ("speeds_back", speed), ("places_back", place)):
            worst = max(abs(a - right(t)) for a, t in zip(found[name], times))
            self.assertLess(worst, close[name], name)
        self.assertAlmostEqual(found["far"][0], place(2) - place(0), delta=close["far"])

    def test_a_push_that_stays(self):
        """Then the straight lines between the numbers make no mistake at all, only floats round"""
        self.check("def shape(float t) -> float { return 0.75 * t * t + t }", lambda t: 0.75 * t * t + t, lambda t: 1.5 * t + 1, lambda t: 1.5,
                   {"speeds": 5e-4, "pushes": 0.2, "speeds_back": 1e-3, "places_back": 1e-4, "far": 1e-3})

    def test_a_wave(self):
        """sin(2 pi t): a mistake like step * step"""
        w = 2 * math.pi
        self.check("def shape(float t) -> float { return space.sine(t) }", lambda t: math.sin(w * t), lambda t: w * math.cos(w * t), lambda t: -w * w * math.sin(w * t),
                   {"speeds": 5e-3, "pushes": 0.1, "speeds_back": 0.01, "places_back": 0.015, "far": 1e-3})


if __name__ == "__main__":
    unittest.main()
