"""One contract, many ways. Programs that write themselves compete, the contract throws out what is wrong, and the clock picks the best.

    python3 contest.py                       sort 1,000,000 numbers of any kind
    python3 contest.py 1000 nearly           sort 1,000 that are nearly in order. Also: any, back, few, small
    python3 contest.py table                 all kinds and sizes. Writes contest/RESULTS.md
    python3 contest.py 1000000 any memory    what counts is time * memory, not only time

The contract is contest/sort.tiny. A recipe is a list of genes, and each recipe becomes a program in tiny:

    helpers    how many files work at the same time, 1 to 16
    divide     pieces: everyone sorts a piece, then two and two are put together.
               ranges: everyone picks what is in its own range, so nothing has to be put together. Hadoop does it like this
    method     digits: by a few bits at a time, and how many bits each time is up to the genes
               runs: small pieces by insertion, then put together. quick: smaller to the left, bigger to the right. net: on the GPU
    looks      first see if it is in order already

Anybody can take part: a file in contest/ways/ with a `def sort()`, from you or from an AI, competes like all others.
"""
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from compiler import CompileError, emit, understand
from play import FLAGS, GPU

HERE = Path(__file__).parent
KINDS = ["any", "nearly", "back", "few", "small"]
HELPERS, CUTS = (1, 2, 4, 8, 16), (8, 16, 24, 32, 48, 64)
GROUP, ROUNDS, PATIENCE = 24, 12, 4
MACHINE = ["-O3", "-mcpu=native" if sys.platform == "darwin" else "-march=native"]


# From genes to tiny. A sorter works in `both`: twice as much room as it needs. What it has begins at `from`, and `into` is the other half.

SWAP = "    from_was = from\n    from = into\n    into = from_was\n"


def digits(bits):
    out, calls, shift = "", "", 0
    for at, width in enumerate(bits):
        size, last = 2 ** width, at == len(bits) - 1
        digit = f"(both.a / {2 ** shift})" if shift else "both.a"
        digit = f"{digit} + {size // 2}" if last else f"rest({digit}, {size})"         # the last one has the sign in it
        out += f"""def pass{at}() {{
    tally{at} = 0
    count i below amount {{
        a = from + i
        d = {digit}
        tally{at}.d = tally{at}.d + 1
    }}
    a = from
    d = {digit}
    when tally{at}.d < amount {{                        // if they are all the same here, there is nothing to do
        so_far = 0
        count k below {size} {{
            many = tally{at}.k
            tally{at}.k = so_far
            so_far = so_far + many
        }}
        count i below amount {{
            a = from + i
            d = {digit}
            goes = tally{at}.d
            tally{at}.d = goes + 1
            b = into + goes
            both.b = both.a
        }}
    {SWAP.replace(chr(10) + '    ', chr(10) + '        ').strip()}
    }}
}}
"""
        calls += f"    pass{at}()\n"
        shift += width
    memory = "".join(f"    tally{at} = {2 ** width} int\n" for at, width in enumerate(bits))
    return memory, out + f"def order() {{\n{calls}}}\n"


INSERT = """def insert(int low, int until) {
    count at from low + 1 to until - 1 {
        x = both.at
        j = at - 1
        moving = both.j > x
        repeat until not moving {
            next = j + 1
            both.next = both.j
            j = j - 1
            moving = false
            when j >= low { moving = both.j > x }
        }
        next = j + 1
        both.next = x
    }
}
"""


def runs(cut):
    return "", INSERT + f"""def order() {{
    low = 0
    repeat until low >= amount {{
        until = low + {cut}
        when until > amount {{ until = amount }}
        insert(from + low, from + until)
        low = low + {cut}
    }}
    wide = {cut}
    repeat until wide >= amount {{
        low = 0
        repeat until low >= amount {{
            middle = low + wide
            when middle > amount {{ middle = amount }}
            until = middle + wide
            when until > amount {{ until = amount }}
            put_together(from + low, from + middle, from + middle, from + until, into + low)
            low = until
        }}
    {SWAP.replace(chr(10) + '    ', chr(10) + '        ').strip()}
        wide = wide * 2
    }}
}}
def put_together(int a, int a_end, int b, int b_end, int goes) {{
    repeat until a == a_end or b == b_end {{
        x = both.a
        y = both.b
        choose {{
            when y < x {{
                both.goes = y
                b = b + 1
            }}
            otherwise {{
                both.goes = x
                a = a + 1
            }}
        }}
        goes = goes + 1
    }}
    count i below a_end - a {{
        p = a + i
        q = goes + i
        both.q = both.p
    }}
    count i below b_end - b {{
        p = b + i
        q = goes + i
        both.q = both.p
    }}
}}
"""


def quick(cut):
    return "    lows = 64 int\n    ends = 64 int\n", INSERT + f"""def order() {{
    lows.0 = from
    ends.0 = from + amount - 1
    waiting = 1
    repeat until waiting == 0 {{
        waiting = waiting - 1
        low = lows.waiting
        high = ends.waiting
        choose {{
            when high - low < {cut} {{ insert(low, high + 1) }}
            otherwise {{
                middle = low + (high - low) / 2                 // the middle one of three
                a = both.low
                b = both.middle
                c = both.high
                pivot = b
                when (a > b) == (a < c) {{ pivot = a }}
                when (c > a) == (c < b) {{ pivot = c }}
                i = low
                j = high
                repeat until i > j {{
                    repeat until both.i >= pivot {{ i = i + 1 }}
                    repeat until both.j <= pivot {{ j = j - 1 }}
                    when i <= j {{
                        x = both.i
                        both.i = both.j
                        both.j = x
                        i = i + 1
                        j = j - 1
                    }}
                }}
                after = waiting + 1                             // the biggest one waits longest, so 64 is always enough
                choose {{
                    when j - low > high - i {{
                        lows.waiting = low
                        ends.waiting = j
                        lows.after = i
                        ends.after = high
                    }}
                    otherwise {{
                        lows.waiting = i
                        ends.waiting = high
                        lows.after = low
                        ends.after = j
                    }}
                }}
                waiting = waiting + 2
            }}
        }}
    }}
}}
"""


NET = """
// Every number asks one other: which of us should be here? They all ask at once, and the same questions work for any list.
layout slot { int is }
memory { slots = SIZE slot, packed by field, on gpu }
def power(int k) -> int {
    out = 1
    count i below k { out = out * 2 }
    return out
}
def sort() {
    each slots as me at i {
        is = 2147483647
        when i < length { is = list.i.is }
    }
    count stage from 1 to BITS {
        count turn from 1 to stage {
            each slots as me at i {
                half = power(stage - turn)
                other = i + half
                first = rest(i / half, 2) == 0
                when turn == 1 { other = i / (half * 2) * half * 4 + half * 2 - 1 - i }        // the one across, like in a mirror
                when turn > 1 and not first { other = i - half }
                theirs = slots.other.is
                choose {
                    when first { when theirs < me.is { is = theirs } }
                    otherwise { when theirs > me.is { is = theirs } }
                }
            }
        }
    }
    each list as me at i { is = slots.i.is }
}
"""


def sorter(recipe, room):
    memory, code = {"digits": digits, "runs": runs, "quick": quick}[recipe["method"]](
        recipe["bits"] if recipe["method"] == "digits" else recipe["cut"])
    if recipe["looks"]:
        code = code.replace("def order() {", "def really_order() {") + """def is_done() -> bool {
    a = from + amount - 1
    i = from
    repeat until i >= a or both.i > next_one(i) { i = i + 1 }
    return i >= a
}
def next_one(int i) -> int {
    j = i + 1
    return both.j
}
def order() { when not is_done() { really_order() } }
"""
    return f"memory {{\n    both = {room * 2} int\n    from = int\n    into = int\n    amount = int\n{memory}}}\n{code}"


def program(recipe, length):
    """{file: text}. All of it is ordinary tiny."""
    main = (HERE / "contest/sort.tiny").read_text().replace("list = 1000 item, packed by field ", f"list = {length} item, packed by field{', on gpu' * (recipe['method'] == 'net')} ")
    main += f"\nconstant length = {length}\n"
    if recipe["method"] == "own":
        return {"main": main + (HERE / f"contest/ways/{recipe['name']}.tiny").read_text().replace("LENGTH", str(length))}
    if recipe["method"] == "net":
        bits = max(1, (length - 1).bit_length())
        return {"main": main + NET.replace("SIZE", str(2 ** bits)).replace("BITS", str(bits))}
    helpers = recipe["helpers"]
    if helpers == 1:
        return {"main": main + f"""def sort() {{
    in order list as it at i {{ both.i = it.is }}
    from = 0
    into = {length}
    amount = {length}
    order()
    in order list as it at i {{
        a = from + i
        list.i.is = both.a
    }}
}}
""" + sorter(recipe, length)}
    together = lambda phase, who: f"    phase = {phase}\n    together {{\n" + "".join(f"        helper{k}.update()\n" for k in who) + "    }\n"
    main += "\nmemory { phase = int }              // what everyone does now: 0 is the own part, and then how far away the one is to put together with\n"
    files = {}
    if recipe["divide"] == "pieces":
        most, starts = -(-length // helpers), []
        body, step = together(0, range(helpers)), 1
        size = {k: max(0, min(most, length - k * most)) for k in range(helpers)}
        need, join = dict(size), {k: "" for k in range(helpers)}
        now = dict(size)
        while step < helpers:
            who = list(range(0, helpers, step * 2))
            for k in who:
                now[k] += now[k + step]
                need[k] = max(need[k], now[k])
                join[k] += JOIN.replace("OTHER", f"helper{k + step}").replace("STEP", str(step))
            body += together(step, who)
            step *= 2
        for k in range(helpers):
            files[f"helper{k}"] = sorter(recipe, max(1, need[k])) + f"""def begin() {{
    from = 0
    into = {max(1, need[k])}
    amount = {size[k]}
    count i below amount {{
        a = {k * most} + i
        both.i = main.list.a.is
    }}
    order()
}}
""" + join[k] + "def update() {\n    when main.phase == 0 { begin() }\n" + "".join(
                f"    when main.phase == {2 ** i} {{ join{2 ** i}() }}\n" for i in range(5) if f"def join{2 ** i}()" in join[k]) + "}\n"
        main += f"""def sort() {{
{body}    each list as me at i {{
        a = helper0.from + i
        is = helper0.both.a
    }}
}}
"""
    else:
        for k in range(helpers):
            low = f"it.is >= main.cuts.{k - 1}" if k else ""
            high = f"it.is < main.cuts.{k}" if k < helpers - 1 else ""
            files[f"helper{k}"] = sorter(recipe, length) + f"""def begin() {{
    from = 0
    into = {length}
    amount = 0
    n = 0
    in order main.list as it {{
        when {' and '.join(filter(None, (low, high)))} {{
            both.n = it.is
            n = n + 1
        }}
    }}
    amount = n
    order()
}}
def update() {{ begin() }}
"""
        tries = helpers * 32
        which = "".join(f"""        when i >= starts.{k} {{
            a = helper{k}.from + i - starts.{k}
            out = helper{k}.both.a
        }}
""" for k in range(1, helpers))
        main += f"""memory {{
    cuts = {helpers} int
    starts = {helpers} int
    samples = {tries} int
}}
def sort() {{
    count i below {tries} {{                                // a few of them tell where to cut, so everyone gets about as many
        a = as_int(luck(i, was) * as_float(length))
        when a >= length {{ a = length - 1 }}
        x = list.a.is
        j = i
        going = j > 0
        repeat until not going {{
            k = j - 1
            going = samples.k > x
            when going {{
                samples.j = samples.k
                j = k
                when j == 0 {{ going = false }}
            }}
        }}
        samples.j = x
    }}
    count k below {helpers - 1} {{
        a = (k + 1) * 32
        cuts.k = samples.a
    }}
{together(0, range(helpers))}    starts.0 = 0
{"".join(f"    starts.{k} = starts.{k - 1} + helper{k - 1}.amount{chr(10)}" for k in range(1, helpers))}    each list as me at i {{
        out = 0
        when i < {'starts.1'} {{
            a = helper0.from + i
            out = helper0.both.a
        }}
{which}        is = out
    }}
}}
"""
        for k in range(1, helpers):             # exactly one of them has number i
            if k < helpers - 1:
                main = main.replace(f"        when i >= starts.{k} {{\n", f"        when i >= starts.{k} and i < starts.{k + 1} {{\n")
    return {"main": main, **files}


JOIN = """def joinSTEP() {
    a = from
    a_end = from + amount
    b = OTHER.from
    b_end = b + OTHER.amount
    goes = into
    repeat until a == a_end or b == b_end {
        x = both.a
        y = OTHER.both.b
        choose {
            when y < x {
                both.goes = y
                b = b + 1
            }
            otherwise {
                both.goes = x
                a = a + 1
            }
        }
        goes = goes + 1
    }
    count i below a_end - a {
        p = a + i
        q = goes + i
        both.q = both.p
    }
    count i below b_end - b {
        p = b + i
        q = goes + i
        both.q = OTHER.both.p
    }
    amount = amount + OTHER.amount
    from_was = from
    from = into
    into = from_was
}
"""

DRIVER = r"""
#include "sort.h"
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC_RAW, &t); return t.tv_sec * 1e6 + t.tv_nsec / 1e3; }
static int by_size(const void *a, const void *b) { double x = *(double *)a - *(double *)b; return (x > 0) - (x < 0); }
int main(int argc, char **argv) {
    int kind = atoi(argv[1]), turns = atoi(argv[2]); static double took[10000];
    for (int i = 0; i < turns; i++) {
        sort_fill(kind, 10 * i + 1);
        double a = now(); sort_sort(); took[i] = now() - a;
        if (!sort_is_right()) { puts("WRONG"); return 0; }
    }
    qsort(took + turns / 3, turns - turns / 3, sizeof *took, by_size);
    printf("%.2f\n", took[turns / 3 + (turns - turns / 3) / 3]);
}
"""
REFERENCE = r"""
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <time.h>
extern "C" {
#include "sort.h"
}
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC_RAW, &t); return t.tv_sec * 1e6 + t.tv_nsec / 1e3; }
int main(int argc, char **argv) {
    int kind = atoi(argv[1]), turns = atoi(argv[2]); std::vector<double> took;
    for (int i = 0; i < turns; i++) {
        sort_fill(kind, 10 * i + 1);
        std::vector<int> all; for (int k = 0; k < sort_list_count(); k++) all.push_back(sort_list_get(k).is);
        double a = now(); std::sort(all.begin(), all.end()); took.push_back(now() - a);
        if (all[0] > all.back()) return 1;
    }
    std::sort(took.begin() + turns / 3, took.end());
    printf("%.2f\n", took[turns / 3 + (turns - turns / 3) / 3]);
}
"""


def words(recipe):
    if recipe["method"] == "own":
        return f"{recipe['name']}.tiny"
    if recipe["method"] == "net":
        return "a net of questions, on the GPU"
    how = f"digits of {'+'.join(map(str, recipe['bits']))} bits" if recipe["method"] == "digits" else f"{recipe['method']}, insertion below {recipe['cut']}"
    who = "one core" if recipe["helpers"] == 1 else f"{recipe['helpers']} helpers with {recipe['divide']}"
    return f"{how}, {who}{', looks first' * recipe['looks']}"


def memory_of(recipe, length):
    """How many times the list itself."""
    if recipe["method"] in ("net", "own"):
        return 3
    if recipe["helpers"] == 1:
        return 3
    return 1 + 2 * (recipe["helpers"] if recipe["divide"] == "ranges" else 1 + recipe["helpers"].bit_length() / 2)


class Contest:
    def __init__(self, length, kind, counts="time", say=print, seed=1):
        self.length, self.kind, self.counts, self.say, self.luck = length, kind, counts, say, random.Random(seed)
        self.turns = max(9, min(900, 6000000 // length))
        self.known, self.wrong, self.programs = {}, {}, {}

    def key(self, recipe):
        """Genes that do nothing do not make a recipe different."""
        r = dict(recipe)
        if r["method"] in ("own", "net"):
            return words(r)
        r.pop("cut" if r["method"] == "digits" else "bits")
        if r["helpers"] == 1:
            r.pop("divide")
        return repr(sorted(r.items()))

    def any_bits(self):
        left, out = 32, []
        while left:
            out.append(min(left, self.luck.randint(4, 14)))
            left -= out[-1]
        if out[-1] < 2:
            out[-2:] = [out[-2] + out[-1]]
        return tuple(out)

    def any_recipe(self):
        choose = self.luck.choice
        return {"helpers": choose([h for h in HELPERS if h * 64 <= self.length or h == 1]), "divide": choose(["pieces", "ranges"]),
                "method": choose(["digits", "runs", "quick"]), "bits": self.any_bits(), "cut": choose(CUTS), "looks": choose([False, True])}

    def child(self, one, other):
        out = {gene: self.luck.choice([one, other])[gene] for gene in one}
        fresh = self.any_recipe()
        for gene in out:
            if self.luck.random() < 0.2:
                out[gene] = fresh[gene]
        if self.luck.random() < 0.3 and len(out["bits"]) > 2:           # move one bit from one turn to another
            bits = list(out["bits"])
            a, b = self.luck.sample(range(len(bits)), 2)
            if bits[a] > 3 and bits[b] < 14:
                bits[a], bits[b] = bits[a] - 1, bits[b] + 1
            out["bits"] = tuple(bits)
        return out

    def build(self, recipe):
        folder = self.place / str(abs(hash(self.key(recipe))))
        folder.mkdir(exist_ok=True)
        try:
            header, code = emit(understand(program(recipe, self.length)), "sort")
        except CompileError as error:
            return f"does not compile: {error}"
        (folder / "sort.h").write_text(header)
        (folder / "sort.c").write_text(code)
        (folder / "main.c").write_text(DRIVER)
        gpu = [*GPU, "-DTINY_GPU=1"] if recipe["method"] == "net" else []
        done = subprocess.run(["cc", *FLAGS, "-w", *MACHINE, *gpu, f"-I{folder}", str(folder / "sort.c"), str(folder / "main.c"), "-o", str(folder / "run")],
                              capture_output=True, text=True)
        return folder / "run" if not done.returncode else done.stderr[:500]

    def time(self, program, kind=None):
        """Microseconds, or in words what is wrong with it."""
        try:
            done = subprocess.run([program, str(KINDS.index(kind or self.kind)), str(self.turns)], capture_output=True, text=True, timeout=self.patience)
        except subprocess.TimeoutExpired:
            return "far too slow"
        if done.returncode or "WRONG" in done.stdout:
            return done.stderr.strip()[:200] or ("breaks the contract" if "WRONG" in done.stdout else "it crashed")
        return float(done.stdout)

    def scores(self, recipes):
        fresh = {self.key(r): r for r in recipes if self.key(r) not in self.known}
        with ThreadPoolExecutor(6) as pool:
            for (key, recipe), made in zip(fresh.items(), pool.map(self.build, fresh.values())):
                self.programs[key] = made
        for key, recipe in fresh.items():
            made = self.programs[key]
            time = self.time(made) if isinstance(made, Path) else made
            if isinstance(time, str):
                self.wrong[key], time = (words(recipe), time), float("inf")
            elif time < 1e12:
                self.patience = min(self.patience, 5 + time * self.turns * 20 / 1e6)
            self.known[key] = time * (memory_of(recipe, self.length) if self.counts == "memory" else 1)
        return [self.known[self.key(r)] for r in recipes]

    def reference(self):
        """What C++ brings itself. Only the sorting is timed."""
        folder = self.place / "cpp"
        folder.mkdir()
        header, code = emit(understand(program({"method": "runs", "cut": 16, "helpers": 1, "looks": False}, self.length)), "sort")
        (folder / "sort.h").write_text(header)
        (folder / "sort.c").write_text(code)
        (folder / "main.cpp").write_text(REFERENCE)
        subprocess.run(["cc", *FLAGS, "-w", *MACHINE, "-c", str(folder / "sort.c"), "-o", str(folder / "sort.o")], check=True)
        subprocess.run(["c++", "-w", "-std=c++17", *MACHINE, f"-I{folder}", str(folder / "main.cpp"), str(folder / "sort.o"), "-o", str(folder / "run")], check=True)
        return self.time(folder / "run")

    def run(self):
        """(the best recipe, its time, what C++ needs)"""
        self.patience = 60
        with tempfile.TemporaryDirectory() as place:
            self.place = Path(place)
            cpp = self.reference()
            group = [{"helpers": 1, "divide": "pieces", "method": m, "bits": (8, 8, 8, 8), "cut": 16, "looks": False} for m in ("digits", "runs", "quick")]
            guests = [{"method": "own", "name": p.stem} for p in sorted((HERE / "contest/ways").glob("*.tiny"))]
            guests += [{"method": "net"}] if sys.platform == "darwin" else []
            while len(group) < GROUP:
                group.append(self.any_recipe())
            self.scores(group + guests)
            score, waited, best = lambda r: self.known[self.key(r)], 0, None
            for turn in range(ROUNDS):
                group = sorted({self.key(r): r for r in group}.values(), key=score)[:GROUP // 2]
                if best is None or score(group[0]) < best * 0.98:
                    best, waited = score(group[0]), 0
                else:
                    waited += 1
                self.say(f"  round {turn:>2}   {len(self.known):>4} programs   {score(group[0]):>10.1f}   {words(group[0])}")
                if waited == PATIENCE:
                    break
                children = [self.child(*(min(self.luck.sample(group, 2), key=score) for _ in range(2))) for _ in range(GROUP)]
                self.scores(children)
                group += children
            finalists = sorted({self.key(r): r for r in group + guests}.values(), key=score)[:4]
            finalists += [g for g in guests if g not in finalists]
            times = {self.key(r): [] for r in finalists}
            for _ in range(7):                      # once more, turn by turn, so whatever else this computer does happens to all of them
                for r in finalists:
                    if self.known[self.key(r)] < float("inf"):
                        times[self.key(r)].append(self.time(self.programs[self.key(r)]))
            final = lambda r: min((t for t in times[self.key(r)] if isinstance(t, float)), default=float("inf")) * (memory_of(r, self.length) if self.counts == "memory" else 1)
            winner = min(finalists, key=final)
            self.guests = [(words(g), final(g)) for g in guests]
            for words_, why in list(self.wrong.values())[:5]:
                self.say(f"  thrown out: {words_}: {why}")
            self.say(f"  {len(self.wrong)} of {len(self.known)} programs were wrong or far too slow")
            others = {kind: self.time(self.programs[self.key(winner)], kind) for kind in KINDS}
            self.others = others
            return winner, final(winner), cpp


def table():
    lines = ["# Which way is best for what?", "", "Made by `python3 contest.py table`. Microseconds, on the computer that ran it. C++ is `std::sort` on one core, and only the sorting itself is timed.",
             "The ways of tiny also copy the list in and out in that time.", "", "| how many | kind | the best way found | tiny | C++ | GPU net | programs tried |", "|---|---|---|---|---|---|---|"]
    for length in (1000, 30000, 1000000):
        for kind in KINDS:
            contest = Contest(length, kind, say=lambda _: None)
            winner, time, cpp = contest.run()
            net = next((t for w, t in contest.guests if "GPU" in w), float("nan"))
            lines.append(f"| {length:,} | {kind} | {words(winner)} | {time:,.1f} | {cpp:,.1f} | {"too slow" if net == float("inf") else f"{net:,.0f}"} | {len(contest.known)} |")
            print(lines[-1], *[f"\n   thrown out: {w}: {why}" for w, why in contest.wrong.values()], flush=True)
    (HERE / "contest/RESULTS.md").write_text("\n".join(lines) + "\n")
    return 0


def main():
    given = sys.argv[1:]
    if given == ["table"]:
        return table()
    try:
        length, kind, counts = int((given + ["1000000"])[0]), (given[1:] + ["any"])[0], (given[2:] + ["time"])[0]
        assert length > 1 and kind in KINDS and counts in ("time", "memory") and len(given) < 4
    except (ValueError, AssertionError):
        print(__doc__)
        return 2
    print(f"The contract: a list of {length:,} numbers goes in ({kind}), and the same list comes out in order.")
    contest = Contest(length, kind, counts)
    winner, time, cpp = contest.run()
    print(f"\n  THE BEST: {words(winner)}\n  {time:,.1f} {'µs' if counts == 'time' else 'µs * how many times the list it needs'}. C++ std::sort takes {cpp:,.1f} µs")
    for name, took in contest.guests:
        print(f"  {name}: {took:,.1f}")
    print("  The same program with other lists: " + ", ".join(f"{k} {t:,.0f}" if isinstance(t, float) else f"{k} {t}" for k, t in contest.others.items()))
    folder = HERE / "build/contest/best"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.tiny"):
        old.unlink()
    for name, text in program(winner, length).items():
        (folder / f"{name}.tiny").write_text(text)
    print(f"  Its source is in {folder.relative_to(HERE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
