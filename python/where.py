"""Where a program is, by its name: examples/curb, curb, or in the folder of its field, like examples/control/curb.

An old name that is in NEW_NAMES works too. Everything that looks for our examples asks here, so a folder can move and nothing else has to know."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
EXAMPLES = Path(os.environ.get("PLEXI_EXAMPLES") or HERE / "examples").absolute()       # a test has made-up ones somewhere else

NEW_NAMES = {"pong.plexi": "pong", "motion": "orbits", "tones": "filters", "control": "lqr"}      # {old name: new name}
GONE = {"steps": "Now: ./plexi from onnx MODEL.onnx --steps"}               # what has another command now: {old name: what to do}


class NotFound(Exception):
    pass


def is_program(path):
    return (path / "main.plexi").exists() if path.is_dir() else path.suffix == ".plexi" and path.exists()


def every(home=None):
    """All examples: a folder with a main.plexi, or a file, in examples/ or in a folder of a field. Not the files inside an example"""
    home, out = Path(home or EXAMPLES), []
    for path in sorted(home.iterdir()):
        if is_program(path):
            out.append(path)
        elif path.is_dir():
            out += [inside for inside in sorted(path.iterdir()) if is_program(inside)]
    return out


def example(name, home=None):
    """The one example with this name. None, or two of them, is a mistake that says so"""
    home = Path(home or EXAMPLES)
    found = [path for path in every(home) if path.name == name]
    if len(found) > 1:
        raise NotFound(f"there are {len(found)} examples called {name}: {', '.join(shown(path, home) for path in found)}. Write which one")
    if found:
        return found[0]
    if name in GONE:
        raise NotFound(f"examples/{name} is not there any more. {GONE[name]}")
    if name in NEW_NAMES:
        return example(NEW_NAMES[name], home)
    raise NotFound(f"there is no example called {name}")


def shown(path, home):
    return str(Path("examples") / path.relative_to(home))


def program(text, home=None):
    """What somebody wrote behind ./plexi run, as a path that is there. What is no example, or is there already, stays as it is"""
    home, path = Path(home or EXAMPLES), Path(text)
    if is_program(path):
        return text
    if path.is_absolute():
        if not path.is_relative_to(home):
            return text
        parts = path.relative_to(home).parts
    else:
        parts = [part for part in path.parts if part != "."]
        if parts[:1] == ["examples"]:
            parts = parts[1:]
        elif len(parts) != 1 or path.exists():              # a bare name may be an example. Any other path is somebody's own
            return text
    trouble = None
    for i, name in enumerate(parts):                        # examples/control/model.plexi: control can have moved, with the file in it
        try:
            there = example(name, home).joinpath(*parts[i + 1:])
        except NotFound as error:
            trouble = trouble or (error if not str(error).startswith("there is no") else None)
            continue
        if is_program(there):
            if len(path.parts) > 1 and shown(there, home) != path.as_posix():
                print(f"{text} is {shown(there, home)} now", file=sys.stderr)
            return str(there)
    if trouble:
        raise trouble
    return text
