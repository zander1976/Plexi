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


if __name__ == "__main__":
    unittest.main()
