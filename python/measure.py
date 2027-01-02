"""Compare compiled .plexi code with handwritten C, in both packings.

    ./plexi measure            10,000 enemies
    ./plexi measure 1000000    any other number
"""
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from statistics import median

import where
from compiler import compile_text

HERE = Path(__file__).resolve().parent.parent
CPU = "-march=x86-64-v3" if platform.machine() in ("x86_64", "AMD64") else "-mcpu=native"
FLAGS = ["-std=gnu11", "-O3", CPU, "-ffp-contract=off", "-fwrapv", "-pthread", "-Wall", "-Wextra",
         "-falign-functions=64", "-falign-loops=64"]    # so luck in code placement favours nobody
JOBS = ["move", "burn", "bury", "total", "update"]
VERSIONS = [("plexi", "item"), ("hand", "item"), ("plexi", "field"), ("hand", "field")]
RUNS = 21
CACHE = ["--D1=49152,12,64", "--LL=2097152,16,64"]     # a fixed simulated cache


def build(count):
    source = where.example("enemy.plexi").read_text()
    programs = {}
    for writer, packing in VERSIONS:
        folder = HERE / "build" / f"{count}_{writer}_{packing}"
        folder.mkdir(parents=True, exist_ok=True)
        # The packing word is the only difference between the two .plexi programs.
        text = source.replace("10000 enemy, packed by field", f"{count} enemy, packed by {packing}")
        header, code = compile_text(text, "enemy")
        (folder / "enemy.h").write_text(header)
        (folder / "enemy.c").write_text(code)
        body = folder / "enemy.c" if writer == "plexi" else HERE / f"bench/hand_{packing}.c"
        program = folder / "run"
        subprocess.run(["gcc", *FLAGS, f"-DCOUNT={count}", f"-I{folder}", str(body),
                        str(HERE / "bench/run.c"), "-o", str(program)], check=True)
        programs[writer, packing] = program
    return programs


def run(program, job, frames):
    out = subprocess.run([program, job, str(frames)], check=True, capture_output=True, text=True)
    ns, checksum, left = out.stdout.split()
    return int(ns), checksum, int(left)


def cache_misses(program, job, frames):
    def count(frames):
        data = program.parent / "cachegrind.out"
        subprocess.run(["valgrind", "--tool=cachegrind", "--cache-sim=yes", *CACHE,
                        f"--cachegrind-out-file={data}", program, job, str(frames)],
                       check=True, capture_output=True)
        lines = data.read_text().splitlines()
        events = next(l for l in lines if l.startswith("events:")).split()[1:]
        values = dict(zip(events, map(int, lines[-1].split()[1:])))
        return values["D1mr"] + values["D1mw"]
    return (count(frames) - count(0)) / frames         # take away the cost of setting up


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 10000
    if hasattr(os, "sched_setaffinity"):                # stay on one core. macOS has no way to ask
        os.sched_setaffinity(0, {max(os.sched_getaffinity(0))})
    has_valgrind = shutil.which("valgrind") is not None
    programs = build(count)
    same = True
    print(f"{count:,} enemies. Time and cache misses are per frame. {RUNS} runs, middle value.")
    print(f"{'job':<8}{'packed by':<11}{'plexi us':>10}{'hand us':>10}{'plexi/hand':>11}{'misses':>10}")
    for job in JOBS:
        frames = min(1000, 100_000_000 // count) if job == "update" else max(20, 20_000_000 // count)
        times = {v: [] for v in VERSIONS}
        results = set()
        for turn in range(RUNS):                        # take turns, so noise hits everyone
            for version in VERSIONS[turn % 4:] + VERSIONS[:turn % 4]:
                ns, checksum, left = run(programs[version], job, frames)
                times[version].append(ns / frames / 1000)
                results.add((checksum, left))
        same = same and len(results) == 1
        for packing in ("item", "field"):
            plexi, hand = median(times["plexi", packing]), median(times["hand", packing])
            misses = f"{cache_misses(programs['plexi', packing], job, 10):,.0f}" if has_valgrind else "-"
            print(f"{job:<8}{packing:<11}{plexi:>10.2f}{hand:>10.2f}{plexi / hand:>11.2f}{misses:>10}")
    print("Results identical in all four versions, every run:", "yes" if same else "NO")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
