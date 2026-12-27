"""python3 test_game.py     whole games must play out exactly the same in both packings

    python3 test_game.py 720     also try pong with its files in every possible order, not just 20 of them
"""
import random
import subprocess
import sys
import tempfile
from itertools import permutations
from pathlib import Path

from compiler import compile_text, read_files
from play import HERE, build

FRAMES = "3000"
GAMES = ["swarm.tiny", "pong.tiny", "pong"]


def plays_the_same(path):
    files = read_files(path)
    assert any("packed by field" in text for text in files.values())
    results = {}
    with tempfile.TemporaryDirectory() as name:
        for packing in ("field", "item"):
            folder = Path(name) / packing
            source = {file: text.replace("packed by field", f"packed by {packing}") for file, text in files.items()}
            program = build(source, path.stem, folder, ["-Werror", "-fsanitize=address,undefined"])
            done = subprocess.run([program, FRAMES, folder / "last.bmp"], capture_output=True, text=True)
            results[packing] = done.stdout + done.stderr
            print(f"{path.name}, packed by {packing}: {results[packing].strip()}")
            if done.returncode:
                return False
    return results["field"] == results["item"]


def heap_is_safe():
    """Ten thousand crates. How they are shared between cores, and how touching is found, must not matter."""
    files = read_files(HERE / "examples/crates")
    ways = {"tiny picks": [], "packed by item": ["-fsanitize=address,undefined"], "no threads": ["-DTINY_THREADS=0"],
            "always threads": ["-DTINY_THREADS=1"], "comparing all with all": ["-DTINY_SEARCH=0"],
            "looking for races": ["-DTINY_THREADS=1", "-fsanitize=thread", "-g"]}
    seen = set()
    with tempfile.TemporaryDirectory() as name:
        for way, extra in ways.items():
            by = "item" if way == "packed by item" else "field"
            source = {file: text.replace("packed by field", f"packed by {by}") for file, text in files.items()}
            program = build(source, "crates", Path(name) / "crates", ["-Werror", *extra])
            done = subprocess.run([program, "90", Path(name) / "last.bmp"], capture_output=True, text=True)
            said = (done.stdout + done.stderr).strip()
            print(f"crates, {way}: {said[:2000]}")
            seen.add((done.returncode, said))
    return len(seen) == 1 and next(iter(seen))[0] == 0


def watch(files, folder, steps, extra=()):
    """Play pong while checking that every message is handled exactly once. Return (fine, what it said)."""
    header, source = compile_text(files, "pong")
    (folder / "pong.h").write_text(header)
    (folder / "pong.c").write_text(source)
    subprocess.run(["cc", "-std=gnu11", "-O1", "-ffp-contract=off", "-fwrapv", "-pthread", *extra, f"-I{folder}",
                    str(folder / "pong.c"), str(HERE / "bench/watch_pong.c"), "-lm", "-o", str(folder / "watch")],
                   check=True)
    done = subprocess.run([folder / "watch", str(steps)], capture_output=True, text=True)
    return done.returncode == 0, (done.stdout + done.stderr).strip()


def together_is_safe(tries, steps=20000):
    """Files that run together must give the same game in any order, with threads or without."""
    files = read_files(HERE / "examples/pong")
    calls = [f"        {name}.update()\n" for name in ("paddles", "ball", "levels", "physics", "points", "screen")]
    assert files["main"].count("".join(calls)) == 1
    orders = list(permutations(calls))
    if tries < len(orders):
        orders = random.Random(1).sample(orders, tries)
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        fine, wanted = watch(files, folder, steps, ["-DTINY_THREADS=0"])
        print("pong without threads:", wanted)
        same = 0
        for order in orders:
            main = files["main"].replace("".join(calls), "".join(order))
            same += watch({**files, "main": main}, folder, steps, ["-DTINY_THREADS=0"]) == (True, wanted)
        print(f"exactly the same with its files in another order: {same} of {len(orders)}")
        threads = watch(files, folder, steps, ["-DTINY_THREADS=1"]) == (True, wanted)
        print("exactly the same on threads:", "yes" if threads else "NO")
        # This tool reports two threads using the same memory, even if the answer happens to be right.
        clean, said = watch(files, folder, steps, ["-DTINY_THREADS=1", "-fsanitize=thread", "-g"])
        print("no two threads use the same memory:", "yes" if clean and said == wanted else "NO\n" + said[:2000])
    return fine and same == len(orders) and threads and clean and said == wanted


def main():
    same = [plays_the_same(HERE / "examples" / game) for game in GAMES]
    print("Same game in both packings:", "yes" if all(same) else "NO")
    heap = heap_is_safe()
    print("Same heap every way:", "yes" if heap else "NO")
    orders = together_is_safe(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
    return 0 if all(same) and heap and orders else 1


if __name__ == "__main__":
    sys.exit(main())
