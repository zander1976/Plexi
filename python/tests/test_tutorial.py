"""./plexi test tutorial     everything that TUTORIAL.md shows is true"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from compiler.units import with_units
from compiler import CompileError, compile_text, find_package, lex, parse

HERE = Path(__file__).resolve().parent.parent.parent


def files_of(block):
    """A block is main, or more files, each after a line like // bar.plexi"""
    parts = re.split(r"^// (\w+)\.plexi$", block, flags=re.M)
    files = {"main": block} if len(parts) == 1 else dict(zip(parts[1::2], parts[2::2]))
    for name, _ in parse(with_units({"main": lex(files["main"])})["main"]).uses:
        files[name] = (find_package(name, HERE) / f"{name}.plexi").read_text()
    return files


def with_question(files, question, answer, number):
    """The kind of the answer is not written there, so try them all."""
    for kind, show in (("int", '"%d"'), ("float", '"%g"'), ("bool", '"%s"')):
        more = f"\ndef asked{number}() -> {kind} {{ return {question} }}"
        made = {**files, "main": files["main"] + more}
        try:
            compile_text(made, "t")
        except CompileError as error:
            wrong = error
            continue
        value = f"t_asked{number}()" if kind != "bool" else f't_asked{number}() ? "true" : "false"'
        return made, f'printf({show} " wants {answer}\\n", {value});'
    raise wrong


def run(files, lines):
    header, source = compile_text(files, "t")
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "t.h").write_text(header)
        (folder / "t.c").write_text(source)
        (folder / "main.c").write_text('#include "t.h"\n#include <stdio.h>\nint main(void) {\n' + "\n".join(lines) + "\nreturn 0; }\n")
        subprocess.run(["cc", "-std=gnu11", "-O1", "-w", "-ffp-contract=off", "-fwrapv", "-pthread", "-fsanitize=address,undefined", f"-I{folder}",
                        str(folder / "t.c"), str(folder / "main.c"), "-o", str(folder / "run")], check=True)
        done = subprocess.run([folder / "run"], capture_output=True, text=True)
    return done.stdout.splitlines() + done.stderr.splitlines()


def main():
    text = (HERE / "docs/TUTORIAL.md").read_text()
    blocks = re.findall(r"^```(\w+)\n(.*?)^```$", text, flags=re.M | re.S)
    programs, bad, asked = [], 0, 0
    for kind, inside in blocks:
        if kind == "plexi":
            programs.append((files_of(inside), []))
            continue
        files, lines = programs[-1]
        for line in inside.splitlines():
            if kind == "do":
                lines.append(f"t_{line};")
            elif line.strip():
                question, answer = (part.strip() for part in line.rsplit("//", 1))
                files, show = with_question(files, question, answer, asked)
                lines.append(show)
                asked += 1
        programs[-1] = files, lines
    for files, lines in programs:
        said = run(files, lines)
        wrong = [line for line in said if " wants " not in line or line.split(" wants ")[0] != line.split(" wants ")[1]]
        if wrong or len(said) != sum(line.startswith("printf") for line in lines):
            bad += 1
            print("WRONG:", wrong, "in the program that begins with", next(iter(files.values())).strip().splitlines()[0])
    print(f"{len(programs)} programs, {asked} answers, {bad} programs with something wrong")
    return 1 if bad or asked < 35 else 0


if __name__ == "__main__":
    sys.exit(main())
