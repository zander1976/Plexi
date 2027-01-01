"""./plexi test mend     examples/mend: a Kalman filter that a small net mends. The filter and both nets against the same in Python, the mix learns, and
one core and all cores give the same bits"""
import math
import os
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

EXAMPLE = selfhost.HERE / "examples/mend"

ASK = """
memory {
    w     = 170 float
    gps   = 200 float
    push  = 200 float
    truth = 200 float
    got   = 700 float             // x and y at each step: plain, mended, knowing, the net alone. Then the mean squares
}

def start() {
    track.make(0, 1, 0.02, 2.0, 5, false)
    count j below 170 { w.j = 0.4 * (luck(chance.stream(9, j), 0) - 0.5) }
    count t below 100 {
        count a below 2 {
            gps.(t * 2 + a) = track.gps.0.t.a
            push.(t * 2 + a) = track.push.0.t.a
            truth.(t * 2 + a) = track.truth.0.t.a
        }
    }
    count k below 40 {
        t = k + 2
        got.(k * 8) = track.follow(w, 0, t, 1.44, track.plain, 1)
        got.(k * 8 + 1) = track.follow(w, 0, t, 1.44, track.plain, 2)
        got.(k * 8 + 2) = track.follow(w, 0, t, 0.09, track.mended, 1)
        got.(k * 8 + 3) = track.follow(w, 0, t, 0.09, track.mended, 2)
        got.(k * 8 + 4) = track.follow(w, 0, t, 0.09, track.knowing, 1)
        got.(k * 8 + 5) = track.follow(w, 0, t, 0.09, track.knowing, 2)
        got.(k * 8 + 6) = track.guess(w, 0, t, 1)
        got.(k * 8 + 7) = track.guess(w, 0, t, 2)
    }
    got.320 = track.follow(w, 0, 100, 1.44, track.plain, 0)
    got.321 = track.follow(w, 0, 100, 0.09, track.mended, 0)
    got.322 = track.guess(w, 0, 100, 0)
    got.323 = track.heard_off(0)
}
"""

TICK, HEARD = 0.1, 4.0


def soft(x):
    return x / (1 + abs(x))


def follow(w, gps, push, truth, drag, upto, q, kind):
    """track.follow, as a book writes it, in doubles: the place it thinks at upto - 1, and the mean square"""
    x, y, vx, vy = gps[0][0], gps[0][1], 0.0, 0.0
    a, b, d = HEARD, 0.0, 100.0
    seen = [0.0, 0.0]
    if kind == 1:
        q = q * (1 + w[58]) ** 2
    off = 0.0
    for t in range(1, upto):
        ax, ay = push[t - 1]
        if kind == 1:
            cells = [soft(w[h * 5] * vx / 10 + w[h * 5 + 1] * vy / 10 + w[h * 5 + 2] * seen[0] / 2 + w[h * 5 + 3] * seen[1] / 2 + w[h * 5 + 4]) for h in range(8)]
            ax += w[56] + sum(w[40 + h] * c for h, c in enumerate(cells))
            ay += w[57] + sum(w[48 + h] * c for h, c in enumerate(cells))
        if kind == 2:
            size = math.hypot(vx, vy)
            ax, ay = ax - drag * size * vx, ay - drag * size * vy
        x, y = x + TICK * vx + TICK * TICK / 2 * ax, y + TICK * vy + TICK * TICK / 2 * ay
        vx, vy = vx + TICK * ax, vy + TICK * ay
        a, b, d = a + 2 * TICK * b + TICK ** 2 * d + q * TICK ** 4 / 4, b + TICK * d + q * TICK ** 3 / 2, d + q * TICK ** 2
        gain_place, gain_speed = a / (a + HEARD), b / (a + HEARD)
        seen = [gps[t][0] - x, gps[t][1] - y]
        x, y = x + gain_place * seen[0], y + gain_place * seen[1]
        vx, vy = vx + gain_speed * seen[0], vy + gain_speed * seen[1]
        a, b, d = (1 - gain_place) * a, (1 - gain_place) * b, d - gain_speed * b
        off += (x - truth[t][0]) ** 2 + (y - truth[t][1]) ** 2
    return x, y, off / (2 * (upto - 1))


def guess_at(w, gps, t):
    more = [w[168], w[169]]
    for h in range(8):
        total = w[h * 19 + 18]
        for j in range(9):
            then = max(t - j - 1, 0)
            total += w[h * 19 + j] * (gps[then][0] - gps[t][0]) / 5 + w[h * 19 + 9 + j] * (gps[then][1] - gps[t][1]) / 5
        more[0] += w[152 + h] * soft(total)
        more[1] += w[160 + h] * soft(total)
    return gps[t][0] + 2 * more[0], gps[t][1] + 2 * more[1]


def floats(machine, name):
    return [struct.unpack("f", struct.pack("I", bits & 0xffffffff))[0] for bits in machine.raw(name)]


def small(flags=()):
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder) / "mend"
        shutil.copytree(EXAMPLE, home, ignore=shutil.ignore_patterns("*.svg"))
        program = play.build_plain(read_files(home), "mend", home / "built", home, [*flags])
        said = subprocess.run([program, "small"], cwd=home, capture_output=True, text=True, check=True).stdout
        assert (home / "mend.svg").exists() and (home / "path.svg").exists()
        return said


def number_after(text, words):
    return float(re.search(re.escape(words) + r" +(-?[\d.]+)", text).group(1))


class Mend(unittest.TestCase):
    def test_the_filters_are_the_book(self):
        """The plain, mended and knowing filter and the net alone, with made-up weights, say what the same in Python says, step by step"""
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "ask"
            home.mkdir()
            (home / "main.plexi").write_text(ASK)
            shutil.copy(EXAMPLE / "track.plexi", home)
            machine = vm.Machine(middle.lower(understand(read_files(home))))
            machine.call("start")
            w, got = floats(machine, "w"), floats(machine, "got")
            pairs = lambda name: [tuple(floats(machine, name)[t * 2:t * 2 + 2]) for t in range(100)]
            gps, push, truth = pairs("gps"), pairs("push"), pairs("truth")
        self.assertGreater(max(abs(p) for p, _ in push), 0.5)
        for k in range(40):
            upto = k + 2
            for kind, q, at in ((0, 1.44, 0), (1, 0.09, 2), (2, 0.09, 4)):
                x, y, _ = follow(w, gps, push, truth, 0.02, upto, q, kind)
                self.assertAlmostEqual(got[k * 8 + at], x, delta=1e-3 * (1 + abs(x)), msg=(k, kind))
                self.assertAlmostEqual(got[k * 8 + at + 1], y, delta=1e-3 * (1 + abs(y)), msg=(k, kind))
            x, y = guess_at(w, gps, upto - 1)
            self.assertAlmostEqual(got[k * 8 + 6], x, delta=1e-3 * (1 + abs(x)))
            self.assertAlmostEqual(got[k * 8 + 7], y, delta=1e-3 * (1 + abs(y)))
        self.assertAlmostEqual(got[320], follow(w, gps, push, truth, 0.02, 100, 1.44, 0)[2], delta=1e-3)
        self.assertAlmostEqual(got[321], follow(w, gps, push, truth, 0.02, 100, 0.09, 1)[2], delta=1e-3)
        guessed = sum((g - r) ** 2 for t in range(1, 100) for g, r in zip(guess_at(w, gps, t), truth[t])) / 198
        self.assertAlmostEqual(got[322], guessed, delta=1e-3 * (1 + guessed))
        heard = sum((g - r) ** 2 for t in range(1, 100) for g, r in zip(gps[t], truth[t])) / 198
        self.assertAlmostEqual(got[323], heard, delta=1e-4 * (1 + heard))
        self.assertAlmostEqual(heard, 4, delta=1.5)             # the GPS is 2 m off, in x and in y

    def test_the_mix_learns_the_same_everywhere(self):
        """30 steps of Adam on 8 runs: the mix is already better than the filter with the q of the model and than the GPS, and one core and all cores
        give the same weights, to the last bit"""
        alone = small(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=0"])
        self.assertEqual(alone, small(["-DPLEXI_GPU=0", "-DPLEXI_THREADS=1"]))
        self.assertIn("all weights, folded: ", alone)
        mix = number_after(alone, "the mix")
        self.assertLess(mix, number_after(alone, "the Kalman filter, q of the model"), alone)
        self.assertLess(mix, number_after(alone, "the GPS alone"), alone)
        self.assertLess(number_after(alone, "Kalman knowing the drag"), number_after(alone, "the Kalman filter, q tuned"), alone)

    def test_our_own_compiler_says_the_same(self):
        """selfhost/build.sh alone builds it, and it learns the same weights, to the last bit, and says the same"""
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "mend"
            shutil.copytree(EXAMPLE, home, ignore=shutil.ignore_patterns("*.svg"))
            done = subprocess.run(["/bin/sh", str(selfhost.HERE / "selfhost/build.sh"), str(home), str(home / "ours")], capture_output=True, text=True,
                                  env={**os.environ, "PLEXI_SILENT": "1"})
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            said = subprocess.run([home / "ours", "small"], cwd=home, capture_output=True, text=True, check=True).stdout
        self.assertEqual(said, small())


if __name__ == "__main__":
    unittest.main()
