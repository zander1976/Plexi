"""./plexi test see     a model can look inside the slow machine: the order of steps, cores, waits, walks through memory, and what to rethink"""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

import see
from compiler import middle, understand

HERE = Path(__file__).resolve().parent.parent.parent

ORCS = """
layout orc {
    vec3 place
    vec3 speed
    int health
    float heat
}

memory {
    orcs = room for 20000 orc
    left = room for 6000 float
    right = room for 6000 float
    total = float
}

def start() {
    count i below 20000 { add orc(vec3(as_float(i), 0, 0), vec3(1, 0, 0), 100, 0.5) to orcs }
    count i below 6000 { add as_float(i) to left }
    count i below 6000 { add 1.0 to right }
}

def hurt() {
    each orcs as me { health = me.health - 1 }
}

def alone() {
    sum_now = 0.0
    count i below 6000 { sum_now = sum_now + left.i }
    total = sum_now
}

def both() {
    each left as me { me = me * 2 }
    each right as me { me = me + 1 }
    each left as me at i { me = me + right.i }
}
"""


def looked(calls, cores=6, pack=(), tries=True):
    program = middle.lower(understand(ORCS))
    seer = see.Seer(program, {"main": ORCS}, calls, cores=cores, pack=pack)
    seer.run()
    view = seer.view()
    view["rethink"] = seer.rethink(view, tries)
    return view


class See(unittest.TestCase):
    def test_packing_is_tried(self):
        """What packs badly is said, tried without compiling again, and what it did is measured, with the same answer"""
        view = looked([("start", []), ("hurt", [])])
        walk = next(w for w in view["walks"] if w["memory"] == "orcs.health")
        self.assertEqual(walk["usual_step_bytes"], 32)          # 4 bytes of every 32: the rest of an orc comes along for nothing
        self.assertEqual(walk["in_order"], 1.0)
        packing = next(one for one in view["rethink"] if one["what"] == "packing")
        self.assertIn("--pack orcs by field", packing["try"])
        self.assertTrue(packing["tried"]["helped"], packing)
        self.assertTrue(packing["tried"]["same_result"])
        self.assertLess(packing["tried"]["after_ns"], packing["tried"]["before_ns"])
        each = next(e for e in view["eaches"] if e["over"] == "orcs")
        self.assertEqual((each["runs"], each["rows"]), (1, 20000))
        self.assertEqual(json.loads(json.dumps(view))["program"], "hurt")       # one JSON, as a model reads it

    def test_one_core(self):
        """A loop that is not an each runs on one core, and that is what it says to rethink"""
        view = looked([("start", []), ("alone", [])])
        loop = view["loops"][0]
        self.assertEqual(loop["on_one_core"], 1.0)
        self.assertEqual(list(loop["reads"]), ["left"])
        self.assertTrue(any(one["what"] == "one core" for one in view["rethink"]), view["rethink"])
        hurt = looked([("start", []), ("hurt", [])])
        self.assertEqual(next(l for l in hurt["loops"] if l["each"])["on_one_core"], 0.0)
        self.assertGreater(min(hurt["cores"]), 0)               # the rows went to all six

    def test_who_waits_for_whom(self):
        """An each that does not need the one before it is said; one that reads what the one before wrote needs it. The compiler joins the first
        two, so the cores wait once for both (PLAN 21o), and that is said too. The third reads right, so it waits"""
        view = looked([("start", []), ("both", [])], tries=False)
        first, second, third = sorted(view["eaches"], key=lambda e: int(e["at"].split(":")[1]))
        self.assertNotIn("needs_the_one_before_for", first)
        self.assertEqual(second["needs_the_one_before_for"], [])
        self.assertEqual(sorted(third["needs_the_one_before_for"]), ["right"])
        self.assertEqual((first["joined"], second["joined"]), ("the first of 2 that the cores wait for once", "side by side with the ones before"))
        self.assertNotIn("joined", third)
        self.assertFalse(any(one["what"] == "needless wait" for one in view["rethink"]))
        self.assertIn("joined: side by side", see.text(view))

    def test_order(self):
        """The steps as they ran: runs of one line on one core, with the rows of the each"""
        view = looked([("start", []), ("hurt", [])], tries=False)
        runs = view["order"]["runs"]
        self.assertGreater(view["order"]["steps_seen"], 0)
        line = ORCS.splitlines().index("    each orcs as me { health = me.health - 1 }") + 1
        self.assertEqual({r["at"] for r in runs if r["rows"]}, {f"main:{line}"})
        self.assertGreater(len({r["core"] for r in runs}), 1)

    def test_live(self):
        """While it runs, a line of JSON now and then. A model that writes stop stops it"""
        program = middle.lower(understand(ORCS))
        seer = see.Seer(program, {"main": ORCS}, [("start", []), ("hurt", [])])
        lines = []
        self.assertFalse(see.live(seer, 5000, lines.append, read=None))
        told = [json.loads(line) for line in lines]
        self.assertTrue(told[-1]["done"])
        self.assertEqual(told[-1]["steps"], seer.machine.m.total)
        read, write = os.pipe()
        os.write(write, b"stop\n")
        seer = see.Seer(program, {"main": ORCS}, [("start", []), ("hurt", [])])
        lines = []
        with os.fdopen(read) as stdin:
            self.assertTrue(see.live(seer, 5000, lines.append, read=stdin))
        self.assertEqual(len(lines), 1)
        self.assertFalse(json.loads(lines[0])["done"])
        os.close(write)

    def test_from_the_command_line(self):
        done = subprocess.run([sys.executable, str(HERE / "python/see.py"), str(HERE / "examples/learn"), "start()", "net.forget()", "--json", "--no-try"],
                              capture_output=True, text=True, cwd=HERE)
        view = json.loads(done.stdout)
        self.assertEqual(view["program"], "net.forget")
        self.assertEqual(len(view["cores"]), 6)
        self.assertIn("rethink", view)


if __name__ == "__main__":
    unittest.main()
