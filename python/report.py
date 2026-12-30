"""Where does the time of a game go, and why? For people, and for an LLM that wants to make it faster.

    ./plexi report examples/crates           600 frames without a window
    ./plexi report examples/crates 2000      more of them

Writes build/report/GAME.txt. It has four parts:
  1. how long a frame takes
  2. time for each line, measured by the processor (macOS with Xcode only)
  3. memory for each line and each field: every access that is left after optimizing, in a model of the cache
  4. what happens if memory is packed the other way. That never changes the answer, so it can just be tried
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from compiler import CompileError, read_files, understand
from compiler.report import goes_outside
from play import HERE, home, write_c

XCODE = Path("/Applications/Xcode.app/Contents/Developer")
WHAT_C_DOES = {"touching.c": "(finding what touches)", "threads.c": "(sharing work between cores)", "near.c": "(finding what is near)", "names.c": "(finding by name)", "memory.c": "(moving memory)", "clock.c": "(the clock)", "each.c": "(what a group sends)",
               "everything.c": "(files)", "files.c": "(files)", "promises.c": "(promises)"}
RUNS = 5


class Report:
    def __init__(self, path, frames):
        self.path, self.frames = path, frames
        self.source = read_files(path)
        self.name = path.stem
        self.out = []

    def say(self, words=""):
        print(words, flush=True)
        self.out.append(words)

    def parts(self, folder, change=None):
        return write_c(self.source, self.name, folder, knows_lines=True, change=change, at=home(self.path), is_silent=True)

    def build(self, folder, *extra, change=None):
        parts = self.parts(folder, change)
        subprocess.run(["cc", *parts.game, "-w", "-O3", "-g", "-DPLEXI_CHECKS=0", *extra, *parts.host, *parts.host_flags,
                        "-o", str(folder / "game"), *parts.libraries], check=True)
        return folder / "game"

    def time(self, game, runs=RUNS, frames=None):
        """(usual frame, average frame, slowest of a hundred, what came out), of the best run."""
        said = [subprocess.run([game, "time", str(frames or self.frames)], check=True, capture_output=True, text=True,
                               cwd=home(self.path)).stdout.split() for _ in range(runs)]
        assert len({s[3] for s in said}) == 1, "the game is not the same every time"
        return tuple(min(float(s[i]) for s in said) for i in range(3)) + (said[0][3],)

    # Code to lines

    def lines_of(self, game, base, addresses):
        """{address: [(file, line), ...]}, the innermost first. What the compiler folded together is taken apart."""
        addresses = sorted(addresses)
        chains = {}
        for at in range(0, len(addresses), 500):
            some = addresses[at:at + 500]
            text = subprocess.run(["atos", "-i", "-fullPath", "-o", str(game), "-l", hex(base),
                                   *map(hex, some)], capture_output=True, text=True).stdout
            for address, part in zip(some, text.split("\n\n")):
                chains[address] = [(Path(file).name, int(line)) for file, line in re.findall(r"\(([^()]+):(\d+)\)", part)]
        return chains

    def owner(self, chain):
        """The line of plexi this is for. Or in words, if it is for something that C does for all of them."""
        for file, line in chain:
            if file.endswith(".plexi") and line > 0:
                return f"{file}:{line}"
            if file in WHAT_C_DOES:
                return WHAT_C_DOES[file]
        return "(outside the game)"

    def words(self, owner):
        if ".plexi:" not in owner:
            return ""
        file, line = owner.split(".plexi:")
        return self.source[file].split("\n")[int(line) - 1].strip()[:90]

    # The parts

    def part_time(self, game):
        self.best = self.time(game)
        self.say(f"1. A FRAME. {self.frames} frames, best of {RUNS} runs, in microseconds. 16667 is 60 frames a second.\n")
        self.say(f"   usual {self.best[0]:.0f}, average {self.best[1]:.0f}, slowest of every hundred {self.best[2]:.0f}\n")

    def part_lines(self, game, folder):
        self.say("2. TIME FOR EACH LINE, of all cores together, measured by the processor.\n")
        samples = self.profile(game, folder)
        if not samples:
            self.say("   Nothing measured. This needs macOS with Xcode, and a game that is not done in a moment.\n")
            return
        base = samples["base"]
        chains = self.lines_of(game, base, {a for stack, _ in samples["stacks"] for a in stack})
        total, by_owner = 0, defaultdict(float)
        for stack, weight in samples["stacks"]:
            by_owner[self.owner([step for a in stack for step in chains.get(a, [])] if stack else [])] += weight
            total += weight
        for owner, weight in sorted(by_owner.items(), key=lambda o: -o[1])[:20]:
            if weight / total >= 0.005:
                self.say(f"   {weight / total:6.1%}  {owner:<30}{self.words(owner)}")
        self.say(f"\n   from {len(samples['stacks'])} samples\n")

    def profile(self, game, folder):
        env = dict(os.environ)
        if XCODE.exists():
            env["DEVELOPER_DIR"] = str(XCODE)
        trace = folder / "time.trace"
        try:
            subprocess.run(["xcrun", "xctrace", "record", "--template", "CPU Profiler", "--output", trace, "--launch", "--",
                            game, "time", str(max(self.frames, 1500))], check=True, capture_output=True, env=env, cwd=home(self.path))
            text = subprocess.run(["xcrun", "xctrace", "export", "--input", trace, "--xpath",
                                   '/trace-toc/run/data/table[@schema="cpu-profile"]'], check=True, capture_output=True, env=env).stdout
        except (OSError, subprocess.CalledProcessError):
            return None
        known, base, stacks = {}, None, []
        root = ET.fromstring(text)
        for node in root.iter():                # things are written once, and later only their number
            if "id" in node.attrib:
                known[node.attrib["id"]] = node
        whole = lambda node: known[node.attrib["ref"]] if "ref" in node.attrib else node
        for row in root.iter("row"):
            cells = {whole(c).tag: whole(c) for c in row}
            stack = []
            frames = cells["tagged-backtrace"].iter("frame") if "tagged-backtrace" in cells else []
            for depth, frame in enumerate(map(whole, frames)):
                binary = next((whole(b) for b in frame.iter("binary")), None)
                if binary is None or Path(binary.attrib.get("path", "")).name != game.name:
                    continue
                base = int(binary.attrib["load-addr"], 16)
                address = int(frame.attrib["addr"], 16) & ~3
                stack.append(address if depth == 0 else address - 4)        # others are where it will return to
            if "cycle-weight" in cells:
                stacks.append((stack, float(cells["cycle-weight"].text)))
        return {"base": base, "stacks": stacks} if base else None

    def part_memory(self, folder):
        frames = min(self.frames, 120)              # following every access is slow
        wanted = self.time(self.build(folder), 1, frames)[3]
        made = self.parts(folder)
        flags = ["-std=gnu11", "-O3", "-g", "-w", "-DPLEXI_CHECKS=0", "-DPLEXI_THREADS=0", "-DGAME_WATCHES_MEMORY", f"-I{HERE / 'host'}",
                 f"-I{folder}", "-ffp-contract=off", "-fwrapv"]
        parts = []
        # Without vectors, because clang does not tell about the widest ones. The memory used is the same.
        watched = ["-fsanitize-coverage=func,trace-loads,trace-stores", "-fno-vectorize", "-fno-slp-vectorize"]
        for source, more in ((folder / f"{self.name}.c", watched), (HERE / "host/memory.c", []),
                             *[(Path(file), made.host_flags) for file in made.host],
                             (HERE / "host/game.c", [c for c in made.game if c.startswith("-D")])):
            parts.append(folder / (source.stem + ".watched.o"))
            subprocess.run(["cc", *flags, *more, "-c", str(source), "-o", str(parts[-1])], check=True)
        game = folder / "watched"
        subprocess.run(["cc", "-g", "-pthread", *map(str, parts), "-o", str(game), *made.libraries], check=True)
        said = subprocess.run([game, "time", str(frames)], check=True, capture_output=True, text=True, cwd=home(self.path)).stdout
        assert said.split()[-1] == wanted, "watching memory changed the game"
        rows = [line.split() for line in said.splitlines()]
        base = int(next(r[1] for r in rows if r[0] == "base"), 16)
        codes = {int(r[1], 16) - 4: r[2:] for r in rows if r[0] == "code"}
        chains = self.lines_of(game, base, codes)
        by_owner, used = defaultdict(lambda: [0] * 6), defaultdict(set)
        for address, row in codes.items():
            owner = self.owner(chains.get(address, []))
            by_owner[owner] = [a + int(b) for a, b in zip(by_owner[owner], row[:6])]
            used[owner] |= {f for f in row[6:] if f != "-"}
        self.watched = frames
        self.say("3. MEMORY, on one core, for one frame. A miss is a line of 128 bytes that was not near. The processor guesses")
        self.say("   a next line well, so what hurts is a jump. This is a model of the cache, but the accesses are real.\n")
        self.say(f"   {'accesses':>10}{'misses':>9}{'jumps':>8}   line")
        for owner, c in sorted(by_owner.items(), key=lambda o: -(o[1][4] * 10 + o[1][3]))[:15]:
            if c[3] >= frames:
                self.say(f"   {self.each(c[0] + c[1]):>10}{self.each(c[3]):>9}{self.each(c[4]):>8}   {owner:<28}{self.words(owner)}")
                if used[owner]:
                    self.say(f"{'':>33}uses {self.short(used[owner])}")
        self.say(f"\n   {'reads':>10}{'writes':>10}{'misses':>9}{'jumps':>8}   field")
        fields = {r[1]: [int(x) for x in r[2:]] for r in rows if r[0] == "field"}
        for name, c in sorted(fields.items(), key=lambda f: -(f[1][4] * 10 + f[1][3])):
            if c[0] + c[1] >= frames * 100:
                self.say(f"   {self.each(c[0]):>10}{self.each(c[1]):>10}{self.each(c[3]):>9}{self.each(c[4]):>8}   "
                         f"{'(notes about what touches, and variables)' if name == '-' else name}")
        self.say()

    def each(self, count):
        return f"{count / self.watched:,.0f}"

    @staticmethod
    def short(fields):
        """physics.bodies: position, half"""
        groups = defaultdict(list)
        for field in sorted(fields):
            group, _, name = field.rpartition(".")
            groups[group or name].append(name)
        return "; ".join(group if names == [group] else f"{group}: {', '.join(names)}" for group, names in groups.items())

    def part_packing(self, folder):
        module = understand(self.source)
        groups = [n for n, g in module.groups.items() if n not in module.hidden and n not in goes_outside(module) and (g.count or 1) >= 64
                  and len(module.layouts.get(g.type, [])) > 1 and g.type != "vec3" and not n.endswith("_")]
        self.say("4. PACKED THE OTHER WAY. The answer is the same, only the time is not. A few percent is noise.\n")
        if not groups:
            self.say("   There is no memory with many items here.\n")
        for name in groups:
            now = module.groups[name].packing
            other = "field" if now == "item" else "item"

            def change(changed):
                for one in (name, f"{name}_past_"):
                    if one in changed.groups:
                        changed.groups[one].packing = other
            game = self.build(folder, change=change)
            shutil.copy2(game, folder / "other")
            original = self.build(folder)
            times = [(self.time(original, 1), self.time(folder / "other", 1)) for _ in range(RUNS)]
            assert {t[1][3] for t in times} == {self.best[3]}, "packing changed the answer, and that is a mistake in plexi"
            before, after = (min(t[i][1] for t in times) for i in range(2))
            difference = after / before - 1
            words = "about the same" if abs(difference) < 0.04 else f"{abs(difference):.0%} {'slower' if difference > 0 else 'FASTER'}"
            self.say(f"   {module.shown[name]}: by {other} instead of by {now} is {words} ({before:.0f} -> {after:.0f})")
        self.say()

    def run(self):
        self.say(f"REPORT ABOUT {self.path.name}\n")
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            game = self.build(folder)
            self.part_time(game)
            self.part_lines(game, folder)
            self.part_memory(folder)
            self.part_packing(folder)
        file = HERE / "build" / "report" / f"{self.name}.txt"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("\n".join(self.out) + "\n")
        print("Written to", file)


def main():
    if len(sys.argv) not in (2, 3) or not Path(sys.argv[1]).exists():
        print(__doc__)
        return 2
    try:
        Report(Path(sys.argv[1]).absolute(), int(sys.argv[2]) if len(sys.argv) > 2 else 600).run()
    except CompileError as error:
        print(f"{sys.argv[1]}, {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
