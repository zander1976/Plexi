"""python3 bench/threads.py     does together get faster with threads, and when is it not worth it?

Eight files each move their own things, and look at one thing in the next file."""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from compiler import compile_text

FILES = 8
MAIN = r"""
#include "herd.h"
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e6 + t.tv_nsec / 1e3; }
int main(int argc, char **argv)
{
    int steps = atoi(argv[argc - 1]);
    double best = 1e18;
    for (int round = 0; round < 15; round++) {
        double start = now();
        for (int i = 0; i < steps; i++) herd_step();
        double each = (now() - start) / steps;
        if (each < best) best = each;
    }
    printf("%.2f %.9g\n", best, herd_answer());
}
"""


def program(count):
    files = {"main": "layout animal { vec3 position\n vec3 velocity\n float energy }\ndef step() { together {\n"
                     + "".join(f"herd{i}.update()\n" for i in range(FILES)) + "} }\n"
                     "def answer() -> float { return sum(herd0.all.energy) }"}
    for i in range(FILES):
        files[f"herd{i}"] = f"""memory {{ all = {count} animal, packed by field
            leader = vec3 }}
        def pull(vec3 position, vec3 velocity, vec3 target) -> vec3 {{
            gap = target - position
            return velocity * 0.99 + gap * (0.01 / (1 + gap.x * gap.x + gap.y * gap.y + gap.z * gap.z))
        }}
        def update() {{
            other = herd{(i + 1) % FILES}.leader
            all.velocity = pull(all.position, all.velocity, other + vec3(1, 0.5, 0.25))
            all.position = all.position + all.velocity * 0.01
            all.energy = all.energy * 0.99 + all.velocity.x
            leader = all.0.position
        }}"""
    return files


def main():
    print(f"{FILES} files together. Microseconds per step, best of 15.")
    print(f"{'things':>10}{'no threads':>12}{'always':>10}{'plexi picks':>12}{'speedup':>10}")
    good = True
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "main.c").write_text(MAIN)
        for count in (10, 1000, 10000, 100000):
            header, source = compile_text(program(count), "herd")
            (folder / "herd.h").write_text(header)
            (folder / "herd.c").write_text(source)
            results = []
            for extra in (["-DPLEXI_THREADS=0"], ["-DPLEXI_THREADS=1"], []):
                subprocess.run(["cc", "-std=gnu11", "-O3", "-ffp-contract=off", "-fwrapv", "-pthread", *extra,
                                f"-I{folder}", str(folder / "herd.c"), str(folder / "main.c"), "-o",
                                str(folder / "run")], check=True)
                steps = max(5, 200000 // count)
                out = subprocess.run([folder / "run", str(steps)], check=True, capture_output=True, text=True)
                results.append(out.stdout.split())
            good = good and len({answer for _, answer in results}) == 1
            off, on, picks = (float(time) for time, _ in results)
            print(f"{count * FILES:>10,}{off:>12.2f}{on:>10.2f}{picks:>12.2f}{off / picks:>9.1f}x")
    print("Same answer every time:", "yes" if good else "NO")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
