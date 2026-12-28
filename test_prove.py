"""python3 test_prove.py     a proof is worth nothing if the prover calculates differently than the program"""
import ctypes
import random
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
try:
    import z3
except ImportError:
    ours = HERE / ".venv/bin/python"
    if not ours.exists() or Path(sys.prefix) == HERE / ".venv":
        sys.exit("This needs z3, see the top of prove.py")
    sys.exit(subprocess.run([ours, *sys.argv]).returncode)

from compiler import emit, proof, understand

CODE = """
constant small = 0.1
layout pair { float a
 vec3 v
 int n }
def f0(float x, float y, int n) -> float { return x + y * small - 3 }
def f1(float x, float y, int n) -> float { return (x - y) / (y * y + 0.3) }
def f2(float x, float y, int n) -> float { return -x / y }
def f3(float x, float y, int n) -> float {
    a = vec3(x, y, 1.1) * 0.7 - vec3(y, y, x) / x
    a = -a + x * vec3(1, 2, 3)
    return a.x + a.y * a.z
}
def f4(float x, float y, int n) -> float {
    out = 1.0
    choose {
        when x > y and n > 3 { out = x
            n = n + 1 }
        when x == y or not (n != 2) { when n < 0 { out = y } }
        otherwise { p = helper(pair(x, vec3(y, x, 2), n * n))
            out = p.v.x
            x = 0 }
    }
    return out + x
}
def helper(pair p) -> pair { when p.n > 100 { p = pair(1, p.v * 2, 3) }
    return pair(p.a, vec3(p.v.y * p.a, 1, p.a), 0 - p.n) }
def f5(float x, float y, int n) -> float { return root(x) + luck(n, 3) * as_float(n) - luck(3, n) }
def i5(float x, float y, int n) -> int { return as_int(as_byte(n)) * 3 - as_int(as_byte(as_int(x) + 97)) }
def i3(float x, float y, int n) -> int { return as_int(x) + as_int(y / x) * 3 }
def i4(float x, float y, int n) -> int { m = as_int(x)
    when m == 0 { m = 3 }
    return n / m * 5 + rest(n, m) + rest(m, -1) - n / -7 }
def f7(float x, float y, int n) -> float {
    m = mat4(vec3(x, y, 1), vec3(0.3, x, y), vec3(y, 2, x), vec3(x, x, y)) * mat4(vec4(x, 1, y, 2), vec4(1, y, 2, x), vec4(y, y, 1, 0.1), vec4(1, 2, x, y))
    v = m * vec4(vec3(x, 0.7, y), 1.5) - vec4(y, x, 1, 2) / 3
    p = m * vec3(v)
    i = rest(n, 4)
    j = rest(n / 4, 4)
    return m.i.j + v.i * p.z + m.3.j * m.i.x - -v.w + p.1 }
def f6(float x, float y, int n) -> float { yes = (x < y) == (n > 2)
    out = 1.0
    when yes != false { out = 2 }
    return out }
def i0(float x, float y, int n) -> int { return n * n * 7 - n + 2147483647 }
def i1(float x, float y, int n) -> int { when x <= y or x >= 100 { n = -n }
    when x != x { n = 5 }
    return n }
def i2(float x, float y, int n) -> int { when n >= 0 and n <= 50 or n == -1 { p = helper(pair(1, vec3(1, 1, 1), n))
        n = p.n }
    return n }
"""


def bits(x):
    return struct.unpack("I", struct.pack("f", x))[0]


class Prover(unittest.TestCase):
    def test_calculates_like_the_program(self):
        module = understand(CODE)
        header, code = emit(module, "t")
        luck, tried = random.Random(1), 0
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "t.h").write_text(header)
            (folder / "t.c").write_text(code)
            subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-shared", "-fPIC", f"-I{folder}",
                            str(folder / "t.c"), "-o", str(folder / "t.so")], check=True)
            library = ctypes.CDLL(str(folder / "t.so"))
            for function in module.functions:
                if function.name == "helper":
                    continue
                run = getattr(library, f"t_{function.name}")
                run.argtypes = [ctypes.c_float, ctypes.c_float, ctypes.c_int32]
                run.restype = ctypes.c_float if function.returns == "float" else ctypes.c_int32
                follower = proof.Follower(module, function)
                for _ in range(400):
                    pick = lambda: luck.choice([0.0, -0.0, 1.0, 100.0, 1e-40, -3e38, 3e38, 0.1, luck.uniform(-9, 9),
                                                luck.uniform(-1e5, 1e5), luck.uniform(-1, 1) * 1e-20, luck.uniform(-1, 1) * 1e30])
                    x, n = pick(), luck.choice([0, 1, 2, 3, 4, -1, 50, 51, 2**31 - 1, -2**31, luck.randrange(-2**31, 2**31)])
                    y = luck.choice([x, pick()])
                    x, y = (struct.unpack("f", struct.pack("f", v))[0] for v in (x, y))
                    given = [(follower.inputs["x"], z3.fpBVToFP(z3.BitVecVal(bits(x), 32), proof.FLOAT)),
                             (follower.inputs["y"], z3.fpBVToFP(z3.BitVecVal(bits(y), 32), proof.FLOAT)),
                             (follower.inputs["n"], z3.BitVecVal(n, 32))]
                    said = z3.simplify(z3.substitute(follower.result, *given))
                    real = run(x, y, n)
                    if function.returns == "int":
                        same = said.as_signed_long() == real
                    elif real != real:
                        same = z3.is_true(z3.simplify(z3.fpIsNaN(said)))
                    else:
                        same = z3.simplify(z3.fpToIEEEBV(said)).as_long() == bits(real)
                    self.assertTrue(same, f"{function.name}({x!r}, {y!r}, {n}) is {real!r}, but the prover says {said}")
                    tried += 1
        self.assertEqual(tried, 5600)

    def judged(self, code):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "t.tiny"
            path.write_text(code)
            done = subprocess.run([sys.executable, HERE / "prove.py", path], capture_output=True, text=True)
        self.assertEqual(done.stderr, "")
        return done.returncode, done.stdout

    def test_verdicts(self):
        for code, mark, words in [
            ("def f(int n) -> int { promises result >= 0\n when n < 0 { n = -n }\n return n }", "NO", "n is -2147483648"),
            ("def f(int n) -> int { expects n > -9999\n promises result >= 0\n when n < 0 { n = -n }\n return n }", "yes", "proven"),
            ("def f(float x) -> float { promises result == x\n return x + 0.1 - 0.1 }", "NO", "x is "),
            ("def f(float x) -> float { promises result != 1234.5677\n return x }", "NO", "x is 1234.567"),
            ("def f(float x, float y) -> bool { promises result\n return x + y == y + x }", "yes", "proven"),
            ("def f(float x) -> float { expects x < 0 and x > 0\n return x }", "yes", ""),
            ("def g(int n) -> int { expects n > 0\n return n }\ndef f(int n) -> int { return g(n) }", "NO", "line 3: g expects n > 0"),
            ("def g(int n) -> int { expects n > 0\n return n }\ndef f(int n) -> bool { return n > 0 and g(n) == 1 }", "yes", ""),
            ("def f(int a, int b) -> int { return a / (b - 7) }", "NO", "line 1: divides by 0. Try b is 7"),
            ("def f(int a, int b) -> int { when b == 7 { b = 8 }\n return rest(a, b - 7) }", "yes", "proven"),
            ("def f(mat4 m, int i) -> float { return m.i.0 }", "NO", "a mat4 has no part"),
            ("def f(mat4 m, int i) -> float { expects i >= 0 and i < 4\n return m.i.0 }", "yes", "proven"),
            ("def f(vec3 a) -> bool { promises result\n m = mat4(vec3(1, 0, 0), vec3(0, 1, 0), vec3(0, 0, 1), vec3(0, 0, 0))\n b = m * a\n return b.x == a.x and b.z == a.z }", "yes", "proven"),
            ("outside c { def tick() }\ndef g() { tick() }\ndef f(int n) -> int { promises result == n\n return n }", "yes", "proven"),
            ("memory { m = 3 int }\ndef f(int n) -> int { promises result == n\n return n + m.0 }", "?", "uses memory"),
            ("def f(vec3 a) -> bool { promises result\n b = a\n b.y = 3\n b.0 = b.y\n return b.x == 3 and b.z == a.z and a.y == a.y }", "yes", "proven"),
            ("def f(int n) -> int { expects n > 0 and n < 1000\n promises result == n * 16\n count i below 4 { n = n + n }\n return n }", "yes", "proven"),
            ("def f(int n) -> int { promises result != 60\n count i from 1 to n { }\n return n }", "NO", "n is 60"),
            ("def f(int n) -> int { promises result == 9\n repeat until n == 9 { n = 9 }\n return n }", "?", "it has a loop"),
        ]:
            with self.subTest(code=code):
                status, said = self.judged(code)
                line = next(line for line in said.splitlines() if line[4:].startswith("f "))
                self.assertTrue(line.startswith(mark), said)
                self.assertIn(words, said)
                self.assertEqual(status, 1 if mark == "NO" else 0)


if __name__ == "__main__":
    unittest.main()
