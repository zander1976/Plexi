"""./plexi test pictures     packages/pictures: PNG and JPEG to red, green and blue, and resize

PNGs are made here, with nothing but zlib: every kind of color and number of bits, all five ways of making a row smaller, and
stored, fixed and dynamic blocks. Their dots are known, so the answer has to be the same to the last bit.

The JPEGs in tests/pictures are small pictures that were made up, written by Pillow and OpenCV in all the ways colors can have fewer
dots, with restart markers and with tables of their own. pillow.json has a hash of what Pillow 13 (libjpeg-turbo) and OpenCV read in
them: they agree, and Plexi has to give the same bytes too. opencv_*.raw is what OpenCV's resize made of the picture in
test_resize, and Plexi may be 1 off there."""
import hashlib
import json
import random
import struct
import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent / "pictures"

PROGRAM = """use pictures
memory {
    asked = room for 100 byte
    out   = room for 100000 byte
}
def digit(int k) -> int { return as_int(asked.k) - 48 }
def start() {
    pictures.open("in.pic")
    load asked from "size.txt" otherwise { }
    choose {
        when count(asked) == 0 { add part(pictures.dots, 0, pictures.wide * pictures.high * 3) to out }
        otherwise {
            pictures.resize(digit(0) * 10 + digit(1), digit(2) * 10 + digit(3))
            add part(pictures.sized, 0, pictures.sized_wide * pictures.sized_high * 3) to out
        }
    }
    save out to "out.raw" otherwise { stop "cannot save" }
}
"""


KEEP = """use pictures
memory {
    asked  = room for 100 byte
    colors = room for 40000 vec3
    out    = room for 200000 byte
}
def digit(int k) -> int { return as_int(asked.k) - 48 }
def part_of(int n) -> float { return as_float(rest(n, 300)) / 256 - 0.0625 }      // from below 0 to above 1, and exact in a float
def start() {
    load asked from "size.txt" otherwise { }
    wide = digit(0) * 100 + digit(1) * 10 + digit(2)
    high = digit(3) * 100 + digit(4) * 10 + digit(5)
    count k below wide * high { add vec3(part_of(k * 7), part_of(k * 13 + 1), part_of(k * 29 + 2)) to colors }
    pictures.keep("kept.png", colors, wide, high)
    pictures.keep_ppm("kept.ppm", colors, wide, high)
    pictures.open("kept.png")
    add part(pictures.dots, 0, pictures.wide * pictures.high * 3) to out
    save out to "out.raw" otherwise { stop "cannot save" }
}
"""


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if pa <= pb and pa <= pc else (b if pb <= pc else c)


NUMBERS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def png(numbers, wide, high, color, deep, luck, level, strategy, palette=None):
    """A PNG of these numbers (one row of ints for each row of dots), with a random way of making each row smaller"""
    each = max(1, NUMBERS[color] * deep // 8)
    rows = []
    for row in numbers:
        if deep == 16:
            rows.append(b"".join(struct.pack(">H", v) for v in row))
        elif deep == 8:
            rows.append(bytes(row))
        else:
            bits = "".join(format(v, "0%db" % deep) for v in row)
            bits += "0" * (-len(bits) % 8)
            rows.append(bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)))
    out, before = b"", bytes(len(rows[0]))
    for row in rows:
        how = luck.randrange(5)
        made = bytearray()
        for i, x in enumerate(row):
            a = row[i - each] if i >= each else 0
            c = before[i - each] if i >= each else 0
            made.append((x - [0, a, before[i], (a + before[i]) // 2, paeth(a, before[i], c)][how]) & 255)
        out += bytes([how]) + bytes(made)
        before = row
    packer = zlib.compressobj(level, zlib.DEFLATED, 15, 9, strategy)
    packed = packer.compress(out) + packer.flush()
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", wide, high, deep, color, 0, 0, 0))
    if palette:
        data += chunk(b"PLTE", palette)
    data += chunk(b"tEXt", b"Comment\x00a part that is not read")
    k = 0
    while k < len(packed):            # in more than one IDAT
        n = luck.randint(1, len(packed) // 3 + 1)
        data += chunk(b"IDAT", packed[k:k + n])
        k += n
    return data + chunk(b"IEND", b"")


def as_rgb(numbers, wide, color, deep, palette):
    """What a PNG of these numbers is in red, green and blue: see-through is left out, and of 16 bits only the high byte"""
    out = bytearray()
    for row in numbers:
        for x in range(wide):
            n = NUMBERS[color]
            v = row[x * n:x * n + n]
            if deep == 16:
                v = [a >> 8 for a in v]
            if color == 3:
                out += palette[v[0] * 3:v[0] * 3 + 3]
            elif color in (0, 4):
                g = v[0] * 255 // ((1 << deep) - 1) if deep < 8 else v[0]
                out += bytes([g, g, g])
            else:
                out += bytes(v[:3])
    return bytes(out)


def resized(dots, wide, high, to_wide, to_high):
    """OpenCV's INTER_LINEAR, in whole numbers with 11 bits behind the point, as packages/pictures does it"""
    def near(at, new, old):
        f = (at + 0.5) * old / new - 0.5
        i = int(f // 1)
        f -= i
        if i < 0:
            i, f = 0, 0.0
        if i >= old - 1:
            i, f = old - 1, 0.0
        a = int((1 - f) * 2048 + 0.5)
        return i, min(i + 1, old - 1), a, 2048 - a
    out = bytearray()
    for y in range(to_high):
        y0, y1, ay, by = near(y, to_high, high)
        for x in range(to_wide):
            x0, x1, ax, bx = near(x, to_wide, wide)
            for c in range(3):
                d = lambda xx, yy: dots[(yy * wide + xx) * 3 + c]
                top = d(x0, y0) * ax + d(x1, y0) * bx
                down = d(x0, y1) * ax + d(x1, y1) * bx
                out.append(max(0, min(255, (top * ay + down * by + 2097152) >> 22)))
    return bytes(out)


class Pictures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(tempfile.mkdtemp())
        (cls.folder / "main.plexi").write_text(PROGRAM)
        cls.program = play.build_plain(read_files(cls.folder), "it", cls.folder / "built", cls.folder)

    def read(self, data, size=None):
        (self.folder / "in.pic").write_bytes(data)
        asked = self.folder / "size.txt"
        if size:
            asked.write_text("%02d%02d" % size)
        elif asked.exists():
            asked.unlink()
        done = subprocess.run([str(self.program)], cwd=self.folder, capture_output=True, text=True)
        return done, (self.folder / "out.raw").read_bytes() if done.returncode == 0 else b""

    def test_png(self):
        luck = random.Random(5)
        ways = [(0, zlib.Z_DEFAULT_STRATEGY), (6, zlib.Z_FIXED), (9, zlib.Z_DEFAULT_STRATEGY), (1, zlib.Z_HUFFMAN_ONLY), (6, zlib.Z_RLE)]
        tried = 0
        for color, deeps in [(0, [1, 2, 4, 8, 16]), (2, [8, 16]), (3, [1, 2, 4, 8]), (4, [8, 16]), (6, [8, 16])]:
            for deep in deeps:
                for wide, high in [(1, 1), (5, 3), (37, 23)]:
                    for level, strategy in ways:
                        palette = bytes(luck.randrange(256) for _ in range(3 << min(deep, 8))) if color == 3 else None
                        smooth = luck.random() < 0.5
                        numbers = [[((x * 7 + y * 3) // 3) % (1 << deep) if smooth else luck.randrange(1 << deep)
                                    for x in range(wide * NUMBERS[color])] for y in range(high)]
                        data = png(numbers, wide, high, color, deep, luck, level, strategy, palette)
                        done, out = self.read(data)
                        self.assertEqual(done.stderr, "", (color, deep, wide, high, level))
                        self.assertEqual(out[:wide * high * 3], as_rgb(numbers, wide, color, deep, palette), (color, deep, wide, high, level))
                        tried += 1
        self.assertEqual(tried, 225)

    def test_jpeg(self):
        known = json.loads((HERE / "pillow.json").read_text())
        self.assertEqual(len(known), 7)
        for name, (wide, high, sha) in known.items():
            done, out = self.read((HERE / name).read_bytes())
            self.assertEqual(done.stderr, "", name)
            self.assertEqual(hashlib.sha256(out[:wide * high * 3]).hexdigest(), sha, name)

    def test_resize(self):
        wide, high = 23, 17
        dots = bytes((x * 11 + y * 7 + c * 40) % 256 for y in range(high) for x in range(wide) for c in range(3))
        numbers = [[(x * 11 + y * 7 + c * 40) % 256 for x in range(wide) for c in range(3)] for y in range(high)]
        data = png(numbers, wide, high, 2, 8, random.Random(1), 9, zlib.Z_DEFAULT_STRATEGY)
        for to_wide, to_high in [(9, 13), (40, 31), (1, 1), (23, 17)]:
            done, out = self.read(data, (to_wide, to_high))
            self.assertEqual(done.stderr, "")
            got = out[:to_wide * to_high * 3]
            self.assertEqual(got, resized(dots, wide, high, to_wide, to_high))
            if (to_wide, to_high) == (23, 17):
                self.assertEqual(got, dots)
            if (to_wide, to_high) in ((9, 13), (40, 31)):           # what OpenCV made of them is in pictures/
                opencv = HERE / ("opencv_%dx%d.raw" % (to_wide, to_high))
                self.assertLessEqual(max(abs(a - b) for a, b in zip(got, opencv.read_bytes())), 1)

    def test_keep(self):
        """keep() writes a PNG that zlib reads, with right CRCs, and in more than one block when it is big; keep_ppm() the same dots. And open() reads it back"""
        folder = Path(tempfile.mkdtemp())
        (folder / "main.plexi").write_text(KEEP)
        program = play.build_plain(read_files(folder), "it", folder / "built", folder)
        part_of = lambda n: (n % 300) / 256 - 0.0625
        byte = lambda v: max(0, min(255, int(v * 255 + 0.5) if v >= 0 else -int(0.5 - v * 255)))
        for wide, high in [(1, 1), (7, 3), (200, 120)]:            # 200 by 120 is 72,120 bytes: two stored blocks
            (folder / "size.txt").write_text("%03d%03d" % (wide, high))
            done = subprocess.run([str(program)], cwd=folder, capture_output=True, text=True)
            self.assertEqual(done.stderr, "")
            wanted = bytes(byte(part_of(k * m + a)) for k in range(wide * high) for m, a in ((7, 0), (13, 1), (29, 2)))
            data = (folder / "kept.png").read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            at, packed = 8, b""
            while at < len(data):
                size, = struct.unpack(">I", data[at:at + 4])
                kind, body = data[at + 4:at + 8], data[at + 8:at + 8 + size]
                self.assertEqual(struct.unpack(">I", data[at + 8 + size:at + 12 + size])[0], zlib.crc32(kind + body), kind)
                if kind == b"IHDR":
                    self.assertEqual(body, struct.pack(">IIBBBBB", wide, high, 8, 2, 0, 0, 0))
                packed += body if kind == b"IDAT" else b""
                at += 12 + size
            self.assertEqual(kind, b"IEND")
            raw = zlib.decompress(packed)
            row = 1 + wide * 3
            self.assertEqual(raw[::row], bytes(high))
            self.assertEqual(b"".join(raw[r * row + 1:(r + 1) * row] for r in range(high)), wanted)
            self.assertEqual((folder / "kept.ppm").read_bytes(), b"P6\n%d %d\n255\n" % (wide, high) + wanted)
            self.assertEqual((folder / "out.raw").read_bytes(), wanted)

    def test_what_is_not_read(self):
        luck = random.Random(2)
        good = png([[1, 2, 3]], 1, 1, 2, 8, luck, 6, zlib.Z_DEFAULT_STRATEGY)
        interlaced = good[:28] + b"\x01" + good[29:]
        cut = (HERE / "colors_420.jpg").read_bytes()
        for data, words in [((HERE / "progressive.jpg").read_bytes(), "progressive JPEGs are not read yet"),
                            (b"GIF89a" + bytes(20), "this is not a PNG or a JPEG"),
                            (interlaced, "PNGs in 7 passes (interlaced) are not read yet"),
                            (good[:len(good) - 12], "this PNG ends too early"),
                            (cut[:cut.index(b"\xff\xda") + 40], "this JPEG ends too early")]:
            done, _ = self.read(data)
            self.assertNotEqual(done.returncode, 0)
            self.assertIn(words, done.stderr)


if __name__ == "__main__":
    unittest.main()
