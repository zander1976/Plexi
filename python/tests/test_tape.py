"""./plexi test tape     what came in is kept on a tape, and with it the same game happens again, exactly"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from compiler import CompileError
from play import build, frames_on, with_tape

DICE = """#include <stdlib.h>
#include <string.h>
#include "outside_dice.h"
int32_t dice_roll(int32_t most) { return (int32_t)(arc4random() % (uint32_t)most); }        /* really different every time */
float dice_far(const char *who) { return (float)arc4random() / 1e9f * (float)strlen(who); }
void dice_say(int32_t n) { (void)n; }
int32_t dice_sum(const int32_t *all, int32_t count) { return count ? all[0] + dice_roll(9) : -1; }
"""
MAIN = """use dice
memory { turn = int
    total = int
    far = float
    over = bool
    few = 5 int }
def start() { total = dice.roll(1000) }
def update(float dt) {
    turn = turn + 1
    total = total + dice.roll(6)
    far = far + dice.far("ann") - dice.far("bo") + dt
    few.3 = dice.sum(few)
    others.look()
    when rest(turn, 50) == 0 { save everything to "saved/quick" otherwise { turn = -1000 } }
    when rest(turn, 70) == 0 { load everything from "saved/quick" otherwise { turn = -2000 } }
    dice.say(total)
    MORE
}
"""
OTHERS = "memory { seen = room for 100 byte }\ndef look() { clear seen\n load seen from \"saved/note\" otherwise { } }\n"


class Tape(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.home = Path(self.folder.name) / "game"
        dice = self.home / "packages/dice"
        dice.mkdir(parents=True)
        (self.home / "saved").mkdir()
        (dice / "package.toml").write_text('about = "luck"\nversion = "1"\n[outside.dice]\ncode = ["dice.c"]\n')
        (dice / "dice.c").write_text(DICE)
        (dice / "dice.plexi").write_text("outside dice {\n def roll(int most) -> int\n def far(text who) -> float\n def say(int n)\n def sum(many int all) -> int\n}\n")
        self.tape = self.home / "tape"
        self.write()

    def tearDown(self):
        self.folder.cleanup()

    def write(self, more="", main=MAIN):
        (self.home / "main.plexi").write_text(main.replace("MORE", more))
        (self.home / "others.plexi").write_text(OTHERS)

    def record(self, frames=400, code=0):
        from compiler import read_files
        program = build(read_files(self.home), "game", self.home / "built", ["-fsanitize=address,undefined"], self.home, tapes=True)
        done = subprocess.run([program, str(frames)], cwd=self.home, env={**os.environ, "PLEXI_RECORD": str(self.tape)}, capture_output=True, text=True)
        self.assertEqual(done.returncode, code, done.stderr)
        return self.tape.read_bytes()

    def replay(self):
        return with_tape(self.home, "replay", self.tape)[0].strip().split("\n")[-1]

    def test_the_same_again(self):
        first = self.record()
        self.assertEqual(frames_on(self.tape), 401)
        self.assertNotEqual(first, self.record())                   # the dice are not on our side
        kept = (self.home / "saved/quick").read_bytes()
        (self.home / "saved/quick").unlink()                        # it needs no file that it read or wrote
        self.assertEqual(self.replay(), "tape: 401 frames, all the same")
        self.assertFalse((self.home / "saved/quick").exists())      # and changes none
        self.assertTrue(kept)

    def test_a_file_that_changed(self):
        (self.home / "saved/note").write_text("as it was")
        self.record(20)
        (self.home / "saved/note").write_text("changed since then")
        self.assertEqual(self.replay(), "tape: 21 frames, all the same")

    def test_a_program_that_changed(self):
        self.record()
        self.write("when turn == 63 { total = 5 }")
        self.assertRegex(self.replay(), r"^tape: 401 frames, different from frame 63 on: total\. Different in the end or on the way: 1 of ")
        self.write("far = far + 0.0")                               # another program that does the same
        self.assertEqual(self.replay(), "tape: 401 frames, all the same")
        # Asking in another order is fine, and what the tape does not know is 0
        turned = MAIN.replace('    total = total + dice.roll(6)\n    far = far + dice.far("ann") - dice.far("bo") + dt\n',
                              '    far = far + dice.far("ann") - dice.far("bo") + dt\n    total = total + dice.roll(6)\n')
        self.assertNotEqual(turned, MAIN)
        self.write("", turned)
        self.assertEqual(self.replay(), "tape: 401 frames, all the same")
        self.write("few.2 = dice.roll(77)")
        self.assertEqual(self.replay(), "tape: 400 questions were not on the tape, and got 0 as an answer")

    def test_packing_does_not_matter(self):
        body = "layout spot { int a\n float b\n bool c }\nmemory { spots = room for 900 spot, packed by item }\n"
        more = "add spot(dice.roll(9), dt, dice.roll(2) == 1) to spots"
        self.write(more, body + MAIN)
        self.record()
        self.write(more, body.replace("by item", "by field") + MAIN)
        self.assertEqual(self.replay(), "tape: 401 frames, all the same")

    def test_a_big_memory(self):
        """Of a room of 6 GB the tape only looks at what is in it. A big memory that is always full it would read in every frame, so that it refuses"""
        body = "layout spot { int a\n float b }\nmemory { spots = room for 800000000 spot }\n"
        main = body + MAIN.replace('save everything to "saved/quick"', 'save spots to "saved/quick"').replace('load everything from "saved/quick"', 'load spots from "saved/quick"')
        more = "add spot(dice.roll(9), dt) to spots"
        self.write(more, main)
        self.record()
        self.assertEqual(self.replay(), "tape: 401 frames, all the same")
        self.write(more.replace("roll(9)", "roll(9) + turn / 300"), main)
        self.assertIn("different", self.replay())
        self.write("spots.7.a = turn", main.replace("room for 800000000", "800000000"))
        with self.assertRaisesRegex(CompileError, "a tape looks at all memory in every frame, and 'spots' is 6.0 GB"):
            self.record()

    def test_a_game_that_stops(self):
        """The tape of a game that fell over makes it fall over again, at the same place."""
        self.write("late = turn\n when turn == 66 { few.late = 1 }")
        self.record(code=1)
        said = with_tape(self.home, "replay", self.tape)[0]
        self.assertRegex(said, r"line \d+: few\.\d+ does not exist")
        self.assertNotIn("different", said)

    def test_not_a_tape(self):
        self.record(30)
        whole = self.tape.read_bytes()
        for size in range(16, len(whole), 131):                     # cut anywhere, it does not crash
            self.tape.write_bytes(whole[:size])
            try:
                said = with_tape(self.home, "replay", self.tape)[0] if frames_on(self.tape) > 1 else "tape"
            except ValueError:
                continue
            self.assertIn("tape", said)
            self.assertNotIn("different", said)


if __name__ == "__main__":
    unittest.main()
