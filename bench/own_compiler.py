"""How fast is what the compiler in plexi makes? As C and as WebAssembly, next to the C that Python makes. One core.

    python/.venv/bin/python bench/own_compiler.py          the usual time of 25 rounds, in milliseconds, and for WebAssembly the average of 75. Wants the computer for itself
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "python"))
import selfhost                                         # noqa: E402
from compiler import compile_text                       # noqa: E402
from contestants import PROBLEMS                        # noqa: E402

ROUNDS = 25
CC = ["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-w"]
MAIN = """
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e3 + t.tv_nsec / 1e6; }
static int order(const void *a, const void *b) { double x = *(double *)a, y = *(double *)b; return (x > y) - (x < y); }
int main(void) {
    double took[ROUNDS];
    BEGIN
    for (int i = 0; i < ROUNDS; i++) { FILL; double start = now(); GO; took[i] = now() - start; if (!(RIGHT)) { puts("wrong"); return 1; } }
    qsort(took, ROUNDS, sizeof *took, order);
    printf("%.3f\\n", took[ROUNDS / 2]);
}
"""
SCRIPT = """
const plexi = { load() { return -1; }, save() { return 0; }, wrong(kind, line) { throw new Error(`line ${line}`); } };
const p = new WebAssembly.Instance(new WebAssembly.Module(BYTES), { plexi }).exports;
p.begin_all();
const took = [];
for (let i = 0; i < ROUNDS; i++) { p.fill(0, i); const start = CLOCK(); p.NAME(); took.push(CLOCK() - start); p.sure(); }
const warm = took.slice(ROUNDS >> 2);          // the first ones are slower, and the clock of jsc only knows whole milliseconds. So this is an average
(typeof print === "function" ? print : console.log)((warm.reduce((a, b) => a + b, 0) / warm.length).toFixed(6));
"""


def said(command):
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode or "wrong" in done.stdout:
        raise SystemExit(done.stdout + done.stderr)
    return float(done.stdout)


def in_c(folder, name, code, begin, fill, go, right, *flags):
    text = MAIN
    for word, new in (("ROUNDS", str(ROUNDS)), ("BEGIN", begin), ("FILL", fill), ("GO", go), ("RIGHT", right)):
        text = text.replace(word, new)
    (folder / f"{name}.c").write_text(code + text)
    subprocess.run([*CC, *flags, f"-I{HERE / 'selfhost'}", f"-I{folder}", str(folder / f"{name}.c"), "-lm", "-o", str(folder / name)], check=True)
    return said([folder / name])


def main():
    b = selfhost.chain()[1]
    to_c, to_wasm = selfhost.c_writer(b), selfhost.wasm_writer(b)
    print(f"{'':44}{'C, own':>9}{'C, Python':>11}{'WebAssembly':>13}")
    for name, size in (("sort", 1_000_000), ("way", 512)):
        problem = PROBLEMS[name]
        for recipe in [r for r in problem.guests() if "own" in r]:
            source = problem.source(recipe, size)["main"] + '\ndef sure() { when not is_right() { stop "wrong" } }\n'
            text = selfhost.compiled(b, source)[0]
            with tempfile.TemporaryDirectory() as folder:
                folder = Path(folder)
                own = in_c(folder, "own", selfhost.as_c(to_c, text), "begin_all();", "f$fill(0, i)", f"f${name}()", "(f$is_right(), r$is_right$0)")
                header, code = compile_text(source, "t")
                (folder / "t.h").write_text(header)
                theirs = in_c(folder, "theirs", code, "", "t_fill(0, i)", f"t_{name}()", "t_is_right()", "-DPLEXI_THREADS=0")
                (folder / "p.wasm").write_bytes(selfhost.as_wasm(to_wasm, text))
                node = shutil.which("node")
                script = SCRIPT.replace("ROUNDS", str(ROUNDS * 4)).replace("NAME", name).replace("CLOCK", "performance.now" if node else "preciseTime")
                script = script.replace("BYTES", f'require("fs").readFileSync("{folder}/p.wasm")' if node else f'readFile("{folder}/p.wasm", "binary")')
                (folder / "p.js").write_text(script)
                wasm = said([node or selfhost.JSC, str(folder / "p.js")]) * (1 if node else 1000)
            print(f"{name + ' ' + format(size, ',') + ', ' + str(recipe['own']):44.44}{own:9.2f}{theirs:11.2f}{wasm:13.2f}")


if __name__ == "__main__":
    main()
