"""Build a game written in plexi and run it. Needs SDL2 (brew install sdl2), or what the packages it uses need.

    ./plexi play examples/crates                         play it, and change it while it runs
    ./plexi play examples/crates release                 build it as fast as possible, to keep or give away
    ./plexi play examples/swarm.plexi 600 picture.bmp     no window, save what frame 600 looks like
    ./plexi play examples/crates record TAPE             play it, and keep everything that comes in: keys, mouse, files and time
    ./plexi play examples/crates replay TAPE [PICTURE]   the same again, without a window. Is everything still the same? How fast is it?
    ./plexi play examples/crates watch TAPE              the same again, and look at it

A game is one file, or a folder with a main.plexi. While you play, every file you save is used right away.
R starts the game over. If something is wrong, it says so here and in the title of the window.
"""
import os
import re
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from choices import Choices
from compiler import CompileError, emit, find_package, outside_header, understand

HERE = Path(__file__).resolve().parent.parent
FLAGS = ["-std=gnu11", "-ffp-contract=off", "-fwrapv", "-Wall", "-Wextra", "-Wno-unused-parameter", "-pthread"]
GPU = ["-DPLEXI_GPU_HERE", "-fobjc-arc", f"-I{HERE / 'host'}", str(HERE / "host/gpu.m"), "-framework", "Metal", "-framework", "Foundation"]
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
            raise CompileError(1, f"a game needs def {name}({'float dt' if wanted else ''}) in main" + (". To run a program that is not a game: ./plexi run" if name == "update" and "start" in functions else ""))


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
        if not is_silent_too and "mac" in found and sys.platform == "darwin" and os.environ.get("PLEXI_RAYLIB") != "1":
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


def write_c(source, name, folder, is_live=False, knows_lines=False, change=None, at=HERE, is_silent=None, reads=False, tapes=False):
    """plexi in, C out. Returns Parts. `at` is where the game is, to find its packages. Silent is without a window
    or sound, for tests. PLEXI_SILENT=1 does that for everything."""
    if is_silent is None:
        is_silent = os.environ.get("PLEXI_SILENT") == "1"
    module = understand(source)
    if change:
        change(module)
    check_game(module)
    header, code = emit(module, name, is_live, knows_lines, reads, tapes)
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
    game = [*FLAGS, f"-DGAME={name}", f'-DGAME_HEADER="{folder.absolute() / name}.h"', "-iquote", str(folder), str(folder / f"{name}.c"),
            str(HERE / "host/game.c"), *knows, *["-DGAME_IS_LIVE"] * is_live, *["-DGAME_TAPES"] * tapes]
    return Parts(game, [str(HERE / "host" / host), *files], ["-iquote", str(folder), f"-I{HERE / 'host'}", *flags], libraries,
                 (host, *headers, *[Path(file).read_text() for file in files]))


def on_gpu(file):
    """What to add when some memory is on gpu. Only a Mac has a gpu.m for now. Everywhere else the cores do it, with the same answer."""
    return GPU if sys.platform == "darwin" and "PLEXI_GPU_HERE" in file.read_text() else []


def sdl(what):
    done = subprocess.run(["sdl2-config", what], check=True, capture_output=True, text=True)
    return done.stdout.split()


def build(source, name, folder, extra=(), at=HERE, is_silent=None, change=None, tapes=False):
    parts = write_c(source, name, folder, at=at, is_silent=is_silent, change=change, tapes=tapes)
    program = folder / name
    subprocess.run(["cc", *parts.game, *on_gpu(folder / f"{name}.c"), "-O2", *extra, *parts.host, *parts.host_flags, "-o", str(program), *parts.libraries],
                   check=True)
    return program


class IsAGame(CompileError):
    """./plexi run of a game: not a mistake in it, so no line"""


def build_plain(source, name, folder, at=HERE, extra=(), shown=None):
    """A program that is not a game: it has a start(), and that does everything. With shown (how the user named it), a game is refused and play is named"""
    module = understand(source)
    if shown and any(f.name == "update" and [p.type for p in f.params] == ["float"] for f in module.functions):
        raise IsAGame(1, f"{shown} is a game (it has listen, stepped, draw or update), and run would only do its start() and stop, with no window. Play it: ./plexi play {shown}, or make a folder to give away: ./plexi release {shown}")
    if not any(f.name == "start" and not f.params for f in module.functions):
        raise CompileError(1, "this has no start(), so there is nothing to run")
    header, code = emit(module, name)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.h").write_text(header)
    (folder / f"{name}.c").write_text(code)
    files, flags, libraries = build_outside(module, folder, at, True)
    program = folder / name
    subprocess.run(["cc", *FLAGS, f"-DGAME={name}", f'-DGAME_HEADER="{folder.absolute() / name}.h"', "-iquote", str(folder), f"-I{HERE / 'host'}", str(folder / f"{name}.c"), *on_gpu(folder / f"{name}.c"),
                    "-O2", *extra, str(HERE / "host/run.c"), *files, *flags, "-o", str(program), *libraries], check=True)
    return program


def run_plain(path, arguments=(), shown=None):
    """./plexi run prog a b: the program can load given from arguments, and then it has a and b, each with a newline"""
    chosen = Choices.read(home(path))
    program = build_plain(chosen.files(path), path.stem, HERE / "build" / "programs", home(path), chosen.flags(), shown or str(path))
    return subprocess.run([program, *arguments], cwd=home(path)).returncode


def home(path):
    """A game runs in its own folder, so it finds its files wherever it is started from."""
    return path if path.is_dir() else path.parent


def frames_on(tape):
    """How many frames a tape has, also one that never ended because the game stopped in it. See compiler/tape.c for what is on it."""
    data = tape.read_bytes()
    begins = b"plexi tape 1\n"
    if not data.startswith(begins):
        raise CompileError(1, f"{tape} is not a tape")
    at = len(begins) + 4
    names = int.from_bytes(data[at - 4:at], "little")
    for _ in range(names):
        at = data.index(b"\n", at) + 1
    frames, is_open = 0, False
    while at < len(data):
        is_open = data[at:at + 1] != b"f"
        if is_open:
            at += 9 + max(int.from_bytes(data[at + 5:at + 9], "little", signed=True), 0)
        else:
            at += 5 + 12 * int.from_bytes(data[at + 1:at + 5], "little")
            frames += at <= len(data)
    return frames + is_open


def with_tape(path, what, tape, picture=None):
    """Keep a tape, play it, or look at it. Returns (what the program printed, its return code)"""
    chosen = Choices.read(home(path))
    program = build(chosen.files(path), path.stem, HERE / "build" / "tapes" / what, chosen.flags(), home(path), True if what == "replay" else None, chosen.change, True)
    tape = Path(tape).absolute()
    settings = {**os.environ, "PLEXI_RECORD" if what == "record" else "PLEXI_REPLAY": str(tape)}
    if what != "replay":
        return "", subprocess.run([program], cwd=home(path), env=settings).returncode
    frames = frames_on(tape) - 1                                # the first one is start()
    said = subprocess.run([program, *([str(frames), str(Path(picture).absolute())] if picture else ["time", str(frames)])], cwd=home(path), env=settings,
                          capture_output=True, text=True)
    out = said.stdout
    if not picture and said.stdout and re.match(r"[\d.]+ [\d.]+ [\d.]+ ", said.stdout):
        usual, average, slow = said.stdout.split()[:3]
        out = f"a frame takes {usual} microseconds, {average} on average, and 1 in 100 takes more than {slow}\n" + said.stdout.split("\n", 1)[1]
    return said.stderr + out, said.returncode


def release(path):
    """A folder with only what is needed to play: the program and its files."""
    folder = HERE / "build" / "release" / path.stem
    shutil.rmtree(folder, ignore_errors=True)
    if path.is_dir():
        shutil.copytree(path, folder, ignore=shutil.ignore_patterns("*.plexi", "*.py", "saved", "packages", "package.toml", "chosen.toml", ".*"))
        if (path / "saved").is_dir():
            (folder / "saved").mkdir()
    chosen = Choices.read(home(path))
    program = build(chosen.files(path), path.stem, HERE / "build" / "games",
                    ["-O3", "-DGAME_FINDS_HOME", "-DPLEXI_CHECKS=0", *chosen.flags()], home(path), change=chosen.change)
    folder.mkdir(parents=True, exist_ok=True)
    return shutil.copy2(program, folder / path.stem)


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if len(sys.argv) in (4, 5) and path.exists() and sys.argv[2] in ("record", "replay", "watch"):
        try:
            said, code = with_tape(path.absolute(), sys.argv[2], *sys.argv[3:])
        except (CompileError, OSError) as error:
            print(f"{path}, {error}" if isinstance(error, CompileError) else error)
            return 1
        print(said, end="")
        return code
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
