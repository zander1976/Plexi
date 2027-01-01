"""Read a game like a book. For an LLM that wants to know if a game is fun or strange, and for people who look for a mistake.

    ./plexi read examples/village 60                 the first 60 seconds, when nobody does anything
    ./plexi read examples/village 60 moves.txt       the same, with moves that somebody wrote down
    ./plexi read examples/village 60 moves.txt all   every single message, and not only how many

Everything that files tell each other is a sentence, because messages are what happens in a game. A layout can say how it is told:

    layout died { says "a gnome died at {place}"
        vec3 place }

A file with moves has a time in seconds, and then what the player does. Anything that main could say is a move too:

    2      click 300 200                    a finger on the screen, for games with raylib
    3-4.5  hold 300 200                     from second 3 to 4.5
    5      press space
    6      tell gnomes send(chops, 12, vec3(4, 0, 5))

The same moves always give the same story. So read, think, write down the next move, and read again from the start.
"""
import math
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from compiler import CompileError, emit, outside_header, read_files, says, understand
from play import FLAGS, HERE, build_outside, home

LOOK_EVERY = 10         # seconds between two looks at everything
AT_ONCE = 4             # of the same kind of message in one second, before it becomes a number


class Moves:
    """What the player does. The moves in plexi become a function in main, the others a table in C."""

    def __init__(self, text, step):
        self.rows, self.lines = [], ["def player_does(int step_now) {"]
        self.source = []                    # which line of the moves each line of plexi came from
        for number, line in enumerate(text.splitlines(), 1):
            line = line.split("//")[0].strip()
            if not line:
                continue
            found = re.fullmatch(r"([\d.]+)(?:\s*-\s*([\d.]+))?\s+(.+)", line)
            if not found:
                raise CompileError(number, "a move begins with a time in seconds, like: 2.5 click 300 200")
            start = round(float(found[1]) / step)
            end = max(start + 1, round(float(found[2]) / step)) if found[2] else start + 1
            what = found[3]
            word, *rest = what.split()
            if word in ("click", "hold") and len(rest) == 2:
                self.rows.append(f'{{{start}, {end}, "{word}", "", {float(rest[0])}f, {float(rest[1])}f}}')
            elif word == "press" and len(rest) == 1 and rest[0].isalnum():
                self.rows.append(f'{{{start}, {end}, "press", "{rest[0]}", 0, 0}}')
            else:
                self.lines.append(f"when step_now >= {start} and step_now < {end} {{ {what} }}")
                self.source.append(number)
        self.lines.append("}")

    def plexi(self):
        return "\n" + "\n".join(self.lines) + "\n"

    def table(self, step):
        return f"#define STEP {step!r}f\nenum {{ MOVES = {len(self.rows)} }};\nstatic const move_ moves_[] = {{{', '.join(self.rows + ['{0}'])}}};\n"


def step_of(files):
    found = [re.search(r"^constant\s+step\s*=\s*([\d.]+)", text, re.MULTILINE) for text in files.values()]
    return float(next((f[1] for f in found if f), 0.0166667))


def play(path, seconds, moves_text="", look_every=LOOK_EVERY, change=None, extra=()):
    """Returns (module, seconds of one step, the lines that the game wrote, what went wrong)."""
    files = read_files(path)
    if change:
        change(files)
    step = step_of(files)
    moves = Moves(moves_text, step)
    lines_of_main = files["main"].count("\n") + 2
    files["main"] += moves.plexi()
    try:
        module = understand(files)
    except CompileError as error:
        at = error.line - lines_of_main - 1
        if error.file == "main" and 0 <= at < len(moves.source):
            raise CompileError(moves.source[at], f"in the moves: {error.message}") from None
        raise
    if not any(f.name == "update" for f in module.functions):
        raise CompileError(1, "this is not a game, so there is no story to read: nothing goes on in it. ./plexi run does what it says")
    header, source = emit(module, path.stem, reads=True)
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / f"{path.stem}.h").write_text(header)
        (folder / f"{path.stem}.c").write_text(source)
        (folder / "moves.h").write_text(moves.table(step))
        silent, flags, libraries = build_outside(module, folder, home(path), True)
        subprocess.run(["cc", *FLAGS, "-w", "-O1", "-DPLEXI_READS", f"-DGAME={path.stem}", f'-DGAME_HEADER="{path.stem}.h"', "-iquote", str(folder),
                        f"-I{HERE / 'host'}", str(folder / f"{path.stem}.c"), str(HERE / "host/read.c"), *silent, *flags, "-lm", *extra,
                        "-o", str(folder / "read"), *libraries], check=True)
        done = subprocess.run([folder / "read", str(round(seconds / step)), str(round(look_every / step))], capture_output=True, text=True,
                              cwd=home(path))
    return module, step, done.stdout.splitlines(), done.stderr.strip()


class Book:
    def __init__(self, module, step, tells_all=False):
        self.module, self.step, self.tells_all = module, step, tells_all
        self.out = []
        self.numbers = {}                   # layout -> [(path, type)]
        self.counts, self.values, self.words = {}, {}, []
        self.told, self.most, self.first = Counter(), Counter(), {}
        self.strange, self.happened, self.last = [], [0], 0
        self.items = {}

    def every_number(self, kind, path=()):
        if kind not in self.module.layouts:
            return [(path, kind)]
        return [one for f in self.module.layouts[kind] for one in self.every_number(f.type, (*path, f.name.rstrip("_")))]

    def values_of(self, kind, texts):
        """{path: value}"""
        if kind not in self.numbers:
            self.numbers[kind] = self.every_number(kind)
        values = {}
        for (path, part), text in zip(self.numbers[kind], texts):
            if part in ("float", "double"):
                values[path] = float(text)
            else:
                values[path] = int(text)
        return values

    def in_words(self, kind, values, sender="", owner=""):
        if kind in self.module.says:
            return says.spoken(self.module.says[kind], {("from",): sender, ("to",): owner} | values)
        inside = {}
        for path, value in values.items():
            inside.setdefault(path[:1], []).append(says.shown(value))
        parts = [" ".join([*path, *(["(" + ", ".join(all_) + ")"] if len(all_) > 1 else all_)]) for path, all_ in inside.items()]
        return ", ".join(parts)

    def clock(self, step):
        seconds = int(step * self.step + 0.0001)
        return f"{seconds // 60}:{seconds % 60:02}"

    def write(self, lines):
        """Messages are told for each second, because in a step there is too little and in a minute too much."""
        chapter, events, looks = None, [], []
        for line in [l for l in lines if l.split("\t")[0].isdigit()] + [""]:     # what the program prints itself is not part of the story
            step, *rest = line.split("\t") if line else ("", "")
            now = self.clock(int(step)) if step else None
            if now != chapter:
                self.tell_second(chapter, events, looks)
                chapter, events, looks = now, [], []
            if not line:
                break
            {"message": events, "sound": events, "word": looks, "count": looks, "item": looks, "end": looks}[rest[0]].append((int(step), rest))
        return "\n".join(self.out)

    def tell_second(self, chapter, events, looks):
        lines = self.tell_events(events) + self.tell_memory(looks)
        if lines:
            self.out += [chapter, *[f"  {line}" for line in lines]]

    def tell_events(self, events):
        kinds, sounds = defaultdict(list), Counter()
        for step, (what, *rest) in events:
            self.happened.append(step)
            if what == "sound":
                sounds[rest[0]] += 1
                continue
            name, sender, *numbers = rest
            self.told[name] += 1
            layout, owner = self.module.groups[name].type, self.module.owners[name]
            values = self.values_of(layout, numbers)
            self.look_for_strange(step, f"the message {layout} of {sender}", values)
            if self.module.says.get(layout) == "" and not self.tells_all:
                continue
            tells = f"{sender} tell{'s' * (sender != 'you')} {owner}" if "_told_" in name else f"{sender} announces"
            kinds[tells, layout].append(self.in_words(layout, values, sender, owner))
        lines = []
        for (tells, layout), all_ in kinds.items():
            has_words = layout in self.module.says
            shown = Counter(all_)
            few = list(shown.items()) if self.tells_all or len(shown) <= AT_ONCE else list(shown.items())[:2]
            for words, times in few:
                often = f" ({times} times)" if times > 1 else ""
                lines.append((words[:1].upper() + words[1:] if has_words else f"{tells} {layout}: {words}") + often)
            if len(few) < len(shown):
                rest = len(all_) - sum(times for _, times in few)
                lines.append(f"... and {rest} more like that" if has_words else f"... and {rest} more times {tells} {layout}")
        if sounds:
            lines.append("You hear " + ", ".join(f"{Path(name).stem}{f' ({n} times)' if n > 1 else ''}" for name, n in sounds.items()))
        return lines

    def tell_memory(self, looks):
        lines, words = [], []
        items = defaultdict(dict)
        has_words = {name for name, group in self.module.groups.items() if group.type in self.module.says}
        for step, (what, *rest) in looks:
            self.last = step
            if what == "word":
                words.append(rest[0])
            elif what == "count":
                name, count = rest[0], int(rest[1])
                self.most[name] = max(self.most[name], count)
                self.first.setdefault(name, count)
                is_told = name in has_words or self.tells_all or not has_words      # what is only there to draw is not a story
                if is_told and self.counts.get(name) != count and (count or self.counts.get(name)):
                    lines.append(f"{self.module.shown[name]}: " + (f"{self.counts[name]} became {count}" if name in self.counts else str(count)))
                self.counts[name] = count
            elif what == "item":
                name, at, *numbers = rest
                kind = self.module.groups[name].type
                if len(numbers) > 4 and kind not in self.module.says:
                    continue                # nobody reads sixteen numbers
                values = self.values_of(kind, numbers)
                self.look_for_strange(step, f"{self.module.shown[name]}.{at}", values)
                items[name][int(at)] = values
        for name, all_ in items.items():
            kind, shown = self.module.groups[name].type, self.module.shown[name]
            if self.module.groups[name].count is None and kind not in self.module.says:
                new = self.in_words(kind, all_[0]).strip()
                if self.values.get(name, "0") != new and any(all_[0].values()):
                    lines.append(f"{shown} is {new}")
                self.values[name] = new
                continue
            told = [self.in_words(kind, values) for values in all_.values()]
            before, self.items[name] = self.items.get(name, []), told
            told = Counter(t for t in told if t not in before)
            some = list(told.items()) if self.tells_all else list(told.items())[:8]
            lines += [words_[:1].upper() + words_[1:] + (f" ({n} times)" if n > 1 else "") for words_, n in some]
            if len(some) < len(told):
                lines.append(f"... and {len(told) - len(some)} more in {shown}")
        if words and words != self.words:
            lines.append("On the screen: " + " | ".join(words))
            self.words = words
        return lines

    def look_for_strange(self, step, who, values):
        for path, value in values.items():
            if isinstance(value, float) and not math.isfinite(value):
                self.add_strange(f"{self.clock(step)} {who}: {'.'.join(path)} is not a number any more")
            elif isinstance(value, float) and abs(value) > 1e6:
                self.add_strange(f"{who.split('.')[0]}: {'.'.join(path)} becomes very big ({value:.3g})")

    def add_strange(self, words):
        if words not in self.strange and len(self.strange) < 12:
            self.strange.append(words)

    def end(self, wrong):
        """What a reader would want to know after the last page."""
        out = ["", "At the end"]
        if wrong:
            out.append(f"  THE GAME STOPPED: {wrong}")
        moments = [*self.happened, self.last]
        gaps = [(b - a, a) for a, b in zip(moments, moments[1:])]
        if self.told:
            longest, when = max(gaps, key=lambda g: (g[0], -g[1]))
            out.append(f"  The longest time in which nothing happened: {longest * self.step:.1f} s, from {self.clock(when)}")
        else:
            out.append("  No file told another one anything.")
        for name, count in self.told.most_common(12):
            out.append(f"  {self.module.shown[name]}: {count}")
        never = [self.module.shown[n] for n in self.module.groups if n.endswith("_") and ("_told_" in n or "_news_" in n)
                 and n not in self.module.hidden and n not in self.told]
        if never:
            out.append(f"  Never happened: {', '.join(never)}")
        for name, most in self.most.items():
            group = self.module.groups[name]
            if group.is_room and most >= group.count * 0.9 > self.first[name]:         # a group that begins full is meant like that
                self.add_strange(f"{self.module.shown[name]} is almost full: {most} of {group.count}")
        out += [f"  Strange: {words}" for words in self.strange]
        return "\n".join(out)


def read(path, seconds, moves="", tells_all=False, change=None):
    module, step, lines, wrong = play(path, seconds, moves, change=change)
    book = Book(module, step, tells_all)
    return book.write(lines) + "\n" + book.end(wrong)


def main():
    words = sys.argv[1:]
    tells_all = words[-1:] == ["all"]
    words = words[:-1] if tells_all else words
    if not 1 <= len(words) <= 3 or not Path(words[0]).exists():
        print(__doc__)
        return 2
    moves = Path(words[2]).read_text() if len(words) > 2 else ""
    try:
        print(read(Path(words[0]).absolute(), float(words[1]) if len(words) > 1 else 30, moves, tells_all))
    except CompileError as error:
        print(f"{words[0]}, {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
