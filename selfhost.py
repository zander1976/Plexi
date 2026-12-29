"""Tiny in tiny: does the compiler that is written in tiny compile itself?

python3 selfhost.py                 Python makes A from the source. A makes B from the same source. B makes C. B and C must be the same
python3 selfhost.py FILE [OUTPUT]   compile a program with B, to our language in the middle. vm.py can run that
python3 selfhost.py seed            write B as C in selfhost/seed. From there on selfhost/build.sh needs only a C compiler, and no Python
"""
import sys
import tempfile
from pathlib import Path

import vm
from compiler import CompileError, middle, understand

HERE = Path(__file__).parent


def source():
    """The compiler is these two files, one behind the other."""
    return (HERE / "examples/lexer.tiny").read_text() + (HERE / "selfhost/compile.tiny").read_text()


def compiled(compiler, text):
    """Let this compiler (in our language in the middle) compile this text. Returns (what it wrote, the machine)"""
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "program.tiny").write_text(text)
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
    return compiled(b, (HERE / "selfhost/to_c.tiny").read_text())[0]


def as_c(writer, text):
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "program.middle").write_text(text)
        vm.Machine(writer, home=folder, saves=True, watches=False).call("start")
        return (Path(folder) / "program.c").read_text()


def seed():
    """{file name: C}"""
    b = chain()[1]
    writer = c_writer(b)
    return {"tiny.c": as_c(writer, b), "to_c.c": as_c(writer, writer)}


def main():
    if sys.argv[1:] == ["seed"]:
        for name, text in seed().items():
            (HERE / "selfhost/seed" / name).write_text(text)
        return 0
    try:
        a, b, c, machine = chain()
    except (CompileError, vm.Wrong) as error:
        print(error)
        return 1
    if len(sys.argv) > 1:
        made, _ = compiled(b, Path(sys.argv[1]).read_text())
        Path(sys.argv[2]).write_text(made) if len(sys.argv) > 2 else print(made, end="")
        return not made.startswith("middle")
    print(f"the source: {source().count(chr(10)):,} lines of tiny\nA, made by Python: {a.count(chr(10)):,} lines\nB, made by A: {b.count(chr(10)):,} lines\n"
          f"C, made by B: {c.count(chr(10)):,} lines, in {machine.m.total:,} steps\nB and C are the same: {'yes' if b == c else 'NO'}")
    return b != c


if __name__ == "__main__":
    sys.exit(main())
