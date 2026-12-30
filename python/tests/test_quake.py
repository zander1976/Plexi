"""./plexi test quake     walk about in a real level: never in a wall, and the same picture on one core, all cores and the GPU.

It needs the levels: sh examples/quake/get.sh. Without them there is nothing to test, and it says so."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from compiler import read_files
from play import HERE, build

QUAKE = HERE / "examples/quake"
ROAMS = """def listen() {
    now = main.ticks / 40
    wants = vec3(1, 0, 0)
    turning = (luck(now, 5) - 0.5) * 3
    tilting = (luck(now, 7) - 0.5)
    when luck(now, 6) > 0.7 { wants.z = 1 }
}

"""
COUNTS = """def update(float dt) {
    frames = frames + 1
    when rest(frames, LONG) == 0 {
        which = rest(which + 1, count(levels) / 8)
        go_to(which)
    }
    when not walk.is_free(walk.place) or walk.place.z < -5000 { wrong = wrong + 1 }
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
        self.change("main", "    sight.draw(as_float(ticks) * step)\n", "")
        self.assertEqual(self.run_it("walks", 40000)[0], "0")

    def test_every_way_the_same(self):
        self.roam(20)
        ways = {"cores": ["-DPLEXI_GPU=0"], "one_core": ["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"], "careful": ["-DPLEXI_GPU=0", "-fsanitize=address,undefined"]}
        if sys.platform == "darwin":
            ways["graphics"] = ["-DPLEXI_GPU=1"]
        found = {way: self.run_it(way, 180, *flags) for way, flags in ways.items()}
        self.assertEqual(set(found.values()), {found["cores"]}, found)


if __name__ == "__main__":
    unittest.main()
