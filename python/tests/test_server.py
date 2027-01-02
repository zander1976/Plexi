"""./plexi test server     what an editor asks, asked the way an editor does it"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import editor
import names
import server
import words
from compiler.lexer import ALWAYS, KEYWORDS, lex

HERE = Path(__file__).resolve().parent.parent.parent
OURS = sorted(p for part in ("examples", "packages", "selfhost") for p in (HERE / part).glob("**/*.plexi")
              if not (p.parent.name == "detector" and not (p.parent / "model.plexi").exists()))     # detector needs a model: examples/detector/get.sh
assert len(OURS) > 280, f"only {len(OURS)} files found"
MAIN = """// A small game
use space
layout orc { vec3 place, int health }
// Everyone who is still there
memory { orcs = room for 50 orc, packed by field }
constant strong = 10

def hurt(int health, int much) -> int {
    expects much >= 0
    return health - much
}
def start() {
    add orc(vec3(1, 2, 3), strong) to orcs
}
def listen() {
    much = 3
    each orcs as it { health = hurt(health, much) }
    in order orcs as it at i {
        spot = it.place
        when spot.x > 2 { sound.play(i) }
    }
}
"""
SOUND = """memory { loud = int }
def play(int which) { loud = which + count(main.orcs) }
def quiet() -> bool { return loud == 0 }
"""


class Editor:
    """Talks to ./plexi server like Zed does"""
    def __init__(self, folder):
        self.folder, self.number, self.wrong = folder, 0, {}
        self.process = subprocess.Popen([HERE / "plexi", "server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.can = self.ask("initialize", capabilities={}, rootUri=folder.as_uri())["capabilities"]
        self.send("initialized")

    def send(self, method, number=None, **about):
        body = json.dumps({"jsonrpc": "2.0", "method": method, "params": about, **({"id": number} if number else {})}).encode()
        self.process.stdin.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        self.process.stdin.flush()

    def hear(self):
        size = 0
        while (line := self.process.stdout.readline()) != b"\r\n":
            size = int(line.split(b":")[1])
        message = json.loads(self.process.stdout.read(size))
        if message.get("method") == "textDocument/publishDiagnostics":
            self.wrong[Path(message["params"]["uri"]).name] = message["params"]["diagnostics"]
        return message

    def ask(self, method, **about):
        self.number += 1
        self.send(method, self.number, **about)
        while (message := self.hear()).get("id") != self.number:
            pass
        self.no = message.get("error", {}).get("message")
        return message.get("result")

    def uri(self, name):
        return {"uri": (self.folder / f"{name}.plexi").as_uri()}

    def open(self, name, text):
        self.send("textDocument/didOpen", textDocument={**self.uri(name), "languageId": "plexi", "version": 1, "text": text})

    def type(self, name, text):
        self.send("textDocument/didChange", textDocument={**self.uri(name), "version": 2}, contentChanges=[{"text": text}])

    def mistakes(self):
        """Wait until it has looked"""
        while self.hear().get("method") != "textDocument/publishDiagnostics":
            pass
        self.ask("workspace/symbol", query="nothing at all")           # everything it says about this comes before the answer
        return [(name, one["range"]["start"]["line"] + 1, one["message"]) for name, all_ in sorted(self.wrong.items()) for one in all_]

    def about(self, what, name, text, spot, **more):
        """Ask about the place of | in this piece of the text"""
        piece = spot.replace("|", "")
        assert text.count(piece) == 1, (text.count(piece), piece)
        at = text.index(piece) + spot.index("|")
        return self.ask(f"textDocument/{what}", textDocument=self.uri(name), **more,
                        position={"line": text[:at].count("\n"), "character": at - text.rfind("\n", 0, at) - 1})

    def close(self):
        self.ask("shutdown")
        self.send("exit")
        self.process.wait(10)
        for pipe in (self.process.stdin, self.process.stdout, self.process.stderr):
            pipe.close()


class Asks(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        folder = Path(self.home.name).resolve()
        (folder / "main.plexi").write_text(MAIN)
        (folder / "sound.plexi").write_text(SOUND)
        self.editor = Editor(folder)
        self.editor.open("main", MAIN)
        self.assertEqual(self.editor.mistakes(), [])

    def tearDown(self):
        self.editor.close()
        self.assertEqual(self.editor.process.returncode, 0)
        self.home.cleanup()

    def places(self, found):
        return sorted((Path(f["uri"]).stem, f["range"]["start"]["line"] + 1) for f in found)

    def test_mistakes_while_typing(self):
        two = MAIN.replace("spot = it.place", "spot = it.plaec").replace("return health - much", "return helth - much")
        self.editor.type("main", two)
        self.assertEqual(self.editor.mistakes(), [("main.plexi", 10, "unknown name 'helth'. Did you mean 'health'?"),
                                                  ("main.plexi", 19, "orc has no field called 'plaec'. Did you mean 'place'?")])
        self.editor.type("main", MAIN.replace("{ health = hurt", "{ helth = hurt"))
        (line, words_), = [one[1:] for one in self.editor.mistakes()]
        self.assertEqual((line, "'helth' is a new variable" in words_, "'health'?" in words_), (17, True, True))
        self.editor.type("main", MAIN.replace("much = 3", "much = ").replace("strong = 10", "strong = x"))      # two that cannot even be read
        self.assertEqual([one[1] for one in self.editor.mistakes()], [6, 17])
        self.editor.type("main", MAIN)
        self.assertEqual(self.editor.mistakes(), [])

    def test_what_is_it(self):
        def says(name, text, spot):
            return self.editor.about("hover", name, text, spot)["contents"]["value"]
        memory = says("main", MAIN, "each or|cs as it")
        for part in ("orcs = room for 50 orc", "50 × 16 bytes = 800 bytes", "Only `main` can change it. Read by `sound`", "Everyone who is still there"):
            self.assertIn(part, memory)
        self.assertIn("vec3 spot", says("main", MAIN, "when sp|ot.x"))
        self.assertIn("float x", says("main", MAIN, "when spot.|x"))
        self.assertIn("expects much >= 0", says("main", MAIN, "health = hu|rt("))
        self.assertIn("All items at once", says("main", MAIN, "ea|ch orcs"))
        self.editor.open("sound", SOUND)
        self.assertIn("From `main.plexi`", says("sound", SOUND, "main.or|cs"))
        self.assertIsNone(self.editor.about("hover", "main", MAIN, "// Every|one who"))

    def test_where_is_it(self):
        at = lambda what, *spot, **more: self.places(self.editor.about(what, "main", MAIN, *spot, **more))
        self.assertEqual(at("definition", "sound.pl|ay"), [("sound", 2)])
        self.assertEqual(at("definition", "sou|nd.play"), [("sound", 1)])
        self.assertEqual(at("definition", "{ hea|lth = hurt"), [("main", 3)])
        self.assertEqual(at("definition", "{ health = hurt(health, mu|ch)"), [("main", 16)])      # and not the one of hurt()
        self.assertEqual(at("typeDefinition", "spot = i|t.place"), [("main", 3)])
        self.assertEqual(at("references", "each or|cs as it", context={"includeDeclaration": True}), [("main", 5), ("main", 13), ("main", 17), ("main", 18), ("sound", 2)])

    def test_another_name(self):
        def rename(spot, new):
            found = self.editor.about("rename", "main", MAIN, spot, newName=new)
            return found and {Path(uri).stem: len(edits) for uri, edits in found["changes"].items()}
        self.assertEqual(rename("each or|cs as it", "brutes"), {"main": 4, "sound": 1})
        self.assertEqual(rename("int hea|lth }", "life"), {"main": 3})
        self.assertIsNone(rename("each or|cs as it", "strong"))
        self.assertIn("already taken", self.editor.no)
        self.assertIsNone(rename("each or|cs as it", "where"))
        self.assertIn("cannot be a name", self.editor.no)
        self.assertIsNone(rename("ea|ch orcs", "all"))

    def test_what_can_come_here(self):
        def offers(text, spot):
            self.editor.type("main", text)
            return {one["label"] for one in self.editor.about("completion", "main", text, spot)}
        half = MAIN.replace("spot = it.place", "spot = it.")
        self.assertEqual(offers(half, "spot = it.|"), {"place", "health"})
        far = MAIN.replace("spot = it.place", "spot = orcs.i.place.")
        self.assertEqual(offers(far, "orcs.i.place.|") & {"x", "y", "z", "place", "length"}, {"x", "y", "z", "length"})       # packages/space has length(vec3)
        self.assertEqual(offers(MAIN.replace("sound.play(i)", "sound."), "{ sound.|"), {"loud", "play", "quiet"})
        free = offers(MAIN.replace("spot = it.place", "spot = "), "spot = |")
        self.assertLessEqual({"it", "i", "much", "orcs", "hurt", "sound", "strong", "luck", "vec3", "place"}, free)
        after = offers(MAIN.replace("expects much >= 0", "expects m"), "expects m|")
        self.assertIn("health", after)
        self.assertNotIn("spot", after)
        self.assertEqual(offers(MAIN.replace("// A small game", "// A small it."), "// A small it.|"), set())

    def test_how_is_it_called(self):
        text = MAIN.replace("hurt(health, much)", "hurt(health, ")
        self.editor.type("main", text)
        found = self.editor.about("signatureHelp", "main", text, "hurt(health, |")
        self.assertEqual((found["signatures"][0]["label"], found["activeParameter"]), ("hurt(int health, int much) -> int", 1))

    def test_everything_in_the_file(self):
        ask = lambda what, **more: self.editor.ask(f"textDocument/{what}", textDocument=self.editor.uri("main"), **more)
        found = ask("documentSymbol")
        self.assertEqual([one["name"] for one in found], ["orc", "orcs", "strong", "hurt", "start", "listen"])
        self.assertEqual([one["name"] for one in found[0]["children"]], ["place", "health"])
        self.assertEqual(found[3]["range"]["end"]["line"] + 1, 11)
        hints = ask("inlayHint", range={"start": {"line": 0, "character": 0}, "end": {"line": 99, "character": 0}})
        self.assertEqual([(one["position"]["line"] + 1, one["label"]) for one in hints], [(16, ": int"), (17, ": orc"), (18, ": orc"), (19, ": vec3")])
        data, row, column, seen = ask("semanticTokens/full")["data"], 0, 0, {}
        for at in range(0, len(data), 5):
            row, column = row + data[at], data[at + 1] + (column if data[at] == 0 else 0)
            seen[MAIN.split("\n")[row][column:column + data[at + 2]], row + 1] = server.KINDS[data[at + 3]]
        self.assertEqual([seen["each", 17], seen["health", 17], seen["much", 9], seen["sound", 20], seen["strong", 13]], ["keyword", "property", "parameter", "namespace", "enumMember"])
        self.assertEqual(ask("formatting", options={}), [])
        self.editor.type("main", MAIN.replace("        spot =", "  spot ="))
        self.assertEqual(ask("formatting", options={})[0]["newText"], MAIN)


class Homes(unittest.TestCase):
    def test_layouts_of_their_file(self):
        """spring of main and physics.spring are two things: each is found and renamed alone, and the file in front of the dot is a file"""
        sources = {"main": "layout spring { int n }\nmemory {\n    a = spring\n    b = 3 physics.spring\n}\ndef go(physics.spring it) -> physics.spring {\n    some = spring(2)\n    none = spring\n"
                           "    return physics.spring(it.k + as_float(none.n + some.n))\n}\n",
                   "physics": "layout spring { float k }\ndef make(float k) -> spring { return spring(k) }\n"}
        with tempfile.TemporaryDirectory() as home:
            folder = Path(home).resolve()
            for name, text in sources.items():
                (folder / f"{name}.plexi").write_text(text)
            known = names.look(folder / "main.plexi")
            self.assertEqual(known.mistakes, [])
            self.assertEqual((known.at(folder / "main.plexi", 4, 11).what, known.at(folder / "main.plexi", 4, 11).word), ("file", "physics"))
            editor = Editor(folder)
            editor.open("main", sources["main"])
            self.assertEqual(editor.mistakes(), [])
            renamed = lambda spot: {Path(path).stem: len(edits) for path, edits in editor.about("rename", "main", sources["main"], spot, newName="coil")["changes"].items()}
            self.assertEqual(renamed("    some = spr|ing"), {"main": 4})
            self.assertEqual(renamed("3 physics.spr|ing"), {"main": 4, "physics": 3})
            self.assertIn("layout physics.spring {", editor.about("hover", "main", sources["main"], "3 physics.spr|ing")["contents"]["value"])
            editor.close()

    def test_a_constant_text(self):
        """constant dog = "dog" is a text before the compiler looks, and the editor still finds each place where its name was"""
        sources = {"main": "constant cat = \"cat\"\nconstant pet = cat\nmemory { out = room for 99 byte }\ndef go() {\n    add cat, \" \", names.dog to out\n    when part(out, 0, 3) == dog { stop cat }\n}\n",
                   "names": "constant dog = \"dog\"\ndef stops() { stop dog }\n"}
        with tempfile.TemporaryDirectory() as home:
            folder = Path(home).resolve()
            for name, text in sources.items():
                (folder / f"{name}.plexi").write_text(text)
            known = names.look(folder / "main.plexi")
            self.assertEqual(known.mistakes, [])
            self.assertEqual((known.at(folder / "main.plexi", 5, 19).what, known.at(folder / "main.plexi", 5, 19).word), ("file", "names"))
            editor = Editor(folder)
            editor.open("main", sources["main"])
            self.assertEqual(editor.mistakes(), [])
            renamed = lambda spot: {Path(path).stem: len(edits) for path, edits in editor.about("rename", "main", sources["main"], spot, newName="horse")["changes"].items()}
            self.assertEqual(renamed("add ca|t,"), {"main": 4})
            self.assertEqual(renamed("names.do|g"), {"main": 2, "names": 2})
            editor.close()


GIVEN = {"main": """// Things that are given
layout orc { float hp }
memory {
    a = 2 by 3 double
    b = 3 by 2 double
    orcs = 3 orc
    out = double
}
def first(table double p, int i) -> double { return p.i.0 * as_double(columns(p)) }
def wide(table double q) -> int { return columns(q) }
def twice(table double p) -> double { return first(p, 0) + first(p, 1) }
def fill(table double p) { each p as x { x = as_double(wide(p)) } }
def bob(float q) -> float { return q * q }
def slope(def energy, float q) -> float { return energy(q) + d energy(q) / d q }
def start() {
    n = wide(a)
    fill(into a)
    lab.turn(into b)
    out = first(a, 1) + first(b, n - 1) + twice(a)
    y = slope(bob, 2.0) + lab.look(main) + lab.most(orc, orcs)
    out = out + as_double(a.0.0) * 2
    when y > 3 { out = b.0.0 }
}
""", "lab": """def turn(table double p) { p = [p.0.1, p.0.0; 1, 2; as_double(lines(p)), 4] }
def look(file world) -> float { return world.orcs.0.hp }
def most(layout thing, many thing all) -> float {
    best = thing
    count i below count(all) { when all.i.hp > best.hp { best = all.i } }
    return best.hp
}
"""}


class Givens(unittest.TestCase):
    def test_renames(self):
        """What a function is given is an input of it, and not what one call gives: each is renamed alone, and the program is still good for ./plexi check"""
        def words_changed(text, word, lines):
            """This word, with no dot in front of it, in these lines"""
            rows = text.split("\n")
            for row in lines:
                rows[row - 1] = re.sub(rf"(?<![\w.]){word}\b", "fresh", rows[row - 1])
            return "\n".join(rows)
        row = lambda text, start: next(k for k, line in enumerate(text.split("\n"), 1) if line.strip().startswith(start))
        main, lab = GIVEN["main"], GIVEN["lab"]
        at = lambda *starts: [row(main, start) for start in starts]
        uses_a = at("a = 2", "n = wide", "fill(into", "out = first", "out = out")
        cases = [                                                   # (where it is asked, in which file, the word, its lines in main, its lines in lab)
            ("def first(table double |p", "main", "p", at("def first"), []), ("return |p.i.0", "main", "p", at("def first"), []), ("as_double(columns(|p))", "main", "p", at("def first"), []),
            ("def wide(table double |q", "main", "q", at("def wide"), []), ("return columns(|q)", "main", "q", at("def wide"), []), ("each |p as x", "main", "p", at("def fill"), []),
            ("return first(|p, 0)", "main", "p", at("def twice"), []), ("    |a = 2 by 3", "main", "a", uses_a, []), ("n = wide(|a)", "main", "a", uses_a, []), ("fill(into |a)", "main", "a", uses_a, []),
            ("lab.turn(into |b)", "main", "b", at("b = 3", "lab.turn", "out = first", "when y"), []),
            ("def fir|st(", "main", "first", at("def first", "def twice", "out = first"), []), ("out = fir|st(a", "main", "first", at("def first", "def twice", "out = first"), []),
            ("n = wi|de(a)", "main", "wide", at("def wide", "def fill", "n = wide"), []), ("def sl|ope(", "main", "slope", at("def slope", "y = slope"), []),
            ("def slope(def ene|rgy", "main", "energy", at("def slope"), []), ("d ene|rgy(q) /", "main", "energy", at("def slope"), []),
            ("slope(b|ob, 2.0)", "main", "bob", at("def bob", "y = slope"), []), ("def b|ob(", "main", "bob", at("def bob", "y = slope"), []),
            ("def turn(table double |p", "lab", "p", [], [1]), ("as_double(lines(|p))", "lab", "p", [], [1]),
            ("look(file wor|ld", "lab", "world", [], [2]), ("return wor|ld.orcs", "lab", "world", [], [2]), ("most(layout thi|ng", "lab", "thing", [], [3, 4]), ("best = thi|ng", "lab", "thing", [], [3, 4])]
        with tempfile.TemporaryDirectory() as home:
            folder = Path(home).resolve()
            for name, text in GIVEN.items():
                (folder / f"{name}.plexi").write_text(text)
            editor = Editor(folder)
            self.addCleanup(editor.close)                # also when something is wrong
            for name, text in GIVEN.items():
                editor.open(name, text)
            self.assertEqual(editor.mistakes(), [])
            for spot, file, word, in_main, in_lab in cases:
                with self.subTest(spot=spot):
                    found = editor.about("rename", file, GIVEN[file], spot, newName="fresh")
                    self.assertIsNotNone(found, editor.no)
                    now = dict(GIVEN)
                    for uri, edits in found["changes"].items():
                        rows = now[Path(uri).stem].split("\n")
                        for edit in sorted((e for e in edits), key=lambda e: -e["range"]["start"]["character"]):
                            line, begin, end = edit["range"]["start"]["line"], edit["range"]["start"]["character"], edit["range"]["end"]["character"]
                            rows[line] = rows[line][:begin] + edit["newText"] + rows[line][end:]
                        now[Path(uri).stem] = "\n".join(rows)
                    self.assertEqual(now, {"main": words_changed(main, word, in_main), "lab": words_changed(lab, word, in_lab)})
                    with tempfile.TemporaryDirectory() as other:
                        for name, text in now.items():
                            (Path(other) / f"{name}.plexi").write_text(text)
                        done = subprocess.run([HERE / "plexi", "check", other], capture_output=True, text=True)
                        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Everything(unittest.TestCase):
    def test_every_name_is_known(self):
        """In all that we have. What is left are words of plexi itself, and promises"""
        fine = set(words.WORDS) | set(words.KINDS) | set(words.BUILT_IN) | {"item", "field", "number", "of", "on", "level", "step", "last", "arguments", "lines", "columns", "leave"}        # lines(p) of a table that is given, and leave alone on its line
        looked, seen = {}, 0
        for path in OURS:
            known = next((k for k in looked.values() if k.file_of(path) and server.Server.belongs(path, k.places["main"][0])), None) or looked.setdefault(path, names.look(path))
            self.assertEqual([one.message for one in known.mistakes if not one.is_doubt], [], path)
            before = None
            for token in lex(path.read_text(), path):
                glued = before is not None and before.kind in ("int", "float") and token.text in ("f", "p", "n", "u", "k", "M", "G") and \
                    int(before.line) == int(token.line) and before.line.column + len(before.text) == token.line.column      # 1k ohm, 100u F: a size
                before = token
                if glued:
                    continue
                if token.kind == "name" and token.text not in fine and token.text not in ("net", "raylib", "page", "npu"):       # outside net { }
                    seen += 1
                    place = int(token.line), token.line.column
                    if place not in known.names.get(path, {}):        # in a function that is given something, that the package itself never calls: where an example calls it
                        known = next((k for k in looked.values() if place in k.names.get(path, {})), known)
                    self.assertIn(place, known.names.get(path, {}), f"{path} line {token.line}: {token.text}")
        self.assertGreater(seen, 30000)

    def test_tidy_leaves_ours_alone(self):
        for path in OURS:
            self.assertEqual(server.tidy(path.read_text()), path.read_text(), path)

    def test_never_stops(self):
        """Half of a file, wherever that ends, is what an editor sees all day"""
        text = (HERE / "examples/meadow/wolves.plexi").read_text()
        for end in range(0, len(text), 37):
            for cut in (text[:end], text[:end] + text[end + 11:]):
                path = HERE / "examples/meadow/wolves.plexi"
                self.assertIsNotNone(names.look(path, {path: cut}))

    def test_a_group_function_that_nobody_uses(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "one.plexi"
            path.write_text("def mean(many float all) -> float {\n    return sum(al) / as_float(count(all))\n}\n")
            self.assertEqual([(one.line, one.message) for one in names.look(path).mistakes], [(2, "unknown name 'al'. Did you mean 'all'?")])

    def test_a_variable_only_in_a_text(self):
        """n is only looked at in "${n}": that is looking at it, and the editor knows the n in the text. m nobody looks at"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "main.plexi"
            path.write_text('memory {\n    out = room for 100 byte\n}\ndef start() {\n    n = 7\n    t = 2.5\n    m = 1\n    add "score ${n} and ${ t * 2, 1}" to out\n}\n')
            known = names.look(path)
            self.assertEqual([(one.line, one.message) for one in known.mistakes], [(7, "'m' is a new variable, and nothing ever looks at it")])
            line = path.read_text().split("\n")[7]
            self.assertEqual([(known.names[path][8, line.index(name, 10)].what, str(known.names[path][8, line.index(name, 10)].word)) for name in ("n}", "t *")],
                             [("variable", "n"), ("variable", "t")])

    def test_bare_maths(self):
        """With use maths, exp(x) is maths.exp(x), and the editor knows that where exp is written"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "main.plexi"
            path.write_text("use maths\nmemory { x = float }\ndef start() {\n    x = exp(1.5) + maths.exp(0.5)\n}\n")
            known = names.look(path)
            self.assertEqual(known.mistakes, [])
            self.assertEqual([(note.what, note.of) for (line, column), note in sorted(known.names[path].items()) if str(note.word) == "exp"],
                             [("function", "maths_exp"), ("function", "maths_exp")])

    def test_maths_without_its_name(self):
        """With use maths, exp(x) is maths.exp(x), and the editor knows that exp too. A size of constants is as the compiler reads it, also for the way back"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "one.plexi"
            path.write_text("use maths\nmemory {\n    y = float\n}\ndef start() {\n    y = exp(1.5) + maths.exp(0.5)\n}\n")
            known = names.look(path)
            self.assertEqual(known.mistakes, [])
            self.assertEqual([known.names[path][6, column].of for column in (8, 25)], ["maths_exp", "maths_exp"])
            source = "constant rows = 3\nmemory {\n    xs = rows * 2 float\n    blames = rows * 2 float\n    mistake = float\n}\n"
            path.write_text(source + "def go() { blames = d mistake / d xs after think() }\ndef think() { mistake = xs.0 * xs.5 }\n")
            known = names.look(path)
            self.assertEqual(known.mistakes, [])
            self.assertEqual((known.names[path][3, 9].what, known.names[path][3, 9].of), ("constant", "rows"))
            path.write_text("layout weight { float is\n float matters }\nmemory {\n    w1 = 16 by 3 weight\n    xs = 3 float\n    mistake = float\n}\n"       # a table: w1.j.k.is
                            "def think() {\n    t = 0.0\n    count j below 16 { count k below 3 { t = t + w1.j.k.is * xs.k } }\n    mistake = t * t\n}\n"
                            "def go() { w1.matters = d mistake / d w1.is after think() }\n")
            self.assertEqual(names.look(path).mistakes, [])

    def test_words(self):
        self.assertEqual((KEYWORDS | ALWAYS) - set(words.WORDS) - {"by", "for", "from"}, set())

    def test_the_colors_know_every_word(self):
        """The grammar for colors is another file in another language, so this looks if it still has the same words"""
        folder = HERE / "editors/tree-sitter-plexi"
        lists = re.findall(r"^const (?:SOFT|HARD|PLACES|ALWAYS) = \[(.*?)\];", (folder / "grammar.js").read_text(), re.S | re.M)
        have = {word for one in lists for word in re.findall(r'"(\w+)"', one)}
        self.assertEqual(len(lists), 4)
        self.assertEqual((KEYWORDS | {"each", "below", "spill", "take", "wait"}) - have, {"many"} - have)
        made = json.loads((folder / "src/grammar.json").read_text())        # was it made again after the last change?
        self.assertLessEqual({f'"{word}"' for word in have}, set(re.findall(r'"\w+"', json.dumps(made))))

    def test_colors_for_other_editors(self):
        """They are made from the words of the compiler, so a new word has to be in there too: ./plexi editor colors"""
        for name, text in editor.colors().items():
            self.assertEqual((HERE / name).read_text(), text, name)
        known, types, _ = editor.all_words()
        self.assertLessEqual(KEYWORDS | ALWAYS, {*known, *types})


if __name__ == "__main__":
    unittest.main()
