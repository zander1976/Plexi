"""./plexi test data     packages/data against files written here, in Python, with nothing but struct

The mixed order has to be a real order: every row once in each round, parts that never share a row, the same on every run."""
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files


def run(folder, main):
    (folder / "main.plexi").write_text(main)
    program = play.build_plain(read_files(folder), "it", folder / "built", folder, ["-fsanitize=address,undefined"])
    done = subprocess.run([program], cwd=folder, capture_output=True, text=True)
    return done


def numbers(main, files=None):
    """Runs a program that says numbers with say(x), one on each line"""
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        for name, raw in (files or {}).items():
            (folder / name).write_bytes(raw)
        main = main.replace("def start()", "def go()") + "\ndef start() {\n    go()\n    page.show()\n}\n"
        done = run(folder, "use data\nuse page\n" + main + "\ndef say(float x) {\n    digits = 4\n    when x >= 1000 or x <= -1000 { digits = 0 }\n    page.number(x, digits, 20)\n    page.next()\n}\n")
        if done.returncode != 0 or done.stderr:
            raise AssertionError(done.stdout + done.stderr)
        return [float(line) for line in done.stdout.split()]


def stops(main, files):
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        for name, raw in files.items():
            (folder / name).write_bytes(raw)
        done = run(folder, "use data\n" + main)
        return done.returncode != 0, done.stdout + done.stderr


def npy(descr, shape, raw, version=1, fortran=False):
    shape_text = "(" + ", ".join(str(s) for s in shape) + ("," if len(shape) == 1 else "") + ")"
    head = "{'descr': '%s', 'fortran_order': %s, 'shape': %s, }" % (descr, "True" if fortran else "False", shape_text)
    front = 10 if version == 1 else 12
    head += " " * (-(front + len(head) + 1) % 64) + "\n"
    size = struct.pack("<H", len(head)) if version == 1 else struct.pack("<I", len(head))
    return b"\x93NUMPY" + bytes([version, 0]) + size + head.encode() + raw


LOOK = """memory { all = room for 100000 byte
    floats = room for 1000 float }
def tell() {
    say(as_float(data.kind))
    say(as_float(data.dims))
    say(as_float(data.rows))
    say(as_float(data.row_size))
    say(as_float(data.after))
}
def start() {
"""


class Files(unittest.TestCase):
    def test_what_is_in_a_file(self):
        idx = struct.pack(">BBBBIII", 0, 0, 8, 3, 5, 4, 3) + bytes(range(60))
        floats = struct.pack("<12f", *[k / 4 for k in range(12)])
        ppm = b"P6\n# made here\n4 3\n255\n" + bytes(range(36))
        pgm = b"P5 7 2 255\n" + bytes(14)
        files = {"a.idx": idx, "b.npy": npy("<f4", [3, 4], floats), "c.npy": npy("|u1", [2, 2, 5], bytes(20), version=2),
                 "d.npy": npy("<i4", [6], struct.pack("<6i", *range(6))), "e.ppm": ppm, "f.pgm": pgm}
        main = LOOK
        for name in files:
            main += f'    data.look("{name}")\n    tell()\n'
        main += '    data.look("b.npy")\n    load floats from "b.npy" after data.after otherwise { stop "no" }\n    say(floats.5)\n'
        main += '    data.look("e.ppm")\n    load all from "e.ppm" after data.after otherwise { stop "no" }\n    say(as_float(as_int(all.35)))\n    say(as_float(count(all)))\n}'
        got = numbers(main, files)
        want = [1, 3, 5, 12, 16,
                3, 2, 3, 4, len(files["b.npy"]) - 48,
                1, 3, 2, 10, len(files["c.npy"]) - 20,
                2, 1, 6, 1, len(files["d.npy"]) - 24,
                1, 4, 1, 36, len(ppm) - 36,
                1, 4, 1, 14, len(pgm) - 14,
                1.25, 35, 36]
        self.assertEqual(got, want)

    def test_what_it_cannot_read(self):
        for raw, words in [(npy("<f8", [2], bytes(16)), "float32"), (npy("<f4", [2, 2], bytes(16), fortran=True), "fortran_order"),
                           (struct.pack(">BBBBI", 0, 0, 13, 1, 2) + bytes(8), "highest byte"), (b"hello", "none of them"),
                           (b"P5 2 2 65535\n" + bytes(8), "255")]:
            failed, said = stops('def start() { data.look("x") }', {"x": raw})
            self.assertTrue(failed, said)
            self.assertIn(words, said)

    def test_lines(self):
        text = b'{"a": 1}\r\n\n{"a": 22}\n   \n{"b": 3}'
        main = """memory { words = room for 1000 byte }
def start() {
    load words from "t.jsonl" otherwise { stop "no" }
    data.find_lines(words)
    say(as_float(count(data.lines)))
    in order data.lines as it {
        say(as_float(it.from))
        say(as_float(it.long))
    }
}"""
        got = numbers(main, {"t.jsonl": text})
        want, at = [], 0
        for line in text.split(b"\n"):
            long = len(line) - (1 if line.endswith(b"\r") else 0)
            if long > 0:
                want += [at, long]
            at += len(line) + 1
        self.assertEqual(got, [len(want) // 2] + want)


class Order(unittest.TestCase):
    def test_every_row_once(self):
        sizes = [1, 2, 3, 5, 16, 17, 100, 1000, 4097, 60000]
        main = "def start() {\n"
        for n in sizes:
            main += f"    count i below {n} {{ say(as_float(data.mixed(i, {n}, 7))) }}\n"
        main += "    count i below 1000 { say(as_float(data.mixed(i, 1000, 8))) }\n}"
        got = [int(x) for x in numbers(main)]
        at = 0
        for n in sizes:
            self.assertEqual(sorted(got[at:at + n]), list(range(n)), n)
            at += n
        seven, eight = got[sum(sizes[:7]):sum(sizes[:8])], got[at:]
        self.assertNotEqual(seven, eight)
        self.assertNotEqual(seven, list(range(1000)))
        self.assertLess(sum(1 for a, b in zip(seven, eight) if a == b), 20)       # about 1 of 1000 by chance

    def test_parts_and_rounds(self):
        main = """memory { batch = 50 int }
def start() {
    learn = data.share(1000, 0, 900, 3)
    check = data.share(1000, 900, 100, 3)
    count k below 100 { say(as_float(data.in_order(check, k))) }
    count step below 36 {
        each batch as r at i { r = data.batch_row(learn, step, 50, i) }
        in order batch as r { say(as_float(r)) }
    }
    all = data.everything_of(10)
    count k below 10 { say(as_float(data.in_order(all, k))) }
}"""
        got = [int(x) for x in numbers(main)]
        check, learned, plain = got[:100], got[100:1900], got[1900:]
        self.assertEqual(len(set(check)), 100)
        first, second = learned[:900], learned[900:]
        self.assertEqual(len(set(first)), 900)
        self.assertEqual(set(first), set(second))
        self.assertEqual(set(first) | set(check), set(range(1000)))
        self.assertNotEqual(first, second)
        self.assertEqual(plain, list(range(10)))

    def test_moved_pictures(self):
        wide, high, colors = 5, 4, 2
        raw = bytes((7 * k + 3) % 256 for k in range(2 * wide * high * colors))
        main = f"""memory {{ all = room for 1000 byte }}
def start() {{
    load all from "p" otherwise {{ stop "no" }}
    count k below {wide * high * colors} {{ say(data.moved(all, 1, k, {wide}, {high}, {colors}, 2, -1, true)) }}
    count k below 200 {{ say(as_float(data.jiggle(k, 3, 2, 0))) }}
}}"""
        got = numbers(main, {"p": raw})
        want = []
        for k in range(wide * high * colors):
            c, x, y = k % colors, k // colors % wide, k // colors // wide
            x, y = wide - 1 - x - 2, y + 1
            inside = 0 <= x < wide and 0 <= y < high
            want.append(round(raw[((1 * high + y) * wide + x) * colors + c] / 255, 4) if inside else 0)
        self.assertEqual(got[:len(want)], want)
        moves = got[len(want):]
        self.assertEqual(set(moves), {-2, -1, 0, 1, 2})


    def test_turned_pictures(self):
        """data.turned: 0 degrees and whole moves is what moved gives. Turned, every dot is what four dots around where it was give, by how near they are (bilinear),
        and the turns of data.tilt are the same for the same row and round, and from -most to most"""
        import math
        wide, high, colors = 6, 5, 2
        raw = bytes((11 * k + 5) % 256 for k in range(2 * wide * high * colors))
        n = wide * high * colors
        main = f"""memory {{ all = room for 1000 byte }}
def start() {{
    load all from "p" otherwise {{ stop "no" }}
    count k below {n} {{ say(data.turned(all, 1, k, {wide}, {high}, {colors}, 0, 2, -1) - data.moved(all, 1, k, {wide}, {high}, {colors}, 2, -1, false)) }}
    count k below {n} {{ say(data.turned(all, 1, k, {wide}, {high}, {colors}, 17.5, 1, 0)) }}
    count k below 300 {{ say(data.tilt(k, 4, 10)) }}
    count k below 300 {{ say(data.tilt(k, 4, 10) - data.tilt(k, 4, 10)) }}
}}"""
        got = numbers(main, {"p": raw})
        self.assertEqual(got[:n], [0] * n)

        def dot(x, y, c):
            return raw[((1 * high + y) * wide + x) * colors + c] / 255 if 0 <= x < wide and 0 <= y < high else 0.0
        angle = math.radians(17.5)
        for k in range(n):
            c, px, py = k % colors, k // colors % wide, k // colors // wide
            u, v = px - 1 - (wide - 1) / 2, py - (high - 1) / 2
            x = math.cos(angle) * u - math.sin(angle) * v + (wide - 1) / 2
            y = math.sin(angle) * u + math.cos(angle) * v + (high - 1) / 2
            left, top = math.floor(x), math.floor(y)
            fx, fy = x - left, y - top
            near = dot(left, top, c) * (1 - fx) * (1 - fy) + dot(left + 1, top, c) * fx * (1 - fy) + dot(left, top + 1, c) * (1 - fx) * fy + dot(left + 1, top + 1, c) * fx * fy
            self.assertAlmostEqual(got[n + k], near, delta=2e-4)
        tilts = got[2 * n:2 * n + 300]
        self.assertTrue(all(-10 <= t <= 10 for t in tilts))
        self.assertGreater(max(tilts), 8)
        self.assertLess(min(tilts), -8)
        self.assertEqual(got[2 * n + 300:], [0] * 300)


class Digits(unittest.TestCase):
    HERE = Path(__file__).resolve().parent.parent.parent / "examples/digits"

    @unittest.skipUnless((HERE.parent / "five/mnist/train-images-idx3").exists(), "no digits yet: sh examples/five/get.sh")
    def test_it_learns(self):
        """examples/digits: three rounds, and more than 93 of 100 digits that it never saw"""
        with tempfile.TemporaryDirectory() as folder:
            program = play.build_plain(read_files(self.HERE), "digits", Path(folder), self.HERE, [])
            done = subprocess.run([program], cwd=self.HERE, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        last = done.stdout.strip().splitlines()[-1]
        self.assertIn("right of 10,000", last)
        self.assertGreater(int(last.split()[-1]), 9300)


class Ticks(unittest.TestCase):
    def test_in_time_or_late(self):
        """page.tick, look and tock: a tick with all the time in the world ends in time, and one that may take less than nothing is late at once"""
        main = """def start() {
            page.tick(1000000000)
            page.look()
            say(as_float(page.tick_left))
            page.tock()
            when page.in_time() { say(1) }
            page.tick(-1)
            page.look()
            when not page.in_time() { say(2) }
            page.tock()
            say(as_float(page.ticks))
            say(as_float(page.ticks_late))
            when page.tick_worst >= page.tick_took and page.tick_took >= 0 { say(3) }
        }"""
        got = numbers(main)
        self.assertGreater(got[0], 999000000)
        self.assertEqual(got[1:], [1, 2, 2, 1, 3])


class Pieces(unittest.TestCase):
    HERE = Path(__file__).resolve().parent.parent.parent / "examples/pieces"

    @unittest.skipUnless((HERE.parent / "five/mnist/train-images-idx3").exists(), "no digits yet: sh examples/five/get.sh")
    def test_the_same_as_all_at_once(self):
        """examples/pieces, one round: room for 1,000 pictures and the next 1,000 on their way, the same read only when they are needed (-DPLEXI_AHEAD=0),
        and all 60,000 at once. The same answers, and all weights added up the same to the last digit"""
        said = {}
        for way, flags, piece in (("meanwhile", [], 1000), ("when needed", ["-DPLEXI_AHEAD=0"], 1000), ("at once", [], 60000)):
            with tempfile.TemporaryDirectory() as folder:
                files = read_files(self.HERE)
                files["main"] = files["main"].replace("constant rounds   = 3", "constant rounds   = 1").replace("constant piece    = 1000", f"constant piece    = {piece}").replace("room for 784000 byte", f"room for {piece * 784} byte")
                program = play.build_plain(files, "pieces", Path(folder), self.HERE, flags)
                done = subprocess.run([program], cwd=self.HERE, capture_output=True, text=True)
            self.assertEqual((done.returncode, done.stderr), (0, ""), done.stdout)
            lines = done.stdout.strip().splitlines()
            said[way] = [lines[0].split(":")[-1], lines[1], lines[-1]]
            self.assertIn("right of 10,000", lines[1])
            self.assertGreater(int(lines[1].split()[-1]), 9000)
        self.assertEqual(said["meanwhile"], said["when needed"])
        self.assertEqual(said["meanwhile"], said["at once"])


class Tune(unittest.TestCase):
    HERE = Path(__file__).resolve().parent.parent.parent / "examples/tune"

    @unittest.skipUnless((HERE.parent / "five/mnist/train-images-idx3").exists(), "no digits yet: sh examples/five/get.sh")
    def test_only_thin_tables_learn(self):
        """examples/tune (LoRA): learned upright, then only a and b learn the turned digits. The network keeps every bit, the change knows most
        turned digits, and without it the network answers as before"""
        with tempfile.TemporaryDirectory() as folder:
            program = play.build_plain(read_files(self.HERE), "tune", Path(folder), self.HERE, [])
            done = subprocess.run([program], cwd=self.HERE, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        said = {line.split(":")[0]: float(line.split()[-2 if line.endswith(" ms") else -1]) for line in done.stdout.splitlines() if ":" in line}
        self.assertGreater(said["right of 10,000 upright, before"], 9300)
        self.assertLess(said["right of 10,000 turned, before"], 3000)
        self.assertGreater(said["right of 10,000 turned, with the change"], 8500)
        self.assertEqual(said["numbers of the network that changed"], 0)
        self.assertEqual(said["right of 10,000 upright, without the change"], said["right of 10,000 upright, before"])
        self.assertEqual(said["right of 10,000 turned, without the change"], said["right of 10,000 turned, before"])
        self.assertGreater(said["right of 10,000 turned, all learned"], 9000)
        self.assertLess(said["numbers that learn, thin"] * 10, said["numbers that learn, all"])
        self.assertTrue((self.HERE / "tuned.svg").read_text().startswith("<svg"))


class Assignment(unittest.TestCase):
    HERE = Path(__file__).resolve().parent.parent.parent / "examples/assignment"

    @unittest.skipUnless((HERE.parent / "five/mnist/train-images-idx3").exists(), "no digits yet: sh examples/five/get.sh")
    def test_a_short_run(self):
        """examples/assignment, short (any word behind it): a conv net with pooling learns 3 rounds of 40 batches of moved and turned digits, checks itself
        after each, and the report has every digit, the averages, and four charts"""
        with tempfile.TemporaryDirectory() as folder:
            program = play.build_plain(read_files(self.HERE), "assignment", Path(folder), self.HERE, [])
            done = subprocess.run([program, "quick"], cwd=self.HERE, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        lines = done.stdout.splitlines()
        rounds = [line.split() for line in lines if len(line.split()) >= 7 and line.split()[0].isdigit()]
        self.assertEqual([int(r[0]) for r in rounds], [1, 2, 3])
        self.assertLess(float(rounds[-1][1]), float(rounds[0][1]))                   # the loss went down
        self.assertGreater(float(rounds[-1][4]), 0.85)                               # right of 1,000 to check
        kinds = [line.split() for line in lines if len(line.split()) == 5 and line.split()[0].isdigit() and len(line.split()[0]) == 1]
        self.assertEqual([int(k[0]) for k in kinds], list(range(10)))
        self.assertEqual(sum(int(k[4]) for k in kinds), 2000)
        for k in kinds:
            p, r, f1 = (float(x) for x in k[1:4])
            self.assertAlmostEqual(f1, 2 * p * r / (p + r) if p + r else 0, delta=0.0015)
        test = float(next(line for line in lines if line.startswith("right ")).split()[1])
        self.assertGreater(test, 0.85)
        self.assertTrue(any("seconds a round:" in line for line in lines[-3:]), lines[-3:])
        self.assertTrue(any("weights hash" in line for line in lines[-3:]), lines[-3:])       # page.hash_line: the bits of all weights
        for name in ("loss", "right", "confusion", "digits"):
            self.assertTrue((self.HERE / f"{name}.svg").read_text().startswith("<svg"), name)


if __name__ == "__main__":
    unittest.main()
