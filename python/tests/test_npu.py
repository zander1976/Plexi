"""./plexi test npu     packages/npu: what goes to Core ML, and what comes back"""
import random
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import selfhost
import vm
from compiler import middle, understand

PACKAGE = (selfhost.HERE / "packages/npu/npu.plexi").read_text()
MAIN = """use npu
use page
memory { one = 126 float
 two = 57 float
 asked = 65 float
 cells = 90 float
 out = 15 float }
def bent(float x, int how) -> float {
    size = x
    when size < 0 { size = -size }
    small = 1.0
    count i from 1 to 24 { small = 1 + small * (0 - size) / as_float(25 - i) }          // e to the power of -size
    choose {
        when how == 0 { x = x / (1 + size) }
        when how == 1 { when x < 0 { x = 0 } }
        when how == 2 { choose { when x < 0 { x = small / (1 + small) } otherwise { x = 1 / (1 + small) } } }
        otherwise {
            y = (1 - small * small) / (1 + small * small)
            when x < 0 { y = -y }
            x = y
        }
    }
    return x
}
def start() {
    each one as x at i { x = luck(i, 1) - 0.5 }
    each two as x at i { x = luck(i, 2) - 0.5 }
    each asked as x at i { x = luck(i, 3) * 4 - 2 }
    count how below 4 { count who below 3 {
        npu.begin(13, 5)
        npu.layer(one, 9)
        choose {
            when how == 0 { npu.bend("softsign") }
            when how == 1 { npu.bend("relu") }
            when how == 2 { npu.bend("sigmoid") }
            otherwise { npu.bend("tanh") }
        }
        npu.layer(two, 3)
        npu.finish(who)
        when npu.state != npu.is_fine { npu.why() }
        npu.think(asked)
        each cells as x at i where i < 45 {
            c = rest(i, 9) * 14
            always = c + 13
            t = one.always
            count j below 13 {
                a = c + j
                b = i / 9 * 13 + j
                t = t + one.a * asked.b
            }
            x = bent(t, how)
        }
        worst = 0.0
        count i below 15 {
            c = rest(i, 3) * 10
            always = c + 9
            t = two.always
            count j below 9 {
                a = c + j
                b = i / 3 * 9 + j
                t = t + two.a * cells.b
            }
            off = npu.part(i) - t
            when off < 0 { off = -off }
            when not (off < worst) { worst = off }
        }
        page.number(worst, 6, 0)
        page.next()
    } }
    page.show()
    WRONG
}
"""


def run(source):
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name) / "it"
        folder.mkdir()
        (folder / "main.plexi").write_text(source.replace("two = 57", "two = 30"))
        return subprocess.run([selfhost.HERE / "plexi", "run", folder], capture_output=True, text=True, cwd=selfhost.HERE)


class Npu(unittest.TestCase):
    def test_half_the_bits(self):
        machine = vm.Machine(middle.lower(understand({"main": "use npu\ndef half(float x) -> int { return npu.half_of(x) }\ndef start() { npu.begin(1, 1) }\n", "npu": PACKAGE})))
        luck = random.Random(3)
        tries = [0.0, -0.0, 1.0, -2.5, 65504.0, 65519.0, 65520.0, 1e9, -1e9, float("inf"), 2 ** -24, 2 ** -25, 2 ** -25 * 1.01, 2 ** -14, 2 ** -14 * 0.9999, 1 + 2 ** -11, 1 + 3 * 2 ** -11, 1e-30]
        tries += [luck.choice((-1, 1)) * 2 ** luck.uniform(-28, 17) for _ in range(300)]
        for x in tries:
            x = struct.unpack("f", struct.pack("f", x))[0]
            try:
                right = struct.unpack("H", struct.pack("e", x))[0]
            except OverflowError:
                right = 0xfc00 if x < 0 else 0x7c00
            self.assertEqual(machine.call("half", x), right, x)

    @unittest.skipUnless(sys.platform == "darwin", "only a Mac has Core ML")
    def test_a_network(self):
        """Every bend, on the cores, the GPU and the NPU, against the same sums in plexi"""
        done = run(MAIN.replace("WRONG", ""))
        self.assertEqual((done.stderr, done.returncode), ("", 0))
        off = [float(x) for x in done.stdout.split()]
        self.assertEqual(len(off), 12)
        self.assertLess(max(off), 0.02, off)

    @unittest.skipUnless(sys.platform == "darwin", "only a Mac has Core ML")
    def test_what_is_wrong(self):
        for wrong, words in (("npu.think(two)", "not as many numbers"), ("npu.begin(9, 1)\n npu.bend(\"dance\")\n npu.finish(2)\n npu.why()", "Core ML says"),
                             ("npu.begin(9, 1)\n npu.layer(asked, 3)", "layer")):
            with self.subTest(wrong=wrong):
                self.assertIn(words, run(MAIN.replace("WRONG", wrong)).stderr)


if __name__ == "__main__":
    unittest.main()
