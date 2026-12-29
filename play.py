"""Build a game written in tiny and run it. Needs SDL2 (brew install sdl2), or what the packages it uses need.

    python3 play.py examples/crates                         play it, and change it while it runs
    python3 play.py examples/crates release                 build it as fast as possible, to keep or give away
    python3 play.py examples/swarm.tiny 600 picture.bmp     no window, save what frame 600 looks like

A game is one file, or a folder with a main.tiny. While you play, every file you save is used right away.
R starts the game over. If something is wrong, it says so here and in the title of the window.
"""
import os
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from choices import Choices
from compiler import CompileError, emit, find_package, outside_header, understand

HERE = Path(__file__).parent
FLAGS = ["-std=gnu11", "-ffp-contract=off", "-fwrapv", "-Wall", "-Wextra", "-Wno-unused-parameter", "-pthread"]
GPU = ["-DTINY_GPU_HERE", "-fobjc-arc", f"-I{HERE / 'host'}", str(HERE / "host/gpu.m"), "-framework", "Metal", "-framework", "Foundation"]
FUNCTIONS = {"start": [], "update": ["float"]}
FIELDS = {"controls": ["left", "right", "up", "down", "fire", "luck"], "boxes": ["x", "y", "width", "height", "color"],
          "score": []}
TYPES = {"controls": "buttons", "boxes": "box", "score": "int"}


def has_own_window(module):
    """Without boxes there is nothing for our window to show, so then a package has to open one."""
    return "boxes" not in module.groups and any(module.outside.values())


def check_game(module):
    """A game has to have what host/game.c uses."""
    if has_own_window(module):
        for name in ("over", "again", "score"):
            if name in module.groups and (module.groups[name].type not in ("int", "bool") or module.groups[name].count is not None):
                raise CompileError(1, f"{name} in the memory of main must be one int or bool, because play.py looks at it")
    for name, fields in ({} if has_own_window(module) else FIELDS).items():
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


@dataclass
class Parts:
    """What the C compiler needs to know. The game and what is around it can be built apart."""
    game: list          # flags and files
    host: list          # files
    host_flags: list
    libraries: list
    looks: tuple        # if this is different, a window that is open cannot be used for this version


def what_is_outside(library, at):
    """(folder, what package.toml says about this library)"""
    for folder in filter(None, (find_package(library, at), at)):
        about = folder / "package.toml"
        found = tomllib.loads(about.read_text()).get("outside", {}).get(library) if about.exists() else None
        if found:
            return folder, found
    raise CompileError(1, f"nobody says how to build '{library}', which is outside. That goes in package.toml, "
                          f"as [outside.{library}]")


def build_outside(module, folder, at, is_silent):
    """(C files, flags, libraries) of everything that is written in C."""
    files, flags, libraries = [], [], []
    for library in module.outside:
        place, found = what_is_outside(library, at)
        (folder / f"outside_{library}.h").write_text(outside_header(module, library))
        is_silent_too = is_silent and "silent" in found
        if not is_silent_too and "mac" in found and sys.platform == "darwin" and os.environ.get("TINY_RAYLIB") != "1":
            files += [str(place / file) for file in found["mac"]]
            flags.append("-fobjc-arc")
            libraries += [word for name in found.get("frameworks", []) for word in ("-framework", name)]
            continue
        files += [str(place / file) for file in found["silent" if is_silent_too else "code"]]
        for need in [] if is_silent_too else found.get("needs", []):
            try:
                for kind, out in (("--cflags", flags), ("--libs", libraries)):
                    out += subprocess.run(["pkg-config", kind, need], check=True, capture_output=True, text=True).stdout.split()
            except (OSError, subprocess.CalledProcessError):
                raise CompileError(1, f"{library} needs {need}, and that is not here. {found.get('help', '')}") from None
    return files, flags, libraries


def write_c(source, name, folder, is_live=False, knows_lines=False, change=None, at=HERE, is_silent=None, reads=False):
    """tiny in, C out. Returns Parts. `at` is where the game is, to find its packages. Silent is without a window
    or sound, for tests. TINY_SILENT=1 does that for everything."""
    if is_silent is None:
        is_silent = os.environ.get("TINY_SILENT") == "1"
    module = understand(source)
    if change:
        change(module)
    check_game(module)
    header, code = emit(module, name, is_live, knows_lines, reads)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.h").write_text(header)
    (folder / f"{name}.c").write_text(code)
    files, flags, libraries = build_outside(module, folder, at, is_silent)
    headers = [outside_header(module, library) for library in module.outside]
    if has_own_window(module):
        host = "plain.c"
        knows = ["-DGAME_IS_PLAIN", *[f"-D{word}" for memory, word in
                 (("over", "GAME_ENDS"), ("again", "GAME_STARTS_OVER"), ("score", "GAME_SCORES")) if memory in module.groups]]
    else:
        host = "sdl.c"
        knows = ["-DGAME_KEEPS"] * ({"keep", "back"} <= {f.name for f in module.layouts["buttons"]})
        flags, libraries = flags + sdl("--cflags"), libraries + sdl("--libs")
    game = [*FLAGS, f"-DGAME={name}", f'-DGAME_HEADER="{name}.h"', f"-I{folder}", str(folder / f"{name}.c"),
            str(HERE / "host/game.c"), *knows, *["-DGAME_IS_LIVE"] * is_live]
    return Parts(game, [str(HERE / "host" / host), *files], [f"-I{folder}", f"-I{HERE / 'host'}", *flags], libraries,
                 (host, *headers, *[Path(file).read_text() for file in files]))


def on_gpu(file):
    """What to add when some memory is on gpu. Only a Mac has a gpu.m for now. Everywhere else the cores do it, with the same answer."""
    return GPU if sys.platform == "darwin" and "TINY_GPU_HERE" in file.read_text() else []


def sdl(what):
    done = subprocess.run(["sdl2-config", what], check=True, capture_output=True, text=True)
    return done.stdout.split()


def build(source, name, folder, extra=(), at=HERE, is_silent=None, change=None):
    parts = write_c(source, name, folder, at=at, is_silent=is_silent, change=change)
    program = folder / name
    subprocess.run(["cc", *parts.game, *on_gpu(folder / f"{name}.c"), "-O2", *extra, *parts.host, *parts.host_flags, "-o", str(program), *parts.libraries],
                   check=True)
    return program


def home(path):
    """A game runs in its own folder, so it finds its files wherever it is started from."""
    return path if path.is_dir() else path.parent


def release(path):
    """A folder with only what is needed to play: the program and its files."""
    folder = HERE / "build" / "release" / path.stem
    shutil.rmtree(folder, ignore_errors=True)
    if path.is_dir():
        shutil.copytree(path, folder, ignore=shutil.ignore_patterns("*.tiny", "*.py", "saved", "packages", "package.toml", "chosen.toml", ".*"))
        if (path / "saved").is_dir():
            (folder / "saved").mkdir()
    chosen = Choices.read(home(path))
    program = build(chosen.files(path), path.stem, HERE / "build" / "games",
                    ["-O3", "-DGAME_FINDS_HOME", "-DTINY_CHECKS=0", *chosen.flags()], home(path), change=chosen.change)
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
        chosen = Choices.read(home(path))
        program = build(chosen.files(path), path.stem, HERE / "build" / "games", chosen.flags(), home(path), change=chosen.change)
    except CompileError as error:
        print(f"{path}, {error}")
        return 1
    return subprocess.run([program, sys.argv[2], Path(sys.argv[3]).absolute()], cwd=home(path)).returncode


if __name__ == "__main__":
    sys.exit(main())
