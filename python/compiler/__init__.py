"""text -> tokens -> tree -> meaning -> C. Each step is one file and only knows the one before it."""
import re
from pathlib import Path

from .c_names import give_c_names
from .checker import check
from .clock import add_clock
from .emit_c import emit, outside_header
from .errors import CompileError
from .in_files import spell_out
from .lexer import lex
from .parser import parse
from .picks import pick
from .report import report
from .together import arrange


PACKAGES = Path(__file__).resolve().parent.parent.parent / "packages"        # those that come with plexi


def find_package(name, home):
    """The folder of a package. One that the game brings itself goes first."""
    return next((folder for folder in (Path(home) / "packages" / name, PACKAGES / name)
                 if (folder / f"{name}.plexi").exists()), None)


def find_files(path, now=None):
    """A program is one file, or a folder with a main.plexi in it. Returns ({file name: text}, {file name: where it is}), with the packages it
    uses. now: {path: text} for what somebody is writing, and did not save yet."""
    path, now = Path(path), now or {}

    def text(place):
        return now[place] if place in now else place.read_text()

    home = path if path.is_dir() else path.parent
    places = {p.stem: p for p in sorted(path.glob("*.plexi"))} if path.is_dir() else {"main": path}
    if "main" not in places:
        raise CompileError(1, f"the folder {path} needs a main.plexi")
    files = {name: text(place) for name, place in places.items()}
    mine, waiting = set(files), list(files)
    while waiting:
        file = waiting.pop()
        for found in re.finditer(r"^\s*use\s+(\w+)", files[file], re.MULTILINE):
            name, line = found.group(1), files[file][:found.end()].count("\n") + 1
            folder = find_package(name, home)
            if name in mine or folder is None:
                error = CompileError(line, f"'{name}' is a file here, so it cannot be a package too" if name in mine else
                                           f"there is no package called '{name}'")
                error.file = file
                raise error
            if name not in files:
                places[name] = folder / f"{name}.plexi"
                files[name] = text(places[name])
                waiting.append(name)
    return files, places


def read_files(path):
    return find_files(path)[0]


def understand(source):
    """source is the text of one file, or {file name: text}."""
    files = {"main": source} if isinstance(source, str) else source
    words, programs = {}, {}
    for step in (lambda name: words.update({name: lex(files[name])}), lambda name: programs.update({name: parse(picked[name])})):
        for name in sorted(files, key=lambda n: (n != "main", n)):
            try:
                step(name)
            except CompileError as error:
                error.file = name
                raise
        picked = pick(words)
    return give_c_names(arrange(check(spell_out(add_clock(programs)))))


def compile_text(source, name):
    """Return (header, C source)."""
    return emit(understand(source), name)
