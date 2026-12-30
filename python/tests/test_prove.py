"""./plexi test prove     a proof is worth nothing if the prover calculates differently than the program"""
import ctypes
import os
import random
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent.parent
try:
    import z3
except ImportError:
    ours = HERE / "python/.venv/bin/python"
    if not ours.exists() or Path(sys.prefix) == HERE / "python/.venv":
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
def i6(float x, float y, int n) -> int { m = as_int(x)
    when n has 5 or m has bit(n) { m = m with n without 8 }
    return different_bits(shifted(m, n), both_bits(shifted(n, m), bit(m) - 1)) }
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
        self.assertEqual(tried, 6000)

    # Memory. Random programs run for real. Whatever happened must be possible for the prover, with all that it takes for granted.

    MEMORY = """layout spot { float x
 int n }
layout troll { int number
 int life
 spot at }
memory { all = room for 6 troll, named by number, packed by PACKING
    few = 3 troll, packed by PACKING
    gold = int(5)
    more = room for 4 int
    is_on = bool(true)
    there = spot }
def lost(int n) -> int { when n > few.1.life { n = n - gold }
 return n }
def make(int n) { when count(all) < 5 { add troll(n, n * 2, spot(as_float(n), 1)) to all } }
"""
    LINES = ["gold = gold + a", "gold = lost(b)", "make(a)", "make(b)", "make(3)", "all.life = all.life - gold where life > b", "few.life = few.number + a",
             "all.life = 7 named a", "all.at.n = all.at.n + all.life", "remove all where life < gold", "remove all named b", "clear more",
             "few.i.at.x = as_float(a) * 0.5", "few.at = spot(1, b)", "few.2 = troll(a, b, there)", "there = few.i.at", "there.n = there.n + count(all)",
             "each all as me { life = me.life + 1\n when me.number == a { life = 0\n at.n = me.life } }",
             "each few as me at k where life > 0 { find all as one where one.life > me.life { number = one.number } }",
             "find all as it at k where life > a { gold = it.life\n all.k.life = 0 } otherwise { gold = -1 }",
             "find all as it at k named b { all.k.at.x = 9 }", "find few as it nearest it.at.x { gold = it.number }",
             "in order all as one at k { all.k.life = one.life + gold\n gold = gold + 1 }", "in order few as one where life > 0 { gold = gold + one.life }",
             "count k below 3 { few.k.number = few.k.number + k }", "count k below a { gold = gold + 2 }", "gold = sum(few.life)",
             "when is_on { is_on = false\n make(gold) }", "choose { when gold > 9 { gold = 9 }\n when a > b { few.0.life = a }\n otherwise { clear all } }",
             "when count(more) < 4 { add b to more }", "x = few.i\n x.life = x.life + 1\n few.i = x", "repeat until gold <= 3 { gold = gold / 2 - 1 }",
             "m = a\n repeat until m <= 2 { m = m - 3 }\n gold = m", "m = 0\n in order all as one { m = m + one.life }\n gold = m",
             "m = 0\n count k below a { m = m + k }\n few.1.life = m"]

    def test_what_happens_is_possible(self):
        luck, sure = random.Random(int(os.environ.get("SEED", 7))), 0
        for turn in range(int(os.environ.get("PROGRAMS", 60))):
            packing = "field" if turn % 2 else "item"
            lines = [luck.choice(self.LINES) for _ in range(luck.randint(2, 7))]
            lines = [re.sub(r"\bm\b", f"m{at}", re.sub(r"\bx = few", f"x{at} = few", line).replace("\n x.life = x.life", f"\n x{at}.life = x{at}.life").replace(
                "few.i = x", f"few.i = x{at}")) for at, line in enumerate(lines)]
            code = self.MEMORY.replace("PACKING", packing) + "def go(int a, int b, int i) { make(1)\n make(2)\n" + "\n".join(lines) + "\n}\n"
            module = understand(code)
            go = next(f for f in module.functions if f.name == "go")
            header, source = emit(module, "t")
            follower = proof.Follower(module, go, at_the_start=True)
            with tempfile.TemporaryDirectory() as name:
                folder = Path(name)
                (folder / "t.h").write_text(header)
                flat = [("all", f) for f in ("number", "life", "at.x", "at.n")] + [("few", f) for f in ("number", "life", "at.x", "at.n")]
                show = "".join(f'for (int k = 0; k < t_{g}_count(); k++) printf("{g} {f} %d %g\\n", k, (double)t_{g}_get(k).{f});' for g, f in flat)
                show += "".join(f'for (int k = 0; k < t_{g}_count(); k++) printf("{g} . %d %g\\n", k, (double)t_{g}_get(k){more});' for g, more in (
                    ("gold", ""), ("more", ""), ("is_on", "")))
                show += 'for (int k = 0; k < 1; k++) printf("there x 0 %g\\nthere n 0 %g\\n", (double)t_there_get(0).x, (double)t_there_get(0).n);'
                (folder / "t.c").write_text(source + '#include <stdio.h>\nint main(int c, char **v) { (void)c; t_go(atoi(v[1]), atoi(v[2]), atoi(v[3]));'
                                            'printf("all count 0 %d\\nmore count 0 %d\\n", t_all_count(), t_more_count());' + show + "}")
                subprocess.run(["cc", "-std=gnu11", "-O1", "-ffp-contract=off", "-fwrapv", "-pthread", "-w", f"-I{folder}", str(folder / "t.c"), "-o",
                                str(folder / "run")], check=True)
                for _ in range(3):
                    given = luck.randint(-3, 9), luck.randint(-3, 9), luck.randint(0, 2)
                    done = subprocess.run([folder / "run", *map(str, given)], check=True, capture_output=True, text=True).stdout
                    happened = [follower.inputs[name] == value for name, value in zip("abi", given)]
                    for line in done.splitlines():
                        group, field, at, value = line.split()
                        now = follower.names["@" + group]
                        if field == "count":
                            happened.append(now["count"] == int(value))
                            continue
                        part = now["data"]
                        for name in field.strip(".").split(".") if field != "." else []:
                            part = part[name]
                        said = part.get(z3.BitVecVal(int(at), 32))
                        happened.append(z3.fpEQ(said, z3.FPVal(float(value), proof.FLOAT)) if z3.is_fp(said) else
                                        said == (float(value) != 0) if z3.is_bool(said) else said == int(value))
                    solver = z3.Solver()
                    solver.set("timeout", 60000)
                    solver.add(*follower.facts(len(follower.known)), *happened[:3])
                    self.assertEqual(solver.check(*happened), z3.sat, f"{code}\n{given}\n{done}")
                    solver.add(z3.Not(z3.And(*happened)))
                    sure += solver.check() == z3.unsat
        self.assertGreater(sure, 30)            # and often nothing else is possible, so it does not just say yes to everything

    def test_contracts(self):
        others = {"main": "layout pay { int amount }\nlayout hurt { int number\n int by }\ndef go() { bank.update() }\ndef start() { bank.start() }"}
        for bank, wanted in (
            ("gold >= 0 and gold <= 1000 | gold = gold + it.amount", "?"),
            ("gold >= 0 and gold <= 1000 | when it.amount > 0 and it.amount < 100 { gold = gold + it.amount }\n when gold > 1000 { gold = 1000 }", "yes"),
            ("all.life > 0 | all.life = all.life - it.amount named 1", "?"),
            ("all.life > 0 | all.life = all.life - it.amount named 1\n remove all where life <= 0", "yes"),
            ("all.life > 0 | when it.amount > 0 { all.life = it.amount where number == it.amount }", "yes"),
            ("all.life > 0 | when count(all) < 20 { add troll(1, it.amount) to all }", "?"),
            ("count(all) <= 7 | when count(all) < 7 { add troll(1, it.amount) to all }", "yes"),
            ("count(all) <= 7 | when count(all) < 8 { add troll(1, it.amount) to all }", "?"),
            ("all.life > 0 | each all as me { when me.life > 5 { life = me.life - 3 } }", "yes"),
            ("all.life > 0 | each all as me { when me.life > 2 { life = me.life - 3 } }", "?"),
            ("gold == 5 | all.life = 3", "yes"),
            ("gold == 6 | all.life = 3", "?"),                      # already wrong at the start
            ("all.life <= 5 | find all as one at i where life > 1 { all.i.life = one.life / 2 }", "yes"),
            ("sum(all.life) >= before(sum(all.life)) | gold = 3", "?"),
        ):
            promise, what = bank.split(" | ")
            text = f"contract {{ promises {promise}\n told pay }}\n" + """layout troll { int number
 int life }
memory { gold = int(5)
 all = room for 20 troll, named by number }
def start() { count i below 3 { add troll(i, 4) to all } }
def update() { }
when told pay as it { """ + what + " }"
            with self.subTest(bank=bank), tempfile.TemporaryDirectory() as name:
                for file, words in {**others, "bank": text}.items():
                    (Path(name) / f"{file}.plexi").write_text(words)
                done = subprocess.run([sys.executable, HERE / "python/prove.py", name], capture_output=True, text=True)
                self.assertEqual(done.stderr, "")
                line = next(line for line in done.stdout.splitlines() if "bank: " in line)
                self.assertEqual(line.split()[0], wanted, done.stdout)

    def test_a_whole_game(self):
        done = subprocess.run([sys.executable, HERE / "python/prove.py", HERE / "examples/meadow"], capture_output=True, text=True)
        self.assertEqual({line.split()[0] for line in done.stdout.splitlines()}, {"yes"}, done.stdout + done.stderr)
        self.assertEqual(done.stdout.count("every turn keeps it"), 7)

    def judged(self, code):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "t.plexi"
            path.write_text(code)
            done = subprocess.run([sys.executable, HERE / "python/prove.py", path], capture_output=True, text=True)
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
            ("memory { m = 3 int }\ndef f(int n) -> int { promises result == n\n return n + m.0 }", "?", "depending on what is in memory"),
            ("def f(vec3 a) -> bool { promises result\n b = a\n b.y = 3\n b.0 = b.y\n return b.x == 3 and b.z == a.z and a.y == a.y }", "yes", "proven"),
            ("def f(int n) -> int { expects n > 0 and n < 1000\n promises result == n * 16\n count i below 4 { n = n + n }\n return n }", "yes", "proven"),
            ("def f(int n) -> int { promises result != 60\n count i from 1 to n { }\n return n }", "NO", "n is 60"),
            ("def f(int n) -> int { promises result == 9\n repeat until n == 9 { n = 9 }\n return n }", "yes", "as long as its loop ends"),
        ]:
            with self.subTest(code=code):
                status, said = self.judged(code)
                line = next(line for line in said.splitlines() if line[4:].startswith("f "))
                self.assertTrue(line.startswith(mark), said)
                self.assertIn(words, said)
                self.assertEqual(status, 1 if mark == "NO" else 0)


if __name__ == "__main__":
    unittest.main()
