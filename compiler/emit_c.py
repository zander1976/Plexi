"""Step 4: meaning in, plain C out. This is the only file that knows about packing."""
from . import meaning
from .checker import contains

C_TYPES = {"int": "int32_t", "float": "float", "bool": "bool", "byte": "uint8_t", None: "void"}

SUPPORT = """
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

MAYBE static inline void full_(int32_t count, int32_t room, const char *name, const char *where)
{
    if (count >= room) {
        fprintf(stderr, "%s: %s is full, it has room for %d\\n", where, name, room);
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

/* Reads a whole file. False if it is missing, unreadable or too big, and then count is 0. */
MAYBE static inline bool load_(uint8_t *data, int32_t room, int32_t *count, text path)
{
    char name[4096];
    *count = 0;
    if (path.count >= (int32_t)sizeof name || memchr(path.start, 0, (size_t)path.count)) {
        return false;
    }
    memcpy(name, path.start, (size_t)path.count);
    name[path.count] = 0;
    FILE *file = fopen(name, "rb");
    if (!file) {
        return false;
    }
    size_t got = fread(data, 1, (size_t)room, file);
    bool good = fgetc(file) == EOF && !ferror(file);
    fclose(file);
    *count = good ? (int32_t)got : 0;
    return good;
}
"""


THREADS = """
/* Runs turns at the same time. The answer is the same with or without threads, so use them only
 * when that is faster: waking a thread takes longer than a small turn.
 * TINY_THREADS=0 never uses them, TINY_THREADS=1 always does. */
#include <pthread.h>
#include <stdatomic.h>
#include <time.h>
#include <unistd.h>

enum { MOST_HELPERS_ = 15, WORTH_IT_ = 50000 };     /* nanoseconds that threads must be able to save */

static struct {
    pthread_mutex_t lock;
    pthread_cond_t wake, done;
    void (*const *turns)(void);
    int64_t *took;
    int count, helpers, busy;
    unsigned round;
    atomic_int next;
} pool_ = {.lock = PTHREAD_MUTEX_INITIALIZER, .wake = PTHREAD_COND_INITIALIZER, .done = PTHREAD_COND_INITIALIZER};

static int64_t clock_(void)
{
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return now.tv_sec * 1000000000LL + now.tv_nsec;
}

static void take_turns_(void)
{
    for (;;) {
        int at = atomic_fetch_add(&pool_.next, 1);
        if (at >= pool_.count) {
            return;
        }
        int64_t start = clock_();
        pool_.turns[at]();
        pool_.took[at] = clock_() - start;
    }
}

static void *helper_(void *first_round)
{
    unsigned seen = (unsigned)(uintptr_t)first_round;
    for (;;) {
        pthread_mutex_lock(&pool_.lock);
        while (pool_.round == seen) {
            pthread_cond_wait(&pool_.wake, &pool_.lock);
        }
        seen = pool_.round;
        pthread_mutex_unlock(&pool_.lock);
        take_turns_();
        pthread_mutex_lock(&pool_.lock);
        if (--pool_.busy == 0) {
            pthread_cond_signal(&pool_.done);
        }
        pthread_mutex_unlock(&pool_.lock);
    }
    return NULL;
}

/* took holds how long each turn took last time, and starts at 0. */
static void run_together_(void (*const *turns)(void), int count, int64_t *took)
{
    int64_t total = 0, longest = 0;
    for (int i = 0; i < count; i++) {
        total += took[i];
        longest = took[i] > longest ? took[i] : longest;
    }
#ifdef TINY_THREADS
    bool threads = TINY_THREADS;
#else
    bool threads = total - longest > WORTH_IT_;
#endif
    pool_.turns = turns;
    pool_.count = count;
    pool_.took = took;
    atomic_store(&pool_.next, 0);
    if (!threads) {
        take_turns_();
        return;
    }
    long cores = sysconf(_SC_NPROCESSORS_ONLN);
    while (pool_.helpers < MOST_HELPERS_ && pool_.helpers < cores - 1 && pool_.helpers < count - 1) {
        pthread_t thread;
        if (pthread_create(&thread, NULL, helper_, (void *)(uintptr_t)pool_.round) != 0) {
            break;
        }
        pthread_detach(thread);
        pool_.helpers++;
    }
    pthread_mutex_lock(&pool_.lock);
    pool_.busy = pool_.helpers;
    pool_.round++;
    pthread_cond_broadcast(&pool_.wake);
    pthread_mutex_unlock(&pool_.lock);
    take_turns_();
    pthread_mutex_lock(&pool_.lock);
    while (pool_.busy > 0) {
        pthread_cond_wait(&pool_.done, &pool_.lock);
    }
    pthread_mutex_unlock(&pool_.lock);
}
"""


def c_type(name):
    return C_TYPES.get(name, name)


class Emitter:
    def __init__(self, module, name):
        self.module = module
        self.name = name

    # Files

    def header(self):
        guard = f"{self.name.upper()}_H"
        out = [f"#ifndef {guard}", f"#define {guard}", "#include <stdbool.h>", "#include <stdint.h>", "",
               "typedef struct { const uint8_t *start; int32_t count; } text;"]
        for name, fields in self.module.layouts.items():
            inside = " ".join(f"{c_type(f.type)} {f.name};" for f in fields)
            out.append(f"typedef struct {{ {inside} }} {name};")
        out.append("")
        for name in self.module.groups:
            if name not in self.module.hidden:
                out += [line + ";" for line in self.door_signatures(name)]
        out += [self.signature(f) + ";" for f in self.module.functions if f.name not in self.module.hidden]
        return "\n".join(out + ["", "#endif", ""])

    def source(self):
        out = [f'#include "{self.name}.h"', "#include <stdio.h>", "#include <stdlib.h>",
               "#include <string.h>", SUPPORT]
        if contains([f.body for f in self.module.functions], meaning.Together):
            out.append(THREADS)
        for name in self.module.groups:
            out += self.group(name)
        out += [self.signature(f) + ";" for f in self.module.functions if f.name in self.module.hidden]
        for function in self.module.functions:
            out += FunctionEmitter(self, function).lines()
        return "\n".join(out)

    def signature(self, function):
        params = ", ".join(f"{c_type(p.type)} {p.name}" for p in function.params) or "void"
        hidden = "static " if function.name in self.module.hidden else ""
        return f"{hidden}{c_type(function.returns)} {self.name}_{function.name}({params})"

    # Memory

    def by_field(self, name):
        group = self.module.groups[name]
        return group.packing == "field" and group.type in self.module.layouts

    def group(self, name):
        group = self.module.groups[name]
        kind, count = c_type(group.type), group.count or 1
        start = self.module.starts[name]
        if self.by_field(name):
            columns = " ".join(f"{c_type(f.type)} {f.name}[{count}];" for f in self.module.layouts[group.type])
            out = [f"static _Alignas(64) struct {{ {columns} }} {name}_data;"]
        elif start:
            out = [f"static _Alignas(64) {kind} {name}_data[{count}] = "
                   f"{{ [0 ... {count - 1}] = {self.constant(start)} }};"]
        else:
            out = [f"static _Alignas(64) {kind} {name}_data[{count}];"]
        out += [f"static int32_t {name}_count = {0 if group.is_room else count};", ""]
        read, write, size = self.door_signatures(name)
        out += [size, "{", f"    return {name}_count;", "}", ""]
        out += [read, "{", f"    index = checked_(index, {name}_count, \"{self.module.shown[name]}\", \"C code\");",
                f"    return {self.whole_item(name, 'index')};", "}", ""]
        out += [write, "{", f"    index = checked_(index, {name}_count, \"{self.module.shown[name]}\", \"C code\");"]
        out += ["    " + line for line in self.write_item(name, "index", "value")] + ["}", ""]
        return out

    def door_signatures(self, name):
        """How C code reads and writes items without knowing the packing."""
        kind = c_type(self.module.groups[name].type)
        hidden = "MAYBE static " if name in self.module.hidden else ""
        return [f"{hidden}{kind} {self.name}_{name}_get(int32_t index)",
                f"{hidden}void {self.name}_{name}_put(int32_t index, {kind} value)",
                f"{hidden}int32_t {self.name}_{name}_count(void)"]

    def copy_group(self, copy, original):
        columns = [""]
        if self.by_field(original):
            columns = [f".{f.name}" for f in self.module.layouts[self.module.groups[original].type]]
        return [f"{copy}_count = {original}_count;"] + [
            f"memcpy({copy}_data{c}, {original}_data{c}, (size_t){original}_count * sizeof {original}_data{c}[0]);"
            for c in columns]

    def location(self, name, index, fields):
        if self.by_field(name):
            return ".".join([f"{name}_data.{fields[0]}[{index}]"] + fields[1:])
        return ".".join([f"{name}_data[{index}]"] + fields)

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
        return node.text + "f" if node.type == "float" else node.text


class FunctionEmitter:
    def __init__(self, emitter, function):
        self.emitter = emitter
        self.function = function
        self.out = []
        self.temps = 0
        self.depth = 0

    def lines(self):
        for statement in self.function.body:
            self.statement(statement)
        body = ["    " + line for line in self.out]
        return [self.emitter.signature(self.function), "{"] + body + ["}", ""]

    def write(self, *lines):
        self.out += ["    " * self.depth + line for line in lines]

    def block(self, statements):
        self.depth += 1
        for statement in statements:
            self.statement(statement)
        self.depth -= 1

    def temp(self):
        self.temps += 1
        return f"temp{self.temps}_"

    def line(self, number):
        file = self.function.file
        return f"line {number}" if file == "main" else f"{file}.tiny, line {number}"

    def where(self, name, number):
        """What a message needs if this goes wrong while running: which memory, and where in the source."""
        return f'"{self.emitter.module.shown[name]}", "{self.line(number)}"'

    # Statements

    def statement(self, node):
        if isinstance(node, meaning.Return):
            self.write(f"return {self.value(node.value)};")
        elif isinstance(node, meaning.Run):
            self.write(f"{self.value(node.call)};")
        elif isinstance(node, meaning.SetLocal):
            kind = c_type(node.type) + " " if node.is_new else ""
            self.write(f"{kind}{node.name} = {self.value(node.value)};")
        elif isinstance(node, meaning.Remove):
            self.remove(node)
        elif isinstance(node, meaning.Clear):
            self.write(f"{node.memory}_count = 0;")
        elif isinstance(node, meaning.Together):
            self.together(node)
        elif isinstance(node, meaning.Repeat):
            self.repeat(node)
        elif isinstance(node, meaning.Add):
            self.add(node)
        elif isinstance(node, meaning.Load):
            self.load(node)
        elif isinstance(node, meaning.Stop):
            self.stop(node)
        elif isinstance(node, meaning.InOrder):
            self.in_order(node)
        elif isinstance(node, meaning.Choose):
            self.choose(node.cases, node.otherwise)
        elif node.target.group is None:
            value = self.value(node.value)
            index = self.index(node.target)
            if not index.isdigit():         # work it out once, even when it is used once per field
                name = self.temp()
                self.write(f"const int32_t {name} = {index};")
                index = name
            self.store(node.target, index, value, "")
        else:
            self.set_each(node)

    def add(self, node):
        name, group = node.memory, self.emitter.module.groups[node.memory]
        item = self.temp()
        self.write(f"const {c_type(group.type)} {item} = {self.value(node.value)};",
                   f'full_({name}_count, {group.count}, {self.where(name, node.line)});',
                   *self.emitter.write_item(name, f"{name}_count", item), f"{name}_count++;")

    def load(self, node):
        name, room = node.memory, self.emitter.module.groups[node.memory].count
        self.write(f"if (!load_({name}_data, {room}, &{name}_count, {self.value(node.path)})) {{")
        self.block(node.otherwise)
        self.write("}")

    def stop(self, node):
        self.write(f'fprintf(stderr, "%s: %s\\n", {self.quoted(self.line(node.line))}, {self.quoted(node.message)});', "exit(1);")

    def in_order(self, node):
        place = node.place or self.temp()
        self.write(f"for (int32_t {place} = 0; {place} < {node.memory}_count; {place}++) {{",
                   f"    MAYBE const {c_type(node.type)} {node.item} = {self.emitter.whole_item(node.memory, place)};")
        if node.where:
            self.depth += 1
            self.write(f"if (!({self.condition(node.where)})) continue;")
            self.depth -= 1
        self.block(node.body)
        self.write("}")

    def together(self, node):
        for copy, original in node.copies:
            self.write(*self.emitter.copy_group(copy, original))
        turns, took = self.temp(), self.temp()
        names = ", ".join(f"{self.emitter.name}_{name}" for name in node.turns)
        self.write(f"static void (*const {turns}[])(void) = {{{names}}};",
                   f"static int64_t {took}[{len(node.turns)}];",
                   f"run_together_({turns}, {len(node.turns)}, {took});")
        for outbox, mailbox in node.mail:
            shown, room = self.emitter.module.shown[mailbox], self.emitter.module.groups[mailbox].count
            self.write(f'full_({mailbox}_count + {outbox}_count - 1, {room}, "{shown}", "delivering messages");',
                       f"memcpy({mailbox}_data + {mailbox}_count, {outbox}_data, "
                       f"(size_t){outbox}_count * sizeof *{outbox}_data);",
                       f"{mailbox}_count += {outbox}_count;", f"{outbox}_count = 0;")

    def repeat(self, node):
        # The question may need lines of its own, and those must run again every time round.
        self.write("for (;;) {")
        self.depth += 1
        self.write(f"if ({self.condition(node.until)}) break;")
        self.depth -= 1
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
        return '"' + text.replace("\\", "\\\\") + '"'

    def store(self, target, index, value, indent):
        if target.fields:
            self.write(f"{indent}{self.emitter.location(target.memory, index, target.fields)} = {value};")
            return
        name = self.temp()
        self.write(f"{indent}{c_type(target.type)} {name} = {value};")
        self.write(*[indent + line for line in self.emitter.write_item(target.memory, index, name)])

    def loop(self, group):
        return f"for (int32_t row_ = 0; row_ < {group}_count; row_++) {{"

    def set_each(self, node):
        # Values that are the same for every item are worked out before the loop starts.
        # So the loop never sees memory it has already changed.
        value = self.value(node.value, inside_loop=True)
        where = self.condition(node.where, inside_loop=True) if node.where else None
        self.write(self.loop(node.target.memory))
        if where:
            self.write(f"    if (!({where})) continue;")
        self.store(node.target, "row_", value, "    ")
        self.write("}")

    def remove(self, node):
        where = self.condition(node.where, inside_loop=True)
        kept, item = self.temp(), self.temp()
        name = node.memory
        self.write(f"int32_t {kept} = 0;", self.loop(name), f"    if (!({where})) {{",
                     f"        if ({kept} != row_) {{",
                     f"            {c_type(self.emitter.module.groups[name].type)} {item} = "
                     f"{self.emitter.whole_item(name, 'row_')};",
                   *["            " + line for line in self.emitter.write_item(name, kept, item)],
                   "        }", f"        {kept}++;", "    }", "}", f"{name}_count = {kept};")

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
            return name
        return getattr(self, "value_" + type(node).__name__.lower())(node, inside_loop)

    def value_const(self, node, _):
        return self.emitter.constant(node)

    def value_local(self, node, _):
        return node.name

    def value_inside(self, node, inside_loop):
        return ".".join([self.value(node.value, inside_loop)] + node.fields)

    def value_place(self, node, _):
        index = "row_" if node.group else self.index(node)
        if node.fields:
            return self.emitter.location(node.memory, index, node.fields)
        if node.group is None:
            # The index may do work, so hand it to a function that uses it once.
            return f"{self.emitter.name}_{node.memory}_get({index})"
        return self.emitter.whole_item(node.memory, index)

    def value_text(self, node, _):
        return f"(text){{(const uint8_t *){self.quoted(node.text)}, {len(node.text)}}}"

    def value_count(self, node, _):
        return f"{node.memory}_count"

    def value_part(self, node, _):
        return (f"part_({node.memory}_data, {node.memory}_count, {self.value(node.start)}, "
                f'{self.value(node.length)}, {self.where(node.memory, node.line)})')

    def index(self, place):
        """The index as C, checked unless it is known to be in range."""
        is_fixed = isinstance(place.index, meaning.Const)
        if is_fixed and place.memory not in self.emitter.module.varies:
            return place.index.text
        return f'checked_({self.value(place.index)}, {place.memory}_count, {self.where(place.memory, place.line)})'

    def value_call(self, node, inside_loop):
        args = ", ".join(self.value(a, inside_loop) for a in node.args)
        return f"{self.emitter.name}_{node.name}({args})"

    def value_make(self, node, inside_loop):
        args = ", ".join(self.value(a, inside_loop) for a in node.args)
        return f"({node.type}){{{args}}}"

    def value_sum(self, node, _):
        value = self.value(node.value, inside_loop=True)
        name = self.temp()
        self.write(f"{c_type(node.type)} {name} = 0;", self.loop(node.value.group),
                   f"    {name} += {value};", "}")
        return name

    def value_unary(self, node, inside_loop):
        value = self.value(node.value, inside_loop)
        if node.op == "not":
            return f"(!{value})"
        return f"vec3_scale({value}, -1.0f)" if node.type == "vec3" else f"(-{value})"

    def value_binary(self, node, inside_loop):
        left, right = self.value(node.left, inside_loop), self.value(node.right, inside_loop)
        if node.type == "vec3":
            if node.left.type == "float":
                left, right = right, left
            name = {"+": "add", "-": "sub", "*": "scale", "/": "divide"}[node.op]
            return f"vec3_{name}({left}, {right})"
        if node.left.type == "text":
            return ("!" if node.op == "!=" else "") + f"same_text_({left}, {right})"
        op = {"and": "&&", "or": "||"}.get(node.op, node.op)
        return f"({left} {op} {right})"


def emit(module, name):
    emitter = Emitter(module, name)
    return emitter.header(), emitter.source()
