"""Build a game written in tiny and run it. Needs SDL2 (brew install sdl2).

    python3 play.py examples/swarm.tiny                     play it
    python3 play.py examples/pong                           a folder with a main.tiny is a game too
    python3 play.py examples/swarm.tiny 600 picture.bmp     no window, save what frame 600 looks like
"""
import subprocess
import sys
from pathlib import Path

from compiler import CompileError, emit, read_files, understand

HERE = Path(__file__).parent
FLAGS = ["-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-Wall", "-Wextra", "-pthread"]
MEMORY = ("controls", "boxes", "score")
FUNCTIONS = ("start", "update")


def build(source, name, folder, extra=()):
    module = understand(source)
    missing = [m for m in MEMORY if m not in module.groups]
    missing += [f for f in FUNCTIONS if f not in [g.name for g in module.functions]]
    if missing:
        raise CompileError(1, f"a game needs {', '.join(missing)}. See host/sdl.c")
    fields = {f.name for f in module.layouts.get(module.groups["controls"].type, [])}
    if {"keep", "back"} <= fields:
        extra = [*extra, "-DGAME_KEEPS"]
    header, source = emit(module, name)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.h").write_text(header)
    (folder / f"{name}.c").write_text(source)
    sdl = subprocess.run(["sdl2-config", "--cflags", "--libs"], check=True, capture_output=True, text=True)
    program = folder / name
    subprocess.run(["cc", *FLAGS, *extra, f"-DGAME={name}", f'-DGAME_HEADER="{name}.h"', f"-I{folder}",
                    str(folder / f"{name}.c"), str(HERE / "host/sdl.c"), "-o", str(program),
                    *sdl.stdout.split()], check=True)
    return program


def home(path):
    """A game runs in its own folder, so it finds its files wherever it is started from."""
    return path if path.is_dir() else path.parent


def main():
    if len(sys.argv) not in (2, 4):
        print(__doc__)
        return 2
    path = Path(sys.argv[1])
    try:
        program = build(read_files(path), path.stem, HERE / "build" / "games")
    except CompileError as error:
        print(f"{path}, {error}")
        return 1
    picture = [sys.argv[2], Path(sys.argv[3]).absolute()] if len(sys.argv) == 4 else []
    return subprocess.run([program, *picture], cwd=home(path)).returncode


if __name__ == "__main__":
    sys.exit(main())
