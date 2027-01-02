"""./plexi test gpu     memory on gpu: the same bits as on the cores, and the same words when something is wrong. Needs a Mac."""
import random
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from compiler import CompileError, compile_text, report, understand
from play import FLAGS, GPU, build_plain
from test_language import BIG_ANSWERS, BIG_ON_CARD, ran

WAYS = {"one core": ["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"], "all cores": ["-DPLEXI_GPU=0", "-DPLEXI_THREADS=1"], "the GPU": ["-DPLEXI_GPU=1"],
        "plexi picks": [], "no GPU": None}
MAIN = """#include "t.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#ifdef PLEXI_GPU_HERE
#include "gpu.h"
#else
static int gpu_trips_;
#endif
static unsigned long long sum = 14695981039346656037ull;     /* FNV-1a of 64 bits: two different memories that give the same sum are one in 2^64 */
/* what is not a number can have different bits, and nobody can see that in plexi */
static void see(const void *at, size_t size) { for (size_t i = 0; i < size; i += 4) { unsigned u; memcpy(&u, (const char *)at + i, 4);
    if ((u & 0x7fffffff) > 0x7f800000) u = 0x7fc00000; sum = (sum ^ u) * 1099511628211ull; } }
int main(void) { BODY; printf("%016llx %d\\n", sum, (int)gpu_trips_); return 0; }
"""


def run_all(source, body, ways=WAYS, flags=()):
    """{way: (what it printed, what was wrong, how often the GPU did something)}"""
    header, code = compile_text(source, "t")
    out = {}
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "t.h").write_text(header)
        (folder / "t.c").write_text(code)
        (folder / "main.c").write_text(MAIN.replace("BODY", body))
        for way in ways:
            extra = [] if WAYS[way] is None else GPU + WAYS[way]
            subprocess.run(["cc", *FLAGS, "-O2", "-Werror", *extra, *flags, f"-I{folder}", str(folder / "t.c"), str(folder / "main.c"), "-o",
                            str(folder / "run")], check=True)
            done = subprocess.run([folder / "run"], capture_output=True, text=True)
            out[way] = (*(done.stdout.split() or [""])[:1], done.stderr, int((done.stdout.split() or [0])[-1]))
    return out


def seen(group, kind, get="t_{0}_get"):
    return f"for (int i = 0; i < t_{group}_count(); i++) {{ {kind} it = {get.format(group)}(i); see(&it, sizeof it); }}"


THINGS = """
constant many = 5000
layout inner { float x
 int n }
layout thing { vec3 place
 vec3 speed
 inner inside
 int kind
 bool half
 float any }
memory { all = room for 6000 thing, packed by PACKING, near by place and kind, on gpu
 table = 37 float
 tags = 6000 byte, on gpu
 numbers = 6000 int(3), on gpu
 poses = 300 mat4, on gpu
 thread = float }
def start() {
    count i below many { add thing(vec3(luck(i, 1) * 90, luck(i, 2) * 70, luck(i, 3)), vec3(0, 0, 0), inner(luck(i, 4), i), as_int(luck(i, 5) * 3), false, 0) to all }
    count i below 37 { table.i = luck(i, 6) * 9 - 4 }
    count i below 300 { poses.i = mat4(vec3(luck(i, 1), 2, 3), vec3(4, luck(i, 2), 6), vec3(7, 8, luck(i, 3)), vec3(10, 11, 12)) }
    thread = 0.5
}
def length_of(vec3 v) -> float { return root(v.x * v.x + v.y * v.y + v.z * v.z) }
def looked_up(int i) -> float { return table.i * thread }
def careful(float x) -> float {
    expects x == x
    promises result >= 0
    when x < 0 { x = -x }
    return x }
"""
MOVES = """
def step(int turn) {
    push = vec3(0.1, luck(turn, 9), 0) * thread
    all.half = all.any > 0.5
    all.speed = all.speed * 0.98 + push where all.kind != 1
    all.kind = rest(all.kind + all.inside.n - turn * 1000003, 3) where all.half
    each all as me at i where me.inside.x < 0.9 {
        vertex = vec3(0, 0, 0)
        slot = rest(i, 3)
        any = any + me.speed.slot
        kernel = 0
        find all as other where other.kind == me.kind and other.inside.n != me.inside.n nearest to me.place { vertex = other.place - me.place }
        find all as other at j where j != i nearest to me.place { any = any + other.speed.x }
        find all as other at j where other.kind == 1 nearest to me.place within 3 { kernel = j } otherwise { kernel = -1 }
        size = careful(length_of(vertex))
        when size > 0.01 { speed = speed + vertex * (0.1 / size) }
        count k below 5 { any = any * 0.5 + looked_up(rest(i * k + kernel, 37)) }
        inside.n = inside.n * 48271 - i / 7
        place = place + speed * 0.05
    }
    each poses as pose at i { place = place * 1.01 + right / 3 }
    tags = as_byte(as_int(luck(turn, 3) * 300))
    each all as me at i { last = 0.0
        in order table as t at j where j < 9 { last = last + t * me.any }
        any = last / (1 + last * last) }
    numbers = numbers * 48271 - turn
}
"""


PICTURE = """
constant high = 40
constant wide = 64
memory {
    picture = 3 by 40 by 64 float, packed by PACKING, on gpu
    soft = 3 by 40 by 64 float, on gpu
    marks = 100 int, on gpu
}
def start() { count k below 3 { count y below high { count x below wide { picture.k.y.x = as_float(k * 7 + y * y - x) * 0.25 } } }
    count i below 100 { marks.i = rest(i * 7, 100) } }
def step(int turn) {
    each soft as s at k, y, x {
        r = (k * high + y) * wide + x
        total = picture.k.y.x
        when x > 0 { total = total + picture.k.y.(x - 1) }
        when x < wide - 1 { total = total + picture.k.y.(x + 1) }
        when y > 0 { total = total + picture.k.(y - 1).x }
        when y < high - 1 { total = total + picture.(k).(y + 1).(x) }
        s = total / 5 + as_float(marks.(rest(r + turn, 99) + 1))
    }
}
"""


@unittest.skipUnless(sys.platform == "darwin", "only a Mac has host/gpu.m")
class Gpu(unittest.TestCase):
    def test_how_fast_it_changes(self):
        """each ... for 0.01 { place' = speed } goes to the GPU as it is, and there it gives the same bits"""
        source = """layout ball { float place, float speed
             vec3 at
             float damping }
            memory { balls = room for 20000 ball, on gpu }
            def go() {
                count k below 20000 { add ball(1, 0, vec3(as_float(k), 1, 0), as_float(k) * 0.001) to balls }
                count k below 20 { each balls as it for 0.01 {
                    place' = it.speed
                    speed' = 0 - 100 * it.place - it.damping * it.speed
                    when it.place > 0 { at' = vec3(1, 0, 0) - it.at } } }
            }"""
        found = run_all(source, "t_go(); " + seen("balls", "ball"))
        self.assertEqual({(sum, wrong) for sum, wrong, _ in found.values()}, {(found["one core"][0], "")})
        self.assertGreater(found["the GPU"][2], 0)
        self.assertNotIn("stays on the cores", report(understand(source)))

    def test_the_blame_of_every_weight(self):
        """d mistake / d to_hidden.is after think() of the language tests, with everything on the GPU: the same blame, to the last bit"""
        from test_language import Answers
        source = Answers.NET
        for name in ("inputs", "wanted", "hidden", "outs", "to_hidden", "to_out"):
            source = re.sub(rf"(\n    {name} = \d+ \w+)", r"\1, on gpu", source)
        found = run_all(source, "t_fill(); for (int k = 0; k < 3; k++) t_learn(); " + seen("to_hidden", "weight") + seen("to_out", "weight"))
        self.assertEqual({(sum, wrong) for sum, wrong, _ in found.values()}, {(found["one core"][0], "")})
        self.assertGreater(found["the GPU"][2], 0)

    def test_same_bits(self):
        body = f"t_start(); for (int turn = 0; turn < 12; turn++) {{ t_step(turn); {seen('all', 'thing')} {seen('poses', 'mat4')} {seen('numbers', 'int')} " \
               "for (int i = 0; i < 6000; i++) { int x = t_tags_get(i); see(&x, 4); } }"
        for packing in ("item", "field"):
            source = (THINGS + MOVES).replace("PACKING", packing)
            found = run_all(source, body)
            self.assertEqual({wrong for _, wrong, _ in found.values()}, {""})
            self.assertEqual(len({out for out, _, _ in found.values()}), 1, found)
            near = run_all(source, body, ["the GPU"], ["-DPLEXI_NEAR=0"])["the GPU"]
            self.assertEqual(near[0], found["one core"][0])
            self.assertEqual({way: trips for way, (_, _, trips) in found.items() if way != "plexi picks"},
                             {"one core": 0, "all cores": 0, "the GPU": 12 * 8, "no GPU": 0})
            self.assertNotIn("stays on the cores", report(understand(source)))

    def test_big_memory(self):
        """Memory that the system gave when the program started, 6 GB and more, and the same with two halves. Nothing is copied, and only what is touched is there"""
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "trips.c").write_text("""#include <stdatomic.h>
                #include <stdio.h>
                extern atomic_int gpu_trips_;
                __attribute__((destructor)) static void told_(void) { fprintf(stderr, "%d", (int)gpu_trips_); }""")
            answer, said, used = ran(build_plain(BIG_ON_CARD, "t", folder, extra=["-DPLEXI_GPU=1", "-x", "c", str(folder / "trips.c"), "-x", "none"]), folder)
        self.assertEqual(answer, BIG_ANSWERS[BIG_ON_CARD])
        self.assertEqual(said, "80")
        self.assertLess(used, 200)

    def test_read_while_it_works(self):
        """load ... meanwhile on memory that the GPU looks at: the next part comes into the other half while the GPU works on this one, and the halves swap.
        The same bits everywhere, also when it is read only when it is needed"""
        source = """memory { raw = room for 65536 byte
                part = room for 4096 float, on gpu
                sums = 4096 float, on gpu }
            def start() {
                count k below 16384 { add as_float(k) * 0.5 as float to raw }
                save raw to "/tmp/plexi_gpu_ahead" otherwise { }
                load part from "/tmp/plexi_gpu_ahead" after 0 otherwise { }
            }
            def step(int p) {
                load part from "/tmp/plexi_gpu_ahead" after rest(p + 1, 4) * 16384 meanwhile {
                    each sums as s at i { s = s * 0.5 + part.i * 3 }
                } otherwise { }
            }"""
        body = f"t_start(); for (int p = 0; p < 8; p++) {{ t_step(p); {seen('sums', 'float')} }}"
        found = run_all(source, body)
        self.assertEqual({wrong for _, wrong, _ in found.values()}, {""})
        self.assertEqual(len({out for out, _, _ in found.values()}), 1, found)
        self.assertEqual(found["the GPU"][2], 8)
        self.assertEqual(run_all(source, body, ["the GPU"], ["-DPLEXI_AHEAD=0"])["the GPU"][0], found["one core"][0])

    def test_functions(self):
        """sin, exp, log, atan2, pow, erf... of packages/maths in an each on the GPU: the same bits as on the cores. Metal has its own sin, and that is not used"""
        source = {"main": """use maths
memory { xs = 20000 float, on gpu
    ys = 20000 float, on gpu }
def start() { count i below 20000 { xs.i = (luck(i, 1) - 0.5) * 40 } }
def step(int turn) {
    each ys as y at i {
        x = xs.i
        y = maths.sin(x) + maths.cos(x * 1000) * 0.5 + maths.tan(x * 0.03) + maths.atan2(x, 1.5 - x) + maths.exp(x * 0.2) + maths.log(x * x + 0.001)
        y = y + maths.pow(x * x + 0.5, 0.3 * x) + maths.tanh(x) + maths.asin(x * 0.02) + maths.log2(x * x) + maths.sinh(x * 0.1) + maths.sin(x * 100000)
        y = y + maths.erf(x * 0.2)
    }
    each xs as x at i { x = x + 0.001 * as_float(turn) }
}
""", "maths": (Path(__file__).parents[2] / "packages/maths/maths.plexi").read_text()}
        found = run_all(source, f"t_start(); for (int turn = 0; turn < 3; turn++) {{ t_step(turn); {seen('ys', 'float')} }}")
        self.assertEqual({wrong for _, wrong, _ in found.values()}, {""})
        self.assertEqual(len({out for out, _, _ in found.values()}), 1, found)
        self.assertGreater(found["the GPU"][2], 0)

    def test_rows_of_many_numbers(self):
        """picture = 3 by 40 by 64 float, and picture.k.(y + 1).x: on the GPU too, and a number that is too big says so in the same words"""
        body = "t_start(); for (int turn = 0; turn < 4; turn++) { t_step(turn); for (int i = 0; i < 3 * 40 * 64; i++) { float f = t_soft_get(i); see(&f, 4); } }"
        for packing in ("field", "item"):
            found = run_all(PICTURE.replace("PACKING", packing), body)
            self.assertEqual({wrong for _, wrong, _ in found.values()}, {""})
            self.assertEqual(len({out for out, _, _ in found.values()}), 1, found)
            self.assertEqual(found["the GPU"][2], 4)
        found = run_all(PICTURE.replace("PACKING", "field").replace("picture.(k).(y + 1).(x)", "picture.(k).(y + 1).(x + 1)"), body)
        for _, wrong, _ in found.values():
            self.assertEqual({line for line in wrong.splitlines()}, {"line 18: a picture.i.j has no part 64, the last one is 63"}, found)

    def test_what_goes_wrong(self):
        """The GPU cannot stop and tell. So it changes nothing, and the cores do the same again."""
        begin = "layout dot { float x\n int n }\nmemory { all = 1000 dot, packed by field, on gpu\n few = 10 int }\n" \
                "def sure(int n) -> int {\n expects n < 700\n return n }\ndef step() { "
        for change, words in (("each all as me at i { x = as_float(few.3) }", None), ("each all as me at i { n = few.i }", "does not exist, few has 10 items"),
                              ("each all as me at i { n = 5 / (i - 500) }", "divides by 0"), ("all.n = 7 / all.n", "divides by 0"),
                              ("each all as me at i { n = sure(i) }", "sure expects n < 700")):
            found = run_all(begin + change + " }", "t_step(); " + seen("all", "dot"))
            self.assertEqual(len({out for out, _, _ in found.values()}), 1, found)
            for _, wrong, _ in found.values():              # two cores can both find something, so there can be more lines than one
                self.assertEqual({words in line for line in wrong.splitlines()} if words else wrong, {True} if words else "", found)

    def test_any_program(self):
        """Sums that nobody would write, with numbers of all sizes."""
        for seed in range(12):
            luck = random.Random(seed)

            def number(deep):
                if deep == 0:
                    return luck.choice(["me.a", "me.b", "x", "me.v.y", f"{luck.uniform(-9, 9):.4f}", "luck(i, 3)", "10000000000.0", "0.0000001", "as_float(n)"])
                a, b = number(deep - 1), number(deep - 1)
                return luck.choice([f"({a} {luck.choice('+-*/')} {b})", f"root({a})", f"as_float(0 + {whole(deep - 1)})", f"bent({a}, {b})", f"-{a}" if a[0] != "-" else a])

            def whole(deep):
                if deep == 0:
                    return luck.choice(["me.n", "n", "i", str(luck.randint(0, 2000000000)), f"as_int({number(0)})"])
                a, b = whole(deep - 1), whole(deep - 1)
                return luck.choice([f"({a} {luck.choice('+-*')} {b})", f"({a} / {luck.randint(1, 99)})", f"rest({a}, {luck.randint(1, 99)})", f"as_int({number(deep - 1)})"])

            lines = [f"x = {number(3)}", f"n = {whole(3)}", f"count k below {luck.randint(1, 9)} {{ x = {number(2)}\n n = {whole(2)} + k }}",
                     f"when {number(2)} < {number(1)} or n > {whole(1)} {{ x = {number(2)} }}", f"v = vec3({number(1)}, {number(1)}, x) * {number(1)}", f"n = {whole(2)}"]
            luck.shuffle(lines)
            source = "layout dot { float a\n float b\n vec3 v\n int n }\nmemory { all = 3000 dot, packed by " + luck.choice(["item", "field"]) + \
                ", on gpu }\ndef bent(float x, float y) -> float { when x > y { x = x / (1 + y * y) }\n return x - y }\n" \
                "def start() { each all as me at i { a = luck(i, 1) - 0.5\n b = luck(i, 2) * 100000\n n = i * 71919 } }\n" \
                "def step() { each all as me at i { x = 0.5\n n = 1\n " + "\n ".join(lines) + \
                "\n a = x\n b = b * 0.5 + x } }"
            found = run_all(source, "t_start(); for (int i = 0; i < 3; i++) { t_step(); " + seen("all", "dot") + " }", ["one core", "the GPU"], ["-w"])
            self.assertEqual({wrong for _, wrong, _ in found.values()}, {""}, source)
            self.assertEqual(found["one core"][0], found["the GPU"][0], source)
            self.assertGreater(found["the GPU"][2], 0)

    def test_each_number(self):
        """each dots as dot { dot = ... }, for what has no fields"""
        source = """memory { dots = 64000 byte, on gpu
 heights = 5000 int, on gpu
 places = 3000 vec3, on gpu }
def color(int x, int y) -> byte { return as_byte(rest(x * y + x, 256)) }
def start() { each dots as d at i { d = color(rest(i, 320), i / 320) }
  each heights as h at i { h = i * i * 7 } }
def go() { each dots as d at i where rest(i, 7) != 0 { before = i - 1
   d = dots.before }
  each heights as h where h > 40 { h = h / 3 }
  each places as p at i { p = p * 0.5 + vec3(as_float(i), 1, as_float(heights.i)) } }
"""
        see = "static uint8_t b[64000]; for (int i = 0; i < 64000; i++) b[i] = t_dots_get(i); see(b, 64000);"
        said = run_all(source, "t_start(); t_go(); t_go(); " + seen("heights", "int") + seen("places", "vec3") + see)
        self.assertEqual(len({words for words, wrong, _ in said.values()}), 1, said)
        self.assertGreater(said["the GPU"][2], 0)

    def test_one_trip(self):
        """Changes behind each other go together. If the third is wrong, the first two have happened, and the cores go on from there."""
        begin = "layout dot { float x\n int n }\nmemory { all = 1000 dot, packed by field, on gpu\n more = 500 dot, on gpu\n few = 10 int }\ndef step() { "
        body = "each all as me at i { n = n + i }\n more.x = more.x + 1\n count k below 4 { shift = k * 3\n each all as me at i { at = rest(i + shift, 1000)\n x = x * 0.5 + as_float(all.at.n) }\n" \
               " each more as me at i { x = x + all.i.x } }\n all.n = all.n - WHAT }"
        see = seen("all", "dot") + seen("more", "dot")
        found = run_all(begin + body.replace("WHAT", "7"), f"for (int i = 0; i < 9; i++) {{ t_step(); {see} }}")
        self.assertEqual({wrong for _, wrong, _ in found.values()}, {""})
        self.assertEqual(len({out for out, _, _ in found.values()}), 1, found)
        self.assertEqual(found["the GPU"][2], 9 * 11)
        source = begin.replace("few = 10 int", "few = 10 int\n safe = int") + body.replace("WHAT", "100 / (all.n - 500)")
        found = run_all(source, f"t_step(); {see}")
        self.assertEqual({(out, wrong) for out, wrong, _ in found.values()}, {("", found["one core"][1])})
        self.assertIn("divides by 0", found["the GPU"][1])

    def test_along(self):
        """Changes in a trip that do not touch what the ones before write need not wait for them (PLAN 21o). If one of those goes wrong, the cores do
        all of them again, and the answer and the words are the same"""
        begin = "memory { xs = 300 float, on gpu\n ys = 300 float, on gpu\n zs = 100 float, on gpu\n few = 10 int }\ndef step(int k) {\n"
        body = "each xs as x at i { x = as_float(rest(i * 7 + k, 13)) * 0.25 }\n each zs as z at i { z = as_float(rest(i * 3 + k, 5)) + WHAT }\n" \
               "each ys as y at i { j = rest(i * 7, 300)\n y = xs.i * 2.0 + xs.j } }"
        see = seen("xs", "float") + seen("ys", "float") + seen("zs", "float")
        source = begin + body.replace("WHAT", "0.5")
        alongs = re.findall(r"gpu_work_here_ = .*, (true|false)\};", compile_text(source, "t")[1])
        self.assertEqual(alongs, ["false", "true", "false"])          # the third reads another row of xs
        found = run_all(source, f"for (int k = 0; k < 5; k++) {{ t_step(k); {see} }}")
        self.assertEqual({wrong for _, wrong, _ in found.values()}, {""})
        self.assertEqual(len({out for out, _, _ in found.values()}), 1, found)
        self.assertEqual(found["the GPU"][2], 5 * 3)
        found = run_all(begin + body.replace("WHAT", "as_float(few.i)"), f"t_step(1); {see}")
        self.assertEqual({out for out, _, _ in found.values()}, {""})
        for _, wrong, _ in found.values():              # two cores can both find something, so there can be more lines than one
            self.assertEqual({"does not exist, few has 10 items" in line for line in wrong.splitlines()}, {True}, found)

    def test_names(self):
        """A layout can be called like a field of something else, or like a word of the GPU."""
        source = "layout place { float right\n int n }\nlayout quad { vec3 x }\nmemory { all = 500 place, on gpu\n more = 500 quad, on gpu }\n" \
                 "def step() { each all as me at i { right = right + 1\n n = n + i }\n each more as me at i { x = x + vec3(1, all.i.right, 2) } }"
        found = run_all(source, "t_step(); t_step(); " + seen("all", "place") + seen("more", "quad"))
        self.assertEqual({wrong for _, wrong, _ in found.values()}, {""})
        self.assertEqual(len({out for out, _, _ in found.values()}), 1, found)
        self.assertEqual(found["the GPU"][2], 4)

    def test_one_question_before_the_loop(self):
        """compiler/surely.py, on the GPU too: below and to, up and down, bytes, and an index that is only there for some"""
        source = """constant wide = 300
memory { a = 30000 byte, on gpu
 b = 30000 float, on gpu
 out = 100 int, on gpu
 more = 100 float, on gpu
 where_to = 100 int, on gpu }
def fill() {
 each a as x at i { x = as_byte(rest(i * 31, 256)) }
 each b as x at i { x = luck(i, 1) - 0.5 }
 each where_to as x at i { x = rest(i * 7, 100) }
}
def go() {
 each out as x at i {
  total = 0
  count j below wide { k = i * wide + j
   l = where_to.i * wide + wide - 1 - j
   total = total + (as_int(a.k) - 128) * as_int(a.l) }
  count j from 5 to 200 { m = j * 100 + i
   total = total + as_int(a.m) }
  count j below 400 { n = i * wide + j
   when n < 30000 { total = total + as_int(a.n) } }
  x = total
 }
 each more as x at i {
  total = 0.0
  count j from 1 to wide { k = i * wide + j - 1
   total = total + b.k }
  x = total
 }
}
"""
        self.assertIn("is_there_(", compile_text(source, "t")[1].split("kernel void", 1)[1])
        found = run_all(source, "t_fill(); t_go();" + seen("out", "int32_t") + seen("more", "float"))
        self.assertEqual({(sum, wrong) for sum, wrong, _ in found.values()}, {(found["one core"][0], "")})
        self.assertGreater(found["the GPU"][2], 0)
        # and one that is not there for the last row: the cores have to say it, with the line
        wrong = run_all(source.replace("m = j * 100 + i", "m = j * 150 + i"), "t_fill(); t_go();" + seen("out", "int32_t"), ["one core", "the GPU"])
        self.assertIn("a.30000 does not exist", wrong["one core"][1])
        self.assertEqual(wrong["one core"][1], wrong["the GPU"][1])

    def test_small_numbers(self):
        """The GPU has nothing between 0 and 1.2e-38, so here the cores do not either."""
        source = "layout dot { float x\n float y }\nmemory { all = 1000 dot, packed by field, on gpu\n step = int }\n" \
                 "def start() { each all as me at i { x = luck(i, 1) - 0.5\n y = luck(i, 2) * 0.01 } }\n" \
                 "def go() { each all { x = x * 0.7 + y * x * 0.01\n y = y * 0.6 - x * y } }"
        found = run_all(source, "t_start(); for (int i = 0; i < 400; i++) { t_go(); " + seen("all", "dot") + " }")
        self.assertEqual(len({out for out, _, _ in found.values()}), 1, found)

    def test_stays_on_the_cores(self):
        begin = "layout dot { float x\n int n }\nmemory { all = 1000 dot, on gpu\n more = room for 2000 dot }\ndef step() { "
        for change, why in (("each all as me { add me to more\n x = 1 }", "adds or tells something"),
                            ("each all as me { in order more as it nearest it.x { x = it.x } }", "puts things in order")):
            source = begin + change + " }"
            self.assertIn(f"stays on the cores: main.plexi line 5, because it {why}", report(understand(source)))
            self.assertEqual(len({out for out, _, _ in run_all(source, "t_step(); " + seen("all", "dot")).values()}), 1)

    def test_words(self):
        with self.assertRaises(CompileError) as wrong:
            understand("memory { all = 10 float, on moon }")
        self.assertIn("gpu", wrong.exception.message)

    JOURNEY = """
memory { a = 3000 float, on gpu
 b = 3000 float, on gpu
 rounds = int
 wide = int }
def start() { rounds = 5
 wide = 1000
 each a as x at i { x = luck(i, 1) } }
def smooth(int from, int many) {
    last = from + many
    each b as x at i where i >= from and i < last { x = (a.i + a.(rest_of(i + 1))) / 2 }
    each a as x at i where last > i and from <= i { x = b.i * 1.01 }
}
def rest_of(int i) -> int { return rest(i, LIMIT) }
def step(int n) {
    each b as x at i where i == n { x = 7.0 }
    count k below rounds {
        begin = k * wide - 500
        smooth(begin, wide)
        when rest(k, 2) == 1 { each b as x at i where i > 2990 { x = x + 1 } }
        smooth(n, 3)
        smooth(5, 0 - 1)
    }
    each a as x at i where x > 0.5 and i < wide { x = x - 0.5 }
}
""".replace("a.(rest_of(i + 1))", "at(i + 1)").replace("def rest_of", "def at(int i) -> float { k = rest_of(i)\n return a.k }\ndef rest_of")

    def test_a_long_journey(self):
        """Loops, questions and functions that only change memory on gpu are one trip, and only the rows that `where` asks for are visited."""
        body = "t_start(); int before = gpu_JOURNEYS_; t_step(4); before = gpu_JOURNEYS_ - before;" + seen("a", "float") + seen("b", "float")
        source = self.JOURNEY.replace("LIMIT", "3000")
        out = run_all(source, body.replace("gpu_JOURNEYS_", "gpu_trips_"))
        self.assertEqual(len({answer for answer, _, _ in out.values()}), 1, out)
        self.assertEqual({wrong for _, wrong, _ in out.values()}, {""})
        header, code = compile_text(source, "t")
        self.assertEqual(code.count("for (int way_ = "), 3)     # start, smooth when somebody else calls it, and all of step together
        out = run_all(source, "t_start(); int before = gpu_journeys_; t_step(4); before = gpu_journeys_ - before; see(&before, 4);", ("the GPU",))
        one = run_all(source, "int before = 1; see(&before, 4);", ("the GPU",))
        self.assertEqual(out["the GPU"][0], one["the GPU"][0])

    def test_wrong_on_a_long_journey(self):
        """The cores do what is left, and say the same as they would alone."""
        source = self.JOURNEY.replace("LIMIT", "3001")
        out = run_all(source, "t_start(); t_step(4); see(&sum, 4);")
        self.assertEqual(len({wrong for _, wrong, _ in out.values()}), 1, out)
        self.assertIn("3000", out["the GPU"][1])

if __name__ == "__main__":
    unittest.main()
