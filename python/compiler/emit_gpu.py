"""Step 4b: the same meaning, but as a kernel for the GPU. Only for memory that says `on gpu`.

A kernel is what happens to one row, and the GPU does all rows at once. That is what `each` and a change of a whole group
already mean, so there is nothing new to say in the source. The answer has the same bits as on the cores:

- Nothing is fused. x * y + z is rounded twice, like in C with -ffp-contract=off.
- Numbers closer to 0 than 1.2e-38 are 0. A GPU cannot do it another way, so then the cores do that too, see gpu.c.
- What can go wrong (an item that is not there, a promise) raises a flag, and nothing is changed. Then the cores do it
  again, and they tell what was wrong.

What a kernel cannot do gives a CannotGo with the reason. Then the cores do it, and report() tells why."""
import re

from . import matrix, meaning
from .surely import Surely
from .checker import TOUCHING, find_all
from .emit_c import MATRIX, NEAR, SUPPORT, FunctionEmitter, c_type, changed_fields, kept_type, part_of

PAGE = 16384            # a GPU shares whole pages with the processor
MOST_IN_HAND = 25       # it can hold on to 31 pieces of memory at once. If a kernel looks at more, it gets a list of where they are
MOST_MEMORIES = 200

# Names that mean something in the language of the GPU. Everything that comes from the source gets another name if it is one.
GPU_WORDS = re.compile(r"\b(alignas|and|array|as_type|bitand|bitor|catch|class|compl|const_cast|constant|constexpr|decltype|delete|device|"
                       r"explicit|export|false_type|fragment|friend|half|kernel|mesh|metal|mutable|namespace|new|noexcept|not|nullptr|object|"
                       r"operator|or|patch|private|protected|public|sampler|template|this|thread|threadgroup|throw|try|typeid|typename|uint|"
                       r"uchar|ushort|ulong|using|vec|vertex|virtual|visible|xor|bfloat|matrix|packed|"
                       r"(?:bool|char|short|int|long|uchar|ushort|uint|ulong|half|float|bfloat)[2-4](?:x[2-4])?)\b(?! const memory_)")

NO = {meaning.Add: "adds or tells something", meaning.AddText: "adds text", meaning.Load: "loads a file", meaning.Ahead: "loads a file", meaning.Landed: "loads a file", meaning.Save: "saves a file", meaning.Stop: "can stop the program",
      meaning.Outside: "calls C code", meaning.Text: "uses text", meaning.Part: "uses text", meaning.WholeGroup: "calls C code",
      meaning.InPairs: "goes through pairs", meaning.Remove: "removes something", meaning.Clear: "clears memory", meaning.DropLast: "takes the last one", meaning.Spill: "spills into other memory", meaning.Reset: "clears memory"}

HELPERS = r"""
static inline bool is_there_(int64_t index, int32_t count) { return index >= 0 && index < count; }
static inline bool is_inside_(int64_t at, int32_t size) { return at >= 0 && at < size; }
static inline int32_t checked_(int32_t index, int32_t count, thread const memory_ &m_)
{
    if (index < 0 || index >= count) {
        wrong_(m_);
        return 0;
    }
    return index;
}
static inline float luck_(int32_t a, int32_t b)
{
    uint32_t x = (uint32_t)a * 2654435761u ^ ((uint32_t)b + 2246822519u) * 3266489917u;
    x = (x ^ x >> 16) * 2246822507u;
    x = (x ^ x >> 13) * 3266489909u;
    x ^= x >> 16;
    return (float)(x >> 8) * 0x1p-24f;
}
static inline float root_(float x) { return metal::precise::sqrt(x); }
static inline float as_float_(int32_t x) { return (float)x; }
static inline int32_t as_bits_(float x) { return as_type<int32_t>(x); }
static inline float from_bits_(int32_t bits) { return as_type<float>(bits); }
static inline int32_t byte_as_int_(uint8_t x) { return x; }
static inline int32_t bool_as_int_(bool x) { return x ? 1 : 0; }
static inline bool has_(int32_t a, int32_t b) { return (a & b) == b; }
static inline int32_t with_(int32_t a, int32_t b) { return a | b; }
static inline int32_t without_(int32_t a, int32_t b) { return a & ~b; }
static inline int32_t both_bits_(int32_t a, int32_t b) { return a & b; }
static inline int32_t different_bits_(int32_t a, int32_t b) { return a ^ b; }
/* Up if by is more than 0, down if it is less. What falls off is gone, and zeros come in. */
static inline int32_t shifted_(int32_t a, int32_t by)
{
    return by > 31 || by < -31 ? 0 : (int32_t)(by < 0 ? (uint32_t)a >> -by : (uint32_t)a << by);
}
static inline int32_t bit_(int32_t which) { return which < 0 ? 0 : shifted_(1, which); }
static inline uint8_t as_byte_(int32_t x) { return x < 0 ? 0 : x > 255 ? 255 : (uint8_t)x; }
static inline int32_t as_int_(float x)
{
    return x >= 2147483648.0f ? 2147483647 : x <= -2147483648.0f ? (-2147483647 - 1) : x == x ? (int32_t)x : 0;
}
static inline int32_t plus_(int32_t a, int32_t b) { return (int32_t)((uint32_t)a + (uint32_t)b); }      /* these go round, */
static inline int32_t minus_(int32_t a, int32_t b) { return (int32_t)((uint32_t)a - (uint32_t)b); }     /* like on the cores */
static inline int32_t times_(int32_t a, int32_t b) { return (int32_t)((uint32_t)a * (uint32_t)b); }
static inline int32_t rest_(int32_t a, int32_t b, thread const memory_ &m_)
{
    if (b == 0) {
        wrong_(m_);
        return 0;
    }
    int32_t rest = b == -1 ? 0 : a % b;
    return rest != 0 && (rest ^ b) < 0 ? rest + b : rest;
}
static inline int32_t divided_(int32_t a, int32_t b, thread const memory_ &m_)
{
    if (b == 0) {
        wrong_(m_);
        return 0;
    }
    if (b == -1) {
        return minus_(0, a);
    }
    int32_t rest = a % b;
    return a / b - (rest != 0 && (rest ^ b) < 0);
}
"""


PARTS = {"vec3_part", "vec4_part"}
VEC3_PART = """
static inline float vec3_part_(vec3 v, int32_t at, thread const memory_ &m_)
{
    if (at < 0 || at > 2) {
        wrong_(m_);
    }
    return at == 0 ? v.x : at == 1 ? v.y : v.z;
}
"""
VEC4_PART = """
static inline float vec4_part_(vec4 v, int32_t at, thread const memory_ &m_)
{
    if (at < 0 || at > 3) {
        wrong_(m_);
    }
    return at == 0 ? v.x : at == 1 ? v.y : at == 2 ? v.z : v.w;
}
"""


class CannotGo(Exception):
    pass


def renamer(layouts):
    """Gives a function that changes names of the source that the GPU knows as something else. Layouts always get another name."""
    mine = re.compile(rf"\b({'|'.join(name for name in layouts if name not in matrix.LAYOUTS and name != 'vec3') or 'x^'})\b")
    return lambda text: mine.sub(r"\1_of_mine_", GPU_WORDS.sub(r"\1_of_mine_", text))


def near_for_gpu():
    """The part of near.c that looks. A pointer has to say here what kind of memory it points at. Making the notes is for the cores."""
    walk = NEAR[NEAR.index("typedef struct {\n    const near_by_ *near;"):NEAR.index("/* Sorts rows by a number")]
    look = NEAR[NEAR.index("/* kind is NULL if any will do. */"):]
    text = walk + look
    for old, new in (("const int32_t *rows", "device const int32_t *rows"), ("const near_by_ *near", "thread const near_by_ *near"),
                     ("near_walk_ *walk", "thread near_walk_ *walk"), ("const int32_t *kind,", "thread const int32_t *kind,"),
                     ("MAYBE static", "static"), ("NULL", "nullptr")):
        text = text.replace(old, new)
    text = text.replace("near_walk_ walk = {.near = near, .end = count, .count = count, .limit = limit};",
                        "near_walk_ walk = {};\n    walk.near = near;\n    walk.end = walk.count = count;\n    walk.limit = limit;")
    return """
enum { KINDS_ = 64, SHORT_LIST_ = 100, MOST_ACROSS_ = 256 };
typedef struct {
    bool flat;
    int32_t across, down;
    float left, top, size;
    device const int32_t *cells, *in_cells, *in_kinds;
    constant int32_t *kinds;
} near_by_;
""" + text


class Row(FunctionEmitter):
    """Writes the same C as for the cores, except where the GPU needs to hear it another way."""

    def __init__(self, gpu, function):
        super().__init__(gpu.emitter, function)
        self.gpu = gpu
        self.wanted = []            # (name, type, value): the same for each row, so the cores work it out before

    def lined(self, text):
        return text

    def value(self, node, inside_loop=False):
        if isinstance(node, tuple(NO)):
            raise CannotGo(NO[type(node)])
        if getattr(node, "type", None) == "double":
            raise CannotGo("works with doubles, and a GPU of Apple has none")
        if getattr(node, "type", None) == "int64":
            raise CannotGo("works with an int64, and those stay on the cores for now")
        if inside_loop and node.group is None and not isinstance(node, (meaning.Const, meaning.Local)):
            name = f"same{len(self.wanted)}_"
            self.wanted.append((name, c_type(node.type), node))
            return name
        return super().value(node, inside_loop)

    def way_out(self):
        raise CannotGo("leaves a loop from inside a find")

    def any_statement(self, node):
        if isinstance(node, tuple(NO)):
            raise CannotGo(NO[type(node)])
        if isinstance(node, meaning.Each) or isinstance(node, meaning.SetPlace):
            raise CannotGo("changes other memory inside")
        if isinstance(node, meaning.InOrder) and node.nearest:
            raise CannotGo("puts things in order")
        if isinstance(node, meaning.InOrder) and any(not other.is_sure for other in node.others):
            raise CannotGo("goes through two lists that may not be equally long")
        if isinstance(node, (meaning.InOrder, meaning.Find)):
            self.gpu.uses(node.memory)
            for other in getattr(node, "others", []):
                self.gpu.uses(other.memory)
        super().any_statement(node)

    def check(self, promises):
        for promise in promises:
            if promise.value.group:
                raise CannotGo("has a promise about a whole group")
            self.write(f"if (PLEXI_CHECKS && !({self.condition(promise.value)})) wrong_(m_);")

    def checks(self):
        raise NotImplementedError

    def named_loop(self, node, row):
        same, _ = self.same_name(node, node.memory, row)        # the notes that find names are only for the cores
        return self.loop(node.memory, row), same

    def walk(self, node, here, limit):
        name, walk, wanted = node.memory, self.temp(), "NOTHING_"
        self.gpu.near.add(name)
        if node.nearest.kind is not None:
            wanted = self.temp()
            self.write(f"const int32_t {wanted} = {self.value(node.nearest.kind)};")
            wanted = f"&{wanted}"
        self.write(f"near_walk_ {walk} = near_begin_(m_.{name}_by_, {name}_filled_, {here}, {wanted}, {limit});")
        return walk

    def where(self, name, number):
        return "m_"

    def count_up(self, node):
        if not node.is_below or Surely(node, self.value).look():           # the last one can be the biggest int there is
            super().count_up(node)
            return
        end = self.temp()
        self.known[node.name] = "int32_t"
        self.write("{", f"    const int32_t {end} = {self.value(node.last)};",
                   f"    for (int32_t {node.name} = {self.value(node.first)}; {node.name} < {end}; {node.name}++) {{")
        self.depth += 1
        self.block(node.body)
        self.depth -= 1
        self.write("    }", "}")
        del self.known[node.name]

    def value_place(self, node, inside_loop):
        self.gpu.uses(node.memory)
        if node.group is None and not node.fields and id(node) not in self.sure:
            return f"get_{node.memory}_({self.index(node)}, m_)"
        return super().value_place(node, inside_loop)

    def value_count(self, node, _):
        self.gpu.uses(node.memory)
        return f"{node.memory}_filled_"

    def value_call(self, node, inside_loop):
        self.gpu.needs(node.name)
        args = ", ".join([self.value(a, inside_loop) for a in node.args] + ["m_"])
        return f"{self.emitter.name}_{node.name}({args})"

    def value_basic(self, node, inside_loop):
        if node.name.startswith("within:"):
            return f"checked_({self.value(node.args[0], inside_loop)}, {self.value(node.args[1], inside_loop)}, m_)"
        if node.name in matrix.PARTS and node.name not in PARTS:
            raise CannotGo("asks for a part of a vector or matrix by number")
        args = [self.value(a, inside_loop) for a in node.args] + ["m_"] * (node.name in {"divided", "rest"} | PARTS)
        return f"{node.name}_({', '.join(args)})"

    def value_sum(self, node, inside_loop):
        if node.value.group and str(node.value.group).startswith(TOUCHING):
            raise CannotGo("adds up what touches")
        if node.type == "int":
            raise CannotGo("adds up a whole group of ints")
        self.gpu.uses(node.value.group)
        return super().value_sum(node, inside_loop)

    def value_unary(self, node, inside_loop):
        if node.op != "not" and node.type == "int":
            return f"minus_(0, {self.value(node.value, inside_loop)})"
        return super().value_unary(node, inside_loop)

    def value_binary(self, node, inside_loop):
        if node.type == "int" and node.op in ("+", "-", "*") and node.left.type == "int":
            name = {"+": "plus_", "-": "minus_", "*": "times_"}[node.op]
            return f"{name}({self.value(node.left, inside_loop)}, {self.value(node.right, inside_loop)})"
        return super().value_binary(node, inside_loop)

    def whole(self):
        """This function, and it gets to see the memory."""
        function, name = self.function, f"{self.emitter.name}_{self.function.name}"
        for statement in function.body:
            self.statement(statement)
        params = [f"{c_type(p.type)} {p.name}" for p in function.params]
        head = lambda what: f"static {c_type(function.returns)} {what}({', '.join(params + ['thread const memory_ &m_'])})"
        body, self.out = self.out, []
        if not function.promises:
            return [head(name) + ";"], [head(name), "{", *["    " + line for line in body], "}", ""]
        self.check([p for p in function.promises if p.is_expected])
        for before in function.before:
            self.statement(before)
        args = ", ".join([p.name for p in function.params] + ["m_"])
        self.write(f"{f'{c_type(function.returns)} result = ' if function.returns else ''}{name}_does_({args});")
        self.check([p for p in function.promises if not p.is_expected])
        self.write(*["return result;"] * bool(function.returns))
        return [head(name) + ";"], [head(name + "_does_"), "{", *["    " + line for line in body], "}", "",
                                    head(name), "{", *["    " + line for line in self.out], "}", ""]


class Kernels:
    """All kernels of one program. The emitter for C asks for them, and puts the text of them in the program."""

    def __init__(self, emitter):
        self.emitter = emitter
        self.memories, self.near, self.functions = {}, set(), {}        # of all kernels together
        self.begins = set()             # (file, line) of the first statement of each trip
        self.kernels, self.goes, self.stays = [], [], []                # stays: (file, line, why)
        self.using, self.made = set(), 0
        self.renamed = renamer(emitter.module.layouts)

    # What a kernel turns out to need

    def uses(self, memory):
        self.memories[memory] = True
        self.using.add(memory)

    def needs(self, name):
        if name not in self.functions:
            self.functions[name] = None
            outer, self.using = self.using, set()
            row = Row(self, self.emitter.functions[name])
            head, body = row.whole()
            self.functions[name] = head, body, self.using
            self.using = outer
        self.using |= self.functions[name][2]

    def keep(self):
        return dict(self.memories), set(self.near), dict(self.functions), len(self.kernels), len(self.goes)

    def back_to(self, kept):
        self.memories, self.near, self.functions = kept[:3]
        del self.kernels[kept[3]:], self.goes[kept[4]:]

    def try_kernel(self, function, node, known):
        """A Kernel, or None if the cores have to do this."""
        kept = self.keep()
        line = getattr(node, "line", 0) or getattr(getattr(node, "target", None), "line", 0) or function.line
        try:
            self.using = set()
            kernel = Kernel(self, function, node, known)
            if len(kernel.memories) + 2 * len(kernel.near) > MOST_MEMORIES:
                raise CannotGo("looks at too many different memories")
        except CannotGo as why:
            self.back_to(kept)
            self.stays.append((function.file, line, str(why)))
            return None
        self.goes.append((function.file, line))
        self.kernels.append(kernel)
        return kernel

    # The text

    def layouts(self):
        """Every layout, but not those with a double inside: Metal has no doubles, and does not build at all if it sees one. No kernel uses them (see CannotGo)"""
        layouts = self.emitter.module.layouts

        def has_double(name, seen=()):
            return any(f.type == "double" or (f.type in layouts and f.type not in seen and has_double(f.type, (*seen, name))) for f in layouts.get(name, ()))
        return [f"typedef struct {{ {' '.join(f'{kept_type(f.type)} {f.name};' for f in fields)} }} {name};"
                for name, fields in layouts.items() if not has_double(name)]

    def shape(self, name):
        """What this memory looks like. The same as in C, see Emitter.group."""
        group = self.emitter.module.groups[name]
        kind, count = kept_type(group.type), group.count or 1
        if self.emitter.by_field(name):
            return " ".join(f"{kept_type(f.type)} {f.name}[{count}];" for f in self.emitter.module.layouts[group.type])
        return f"{kind} items_[{count}];"

    def source(self):
        """The code for the GPU. Names of the source that it knows as something else are changed here, and nobody else sees that."""
        renamed = self.renamed
        emitter, groups = self.emitter, list(self.memories)
        mine = self.layouts() + [f"struct {name}_shape_ {{ {self.shape(name)} }};" for name in groups]
        memory = ["struct memory_ {", *[f"    device {name}_shape_ *{name}_at_;\n    int32_t {name}_count_;" for name in groups],
                  *[f"    thread const near_by_ *{name}_by_;" for name in sorted(self.near)], "    device metal::atomic_uint *wrong_;", "    uint number_;", "};",
                  "static inline void wrong_(thread const memory_ &m_) { metal::atomic_store_explicit(m_.wrong_, m_.number_, metal::memory_order_relaxed); }"]
        for name in groups:
            memory += [f"#define {name}_items_ (*m_.{name}_at_){'' if emitter.by_field(name) else '.items_'}", f"#define {name}_filled_ m_.{name}_count_"]
        vectors = [line.replace("MAYBE ", "") for line in SUPPORT.splitlines() if line.startswith("MAYBE static inline vec3 vec3_")]
        if any(name in emitter.module.layouts for name in ("vec4", "mat4")):
            vectors += MATRIX[:MATRIX.index("/* m.i, m.i.j")].replace("MAYBE ", "").splitlines()
        getters = [f"static inline {kept_type(emitter.module.groups[name].type)} get_{name}_(int32_t row_, thread const memory_ &m_) "
                   f"{{ return {emitter.whole_item(name, 'row_')}; }}" for name in groups]
        ready = [f for f in self.functions.values() if f]
        heads, bodies = [line for f in ready for line in f[0]], [line for f in ready for line in f[1]]
        # These two pragmas are the same bits. -DPLEXI_GPU_FAST=1 (host/gpu.m) turns them into comments when the library is built.
        return "\n".join(["#include <metal_stdlib>", "#pragma METAL fp math_mode(safe)", "#pragma METAL fp contract(off)",
                          "#define MAYBE __attribute__((unused))", "#define __builtin_inff() INFINITY", "#define NOTHING_ nullptr",
                          *map(renamed, mine + vectors), *[near_for_gpu()] * bool(self.near), *memory, HELPERS, VEC3_PART, VEC4_PART if "vec4" in emitter.module.layouts else "",
                          *map(renamed, getters + heads + bodies), *[line for k in self.kernels for line in k.lines()]])


class Kernel:
    def __init__(self, gpu, function, node, known):
        self.gpu, self.emitter = gpu, gpu.emitter
        self.is_each = isinstance(node, meaning.Each)
        self.memory = node.memory if self.is_each else node.target.memory
        self.name = f"{function.name}_gpu{gpu.made}_"
        gpu.made += 1
        gpu.uses(self.memory)
        row = Row(gpu, function)
        row.known = dict(known)
        row.depth = 1
        reached = list(self.emitter.reached([node.where, node.body] if self.is_each else [node.where, node.value]))
        looks = any(isinstance(n, (meaning.InOrder, meaning.Find, meaning.Sum)) or (isinstance(n, meaning.Place) and n.group is None)
                    for n in reached if getattr(n, "memory", getattr(getattr(n, "value", None), "group", None)) == self.memory)
        self.at = node.place or "row_" if self.is_each else "row_"
        store = self.each(row, node) if self.is_each else self.change(row, node)
        self.memories = [name for name in gpu.memories if name in gpu.using]
        self.near = [name for name in sorted(gpu.near) if name in gpu.using]
        self.is_listed = len(self.memories) + 2 * len(self.near) > MOST_IN_HAND
        self.wanted = row.wanted
        text = "\n".join(row.out + store)
        everything = text + "\n".join("\n".join(f[1]) for f in gpu.functions.values() if f)
        # What can go wrong, or can take very long, never writes in the memory itself. So if it does, nothing has happened.
        self.can_fail = can_fail = bool(re.search(r"\b(checked_|divided_|rest_|vec3_part_|vec4_part_|wrong_|near_begin_|while|for)\b", everything))
        # But if nobody looks at what was there before, then the cores can do it all again over what is half done, and it is the same.
        self.can_again = self.is_each and not looks and not any(isinstance(n, meaning.Local) and n.name == node.item for n in find_all([node.where, node.body], object))
        self.is_apart = looks or can_fail and not self.can_again
        self.scans = [n.memory for n in reached if isinstance(n, (meaning.InOrder, meaning.Find)) and not
                      (isinstance(n, meaning.Find) and self.emitter.uses_near(n))]
        made = {name for name, _, _ in row.wanted}
        self.given = [(v, known[v]) for v in known if re.search(rf"(?<![\w.]){v}(?!\w)", text) and v not in (self.at, getattr(node, "item", None))]
        self.given += [(name, kind) for name, kind, _ in row.wanted if name in made]
        self.body, self.store, self.node = row.out, store, node
        self.is_part = any(row.limits(node))
        self.given += [("first_", "int32_t")] * self.is_part

    def each(self, row, node):
        """The item is worked out, and written back when all is well. Returns how to keep it apart."""
        if any(not other.is_sure for other in node.others):
            raise CannotGo("goes through two lists that may not be equally long")
        fields = changed_fields(node)
        if not fields:
            raise CannotGo("changes nothing")
        for other in node.others:
            self.gpu.uses(other.memory)
        types = {"": kept_type(node.type)} | {f.name: kept_type(f.type) for f in self.emitter.module.layouts.get(node.type, [])}
        self.fields = [(f or "all_", types[f]) for f in fields]
        row.known |= {self.at: "int32_t", node.item: c_type(node.type)}
        row.write(f"MAYBE {c_type(node.type)} {node.item} = {self.emitter.whole_item(self.memory, self.at)};",
                  *[line.strip() for line in row.others(node, self.at)])
        row.write(f"if ({row.condition(node.where)}) {{" if node.where else "{")
        row.block(node.body)
        row.write("}")
        self.back = [f"{self.emitter.location(self.memory, self.at, [f] * bool(f))} = new_[{self.at}].{f or 'all_'};" for f in fields]
        self.direct = [f"{self.emitter.location(self.memory, self.at, [f] * bool(f))} = {part_of(node.item, f)};" for f in fields]
        return [f"new_[{self.at}].{f or 'all_'} = {part_of(node.item, f)};" for f in fields]

    def change(self, row, node):
        if node.names:
            raise CannotGo("is about one name")
        if any(isinstance(n, meaning.Sum) for n in find_all([node.value, node.where], object)):
            raise CannotGo("adds up a group for each item")
        kind = c_type(node.target.type)
        value = row.value(node.value, inside_loop=True)
        question = row.condition(node.where, inside_loop=True) if node.where else "true"
        self.fields = [("value_", kept_type(node.target.type)), ("is_", "int32_t")]
        row.write(f"const bool is_ = {question};", f"const {kind} value_ = is_ ? {value} : ({kind}){{}};" if kind in self.emitter.module.layouts
                  else f"const {kind} value_ = is_ ? {value} : ({kind})0;")
        if node.target.fields:
            write = lambda what: [f"{self.emitter.location(self.memory, 'row_', node.target.fields)} = {what};"]
        else:
            write = lambda what: self.emitter.write_item(self.memory, "row_", what)
        self.back = [f"if (new_[row_].is_) {{ {' '.join(write('new_[row_].value_'))} }}"]
        self.direct = [f"if (is_) {{ {' '.join(write('value_'))} }}"]
        return ["new_[row_].value_ = value_;", "new_[row_].is_ = is_;"]

    # What is the same in C and here

    def given_struct(self, kind="struct"):
        parts = [f"{t} {v};" for v, t in self.given] + [f"int32_t {name}_count_;" for name in self.memories]
        parts += [f"int32_t {n}_flat_, {n}_across_, {n}_down_, {n}_begin_; float {n}_left_, {n}_top_, {n}_size_; int32_t {n}_kinds_[65];" for n in self.near]
        return f"{{ {' '.join(parts)} }}"

    def lines(self):
        """The one or two kernels. The second puts what is new in its place, but only if nothing went wrong for any row."""
        places = [f"device {name}_shape_ *{name}_at_" for name in self.memories] + [f"device const int32_t *{name}_notes_" for name in self.near]
        listed = [f"struct {self.name}places_ {{ {' '.join(f'{one};' for one in places)} }};"] if self.is_listed else []
        found = "places_." if self.is_listed else ""
        places = [f"constant {self.name}places_ &places_ [[buffer(2)]]"] if self.is_listed else [f"{one} [[buffer({i + 2})]]" for i, one in enumerate(places)]
        renamed = self.gpu.renamed
        stop = "    if (metal::atomic_load_explicit(wrong_at_, metal::memory_order_relaxed) != 0) return;"      # also from an earlier kernel
        begin = ["    memory_ m_ = {};", *[f"    m_.{name}_at_ = {found}{name}_at_;\n    m_.{name}_count_ = given_.{name}_count_;" for name in self.memories],
                 "    m_.wrong_ = wrong_at_;\n    m_.number_ = number_at_;"]
        for name in self.near:
            room = self.emitter.module.groups[name].count
            begin += [f"    near_by_ {name}_near_here_ = {{ given_.{name}_flat_ != 0, given_.{name}_across_, given_.{name}_down_, given_.{name}_left_, "
                      f"given_.{name}_top_, given_.{name}_size_, {found}{name}_notes_, {found}{name}_notes_ + given_.{name}_begin_, "
                      f"{found}{name}_notes_ + given_.{name}_begin_ + {room}, given_.{name}_kinds_ }};", f"    m_.{name}_by_ = &{name}_near_here_;"]
        shape = f"struct {self.name}new_ {{ {' '.join(f'{t} {f};' for f, t in self.fields)} }};"
        head = lambda name, wrong: [f"kernel void {name}(constant {self.name}given_ &given_ [[buffer(0)]], {wrong} [[buffer(1)]],",
                                    f"    device {self.name}new_ *new_ [[buffer(30)]], constant uint &number_at_ [[buffer(29)]], {', '.join(places)}{',' * bool(places)} uint at_ [[thread_position_in_grid]])", "{"]
        given = [renamed(f"    MAYBE const {t} {v} = given_.{v};") for v, t in self.given]
        row = [renamed(f"    const int32_t {self.at} = (int32_t)at_{' + given_.first_' * self.is_part};")]
        put = self.store if self.is_apart else self.direct
        out = [renamed(shape), *listed, renamed(f"struct {self.name}given_ {self.given_struct()};"),
               *head(self.name, "device metal::atomic_uint *wrong_at_"), stop, *begin, *given, *row, *map(renamed, self.body),
               *[renamed("    " + line) for line in put], "}", ""]
        if self.is_apart:
            out += [*head(self.name + "back_", "device metal::atomic_uint *wrong_at_"),
                    stop, *begin[:1 + len(self.memories)], *row,
                    *[renamed("    " + line) for line in self.back], "}", ""]
        return out

    def size(self):
        """How much looking around this is, as C. The GPU cannot draw while it does this, so gpu.c wants to know."""
        return f"(int64_t){self.memory}_filled_ * (1{''.join(f' + {name}_filled_' for name in self.scans)})"

    def before(self):
        room = self.emitter.module.groups[self.memory].count or 1
        out = [f"typedef struct {self.given_struct()} {self.name}given_;"]
        if self.is_apart:
            inside = f"_Alignas(GPU_PAGE_) struct {{ {' '.join(f'{t} {f};' for f, t in self.fields)} }} rows[{room}];"
            if self.emitter.is_big(self.memory):
                out += [self.emitter.ask(f"{self.name}new_big_", inside, self.emitter.module.shown[self.memory]), f"#define {self.name}new_ (*{self.name}new_big_)"]
            else:
                out.append(f"static struct {{ {inside} }} {self.name}new_;")
        return out

    def setup(self, writer, along=False):
        """What the GPU has to know. writer writes values as C, for what is the same for each row."""
        rows = [f"const rows_ gpu_rows_ = {writer.rows_of(self.node)};"] if self.is_part else []
        new = f"{{&{self.name}new_, sizeof {self.name}new_}}" if self.is_apart else "{NULL, 0}"
        same = {"first_": "gpu_rows_.first"} | {name: writer.value(node) for name, _, node in self.wanted}
        given = [f".{v} = {same.get(v, v)}" for v, _ in self.given] + [f".{name}_count_ = {name}_filled_" for name in self.memories]
        for n in self.near:
            by = f"{n}_by_"
            given += [f".{n}_flat_ = {by}.flat", f".{n}_across_ = {by}.across", f".{n}_down_ = {by}.down", f".{n}_left_ = {by}.left",
                      f".{n}_top_ = {by}.top", f".{n}_size_ = {by}.size", f".{n}_begin_ = (int32_t)({by}.in_cells - {by}.cells)"]
        memories = [f"{{&{self.emitter.page(name)}, sizeof {self.emitter.page(name)}}}" for name in self.memories]
        memories += [f"{{&{name}_by_notes_page_, sizeof {name}_by_notes_page_}}" for name in self.near]
        return [*rows, f"{self.name}given_ gpu_given_ = {{{', '.join(given)}}};",
                *[f"memcpy(gpu_given_.{n}_kinds_, {n}_by_.kinds, sizeof gpu_given_.{n}_kinds_);" for n in self.near],
                f"const gpu_memory_ gpu_memories_[] = {{{', '.join(memories)}}};",
                f"const gpu_work_ gpu_work_here_ = {{\"{self.name}\", {str(self.is_apart).lower()}, {'gpu_rows_.count' if rows else f'{self.memory}_filled_'}, "
                f"&gpu_given_, sizeof gpu_given_, gpu_memories_, {len(memories)}, {new}, {str(self.can_again).lower()}, {str(self.is_listed).lower()}, {str(along).lower()}}};"]
