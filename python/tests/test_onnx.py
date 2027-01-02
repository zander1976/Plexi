"""./plexi test onnx     models of ONNX: packages/onnx reads them, and ./plexi from onnx makes Plexi programs of them

The models here are small, and written here with nothing but struct: protobuf is only numbers and lengths. What they give is worked out
here too, in plain Python. A real detector like RF-DETR is in examples/detector; set PLEXI_DETR to the path of one to try it as well.

./plexi from onnx is written in Plexi (examples/from_onnx), and python/from_onnx.py stays to compare with: both have to write the same
program, to the letter. Set PLEXI_MODELS to a folder with rf-detr-nano.onnx and dfine_n_coco.onnx, and those are compared too."""
import contextlib
import io
import math
import os
import random
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import cli
import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(HERE / "python"))
import from_onnx                                                      # noqa: E402


# ---------------------------------------------------------------- protobuf, written

def varint(n):
    if n < 0:
        n += 1 << 64
    out = bytearray()
    while True:
        b = n & 127
        n >>= 7
        if n:
            out.append(b | 128)
        else:
            out.append(b)
            return bytes(out)


def field(f, kind, value):
    key = varint((f << 3) | kind)
    if kind == 0:
        return key + varint(value)
    if kind == 2:
        return key + varint(len(value)) + value
    if kind == 5:
        return key + value
    raise ValueError(kind)


def text(f, s):
    return field(f, 2, s.encode())


def table(name, shape, values, kind=1):
    out = b"".join(field(1, 0, d) for d in shape) + field(2, 0, kind) + text(8, name)
    if kind == 1:
        out += field(9, 2, struct.pack(f"<{len(values)}f", *values))
    else:
        out += field(9, 2, struct.pack(f"<{len(values)}q", *values))
    return out


def setting(name, value):
    out = text(1, name)
    if isinstance(value, float):
        return out + field(2, 5, struct.pack("<f", value)) + field(20, 0, 1)
    if isinstance(value, int):
        return out + field(3, 0, value) + field(20, 0, 2)
    if isinstance(value, list):
        return out + b"".join(field(8, 0, v) for v in value) + field(20, 0, 7)
    raise ValueError(value)


def node(op, ins, outs, **settings):
    return (b"".join(text(1, i) for i in ins) + b"".join(text(2, o) for o in outs) + text(3, outs[0] + "_step") + text(4, op)
            + b"".join(field(5, 2, setting(k, v)) for k, v in settings.items()))


def value_info(name, shape):
    dims = b"".join(field(1, 2, field(1, 0, d)) for d in shape)
    tensor = field(1, 0, 1) + field(2, 2, dims)
    return text(1, name) + field(2, 2, field(1, 2, tensor))


def model(nodes, tables, ins, outs):
    graph = (b"".join(field(1, 2, n) for n in nodes) + text(2, "small") + b"".join(field(5, 2, t) for t in tables)
             + b"".join(field(11, 2, value_info(n, s)) for n, s in ins) + b"".join(field(12, 2, value_info(n, s)) for n, s in outs))
    return field(1, 0, 8) + field(8, 2, field(2, 0, 17)) + field(7, 2, graph)


# ---------------------------------------------------------------- the same, in Python

def conv(x, w, b, C, H, W, CO, k, pad):
    out = []
    for co in range(CO):
        for oy in range(H):
            for ox in range(W):
                total = 0.0
                for ci in range(C):
                    for ky in range(k):
                        for kx in range(k):
                            iy, ix = oy - pad + ky, ox - pad + kx
                            if 0 <= iy < H and 0 <= ix < W:
                                total += x[(ci * H + iy) * W + ix] * w[((co * C + ci) * k + ky) * k + kx]
                out.append(total + b[co])
    return out


def small_network():
    rng = random.Random(7)
    C, H, W, CO, K = 2, 6, 6, 3, 3
    X = [rng.uniform(-1, 1) for _ in range(C * H * W)]
    W1 = [rng.uniform(-0.5, 0.5) for _ in range(CO * C * K * K)]
    B1 = [rng.uniform(-0.1, 0.1) for _ in range(CO)]
    W2 = [rng.uniform(-0.5, 0.5) for _ in range(27 * 5)]
    B2 = [rng.uniform(-0.1, 0.1) for _ in range(5)]
    S = [rng.uniform(0.5, 1.5) for _ in range(3)]
    Z = [rng.uniform(-0.2, 0.2) for _ in range(3)]
    nodes = [node("Conv", ["x", "w1", "b1"], ["c"], kernel_shape=[3, 3], pads=[1, 1, 1, 1]),
             node("Relu", ["c"], ["r"]),
             node("MaxPool", ["r"], ["p"], kernel_shape=[2, 2], strides=[2, 2]),
             node("Shape", ["p"], ["shape"]),
             node("Gather", ["shape", "zero"], ["first"], axis=0),
             node("Unsqueeze", ["first", "axes"], ["first1"]),
             node("Concat", ["first1", "minus_one"], ["flat_shape"], axis=0),
             node("Reshape", ["p", "flat_shape"], ["flat"]),
             node("MatMul", ["flat", "w2"], ["m"]),
             node("Add", ["m", "b2"], ["a"]),
             node("Softmax", ["a"], ["y"], axis=-1),
             node("Transpose", ["r"], ["t"], perm=[0, 2, 3, 1]),
             node("LayerNormalization", ["t", "s", "z"], ["n"], axis=-1, epsilon=0.00001),
             node("Slice", ["n", "starts", "ends", "slice_axes"], ["cut"]),
             node("Erf", ["cut"], ["e"])]
    tables = [table("w1", [CO, C, K, K], W1), table("b1", [CO], B1), table("w2", [27, 5], W2), table("b2", [5], B2),
              table("s", [3], S), table("z", [3], Z), table("zero", [], [0], 7), table("axes", [1], [0], 7), table("minus_one", [1], [-1], 7),
              table("starts", [2], [1, 0], 7), table("ends", [2], [5, 2], 7), table("slice_axes", [2], [1, 3], 7)]
    data = model(nodes, tables, [("x", [1, C, H, W])], [("y", [1, 5]), ("e", [1, 4, 6, 2])])
    # what comes out
    c = conv(X, W1, B1, C, H, W, CO, K, 1)
    r = [max(v, 0.0) for v in c]
    p = []
    for co in range(CO):
        for oy in range(3):
            for ox in range(3):
                p.append(max(r[(co * 6 + oy * 2 + dy) * 6 + ox * 2 + dx] for dy in range(2) for dx in range(2)))
    a = [sum(p[k] * W2[k * 5 + j] for k in range(27)) + B2[j] for j in range(5)]
    top = max(a)
    total = sum(math.exp(v - top) for v in a)
    y = [math.exp(v - top) / total for v in a]
    e = []
    for yy in range(1, 5):
        for xx in range(6):
            row = [r[(co * 6 + yy) * 6 + xx] for co in range(3)]
            mean = sum(row) / 3
            spread = sum((v - mean) ** 2 for v in row) / 3
            for co in range(2):
                e.append(math.erf((row[co] - mean) / math.sqrt(spread + 0.00001) * S[co] + Z[co]))
    return data, X, {"y": y, "e": e}


STEPS = """use onnx
use page
def start() {
    onnx.open("model.onnx")
    page.whole(count(onnx.nodes), 0)
    page.words(" ")
    page.whole(count(onnx.weights), 0)
    page.words(" ")
    page.whole(onnx.version, 0)
    page.next()
    in order onnx.nodes as it {
        page.piece(onnx.whole, it.op, it.op_long)
        page.words(" ")
        page.whole(it.input_count, 0)
        page.words(" ")
        page.whole(it.setting_count, 0)
        page.next()
    }
    t = onnx.find_weight("w2")
    page.whole(onnx.many(t), 0)
    page.words(" ")
    page.number(onnx.float_of(t, 7), 6, 0)
    page.next()
    page.show()
}
"""


def run(folder):
    program = play.build_plain(read_files(folder), "it", folder / "built", folder)
    done = subprocess.run([program], cwd=folder, capture_output=True, text=True)
    return done


def floats_of(path, n):
    data = path.read_bytes()
    return list(struct.unpack(f"<{n}f", data[-4 * n:]))


class Onnx(unittest.TestCase):
    def test_reading(self):
        data, _, _ = small_network()
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "model.onnx").write_bytes(data)
            (folder / "main.plexi").write_text(STEPS)
            done = run(folder)
            self.assertEqual(done.returncode, 0, done.stderr)
            lines = done.stdout.splitlines()
            self.assertEqual(lines[0], "15 12 17")
            self.assertEqual(lines[1], "Conv 3 2")
            self.assertEqual(lines[4], "Shape 1 0")
            self.assertEqual(lines[-3], "Slice 4 0")
            w2 = from_onnx.read_model(folder / "model.onnx")[2]["w2"]
            seventh = from_onnx.unpack(from_onnx.read_model(folder / "model.onnx")[0], w2)[7]
            self.assertEqual(lines[-1], f"135 {seventh:.6f}")

    def test_a_small_network(self):
        data, x, want = small_network()
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "model.onnx").write_bytes(data)
            from_onnx.main([str(folder / "model.onnx"), str(folder)])
            (folder / "x.f32").write_bytes(struct.pack(f"<{len(x)}f", *x))
            text = (folder / "main.plexi").read_text()
            self.assertNotIn("Shape", text.split("def start")[0].split("memory {")[1].split("}")[0])       # worked out, not in the program
            done = run(folder)
            self.assertEqual(done.returncode, 0, done.stderr)
            for name, values in want.items():
                got = floats_of(folder / f"{name}.out", len(values))
                for g, w in zip(got, values):
                    self.assertAlmostEqual(g, w, delta=2e-6 + 2e-6 * abs(w), msg=name)

    def test_as_a_file_of_a_program(self):
        data, x, want = small_network()
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "model.onnx").write_bytes(data)
            from_onnx.main([str(folder / "model.onnx"), str(folder), "--as", "small"])
            (folder / "main.plexi").write_text("""use page
memory { given = 72 float }
def start() {
    small.begin()
    each given as x at n { x = 0.5 }
    small.take_x(given)
    small.think()
    page.number(small.y.0 + small.y.1 + small.y.2 + small.y.3 + small.y.4, 4, 0)
    page.show()
}
""")
            done = run(folder)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(done.stdout.strip(), "1.0000")

    @unittest.skipUnless(os.environ.get("PLEXI_DETR"), "set PLEXI_DETR to a DETR model in ONNX, like rf-detr-nano.onnx")
    def test_a_detector(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "model.onnx").symlink_to(Path(os.environ["PLEXI_DETR"]).resolve())
            (folder / "main.plexi").write_text((HERE / "examples/detector/main.plexi").read_text())
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.from_onnx([str(folder / "model.onnx"), str(folder), "--as", "model"]), 0)          # the one in Plexi
            # a gray picture with a red square: whatever it finds, it has to run and say so
            w, h = 64, 48
            row = (w * 3 + 3) // 4 * 4
            dots = bytearray()
            for y in range(h):
                line = bytearray()
                for x in range(w):
                    line += bytes([30, 30, 220]) if 20 <= x < 40 and 10 <= y < 30 else bytes([128, 128, 128])
                dots += line + bytes(row - len(line))
            header = b"BM" + struct.pack("<IHHI", 54 + len(dots), 0, 0, 54) + struct.pack("<IiiHHIIiiII", 40, w, -h, 1, 24, 0, len(dots), 0, 0, 0, 0)
            (folder / "picture.bmp").write_bytes(header + dots)
            done = run(folder)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("a picture of 64 by 48", done.stdout)


class InPlexi(unittest.TestCase):
    """examples/from_onnx, a program in Plexi, writes the same as python/from_onnx.py"""
    @classmethod
    def setUpClass(cls):
        cls.program = cli.onnx_converter()

    def same(self, model, *flags):
        name = (flags[flags.index("--as") + 1] if "--as" in flags else "main") + ".plexi"
        with tempfile.TemporaryDirectory() as python, tempfile.TemporaryDirectory() as plexi:
            python, plexi = Path(python), Path(plexi)
            said_python, said_plexi = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(said_python):
                from_onnx.main([str(model), str(python), *flags])
            with contextlib.redirect_stdout(said_plexi):
                self.assertEqual(cli.from_onnx([str(model), str(plexi), *flags], self.program), 0)
            self.assertEqual((plexi / name).read_text(), (python / name).read_text(), f"{model.name} {flags}")
            self.assertEqual((plexi / "folded.f32").read_bytes(), (python / "folded.f32").read_bytes())
            self.assertEqual(said_plexi.getvalue(), said_python.getvalue())

    def test_a_small_network(self):
        data, _, _ = small_network()
        with tempfile.TemporaryDirectory() as folder:
            model = Path(folder) / "small.onnx"
            model.write_bytes(data)
            for flags in [(), ("--as", "small"), ("--time",), ("--gpu", "--dump"), ("--as", "x", "--dump")]:
                self.same(model, *flags)

    def test_what_is_inside(self):
        """./plexi from onnx MODEL --steps: which steps, the most first, and how many numbers"""
        nodes = [node("Relu", ["x"], ["a"]), node("Add", ["a", "b"], ["c"]), node("Relu", ["c"], ["d"]), node("Add", ["d", "b"], ["e"]), node("Relu", ["e"], ["y"])]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "small.onnx"
            path.write_bytes(model(nodes, [table("b", [2, 3], [0.5] * 6)], [("x", [2, 3])], [("y", [2, 3])]))
            done = subprocess.run([HERE / "plexi", "from", "onnx", path, "--steps"], capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            first, *rest = [line.split() for line in done.stdout.splitlines()]
            self.assertEqual(first[2:], ["steps", "5,", "tables", "1,", "numbers", "in", "them", "6"])
            self.assertEqual(rest, [["in:", "x"], ["out:", "y"], ["Relu", "3"], ["Add", "2"]])
            self.assertEqual([p.name for p in Path(folder).iterdir()], ["small.onnx"])

    def test_what_it_cannot_do_it_says(self):
        data = model([node("Hardmax", ["x"], ["y"])], [], [("x", [1, 4])], [("y", [1, 4])])
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "odd.onnx").write_bytes(data)
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                self.assertNotEqual(cli.from_onnx([str(folder / "odd.onnx"), str(folder / "out")], self.program), 0)
            self.assertIn("a step that is not known yet: Hardmax", said.getvalue())

    @unittest.skipUnless(os.environ.get("PLEXI_MODELS"), "set PLEXI_MODELS to a folder with rf-detr-nano.onnx and dfine_n_coco.onnx")
    def test_real_models(self):
        found = 0
        for name in ("rf-detr-nano.onnx", "dfine_n_coco.onnx"):
            path = Path(os.environ["PLEXI_MODELS"]).expanduser() / name
            if path.exists():
                found += 1
                self.same(path)
                self.same(path, "--as", "model")
        if not found:
            self.skipTest("no models in PLEXI_MODELS")


if __name__ == "__main__":
    unittest.main()
