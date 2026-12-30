"""./plexi test points     numbers of a few bits with a point in them: `weights = 784 bits 8/2`

They mean the same as floats that are rounded when they are written down. And a sum of them is counted with whole numbers where that always fits. So here is a dice that writes
programs with such sums, and each runs twice: once with whole numbers and once with floats. Not one bit may be different."""
import random
import tempfile
import unittest
from pathlib import Path

import compiler
from compiler import CompileError, compile_text
from test_language import build_and_run


def program(R):
    """Eight functions that add things up. R: random.Random(seed)"""
    fm=[(R.choice([2,3,5,7,8,8,8,8,9,12,16]),) for _ in range(3)]; fm=[(t,R.randint(0,min(t,3))) for t,in fm]
    n=R.choice([8,16,40,100,300])
    out=[f"constant many = {n}","memory {"]+[f"    m{i} = {R.choice(['','room for '])}{n} bits {t}/{b}" for i,(t,b) in enumerate(fm)]+["    fs = 40 float","    bs = 40 byte","}"]
    rooms=['room' in out[2+i] for i in range(3)]
    out+=["def fill() {","    each bs as x at i { x = as_byte(rest(i * 37, 256)) }"]
    for i in range(3):
        e=f"(luck(i, {i}) - 0.5) * {R.choice(['1.0','3.0','8.0','0.3'])}"
        out.append(f"    count i below many {{ add {e} to m{i} }}" if rooms[i] else R.choice([f"    each m{i} as x at i {{ x = {e} }}",f"    count i below many {{ m{i}.i = {e} }}"]))
    out.append("}")
    def term(names,d=2):
        k=R.random()
        if d==0 or k<.35: return R.choice(names+[f"m{R.randrange(3)}.a",f"m{R.randrange(3)}.b",f"m{R.randrange(3)}.a"])
        if k<.42: return R.choice(["0.5","0.25","2.0","0.375","1.0"])
        if k<.47: return "as_float(as_int(bs.3))"
        a,b=term(names,d-1),term(names,d-1)
        if k<.72: return f"{a} * {b}" if not any(c in a+b for c in "+- ") else f"({a}) * ({b})"
        if k<.92: return f"({a} {R.choice('+-')} {b})"
        return R.choice([f"-({a})",f"({a}) / 4",f"({a}) * 0.1"])
    fs=[]
    for f in range(8):
        body=[f"    total = {R.choice(['0.0','0.0','1.5','0.1'])}"]
        if R.random()<.3: body.append("    other = 0.0")
        two=len(body)>1
        nest=R.random()<.3
        if nest: body.append("    count o below 3 {")
        body.append(R.choice([f"    count j below many {{",f"    count j from 1 to many - 1 {{","    in order m0 as g at j {"]))
        item="g" in body[-1].split()
        body+=["        a = j","        b = rest(j * 7 + s, many)"]
        names=["g"] if item else []
        for v in range(R.randint(0,2)):
            body.append(f"        v{v} = {term(names)}"); names.append(f"v{v}")
        if R.random()<.2: body.append("        a = rest(j + 1, many)")
        s=f"        total = total {R.choice('+-')} {term(names)}"
        if R.random()<.3: s+=f" {R.choice('+-')} {term(names)}"
        if R.random()<.3: s=f"        when {R.choice(names+['m0.a'])} > {R.choice(['0','0.25'])} {{ {s.strip()} }}"
        body.append(s)
        if two: body.append(f"        other = other + total * {R.choice(['0.5','0.001'])}" if R.random()<.5 else f"        other = other + {term(names)}")
        body.append("    }")
        if nest:
            if R.random()<.4: body.append("        total = total * 1.0" if R.random()<.3 else "        total = 0.0")
            body.append("    }")
        if R.random()<.4:
            body.append(R.choice(["    total = total * 0.3 + 0.1","    total = root(total * total)","    when total < 0 { total = 0 }","    total = m0.3 + total"]))
            if R.random()<.5: body+=["    count j below many { total = total + m1.j * 0.5 }"]
        body.append("    return total + other" if two else R.choice(["    return total","    return total * 0.3"]))
        out+=[f"def f{f}(int s) -> float {{"]+body+["}"]
    return "\n".join(out)


def closest(x, bits, before):
    """What this mask makes of x"""
    steps, half = 2 ** (bits - before), 2 ** (bits - 1)
    return max(-half, min(half - 1, (x * steps + 0.5) // 1)) / steps


class Points(unittest.TestCase):
    def answers(self, source, main, whole=True):
        """(what it says, how many sums are whole numbers)"""
        kept = compiler.count_whole
        if not whole:
            compiler.count_whole = lambda module: module
        try:
            header, code = compile_text(source, "t")
        finally:
            compiler.count_whole = kept
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), header, code, main)
        self.assertEqual(done.stderr, "")
        return done.stdout, code.count("int32_t total_in_steps = ")

    def test_what_a_dice_writes(self):
        main = "t_fill(); for (int s = 0; s < 3; s++) {" + "".join(f'{{ union {{ float x; int k; }} u; u.x = t_f{i}(s); printf("%08x ", u.k); }}' for i in range(8)) + "}"
        many = 0
        for seed in range(40):
            with self.subTest(seed):
                source = program(random.Random(seed))
                (one, whole), (other, none) = self.answers(source, main), self.answers(source, main, False)
                self.assertEqual(one, other)
                self.assertEqual(none, 0)
                many += whole
        self.assertGreater(many, 30)                        # or this says nothing

    def test_the_closest_one(self):
        for bits, before in ((8, 2), (8, 0), (8, 8), (5, 3), (2, 1), (12, 4), (24, 6)):
            tries = [0, 0.3, -0.3, 1.49, -1.51, 1e9, -1e9, 0.0078125, -0.0078125, 3.99, 100]
            source = f"memory {{ xs = 20 bits {bits}/{before} }}\ndef put(int i, float x) {{ xs.i = x }}\ndef get(int i) -> float {{ return xs.i }}\n"
            main = "".join(f"t_put({i}, (float){x}); " for i, x in enumerate(tries)) + 'for (int i = 0; i < 12; i++) printf("%.9g ", t_get(i));'
            for x, found in zip([*tries, 0], self.answers(source, main)[0].split(), strict=True):
                self.assertAlmostEqual(float(found), closest(x, bits, before), delta=abs(closest(x, bits, before)) * 1e-7, msg=(bits, before, x))      # printed from a float of 32 bits

    def test_only_if_it_fits(self):
        """784 * 128 * 128 is less than 2 to the power of 24, and 1100 times that is not"""
        for many, whole in ((784, 1), (1000, 1), (1100, 0)):
            source = f"memory {{ a = {many} bits 8/2\n b = {many} bits 8/1 }}\ndef f() -> float {{ total = 0.0\ncount i below {many} {{ total = total + a.i * b.i }}\ntotal = total * 0.3\nreturn total }}"
            self.assertEqual(self.answers(source, "")[1], whole, many)

    def test_what_is_wrong(self):
        for source, message in (("memory { a = 9 bits 30/2 }", "from 2 to 24 bits"), ("memory { a = 9 bits 8/9 }", "not more of them before the point"), ("layout x { bits 8/2 a }", "only for memory"),
                                ("memory { a = 9 bits 8/2 }\ndef f(many float all) { }\ndef g() { f(a) }", "ask for one at a time"),
                                ("memory { a = 9 bits 8/2 }\ndef g() { in order a as x { x = 1 } }", "can only change in an each")):
            with self.subTest(source), self.assertRaises(CompileError) as caught:
                compile_text(source, "t")
            self.assertIn(message, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
