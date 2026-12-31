"""A model of ONNX as an ordinary Plexi program: memory for every table, and a function with an `each` for every step.

    ./plexi from onnx model.onnx folder            folder/main.plexi, and folder/folded.f32 with numbers that were worked out here

It is not something that runs a graph. The program that comes out says it all, so the compiler sees the whole model: how big
everything is, who reads what, and in which order. The weights stay in the file of the model: the program reads them from there,
with `load w from "model.onnx" after` where they begin.

All sizes have to be known. What only depends on those, like Shape, Gather of a shape, Concat of it and the rest, is worked out
here, once, and does not come into the program. Every table in the program is floats: a whole number or a bool is a float that is whole.
"""
import math
import struct
import sys
from pathlib import Path

FLOAT, BYTE, INT32, INT64, BOOL, HALF, DOUBLE = 1, 2, 6, 7, 9, 10, 11
SMALL = 16                                  # a table that was worked out here, with so many numbers or fewer, is written in the program


# ---------------------------------------------------------------- protobuf

def varint(buf, at):
    out = shift = 0
    while True:
        b = buf[at]
        at += 1
        out |= (b & 127) << shift
        shift += 7
        if b < 128:
            return out, at


def fields(buf, start, end):
    """(field, kind, value, at): value is a number, or (from, to) for kind 2"""
    at = start
    while at < end:
        key, at = varint(buf, at)
        f, kind = key >> 3, key & 7
        if kind == 0:
            v, at = varint(buf, at)
        elif kind == 1:
            v = buf[at:at + 8]
            at += 8
        elif kind == 2:
            n, at = varint(buf, at)
            v = (at, at + n)
            at += n
        elif kind == 5:
            v = buf[at:at + 4]
            at += 4
        else:
            raise ValueError("this is not a file of ONNX")
        yield f, kind, v


def signed(n):
    return n - (1 << 64) if n >= 1 << 63 else n


def packed(buf, v, kind):
    """wholes behind each other, or one"""
    if kind == 0:
        return [signed(v)]
    out, at = [], v[0]
    while at < v[1]:
        n, at = varint(buf, at)
        out.append(signed(n))
    return out


def text(buf, v):
    return bytes(buf[v[0]:v[1]]).decode()


class Table:
    def __init__(self):
        self.name, self.kind, self.shape = "", FLOAT, []
        self.data = None                    # where its bytes are in the file, and how many
        self.values = None                  # or the numbers themselves, read here


def read_table(buf, start, end):
    t = Table()
    floats, wholes = [], []
    for f, kind, v in fields(buf, start, end):
        if f == 1:
            t.shape += packed(buf, v, kind)
        elif f == 2:
            t.kind = v
        elif f == 8:
            t.name = text(buf, v)
        elif f == 9:
            t.data = v
        elif f == 4:
            if kind == 2:
                floats += list(struct.unpack(f"<{(v[1] - v[0]) // 4}f", buf[v[0]:v[1]]))
            else:
                floats.append(struct.unpack("<f", v)[0])
        elif f in (5, 7):
            wholes += packed(buf, v, kind)
        elif f in (13, 14) and v:
            raise ValueError("the numbers of this model are in another file. Only models in one file work for now")
    if t.data is None:
        t.values = floats if t.kind in (FLOAT, HALF, DOUBLE) else wholes
    return t


def unpack(buf, t):
    """the numbers of a table, here"""
    if t.values is not None:
        return list(t.values)
    a, b = t.data
    raw = bytes(buf[a:b])
    n = (b - a)
    if t.kind == FLOAT:
        return list(struct.unpack(f"<{n // 4}f", raw))
    if t.kind == INT64:
        return list(struct.unpack(f"<{n // 8}q", raw))
    if t.kind == INT32:
        return list(struct.unpack(f"<{n // 4}i", raw))
    if t.kind in (BOOL, BYTE):
        return list(raw)
    if t.kind == DOUBLE:
        return list(struct.unpack(f"<{n // 8}d", raw))
    if t.kind == HALF:
        return list(struct.unpack(f"<{n // 2}e", raw))
    raise ValueError(f"numbers of kind {t.kind} are not known yet")


class Node:
    def __init__(self):
        self.op, self.name, self.ins, self.outs, self.settings = "", "", [], [], {}


def read_setting(buf, start, end):
    name, kind = "", 0
    f_, i_, s_, t_, floats, wholes = None, None, None, None, [], []
    for f, k, v in fields(buf, start, end):
        if f == 1:
            name = text(buf, v)
        elif f == 2:
            f_ = struct.unpack("<f", v)[0]
        elif f == 3:
            i_ = signed(v)
        elif f == 4:
            s_ = bytes(buf[v[0]:v[1]]).decode(errors="replace")
        elif f == 5:
            t_ = read_table(buf, *v)
        elif f == 7:
            if k == 2:
                floats += list(struct.unpack(f"<{(v[1] - v[0]) // 4}f", buf[v[0]:v[1]]))
            else:
                floats.append(struct.unpack("<f", v)[0])
        elif f == 8:
            wholes += packed(buf, v, k)
        elif f == 20:
            kind = v
    value = {1: f_, 2: i_, 3: s_, 4: t_, 6: floats, 7: wholes}.get(kind)
    return name, value


def read_model(path):
    buf = memoryview(Path(path).read_bytes())
    graph = None
    for f, k, v in fields(buf, 0, len(buf)):
        if f == 7:
            graph = v
    if graph is None:
        raise ValueError("this file has no graph in it")
    nodes, tables, ins, outs = [], {}, [], []
    for f, k, v in fields(buf, *graph):
        if f == 1:
            n = Node()
            for g, kk, w in fields(buf, *v):
                if g == 1:
                    n.ins.append(text(buf, w))
                elif g == 2:
                    n.outs.append(text(buf, w))
                elif g == 3:
                    n.name = text(buf, w)
                elif g == 4:
                    n.op = text(buf, w)
                elif g == 7 and w[1] > w[0]:
                    raise ValueError(f"a step of another domain: {text(buf, w)}")
                elif g == 5:
                    name, value = read_setting(buf, *w)
                    n.settings[name] = value
            nodes.append(n)
        elif f == 5:
            t = read_table(buf, *v)
            tables[t.name] = t
        elif f in (11, 12):
            name, shape, kind = "", [], FLOAT
            for g, kk, w in fields(buf, *v):
                if g == 1:
                    name = text(buf, w)
                elif g == 2:                                    # TypeProto
                    for h, _, x in fields(buf, *w):
                        if h == 1:                              # tensor
                            for i, _, y in fields(buf, *x):
                                if i == 1:
                                    kind = y
                                if i == 2:
                                    for j, _, z in fields(buf, *y):
                                        if j == 1:
                                            dim = None
                                            for q, _, d in fields(buf, *z):
                                                if q == 1:
                                                    dim = d
                                            shape.append(dim)
            (ins if f == 11 else outs).append((name, shape, kind))
    return buf, nodes, tables, ins, outs


# ---------------------------------------------------------------- tables with sizes, worked out here when that is possible

def product(xs):
    out = 1
    for x in xs:
        out *= x
    return out


def steps_of(shape):
    out, s = [], 1
    for d in reversed(shape):
        out.append(s)
        s *= d
    return out[::-1]


def broadcast(*shapes):
    rank = max(len(s) for s in shapes)
    out = []
    for k in range(rank):
        ds = [s[k - rank + len(s)] if k - rank + len(s) >= 0 else 1 for s in shapes]
        big = max(ds)
        if any(d not in (1, big) for d in ds):
            raise ValueError(f"these sizes do not fit together: {shapes}")
        out.append(big)
    return out


def index_of(n, shape):
    out = []
    for d in reversed(shape):
        out.append(n % d)
        n //= d
    return out[::-1]


def from_index(coords, shape):
    """the place in a table of `shape`, that may be smaller (broadcast)"""
    rank = len(coords)
    at, step = 0, 1
    for k in range(len(shape) - 1, -1, -1):
        c = coords[k - len(shape) + rank]
        if shape[k] != 1:
            at += c * step
        step *= shape[k]
    return at


class V:
    """A table while the model is read: its sizes, and its numbers if those are known here"""
    def __init__(self, shape, values=None, kind=FLOAT, memory=None, weight=None):
        self.shape = [int(d) for d in shape]
        self.values = values                # all numbers, if known here
        self.kind = kind
        self.memory = memory                # the name of its memory in the program
        self.weight = weight                # (place in the file, how many) for a table of the model
        self.used = False

    def size(self):
        return product(self.shape)


def axis_of(a, rank):
    return a + rank if a < 0 else a


def fold(op, s, xs, outs):
    """The step worked out here. xs are V's with values. Gives the list of V's that come out, or None if this does not know how"""
    vals = [x.values if x is not None else None for x in xs]
    shp = [x.shape if x is not None else None for x in xs]

    def elementwise(f, kind=None):
        shape = broadcast(*shp)
        out = []
        for n in range(product(shape)):
            c = index_of(n, shape)
            out.append(f(*[v[from_index(c, sh)] for v, sh in zip(vals, shp)]))
        return [V(shape, out, kind or xs[0].kind)]

    if op == "Identity":
        return [V(shp[0], vals[0], xs[0].kind)]
    if op == "Cast":
        to = s["to"]
        if to in (INT64, INT32):
            return [V(shp[0], [int(v) for v in vals[0]], to)]
        if to == BOOL:
            return [V(shp[0], [1 if v else 0 for v in vals[0]], to)]
        return [V(shp[0], [float(v) for v in vals[0]], FLOAT)]
    if op in ("Add", "Sub", "Mul", "Div", "Pow", "Equal", "Greater", "Less", "And", "Or", "Max", "Min", "GreaterOrEqual", "LessOrEqual", "Mod"):
        isint = xs[0].kind in (INT64, INT32)
        f = {"Add": lambda a, b: a + b, "Sub": lambda a, b: a - b, "Mul": lambda a, b: a * b,
             "Div": (lambda a, b: int(a / b)) if isint else (lambda a, b: a / b),
             "Pow": lambda a, b: a ** b, "Equal": lambda a, b: int(a == b), "Greater": lambda a, b: int(a > b),
             "Less": lambda a, b: int(a < b), "And": lambda a, b: int(bool(a) and bool(b)), "Or": lambda a, b: int(bool(a) or bool(b)),
             "Max": max, "Min": min, "GreaterOrEqual": lambda a, b: int(a >= b), "LessOrEqual": lambda a, b: int(a <= b),
             "Mod": lambda a, b: a % b}[op]
        kind = BOOL if op in ("Equal", "Greater", "Less", "And", "Or", "GreaterOrEqual", "LessOrEqual") else None
        return elementwise(f, kind)
    if op == "Where":
        shape = broadcast(*shp)
        out = []
        for n in range(product(shape)):
            c = index_of(n, shape)
            out.append(vals[1][from_index(c, shp[1])] if vals[0][from_index(c, shp[0])] else vals[2][from_index(c, shp[2])])
        return [V(shape, out, xs[1].kind)]
    if op in ("Not", "Sqrt", "Neg", "Abs", "Sin", "Cos", "Exp", "Log", "Floor", "Ceil", "Reciprocal", "Sigmoid", "Relu", "Erf", "Tanh"):
        f = {"Not": lambda a: int(not a), "Sqrt": math.sqrt, "Neg": lambda a: -a, "Abs": abs, "Sin": math.sin, "Cos": math.cos,
             "Exp": math.exp, "Log": math.log, "Floor": math.floor, "Ceil": math.ceil, "Reciprocal": lambda a: 1 / a,
             "Sigmoid": lambda a: 1 / (1 + math.exp(-a)), "Relu": lambda a: max(a, 0), "Erf": math.erf, "Tanh": math.tanh}[op]
        return [V(shp[0], [f(v) for v in vals[0]], BOOL if op == "Not" else xs[0].kind)]
    if op in ("Reshape", "Squeeze", "Unsqueeze", "Flatten"):
        return [V(outs[0].shape, vals[0], xs[0].kind)]
    if op == "Shape":
        return None                         # done in sizes()
    if op == "ConstantOfShape":
        t = s.get("value")
        v = unpack(None, t)[0] if t is not None and t.values is not None else (t and None)
        if t is not None and t.values is None:
            return None
        if t is None:
            v = 0.0
        shape = [int(d) for d in vals[0]]
        return [V(shape, [v] * product(shape), t.kind if t is not None else FLOAT)]
    if op == "Range":
        a, b, d = vals[0][0], vals[1][0], vals[2][0]
        n = max(int(math.ceil((b - a) / d)), 0)
        return [V([n], [a + k * d for k in range(n)], xs[0].kind)]
    if op in ("Transpose", "Slice", "Concat", "Gather", "Expand", "Tile", "Split", "GatherElements"):
        out = []
        for o in outs:
            out.append(V(o.shape, [0] * o.size(), xs[0].kind))
        moves(op, s, xs, outs, lambda k, n, src, at: out[k].values.__setitem__(n, vals[src][at]))
        return out
    if op in ("ReduceSum", "ReduceMax", "ReduceMin", "ReduceMean", "ReduceProd"):
        return None
    return None


def moves(op, s, xs, outs, put):
    """For steps that only move numbers: for each number that comes out, which one goes in. put(out k, place n, input, place)"""
    for k, o in enumerate(outs):
        for n in range(o.size()):
            src, at = source_of(op, s, xs, outs, k, index_of(n, o.shape))
            put(k, n, src, at)


def source_of(op, s, xs, outs, k, c):
    """(which input, place in it) for the number at coords c of output k"""
    x = xs[0]
    if op == "Transpose":
        perm = s.get("perm") or list(range(len(x.shape)))[::-1]
        ci = [0] * len(perm)
        for d, p in enumerate(perm):
            ci[p] = c[d]
        return 0, from_index(ci, x.shape)
    if op == "Slice":
        starts, step_of, _ = slice_of(s, xs)
        ci = [starts[d] + c[d] * step_of[d] for d in range(len(c))]
        return 0, from_index(ci, x.shape)
    if op == "Concat":
        axis = axis_of(s["axis"], len(outs[0].shape))
        at = c[axis]
        for i, y in enumerate(xs):
            if at < y.shape[axis]:
                ci = list(c)
                ci[axis] = at
                return i, from_index(ci, y.shape)
            at -= y.shape[axis]
    if op == "Gather":
        axis = axis_of(s.get("axis", 0), len(x.shape))
        idx = xs[1]
        r = len(idx.shape)
        which = int(idx.values[from_index(c[axis:axis + r], idx.shape)]) if r else int(idx.values[0])
        if which < 0:
            which += x.shape[axis]
        ci = c[:axis] + [which] + c[axis + r:]
        return 0, from_index(ci, x.shape)
    if op == "Expand":
        return 0, from_index(c, x.shape)
    if op == "Tile":
        ci = [c[d] % x.shape[d] for d in range(len(c))]
        return 0, from_index(ci, x.shape)
    if op == "Split":
        axis = axis_of(s.get("axis", 0), len(x.shape))
        before = sum(o.shape[axis] for o in outs[:k])
        ci = list(c)
        ci[axis] += before
        return 0, from_index(ci, x.shape)
    raise ValueError(op)


def slice_of(s, xs):
    x = xs[0]
    rank = len(x.shape)
    starts_in, ends_in = xs[1].values, xs[2].values
    axes = [axis_of(int(a), rank) for a in xs[3].values] if len(xs) > 3 and xs[3] is not None else list(range(len(starts_in)))
    steps = [int(a) for a in xs[4].values] if len(xs) > 4 and xs[4] is not None else [1] * len(starts_in)
    starts, step_of, sizes = [0] * rank, [1] * rank, list(x.shape)
    for a, b, e, st in zip(axes, starts_in, ends_in, steps):
        d = x.shape[a]
        b, e = int(b), int(e)
        if b < 0:
            b += d
        if e < 0:
            e += d
        if st > 0:
            b, e = min(max(b, 0), d), min(max(e, 0), d)
            n = max(0, (e - b + st - 1) // st)
        else:
            b, e = min(max(b, -1), d - 1), min(max(e, -1), d - 1)
            n = max(0, (b - e - st - 1) // (-st))
        starts[a], step_of[a], sizes[a] = b, st, n
    return starts, step_of, sizes


def sizes(op, s, xs):
    """the sizes of what comes out of a step"""
    x = xs[0]
    rank = len(x.shape) if x is not None else 0
    if op in ("Relu", "Sigmoid", "Sqrt", "Erf", "Exp", "Sin", "Cos", "Not", "Neg", "Abs", "Log", "Tanh", "Cast", "Identity",
              "Floor", "Ceil", "Reciprocal", "Softmax", "LayerNormalization", "Clip"):
        return [list(x.shape)]
    if op in ("Add", "Sub", "Mul", "Div", "Pow", "Equal", "Greater", "Less", "And", "Or", "Where", "Max", "Min", "GreaterOrEqual", "LessOrEqual", "Mod"):
        return [broadcast(*[y.shape for y in xs])]
    if op == "Shape":
        return [[rank]]
    if op == "Reshape":
        want = [int(d) for d in xs[1].values]
        out = [x.shape[k] if d == 0 and not s.get("allowzero") else d for k, d in enumerate(want)]
        if -1 in out:
            k = out.index(-1)
            out[k] = x.size() // product([d for d in out if d != -1])
        return [out]
    if op == "Squeeze":
        axes = [axis_of(int(a), rank) for a in (xs[1].values if len(xs) > 1 else s.get("axes", []))]
        if not axes:
            axes = [k for k, d in enumerate(x.shape) if d == 1]
        return [[d for k, d in enumerate(x.shape) if k not in axes]]
    if op == "Unsqueeze":
        axes = xs[1].values if len(xs) > 1 else s["axes"]
        out_rank = rank + len(axes)
        axes = sorted(axis_of(int(a), out_rank) for a in axes)
        out, it = [], iter(x.shape)
        for k in range(out_rank):
            out.append(1 if k in axes else next(it))
        return [out]
    if op == "Flatten":
        a = axis_of(s.get("axis", 1), rank)
        return [[product(x.shape[:a]), product(x.shape[a:])]]
    if op == "Transpose":
        perm = s.get("perm") or list(range(rank))[::-1]
        return [[x.shape[p] for p in perm]]
    if op == "Slice":
        return [slice_of(s, xs)[2]]
    if op == "Concat":
        a = axis_of(s["axis"], rank)
        out = list(x.shape)
        out[a] = sum(y.shape[a] for y in xs)
        return [out]
    if op == "Gather":
        a = axis_of(s.get("axis", 0), rank)
        return [x.shape[:a] + xs[1].shape + x.shape[a + 1:]]
    if op == "GatherElements":
        return [list(xs[1].shape)]
    if op == "Expand":
        return [broadcast(x.shape, [int(d) for d in xs[1].values])]
    if op == "Tile":
        return [[d * int(r) for d, r in zip(x.shape, xs[1].values)]]
    if op == "Split":
        a = axis_of(s.get("axis", 0), rank)
        parts = [int(p) for p in xs[1].values] if len(xs) > 1 and xs[1] is not None else s.get("split")
        if not parts:
            n = s.get("num_outputs")
            parts = [x.shape[a] // n] * n
        out = []
        for p in parts:
            sh = list(x.shape)
            sh[a] = p
            out.append(sh)
        return out
    if op == "ConstantOfShape":
        return [[int(d) for d in xs[0].values]]
    if op == "Range":
        a, b, d = xs[0].values[0], xs[1].values[0], xs[2].values[0]
        return [[max(int(math.ceil((b - a) / d)), 0)]]
    if op == "MatMul":
        a, b = x.shape, xs[1].shape
        if len(b) == 1:
            return [a[:-1]]
        if len(a) == 1:
            return [b[:-2] + b[-1:]]
        return [broadcast(a[:-2], b[:-2]) + [a[-2], b[-1]]]
    if op == "Gemm":
        a, b = x.shape, xs[1].shape
        m = a[1] if s.get("transA") else a[0]
        n = b[0] if s.get("transB") else b[1]
        return [[m, n]]
    if op == "Conv":
        w = xs[1].shape
        k = s.get("kernel_shape") or w[2:]
        st = s.get("strides") or [1] * len(k)
        di = s.get("dilations") or [1] * len(k)
        pads = s.get("pads") or [0] * (2 * len(k))
        if s.get("auto_pad", "NOTSET") not in ("NOTSET", None):
            raise ValueError("Conv with auto_pad is not known yet")
        out = [x.shape[0], w[0]]
        for d in range(len(k)):
            out.append((x.shape[2 + d] + pads[d] + pads[d + len(k)] - di[d] * (k[d] - 1) - 1) // st[d] + 1)
        return [out]
    if op in ("ReduceSum", "ReduceMax", "ReduceMin", "ReduceMean"):
        axes = xs[1].values if len(xs) > 1 and xs[1] is not None else s.get("axes")
        keep = s.get("keepdims", 1)
        axes = [axis_of(int(a), rank) for a in axes] if axes else list(range(rank))
        return [[1 if k in axes else d for k, d in enumerate(x.shape)] if keep else [d for k, d in enumerate(x.shape) if k not in axes]]
    if op == "TopK":
        a = axis_of(s.get("axis", -1), rank)
        out = list(x.shape)
        out[a] = int(xs[1].values[0])
        return [out, list(out)]
    if op == "GridSample":
        g = xs[1].shape
        return [[x.shape[0], x.shape[1], g[1], g[2]]]
    if op == "Pad":
        pads = [int(p) for p in (xs[1].values if len(xs) > 1 else s["pads"])]
        return [[d + pads[k] + pads[k + rank] for k, d in enumerate(x.shape)]]
    if op == "MaxPool":
        k = s["kernel_shape"]
        st = s.get("strides") or [1] * len(k)
        di = s.get("dilations") or [1] * len(k)
        pads = s.get("pads") or [0] * (2 * len(k))
        out = list(x.shape[:2])
        for d in range(len(k)):
            span = x.shape[2 + d] + pads[d] + pads[d + len(k)] - di[d] * (k[d] - 1) - 1
            out.append((-(-span // st[d]) if s.get("ceil_mode") else span // st[d]) + 1)
        return [out]
    if op == "Resize":
        if len(xs) > 3 and xs[3] is not None and xs[3].values:
            return [[int(d) for d in xs[3].values]]
        return [[int(math.floor(d * f)) for d, f in zip(x.shape, xs[2].values)]]
    raise ValueError(f"a step {op} is not known yet")


# ---------------------------------------------------------------- the program

def number(x):
    """a float as Plexi writes it: with a dot, without e"""
    x = struct.unpack("<f", struct.pack("<f", float(x)))[0]
    if x != x:
        raise ValueError("not a number in a table")
    if math.isinf(x):
        return "-biggest" if x < 0 else "biggest"
    r = repr(x)
    if "e" in r or "E" in r:
        from decimal import Decimal
        r = format(Decimal(r), "f")
    if "." not in r:
        r += ".0"
    if r.startswith("-"):
        return f"(0 - {r[1:]})"
    return r


HELPERS = """
constant biggest = 340000000000000000000000000000000000000.0

def most_of(float a, float b) -> float {
    out = a
    when b > a { out = b }
    return out
}
def least_of(float a, float b) -> float {
    out = a
    when b < a { out = b }
    return out
}
def whole_down(float x) -> float {
    out = as_float(as_int(x))
    when out > x { out = out - 1 }
    return out
}
def grown(float x) -> float { return numbers.grown(x) }
def toward_zero(float x) -> float { return as_float(as_int(x)) }
def is_not_zero(float x) -> float {
    out = 0.0
    when x != 0 { out = 1.0 }
    return out
}
def same_as(float a, float b) -> float {
    out = 0.0
    when a == b { out = 1.0 }
    return out
}
def above(float a, float b) -> float {
    out = 0.0
    when a > b { out = 1.0 }
    return out
}
def picked(float c, float a, float b) -> float {
    out = b
    when c != 0 { out = a }
    return out
}
def sigmoid(float x) -> float { return 1 / (1 + numbers.grown(0 - x)) }
// erf, to 1.2 in 10 million: Numerical Recipes, erfc by Chebyshev
def erf(float x) -> float {
    z = x
    when z < 0 { z = 0 - z }
    t = 1 / (1 + 0.5 * z)
    r = t * numbers.grown(0 - z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806 + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277)))))))))
    out = 1 - r
    when x < 0 { out = r - 1 }
    return out
}
// sine and cosine: first to between -pi/4 and pi/4, and which quarter
def wave(float x, int shift) -> float {
    q = whole_down(x / 1.5707963267948966 + 0.5)
    r = x - q * 1.5707963705062866 + q * 0.00000004371139000186
    k = rest(as_int(q) + shift, 4)
    when k < 0 { k = k + 4 }
    s = r * r
    sine = r * (1 + s * (-0.16666667 + s * (0.0083333333 + s * (-0.00019841270 + s * 0.0000027557319))))
    cosine = 1 + s * (-0.5 + s * (0.041666667 + s * (-0.0013888889 + s * 0.000024801587)))
    out = sine
    when k == 1 { out = cosine }
    when k == 2 { out = 0 - sine }
    when k == 3 { out = 0 - cosine }
    return out
}
def sine(float x) -> float { return wave(x, 0) }
def cosine(float x) -> float { return wave(x, 1) }
"""


class Program:
    def __init__(self, model_file):
        self.model_file = model_file
        self.memory = []                    # (name, size, why)
        self.loads = []                     # lines of start() before the steps
        self.funcs = []
        self.calls = []
        self.folded = []                    # floats for folded.f32
        self.names = 0
        self.timed = False
        self.gpu = False

    def new_memory(self, size, why):
        self.names += 1
        name = f"m{self.names}"
        self.memory.append((name, max(size, 1), why))
        return name

    def text(self, outs_files, part=False, inputs=(), renames=None):
        """part: a file of a program, with begin(), take_...(), and think(), instead of a whole program"""
        lines = ["// Made by ./plexi from onnx, from " + self.model_file + ". Make it again when the model changes",
                 "", "use numbers"] + (["use page"] if self.timed else []) + ["", "memory {"]
        for name, size, why in self.memory:
            lines.append(f"    {name} = {size} float" + (", on gpu" if self.gpu else "") + (f"           // {why}" if why else ""))
        lines.append("    folded = room for " + str(max(len(self.folded), 1)) + " float")
        lines.append("}")
        lines.append(HELPERS)
        lines += self.funcs
        begin = []
        if self.folded:
            begin.append('load folded from "folded.f32" after 0 otherwise { stop "folded.f32 is not there: make the program again" }')
        begin += self.loads
        if part:
            lines.append("// The weights from the file, and what does not change")
            lines.append("def begin() {")
            lines += ["    " + x for x in begin]
            lines.append("}")
            for name, mem in inputs:
                lines.append(f"// What goes in: {name}")
                lines.append(f"def take_{safe(name)}(many float given) {{ each {mem} as x at n {{ x = given.n }} }}")
            lines.append("// What the model does, one step after the other")
            lines.append("def think() {")
            lines += ["    " + x for x in self.calls]
            lines.append("}")
        else:
            lines.append("def start() {")
            lines += ["    " + x for x in begin]
            if self.timed:
                lines.append("    count round below 5 {")
                lines.append("        begins = page.milliseconds()")
                lines += ["        " + x for x in self.calls]
                lines.append("        page.whole(page.milliseconds() - begins, 0)")
                lines.append('        page.words(" ms")')
                lines.append("        page.next()")
                lines.append("    }")
                lines.append("    page.show()")
            else:
                lines += ["    " + x for x in self.calls]
            lines += ["    " + x for x in outs_files]
            lines.append("}")
        out = "\n".join(lines) + "\n"
        if renames:
            import re
            out = re.sub(r"\bm(\d+)\b", lambda m: renames.get(m.group(0), m.group(0)), out)
        return out


class Maker:
    def __init__(self, path, dump=False):
        self.path = path
        self.buf, self.nodes, self.tables, self.ins, self.outs = read_model(path)
        self.p = Program(Path(path).name)
        self.v = {}
        self.dump = dump
        self.dumped = []
        self.counts = {}
        self.input_names = []

    # a value as a memory in the program: tables of the model are read from its file, what was worked out here from folded.f32
    def memory_of(self, v):
        if v.memory is None:
            if v.weight is not None:
                v.memory = self.p.new_memory(v.size(), "")
                at, n = v.weight
                self.p.loads.append(f'load {v.memory} from "model.onnx" after {at} otherwise {{ stop "model.onnx is not there" }}')
            elif v.values is not None:
                v.memory = self.p.new_memory(v.size(), "worked out")
                first = len(self.p.folded)
                self.p.folded += [float(x) for x in v.values]
                self.p.funcs.append(f"def fill_{v.memory}() {{ each {v.memory} as x at n {{\n    k = n + {first}\n    x = folded.k\n}} }}")
                self.p.loads.append(f"fill_{v.memory}()")
            else:
                raise ValueError("a table without numbers")
        return v.memory

    def value(self, name):
        if name == "":
            return None
        if name in self.v:
            return self.v[name]
        raise ValueError(f"{name} is used before it is made")

    def make(self, part=False):
        self.part = part
        for name, t in self.tables.items():
            self.v[name] = self.table_value(t)
        for name, shape, kind in self.ins:
            if name in self.v:
                continue
            if any(d is None or d <= 0 for d in shape):
                raise ValueError(f"the size of {name} is not known: {shape}. Only models with sizes that are known work")
            v = V(shape, None, FLOAT)
            v.memory = self.p.new_memory(v.size(), f"in: {name}, {' x '.join(str(d) for d in shape)}")
            if not part:
                self.p.loads.append(f'load {v.memory} from "{name}.f32" after 0 otherwise {{ stop "{name}.f32 is not there" }}')
            self.v[name] = v
            self.input_names.append((name, v))
        for k, n in enumerate(self.nodes):
            self.counts[n.op] = self.counts.get(n.op, 0) + 1
            self.step(k, n)
        saves, renames = [], {}
        for name, shape, kind in self.outs:
            v = self.value(name)
            mem = self.memory_of(v)
            saves.append(f'save {mem} to "{name}.out" otherwise {{ stop "cannot write {name}.out" }}')
            if part and mem not in renames:
                renames[mem] = plexi_name(name)
        saves += self.dumped
        if part:
            for name, v in self.input_names:
                if v.memory not in renames:
                    renames[v.memory] = plexi_name(name, "in")
        return self.p.text(saves, part, [(n, v.memory) for n, v in self.input_names], renames)

    def table_value(self, t):
        shape = [int(d) for d in t.shape]
        size = product(shape)
        if t.kind == FLOAT and t.data is not None and size > SMALL:
            return V(shape, None, FLOAT, weight=(t.data[0], size))
        return V(shape, unpack(self.buf, t), t.kind)

    def step(self, k, n):
        op, s = n.op, n.settings
        if op == "Constant":
            if "value" in s:
                self.v[n.outs[0]] = self.table_value(s["value"])
            elif "value_float" in s:
                self.v[n.outs[0]] = V([], [s["value_float"]], FLOAT)
            elif "value_int" in s:
                self.v[n.outs[0]] = V([], [s["value_int"]], INT64)
            elif "value_ints" in s:
                self.v[n.outs[0]] = V([len(s["value_ints"])], list(s["value_ints"]), INT64)
            elif "value_floats" in s:
                self.v[n.outs[0]] = V([len(s["value_floats"])], list(s["value_floats"]), FLOAT)
            else:
                raise ValueError("a Constant that is not known yet")
            return
        xs = [self.value(i) for i in n.ins]
        if op == "Shape":
            x = xs[0]
            a, b = s.get("start", 0), s.get("end", len(x.shape))
            self.v[n.outs[0]] = V([len(x.shape[a:b])], list(x.shape[a:b]), INT64)
            return
        if op == "ConstantOfShape":
            t = s.get("value")
            v, kind = (unpack(self.buf, t)[0], t.kind) if t is not None else (0.0, FLOAT)
            shape = [int(d) for d in xs[0].values]
            self.v[n.outs[0]] = V(shape, [v] * product(shape), kind)
            return
        shapes = sizes(op, s, xs)
        outs = [V(sh) for sh in shapes]
        if all(x is None or x.values is not None for x in xs):
            folded = fold(op, s, xs, outs)
            if folded is not None:
                for name, v in zip(n.outs, folded):
                    self.v[name] = v
                return
        # it happens when the program runs
        for name, v in zip(n.outs, outs):
            self.v[name] = v
        self.emit(k, n, xs, outs)
        if self.dump:
            for name, v in zip(n.outs, outs):
                if v.memory is not None:
                    self.dumped.append(f'save {v.memory} to "dump/{k}_{safe(name)}.out" otherwise {{ }}')

    # ---------------------------------------------------------------- one step as Plexi

    def emit(self, k, n, xs, outs):
        op, s = n.op, n.settings
        o = outs[0]
        if op in ("Reshape", "Squeeze", "Unsqueeze", "Flatten", "Identity", "Cast"):
            to = s.get("to", FLOAT)
            if op != "Cast" or to in (FLOAT, DOUBLE, HALF) or xs[0].kind not in (FLOAT, HALF, DOUBLE):
                o.memory = self.memory_of(xs[0])        # the same numbers, other sizes: no copy
                o.kind = to if op == "Cast" else xs[0].kind
                return
            # a float that becomes a whole number, or a bool
            self.unary(k, o, xs[0], "is_not_zero(a)" if to == BOOL else "toward_zero(a)")
            o.kind = to
            return
        o.memory = self.p.new_memory(o.size(), f"{op} {n.name}"[:80])
        for extra in outs[1:]:
            extra.memory = self.p.new_memory(extra.size(), f"{op} {n.name}"[:80])
        f = f"step_{k}"
        body = getattr(self, "emit_" + op, None)
        if body is not None:
            code = body(n, s, xs, outs)
        elif op in UNARY:
            code = self.elementwise(o, xs, UNARY[op])
        elif op in BINARY:
            code = self.elementwise(o, xs, BINARY[op])
        elif op in ("Transpose", "Slice", "Concat", "Gather", "Expand", "Tile", "Split"):
            code = self.moved(op, s, xs, outs)
        else:
            raise ValueError(f"a step {op} is not known yet")
        self.p.funcs.append(f"def {f}() {{\n{without_unused(code)}\n}}")
        self.p.calls.append(f"{f}()")

    def unary(self, k, o, x, form):
        o.memory = self.p.new_memory(o.size(), "Cast")
        code = self.elementwise(o, [x], form)
        self.p.funcs.append(f"def step_{k}() {{\n{without_unused(code)}\n}}")
        self.p.calls.append(f"step_{k}()")

    def read(self, x, coords, shape, var):
        """lines that put the number of x at coords (names of variables, in the sizes `shape`) into var"""
        if x.values is not None and x.size() == 1:
            return [f"    {var} = {number(x.values[0])}"]
        mem = self.memory_of(x)
        if list(x.shape) == list(shape):
            return [f"    {var} = {mem}.n"]
        parts, step = [], 1
        rank = len(shape)
        for d in range(len(x.shape) - 1, -1, -1):
            if x.shape[d] != 1:
                c = coords[d - len(x.shape) + rank]
                parts.append(c if step == 1 else f"{c} * {step}")
            step *= x.shape[d]
        at = " + ".join(parts) if parts else "0"
        return [f"    at_{var} = {at}", f"    {var} = {mem}.at_{var}"]

    def coords(self, shape, prefix="c"):
        """lines that split n into one variable for each size"""
        lines, names = [], []
        rest_name = "n"
        for d in range(len(shape) - 1, -1, -1):
            name = f"{prefix}{d}"
            names.append(name)
            if d == 0:
                lines.append(f"    {name} = {rest_name}")
            else:
                lines.append(f"    {name} = rest({rest_name}, {shape[d]})")
                nxt = f"{prefix}r{d}"
                lines.append(f"    {nxt} = {rest_name} / {shape[d]}")
                rest_name = nxt
        return lines, names[::-1]

    def elementwise(self, o, xs, form):
        shape = o.shape
        needs = any(x.values is None or x.size() > 1 for x in xs if list(x.shape) != list(shape))
        lines = [f"each {o.memory} as x at n {{"]
        names = []
        if needs:
            cl, names = self.coords(shape)
            lines += cl
        letters = "abcd"
        for x, l in zip(xs, letters):
            lines += self.read(x, names, shape, l)
        expr = form.format(a="a", b="b", c="c")
        lines.append(f"    x = {expr}")
        lines.append("}")
        return "\n".join(lines)

    def moved(self, op, s, xs, outs):
        """each number that comes out is one that went in: the place it comes from, worked out from its coords"""
        code = []
        for k, o in enumerate(outs):
            lines = [f"each {o.memory} as x at n {{"]
            cl, names = self.coords(o.shape)
            lines += cl
            x = xs[0]
            if op == "Transpose":
                perm = s.get("perm") or list(range(len(x.shape)))[::-1]
                ci = [None] * len(perm)
                for d, p in enumerate(perm):
                    ci[p] = names[d]
                lines += self.at_coords(x, ci, "a")
            elif op == "Slice":
                starts, steps, _ = slice_of(s, xs)
                ci = []
                for d in range(len(x.shape)):
                    e = names[d]
                    if steps[d] != 1:
                        e = f"{e} * {steps[d]}" if steps[d] > 0 else f"0 - {e} * {-steps[d]}"
                    if starts[d]:
                        e = f"{starts[d]} + {e}"
                    ci.append(e)
                lines += self.at_coords(x, ci, "a")
            elif op == "Split":
                axis = axis_of(s.get("axis", 0), len(x.shape))
                before = sum(oo.shape[axis] for oo in outs[:k])
                ci = list(names)
                if before:
                    ci[axis] = f"{names[axis]} + {before}"
                lines += self.at_coords(x, ci, "a")
            elif op == "Expand":
                lines += self.read(x, names, o.shape, "a")
            elif op == "Tile":
                ci = [f"rest({names[d]}, {x.shape[d]})" for d in range(len(x.shape))]
                lines += self.at_coords(x, ci, "a")
            elif op == "Concat":
                axis = axis_of(s["axis"], len(o.shape))
                lines.append("    a = 0.0")
                first = 0
                parts = []
                for i, y in enumerate(xs):
                    ci = list(names)
                    ci[axis] = f"{names[axis]} - {first}" if first else names[axis]
                    inner = self.at_coords(y, ci, f"p{i}")
                    cond = f"{names[axis]} >= {first} and {names[axis]} < {first + y.shape[axis]}"
                    parts.append((cond, inner, f"p{i}"))
                    first += y.shape[axis]
                for cond, inner, var in parts:
                    lines.append(f"    when {cond} {{")
                    lines += ["    " + l for l in inner]
                    lines.append(f"        a = {var}")
                    lines.append("    }")
            elif op == "Gather":
                axis = axis_of(s.get("axis", 0), len(x.shape))
                idx = xs[1]
                r = len(idx.shape)
                if idx.values is not None and idx.size() == 1:
                    which = int(idx.values[0])
                    if which < 0:
                        which += x.shape[axis]
                    ci = names[:axis] + [str(which)] + names[axis + r:]
                    lines += self.at_coords(x, ci, "a")
                else:
                    inner_shape = idx.shape
                    sub = names[axis:axis + r]
                    lines += self.at_coords(idx, sub, "w", shape_of=inner_shape)
                    lines.append(f"    wi = as_int(w)")
                    lines.append(f"    when wi < 0 {{ wi = wi + {x.shape[axis]} }}")
                    ci = names[:axis] + ["wi"] + names[axis + r:]
                    lines += self.at_coords(x, ci, "a")
            lines.append("    x = a")
            lines.append("}")
            code.append("\n".join(lines))
        return "\n".join(code)

    def at_coords(self, x, ci, var, shape_of=None):
        """var = x at these coords, one for each of its sizes"""
        if x.values is not None and x.size() == 1:
            return [f"    {var} = {number(x.values[0])}"]
        mem = self.memory_of(x)
        parts, step = [], 1
        for d in range(len(x.shape) - 1, -1, -1):
            if x.shape[d] != 1:
                c = ci[d]
                parts.append(f"({c})" if step == 1 else f"({c}) * {step}")
            step *= x.shape[d]
        at = " + ".join(parts) if parts else "0"
        return [f"    at_{var} = {at}", f"    {var} = {mem}.at_{var}"]

    def emit_GatherElements(self, n, s, xs, outs):
        x, idx = xs[0], xs[1]
        o = outs[0]
        axis = axis_of(s.get("axis", 0), len(x.shape))
        lines = [f"each {o.memory} as x at n {{"]
        cl, names = self.coords(o.shape)
        lines += cl
        lines += self.read(idx, names, o.shape, "w")
        lines.append("    wi = as_int(w)")
        lines.append(f"    when wi < 0 {{ wi = wi + {x.shape[axis]} }}")
        ci = list(names)
        ci[axis] = "wi"
        lines += self.at_coords(x, ci, "a")
        lines.append("    x = a")
        lines.append("}")
        return "\n".join(lines)

    def emit_Where(self, n, s, xs, outs):
        return self.elementwise(outs[0], xs, "picked(a, b, c)")

    def emit_Clip(self, n, s, xs, outs):
        low = xs[1].values[0] if len(xs) > 1 and xs[1] is not None else s.get("min", -3.4e38)
        high = xs[2].values[0] if len(xs) > 2 and xs[2] is not None else s.get("max", 3.4e38)
        return self.elementwise(outs[0], xs[:1], f"most_of(least_of(a, {number(high)}), {number(low)})")

    def emit_MatMul(self, n, s, xs, outs):
        a, b = xs
        o = outs[0]
        A, B = list(a.shape), list(b.shape)
        if len(A) < 2 or len(B) < 2:
            raise ValueError("MatMul of a list is not known yet")
        M, K, N = A[-2], A[-1], B[-1]
        batch = o.shape[:-2]
        am, bm = self.memory_of(a), self.memory_of(b)
        lines = [f"each {o.memory} as x at n {{", f"    j = rest(n, {N})", f"    i = rest(n / {N}, {M})"]
        if batch:
            lines.append(f"    r = n / {N * M}")
            bl, bn = [], []
            rest_name = "r"
            for d in range(len(batch) - 1, -1, -1):
                name = f"b{d}"
                bn.append(name)
                if d == 0:
                    bl.append(f"    {name} = {rest_name}")
                else:
                    bl.append(f"    {name} = rest({rest_name}, {batch[d]})")
                    bl.append(f"    br{d} = {rest_name} / {batch[d]}")
                    rest_name = f"br{d}"
            bn = bn[::-1]
            lines += bl
            lines.append(f"    pa = {self.batch_at(A[:-2], bn, M * K)} + i * {K}")
            lines.append(f"    pb = {self.batch_at(B[:-2], bn, K * N)} + j")
        else:
            lines.append(f"    pa = i * {K}")
            lines.append(f"    pb = j")
        step_b = N
        if b.weight is not None and len(B) == 2:
            # a weight: turned once, when the program begins, so both go through memory in order
            bm = self.turned(b)
            lines[-1] = f"    pb = j * {K}"
            step_b = 1
        lines += ["    total = 0.0", f"    count k below {K} {{",
                  f"        total = total + {am}.pa * {bm}.pb", "        pa = pa + 1", f"        pb = pb + {step_b}", "    }", "    x = total", "}"]
        return "\n".join(lines)

    def turned(self, b):
        """a weight of K rows and N columns, as N rows of K"""
        if getattr(b, "turned", None) is None:
            K, N = b.shape
            src = self.memory_of(b)
            b.turned = self.p.new_memory(b.size(), "turned around")
            self.p.funcs.append(f"def turn_{b.turned}() {{ each {b.turned} as x at n {{\n    at = rest(n, {K}) * {N} + n / {K}\n    x = {src}.at\n}} }}")
            self.p.loads.append(f"turn_{b.turned}()")
        return b.turned

    def batch_at(self, shape, names, inner):
        parts, step = [], inner
        rank = len(names)
        for d in range(len(shape) - 1, -1, -1):
            if shape[d] != 1:
                parts.append(f"{names[d - len(shape) + rank]} * {step}")
            step *= shape[d]
        return " + ".join(parts) if parts else "0"

    def emit_Gemm(self, n, s, xs, outs):
        a, b = xs[0], xs[1]
        c = xs[2] if len(xs) > 2 else None
        o = outs[0]
        ta, tb = s.get("transA", 0), s.get("transB", 0)
        alpha, beta = s.get("alpha", 1.0), s.get("beta", 1.0)
        M, N = o.shape
        K = a.shape[0] if ta else a.shape[1]
        am, bm = self.memory_of(a), self.memory_of(b)
        lines = [f"each {o.memory} as x at n {{", f"    j = rest(n, {N})", f"    i = n / {N}",
                 f"    pa = {'i' if ta else f'i * {K}'}", f"    pb = {f'j * {K}' if tb else 'j'}", "    total = 0.0",
                 f"    count k below {K} {{", f"        total = total + {am}.pa * {bm}.pb",
                 f"        pa = pa + {M if ta else 1}", f"        pb = pb + {1 if tb else N}", "    }"]
        expr = "total" if alpha == 1 else f"total * {number(alpha)}"
        if c is not None:
            lines += self.read(c, ["i", "j"], o.shape, "cv")
            expr = f"{expr} + cv" if beta == 1 else f"{expr} + cv * {number(beta)}"
        lines += [f"    x = {expr}", "}"]
        return "\n".join(lines)

    def emit_Conv(self, n, s, xs, outs):
        x, w = xs[0], xs[1]
        bias = xs[2] if len(xs) > 2 else None
        o = outs[0]
        if len(x.shape) != 4:
            raise ValueError("only Conv of pictures (2 sizes) is known yet")
        g = s.get("group", 1)
        kh, kw = w.shape[2], w.shape[3]
        sh, sw = (s.get("strides") or [1, 1])
        dh, dw = (s.get("dilations") or [1, 1])
        pt, pl, pb_, pr = (s.get("pads") or [0, 0, 0, 0])
        C, H, W = x.shape[1], x.shape[2], x.shape[3]
        CO, OH, OW = o.shape[1], o.shape[2], o.shape[3]
        cin = C // g
        cout = CO // g
        xm, wm = self.memory_of(x), self.memory_of(w)
        lines = [f"each {o.memory} as x at n {{", f"    ox = rest(n, {OW})", f"    oy = rest(n / {OW}, {OH})",
                 f"    co = rest(n / {OW * OH}, {CO})", f"    bn = n / {OW * OH * CO}", f"    first = (co / {cout}) * {cin}",
                 "    total = 0.0", f"    count ci below {cin} {{",
                 f"        plane = (bn * {C} + first + ci) * {H * W}", f"        pw = (co * {cin} + ci) * {kh * kw}",
                 f"        count ky below {kh} {{", f"            iy = oy * {sh} - {pt} + ky * {dh}",
                 f"            count kx below {kw} {{", f"                ix = ox * {sw} - {pl} + kx * {dw}",
                 f"                when iy >= 0 and iy < {H} and ix >= 0 and ix < {W} {{",
                 f"                    pi = plane + iy * {W} + ix",
                 f"                    total = total + {xm}.pi * {wm}.pw",
                 "                }", "                pw = pw + 1", "            }", "        }", "    }"]
        if bias is not None:
            bm = self.memory_of(bias)
            lines.append(f"    x = total + {bm}.co")
        else:
            lines.append("    x = total")
        lines.append("}")
        return "\n".join(lines)

    def emit_LayerNormalization(self, n, s, xs, outs):
        x, scale = xs[0], xs[1]
        bias = xs[2] if len(xs) > 2 else None
        o = outs[0]
        axis = axis_of(s.get("axis", -1), len(x.shape))
        eps = s.get("epsilon", 1e-5)
        L = product(x.shape[axis:])
        rows = product(x.shape[:axis])
        xm = self.memory_of(x)
        mean = self.p.new_memory(rows, "middle of each row")
        spread = self.p.new_memory(rows, "1 / spread of each row")
        sm = self.memory_of(scale)
        lines = [f"each {mean} as x at r {{", "    total = 0.0", f"    count k below {L} {{",
                 f"        at = r * {L} + k", f"        total = total + {xm}.at", "    }", f"    x = total / {L}", "}",
                 f"each {spread} as x at r {{", "    total = 0.0", f"    count k below {L} {{",
                 f"        at = r * {L} + k", f"        d = {xm}.at - {mean}.r", "        total = total + d * d", "    }",
                 f"    x = 1 / root(total / {L} + {number(eps)})", "}",
                 f"each {o.memory} as x at n {{", f"    r = n / {L}", f"    k = rest(n, {L})",
                 f"    v = ({xm}.n - {mean}.r) * {spread}.r * {sm}.k"]
        if bias is not None:
            lines.append(f"    v = v + {self.memory_of(bias)}.k")
        lines += ["    x = v", "}"]
        return "\n".join(lines)

    def emit_Softmax(self, n, s, xs, outs):
        x, o = xs[0], outs[0]
        axis = axis_of(s.get("axis", -1), len(x.shape))
        L = x.shape[axis]
        inner = product(x.shape[axis + 1:])
        rows = x.size() // L
        xm = self.memory_of(x)
        top = self.p.new_memory(rows, "highest of each row")
        total = self.p.new_memory(rows, "sum of each row")
        # row r: outer = r / inner, i = rest(r, inner); its k-th number is at outer * L * inner + k * inner + i
        lines = [f"each {top} as x at r {{", f"    at = (r / {inner}) * {L * inner} + rest(r, {inner})", f"    best = {xm}.at",
                 f"    count k below {L} {{", f"        v = {xm}.at", "        when v > best { best = v }", f"        at = at + {inner}", "    }",
                 "    x = best", "}",
                 f"each {total} as x at r {{", f"    at = (r / {inner}) * {L * inner} + rest(r, {inner})", "    sum_here = 0.0",
                 f"    count k below {L} {{", f"        sum_here = sum_here + grown({xm}.at - {top}.r)", f"        at = at + {inner}", "    }",
                 "    x = sum_here", "}",
                 f"each {o.memory} as x at n {{", f"    r = (n / {L * inner}) * {inner} + rest(n, {inner})",
                 f"    x = grown({xm}.n - {top}.r) / {total}.r", "}"]
        return "\n".join(lines)

    def emit_reduce(self, n, s, xs, outs, how):
        x, o = xs[0], outs[0]
        rank = len(x.shape)
        axes = xs[1].values if len(xs) > 1 and xs[1] is not None else s.get("axes")
        axes = [axis_of(int(a), rank) for a in axes] if axes else list(range(rank))
        kept = [1 if d in axes else x.shape[d] for d in range(rank)]
        gone = [x.shape[d] for d in axes]
        xm = self.memory_of(x)
        lines = [f"each {o.memory} as x at n {{"]
        cl, names = self.coords(kept)
        lines += cl
        lines += [f"    first_at = {self.at_expr(x.shape, names, axes)}"]
        steps = steps_of(x.shape)
        lines.append("    total = 0.0" if how != "max" else f"    total = {xm}.first_at")
        lines.append(f"    count g below {product(gone)} {{")
        parts, left = [], "g"
        for i in range(len(axes) - 1, -1, -1):
            d = axes[i]
            if i == 0:
                parts.append(f"({left}) * {steps[d]}")
            else:
                parts.append(f"rest({left}, {gone[i]}) * {steps[d]}")
                left = f"{left} / {gone[i]}"
        lines.append(f"        at = first_at + {' + '.join(parts)}")
        if how == "max":
            lines.append(f"        when {xm}.at > total {{ total = {xm}.at }}")
        else:
            lines.append(f"        total = total + {xm}.at")
        lines.append("    }")
        lines.append(f"    x = total / {product(gone)}" if how == "mean" else "    x = total")
        lines.append("}")
        return "\n".join(lines)

    def at_expr(self, shape, names, skip):
        parts, step = [], 1
        for d in range(len(shape) - 1, -1, -1):
            if d not in skip and shape[d] != 1:
                parts.append(f"{names[d]} * {step}" if step != 1 else names[d])
            step *= shape[d]
        return " + ".join(parts) if parts else "0"

    def emit_ReduceSum(self, n, s, xs, outs):
        return self.emit_reduce(n, s, xs, outs, "sum")

    def emit_ReduceMean(self, n, s, xs, outs):
        return self.emit_reduce(n, s, xs, outs, "mean")

    def emit_ReduceMax(self, n, s, xs, outs):
        return self.emit_reduce(n, s, xs, outs, "max")

    def emit_TopK(self, n, s, xs, outs):
        # the k highest, highest first; with the same number the first place wins, as ONNX Runtime does
        x = xs[0]
        rank = len(x.shape)
        axis = axis_of(s.get("axis", -1), rank)
        if not s.get("largest", 1):
            raise ValueError("TopK of the smallest is not known yet")
        L, inner = x.shape[axis], product(x.shape[axis + 1:])
        K = outs[0].shape[axis]
        rows = x.size() // L
        xm = self.memory_of(x)
        taken = self.p.new_memory(x.size(), "taken by TopK")
        vm, im = outs[0].memory, outs[1].memory
        lines = [f"each {taken} as x {{ x = 0.0 }}",
                 f"count r below {rows} {{",
                 f"    first = (r / {inner}) * {L * inner} + rest(r, {inner})",
                 f"    count q below {K} {{",
                 "        best = -1",
                 "        best_v = 0.0",
                 "        at = first",
                 f"        count k below {L} {{",
                 f"            when {taken}.at == 0 and (best < 0 or {xm}.at > best_v) {{",
                 "                best = k",
                 f"                best_v = {xm}.at",
                 "            }",
                 f"            at = at + {inner}",
                 "        }",
                 f"        got = first + best * {inner}",
                 f"        {taken}.got = 1.0",
                 f"        put = (r / {inner}) * {K * inner} + q * {inner} + rest(r, {inner})",
                 f"        {vm}.put = best_v",
                 f"        {im}.put = as_float(best)",
                 "    }",
                 "}"]
        return "\n".join(lines)

    def emit_Pad(self, n, s, xs, outs):
        x, o = xs[0], outs[0]
        if (s.get("mode") or "constant") != "constant":
            raise ValueError("Pad is only known with constant")
        rank = len(x.shape)
        pads = [int(p) for p in (xs[1].values if len(xs) > 1 else s["pads"])]
        fill = xs[2].values[0] if len(xs) > 2 and xs[2] is not None else 0.0
        lines = [f"each {o.memory} as x at n {{"]
        cl, names = self.coords(o.shape)
        lines += cl
        ci, inside = [], []
        for d in range(rank):
            ci.append(f"{names[d]} - {pads[d]}" if pads[d] else names[d])
            if pads[d] or pads[d + rank]:
                inside.append(f"{names[d]} >= {pads[d]} and {names[d]} < {pads[d] + x.shape[d]}")
        lines.append(f"    a = {number(fill)}")
        cond = " and ".join(inside) if inside else "true"
        lines.append(f"    when {cond} {{")
        lines += ["    " + l for l in self.at_coords(x, ci, "p")]
        lines.append("        a = p")
        lines += ["    }", "    x = a", "}"]
        return "\n".join(lines)

    def emit_MaxPool(self, n, s, xs, outs):
        x, o = xs[0], outs[0]
        if len(x.shape) != 4:
            raise ValueError("only MaxPool of pictures is known yet")
        kh, kw = s["kernel_shape"]
        sh, sw = s.get("strides") or [1, 1]
        dh, dw = s.get("dilations") or [1, 1]
        pt, pl = (s.get("pads") or [0, 0, 0, 0])[:2]
        C, H, W = x.shape[1:]
        OH, OW = o.shape[2:]
        xm = self.memory_of(x)
        lines = [f"each {o.memory} as x at n {{", f"    ox = rest(n, {OW})", f"    oy = rest(n / {OW}, {OH})", f"    plane = (n / {OW * OH}) * {H * W}",
                 "    best = 0 - biggest", f"    count ky below {kh} {{", f"        iy = oy * {sh} - {pt} + ky * {dh}", f"        count kx below {kw} {{",
                 f"            ix = ox * {sw} - {pl} + kx * {dw}", f"            when iy >= 0 and iy < {H} and ix >= 0 and ix < {W} {{",
                 f"                at = plane + iy * {W} + ix", f"                when {xm}.at > best {{ best = {xm}.at }}", "            }", "        }", "    }",
                 "    x = best", "}"]
        return "\n".join(lines)

    def emit_Resize(self, n, s, xs, outs):
        x, o = xs[0], outs[0]
        if (s.get("mode") or "nearest") != "nearest" or (s.get("coordinate_transformation_mode") or "half_pixel") != "asymmetric" or (s.get("nearest_mode") or "round_prefer_floor") != "floor":
            raise ValueError("Resize is only known as nearest, asymmetric and floor for now")
        lines = [f"each {o.memory} as x at n {{"]
        cl, names = self.coords(o.shape)
        lines += cl
        ci = []
        for d in range(len(x.shape)):
            if o.shape[d] == x.shape[d]:
                ci.append(names[d])
            else:
                # floor(c * in / out), as whole numbers
                ci.append(f"{names[d]} * {x.shape[d]} / {o.shape[d]}")
        lines += self.at_coords(x, ci, "a")
        lines += ["    x = a", "}"]
        return "\n".join(lines)

    def emit_GridSample(self, n, s, xs, outs):
        x, grid, o = xs[0], xs[1], outs[0]
        if s.get("mode", "bilinear") not in ("bilinear", "linear") or s.get("padding_mode", "zeros") != "zeros":
            raise ValueError("GridSample is only known with bilinear and zeros")
        corners = s.get("align_corners", 0)
        N, C, H, W = x.shape
        OH, OW = o.shape[2], o.shape[3]
        xm, gm = self.memory_of(x), self.memory_of(grid)
        if corners:
            fx, fy = f"(gx + 1) * 0.5 * {W - 1}", f"(gy + 1) * 0.5 * {H - 1}"
        else:
            fx, fy = f"((gx + 1) * {W} - 1) * 0.5", f"((gy + 1) * {H} - 1) * 0.5"
        lines = [f"each {o.memory} as x at n {{", f"    ox = rest(n, {OW})", f"    oy = rest(n / {OW}, {OH})", f"    ch = rest(n / {OW * OH}, {C})",
                 f"    bn = n / {OW * OH * C}", f"    g = ((bn * {OH} + oy) * {OW} + ox) * 2", "    g1 = g + 1", f"    gx = {gm}.g", f"    gy = {gm}.g1",
                 f"    px = {fx}", f"    py = {fy}", "    x0 = whole_down(px)", "    y0 = whole_down(py)", "    wx = px - x0", "    wy = py - y0",
                 "    ix = as_int(x0)", "    iy = as_int(y0)", f"    plane = (bn * {C} + ch) * {H * W}", "    total = 0.0",
                 "    count dy below 2 {", "        count dx below 2 {", "            yy = iy + dy", "            xx = ix + dx",
                 f"            when yy >= 0 and yy < {H} and xx >= 0 and xx < {W} {{",
                 f"                at = plane + yy * {W} + xx",
                 "                fx_here = 1 - wx", "                when dx == 1 { fx_here = wx }",
                 "                fy_here = 1 - wy", "                when dy == 1 { fy_here = wy }",
                 f"                total = total + {xm}.at * fx_here * fy_here",
                 "            }", "        }", "    }", "    x = total", "}"]
        return "\n".join(lines)


UNARY = {"Relu": "most_of(a, 0.0)", "Sigmoid": "sigmoid(a)", "Sqrt": "root(a)", "Erf": "erf(a)", "Exp": "grown(a)",
         "Sin": "sine(a)", "Cos": "cosine(a)", "Neg": "0 - a", "Abs": "most_of(a, 0 - a)", "Log": "numbers.log(a)",
         "Reciprocal": "1 / a", "Floor": "whole_down(a)", "Not": "1 - a", "Tanh": "2 * sigmoid(2 * a) - 1"}
BINARY = {"Add": "a + b", "Sub": "a - b", "Mul": "a * b", "Div": "a / b", "Max": "most_of(a, b)", "Min": "least_of(a, b)",
          "Pow": "numbers.power(a, b)", "Equal": "same_as(a, b)", "Greater": "above(a, b)", "Less": "above(b, a)",
          "And": "a * b", "Or": "most_of(a, b)", "GreaterOrEqual": "1 - above(b, a)", "LessOrEqual": "1 - above(a, b)"}


WORDS = {"and", "or", "not", "where", "when", "otherwise", "return", "layout", "memory", "def", "constant", "choose", "true", "false",
         "int", "float", "bool", "byte", "short", "ushort", "text", "vec3", "vec4", "mat4", "double", "int64", "folded", "numbers", "page"}


# the names of variables in the steps, so memory cannot have them
LOCALS = set("x n a b c d k j i r v w p q g at pa pb total cv ox oy co bn first plane pw ky kx iy ix pi best sum_here wi g1 gx gy px py x0 y0 wx wy "
             "dy dx yy xx fx_here fy_here ch got put best_v first_at round begins given".split())


def plexi_name(name, why="out"):
    out = safe(name).lower()
    if not out or out[0].isdigit() or out in WORDS or (out[0] == "m" and out[1:].isdigit()) or out in LOCALS \
            or out.startswith(("at_", "c", "b")) and out[-1:].isdigit():
        out = f"{out}_{why}"
    return out


def without_unused(code):
    """coords that a step does not need: their lines go. Each `each` by itself"""
    blocks, now = [], []
    for line in code.split("\n"):
        if line.startswith("each ") and now:
            blocks.append(now)
            now = []
        now.append(line)
    blocks.append(now)
    return "\n".join(unused_gone(b) for b in blocks)


def unused_gone(lines):
    import re
    while True:
        gone = False
        for k, line in enumerate(lines):
            m = re.match(r"\s+([a-z][a-z0-9_]*) = ", line)
            if m and m.group(1) == "x":
                m = None
            if m:
                name = m.group(1)
                if not any(re.search(rf"\b{name}\b", other) for j, other in enumerate(lines) if j != k):
                    del lines[k]
                    gone = True
                    break
        if not gone:
            return "\n".join(lines)


def safe(name):
    return "".join(ch if ch.isalnum() else "_" for ch in name)[-60:]


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    model, folder = Path(argv[0]), Path(argv[1])
    dump = "--dump" in argv
    part = None
    if "--as" in argv:
        part = argv[argv.index("--as") + 1]
    m = Maker(model, dump=dump)
    m.p.timed = "--time" in argv and part is None
    m.p.gpu = "--gpu" in argv
    text = m.make(part is not None)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{part or 'main'}.plexi").write_text(text)
    (folder / "folded.f32").write_bytes(struct.pack(f"<{len(m.p.folded)}f", *m.p.folded))
    if dump:
        (folder / "dump").mkdir(exist_ok=True)
    steps = sum(1 for f in m.p.funcs if f.startswith("def step_"))
    numbers_in_memory = sum(size for _, size, _ in m.p.memory)
    print(f"{len(m.nodes)} steps in the model, {steps} in the program, {len(m.p.memory)} memories with {numbers_in_memory:,} floats, "
          f"{len(m.p.folded):,} numbers worked out here")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
