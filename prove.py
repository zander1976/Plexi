"""Do functions keep their promises, whatever goes in?

    python3 prove.py examples/crates            every function that expects or promises something
    python3 prove.py examples/crates 60         think up to 60 seconds about each promise, instead of 10

If a file has a contract with promises, this also looks if every turn of that file keeps them, whatever it is told. That is enough
for the whole game, because nobody else can change the memory of that file.

First it tries a lot of inputs, and makes what breaks a promise as simple as possible. If nothing breaks, it
looks for a proof that nothing can. That needs the solver z3: python3 -m venv .venv; .venv/bin/pip install z3-solver
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from compiler import CompileError, emit, matrix, meaning, read_files, understand
from compiler.checker import find_all

TRIES = 300000
# A question can never go outside. So what is outside is not needed here, and it may be missing.
MAY_MISS = ["-undefined", "dynamic_lookup"] if sys.platform == "darwin" else ["-Wl,--unresolved-symbols=ignore-all"]
DRIVER = r"""
/* Slots hold everything that goes in, as bits. */
static uint32_t slots_[SLOTS + 1];
static const char kinds_[] = KINDS;
static const uint32_t favourites_[] = {FAVOURITES};
static uint32_t dice_ = 2463534242u;

static uint32_t next_dice_(void)
{
    dice_ ^= dice_ << 13; dice_ ^= dice_ >> 17; dice_ ^= dice_ << 5;
    return dice_;
}
static float float_of_(uint32_t bits) { float x; memcpy(&x, &bits, 4); return x; }
static uint32_t bits_of_(float x) { uint32_t bits; memcpy(&bits, &x, 4); return bits; }

/* 0 fine, 1 broken, 2 it does not expect this input */
static int one_try_(void)
{
    if (setjmp(try_again_)) {
        return strncmp(try_words_, "C code: ", 8) == 0 ? 2 : 1;
    }
    ASK;
    return 0;
}

static uint32_t any_(char kind)
{
    uint32_t luck = next_dice_(), more = next_dice_();
    if (kind == 'b') return luck >> 9 & 1;
    if (luck % 4 == 0) {                                /* numbers that are in the program, and right next to those */
        uint32_t x = favourites_[more % (sizeof favourites_ / 4)];
        if (kind == 'i') x = (uint32_t)(int32_t)float_of_(x);
        return x + (luck >> 8) % 3 - 1 < 2 || luck % 8 == 0 ? x : x + (luck >> 8) % 3 - 1;
    }
    if (kind == 'i') return luck % 4 == 1 ? more : more % 2001 - 1000;
    float small = (float)((int32_t)(more % 200001) - 100000);
    switch (luck % 16) {
    case 1: return bits_of_(small * 1e33f);
    case 2: return bits_of_(small * 1e-40f);
    case 3: case 5: return bits_of_(small / 100);
    case 6: case 7: return bits_of_(small / 100000);
    default: return bits_of_((float)((int32_t)(more % 2001) - 1000));
    }
}

static bool ordinary_(int at) { float x = float_of_(slots_[at]); return kinds_[at] != 'f' || x - x == 0; }

/* Is it still broken with something simpler here? Then keep that. */
static bool simpler_(int at, uint32_t value)
{
    uint32_t was = slots_[at];
    if (value == was) return false;
    slots_[at] = value;
    if (one_try_() == 1) return true;
    slots_[at] = was;
    return false;
}

static void simplify_(void)
{
    for (bool again = true; again;) {
        again = false;
        for (int at = 0; at < SLOTS; at++) {
            if (kinds_[at] == 'f') {
                float x = float_of_(slots_[at]);
                if (x == 0) continue;
                float simple[] = {0, 1, -1, 2, -2, 10, -10, x > -2e9f && x < 2e9f ? (float)(int32_t)x : x, x > 1000 || x < -1000 ? x / 10 : x};
                float size = x < 0 ? -x : x;
                for (int i = 0; i < 9; i++) {           /* never back to something less simple, so this ends */
                    bool is_whole = size < 2e9f && (float)(int32_t)x == x;
                    float now = simple[i] < 0 ? -simple[i] : simple[i];
                    if (is_whole && now >= size && !(now == size && x < 0 && simple[i] > 0)) continue;
                    if (simpler_(at, bits_of_(simple[i]))) { again = true; break; }
                }
            } else {
                int32_t x = (int32_t)slots_[at], simple[] = {0, 1, -1, 2, -2, x / 2};
                for (int i = 0; i < 6; i++) {
                    int64_t now = simple[i] < 0 ? -(int64_t)simple[i] : simple[i], size = x < 0 ? -(int64_t)x : x;
                    if (now > size || (now == size && !(x < 0 && simple[i] > 0))) continue;
                    if (simpler_(at, (uint32_t)simple[i])) { again = true; break; }
                }
            }
        }
    }
    one_try_();
}

static void report_(void)
{
    told_ in = {0};
    int zeros = 0;
    TELL
    printf("broken %s. Try %s%s\n", try_words_, in.text, !zeros ? "" : in.length ? ", and 0 for the rest" : "0 for everything");
}

int main(int argc, char **argv)
{
    if (argc > 1) {                                     /* one input, from the solver */
        for (int i = 0; i < SLOTS; i++) slots_[i] = (uint32_t)strtoll(argv[i + 1], NULL, 0);
        int found = one_try_();
        if (found == 1) { simplify_(); report_(); }
        else printf(found == 2 ? "unexpected\n" : "fine\n");
        return 0;
    }
    int used = 0;
    for (int i = 0; i < TRIES; i++) {
        bool good = true;
        for (int at = 0; at < SLOTS; at++) { slots_[at] = any_(kinds_[at]); good = good && ordinary_(at); }
        int found = good ? one_try_() : 2;
        used += found == 0;
        if (found == 1) { simplify_(); report_(); return 0; }
    }
    printf("fine %d\n", used);
    return 0;
}
"""


def slots(kind, layouts, at, name):
    """(letters for each slot, C that puts them together, C that shows them)"""
    if kind in layouts:
        letters, parts, tell = "", [], ""
        for field in layouts[kind]:
            more, part, words = slots(field.type, layouts, at + len(letters), f"{name}.{field.name}")
            letters += more
            parts.append(part)
            tell += words
        return letters, f"({kind}){{{', '.join(parts)}}}", tell
    letter, value = {"float": ("f", f"float_of_(slots_[{at}])"), "int": ("i", f"(int32_t)slots_[{at}]"),
                     "bool": ("b", f"(slots_[{at}] != 0)")}[kind]
    return letter, value, f'if ({value}) tell_{kind}_(&in, "{name}", {value}); else zeros++; '


class Attacker:
    """The real program, with a main that looks for trouble in one function."""

    def __init__(self, module, folder):
        self.module, self.folder = module, folder
        self.header, self.code = emit(module, "tried")
        numbers = {float(c.text) for c in find_all(module.functions, meaning.Const) if c.type in ("int", "float")}
        numbers |= {-n for n in numbers} | {0.0, 1.0}
        self.favourites = ", ".join(f"0x{self.bits(n):08x}" for n in sorted(numbers))

    @staticmethod
    def bits(x):
        import struct
        return struct.unpack("I", struct.pack("f", x))[0]

    def build(self, function, driver=DRIVER):
        kinds, args, tell = "", [], ""
        for param in function.params:
            letters, arg, words = slots(param.type, self.module.layouts, len(kinds), param.name.rstrip("_"))
            kinds += letters
            tell += words
            args.append(arg)
        for old, new in {"SLOTS": str(len(kinds)), "KINDS": f'"{kinds}"', "FAVOURITES": self.favourites, "TRIES": str(TRIES), "TELL": tell,
                         "ASK": f"tried_{function.name}({', '.join(args)})"}.items():
            driver = driver.replace(old, new)
        (self.folder / "tried.h").write_text(self.header)
        (self.folder / "tried.c").write_text("#define TINY_TRY\n" + self.code + driver)
        program = self.folder / f"try_{function.name}"
        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-pthread", "-w", f"-I{self.folder}",
                        str(self.folder / "tried.c"), *MAY_MISS, "-o", str(program)], check=True)
        return program


def judge(module, attacker, function, seconds, solver):
    """Return (mark, words). The mark is yes, NO or ?"""
    promises = [p for p in function.promises if not p.is_expected]
    if function.touches_memory or function.returns is None:
        if solver is None:
            return "?", "uses memory, and there is no z3 to prove it"
        answer, more = solver.prove(module, function, seconds)
        return ("yes", "proven, whatever is in memory") if answer == "proven" else \
            ("?", f"not proven: {more}" if answer == "unknown" else f"not proven: {more[0]}. It could go wrong{' if ' + more[1] if more[1] else ', depending on what is in memory'}")
    if any(p.type not in ("int", "float", "bool") and p.type not in module.layouts for p in function.params):
        return "?", "text goes in, so this is only checked while the program runs"
    program = attacker.build(function)
    said, _, rest = subprocess.run([program], check=True, capture_output=True, text=True).stdout.strip().partition(" ")
    if said == "broken":
        return "NO", rest
    tried = f"{int(rest):,} inputs were fine" if int(rest) else "none of the inputs I tried was one it expects"
    if solver is None:
        return "?", f"{tried}, but there is no z3 to prove it"
    answer, more = solver.prove(module, function, seconds)
    if answer == "broken":
        said, _, rest = subprocess.run([program, *more], check=True, capture_output=True, text=True).stdout.strip().partition(" ")
        if said == "broken":
            return "NO", rest
        return "?", f"MISTAKE IN prove.py: the solver says {' '.join(more)} breaks it, but the program says {said}"
    if answer == "unknown":
        return "?", f"{tried}. Not proven: {more}"
    ends = ", as long as its loop ends" * any(find_all(function.body, meaning.Repeat))
    return "yes", f"proven for all inputs{ends}" if promises else f"proven: everything it asks from others is fine{ends}"


def turns_of(module, file):
    """Every way in which the memory of a file can change: its start, its turn, and what main can call."""
    short = lambda f: module.shown[f.name].rpartition(".")[2]
    outside = {call.name for f in module.functions if f.file != file and f.name not in module.hidden for call in find_all(f.body, meaning.Call)}
    mine = [f for f in module.functions if f.file == file and f.name not in module.hidden and f.changes
            and (f.name in outside or short(f) in ("start", "update"))]
    return sorted(mine, key=lambda f: (short(f) != "start", short(f) != "update"))


def judge_contract(module, file, seconds, solver):
    """[(mark, what, words)], one for each promise."""
    promises = module.kept[file]
    is_old = [any(n.name.startswith("before") and n.name.endswith("_") for n in find_all(p.value, meaning.Local)) for p in promises]
    asked = [p for p, old in zip(promises, is_old) if not old]
    turns = turns_of(module, file)
    starts = {f.name for f in turns if module.shown[f.name].rpartition(".")[2] == "start"} or None
    if solver and starts is None:           # then nothing happens before the first turn, so that is where it has to be true
        turns = [meaning.Function(f"{file}_begins_", [], None, file, touches_memory=True), *turns]
        module.shown[turns[0].name], starts = f"the beginning of {file}", {turns[0].name}
    why = iter(solver.prove_contract(module, asked, turns, starts, seconds) if solver else [("", "there is no z3 to prove it", None)] * len(asked))
    out = []
    for promise, old in zip(promises, is_old):
        found = ("", "it compares with before, so this is only checked while the program runs", None) if old else next(why)
        if found is None:
            out.append(("yes", promise.words, "proven: true from the start, and every turn keeps it"))
            continue
        name, words, example = found
        if example is None:
            out.append(("?", promise.words, f"not proven{', ' * bool(name)}{module.shown.get(name, name)}: {words}"))
        else:
            out.append(("?", promise.words, f"{module.shown[name]} may not keep it" + (f", for example if {example}" if example else "")))
    return out


def main():
    if len(sys.argv) not in (2, 3) or not Path(sys.argv[1]).exists():
        print(__doc__)
        return 2
    try:
        from compiler import proof
    except ImportError:
        ours = Path(__file__).parent / ".venv/bin/python"
        if ours.exists() and Path(sys.prefix) != ours.parent.parent:
            os.execv(ours, [str(ours), *sys.argv])
        proof = None
        print("There is no z3 here, so I can only try things. See the top of prove.py.\n")
    try:
        module = understand(read_files(sys.argv[1]))
    except CompileError as error:
        print(f"{sys.argv[1]}, {error}")
        return 1
    for function in module.functions:           # what is from the contract comes at the end
        if function.file in module.kept and module.shown[function.name].rpartition(".")[2] == "update" and function.name not in module.hidden:
            function.promises = function.promises[:-len(module.kept[function.file])]
    # What together made are copies of functions that are here already.
    functions = [f for f in module.functions if f.name not in module.hidden and
                 (f.promises or any(b.name in {"divided", "rest"} | matrix.PARTS for b in find_all(f.body, meaning.Basic)) or any(c.name in {g.name for g in module.functions if any(p.is_expected for p in g.promises)}
                                    for c in find_all(f.body, meaning.Call)))]
    broken = 0
    with tempfile.TemporaryDirectory() as folder:
        attacker = Attacker(module, Path(folder))
        for function in functions:
            mark, words = judge(module, attacker, function, float(sys.argv[2]) if len(sys.argv) > 2 else 10, proof)
            print(f"{mark:<4}{module.shown[function.name]:<28}{words}", flush=True)
            broken += mark == "NO"
        for file in module.kept:
            for mark, promise, words in judge_contract(module, file, float(sys.argv[2]) if len(sys.argv) > 2 else 10, proof):
                print(f"{mark:<4}{file + ': ' + promise:<28}  {words}", flush=True)
    if not functions and not module.kept:
        print("Nothing here expects or promises anything yet, divides ints, or looks up a part of a vector.")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
