"""python3 bench/many_orcs.py     how long one step of orcs/ takes with far more orcs and gnomes than the game has"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from compiler import checker, compile_text, read_files, understand  # noqa: E402
from play import build_outside  # noqa: E402

checker.MAILBOX = 20000         # everybody comes in the same step, and the game itself never needs that

MAIN = """
#include "orcs.h"
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include "outside.h"
int host_rehearses;
const char *host_picture, *host_wrong = "";
void host_seen(const void *bytes, size_t count) { (void)bytes; (void)count; }
static int by_size(const void *a, const void *b) { double x = *(double *)a - *(double *)b; return (x > 0) - (x < 0); }
int main(void) {
    static double took[300];
    unsigned sum = 2166136261u;
    orcs_start();
    for (int i = 0; i < 300; i++) {
        struct timespec a, b;
        clock_gettime(CLOCK_MONOTONIC, &a); orcs_step_world(); clock_gettime(CLOCK_MONOTONIC, &b);
        took[i] = (b.tv_sec - a.tv_sec) * 1e6 + (b.tv_nsec - a.tv_nsec) / 1e3;
        for (int k = 0; k < orcs_physics_bodies_count(); k++) {
            union { float f; unsigned u; } x = { orcs_physics_bodies_get(k).position.x };
            sum = (sum ^ x.u) * 16777619u;
        }
    }
    qsort(took, 300, sizeof *took, by_size);
    printf("%.0f %u %d", took[150], sum, orcs_physics_bodies_count());
}"""


def step_time(each, extra):
    files = read_files(HERE / "examples/orcs")
    for file, text in files.items():
        for kind in ("orc", "gnome"):
            text = text.replace(f"room for 200 {kind},", f"room for {each * 3 + 200} {kind},")
        text = text.replace("room for 600 body", f"room for {each * 6 + 600} body")
        files[file] = text.replace("repeat until n == 20", f"repeat until n == {each}")
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        header, source = compile_text(files, "orcs")
        (folder / "orcs.h").write_text(header)
        (folder / "orcs.c").write_text(source)
        (folder / "main.c").write_text(MAIN)
        silent, flags, _ = build_outside(understand(files), folder, HERE, True)
        outside = [f"-I{folder}", f"-I{HERE / 'host'}", *silent, *flags]
        subprocess.run(["cc", "-std=gnu11", "-O3", "-mcpu=native", "-ffp-contract=off", "-fwrapv", "-pthread", *extra, *outside,
                        str(folder / "orcs.c"), str(folder / "main.c"), "-o", str(folder / "many")], check=True)
        done = subprocess.run([folder / "many"], capture_output=True, text=True, cwd=HERE / "examples/orcs")
        if done.returncode:
            sys.exit(done.stderr)
        return done.stdout.split()


for each in (20, 540, 1600):
    fast, slow = step_time(each, []), step_time(each, ["-DTINY_NAMES=0"])
    print(f"{each * 2:>5} beings: {fast[0]:>6} µs by name, {slow[0]:>6} µs looking at all, "
          f"{'same' if fast[1:] == slow[1:] else 'NOT THE SAME'} ({fast[2]} bodies at the end)")
