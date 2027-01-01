"""./plexi test light     examples/light: a path tracer, every dot an `each`. The same picture on one core, on all and on the GPU, and kept as a PNG
that zlib reads"""
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
LIGHT = HERE / "examples/light"


def run(flags=()):
    """What examples/light says when it makes the small picture, the PNG, and the light of every dot as it is in memory (every bit of the floats)"""
    with tempfile.TemporaryDirectory() as folder:
        program = play.build_plain(read_files(LIGHT), "light", Path(folder) / "built", LIGHT, [*flags])
        done = subprocess.run([program, "small"], cwd=folder, capture_output=True, text=True)
        return done.stdout, done.stderr, (Path(folder) / "small.png").read_bytes(), (Path(folder) / "small.dots").read_bytes()


def png_dots(data):
    """wide, high and the bytes of a PNG of 8 bit colors, with every CRC checked"""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    at, packed, wide, high = 8, b"", 0, 0
    while at < len(data):
        size, = struct.unpack(">I", data[at:at + 4])
        kind, body = data[at + 4:at + 8], data[at + 8:at + 8 + size]
        assert struct.unpack(">I", data[at + 8 + size:at + 12 + size])[0] == zlib.crc32(kind + body), kind
        if kind == b"IHDR":
            wide, high = struct.unpack(">II", body[:8])
            assert body[8:] == bytes([8, 2, 0, 0, 0])
        if kind == b"IDAT":
            packed += body
        at += 12 + size
    raw = zlib.decompress(packed)
    assert len(raw) == (1 + wide * 3) * high
    return wide, high, b"".join(raw[r * (1 + wide * 3) + 1:(r + 1) * (1 + wide * 3)] for r in range(high))


class Light(unittest.TestCase):
    def test_a_picture(self):
        """The cores and the GPU make the same 8 paths a dot, the tree has the leaves it should, and the picture is not black"""
        said, wrong, png, raw = run(["-DPLEXI_GPU=1"] if sys.platform == "darwin" else [])
        self.assertEqual(wrong, "")
        lines = said.split("\n")
        self.assertEqual(lines[0], "160 by 100, 1500 balls in a tree of 512 leaves, 8 paths a dot")
        rays = [int(line.split(": ")[1].split()[0]) for line in lines[1:3]]
        self.assertEqual(rays[0], rays[1])
        self.assertGreater(rays[0], 160 * 100 * 8 * 2)              # a path is more than one ray, and matte asks the light too
        self.assertEqual(lines[3], "the cores and the GPU: the same picture, to the last bit")
        self.assertTrue(lines[4].startswith("32 paths a dot on the GPU: "), lines[4])
        self.assertEqual(lines[5], "kept in small.png")
        wide, high, dots = png_dots(png)
        self.assertEqual((wide, high), (160, 100))
        self.assertGreater(sum(dots) / len(dots), 60)               # a room with a light, not a dark one
        self.assertGreater(len(set(dots)), 200)                     # and with colors
        head = b"made by plexi\n{vec3 light, int rays}\n" + struct.pack("<i", 160 * 100)
        self.assertEqual((raw[:len(head)], len(raw)), (head, len(head) + 160 * 100 * 4 * 4))     # the light and the rays of every dot, every bit

    def test_the_same_every_time(self):
        """Luck has a seed: all 32 paths a dot on one core give the same bytes as on all cores, and as on the GPU: the PNG and the floats themselves"""
        alone = run(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"])[2:]
        all_cores = run(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=1"])[2:]
        self.assertEqual(alone, all_cores)                          # the PNG, and every bit of the floats behind it
        if sys.platform == "darwin":
            self.assertEqual(alone, run(["-DPLEXI_GPU=1"])[2:])


if __name__ == "__main__":
    unittest.main()
