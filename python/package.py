"""Packages: code that somebody else can use.

    ./plexi package look packages/raylib              what is in it, and what it can reach
    ./plexi package try packages/crowd                do all its ways give the same answers as the simple version?
    ./plexi package add GAME FROM                     put a package in GAME/packages. FROM is a folder or a git link
    ./plexi package add GAME FROM VERSION             a version is a tag or a commit
    ./plexi package check GAME                        are its packages still exactly what was added?
    ./plexi package get GAME                          bring back those that are in lock.toml and not here. Exactly those, or not at all
    ./plexi package update GAME                       take the newest of what came from git

A package is a folder:

    NAME.plexi           what it does. If there are more ways to do it, this is the simple one that is surely right
    ways/OTHER.plexi     the same functions, done in another way. evolve.py finds out which is best for a game
    trial.plexi          a small program that gives every way a hard time
    package.toml        what it is about, and how to build what it has in C

There is no website that knows all packages. A link is enough, and GAME/packages/lock.toml remembers exactly what came
from there. Nothing in a package runs when it is added.
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

from compiler.units import with_units
from compiler import CompileError, compile_text, find_package, lex, parse, tree
from compiler.checker import find_all

HERE = Path(__file__).resolve().parent.parent
TRIALS = 400


class Trouble(Exception):
    pass


def name_of(folder):
    """The package in this folder: the one .plexi file that is not the trial."""
    names = [p.stem for p in folder.glob("*.plexi") if p.stem != "trial"]
    if len(names) != 1:
        raise Trouble(f"{folder} should have one .plexi file with the name of the package, and it has {len(names)}")
    return names[0]


def about(folder):
    file = folder / "package.toml"
    return tomllib.loads(file.read_text()) if file.exists() else {}


def ways(folder):
    """{name: text}. The simple one is called simple, and comes first."""
    others = {p.stem: p.read_text() for p in sorted((folder / "ways").glob("*.plexi"))}
    if "simple" in others:
        raise Trouble("no other way can be called simple")
    return {"simple": (folder / f"{name_of(folder)}.plexi").read_text(), **others}


# What it can reach

def reaches(text):
    """Everything a file can do besides working things out, in words. It can only be one of these, because the language
    has no other way out."""
    program = parse(with_units({"main": lex(text)})["main"])
    found = []
    for block in program.outside:
        found.append(f"runs C code ({block.library}), which can do anything")
    if next(find_all(program.functions + program.listeners + program.stories + program.meetings, tree.Load), None):
        found.append("reads files")
    if next(find_all(program.functions + program.listeners + program.stories + program.meetings, tree.Save), None):
        found.append("writes files")
    if next(find_all(program.functions + program.listeners + program.stories + program.meetings, tree.Stop), None):
        found.append("can stop the game")
    found += [f"uses the package {name}, so look at that too" for name, _ in program.uses]
    return found


def look(folder, say=print):
    name = name_of(folder)
    say(f"{name}: {about(folder).get('about', '(says nothing about itself)')}")
    for way, text in ways(folder).items():
        try:
            found = reaches(text)
        except CompileError as error:
            raise Trouble(f"{name}, {way}: {error}") from None
        say(f"  {way}: {'; '.join(found) or 'can not reach anything outside. It only works things out'}")


# Do all ways give the same answers?

DRIVER = """#include "trial.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv)
{
    for (int seed = 1; argc == 2 && seed <= atoi(argv[1]); seed++) {
        unsigned long long sum = 14695981039346656037u;
        trial_trial(seed);
        for (int32_t i = 0; i < trial_answers_count(); i++) {
            float answer = trial_answers_get(i);
            unsigned bits;
            memcpy(&bits, &answer, sizeof bits);
            sum = (sum ^ bits) * 1099511628211u;
        }
        printf("%d %016llx\\n", trial_answers_count(), sum);
        fflush(stdout);
    }
}
"""


def play_trial(folder, name, text, trials, patience=300):
    """One line for each trial: how many answers, and all of them in one number."""
    files = {"main": (folder / "trial.plexi").read_text(), name: text}
    for package, _ in parse(with_units({"main": lex(files["main"])})["main"]).uses + parse(with_units({"main": lex(text)})["main"]).uses:
        if package not in files:
            found = find_package(package, folder)
            if not found:
                raise Trouble(f"there is no package called {package}")
            files[package] = (found / f"{package}.plexi").read_text()
    try:
        header, source = compile_text(files, "trial")
    except CompileError as error:
        raise Trouble(str(error)) from None
    with tempfile.TemporaryDirectory() as place:
        place = Path(place)
        (place / "trial.h").write_text(header)
        (place / "trial.c").write_text(source)
        (place / "main.c").write_text(DRIVER)
        subprocess.run(["cc", "-std=gnu11", "-O2", "-w", "-ffp-contract=off", "-fwrapv", "-pthread", "-fsanitize=address,undefined",
                        "-fno-sanitize-recover", str(place / "trial.c"), str(place / "main.c"), "-o", str(place / "trial")], check=True)
        try:
            done = subprocess.run([place / "trial", str(trials)], capture_output=True, text=True, timeout=patience)
        except subprocess.TimeoutExpired:
            raise Trouble(f"it was still not done after {patience:.0f} seconds, so it must be going round in circles") from None
    if done.returncode:
        trouble = next((line for line in done.stderr.splitlines() if line.strip()), "for no reason that it told")
        raise Trouble(f"it stopped in trial {len(done.stdout.splitlines()) + 1}: {trouble}")
    return done.stdout.splitlines()


def try_ways(folder, trials=TRIALS, say=print):
    """True if every way is right."""
    name, all_ways = name_of(folder), ways(folder)
    if not (folder / "trial.plexi").exists():
        raise Trouble(f"{name} has no trial.plexi, so nobody can say if its ways are right")
    start = time.monotonic()
    wanted = play_trial(folder, name, all_ways.pop("simple"), trials)
    patience = 5 + 10 * (time.monotonic() - start)
    answers = sum(int(line.split()[0]) for line in wanted)
    if len(set(wanted)) < min(trials, 3):
        raise Trouble("all trials have the same answers, so this trial finds nothing")
    say(f"{name}: {trials} trials with {answers:,} answers from the simple version")
    good = True
    for way, text in all_ways.items():
        try:
            got = play_trial(folder, name, text, trials, patience)
            wrong = [i for i, (a, b) in enumerate(zip(wanted, got), start=1) if a != b]
            verdict = f"WRONG in {len(wrong)} trials, first in trial {wrong[0]}" if wrong else "the same, to the last bit"
            good = good and not wrong
        except Trouble as trouble:
            verdict, good = f"WRONG: {trouble}", False
        say(f"  {way}: {verdict}")
    return good


# Adding one

def all_files(folder):
    found = sorted(p for p in folder.rglob("*") if ".git" not in p.relative_to(folder).parts and p.name != ".DS_Store")
    for path in found:
        if path.is_symlink():
            raise Trouble(f"{path.relative_to(folder)} is a link to somewhere else, and a package cannot have those")
    return [p for p in found if p.is_file()]


def fingerprint(folder):
    """One number for the names and contents of all files."""
    total = hashlib.sha256()
    for path in all_files(folder):
        inside = path.read_bytes()
        total.update(f"{path.relative_to(folder).as_posix()}\n{len(inside)}\n".encode() + inside)
    return total.hexdigest()


def git(*words):
    done = subprocess.run(["git", *words], capture_output=True, text=True)
    if done.returncode:
        raise Trouble(f"git: {done.stderr.strip().splitlines()[-1] if done.stderr.strip() else 'it did not work'}")
    return done.stdout.strip()


def fetch(source, version, folder):
    """Put it in folder. Return the exact version, or "" if it has none."""
    if source.startswith("-") or (version or "").startswith("-"):
        raise Trouble("that looks like an option, not like a place or a version")
    local = Path(source)
    if local.is_dir() and not (local / ".git").exists():
        if version:
            raise Trouble(f"{source} is a plain folder, and those have no versions")
        all_files(local)
        shutil.copytree(local, folder, ignore=shutil.ignore_patterns(".git", ".DS_Store"))
        return ""
    git("clone", "--quiet", "--no-checkout", "--", source, str(folder))
    commit = git("-C", str(folder), "rev-parse", "--verify", "--quiet", f"{version or 'HEAD'}^{{commit}}")
    git("-C", str(folder), "checkout", "--quiet", "--detach", commit)
    shutil.rmtree(folder / ".git")
    return commit


def read_lock(game):
    file = game / "packages" / "lock.toml"
    return tomllib.loads(file.read_text()) if file.exists() else {}


def write_lock(game, lock):
    lines = ["# Made by package.py. What came from where, exactly.", ""]
    for name in sorted(lock):
        lines += [f"[{name}]", *[f"{key} = {json.dumps(value)}" for key, value in lock[name].items()], ""]
    (game / "packages" / "lock.toml").write_text("\n".join(lines))


def add(game, source, version=None, say=print):
    with tempfile.TemporaryDirectory() as place:
        fresh = Path(place) / "package"
        commit = fetch(source, version, fresh)
        name = name_of(fresh)
        if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
            raise Trouble(f"'{name}' cannot be the name of a package")
        look(fresh, say)
        lock, goal = read_lock(game), game / "packages" / name
        if goal.exists() and lock.get(name, {}).get("fingerprint") != fingerprint(goal):
            raise Trouble(f"{goal} is there already, and somebody changed it. Move it away first")
        if goal.exists():
            shutil.rmtree(goal)
        goal.parent.mkdir(exist_ok=True)
        shutil.copytree(fresh, goal)
        lock[name] = {"from": source, "version": commit, "fingerprint": fingerprint(goal)}
        write_lock(game, lock)
    say(f"Added {name}{' at ' + commit[:12] if commit else ''}. Now a file can say: use {name}")


def check(game, say=print):
    lock, good = read_lock(game), True
    folders = {p.name for p in (game / "packages").glob("*") if p.is_dir()}
    for name in sorted(folders | set(lock)):
        if name not in lock:
            verdict = "is not in lock.toml, so nobody knows where it came from"
        elif name not in folders:
            verdict = "is gone"
        else:
            verdict = "is exactly what was added" if fingerprint(game / "packages" / name) == lock[name]["fingerprint"] else "was CHANGED"
        good = good and verdict.startswith("is exactly")
        say(f"{name} {verdict}")
    if not folders and not lock:
        say("This game brings no packages itself")
    return good


def get(game, say=print):
    """Bring back what lock.toml says, exactly that. So packages do not have to be in the git of a game."""
    good = True
    for name, one in sorted(read_lock(game).items()):
        goal = game / "packages" / name
        if goal.exists():
            continue
        with tempfile.TemporaryDirectory() as place:
            fresh = Path(place) / "package"
            fetch(one["from"], one["version"] or None, fresh)
            if fingerprint(fresh) != one["fingerprint"]:
                say(f"{name} is NOT what it was when it was added, so it stays away")
                good = False
                continue
            shutil.copytree(fresh, goal)
        say(f"{name} is back")
    return good


def update(game, say=print):
    """The newest of everything that came from git. What you changed yourself stays as it is."""
    for name, one in sorted(read_lock(game).items()):
        if one["version"]:
            before = one["version"]
            add(game, one["from"], say=lambda words: None)
            after = read_lock(game)[name]["version"]
            say(f"{name} was the newest already" if before == after else f"{name} went from {before[:12]} to {after[:12]}")
    return True


def main():
    words = sys.argv[1:]
    try:
        if len(words) == 2 and words[0] in ("look", "try", "check", "get", "update") and Path(words[1]).is_dir():
            return 1 if {"look": look, "try": try_ways, "check": check, "get": get, "update": update}[words[0]](Path(words[1])) is False else 0
        if len(words) in (3, 4) and words[0] == "add" and Path(words[1]).is_dir():
            add(Path(words[1]), *words[2:])
            return 0
    except (Trouble, CompileError, tomllib.TOMLDecodeError) as trouble:
        print(trouble)
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
