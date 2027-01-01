"""./plexi test system     packages/system against the exact answer: a sum of powers of e, one for each root"""
import cmath
import random
import struct
import unittest

import selfhost
import vm
from compiler import middle, understand

PACKAGE = (selfhost.HERE / "packages/system/system.plexi").read_text()
NUMBERS = (selfhost.HERE / "packages/numbers/numbers.plexi").read_text()
MATHS = (selfhost.HERE / "packages/maths/maths.plexi").read_text()
SPACE = (selfhost.HERE / "packages/space/space.plexi").read_text()


def times(a, b):
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return out


def value(numbers, s):
    out = 0
    for n in numbers:
        out = out * s + n
    return out


def exactly(over, under, roots, push, t):
    """All roots are different and none is 0"""
    out = value(over, 0) / value(under, 0)
    for r in roots:
        rest = under[0]
        for other in roots:
            rest = rest * (r - other) if other != r else rest
        out += value(over, r) / (rest * r) * cmath.exp(r * t)
    return (out * push).real


def answers(over, under, push, seconds, do="pushed", what=("answers", "times", "highest", "ends_at", "settled")):
    lines = [f"    system.over({x:.7f})" for x in over] + [f"    system.under({x:.7f})" for x in under]
    machine = vm.Machine(middle.lower(understand({"main": "use system\ndef start() {\n    system.begin()\n" + "\n".join(lines) + f"\n    system.{do}({push:.4f}, {seconds:.4f})\n}}\n", "system": PACKAGE, "numbers": NUMBERS, "maths": MATHS, "space": SPACE})))
    machine.call("start")
    floats = lambda name: [struct.unpack("f", struct.pack("I", word & 0xffffffff))[0] for word in machine.raw(name)]
    return {name: floats(f"system_{name}") for name in what}


class System(unittest.TestCase):
    def compare(self, over, under, roots, push, seconds):
        found = answers(over, under, push, seconds)
        right = [exactly(over, under, roots, push, t) for t in found["times"][:1001]]
        big = max(map(abs, right))
        self.assertEqual(len(found["answers"][:1001]), 1001)
        self.assertLess(max(abs(a - b) for a, b in zip(found["answers"], right)), 2e-4 * big, (over, under))
        return found, right

    def test_shaken(self):
        """How big the answer to a wave is, and how late. In a book that is over(s) / under(s), with s = i * w. The degrees never jump, also when it is more than one turn late"""
        luck = random.Random(3)
        for over, under in (([1200, 20000], [300, 1200, 20000]), ([1], [1, 0.1, 1]), ([1], [1, 2, 3, 2, 1, 1]), ([luck.uniform(1, 3) for _ in range(3)], [luck.uniform(1, 3) for _ in range(5)])):
            found = answers(over, under, 0.01, 50, "shaken", ("shakes", "follows", "behind", "rings", "rings_at"))
            before = 0
            for often, much, late in zip(found["shakes"][:401], found["follows"], found["behind"]):
                right = value(over, 2j * cmath.pi * often) / value(under, 2j * cmath.pi * often)
                self.assertAlmostEqual(much / abs(right), 1, delta=1e-3)
                self.assertAlmostEqual(cmath.exp(-1j * late * cmath.pi / 180) / (right / abs(right)), 1, delta=1e-2)
                self.assertLess(abs(late - before), 100)
                before = late
            self.assertAlmostEqual(found["shakes"][400], 50, delta=1e-2)
            self.assertEqual(found["rings"][0], max(found["follows"][:401]))

    def test_any_system(self):
        luck = random.Random(5)
        for size in (1, 2, 2, 3, 4, 5):
            roots = []
            while len(roots) < size:
                if size - len(roots) >= 2 and luck.random() < 0.6:
                    r = complex(-luck.uniform(0.2, 2), luck.uniform(0.5, 6))
                    roots += [r, r.conjugate()]
                else:
                    roots.append(complex(-luck.uniform(0.3, 4) - len(roots)))
            under = [luck.uniform(0.5, 3)]
            for r in roots:
                under = times(under, [1, -r])
            under = [round(x.real, 7) if isinstance(x, complex) else x for x in under]
            over = [luck.uniform(-3, 3) for _ in range(luck.randint(1, size + 1))]
            with self.subTest(size=size, roots=roots):
                self.compare(over, under, roots, luck.uniform(0.5, 4), 6)

    def test_the_curb(self):
        """The car of examples/curb"""
        for damper in (600.0, 1800.0):
            under, half = [300.0, damper, 20000.0], damper / 600
            side = cmath.sqrt(half * half - 20000 / 300)
            found, right = self.compare([damper, 20000.0], under, [-half + side, -half - side], 10, 4)
            self.assertAlmostEqual(found["highest"][0], max(right), 2)
            last = max(i for i, x in enumerate(right) if abs(x - 10) > 0.2)
            self.assertAlmostEqual(found["settled"][0], found["times"][last + 1], 2)


if __name__ == "__main__":
    unittest.main()
