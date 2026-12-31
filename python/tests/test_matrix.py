"""./plexi test matrix     packages/matrix against exact fractions"""
import random
import struct
import unittest
from fractions import Fraction

import selfhost
import vm
from compiler import middle, understand

PACKAGE = (selfhost.HERE / "packages/matrix/matrix.plexi").read_text()


def exactly(lines, goal):
    """The answer in fractions, or None if there is not exactly one"""
    rows, size = [[Fraction(x) for x in (*line, g)] for line, g in zip(lines, goal)], len(goal)
    for c in range(size):
        best = next((r for r in range(c, size) if rows[r][c]), None)
        if best is None:
            return None
        rows[c], rows[best] = rows[best], rows[c]
        rows[c] = [x / rows[c][c] for x in rows[c]]
        for r in range(size):
            if r != c and rows[r][c]:
                rows[r] = [x - rows[r][c] * y for x, y in zip(rows[r], rows[c])]
    return [row[-1] for row in rows]


def machine(main):
    return vm.Machine(middle.lower(understand({"main": main, "matrix": PACKAGE})))


class Matrix(unittest.TestCase):
    def solved(self, lines, goal):
        size = len(goal)
        puts = "".join(f"    matrix.put({r}, {c}, {x:.9f})\n" for r, line in enumerate(lines) for c, x in enumerate(line) if x)
        it = machine(f"use matrix\ndef start() {{\n    matrix.begin({size})\n{puts}" + "".join(f"    matrix.wants({r}, {g!r})\n" for r, g in enumerate(goal)) + "    matrix.solve()\n}\n")
        it.call("start")
        return it, bool(self.of(it, "is_one")[0]), self.of(it, "answer")[:size]

    def of(self, it, name):
        for full in (f"matrix_{name}", name):
            try:
                return [struct.unpack("f", struct.pack("I", word & 0xffffffff))[0] if name != "is_one" else word for word in it.raw(full)]
            except (KeyError, StopIteration):
                pass
        raise KeyError(name)

    def test_equations(self):
        luck = random.Random(3)
        for size in (1, 2, 3, 5, 8, 12):
            with self.subTest(size=size):
                lines = [[luck.randint(-40, 40) / 4 for _ in range(size)] for _ in range(size)]
                goal = [luck.randint(-400, 400) / 4 for _ in range(size)]
                wanted = exactly(lines, goal)
                _, is_one, found = self.solved(lines, goal)
                self.assertTrue(is_one)
                for a, b in zip(found, wanted):
                    self.assertAlmostEqual(a, float(b), delta=max(map(abs, map(float, wanted))) * 2e-6)

    def test_nothing_on_the_slope(self):
        """0 in the first place: without changing lines you would divide by it"""
        self.assertEqual(self.solved([[0, 1], [1, 0]], [3, 4])[1:], (True, [4, 3]))
        found = self.solved([[1e-6, 1], [1, 1]], [1, 2])[2]
        self.assertAlmostEqual(found[0], 1, delta=1e-5)

    def test_more_than_one_answer(self):
        for lines in ([[1, 2], [2, 4]], [[1, 2, 3], [4, 5, 6], [7, 8, 9]], [[0, 0], [1, 1]]):
            self.assertIsNone(exactly(lines, [1] * len(lines)))
            self.assertFalse(self.solved(lines, [1] * len(lines))[1], lines)

    def test_determinant_and_inverse(self):
        """det and inv after solve(), against fractions: inv(A) A is 1 on the slope, det is the product the book gives"""
        luck = random.Random(7)
        for size in (1, 2, 4, 6):
            with self.subTest(size=size):
                lines = [[luck.randint(-20, 20) / 4 for _ in range(size)] for _ in range(size)]
                if exactly(lines, [1] * size) is None:
                    continue
                it, is_one, _ = self.solved(lines, [1] * size)
                self.assertTrue(is_one)
                exact = [[Fraction(x) for x in line] for line in lines]
                det, rows = Fraction(1), [line[:] for line in exact]
                for c in range(size):
                    best = next(r for r in range(c, size) if rows[r][c])
                    if best != c:
                        rows[c], rows[best], det = rows[best], rows[c], -det
                    det *= rows[c][c]
                    for r in range(c + 1, size):
                        rows[r] = [x - rows[r][c] / rows[c][c] * y for x, y in zip(rows[r], rows[c])]
                found = machine(f"use matrix\ndef start() {{\n    matrix.begin({size})\n" + "".join(f"    matrix.put({r}, {c}, {x:.9f})\n" for r, line in enumerate(lines) for c, x in enumerate(line) if x)
                                + "".join(f"    matrix.wants({r}, 1)\n" for r in range(size)) + "    matrix.solve()\n    matrix.invert()\n}\ndef det() -> float { return matrix.determinant() }\n")
                found.call("start")
                self.assertAlmostEqual(found.call("det"), float(det), delta=abs(float(det)) * 1e-5)
                inverse = self.of(found, "inverse")
                big = max(abs(inverse[r * 300 + c]) for r in range(size) for c in range(size)) * max(abs(x) for line in lines for x in line) * size
                for r in range(size):
                    for c in range(size):
                        one = sum(inverse[r * 300 + k] * float(exact[k][c]) for k in range(size))
                        self.assertAlmostEqual(one, float(r == c), delta=1e-6 * big)
                self.assertEqual(self.of(found, "answer")[:size], self.of(it, "answer")[:size])          # what was solved stays

    def test_times(self):
        luck = random.Random(5)
        a, b = [luck.randint(-9, 9) for _ in range(6)], [luck.randint(-9, 9) for _ in range(12)]
        it = machine("use matrix\nmemory {\n    a = 6 float\n    b = 12 float\n    c = 8 float\n    t = 6 float\n}\ndef start() {\n" +
                     "".join(f"    {name}.{i} = 0.0 + {x}\n".replace("+ -", "- ") for name, all in (("a", a), ("b", b)) for i, x in enumerate(all)) +
                     "    each c as x at i { x = matrix.times(a, 3, b, 4, i) }\n    each t as x at i { x = matrix.turned(a, 3, 2, i) }\n}\n")
        it.call("start")
        self.assertEqual(self.of(it, "c"), [sum(a[r * 3 + k] * b[k * 4 + c] for k in range(3)) for r in range(2) for c in range(4)])
        self.assertEqual(self.of(it, "t"), [a[r * 3 + c] for c in range(3) for r in range(2)])


if __name__ == "__main__":
    unittest.main()
