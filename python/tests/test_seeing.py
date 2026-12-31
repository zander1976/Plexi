"""./plexi test seeing     packages/seeing: gray, blur, Sobel, resize, a histogram and Lucas-Kanade, and pictures with memory of a size main says

The pictures are made up here, as PNGs with zlib. What Plexi gives is worked out again in Python, step by step as the package does it, also
the floats of the flow (rounded to 32 bits after each step), so all of it has to be the same to the last bit. opencv_seeing.json has a hash of
what OpenCV 4.13 gives for the same pictures (cvtColor, GaussianBlur 5 by 5, Sobel CV_16S, resize INTER_LINEAR): gray, blur and Sobel are the same
to the last byte, and resize is at most 1 off. The flow has to find how far the second picture was moved."""
import hashlib
import json
import math
import random
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

import play
from compiler import CompileError, understand, read_files
from test_pictures import png, resized

HERE = Path(__file__).resolve().parent / "pictures"
WIDE, HIGH = 61, 43
TO = (37, 29)

PROGRAM = """use pictures
use seeing
constant pictures.most_dots = 64 * 48
constant seeing.most_dots = 64 * 48
memory {
    out = room for 200000 byte
}
def write(int v) { count k below 4 { add as_byte(both_bits(shifted(v, -8 * k), 255)) to out } }
def start() {
    pictures.open("a.png")
    seeing.take(pictures.dots, pictures.wide, pictures.high)
    seeing.keep()
    pictures.open("b.png")
    seeing.take(pictures.dots, pictures.wide, pictures.high)
    seeing.blur()
    seeing.edges()
    seeing.count_levels()
    seeing.flow(2)
    n = seeing.wide * seeing.high
    count i below n { write(seeing.gray.i) }
    count i below n { write(seeing.blurred.i) }
    count i below n { write(seeing.dx.i) }
    count i below n { write(seeing.dy.i) }
    count i below n { write(seeing.edge.i) }
    count i below 256 { write(seeing.levels.i) }
    count i below n { write(as_bits(seeing.went.i.x)) }
    count i below n { write(as_bits(seeing.went.i.y)) }
    seeing.resize(37, 29)
    count i below 37 * 29 { write(seeing.sized.i) }
    save out to "out" otherwise { stop "cannot save" }
}
"""


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def smooth(x, y):
    """A made-up picture with things of every size in it, at any place between dots"""
    return 128 + 50 * math.sin(x * 0.31 + y * 0.12) + 40 * math.cos(y * 0.27 - x * 0.05) + 25 * math.sin((x - 30) * (y - 20) * 0.004)


def pictures(luck):
    """a: colors. b: a moved by 0.6 to the right and 0.4 up, with a little noise"""
    a = [[max(0, min(255, round(smooth(x, y) + c * 20 - 20))) for x in range(WIDE) for c in range(3)] for y in range(HIGH)]
    b = [[max(0, min(255, round(smooth(x - 0.6, y + 0.4) + c * 20 - 20 + luck.choice((-1, 0, 0, 1))))) for x in range(WIDE) for c in range(3)] for y in range(HIGH)]
    return a, b


def gray_of(rows):
    return [(r[3 * x] * 4899 + r[3 * x + 1] * 9617 + r[3 * x + 2] * 1868 + 8192) >> 14 for r in rows for x in range(WIDE)]


def mirrored(at, n):
    if n == 1:
        return 0
    return -at if at < 0 else (2 * n - 2 - at if at >= n else at)


def blur(g):
    across = [sum(w * g[y * WIDE + mirrored(x + d, WIDE)] for w, d in zip((1, 4, 6, 4, 1), range(-2, 3))) for y in range(HIGH) for x in range(WIDE)]
    return [(sum(w * across[mirrored(y + d, HIGH) * WIDE + x] for w, d in zip((1, 4, 6, 4, 1), range(-2, 3))) + 128) >> 8 for y in range(HIGH) for x in range(WIDE)]


def sobel(g):
    at = lambda x, y: g[mirrored(y, HIGH) * WIDE + mirrored(x, WIDE)]
    dx = [at(x + 1, y - 1) + 2 * at(x + 1, y) + at(x + 1, y + 1) - at(x - 1, y - 1) - 2 * at(x - 1, y) - at(x - 1, y + 1) for y in range(HIGH) for x in range(WIDE)]
    dy = [at(x - 1, y + 1) + 2 * at(x, y + 1) + at(x + 1, y + 1) - at(x - 1, y - 1) - 2 * at(x, y - 1) - at(x + 1, y - 1) for y in range(HIGH) for x in range(WIDE)]
    return dx, dy


def flow(before, after, radius):
    """Lucas and Kanade as packages/seeing does it: whole sums, then floats of 32 bits"""
    near = lambda v, most: max(0, min(most, v))
    us, vs = [], []
    for y in range(HIGH):
        for x in range(WIDE):
            xx = xy = yy = xt = yt = 0
            for j in range(2 * radius + 1):
                row = near(y + j - radius, HIGH - 1)
                for k in range(2 * radius + 1):
                    col = near(x + k - radius, WIDE - 1)
                    ix = before[row * WIDE + near(col + 1, WIDE - 1)] - before[row * WIDE + near(col - 1, WIDE - 1)]
                    iy = before[near(row + 1, HIGH - 1) * WIDE + col] - before[near(row - 1, HIGH - 1) * WIDE + col]
                    later = after[row * WIDE + col] - before[row * WIDE + col]
                    xx, xy, yy, xt, yt = xx + ix * ix, xy + ix * iy, yy + iy * iy, xt + ix * later, yt + iy * later
            a, b, c, xt, yt = f32(xx), f32(xy), f32(yy), f32(xt), f32(yt)
            det = f32(f32(a * c) - f32(b * b))
            both = f32(a + c)
            u = v = 0.0
            if both > 0 and det > f32(f32(f32(0.01) * both) * both):
                u = f32(f32(2 * f32(f32(b * yt) - f32(c * xt))) / det)
                v = f32(f32(2 * f32(f32(b * xt) - f32(a * yt))) / det)
            us.append(u)
            vs.append(v)
    return us, vs


def as_png(rows):
    return png(rows, WIDE, HIGH, 2, 8, random.Random(3), 9, zlib.Z_DEFAULT_STRATEGY)


class Seeing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(tempfile.mkdtemp())
        (cls.folder / "main.plexi").write_text(PROGRAM)
        cls.a, cls.b = pictures(random.Random(7))
        (cls.folder / "a.png").write_bytes(as_png(cls.a))
        (cls.folder / "b.png").write_bytes(as_png(cls.b))
        cls.said, cls.outs = {}, {}
        ways = {"as it chooses": [], "one core": ["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"], "all cores": ["-DPLEXI_GPU=0", "-DPLEXI_THREADS=1"]}
        if sys.platform == "darwin":
            ways["the GPU"] = ["-DPLEXI_GPU=1"]
        for way, flags in ways.items():
            program = play.build_plain(read_files(cls.folder), "it", cls.folder / way.replace(" ", "_"), cls.folder, flags)
            done = subprocess.run([str(program)], cwd=cls.folder, capture_output=True, text=True)
            cls.said[way] = done.stderr
            cls.outs[way] = (cls.folder / "out").read_bytes() if done.returncode == 0 else b""
            (cls.folder / "out").unlink(missing_ok=True)
        out = cls.outs["as it chooses"]
        n = WIDE * HIGH
        cls.found = {}
        at = 0
        for name, many, kind in (("gray", n, "i"), ("blurred", n, "i"), ("dx", n, "i"), ("dy", n, "i"), ("edge", n, "i"), ("levels", 256, "i"),
                                 ("flow_x", n, "f"), ("flow_y", n, "f"), ("sized", TO[0] * TO[1], "i")):
            cls.found[name] = list(struct.unpack(f"<{many}{kind}", out[at:at + 4 * many])) if len(out) >= at + 4 * many else []
            at += 4 * many

    def test_the_same_everywhere(self):
        """One core, all cores and the GPU: the same bytes, also of the floats of the flow"""
        for way, said in self.said.items():
            self.assertEqual(said, "", way)
            self.assertEqual(self.outs[way], self.outs["as it chooses"], way)
        self.assertEqual(len(self.outs["one core"]), 4 * (7 * WIDE * HIGH + 256 + TO[0] * TO[1]))

    def test_gray_blur_edges(self):
        before, after = gray_of(self.a), gray_of(self.b)
        self.assertEqual(self.found["gray"], after)
        self.assertEqual(self.found["blurred"], blur(after))
        dx, dy = sobel(after)
        self.assertEqual(self.found["dx"], dx)
        self.assertEqual(self.found["dy"], dy)
        self.assertEqual(self.found["edge"], [min(255, abs(a) + abs(b)) for a, b in zip(dx, dy)])
        self.assertEqual(self.found["levels"], [after.count(v) for v in range(256)])
        self.assertNotEqual(before, after)

    def test_like_opencv(self):
        """What OpenCV 4.13 gave for the same pictures, as a hash: the same bytes. Resize is at most 1 off, so that one is kept as it is"""
        known = json.loads((HERE / "opencv_seeing.json").read_text())
        for name in ("gray", "blurred", "dx", "dy"):
            kind = "<h" if name in ("dx", "dy") else "B"
            self.assertEqual(hashlib.sha256(b"".join(struct.pack(kind, v) for v in self.found[name])).hexdigest(), known[name], name)
        opencv = (HERE / "opencv_seeing_sized.raw").read_bytes()
        self.assertLessEqual(max(abs(a - b) for a, b in zip(self.found["sized"], opencv)), 1)

    def test_resize(self):
        after = gray_of(self.b)
        as_rgb = bytes(v for v in after for _ in range(3))
        self.assertEqual(self.found["sized"], list(resized(as_rgb, WIDE, HIGH, *TO)[::3]))

    def test_flow(self):
        us, vs = flow(gray_of(self.a), gray_of(self.b), 2)
        self.assertEqual([struct.pack("<f", u) for u in self.found["flow_x"]], [struct.pack("<f", u) for u in us])
        self.assertEqual([struct.pack("<f", v) for v in self.found["flow_y"]], [struct.pack("<f", v) for v in vs])
        inside = [(self.found["flow_x"][y * WIDE + x], self.found["flow_y"][y * WIDE + x]) for y in range(5, HIGH - 5) for x in range(5, WIDE - 5)]
        known = [p for p in inside if p != (0.0, 0.0)]
        self.assertGreater(len(known), len(inside) * 0.9)
        middle = lambda values: sorted(values)[len(values) // 2]
        self.assertAlmostEqual(middle([u for u, _ in known]), 0.6, delta=0.06)
        self.assertAlmostEqual(middle([v for _, v in known]), -0.4, delta=0.06)

    def test_most_dots(self):
        """main says how many dots: memory is that big, and a bigger picture says so"""
        source = read_files(self.folder)
        folder = Path(tempfile.mkdtemp())
        (folder / "main.plexi").write_text(PROGRAM.replace("64 * 48", "60 * 43"))
        (folder / "a.png").write_bytes(as_png(self.a))
        program = play.build_plain(read_files(folder), "it", folder / "built", folder)
        done = subprocess.run([str(program)], cwd=folder, capture_output=True, text=True)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("this PNG has more than 2580 dots. Main can say how many it takes: constant pictures.most_dots = 4000 * 3000", done.stderr)
        for wrong, words in (("constant pictures.nope = 3", "that file has no constant of this name"), ("constant pictures.most_dots = 3 - 5", "of 0 or more"),
                             ("constant pictures.most_dots = 2 * most", "whole numbers with * + and -")):
            with self.assertRaises(CompileError) as said:
                understand({**source, "main": PROGRAM.replace("constant seeing.most_dots = 64 * 48", wrong)})
            self.assertIn(words, str(said.exception))


if __name__ == "__main__":
    unittest.main()
