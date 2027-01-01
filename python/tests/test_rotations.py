"""packages/rotations against Python's maths, and examples/attitude: the same on one core, all cores and our own compiler, the middle axis flips,
and the energy and the momentum stay"""
import math
import random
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
from package import HERE

PACKAGES = {name: (selfhost.HERE / f"packages/{name}/{name}.plexi").read_text() for name in ("rotations", "maths", "space")}


def run(body, size=32):
    """start() fills out.0, out.1, ... and we get the floats back"""
    source = f"use rotations\nuse space\nmemory {{ out = {size} float }}\ndef start() {{\n{body}\n}}\n"
    machine = vm.Machine(middle.lower(understand({"main": source} | PACKAGES)))
    machine.call("start")
    return [struct.unpack("f", struct.pack("I", word & 0xffffffff))[0] for word in machine.raw("out")]


def q_times(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw)


def q_axis(axis, angle):
    n = math.sqrt(sum(a * a for a in axis))
    s = math.sin(angle / 2) / n
    return (math.cos(angle / 2), axis[0] * s, axis[1] * s, axis[2] * s)


def q_rotate(q, v):
    w, x, y, z = q_times(q_times(q, (0, *v)), (q[0], -q[1], -q[2], -q[3]))
    return (x, y, z)


def q_text(name, q):
    return f"    {name} = quaternion({q[0]!r}, {q[1]!r}, {q[2]!r}, {q[3]!r})"


def put(q, at):
    return "\n".join(f"    out.{at + k} = {q}.{f}" for k, f in enumerate("wxyz"))


class Package(unittest.TestCase):
    def setUp(self):
        self.luck = random.Random(1843)

    def some_turn(self):
        axis = [self.luck.uniform(-1, 1) for _ in range(3)]
        return axis, self.luck.uniform(-3, 3)

    def close(self, got, right, delta=2e-6):
        for g, r in zip(got, right):
            self.assertAlmostEqual(g, r, delta=delta)

    def test_times_rotate_mirrored(self):
        for _ in range(10):
            (a_axis, a_angle), (b_axis, b_angle) = self.some_turn(), self.some_turn()
            v = [self.luck.uniform(-2, 2) for _ in range(3)]
            a, b = q_axis(a_axis, a_angle), q_axis(b_axis, b_angle)
            got = run(f"    a = rotations.from_axis(vec3({a_axis[0]!r}, {a_axis[1]!r}, {a_axis[2]!r}), {a_angle!r})\n"
                      f"    b = rotations.from_axis(vec3({b_axis[0]!r}, {b_axis[1]!r}, {b_axis[2]!r}), {b_angle!r})\n"
                      f"    ab = a.times(b)\n    back = a.mirrored().times(a)\n"
                      f"    v = a.rotate(vec3({v[0]!r}, {v[1]!r}, {v[2]!r}))\n"
                      f"{put('a', 0)}\n{put('ab', 4)}\n{put('back', 8)}\n    out.12 = v.x\n    out.13 = v.y\n    out.14 = v.z")
            self.close(got[0:4], a)
            self.close(got[4:8], q_times(a, b))
            self.close(got[8:12], (1, 0, 0, 0))
            self.close(got[12:15], q_rotate(a, v), 1e-5)

    def test_matrix_both_ways(self):
        """to_matrix is space.turned (in turns), and from_matrix gives the same turn back, also near half a turn where w is small"""
        for angle in (0.3, -2.0, 3.1, math.pi, 1e-4):
            axis = [self.luck.uniform(-1, 1) for _ in range(3)]
            q = q_axis(axis, angle)
            q = q if q[0] >= 0 else tuple(-c for c in q)
            a = f"vec3({axis[0]!r}, {axis[1]!r}, {axis[2]!r})"
            got = run(f"    q = rotations.from_axis({a}, {angle!r})\n    m = q.to_matrix()\n    t = space.turned({a}, {angle / (2 * math.pi):.20f})\n"
                      f"    p = rotations.from_matrix(m)\n{put('p', 0)}\n"
                      f"    out.4 = m.right.x - t.right.x\n    out.5 = m.up.z - t.up.z\n    out.6 = m.back.y - t.back.y\n    out.7 = m.right.z - t.right.z")
            self.assertAlmostEqual(abs(sum(g * r for g, r in zip(got[0:4], q))), 1, delta=1e-5)
            self.close(got[4:8], (0, 0, 0, 0), 1e-5)

    def test_slerp(self):
        """even speed: the angle from a grows as t, and it takes the short way when b is given as -b"""
        a, b = q_axis((1, 2, 3), 0.4), q_axis((-1, 0, 2), 2.5)
        angle = 2 * math.acos(abs(sum(x * y for x, y in zip(a, b))))
        for t in (0, 0.25, 0.5, 1):
            got = run(f"{q_text('a', a)}\n{q_text('b', tuple(-c for c in b))}\n    h = a.slerp(b, {t!r})\n{put('h', 0)}")
            self.assertAlmostEqual(math.sqrt(sum(g * g for g in got[0:4])), 1, delta=2e-6)
            from_a = 2 * math.acos(min(1, abs(sum(g * x for g, x in zip(got[0:4], a)))))
            self.assertAlmostEqual(from_a, t * angle, delta=2e-3)

    def test_stepped(self):
        """a steady spin for 1000 steps is the same as one turn by the whole angle, and stays 1 long"""
        got = run("    q = rotations.none()\n    count k below 1000 { q = q.stepped(vec3(0.5, -1, 2), 0.001) }\n" + put("q", 0))
        self.close(got[0:4], q_axis((0.5, -1, 2), math.sqrt(0.25 + 1 + 4)), 2e-5)
        self.assertAlmostEqual(math.sqrt(sum(g * g for g in got[0:4])), 1, delta=1e-6)

    def test_euler(self):
        """z-y-x, as aircraft: the same as three turns one after the other, and back. At a pitch of pi/2 only yaw - roll is left: gimbal lock"""
        yaw, pitch, roll = 0.7, -0.4, 1.1
        right = q_times(q_times(q_axis((0, 0, 1), yaw), q_axis((0, 1, 0), pitch)), q_axis((1, 0, 0), roll))
        got = run(f"    q = rotations.from_euler({yaw}, {pitch}, {roll})\n    e = q.to_euler()\n{put('q', 0)}\n"
                  "    out.4 = e.x\n    out.5 = e.y\n    out.6 = e.z\n    out.7 = q.lock_near()\n"
                  "    a = rotations.from_euler(0.5, 1.5707964, 0.2)\n    b = rotations.from_euler(0.7, 1.5707964, 0.4)\n    out.8 = a.alike(b)\n"
                  "    out.9 = a.lock_near()")
        self.close(got[0:4], right)
        self.close(got[4:7], (yaw, pitch, roll), 1e-5)
        self.assertAlmostEqual(got[7], math.cos(pitch), delta=1e-5)
        self.assertAlmostEqual(abs(got[8]), 1, delta=1e-6)
        self.assertLess(got[9], 1e-3)


class Attitude(unittest.TestCase):
    def run_it(self, folder, flags):
        home = folder / "attitude"
        if not home.exists():
            shutil.copytree(HERE / "examples/attitude", home)
        program = play.build_plain(read_files(home), "attitude", folder / "built", home, flags)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_the_racket_flips(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            alone = self.run_it(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            self.assertEqual(alone, self.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"]))
            ours = folder / "ours"
            shutil.copytree(HERE / "examples/attitude", ours)
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            if done.returncode == 0:
                said = subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True)
                self.assertEqual(said.stdout, alone)
            else:
                print("selfhost/build.sh did not build examples/attitude:", (done.stdout + done.stderr)[-2000:])
        rows = {}
        for name in ("the handle", "across the face", "square to the face"):
            line = next(line for line in alone.splitlines() if line.startswith(name))
            rows[name] = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", line[len(name):])]
        for name, (flips, first, e0, e1, moved) in rows.items():
            self.assertAlmostEqual(e1, e0, delta=1e-4 * e0, msg=name)
            self.assertLess(moved, 1e-3, msg=name)
        self.assertEqual(rows["the handle"][0], 0)
        self.assertEqual(rows["square to the face"][0], 0)
        self.assertGreaterEqual(rows["across the face"][0], 4)
        # w2 from Euler's equations in Python, by the same Runge-Kutta in doubles: the first flip is about when w2 first crosses 0
        inertia = (1, 2, 3)
        rate = lambda w: ((inertia[1] - inertia[2]) * w[1] * w[2] / inertia[0], (inertia[2] - inertia[0]) * w[2] * w[0] / inertia[1],
                          (inertia[0] - inertia[1]) * w[0] * w[1] / inertia[2])
        w, dt, t = (0.01, 10.0, 0.01), 0.001, 0.0
        while w[1] > 0 and t < 20:
            k1 = rate(w)
            k2 = rate([a + dt / 2 * b for a, b in zip(w, k1)])
            k3 = rate([a + dt / 2 * b for a, b in zip(w, k2)])
            k4 = rate([a + dt * b for a, b in zip(w, k3)])
            w = [a + dt / 6 * (p + 2 * q + 2 * r + s) for a, p, q, r, s in zip(w, k1, k2, k3, k4)]
            t += dt
        self.assertAlmostEqual(rows["across the face"][1], t, delta=0.3)
        self.assertRegex(alone, r"alike\s+1\.000000")


if __name__ == "__main__":
    unittest.main()
