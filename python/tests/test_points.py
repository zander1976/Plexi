"""./plexi test points     numbers of a few bits with a point in them: `weights = 784 bits 8/2`

They mean the same as floats that are rounded when they are written down. And `weights = 200704 bits 4 by 32`: every 32 of them share a point of their own (class Blocks). And a sum of them is counted with whole numbers where that always fits. So here is a dice that writes
programs with such sums, and each runs twice: once with whole numbers and once with floats. Not one bit may be different."""
import math
import random
import struct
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


def f32(x):
    return struct.unpack("f", struct.pack("f", x))[0]


def in_blocks(xs, bits, block):
    """What `bits B by K` keeps of these: every block takes the point that its biggest one needs, and the others are rounded into it"""
    return blocks_of(xs, bits, block)[0]


def blocks_of(xs, bits, block):
    """(what is kept, the point of every block: 127 + its power of two, 0 for a block of zeros)"""
    half, out, points = 1 << (bits - 1), [], []
    for b in range(0, len(xs), block):
        part = xs[b:b + block]
        most, p = max(abs(x) for x in part), 0
        if most > 0:
            p = min(max((struct.unpack("I", struct.pack("f", most))[0] >> 23) - (bits - 2), 1), 253)
            if f32(f32(most * 2.0 ** (127 - p)) + 0.5) >= half and p < 253:
                p += 1
        for x in part:
            n = 0 if p == 0 else math.floor(min(max(f32(f32(x * 2.0 ** (127 - p)) + 0.5), -half), half - 1))
            out.append(f32(n * 2.0 ** (p - 127)) if p else 0.0)
        points.append(p)
    return out, points


def summed_by_blocks(total, a, b, a_bits, a_block, b_bits, b_block, from_a, from_b, many):
    """What total = total + a.(from_a + j) * b.(from_b + j) for j below many gives, block by block. A list of floats for a is no table with blocks:
    then each block adds floats times its codes, one after the other, and multiplies by its point once. Two tables with blocks: each block is a
    whole number, so it is exact, and only adding it to the total rounds"""
    va, pa = blocks_of(a, a_bits, a_block) if a_bits else (a, None)
    vb, pb = blocks_of(b, b_bits, b_block)
    j = 0
    while j < many:
        to = min(many, ((from_b + j) // b_block + 1) * b_block - from_b)
        if pa is not None:
            to = min(to, ((from_a + j) // a_block + 1) * a_block - from_a)
        point = 2.0 ** (pb[(from_b + j) // b_block] - 127) if pb[(from_b + j) // b_block] else 0.0
        if pa is None:
            s = 0.0
            for k in range(j, to):
                s = f32(s + f32(va[from_a + k] * (vb[from_b + k] / point if point else 0.0)))
            total = f32(total + f32(s * point))
        else:
            total = f32(total + sum(va[from_a + k] * vb[from_b + k] for k in range(j, to)))
        j = to
    return total


class Blocks(unittest.TestCase):
    TRIES = [0.0] * 8 + [0.3, -0.3, 1.49, -1.51, 7.0, -8.5, 0.0078125, 100.0] + [1e-30, -2e-30, 3e-31, 0.0, 1e-31, 5e-30, -1e-29, 4e-30] + [1e30, -1e30, 1.0, 2.5, 3.5, -0.5, 0.25, 6.0]

    def test_rounded_into_their_block(self):
        for bits, block in ((8, 8), (4, 8), (2, 8), (4, 16), (2, 32)):
            source = (f"memory {{ raw = 32 float\n w = 32 bits {bits} by {block} }}\ndef put(int i, float x) {{ raw.i = x }}\n"
                      "def fill() { each w as v at i { v = raw.i } }\ndef get(int i) -> float { return w.i }\ndef many() -> int { return count(w) }\n")
            main = "".join(f"t_put({i}, (float){x!r}); " for i, x in enumerate(self.TRIES)) + 't_fill(); for (int i = 0; i < 32; i++) printf("%.9g ", t_get(i)); printf("%d", t_many());'
            header, code = compile_text(source, "t")
            with tempfile.TemporaryDirectory() as folder:
                done = build_and_run(Path(folder), header, code, main)
            *found, many = done.stdout.split()
            self.assertEqual(many, "32")
            for x, want, got in zip(self.TRIES, in_blocks([f32(x) for x in self.TRIES], bits, block), found, strict=True):
                self.assertAlmostEqual(float(got), want, delta=abs(want) * 1e-7, msg=(bits, block, x))

    def test_sums_by_blocks(self):
        """A sum of a table with blocks times another one, or times floats: whole numbers inside a block, and its point once. Also where the two begin in
        the middle of a block, and with all widths"""
        luck = random.Random(31)
        for a_bits, b_bits, a_block, b_block in ((8, 4, 32, 32), (4, 4, 16, 32), (2, 8, 8, 16), (0, 4, 0, 32), (0, 2, 0, 16), (0, 8, 0, 8), (8, 2, 32, 4)):
            a = [f32(luck.uniform(-3, 3) * luck.choice([1, 0.01, 100])) for _ in range(256)]
            b = [f32(luck.uniform(-1, 1) * luck.choice([1, 0.001])) for _ in range(256)]
            kind = f"bits {a_bits} by {a_block}" if a_bits else "float"
            source = (f"memory {{ raw_a = 256 float\n raw_b = 256 float\n a = 256 {kind}\n b = 256 bits {b_bits} by {b_block} }}\n"
                      "def put(int i, float x, float y) { raw_a.i = x\n raw_b.i = y }\n"
                      "def fill() {\n each a as v at i { v = raw_a.i }\n each b as v at i { v = raw_b.i }\n}\n"
                      "def go(int from_a, int from_b, int many) -> float {\n total = 0.375\n count j below many { total = total + a.(from_a + j) * b.(j + from_b) }\n return total\n}\n")
            tries = [(luck.randrange(0, 60), luck.randrange(0, 60), luck.randrange(0, 190)) for _ in range(30)] + [(0, 0, 0), (0, 0, 256), (3, 5, 1)]
            main = "".join(f"t_put({i}, {x!r}f, {y!r}f); " for i, (x, y) in enumerate(zip(a, b))) + "t_fill(); " + "".join(
                f'printf("%a ", (double)t_go({x}, {y}, {n})); ' for x, y, n in tries)
            header, code = compile_text(source, "t")
            self.assertIn("blk1_go", code)
            with tempfile.TemporaryDirectory() as folder:
                done = build_and_run(Path(folder), header, code, main)
            for (x, y, n), got in zip(tries, done.stdout.split(), strict=True):
                want = summed_by_blocks(0.375, a, b, a_bits, a_block, b_bits, b_block, x, y, n)
                self.assertEqual(float.fromhex(got), want, (a_bits, b_bits, x, y, n))

    def test_small_in_memory(self):
        """4 bits are half a byte, and a block of 32 has one byte for its point"""
        code = compile_text("memory { w = 200704 bits 4 by 32\n v = 64 bits 2 by 16 }\ndef f() -> float { return w.5 + v.7 }", "t")[1]
        self.assertIn("100352", code)
        self.assertIn("6272", code)

    def test_what_is_wrong(self):
        head = "memory {\n raw = 64 float\n w = 64 bits 4 by 32\n v2 = 64 bits 4 by 32\n}\n"
        for source, message in (("def go() { w.3 = 1.0 }", "filled all at once"), ("def go() { each w as v at i { v = raw.i\n raw.i = 2.0 } }", "filled with one line"),
                                ("def go() { each w as v at i { v = v + 1.0 } }", "cannot read itself"), ("def go() { each w as v at i { v = v2.i } }", "give it a name of its own first"),
                                ("def go() { each raw as x at i { x = w } }", "ask for one at a time"), ("memory { q = 33 bits 4 by 32 }", "a whole number of blocks"),
                                ("memory { q = 64 bits 3 by 32 }", "2, 4 or 8 bits"), ("memory { q = 64 bits 4 by 3 }", "a whole number of bytes"),
                                ("layout x { int a }\ndef f() { q = 3 bits 4 by 32 }", "only for memory")):
            with self.subTest(source), self.assertRaises(CompileError) as caught:
                compile_text(head + source, "t")
            self.assertIn(message, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
