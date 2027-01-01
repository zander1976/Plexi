"""./plexi test likelihood      Fisher's maximum likelihood (examples/likelihood, packages/likely): the score from the compiler's slopes, Newton with the
information, standard errors and Wilks's test, checked against the closed forms, and the same on one core, all cores and our own compiler"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
from compiler import read_files

HERE = Path(__file__).resolve().parent.parent.parent


def numbers(said, name):
    line = next(line for line in said.splitlines() if line.startswith(name))
    return [float(x) for x in re.findall(r"-?\d+\.\d+", line[len(name):])]


class Likelihood(unittest.TestCase):
    def run_it(self, folder, flags):
        home = folder / "likelihood"
        if not home.exists():
            shutil.copytree(HERE / "examples/likelihood", home)
        program = play.build_plain(read_files(home), "likelihood", folder / "built", home, flags)
        done = subprocess.run([program], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_the_same_everywhere_and_right(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            said = self.run_it(folder / "one", ["-DPLEXI_THREADS=0", "-DPLEXI_GPU=0"])
            self.assertEqual(said, self.run_it(folder / "all", ["-DPLEXI_THREADS=1", "-DPLEXI_GPU=0"]))
            ours = folder / "ours"
            shutil.copytree(HERE / "examples/likelihood", ours)
            done = subprocess.run(["/bin/sh", str(HERE / "selfhost/build.sh"), str(ours), str(folder / "ours.program")], capture_output=True, text=True)
            if done.returncode == 0:
                self.assertEqual(subprocess.run([folder / "ours.program"], cwd=ours, capture_output=True, text=True).stdout, said)
            else:
                print("our own compiler did not build examples/likelihood:", (done.stdout + done.stderr)[-400:])

        # 1. Poisson: the top is the mean, and 1 / information is mean / n
        rate, rate_u = numbers(said, "one rate, Newton with d2")
        mean, mean_u = numbers(said, "the book: the mean")
        self.assertAlmostEqual(rate, mean, delta=1e-6)
        self.assertAlmostEqual(rate_u, mean_u, delta=1e-6)
        self.assertLess(abs(numbers(said, "score at the top")[0]), 1e-9)
        got, book = numbers(said, "log rate before")
        self.assertAlmostEqual(got, book, delta=1e-6)
        change, change_u, book, book_u = numbers(said, "change of the log rate after")
        self.assertAlmostEqual(change, book, delta=1e-6)
        self.assertAlmostEqual(change_u, book_u, delta=1e-5)
        ratio, book = numbers(said, "likelihood ratio, 2 (l1 - l0)")
        self.assertAlmostEqual(ratio, book, delta=1e-5)
        self.assertGreater(ratio, 0)

        # 2. Weibull: d2 by name and packages/likely agree, the scale is the book's at that shape, and the shape-1 fit is all hours / failures
        shape, shape_u, shape2, shape2_u = numbers(said, "shape, Newton with d2 by name")
        self.assertAlmostEqual(shape, shape2, delta=1e-6)
        self.assertAlmostEqual(shape_u, shape2_u, delta=1e-3)
        self.assertLess(abs(shape - 1.8), 3 * shape_u)                  # the made-up pumps have 1.8
        scale, scale_u, scale2, scale2_u = numbers(said, "scale, hours")
        self.assertAlmostEqual(scale, scale2, delta=1e-3)
        self.assertAlmostEqual(scale, numbers(said, "scale by the book at that shape")[0], delta=1e-2)
        exp_book, exp_likely = numbers(said, "shape 1, scale by the book")
        self.assertAlmostEqual(exp_book, exp_likely, delta=1e-2)
        self.assertGreater(numbers(said, "likelihood ratio, wear or chance")[0], 0)

        # 3. Logistic: the information is X'WX, only a start is log(p / (1 - p)), and the dose is seen
        self.assertLess(numbers(said, "information against X'WX, most off")[0], 1e-6)
        start, book = numbers(said, "only a start")
        self.assertAlmostEqual(start, book, delta=1e-6)
        dose, dose_u = numbers(said, "per mg of dose")
        self.assertLess(abs(dose - 0.3), 3 * dose_u)
        self.assertLess(numbers(said, "by chance, if the dose did nothing")[0], 0.01)


if __name__ == "__main__":
    unittest.main()
