"""python3 bench/gpu.py     one core, all cores, or the GPU: which is fastest for what? And does plexi pick that one?

The same program every time, and it has to give the same bits every time."""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "python"))
from compiler import compile_text  # noqa: E402
from play import FLAGS, GPU  # noqa: E402

BEGIN = """layout dot { vec3 place
 vec3 speed
 float warm }
memory { all = {count} dot, packed by field, near by place, on gpu }
def start() { each all as me at i { place = vec3(luck(i, 1), luck(i, 2), luck(i, 3)) * root(as_float({count}))
 speed = vec3(luck(i, 4), luck(i, 5), 0) } }
def far(vec3 v) -> float { return v.x * v.x + v.y * v.y + v.z * v.z }
"""
JOBS = {
    "move, a few sums each": ("each all { speed = speed * 0.99 + place * -0.001\n place = place + speed * 0.01 }", (1000, 10000, 100000, 1000000, 4000000)),
    "warm, 200 sums each": ("each all { count i below 100 { warm = warm * 0.99 + place.x * 0.01 } }", (1000, 10000, 100000, 1000000)),
    "follow the nearest": ("each all as me at i { find all as it at j where j != i nearest to me.place { speed = (it.place - me.place) * 0.1 }\n place = place + speed * 0.01 }",
                           (1000, 10000, 100000)),
    "everyone pulls everyone": ("each all as me { pull = vec3(0, 0, 0)\n in order all as it { gap = it.place - me.place\n away = far(gap) + 1\n pull = pull + gap / (away * root(away)) }\n"
                                " speed = speed + pull * 0.001\n place = place + speed * 0.01 }", (1000, 4000, 16000)),
}
MAIN = r"""
#include "t.h"
#include "gpu.h"
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <stdlib.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC_RAW, &t); return t.tv_sec * 1e6 + t.tv_nsec / 1e3; }
static int by_size(const void *a, const void *b) { double x = *(double *)a - *(double *)b; return (x > 0) - (x < 0); }
int main(void) {
    static double took[STEPS]; unsigned sum = 0;
    t_start();
    for (int i = 0; i < STEPS; i++) { double a = now(); t_step(); took[i] = now() - a; }
    for (int i = 0; i < t_all_count(); i++) { dot d = t_all_get(i); unsigned u[7]; memcpy(u, &d, sizeof u); for (int k = 0; k < 7; k++) sum = (sum ^ u[k]) * 16777619u; }
    qsort(took + STEPS / 3, STEPS - STEPS / 3, sizeof *took, by_size);
    printf("%.1f %08x %d\n", took[STEPS / 3 + (STEPS - STEPS / 3) / 2], sum, (int)gpu_trips_);
}
"""
WAYS = (["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"], ["-DPLEXI_GPU=0"], ["-DPLEXI_GPU=1"], [])


def main():
    good = True
    print(f"Microseconds for one step, the middle one of many.\n{'':<26}{'items':>10}{'one core':>12}{'all cores':>12}{'GPU':>12}{'plexi picks':>12}")
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "main.c").write_text(MAIN)
        for job, (code, counts) in JOBS.items():
            for count in counts:
                header, source = compile_text(BEGIN.replace("{count}", str(count)) + f"def step() {{ {code} }}", "t")
                (folder / "t.h").write_text(header)
                (folder / "t.c").write_text(source)
                found = []
                for way in WAYS:
                    steps = 60 if count >= 1000000 or "every" in job else 300
                    subprocess.run(["cc", *FLAGS, "-O3", "-mcpu=native", *GPU, *way, f"-DSTEPS={steps}", f"-I{folder}", str(folder / "t.c"), str(folder / "main.c"),
                                    "-o", str(folder / "run")], check=True)
                    done = subprocess.run([folder / "run"], check=True, capture_output=True, text=True)
                    found.append(done.stdout.split()[:2])
                    if done.stderr or (way == ["-DPLEXI_GPU=1"] and done.stdout.split()[2] == "0"):
                        sys.exit(f"the GPU did not do this: {done.stderr}")
                same = len({bits for _, bits in found}) == 1
                good = good and same
                print(f"{job:<26}{count:>10,}" + "".join(f"{float(time):>12,.0f}" for time, _ in found) + "   NOT THE SAME" * (not same), flush=True)
    print("Same bits every time:", "yes" if good else "NO")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
