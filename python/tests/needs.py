"""What a test needs that is not in this project: data to download, a tool, a graphics card. Without it the test skips, or leaves a part out, and
./plexi test says so. Our own files are never looked for like this: when one is gone, its test fails (where.example says which)."""
import sys
import unittest

import where

FIVE = where.example("five")
HAS_DIGITS = (FIVE / "mnist/train-images-idx3").exists()
digits = unittest.skipUnless(HAS_DIGITS, "no digits yet: sh examples/five/get.sh")
said = set()


def left_out(why):
    """A part of a test that did not run, while the rest did"""
    if why not in said:
        said.add(why)
        print(f"\nleft out: {why}", file=sys.stderr, flush=True)
    return False


def gpu():
    """Is there a GPU that Plexi can use without Vulkan?"""
    return sys.platform == "darwin" or left_out("the GPU: only a Mac has host/gpu.m")


def examples(least=78):
    """All our examples that can be built, and never silently a few of them. detector has to make its model.plexi first, of a model to download"""
    found = where.every()
    if len(found) < least:
        raise AssertionError(f"only {len(found)} examples found in {where.EXAMPLES}, and there were {least} or more")
    if not (where.example("detector") / "model.plexi").exists():
        left_out("examples/detector: it has no model.plexi yet (examples/detector/get.sh)")
        found = [path for path in found if path.name != "detector"]
    return found
