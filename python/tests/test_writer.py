"""./plexi test writer     the language model: is the blame right, does it learn, and does the GPU give the same bits as the cores? Needs a Mac."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from compiler import emit, read_files, understand
from play import FLAGS, GPU

HERE = Path(__file__).resolve().parent.parent.parent


@unittest.skipUnless(sys.platform == "darwin", "it takes far too long without a GPU")
class Writer(unittest.TestCase):
    def build(self, folder, main, flags):
        header, code = emit(understand(read_files(HERE / "examples/writer")), "writer")
        (folder / "writer.h").write_text(header)
        (folder / "writer.c").write_text(code)
        subprocess.run(["cc", *FLAGS, "-O3", "-mcpu=native", "-w", *GPU, *flags, f"-I{folder}", str(folder / "writer.c"), str(main), "-Wl,-undefined,dynamic_lookup", "-o", str(folder / "run")], check=True)
        return folder / "run"

    def test_blame_and_learning(self):
        with tempfile.TemporaryDirectory() as place:
            program = self.build(Path(place), HERE / "bench/watch_writer.c", ["-DPLEXI_GPU=1"])
            done = subprocess.run([program, "600", "check"], cwd=HERE / "examples/writer", capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(done.stderr, "")
        unseen = float(re.findall(r"never saw ([\d.]+)", done.stdout)[-1])
        self.assertLess(unseen, 1.6)            # it begins with 4.56

    def test_keep_take_and_tune(self):
        """Learn, keep it in a file, take it in a new run (the same surprise), and learn the tutorial on top."""
        import json, shutil, struct
        with tempfile.TemporaryDirectory() as place:
            place = Path(place)
            for name in ("text.txt", "tune.txt"):
                shutil.copy(HERE / "examples/writer" / name, place / name)
            program = self.build(place, HERE / "bench/tune_writer.c", ["-DPLEXI_GPU=1"])
            first = subprocess.run([program, "learn", "300"], cwd=place, capture_output=True, text=True)
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            data = (place / "brain.safetensors").read_bytes()
            size, = struct.unpack("<Q", data[:8])
            tables = json.loads(data[8:8 + size])
            self.assertEqual(tables["letters"]["dtype"], "F32")
            self.assertEqual(len(tables), 9)
            self.assertEqual(8 + size + max(t["data_offsets"][1] for t in tables.values()), len(data))
            second = subprocess.run([program, "tune", "200"], cwd=place, capture_output=True, text=True)
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        surprise = lambda out, when: [float(x) for x in re.search(when + r" +programs ([\d.]+) +tutorial ([\d.]+)", out).groups()]
        learned = surprise(first.stdout, "after the programs")
        self.assertEqual(surprise(second.stdout, "taken from the file"), learned)
        tuned = surprise(second.stdout, "after the tutorial")
        self.assertLess(tuned[1], learned[1] - 0.1)         # the tutorial is less of a surprise
        self.assertLess(tuned[0], learned[0] + 0.2)         # and it did not forget the programs

    def test_same_bits(self):
        with tempfile.TemporaryDirectory() as place:
            main = Path(place) / "main.c"
            main.write_text("""#include "writer.h"
#include <stdio.h>
#include <string.h>
int main(void) { unsigned long long sum = 14695981039346656037ull; writer_book_start(); writer_brain_start(); for (int i = 0; i < 4; i++) writer_learn();
#define SEE(name) for (int i = 0; i < writer_brain_##name##_count(); i++) { weight w = writer_brain_##name##_get(i); unsigned u; memcpy(&u, &w.is, 4); sum = (sum ^ u) * 1099511628211ull; }
SEE(letters) SEE(order) SEE(to_ask) SEE(to_have) SEE(to_give) SEE(to_seen) SEE(to_idea) SEE(to_know) SEE(to_say)
printf("%016llx\\n", sum); }""")
            said = set()
            for flags in (["-DPLEXI_GPU=0"], ["-DPLEXI_GPU=1"]):
                done = subprocess.run([self.build(Path(place), main, flags)], cwd=HERE / "examples/writer", capture_output=True, text=True)
                self.assertEqual((done.returncode, done.stderr), (0, ""))
                said.add(done.stdout)
        self.assertEqual(len(said), 1, said)


if __name__ == "__main__":
    unittest.main()
