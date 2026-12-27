"""text -> tokens -> tree -> meaning -> C. Each step is one file and only knows the one before it."""
from pathlib import Path

from .checker import check
from .emit_c import emit
from .errors import CompileError
from .lexer import lex
from .parser import parse
from .report import report
from .together import arrange


def read_files(path):
    """A program is one file, or a folder with a main.tiny in it. Returns {file name: text}."""
    path = Path(path)
    if not path.is_dir():
        return {"main": path.read_text()}
    files = {p.stem: p.read_text() for p in sorted(path.glob("*.tiny"))}
    if "main" not in files:
        raise CompileError(1, f"the folder {path} needs a main.tiny")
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
    return arrange(check(programs))


def compile_text(source, name):
    """Return (header, C source)."""
    return emit(understand(source), name)
