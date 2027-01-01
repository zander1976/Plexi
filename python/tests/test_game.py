"""./plexi test game     whole games must play out exactly the same in both packings

    ./plexi test game 720     also try pong with its files in every possible order, not just 20 of them

Each check is a test of unittest too, so a runner of tests finds them: python -m unittest test_game, or test_game.Game.test_heap
"""
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from itertools import permutations
from pathlib import Path

from compiler import compile_text, read_files, understand
from compiler import clock
from play import HERE, build, build_outside, home

FRAMES = "3000"
GAMES = ["swarm.plexi", "pong.plexi", "pong", "orcs", "jam", "keg", "village", "meadow", "ride", "pole", "flag"]


def plays_the_same(path):
    files = read_files(path)
    assert any("packed by field" in text for text in files.values())
    results = {}
    with tempfile.TemporaryDirectory() as name:
        for packing in ("field", "item"):
            folder = Path(name) / packing
            source = {file: text.replace("packed by field", f"packed by {packing}") for file, text in files.items()}
            program = build(source, path.stem, folder, ["-Werror", "-fsanitize=address,undefined"], home(path), is_silent=True)
            done = subprocess.run([program, FRAMES, folder / "last.bmp"], capture_output=True, text=True,
                                  cwd=home(path))
            results[packing] = done.stdout + done.stderr
            print(f"{path.name}, packed by {packing}: {results[packing].strip()}")
            if done.returncode:
                return False
    return results["field"] == results["item"]


def heap_is_safe():
    """Ten thousand crates. How they are shared between cores, and how touching is found, must not matter."""
    files = read_files(HERE / "examples/crates")
    ways = {"plexi picks": [], "packed by item": ["-fsanitize=address,undefined"], "no threads": ["-DPLEXI_THREADS=0"],
            "always threads": ["-DPLEXI_THREADS=1"], "comparing all with all": ["-DPLEXI_SEARCH=0"],
            "looking for races": ["-DPLEXI_THREADS=1", "-fsanitize=thread", "-g"]}
    seen = set()
    with tempfile.TemporaryDirectory() as name:
        for way, extra in ways.items():
            by = "item" if way == "packed by item" else "field"
            source = {file: text.replace("packed by field", f"packed by {by}") for file, text in files.items()}
            program = build(source, "crates", Path(name) / "crates", ["-Werror", *extra])
            done = subprocess.run([program, "90", Path(name) / "last.bmp"], capture_output=True, text=True,
                                  cwd=HERE / "examples/crates")
            said = (done.stdout + done.stderr).strip()
            print(f"crates, {way}: {said[:2000]}")
            seen.add((done.returncode, said))
    return len(seen) == 1 and next(iter(seen))[0] == 0


def each_is_safe():
    """Fireflies all look for each other at once. How many cores do that, and how they look, must not matter."""
    path = HERE / "examples/fireflies"
    files = read_files(path)
    files["main"] = files["main"].replace("constant fireflies = 6000", "constant fireflies = 1500")
    ways = {"plexi picks": [], "no threads": ["-DPLEXI_THREADS=0"], "always threads": ["-DPLEXI_THREADS=1", "-fsanitize=address,undefined"],
            "looking at all": ["-DPLEXI_NEAR=0"], "looking for races": ["-DPLEXI_THREADS=1", "-fsanitize=thread", "-g"]}
    seen = set()
    with tempfile.TemporaryDirectory() as name:
        for way, extra in ways.items():
            program = build(files, "fireflies", Path(name), ["-Werror", *extra], path, is_silent=True)
            done = subprocess.run([program, "200"], capture_output=True, text=True, cwd=path)
            said = (done.stdout + done.stderr).strip()
            print(f"fireflies, {way}: {said[:2000]}")
            seen.add((done.returncode, said))
    return len(seen) == 1 and next(iter(seen))[0] == 0


def time_travel():
    """Save halfway through a step where crates are still on their way, play on, go back, play on again."""
    with tempfile.TemporaryDirectory() as name:
        folder, said = Path(name), []
        (folder / "saved").mkdir()
        for packing in ("field", "item"):       # the second one goes on with what the first one saved
            files = {file: text.replace("packed by field", f"packed by {packing}")
                     for file, text in read_files(HERE / "examples/crates").items()}
            header, source = compile_text(files, "crates")
            (folder / "crates.h").write_text(header)
            (folder / "crates.c").write_text(source)
            subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-pthread", "-Wall", "-Wextra",
                            "-Werror", f"-I{folder}", str(folder / "crates.c"), str(HERE / "bench/travel.c"), "-o",
                            str(folder / "travel")], check=True)
            done = subprocess.run([folder / "travel"] + ["again"] * bool(said), capture_output=True, text=True, cwd=folder)
            said += done.stdout.splitlines() if done.returncode == 0 else [f"stopped with {done.returncode}", done.stderr]
            print(done.stderr.strip().replace("\n", ", "))
        print("saved and went back:", *said, sep="\n  ")
    return len(said) == 3 and len(set(said)) == 1


def watch(game, files, folder, steps, extra=()):
    """Play a game while checking that nothing gets lost between the files. Return (fine, what it said)."""
    header, source = compile_text(files, game)
    (folder / f"{game}.h").write_text(header)
    (folder / f"{game}.c").write_text(source)
    silent, flags, _ = build_outside(understand(files), folder, HERE, True)
    subprocess.run(["cc", "-std=gnu11", "-O1", "-ffp-contract=off", "-fwrapv", "-pthread", *extra, f"-I{folder}",
                    str(folder / f"{game}.c"), str(HERE / f"bench/watch_{game}.c"), *silent, *flags, f"-I{HERE / 'host'}", "-lm", "-o", str(folder / "watch")],
                   check=True)
    done = subprocess.run([folder / "watch", str(steps)], capture_output=True, text=True,
                          cwd=HERE / "examples" / game)
    return done.returncode == 0, (done.stdout + done.stderr).strip()


def together_is_safe(game, tries, steps=20000):
    """Files that run together must give the same game in any order, with threads or without."""
    files = read_files(HERE / "examples" / game)
    calls = re.findall(r"        \w+\.update\(\)\n", files["main"])
    by_itself = not calls                   # then the language gives the turns, see compiler/clock.py
    if by_itself:
        calls = [name for name, text in files.items() if name != "main" and "def update()" in text]
    assert (by_itself or files["main"].count("".join(calls)) == 1) and len(calls) > 2
    luck = random.Random(1)
    orders = [luck.sample(calls, len(calls)) for _ in range(tries)] if tries < 720 or len(calls) > 6 else list(permutations(calls))
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        fine, wanted = watch(game, files, folder, steps, ["-DPLEXI_THREADS=0"])
        print(f"{game} without threads:", wanted)
        same = 0
        for order in orders:
            main = files["main"]
            if by_itself:
                clock.ORDER[0] = lambda turns, order=order: sorted(turns, key=order.index)
            else:
                main = main.replace("".join(calls), "".join(order))
            same += watch(game, {**files, "main": main}, folder, steps, ["-DPLEXI_THREADS=0"]) == (True, wanted)
        clock.ORDER[0] = lambda turns: turns
        print(f"exactly the same with its files in another order: {same} of {len(orders)}")
        threads = watch(game, files, folder, steps, ["-DPLEXI_THREADS=1"]) == (True, wanted)
        print("exactly the same on threads:", "yes" if threads else "NO")
        by_looking = watch(game, files, folder, steps, ["-DPLEXI_NAMES=0"]) == (True, wanted)
        print("exactly the same when names are found by looking at all:", "yes" if by_looking else "NO")
        # This tool reports two threads using the same memory, even if the answer happens to be right.
        clean, said = watch(game, files, folder, steps, ["-DPLEXI_THREADS=1", "-fsanitize=thread", "-g"])
        print("no two threads use the same memory:", "yes" if clean and said == wanted else "NO\n" + said[:2000])
    return fine and same == len(orders) and threads and by_looking and clean and said == wanted


def maps_are_kept():
    """Paint a map in the editor of keg, save it, look at others and come back. Also in the next run of the program."""
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        shutil.copytree(HERE / "examples/keg", folder / "keg")
        files, said = read_files(HERE / "examples/keg"), []
        watch("keg", files, folder, 1)
        for skill in ("3", "4"):
            done = subprocess.run([folder / "watch", "2000", skill], capture_output=True, text=True, cwd=folder / "keg")
            said.append(done.stdout + done.stderr)
        drawing = (folder / "keg/maps/7.txt").read_text()
        rows = drawing.split("\n")
        same = said[0] == said[1] == drawing and len({len(row) for row in rows[:-1]}) == 1 and rows[-1] == "" and "~" in drawing
        others = all((folder / f"keg/maps/{n}.txt").read_bytes() == (HERE / f"examples/keg/maps/{n}.txt").read_bytes() for n in (1, 2, 3))
        return same and others


def it_learns():
    """The network knows what each weight does to its mistake, gets better, and does exactly the same on any number of cores."""
    files, said = read_files(HERE / "examples/learn"), set()
    with tempfile.TemporaryDirectory() as name:
        for extra in (["-O2", "-DPLEXI_THREADS=0"], ["-O2", "-DPLEXI_THREADS=1"], ["-fsanitize=address,undefined"]):
            said.add(watch("learn", files, Path(name), 150, extra))
    print("learn:", *next(iter(said)))
    return len(said) == 1 and next(iter(said))[0]


TRIES = [20]       # how many orders of the files together_is_safe tries


class Game(unittest.TestCase):
    """Every check is a test, so that a failure is a failure of unittest and not only a NO that is printed"""
    def test_both_packings(self):
        for game in GAMES:
            with self.subTest(game=game):
                self.assertTrue(plays_the_same(HERE / "examples" / game))

    def test_heap(self):
        self.assertTrue(heap_is_safe())

    def test_each(self):
        self.assertTrue(each_is_safe())

    def test_time_travel(self):
        self.assertTrue(time_travel())

    def test_maps_are_kept(self):
        self.assertTrue(maps_are_kept())

    def test_it_learns(self):
        self.assertTrue(it_learns())

    def test_files_together(self):
        for game in ("pong", "orcs", "jam", "keg", "village", "meadow"):
            with self.subTest(game=game):
                self.assertTrue(together_is_safe(game, TRIES[0]))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].isdigit():         # ./plexi test game 720
        TRIES[0] = int(sys.argv.pop(1))
    unittest.main()
