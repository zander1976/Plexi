"""One file of tests, for ./plexi test: python3 python/testing.py python/tests/test_cli.py [more words]. It runs as it always did, and at the end it says what was skipped, and why."""
import atexit
import runpy
import sys
import unittest
from collections import Counter
from pathlib import Path

skipped = Counter()
add_skip = unittest.TestResult.addSkip


def note(self, test, reason):
    skipped[" ".join(str(reason).split())] += 1
    add_skip(self, test, reason)


@atexit.register
def say():
    for reason, n in skipped.items():
        print(f"skipped: {n} {reason}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    unittest.TestResult.addSkip = note
    sys.argv = sys.argv[1:]
    sys.path.insert(0, str(Path(sys.argv[0]).resolve().parent))
    runpy.run_path(sys.argv[0], run_name="__main__")
