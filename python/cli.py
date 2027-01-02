"""plexi: a small language for games

  ./plexi new mygame                  a new game, that works right away
  ./plexi play examples/keg           play it, and change it while you play
  ./plexi run examples/survey         a program that is not a game: start() does everything
  ./plexi run prog.plexi a b          the same, and it can load given from arguments: a and b, each on a line
  ./plexi release examples/keg        a folder to give away
  ./plexi web examples/jam            one web page with everything in it

  ./plexi record GAME my.tape         play, and keep all that comes in
  ./plexi watch GAME my.tape          the same again
  ./plexi replay GAME my.tape         the same without a window: is everything still the same?

  An example may be written by its name, wherever it is: ./plexi run survey, or examples/survey

  ./plexi add GAME PACKAGE [VERSION]  use a package, from this folder, another one, or git
  ./plexi get GAME                    bring back exactly the packages in packages/lock.toml
  ./plexi update GAME                 take the newest of what came from git
  ./plexi packages                    what comes with plexi
  ./plexi check GAME                  is it right? Nothing is built
  ./plexi editor zed                  mistakes, colors and names in your editor. For others see editors/README.md
  ./plexi layout FILE                 where everything is in memory
  ./plexi tidy slopes FILE --write    old slopes by a name (d cost(3) / d damper) as on paper: d cost(3) / d damper
  ./plexi contract GAME               what is between the files, on one page
  ./plexi prove GAME                  do functions keep what they promise?
  ./plexi report GAME                 where the time goes, on your processor
  ./plexi from onnx MODEL.onnx FOLDER a model of PyTorch and others, as a Plexi program. Written in Plexi; --python for the old one
  ./plexi from onnx MODEL.onnx --steps   what is inside it: which steps, how many of each, and how many numbers

  ./plexi vm PROGRAM "go()"           run it on the slow machine, that shows what every line waits for
  ./plexi see PROGRAM "go()"          the same, for a model that looks: the order of steps, cores, waits, and what to rethink
  ./plexi selfhost                    the compiler that is written in plexi compiles itself
  ./plexi test                        the quick tests. ./plexi test all, ./plexi test timing, or ./plexi test NAME

Also there: choices contest evolve fuzz improve lessons machine measure read package. With only a name they say how they work.
"""
import re
import runpy
import subprocess
import sys
import unittest
from pathlib import Path

import where

HERE = Path(__file__).resolve().parent.parent
PYTHON = HERE / "python"
TESTS = PYTHON / "tests"
QUICK = ["cli", "stats", "package", "tape", "physics"]            # a few seconds each
TIMING = ["report", "machine", "evolve", "contest", "gpu", "live", "net", "game"]       # they need the computer for themselves, or look at the clock
AS_IT_IS = {"fuzz", "tidy", "server", "editor", "layout", "contest", "evolve", "improve", "lessons", "machine", "measure", "prove", "read", "report", "see", "selfhost", "vm", "web", "contract", "package"}

# What has a program behind it. That may be the name of an example, wherever that is (where.py)
PROGRAMS = {"play", "run", "release", "web", "record", "watch", "replay", "add", "get", "update", "check", "layout", "contract", "prove", "report", "vm", "see", "evolve", "machine", "read"}
PROGRAMS_BEHIND = {("selfhost", "play"), ("package", "add"), ("package", "check"), ("package", "get"), ("package", "update"), ("tidy", "slopes")}        # two words first, and then the program

START = """// Move with the arrows. Change something in here while you play, and save it.

use raylib

memory {
    here = vec3
    over = bool
}

def start() { here = vec3(400, 300, 0) }

def listen() {
    over = raylib.wants_to_stop()
    when raylib.is_down("left") { here.x = here.x - 5 }
    when raylib.is_down("right") { here.x = here.x + 5 }
    when raylib.is_down("up") { here.y = here.y - 5 }
    when raylib.is_down("down") { here.y = here.y + 5 }
}

def draw() {
    raylib.begin(800, 600, "NAME", vec3(0.1, 0.12, 0.2))
    raylib.circle(here, 24, vec3(1, 0.7, 0.3))
    raylib.show()
}
"""


def run(module, *args):
    sys.argv = [module, *args]
    try:
        runpy.run_module(module, run_name="__main__")
    except SystemExit as done:
        return done.code or 0
    return 0


def onnx_converter():
    """examples/from_onnx, built: the program that makes a Plexi program of a model"""
    from compiler import read_files
    from play import build_plain
    source = where.example("from_onnx")
    return build_plain(read_files(source), "from_onnx", HERE / "build" / "programs", source)


def from_onnx(args, program=None):
    """./plexi from onnx MODEL FOLDER [--as NAME] [--time] [--gpu] [--dump], or MODEL --steps: examples/from_onnx does it, a program in Plexi.

    A program is not given words when it starts, so they go in wishes.txt, in a folder of its own where model.onnx is the model."""
    import shutil
    import tempfile
    from compiler import CompileError
    only_steps = "--steps" in args
    args = [word for word in args if word != "--steps"]
    if len(args) < 2 and not (only_steps and args):
        print("./plexi from onnx MODEL.onnx FOLDER [--as NAME] [--time] [--gpu] [--dump]\n./plexi from onnx MODEL.onnx --steps")
        return 1
    model, folder = Path(args[0]).absolute(), None if only_steps else Path(args[1])
    if not model.exists():
        print(f"{args[0]} is not there")
        return 1
    part = args[args.index("--as") + 1] if "--as" in args else None
    wishes = [f"file {model.name}"] + ([f"as {part}"] if part else []) + [w[2:] for w in ("--time", "--gpu", "--dump") if w in args] + ["steps"] * only_steps
    if program is None:
        try:
            program = onnx_converter()
        except CompileError as error:
            print(f"examples/from_onnx, {error}")
            return 1
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        (work / "model.onnx").symlink_to(model)
        (work / "wishes.txt").write_text("\n".join(wishes) + "\n")
        done = subprocess.run([program], cwd=work)
        said = work / "said.txt"
        if said.exists():
            print(said.read_text(), end="")
        if done.returncode != 0 or only_steps:
            return done.returncode
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(work / "made.plexi", folder / f"{part or 'main'}.plexi")
        shutil.copyfile(work / "folded.f32", folder / "folded.f32")
        if "--dump" in args:
            (folder / "dump").mkdir(exist_ok=True)
    return 0


def new(name):
    from compiler import understand
    folder = Path(name)
    if folder.exists():
        print(f"{folder} is there already")
        return 1
    folder.mkdir(parents=True)
    (folder / "main.plexi").write_text(START.replace("NAME", folder.name))
    print(f"Made {folder}/main.plexi. Now: ./plexi play {folder}")
    return 0


def one_by_one(path):
    """The lines with bits that cannot go 32 at once: (file, line, why). A file that is only a part of something has none"""
    from compiler import CompileError, read_files, understand
    slow = []
    try:
        understand(read_files(path), slow)
    except (CompileError, OSError):
        return []
    return sorted(set(slow))


def check(path):
    """All mistakes, each with its line and what is wrong in it"""
    import names
    path = Path(path).absolute()
    known = names.look(path / "main.plexi" if path.is_dir() else path)
    for one in known.mistakes:
        text = known.texts[one.path].split("\n")[one.line - 1]
        print(f"{one.path.name}, line {one.line}: {one.message}\n\n    {text}\n    {' ' * one.column}{'^' * one.length}\n")
    wrong = [one for one in known.mistakes if not one.is_doubt]
    if not wrong:
        print("Nothing is wrong." if not known.mistakes else "It can be built.")
        for file, line, why in one_by_one(path):
            print(f"  {file}.plexi, line {line}: these bits go one after the other, and not 32 at once: {why}")
    return int(bool(wrong))


def shown(path, error):
    """As ./plexi check says it: the file, the line, and a ^ under the place, where that is known"""
    file = getattr(error.line, "file", None) or error.file
    if path.is_dir():
        at = path / f"{'main' if file in (None, 'main') else Path(str(file)).stem}.plexi"
    else:
        at = path if file in (None, "main") else Path(str(file))
    if not at.exists():
        return f"{path}, {error}"
    said = f"{at.name}, line {int(error.line)}: {error.message}{meant(path, at, error)}"
    lines = at.read_text().split("\n")
    if not 1 <= int(error.line) <= len(lines):
        return said
    text, column = lines[int(error.line) - 1], getattr(error.line, "column", None)
    under = f"\n    {' ' * column}{'^' * max(1, error.line.length)}" if column is not None and column < len(text) else ""
    return f"{said}\n\n    {text}{under}\n"


def meant(path, at, error):
    """Did you mean 'speed'?, as ./plexi check says it"""
    import names
    if not error.message.startswith(("unknown name", "unknown type", "there is no function called", "there is no layout called")):
        return ""
    known = names.look(path / "main.plexi" if path.is_dir() else path)
    return next((one.message[len(error.message):] for one in known.mistakes
                 if Path(one.path).resolve() == at.resolve() and one.line == int(error.line) and one.message.startswith(error.message)), "")


def packages():
    import tomllib
    for folder in sorted((HERE / "packages").iterdir()):
        about = folder / "package.toml"
        if about.exists():
            print(f"{folder.name:<10} {tomllib.loads(about.read_text()).get('about', '')}")
    return 0


def test(names):
    every = sorted(p.stem[5:] for p in TESTS.glob("test_*.py"))
    names = names or ["quick"]
    wanted = {"quick": QUICK, "timing": TIMING, "all": every, "calm": [n for n in every if n not in TIMING]}.get(names[0], names)
    bad, total, empty = [], 0, []
    for name in wanted:
        if name not in every:
            print(f"there is no test {name}. There are: {', '.join(every)}")
            return 1
        print(f"{name:<10}", end=" ", flush=True)
        extra = names[1:] if names[0] == name else []
        if extra:
            wanted[1:] = []
        done = subprocess.run([sys.executable, str(PYTHON / "testing.py"), str(TESTS / f"test_{name}.py"), *extra], capture_output=True, text=True, cwd=HERE, env={**__import__("os").environ, "PYTHONPATH": str(PYTHON)})
        skipped, notes = not_tested(done.stderr)
        ran = re.search(r"^Ran (\d+) tests? in ", done.stderr, re.M)
        nothing = ran and skipped >= int(ran.group(1))
        total += skipped
        empty += [name] * bool(nothing)
        print("NOT GOOD" if done.returncode else "NOTHING WAS TESTED, all of it was skipped" if nothing else f"good, but {skipped} skipped" if skipped else "good")
        print("".join(f"           {note}\n" for note in notes), end="")
        if done.returncode:
            bad.append(name)
            print(done.stdout[-3000:] + done.stderr[-3000:])
        if extra:
            break
    if total:
        print(f"\n{total} {'test was' if total == 1 else 'tests were'} skipped, for the reasons above." + (f" Nothing at all was tested of: {', '.join(empty)}" if empty else ""))
    return len(bad)


def not_tested(said):
    """(how many tests were skipped, [what was not tested and why]), from what testing.py and tests/needs.py say"""
    skips = re.findall(r"^skipped: (\d+) (.*)$", said, re.M)
    left = dict.fromkeys(re.findall(r"^left out: (.*)$", said, re.M))
    return sum(int(n) for n, _ in skips), [f"skipped {n}: {why}" for n, why in skips] + [f"left out of a test: {why}" for why in left]


def main():
    sys.path.insert(0, str(PYTHON))
    what, args = sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2:]
    first = 0 if what in PROGRAMS else 1 if (what, *args[:1]) in PROGRAMS_BEHIND else len(args)
    at = next((i for i in range(first, len(args)) if args[i] and not args[i].startswith("-") and not args[i].isdigit()), None)       # see --cores 6 PROGRAM
    if at is not None:
        try:
            args[at] = where.program(args[at])
        except where.NotFound as error:
            print(error)
            return 1
    if what == "play" and args:
        return run("play", *args)
    if what == "run" and args:
        from compiler import CompileError
        from play import IsAGame, run_plain
        try:
            return run_plain(Path(args[0]).absolute(), args[1:], args[0])
        except IsAGame as error:
            print(error.message)
            return 1
        except CompileError as error:
            print(shown(Path(args[0]).absolute(), error))
            return 1
    if what == "release" and len(args) == 1:
        return run("play", args[0], "release")
    if what in ("record", "watch", "replay") and len(args) in (2, 3):
        return run("play", args[0], what, *args[1:])
    if what == "new" and len(args) == 1:
        return new(args[0])
    if what == "check" and len(args) == 1:
        return check(args[0])
    if what == "packages":
        return packages()
    if what == "add" and len(args) in (2, 3):
        known = HERE / "packages" / args[1]
        return run("package", "add", args[0], str(known) if known.exists() else args[1], *args[2:])
    if what in ("get", "update") and len(args) == 1:
        return run("package", what, args[0])
    if what == "test":
        return test(args)
    if what == "from" and args and args[0] == "onnx":
        if "--python" in args:
            return run("from_onnx", *[a for a in args[1:] if a != "--python"])
        return from_onnx(args[1:])
    if what in AS_IT_IS:
        return run(what, *args)
    print(__doc__, end="")
    return what != ""


if __name__ == "__main__":
    sys.exit(main())
