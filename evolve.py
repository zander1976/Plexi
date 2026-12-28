"""Find what fits a game best. Nothing that is tried here can change the game itself, only how fast it is.

    python3 evolve.py examples/orcs             the usual frame as fast as possible
    python3 evolve.py examples/orcs smooth      the slowest of every hundred frames as fast as possible
    python3 evolve.py examples/orcs battery     as little work as possible, all cores together
    python3 evolve.py examples/orcs memory      as little memory as possible

It mixes: which way each package does its work, how each memory is packed, how things are searched, how many cores
help, and how hard the C compiler tries. Then it plays the game with each mix, without a window. It looks in two ways:

    one at a time    start as it is, change one thing, keep that if it helps
    evolution        a group of mixes. The best have children with a bit of both and a few changes, the rest is forgotten

The best of both have to win again from how it was, turn by turn. What does not help is taken out. The winner goes in
GAME/chosen.toml, and play.py uses that. Throw the file away and all is as before.
"""
import os
import random
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from choices import Choices, may_be_swapped
from compiler import CompileError, find_package, read_files, understand
from compiler.report import goes_outside
from play import HERE, home, write_c

GOALS = {"fast": ("the usual frame", "µs"), "smooth": ("the slowest of every hundred frames", "µs"),
         "battery": ("work of all cores for one frame", "µs"), "memory": ("memory", "MB")}
GROUP, MOST_ROUNDS, PATIENCE = 12, 8, 3     # mixes in a group, how often they get children, and rounds without anything better
RUNS = 3                    # of each mix, and the best one counts
FINAL = 9                   # rounds between the best ones
WORTH_IT = 0.02             # less than this is noise


class Arena:
    def __init__(self, path, goal, say=print, seed=1):
        self.path, self.goal, self.say = path, goal, say
        self.luck = random.Random(seed)
        self.genes = self.find_genes()      # [(name, [(words, how to choose it)])], what it is now comes first
        self.known = {}                     # mix -> score
        self.programs = {}
        self.wanted = None                  # what comes out of the game

    # What can be chosen

    def find_genes(self):
        files, genes = read_files(self.path), []
        module = understand(files)
        fixed = goes_outside(module)
        for name in sorted(files):
            folder = find_package(name, home(self.path)) if name != "main" else None
            if folder and may_be_swapped(folder) and files[name] == (folder / f"{name}.tiny").read_text():
                ways = ["simple"] + sorted(p.stem for p in (folder / "ways").glob("*.tiny"))
                genes.append((f"{name} works by", [(way, ("ways", name, way)) for way in ways]))
        for name, group in module.groups.items():
            if name in fixed or name in module.hidden or name.endswith("_") or (group.count or 1) < 64 or group.type == "vec3" or \
                    len(module.layouts.get(group.type, [])) < 2:
                continue
            both = [group.packing, "item" if group.packing == "field" else "field"]
            genes.append((f"{module.shown[name]} packed by", [(kind, ("packing", module.shown[name], kind)) for kind in both]))
        for switch, is_used in (("search", any(g.box for g in module.groups.values())), ("names", any(g.names for g in module.groups.values())),
                                ("near", any(g.near for g in module.groups.values()))):
            if is_used:
                genes.append((switch, [("the smart way", None), ("looking at all", ("switches", switch, 0))]))
        genes.append(("cores", [("tiny picks", None), ("one", ("switches", "threads", 0)), ("always all", ("switches", "threads", 1))]))
        genes.append(("C compiler", [("-O2", ("optimize", None, "-O2")), ("-O3", ("optimize", None, "-O3"))]))
        return genes

    def choices(self, mix):
        """Only what is different from how it is now, except for the C compiler, which release wants to know."""
        chosen = Choices()
        for (_, options), at in zip(self.genes, mix):
            if at and options[at][1]:
                part, name, value = options[at][1]
                if part == "optimize":
                    chosen.optimize = value
                else:
                    getattr(chosen, part)[name] = value
        return chosen

    def words(self, mix):
        changed = [f"{name} {options[at][0]}" for (name, options), at in zip(self.genes, mix) if at]
        return ", ".join(changed) or "as it is"

    # Playing

    def build(self, mix):
        folder = self.place / "_".join(map(str, mix))
        chosen = self.choices(mix)
        parts = write_c(chosen.files(self.path), self.path.stem, folder, change=chosen.change, at=home(self.path), is_silent=True)
        subprocess.run(["cc", *parts.game, "-w", "-O2", "-DTINY_CHECKS=0", *chosen.flags(), *parts.host, *parts.host_flags,
                        "-o", str(folder / "game"), *parts.libraries], check=True)
        return folder / "game"

    def play(self, mix, frames, patience=None):
        """(score, what came out), or (None, None) if it takes too long."""
        with tempfile.TemporaryFile("w+") as said:
            game = subprocess.Popen([self.programs[mix], "time", str(frames)], stdout=said, cwd=home(self.path))
            timer = None
            if patience:
                timer = threading.Timer(patience, game.kill)
                timer.start()
            _, status, used = os.wait4(game.pid, 0)
            game.returncode = os.waitstatus_to_exitcode(status)
            if timer:
                timer.cancel()
            if game.returncode == -9 and patience:
                return None, None
            if game.returncode:
                raise CompileError(1, f"the game stopped with: {self.words(mix)}")
            said.seek(0)
            usual, _, slow, out = said.read().split()
        memory = used.ru_maxrss / (1e6 if sys.platform == "darwin" else 1e3)
        return {"fast": float(usual), "smooth": float(slow), "battery": (used.ru_utime + used.ru_stime) * 1e6 / frames,
                "memory": memory}[self.goal], out

    def begin(self):
        """See how long it takes as it is, to know how many frames are enough."""
        self.now = (0,) * len(self.genes)
        self.programs[self.now] = self.build(self.now)
        goal, self.goal = self.goal, "fast"
        usual, _ = self.play(self.now, 120)
        self.goal = goal
        self.frames = max(120, min(5000, int(600000 / max(usual, 1))))
        self.quickest = usual * self.frames / 1e6          # seconds for a whole game
        self.scores([self.now])

    def scores(self, mixes):
        """Build them side by side, but time them alone."""
        fresh = [m for m in dict.fromkeys(mixes) if m not in self.known]
        with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
            for mix, program in zip(fresh, pool.map(self.build, fresh)):
                self.programs[mix] = program
        for mix in fresh:
            best = float("inf")
            for _ in range(RUNS):
                start = time.monotonic()
                score, out = self.play(mix, self.frames, 1 + self.quickest * 5)
                if score is None:
                    break
                self.quickest = min(self.quickest, time.monotonic() - start)
                self.wanted = self.wanted or out
                if out != self.wanted:
                    raise CompileError(1, f"this changed the game, and that should never happen: {self.words(mix)}")
                best = min(best, score)
                if best > 1.5 * min(self.known.values(), default=best):
                    break                           # luck will not save this one
            self.known[mix] = best
        return [self.known[m] for m in mixes]

    # Looking for the best

    def one_at_a_time(self):
        best = self.now
        for gene, (_, options) in enumerate(self.genes):
            tries = [best[:gene] + (at,) + best[gene + 1:] for at in range(len(options))]
            scores = self.scores(tries)
            first = min(range(len(tries)), key=scores.__getitem__)
            if scores[first] < self.known[best] * (1 - WORTH_IT):
                best = tries[first]
        return best

    def child(self, group):
        """Two parents, each the better one of two that met by luck. A bit of both, and now and then something new."""
        mother, father = (min(self.luck.sample(group, 2), key=self.known.get) for _ in range(2))
        mixed = [self.luck.choice(pair) for pair in zip(mother, father)]
        for gene, (_, options) in enumerate(self.genes):
            if self.luck.random() < 1.5 / len(self.genes):
                mixed[gene] = self.luck.randrange(len(options))
        return tuple(mixed)

    def evolution(self):
        possible = 1
        for _, options in self.genes:
            possible *= len(options)
        size = min(GROUP, possible)
        group = [self.now]
        while len(group) < size:
            mix = tuple(self.luck.randrange(len(options)) for _, options in self.genes)
            if mix not in group:
                group.append(mix)
        self.scores(group)
        best, waited = min(group, key=self.known.get), 0
        for _ in range(MOST_ROUNDS):
            children = [self.child(group) for _ in range(size)]
            self.scores(children)
            group = sorted(dict.fromkeys(group + children), key=self.known.get)[:size]
            waited = 0 if self.known[group[0]] < self.known[best] * (1 - WORTH_IT) else waited + 1
            best = group[0]
            if waited == PATIENCE:
                break
        return best

    def turn_by_turn(self, mixes, rounds=FINAL):
        """Whatever else this computer does then happens to all of them. Returns all scores of each."""
        found = {mix: [] for mix in mixes}
        for at in range(rounds):
            for mix in mixes if at % 2 else reversed(mixes):
                found[mix].append(self.play(mix, self.frames)[0])
        return found

    def is_better(self, one, other, found):
        """Clearly, and nearly always."""
        a, b = found[one], found[other]
        return statistics.median(a) < statistics.median(b) * (1 - WORTH_IT) and sum(x < y for x, y in zip(a, b)) >= len(a) * 0.75

    def without_what_does_not_help(self, best):
        for gene in range(len(self.genes)):
            if best[gene]:
                without = best[:gene] + (0,) + best[gene + 1:]
                self.scores([without])
                if self.known[without] != float("inf") and not self.is_better(best, without, self.turn_by_turn([best, without], 5)):
                    best = without
        return best

    def sure_it_is_the_same(self, best):
        """Not only the last picture, but all that ever came out."""
        said = {subprocess.run([self.programs[mix], str(min(self.frames, 1500)), self.place / "last.bmp"], check=True, capture_output=True,
                               text=True, cwd=home(self.path)).stdout for mix in (self.now, best)}
        if len(said) != 1:
            raise CompileError(1, f"this changed the game, and that should never happen: {self.words(best)}")

    def run(self):
        """Returns the best mix, as Choices."""
        what, unit = GOALS[self.goal]
        possible = 1
        for _, options in self.genes:
            possible *= len(options)
        self.say(f"{self.path.name}: {len(self.genes)} things to choose, {possible:,} mixes. What counts is {what}.")
        with tempfile.TemporaryDirectory() as place:
            self.place = Path(place)
            self.begin()
            self.say(f"  as it is           {self.known[self.now]:>9.1f} {unit}   ({self.frames} frames)")
            found = []
            for name, look in (("one at a time", self.one_at_a_time), ("evolution", self.evolution)):
                before, self.known = self.known, {self.now: self.known[self.now]}   # both start knowing nothing
                best = look()
                self.say(f"  {name:<18} {self.known[best]:>9.1f} {unit}   after {len(self.known)} mixes: {self.words(best)}")
                found.append(best)
                self.known = {**before, **self.known}
            finalists = list(dict.fromkeys([self.now, *found]))
            result = self.turn_by_turn(finalists)
            best = min(finalists, key=lambda m: statistics.median(result[m]))
            if best != self.now and self.is_better(best, self.now, result):
                best = self.without_what_does_not_help(best)
            else:
                best = self.now
            if best == self.now:
                self.say("  Nothing was clearly better than how it is.")
                return Choices(), None
            self.sure_it_is_the_same(best)
            last = self.turn_by_turn([self.now, best])
            old, new = (statistics.median(last[m]) for m in (self.now, best))
            self.say(f"  THE BEST: {self.words(best)}")
            self.say(f"  {what}: {old:.1f} {unit} -> {new:.1f} {unit}")
            return self.choices(best), (old, new)


def main():
    if len(sys.argv) not in (2, 3) or not Path(sys.argv[1]).exists() or (sys.argv[2:] or ["fast"])[0] not in GOALS:
        print(__doc__)
        return 2
    path, goal = Path(sys.argv[1]).absolute(), (sys.argv[2:] or ["fast"])[0]
    try:
        chosen, times = Arena(path, goal).run()
    except CompileError as error:
        print(f"{path}, {error}")
        return 1
    file = home(path) / "chosen.toml"
    if times is None:
        if file.exists():
            print(f"{file} is still there, from another time. Throw it away if you do not want it.")
        return 0
    what, unit = GOALS[goal]
    chosen.write(home(path), [f"Made by evolve.py, for: {what}. {times[0]:.1f} {unit} -> {times[1]:.1f} {unit} on the computer that tried it.",
                              "None of this changes the game. Throw this file away and everything is as the source says."])
    print("Written to", file)
    return 0


if __name__ == "__main__":
    sys.exit(main())
