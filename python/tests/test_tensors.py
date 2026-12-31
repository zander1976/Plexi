"""./plexi test tensors     packages/tensors against safetensors written and read here, in Python, with nothing but struct and json

Every number has to be the same to the last bit: F32 as it is, F16 and BF16 rounded to the closest one, halfway to the even one."""
import json
import math
import random
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

MANY = 400

PROGRAM = """use tensors
memory {
    a = 400 float
    h = 400 float
    b = 400 float
}
def take(text name) -> int {
    t = tensors.find(name)
    when t < 0 { stop "a table is not there" }
    when tensors.many(t) != 400 { stop "a table has another size" }
    return t
}
def start() {
    tensors.open("in.safetensors")
    x = take("model.layers.0.x32")
    y = take("x16")
    z = take("xb")
    each a as me at i { me = tensors.value(x, i) }
    each h as me at i { me = tensors.value(y, i) }
    each b as me at i { me = tensors.value(z, i) }
    tensors.begin()
    tensors.put("a32", a, 20, tensors.f32)
    tensors.put("a16", a, 1, tensors.f16)
    tensors.put("ab", a, 400, tensors.bf16)
    tensors.put("h", h, 2, tensors.f32)
    tensors.put("b", b, 2, tensors.f32)
    tensors.keep("out.safetensors")
}
"""


def bits(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def to_bf16(x):
    n = bits(x)
    if math.isnan(x):
        return 0x7FC0
    return ((n + 0x7FFF + ((n >> 16) & 1)) >> 16) & 0xFFFF


def to_f16(x):
    if math.isnan(x):
        return 0x7E00
    try:
        return struct.unpack("<H", struct.pack("<e", x))[0]
    except OverflowError:
        return 0xFC00 if x < 0 else 0x7C00


def write(path, tables):
    """{name: (dtype, shape, bytes)}, with spaces, other orders and metadata, as other programs write it"""
    header, data = {"__metadata__": {"format": "pt", "a": "{[,]}"}}, b""
    for name, (dtype, shape, raw) in tables.items():
        header[name] = {"shape": shape, "data_offsets": [len(data), len(data) + len(raw)], "dtype": dtype}
        data += raw
    text = json.dumps(header, indent=1).encode()
    text += b" " * (-len(text) % 8)
    path.write_bytes(struct.pack("<Q", len(text)) + text + data)


def read(path):
    raw = path.read_bytes()
    long = struct.unpack("<Q", raw[:8])[0]
    header = json.loads(raw[8:8 + long])
    return {name: (t["dtype"], t["shape"], raw[8 + long + t["data_offsets"][0]:8 + long + t["data_offsets"][1]]) for name, t in header.items() if name != "__metadata__"}


class Tensors(unittest.TestCase):
    def test_both_ways(self):
        luck = random.Random(7)
        xs = [0.0, -0.0, 1.0, -2.5, 65504.0, 65519.0, 65520.0, -1e9, 1e-8, 6e-8, 3e-5, 1.00048828125, 1.000732421875, 1 + 2 ** -8, 1 + 3 * 2 ** -8, float("inf"), -float("inf")]
        xs += [luck.choice((1, -1)) * luck.uniform(0, 1) * 10 ** luck.uniform(-9, 6) for _ in range(MANY - len(xs))]
        xs = [struct.unpack("<f", struct.pack("<f", x))[0] for x in xs]
        f32 = struct.pack(f"<{MANY}f", *xs)
        f16 = struct.pack(f"<{MANY}H", *map(to_f16, xs))
        bf16 = struct.pack(f"<{MANY}H", *map(to_bf16, xs))
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            write(folder / "in.safetensors", {"x16": ("F16", [MANY], f16), "model.layers.0.x32": ("F32", [20, 20], f32), "xb": ("BF16", [2, 200], bf16)})
            (folder / "main.plexi").write_text(PROGRAM)
            program = play.build_plain(read_files(folder), "it", folder / "built", folder, ["-fsanitize=address,undefined"])
            done = subprocess.run([program], cwd=folder, capture_output=True, text=True)
            self.assertEqual((done.stdout, done.stderr), ("", ""))
            out = read(folder / "out.safetensors")
            self.assertEqual(len((folder / "out.safetensors").read_bytes()[8:]) % 8, 0)
        self.assertEqual(out["a32"], ("F32", [20, 20], f32))
        self.assertEqual(out["a16"], ("F16", [MANY], f16))
        self.assertEqual(out["ab"][:2], ("BF16", [400, 1]))
        self.assertEqual(out["ab"][2], bf16)
        halves = struct.unpack(f"<{MANY}e", f16)
        self.assertEqual(out["h"][2], struct.pack(f"<{MANY}f", *halves))
        self.assertEqual(out["b"][2], b"".join(struct.pack("<I", n << 16) for n in struct.unpack(f"<{MANY}H", bf16)))


TAKE = """use tensors
use page
memory {
    b = 400 float
    h = 400 float
}
def start() {
    page.ask()
    when count(page.asked) > 0 and page.asked.0 == "t" { tensors.turn("xb") }
    tensors.take("in.safetensors")
    y = tensors.find("x16")
    z = tensors.find("xb")
    each h as me at i { me = tensors.value(y, i) }
    each b as me at i { me = tensors.value(z, i) }
    page.number(as_float(tensors.chose), 0, 2)
    page.next()
    page.show()
    tensors.begin()
    tensors.put("h", h, 1, tensors.f32)
    tensors.put("b", b, 1, tensors.f32)
    tensors.keep("out.safetensors")
}
"""


class Take(unittest.TestCase):
    def test_turned_once_and_kept(self):
        """take turns a table while it loads, keeps that once next to the file, and only copies it the next time. A changed file is made again"""
        luck = random.Random(11)
        def numbers():
            xs = [struct.unpack("<f", struct.pack("<f", luck.uniform(-3, 3)))[0] for _ in range(MANY)]
            return xs, struct.pack(f"<{MANY}H", *map(to_f16, xs)), struct.pack(f"<{MANY}H", *map(to_bf16, xs))
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "main.plexi").write_text(TAKE)
            program = play.build_plain(read_files(folder), "it", folder / "built", folder, ["-fsanitize=address,undefined"])
            run = lambda wish: subprocess.run([program], cwd=folder, input=wish + "\n", capture_output=True, text=True)
            def check(done, chose, f16, bf16):
                self.assertEqual((done.stdout.strip(), done.stderr), (str(chose), ""))
                out = read(folder / "out.safetensors")
                self.assertEqual(out["h"][2], struct.pack(f"<{MANY}f", *struct.unpack(f"<{MANY}e", f16)))
                bs = [n << 16 for n in struct.unpack(f"<{MANY}H", bf16)]
                if chose:                               # xb is 20 rows of 20, turned: column c, row r is row r, column c
                    bs = [bs[r * 20 + c] for c in range(20) for r in range(20)]
                self.assertEqual(out["b"][2], b"".join(struct.pack("<I", n) for n in bs))
            xs, f16, bf16 = numbers()
            write(folder / "in.safetensors", {"x16": ("F16", [MANY], f16), "xb": ("BF16", [20, 20], bf16)})
            check(run(""), 0, f16, bf16)                 # nothing to turn: read as it is, nothing kept
            self.assertFalse((folder / "in.safetensors.ours").exists())
            check(run("t"), 1, f16, bf16)
            ours = read(folder / "in.safetensors.ours")  # safetensors that others can read
            self.assertEqual(ours["xb"][:2], ("F32", [20, 20]))
            self.assertEqual(ours["x16"][:2], ("F32", [MANY]))
            check(run("t"), 2, f16, bf16)                # the second time: only the copy
            check(run("t"), 2, f16, bf16)
            xs, f16, bf16 = numbers()                    # the file changes, with the same list
            write(folder / "in.safetensors", {"x16": ("F16", [MANY], f16), "xb": ("BF16", [20, 20], bf16)})
            check(run("t"), 1, f16, bf16)
            check(run("t"), 2, f16, bf16)


if __name__ == "__main__":
    unittest.main()
