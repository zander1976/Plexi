"""./plexi test fuzz     the differential fuzzer (python/fuzz.py): a few fixed programs the same on every quick way, and a difference made small

The ways here are the ones without a GPU and without the slow machine in WebAssembly, so it stays quick. ./plexi fuzz 300 runs more.
"""
import unittest

import fuzz

QUICK = ["py-vm", "py-c1", "py-cores", "own-vm", "own-c1", "own-cores", "wasm"]


class Fuzz(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fuzz.tools()

    def test_the_same_program_from_the_same_seed(self):
        self.assertEqual(fuzz.Maker(7).program().files(), fuzz.Maker(7).program().files())
        self.assertNotEqual(fuzz.Maker(7).program().files(), fuzz.Maker(8).program().files())

    def test_a_few_seeds_are_the_same_everywhere(self):
        ran = 0
        for seed in (1, 2, 3, 5, 8):
            with self.subTest(seed=seed):
                files = fuzz.Maker(seed).program().files()
                found = fuzz.run_all(files, QUICK)
                if isinstance(found, tuple):                  # both compilers refuse it: that is allowed, if both do
                    self.assertTrue(found[1] and found[2], found)
                    continue
                ran += 1
                self.assertFalse(fuzz.differs(found), (fuzz.outcome(found), {w: s for w, (_, s) in found.items() if s}, files["main"]))
        self.assertGreaterEqual(ran, 3)

    def test_a_difference_is_made_small(self):
        """Memory on gpu: numbers closer to 0 than 1.2e-38 are 0, but WebAssembly keeps them (docs/REFERENCE.md). A raw bit pattern shows that,
        so own-vm and wasm differ, and the shrinker must keep that and take away the rest"""
        p = fuzz.Maker(11).program()
        small = fuzz.S("k0 = as_bits(ps.3.a * 1.0e-38 * 0.01)", defines=("k0", "int"))
        p.memory["ps"] = p.memory["ps"].replace(", on gpu", "") + ", on gpu"
        p.body.append(small)
        p.shown.insert(0, fuzz.S("wi(k0)"))
        before = p.files()["main"]
        found = fuzz.run_all(p.files(), ["own-vm", "wasm"])
        self.assertTrue(fuzz.differs(found), found)
        p, tries = fuzz.shrink(p, "own-vm", "wasm", budget=80)
        after = p.files()["main"]
        self.assertLess(len(after.splitlines()), len(before.splitlines()))
        self.assertIn("1.0e-38", after)
        self.assertTrue(fuzz.differs(fuzz.run_all(p.files(), ["own-vm", "wasm"])))


if __name__ == "__main__":
    unittest.main()
