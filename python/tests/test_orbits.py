"""./plexi test orbits     examples/orbits: Hamilton's energy, RK4 against leapfrog and Yoshida over 10,000 rounds, the same on one core, all cores and our own compiler.
And what it says is right: the symplectic steps do not drift, they keep q × p and the momentum (Noether), and RK4 leaks"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent
NUMBER = r"-?\d\.\de[-+]\d\d|0"


class Orbits(unittest.TestCase):
    def run_it(self, folder, flags):
        home = folder / "orbits"
        if not home.exists():
            shutil.copytree(HERE / "examples/orbits", home)
        program = play.build_plain(read_files(home), "orbits", folder / "built", home, flags)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout, (home / "motion.svg").read_bytes()

    def rows(self, said):
        """{(table, way): [numbers]}, table 0 the planet, 1 the Sun and its planets"""
        out, table = {}, -1
        for line in said.splitlines():
            if line.startswith(("One planet", "The Sun")):
                table += 1
            found = re.match(r"(RK4|leapfrog|Yoshida)\s+(\d+)((?:\s+(?:%s))+)\s*$" % NUMBER, line)
            if found:
                out[table, found.group(1)] = [int(found.group(2))] + [float(x) for x in found.group(3).split()]
        return out

    def test_the_same_everywhere_and_right(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            alone = self.run_it(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            self.assertEqual(alone, self.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"]))
            ours = folder / "ours"
            shutil.copytree(HERE / "examples/orbits", ours)
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            said = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
            self.assertEqual((said.stdout, (ours / "motion.svg").read_bytes()), alone)
        said, picture = alone
        rows = self.rows(said)
        self.assertEqual(len(rows), 6, said)
        for table in (0, 1):
            rk4, leap, yoshida = rows[table, "RK4"], rows[table, "leapfrog"], rows[table, "Yoshida"]
            _, early, worst, end, turning = rk4[:5]
            self.assertGreater(worst, 20 * early)                   # RK4 drifts: 100 times the rounds, far more off
            for way in (leap, yoshida):
                self.assertLess(way[2], 3 * way[1] + 1e-14)         # symplectic: no worse after 10,000 rounds than after 100
                self.assertLess(way[4], 1e-10)                      # q × p kept to rounding
                self.assertGreater(turning, 100 * way[4])
            self.assertLess(yoshida[2], leap[2])                    # four right powers of dt beat two
            self.assertLess(yoshida[2], worst)
        for way in ("RK4", "leapfrog", "Yoshida"):
            self.assertLess(rows[1, way][5], 1e-10)                 # every one keeps a sum: the momentum
        # motion.plexi: 40,000 big steps in floats. By tries the planet loses most of its energy, by leaps nobody does
        off = {name: (float(tries), float(leaps)) for name, tries, leaps in re.findall(r"^(springs|pendulums|the planet)\s+(-?[\d.]+) %\s+(-?[\d.]+) %$", said, re.M)}
        self.assertEqual(len(off), 3, said)
        self.assertLess(off["the planet"][0], -70)
        for name, (tries, leaps) in off.items():
            self.assertLess(abs(leaps), 2, name)
        self.assertEqual(picture.count(b"<polyline") or picture.count(b"<path"), 2)


if __name__ == "__main__":
    unittest.main()
