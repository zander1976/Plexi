"""Somebody sits with a problem for a while: reads what the slow machine says, writes a better way, and hears how good it is. Again and again.

./plexi improve way brief                        what somebody has to know: the contract, the best way so far, what it waits for, and what was tried
./plexi improve way judge FILE ["what I thought"]        is it right, and is it faster? If so it goes in contest/ways/way/
./plexi improve way ask COMMAND [rounds]         gives the brief to a command, and judges what comes back. Again, as often as you say

The command can be anything that reads a text and writes one: a script, or a model that runs on this computer. This program sends nothing anywhere
by itself. If your command does, that is up to you: the brief holds the contract, one program, and numbers.

What comes back is not trusted. It may not ask anything outside or touch files, and it runs on the slow machine first, where it cannot hang the computer.
"""
import re
import subprocess
import sys
import tempfile
from math import exp, log
from pathlib import Path

import vm
from compiler import CompileError, middle, tree, understand
from compiler.checker import find_all
from compiler.lexer import lex
from compiler.parser import parse
from contest import Contest
from contestants import PROBLEMS

HERE = Path(__file__).resolve().parent.parent
SMALL = {"sort": (1, 2, 500, 3000), "way": (2, 9, 64), "pull": (16, 100)}
MOST_STEPS = 400_000_000
# What a way may look at, but not change. Without this, it could change the question until its answer is right.
STAYS = {"sort": ["was"], "way": ["map.ground"], "pull": ["old"]}


class Judge:
    def __init__(self, name, size=None, say=print, folder=None):
        self.problem, self.say = PROBLEMS[name], say
        self.size = size or self.problem.usual
        self.ways = Path(folder) if folder else HERE / f"contest/ways/{name}"
        self.diary = self.ways / "DIARY.md"

    @staticmethod
    def filled(text, size):
        """The sizes filled in, the same as Problem.source does for a file"""
        words = {"LENGTH": size, "GRID": (size + 2) ** 2, "WIDE": size + 2, "CELLS": size * size}
        for word, number in words.items():
            text = text.replace(word, str(number))
        return text

    def source(self, text, size):
        """The contract, and this way behind it"""
        return self.problem.begin({}, size) + self.filled(text, size)

    def is_right(self, text):
        """What is wrong with it, or None"""
        try:
            program = parse(lex(self.filled(text, 9)))
            if program.uses or program.outside or list(find_all(program.functions, (tree.Load, tree.Save))):
                return "a way may not use packages, files or anything outside"
            taken = {f.name for f in program.functions} & {"fill", "is_right"}
            if taken:
                return "a way may not have its own fill or is_right"
            for size in SMALL[self.problem.name]:
                machine = vm.Machine(middle.lower(understand(self.source(text, size))), watches=False)
                for kind, words in enumerate(self.problem.kinds):
                    for seed in (1, 2):
                        machine.call("fill", kind, seed)
                        before = self.what_stays(machine)
                        machine.begin(self.problem.name)
                        if machine.run(MOST_STEPS):
                            return f"it does not end: size {size}, {words}"
                        if self.what_stays(machine) != before:
                            return f"it changes {' and '.join(STAYS[self.problem.name])}, and that is the question, not the answer"
                        if not machine.call("is_right"):
                            return f"the contract says no: size {size}, {words}, seed {seed}"
        except (CompileError, vm.Wrong) as error:
            return str(error)
        return None

    def what_stays(self, machine):
        out = []
        for name in STAYS[self.problem.name]:
            memory, _, field = name.partition(".")
            fields = [path for path, _ in machine.program.memories[memory].fields]
            out += machine.raw(memory)[fields.index(field)::len(fields)] if field else machine.raw(memory)
        return out

    def times(self, texts):
        """{name: [microseconds for each kind]}, or in words why not. All of them turn by turn, so it is fair."""
        problem, out = self.problem, {name: [] for name in texts}

        class These(type(problem)):
            def source(inner, recipe, size):
                return {"main": self.source(texts[recipe["own"]], size)}
        for kind in problem.kinds:
            contest = Contest(These(), self.size, kind, say=lambda *_: None)
            with tempfile.TemporaryDirectory() as folder:
                contest.place = Path(folder)
                contest.try_all([{"own": name} for name in texts])
                contest.once_more()
            for name in texts:
                key = contest.key({"own": name})
                if key in contest.wrong:
                    out[name] = contest.wrong[key]
                elif isinstance(out[name], list):
                    out[name].append(contest.known[key]["time"])
        return out

    def known(self):
        return {p.stem: p.read_text() for p in sorted(self.ways.glob("*.plexi"))}

    def best(self):
        """(name, its times by kind)"""
        times = {n: t for n, t in self.times(self.known()).items() if isinstance(t, list)}
        return min(times.items(), key=lambda pair: middle_of(pair[1])) if times else (None, None)

    def brief(self):
        name, times = self.best()
        contract = self.problem.contract()
        out = [f"Write a faster way for this contract, in plexi. Your answer is one block of plexi code with a `def {self.problem.name}()`, and before it, in at most three lines, what you",
               "expect and why. There is one contract, and it is put in front of your code, so do not repeat it. LENGTH in your code becomes the size, and for `way` also CELLS (all places),",
               "WIDE (size + 2) and GRID (WIDE * WIDE).", "", "What you cannot do: recursion, `return` before the last line, a function with -> that changes memory, files, packages, anything outside.",
               "An index in a path is a number or a variable: write `i = a + 1`, and then `map.i.far`. A variable cannot have the name of a field or of memory.", "",
               "## The contract", "", "```plexi", contract.strip(), "```", ""]
        if name:
            text = self.known()[name]
            source = self.source(text, self.size)
            machine = vm.Machine(middle.lower(understand(source)), sources={"main": source})
            machine.call("fill", 0, 1)
            machine.forget()
            machine.call(self.problem.name)
            out += [f"## The best so far: {name}", "", "```plexi", text.strip(), "```", "", "Microseconds, measured: " + ", ".join(
                f"{kind} {t:,.0f}" for kind, t in zip(self.problem.kinds, times)), "", f"## What it waits for ({self.problem.kinds[0]})", "",
                "This comes from a machine that pretends. It counts right, but its clock is a guess.", "", "```", vm.told(machine, self.problem.name), "```", ""]
        if self.diary.exists():
            out += ["## What was tried before", "", *self.diary.read_text().splitlines()[2:]]
        return "\n".join(out) + "\n"

    def write_down(self, name, words, thought):
        if not self.diary.exists():
            self.diary.write_text(f"# What was tried for {self.problem.name}, by improve.py\n\n")
        with self.diary.open("a") as file:
            file.write(f"- **{name}**: {words}" + (f" The idea: {' '.join(thought.split())[:400]}" if thought else "") + "\n")

    def judge(self, name, text, thought=""):
        """Returns (is it kept, in words)"""
        known = self.known()
        while name in known:
            name = re.sub(r"\d*$", lambda m: str(int(m[0] or 1) + 1), name, count=1)
        wrong = self.is_right(text)
        if wrong:
            self.write_down(name, f"wrong. {wrong}.", thought)
            return False, wrong
        times = self.times({**known, name: text})
        mine = times.pop(name)
        if isinstance(mine, str):
            self.write_down(name, f"wrong. {mine}.", thought)
            return False, mine
        others = {n: t for n, t in times.items() if isinstance(t, list)}
        best = min(others, key=lambda n: middle_of(others[n])) if others else None
        ratio = middle_of(mine) / middle_of(others[best]) if best else 0
        words = ", ".join(f"{kind} {t:,.0f}" for kind, t in zip(self.problem.kinds, mine)) + " microseconds."
        if best:
            words += f" That is {1 / ratio:.2f} times as fast as {best}."
        is_kept = ratio < 0.98                          # less than that can be luck
        if is_kept:
            (self.ways / f"{name}.plexi").write_text(text)
        self.write_down(name, ("kept. " if is_kept else "not kept. ") + words, thought)
        return is_kept, words

    def ask(self, command, rounds):
        for turn in range(1, rounds + 1):
            answer = subprocess.run(command, shell=True, input=self.brief(), capture_output=True, text=True)
            if answer.returncode or not answer.stdout.strip():
                self.say(f"round {turn}: the command gave no answer. {answer.stderr.strip()[:300]}")
                return
            block = re.search(r"```\w*\n(.*?)```", answer.stdout, re.DOTALL)
            text, thought = (block[1], answer.stdout[:block.start()]) if block else (answer.stdout, "")
            is_kept, words = self.judge("asked", text, thought)
            self.say(f"round {turn}: {'kept' if is_kept else 'not kept'}. {words}")


def middle_of(times):
    """One number for all kinds, where twice as fast on one is worth as much as on any other."""
    return exp(sum(map(log, times)) / len(times))


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in PROBLEMS:
        print(__doc__)
        return 1
    judge, what, more = Judge(sys.argv[1]), sys.argv[2], sys.argv[3:]
    if what == "brief":
        print(judge.brief(), end="")
    elif what == "judge" and more:
        is_kept, words = judge.judge(Path(more[0]).stem, Path(more[0]).read_text(), " ".join(more[1:]))
        print("kept:" if is_kept else "not kept:", words)
    elif what == "ask" and more:
        judge.ask(more[0], int(more[1]) if len(more) > 1 else 1)
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
