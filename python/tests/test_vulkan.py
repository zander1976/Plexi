"""./plexi test vulkan     our own compiler writes SPIR-V, and with Vulkan a program leaves the same in memory as on the cores, to the last bit.

It needs Vulkan. On a Mac: MoltenVK, and VULKAN_SDK=folder with include and lib in it. Without that there is nothing to test, and it says so.
If spirv-val of Khronos is there too (in SPIRV_TOOLS, or where programs are), that looks at every program."""
import os
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import needs
import selfhost
from compiler import read_files
from test_gpu import MOVES, THINGS

KNOWS = selfhost.vulkan()
VAL = shutil.which("spirv-val", path=os.environ.get("SPIRV_TOOLS", "") + os.pathsep + os.environ.get("PATH", ""))
MAIN = """#define main old_main
#include "program.c"
#undef main
int main(void)
{
    begin_all();
    CALLS
    unsigned long long sum = 14695981039346656037ull;     /* FNV-1a of 64 bits. what is not a number can have different bits, and nobody can see that in plexi */
    for (size_t m = 0; m < sizeof shared$ / sizeof *shared$; m++) for (size_t i = 0; i < shared$[m].size / 4; i++) {
        unsigned it; memcpy(&it, (char *)shared$[m].start + i * 4, 4);
        sum = (sum ^ ((it & 0x7fffffff) > 0x7f800000 ? 0x7fc00000 : it)) * 1099511628211ull;
    }
    printf("%016llx %d %d\\n", sum, (int)gpu_trips_, (int)gpu_journeys_);
    return 0;
}
"""
WAYS = {"cores": ("0", {}), "Vulkan": ("1", {}), "Vulkan, and everything is copied": ("1", {"PLEXI_GPU_COPIES": "1"}),
        "Vulkan, asked for fast math": ("1", {"MVK_CONFIG_FAST_MATH_ENABLED": "1"})}      # host/gpu_vulkan.c says never, and that has to win


@unittest.skipUnless(KNOWS, "there is no Vulkan here. On a Mac: VULKAN_SDK=folder of MoltenVK")
class Vulkan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = selfhost.chain()[1]
        cls.to_c, cls.to_spirv = selfhost.c_writer(cls.b), selfhost.spirv_writer(cls.b)

    def run_all(self, source, calls, ways=WAYS):
        """{way: (sum of all memory that the card can see, kernels, trips, what was wrong)}"""
        text, out = selfhost.compiled(self.b, source)[0], {}
        self.assertTrue(text.startswith("middle"), text)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "program.c").write_text(selfhost.as_c(self.to_c, text))
            (folder / "program_spirv.h").write_bytes(selfhost.written(self.to_spirv, text, "program_spirv.h"))
            (folder / "main.c").write_text(MAIN.replace("CALLS", calls))
            self.look_at(text, folder)
            for way in ways:
                gpu, more = WAYS[way]
                subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-w", "-DPLEXI_GPU_HERE", f"-DPLEXI_GPU={gpu}", f"-I{folder}", f"-I{selfhost.HERE / 'selfhost'}",
                                f"-I{selfhost.HERE / 'host'}", str(folder / "main.c"), str(selfhost.HERE / "host/gpu_vulkan.c"), *KNOWS, "-lm", "-o", str(folder / "run")], check=True)
                done = subprocess.run([folder / "run"], capture_output=True, text=True, env={**os.environ, "MVK_CONFIG_LOG_LEVEL": "1", **more})
                sum_of, kernels, trips = done.stdout.split() or ("", 0, 0)
                out[way] = sum_of, int(kernels), int(trips), done.stderr
        return out

    def look_at(self, text, folder):
        if VAL or needs.left_out("spirv-val of Khronos: it is not here"):
            (folder / "program.spv").write_bytes(selfhost.written(self.to_spirv, text, "program.spv"))
            said = subprocess.run([VAL, "--target-env", "vulkan1.1", str(folder / "program.spv")], capture_output=True, text=True)
            self.assertEqual(said.stdout + said.stderr, "")

    def same(self, found, kernels=None):
        self.assertEqual(len({(sum_of, wrong) for sum_of, _, _, wrong in found.values()}), 1, found)
        if kernels is not None:
            self.assertEqual({way: n for way, (_, n, _, _) in found.items()}, {way: 0 if way == "cores" else kernels for way in found})

    def test_same_bits(self):
        for packing in ("item", "field"):
            self.same(self.run_all((THINGS + MOVES).replace("PACKING", packing), "f$start(); for (int turn = 0; turn < 12; turn++) f$step(turn);"), 12 * 15)

    def test_read_while_it_works(self):
        """load ... meanwhile on memory that the card sees: the halves swap, and the card is told where the one is that it has to look at"""
        source = """memory { raw = room for 65536 byte
                part = room for 4096 float, on gpu
                sums = 4096 float, on gpu }
            def start() {
                count k below 16384 { add as_float(k) * 0.5 as float to raw }
                save raw to "/tmp/plexi_vulkan_ahead" otherwise { }
                load part from "/tmp/plexi_vulkan_ahead" after 0 otherwise { }
            }
            def step(int p) {
                load part from "/tmp/plexi_vulkan_ahead" after rest(p + 1, 4) * 16384 meanwhile {
                    each sums as s at i { s = s * 0.5 + part.i * 3 }
                } otherwise { }
            }"""
        self.same(self.run_all(source, "f$start(); for (int p = 0; p < 8; p++) f$step(p);"), 16)

    def test_what_goes_wrong(self):
        begin = "layout dot { float x\n int n }\nmemory { all = 1000 dot, packed by field, on gpu\n few = 10 int }\n" \
                "def sure(int n) -> int {\n expects n < 700\n return n }\ndef step() { "
        for change, words in (("each all as me at i { x = as_float(few.3) }", ""), ("each all as me at i { n = few.i }", "few.10 does not exist, few has 10 items"),
                              ("each all as me at i { n = 5 / (i - 500) }", "divides by 0"), ("all.n = 7 / all.n", "divides by 0"), ("each all as me at i { n = sure(i) }", "expects")):
            found = self.run_all(begin + change + " }", "f$step();", ["cores", "Vulkan"])
            self.same(found)
            self.assertIn(words, found["Vulkan"][3])

    def test_two_questions_with_one_answer(self):
        """The card has no "go to line 7". When two questions have the same `otherwise`, it has to remember if the first half was done."""
        source = """layout dot { vec3 place
 int kind
 int other }
memory { all = 900 dot, on gpu }
def start() { each all as me at i { place = vec3(luck(i, 1) * 90, luck(i, 2) * 90, 0)
 kind = rest(i, 3) } }
def step() { each all as me at i { found = 0
 find all as one at j where one.kind == 1 nearest to me.place within 3 { found = j } otherwise { found = -1 }
 other = found
 k = 0
 repeat until k > 20 or me.kind == 2 { k = k + 1
   when k == me.kind + 7 { found = found * 3 } }
 choose { when me.kind == 0 and k > 5 { kind = found + k }
   when me.kind == 1 { when luck(i, 3) < 0.5 { kind = found - k }
      when luck(i, 4) < 0.5 { kind = me.kind + 5 } }
   otherwise { kind = -me.kind } } } }
"""
        self.same(self.run_all(source, "f$start(); f$step(); f$step();"), 6)

    def test_any_program(self):
        """Sums that nobody would write. The same ones as in test_gpu, for the same reason. Also when MoltenVK is asked for fast math: with it 6 of these 10 are not the same"""
        for seed in range(100, 110):
            luck = random.Random(seed)

            def number(deep):
                if deep == 0:
                    return luck.choice(["me.a", "me.b", "x", "me.v.y", f"{luck.uniform(-9, 9):.4f}", "luck(i, 3)", "10000000000.0", "0.0000001", "as_float(n)"])
                a, b = number(deep - 1), number(deep - 1)
                return luck.choice([f"({a} {luck.choice('+-*/')} {b})", f"root({a})", f"as_float(0 + {whole(deep - 1)})", f"bent({a}, {b})"])

            def whole(deep):
                if deep == 0:
                    return luck.choice(["me.n", "n", "i", str(luck.randint(0, 2000000000)), f"as_int({number(0)})"])
                a, b = whole(deep - 1), whole(deep - 1)
                return luck.choice([f"({a} {luck.choice('+-*')} {b})", f"({a} / {luck.randint(1, 99)})", f"rest({a}, {luck.randint(1, 99)})", f"shifted({a}, {luck.randint(-33, 33)})", f"as_int({number(deep - 1)})"])

            lines = [f"x = {number(3)}", f"n = {whole(3)}", f"count k below {luck.randint(1, 9)} {{ x = {number(2)}\n n = {whole(2)} + k }}",
                     f"when {number(2)} < {number(1)} or n > {whole(1)} {{ x = {number(2)} }}", f"v = vec3({number(1)}, {number(1)}, x) * {number(1)}"]
            luck.shuffle(lines)
            source = "layout dot { float a\n float b\n vec3 v\n int n }\nmemory { all = 3000 dot, packed by " + luck.choice(["item", "field"]) + ", on gpu }\n" \
                "def bent(float x, float y) -> float { when x > y { x = x / (1 + y * y) }\n return x - y }\n" \
                "def start() { each all as me at i { a = luck(i, 1) - 0.5\n b = luck(i, 2) * 100000\n n = i * 71919 } }\n" \
                "def step() { each all as me at i { x = 0.5\n n = 1\n " + "\n ".join(lines) + "\n a = x\n b = me.b * 0.5 + x } }"
            with self.subTest(seed=seed):
                self.same(self.run_all(source, "f$start(); for (int i = 0; i < 3; i++) f$step();", ["cores", "Vulkan", "Vulkan, asked for fast math"]), 8)

    def test_quake(self):
        """All nine levels: every wall, every monster and every shadow is worked out on the card, and it is the same picture."""
        from test_quake import QUAKE, Quake
        if not (QUAKE / "id1/pak0.pak").exists():
            self.skipTest("the levels are not here: sh examples/quake/get.sh")
        quake = Quake("test_every_way_the_same")
        quake.setUp()
        self.addCleanup(quake.tearDown)
        quake.roam(20)
        files, said = read_files(quake.home), []
        for way, gpu in (("cores", ()), ("vulkan", [*KNOWS, "-DPLEXI_GPU=1"])):
            program = selfhost.build_game(files, quake.home / f"built_{way}", quake.home, True, gpu)
            done = subprocess.run([program, "180"], cwd=quake.home, capture_output=True, text=True, env={**os.environ, "MVK_CONFIG_LOG_LEVEL": "1"})
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            said.append(done.stdout)
        self.assertEqual(*said)


if __name__ == "__main__":
    unittest.main()
