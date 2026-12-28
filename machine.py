"""What does the processor really do for a line of tiny? For people who like assembly, and for an LLM that looks for speed.

    python3 machine.py examples/village                     what asks the system for something, and the longest lines
    python3 machine.py examples/village gnomes              every line of gnomes.tiny, with how much work it is
    python3 machine.py examples/village gnomes:140          one line in tiny, in C, and as instructions, with what they mean
    python3 machine.py examples/village gnomes:140 -O1      the same, but built in another way

This is the code of `play.py GAME release`. It needs clang, which is what a Mac has. report.py says which lines take the time.
"""
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from compiler import CompileError, read_files
from play import home, write_c

# What C asks the system or its library for, in words.
SYSTEM = [(r"malloc|calloc|realloc|posix_memalign|free", "memory from the heap"),
          (r"fopen|fread|fclose|fseek|ftell|rename|mkdir|unlink|remove|opendir|readdir|closedir|fgetc|getc|fgets", "files"),
          (r"pthread_\w+|sched_\w+|sysctl\w*|sysconf|dispatch_\w+", "other cores"),
          (r"usleep|nanosleep|sleep|poll|select", "waiting"),
          (r"clock_gettime\w*|mach_absolute_time|gettimeofday|time", "the clock")]
STOPS = r"exit|abort|_*assert_rtn|fprintf|fwrite|fputc|fputs|printf|puts|putchar|perror|snprintf|__stack_chk_fail|longjmp|setjmp"
MOVES = r"memcpy|memmove|memset|memset_pattern16|bzero|memcmp"

# What an instruction does. The first that fits counts. ARM first, then what a PC has.
MEANS = [(r"ldr\w*|ldp|ldur\w*|ld[1-4]\w*(\.\w+)?|ldap\w*|ldar\w*", "read", "reads memory"),
         (r"str\w*|stp|stur\w*|st[1-4]\w*(\.\w+)?|stlr\w*", "write", "writes memory"),
         (r"ldadd\w*|swp\w*|cas\w*|ldax\w*|stlx\w*", "write", "changes memory that other cores see"),
         (r"fsqrt\w*(\.\w+)?|sqrt\w+", "slow", "square root"),
         (r"fdiv(\.\w+)?|div\w*|[su]div|vdiv\w+", "slow", "divides"),
         (r"fmadd|fmsub|fnm\w+|fml[as](\.\w+)?|madd|msub", "math", "times, and then plus or minus"),
         (r"fmul(\.\w+)?|mul\w*(\.\w+)?|[su]mull\w*|imul\w*|v?mul[sp]s", "math", "times"),
         (r"fadd(\.\w+)?|faddp(\.\w+)?|addv?s?(\.\w+)?|add[lq]|v?add[sp]s|inc\w", "math", "plus"),
         (r"fsub(\.\w+)?|subs?(\.\w+)?|sub[lq]|v?sub[sp]s|fneg(\.\w+)?|neg(\.\w+)?|dec\w", "math", "minus"),
         (r"f?max\w*(\.\w+)?|f?min\w*(\.\w+)?|[su]max\w*(\.\w+)?|[su]min\w*(\.\w+)?|fabs(\.\w+)?", "math", "the most, the least, or without minus"),
         (r"[su]cvtf(\.\w+)?|fcvt\w+(\.\w+)?|cvt\w+", "math", "between int and float"),
         (r"f?ccmp\w*|f?cmp\w*(\.\w+)?|cmn|tst|test\w*|u?comis\w|f?cm(gt|ge|eq|lt|le|hi|hs|tst)(\.\w+)?|fcm\w+(\.\w+)?", "ask", "compares"),
         (r"f?csel|csinc|csinv|cset\w?|cinc|cneg|csneg|bsl(\.\w+)?|bi[tf](\.\w+)?|cmov\w+|set\w+", "ask", "picks one of two, without a jump"),
         (r"bl|blr|call\w*", "call", "calls a function"),
         (r"b|br|ret|jmp\w*", "jump", "goes somewhere else"),
         (r"b\.\w+|cbz|cbnz|tbz|tbnz|j\w+", "jump", "goes somewhere else, if"),
         (r"and\w*(\.\w+)?|orr\w*(\.\w+)?|eor\w*(\.\w+)?|orn|bic\w*(\.\w+)?|mvn(\.\w+)?|[lar]s[lr]\w*|s?shll?\w*(\.\w+)?|[su]bfi?\w*|[su]?shr\w*(\.\w+)?|extr|xor\w*|or[lq]|sh[lr]\w|sar\w", "math", "works on bits"),
         (r".*", "move", "puts something somewhere else in the processor")]
MEANS = [(re.compile(rf"(?:{pattern})\Z"), kind, words) for pattern, kind, words in MEANS]


@dataclass
class Function:
    lines: dict = field(default_factory=lambda: defaultdict(list))     # (file, line) -> instructions
    uses: dict = field(default_factory=lambda: defaultdict(set))       # (file, line) or None -> names


def meaning_of(text):
    word = text.split()[0]
    return next((kind, words) for pattern, kind, words in MEANS if pattern.match(word))


def is_many(text):
    """Does this do the same to two, four or more numbers at once?"""
    return bool(re.search(r"\.(2|4|8|16)[sdhb]\b", text) or re.match(r"ldp|stp", text) and re.search(r"\bq\d", text)
                or re.match(r"(ldr|str|ldur|stur)\s+q\d", text) or re.match(r"v?\w+ps\s", text) or re.search(r"%[yz]mm", text))


def assembly(path, extra=()):
    """(the C of a game, what clang makes of it), as it is when you give it away."""
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        parts = write_c(read_files(path), path.stem, folder, knows_lines=True, at=home(path), is_silent=True)
        flags = [word for word in parts.game if not word.endswith(".c")]
        subprocess.run(["cc", *flags, "-w", "-O3", "-g", "-DTINY_CHECKS=0", "-fno-asynchronous-unwind-tables", *extra, "-S", "-o",
                        str(folder / "code.s"), str(folder / f"{path.stem}.c")], check=True)
        return (folder / f"{path.stem}.c").read_text(), (folder / "code.s").read_text(errors="replace")


def lines_of_c(text):
    """{(file, line): {function: lines of C}}"""
    found, where, name, before, depth = defaultdict(lambda: defaultdict(list)), None, None, "", 0
    for row in text.splitlines():
        marked = re.match(r'\s*#line (\d+) "(\w+)\.(\w+)"', row)
        if marked:
            where = (marked[2], int(marked[1])) if marked[3] == "tiny" else None
            continue
        depth_before, depth = depth, depth + row.count("{") - row.count("}")
        if row == "{" and depth_before == 0:
            name = (re.findall(r"(\w+)\(", before) or [None])[0]
            if where and name:
                found[where][name].append(before)
        elif depth == 0:
            name = None
        elif where and name and row.strip():
            found[where][name].append(row)
        before = row
    return found


def take_apart(text):
    """{function: Function}. An instruction belongs to the line of tiny that it came from, also if that is a function in between."""
    functions, now, line, name = {}, None, None, None
    for row in text.splitlines():
        if re.match(r"_?[A-Za-z]\w*:", row) and not re.match(r"(Lfunc|Ltmp|LBB|Lloh|l_)", row):
            name = row.split(":")[0].removeprefix("_")
            now, line = functions.setdefault(name, Function()), None
        elif now is None or not row.startswith("\t") or row.lstrip().startswith((";", "#", "//")):
            continue
        elif row.startswith("\t.loc"):
            found = re.search(r"([\w/]+)\.tiny:(\d+)", row)
            if found and found[2] != "0":
                line = found[1].rpartition("/")[2], int(found[2])
        elif row.startswith("\t."):
            now = None if row.startswith(("\t.section", "\t.zerofill")) else now
        else:
            code = re.sub(r"\s*(;|##|//).*", "", row).strip().replace("\t", " ")
            now.lines[line].append(code)
            now.uses[line] |= set(re.findall(r"\b_([A-Za-z_]\w*)", code)) - {name}         # a jump inside itself says nothing
    return functions


class Machine:
    def __init__(self, path, extra=()):
        self.path, self.name = path, path.stem
        c, text = assembly(path, extra)
        self.c, self.functions = lines_of_c(c), take_apart(text)
        self.source = {file: text.splitlines() for file, text in read_files(path).items()}
        self.known = {}

    def asks(self, name, seen=()):
        """What a function asks the system for in the end, in words."""
        if name in self.known:
            return self.known[name]
        if name not in self.functions:
            return next(({words} for pattern, words in SYSTEM if re.fullmatch(pattern, name)),
                        set() if re.fullmatch(f"{STOPS}|{MOVES}", name) or name.startswith("_") else {f"{name}()"} if self.is_outside(name) else set())
        if name in seen:
            return set()
        found = set().union(*[self.asks(other, (*seen, name)) for uses in self.functions[name].uses.values() for other in uses])
        if not seen:
            self.known[name] = found
        return found

    def is_outside(self, name):
        """A function in C of a package, like raylib_show."""
        return any(name.startswith(f"{library}_") for library in re.findall(r"^outside\s+(\w+)", "\n".join("\n".join(t) for t in self.source.values()), re.MULTILINE))

    def of_line(self, where):
        """{function: instructions}, the one with the most first."""
        found = {name: f.lines[where] for name, f in self.functions.items() if where in f.lines}
        return dict(sorted(found.items(), key=lambda one: -len(one[1])))

    def all_lines(self):
        return {where for f in self.functions.values() for where in f.lines if where}

    def asked_by(self, where):
        return set().union(*[self.asks(name) for f in self.functions.values() if where in f.uses for name in f.uses[where]])

    def words_of(self, where):
        """How much work this line is, in the function where it is longest."""
        code = next(iter(self.of_line(where).values()), [])
        kinds = Counter(meaning_of(text)[0] for text in code)
        at_once = sum(map(is_many, code))
        return len(code), kinds["read"], kinds["write"], kinds["slow"], kinds["jump"], at_once

    def text(self, where):
        file, line = where
        rows = self.source.get(file, [])
        return rows[line - 1].strip() if line <= len(rows) else ""

    # What there is to print

    def one_line(self, where):
        found = self.of_line(where)
        out = [f"{where[0]}.tiny:{where[1]}    {self.text(where)}", ""]
        if not found:
            return "\n".join(out + ["There are no instructions of this line. Either it says nothing to do, or clang found a way without it."])
        name, code = next(iter(found.items()))
        ways = self.c.get(where, {})
        in_c = ways.get(name) or max(ways.values(), key=len, default=[])
        if in_c:
            least = min(len(row) - len(row.lstrip()) for row in in_c)
            out += ["In C", "", *[f"    {row[least:]}" for row in in_c], ""]
        out += ["For the processor", ""]
        for text in code:
            kind, words = meaning_of(text)
            calls = [n for n in re.findall(r"\b_([A-Za-z_]\w*)", text)]
            what = f"calls {calls[0].removeprefix(self.name + '_')}" if kind == "call" and calls else \
                f"wants {calls[0].removeprefix(self.name + '_')}" if calls else words
            out.append(f"    {text:<44} {what}{', for many at once' if is_many(text) else ''}")
        total, reads, writes, slow, jumps, at_once = self.words_of(where)
        out += ["", f"Instructions: {total}. Reading memory {reads}, writing it {writes}, slow {slow}, jumps {jumps}, for many at once {at_once}."]
        if len(found) > 1:
            out.append(f"This is from {name}. It is also in {', '.join(list(found)[1:4])}{' and more' * (len(found) > 4)}, because clang puts code inside other code to save a call.")
        asked = self.asked_by(where)
        out.append(f"It can ask for: {', '.join(sorted(asked))}." if asked else "It never asks the system for anything.")
        return "\n".join(out)

    def one_file(self, file):
        out = [f"{file}.tiny. How many instructions, how many of those read (r) or write (w) memory, s: slow ones, *: does many at once", ""]
        for number, text in enumerate(self.source[file], 1):
            total, reads, writes, slow, _, at_once = self.words_of((file, number))
            facts = f"{total:5} {f'{reads}r':>5} {f'{writes}w':>5} {f'{slow}s' if slow else '':>4} {'*' if at_once * 4 > total else ' '}" if total else " " * 23
            asked = self.asked_by((file, number))
            out.append(f"{number:4} {facts} | {text}" + (f"      <-- {', '.join(sorted(asked))}" if asked else ""))
        return "\n".join(out)

    def whole_game(self):
        asked = defaultdict(list)
        for where in sorted(self.all_lines()):
            for what in self.asked_by(where):
                asked[what].append(where)
        out = ["What goes to the system, and from where", ""]
        for what, places in sorted(asked.items(), key=lambda one: (one[0].endswith("()"), one[0])):
            shown = ", ".join(f"{file}:{line}" for file, line in places[:8]) + (f" and {len(places) - 8} more" if len(places) > 8 else "")
            out.append(f"  {what}: {shown}")
        if not asked:
            out.append("  nothing at all")
        out += ["", "The longest lines", ""]
        for where in sorted(self.all_lines(), key=lambda w: -self.words_of(w)[0])[:12]:
            out.append(f"  {self.words_of(where)[0]:5}  {where[0]}:{where[1]}  {self.text(where)[:90]}")
        return "\n".join(out)


def main():
    words = [word for word in sys.argv[1:] if not word.startswith("-")]
    extra = [word for word in sys.argv[1:] if word.startswith("-")]
    if len(words) not in (1, 2) or not Path(words[0]).exists():
        print(__doc__)
        return 2
    try:
        machine = Machine(Path(words[0]).absolute(), extra)
    except CompileError as error:
        print(f"{words[0]}, {error}")
        return 1
    if len(words) == 1:
        print(machine.whole_game())
        return 0
    file, _, line = words[1].partition(":")
    file = file.removesuffix(".tiny")
    if file not in machine.source or line and not line.isdigit():
        print(f"{words[1]} is not a file of this game, or not a line of it")
        return 1
    print(machine.one_line((file, int(line))) if line else machine.one_file(file))
    return 0


if __name__ == "__main__":
    sys.exit(main())
