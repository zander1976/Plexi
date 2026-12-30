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

    def test_same_bits(self):
        with tempfile.TemporaryDirectory() as place:
            main = Path(place) / "main.c"
            main.write_text("""#include "writer.h"
#include <stdio.h>
#include <string.h>
int main(void) { unsigned sum = 0; writer_book_start(); writer_brain_start(); for (int i = 0; i < 4; i++) writer_learn();
#define SEE(name) for (int i = 0; i < writer_brain_##name##_count(); i++) { weight w = writer_brain_##name##_get(i); unsigned u; memcpy(&u, &w.is, 4); sum = (sum ^ u) * 16777619u; }
SEE(letters) SEE(order) SEE(to_ask) SEE(to_have) SEE(to_give) SEE(to_seen) SEE(to_idea) SEE(to_know) SEE(to_say)
printf("%08x\\n", sum); }""")
            said = set()
            for flags in (["-DPLEXI_GPU=0"], ["-DPLEXI_GPU=1"]):
                done = subprocess.run([self.build(Path(place), main, flags)], cwd=HERE / "examples/writer", capture_output=True, text=True)
                self.assertEqual((done.returncode, done.stderr), (0, ""))
                said.add(done.stdout)
        self.assertEqual(len(said), 1, said)


if __name__ == "__main__":
    unittest.main()
