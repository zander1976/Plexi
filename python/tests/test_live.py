"""./plexi test live     change games while they run, without a real window"""
import os
import re
import shutil
import struct
import tempfile
import threading
import time
import unittest
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_RENDER_DRIVER"] = "software"

from live import HERE, Live


def memory_of(path, name):
    """(items, bytes of all items) of one memory in a file with everything. Only for layouts without layouts inside."""
    data = path.read_bytes()
    made_by, shape, rest = data.split(b"\n", 2)
    at = 4
    for each, group in re.findall(r"\d+ (\{(?:[^{}]|\{[^{}]*\})*\}|\w+) (\w+)", shape.decode()):
        count, = struct.unpack_from("i", rest, at)
        size = sum({"int": 4, "float": 4, "bool": 4, "vec3": 12, "byte": 1}[t] for t in re.findall(r"\b(int|float|bool|vec3|byte)\b(?= \w|$)", each))
        if group == name:
            return count, rest[at + 4:at + 4 + count * size]
        at += 4 + count * size
    raise KeyError(name)


class Playing(unittest.TestCase):
    GAME = "crates"

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.game = Path(self.temporary.name) / f"{self.GAME}_{self._testMethodName}"
        shutil.copytree(HERE / "examples" / self.GAME, self.game)
        self.said = []
        self.live = Live(self.game, self.said.append)
        self.thread = threading.Thread(target=self.live.run)
        self.thread.start()
        self.wait_for("full speed")

    def tearDown(self):
        if self.live.window:
            self.live.window.stdin.close()      # nobody there any more, so it closes itself
        self.live.say = lambda words: None
        self.thread.join(20)
        if self.thread.is_alive() and self.live.window:
            self.live.window.kill()
        self.temporary.cleanup()
        shutil.rmtree(self.live.folder, ignore_errors=True)

    def wait_for(self, words, seconds=20):
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            for i, said in enumerate(self.said):
                if words in said:
                    del self.said[:i + 1]
                    return said
            time.sleep(0.02)
        self.fail(f"never said '{words}', but {self.said}")

    def wait_until(self, is_so, seconds=20):
        until = time.monotonic() + seconds
        while not is_so():
            self.assertTrue(self.thread.is_alive(), "live.py stopped by itself")
            self.assertLess(time.monotonic(), until, "this takes too long")
            time.sleep(0.05)

    def change(self, file, old, new):
        path = self.game / f"{file}.plexi"
        text = path.read_text()
        self.assertEqual(text.count(old), 1, old)
        path.write_text(text.replace(old, new))

    def memory(self, name):
        """As it is at most a second ago."""
        before = self.live.memory.stat().st_mtime_ns if self.live.memory.exists() else 0
        until = time.monotonic() + 20
        while time.monotonic() < until:
            if self.live.memory.exists() and self.live.memory.stat().st_mtime_ns != before:
                return memory_of(self.live.memory, name)
            time.sleep(0.02)
        self.fail("the window does not save its memory")

    def all_crates(self):
        """Wait until all have been dropped."""
        self.wait_until(lambda: self.memory("physics_bodies")[0] == 10006)

    def heights(self):
        count, data = self.memory("physics_bodies")
        size = len(data) // count
        return [struct.unpack_from("f", data, i * size + 12)[0] for i in range(count) if data[i * size] == 3]


class Crates(Playing):
    def test_gravity_turns_around(self):
        self.all_crates()
        before = self.heights()
        self.change("physics", "constant falling     = 500.0", "constant falling     = -500.0")
        self.wait_for("physics.plexi: running after")
        until = time.monotonic() + 20
        after = before
        while sum(after) / 10000 > sum(before) / 10000 - 100 and time.monotonic() < until:
            after = self.heights()
        self.assertEqual(len(before), 10000)
        self.assertEqual(len(after), 10000)
        self.assertLess(sum(after) / 10000, sum(before) / 10000 - 100)

    def test_a_new_field_does_not_throw_the_game_away(self):
        self.all_crates()
        self.change("physics", "    float give          //", "    float heat\n    float give          //")
        self.change("heap", "vec3(0, 0, 0), vec3(0, 0, 0), 1))", "vec3(0, 0, 0), vec3(0, 0, 0), 0, 1))")
        self.change("heap", "vec3(0, 0, 0), vec3(0, 0, 0), 0))", "vec3(0, 0, 0), vec3(0, 0, 0), 0, 0))")
        self.change("plough", "vec3(0, 0, 0), vec3(0, 0, 0), 0))", "vec3(0, 0, 0), vec3(0, 0, 0), 0, 0))")
        self.wait_for("full speed")
        self.wait_until(lambda: not self.live.builds)
        count, data = self.memory("physics_bodies")
        size = len(data) // count
        self.assertEqual((count, size), (10006, 64))
        self.assertEqual({struct.unpack_from("f", data, i * size + 56)[0] for i in range(count)}, {0.0})
        self.assertEqual({struct.unpack_from("f", data, i * size + 60)[0] for i in range(count)}, {0.0, 1.0})

    def test_a_typo_changes_nothing(self):
        window = self.live.window
        self.change("physics", "def update() {", "def update() { oops")
        self.wait_for("physics.plexi, line")
        self.all_crates()
        self.change("physics", "def update() { oops", "def update() {")
        self.wait_for("full speed")
        self.assertIs(self.live.window, window)

    def test_goes_on_after_it_stopped(self):
        self.all_crates()
        self.change("main", "    spare = spare + dt\n", '    spare = spare + dt\n    stop "on purpose"\n')
        self.wait_for("stopped")
        self.change("main", '    stop "on purpose"\n', "")
        self.wait_for("full speed")
        self.assertEqual(self.memory("physics_bodies")[0], 10006)
        self.assertEqual(self.memory("heap_now")[0], 1)

    def test_goes_on_after_a_broken_promise(self):
        self.all_crates()
        self.change("physics", "deep * stiff + closing * dull", "deep * stiff + closing * dull - 1000")
        self.change("physics", "when not (strength > 0)", "when not (strength > -9000)")
        self.wait_for("stopped")
        self.change("physics", "when not (strength > -9000)", "when not (strength > 0)")
        self.wait_for("full speed")
        self.assertEqual(self.memory("physics_bodies")[0], 10006)

    def test_goes_on_after_it_was_stuck(self):
        self.all_crates()
        self.change("main", "        spare = spare - step\n", "        spare = spare + step\n")
        time.sleep(1)
        self.change("main", "        spare = spare + step\n", "        spare = spare - step\n")
        self.wait_for("stuck")
        self.wait_for("full speed")
        self.assertEqual(self.memory("physics_bodies")[0], 10006)

    def test_start_over_and_many_changes(self):
        self.all_crates()
        for power in range(1, 25):
            self.change("plough", f"{power}0000)" if power > 1 else "40000)", f"{power + 1}0000)")
            time.sleep(0.15 if power % 3 else 0.6)
        self.wait_until(lambda: not self.live.builds and self.live.text == self.live.maybe)
        self.assertEqual(self.memory("physics_bodies")[0], 10006)
        self.live.start_again.set()
        self.assertLess(min(self.memory("physics_bodies")[0] for _ in range(3)), 10006)
        self.all_crates()
        self.assertIsNone(self.live.window.poll())


class Orcs(Playing):
    """A game with its own window, from a package. The silent one, so nothing is really shown."""
    GAME = "orcs"

    def setUp(self):
        os.environ["PLEXI_SILENT"] = "1"
        super().setUp()

    def tearDown(self):
        super().tearDown()
        del os.environ["PLEXI_SILENT"]

    def ticks(self):
        return struct.unpack("i", self.memory("ticks")[1])[0]

    def test_changes_and_starts_over(self):
        self.wait_until(lambda: self.ticks() > 60)
        window = self.live.window
        self.change("orcs", "constant orc_speed    = 46.0", "constant orc_speed    = 90.0")
        self.wait_for("full speed")
        self.assertIs(self.live.window, window)
        self.wait_until(lambda: self.ticks() > 180)
        self.live.start_again.set()
        self.wait_until(lambda: self.ticks() < 120)
        self.assertIs(self.live.window, window)

    def test_other_c_code_needs_another_window(self):
        self.wait_until(lambda: self.ticks() > 180)
        window = self.live.window
        shutil.copytree(HERE / "packages/raylib", self.game / "packages/raylib")
        self.live.text = None                       # as if a file changed
        self.wait_for("full speed")
        self.assertIs(self.live.window, window)     # it is still the same C
        package = self.game / "packages/raylib"
        (package / "silent.c").write_text((package / "silent.c").read_text() + "\nvoid raylib_nap(int32_t n) { (void)n; }\n")
        text = (package / "raylib.plexi").read_text()
        (package / "raylib.plexi").write_text(text.replace("    def show()", "    def nap(int n)\n    def show()", 1))
        self.change("main", "    screen.draw()\n", "    screen.draw()\n    raylib.nap(1)\n")
        self.wait_for("full speed")
        self.assertIsNot(self.live.window, window)
        self.assertGreater(self.ticks(), 180)       # and the game went on


if __name__ == "__main__":
    unittest.main()
