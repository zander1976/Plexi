"""./plexi test quake     walk about in real levels: never in a wall, doors open, lifts carry you, a bot wins fights, and it is the same on one core, all cores and the GPU.

It needs the levels: sh examples/quake/get.sh. Without them there is nothing to test, and it says so."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import selfhost
from compiler import read_files
from play import HERE, build

QUAKE = HERE / "examples/quake"
ROAMS = """def visit(vec3 goal) {
    place = goal
    speed = vec3(0, 0, 0)
    life = 100
    keys = 6
}

def listen() {
    asks_gun = 0
    now = main.ticks / 40
    wants = vec3(1, 0, 0)
    turning = (luck(now, 5) - 0.5) * 3
    tilting = (luck(now, 7) - 0.5)
    when luck(now, 6) > 0.7 { wants.z = 1 }
}

"""
AIMS = """    best = -1
    how = 1500.0
    in order monsters.all as it at i {
        far = space.length(it.place - place)
        when far < how and it.does != monsters.dies {
            when ray.sees(eye(), it.place + vec3(0, 0, 10)) {
                how = far
                best = i
            }
        }
    }
    fires = best >= 0
    when best >= 0 {
        to = monsters.all.best.place + vec3(0, 0, 8) - eye()
        turn = monsters.turn_to(to)
        tilt = monsters.turn_to(vec3(flat_length(to), to.z, 0))
        turning = 0
        tilting = 0
        wants = vec3(0, 0, 0)
    }
}

"""
# Stand next to each door and lift for a while, then go away
VISITS = """def update(float dt) {
    n = frames / 1200
    frames = frames + 1
    when n < count(movers.movers) {
        m = movers.movers.n.model
        f = movers.movers.n.fact
        when rest(frames, 1200) == 1 { by_hand = movers.movers.n.by_hand and movers.movers.n.speed > 30 and level.facts.f.known_long == 0 }        // a lift with a name was called, and can be anywhere
        goal = (level.models.m.low + level.models.m.high) * 0.5 + movers.movers.n.first
        size = level.models.m.high - level.models.m.low
        when movers.movers.n.kind != movers.is_lift {                   // next to it, not in it
            side = 1.0
            when movers.movers.n.second.x > 0 or movers.movers.n.second.y > 0 { side = -1.0 }       // a button goes away from who pushes it
            choose {
                when size.x < size.y { goal.x = goal.x + (size.x / 2 + 19) * side }
                otherwise { goal.y = goal.y + (size.y / 2 + 19) * side }
            }
        }
        when movers.movers.n.kind == movers.is_lift { goal.z = level.models.m.high.z + movers.movers.n.first.z + 26 }
        when rest(frames, 1200) >= 700 { goal = vec3(0, 0, 9000) }
        when rest(frames, 1200) == 1 or movers.movers.n.kind != movers.is_lift or rest(frames, 1200) >= 700 { walk.visit(goal) }
        when by_hand and rest(frames, 1200) == 1 {
            asked = asked + 1
            before = walk.place.z
            highest = before
            was_open = 0
        }
        when movers.movers.n.state == movers.open and rest(frames, 1200) < 650 { was_open = 1 }
        when walk.place.z > highest and rest(frames, 1200) < 650 { highest = walk.place.z }
        when by_hand and rest(frames, 1200) == 650 {
            opened = opened + was_open
            when movers.movers.n.kind == movers.is_lift {
                lifts = lifts + 1
                when highest > before + 20 { carried = carried + 1 }
            }
        }
        when by_hand and movers.movers.n.wait >= 0 and movers.movers.n.wait < 6 and rest(frames, 1200) == 1199 {
            should_shut = should_shut + 1
            when movers.movers.n.state == movers.shut { closed = closed + 1 }
        }
    }
"""
COUNTS = """def update(float dt) {
    frames = frames + 1
    when rest(frames, LONG) == 0 {
        which = rest(which + 1, count(levels) / 8)
        go_to(which)
    }
    when (not walk.is_free(walk.place) and walk.stuck_in == 0) or walk.place.z < -5000 { wrong = wrong + 1 }
"""


@unittest.skipUnless((QUAKE / "id1/pak0.pak").exists(), "the levels are not here: sh examples/quake/get.sh")
class Quake(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.home = Path(self.folder.name) / "quake"
        shutil.copytree(QUAKE, self.home, ignore=shutil.ignore_patterns("id1"))
        (self.home / "id1").symlink_to(QUAKE / "id1")
        walk = (self.home / "walk.plexi").read_text()
        begin, end = walk.index("def listen() {"), walk.index("// The same as in ray")
        (self.home / "walk.plexi").write_text(walk[:begin] + ROAMS + walk[end:])

    def tearDown(self):
        self.folder.cleanup()

    def change(self, file, old, new):
        path = self.home / f"{file}.plexi"
        self.assertEqual(path.read_text().count(old), 1, old)
        path.write_text(path.read_text().replace(old, new))

    def no_picture(self):
        self.change("main", "    look()\n", "")

    def roam(self, long):
        self.change("main", "    ticks   = int\n", "    ticks   = int\n    frames = int\n    wrong = int\n")
        self.change("main", "def update(float dt) {\n", COUNTS.replace("LONG", str(long)))
        self.change("main", "    score = sight.middle\n", "    score = wrong\n")

    def run_it(self, name, frames, *flags):
        program = build(read_files(self.home), name, self.home / f"built_{name}", list(flags), self.home, True)
        done = subprocess.run([program, str(frames)], cwd=self.home, env=os.environ, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return re.fullmatch(r"score (-?\d+), checksum (\w+)", done.stdout.strip()).groups()

    def test_never_in_a_wall(self):
        self.roam(2000)
        self.no_picture()
        self.assertEqual(self.run_it("walks", 40000)[0], "0")

    def test_doors_and_lifts(self):
        more = "".join(f"    {name} = int\n" for name in ("frames", "asked", "opened", "lifts", "carried", "should_shut", "closed", "was_open")) + "    by_hand = bool\n    before = float\n    highest = float\n"
        self.change("main", "    ticks   = int\n", "    ticks   = int\n" + more)
        self.change("main", "def update(float dt) {\n", VISITS)
        self.no_picture()
        self.change("main", "        monsters.go(step)\n", "")
        self.change("main", "    score = sight.middle\n", "    score = (asked - opened) + (lifts - carried) * 1000 + (should_shut - closed) * 100000 + asked * 10000000\n")
        self.change("main", "    which = 0\n    gun.arm()\n    go_to(0)\n", "    which = LEVEL\n    gun.arm()\n    go_to(LEVEL)\n")
        path = self.home / "main.plexi"
        text = path.read_text()
        for level in range(9):
            path.write_text(text.replace("LEVEL", str(level)))
            with self.subTest(level=level):
                said = int(self.run_it("doors", 80000)[0])
                asked, shut, carried, opened = said // 10**7, said // 10**5 % 100, said // 1000 % 100, said % 1000
                self.assertEqual((shut, carried, opened), (0, 0, 0), f"of {asked}: not shut, not carried, not opened")
        self.change("walk", "    keys = 6\n", "    keys = 0\n")               # some doors want a key, and then not one of those opens
        path.write_text(text.replace("LEVEL", "5"))
        locked = int(self.run_it("locked", 80000)[0]) % 1000
        self.assertEqual(locked, 2)

    def begin_at(self, level, place=None):
        self.change("main", "    which = 0\n    gun.arm()\n    go_to(0)\n", f"    which = {level}\n    gun.arm()\n    go_to({level})\n")
        self.no_picture()
        if place:
            self.change("walk", "    place = level.begin_at + vec3(0, 0, 1)\n", f"    place = vec3{place}\n")
            self.change("main", "        monsters.go(step)\n", "")

    def listen(self, does):
        text = (self.home / "walk.plexi").read_text()
        begin, end = text.index("def listen() {"), text.index("// The same as in ray")
        (self.home / "walk.plexi").write_text(text[:begin] + "def listen() {\n    asks_gun = 0\n    turning = 0\n    tilting = 0\n" + does + "}\n\n" + text[end:])

    def scores(self, what, *frames):
        self.change("main", "    score = sight.middle\n", f"    score = {what}\n")
        return [int(self.run_it("scores", n)[0]) for n in frames]

    def test_water(self):
        """You sink, you run out of air, and when you swim up you breathe again."""
        self.begin_at(5, (-1060, 0, -150))
        self.listen("    wants = vec3(0, 0, 0)\n    when main.ticks > 1200 { wants.z = 1 }\n")
        early, low, late, top = self.scores("walk.life * 1000000 + water.deep * 100000 - as_int(walk.place.z)", 300, 1100, 1190, 2200)
        self.assertEqual(early // 100000, 1003)
        self.assertGreater(low % 100000, early % 100000)                # deeper
        self.assertLess(late // 1000000, 100)                           # no air
        self.assertIn(top // 100000 % 10, (1, 2))                       # the head is out
        self.assertLess(top % 100000, 30)

    def test_slime_and_lava(self):
        for level, place, frames, least, most in ((1, (450, -640, -330), 200, 60, 90), (7, (-1150, 2100, -1000), 40, 0, 80), (5, (-1060, 0, -150), 200, 100, 100)):
            with self.subTest(level=level):
                self.tearDown()
                self.setUp()
                self.begin_at(level, place)
                self.listen("    wants = vec3(0, 0, 0)\n")
                life = self.scores("walk.life", frames)[0]
                self.assertTrue(least <= life <= most, life)

    def test_trains(self):
        """The three pumps go up and down between their corners, each at its own pace."""
        self.begin_at(0, (0, 0, 9000))
        self.change("main", "    ticks   = int\n", "    ticks   = int\n    lowest = float\n    highest = float\n    trains = int\n")
        self.change("main", "    score = sight.middle\n", """    in order movers.movers as it where kind == movers.is_train {
        when ticks < 3 or it.now.z < lowest { lowest = it.now.z }
        when ticks < 3 or it.now.z > highest { highest = it.now.z }
    }
    trains = count_trains()
    score = sight.middle
""")
        path = self.home / "main.plexi"
        path.write_text(path.read_text() + """
def count_trains() -> int {
    n = 0
    in order movers.movers as it where kind == movers.is_train { n = n + 1 }
    return n
}
""")
        said = self.scores("trains * 1000 + as_int(highest - lowest)", 600)[0]
        self.assertEqual(said, 3046)

    def test_lamps(self):
        """One pulses. Another one is off, until you have the silver key."""
        self.begin_at(5)
        self.change("main", "    ticks   = int\n", "    ticks   = int\n    least = float\n    most = float\n    before = float\n")
        self.change("main", "    score = sight.middle\n", """    when ticks < 3 {
        least = 1
        before = lamps.shines.32
    }
    when lamps.shines.11 < least { least = lamps.shines.11 }
    when lamps.shines.11 > most { most = lamps.shines.11 }
    in order items.all as it where what == items.silver_key { walk.visit(it.place) }
    score = sight.middle
""")
        said = self.scores("as_int(least * 100) + as_int(most * 100) * 10 + as_int(before * 100) * 10000 + as_int(lamps.shines.32 * 100) * 1000000", 600)[0]
        self.assertEqual(said, 103001460)

    def test_the_last_level(self):
        """Press the button, and three groups come through the teleporters, each when the one before is dead. Then the way out opens."""
        self.begin_at(8)
        self.listen("    wants = vec3(0, 0, 0)\n")
        self.change("main", "    ticks   = int\n", "    ticks   = int\n    came = int\n")
        self.change("main", "    score = sight.middle\n", """    life_again()
    score = sight.middle
""")
        path = self.home / "main.plexi"
        path.write_text(path.read_text() + """
def life_again() {
    walk.visit(vec3(0, 0, 9000))
    in order movers.movers as it where kind == movers.is_button and ticks < 900 {
        m = it.model
        when level.is_called_too(it.fact, "wave1") { walk.visit(level.models.m.high + it.now + vec3(-15, -15, 28)) }
    }
    came = 0
    in order movers.movers as it where state == movers.open { when level.is_named(it.fact, "door_exit") { came = 1 } }
}
""")
        path = self.home / "level.plexi"
        path.write_text(path.read_text() + """
def is_called_too(int f, text what) -> bool { return part(names, facts.f.target, facts.f.target_long) == what }
def is_named(int f, text what) -> bool { return part(names, facts.f.known_as, facts.f.known_long) == what }
""")
        # Everybody who came out dies now and then. Who still waits in the room behind it does not, and the last one only at the end
        self.change("gun", "    in order hits as it where it.who == whom { n = n + it.harm }\n", """    here = monsters.all.whom.place
    when rest(main.ticks, 900) == 899 and here.x > -200 and (here.y < 2000 or main.ticks > 3600) { n = 9999 }
""")
        self.assertEqual(self.scores("alive * 10 + came", 5, 1000, 1900, 3500, 5000), [810, 160, 140, 120, 111])

    def test_a_button_to_shoot(self):
        """Stand right under it: nothing happens. One shot, and it goes in. With the axe too, but only from close by."""
        self.begin_at(4)
        self.change("main", "    ticks   = int\n", "    ticks   = int\n    pressed = int\n")
        self.change("main", "        when bot.is_on {\n", """        walk.visit(vec3(-64, -640, HIGH))
        walk.steer(vec3(0, 0, 0), false, SHOOTS and ticks > 100, vec3(-64, -640, 190), GUN)
        when bot.is_on {
""")
        self.change("main", "    score = sight.middle\n", """    in order movers.movers as it where fact == 197 and state != movers.shut { pressed = 1 }
    score = pressed
""")
        self.change("main", "        monsters.go(step)\n", "")
        text = (self.home / "main.plexi").read_text()
        for high, shoots, gun, wanted in ((140, "false", 1, 0), (140, "true", 1, 1), (140, "true", 7, 1), (90, "true", 1, 1), (90, "true", 7, 0)):
            with self.subTest(high=high, shoots=shoots, gun=gun):
                (self.home / "main.plexi").write_text(text.replace("HIGH", str(high)).replace("SHOOTS", shoots).replace("GUN", str(gun)))
                self.assertEqual(int(self.run_it("button", 200)[0]), wanted)

    def test_things_to_take(self):
        """Stand on each thing, first when nothing is wrong with you and then when you need all of it."""
        self.change("main", "    ticks   = int\n", "    ticks   = int\n    frames = int\n    was = int\n    left_1 = int\n")
        self.change("main", "def update(float dt) {\n", """def update(float dt) {
    n = rest(frames, 300)
    when frames == 0 { was = count(items.all) }
    when n < count(items.all) { walk.visit(items.middle_of(items.all.n) + vec3(0, 0, 25)) }
    when frames > 1500 { walk.starve() }
    when frames == 1500 { left_1 = count(items.all) }
    frames = frames + 1
""")
        path = self.home / "walk.plexi"
        path.write_text(path.read_text() + "\ndef starve() {\n    life = 10\n    armor = 0\n}\n")
        path = self.home / "gun.plexi"
        path.write_text(path.read_text() + "\ndef forget() {\n    owns = 1\n    ammo.0 = 0\n    ammo.1 = 0\n    ammo.2 = 0\n}\n")
        self.change("main", "    when frames > 1500 { walk.starve() }\n", "    when frames > 1500 {\n        walk.starve()\n        gun.forget()\n    }\n")
        self.change("main", "    score = sight.middle\n", "    score = was * 1000000 + left_1 * 1000 + count(items.all)\n")
        self.no_picture()
        self.change("main", "        monsters.go(step)\n", "")
        self.change("main", "    which = 0\n    gun.arm()\n    go_to(0)\n", "    which = 1\n    gun.arm()\n    go_to(1)\n")
        said = int(self.run_it("takes", 6000)[0])
        was, full, hungry = said // 10**6, said // 1000 % 1000, said % 1000
        self.assertGreater(was, 20)
        self.assertLess(0, full)                                        # who has enough leaves the rest
        self.assertLess(full, was)
        self.assertEqual(hungry, 0)

    def test_every_gun(self):
        """The same fight for each of them. Shots never run out here."""
        self.change("gun", "    ammo.kind = ammo.kind - w.uses\n", "    ammo.kind = 50\n")
        self.change("gun", "    holds = single\n", "    owns = 255\n    ammo.3 = 50\n    holds = GUN\n")
        self.change("gun", "    ammo.1 = 0\n    ammo.2 = 0\n", "    ammo.1 = 50\n    ammo.2 = 50\n")
        self.change("gun", "    choose_gun()\n", "")
        text = (self.home / "gun.plexi").read_text()
        self.a_fight()
        for gun in (1, 2, 3, 4, 5, 7):
            with self.subTest(gun=gun):
                (self.home / "gun.plexi").write_text(text.replace("GUN", str(gun)))
                first, last = (int(self.run_it(f"gun{gun}", frames)[0]) for frames in (5, 32000))
                self.assertLess(last // 100000, first // 100000 * 3 // 4)

    def test_monsters_hit_each_other(self):
        """One hit from another kind, and they fight until one is dead. Nobody touches you: you are not even there"""
        self.change("main", "    ticks   = int\n", "    ticks   = int\n    begun = int\n")
        self.no_picture()
        self.change("main", "    which = 0\n    gun.arm()\n    go_to(0)\n", "    which = 1\n    gun.arm()\n    go_to(1)\n")
        self.change("main", "    score = sight.middle\n", """    walk.visit(vec3(5000, 5000, 5000))
    when begun == 0 { begun = alive }
    fights = 0
    in order monsters.all as it where foe >= 0 and life > 0 { fights = fights + 1 }
    score = (begun - alive) * 1000 + fights
""")
        first = int(self.run_it("calm", 3000)[0])
        self.change("gun", "    answer()\n", """    answer()
    when main.ticks == 20 { in order monsters.all as it at i {
        find monsters.all as other at k where other.breed != it.breed nearest space.length(other.place - it.place) { add struck(i, 1, k) to hits }
    } }
""")
        soon, late = (int(self.run_it("angry", frames)[0]) for frames in (40, 6000))
        self.assertEqual(first, 0)
        self.assertGreater(soon % 1000, 5)
        self.assertGreater(late // 1000, 2)

    def test_a_fight(self):
        """Go from monster to monster. First only stand there, and then shoot."""
        self.change("gun", "    ammo.kind = ammo.kind - w.uses\n", "")
        self.a_fight()
        first, last = (int(self.run_it("fights", frames)[0]) for frames in (5, 32000))
        self.assertLess(last // 100000, first // 100000 * 3 // 4)       # many that it met are down
        self.assertGreater(last % 100000, 200)                          # and they do something back

    def a_fight(self):
        self.change("walk", "    when luck(now, 6) > 0.7 { wants.z = 1 }\n}\n\n", "    when luck(now, 6) > 0.7 { wants.z = 1 }\n" + AIMS)
        self.change("walk", "    fires = best >= 0\n", "    fires = best >= 0 and rest(main.frames, 600) > 240\n")
        self.change("main", "    ticks   = int\n", "    ticks   = int\n    frames = int\n    hurt = int\n")
        self.change("main", "def update(float dt) {\n", """def update(float dt) {
    n = rest(frames / 600, count(monsters.all))
    when rest(frames, 600) == 0 {
        it = monsters.all.n
        walk.visit(it.place + vec3(space.cosine(it.turn), space.sine(it.turn), 0) * 90 + vec3(0, 0, 4))
    }
    when rest(frames, 600) < 240 and walk.life < 100 and walk.life > 0 { hurt = hurt + 1 }
    frames = frames + 1
""")
        self.change("main", "    score = sight.middle\n", "    score = alive * 100000 + hurt\n")
        self.change("main", "    when triggers.is_done {\n", "    when triggers.is_done and frames < 0 {\n")         # stay here
        self.change("main", " or not bot.is_on and walk.lives != lives {", " {")        # who dies goes on in the same level
        self.no_picture()
        self.change("main", "    which = 0\n    gun.arm()\n    go_to(0)\n", "    which = 1\n    gun.arm()\n    go_to(1)\n")

    def test_plexi_in_plexi(self):
        """The compiler that is written in Plexi makes the same game, to the last bit."""
        self.roam(40)
        wanted = self.run_it("theirs", 200, "-DPLEXI_GPU=0")
        program = selfhost.build_game(read_files(self.home), self.home / "built_own", self.home, True)
        done = subprocess.run([program, "200"], cwd=self.home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(re.fullmatch(r"score (-?\d+), checksum (\w+)", done.stdout.strip()).groups(), wanted)

    def test_a_broken_file(self):
        """Cut off, or another kind of file: it says so, and never reads what is not there."""
        whole = (QUAKE / "id1/pak0.pak").read_bytes()
        (self.home / "id1").unlink()
        (self.home / "id1").mkdir()
        program = build(read_files(self.home), "broken", self.home / "built_broken", ["-DPLEXI_GPU=0", "-DPLEXI_CHECKS=0"], self.home, True)
        for data, words in ((b"", "there is no whole pak_head here"), (b"RIFF" + whole[4:100], "pak_head: magic should be PACK"),
                            (whole[:12], "there is no whole pak_row here"), (whole[:len(whole) // 2], "there is no whole pak_row here"),
                            (whole[:8] + (100).to_bytes(4, "little") + whole[12:], "this is not a whole number of pak_row"),
                            (whole.replace(b"IDPO", b"IDPX", 1), None)):
            with self.subTest(words=words):
                (self.home / "id1/pak0.pak").write_bytes(data)
                done = subprocess.run([program, "3"], cwd=self.home, capture_output=True, text=True)
                if words:
                    self.assertNotEqual(done.returncode, 0)
                    self.assertIn(words, done.stderr)

    def test_a_bot_finishes_levels(self):
        """It finds its own way: keys, buttons, lifts, water and jumps. If a door, a lift or a trigger stops working, it does not get there any more."""
        plays = {0: 1, 1: 8, 2: 15, 3: 16, 4: 8, 5: 90, 6: 25, 7: 10}          # minutes of the game, at most. In 8 it dies in a hall that stays shut
        self.change("main", "    ticks   = int\n", "    ticks   = int\n    ends = int\n")
        self.no_picture()
        self.change("main", "    when triggers.is_done {\n", "    when triggers.is_done and ends == 0 {\n        ends = ticks\n        bot.turn_on(false)\n    }\n    when false {\n")
        self.change("main", "    score = sight.middle\n", "    score = ends\n")
        main = (self.home / "main.plexi").read_text()
        for level, minutes in plays.items():
            with self.subTest(level=level):
                (self.home / "main.plexi").write_text(main.replace("    which = 0\n    gun.arm()\n    go_to(0)\n", f"    which = {level}\n    gun.arm()\n    go_to({level})\n    bot.turn_on(true)\n"))
                self.assertGreater(int(self.run_it(f"bot{level}", minutes * 3600)[0]), 0)

    def test_shadows(self):
        """Somebody stands on a floor with a lamp above it. In the new look some of the floor is darker than without shadows, but not much of the picture.
        And a shot makes it lighter. On the cores and on the GPU it is the same picture."""
        main = """
def stand_near() {
    best = 0.0
    spot = walk.place
    goal = walk.place
    in order monsters.all as it {
        much = 0.0
        in order glow.all as l { when ray.sees(it.place, l.place) {
            g = glow.given_by(l, it.place, vec3(0, 0, 1))
            when g > much { much = g }
        } }
        p = it.place + vec3(150, 0, 30)
        when much > best and walk.is_free(p) and ray.sees(p, it.place) and has_sky(p, UNDER_SKY) {
            best = much
            spot = p
            goal = it.place
        }
    }
    walk.visit(spot)
    walk.steer(goal - spot, false, SHOOTS, goal - vec3(0, 0, 10), 0)
}
def has_sky(vec3 p, bool is_needed) -> bool {
    out = not is_needed
    w = ray.look(p, vec3(0, 0, 8000)).wall
    when w >= 0 {
        k = level.walls.w.picture
        when level.pictures.k.looks == level.looks_sky { out = true }
    }
    return out
}
def bright_as() -> int {
    n = 0.0
    choose {
        when glow.is_new { in order photo.dots as x { n = n + as_float(rest(x / 256, 256)) / 255 } }
        otherwise { in order sight.screen as x {
            k = as_int(x)
            n = n + level.colors.k.y
        } }
    }
    return as_int(n * 100)
}
"""
        self.change("main", "    which = 0\n    gun.arm()\n    go_to(0)\n", "    which = 1\n    gun.arm()\n    go_to(1)\n")
        self.change("main", "    score = sight.middle\n", "    score = bright_as()\n")
        self.change("main", "    walk.listen()\n", "    stand_near()\n")
        self.change("main", "        monsters.go(step)\n", "")
        text, look = (self.home / "main.plexi").read_text() + main, (self.home / "glow.plexi").read_text()
        found = {}
        for name, is_new, shoots in (("new", True, False), ("old", False, False), ("shot", True, True), ("dry for rain", True, False), ("rain", True, False), ("flat", True, False), ("bare", True, False)):
            (self.home / "glow.plexi").write_text(look if is_new else look.replace("bool(true)", "bool(false)"))
            (self.home / "main.plexi").write_text(text.replace("SHOOTS", "true" if shoots else "false").replace("UNDER_SKY", "true" if "rain" in name else "false"))
            if name in ("rain", "flat"):
                file, old, new = ("rain", "is_on  = bool", "is_on  = bool(true)") if name == "rain" else ("photo", "sight.least_of(close, 1) * 3.5", "0.0")
                kept = (self.home / f"{file}.plexi").read_text()
                self.change(file, old, new)
            if name == "bare":
                self.change("glow", "constant close         = 900.0", "constant close         = 0.0")
            found[name] = int(self.run_it("shadows", 3, "-DPLEXI_GPU=0")[0])
            if sys.platform == "darwin":
                self.assertEqual(int(self.run_it("shadows_too", 3, "-DPLEXI_GPU=1")[0]), found[name], name)
            if name in ("rain", "flat"):
                (self.home / f"{file}.plexi").write_text(kept)
                self.assertNotEqual(found[name], found["dry for rain" if name == "rain" else "new"], name)
        self.assertGreater(found["bare"], found["new"] * 1.002)
        self.assertLess(found["bare"], found["new"] * 1.3)
        self.assertGreater(found["shot"], found["new"] * 1.02)

    def test_every_way_the_same(self):
        self.roam(20)
        ways = {"cores": ["-DPLEXI_GPU=0"], "one_core": ["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"], "careful": ["-DPLEXI_GPU=0", "-fsanitize=address,undefined"]}
        if sys.platform == "darwin":
            ways["graphics"] = ["-DPLEXI_GPU=1"]
        found = {way: self.run_it(way, 180, *flags) for way, flags in ways.items()}
        self.assertEqual(set(found.values()), {found["cores"]}, found)


if __name__ == "__main__":
    unittest.main()
