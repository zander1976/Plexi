"""One contract, many ways. Programs that write themselves compete, the contract throws out what is wrong, and there is more than one way to win.

    python3 contest.py sort                    sort 1,000,000 numbers. Also: sort 1000 nearly
    python3 contest.py way                     how far is it to the beer, for each place of a map of 512 by 512. Also: way 256 maze
    python3 contest.py pull                    6,000 things that all pull each other
    python3 contest.py team                    all three at the same moment. Who works well together?
    python3 contest.py team cores 6            the same, with not more than 6 cores. Also: memory 20 (MB), and battery
    python3 contest.py table                   sorting, all kinds and sizes. Writes contest/RESULTS.md

Each contest has these winners, and keeps everything that is not worse in every way than something else:

    fastest           how long it takes
    least memory      all memory of the program. If that is the same, the fastest
    least work        what all cores do, added up. That is what empties a battery. Work of the GPU is not in it, because macOS does not tell
    one core          the fastest that leaves all other cores alone
    balanced          time * work * memory

The fastest ones all want every core and much memory. So three of them together get in each other's way. The team contest runs three programs at the same
moment, tries who fits with whom, and what counts is when the last one is done.

The contracts are in contest/, the genes in contestants.py. A file with the right def in contest/ways/NAME/, from you or from an AI, competes like all others.
"""
import itertools
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from compiler import CompileError, emit, understand
from contestants import HERE, PROBLEMS
from play import FLAGS, GPU

GROUP, ROUNDS, PATIENCE = 24, 12, 3
MACHINE = ["-O3", "-mcpu=native" if sys.platform == "darwin" else "-march=native"]
NEVER = 1e15
GOALS = {
    "fastest": lambda s: (s["time"],),
    "least memory": lambda s: (round(s["memory"] / 1e4), s["time"]),
    "least work": lambda s: (s["work"],),
    "one core": lambda s: (s["time"] if s["cores"] == 1 and not s["gpu"] else NEVER,),
    "balanced": lambda s: (s["time"] * s["work"] * s["memory"],),
}

DRIVER = r"""
#include "PROBLEM.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC_RAW, &t); return t.tv_sec * 1e6 + t.tv_nsec / 1e3; }
static double work(void) { struct rusage u; getrusage(RUSAGE_SELF, &u); return (u.ru_utime.tv_sec + u.ru_stime.tv_sec) * 1e6 + u.ru_utime.tv_usec + u.ru_stime.tv_usec; }
static int by_size(const void *a, const void *b) { double x = *(double *)a - *(double *)b; return (x > 0) - (x < 0); }
/* run KIND TURNS          alone: prints the usual time, and the work of all cores for one turn
   run KIND together       waits for a letter each turn, so many programs can begin at the same moment. Then one line with the work */
int main(int argc, char **argv) {
    int kind = atoi(argv[1]), together = !strcmp(argv[2], "together"), turns = together ? 1 << 30 : atoi(argv[2]), counted = 0, i = 0;
    static double took[1000];
    double all_work = 0;
    char letter = 'r';
    for (; i < turns; i++) {
        PROBLEM_fill(kind, 10 * (i % 50) + 1);
        if (together && (write(1, "r", 1) != 1 || read(0, &letter, 1) != 1)) break;
        double w = work(), a = now();
        PROBLEM_PROBLEM();
        double b = now();
        if (together && write(1, "d", 1) != 1) break;
        if (i >= turns / 3 || together) { all_work += work() - w; counted++; }
        if (!together) took[i] = b - a;
        if (!PROBLEM_is_right()) { fputs("breaks the contract", stderr); return 3; }
    }
    if (together) { fprintf(stderr, "%.1f", all_work / counted); return 0; }
    qsort(took + turns / 3, turns - turns / 3, sizeof *took, by_size);
    printf("%.2f %.2f\n", took[turns / 3 + (turns - turns / 3) / 3], all_work / counted);
}
"""

# Starts them, lets them begin at the same moment, and waits for all. Prints the usual time for all together, and for each.
TEAM = r"""
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
enum { MOST = 8, TURNS = 90 };
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC_RAW, &t); return t.tv_sec * 1e6 + t.tv_nsec / 1e3; }
static int by_size(const void *a, const void *b) { double x = *(double *)a - *(double *)b; return (x > 0) - (x < 0); }
static double middle(double *all) { qsort(all + TURNS / 3, TURNS - TURNS / 3, sizeof *all, by_size); return all[TURNS * 2 / 3]; }
int main(int argc, char **argv) {
    int many = (argc - 1) / 2, go[MOST], done[MOST];
    pid_t who[MOST];
    static double took[MOST + 1][TURNS];
    for (int i = 0; i < many; i++) {
        int in[2], out[2];
        if (pipe(in) || pipe(out)) return 1;
        who[i] = fork();
        if (who[i] == 0) {
            dup2(in[0], 0); dup2(out[1], 1); close(in[1]); close(out[0]); close(in[0]); close(out[1]);
            for (int k = 0; k < i; k++) { close(go[k]); close(done[k]); }
            execl(argv[1 + i * 2], argv[1 + i * 2], argv[2 + i * 2], "together", NULL);
            _exit(9);
        }
        close(in[0]); close(out[1]);
        go[i] = in[1]; done[i] = out[0];
    }
    char letter;
    for (int turn = 0; turn < TURNS; turn++) {
        for (int i = 0; i < many; i++) if (read(done[i], &letter, 1) != 1) { fprintf(stderr, "number %d stopped", i); return 2; }
        double start = now();
        for (int i = 0; i < many; i++) if (write(go[i], "g", 1) != 1) return 2;
        for (int left = many, is_done[MOST] = {0}; left > 0;) {
            struct pollfd wait[MOST]; int n = 0, which[MOST];
            for (int i = 0; i < many; i++) if (!is_done[i]) { wait[n] = (struct pollfd){.fd = done[i], .events = POLLIN}; which[n++] = i; }
            poll(wait, n, -1);
            for (int k = 0; k < n; k++) if (wait[k].revents) {
                if (read(wait[k].fd, &letter, 1) != 1) { fprintf(stderr, "number %d stopped", which[k]); return 2; }
                is_done[which[k]] = 1; left--; took[which[k]][turn] = now() - start;
            }
        }
        took[many][turn] = now() - start;
    }
    for (int i = 0; i < many; i++) { close(go[i]); }
    for (int i = 0; i < many; i++) { int how; waitpid(who[i], &how, 0); close(done[i]); if (!WIFEXITED(how) || WEXITSTATUS(how) == 3) { fputs("somebody broke the contract", stderr); return 3; } }
    fprintf(stderr, "\n");
    printf("%.1f", middle(took[many]));
    for (int i = 0; i < many; i++) printf(" %.1f", middle(took[i]));
    puts("");
}
"""
CPP_SORT = r"""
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
    printf("%.2f 0\n", took[turns / 3 + (turns - turns / 3) / 3]);
}
"""


def memory_of(thing):
    """All memory that a program has from the start, as the linker sees it."""
    said = subprocess.run(["size", *(["-m"] if sys.platform == "darwin" else ["-A"]), thing], check=True, capture_output=True, text=True).stdout
    return sum(int(n) for n in re.findall(r"(?:__bss|__data|__common|\.bss|\.data)[^\n\d]*?:?\s+(\d+)", said))


def is_quiet():
    """Do the cores have nothing else to do? Only then a time means something."""
    if sys.platform != "darwin":
        return os.getloadavg()[0] < (os.cpu_count() or 1) * 0.2
    said = subprocess.run(["top", "-l", "2", "-n", "0", "-s", "1"], capture_output=True, text=True).stdout
    idle = re.findall(r"([\d.]+)% idle", said)
    return not idle or float(idle[-1]) > 80


def wait_for_quiet(say=print, minutes=float(os.environ.get("CONTEST_WAITS", "20"))):
    """Returns if it is quiet. After so many minutes we go on, and say so."""
    until, told = time.monotonic() + minutes * 60, False
    while not is_quiet():
        if time.monotonic() > until:
            say("  This computer is busy with something else, so do not believe these times.")
            return False
        if not told:
            say("  This computer is busy with something else. Waiting until it is quiet ...")
            told = True
        time.sleep(5)
    return True


class Contest:
    def __init__(self, problem, size=None, kind=None, say=print, seed=1):
        self.problem, self.size, self.kind = problem, size or problem.usual, kind or problem.kinds[0]
        self.say, self.luck = say, random.Random(seed)
        self.known, self.wrong, self.programs, self.recipes = {}, {}, {}, {}
        self.turns, self.patience = 12, 60

    def key(self, recipe):
        return json.dumps(recipe if "own" in recipe else self.problem.without_what_does_nothing(recipe), sort_keys=True)

    def words(self, recipe):
        if "own" in recipe:
            return f"{recipe['own']}.tiny"
        recipe = self.problem.without_what_does_nothing(recipe)
        cores = self.problem.cores(recipe)
        return self.problem.words(recipe) + ("" if self.problem.on_gpu(recipe) else f", {cores} core{'s' * (cores > 1)}")

    def build(self, key):
        recipe, name = self.recipes[key], self.problem.name
        folder = self.place / f"{name}{len(self.programs)}_{abs(hash(key))}"
        folder.mkdir()
        try:
            header, code = emit(understand(self.problem.source(recipe, self.size)), name)
        except CompileError as error:
            return f"does not compile: {error}"
        (folder / f"{name}.h").write_text(header)
        (folder / f"{name}.c").write_text(code)
        (folder / "main.c").write_text(DRIVER.replace("PROBLEM", name))
        gpu, cores = self.problem.on_gpu(recipe), self.problem.cores(recipe)
        flags = [*FLAGS, "-w", *MACHINE, f"-DTINY_CORES={cores}", *["-DTINY_THREADS=0"] * (cores == 1), *["-DTINY_GPU=1", "-DTINY_GPU_HERE", f"-I{HERE / 'host'}"] * gpu, f"-I{folder}"]
        for command in (["cc", *flags, "-c", str(folder / f"{name}.c"), "-o", str(folder / "it.o")],
                        ["cc", *flags, *(GPU if gpu else []), str(folder / "it.o"), str(folder / "main.c"), "-o", str(folder / "run")]):
            done = subprocess.run(command, capture_output=True, text=True)
            if done.returncode:
                return done.stderr[:500]
        return folder / "run"

    def time(self, program, kind=None):
        """(microseconds, work of all cores), or in words what is wrong with it."""
        try:
            done = subprocess.run([program, str(self.problem.kinds.index(kind or self.kind)), str(self.turns)], capture_output=True, text=True, timeout=self.patience)
        except subprocess.TimeoutExpired:
            return "far too slow"
        if done.returncode or done.stderr:
            return done.stderr.strip()[:200] or "it crashed"
        time, work = map(float, done.stdout.split())
        return time, work

    def try_all(self, recipes):
        """Build them side by side, but time them alone."""
        fresh = list(dict.fromkeys(self.key(r) for r in recipes if self.key(r) not in self.known))
        self.recipes |= {self.key(r): r if "own" in r else self.problem.without_what_does_nothing(r) for r in recipes}
        with ThreadPoolExecutor(6) as pool:
            self.programs |= dict(zip(fresh, list(pool.map(self.build, fresh))))
        for key in fresh:
            made, recipe = self.programs[key], self.recipes[key]
            took = self.time(made) if isinstance(made, Path) else made
            if isinstance(took, str):
                self.wrong[key] = took
                self.known[key] = {"time": NEVER, "work": NEVER, "memory": NEVER, "cores": 99, "gpu": True}
                continue
            if self.patience == 60:                 # now we know what is usual
                self.turns = max(12, min(900, int(0.4e6 / took[0])))
            self.patience = min(self.patience, 6 + took[0] * self.turns * 25 / 1e6)
            self.known[key] = {"time": took[0], "work": took[1], "memory": memory_of(made.with_name("it.o")), "cores": self.problem.cores(recipe),
                               "gpu": self.problem.on_gpu(recipe)}

    def best(self, goal, among=None):
        return min(among or self.known, key=lambda key: GOALS[goal](self.known[key]))

    def front(self):
        """Everything that is not worse in every way than something else. A difference of 5 percent is noise."""
        def beats(a, b):
            better = [a[what] <= b[what] * 1.02 for what in ("time", "work", "memory", "cores", "gpu")]
            return all(better) and any(a[what] < b[what] * 0.95 for what in ("time", "work", "memory", "cores", "gpu"))
        good = [k for k in self.known if k not in self.wrong]
        return sorted((k for k in good if not any(beats(self.known[o], self.known[k]) for o in good)), key=lambda k: self.known[k]["time"])

    def child(self, one, other):
        fresh = self.problem.any_recipe(self.luck, self.size)
        out = {gene: self.luck.choice([one, other]).get(gene, fresh[gene]) if self.luck.random() > 0.2 else fresh[gene] for gene in fresh}
        self.problem.change(out, self.luck)
        return out

    def compete(self):
        """Parents are not the best at one thing. For each child we first pick what counts, so there are always good ones of every sort."""
        guests = self.problem.guests()
        first = [self.problem.any_recipe(self.luck, self.size) for _ in range(GROUP)]
        wait_for_quiet(self.say)
        self.try_all(first + guests)
        waited, before = 0, None
        for turn in range(ROUNDS):
            alive = [k for k in self.known if k not in self.wrong and "own" not in self.recipes[k]]
            now = {goal: GOALS[goal](self.known[self.best(goal)])[-1] for goal in GOALS}
            waited = 0 if before is None or any(now[g] < before[g] * 0.97 for g in GOALS) else waited + 1
            before = now if waited == 0 else before
            self.say(f"  round {turn:>2}   {len(self.known):>4} programs   the fastest {now['fastest']:,.0f} µs   {self.words(self.recipes[self.best('fastest')])}")
            if waited == PATIENCE or len(alive) < 2:
                break
            children = []
            for _ in range(GROUP):
                goal = self.luck.choice(list(GOALS))
                good = sorted(alive, key=lambda k: GOALS[goal](self.known[k]))[:8]
                children.append(self.child(*(self.recipes[min(self.luck.choices(good, k=2), key=good.index)] for _ in range(2))))
            self.try_all(children)
        self.once_more()

    def once_more(self):
        """The good ones again, turn by turn, so whatever else this computer does then happens to all of them."""
        good = set(self.front())
        for goal in GOALS:
            good |= set(sorted(self.known, key=lambda k: GOALS[goal](self.known[k]))[:3])
        good = [k for k in good if k not in self.wrong]
        found = {k: [] for k in good}
        self.quiet = wait_for_quiet(self.say)
        for _ in range(4):
            for key in good:
                took = self.time(self.programs[key])
                if isinstance(took, tuple):
                    found[key].append(took)
        for key, times in found.items():
            if times:
                self.known[key] |= {"time": min(t for t, _ in times), "work": min(w for _, w in times)}

    def cpp(self):
        """What C++ brings itself, for sorting. Only the sorting is timed."""
        folder = self.place / "cpp"
        folder.mkdir()
        header, code = emit(understand(self.problem.source({"method": "runs", "cut": 16, "helpers": 1, "looks": False}, self.size)), "sort")
        (folder / "sort.h").write_text(header)
        (folder / "sort.c").write_text(code)
        (folder / "main.cpp").write_text(CPP_SORT)
        subprocess.run(["cc", *FLAGS, "-w", *MACHINE, "-c", str(folder / "sort.c"), "-o", str(folder / "sort.o")], check=True)
        subprocess.run(["c++", "-w", "-std=c++17", *MACHINE, f"-I{folder}", str(folder / "main.cpp"), str(folder / "sort.o"), "-o", str(folder / "run")], check=True)
        return self.time(folder / "run")[0]

    def line(self, key, name=""):
        s = self.known[key]
        return f"  {name:<14}{s['time']:>9,.0f} µs {s['work']:>9,.0f} µs {s['memory'] / 1e6:>8.1f} MB   {self.words(self.recipes[key])}"

    def show(self):
        self.say(f"\n  {'':<14}{'time':>12} {'work':>12} {'memory':>11}")
        for goal in GOALS:
            self.say(self.line(self.best(goal), goal))
        front = self.front()
        for key, why in list(self.wrong.items())[:4]:
            self.say(f"  thrown out: {self.words(self.recipes[key])}: {why}")
        self.say(f"  {len(self.wrong)} of {len(self.known)} programs were wrong or far too slow. {len(front)} are not worse in every way than another one:")
        for key in front:
            self.say(self.line(key))

    def write_down(self):
        """The source of each winner, to read."""
        for goal in GOALS:
            folder = HERE / "build/contest" / self.problem.name / goal.replace(" ", "_")
            folder.mkdir(parents=True, exist_ok=True)
            for old in folder.glob("*.tiny"):
                old.unlink()
            for name, text in self.problem.source(self.recipes[self.best(goal)], self.size).items():
                (folder / f"{name}.tiny").write_text(text)
        self.say(f"  Their source is in build/contest/{self.problem.name}/")


class Team:
    """One way for each job, all at the same moment."""

    def __init__(self, contests, cores, memory, goal, say=print):
        self.contests, self.cores, self.memory, self.goal, self.say = contests, cores, memory, goal, say
        self.known = {}
        self.fronts = [self.some(c) for c in contests]

    def some(self, contest):
        """Not more than ten of each, or there are too many teams. Those that won something are always there."""
        front = list(dict.fromkeys([contest.best(goal) for goal in GOALS] + contest.front()))
        return [k for k in front if k not in contest.wrong][:10]

    def of(self, team, what):
        return sum(c.known[k][what] for c, k in zip(self.contests, team))

    def fits(self, team):
        return self.of(team, "cores") <= self.cores and self.of(team, "memory") <= self.memory and self.of(team, "gpu") <= 1

    def guess(self, team):
        """If nobody got in the way of anybody."""
        return max(c.known[k]["time"] for c, k in zip(self.contests, team)) if self.goal == "time" else self.of(team, "work")

    def play(self, team, times=2):
        """(when all are done, when each is done, the work of all cores). Twice, and the best counts."""
        for _ in range(times):
            words = [str(x) for c, k in zip(self.contests, team) for x in (c.programs[k], c.problem.kinds.index(c.kind))]
            done = subprocess.run([self.runner, *words], capture_output=True, text=True, timeout=300)
            if done.returncode:
                raise CompileError(1, f"a team did not finish: {done.stderr}")
            all_, *each = map(float, done.stdout.split())
            work = sum(map(float, re.findall(r"\d+\.\d", done.stderr)))
            if team not in self.known or self.score((all_, each, work)) < self.score(self.known[team]):
                self.known[team] = all_, each, work
        return self.known[team]

    def score(self, found):
        return found[0] if self.goal == "time" else found[2]

    def search(self, place):
        (place / "team.c").write_text(TEAM)
        self.runner = place / "team"
        subprocess.run(["cc", "-O2", "-w", str(place / "team.c"), "-o", str(self.runner)], check=True)
        teams = [t for t in itertools.product(*self.fronts) if self.fits(t)]
        if not teams:
            raise CompileError(1, "no team fits in that. Give them more cores or more memory")
        alone = tuple(c.best("fastest") for c in self.contests)
        self.quiet = wait_for_quiet(self.say)
        for team in sorted(teams, key=self.guess)[:14]:
            self.play(team)
        score = lambda team: self.score(self.known[team])
        while True:                             # change one of them, and keep that if the team gets better
            best = min((t for t in self.known if t in teams), key=score)
            near = [t for t in teams if t not in self.known and sum(a != b for a, b in zip(t, best)) == 1]
            for team in sorted(near, key=self.guess)[:12]:
                self.play(team)
            if min((t for t in self.known if t in teams), key=score) == best:
                break
        finalists = sorted((t for t in self.known if t in teams), key=score)[:3]
        self.quiet = wait_for_quiet(self.say) and self.quiet
        for team in dict.fromkeys(finalists + [alone]):
            self.known.pop(team, None)            # what was measured before may have been in a busy moment
        for _ in range(4):
            for team in dict.fromkeys(finalists + [alone]):
                self.play(team, 1)
        return min(finalists, key=score), alone, len(teams)

    def show(self, team, name):
        all_, each, work = self.known[team]
        self.say(f"\n  {name}: all done after {all_:,.0f} µs. {self.of(team, 'cores')} cores wanted, {work:,.0f} µs of work, {self.of(team, 'memory') / 1e6:.1f} MB")
        for contest, key, took in zip(self.contests, team, each):
            before = contest.known[key]["time"]
            self.say(f"    {contest.problem.name:<5} {took:>8,.0f} µs, alone {before:>8,.0f}   {contest.words(contest.recipes[key])}")


def what_there_is(words):
    """cores 6 memory 24 battery -> what a team may use, and what counts"""
    limits, goal = {"cores": os.cpu_count() or 1, "memory": NEVER}, "time"
    while words:
        if words[0] == "battery":
            goal, words = "work", words[1:]
        else:
            assert words[0] in limits
            limits[words[0]], words = float(words[1]), words[2:]
    return limits, goal


def team(limits, goal, say=print):
    with tempfile.TemporaryDirectory() as place:
        contests = []
        for problem in PROBLEMS.values():
            contest = Contest(problem, say=lambda _: None)
            contest.place = Path(place)
            say(f"{problem.name}: {contest.size:,} {contest.kind} ...")
            contest.compete()
            for name in ("fastest", "least memory", "least work", "one core"):
                say(contest.line(contest.best(name), name))
            contests.append(contest)
        them = Team(contests, limits["cores"], limits["memory"] * 1e6, goal, say)
        best, alone, many = them.search(Path(place))
        say(f"\nTHE TEAM. {many:,} teams fit in {limits['cores']:.0f} cores and {'any' if limits['memory'] == NEVER else limits['memory']} MB, and {len(them.known)} were tried. What counts is "
            f"{'when the last one is done' if goal == 'time' else 'the work of all cores'}.")
        them.show(alone, "Everyone takes what is fastest alone")
        them.show(best, "The best team")
        return them, best, alone


def table():
    lines = ["# Which way is best for what?", "", "Made by `python3 contest.py table`, on the computer that ran it. C++ is `std::sort` on one core, and only the sorting itself is timed.", "",
             "| how many | kind | what counts | the best way found | time µs | work µs | memory MB | C++ µs |", "|---|---|---|---|---|---|---|---|"]
    for size in (1000, 30000, 1000000):
        for kind in PROBLEMS["sort"].kinds:
            with tempfile.TemporaryDirectory() as place:
                contest = Contest(PROBLEMS["sort"], size, kind, say=lambda _: None)
                contest.place = Path(place)
                contest.compete()
                cpp = contest.cpp()
                for goal in ("fastest", "least memory", "least work", "one core"):
                    key = contest.best(goal)
                    s = contest.known[key]
                    lines.append(f"| {size:,} | {kind} | {goal} | {contest.words(contest.recipes[key])} | {s['time']:,.1f} | {s['work']:,.1f} | {s['memory'] / 1e6:.2f} | {cpp:,.1f} |")
                    print(lines[-1], flush=True)
    (HERE / "contest/RESULTS.md").write_text("\n".join(lines) + "\n")


def main():
    sys.stdout.reconfigure(line_buffering=True)         # so you can follow it when it goes to a file
    given = sys.argv[1:]
    try:
        if given[:1] == ["team"]:
            limits = what_there_is(given[1:])
        elif given != ["table"]:
            problem = PROBLEMS[given[0]]
            size, kind = int(given[1]) if len(given) > 1 else problem.usual, given[2] if len(given) > 2 else problem.kinds[0]
            assert size > 1 and kind in problem.kinds and len(given) < 4
    except (ValueError, AssertionError, KeyError, IndexError):
        print(__doc__)
        return 2
    if given == ["table"]:
        table()
        return 0
    if given[0] == "team":
        try:
            team(*limits)
        except CompileError as error:
            print(error.message)
            return 1
        return 0
    print(f"{problem.name}: {size:,}, {kind}. The contract is contest/{problem.name}.tiny")
    with tempfile.TemporaryDirectory() as place:
        contest = Contest(problem, size, kind)
        contest.place = Path(place)
        contest.compete()
        contest.show()
        if problem.name == "sort":
            print(f"  C++ std::sort takes {contest.cpp():,.0f} µs")
    contest.write_down()
    return 0


if __name__ == "__main__":
    sys.exit(main())
