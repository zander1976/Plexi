"""Step 4: meaning in, plain C out. This is the only file that knows about packing.
promises.c, files.c, everything.c, matrix.c, names.c, near.c, order.c, threads.c, each.c and touching.c are put in front of programs that need them."""
import re
from pathlib import Path

from . import matrix, meaning
from .checker import EVERYTHING, TOUCHING, find_all
from .errors import CompileError
from .surely import Surely
from .report import notes_for_names, notes_for_near, notes_for_touching, size_of

C_TYPES = {"int": "int32_t", "float": "float", "double": "double", "int64": "int64_t", "bool": "bool", "byte": "uint8_t", None: "void"}

SUPPORT = """
#pragma GCC diagnostic ignored "-Wtautological-compare"       /* a function that got the same memory twice compares it with itself */
#pragma GCC diagnostic ignored "-Wunused-variable"            /* and nobody has to look at everything that has a name */
#pragma GCC diagnostic ignored "-Wunused-but-set-variable"    /* the slope of a function does not always need the answer itself */
#define MAYBE __attribute__((unused))     /* not every program needs every helper */
MAYBE static inline vec3 vec3_add(vec3 a, vec3 b) { return (vec3){a.x + b.x, a.y + b.y, a.z + b.z}; }
MAYBE static inline vec3 vec3_sub(vec3 a, vec3 b) { return (vec3){a.x - b.x, a.y - b.y, a.z - b.z}; }
MAYBE static inline vec3 vec3_scale(vec3 a, float s) { return (vec3){a.x * s, a.y * s, a.z * s}; }
MAYBE static inline vec3 vec3_divide(vec3 a, float s) { return (vec3){a.x / s, a.y / s, a.z / s}; }

MAYBE static inline int32_t checked_(int32_t index, int32_t count, const char *name, const char *where)
{
    if (index < 0 || index >= count) {
        fprintf(stderr, "%s: %s.%d does not exist, %s has %d items\\n", where, name, index, name, count);
        exit(1);
    }
    return index;
}

MAYBE static inline bool is_there_(int64_t index, int32_t count) { return index >= 0 && index < count; }
MAYBE static inline bool is_inside_(int64_t at, int32_t size) { return at >= 0 && at < size; }

MAYBE static inline int32_t within_(int32_t at, int32_t size, const char *kind, const char *where)
{
    if (at < 0 || at >= size) {
        fprintf(stderr, "%s: a %s has no part %d, the last one is %d\\n", where, kind, at, size - 1);
        exit(1);
    }
    return at;
}

/* A number from 0 up to but not including 1. The same question always has the same answer. */
MAYBE static inline float luck_(int32_t a, int32_t b)
{
    uint32_t x = (uint32_t)a * 2654435761u ^ ((uint32_t)b + 2246822519u) * 3266489917u;
    x = (x ^ x >> 16) * 2246822507u;
    x = (x ^ x >> 13) * 3266489909u;
    x ^= x >> 16;
    return (float)(x >> 8) * 0x1p-24f;
}

/* The next piece of memory that was set apart for notes. Every piece begins at a new line of the cache. */
MAYBE static void *carve_(uint8_t **notes, size_t count, size_t each)
{
    void *piece = *notes;
    *notes += (count * each + 63) / 64 * 64;
    return piece;
}

MAYBE static inline float root_(float x) { return __builtin_sqrtf(x); }
MAYBE static inline float as_float_(int32_t x) { return (float)x; }

MAYBE static inline int32_t as_bits_(float x) { int32_t bits; memcpy(&bits, &x, sizeof bits); return bits; }
MAYBE static inline float from_bits_(int32_t bits) { float x; memcpy(&x, &bits, sizeof x); return x; }
MAYBE static inline int32_t byte_as_int_(uint8_t x) { return x; }
MAYBE static inline int32_t bool_as_int_(bool x) { return x ? 1 : 0; }
MAYBE static inline bool has_(int32_t a, int32_t b) { return (a & b) == b; }
MAYBE static inline int32_t with_(int32_t a, int32_t b) { return a | b; }
MAYBE static inline int32_t without_(int32_t a, int32_t b) { return a & ~b; }
MAYBE static inline int32_t both_bits_(int32_t a, int32_t b) { return a & b; }
MAYBE static inline int32_t different_bits_(int32_t a, int32_t b) { return a ^ b; }
/* Up if by is more than 0, down if it is less. What falls off is gone, and zeros come in. */
MAYBE static inline int32_t shifted_(int32_t a, int32_t by)
{
    return by > 31 || by < -31 ? 0 : (int32_t)(by < 0 ? (uint32_t)a >> -by : (uint32_t)a << by);
}
MAYBE static inline int32_t bit_(int32_t which) { return which < 0 ? 0 : shifted_(1, which); }
MAYBE static inline uint8_t as_byte_(int32_t x) { return x < 0 ? 0 : x > 255 ? 255 : (uint8_t)x; }     /* the nearest there is */

/* Without what is behind the dot. The nearest there is if it does not fit, and 0 if it is not a number. */
MAYBE static inline double as_double_(double x) { return x; }
MAYBE static inline float double_as_float_(double x) { return (float)x; }
MAYBE static inline double double_root_(double x) { return __builtin_sqrt(x); }
MAYBE static inline int32_t double_as_int_(double x)
{
    return x >= 2147483648.0 ? INT32_MAX : x <= -2147483648.0 ? INT32_MIN : x == x ? (int32_t)x : 0;
}
/* An int64: a whole number of 64 bits. Of a float or a double it is cut toward 0, and the nearest there is if it does not fit */
MAYBE static inline int64_t as_int64_(int32_t x) { return x; }
MAYBE static inline int32_t int64_as_int_(int64_t x) { return x > INT32_MAX ? INT32_MAX : x < INT32_MIN ? INT32_MIN : (int32_t)x; }
MAYBE static inline double int64_as_double_(int64_t x) { return (double)x; }
MAYBE static inline int64_t double_as_int64_(double x)
{
    return x >= 9223372036854775808.0 ? INT64_MAX : x <= -9223372036854775808.0 ? INT64_MIN : x == x ? (int64_t)x : 0;
}
MAYBE static inline int32_t as_int_(float x)
{
    return x >= 2147483648.0f ? INT32_MAX : x <= -2147483648.0f ? INT32_MIN : x == x ? (int32_t)x : 0;
}

MAYBE static inline void full_(int32_t count, int32_t room, const char *name, const char *where)
{
    if (count >= room) {
        fprintf(stderr, "%s: %s is full, it has room for %d\\n", where, name, room);
        exit(1);
    }
}

MAYBE static inline void equally_long_(int32_t a, int32_t b, const char *first, const char *second, const char *where)
{
    if (a != b) {
        fprintf(stderr, "%s: %s has %d items and %s has %d, so they cannot go together\\n", where, first, a, second, b);
        exit(1);
    }
}

MAYBE static inline text part_(const uint8_t *data, int32_t count, int32_t start, int32_t length,
                         const char *name, const char *where)
{
    if (start < 0 || length < 0 || (int64_t)start + length > count) {
        fprintf(stderr, "%s: part(%s, %d, %d) goes outside %s, which has %d bytes\\n",
                where, name, start, length, name, count);
        exit(1);
    }
    return (text){data + start, length};
}

MAYBE static inline bool same_text_(text a, text b)
{
    return a.count == b.count && memcmp(a.start, b.start, (size_t)a.count) == 0;
}
"""


OUTSIDE = """
enum { LONGEST_WORDS_ = 1000 };

/* Text in C ends with a zero, and a part of memory does not. So C gets a copy. */
MAYBE static const char *for_outside_(text words, char *room, const char *where)
{
    if (words.count > LONGEST_WORDS_) {
        fprintf(stderr, "%s: this text has %d letters, and only %d can go outside\\n", where, words.count, LONGEST_WORDS_);
        exit(1);
    }
    memcpy(room, words.start, (size_t)words.count);
    room[words.count] = 0;
    return room;
}
"""

DIVIDE = """
/* Rounds down, also below 0. So -1 / 8 is -1, and the rest is always from 0 up to b if b is more than 0. */
MAYBE static _Noreturn void by_zero_(const char *where)
{
#ifdef PLEXI_TRY
    broken_(where, "divides by 0", &(told_){0});
#else
    fprintf(stderr, "%s: this divides by 0\\n", where);
    exit(1);
#endif
}

MAYBE static inline int32_t rest_(int32_t a, int32_t b, const char *where)
{
    if (b == 0) {
        by_zero_(where);
    }
    int32_t rest = b == -1 ? 0 : a % b;
    return rest != 0 && (rest ^ b) < 0 ? rest + b : rest;
}

MAYBE static inline int64_t int64_rest_(int64_t a, int64_t b, const char *where)
{
    if (b == 0) {
        by_zero_(where);
    }
    int64_t rest = b == -1 ? 0 : a % b;
    return rest != 0 && (rest ^ b) < 0 ? rest + b : rest;
}

MAYBE static inline int64_t int64_divided_(int64_t a, int64_t b, const char *where)
{
    if (b == 0) {
        by_zero_(where);
    }
    if (b == -1) {
        return (int64_t)(0u - (uint64_t)a);
    }
    int64_t rest = a % b;
    return a / b - (rest != 0 && (rest ^ b) < 0);
}

MAYBE static inline int32_t divided_(int32_t a, int32_t b, const char *where)
{
    if (b == 0) {
        by_zero_(where);
    }
    if (b == -1) {
        return (int32_t)(0u - (uint32_t)a);
    }
    int32_t rest = a % b;
    return a / b - (rest != 0 && (rest ^ b) < 0);
}
"""

THREADS = (Path(__file__).parent / "threads.c").read_text()
FILES = (Path(__file__).parent / "files.c").read_text()
LOAD_EVERYTHING = (Path(__file__).parent / "everything.c").read_text()
PROMISES = (Path(__file__).parent / "promises.c").read_text()
MATRIX = (Path(__file__).parent / "matrix.c").read_text()
NAMES = (Path(__file__).parent / "names.c").read_text()
NEAR = (Path(__file__).parent / "near.c").read_text()
ORDER = (Path(__file__).parent / "order.c").read_text()
EACH = (Path(__file__).parent / "each.c").read_text()
FIND_TOUCHING = (Path(__file__).parent / "touching.c").read_text()
TAPE = (Path(__file__).parent / "tape.c").read_text()
GPU = (Path(__file__).parent / "gpu.c").read_text()
BIG = (Path(__file__).parent / "big.c").read_text()
# More bytes than this, and a memory comes from the system when the program starts, see big.c. selfhost/to_c.plexi has the same number.
# Why this one: all small ones together have to fit in the 2 GB of a program, and now 128 always do. And what is bigger does not fit in the cache near a core,
# so looking up once where it begins is nothing next to reading it. What is small stays at a place that the C compiler knows.
BIG_FROM = 16 * 1024 * 1024
SMALL_IS_ZERO = """
#define SMALL_IS_ZERO_
enum { GPU_PAGE_ = 16384 };                 /* a GPU shares whole pages of memory with the processor */

/* A GPU has no numbers between 0 and 1.2e-38. So that both always say the same, here those are 0 too. */
MAYBE static __attribute__((constructor)) void small_is_zero_(void)
{
#if defined(__aarch64__)
    uint64_t how;
    __asm__ volatile("mrs %0, fpcr" : "=r"(how));
    __asm__ volatile("msr fpcr, %0" : : "r"(how | 1u << 24));
#elif defined(__SSE2__)
    __builtin_ia32_ldmxcsr(__builtin_ia32_stmxcsr() | 0x8040);
#endif
}
"""


def c_type(name):
    return C_TYPES.get(name, name)


# a * b + c stays two steps, each rounded, as everywhere else: also when this C is built without -ffp-contract=off. GCC knows only the flag
NOT_FUSED = """#ifdef __clang__
#pragma STDC FP_CONTRACT OFF
#pragma clang fp contract(off)
#endif"""


def kept_type(name):
    """In memory a yes or no is as wide as an int, so there are never gaps between fields."""
    return "int32_t" if name == "bool" else c_type(name)


class Emitter:
    def __init__(self, module, name, is_live=False, knows_lines=False, reads=False, tapes=False):
        self.is_live = is_live
        self.tapes = tapes                  # all that comes in can be kept and played back, see tape.c
        self.reads = reads                  # it tells every message and what is in memory, see read.py
        self.knows_lines = knows_lines      # every line of C says which line of plexi it is for
        self.module = module
        self.name = name
        self.has_big = False
        self.joined = []            # (file, [(line, way) of each]): eaches that the cores do together, see FunctionEmitter.in_runs
        self.named = {n.memory for n in find_all(module.functions, meaning.Find) if n.names}
        self.named |= {n.target.memory for n in find_all(module.functions, meaning.SetPlace) if n.names}
        self.functions = {f.name: f for f in module.functions}
        self.near = {n.memory for n in find_all(module.functions, (meaning.Find, meaning.InOrder)) if self.uses_near(n)}
        self.promising = {f.name for f in module.functions if f.promises}
        self.searched = {n.memory for n in find_all(module.functions, meaning.InPairs)}
        self.ahead = {n.memory for n in find_all(module.functions, meaning.Ahead)}       # load ... meanwhile: two halves, and the other one is read into
        self.searched |= {n.group for n in find_all(module.functions, meaning.Sum) if n.group}
        self.gpu, self.travelers = None, {}
        if any(group.on_gpu for group in module.groups.values()):
            from .emit_gpu import Kernels
            self.gpu = Kernels(self)

    def uses_near(self, find):
        is_far = isinstance(find, meaning.InOrder) and isinstance(find.nearest, meaning.NearestTo) and find.nearest.within is None
        return isinstance(find.nearest, meaning.NearestTo) and bool(self.module.groups[find.memory].near) and not is_far and \
            not getattr(find, "names", None)

    def travels(self, name):
        """If all that this function does can be part of a journey to the GPU: (memories that it changes, values that it asks for, line). Otherwise None."""
        if name not in self.travelers:
            self.travelers[name] = None
            function = self.functions[name]
            writer, kept, stays = FunctionEmitter(self, function), self.gpu.keep(), len(self.gpu.stays)
            rest, journey = list(function.body), Journey(writer)
            while rest and isinstance(rest[0], meaning.SetLocal):
                node = rest.pop(0)
                writer.known[node.name] = c_type(node.type)
                journey.asked.append(node.value)
            if rest and not function.promises and all(journey.goes_with(node) for node in rest):
                self.travelers[name] = journey.changed, journey.asked, journey.line
            self.gpu.back_to(kept)
            del self.gpu.stays[stays:]
        return self.travelers[name]

    def reached(self, value):
        """Every node in here, and in all functions that this can end up in."""
        waiting, seen = [value], set()
        while waiting:
            for node in find_all(waiting.pop(), object):
                yield node
                if isinstance(node, meaning.Call) and node.name not in seen:
                    seen.add(node.name)
                    waiting.append(self.functions[node.name])

    # Files

    def header(self):
        guard = f"{self.name.upper()}_H"
        out = [f"#ifndef {guard}", f"#define {guard}", "#include <stdbool.h>", "#include <stdint.h>", "",
               "typedef struct { const uint8_t *start; int32_t count; } text;"]
        for name, fields in self.module.layouts.items():
            inside = " ".join(f"{kept_type(f.type)} {f.name};" for f in fields)
            out.append(f"typedef struct {{ {inside} }} {name};")
        out.append("")
        for name in self.module.groups:
            if name not in self.module.hidden:
                out += [line + ";" for line in self.door_signatures(name)]
        out += [self.signature(f) + ";" for f in self.module.functions if f.name not in self.module.hidden]
        if self.is_live:
            out += [f"bool {self.name}_live_keep_(const char *path);", f"bool {self.name}_live_back_(const char *path);",
                    f"void {self.name}_live_stop_(void);"]
        return "\n".join(out + ["", "#endif", ""])

    def source(self):
        out = [NOT_FUSED, f'#include "{self.name}.h"', "#include <stdio.h>", "#include <stdlib.h>",
               "#include <string.h>", SUPPORT]
        after_support = len(out)
        # The code of the functions comes first, to know what it needs.
        functions = [line for function in self.module.functions for line in FunctionEmitter(self, function).lines()]
        files = list(find_all(self.module.functions, (meaning.Load, meaning.Save, meaning.Ahead)))
        needs_everything = self.is_live or any(n.memory == EVERYTHING for n in files)
        everything = self.everything() if needs_everything else []
        self.uses_threads = bool(self.searched) or any("each_row_(" in line or "each_row_later_(" in line or "run_together_(" in line for line in functions)
        if self.tapes:
            out += ["#define PLEXI_TAPE_", self.from_file(TAPE, "tape.c")]
        if any(self.module.outside.values()):
            out += [OUTSIDE] + [line for library in self.module.outside for line in outside_signatures(self.module, library)] + [""]
            if self.tapes:
                out += [line for functions in self.module.outside.values() for name, f in functions.items() if f.returns for line in self.heard(name, f)]
        divides = any(n.name in ("divided", "rest", "int64_divided", "int64_rest") for n in find_all(self.module.functions, meaning.Basic))
        has_matrix = any(re.search(r"\b(vec4|mat4|vec3_of|vec3_part|vec3_with)_", line) for line in functions)
        if self.promising or divides or has_matrix:
            out.append(self.from_file(PROMISES, "promises.c"))
        if has_matrix:
            out.append(self.from_file(MATRIX, "matrix.c"))
        if divides:
            out.append(DIVIDE)
        if files or needs_everything:
            out.append(self.from_file(FILES, "files.c"))
        if needs_everything:
            out.append(self.from_file(LOAD_EVERYTHING, "everything.c"))
        if self.named:
            out.append(self.from_file(NAMES, "names.c"))
        if self.near:
            out.append(self.from_file(NEAR, "near.c"))
        if any("numbers_ " in line for line in functions):
            out.append(self.from_file(ORDER, "order.c"))
        if self.gpu:
            out.append(SMALL_IS_ZERO)
        if self.uses_threads:
            out.append(self.from_file(THREADS, "threads.c"))
        if self.gpu and self.gpu.kernels:
            out += self.gpu_code() + [self.from_file(GPU, "gpu.c")]
        if any("boxes_ " in line or "MOST_PIECES_" in line for line in functions):
            out.append(self.from_file(EACH, "each.c"))
        if self.searched:
            out.append(self.from_file(FIND_TOUCHING, "touching.c"))
        if self.knows_lines:
            out.append('#line 1 "memory.c"')
        for name in self.module.groups:
            out += self.group(name)
        out += everything
        if self.tapes:
            out += self.fingerprints()
        if self.reads:
            out += self.telling()
        out += [self.signature(f) + ";" for f in self.module.functions if f.name in self.module.hidden]
        out += [self.signature(f, "asked_") + ";" for f in self.module.functions if f.promises]
        if self.has_big:
            out.insert(after_support, self.from_file(BIG, "big.c"))
        return "\n".join(out + functions + (self.live_doors() if self.is_live else [])
                         + (self.memory_map() if self.knows_lines else []))

    def from_file(self, text, name):
        return f'#line 1 "{name}"\n{text}' if self.knows_lines else text

    def signature(self, function, part=""):
        """A function with promises has three parts. `does_` does the work. `asked_` checks everything around that,
        and knows where the question came from. The one with the plain name is for C code outside."""
        params = [f"{c_type(p.type)} {p.name}" for p in function.params] + ["const char *asker_"] * (part == "asked_")
        hidden = "MAYBE static " if part or function.name in self.module.hidden else ""
        return f"{hidden}{c_type(function.returns)} {self.name}_{function.name}{part and '_' + part}({', '.join(params) or 'void'})"

    # Memory

    def shape(self, kind):
        """What one item looks like, for the first line of a file. Bytes are kept as they are."""
        return "NULL" if kind == "byte" else f'"{self.words(kind)}"'

    def words(self, kind):
        if kind == "vec3" or kind not in self.module.layouts:
            return kind
        return "{" + ", ".join(f"{self.words(f.type)} {f.name}" for f in self.module.layouts[kind]) + "}"

    def every_number(self, kind, path=()):
        """[(path, type)] of all that is in a thing like this, in the order of memory."""
        if kind not in self.module.layouts:
            return [(path, kind)]
        return [one for f in self.module.layouts[kind] for one in self.every_number(f.type, (*path, f.name))]

    def telling(self):
        """Everything as one line of numbers. read.py makes words of it."""
        out = ["extern FILE *tells_;", "extern int32_t tells_step_;", ""]
        marks = {"int": "%d", "bool": "%d", "byte": "%d", "float": "%.7g", "double": "%.16g", "int64": "%lld"}
        for kind in dict.fromkeys(g.type for g in self.module.groups.values()):
            flat = self.every_number(kind)
            words = "\\t".join(marks[k] for _, k in flat)
            values = ", ".join(f"({'double' if k == 'float' else 'long long'})item{''.join('.' + p for p in path)}" if k in ("float", "int64") else f"item{''.join('.' + p for p in path)}"
                               for path, k in flat)
            out += [f"MAYBE static void words_of_{kind}_({kept_type(kind)} item)", "{", f'    fprintf(tells_, "\\t{words}\\n", {values});', "}", ""]
        out += [f"void {self.name}_tell_memory_(void)", "{"]
        for name, group in self.module.groups.items():
            if name in self.module.hidden or name.endswith("_") or group.rows or name in self.module.layouts:      # not messages and stories
                continue
            if group.count is not None:
                out.append(f'    fprintf(tells_, "%d\\tcount\\t{name}\\t%d\\n", tells_step_, {name}_filled_);')
            if group.count is None or group.type in self.module.says:
                out += [f"    for (int32_t i = 0; i < {name}_filled_; i++) {{", f'        fprintf(tells_, "%d\\titem\\t{name}\\t%d", tells_step_, i);',
                        f"        words_of_{group.type}_({self.whole_item(name, 'i')});", "    }"]
        return out + ["}", ""]

    def tells(self, name, item, sender):
        """The line of C that tells this message."""
        kind = self.module.groups[name].type
        return [f'fprintf(tells_, "%d\\tmessage\\t{name}\\t{sender}", tells_step_);', f"words_of_{kind}_({item});"]

    def gpu_code(self):
        """Metal builds this when the program runs, so it is a text in the program."""
        rows = [FunctionEmitter.quoted(line + "\n").replace("\n", "\\n") for line in self.gpu.source().splitlines()]
        return ["#ifdef PLEXI_GPU_HERE", "#ifndef PLEXI_CHECKS", "#define PLEXI_CHECKS 1", "#endif", "#ifndef PLEXI_NEAR", "#define PLEXI_NEAR 1", "#endif",
                "#define AS_TEXT_(x) #x", "#define THE_TEXT_(x) AS_TEXT_(x)", "static const char gpu_code_[] =",
                *[f'    "#define {word} " THE_TEXT_({word}) "\\n"' for word in ("PLEXI_CHECKS", "PLEXI_NEAR")],
                *["    " + row for row in rows], "    ;", "#endif", ""]

    def page(self, name):
        return f"{name}_page_"

    def ask(self, name, inside, shown, begins="0"):
        """The line of C that asks the system for a struct with this inside, when the program starts. (*name) is that struct"""
        self.has_big = True
        return f'BIG_({name}, "{shown}", struct {{ {inside} }}, {begins})'

    def is_big(self, name):
        group = self.module.groups[name]
        return not group.rows and (group.count or 1) * size_of(group.type, self.module.layouts) * (1 + (name in self.ahead)) > BIG_FROM

    def big_group(self, name, kind, count, start):
        """The same names as for a small one, but what is behind them begins at a pointer"""
        group, big, shown = self.module.groups[name], f"{name}_big_", self.module.shown[name]
        on_page = self.gpu and name in self.gpu.memories
        align = "_Alignas(GPU_PAGE_)" if on_page else "_Alignas(64)"
        each = f"{{ .items = {{ [0 ... {count - 1}] = {self.constant(start)} }} }}" if start else "0"
        if name in self.ahead:
            begins = f"{{ .halves = {{ [0 ... 1] = {each} }} }}" if start else "0"
            out = [self.ask(big, f"struct {name}_half_ {{ {align} {kind} items[{count}]; }} halves[2];", shown, begins),
                   f"#define {name}_halves_ (*{big}).halves", f"BIG_BEGINS_(struct {name}_half_, {name}_now_, &{name}_halves_[0], {big})",
                   f"#define {self.page(name)} (*{name}_now_)", f"#define {name}_items_ {self.page(name)}.items", *self.other_half(name)]
            places = [f"{name}_halves_[{half}].items" for half in (0, 1)]
        else:
            columns = " ".join(f"{kept_type(f.type)} {f.name}[{count}];" for f in self.module.layouts[group.type]) if self.by_field(name) else \
                f"{kind} items[{count}];"
            out = [self.ask(big, f"{align} {columns}", shown, each), f"#define {self.page(name)} (*{big})",
                   f"#define {name}_items_ (*{big}){'' if self.by_field(name) else '.items'}"]
            places = [f"{name}_items_"]
        if start:
            out += ["#ifndef __wasm__", f"static __attribute__((constructor)) void {name}_fill_(void)", "{", f"    {big}ask_();", f"    for (int32_t row_ = 0; row_ < {count}; row_++) {{",
                    *[f"        {place}[row_] = {self.constant(start)};" for place in places], "    }", "}", "#endif"]
        return out

    def other_half(self, name):
        return [f"#define {name}_other_ ({name}_now_ == &{name}_halves_[0] ? &{name}_halves_[1] : &{name}_halves_[0])", f"static ahead_ {name}_ahead_;"]

    def notes(self, name, size, shown):
        """Bytes that help to find things. They are as many as the memory has room for, so they can be big too"""
        if size <= BIG_FROM:
            return [f"static _Alignas(64) uint8_t {name}[{size}];"]
        return [self.ask(f"{name}big_", f"_Alignas(64) uint8_t bytes[{size}];", shown), f"#define {name} (*{name}big_).bytes"]

    def halves(self, name, kind, count, start):
        """load ... after ... meanwhile: the file comes into one half while the program looks at the other. Then they swap, and nothing is copied.
        Only who reads and changes it is written here: name_items_ is the half that the program sees, and name_other_ the one that is read into."""
        items = f"{{ [0 ... {count - 1}] = {self.constant(start)} }}" if start else ""
        if self.gpu and name in self.gpu.memories:          # each half begins at a page of its own, for the GPU
            begins = f" = {{ [0 ... 1] = {{ .items = {items} }} }}" if start else ""
            out = [f"static struct {name}_half_ {{ _Alignas(GPU_PAGE_) {kind} items[{count}]; }} {name}_halves_[2]{begins};",
                   f"static struct {name}_half_ *{name}_now_ = &{name}_halves_[0];",
                   f"#define {self.page(name)} (*{name}_now_)", f"#define {name}_items_ {self.page(name)}.items"]
        else:
            begins = f" = {{ [0 ... 1] = {items} }}" if start else ""
            out = [f"static _Alignas(64) {kind} {name}_halves_[2][{count}]{begins};",
                   f"static {kind} (*{name}_now_)[{count}] = &{name}_halves_[0];", f"#define {name}_items_ (*{name}_now_)"]
        return out + self.other_half(name)

    def memory_map(self):
        """Tells host/memory.c which field is where. Only used if that is built too."""
        rows, later = [], []                    # where a big one begins is only known when the program runs
        for name, group in self.module.groups.items():
            shown = self.module.shown[name].replace(" ", "_") + ("_as_it_was" if name.endswith("_past_") else "")
            kind = kept_type(group.type)
            if name in self.ahead:              # the half that was there first
                start = "NULL" if self.is_big(name) else f"&{name}_halves_[0]"
                later += [f"    {name}_big_ask_(); memory_map[{len(rows)}].start = &{name}_halves_[0];"] * self.is_big(name)
                rows.append(f'{{"{shown}", {start}, sizeof {name}_items_, sizeof({kind}), 0, sizeof({kind})}}')
                continue
            if group.type not in self.module.layouts or group.type == "vec3":
                start = "NULL" if self.is_big(name) else f"{name}_items_"
                later += [f"    {name}_big_ask_(); memory_map[{len(rows)}].start = {name}_items_;"] * self.is_big(name)
                rows.append(f'{{"{shown}", {start}, sizeof {name}_items_, sizeof({kind}), 0, sizeof({kind})}}')
                continue
            for field in self.module.layouts[group.type]:
                where = f"{name}_items_.{field.name}" if self.by_field(name) else f"{name}_items_"
                start = "NULL" if self.is_big(name) else where
                later += [f"    {name}_big_ask_(); memory_map[{len(rows)}].start = {where};"] * self.is_big(name)
                each = kept_type(field.type) if self.by_field(name) else kind
                offset = "0" if self.by_field(name) else f"offsetof({kind}, {field.name})"
                rows.append(f'{{"{shown}.{field.name}", {start}, sizeof {where}, sizeof({each}), {offset}, sizeof({kept_type(field.type)})}}')
        return ["#ifdef GAME_WATCHES_MEMORY", "#include <stddef.h>", '#include "memory.h"', "memory_field memory_map[] = {",
                *[f"    {row}," for row in rows], "};", f"const int memory_map_count = {len(rows)};",
                *(["static __attribute__((constructor)) void memory_map_begins_(void)", "{", *later, "}"] if later else []), "#endif", ""]

    def everything(self):
        """Functions that turn all memory into one row of bytes and back: for each group how many, then the items.
        What together makes is left out, because that is empty or old when nothing runs together."""
        groups = [(name, group, kept_type(group.type)) for name, group in self.module.groups.items()
                  if name not in self.module.hidden and not group.rows]
        most = sum(4 + (group.count or 1) * size_of(group.type, self.module.layouts) for _, group, _ in groups)
        if most >= 2**31:
            raise CompileError(1, "everything together is more than 2 GB, and that is too big to save at once")
        shape = ", ".join(f"{'room ' * group.is_room}{group.count or 1} {self.words(group.type)} {name}" for name, group, _ in groups)
        size, write, setters, table = [], [], [], []
        for name, group, kind in groups:
            size.append(f"    size += sizeof(int32_t) + (size_t){name}_filled_ * sizeof({kind});")
            write += [f"    fwrite(&{name}_filled_, sizeof(int32_t), 1, file);",
                      f"    for (int32_t row_ = 0; row_ < {name}_filled_; row_++) {{",
                      f"        const {kind} item = {self.whole_item(name, 'row_')};",
                      "        fwrite(&item, sizeof item, 1, file);", "    }"]
            setters += [f"MAYBE static void {name}_set_(const uint8_t *items, int32_t count)", "{",
                        *[f"    {name}_filled_ = count;"] * group.is_room,
                        "    for (int32_t row_ = 0; row_ < count; row_++) {", f"        {kind} item;",
                        "        memcpy(&item, items + (size_t)row_ * sizeof item, sizeof item);",
                        *["        " + line for line in self.write_item(name, "row_", "item")], "    }",
                        *["    " + line for line in self.moved(name)], "}", ""]
            table.append(f'    {{"{name}", "{self.words(group.type)}", {0 if group.is_room else group.count or 1}, '
                         f"{group.count or 1}, sizeof({kind}), {name}_set_}},")
        return [f'MAYBE static const char everything_shape_[] = "everything {{{shape}}}";', "",
                "MAYBE static int32_t everything_size_(void)", "{", "    size_t size = 0;", *size, "    return (int32_t)size;", "}", "",
                "MAYBE static void everything_write_(FILE *file)", "{", *write, "}", "", *setters,
                "MAYBE static const memory_ everything_[] = {", *table, "};",
                f"enum {{ MEMORIES_ = {len(groups)} }};", ""]

    def heard(self, name, function):
        """The same as what is outside, but the tape hears the answer."""
        kinds = [f"const {kept_type(p.type)} *" if p.is_many else "const char *" if p.type == "text" else c_type(p.type) + " " for p in function.params]
        params = [f"{kind}a{i}" + (f", int32_t n{i}" if p.is_many else "") for i, (kind, p) in enumerate(zip(kinds, function.params))]
        given = ", ".join(f"a{i}, n{i}" if p.is_many else f"a{i}" for i, p in enumerate(function.params))
        bytes_of = [f"a{i}, (size_t)n{i} * sizeof *a{i}" if p.is_many else f"a{i}, strlen(a{i})" if p.type == "text" else f"&a{i}, sizeof a{i}"
                    for i, p in enumerate(function.params)]
        if function.returns == "text":
            raise CompileError(function.line, f"'{function.name}' gives text, and a tape cannot keep that yet")
        return [f"MAYBE static {c_type(function.returns)} heard_{name}_({', '.join(params) or 'void'})", "{", f'    uint32_t question = TAPE_NAME_("{name}");',
                *[f"    question = tape_name_({one}, question);" for one in bytes_of], f"    {c_type(function.returns)} answer = {name}({given});",
                "    tape_hear_(question, &answer, sizeof answer);", "    return answer;", "}", ""]

    def fingerprints(self):
        """One number for each memory, that is the same if all of it is the same, however it is packed."""
        out, table = [], []
        for name, group in self.module.groups.items():
            if name in self.module.hidden or group.rows:
                continue
            size = (group.count or 1) * size_of(group.type, self.module.layouts)
            if size >= 2**31 and not group.is_room:         # of a room only what is in it
                raise CompileError(group.line, f"a tape looks at all memory in every frame, and '{self.module.shown[name]}' is {size / 2**30:.1f} GB. "
                                               "As a room it would only look at what is in it")
            kind = kept_type(group.type)
            hash_all = [f"    hash = tape_mix_(hash, {name}_items_, (size_t){name}_filled_ * sizeof({kind}));"] if not self.by_field(name) else [
                f"    for (int32_t row_ = 0; row_ < {name}_filled_; row_++) {{", f"        {kind} item = {self.whole_item(name, 'row_')};",
                "        hash = tape_mix_(hash, &item, sizeof item);", "    }"]
            out += [f"static uint64_t {name}_finger_(void)", "{", f"    uint64_t hash = (uint64_t){name}_filled_ + 1;", *hash_all, "    return hash;", "}", ""]
            table.append(f'    {{{name}_finger_, "{self.module.shown[name]}"}},')
        return out + ["const tape_memory_ tape_memories_[] = {", *table, "    {NULL, NULL}", "};", f"const int tape_memory_count_ = {len(table)};", "",
                      f"void {self.name}_tape_frame_(void) {{ tape_does_(); tape_frame_ends_(); }}",
                      f'void {self.name}_tape_hear_(void *value, size_t size) {{ tape_hear_(TAPE_NAME_("frame"), value, size); }}', ""]

    def live_doors(self):
        """What host/game.c needs to carry all memory over from one version of the program to the next."""
        stop = "    stop_threads_();" if self.uses_threads else "    /* there are no threads */"
        if self.gpu and self.gpu.kernels:
            stop += "\n#ifdef PLEXI_GPU_HERE\n    gpu_stop_();\n#endif"
        if self.has_big:
            stop += "\n    give_back_();"
        return [f"bool {self.name}_live_keep_(const char *path)", "{",
                "    const piece_ pieces[] = {{.words = {(const uint8_t *)path, (int32_t)strlen(path)}}};",
                "    char name[LONGEST_NAME_];",
                "    FILE *file = save_start_(name, pieces, 1, everything_shape_, everything_size_());",
                "    if (file) {", "        everything_write_(file);", "    }", "    return save_end_(name, file);", "}", "",
                f"bool {self.name}_live_back_(const char *path)", "{",
                "    const piece_ pieces[] = {{.words = {(const uint8_t *)path, (int32_t)strlen(path)}}};",
                '    return load_everything_(pieces, 1, everything_, MEMORIES_, "going on");', "}", "",
                f"void {self.name}_live_stop_(void)", "{", stop, "}", ""]

    def by_field(self, name):
        group = self.module.groups[name]
        return group.packing == "field" and group.type in self.module.layouts

    def group(self, name):
        group = self.module.groups[name]
        kind, count = kept_type(group.type), group.count or 1
        start = self.module.starts[name]
        filled = "" if not group.rows else " = {" + ", ".join(
            f".{f.name} = {{{', '.join(self.fixed(row[i]) for row in group.rows)}}}" for i, f in enumerate(self.module.layouts[group.type])) + "}" if self.by_field(name) else \
            " = {" + ", ".join(map(self.fixed, group.rows)) + "}"
        if self.is_big(name):
            out = self.big_group(name, kind, count, start)
        elif name in self.ahead:
            out = self.halves(name, kind, count, start)
        elif self.gpu and name in self.gpu.memories:
            columns = " ".join(f"{kept_type(f.type)} {f.name}[{count}];" for f in self.module.layouts[group.type]) if self.by_field(name) else \
                f"{kind} items[{count}];"
            begins = f" = {{ .items = {{ [0 ... {count - 1}] = {self.constant(start)} }} }}" if start else filled if self.by_field(name) or not filled else f" = {{.items{filled}}}"
            out = [f"static struct {{ _Alignas(GPU_PAGE_) {columns} }} {self.page(name)}{begins};",
                   f"#define {name}_items_ {self.page(name)}{'' if self.by_field(name) else '.items'}"]
        elif self.by_field(name):
            columns = " ".join(f"{kept_type(f.type)} {f.name}[{count}];" for f in self.module.layouts[group.type])
            out = [f"static _Alignas(64) struct {{ {columns} }} {name}_items_{filled};"]
        elif start:
            out = [f"static _Alignas(64) {kind} {name}_items_[{count}] = "
                   f"{{ [0 ... {count - 1}] = {self.constant(start)} }};"]
        else:
            out = [f"static _Alignas(64) {kind} {name}_items_[{count}]{filled};"]
        out += [f"static int32_t {name}_filled_ = {0 if group.is_room else count};"]
        if name in self.searched:
            out += [f"static near_ {name}_near_;",
                    *self.notes(f"{name}_near_notes_", notes_for_touching(count, size_of(group.type, self.module.layouts)), self.module.shown[name])]
        if name in self.near:
            place, kind_field = (group.near + [None])[:2]
            out += [f"static near_by_ {name}_by_;", *self.near_notes(name, count), f"static vec3 {name}_place_(int32_t row)", "{",
                    f"    return {self.location(name, 'row', [place])};", "}"]
            if kind_field:
                out += [f"static int32_t {name}_kind_(int32_t row)", "{", f"    return {self.location(name, 'row', [kind_field])};", "}"]
        if name in self.named:
            parts = [self.location(name, "row", [f]) for f in group.names] + ["0", "0"]
            out += [f"static names_ {name}_names_;", *self.notes(f"{name}_names_notes_", notes_for_names(count), self.module.shown[name]), f"static uint32_t {name}_mixed_(int32_t row)", "{",
                    f"    return mix_name_({', '.join(parts[:3])});", "}"]
        out += [""]
        read, write, size = self.door_signatures(name)
        out += [size, "{", f"    return {name}_filled_;", "}", ""]
        out += [read, "{", f"    index = checked_(index, {name}_filled_, \"{self.module.shown[name]}\", \"C code\");",
                f"    return {self.whole_item(name, 'index')};", "}", ""]
        if group.rows:
            return out
        out += [write, "{", f"    index = checked_(index, {name}_filled_, \"{self.module.shown[name]}\", \"C code\");"]
        out += ["    " + line for line in self.write_item(name, "index", "value") + self.moved(name)] + ["}", ""]
        return out

    def fixed(self, value):
        """A value of a table in C"""
        return f"{{{', '.join(map(self.fixed, value))}}}" if isinstance(value, list) else self.constant(value)

    def near_notes(self, name, count):
        size, shown = notes_for_near(count), self.module.shown[name]
        if not (self.gpu and name in self.gpu.near):
            return self.notes(f"{name}_by_notes_", size, shown)
        inside, notes = f"_Alignas(GPU_PAGE_) uint8_t bytes[{size}];", f"#define {name}_by_notes_ {name}_by_notes_page_.bytes"
        if size <= BIG_FROM:
            return [f"static struct {{ {inside} }} {name}_by_notes_page_;", notes]
        return [self.ask(f"{name}_by_notes_big_", inside, shown), f"#define {name}_by_notes_page_ (*{name}_by_notes_big_)", notes]

    def door_signatures(self, name):
        """How C code reads and writes items without knowing the packing."""
        kind = kept_type(self.module.groups[name].type)
        hidden = "MAYBE static " if name in self.module.hidden else ""
        return [f"{hidden}{kind} {self.name}_{name}_get(int32_t index)",
                "" if self.module.groups[name].rows else f"{hidden}void {self.name}_{name}_put(int32_t index, {kind} value)",
                f"{hidden}int32_t {self.name}_{name}_count(void)"]

    def copy_group(self, copy, original):
        columns = [""]
        if self.by_field(original):
            columns = [f".{f.name}" for f in self.module.layouts[self.module.groups[original].type]]
        return [f"{copy}_filled_ = {original}_filled_;"] + [
            f"memcpy({copy}_items_{c}, {original}_items_{c}, (size_t){original}_filled_ * sizeof {original}_items_{c}[0]);"
            for c in columns] + self.moved(copy)

    def moved(self, name, field=None, is_added=False):
        """What to do after a change, so the next question about touching looks again."""
        names = [f"{name}_names_.fresh = false;"] if name in self.named and (
            field is None or field in self.module.groups[name].names) and not is_added else []
        if name in self.near and (field is None or field in self.module.groups[name].near):
            names.append(f"{name}_by_.fresh = false;")
        middle, half = self.module.groups[name].box or (None, None)
        if name not in self.searched or field not in (None, middle, half):
            return names
        return names + [f"{name}_near_.fresh = false;"] + [f"{name}_near_.sized = false;"] * (field != middle)

    def names_ready(self, name):
        group = self.module.groups[name]
        return f"names_ready_(&{name}_names_, {name}_filled_, {group.count}, {name}_mixed_, {name}_names_notes_);"

    def near_ready(self, name):
        group = self.module.groups[name]
        kind = f"{name}_kind_" if len(group.near) > 1 else "NULL"
        return f"near_ready_(&{name}_by_, {name}_filled_, {group.count}, {name}_place_, {kind}, {name}_by_notes_);"

    def all_ready(self, value):
        """Before many cores look at the same memory, everything that helps to find things there has to be ready."""
        finds = [n for n in self.reached(value) if isinstance(n, (meaning.Find, meaning.InOrder))]
        return [self.names_ready(n) for n in sorted({f.memory for f in finds if getattr(f, "names", None)})] + \
            [self.near_ready(n) for n in sorted({f.memory for f in finds if self.uses_near(f)})]

    def find_touching(self, name):
        group = self.module.groups[name]
        kind, places = c_type(group.type), []
        for field in group.box:
            step = "vec3" if self.by_field(name) else kind
            places.append(f"&{self.location(name, 0, [field])}, sizeof({step})")
        return f"find_touching_(&{name}_near_, {', '.join(places)}, {name}_filled_, {group.count}, sizeof({kind}), {name}_near_notes_);"

    def location(self, name, index, fields):
        if self.by_field(name):
            return ".".join([f"{name}_items_.{fields[0]}[{index}]"] + fields[1:])
        return ".".join([f"{name}_items_[{index}]"] + fields)

    def whole_item(self, name, index):
        if not self.by_field(name):
            return self.location(name, index, [])
        kind = self.module.groups[name].type
        values = ", ".join(self.location(name, index, [f.name]) for f in self.module.layouts[kind])
        return f"({kind}){{{values}}}"

    def write_item(self, name, index, value):
        """value must be a plain C variable."""
        if not self.by_field(name):
            return [f"{self.location(name, index, [])} = {value};"]
        fields = self.module.layouts[self.module.groups[name].type]
        return [f"{self.location(name, index, [f.name])} = {value}.{f.name};" for f in fields]

    @staticmethod
    def constant(node):
        if node.type == "int64":                 # the smallest one cannot be written as it is in C
            return "INT64_MIN" if int(node.text) == -2 ** 63 else f"INT64_C({node.text})"
        return node.text + "f" if node.type == "float" else node.text


WORK = (meaning.Basic, meaning.Call, meaning.Make, meaning.Sum, meaning.Count, meaning.Part, meaning.Text)      # more than + - * / of what is there


def plain(node):
    """A line that only works out numbers for this row: the kind in_lanes can do for eight rows at once."""
    if isinstance(node, meaning.Choose):
        return all(plain(n) for _, body in node.cases for n in body) and all(plain(n) for n in node.otherwise)
    return isinstance(node, meaning.SetLocal) and not node.fields or isinstance(node, meaning.SetMine)


LANES = 8                   # rows of an each that go side by side, see in_lanes
FEW_PLACES = 1024           # to spill into. That many are quickly added up for each piece, and of more it is rare that two cores want the same


def changed_fields(each):
    """What an each changes. If it has no fields, that is one with no name."""
    return list(dict.fromkeys((n.fields or [""])[0] for n in find_all(each.body, meaning.SetMine)))


JOIN_SIDE, JOIN_ROWS = 1, 2     # see threads.c, each_row_later_


class Touch:
    """What one `each` (or a change of a whole group) touches, for joining it with the ones right behind it (PLAN 21o).
    reads: {memory: True if only in its own row}. Memory, and not fields, so that both compilers decide the same."""

    def __init__(self, emitter, node):
        is_each = isinstance(node, meaning.Each)
        parts = [node.where, node.body] if is_each else [node.value, node.where]
        own = node.memory if is_each else node.target.memory
        row = node.place if is_each else None
        self.rows = (own, repr(node.where))
        self.reads, self.writes, self.fails = {own: True}, {own}, False
        moved = row is not None and any(n.name == row for n in find_all(parts, meaning.SetLocal))
        summed = {id(p) for s in find_all(parts, meaning.Sum) for p in find_all(s, meaning.Place)}
        for n in find_all(parts, object):
            if isinstance(n, meaning.Place):
                local = isinstance(n.index, meaning.Local) and n.index.name == row and not moved if is_each else n.index is None
                self.read(n.memory, local and id(n) not in summed)
                self.fails |= not (n.index is None or isinstance(n.index, meaning.Const))
            elif isinstance(n, meaning.Call):
                self.fails = True
                for inside in emitter.reached(n):
                    if isinstance(getattr(inside, "memory", None), str):
                        self.read(inside.memory, False)
            elif isinstance(getattr(n, "memory", None), str):
                self.read(n.memory, False)
            elif isinstance(n, meaning.Stop) or isinstance(n, meaning.Basic) and n.line:
                self.fails = True

    def read(self, memory, local):
        self.reads[memory] = self.reads.get(memory, True) and local

    def after(self, before):
        """'free' if it can go next to the one before, 'rows' if only in the same row, None if it has to wait for all of it."""
        clash, local = False, True
        for memory in before.writes:
            if memory in self.reads:
                clash, local = True, local and self.reads[memory]
            clash = clash or memory in self.writes
        for memory in self.writes:
            if memory in before.reads:
                clash, local = True, local and before.reads[memory]
        return "free" if not clash else "rows" if local else None


def join_runs(touches):
    """touches: of eaches right behind each other, None for one that cannot join. Gives a way for each: 0 alone, JOIN_SIDE if it begins a
    group, JOIN_ROWS if it goes in the group before it, and the runs as {first: last}. A group may only read what an earlier group writes
    or write what it touches, if it does not. In a group one may read what one before it writes, but only in its own row. Then they have
    the same rows, and none but the first may stop, or another message could come first."""
    ways, runs, at = [0] * len(touches), {}, 0
    while at < len(touches):
        if touches[at] is None:
            at += 1
            continue
        end, group = at + 1, at
        while end < len(touches) and touches[end] is not None:
            new = touches[end]
            if any(new.after(old) != "free" for old in touches[at:group]):
                break
            how = [new.after(old) for old in touches[group:end]]
            if None in how:
                break
            if "rows" in how:
                if new.fails or any(old.rows != new.rows for old in touches[group:end]):
                    break
                ways[end] = JOIN_ROWS
            else:
                group, ways[end] = end, JOIN_SIDE
            end += 1
        if end - at > 1:
            ways[at], runs[at] = JOIN_SIDE, end - 1
        else:
            ways[at] = 0
        at = end
    return ways, runs


def part_of(item, field):
    return f"{item}.{field}" if field else item


def is_list(node):
    return bool(node.group) and node.group.startswith(TOUCHING)


class Journey:
    """What goes to the GPU together: changes of memory `on gpu`, and `count`, `when`, variables and functions around those. Nobody may ask for something that was
    changed on the way, because it is not back yet."""

    def __init__(self, writer):
        self.writer, self.emitter, self.gpu = writer, writer.emitter, writer.emitter.gpu
        self.many, self.kernels, self.line = 0, {}, 0           # {id of a change: its Kernel}
        self.changed, self.asked = set(), []                    # memories, and values that the cores work out on the way

    def goes_with(self, node):
        """Does this statement go along? If not, nothing has happened."""
        known, kept, old = dict(self.writer.known), self.gpu.keep(), (dict(self.kernels), set(self.changed), list(self.asked), self.line)
        good = self.go(node, set()) and self.can_ask()
        self.writer.known = known
        if not good or not self.changed:
            self.gpu.back_to(kept)
            self.kernels, self.changed, self.asked, self.line = old
            return False
        self.many += 1
        return True

    def can_ask(self):
        for node in self.emitter.reached(self.asked):
            names = {getattr(node, "memory", None), getattr(node, "group", None)}
            if isinstance(node, (meaning.Outside, meaning.WholeGroup)) or names & self.changed or any(str(name).startswith(TOUCHING) for name in names):
                return False
        return True

    def go(self, node, mine):
        """mine: the variables that began on the way. Others have to stay as they are, or going around twice gives something else."""
        writer = self.writer
        if isinstance(node, (meaning.Each, meaning.SetPlace)):
            memory = node.memory if isinstance(node, meaning.Each) else node.target.memory
            if isinstance(node, meaning.SetPlace) and node.target.group is None or not self.emitter.module.groups[memory].on_gpu:
                return False
            from_source = {name: kind for name, kind in writer.known.items() if not re.fullmatch(r"temp\d+_v?", name)}
            kernel = self.gpu.try_kernel(writer.function, node, from_source)
            # The cores make the notes that find who is near, and those would be old after an earlier change.
            if not kernel or self.changed and kernel.near:
                return False
            self.asked += [value for _, _, value in kernel.wanted] + [value for values in writer.limits(node) for value, _ in values]
            self.kernels[id(node)] = kernel
            self.changed.add(memory)
            self.line = self.line or getattr(node, "line", 0) or getattr(getattr(node, "target", None), "line", 0)
            return True
        if isinstance(node, meaning.CountUp):
            self.asked += [node.first, node.last]
            writer.known[node.name] = "int32_t"
            return self.block(node.body, mine | {node.name})
        if isinstance(node, meaning.Choose):
            self.asked += [question for question, _ in node.cases]
            return all(self.block(body, mine) for body in [*[body for _, body in node.cases], node.otherwise or []])
        if isinstance(node, meaning.SetLocal) and mine:
            self.asked.append(node.value)
            if node.is_new:
                writer.known[node.name] = c_type(node.type)
            return node.is_new or node.name in mine
        if isinstance(node, meaning.Run):
            changes = isinstance(node.call, meaning.Call) and self.emitter.travels(node.call.name)
            if not changes:
                return False
            self.asked += [node.call.args, *changes[1]]
            self.changed |= changes[0]
            self.line = self.line or changes[2]
            return True
        return False

    def block(self, body, mine):
        known, mine = dict(self.writer.known), mine | {""}
        for node in body:
            if not self.go(node, mine):
                return False
            if isinstance(node, meaning.SetLocal) and node.is_new:
                mine = mine | {node.name}
        self.writer.known = known
        return True


class FunctionEmitter:
    def __init__(self, emitter, function):
        self.emitter = emitter
        self.function = function
        self.out = []
        self.temps = 0
        self.depth = 0
        self.at = function.line     # the line of plexi this is about
        self.inside = []            # lines that must run again for each row, before the value can be used
        self.trip = None            # {id of a change: Kernel} while writing one journey
        self.join_way = 0           # the each that is written now waits with the next ones: JOIN_SIDE or JOIN_ROWS
        self.gpu_along = False      # and on the GPU it need not wait for the ones before it
        self.sending = {}           # inside each: memory -> the box where new items wait
        self.spilling = {}          # inside each: (memory, field) -> the box of this piece, or None if everybody adds in memory itself
        self.sure = {}           # {id of a place: which one}, if it is there for sure. See surely.py
        self.lanes = set()          # inside in_lanes: the names that are one for each row, name[l_]
        self.before = []            # functions that do some rows of a group
        self.known = {p.name: c_type(p.type) for p in function.params}      # C variables those may need

    def lines(self):
        self.statements(self.function.body)
        text = "\n".join(self.out)            # hit(orc a, wall b) can be about what they are, and never look at b
        body = [f"    (void){p.name};" for p in self.function.params if not re.search(rf"\b{p.name}\b", text)] + \
            ["    " + line for line in self.out]
        part = "does_" if self.function.promises else ""
        lines = self.before + [self.lined(self.emitter.signature(self.function, part)), "{"] + body + ["}", ""]
        return lines + (self.checks() if part else [])

    def checks(self):
        """The two other parts of a function with promises."""
        function, name = self.function, f"{self.emitter.name}_{self.function.name}"
        self.out, args = [], [p.name for p in function.params]
        self.check([p for p in function.promises if p.is_expected])
        for before in function.before:
            self.statement(before)
        self.out += [f"(void){before.name};" for before in function.before]
        result = f"{c_type(function.returns)} result = " if function.returns else ""
        self.write(f"{result}{name}_does_({', '.join(args)});")
        self.check([p for p in function.promises if not p.is_expected])
        if result:
            self.write("return result;")
        back = "return " if result else ""
        return [self.lined(self.emitter.signature(function, "asked_")), "{", "    (void)asker_;", *["    " + line for line in self.out], "}", "",
                self.emitter.signature(function), "{", f"    {back}{name}_asked_({', '.join(args + [self.quoted('C code')])});", "}", ""]

    def check(self, promises):
        for promise in promises:
            self.write("if (PLEXI_CHECKS) {")
            self.depth += 1
            if promise.value.group:                 # about every item, so tell which one is wrong
                wrong, self.inside = self.temp(), []
                question = self.condition(promise.value, inside_loop=True)
                self.write(f"int32_t {wrong} = -1;", self.loop(promise.value.group), *["    " + line for line in self.inside],
                           f"    if (!({question})) {{", f"        {wrong} = row_;", "        break;", "    }", "}")
                self.write(f"if ({wrong} >= 0) {{", "    told_ told = {0};",
                           f"    tell_int_(&told, {self.quoted('the item of ' + self.emitter.module.shown[promise.value.group].removesuffix(' '))}, {wrong});")
            else:
                self.write(f"if (!({self.condition(promise.value)})) {{", "    told_ told = {0};")
            self.depth += 1
            for words, value in promise.shown:
                self.write(f"tell_{value.type}_(&told, {self.quoted(words)}, {self.value(value)});")
            verb = "expects" if promise.is_expected else "promises"
            where = "asker_" if promise.is_expected else self.quoted(self.line(promise.line))
            words = f"{self.emitter.module.shown.get(self.original(), self.original())} {verb} {promise.words}"
            self.write(f"broken_({where}, {self.quoted(words)}, &told);")
            self.depth -= 1
            self.write("}")
            self.depth -= 1
            self.write("}")

    def original(self):
        """The name without what together put behind it."""
        name = self.function.name
        return name[:-len("_turn_")] if name.endswith(("_turn_", "_past_")) else name

    def write(self, *lines):
        self.out += [self.lined("    " * self.depth + line) for line in lines]

    def lined(self, text):
        if not self.emitter.knows_lines:
            return text
        return f'#line {self.at} "{self.function.file}.plexi"\n{text}' if self.at else f'#line 1 "clock.c"\n{text}'

    def block(self, statements):
        outside = dict(self.known)
        self.depth += 1
        self.statements(statements)
        self.depth -= 1
        self.known = outside            # what began in here is gone after the }

    def temp(self):
        self.temps += 1
        return f"temp{self.temps}_"

    def line(self, number):
        file = self.function.file
        return f"line {number}" if file == "main" else f"{file}.plexi, line {number}"

    def where(self, name, number):
        """What a message needs if this goes wrong while running: which memory, and where in the source."""
        return f'"{self.emitter.module.shown[name]}", "{self.line(number)}"'

    # Statements

    def statement(self, node):
        outer, self.at = self.at, getattr(node, "line", self.at)
        outside = dict(self.known) if isinstance(node, (meaning.InOrder, meaning.InPairs, meaning.Find)) else None
        self.any_statement(node)
        self.at = outer
        self.known = self.known if outside is None else outside         # the names that it gave are gone after it

    def any_statement(self, node):
        """A loop knows what leave has to do in it: break, or a goto when something else than a question stands in between"""
        if isinstance(node, meaning.Leave):
            around = self.around[-1]
            if around[0]:
                self.write("break;")
            else:
                self.write(f"goto {self.way_out()};")
            return
        if not isinstance(node, (meaning.CountUp, meaning.Repeat, meaning.InOrder, meaning.Find, meaning.Load, meaning.Save, meaning.Each, meaning.InPairs)):
            self.one_statement(node)
            return
        kept = self.around
        mine = [isinstance(node, (meaning.CountUp, meaning.Repeat, meaning.InOrder)), None]
        self.around = [*kept, mine]
        self.one_statement(node)
        self.around = kept
        if mine[1]:
            self.write(f"{mine[1]}:;")

    around = ()

    def way_out(self):
        loop = next(one for one in reversed(self.around) if one[0])
        loop[1] = loop[1] or self.temp()
        return loop[1]

    def one_statement(self, node):
        if isinstance(node, meaning.Return):
            self.write(f"return {self.value(node.value)};")
        elif isinstance(node, meaning.Run):
            self.write(f"{self.value(node.call)};")
        elif isinstance(node, meaning.SetLocal):
            kind = "MAYBE " * bool(self.sure) + c_type(node.type) + " " if node.is_new and node.name not in self.lanes else ""
            if not node.fields:
                self.known[node.name] = c_type(node.type)
            self.write(f"{kind}{'.'.join([self.lane(node.name), *node.fields])} = {self.value(node.value)};")
        elif isinstance(node, meaning.Remove):
            self.remove(node)
        elif isinstance(node, meaning.Clear):
            self.write(f"{node.memory}_filled_ = 0;", *self.emitter.moved(node.memory))
        elif isinstance(node, meaning.Spill):
            self.spill(node)
        elif isinstance(node, meaning.DropLast):
            self.write(f"{node.memory}_filled_--;", *self.emitter.moved(node.memory))
        elif isinstance(node, meaning.Reset):
            start = self.emitter.module.starts[node.memory]
            whole = [f"memset(&{node.memory}_items_, 0, sizeof {node.memory}_items_);"]
            if start:
                whole = [self.loop(node.memory), f"    {node.memory}_items_[row_] = {self.emitter.constant(start)};", "}"]
            self.write(*whole, *self.emitter.moved(node.memory))
        elif isinstance(node, meaning.Together):
            self.together(node)
        elif isinstance(node, meaning.Repeat):
            self.repeat(node)
        elif isinstance(node, meaning.CountUp):
            self.count_up(node)
        elif isinstance(node, meaning.Add):
            self.add(node)
        elif isinstance(node, meaning.AddText):
            words, room = self.temp(), self.emitter.module.groups[node.memory].count
            self.write(f"const text {words} = {self.value(node.value)};",
                       f"full_({node.memory}_filled_ + {words}.count - 1, {room}, {self.where(node.memory, node.line)});",
                       f"memcpy({node.memory}_items_ + {node.memory}_filled_, {words}.start, (size_t){words}.count);",
                       f"{node.memory}_filled_ += {words}.count;")
        elif isinstance(node, meaning.Load):
            self.load(node)
        elif isinstance(node, meaning.Ahead):
            self.ahead(node)
        elif isinstance(node, meaning.Landed):
            self.landed(node)
        elif isinstance(node, meaning.Save):
            self.save(node)
        elif isinstance(node, meaning.Stop):
            self.stop(node)
        elif isinstance(node, meaning.InOrder):
            self.in_order(node)
        elif isinstance(node, meaning.Find):
            self.find(node)
        elif isinstance(node, meaning.InPairs):
            self.in_pairs(node)
        elif isinstance(node, meaning.Each):
            self.maybe_on_gpu(node, node.memory, self.each)
        elif isinstance(node, meaning.SetMine):
            self.write(f"{'.'.join([self.lane(node.item)] + node.fields)} = {self.value(node.value)};")
        elif isinstance(node, meaning.Choose):
            self.choose(node.cases, node.otherwise)
        elif node.target.group is None:
            value = self.value(node.value)
            index = self.index(node.target)
            if not index.isdigit():         # work it out once, even when it is used once per field
                name = self.temp()
                self.write(f"const int32_t {name} = {index};")
                index = name
            self.write(*self.store(node.target, index, value), *self.moved_by(node))
        else:
            self.maybe_on_gpu(node, node.target.memory, self.set_each)

    # A journey to the GPU

    def statements(self, nodes):
        """What can go to the GPU and comes right after each other goes in one journey, because the trip takes longer than most work."""
        if not (self.emitter.gpu and self.trip is None):
            self.in_runs(nodes)
            return
        waiting = list(nodes)
        while waiting:
            journey = Journey(self)
            if self.emitter.gpu and self.trip is None:
                while journey.many < len(waiting) and journey.goes_with(waiting[journey.many]):
                    pass
            if journey.kernels:
                self.one_journey(waiting[:journey.many], journey)
                waiting = waiting[journey.many:]
            else:
                self.statement(waiting.pop(0))

    def one_journey(self, nodes, journey):
        """See gpu.c. The first time around everything is said to the GPU, and the second time the cores do what is left. Mostly there is only one time."""
        known, made = dict(self.known), list(journey.kernels.values())
        self.emitter.gpu.begins.add((self.function.file, journey.line))
        self.write(*dict.fromkeys(self.emitter.near_ready(name) for kernel in made for name in kernel.near), "{")
        self.depth += 1
        self.before += ["#ifdef PLEXI_GPU_HERE", *[line for kernel in made for line in kernel.before()], "#endif"]
        size = " + ".join(kernel.size() for kernel in made) or "1"
        self.write("#ifdef PLEXI_GPU_HERE", "static race_ race_here_;", "bool is_mine_;",
                   f"for (int way_ = first_way_(&race_here_, {size}, &is_mine_); way_ != AT_HOME_; way_ = next_way_(&race_here_, is_mine_))", "#endif", "{")
        self.depth += 1
        self.trip = journey.kernels
        self.in_runs(nodes)
        self.trip = None
        self.depth -= 1
        self.write("}")
        self.depth -= 1
        self.known = known              # what was worked out on the way is gone after the }
        self.write("}")

    def in_runs(self, nodes):
        """Eaches right behind each other that do not wait for each other are joined: the cores wait once for all of them (PLAN 21o)."""
        ways, runs = join_runs([self.joins(node) for node in nodes])
        window = []                     # kernels on the GPU since the last one that waits
        for at, node in enumerate(nodes):
            kernel = (self.trip or {}).get(id(node))
            along = bool(kernel and window and ways[at] == JOIN_SIDE and at not in runs)
            # If one of those goes wrong, the cores do all of them again. That is only the same if nothing went wrong, or none looks at what was there
            along = along and (not any(k.can_fail for k in window + [kernel]) or all(k.can_again for k in window + [kernel]))
            window = window + [kernel] if along else [kernel] if kernel else []
            self.gpu_along = along
            self.join_way = ways[at]
            self.statement(node)
            self.join_way = 0
            if at in runs:
                lines = [getattr(n, "line", 0) or getattr(getattr(n, "target", None), "line", 0) for n in nodes[at:runs[at] + 1]]
                self.emitter.joined.append((self.function.file, list(zip(lines, ways[at:runs[at] + 1]))))
            if at in runs.values():
                self.write("each_rows_now_();")

    def joins(self, node):
        """What it touches, if it is an each that can be joined with others: it does nothing before or after its rows, but for its own."""
        emitter = self.emitter
        if isinstance(node, meaning.Each):
            body = [node.where, node.body]
            name = node.memory
            looks = (meaning.Place, meaning.InOrder, meaning.Find, meaning.InPairs, meaning.Part)
            if node.others or any(find_all(body, (meaning.Add, meaning.Spill))) or emitter.all_ready(body) or \
                    any(isinstance(n, looks) and n.memory == name for n in emitter.reached(body)):
                return None
        elif isinstance(node, meaning.SetPlace) and node.target.group is not None:
            name = node.target.memory
            if node.names or any(n.group == name for n in find_all(node.value, meaning.Sum)):
                return None
        else:
            return None
        if name.startswith(TOUCHING) or emitter.moved(name):
            return None
        return Touch(emitter, node)

    def share(self, worker, given, count, weight, took, first="0", way=0):
        """The call that lets the cores do the rows. In a run of joined eaches it only writes them down, and each_rows_now_ does all."""
        if way:
            return f"each_row_later_({worker}, {'&given_' if given else 'NULL'}, {'sizeof given_' if given else '0'}, {first}, {count}, {weight}, &{took}, {way});"
        return f"each_row_({worker}, {'&given_' if given else 'NULL'}, {count}, {weight}, &{took});"

    def maybe_on_gpu(self, node, memory, on_cores):
        kernel = (self.trip or {}).get(id(node))
        if not kernel:
            on_cores(node)
            return
        self.write("#ifdef PLEXI_GPU_HERE", "if (way_ == BY_GPU_) {")
        self.depth += 1
        along, self.gpu_along = self.gpu_along, False
        self.write(*kernel.setup(self, along), "gpu_add_(gpu_code_, &gpu_work_here_);", *self.moved_after(node, memory))
        self.depth -= 1
        self.write("} else", "#endif", "if (my_turn_()) {")
        self.depth += 1
        on_cores(node)
        self.depth -= 1
        self.write("}")

    def moved_after(self, node, memory):
        """The cores say this too, but they may not have done anything."""
        if isinstance(node, meaning.SetPlace):
            return self.moved_by(node)
        return list(dict.fromkeys(line for f in changed_fields(node) for line in self.emitter.moved(memory, f or None)))

    def each(self, node):
        """A function that does some of the items, like for any other change of a whole group. If they look at each other,
        what is new is kept apart until everyone is done."""
        emitter, name, kind = self.emitter, node.memory, c_type(node.type)
        way, self.join_way = self.join_way, 0          # what is inside is not joined with what comes after this
        self.write(*emitter.all_ready([node.where, node.body]))
        self.equally_long(node)
        fields = changed_fields(node)
        sends = list(dict.fromkeys(n.memory for n in find_all(node.body, meaning.Add)))
        look = (meaning.Place, meaning.InOrder, meaning.Find, meaning.InPairs, meaning.Part)
        is_apart = bool(fields) and any(isinstance(n, look) and n.memory == name for n in emitter.reached([node.where, node.body]))
        worker = f"{self.function.name}_rows{len(self.before)}_"
        self.before.append("")                  # keeps this place, because inside there can be more
        place_in_before = len(self.before) - 1
        outer, self.out, depth, self.depth = self.out, [], self.depth, 2
        known, self.known = self.known, dict(self.known)
        self.sending = {memory: f"box{i}_" for i, memory in enumerate(sends)}
        spills = {(n.memory, tuple(n.fields)): n for n in find_all(node.body, meaning.Spill)}
        outer_spills, self.spilling = self.spilling, {}
        for at, (memory, spot) in enumerate(spills):            # few places: every piece has its own, or all cores wait for one line of memory
            room = emitter.module.groups[memory].count or 1
            self.spilling[memory, spot] = f"spill{at}_" if room <= FEW_PLACES else None
        row = node.place or "row_"
        self.known |= {row: "int32_t", node.item: kind}
        self.write(f"MAYBE {kind} {node.item} = {emitter.whole_item(name, row)};", *[line.strip() for line in self.others(node, row)])
        if node.where:
            self.write(f"if ({self.condition(node.where)}) {{")
            self.block(node.body)
        else:
            self.write("{")
            self.block(node.body)
        store = [f"{worker}new_[{row}].{f or 'all_'} = {part_of(node.item, f)};" if is_apart else f"{emitter.location(name, row, [f] * bool(f))} = {part_of(node.item, f)};" for f in fields]
        self.write(*([] if is_apart else ["    " + line for line in store]), "}", *(store if is_apart else []))
        body, self.out, self.depth, self.known, sending = self.out, outer, depth, known, self.sending
        self.sending = {}
        spilling, self.spilling = self.spilling, outer_spills
        few = [(memory, spot, box, emitter.module.groups[memory].count or 1) for (memory, spot), box in spilling.items() if box]
        text = "\n".join(body)
        given = [v for v in known if re.search(rf"(?<![\w.]){v}(?!\w)", text) and v not in (row, node.item, *[o.item for o in node.others])]
        rows = self.rows_of(node)
        if rows:
            known = known | {"first_": "int32_t"}
            given.append("first_")
        made = [f"static boxes_ {worker}{box};" for box in sending.values()]
        for _, _, box, room in few:
            made.append(f"static int32_t {worker}{box}[MOST_PIECES_][{room}];\nstatic atomic_int {worker}{box}used;")
        if is_apart:
            types = {"": kept_type(node.type)} | {f.name: kept_type(f.type) for f in emitter.module.layouts.get(node.type, [])}
            inside, room = " ".join(f'{types[f]} {f or "all_"};' for f in fields), emitter.module.groups[name].count
            if emitter.is_big(name):
                made += [emitter.ask(f"{worker}new_big_", f"struct {{ {inside} }} rows[{room}];", emitter.module.shown[name]), f"#define {worker}new_ (*{worker}new_big_).rows"]
            else:
                made.append(f"static struct {{ {inside} }} {worker}new_[{room}];")
        if given:
            made.append(f"typedef struct {{ {' '.join(f'{known[v]} {v};' for v in given)} }} {worker}given;")
        taken = [f"    MAYBE const {known[v]} {v} = ((const {worker}given *)given_)->{v};" for v in given]
        lanes = None if (sending or spilling or is_apart or node.others) else self.in_lanes(node, worker, row, kind, fields, known, taken, rows)
        made += [f"static void {worker}{'one_' * bool(lanes)}(int32_t from_, int32_t to_, MAYBE const void *given_)", "{", *taken,
                 *[f"    box_of_ *{box} = open_box_(&{worker}{box}, from_);" for box in sending.values()],
                 *[f"    int32_t *{box} = memset({worker}{box}[atomic_fetch_add(&{worker}{box}used, 1)], 0, sizeof *{worker}{box});" for _, _, box, _ in few],
                 f"    for (int32_t {row} = from_ + first_; {row} < to_ + first_; {row}++) {{" if rows else f"    for (int32_t {row} = from_; {row} < to_; {row}++) {{"]
        self.before[place_in_before] = "\n".join([self.lined(line) for line in made] + body + [self.lined(line) for line in ("    }", "}", "")] + (lanes or []))
        took, room = self.temp(), f"{name}_filled_"
        if rows:
            here, room = self.temp(), self.temp()
            self.write("{", f"const rows_ {here} = {rows};", f"const int32_t first_ = {here}.first, {room} = {here}.count;")
        self.write("{", f"    static int64_t {took};")
        if given:
            self.write(f"    const {worker}given given_ = {{{', '.join(given)}}};")
        self.write("    " + self.share(worker, given, room, 8, took, "first_" if rows else "0", way), "}")
        for memory, field, box, room in few:
            piece, at = self.temp(), self.temp()
            self.write(f"for (int {piece} = 0, all_ = atomic_exchange(&{worker}{box}used, 0); {piece} < all_; {piece}++) {{",
                       f"    for (int32_t {at} = 0; {at} < {memory}_filled_; {at}++) {{", f"        {emitter.location(memory, at, list(field))} += {worker}{box}[{piece}][{at}];", "    }", "}")
        for memory, field in spilling:
            self.write(*emitter.moved(memory, field[0] if field else None))
        if is_apart:
            self.each_row(name, [f"{emitter.location(name, 'row_', [f] * bool(f))} = {worker}new_[row_].{f or 'all_'};" for f in fields], room if rows else None)
        if rows:
            self.write("}")
        self.write(*dict.fromkeys(line for f in fields for line in emitter.moved(name, f or None)))
        for memory, box in sending.items():
            self.empty_boxes(memory, f"{worker}{box}", next(n.line for n in find_all(node.body, meaning.Add) if n.memory == memory))

    def in_lanes(self, node, worker, row, kind, fields, known, taken, rows):
        """Eight rows side by side, when a row works out a few numbers, adds up in a count, and keeps what came out:

            each to_ask as me at i {  a = ...  b = ...  total = 0.0  count here below spots { total = total + asks.(a + here * 128).blame * calm1.(b + here * 128).is }  matters = total }

        One row after the other reads one number in every line of memory, and the next row reads the one beside it. So the count goes
        round once, and inside it the eight rows each take their next number: eight that lie side by side, in one vector. Every row adds
        in the same order as before, so the answer is the same to the last bit. The rows of an each do not look at each other, and the
        compiler knows who reads what, so nobody can tell. If a place could be outside, those eight rows go the ordinary way.
        The C for that, or None if this each is not like that."""
        body = node.body
        counts = [at for at, n in enumerate(body) if isinstance(n, meaning.CountUp)]
        if len(counts) != 1:
            return None
        count = body[counts[0]]
        pre, post = body[:counts[0]], body[counts[0] + 1:]
        if not all(plain(n) for n in pre + count.body + post):
            return None
        if any(find_all(body, (meaning.Call, meaning.Each, meaning.Find, meaning.InOrder, meaning.InPairs, meaning.Sum, meaning.Outside))) or len(list(find_all(body, meaning.CountUp))) != 1:
            return None
        lanes = {row, node.item} | {n.name for n in find_all(pre + post, meaning.SetLocal)}
        if any(n.name in lanes for n in find_all([count.first, count.last], meaning.Local)) or count.name in lanes:
            return None
        inner = {n.name for n in find_all(count.body, meaning.SetLocal) if n.is_new}
        if inner & lanes:
            return None
        types = {row: "int32_t", node.item: kind} | {n.name: c_type(n.type) for n in find_all(pre + post, meaning.SetLocal)}
        saved = self.out, self.depth, self.known, self.lanes, self.sure
        self.out, self.depth, self.known, self.lanes = [], 1, dict(known) | types, lanes
        try:
            surely = Surely(count, self.value)
            asks = surely.look()
            if not asks:
                return None
            at, end, begin, last, fine = self.temp(), self.temp(), self.temp(), self.temp(), self.temp()
            self.write(f"const int32_t {end} = {self.value(count.last)};", f"const int64_t {begin} = {self.value(count.first)}, {last} = {end}{' - 1LL' if count.is_below else ''};",
                       f"int32_t from_lanes_ = from_;", f"for (; from_lanes_ + {LANES} <= to_; from_lanes_ += {LANES}) {{")
            self.depth += 1
            self.write(*[f"MAYBE {types[name]} {name}[{LANES}];" for name in types], f"bool {fine} = true;", f"for (int l_ = 0; l_ < {LANES}; l_++) {{")
            self.write(f"    {row}[l_] = from_lanes_ + l_{' + first_' * bool(rows)};", f"    {node.item}[l_] = {self.emitter.whole_item(node.memory, f'{row}[l_]')};")
            if node.where:                  # a row that is not asked for, and the eight go the ordinary way
                self.write(f"    {fine} = {fine} && ({self.condition(node.where)});")
            self.block(pre)
            text = " && ".join(asks).replace("FIRST_", begin).replace("LAST_", last)
            self.write(f"    {fine} = {fine} && ({begin} > {last} || ({text}));", "}",
                       f"if (!{fine}) {{", f"    {worker}one_(from_lanes_, from_lanes_ + {LANES}, given_);", "    continue;", "}")
            self.write(f"for (int64_t {at} = {begin}; {at} {'<' if count.is_below else '<='} {end}; {at}++) {{", f"    MAYBE const int32_t {count.name} = (int32_t){at};",
                       f"    for (int l_ = 0; l_ < {LANES}; l_++) {{")
            self.sure = {place: text.replace("J_", at) for place, text in surely.sure.items()}
            self.known[count.name] = "int32_t"
            self.depth += 1
            self.block(count.body)
            self.depth -= 1
            self.sure = {}
            self.write("    }", "}", f"for (int l_ = 0; l_ < {LANES}; l_++) {{")
            self.block(post)
            self.write(*[f"    {self.emitter.location(node.memory, f'{row}[l_]', [f] * bool(f))} = {part_of(f'{node.item}[l_]', f)};" for f in fields], "}")
            self.depth -= 1
            self.write("}", f"if (from_lanes_ < to_) {{", f"    {worker}one_(from_lanes_, to_, given_);", "}")
            lines = self.out
        finally:
            self.out, self.depth, self.known, self.lanes, self.sure = saved
        return [self.lined(line) for line in (f"static void {worker}(int32_t from_, int32_t to_, MAYBE const void *given_)", "{", *taken)] + lines + [self.lined("}"), ""]

    def spill(self, node):
        place = meaning.Place(node.memory, node.index, node.fields, "int", None, node.line)
        row, value = self.temp(), self.value(node.value)
        self.write(f"const int32_t {row} = {self.index(place)};")
        here = self.emitter.location(node.memory, row, node.fields)
        box = self.spilling.get((node.memory, tuple(node.fields)), "")
        if box:
            self.write(f"{box}[{row}] += {value};")
        elif box is None:
            self.write(f"__atomic_fetch_add(&{here}, {value}, __ATOMIC_RELAXED);")
        else:
            self.write(f"{here} += {value};", *self.emitter.moved(node.memory, node.fields[0] if node.fields else None))

    def empty_boxes(self, name, boxes, line):
        kind, item = c_type(self.emitter.module.groups[name].type), self.temp()
        count, at, box = self.temp(), self.temp(), self.temp()
        self.write(f"for (int {at} = 0, {count} = sort_boxes_(&{boxes}); {at} < {count}; {at}++) {{",
                   f"    for (int32_t {box} = 0; {box} < {boxes}.boxes[{at}].count; {box}++) {{",
                   f"        const {kind} {item} = ((const {kind} *)(const void *){boxes}.boxes[{at}].bytes)[{box}];")
        self.depth += 2
        self.append(name, item, line)
        self.depth -= 2
        self.write("    }", "}")

    def add(self, node):
        name, group = node.memory, self.emitter.module.groups[node.memory]
        if name in self.sending:
            item = self.temp()
            self.write(f"const {c_type(group.type)} {item} = {self.value(node.value)};",
                       f"put_in_box_({self.sending[name]}, &{item}, sizeof {item});")
            return
        item = self.temp()
        self.write(f"const {c_type(group.type)} {item} = {self.value(node.value)};")
        self.append(name, item, node.line)

    def append(self, name, item, line):
        group = self.emitter.module.groups[name]
        if self.emitter.reads and name.endswith("_") and not self.function.name.endswith("_turn_"):
            sender = "you" if self.function.name == "player_does" else self.function.file
            self.write(*self.emitter.tells(name, item, sender))
        self.write(f'full_({name}_filled_, {group.count}, {self.where(name, line)});',
                   *self.emitter.write_item(name, f"{name}_filled_", item), f"{name}_filled_++;",
                   *[f"named_one_more_(&{name}_names_, {name}_filled_ - 1, {name}_mixed_({name}_filled_ - 1));"] * (
                       name in self.emitter.named), *self.emitter.moved(name, is_added=True))

    def file_name(self, node):
        """Write down the pieces of a file name. Return what C needs to know about them."""
        name = self.temp()
        pieces = ", ".join(f"{{.words = {self.value(p)}}}" if p.type == "text" else
                           f"{{.number = {self.value(p)}, .is_number = true}}" for p in node.path)
        self.write(f"const piece_ {name}[] = {{{pieces}}};")
        return f"{name}, {len(node.path)}"

    def load_everything(self, node):
        path = self.file_name(node)
        self.write(f'if (!load_everything_({path}, everything_, MEMORIES_, "{self.line(node.line)}")) {{')
        self.block(node.otherwise)
        self.write("}")

    def save_everything(self, node):
        path, full_name, file = self.file_name(node), self.temp(), self.temp()
        self.write(f"char {full_name}[LONGEST_NAME_];",
                   f"FILE *{file} = save_start_({full_name}, {path}, everything_shape_, everything_size_());",
                   f"if ({file}) {{", f"    everything_write_({file});", "}", f"if (!save_end_({full_name}, {file})) {{")
        self.block(node.otherwise)
        self.write("}")

    def load(self, node):
        if node.memory == EVERYTHING:
            self.load_everything(node)
            return
        name, group = node.memory, self.emitter.module.groups[node.memory]
        kind, most = kept_type(group.type), group.count or 1
        if node.after is not None:
            after = self.temp()
            self.write(f"const {c_type(node.after.type)} {after} = {self.value(node.after)};",
                       f"if (load_after_({self.file_name(node)}, {after}, &{self.emitter.location(name, 0, [])}, sizeof({kind}), {most}, {str(group.is_room).lower()}, &{name}_filled_)) {{",
                       *["    " + line for line in self.emitter.moved(name)], "} else {")
            self.block(node.otherwise)
            self.write("}")
            return
        path, found, items, item = self.file_name(node), self.temp(), self.temp(), self.temp()
        self.write(f"int32_t {found};",
                   f"uint8_t *{items} = load_({path}, {self.emitter.shape(group.type)}, sizeof({kind}), "
                   f'{0 if group.is_room else most}, {most}, &{found}, "{self.line(node.line)}");',
                   f"if ({items}) {{", f"    {name}_filled_ = {found};", "    " + self.loop(name),
                   f"        {kind} {item};",
                   f"        memcpy(&{item}, {items} + (size_t)row_ * sizeof {item}, sizeof {item});",
                   *["        " + line for line in self.emitter.write_item(name, "row_", item)],
                   "    }", f"    free({items});", *["    " + line for line in self.emitter.moved(name)], "} else {")
        self.block(node.otherwise)
        self.write("}")

    def ahead(self, node):
        """The file begins to come into the other half, on a thread of its own. See ahead_start_ in files.c"""
        name, group = node.memory, self.emitter.module.groups[node.memory]
        after = self.temp()
        self.write(f"const {c_type(node.after.type)} {after} = {self.value(node.after)};",
                   f"ahead_start_(&{name}_ahead_, {self.file_name(node)}, {after}, {name}_other_, sizeof({kept_type(group.type)}), {group.count or 1});")

    def landed(self, node):
        """Here it has come. Then the halves swap: what was read is what the program sees, and the other half is free for the next one"""
        name = node.memory
        self.write(f"if (ahead_landed_(&{name}_ahead_, &{name}_filled_)) {{", f"    {name}_now_ = {name}_other_;",
                   *["    " + line for line in self.emitter.moved(name)], "} else {")
        self.block(node.otherwise)
        self.write("}")

    def save(self, node):
        if node.memory == EVERYTHING:
            self.save_everything(node)
            return
        name, kind = node.memory, self.emitter.module.groups[node.memory].type
        path, full_name, file, item = self.file_name(node), self.temp(), self.temp(), self.temp()
        self.write(f"char {full_name}[LONGEST_NAME_];",
                   f"FILE *{file} = save_start_({full_name}, {path}, {self.emitter.shape(kind)}, {name}_filled_);",
                   self.loop(name)[:-1].replace("; row_ <", f"; {file} && row_ <") + "{",
                   f"    const {kept_type(kind)} {item} = {self.emitter.whole_item(name, 'row_')};",
                   f"    fwrite(&{item}, sizeof {item}, 1, {file});", "}",
                   f"if (!save_end_({full_name}, {file})) {{")
        self.block(node.otherwise)
        self.write("}")

    def moved_by(self, node):
        return self.emitter.moved(node.target.memory, node.target.fields[0] if node.target.fields else None)

    def stop(self, node):
        if node.memory is not None:
            self.write(f'fprintf(stderr, "%s: %.*s\\n", {self.quoted(self.line(node.line))}, (int){node.memory}_filled_, (const char *){node.memory}_items_);', "exit(1);")
            return
        self.write(f'fprintf(stderr, "%s: %s\\n", {self.quoted(self.line(node.line))}, {self.quoted(node.message)});', "exit(1);")

    def in_order(self, node):
        place = node.place or self.temp()
        self.known |= {place: "int32_t", node.item: c_type(node.type)}
        self.equally_long(node)
        if node.nearest:
            self.in_turns(node, place)
            return
        self.write(f"for (int32_t {place} = 0; {place} < {node.memory}_filled_; {place}++) {{",
                   f"    MAYBE const {c_type(node.type)} {node.item} = {self.emitter.whole_item(node.memory, place)};", *self.others(node, place))
        if node.where:
            self.depth += 1
            self.write(f"if (!({self.condition(node.where)})) continue;")
            self.depth -= 1
        self.block(node.body)
        self.write("}")

    def equally_long(self, node):
        for other in node.others:
            self.known[other.item] = c_type(other.type)
            if not other.is_sure:
                shown = self.emitter.module.shown
                self.write(f'equally_long_({node.memory}_filled_, {other.memory}_filled_, "{shown[node.memory]}", {self.where(other.memory, other.line)});')

    def others(self, node, place):
        return [f"    MAYBE const {c_type(o.type)} {o.item} = {self.emitter.whole_item(o.memory, place)};" for o in node.others]

    def in_turns(self, node, place):
        """Who comes and who comes first is decided before the first one comes."""
        near = node.nearest if isinstance(node.nearest, meaning.NearestTo) else None
        turns, here, limit, turn = self.temp(), self.temp(), self.temp(), self.temp()
        items = [f"    MAYBE const {c_type(node.type)} {node.item} = {self.emitter.whole_item(node.memory, place)};", *self.others(node, place)]
        self.write("{")
        self.depth += 1
        if near:
            self.write(f"const vec3 {here} = {self.value(near.place)};")
            if near.within is not None:
                self.write(f"float {limit} = {self.value(near.within)};", f"{limit} = {limit} >= 0 ? {limit} * {limit} : -1.0f;")
            self.known |= {here: "vec3", limit: "float"}
        loop = f"for (int32_t {place} = 0; {place} < {node.memory}_filled_; {place}++) {{"
        if near and self.emitter.uses_near(node):
            loop = f"for (int32_t {place}; ({place} = near_next_(&{self.walk(node, here, limit)}, {limit})) >= 0;) {{"
        self.write(f"__attribute__((cleanup(drop_numbers_))) numbers_ {turns};", f"begin_numbers_(&{turns});", loop, *items)
        self.depth += 1
        if node.where:
            self.write(f"if (!({self.condition(node.where)})) continue;")
        if near:
            other = f"{node.item}.{near.field}"
            self.write(f"const vec3 {turn}v = {{{other}.x - {here}.x, {other}.y - {here}.y, {other}.z - {here}.z}};",
                       f"const float {turn} = {turn}v.x * {turn}v.x + {turn}v.y * {turn}v.y + {turn}v.z * {turn}v.z;",
                       *[f"if (!({turn} <= {limit})) continue;"] * (near.within is not None))
        else:
            self.write(f"const float {turn} = {self.value(node.nearest)};")
        self.write(f"give_number_(&{turns}, {turn}, {place});")
        self.depth -= 1
        self.write("}", f"sort_numbers_(&{turns});", f"for (int32_t {turn} = 0; {turn} < {turns}.count; {turn}++) {{",
                   f"    const int32_t {place} = {turns}.items[{turn}].at;", *items)
        self.block(node.body)
        self.write("}")
        self.depth -= 1
        self.write("}")

    def find(self, node):
        """Look first, and only then do something. So that may change the group it looked in."""
        name, kind = node.memory, c_type(node.type)
        found, best, at = self.temp(), self.temp(), self.temp()
        place = node.place or self.temp()
        self.known |= {place: "int32_t", node.item: kind, found: "int32_t", best: "float"}
        self.write("{")
        self.depth += 1
        if isinstance(node.nearest, meaning.NearestTo):
            self.find_near(node, found, best, at, place)
            return
        loop, same = self.named_loop(node, at) if node.names else (self.loop(name, at), None)
        self.write(f"int32_t {found} = -1;", *[f"float {best} = 0;"] * bool(node.nearest), loop,
                   f"    MAYBE const int32_t {place} = {at};",
                   f"    MAYBE const {kind} {node.item} = {self.emitter.whole_item(name, at)};")
        self.depth += 1
        if same:
            self.write(f"if (!({same})) continue;")
        if node.where:
            self.write(f"if (!({self.condition(node.where)})) continue;")
        if node.nearest:
            distance = self.temp()
            self.write(f"const float {distance} = {self.value(node.nearest)};",
                       f"if ({found} >= 0 && !({distance} < {best})) continue;", f"{best} = {distance};", f"{found} = {at};")
        else:
            self.write(f"{found} = {at};", "break;")
        self.depth -= 1
        self.write("}")
        self.what_was_found(node, found, place)

    def find_near(self, node, found, best, at, place):
        """The nearest to one place, and the first one if two are equally near."""
        name, kind, near = node.memory, c_type(node.type), node.nearest
        here, limit = self.temp(), self.temp()
        self.write(f"int32_t {found} = -1;", f"const vec3 {here} = {self.value(near.place)};")
        self.known |= {here: "vec3", limit: "float"}
        if near.within is None:
            self.write(f"const float {limit} = __builtin_inff();")
        else:
            self.write(f"float {limit} = {self.value(near.within)};", f"{limit} = {limit} >= 0 ? {limit} * {limit} : -1.0f;")
        self.write(f"float {best} = {limit};")
        same = None
        if node.names:
            loop, same = self.named_loop(node, at)
        elif self.emitter.uses_near(node):
            loop = f"for (int32_t {at}; ({at} = near_next_(&{self.walk(node, here, limit)}, {best})) >= 0;) {{"
        else:
            loop = self.loop(name, at)
        self.write(loop, f"    MAYBE const int32_t {place} = {at};", f"    MAYBE const {kind} {node.item} = {self.emitter.whole_item(name, at)};")
        self.depth += 1
        distance, other = self.temp(), f"{node.item}.{near.field}"
        self.write(f"const vec3 {distance}v = {{{other}.x - {here}.x, {other}.y - {here}.y, {other}.z - {here}.z}};",
                   f"const float {distance} = {distance}v.x * {distance}v.x + {distance}v.y * {distance}v.y + {distance}v.z * {distance}v.z;",
                   f"if (!({distance} < {best} || ({distance} == {best} && ({found} < 0 || {at} < {found})))) continue;")
        if same:
            self.write(f"if (!({same})) continue;")
        if node.where:
            self.write(f"if (!({self.condition(node.where)})) continue;")
        self.write(f"{best} = {distance};", f"{found} = {at};")
        self.depth -= 1
        self.write("}")
        self.what_was_found(node, found, place)

    def walk(self, node, here, limit):
        """Goes from what is near to what is far. Returns what C calls it."""
        name, walk, wanted = node.memory, self.temp(), "NULL"
        if node.nearest.kind is not None:
            wanted = self.temp()
            self.write(f"const int32_t {wanted} = {self.value(node.nearest.kind)};")
            wanted = f"&{wanted}"
        self.write(self.emitter.near_ready(name),
                   f"near_walk_ {walk} = near_begin_(&{name}_by_, {name}_filled_, {here}, {wanted}, {limit});")
        return walk

    def what_was_found(self, node, found, place):
        name, kind = node.memory, c_type(node.type)
        self.write(f"if ({found} >= 0) {{", f"    MAYBE const int32_t {place} = {found};",
                   f"    MAYBE const {kind} {node.item} = {self.emitter.whole_item(name, found)};")
        self.block(node.body)
        if node.otherwise:
            self.write("} else {")
            self.block(node.otherwise)
        self.write("}")
        self.depth -= 1
        self.write("}")

    def same_name(self, node, name, row):
        """Is this row the one that is asked for? The values are worked out once, before."""
        parts = []
        for field, value in zip(self.emitter.module.groups[name].names, node.names):
            kept = self.temp()
            self.write(f"const int32_t {kept} = {self.value(value)};")
            self.known[kept] = "int32_t"
            parts.append((self.emitter.location(name, row, [field]), kept))
        return " && ".join(f"{place} == {kept}" for place, kept in parts), [kept for _, kept in parts]

    def named_loop(self, node, row):
        """(a loop over all that may have this name, whether it really has)"""
        name = node.target.memory if isinstance(node, meaning.SetPlace) else node.memory
        same, kept = self.same_name(node, name, row)
        mixed = f"mix_name_({', '.join((kept + ['0', '0'])[:3])})"
        self.write(self.emitter.names_ready(name))
        return (f"for (int32_t {row} = first_named_(&{name}_names_, {name}_filled_, {mixed}); {row} >= 0; "
                f"{row} = next_named_(&{name}_names_, {name}_filled_, {row})) {{"), same

    def in_pairs(self, node):
        name, kind = node.memory, c_type(node.type)
        one, other = (place or self.temp() for place in node.places)
        self.known |= {one: "int32_t", other: "int32_t", node.items[0]: kind, node.items[1]: kind}
        at = self.temp()
        self.write(self.emitter.find_touching(name), self.loop(name, one),
                   f"    for (int32_t {at} = 0; {at} < {name}_near_.amount[{one}]; {at}++) {{",
                   f"        const int32_t {other} = touching_(&{name}_near_, {one})[{at}];",
                   f"        if ({other} < {one}) continue;",
                   *[f"        MAYBE const {kind} {item} = {self.emitter.whole_item(name, place)};"
                     for item, place in zip(node.items, (one, other))])
        self.depth += 1
        self.block(node.body)
        self.depth -= 1
        self.write("    }", "}")

    def together(self, node):
        for copy, original in node.copies:
            self.write(*self.emitter.copy_group(copy, original))
        # Several files can look for names in the same memory, so all of that must be ready before they start.
        self.write(*map(self.emitter.names_ready, sorted(self.emitter.named)))
        # What only its owner looks at can wait until it does, because it may move first.
        shared = {n.memory for f in self.emitter.module.functions for n in find_all(f, (meaning.Find, meaning.InOrder)) if self.emitter.uses_near(n)
                  and (f.file != self.emitter.module.owners[n.memory] or f.name.endswith("_past_"))}
        self.write(*map(self.emitter.near_ready, sorted(shared)))
        turns, took = self.temp(), self.temp()
        names = ", ".join(f"{self.emitter.name}_{name}" for name in node.turns)
        self.write(f"static void (*const {turns}[])(void) = {{{names}}};",
                   f"static int64_t {took}[{len(node.turns)}];",
                   f"run_together_({turns}, {len(node.turns)}, {took});")
        # Nothing was told while they were busy, because then the order would be different every time.
        files = [name.removesuffix("_update_turn_") for name in node.turns] if self.emitter.reads else []
        news = [(name, name, file) for file in files for name in self.emitter.module.groups if name.startswith(f"{file}_news_") and
                not name.endswith("_past_") and name not in self.emitter.module.hidden and self.emitter.module.owners[name] == file]
        mail = [(outbox, mailbox, outbox.removeprefix(f"{mailbox}from_")[:-1]) for outbox, mailbox in node.mail] if self.emitter.reads else []
        for place, name, sender in news + mail:
            self.write(self.loop(place), *self.emitter.tells(name, f"{place}_items_[row_]", sender), "}")
        for outbox, mailbox in node.mail:
            shown, room = self.emitter.module.shown[mailbox], self.emitter.module.groups[mailbox].count
            self.write(f'full_({mailbox}_filled_ + {outbox}_filled_ - 1, {room}, "{shown}", "delivering messages");',
                       f"memcpy({mailbox}_items_ + {mailbox}_filled_, {outbox}_items_, "
                       f"(size_t){outbox}_filled_ * sizeof *{outbox}_items_);",
                       f"{mailbox}_filled_ += {outbox}_filled_;", f"{outbox}_filled_ = 0;", *self.emitter.moved(mailbox))

    def repeat(self, node):
        # The question may need lines of its own, and those must run again every time round.
        self.write("for (;;) {")
        self.depth += 1
        self.write(f"if ({self.condition(node.until)}) break;")
        self.depth -= 1
        self.block(node.body)
        self.write("}")

    def count_up(self, node):
        """Counted with 64 bits, so it also ends if the last one is the biggest int there is."""
        at, end = self.temp(), self.temp()
        surely = Surely(node, self.value)
        asks = surely.look()
        self.write("{", f"    const int32_t {end} = {self.value(node.last)};")
        first = self.value(node.first)
        self.known[node.name] = "int32_t"
        self.depth += 1
        if asks:                            # see surely.py
            begin, last, fine = self.temp(), self.temp(), self.temp()
            asks = " && ".join(asks).replace("FIRST_", begin).replace("LAST_", last)
            self.write(f"const int64_t {begin} = {first}, {last} = {end}{' - 1LL' if node.is_below else ''};", f"const bool {fine} = {begin} > {last} || ({asks});", f"if ({fine}) {{")
            self.sure = {place: text.replace("J_", at) for place, text in surely.sure.items()}
            self.round(node, at, begin, end)
            self.sure = {}
            self.write("} else {")
            self.round(node, at, begin, end)
            self.write("}")
        else:
            self.round(node, at, first, end)
        self.depth -= 1
        self.write("}")
        del self.known[node.name]

    def round(self, node, at, first, end):
        self.write(f"for (int64_t {at} = {first}; {at} {'<' if node.is_below else '<='} {end}; {at}++) {{", f"    MAYBE const int32_t {node.name} = (int32_t){at};")
        self.block(node.body)
        self.write("}")

    def choose(self, cases, otherwise):
        question, body = cases[0]
        self.write(f"if ({self.condition(question)}) {{")
        self.block(body)
        if len(cases) > 1 or otherwise:
            self.write("} else {")
            self.depth += 1
            if len(cases) > 1:
                self.choose(cases[1:], otherwise)
            else:
                self.depth -= 1
                self.block(otherwise)
                self.depth += 1
            self.depth -= 1
        self.write("}")

    @staticmethod
    def quoted(text):
        return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'

    def store(self, target, index, value):
        if target.fields:
            return [f"{self.emitter.location(target.memory, index, target.fields)} = {value};"]
        name = self.temp()
        return [f"{c_type(target.type)} {name} = {value};", *self.emitter.write_item(target.memory, index, name)]

    @staticmethod
    def loop(group, row="row_"):
        return f"for (int32_t {row} = 0; {row} < {group}_filled_; {row}++) {{"

    def set_each(self, node):
        # Values that are the same for every item are worked out before the loop starts.
        # So the loop never sees memory it has already changed.
        name, kind = node.target.memory, c_type(node.target.type)
        way, self.join_way = self.join_way, 0
        self.inside = []
        value = self.value(node.value, inside_loop=True)
        question = self.condition(node.where, inside_loop=True) if node.where else None
        skip = [f"if (!({question})) continue;"] if question else []
        if node.names and not self.inside:
            loop, same = self.named_loop(node, "row_")
            self.write(loop, *["    " + line for line in [f"if (!({same})) continue;"] + skip
                               + self.store(node.target, "row_", value)], "}", *self.moved_by(node))
            return
        if node.names:
            skip = [f"if (!({self.same_name(node, name, 'row_')[0]})) continue;"] + skip
        if any(n.group == name for n in find_all(node.value, meaning.Sum)):
            # Items look at each other here, so keep the new values apart until all of them are known.
            new = f"(({kind} *){name}_near_.scratch)[row_]"
            self.each_row(name, skip + self.inside + [f"{new} = {value};"])
            self.each_row(name, skip + self.store(node.target, "row_", new))
        else:
            store = self.store(node.target, "row_", value)
            if self.can_always_write(node) and not self.inside:
                place = self.emitter.location(name, "row_", node.target.fields)
                skip, store = [], [f"{place} = ({question}) ? {value} : {place};"]
            self.each_row(name, skip + self.inside + store, way=way)
        self.write(*self.moved_by(node))

    def can_always_write(self, node):
        """Is it fine to write the old value where nothing changes? Nobody else looks at this memory now, so yes, if working out the new
        value can never go wrong. Then there is no jump for each row, and the processor can do several at once. C may not decide
        that by itself. Packed by item it is not faster, so there it stays as it is."""
        return bool(node.where) and not node.names and self.emitter.by_field(node.target.memory) and bool(node.target.fields) and \
            node.target.type in ("int", "float", "bool") and \
            not any(find_all(node.value, WORK)) and \
            all(n.group or isinstance(n.index, meaning.Const) for n in find_all(node.value, meaning.Place))

    def rows_of(self, node):
        """Only these rows have to be visited, as C. None if it is all of them."""
        first, end = self.limits(node)
        if not first and not end:
            return None
        both = lambda name, values: values[0] if len(values) == 1 else f"{name}({values[0]}, {both(name, values[1:])})"
        first, end = [[f"(int64_t){self.value(value)}{' + 1' * is_more}" for value, is_more in values] for values in (first, end)]
        return f"rows_between_({both('larger_', first or ['0'])}, {both('smaller_', end or [f'{node.memory}_filled_'])}, {node.memory}_filled_)"

    def limits(self, node):
        """each x at i where i >= a and i < b: gives [(a, False)], [(b, False)]. True is for one more: i > a begins at a + 1.
        Only what cannot go wrong counts, because it is worked out even if there are no rows."""
        if not isinstance(node, meaning.Each) or not node.place or not node.where:
            return [], []
        first, end, parts = [], [], [node.where]

        def is_sure(value):
            """The same for each row, and it can not go wrong."""
            if isinstance(value, meaning.Binary):
                return value.type == "int" and (value.op in ("+", "-", "*")) and is_sure(value.left) and is_sure(value.right)
            if isinstance(value, meaning.Basic) and value.name == "divided":
                return is_sure(value.args[0]) and isinstance(value.args[1], meaning.Const) and value.args[1].text.isdigit() and int(value.args[1].text) > 0
            if isinstance(value, meaning.Place):
                room = self.emitter.module.groups[value.memory]
                return value.memory != node.memory and value.group is None and isinstance(value.index, meaning.Const) and not room.is_room and \
                    value.index.text.isdigit() and int(value.index.text) < (room.count or 1)
            if isinstance(value, meaning.Local):
                return value.name not in (node.place, node.item, *[other.item for other in node.others])
            return isinstance(value, meaning.Const) or isinstance(value, meaning.Inside) and is_sure(value.value)

        while parts:
            part = parts.pop()
            if not isinstance(part, meaning.Binary):
                continue
            if part.op == "and":
                parts += [part.right, part.left]
                continue
            left, op, right = part.left, part.op, part.right
            if isinstance(right, meaning.Local) and right.name == node.place:
                left, op, right = right, {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "==": "=="}.get(op), left
            if isinstance(left, meaning.Local) and left.name == node.place and op in ("<", ">", "<=", ">=", "==") and is_sure(right):
                first += [(right, op == ">")] if op in (">", ">=", "==") else []
                end += [(right, op != "<")] if op in ("<", "<=", "==") else []
        return first, end

    def each_row(self, group, body, rows=None, way=0):
        """Rows do not depend on each other, so they go in a function that can do any part of them. rows is how many, from first_ on."""
        name = f"{self.function.name}_rows{len(self.before)}_"
        text = "\n".join(body)
        given = [v for v in self.known if re.search(rf"(?<![\w.]){v}(?!\w)", text)] + ["first_"] * bool(rows)
        kinds = self.known | {"first_": "int32_t"}
        if given:
            inside = " ".join(f"{kinds[v]} {v};" for v in given)
            self.before.append(f"typedef struct {{ {inside} }} {name}given;")
        self.before.append("\n".join(self.lined(line) for line in [
            f"static void {name}(int32_t from_, int32_t to_, MAYBE const void *given_)", "{",
            *[f"    MAYBE const {kinds[v]} {v} = ((const {name}given *)given_)->{v};" for v in given],
            "    for (int32_t row_ = from_ + first_; row_ < to_ + first_; row_++) {" if rows else "    for (int32_t row_ = from_; row_ < to_; row_++) {", *["        " + line for line in body], "    }", "}", ""] if line or not self.emitter.knows_lines))
        took = self.temp()
        self.write("{", f"    static int64_t {took};")
        if given:
            self.write(f"    const {name}given given_ = {{{', '.join(given)}}};")
        self.write("    " + self.share(name, given, rows or f'{group}_filled_', 1, took, "first_" if rows else "0", way), "}")

    def remove(self, node):
        name = node.memory
        parts = [self.same_name(node, name, "row_")[0]] if node.names else []
        parts += [self.condition(node.where, inside_loop=True)] if node.where else []
        where = " && ".join(f"({p})" for p in parts) if len(parts) > 1 else parts[0]
        kept, item = self.temp(), self.temp()
        self.write(f"int32_t {kept} = 0;", self.loop(name), f"    if (!({where})) {{",
                     f"        if ({kept} != row_) {{",
                     f"            {c_type(self.emitter.module.groups[name].type)} {item} = "
                     f"{self.emitter.whole_item(name, 'row_')};",
                   *["            " + line for line in self.emitter.write_item(name, kept, item)],
                   "        }", f"        {kept}++;", "    }", "}", f"{name}_filled_ = {kept};",
                   *self.emitter.moved(name))

    # Expressions

    def condition(self, node, inside_loop=False):
        """A value going straight into ( ), so it needs none of its own. clang warns about ((a == b))."""
        text = self.value(node, inside_loop)
        is_wrapped = isinstance(node, meaning.Binary) and text.startswith("(")
        return text[1:-1] if is_wrapped else text

    def value(self, node, inside_loop=False):
        simple = isinstance(node, (meaning.Const, meaning.Local))
        if inside_loop and node.group is None and not simple:
            text = self.value(node)
            name = self.temp()
            self.write(f"const {c_type(node.type)} {name} = {text};")
            self.known[name] = c_type(node.type)
            return name
        return getattr(self, "value_" + type(node).__name__.lower())(node, inside_loop)

    def value_const(self, node, _):
        return self.emitter.constant(node)

    def value_local(self, node, _):
        return self.lane(node.name)

    def lane(self, name):
        return f"{name}[l_]" if name in self.lanes else name

    def value_inside(self, node, inside_loop):
        return ".".join([self.value(node.value, inside_loop)] + node.fields)

    def value_place(self, node, _):
        index = "other_" if is_list(node) else "row_" if node.group else self.index(node)
        if node.fields:
            return self.emitter.location(node.memory, index, node.fields)
        if node.group is None and id(node) not in self.sure:
            # The index may do work, so hand it to a function that uses it once.
            return f"{self.emitter.name}_{node.memory}_get({index})"
        return self.emitter.whole_item(node.memory, index)

    def value_text(self, node, _):
        return f"(text){{(const uint8_t *){self.quoted(node.text)}, {len(node.text.encode())}}}"

    def value_count(self, node, _):
        return f"{node.memory}_filled_"

    def value_part(self, node, _):
        return (f"part_({node.memory}_items_, {node.memory}_filled_, {self.value(node.start)}, "
                f'{self.value(node.length)}, {self.where(node.memory, node.line)})')

    def index(self, place):
        """The index as C, checked unless it is known to be in range."""
        is_fixed = isinstance(place.index, meaning.Const)
        if is_fixed and place.memory not in self.emitter.module.varies:
            return place.index.text
        if id(place) in self.sure:
            return self.sure[id(place)]
        return f'checked_({self.value(place.index)}, {place.memory}_filled_, {self.where(place.memory, place.line)})'

    def value_call(self, node, inside_loop):
        args = ", ".join(self.value(a, inside_loop) for a in node.args)
        if node.name in self.emitter.promising:
            args += f"{', ' if args else ''}{self.quoted(self.line(node.line))}"
            return f"{self.emitter.name}_{node.name}_asked_({args})"
        return f"{self.emitter.name}_{node.name}({args})"

    def value_wholegroup(self, node, _):
        return f"{node.memory}_items_, {node.memory}_filled_"

    def value_outside(self, node, _):
        args = [f"for_outside_({self.value(a)}, (char[LONGEST_WORDS_ + 1]){{0}}, {self.quoted(self.line(node.line))})"
                if a.type == "text" and not isinstance(a, meaning.Text) else
                self.quoted(a.text) if a.type == "text" else self.value(a) for a in node.args]
        name = f"heard_{node.name}_" if self.emitter.tapes and node.type else node.name
        return f"{name}({', '.join(args)})"

    def value_basic(self, node, inside_loop):
        args = [self.value(a, inside_loop) for a in node.args]
        if node.name == "letters":
            return f"{args[0]}.count"
        if node.name.startswith("within:"):
            return f'within_({args[0]}, {args[1]}, "{node.name.split(":", 1)[1]}", {self.quoted(self.line(node.line))})'
        if node.name in {"divided", "rest", "int64_divided", "int64_rest"} | matrix.PARTS:
            args.append(self.quoted(self.line(node.line)))
        return f"{node.name}_({', '.join(args)})"

    def value_make(self, node, inside_loop):
        args = ", ".join(self.value(a, inside_loop) for a in node.args)
        return f"({node.type}){{{args}}}"

    def value_sum(self, node, _):
        outside, self.inside = self.inside, []
        value = self.value(node.value, inside_loop=True)
        inside, self.inside = self.inside, outside
        name = self.temp()
        is_vector = node.type in matrix.VECTORS
        zero = "{0}" if is_vector else "0"
        more = f"{name} = {node.type}_add({name}, {value});" if is_vector else f"{name} += {value};"
        start = f"{c_type(node.type)} {name} = {zero};"
        each = ["    " + line for line in inside + [more]]
        if not is_list(node.value):
            self.write(start, self.loop(node.value.group), *each, "}")
            return name
        group, rows, at = node.group, self.temp(), self.temp()
        self.write(self.emitter.find_touching(group))
        self.inside += [start, f"const int32_t *{rows} = touching_(&{group}_near_, row_);",
                        f"for (int32_t {at} = 0; {at} < {group}_near_.amount[row_]; {at}++) {{",
                        f"    MAYBE const int32_t other_ = {rows}[{at}];", *each, "}"]
        return name

    def value_unary(self, node, inside_loop):
        value = self.value(node.value, inside_loop)
        if node.op == "not":
            return f"(!{value})"
        return f"{node.type}_scale({value}, -1.0f)" if node.type in matrix.VECTORS else f"(-{value})"

    def value_binary(self, node, inside_loop):
        left, right = self.value(node.left, inside_loop), self.value(node.right, inside_loop)
        if node.left.type == "mat4":
            return f"mat4_{node.right.type}_({left}, {right})"
        if node.type in matrix.VECTORS:
            if node.left.type == "float":
                left, right = right, left
            name = {"+": "add", "-": "sub", "*": "scale", "/": "divide"}[node.op]
            return f"{node.type}_{name}({left}, {right})"
        if node.left.type == "text":
            return ("!" if node.op == "!=" else "") + f"same_text_({left}, {right})"
        if node.op == "-" and isinstance(node.right, meaning.Const) and node.right.text == "128" and isinstance(node.left, meaning.Basic) and node.left.args[0].type == "byte":
            return f"((int32_t)(int8_t)({self.value(node.left.args[0], inside_loop)} ^ 128))"        # the same number, and like this C sees that 8 bits are enough for it
        op = {"and": "&&", "or": "||"}.get(node.op, node.op)
        return f"({left} {op} {right})"


def outside_signatures(module, library):
    kind = lambda name: "const char *" if name == "text" else c_type(name)
    given = lambda p: f"const {kept_type(p.type)} *, int32_t" if p.is_many else kind(p.type)
    return [f"{kind(f.returns)} {name}({', '.join(map(given, f.params)) or 'void'});"
            for name, f in module.outside[library].items()]


# Functions and types that C has already. A layout with such a name gets an underscore behind it, so nobody has to know this list
C_HAS = set("""link unlink read write open close pipe dup fork wait sleep usleep pause access sync swab nice alarm select signal kill raise time clock div index
rindex random srandom rand srand abs labs sin cos tan asin acos atan sinh cosh tanh exp log pow floor ceil round trunc fabs sqrt y0 y1 yn j0 j1 jn gamma remove rename puts gets
system send recv bind listen accept connect socket shutdown stat free malloc calloc realloc getline truncate brk sbrk chown rmdir encrypt crypt daemon revoke lldiv
timer_t dev_t mode_t off_t pid_t atoi atof strlen strcpy bsearch qsort getenv tmpfile rewind step advance ffs bcopy bzero bcmp stpcpy strdup getw putw mktemp ctime
difftime mktime gmtime localtime environ tzname timezone daylight optarg optind""".split())


def away_from_c(module, code, also=frozenset()):
    names = C_HAS & set(module.layouts) | also
    if "index" in names:            # what the C writer calls its own numbers
        raise CompileError(1, "a layout cannot have the name 'index', the C that comes out needs that one")
    if not names:
        return code
    # Not in texts, not where C calls its own function, and not in a line that asks for a file of C
    word = re.compile(rf'"(?:[^"\\\n]|\\.)*"|^#include.*$|\b({"|".join(sorted(names))})\b(?!\s*\()', re.M)
    return word.sub(lambda found: found[0] + "_" if found[1] else found[0], code)


def outside_header(module, library):
    """For the C code on the other side. If that is different from what the source says, C does not build it."""
    wanted = {p.type for f in module.outside[library].values() for p in f.params if p.is_many}
    for name in reversed(module.layouts):           # a layout can have others inside
        if name in wanted:
            wanted |= {f.type for f in module.layouts[name]}
    shapes = [f"typedef struct {{ {' '.join(f'{kept_type(f.type)} {f.name};' for f in fields)} }} {name};"
              for name, fields in module.layouts.items() if name in wanted and name not in matrix.LAYOUTS]
    matrix_shapes = [f"typedef struct {{ {' '.join(f'{f.type} {f.name};' for f in fields)} }} {name};" for name, fields in matrix.LAYOUTS.items()]
    lines = ["/* Made by the compiler from what the source says is outside. */", "#pragma once", "#include <stdbool.h>",
             "#include <stdint.h>", *matrix_shapes, *shapes, *outside_signatures(module, library), ""]
    return away_from_c(module, "\n".join(lines))


def emit(module, name, is_live=False, knows_lines=False, reads=False, tapes=False):
    emitter = Emitter(module, name, is_live, knows_lines, reads, tapes)
    header, source = emitter.header(), emitter.source()
    # A program called chance that uses chance: the layout chance_bell of the package and the function chance_bell of the program (bell in main) would be one name
    also = frozenset(layout for layout in module.layouts if layout.startswith(f"{name}_") and re.search(rf"\b{layout}\s*\(", header + source))
    return away_from_c(module, header, also), away_from_c(module, source, also)
