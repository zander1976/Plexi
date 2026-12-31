"""./plexi test both     two compilers, one language: every program of the language tests, the tutorial and the lessons, compiled by both

What Python takes, Plexi in Plexi has to take too, and both have to do exactly the same. What Python refuses, the other one should refuse as
well. That is not so for all of it yet, so STILL_QUIET says how many it lets through. That number may only go down.
"""
import re
import shutil
import subprocess
import tempfile
import types
import unittest
from pathlib import Path

import play
import selfhost
import test_language
import test_tutorial
import vm
from compiler import CompileError, lex, middle, parse, read_files, understand
from compiler.picks import pick
from compiler.sizes import sizes_from_constants
from lessons import lessons

HERE = Path(__file__).resolve().parent.parent.parent
STILL_QUIET = 1
GIVEN = {"int": (2, 0, -3), "float": (1.5, 0.0, -2.25), "bool": (1, 0, 1)}


def programs():
    """({program that is right}, {program that is wrong: what Python says}). The language tests give theirs to this instead of to a compiler."""
    right, wrong = {}, {}

    def note(source):
        name = source if isinstance(source, str) else repr(sorted(source.items()))
        if name not in right and name not in wrong:
            try:
                understand(source)
                right[name] = source
            except CompileError as error:
                wrong[name] = (source, str(error))
        if name in wrong:
            raise CompileError(1, wrong[name][1])
        return "", ""

    kept = test_language.compile_text, test_language.build_and_run
    test_language.compile_text = lambda source, *_, **__: note(source)
    test_language.build_and_run = lambda *_, **__: types.SimpleNamespace(stdout="", stderr="", returncode=0)
    try:
        with open("/dev/null", "w") as nowhere:
            unittest.TextTestRunner(stream=nowhere).run(unittest.defaultTestLoader.loadTestsFromModule(test_language))
    finally:
        test_language.compile_text, test_language.build_and_run = kept
    for kind, inside in re.findall(r"^```(\w+)\n(.*?)^```$", (HERE / "docs/TUTORIAL.md").read_text(), flags=re.M | re.S):
        if kind == "plexi":
            note(test_tutorial.files_of(inside))
    for one in lessons():
        note(one.code["plexi"])
    return right, wrong


def what_is_in(machine, name, other):
    """All numbers of this memory that both have, by name. at_ of a story is a number that every compiler may choose. Every kind of 'not a number' is the same"""
    fields, others = ([n for n, _ in m.memories[name][2].fields] for m in (machine, other))
    keep = sorted((i for i, n in enumerate(fields) if n in others and n != "at_"), key=lambda i: fields[i])
    raw = machine.raw(name)
    values = [raw[row + i] for row in range(0, len(raw), len(fields)) for i in keep]
    return [0x7fc00000 if v & 0x7fffffff > 0x7f800000 else v for v in values]


def asked(machine, name, given):
    try:
        said = repr(machine.call(name, *given))
        return "not a number" if "nan" in said else said
    except vm.Wrong as error:
        return "stops: " + re.split(r", but |, so they|: these|: \w+ has", str(error))[0]


def difference(source, text):
    """What the two do differently, or None"""
    theirs, mine = vm.Machine(middle.lower(understand(source)), home="/dev/null"), vm.Machine(text, home="/dev/null")
    main = parse(pick(sizes_from_constants({name: lex(text) for name, text in ({"main": source} if isinstance(source, str) else source).items()}))["main"])
    functions = [f for f in main.functions if all(p.type in GIVEN and not p.is_many for p in f.params)]
    functions.sort(key=lambda f: f.name != "start")
    for turn in range(3):
        for f in functions:
            answers = [asked(m, f.name, [GIVEN[p.type][turn] for p in f.params]) for m in (theirs, mine)]
            if answers[0] != answers[1]:
                return f"{f.name}: {answers}"
            if answers[0].startswith("stops"):
                break
        for name in theirs.memories:
            if name in mine.memories and what_is_in(theirs, name, mine) != what_is_in(mine, name, theirs):
                return f"memory {name}, after all functions were called {turn + 1} times"
    return None


class Both(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.right, cls.wrong = programs()
        cls.compiler = selfhost.chain()[1]

    def test_what_is_right(self):
        self.assertGreater(len(self.right), 250)
        for name, source in self.right.items():
            with self.subTest(source=name[-600:]):
                text = selfhost.compiled(self.compiler, source)[0]
                self.assertTrue(text.startswith("middle"), text)
                if "save " not in name and "load " not in name:             # the slow machine of Python can only do that with bytes
                    self.assertIsNone(difference(source, text))

    def test_what_is_wrong(self):
        quiet = [said for source, said in self.wrong.values() if selfhost.compiled(self.compiler, source)[0].startswith("middle")]
        self.assertLessEqual(len(quiet), STILL_QUIET, "\n".join(quiet))
        self.assertGreater(len(self.wrong), 250)

    def test_games(self):
        """Real programs, without a window. The checksum is about everything that was drawn"""
        for name in ("orcs", "meadow", "village", "jam", "keg", "ride", "pole", "flag"):
            with self.subTest(game=name), tempfile.TemporaryDirectory() as folder:
                path, folder = HERE / "examples" / name, Path(folder)
                files, home = read_files(path), play.home(path)
                (folder / "theirs").mkdir()
                (folder / "own").mkdir()
                programs = play.build(files, "t", folder / "theirs", ["-DPLEXI_GPU=0"], home, True), selfhost.build_game(files, folder / "own", home, True)
                said = [subprocess.run([Path(p).absolute(), "300"], cwd=home, capture_output=True, text=True, check=True).stdout for p in programs]
                self.assertIn("checksum", said[0])
                self.assertEqual(*said)

    def test_a_variable_named_like_memory(self):
        """out = 1 - p, where the memory of the file has out: that is the memory. Where it cannot change, both say why, in the same words"""
        memory = "memory {\n    out = int\n    xs = room for 4 float\n}\n"
        wrong = {"def go(float p) {\n    out = 1 - p\n}": "line 6: this is the memory 'out', and what goes in is another type. A variable needs another name",
                 "def go(float p) -> float {\n    out = 1\n    return p\n}": "line 6: this is the memory 'out', and a function that gives something back cannot change memory. A variable needs another name",
                 "def go() {\n    each xs as it { out = 1 }\n}": "line 6: this is the memory 'out', and inside each only the row itself can change. A variable needs another name"}
        for code, said in wrong.items():
            with self.subTest(code=code):
                with self.assertRaises(CompileError) as python:
                    understand(memory + code)
                self.assertEqual(str(python.exception), said)
                self.assertEqual(selfhost.compiled(self.compiler, memory + code)[0].strip(), said)
        right = [memory + "def go(int p) {\n    out = 1 - p\n}",                                           # the memory, and it fits
                 {"main": "def go(float p) -> float {\n    out = 1 - p\n    return out\n}", "other": memory}]      # out of another file is out of reach
        for source in right:
            with self.subTest(source=source):
                understand(source)
                self.assertTrue(selfhost.compiled(self.compiler, source)[0].startswith("middle"))

    def test_a_file_without_otherwise(self):
        source = 'memory {\n    said = room for 10 byte\n}\ndef start() {\n    add "hi" to said\n    save said to "out"\n}'
        said = "line 6: files can go wrong, so say what happens then: otherwise { ... }"
        with self.assertRaises(CompileError) as python:
            understand(source)
        self.assertEqual(str(python.exception), said)
        self.assertEqual(selfhost.compiled(self.compiler, source)[0].strip(), said)

    def test_named_like_a_package(self):
        """A program in a folder called chance that uses chance, with names like those of chance: the C of both builds, and does the same"""
        main = ("use chance\nmemory {\n    walked = room for 10 float\n    ends = int\n}\ndef bell(float x) -> float {\n    return 0 - x * x\n}\n"
                "def start() {\n    chance.walk(bell, 0, 1, 1000, 10, 3)\n    add 2.5 to walked\n    ends = count(chance.walked)\n"
                "    when ends != 1000 or count(walked) != 1 { stop \"the names of the program and the package are mixed up\" }\n}\n")
        files = {"main": main, **{name: (HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("chance", "stats", "numbers")}}
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            theirs = play.build_plain(files, "chance", folder / "theirs", folder)
            text = selfhost.compiled(self.compiler, files)[0]
            self.assertTrue(text.startswith("middle"), text)
            (folder / "chance.c").write_text(selfhost.as_c(selfhost.c_writer(self.compiler), text))
            subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-w", f"-I{HERE / 'selfhost'}", str(folder / "chance.c"), "-lm", "-o", str(folder / "chance")], check=True)
            for program in (theirs, folder / "chance"):
                self.assertEqual(subprocess.run([program], cwd=folder, capture_output=True).returncode, 0, program)

    @unittest.skipUnless(shutil.which("sdl2-config"), "SDL is not here")
    def test_games_without_a_package_for_the_window(self):
        """host/sdl.c draws the boxes of these. No window here, only made-up input. The checksum is about every box that was drawn"""
        for name in ("pong.plexi", "swarm.plexi", "crates"):
            with self.subTest(game=name), tempfile.TemporaryDirectory() as folder:
                path, folder = HERE / "examples" / name, Path(folder)
                files, home = read_files(path), play.home(path)
                programs = play.build(files, "t", folder / "theirs", [], home, True), selfhost.build_game(files, folder, home, True)
                said = [subprocess.run([Path(p).absolute(), "300"], cwd=home, capture_output=True, text=True, check=True).stdout for p in programs]
                self.assertEqual(*said)


if __name__ == "__main__":
    unittest.main()
