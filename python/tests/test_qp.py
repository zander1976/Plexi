"""./plexi test qp     packages/qp against the exact answer: every way the limits can hold, tried one by one"""
import itertools
import random
import struct
import unittest

import selfhost
import vm
from compiler import middle, understand

QP = (selfhost.HERE / "packages/qp/qp.plexi").read_text()


def solved(rows):
    """Gauss with pivots, for a square system given as rows with the right side last"""
    rows = [list(r) for r in rows]
    n = len(rows)
    for c in range(n):
        best = max(range(c, n), key=lambda r: abs(rows[r][c]))
        if abs(rows[best][c]) < 1e-12:
            return None
        rows[c], rows[best] = rows[best], rows[c]
        for r in range(n):
            if r != c:
                f = rows[r][c] / rows[c][c]
                rows[r] = [x - f * y for x, y in zip(rows[r], rows[c])]
    return [rows[i][n] / rows[i][i] for i in range(n)]


def exactly(p, q, a, low, high):
    n, m = len(q), len(low)
    best, best_z = None, None
    for holds in itertools.product((None, "low", "high"), repeat=m):
        active = [(r, low[r] if h == "low" else high[r]) for r, h in enumerate(holds) if h]
        if any(h == "high" and low[r] == high[r] for r, h in enumerate(holds)):
            continue
        k = len(active)
        system = []
        for i in range(n):
            system.append([p[i][j] for j in range(n)] + [a[r][i] for r, _ in active] + [-q[i]])
        for r, edge in active:
            system.append(a[r] + [0] * k + [edge])
        z = solved(system)
        if z is None:
            continue
        z = z[:n]
        if all(low[r] - 1e-9 <= sum(a[r][i] * z[i] for i in range(n)) <= high[r] + 1e-9 for r in range(m)):
            cost = 0.5 * sum(z[i] * p[i][j] * z[j] for i in range(n) for j in range(n)) + sum(q[i] * z[i] for i in range(n))
            if best is None or cost < best - 1e-12:
                best, best_z = cost, z
    return best_z


def run(p, q, a, low, high, times=1):
    n, m = len(q), len(low)
    lines = []
    for name, values in (("p", [x for row in p for x in row]), ("q", q), ("a", [x for row in a for x in row]), ("low", low), ("high", high)):
        lines += [f"    {name}.{i} = {x:.7f}" for i, x in enumerate(values)]
    source = (f"use qp\nmemory {{\n    p = {n * n} float\n    q = {n} float\n    a = {m * n} float\n    low = {m} float\n    high = {m} float\n    found = {n} float\n    rounds = int\n}}\n"
              f"def start() {{\n" + "\n".join(lines) + f"\n    count k below {times} {{ qp.solve(p, q, a, low, high) }}\n    each found as x at i {{ x = qp.answer.i }}\n    rounds = qp.rounds\n}}\n")
    machine = vm.Machine(middle.lower(understand({"main": source, "qp": QP})))
    machine.call("start")
    return [struct.unpack("f", struct.pack("I", w & 0xffffffff))[0] for w in machine.raw("found")], machine.raw("rounds")[0]


class Qp(unittest.TestCase):
    def test_no_limits(self):
        """Then it is only equations: P z = -q"""
        p = [[4, 1], [1, 3]]
        z, _ = run(p, [1, 2], [[1, 0]], [-1e20], [1e20])
        right = solved([[4, 1, -1], [1, 3, -2]])
        for a, b in zip(z, right):
            self.assertAlmostEqual(a, b, delta=1e-3)

    def test_a_box(self):
        """Each number on its own, held in a box: the best without the box, taken back to its edge"""
        z, _ = run([[2, 0, 0], [0, 1, 0], [0, 0, 4]], [-6, 1, 2], [[1, 0, 0], [0, 1, 0], [0, 0, 1]], [-1, -1, -0.25], [1, 1, 1])
        for a, b in zip(z, [1, -1, -0.25]):
            self.assertAlmostEqual(a, b, delta=1e-3)

    def test_any(self):
        luck = random.Random(4)
        for _ in range(12):
            n, m = luck.randint(2, 5), luck.randint(1, 5)
            g = [[luck.uniform(-1, 1) for _ in range(n)] for _ in range(n)]
            p = [[sum(g[k][i] * g[k][j] for k in range(n)) + (0.5 if i == j else 0) for j in range(n)] for i in range(n)]
            q = [luck.uniform(-2, 2) for _ in range(n)]
            a = [[luck.uniform(-1, 1) for _ in range(n)] for _ in range(m)]
            low = [luck.choice([-1e20, luck.uniform(-1, 0)]) for _ in range(m)]
            high = [luck.choice([1e20, luck.uniform(0, 1)]) for _ in range(m)]
            right = exactly(p, q, a, low, high)
            z, rounds = run(p, q, a, low, high)
            with self.subTest(n=n, m=m, rounds=rounds):
                self.assertLess(rounds, 400)
                for x, y in zip(z, right):
                    self.assertAlmostEqual(x, y, delta=5e-3)

    def test_again_is_quicker(self):
        """The same question again begins where the last one ended"""
        p, q, a = [[3, 1], [1, 2]], [-4, -4], [[1, 1]]
        _, first = run(p, q, a, [-1e20], [1.0])
        _, again = run(p, q, a, [-1e20], [1.0], times=2)
        self.assertLess(again, first)


if __name__ == "__main__":
    unittest.main()
