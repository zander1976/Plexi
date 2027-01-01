"""./plexi test fit       packages/fit against Python, that counts exactly here"""
import random
import subprocess
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from compiler import compile_text, read_files

HERE = Path(__file__).resolve().parent.parent.parent
MAIN = """use fit
memory { out = 45 float }
def begin(int n) { fit.begin(n) }
def put(int c, float x) { fit.put(c, x) }
def row(float y) { fit.row(y) }
def ask(int n) {
    fit.solve()
    out.0 = fit.start
    out.1 = fit.explains
    out.2 = fit.off_by
    count c below n { i = 3 + c * 3
        out.i = fit.columns.c.slope
        a = i + 1
        out.a = fit.columns.c.unsure
        b = i + 2
        out.b = fit.columns.c.chance }
}
def read(int i) -> float { return out.i }"""


def build(folder, rows):
    n = len(rows[0]) - 1
    header, code = compile_text({"main": MAIN} | {name: (HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("fit", "stats", "numbers", "linear", "maths")}, "t")
    (folder / "t.h").write_text(header)
    text = ",".join("{" + ",".join(f"{x!r}f" for x in row) + "}" for row in rows)
    (folder / "m.c").write_text(f"""#include <stdio.h>
        #include "t.h"
        static float rows[][{n + 1}] = {{{text}}};
        int main(void) {{ t_begin({n}); for (int r = 0; r < {len(rows)}; r++) {{ for (int c = 0; c < {n}; c++) t_put(c, rows[r][c]); t_row(rows[r][{n}]); }}
            t_ask({n}); for (int i = 0; i < {3 + 3 * n}; i++) printf("%.9g ", t_read(i)); }}""")
    (folder / "t.c").write_text(code)
    subprocess.run(["cc", "-O2", "-ffp-contract=off", "-fsanitize=address,undefined", "-I", folder, folder / "t.c", folder / "m.c", "-lm", "-o", folder / "t"], check=True)
    return subprocess.run([folder / "t"], capture_output=True, text=True)


def exactly(rows):
    """The usual way, with fractions, so nothing is lost: start, explains, off_by, and slope and unsure of each"""
    import struct
    real = lambda x: Fraction(struct.unpack("f", struct.pack("f", x))[0])
    xs, ys = [[Fraction(1), *map(real, row[:-1])] for row in rows], [real(row[-1]) for row in rows]
    n = len(xs[0])
    table = [[sum(x[i] * x[j] for x in xs) for j in range(n)] + [sum(x[i] * y for x, y in zip(xs, ys))] + [Fraction(i == j) for j in range(n)] for i in range(n)]
    for i in range(n):
        p = next(r for r in range(i, n) if table[r][i])
        table[i], table[p] = table[p], table[i]
        table[i] = [v / table[i][i] for v in table[i]]
        for r in range(n):
            if r != i:
                table[r] = [a - table[r][i] * b for a, b in zip(table[r], table[i])]
    slopes = [table[i][n] for i in range(n)]
    left = sum((y - sum(a * b for a, b in zip(x, slopes))) ** 2 for x, y in zip(xs, ys))
    middle = sum(ys) / len(ys)
    each = left / (len(xs) - n)
    return float(slopes[0]), float(1 - left / sum((y - middle) ** 2 for y in ys)), float(each) ** 0.5, [(float(slopes[i]), float(each * table[i][n + 1 + i]) ** 0.5) for i in range(1, n)]


class Fit(unittest.TestCase):
    def test_against_fractions(self):
        luck = random.Random(8)
        for n, many, far in ((1, 3, 0), (1, 40, 1000), (2, 30, 0), (3, 400, 50), (6, 300, 0), (12, 200, 5), (2, 3000, 1900)):
            with self.subTest(columns=n, rows=many, far=far), tempfile.TemporaryDirectory() as folder:
                real = [luck.uniform(-3, 3) for _ in range(n)]
                rows = []
                for _ in range(many):
                    xs = [far + luck.gauss(0, 1 + 3 * c) for c in range(n)]
                    if n > 2:
                        xs[1] = xs[0] * 0.9 + luck.gauss(0, 0.5)            # two that mostly say the same
                    rows.append([*xs, 7 + sum(a * b for a, b in zip(xs, real)) + luck.gauss(0, 2)])
                done = build(Path(folder), rows)
                self.assertEqual(done.stderr, "")
                got = list(map(float, done.stdout.split()))
                start, explains, off_by, columns = exactly(rows)
                self.assertAlmostEqual(got[1], explains, delta=1e-4)
                self.assertAlmostEqual(got[2], off_by, delta=off_by * 1e-3)
                for c, (slope, unsure) in enumerate(columns):
                    self.assertAlmostEqual(got[3 + 3 * c], slope, delta=unsure * 0.01)
                    self.assertAlmostEqual(got[4 + 3 * c], unsure, delta=unsure * 1e-3)
                    if abs(slope / unsure) > 8 and many > 30:
                        self.assertLess(got[5 + 3 * c], 1e-6)
                self.assertAlmostEqual(got[0], start, delta=0.01 * (1 + far) * sum(u for _, u in columns))

    def test_columns_that_say_the_same(self):
        for third in (lambda a, b: a + b, lambda a, b: 4.0, lambda a, b: a * 3 + 100):
            luck = random.Random(3)
            rows = [[a, b, third(a, b), a - b] for a, b in ((luck.uniform(0, 9), luck.uniform(0, 9)) for _ in range(50))]
            with tempfile.TemporaryDirectory() as folder:
                self.assertIn("says nothing new", build(Path(folder), rows).stderr)


SPEED = [4, 4, 7, 7, 8, 9, 10, 10, 10, 11, 11, 12, 12, 12, 12, 13, 13, 13, 13, 14, 14, 14, 14, 15, 15, 15, 16, 16, 17, 17, 17, 18, 18, 18, 18, 19, 19, 19, 20, 20, 20, 20, 20,
         22, 23, 24, 24, 24, 24, 25]
DISTANCE = [2, 10, 4, 22, 16, 10, 18, 26, 34, 17, 28, 14, 20, 24, 28, 26, 34, 34, 46, 26, 36, 60, 80, 20, 26, 54, 32, 40, 32, 40, 50, 42, 56, 76, 84, 36, 46, 68, 32, 48, 52,
            56, 64, 66, 54, 70, 92, 93, 120, 85]
LINE = """use fit
memory { xs = room for 100 float
    ys = room for 100 float
    out = 20 float }
def put(float x, float y) { add x to xs
    add y to ys }
def ask() {
    it = fit.line(xs, ys)
    out.0 = it.start
    out.1 = it.start_unsure
    out.2 = it.start_t
    out.3 = it.start_chance
    out.4 = it.slope
    out.5 = it.slope_unsure
    out.6 = it.slope_t
    out.7 = it.slope_chance
    out.8 = it.explains
    out.9 = it.off_by
    out.10 = as_float(it.n)
    fit.begin(1)
    in order xs as x at i {
        fit.put(0, x)
        fit.row(ys.i)
    }
    fit.solve()
    out.11 = fit.start_is.slope
    out.12 = fit.start_is.unsure
    out.13 = fit.start_is.t
    out.14 = fit.start_is.chance
    out.15 = fit.columns.0.t
}"""


class Line(unittest.TestCase):
    def test_cars(self):
        """R's summary(lm(dist ~ speed, data = cars)), as R prints it"""
        import ctypes
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            (home / "main.plexi").write_text(LINE)
            header, code = compile_text(read_files(home), "l")
            (home / "l.h").write_text(header)
            (home / "l.c").write_text(code)
            subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", str(home / "l.c"), "-o", str(home / "l.so")], check=True)
            made = ctypes.CDLL(str(home / "l.so"))
            made.l_put.argtypes = [ctypes.c_float, ctypes.c_float]
            for x, y in zip(SPEED, DISTANCE):
                made.l_put(x, y)
            made.l_ask()
            get = made.l_out_get
            get.restype, get.argtypes = ctypes.c_float, [ctypes.c_int32]
            got = [get(i) for i in range(16)]
        right = [-17.5791, 6.7584, -2.601, 0.0123, 3.9324, 0.4155, 9.464, 1.49e-12, 0.6511, 15.38, 50]
        for mine, r in zip(got, right):
            self.assertLessEqual(abs(mine - r), abs(r) * 2e-3, (got, mine, r))
        for mine, r in zip(got[11:], [-17.5791, 6.7584, -2.601, 0.0123, 9.464]):          # the start of fit.solve() too
            self.assertLessEqual(abs(mine - r), abs(r) * 2e-3, (got, mine, r))


if __name__ == "__main__":
    unittest.main()
