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


def watch(files, folder, steps):
    """Play pong while checking that every message is handled exactly once."""
    header, source = compile_text(files, "pong")
    (folder / "pong.h").write_text(header)
    (folder / "pong.c").write_text(source)
    subprocess.run(["cc", "-std=gnu11", "-O1", "-ffp-contract=off", "-fwrapv", f"-I{folder}", str(folder / "pong.c"),
                    str(HERE / "bench/watch_pong.c"), "-lm", "-o", str(folder / "watch")], check=True)
    done = subprocess.run([folder / "watch", str(steps)], capture_output=True, text=True)
    return done.returncode == 0, (done.stdout + done.stderr).strip()


def any_order_works(tries, steps=100000):
    """The files of pong only talk through messages, so main can run them in any order."""
    files = read_files(HERE / "examples/pong")
    calls = [f"    {name}.update()\n" for name in ("paddles", "ball", "levels", "physics", "points", "screen")]
    assert files["main"].count("".join(calls)) == 1
    orders = list(permutations(calls))
    if tries < len(orders):
        orders = random.Random(1).sample(orders, tries)
    good = 0
    with tempfile.TemporaryDirectory() as name:
        for order in orders:
            main = files["main"].replace("".join(calls), "".join(order))
            fine, said = watch({**files, "main": main}, Path(name), steps)
            good += fine
            if not fine:
                print(" ".join(call.strip() for call in order), "->", said)
    print(f"pong works with its files in another order: {good} of {len(orders)}")
    return good == len(orders)


def main():
    same = [plays_the_same(HERE / "examples" / game) for game in GAMES]
    print("Same game in both packings:", "yes" if all(same) else "NO")
    orders = any_order_works(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
    return 0 if all(same) and orders else 1


if __name__ == "__main__":
    sys.exit(main())
