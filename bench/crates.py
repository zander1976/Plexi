"""python3 bench/crates.py     how fast can physics.plexi of examples/crates move a heap?

The heap is 40 crates high and as wide as it needs to be. After two seconds, time one step of the world,
which is four small ones: find everything that touches, push it apart, move it."""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "python"))
from compiler import compile_text

DRIVER = r"""
#include "heap.h"
#include <stdio.h>
#include <time.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e6 + t.tv_nsec / 1e3; }
int main(void)
{
    float right = COLUMNS * 6.1f + 20, luck = 0.37f;
    heap_put((body){1, 1, {right / 2, 640, 0}, {right, 60, 0}, {0, 0, 0}, {0, 0, 0}, 0});
    heap_put((body){1, 2, {-50, 0, 0}, {60, 2000, 0}, {0, 0, 0}, {0, 0, 0}, 0});
    heap_put((body){1, 3, {right + 50, 0, 0}, {60, 2000, 0}, {0, 0, 0}, {0, 0, 0}, 0});
    for (int i = 0; i < COLUMNS * 40; i++) {
        luck = luck * (1 - luck) * 3.99f;
        float size = 2.1f + luck * 0.8f;
        luck = luck * (1 - luck) * 3.99f;
        heap_put((body){3, i, {20 + i % COLUMNS * 6.1f + luck * 0.4f, 560 - i / COLUMNS * 6.0f, 0},
                        {size, size, 0}, {0, 0, 0}, {0, 0, 0}, 1});
    }
    for (int i = 0; i < SETTLE; i++) heap_step();
    double best = 1e18;
    for (int round = 0; round < ROUNDS; round++) {
        double start = now();
        for (int i = 0; i < 10; i++) heap_step();
        double each = (now() - start) / 10;
        if (each < best) best = each;
    }
    printf("%.1f %.9g\n", best, heap_height());
}
"""


def program(columns):
    physics = (HERE.parent / "examples/crates/physics.plexi").read_text()
    assert physics.count("room for 10100 body") == 1
    return {"main": "constant is_wall = 1\ndef put(body b) { physics.put(b) }\ndef step() { together { physics.update() } }\n"
                    "def y_of(vec3 v) -> float { return v.y }\ndef height() -> float { return sum(y_of(physics.bodies.position)) }",
            "physics": physics.replace("room for 10100 body", f"room for {columns * 40 + 3} body")
                       + "\ndef put(body b) { add b to bodies }\n"}


def main():
    print("Microseconds for one step of the world. A game with 120 steps a second has 8333 for everything.")
    print(f"{'crates':>8}{'every pair':>12}{'one core':>10}{'plexi picks':>12}{'C, one core':>13}{'cores help':>12}")
    good = True
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "main.c").write_text(DRIVER)
        for columns in (5, 25, 250, 2500):
            header, source = compile_text(program(columns), "heap")
            (folder / "heap.h").write_text(header)
            (folder / "heap.c").write_text(source)

            def run(code, *extra, settle=240, rounds=30):
                subprocess.run(["cc", "-std=gnu11", "-O3", "-ffp-contract=off", "-fwrapv", "-pthread", "-DPLEXI_CHECKS=0", *extra,
                                f"-DCOLUMNS={columns}", f"-DROOM={columns * 40 + 3}", f"-DSETTLE={settle}",
                                f"-DROUNDS={rounds}", f"-I{folder}", str(code), str(folder / "main.c"), "-lm",
                                "-o", str(folder / "run")], check=True)
                time, answer = subprocess.run([folder / "run"], check=True, capture_output=True, text=True).stdout.split()
                return float(time), answer

            one, answer = run(folder / "heap.c", "-DPLEXI_THREADS=0")
            picks, same = run(folder / "heap.c")
            hand, near = run(HERE / "hand_crates.c")
            good = good and same == answer and abs(float(near) / float(answer) - 1) < 0.01
            every = "-"
            if columns <= 250:      # two crates a minute is no way to spend a life
                slow, wanted = run(folder / "heap.c", "-DPLEXI_THREADS=0", "-DPLEXI_SEARCH=0", settle=5, rounds=1)
                good = good and wanted == run(folder / "heap.c", settle=5, rounds=1)[1]
                every = f"{slow:.0f}"
            print(f"{columns * 40:>8,}{every:>12}{one:>10.0f}{picks:>12.0f}{hand:>13.0f}{one / picks:>11.1f}x")
    print("Every way of doing it gives the same answer:", "yes" if good else "NO")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
