"""./plexi test mpc     examples/mpc: a car that follows a path and never comes in a circle, with control barrier functions and packages/qp"""
import re
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
import selfhost
import vm
from compiler import middle, read_files, understand

EXAMPLE = selfhost.HERE / "examples/mpc"


def number_after(text, words):
    found = re.search(re.escape(words) + r"[^\d-]*(-?[\d.]+)", text)
    return float(found.group(1))


class Mpc(unittest.TestCase):
    def test_it_keeps_out(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "mpc"
            shutil.copytree(EXAMPLE, home, ignore=shutil.ignore_patterns("*.svg"))
            program = play.build_plain(read_files(home), "mpc", home / "built", home)
            said = subprocess.run([program], cwd=home, capture_output=True, text=True, check=True).stdout
            self.assertTrue((home / "path.svg").exists())
        self.assertGreater(number_after(said, "meters along the path"), 42)
        for c in (1, 2, 3):
            self.assertGreater(number_after(said, f"least H of circle {c} (more than 0: never in it)"), 0, said)
        self.assertLess(number_after(said, "where nothing is near: on average"), 0.05, said)
        self.assertLess(number_after(said, "at most"), 0.15, said)
        self.assertLess(number_after(said, "rounds of qp: on average"), 150, said)

    def test_the_plan_knows_the_wheels(self):
        """The plan says the wheels go 1 - e^(-0.1 / 0.2) of the way in a tick. packages/system, with 1 / (0.2 s + 1), says the same"""
        files = {"main": """
use system
memory { got = float }
def start() {
    system.begin()
    system.over(1)
    system.under(car.steer_late)
    system.under(1)
    count k below 100 { system.go(1, 0.001) }
    got = system.answer
}
""", "car": (EXAMPLE / "car.plexi").read_text()} | {name: (selfhost.HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("system", "numbers", "maths", "space")}
        machine = vm.Machine(middle.lower(understand(files)))
        machine.call("start")
        got = struct.unpack("f", struct.pack("I", machine.raw("got")[0] & 0xffffffff))[0]
        self.assertAlmostEqual(got, 0.39346934, delta=1e-5)


if __name__ == "__main__":
    unittest.main()
