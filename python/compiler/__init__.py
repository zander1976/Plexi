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
from .report import report
from .together import arrange


PACKAGES = Path(__file__).resolve().parent.parent.parent / "packages"        # those that come with plexi


def find_package(name, home):
    """The folder of a package. One that the game brings itself goes first."""
    return next((folder for folder in (Path(home) / "packages" / name, PACKAGES / name)
                 if (folder / f"{name}.plexi").exists()), None)


def read_files(path):
    """A program is one file, or a folder with a main.plexi in it. Returns {file name: text}, with the packages it uses."""
    path = Path(path)
    home = path if path.is_dir() else path.parent
    if path.is_dir():
        files = {p.stem: p.read_text() for p in sorted(path.glob("*.plexi"))}
        if "main" not in files:
            raise CompileError(1, f"the folder {path} needs a main.plexi")
    else:
        files = {"main": path.read_text()}
    mine, waiting = set(files), list(files)
    while waiting:
        file = waiting.pop()
        for name in re.findall(r"^\s*use\s+(\w+)", files[file], re.MULTILINE):
            folder = find_package(name, home)
            line = files[file][:re.search(rf"^\s*use\s+{name}\b", files[file], re.MULTILINE).end()].count("\n") + 1
            if name in mine or folder is None:
                error = CompileError(line, f"'{name}' is a file here, so it cannot be a package too" if name in mine else
                                           f"there is no package called '{name}'")
                error.file = file
                raise error
            if name not in files:
                files[name] = (folder / f"{name}.plexi").read_text()
                waiting.append(name)
    return files


def understand(source):
    """source is the text of one file, or {file name: text}."""
    files = {"main": source} if isinstance(source, str) else source
    programs = {}
    for name in sorted(files, key=lambda n: (n != "main", n)):
        try:
            programs[name] = parse(lex(files[name]))
        except CompileError as error:
            error.file = name
            raise
    return give_c_names(arrange(check(spell_out(add_clock(programs)))))


def compile_text(source, name):
    """Return (header, C source)."""
    return emit(understand(source), name)
