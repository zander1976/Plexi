"""How does a computer really work? Guess first, and then your own computer gives the answer.

    ./plexi lessons              all lessons, and how much faster the better way was here
    ./plexi lessons 3            one lesson: read, guess, measure, and why

Each lesson is one page in lessons/. It has two ways in C to get the same answer, and what that means in plexi. The code on the page is what runs.
"""
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
FLAGS = ["-std=gnu11", "-O2", "-ffp-contract=off", "-pthread"]
FRAME = """
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static uint64_t dice_ = 88172645463325252u;
static __attribute__((unused)) int dice(int most)
{
    dice_ ^= dice_ << 13, dice_ ^= dice_ >> 7, dice_ ^= dice_ << 17;
    return (int)(dice_ %% (unsigned)most);
}
%(setup)s
static __attribute__((noinline)) double way_a(void) { %(a)s }
static __attribute__((noinline)) double way_b(void) { %(b)s }

static double now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC_RAW, &t);         /* on a Mac the one without RAW only counts whole microseconds */
    return (double)t.tv_sec * 1e9 + (double)t.tv_nsec;
}

int main(void)
{
    double (*const ways[])(void) = {way_a, way_b};
    double best[2] = {1e30, 1e30}, answer[2] = {0};
    prepare();
    for (int run = 0; run < 15; run++) {
        for (int i = 0; i < 2; i++) {
            double start = now(), said = ways[i]();         /* the best of all runs, because the rest of the computer is busy too */
            double took = now() - start;
            best[i] = took < best[i] ? took : best[i];
            answer[i] = said;
        }
    }
    printf("%%.4f %%.4f %%.9g %%.9g\\n", best[0] / ITEMS, best[1] / ITEMS, answer[0], answer[1]);
    return 0;
}
"""


@dataclass
class Lesson:
    number: int
    title: str
    question: str       # up to the first code
    code: dict          # setup, a, b and plexi
    why: str            # all after the code, as it is on the page


def lesson(path):
    text = path.read_text()
    code = {name: body.strip("\n") for name, body in re.findall(r"```(?:c )?(\w+)\n(.*?)```", text, re.S)}
    first, _, rest = text.partition("```c setup")
    title, _, question = first.strip().partition("\n")
    return Lesson(int(path.name.split("_")[0]), title.lstrip("# ").partition(" ")[2], question.strip(), code, "## Why" + rest.partition("## Why")[2])


def lessons():
    return [lesson(path) for path in sorted((HERE / "lessons").glob("*.md"))]


def measure(one):
    """(nanoseconds for one item in a, in b, answer of a, of b)"""
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "lesson.c"
        source.write_text(FRAME % one.code)
        subprocess.run(["cc", *FLAGS, "-Wall", "-Wextra", "-Werror", str(source), "-o", folder + "/lesson"], check=True)
        return tuple(map(float, subprocess.run([folder + "/lesson"], check=True, capture_output=True, text=True).stdout.split()))


def verdict(a, b):
    better, times = ("a", b / a) if a < b else ("b", a / b)
    return (None, "There is almost no difference here.") if times < 1.1 else (better, f"{better} is {times:.1f} times faster.")


def tell(one):
    print(f"{one.number}. {one.title}\n\n{one.question}\n")
    for name in ("setup", "a", "b"):
        print({"setup": "What both use:"}.get(name, f"{name}:") + "\n")
        print("\n".join("    " + line for line in one.code[name].splitlines()) + "\n")
    guess = ""
    if sys.stdin.isatty():
        guess = input("Which one is faster, a or b? And how many times? ").strip().lower()[:1]
        print()
    a, b, answer_a, answer_b = measure(one)
    better, words = verdict(a, b)
    print(f"On this computer: a takes {a:.2f} ns for each item, b takes {b:.2f} ns. {words}")
    if answer_a != answer_b:
        print(f"The answers are {answer_a:.9g} and {answer_b:.9g}.")
    if guess in ("a", "b") and better:
        print("You were right." if guess == better else "It surprises most people. That is what makes it worth knowing.")
    print("\n" + one.why.strip())


def main():
    everything = lessons()
    if len(sys.argv) == 1:
        for one in everything:
            print(f"{one.number}. {one.title:<76}{verdict(*measure(one)[:2])[1]}", flush=True)
        print("\n./plexi lessons 1 begins with the first one.")
        return 0
    found = [one for one in everything if sys.argv[1:] == [str(one.number)]]
    if not found:
        print(__doc__)
        return 2
    tell(found[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
