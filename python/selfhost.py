"""Plexi in plexi: does the compiler that is written in plexi compile itself?

./plexi selfhost                 Python makes A from the source. A makes B from the same source. B makes C. B and C must be the same
./plexi selfhost FILE [OUTPUT]   compile a program with B, to our language in the middle. vm.py can run that
./plexi selfhost play GAME       compile a game with B, and play it. Only games that use packages/raylib, like examples/cellar
./plexi selfhost circle          the slow machine in plexi, as WebAssembly, runs the compiler in plexi, that makes a real program. See selfhost/from_wasm.sh
./plexi selfhost seed            write everything in selfhost/seed. From there on selfhost/build.sh needs only a C compiler, and no Python
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import play
import vm
from compiler import CompileError, middle, read_files, understand

HERE = Path(__file__).resolve().parent.parent
JSC = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc"        # every Mac has it
PARTS = ("to_c", "to_wasm", "to_spirv", "run")
BEFORE = {"to_c": ("middle", "kernels"), "to_spirv": ("middle", "kernels")}       # what goes in front of it. The others only need middle.plexi


BEHIND_EACH_OTHER = [("examples/lexer.plexi", "selfhost/in_files.plexi", "selfhost/leibniz.plexi", "selfhost/givens.plexi", "selfhost/matrices.plexi", "selfhost/touching.plexi", "selfhost/units.plexi", "selfhost/colors.plexi", "selfhost/worked_out.plexi", "selfhost/text_constants.plexi", "selfhost/answers.plexi", "selfhost/homes.plexi", "selfhost/blocks.plexi", "selfhost/points.plexi", "selfhost/bits.plexi", "selfhost/areas.plexi", "selfhost/blames.plexi", "selfhost/pulls.plexi", "selfhost/slopes.plexi", "selfhost/rates.plexi", "selfhost/picks.plexi", "selfhost/said.plexi", "selfhost/clock.plexi", "selfhost/compile.plexi", "selfhost/stories.plexi", "selfhost/checks.plexi", "selfhost/keep.plexi"),
                     *[tuple(f"selfhost/{file}.plexi" for file in (*BEFORE.get(name, ("middle",)), name)) for name in PARTS]]     # of each row, all together are one program


def source():
    """The compiler is these nine files, one behind the other."""
    return "".join((HERE / name).read_text() for name in BEHIND_EACH_OTHER[0])


def part(name):
    """One of the programs that read our language in the middle"""
    return "".join((HERE / f"selfhost/{file}.plexi").read_text() for file in (*BEFORE.get(name, ("middle",)), name))


def together(files):
    """All files as one text, the way selfhost/compile.plexi reads them: main first, and before each other one a line with its name. build.sh does the same"""
    if isinstance(files, str):
        return files
    others = sorted(set(files) - {"main"})
    return files["main"] + "".join(f"\n\x01file {name}\n{files[name]}" for name in others)


def compiled(compiler, text):
    """Let this compiler (in our language in the middle) compile this text. Returns (what it wrote, the machine)"""
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "program.plexi").write_text(together(text))
        machine = vm.Machine(compiler, home=folder, saves=True, watches=False)
        machine.call("start")
        return (Path(folder) / "program.middle").read_text(), machine


def chain(text=None):
    """A, B and C"""
    text = text or source()
    a = middle.lower(understand(text)).text()
    b, _ = compiled(a, text)
    if not b.startswith("middle"):
        raise SystemExit(f"A says no: {b}")
    c, machine = compiled(b, text)
    return a, b, c, machine


def c_writer(b):
    """The program that makes C from our language in the middle, compiled by B."""
    return compiled(b, part("to_c"))[0]


def wasm_writer(b):
    return compiled(b, part("to_wasm"))[0]


def spirv_writer(b):
    return compiled(b, part("to_spirv"))[0]


def written(writer, text, name):
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "program.middle").write_text(text)
        vm.Machine(writer, home=folder, saves=True, watches=False).call("start")
        return (Path(folder) / name).read_bytes()


def as_c(writer, text):
    return written(writer, text, "program.c").decode()


def as_wasm(writer, text):
    return written(writer, text, "program.wasm")


def run_wasm(program, folder, arguments=()):
    """Run this file with WebAssembly. Its files are in this folder, and it can load given from arguments. Returns what went wrong, or nothing."""
    node = shutil.which("node")
    start = [node] if node else [JSC]
    done = subprocess.run([*start, str(HERE / "selfhost/host.js"), *([] if node else ["--"]), str(program), str(folder), *arguments], capture_output=True, text=True)
    return done.stdout + done.stderr


def vulkan():
    """What a C compiler has to know to use Vulkan, or None if it is not here. VULKAN_SDK can say where: a folder with include and lib. On a Mac that can be MoltenVK"""
    at = os.environ.get("VULKAN_SDK")
    if not at:
        there = subprocess.run(["pkg-config", "--cflags", "--libs", "vulkan"], capture_output=True, text=True) if shutil.which("pkg-config") else None
        return there.stdout.split() if there and there.returncode == 0 else None
    lib = Path(at) / "lib"
    name = next((name for name in ("vulkan", "MoltenVK") if [*lib.glob(f"lib{name}.*")]), None)
    return [f"-I{at}/include", f"-L{lib}", f"-l{name}", f"-Wl,-rpath,{lib}"] if name else None


def build_game(files, folder, at, is_silent=None, gpu=()):
    """A game for host/game.c, compiled by B. play.py brings what is outside, and Python has no say in the game itself.
    With gpu (what vulkan() gives) memory `on gpu` can go to the graphics card."""
    b = chain()[1]
    text = compiled(b, files)[0]
    if not text.startswith("middle"):
        raise SystemExit(text)
    parts = play.write_c(files, "outside_only", folder, at=at, is_silent=is_silent)
    (folder / "game.c").write_text(as_c(c_writer(b), text))
    if gpu and "-DPLEXI_ONE_CORE" not in gpu:
        (folder / "program_spirv.h").write_bytes(written(spirv_writer(b), text, "program_spirv.h"))
        gpu = ["-DPLEXI_GPU_HERE", f"-I{HERE / 'host'}", f"-I{folder.absolute()}", str(HERE / "host/gpu_vulkan.c"), *gpu]
    has_window = "-DGAME_IS_PLAIN" in parts.game           # its own, with a package. If not, host/sdl.c makes one
    (folder / "game.h").write_text(("#include <stdint.h>" if has_window else '#include "window.h"') + "\nvoid game_start(void);\nvoid game_update(float dt);\n" +
                                   "".join(f"int32_t game_{name}_get(int32_t row);\n" for name in ("over", "again", "score")))
    knows = [word for word in parts.game if word.startswith("-DGAME_") and "HEADER" not in word]
    program = folder / "game"
    subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-w", "-DGAME=game", f'-DGAME_HEADER="{(folder / "game.h").absolute()}"', f"-I{HERE / 'selfhost'}",
                    str(folder / "game.c"), str(HERE / "host/game.c"), *knows, *parts.host, *parts.host_flags, "-o", str(program), *gpu, *parts.libraries], check=True)
    return program


def seed():
    """{file name: what is in it}"""
    b = chain()[1]
    programs = {"plexi": b, **{name: compiled(b, part(name))[0] for name in PARTS}}
    made = {f"{name}.c": as_c(programs["to_c"], programs[name]).encode() for name in ("plexi", "to_c")}
    made |= {f"{name}.middle": programs[name].encode() for name in ("plexi", "to_c", "to_wasm")}
    return made | {f"{name}.wasm": as_wasm(programs["to_wasm"], text) for name, text in programs.items()}


def main():
    if sys.argv[1:] == ["seed"]:
        for name, text in seed().items():
            (HERE / "selfhost/seed" / name).write_bytes(text)
        return 0
    if sys.argv[1:2] == ["play"] and len(sys.argv) == 3:
        path = Path(sys.argv[2])
        program = build_game(read_files(path), HERE / "build/selfhost" / path.stem, play.home(path))
        return subprocess.run([program.absolute()], cwd=play.home(path)).returncode
    if sys.argv[1:] == ["circle"]:
        return subprocess.run(["/bin/sh", str(HERE / "selfhost/from_wasm.sh")]).returncode
    try:
        a, b, c, machine = chain()
    except (CompileError, vm.Wrong) as error:
        print(error)
        return 1
    if len(sys.argv) > 1:
        made, _ = compiled(b, read_files(sys.argv[1]))
        Path(sys.argv[2]).write_text(made) if len(sys.argv) > 2 else print(made, end="")
        return not made.startswith("middle")
    print(f"the source: {source().count(chr(10)):,} lines of plexi\nA, made by Python: {a.count(chr(10)):,} lines\nB, made by A: {b.count(chr(10)):,} lines\n"
          f"C, made by B: {c.count(chr(10)):,} lines, in {machine.m.total:,} steps\nB and C are the same: {'yes' if b == c else 'NO'}")
    return b != c


if __name__ == "__main__":
    sys.exit(main())
