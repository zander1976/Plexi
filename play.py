"""Build a game written in tiny and run it. Needs SDL2 (brew install sdl2).

    python3 play.py examples/crates                         play it, and change it while it runs
    python3 play.py examples/crates release                 build it as fast as possible, to keep or give away
    python3 play.py examples/swarm.tiny 600 picture.bmp     no window, save what frame 600 looks like

A game is one file, or a folder with a main.tiny. While you play, every file you save is used right away.
R starts the game over. If something is wrong, it says so here and in the title of the window.
"""
import shutil
import subprocess
import sys
from pathlib import Path

from compiler import CompileError, emit, read_files, understand

HERE = Path(__file__).parent
FLAGS = ["-std=gnu11", "-ffp-contract=off", "-fwrapv", "-Wall", "-Wextra", "-pthread"]
FUNCTIONS = {"start": [], "update": ["float"]}
FIELDS = {"controls": ["left", "right", "up", "down", "fire", "luck"], "boxes": ["x", "y", "width", "height", "color"],
          "score": []}
TYPES = {"controls": "buttons", "boxes": "box", "score": "int"}


def check_game(module):
    """A game has to have what host/game.c uses."""
    for name, fields in FIELDS.items():
        if name not in module.groups:
            raise CompileError(1, f"a game needs {name} in the memory of main. See host/game.c")
        kind = module.groups[name].type
        if kind != TYPES[name]:
            raise CompileError(1, f"{name} must be made of {TYPES[name]}, not {kind}")
        for field in fields:
            if field not in [f.name for f in module.layouts[kind]]:
                raise CompileError(1, f"the window needs '{field}' in the layout {kind}")
    functions = {f.name: f for f in module.functions}
    for name, wanted in FUNCTIONS.items():
        if name not in functions or [p.type for p in functions[name].params] != wanted:
            raise CompileError(1, f"a game needs def {name}({'float dt' if wanted else ''}) in main")


def write_c(source, name, folder, is_live=False, knows_lines=False, change=None):
    """tiny in, C out. Returns what the C compiler needs to know to build it."""
    module = understand(source)
    if change:
        change(module)
    check_game(module)
    header, code = emit(module, name, is_live, knows_lines)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.h").write_text(header)
    (folder / f"{name}.c").write_text(code)
    fields = {f.name for f in module.layouts["buttons"]}
    return [*FLAGS, f"-DGAME={name}", f'-DGAME_HEADER="{name}.h"', f"-I{folder}", str(folder / f"{name}.c"),
            str(HERE / "host/game.c"), *["-DGAME_KEEPS"] * ({"keep", "back"} <= fields),
            *["-DGAME_IS_LIVE"] * is_live]


def sdl():
    done = subprocess.run(["sdl2-config", "--cflags", "--libs"], check=True, capture_output=True, text=True)
    return done.stdout.split()


def build(source, name, folder, extra=()):
    code = write_c(source, name, folder)
    program = folder / name
    subprocess.run(["cc", *code, "-O2", *extra, str(HERE / "host/sdl.c"), "-o", str(program), *sdl()], check=True)
    return program


def home(path):
    """A game runs in its own folder, so it finds its files wherever it is started from."""
    return path if path.is_dir() else path.parent


def release(path):
    """A folder with only what is needed to play: the program and its files."""
    folder = HERE / "build" / "release" / path.stem
    shutil.rmtree(folder, ignore_errors=True)
    if path.is_dir():
        shutil.copytree(path, folder, ignore=shutil.ignore_patterns("*.tiny", "saved", ".*"))
        if (path / "saved").is_dir():
            (folder / "saved").mkdir()
    program = build(read_files(path), path.stem, HERE / "build" / "games", ["-O3", "-DGAME_FINDS_HOME", "-DTINY_CHECKS=0"])
    folder.mkdir(parents=True, exist_ok=True)
    return shutil.copy2(program, folder / path.stem)


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if len(sys.argv) not in (2, 3, 4) or not path.exists() or (len(sys.argv) == 3 and sys.argv[2] != "release"):
        print(__doc__)
        return 2
    path = path.absolute()
    if len(sys.argv) == 2:
        from live import Live
        return Live(path).run()
    try:
        if len(sys.argv) == 3:
            print("Built", release(path))
            return 0
        program = build(read_files(path), path.stem, HERE / "build" / "games")
    except CompileError as error:
        print(f"{path}, {error}")
        return 1
    return subprocess.run([program, sys.argv[2], Path(sys.argv[3]).absolute()], cwd=home(path)).returncode


if __name__ == "__main__":
    sys.exit(main())
