"""./plexi test read     a game as a story: the right words, and always the same ones"""
import random
import tempfile
import unittest
from pathlib import Path

from compiler import CompileError, clock, compile_text, read_files, understand
from play import HERE
from read import play, read

MAIN = """constant step = 0.1
layout hit { says "{from} hit {to}: {who: nobody, the big one} loses {amount}, {is_hard: softly, hard}, at {place}"
    int who
    float amount
    bool is_hard
    vec3 place
}
layout noise { says ""
    int kind }
layout plain { vec3 place
    int kind }
def stepped() { when ticks == 12 { tell cave noise(1) } }
"""
CAVE = """layout troll { says "troll {number} sleeps at {place.x}, {place}"
    int number
    vec3 place }
memory { all = room for 9 troll
    hits = int }
when told hit as it { hits = hits + 1
    announce plain(it.place, it.who) }
when told noise as it { hits = hits + 10 }
def start() { add troll(1, vec3(1.25, 0, 2)) to all }
def update() { when main.ticks == 15 { add troll(2, vec3(3, 0, 0)) to all } }
"""
WANTED = """0:00
  cave.all: 1
  Troll 1 sleeps at 1.2, (1.2, 0, 2)
0:01
  You hit cave: the big one loses 2.5, hard, at (1, 2, 3) (3 times)
  cave announces plain: place (1, 2, 3), kind 1 (3 times)
0:02
  cave.all: 1 became 2
  ticks is 20
  Troll 2 sleeps at 3, (3, 0, 0)
  cave.hits is 13

At the end
  The longest time in which nothing happened: 1.1 s, from 0:00
  cave's hit messages: 3
  cave's plain news: 3
  cave's noise messages: 1"""


class Read(unittest.TestCase):
    def write(self, **files):
        folder = Path(tempfile.mkdtemp()) / "small"
        folder.mkdir()
        for name, text in files.items():
            (folder / f"{name}.plexi").write_text(text)
        return folder

    def test_every_word(self):
        moves = "// a hit in three steps\n1-1.3 tell cave hit(1, 2.5, true, vec3(1, 2, 3))\n"
        self.assertEqual(read(self.write(main=MAIN, cave=CAVE), 2, moves), WANTED)

    def test_a_stopped_game_says_why(self):
        story = read(self.write(main=MAIN, cave=CAVE), 2, "1 stop \"it is over\"")
        self.assertIn("THE GAME STOPPED: line 15", story)
        self.assertIn("it is over", story)

    def test_strange_numbers(self):
        story = read(self.write(main=MAIN + "memory { x = float\n y = float(1) }", cave=CAVE), 2, "1 x = root(0.0 - 1.0)\n0-2 y = y * 9")
        self.assertIn("Strange: 0:02 x.0:  is not a number", story.replace("x.0: .", "x.0:  "))
        self.assertIn("becomes very big", story)

    def test_a_finger_and_keys(self):
        main = """use raylib
constant step = 0.1
layout down { vec3 place
    bool is_new
    bool goes_up
    bool begins }
memory { place = vec3 }
def listen() { place = raylib.mouse()
    when raylib.is_held() or raylib.is_down("up") { tell cave down(place, raylib.is_clicked(), raylib.is_down("up"), raylib.is_pressed("up")) } }
"""
        cave = "memory { seen = int }\nwhen told down as it { seen = seen + 1 }\ndef update() { }"
        story = read(self.write(main=main, cave=cave), 2, "0.5 click 30 40\n1-1.2 hold 7 8\n1.5-1.7 press up", tells_all=True)
        told = [line.strip() for line in story.splitlines() if "tells cave" in line]
        self.assertEqual(told, [f"main tells cave down: place {p}, is_new {n}, goes_up {u}, begins {b}" for p, n, u, b in (
            ("(30, 40, 0)", 1, 0, 0), ("(7, 8, 0)", 1, 0, 0), ("(7, 8, 0)", 0, 0, 0), ("(7, 8, 0)", 0, 1, 1), ("(7, 8, 0)", 0, 1, 0))])

    def test_mistakes(self):
        for moves, message in (("1 { x }", "line 1: in the moves"), ("\n1 wood = 2\n2 nope()", "in the moves"), ("tell cave noise(1)", "begins with a time")):
            with self.subTest(moves=moves), self.assertRaises(CompileError) as caught:
                read(self.write(main=MAIN, cave=CAVE), 1, moves)
            self.assertIn(message, str(caught.exception))
        for says, message in (("{nobody}", "no field 'nobody'"), ("{x: a, b}", "is float"), ("a } b", "without")):
            with self.subTest(says=says), self.assertRaises(CompileError) as caught:
                understand(f'layout a {{ says "{says}"\n float x }}')
            self.assertIn(message, str(caught.exception))

    def test_a_field_can_still_be_called_says(self):
        understand('layout a { bool says }\nmemory { one = a }\ndef f() -> bool { return one.says }')

    def test_not_there_when_played(self):
        self.assertNotIn("tells_", compile_text({"main": MAIN, "cave": CAVE}, "t")[1])

    def test_always_the_same_story(self):
        """However the files and the cores share the work."""
        path, moves = HERE / "examples/village", "1 tell gnomes pick(-2)\n2 tell gnomes send(chops, 60, vec3(5, 0, 12))\n60 tell town wish(a_tower, vec3(0, 0, 10))"
        first = play(path, 110, moves)[2]
        self.assertGreater(len(first), 1000)
        for threads in "01":
            self.assertEqual(play(path, 110, moves, extra=[f"-DPLEXI_THREADS={threads}"])[2], first)
        # In another order a step has the same messages, but they can be written down in another order.
        inside = lambda lines: sorted(lines)
        try:
            clock.ORDER[0] = lambda turns: random.Random(4).sample(turns, len(turns))
            self.assertEqual(inside(play(path, 110, moves)[2]), inside(first))
        finally:
            clock.ORDER[0] = lambda turns: turns

    def test_every_example(self):
        """Every game reads as a story. A program that is not a game says so, and points to ./plexi run"""
        for path in sorted((HERE / "examples").iterdir()):
            if path.name == "detector" and not (path / "model.plexi").exists():
                continue                                # made of a model that is not part of Plexi: examples/detector/get.sh
            if (path / "main.plexi").exists() or path.name in ("swarm.plexi", "pong.plexi"):
                with self.subTest(game=path.name):
                    try:
                        story = read(path, 3)
                    except CompileError as wrong:
                        self.assertIn("./plexi run", str(wrong))    # not a game: nothing goes on in it by itself
                        continue
                    self.assertNotIn("STOPPED", story)
                    self.assertGreater(len(story), 80)

if __name__ == "__main__":
    unittest.main()
