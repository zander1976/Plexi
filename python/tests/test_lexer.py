"""./plexi test lexer     the lexer written in plexi must agree with the Python one"""
import random
import subprocess
import sys
import tempfile
from pathlib import Path

from compiler import CompileError, compile_text, habits
from compiler.lexer import KEYWORDS, SYMBOLS, lex

HERE = Path(__file__).resolve().parent.parent.parent
KINDS = ["name", "keyword", "int", "float", "text", "symbol", "newline", "end"]
TROUBLES = ["unexpected character", "end with an underscore", "no closing quote", "plain characters", "this [ has no ]"]
PIECES = (sorted(KEYWORDS) + SYMBOLS * 2 + ["= [", "=[", "[", "]", "]", ";", "x", "living", "a_b", "Z9", "bad_", "_", "0", "7", "42", "1.5",
          "12.", ".5", "3.x", '"', '"a b"', '"."', '"("', '"//"', "//", "/", "///", "// note", "é", '"é"', '"aé😀b"', "😀", "!", "\t",
          "\r", "\r\n"] + [" "] * 25 + ["\n"] * 12)


def build(folder, text):
    header, code = compile_text(text, "lexer")
    (folder / "lexer.h").write_text(header)
    (folder / "lexer.c").write_text(code)
    program = folder / "show_tokens"
    subprocess.run(["gcc", "-std=gnu11", "-O2", "-fwrapv", "-pthread", "-Wall", "-Wextra", "-Werror",
                    "-fsanitize=address,undefined", f"-I{folder}", str(folder / "lexer.c"),
                    str(HERE / "bench/show_tokens.c"), "-o", str(program)], check=True)
    return program


def from_python(source):
    try:
        tokens = lex(source)
    except CompileError as error:
        other_language = [value for name, value in vars(habits).items() if name.isupper() and isinstance(value, str)]
        code = 1 if str(error).split(": ", 1)[-1] in other_language else next(i for i, text in enumerate(TROUBLES, start=1) if text in str(error))
        return f"trouble {code} {error.line}\n"
    lines = []
    for token in tokens:
        text = "" if token.kind in ("newline", "end") else token.text
        lines.append(f"{KINDS.index(token.kind) + 1} {token.line} {text}\n")
    return "".join(lines)


def from_plexi(program, folder, source):
    path = folder / "input.plexi"
    path.write_bytes(source.encode())
    result = subprocess.run([program, path], capture_output=True)
    if result.returncode or result.stderr:
        return "crashed: " + result.stderr.decode()
    return result.stdout.decode()


def compare(program, folder, rounds):
    """Return (sources tried, how many were errors, first source that disagrees)."""
    sources = [p.read_text() for p in sorted((HERE / "examples").rglob("*.plexi"))]
    assert len(sources) > 200, f"only {len(sources)} files in examples/"
    sources += ["", "\n", "x", "(\n", "1.", "/", '"', "x_", '"."1.5', "a.1.5"]
    rng = random.Random(1)
    for _ in range(rounds):
        sources.append("".join(rng.choice(PIECES) for _ in range(rng.randint(1, 14))))
    errors = 0
    for source in sources:
        wanted = from_python(source)
        errors += wanted.startswith("trouble")
        if from_plexi(program, folder, source) != wanted:
            return len(sources), errors, source
    return len(sources), errors, None


# Each of these breaks the lexer on purpose. The comparison must notice every one.
BREAKS = [
    ("letter <= \"9\"", "letter <= \"8\""),
    ("when last_is(\".\") { now.state = in_digits }", "when last_is(\".\") { now.state = in_int }"),
    ("grow_token(2)", "grow_token(1)"),
    ("tokens.last.start == before and", "tokens.last.start <= before and"),
    ("when now.depth <= 0", "when now.depth < 0"),
    ("tokens.last.kind == kind_symbol and", "tokens.last.kind > 0 and"),
    ("when source.final == \"_\" { fail(bad_name) }",
     "when source.final == \"_\" { fail(bad_letter) }"),
    ("start_token(kind_symbol, before, 2)", "start_token(kind_symbol, before, 1)"),
    ("when now.state == seen_bang { fail(bad_letter) }", "when now.state == seen_bang { now.state = between }"),
    ("word == \"part\"", "word == \"parts\""),
    ("not (source.last == newline)", "source.last == newline"),
]


def main():
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    text = (HERE / "examples/lexer.plexi").read_text()
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        tried, errors, wrong = compare(build(folder, text), folder, rounds)
        if wrong is not None:
            print("DISAGREE on", repr(wrong), "\npython:\n" + from_python(wrong),
                  "\nplexi:\n" + from_plexi(folder / "show_tokens", folder, wrong))
            return 1
        print(f"Same answer on all {tried} sources ({errors} of them contain mistakes)")
        caught = 0
        for old, new in BREAKS:
            assert text.count(old) == 1, old
            caught += compare(build(folder, text.replace(old, new)), folder, rounds)[2] is not None
        print(f"Planted bugs caught: {caught} of {len(BREAKS)}")
        return 0 if caught == len(BREAKS) else 1


if __name__ == "__main__":
    sys.exit(main())
