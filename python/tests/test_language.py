"""./plexi test language     the rules: right answers in both packings, and clear errors"""
import math
import os
import random
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import play
import vm
from compiler import CompileError, compile_text, emit, middle, understand

BASE = """
layout inner { float x
 int n }
layout thing {
    vec3  place
    inner inside
    int   health
}
memory {
    things = 5 thing, packed by PACKING
    others = 5 thing
    value  = 10 int(7)
    one    = thing, packed by PACKING
    few    = room for 2 thing, packed by PACKING
    letters = room for 4 byte
}
constant seven = 7
"""


def run(code, main, packing):
    header, source = compile_text(BASE.replace("PACKING", packing) + code, "t")
    with tempfile.TemporaryDirectory() as folder:
        return build_and_run(Path(folder), header, source, main)


def build_and_run(folder, header, source, main):
    (folder / "t.h").write_text(header)
    (folder / "t.c").write_text(source)
    (folder / "main.c").write_text('#include "t.h"\n#include <stdio.h>\nint main(void)\n{\n'
                                   + main + "\nreturn 0;\n}\n")
    subprocess.run(["gcc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-pthread", "-Wall", "-Wextra", "-Werror",
                    "-fsanitize=address,undefined", f"-I{folder}", str(folder / "t.c"),
                    str(folder / "main.c"), "-o", str(folder / "run")], check=True)
    return subprocess.run([folder / "run"], capture_output=True, text=True)


MATRIX = """
layout body { mat4 pose
 vec4 paint
 int number }
memory {
    bodies = 3 body, packed by PACKING
    poses  = 2 mat4, packed by PACKING
    camera = mat4, packed by PACKING
}
def fill() {
    camera = mat4(vec3(1, 2, 3), vec3(4, 5, 6), vec3(7, 8, 9), vec3(10, 11, 12))
    poses.1 = mat4(vec4(2, 0, 0, 5), vec4(0, 3, 0, 6), vec4(0, 0, 4, 7), vec4(1, 2, 3, 8))
    bodies.pose = camera
}
"""


# A matrix in one line, for both compilers
MATRICES_MOON = """memory { m = 2 by 2 double
    fits = 1 by 2 double }
def begin() { m = [0, 1; 5, 6] }
"""
MATRICES = """use moon
constant half = 0.5
memory {
    A = 2 by 2 double
    B = 2 by 1 double
    w = 2 by 3 float
    k = 2 by 2 int
    out = room for 4000 byte
}
def say(double x) { add "${as_float(x), 4} " to out }
def drop(float x, float at) -> float = x * x * at
def both(table double p) -> double { return p.0.0 * p.1.1 - p.0.1 * p.1.0 }
def cost(table float p, float x) -> float { return p.0.0 * x * x + p.1.2 * x }
def show() { count i below 2 { count j below 2 { say(A.i.j) } } }
def start() {
    mass = as_double(2)
    stiff = as_double(3)
    A = [0, 1; -stiff / mass, half]
    show()
    A = [A.1.0, A.0.0;                  // the old A
         A.1.1, -A.0.1
        ]
    show()
    when both(A) > 0 { A = [1, 2; 3, 4] }
    say(both(A))
    B = [1; both(A)]
    say(B.0.0)
    say(B.1.0)
    x = 1.5
    w = [1, 2.5, x; d drop(x, 2.0) / d x, drop(2.0, 0.25), 1e-3]
    say(as_double(d cost(w, x) / d x))
    say(as_double(w.1.0))
    i = 4
    k = [i, i + 1; k.0.0, -7]
    say(as_double(k.0.0 * 1000 + k.0.1 * 100 + k.1.0 * 10 - k.1.1))
    moon.begin()
    say(moon.m.1.0)
    save out to "out" otherwise { stop "no" }
}
"""
MATRICES_SAY = "0.0000 1.0000 -1.5000 0.5000 -1.5000 0.0000 0.5000 -1.0000 -2.0000 1.0000 -2.0000 3.0010 6.0000 4507.0000 5.0000 "       # worked out by hand


def matrices_wrong():
    """[(a program, what both compilers say about it)]"""
    memory = "memory { a = 2 by 3 double\n v = 6 double\n one = double\n u = 2 by 2 vec3\n g = 2 by 2 float\n out = double }\n"
    goes = "a matrix goes into memory with rows and columns, in a function"
    out = [(memory + "def start() {\n x = as_double(3)\n " + line + "\n}\n", message) for line, message in (
        ('a = [1, 2; 3, 4]', "'a' is 2 by 3, and this matrix is 2 by 2"),
        ('a = [1, 2, 3; 4, 5]', 'each row of a matrix has as many numbers: the first has 3, and row 2 has 2'),
        ('a = [1, 2, 3]', "'a' is 2 by 3, and this matrix is 1 by 3"),
        ('v = [1, 2, 3]', goes),
        ('one = [1]', goes),
        ('y = [1, 2, 3]', goes),
        ('a.0 = [1, 2, 3]', goes),
        ('when a = [1, 2, 3; 4, 5, 6] { }', goes),
        ('u = [1, 2; 3, 4]', "and 'u' holds vec3"),
        ('g = [x, 1; 2, 3]', 'expected float but this is double'),
        ('a = [1, 2, 3; 4, 5, 6.5 + 1]', 'expected double but this is float'),
        ('a = [1, , 3; 4, 5, 6]', 'a matrix has a number in each place'),
        ('a = [1, 2, 3; 4, 5, 6;]', 'a matrix has a number in each place'),
        ('a = [ ]', 'Plexi has no [ ]'),
        ('a = []', 'Plexi has no [ ]'),
        ('y = a[1]', 'Plexi says a.i, not a[i]'),
        ('a = [1, 2, 3; 4, 5, v[2]]', 'Plexi says a.i, not a[i]'),
        ('x = x + [1, 2]', 'Plexi says a.i, not a[i]'),
        ('a = [1, 2, 3; 4, 5, 6] * 2', 'nothing comes behind its ]'),
        ('a = [1, 2, 3\n when x > 1 { }', 'this [ has no ]'),
        ('a = [1, 2, 3; 4, 5, 6', 'this [ has no ]'),
        ('x = 3;', 'a line ends by itself'),
        ('a = [1, (2; 3), 4; 1, 2, 3]', 'a line ends by itself'),
        ('each a as q { a = [1, 2, 3; 4, 5, 6] }', 'inside each, '),
    )]
    for name, message in (("m", "so only "), ("nothing", goes)):            # memory of another file
        out.append(({"main": f"use moon\n{memory}def start() {{ moon.{name} = [1, 2; 3, 4] }}\n", "moon": MATRICES_MOON}, message))
    return out + [(memory + "def f(many double a) { a = [1, 2, 3; 4, 5, 6] }\ndef start() { f(into v) }\n", goes),                # this a is no table
                  (memory + "def f() -> int { a = [1, 2, 3; 4, 5, 6]\n return 3 }\ndef start() { x = f() }\n", "cannot change memory"),
                  ("constant c = [1, 2]\ndef start() { }\n", goes), ("memory { c = [1, 2] }\ndef start() { }\n", goes),
                  (memory + "def f(table double p) { p = [1, 2, 3; 4, 5, 6] }\ndef start() { f(a) }\n", "'f' can only look at the table p")]


MATRICES_WRONG = matrices_wrong()


# Tables that a function may fill, for both compilers. None: nothing is wrong
FILLED_LAB = """memory { seed = 2 by 2 double
    asked = int }
def times(table double p, table double s, table double made) {
    count i below lines(made) { count j below columns(made) { made.i.j = sum(p.i.k * s.k.j for k) } }
}
def unit(table double p) { each p as x at i, j {
    x = as_double(0)
    when i == j { x = as_double(1) }
} }
def turn(table double p, double c, double s) { p = [c, -s; s, c] }
def zero(many double all) { count i below count(all) { all.i = as_double(0) } }
def again(table double p, table double spare, int n) {
    unit(into seed)
    times(p, seed, into spare)
    zero(into p)
    count i below n { p.i.0 = spare.i.1 * 2 }
}
def fill(table float p, float by) {
    each p as x at i, j { x = as_float(i * 2 + j) * by }
}
def smallest(table int p) changes -> int {
    asked = asked + 1
    least = p.0.0
    count i below lines(p) { count j below columns(p) { when p.i.j < least { least = p.i.j } } }
    p.0.0 = least
    return least
}
def own() -> double { return seed.1.1 }
def begin() { unit(into seed) }
"""
FILLED = """use lab
memory {
    a = 2 by 3 double
    b = 3 by 2 double
    c = 2 by 2 double
    d = 2 by 2 double
    w = 2 by 2 float
    k = 2 by 3 int
    out = room for 4000 byte
}
def say(double x) { add "${as_float(x), 4} " to out }
def show(table double p) { count i below lines(p) { count j below columns(p) { say(p.i.j) } } }
def cost(table float p, float x) -> float { return p.1.1 * x * x + p.0.1 * x }
def copy(table double p, table double made) { each made as x at i, j { x = p.i.j } }
def start() {
    a = [1, 2, 3; 4, 5, 6]
    b = [1, 0; 0, 1; 1, 1]
    lab.times(a, b, into c)
    show(c)
    lab.turn(into d, as_double(0.5), as_double(2))
    show(d)
    copy(c, into d)
    lab.again(into d, into c, 2)
    show(d)
    lab.fill(into w, 0.5)
    say(as_double(d cost(w, 2.0) / d x))
    k = [5, 4, 3; 9, 2, 8]
    n = lab.smallest(into k)
    say(as_double(n * 10 + k.0.0))
    lab.begin()
    say(lab.own())
    save out to "out" otherwise { stop "no" }
}
"""
FILLED_SAY = "4.0000 5.0000 10.0000 11.0000 0.5000 -2.0000 2.0000 0.5000 10.0000 0.0000 22.0000 0.0000 6.5000 22.0000 1.0000 "       # worked out by hand
FILLED_WRONG = [
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(table double p) { p.0.0 = as_double(1) }\ndef start() { f(a) }',
     "'f' can only look at the table p: p.i.j, lines(p) and columns(p), or give it on to another function. If it may change it, the call says so: f(into ...)"),
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(table double p) { p.0.0 = as_double(1) }\ndef start() { f(into v) }',
     "and 'v' has 1"),
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(table double p) { p.0.0 = as_double(1) }\ndef start() { f(into nothing) }',
     "'f' wants a table of double for p"),
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(table double p) { p.0.0 = as_double(1) }\ndef start() { f(into into a) }',
     "'f' wants a table of double for p"),
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(table double p) { p.0.0 = as_double(1) }\ndef g(table double q) { f(into q) }\ndef start() { g(a) }',
     "'g' can only look at the table q"),
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(table double p) { p.0.0 = as_double(1) }\ndef g(table double q) { f(q) }\ndef start() { g(into a) }',
     "'f' can only look at the table p"),
    ({'main': 'use moon\nmemory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(table double p) { p.0.0 = as_double(1) }\ndef start() { f(into moon.m) }', 'moon': 'memory { m = 2 by 3 double }\n'},
     "'moon.m' belongs to moon, so only moon can let another function change it"),
    ({'main': 'use moon\nuse lab\nmemory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef start() { lab.f(into moon.m) }', 'moon': 'memory { m = 2 by 3 double }\n', 'lab': 'def f(table double p) { p.0.0 = as_double(1) }\n'},
     "'moon.m' belongs to moon, so only moon can let another function change it"),
    ({'main': 'use moon\nuse lab\nmemory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef start() { moon.go() }', 'moon': 'use lab\nmemory { m = 2 by 3 double }\ndef go() { lab.g(into m) }\n', 'lab': 'def f(table double p) { p.0.0 = as_double(1) }\ndef g(table double q) { f(into q)\n q = [1, 2, 3; 4, 5, 6] }\n'},
     None),
    ({'main': 'use moon\nuse lab\nmemory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef start() { moon.go() }', 'moon': 'memory { m = 2 by 3 double }\ndef go() { lab.f(into m) }\n', 'lab': 'def f(table double p) { p.0.0 = as_double(1) }\n'},
     'so only '),
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(table double p) { clear p }\ndef start() { f(into a) }',
     "'f' can read the table p, and change it with p.i.j = 1"),
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(table double p) { p = 3 }\ndef start() { f(into a) }',
     "'f' can read the table p, and change it with"),
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(table double p) { p = [1, 2; 3, 4] }\ndef start() { f(into a) }',
     "'a' is 2 by 3, and this matrix is 2 by 2"),
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(table double p) -> double { p.0.0 = as_double(1)\n return p.0.0 }\ndef start() { out = f(into a) }',
     'cannot change memory'),
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(table double p) -> double { return p.0.0 }\ndef start() { out = f(into a) }',
     None),
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\nmemory { rows = 3 float }\ndef f(table double p) { p.0.0 = as_double(1) }\ndef start() { each rows as r { f(into a) } }',
     'inside each, '),
    ('memory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef f(int n) into_ a { }\ndef start() { f(3) }',
     'names cannot end with an underscore'),
    ({'main': 'use lab\nmemory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef start() { lab.f(into a, 1) }', 'lab': 'def f(table double p, int main) { p.0.0 = as_double(main) }\n'},
     "'f' has a name 'main' of its own"),
    ({'main': 'use lab\nmemory { a = 2 by 3 double\n v = 6 double\n out = double }\ndef start() { lab.f(into a)\n lab.h() }', 'lab': 'def f(table double p) { p.0.0 = as_double(1) }\ndef h() { main.a.0.0 = as_double(3) }\n'},
     'so only '),
]


# Tables that are given, for both compilers. test_selfhost.py uses them too
GIVEN_TABLES_LAB = """def dot(table double p, table double s, int row, int col) -> double {
    return sum(p.row.j * s.j.col for j)
}
def trace(table double p) -> double {
    t = as_double(0)
    count i below lines(p) { when i < columns(p) { t = t + p.i.i } }
    return t
}
def far(table double p, double x) -> double { return x * x * p.0.1 + trace(p) * x }
def total(many double all) -> double { return all.0 + all.3 }
def both(table double p) -> double { return total(p) + as_double(count(p)) + as_double(lines(p) * 10 + columns(p)) }
"""
GIVEN_TABLES = """use lab
constant most = 3
layout ball { int size }
table kinds of ball {                   // the other table, in a file
    small = 1
    big   = 5
}
memory {
    a = most by 4 double
    b = 4 by most - 1 double
    a_b = 2 by 2 double
    c = 2 by 2 double
    b_c = 2 by 2 double
    w = 2 by 2 float
    k = 2 by 2 int
    out = room for 4000 byte
}
def say(double x) { add "${as_float(x), 4} " to out }
def two(table double p, table double s) -> double { return p.0.0 - s.0.0 }
def cost(table float p, float x, float y) -> float { return p.0.0 * x * x + p.1.0 * x * y + p.1.1 * y }
def most_of(table int p) -> int {
    best = p.0.0
    count i below lines(p) { count j below columns(p) { when p.i.j > best { best = p.i.j } } }
    return best
}
def deeper(table int p, int n) -> int { return most_of(p) + n }
def start() {
    each a as x at i, j { x = as_double(i * 4 + j) + 0.1 }
    each b as x at i, j { x = as_double(i - j * 2) + 0.3 }
    each w as x at i, j { x = as_float(i * 2 + j + 1) }
    each k as x at i, j { x = i * 7 - j * 3 }
    a_b.0.0 = 5
    c.0.0 = 3
    b_c.0.0 = 2
    say(lab.dot(a, b, 1, 1))
    say(lab.trace(a) + lab.trace(b))
    say(lab.far(a, lab.far(b, lab.far(b, as_double(2)))))
    say(lab.both(a))
    say(two(a_b, c))
    say(two(a, b_c))
    x = 3.0
    y = 2.0
    say(as_double(d cost(w, x, y) / d x))
    say(as_double(d2 cost(w, x, y) / d x d y))
    say(d lab.far(a, as_double(x)) / d x)
    say(as_double(deeper(k, deeper(k, deeper(k, 1)))))
    say(as_double(kinds.big.size))
    save out to "out" otherwise { stop "no" }
}
"""
GIVEN_TABLES_SAY = "0.5200 14.9000 8503.4678 49.2000 2.0000 -1.9000 12.0000 3.0000 21.9000 22.0000 5.0000 "        # worked out by hand


def tables_wrong():
    """[(a program, what both compilers say about it)]"""
    memory = "memory { a = 2 by 3 double\n v = 6 double\n one = double\n box = 2 by 2 by 2 double\n r = room for 4 double\n g = 2 by 2 float\n out = double }\n"
    first = memory + "def f(table double p, int i) -> double { return p.i.0 }\n"
    moon = "memory { a = 2 by 3 double }\n"
    wants, looks, taken = "'f' wants a table of double for p: give the name of memory with rows and columns, like a = 3 by 4 double", "'w' can only look at the table p: p.i.j, lines(p) and columns(p)", \
        "has a name 'moon' of its own, or a field, and p comes from the file moon"
    out = [(first + f"def start() {{ out = f({gift}) }}", message) for gift, message in (
        ("v, 0", "two sides like 3 by 4 double, and 'v' has 1"), ("one, 0", "and 'one' has 0"), ("box, 0", "and 'box' has 3"), ("r, 0", "and 'r' has 1"),
        ("g, 0", "'f' wants a table of double for p, and 'g' holds float"), ("nothing, 0", wants), ("3, 0", wants), ("", wants), ("a.0, 0", wants))]
    out.append((first + "def h(many double a) -> double { return f(a, 0) }\ndef start() { out = h(v) }", wants))        # a is not the memory a here
    out += [(memory + "def fill(many double x) { x.0 = as_double(1) }\n" + f"def w(table double p) {{ {body} }}\ndef start() {{ w(a) }}", looks) for body in (
        "p.0.0 = as_double(1)", "when true { p.0.0 = as_double(1) }", "clear p", "each p as x { x = as_double(1) }", "fill(into p)", "p = 3", "count p below 2 { }")]
    out += [(memory + "def fill(many double x) { x.0 = as_double(1) }\ndef w(table double p) { fill(p) }\ndef start() { w(a) }", "belongs to somebody else, so "),
            (memory + "def w(table vec3 p) -> int { return 3 }\ndef start() { x = w(a) }", "a table that is given holds double, float or int, like table double p"),
            (memory + "def w(table double p) -> double { a = 3\n return p.a.0 }\ndef start() { out = w(a) }", "this is the memory 'a'"),            # a name of memory was never free
            (memory + "def w(table double p, int a) -> double { return p.a.0 }\ndef start() { out = w(a, 1) }", "already taken")]
    out += [({"main": f"use moon\nuse lab\n{memory}def start() {{ {call} }}", "moon": moon, "lab": lab}, taken) for call, lab in (
        ("out = lab.f(moon.a, 1)", "def f(table double p, int i) -> double {\n moon = i\n return p.moon.0\n}\n"),
        ("out = lab.f(moon.a, 1)", "def f(table double p, int moon) -> double { return p.moon.0 }\n"),
        ("lab.f(moon.a)", "layout rock { int moon\n double big }\nmemory { rocks = 3 rock }\ndef f(table double p) { each rocks { big = p.0.0 } }\n"),
        ("out = lab.f(moon.a, 2)", "def f(table double p, int n) -> double {\n s = as_double(0)\n count moon below n { s = s + p.moon.0 }\n return s }\n"))]
    out.append(({"main": "use moon\n" + first + "def h(int moon) -> double { return f(moon.a, moon) }\ndef start() { out = h(1) }", "moon": moon}, wants))
    return out


GIVEN_TABLES_WRONG = tables_wrong()


class Matrices(unittest.TestCase):
    """Compared with the numbers in a plain grid in C: m[column][row]."""

    def says(self, code, main, wanted):
        for packing in ("item", "field"):
            with self.subTest(packing=packing):
                result = run(MATRIX.replace("PACKING", packing) + code, "t_fill();\n" + main, packing)
                self.assertEqual((result.stdout + result.stderr).strip(), wanted)

    def test_every_number_by_name_and_by_number(self):
        names = [f"camera.{c}.{r}" for c in ("right", "up", "back", "place") for r in "xyz"]
        numbers = [f"camera.{c}.{r}" for c in range(4) for r in range(4)]
        mixed = [f"camera.{c}.{r}" for c in range(4) for r in "xyzw"]
        code = "".join(f"def a{i}() -> float {{ return {n} }}\n" for i, n in enumerate(names + numbers + mixed + ["camera.place_w", "camera.place.1"]))
        code += "def cell(int i, int j) -> float { return camera.i.j }\ndef in_one(int i, int j) -> float { m = camera\n return m.i.j * 2 }"
        main = "".join(f'printf("%g ", t_a{i}());' for i in range(12 + 16 + 16 + 2))
        main += 'printf("|"); for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) printf("%g %g ", t_cell(i, j), t_in_one(i, j));'
        grid = [1, 2, 3, 0, 4, 5, 6, 0, 7, 8, 9, 0, 10, 11, 12, 1]
        wanted = list(range(1, 13)) + grid * 2 + [1, 11]
        self.says(code, main, " ".join(map(str, wanted)) + " |" + " ".join(f"{n} {n * 2}" for n in grid))

    def test_changing_one_number(self):
        self.says("""def put(int i, int j, float x) { camera.i.j = x
            poses.j.i.w = x
            bodies.2.pose.i.3 = x
            bodies.pose.j.y = x where number == 7
            bodies.1.paint.i = x
            each bodies { pose.i.j = pose.i.j + x
                pose.3.1 = 77
                pose.0 = vec4(1, 1, 1, x) } }
        def fixed() { camera.3.3 = 5
            camera.0.1 = 6
            camera.up.z = 7
            camera.2 = vec4(1, 2, 3, 4)
            bodies.1.number = 7 }
        def cell(int i, int j) -> float { return camera.i.j }
        def pose_at(int b, int i, int j) -> float { return poses.b.i.j }
        def body_at(int b, int i, int j) -> float { return bodies.b.pose.i.j }
        def paint_cell(int b, int i) -> float { return bodies.b.paint.i }""",
                  """t_fixed(); t_put(2, 1, 50);
        for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) printf("%g ", t_cell(i, j));
        printf("| %g %g | ", t_pose_at(1, 2, 3), t_pose_at(1, 2, 2));
        for (int b = 1; b < 3; b++) for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) printf("%g ", t_body_at(b, i, j));
        printf("| %g %g", t_paint_cell(1, 2), t_paint_cell(1, 1));""",
                  "1 6 3 0 4 5 7 0 1 50 3 4 10 11 12 5 | 50 4 | 1 1 1 50 4 50 6 0 7 58 9 0 10 77 12 1 "
                  "1 1 1 50 4 5 6 0 7 58 9 50 10 77 12 1 | 50 0")

    def test_times(self):
        self.says("""def go() { camera = poses.1 * camera
            bodies.pose = camera * bodies.pose
            bodies.paint = camera * vec4(1, 2, 3, 4) / 2 - -vec4(vec3(1, 1, 1), 1) }
        def cell(int i, int j) -> float { return camera.i.j }
        def body_at(int i, int j) -> float { return bodies.2.pose.i.j }
        def paint_cell(int i) -> float { return bodies.0.paint.i }
        def point(vec3 v) -> vec3 { return camera * v }
        def way(vec3 v) -> vec3 { return vec3(camera * vec4(v, 0)) }
        def total() -> vec4 { return sum(bodies.paint) }""",
                  """static float p[4][4] = {{2, 0, 0, 5}, {0, 3, 0, 6}, {0, 0, 4, 7}, {1, 2, 3, 8}};
        static float c[4][4] = {{1, 2, 3, 0}, {4, 5, 6, 0}, {7, 8, 9, 0}, {10, 11, 12, 1}}, a[4][4], b[4][4];
        for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) for (int k = 0; k < 4; k++) a[i][j] += p[k][j] * c[i][k];
        for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) for (int k = 0; k < 4; k++) b[i][j] += a[k][j] * c[i][k];
        t_go();
        vec3 v = t_point((vec3){1, 2, 3}), w = t_way((vec3){1, 2, 3});
        float at[3] = {v.x, v.y, v.z}, way[3] = {w.x, w.y, w.z}, four[4] = {1, 2, 3, 4}, sum = 0;
        int bad = 0;
        for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) bad += (t_cell(i, j) != a[i][j]) + (t_body_at(i, j) != b[i][j]);
        for (int j = 0; j < 4; j++) {
            float paint = 0, three = a[0][j] + a[1][j] * 2 + a[2][j] * 3;
            for (int k = 0; k < 4; k++) paint += a[k][j] * four[k];
            bad += t_paint_cell(j) != paint / 2 + 1;
            if (j < 3) bad += (at[j] != three + a[3][j]) + (way[j] != three);
            sum = 3 * (paint / 2 + 1);
        }
        printf("%d %d %g", bad, t_total().w == sum, a[3][3]);""", "0 1 208")

    def test_a_part_that_is_not_there(self):
        self.says("def cell(int i, int j) -> float { return camera.i.j }", "t_cell(3, 4);", "line 32: a vec4 has no part 4, the last one is 3")
        self.says("def cell(int i, int j) -> float { return camera.i.j }", "t_cell(-1, 0);", "line 32: a mat4 has no part -1, the last one is 3")
        for code, message in {
            "x = camera.4.0": "a mat4 has no part 4", "x = camera.0.4": "a vec4 has no part 4", "x = camera.place.3": "a vec3 has no part 3",
            "x = camera.left": "mat4 has no field called 'left'", "x = camera.place.w": "vec3 has no field called 'w'",
            "far = 1.5\n x = camera.far.0": "'far' is float, but an index", "x = 1\n k = camera.x.x": "'x' is both a field and a variable",
            "x = 1\n k = camera.2.x": "'x' is both a field and a variable", "x = camera + camera": "'+' does not work on mat4 and mat4",
            "x = vec3(1, 1, 1) * camera": "'*' does not work on vec3 and mat4", "x = mat4(1, 2)": "made of four columns",
            "x = vec4(camera.0, 1)": "'vec4' takes 4 values but got 2", "camera.i.0 = 1": "unknown name|no field called 'i'",
            "camera.3 = vec3(1, 2, 3)": "expected vec4 but this is vec3", "camera.3.3 = true": "expected float but this is bool",
            "one.health.0 = 1": "int has no field called '0'", "m = camera\n m.0.0 = 1 > 2": "expected float but this is bool",
        }.items():
            with self.subTest(code=code):
                with self.assertRaisesRegex(CompileError, message.replace("+", r"\+").replace("*", r"\*").replace("(", r"\(")):
                    compile_text(BASE.replace("PACKING", "item") + MATRIX.replace("PACKING", "item") + "def f() { " + code + " }", "t")

    def test_one_can_go_outside_and_in_a_file(self):
        with tempfile.TemporaryDirectory() as folder:
            self.says("""outside c { def show(mat4 m, vec4 v, many mat4 all) }
            memory { views = 2 mat4 }
            def go() { show(camera * poses.1, vec4(1, 2, 3, 4), views)
                save camera to "FOLDER/camera" otherwise { }
                camera = poses.1
                load camera from "FOLDER/camera" otherwise { }
                show(camera, vec4(1, 2, 3, 4), views) }""".replace("FOLDER", folder), """t_go(); return 0; }
            void c_show(mat4 m, vec4 v, const mat4 *all, int32_t count);
            void c_show(mat4 m, vec4 v, const mat4 *all, int32_t count) {
                const float *x = &m.right.x;
                printf("%g %g %g %d %d|", x[0], x[15], v.w, count, all[1].right.x == 0); }
            int other(void); int other(void) {""", "52 8 4 2 1|1 1 4 2 1|")

    def test_names_in_main_are_free_in_other_files(self):
        files = {"main": "memory { m = int(5) }\ndef go(int n) -> int { return a.twice(n) + m }",
                 "a": "def twice(int m) -> int { go = m + main.m\n return go * 2 }"}
        header, source = compile_text(files, "t")
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(build_and_run(Path(folder), header, source, 'printf("%d", t_go(3));').stdout, "21")

    def test_a_story_can_look_inside(self):
        files = {"main": "constant step = 0.5\ndef update() { a.update() }", "a": """memory { camera = mat4
            seen = room for 9 float }
            story go(int j) { m = mat4(vec3(1, 2, 3), vec3(4, 5, 6), vec3(7, 8, 9), vec3(10, 11, 12))
                i = 1
                repeat until i == 4 { wait 0.5
                    camera.i.j = m.i.j * 2
                    add camera.i.j to seen
                    i = i + 1 }
                camera = m }
            def update() { when count(go) == 0 { go(2) } }"""}
        header, source = compile_text(files, "t")
        with tempfile.TemporaryDirectory() as folder:
            result = build_and_run(Path(folder), header, source, """for (int i = 0; i < 5; i++) t_update();
                for (int i = 0; i < 3; i++) printf("%g ", t_a_seen_get(i)); printf("%g", t_a_camera_get(0).up.z);""")
        self.assertEqual(result.stdout + result.stderr, "12 18 24 6")


class Comfort(unittest.TestCase):
    """Names, counting, parts of variables, and long lines."""

    def says(self, files, main, wanted):
        for packing in ("item", "field"):
            with self.subTest(packing=packing), tempfile.TemporaryDirectory() as folder:
                made = {name: text.replace("PACKING", packing) for name, text in ({"main": files} if isinstance(files, str) else files).items()}
                header, source = compile_text(made, "t")
                result = build_and_run(Path(folder), header, source, main)
                self.assertEqual((result.stdout + result.stderr).strip(), wanted)

    def refuses(self, cases, before=""):
        for code, message in cases.items():
            with self.subTest(code=code):
                with self.assertRaises(CompileError) as caught:
                    compile_text(before + code, "t")
                self.assertIn(message, str(caught.exception))

    def test_as_on_paper(self):
        """d cost(3) / d damper is the words d cost(3) / d damper that the slopes have always read: the same C. And a function of one line is { return ... }"""
        from compiler.leibniz import take_leibniz
        from compiler.lexer import lex
        words = lex("""def g(many double y, double t) -> double { return y.0 * y.1 * t }
def f(float x) -> float = d cost(x) / d damper + d2 cost(x) / d damper2 * (d2 two(x, 1) / d a d b)
def h(float x) -> float { return (d space(vec3(x, 1, 2)) / d p).y + 2 / d cost(x) / d damper / 2 }
def k(many double y) -> double { return d g(y, as_double(2)) / d y.(1 + 0) + d g(y, as_double(2)) / d y.0 }
def m() { q = 1 }
""")
        said = " ".join(str(t.text) for t in take_leibniz({"main": words})["main"] if t.kind not in ("newline", "end"))
        self.assertIn("def f ( float x ) -> float { return cost ' damper ( x ) + cost ' damper ' damper ( x ) * ( two ' a ' b ( x , 1 ) ) }", said)
        self.assertIn("return ( space ' p ( vec3 ( x , 1 , 2 ) ) ) . y + 2 / cost ' damper ( x ) / 2", said)
        self.assertIn("return g ' y ( y , as_double ( 2 ) , ( 1 + 0 ) ) + g ' y ( y , as_double ( 2 ) , 0 ) }", said)
        self.assertIn("def m ( ) { q = 1 }", said)
        old = """def cost(float damper) -> float { return damper * damper + 1 / damper }
def f() -> float { return d cost(3) / d damper * 2 }"""
        self.assertEqual(compile_text(old.replace("d cost(3) / d damper", "d cost(3) / d damper").replace("{ return damper * damper + 1 / damper }", "= damper * damper + 1 / damper"), "t"),
                         compile_text(old.replace("d cost(3) / d damper", "d cost(3) / d damper"), "t"))
        self.assertIn("d", compile_text("def f(float d, float e) -> float { return d * e / d }\nlayout l { float d m\n float e }\ndef d2(float x) -> float { return x }\n"
                                        "def g(float dt) -> float { d = 3.0\n return d / dt + d2(d) }", "t")[1])

    def test_what_has_no_slope(self):
        self.refuses({"def f() -> float { return d nothing(3) / d x }": "there is no function called 'nothing'",
                      "def g(int x) -> float { return as_float(x) } def f() -> float { return d g(3) / d x }": "has no float, double, vec3 or vec4 called 'x'",
                      "def g(float x) -> int { return as_int(x) } def f() -> float { return d g(3) / d x }": "only a float, double, vec3 or vec4 has a slope",
                      "def g(float x, float y) -> float { return x * y } def f() -> float { return g'(3, 4) }": "g'(...): a ' only means a change in time now. Write d g(...) / d and the name of its input",
                      "def g(float x, float y) -> float { return x * y } def f() -> float { return g'y(3, 4) }": "g'y: a ' only means a change in time now. Write d g(...) / d y, or d g / d y after ... for a memory",
                      "def g(float at, float y) -> float { return at * y } def f() -> float { return g'at(3, 4) }": "g'at: a ' only means a change in time now. Write d g(...) / d at, or d g / d at after ... for a memory",
                      "def g(float x) -> float { return x } def f() -> float { return g''(3) }": "g''(...): a ' only means a change in time now. Write d2 g(...) / d and the name of its input, with a 2 behind it",
                      "def g(float x) -> float { return x } def f() -> float { return d g(3) / x }": "a slope is said like this: d cost(3) / d damper",
                      "def g(float x) -> float { return x } def f() -> float { return d2 g(3) / d x }": "a second slope is said like this: d2 cost(3) / d damper2",
                      "def g(float x) -> float { return x } def f() -> float { return d g / d x }": "d g / d x: of what? d g(...) / d x for a function, or d g / d x after think() for a memory",
                      "def g(many double y) -> double { return y.0 } def f(many double y) -> double { return d g(y) / d y.0.1 }": "one dot, and which one behind it",
                      "def g(float x) -> float { return x } def f() -> float { return d g(3) / d z }": "called 'z'",
                      "def g(vec3 x) -> vec3 { return x } def f() -> vec3 { return d g(vec3(1, 2, 3)) / d x }": "one float at a time",
                      "def g(float x) -> float { m = mat4(vec3(x, 0, 0), vec3(0, 1, 0), vec3(0, 0, 1), vec3(0, 0, 0)) return m.place.x } def f() -> float { return d g(3) / d x }": "a mat4 in 'g'"})

    def test_every_word_can_be_a_name(self):
        from compiler.c_names import C_WORDS
        from compiler.lexer import ALWAYS, KEYWORDS
        words = sorted((KEYWORDS - ALWAYS | C_WORDS | {"item", "field", "luck", "root", "wait", "take", "each", "near", "story", "below", "within"}) - {"int", "float", "double", "bool", "true", "false", "return"})
        for word in words:
            main = f"""layout thing {{ int {word}
                vec3 spot }}
            memory {{ things = room for 5 thing, packed by PACKING }}
            def go(int {word}) -> int {{
                {word} = {word} + 1
                {word} = ({word}) * 2 - {word}
                t = thing({word}, vec3(1, 2, 3))
                t.{word} = t.{word} + 1
                return {word} * 100 + t.{word}
            }}
            def fill() {{
                count {word} from 1 to 3 {{ add thing({word}, vec3(0, 0, 0)) to things }}
                in order things as {word} {{ when {word}.{word} > 2 {{ tell other thing({word}.{word} * 10, {word}.spot) }} }}
                in order things as it where {word} == 2 {{ tell other thing(it.{word} * 10, it.spot) }}
                each_one()
            }}
            def each_one() {{ each things {{ {word} = {word} * 2 }} }}
            def total() -> int {{ return sum(things.{word}) + sum(other.others.{word}) }}"""
            other = f"""memory {{ others = room for 9 thing }}
            def update() {{ }}
            when told thing as {word} {{ add {word} to others }}"""
            with self.subTest(word=word):
                header, source = compile_text({"main": main.replace("PACKING", "field") + "\ndef turn() { other.update() }", "other": other}, "t")
                with tempfile.TemporaryDirectory() as folder:
                    result = build_and_run(Path(folder), header, source, 't_fill(); t_turn(); printf("%d %d", t_go(4), t_total());')
                self.assertEqual(result.stdout + result.stderr, "506 62")

    def test_a_name_of_a_file_a_function_or_a_layout(self):
        self.says({"main": "memory { m = 2 int }\ndef go(int a) -> int { b = a + 1\n gnome = b * 2\n twice = a.twice(gnome)\n return twice + b }",
                   "a": "memory { b = int }\nlayout gnome { int b }\ndef twice(int m) -> int { gnome = gnome(m)\n a = gnome.b * 2\n return a }",
                   "b": ""}.copy() | {"main": "def go(int n) -> int { b = n + 1\n gnome = b * 2\n twice = a.twice(gnome)\n return twice + b }"},
                  'printf("%d", t_go(3));', "20")
        self.refuses({"def f() { m = 1.5 }": "this is the memory 'm', and what goes in is another type", "def f() { k = 3 }": "already taken", "def f(int m) { }": "already taken",
                      "def f() { true = false }": "already taken", "def count(int n) -> int { return n }": "already taken",
                      "def pair(int n) -> int { return n }": "already taken", "layout sum { int n }": "already taken",
                      "def f() { count = 5 }\ndef g() -> int { return count }": "unknown name 'count'",
                      "def f() { and = 5 }": "expected a value", "def f() { where = 5 }": "expected a value"},
                     "constant k = 7\nlayout pair { int n }\nmemory { m = int }\n")

    def test_a_constant_belongs_to_a_file(self):
        files = {"main": "constant size = 3\nconstant step = 0.5\ndef go() -> int { return size * 1000 + a.size * 100 + a.all() + deep }",
                 "a": "constant size = 5\nconstant deep = 7\ntable t of int { deep, main.size, b.lens\n last = 9 }\ndef all() -> int { lens = 1\n return size * 10 + lens + t.last - t.0 }",
                 "b": "constant lens = 4\ndef size() -> int { return 1 }"}
        self.says(files, 'printf("%d", t_go());', str(3 * 1000 + 5 * 100 + 5 * 10 + 1 + 9 - 7 + 7))
        for code, message in (("def f() -> int { return much }", "say which one: a.much"), ("def f() -> int { return a.nothing }", "has no memory called 'nothing'"),
                              ("constant x = 1\ndef f() { x = 2 }", "already taken")):
            with self.assertRaises(CompileError) as caught:
                compile_text({"main": code, "a": "constant much = 1", "b": "constant much = 2"}, "t")
            self.assertIn(message, str(caught.exception))

    def test_spill(self):
        before = """layout ant { int at
            int carries }
            memory { ants = 50 ant, packed by PACKING
                small = 7 int
                part = float
                one = int }
            """
        self.says(before + """def go() { each ants as a at i { digit = rest(i, 7)
            spill i into small.digit
            when i > 40 { spill 1 into one }
            carries = i }
            spill 2 into one }""", 't_go(); printf("%d %d %d", t_small_get(0), t_small_get(6), t_one_get(0)); printf(" %d", t_ants_get(49).carries);', f"{sum(range(0, 50, 7))} {sum(range(6, 50, 7))} 11 49")
        self.refuses({"def f() { spill 1.5 into small.0 }": "expected int", "def f() { spill 1 into part }": "only an int", "def f() { each ants as a { spill 1 into ants.3.at } }": "only spill into other",
                      "def f() { spill 1 into small }": "say where", "def f() { each ants as a { spill 1 into small.2\n carries = small.1 } }": "also looks",
                      "def s() -> int { return sum(small) }\ndef f() { each ants as a { spill 1 into small.2\n carries = 1 } }\ndef g() { each ants as a { spill 1 into small.2\n x = small.3 } }": "also looks",
                      "def f() -> int { spill 1 into one\n return 1 }": "cannot change", "def f() { spill 1 into small.9 }": "7 items"}, before.replace("PACKING", "item"))

    def test_bits(self):
        code = """constant solid = bit(0)
            constant shot = bit(1)
            constant top = bit(31)
            layout thing { int traits }
            memory { things = 3 thing, packed by PACKING
                small = 2 byte }
            def traits(int a, int b) -> int { return a with b without solid }
            def about(int a, int b) -> bool { return a has b }
            def moved(int a, int by) -> int { return shifted(a, by) }
            def go() {
                things.0.traits = solid with shot
                things.1.traits = (shot with
                    top)
                small.0 = small.0 with shot with 128
                small.1 = small.0 without shot
                each things where not (traits has solid) { traits = traits with bit(4) }
            }
            def some(int n) -> int { return both_bits(things.n.traits, 255) * 1000 + different_bits(as_int(small.0), as_int(small.1)) }"""
        self.says(code, 't_go(); printf("%d %d %d %d ", t_some(0), t_some(1), t_some(2), t_traits(12, 3)); printf("%d%d%d ", t_about(6, 2), t_about(6, 3), t_about(6, 0));'
                        'printf("%d %d %d %d %d", t_moved(-1, -31), t_moved(1, 31), t_moved(5, 32), t_moved(5, -32), t_moved(5, INT32_MIN));',
                  "3002 18002 16002 14 101 1 -2147483648 0 0 0")
        self.refuses({"def f() -> int { return 1.5 with 2 }": "wants int or byte", "def f() -> bool { return true has 1 }": "wants int or byte", "constant c = bit(32)": "bit(0) to bit(31)",
                      "memory { b = 2 byte }\ndef f() { b.0 = b.0 with 256 }": "only 8 bits", "def bit(int n) -> int { return n }": "already taken"})

    def test_tables(self):
        code = """constant solid = bit(0)
constant slow = bit(3)
layout state { int picture
    int wait
    int next }
layout kind { vec3 size
    bool flies
    int traits
    float speed }

table states of state, packed by PACKING {
    stand = 12, 10, look       // what it does
    look  = 13, 11, turn
    turn  = 14,
            15, stand
}
table kinds of kind {
    vec3(1, 2, 0.5), true, solid with slow, -1
    vec3(0, 0, 0), false, bit(1), 2.5
}
table level of byte {
    "#.#"
    "..#"
}
table sines of float { 0, 0.5, -0.5
    1 }

def after(int s, int many) -> int {
    count i below many { s = states.s.next }
    return s
}
def wall(int at) -> bool { return level.at == "." and at < 4 }
def sine(int n) -> float { return sines.2 + as_float(n) * 0 }
def total() -> int { return sum(states.wait) }
def seen() -> int { found = 0
  in order kinds as k { when k.traits has solid and k.flies { found = found + 1 } }
  when kinds.1.speed == 2.5 and count(kinds) == 2 { found = found + 2 }
  return found }
memory { t = int }
"""
        self.says(code, 'printf("%d %d %d %d %.2f %d %d", t_after(0, 3), t_after(2, 1), t_wall(1), t_wall(4), t_sine(-1), t_total(), t_seen());', "0 0 1 0 -0.50 36 3")
        self.says({"main": "def go() -> int { return other.rows.big.n + big }", "other": "layout one { int n }\ntable rows of one { 3\n big = 5 }"}, 'printf("%d", t_go());', "6")
        self.refuses({"def f() { states.0.wait = 1 }": "never changes", "table e of int { }": "no use", "table e of state { 1, 2 }": "3 fields", "table e of int { 1.5 }": "expected int",
                      "table e of int { root(2) }": "before the program runs", "def f() { each states { wait = 1 } }": "never changes", "table states of int { 1 }": "already taken",
                      "table e of int { again = 1\n again = 2 }": "already taken", "def f() { load states from \"x\" otherwise { } }": "never changes", "def f() { clear states }": "never changes",
                      "def f() -> int { return states.3.wait }": "3 items"}, code.replace("PACKING", "item"))

    def test_take_last(self):
        code = """layout place { int x
            int y }
            memory { waiting = room for 9 place, packed by PACKING, named by x
                total = int }
            def fill() { count i below 5 { add place(i, i * 10) to waiting } }
            def go() -> int { return total }
            def work() {
                take last of waiting as here { total = total * 100 + here.y } otherwise { total = -total }
                find waiting as w named 4 { total = 9999 }
            }"""
        self.says(code, 't_fill(); t_work(); printf("%d ", t_go()); t_work(); printf("%d ", t_go()); t_work(); t_work(); t_work(); t_work(); printf("%d %d", t_go(), t_waiting_count());', self.last_total())
        self.refuses({"def f() { take last of one as o { } }": "always has 3 items", "def f() -> int { take last of r as o { }\n return 1 }": "cannot change memory",
                      "def f() { in order r as x { take last of r as o { } } }": "", "def f() { take last of r as o { o = 1.5 } }": "expected int"}, "memory { one = 3 int\n r = room for 3 int }\n")

    @staticmethod
    def last_total():
        total, said = 0, []
        for at, y in enumerate((40, 30, 20, 10, 0)):
            total = (total * 100 + y + 2**31) % 2**32 - 2**31
            said += [str(total)] * (at < 2)
        return " ".join([*said, str(-total), "0"])

    def test_counting(self):
        self.says("""layout pair { int a
            int b }
        memory { seen = room for 100 int
            ones = 4 pair, packed by PACKING }
        def go(int n) { clear seen
            count i from 1 to 4 { add i to seen }
            count i below n { add i * 10 to seen }
            count i from 2 below n { count j from i to n - 1 { add i * 100 + j to seen } }
            count i from 5 to 4 { add 999 to seen }
            count i below 0 { add 999 to seen }
            count i from -2 below 0 { add i to seen }
            m = n
            count i below m { m = 0
                add i to seen } }
        def edge() { clear seen
            count i from 2147483646 to 2147483647 { add i to seen } }
        def all() { count i below count(ones) { ones.i.a = i * i }
            each ones as me at place { count i from 1 to 3 { b = me.b * 10 + i * me.a + place } } }
        def b(int i) -> int { return ones.i.b }""",
                  """t_go(3); for (int i = 0; i < t_seen_count(); i++) printf("%d ", t_seen_get(i));
        t_edge(); printf("| %d %d %d", t_seen_count(), t_seen_get(0), t_seen_get(1));
        t_all(); printf(" | %d %d", t_b(1), t_b(2));""",
                  "1 2 3 4 0 10 20 202 -2 -1 0 1 2 | 2 2147483646 2147483647 | 234 714")
        self.refuses({"def f() { count i to 4 { } }": "say where it begins and ends", "def f() { count i from 1 to 4 { i = 2 } }": "'i' cannot be changed here",
                      "def f() { count i below 1.5 { } }": "expected int", "def f() { count i below 3 { }\n x = i }": "unknown name 'i'",
                      "def f() { count i below 3 { count i below 2 { } } }": "already taken", "def f() { count i from 1 { } }": "expected 'to'"})

    def test_counting_in_a_story(self):
        self.says({"main": "constant step = 0.5\ndef update() { a.update() }", "a": """memory { seen = room for 50 int }
            story go(int n) { count i from 1 to n { wait 0.5
                    count k below 2 { add i * 10 + k to seen
                        wait 0.5 } }
                count i below 2 { add i to seen } }
            def update() { when count(seen) == 0 and count(go) == 0 { go(2) } }"""},
                  'for (int i = 0; i < 9; i++) t_update(); for (int i = 0; i < t_a_seen_count(); i++) printf("%d ", t_a_seen_get(i));',
                  "10 11 20 21 0 1")

    def test_a_part_of_a_variable(self):
        code = """layout entity { vec3 pos
            vec3 dir
            mat4 pose
            int number
            bool is_open }
        memory { all = 3 entity, packed by PACKING }
        def go(vec3 given, int i) -> float { e = entity
            nothing = e.pos.x + e.dir.z + e.pose.place.y + as_float(e.number)
            e.pos.y = 3
            e.dir = given
            e.dir.0 = e.dir.x * 2
            e.pose.i.1 = 5
            e.number = 4
            e.is_open = true
            given.z = 100
            m = mat4
            m.1.i = 7
            when e.is_open { all_of_it = e.pos.y + e.dir.x * 10 + e.dir.z * 100 + e.pose.2.1 * 1000 + given.z * 100 + as_float(e.number) * 100000
                nothing = nothing + all_of_it + m.up.z }
            return nothing }
        def store() { e = all.1
            e.number = 8
            all.2 = e
            all.0 = entity
            each all { spot = pos
                spot.x = 5
                pos = spot } }
        def number(int i) -> int { return all.i.number + as_int(all.i.pos.x) }"""
        self.says(code, 't_store(); printf("%g %d %d %d", t_go((vec3){1, 2, 3}, 2), t_number(0), t_number(1), t_number(2));', "415330 5 5 13")
        self.refuses({"def f() { in order all as it { it.x = 1 } }": "begin with the name of that memory", "def f() { e = spot\n e.y = 1 }": "no field called 'y'",
                      "def f() { e = spot\n e.x = 1.5 }": "expected int", "def f() { e.x = 1 }": "is not in memory", "def f() { e = spot\n each all { e.x = 2 } }": "cannot be changed",
                      "def f() { e = nothing }": "unknown name 'nothing'"}, "layout spot { int x }\nmemory { all = 3 spot }\n")

    def test_a_part_of_a_variable_in_a_story(self):
        self.says({"main": "constant step = 0.5\ndef update() { a.update() }", "a": """layout entity { vec3 pos
                int n }
            memory { out = float }
            story go(entity e) { mine = e
                mine.pos.y = 5
                wait 0.5
                mine.n = mine.n + 1
                e.pos.2 = 2
                wait 0.5
                out = mine.pos.y * 100 + as_float(mine.n) * 10 + e.pos.z + mine.pos.x }
            def update() { when out == 0 and count(go) == 0 { go(entity(vec3(1000, 0, 0), 3)) } }"""},
                  'for (int i = 0; i < 4; i++) t_update(); printf("%g", t_a_out_get(0));', "1542")

    def test_a_dot_before_a_function(self):
        self.says({"main": """use space
            memory { orcs = 3 orc, packed by PACKING }
            def scaled(vec3 v, float by_much) -> vec3 { return v * by_much }
            def twice(int n) -> int { return n * 2 }
            def go(vec3 v) -> float { a = v.scaled(2).scaled(3).x
                b = (v + v).length() + space.way(v).x
                orc = orcs.1.name()
                file = orc.twice() + orcs.1.number.twice().twice()
                return a + b * 10 + as_float(file) * 1000 }
            def fill() { count i below 3 { orcs.i = orc(i + 1, vec3(1, 2, 3)) }
                orcs.place = orcs.place.scaled(10) }
            def number() -> int { return sum(orcs.name()) + as_int(orcs.2.place.y) }""",
            "things": "layout orc { int number\n vec3 place }\ndef name(orc o) -> int { return o.number * 100 }",
            "space": (Path(__file__).resolve().parent.parent.parent / "packages/space/space.plexi").read_text()},
            't_fill(); printf("%g %d", t_go((vec3){3, 0, 0}), t_number());', "408088 620")
        self.refuses({"def f(vec3 v) -> float { return v.length() }": "there is no function 'length' that begins with a vec3",
                      "def g(int n) -> int { return n }\ndef f(float x) -> int { return x.g() }": "begins with a float",
                      "def f() { x = nobody.g() }": "unknown name 'nobody'"})

    def test_a_file_for_vec3(self):
        self.says({"main": "def go(vec3 v) -> float { return v.scaled(3).x + vec3.scaled(v, 2).y + vec3(1, 2, 3).z }",
                   "vec3": "def scaled(vec3 v, float by_much) -> vec3 { return v * by_much }"}, 'printf("%g", t_go((vec3){1, 2, 3}));', "10")

    def test_how_long_memory_lives(self):
        self.says({"main": "constant step = 0.5\ndef go() { a.update() }\ndef over() { a.over() }", "a": """layout spot { int x
                int y }
            memory { kept = int }
            memory level { spots = 3 spot, packed by PACKING
                found = room for 5 spot, packed by PACKING
                lives = int(3)
                is_on = bool(true)
                line = 4 int(7)
                here = spot }
            memory step { seen = room for 2 int }
            def update() { kept = kept + 1
                spots.1.x = 5
                add spot(1, 2) to found
                lives = lives - 1
                is_on = false
                line.2 = 0
                here.y = 9
                add 1 to seen
                add 2 to seen }
            def over() { clear level }
            def look() -> int { return lives * 100000 + sum(line) * 1000 + sum(spots.x) * 100 + count(found) * 10 + here.y }"""},
                  't_go(); t_go(); printf("%d %d ", t_a_look(), t_a_seen_count()); t_over(); printf("%d %d %d", t_a_look(), t_a_kept_get(0), t_a_is_on_get(0));',
                  "121529 2 328000 2 1")
        self.refuses({"memory level { a = int }\ndef f() { clear levels }": "'levels' is not a group", "memory step { a = room for 3 int }": "main has no steps",
                      "memory level { a = int }\nmemory { level = int }": "already taken"})

    def test_long_lines(self):
        self.says("""def go(int a, int b) -> int {
            total = a +
                b *              // twice
                                 // and nothing here

                2
            other =
                total
            when a == 1 and
                 b == 2 or
                 not
                 (a > 0) { total = total * 10 }
            return total -
                other }""", 'printf("%d %d", t_go(1, 2), t_go(3, 1));', "45 0")
        self.refuses({"def f() { x = 1 +\n }": "line 2: expected a value but found '}'", "def f() { x = 1\n + 2 }": "line 2: expected a value"})


def refuses(test, cases, before=""):
    for code, message in cases.items():
        with test.subTest(code=code), test.assertRaises(CompileError) as caught:
            compile_text(before + code, "t")
        test.assertIn(message, str(caught.exception))


class FitsBetter(unittest.TestCase):
    """Small things that were in the way: a size from constants, a whole item at once in each, choose without otherwise, as_int of a bool"""
    CODE = """
layout pair { int a
    float b }
constant most = 9
constant games = 4
memory {
    cells = most * games int
    grid = most by games + 1 float
    kept = room for most - 2 float
    pairs = games pair
    fresh = pair
}
def fill() {
    fresh = pair(9, 2.5)
    each pairs as p at i { p = pair(i, as_float(i) * 0.5) }
    each pairs as p at i where i > 1 { p = fresh }
    add 1.5 to kept
}
def sizes() -> int { return count(cells) * 10000 + count(grid) * 100 + count(kept) }
def pair_a(int i) -> int { return pairs.i.a }
def pair_b(int i) -> float { return pairs.i.b }
def sign(int x) -> int {
    s = 0
    choose {
        when x > 0 { s = 1 }
        when x < 0 { s = -1 }
    }
    return s
}
def ones(int x) -> int { return as_int(x > 2) + as_int(true) * 10 + as_int(x == 0) * 100 }
"""

    def test_answers(self):
        for packing in ("item", "field"):
            with self.subTest(packing=packing):
                result = run(self.CODE, 't_fill(); printf("%d %d %d %d %d %g %g %d %d %d %d %d %d", t_sizes(), t_pair_a(0), t_pair_a(1), t_pair_a(2), t_pair_a(3), '
                                        't_pair_b(1), t_pair_b(3), t_sign(5), t_sign(-2), t_sign(0), t_ones(3), t_ones(0), t_ones(1));', packing)
                self.assertEqual(result.stderr, "")
                self.assertEqual(result.stdout.split(), "364501 0 1 9 9 0.5 2.5 1 -1 0 11 110 10".split())

    def test_a_size_from_another_file(self):
        header, source = compile_text({"main": "memory {\n    pics = room for model.size * 3 float\n    n = int\n}\ndef start() { n = model.size }\n",
                                       "model": "constant size = 12\nmemory {\n    x = size int\n}\ndef go() { x.0 = 1 }\n"}, "t")
        self.assertIn("36", header + source)

    def test_what_is_wrong(self):
        refuses(self, {"memory {\n    a = nope int\n}\n": "there is no constant nope",
                       "constant f = 1.5\nmemory {\n    a = f int\n}\n": "a count is a whole number, and f is not",
                       "constant m = 3\nmemory {\n    a = 2 - m - 5 int\n}\n": "a count cannot be below 0",
                       "layout pair { int a\n float b }\nmemory {\n ps = 4 pair\n}\ndef f() { each ps as p { p.a = 1 } }": "without 'p'",
                       "def f() { choose { otherwise { } } }": "needs at least one 'when'"})


class Functions(unittest.TestCase):
    """sin, cos, tan, asin, acos, atan, atan2, exp, log, log2, log10, pow, sinh, cosh, tanh: Plexi of its own in packages/maths, for floats and
    doubles. With use maths they need no maths. in front, and a double gives a double"""
    MATHS = (Path(__file__).resolve().parent.parent.parent / "packages/maths/maths.plexi").read_text()
    CODE = """use maths
def one(int k, float x) -> float {
    out = 0.0
    choose {
        when k == 0 { out = sin(x) }
        when k == 1 { out = cos(x) }
        when k == 2 { out = tan(x) }
        when k == 3 { out = asin(x / 40) }
        when k == 4 { out = acos(x / 40) }
        when k == 5 { out = atan(x) }
        when k == 6 { out = atan2(x, 3.5) }
        when k == 7 { out = exp(x / 4) }
        when k == 8 { out = log(x + 40) }
        when k == 9 { out = log2(x + 40) }
        when k == 10 { out = log10(x + 40) }
        when k == 11 { out = pow(x + 40, 0.37) }
        when k == 12 { out = sinh(x / 4) }
        when k == 13 { out = cosh(x / 4) }
        when k == 14 { out = tanh(x / 4) }
    }
    return out
}
def two(int k, double x) -> double {
    out = 0.0 * x
    choose {
        when k == 0 { out = sin(x) }
        when k == 1 { out = cos(x) }
        when k == 2 { out = tan(x) }
        when k == 3 { out = asin(x / 40) }
        when k == 4 { out = acos(x / 40) }
        when k == 5 { out = atan(x) }
        when k == 6 { out = atan2(x, 3.5 * as_double(1)) }
        when k == 7 { out = exp(x / 4) }
        when k == 8 { out = log(x + 40) }
        when k == 9 { out = log2(x + 40) }
        when k == 10 { out = log10(x + 40) }
        when k == 11 { out = pow(x + 40, 0.37 * as_double(1)) }
        when k == 12 { out = sinh(x / 4) }
        when k == 13 { out = cosh(x / 4) }
        when k == 14 { out = tanh(x / 4) }
    }
    return out
}
def far(float x) -> float { return sin(x) + maths.cos(x) }
"""
    FLOATS = [math.sin, math.cos, math.tan, lambda x: math.asin(x / 40), lambda x: math.acos(x / 40), math.atan, lambda x: math.atan2(x, 3.5),
              lambda x: math.exp(x / 4), lambda x: math.log(x + 40), lambda x: math.log2(x + 40), lambda x: math.log10(x + 40),
              lambda x: (x + 40) ** 0.37, lambda x: math.sinh(x / 4), lambda x: math.cosh(x / 4), lambda x: math.tanh(x / 4)]

    def built(self, files, main):
        """As plexi builds it: without fused steps, which would change the last bits"""
        header, source = compile_text(files, "t")
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "t.h").write_text(header)
            (folder / "t.c").write_text(source)
            (folder / "main.c").write_text('#include "t.h"\n#include <stdio.h>\nint main(void)\n{\n' + main + "\nreturn 0;\n}\n")
            subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-Wall", "-Werror", "-fsanitize=address,undefined", f"-I{folder}",
                            str(folder / "t.c"), str(folder / "main.c"), "-o", str(folder / "run")], check=True)
            return subprocess.run([folder / "run"], capture_output=True, text=True)

    def test_answers(self):
        """A float within 1.5 steps of its last bit, a double within 2 of the C library, far away sines too"""
        xs = [-37.5 + 1.37 * i for i in range(55)]
        calls = "".join(f'printf("%a %a\\n", t_one({k}, {x}f), t_two({k}, {x}));' for k in range(15) for x in xs)
        result = self.built({"main": self.CODE, "maths": self.MATHS}, calls + 'printf("%a\\n", t_far(1e30f));')
        self.assertEqual(result.stderr, "")
        lines = result.stdout.split("\n")
        for k in range(15):
            for i, x in enumerate(xs):
                f, d = (float.fromhex(v) for v in lines[k * len(xs) + i].split())
                x32 = struct.unpack("<f", struct.pack("<f", x))[0]
                truth = self.FLOATS[k](x32)
                step = math.ulp(struct.unpack("<f", struct.pack("<f", truth))[0]) * 2 ** 29
                self.assertLessEqual(abs(f - truth), 1.5 * step, (k, x))
                self.assertLessEqual(abs(d - self.FLOATS[k](x)), 2 * math.ulp(self.FLOATS[k](x)), (k, x))      # the C library is not always closer than 1 either
        far = struct.unpack("<f", struct.pack("<f", 1e30))[0]                    # 1e30 as a float is 1.0000000150474662e30
        self.assertAlmostEqual(float.fromhex(lines[-2]), math.sin(far) + math.cos(far), places=6)

    def test_erf(self):
        """erf, for GELU: within 1.6 steps of the last bit of Python's math.erf, for 20,000 floats from -5 to 5 and a few small ones, and 0, -0, infinity and not a number as C has them"""
        xs = [(i - 10000) / 2000 for i in range(20001)] + [0.000001, 0.00003, -0.00002, 0.01]
        table = "table xs of float { " + ", ".join(f"{x:.6f}" for x in xs) + " }\n"
        code = "use maths\n" + table + """def one(int i) -> float { return erf(xs.i) }
def bits(float x) -> int { return as_bits(x) }
def special() -> int {
    inf = from_bits(2139095040)
    n = 0
    when bits(erf(-0.0)) == bits(-0.0) and bits(erf(0.0)) == 0 { n = n + 1 }
    when erf(inf) == 1 and erf(-inf) == -1 and erf(inf - inf) != erf(inf - inf) { n = n + 2 }
    when erf(4.0) == 1 and erf(-9.0) == -1 { n = n + 4 }
    return n
}
"""
        result = self.built({"main": code, "maths": self.MATHS}, f'for (int i = 0; i < {len(xs)}; i++) printf("%a\\n", t_one(i)); printf("%d", t_special());')
        self.assertEqual(result.stderr, "")
        lines = result.stdout.split("\n")
        self.assertEqual(lines[-1], "7")
        for x, line in zip(xs, lines):
            x32 = struct.unpack("<f", struct.pack("<f", x))[0]
            truth = math.erf(x32)
            step = math.ulp(struct.unpack("<f", struct.pack("<f", abs(truth)))[0]) * 2 ** 29 if truth else 2 ** -149
            self.assertLessEqual(abs(float.fromhex(line) - truth), 1.6 * step, x)

    def test_slopes(self):
        """The slope of every maths function of a float, by the compiler, against a small step both ways of Python's own. float_abs does not work on the
        bits, or the slope of tanh, sinh, cosh, atan, atan2, pow and erf would be 0. With use maths d tanh(x) / d x is d maths.tanh(x) / d x"""
        names = ["sin", "cos", "tan", "asin", "acos", "atan", "atan2", "exp", "log", "log2", "log10", "pow", "sinh", "cosh", "tanh", "erf"]
        given = {"asin": "x / 40", "acos": "x / 40", "atan2": "x, 3.5", "exp": "x / 4", "log": "x + 40", "log2": "x + 40", "log10": "x + 40", "pow": "x + 40, 0.37",
                 "sinh": "x / 4", "cosh": "x / 4", "tanh": "x / 4"}
        code = "use maths\n" + "".join(f"def f_{n}(float x) -> float {{ return {n}({given.get(n, 'x')}) }}\ndef s_{n}(float x) -> float {{ return d f_{n}(x) / d x }}\n" for n in names)
        code += "def by_name(float x) -> float { return d tanh(x) / d x - d maths.tanh(x) / d x + d atan2(x, 2.0) / d y + d maths.atan2(x, 2.0) / d x }\n"
        truth = dict(zip(names, self.FLOATS + [math.erf]))
        xs = [-3.3, -0.7, -0.2, 0.3, 0.9, 2.5, 7.1]
        calls = "".join(f'printf("%a\\n", t_s_{n}({x}f));' for n in names for x in xs) + 'printf("%a\\n", t_by_name(0.5f));'
        result = self.built({"main": code, "maths": self.MATHS}, calls)
        self.assertEqual(result.stderr, "")
        lines = result.stdout.split("\n")
        for k, n in enumerate(names):
            for i, x in enumerate(xs):
                near = (truth[n](x + 0.000001) - truth[n](x - 0.000001)) / 0.000002
                self.assertLess(abs(float.fromhex(lines[k * len(xs) + i]) - near), 0.0001 * max(1, abs(near)), (n, x))
        self.assertAlmostEqual(float.fromhex(lines[-2]), 2 / 4.25 - 0.5 / 4.25, places=6)

    def test_special_numbers(self):
        """0 and -0, infinity and what is not a number: as C has them"""
        code = """use maths
def bits(float x) -> int { return as_bits(x) }
def go() -> int {
    inf = from_bits(2139095040)
    nan = inf - inf
    n = 0
    when bits(sin(-0.0)) == bits(-0.0) { n = n + 1 }
    when bits(atan2(0.0, -1.0)) == bits(3.1415927) { n = n + 2 }
    when exp(-inf) == 0 and exp(inf) == inf and log(0.0) == -inf { n = n + 4 }
    when sin(inf) != sin(inf) and log(-1.0) != log(-1.0) and pow(-8.0, 0.5) != pow(-8.0, 0.5) { n = n + 8 }
    when pow(-2.0, 3.0) == -8 and pow(nan, 0.0) == 1 and pow(1.0, nan) == 1 and asin(1.0) == 1.5707964 { n = n + 16 }
    when tanh(inf) == 1 and atan(-inf) == -1.5707964 and bits(pow(-0.0, 3.0)) == bits(-0.0) { n = n + 32 }
    return n
}
"""
        self.assertEqual(self.built({"main": code, "maths": self.MATHS}, 'printf("%d", t_go());').stdout, "63")

    def test_what_is_wrong(self):
        refuses(self, {"def f(float x) -> float { return sin(x) }": "sin is in the package maths: write 'use maths' at the top"})
        with self.assertRaises(CompileError) as caught:
            compile_text({"main": "use maths\ndef f() -> float { return maths.sin(2) }", "maths": self.MATHS}, "t")
        self.assertIn("Write 1.0 for a float", str(caught.exception))
        header, source = compile_text({"main": "use maths\ndef sin(float x) -> float { return x }\ndef f() -> float { return sin(5.0) }", "maths": self.MATHS}, "t")
        self.assertIn("t_f(void)\n{\n    return t_sin(5.0f);", source)          # its own sin comes first


CONV = """constant batch = 2
constant side = 6
constant kinds = 3
constant inner = 4
layout weight {
    float is
    float matters
}
memory {
    pictures = batch by side by side float
    wanted   = batch * 2 float
    conv1    = batch by kinds by inner by inner float
    conv2    = batch by 2 by 2 by 2 float
    outs     = batch by 2 float
    w1       = kinds by 3 by 3 weight
    bias1    = kinds weight
    w2       = 2 by kinds by 3 by 3 weight
    w3       = 2 by 8 weight
    mistake  = float
}
def fill() {
    each pictures as p at i { p = as_float(rest(i * 7, 11)) * 0.2 - 0.9 }
    each wanted as w at i { w = as_float(rest(i * 3, 5)) * 0.3 - 0.5 }
    each w1 as me at i { is = as_float(rest(i * 5, 9)) * 0.15 - 0.55 }
    each bias1 as me at i { is = as_float(i) * 0.1 - 0.1 }
    each w2 as me at i { is = as_float(rest(i * 7, 13)) * 0.05 - 0.3 }
    each w3 as me at i { is = as_float(rest(i * 3, 7)) * 0.2 - 0.6 }
}
def think() {
    each conv1 as c at b, k, y, x {
        total = bias1.k.is
        count dy below 3 {
            count dx below 3 { total = total + pictures.b.(y + dy).(x + dx) * w1.k.dy.dx.is }
        }
        when total < 0 { total = total * 0.1 }
        c = total
    }
    each conv2 as c at b, k, y, x {
        total = 0.0
        count f below kinds {
            count dy from 1 to 3 {
                count dx below 3 { total = total + conv1.b.f.(y + dy - 1).(x + dx) * w2.k.f.(dy - 1).dx.is }
            }
        }
        c = total / (1 + root(total * total + 0.01))
    }
    each outs as o at b, j {
        total = 0.0
        count k below 2 {
            count y below 2 {
                count x below 2 { total = total + conv2.b.k.y.x * w3.j.(k * 4 + y * 2 + x).is }
            }
        }
        o = total
    }
    total = 0.0
    in order outs as o at i {
        gap = o - wanted.i
        total = total + gap * gap
    }
    mistake = total
}
def learn() {
    w1.matters = d mistake / d w1.is after think()
    bias1.matters = d mistake / d bias1.is after think()
    w2.matters = d mistake / d w2.is after think()
    w3.matters = d mistake / d w3.is after think()
}
def better() {
    each w1 as me { is = is - matters * 0.05 }
    each bias1 as me { is = is - matters * 0.05 }
    each w2 as me { is = is - matters * 0.05 }
    each w3 as me { is = is - matters * 0.05 }
}
def loss() -> float { return mistake }
def nudge(int k, float by) {
    each w1 as me at i where i == k { is = is + by }
    each bias1 as me at i where i + 27 == k { is = is + by }
    each w2 as me at i where i + 30 == k { is = is + by }
    each w3 as me at i where i + 84 == k { is = is + by }
}
def blame(int k) -> float {
    found = 0.0
    in order w1 as me at i where i == k { found = me.matters }
    in order bias1 as me at i where i + 27 == k { found = me.matters }
    in order w2 as me at i where i + 30 == k { found = me.matters }
    in order w3 as me at i where i + 84 == k { found = me.matters }
    return found
}
"""      # a small convolutional network: 2 pictures of 6 by 6, 3 filters of 3 by 3, then 2 of 3 by 3 by 3, then 8 to 2. 100 weights


class Answers(unittest.TestCase):
    def check(self, code, main, wanted):
        for packing in ("item", "field"):
            with self.subTest(packing=packing):
                result = run(code, main, packing)
                self.assertEqual(result.stderr, "")
                self.assertEqual(result.stdout.split(), wanted.split())

    def test_paths(self):
        self.check("""def go() {
            value.0 = 42
            things.3.inside.x = 1
            one.inside.n = 9
        }
        def read(int i) -> float { return things.i.inside.x + 0.5 }
        def read_one() -> int { return one.inside.n + value.0 + value.9 }""",
                   'go: t_go(); printf("%g %g %d", t_read(3), t_read(2), t_read_one());'.replace("go: ", ""),
                   "1.5 0.5 58")

    def test_one_function_takes_one_or_many(self):
        self.check("""def double(int n) -> int { return n * 2 }
        """.replace("double", "twice") + """def go() { value = twice(value) }
        def total() -> int { return sum(value) }""",
                   't_go(); printf("%d %d", t_twice(4), t_total());', "8 140")

    def test_right_side_is_worked_out_before_memory_changes(self):
        self.check("""def go() {
            value.0 = 1
            value = value + value.0
        }
        def read(int i) -> int { return value.i }""",
                   't_go(); printf("%d %d %d", t_read(0), t_read(1), t_read(9));', "2 8 8")

    def test_assigning_copies(self):
        self.check("""def go() {
            things.1.health = 5
            things.0 = things.1
            things.1.health = 6
        }
        def read(int i) -> int { return things.i.health }""",
                   't_go(); printf("%d %d", t_read(0), t_read(1));', "5 6")

    def test_where_changes_only_some(self):
        self.check("""def go() {
            things.2.health = 9
            things.place = vec3(1, 2, 3) * 2 where health > 0
        }
        def read(int i) -> float { return things.i.place.z }""",
                   't_go(); printf("%g %g", t_read(1), t_read(2));', "0 6")

    def test_remove_keeps_order(self):
        self.check("""def go() {
            things.1.health = 5
            things.3.health = 8
            remove things where health == 0
        }
        def read(int i) -> int { return things.i.health }""",
                   't_go(); printf("%d %d %d", t_things_count(), t_read(0), t_read(1));', "2 5 8")

    def test_bad_index_stops_with_a_message(self):
        for packing in ("item", "field"):
            result = run("def read(int i) -> int { return things.i.health }",
                         'printf("%d", t_read(5));', packing)
            self.assertEqual(result.returncode, 1)
            self.assertIn("things.5 does not exist, things has 5 items", result.stderr)

    def test_dead_item_cannot_be_read(self):
        for packing in ("item", "field"):
            result = run("""def go() { remove things where health == 0 }
            def read() -> int { return things.0.health }""", 't_go(); printf("%d", t_read());', packing)
            self.assertIn("things.0 does not exist, things has 0 items", result.stderr)


    def test_room_starts_empty_and_can_be_filled(self):
        self.check("""def go() {
            add thing(vec3(1, 2, 3), inner(4, 5), seven) to few
            add few.0 to few
            few.1.health = few.1.health + 1
        }
        def total() -> int { return sum(few.health) }""",
                   'printf("%d ", t_few_count()); t_go(); printf("%d %d", t_few_count(), t_total());', "0 2 15")

    def test_full_room_stops_with_a_message(self):
        for packing in ("item", "field"):
            result = run("def go() { add things.0 to few }", "t_go(); t_go(); t_go();", packing)
            self.assertEqual(result.returncode, 1)
            self.assertIn("few is full, it has room for 2", result.stderr)

    def test_in_order_carries_a_value_along(self):
        self.check("""def go() {
            total = 0
            in order value as n at place {
                total = total + n
                value.place = total
            }
        }
        def read(int i) -> int { return value.i }""",
                   't_go(); printf("%d %d", t_read(0), t_read(9));', "7 70")

    def test_choose_takes_the_first_true_case(self):
        self.check("""def go(int n) {
            choose {
                when n > 5 { value.0 = 1 }
                when n > 3 { value.0 = 2 }
                otherwise { value.0 = 3 }
            }
        }
        def read() -> int { return value.0 }""",
                   'int n[] = {9, 4, 0}; for (int i = 0; i < 3; i++) { t_go(n[i]); printf("%d ", t_read()); }',
                   "1 2 3")

    def test_repeat_asks_before_every_round(self):
        self.check("""def halvings(float x) -> int {
            rounds = 0
            repeat until x < 1 {
                x = x * 0.5
                rounds = rounds + 1
            }
            return rounds
        }
        def fill() { repeat until sum(value) >= 100 { value.0 = value.0 + 10 } }
        def read() -> int { return value.0 }""",
                   't_fill(); printf("%d %d %d", t_halvings(0.5f), t_halvings(8), t_read());', "0 4 37")

    def test_clear_and_fill_again(self):
        self.check("""def go() {
            add things.0 to few
            add things.0 to few
            clear few
            add things.0 to few
        }""", 't_go(); printf("%d", t_few_count());', "1")

    def test_not_equal(self):
        self.check("""def f(int n, float x, text word) -> bool { return n != 1 and x != 2 and word != "no" }""",
                   """text no = {(const uint8_t *)"no", 2}, yes = {(const uint8_t *)"yes", 3};
                   printf("%d %d %d %d", t_f(0, 1, yes), t_f(1, 1, yes), t_f(0, 2, yes), t_f(0, 1, no));""",
                   "1 0 0 0")

    def test_minus_a_whole_number_can_be_a_float(self):
        self.check("def f(float x) -> float { return -3 + x - -1 - - -2 }", 'printf("%g", t_f(0));', "-4")

    def test_constants_can_be_negative(self):
        self.check("constant cold = -4\nconstant low = -0.5\ndef f(float x) -> float { return x - low - cold }",
                   'printf("%g", t_f(1));', "5.5")

    def test_basics(self):
        self.check("""def f(int a, int b) -> float { return luck(a, b) }
            def g(float x) -> float { return root(x) + as_float(as_int(x)) }
            def h(float x) -> int { return as_int(x) }
            def each() { value = as_int(luck(value, 1) * 0.5) + as_int(root(as_float(value + 9))) }
            def total() -> int { return sum(value) }""", """
            double all = 0, next = 0; int low = 0, high = 0; float before = 0.5f;
            for (int i = 0; i < 100000; i++) {
                float x = t_f(i % 100, i / 100);
                if (!(x >= 0 && x < 1)) printf("bad ");
                all += x; low += x < 0.1f; high += x >= 0.9f; next += (x - 0.5) * (before - 0.5); before = x;
            }
            printf("%d %d %d %d ", all > 49700 && all < 50300, low > 9700 && low < 10300, high > 9700 && high < 10300, next < 300 && next > -300);
            printf("%d %g %d %d %d ", t_f(3, 4) == t_f(3, 4) && t_f(3, 4) != t_f(4, 3), t_g(2.25f), t_h(-3.9f), t_h(3e10f), t_h(0.0f / 0.0f * 1));
            t_each(); printf("%d", t_total());""", "1 1 1 1 1 3.5 -3 2147483647 0 40")

    def test_find(self):
        self.check("""def fill() { in order value as n at i { value.i = i * 3 }
            in order things as n at i { things.i = thing(vec3(0, 0, 0), inner(1, i), (i - 2) * (i - 2)) } }
        def first(int least) -> int { answer = 0 - 1
            find value as n at i where n >= least { answer = i }
            return answer }
        def closest(float goal) -> int { answer = 0 - 1
            find value as n at i where not (n == 9) nearest apart(as_float(n), goal) { answer = i } otherwise { answer = 99 }
            return answer }
        def none() -> int { answer = 0
            find value as n where n > 1000 nearest 1 { answer = 1 } otherwise { answer = 2 }
            return answer }
        def apart(float a, float b) -> float { x = a - b
            when x < 0 { x = -x }
            return x }
        def grow() { find things as it where health == 1 { add it to few
            things.0.health = it.inside.n } }
        def again() { find few as it at i nearest 0 { clear few } }
        def health(int i) -> int { return things.i.health }""", """t_fill();
            printf("%d %d %d ", t_first(7), t_first(0), t_first(100));
            printf("%d %d %d %d ", t_closest(8), t_closest(13), t_closest(-50), t_none());
            t_grow(); printf("%d %d ", t_few_count(), t_health(0)); t_again(); printf("%d", t_few_count());""",
                   "3 0 -1 2 4 0 2 1 1 0")

    def test_and_stops_early(self):
        self.check("def f(int i) -> bool { return i >= 0 and value.i == 7 }",
                   'printf("%d %d", t_f(-1), t_f(1));', "0 1")

    LOAD = """def go(text path) { load letters from path otherwise { value.0 = 0 } }
        def matches() -> bool { return part(letters, 1, 2) == "bc" }"""

    def test_load(self):
        self.check(self.LOAD, """
            FILE *f = fopen("/tmp/plexi_test", "w"); fputs("abcd", f); fclose(f);
            t_go((text){(const uint8_t *)"/tmp/plexi_test", 15});
            printf("%d %d ", t_letters_count(), t_matches());
            f = fopen("/tmp/plexi_test", "w"); fputs("abcde", f); fclose(f);
            t_go((text){(const uint8_t *)"/tmp/plexi_test", 15});
            printf("%d ", t_letters_count());
            t_go((text){(const uint8_t *)"/tmp/no_such_file", 17});
            printf("%d ", t_letters_count());
            t_go((text){(const uint8_t *)"/tmp", 4});
            printf("%d", t_letters_count());""", "4 1 4 4 4")

    def test_load_after(self):
        """Without the first bytes, as many as there are or as fit, straight into memory. That is how a big file from somewhere else comes in"""
        self.check("""memory { some = room for 3 int
                four = 4 float, on gpu }
            def go(int from) { load some from "/tmp/plexi_after" after from otherwise { add 9 to some } }
            def fill() { load four from "/tmp/plexi_after" after 5 otherwise { four.0 = 0.5 } }
            def lost() { load four from "/tmp/no_such_file" after 0 otherwise { four.3 = 0.5 } }""", """
            FILE *f = fopen("/tmp/plexi_after", "wb"); fputc(7, f); int32_t n[5] = {10, 0x3fc00000, 30, 40, 50}; fwrite(n, 4, 5, f); fclose(f);
            t_go(1); printf("%d %d %d ", t_some_count(), t_some_get(0), t_some_get(2));
            t_go(17); printf("%d %d ", t_some_count(), t_some_get(0));
            t_go(21); printf("%d ", t_some_count()); t_go(22); printf("%d ", t_some_get(0));
            t_four_put(3, 8); t_fill(); printf("%.1f ", (double)t_four_get(0)); t_lost(); printf("%.1f", (double)t_four_get(3));""", "3 10 30 1 50 0 9 1.5 0.5")
        with self.assertRaisesRegex(CompileError, "only bytes, ints or floats"):
            compile_text("layout dot { int x }\nmemory { all = room for 3 dot }\ndef go() { load all from \"a\" after 3 otherwise { } }", "t")

    def test_load_meanwhile(self):
        """load ... after ... meanwhile: the next part comes into the other half while this happens. In here it is still as it was, after it the new part"""
        self.check("""memory { part = room for 3 int, on gpu
                sums = 3 int, on gpu
                seen = room for 20 int }
            def go(int from) {
                load part from "/tmp/plexi_ahead" after from meanwhile {
                    add count(part) to seen
                    each sums as s at i where i < count(part) { s = s + part.i }
                } otherwise { add -1 to seen }
            }
            def first() { load part from "/tmp/plexi_ahead" after 0 otherwise { } }""", """
            FILE *f = fopen("/tmp/plexi_ahead", "wb"); int32_t n[5] = {10, 20, 30, 40, 50}; fwrite(n, 4, 5, f); fclose(f);
            t_first(); t_go(12); t_go(16); t_go(40);
            printf("%d %d %d %d %d %d %d %d", t_seen_get(0), t_seen_get(1), t_seen_get(2), t_seen_get(3), t_part_count(), t_part_get(0), t_sums_get(0), t_sums_get(2));""",
                   "3 2 1 -1 1 50 100 30")
        memory = "memory { part = room for 3 int\n    few = 3 int\n    other = room for 3 int\n    out = room for 9 byte }\n"
        helpers = "def change() { add 1 to part }\ndef deeper() { change() }\ndef keep() { save out to \"o\" otherwise { } }\ndef fill(many int all) { each all as a { a = 1 } }\n"
        for body, wanted in (("load few from \"f\" after 0 meanwhile { } otherwise { }", "line 10: meanwhile goes with load ... after, into a room"),
                             ("load part from \"f\" meanwhile { } otherwise { }", "line 10: meanwhile goes with load ... after, into a room"),
                             ("load part from \"f\" after 0 meanwhile {\n    add 1 to other\n    add 2 to part\n} otherwise { }", "line 12: 'part' is being read into"),
                             ("load part from \"f\" after 0 meanwhile {\n    when count(other) > 0 {\n        part.0 = 1\n    }\n} otherwise { }", "line 12: 'part' is being read into"),
                             ("load part from \"f\" after 0 meanwhile {\n    each part as p { p = 1 }\n} otherwise { }", "line 11: 'part' is being read into"),
                             ("load part from \"f\" after 0 meanwhile {\n    clear part\n} otherwise { }", "line 11: 'part' is being read into"),
                             ("load part from \"f\" after 0 meanwhile {\n    add 1 to other\n    deeper()\n} otherwise { }", "line 12: 'part' is being read into"),
                             ("load part from \"f\" after 0 meanwhile {\n    fill(into part)\n} otherwise { }", "line 11: 'part' is being read into"),
                             ("load part from \"f\" after 0 meanwhile {\n    save out to \"x\" otherwise { }\n} otherwise { }", "line 11: nothing can be saved in meanwhile"),
                             ("load part from \"f\" after 0 meanwhile {\n    keep()\n} otherwise { }", "line 11: nothing can be saved in meanwhile"),
                             ("load part from \"f\" after 0 meanwhile {\n    load other from \"g\" after 0 meanwhile { } otherwise { }\n} otherwise { }", "line 11: this cannot happen in meanwhile"),
                             ("load part from \"f\" after 0 meanwhile {\n    load part from \"g\" after 0 otherwise { }\n} otherwise { }", "line 11: 'part' is being read into")):
            with self.subTest(body=body), self.assertRaisesRegex(CompileError, wanted):
                compile_text(memory + helpers + "def go() {\n" + body + "\n}", "t")
        right = "def go() {\n    load part from \"f\" after 0 meanwhile {\n        fill(into other)\n        load other from \"g\" after 4 otherwise { }\n    } otherwise { clear part }\n}"
        compile_text(memory + helpers + right, "t")

    def test_a_layout_can_have_a_name_that_c_has(self):
        for word in ("link", "read", "time", "wait", "free", "div"):
            with self.subTest(word=word):
                self.check(f"""layout {word} {{ int n }}
                    layout two {{ {word} one }}
                    memory {{ all = room for 5 {word} }}
                    def go() {{ add {word}(3) to all
                        t = two({word}(4))
                        add t.one to all }}
                    def total() -> int {{ return sum(all.n) }}""", 't_go(); printf("%d", t_total());', "7")

    def test_how_fast_it_changes(self):
        """each cars as it for 0.01 { place' = speed }: against what a book says. Fields of a memory in another file too, and what has no fields"""
        source = {"main": """layout car { float place, float speed
                vec3 spot
                int kind }
            memory { cars = room for 5 car
                heats = 3 float
                ways = 2 vec3 }
            constant stiff = 100.0
            def pull(car it) -> float { return 0 - stiff * it.place }
            def go() {
                count k below 5 { add car(as_float(k), 0, vec3(0, 0, 0), k) to cars }
                each heats as h { h = 100 }
                count k below 100 {
                    each cars as it at i where kind < 4 for 0.005 * 2 {
                        place' = it.speed
                        when i < 3 { speed' = pull(it) }
                        spot' = vec3(1, place', 0)
                    }
                    each heats as h for 0.01 { h' = 0 - h }
                    each ways as w for 0.01 { w' = vec3(2, 0, 0) - w }
                }
                moon.go()
            }
            def read(int i) -> float {
                out = heats.1
                when i < 5 { out = cars.i.place }
                when i == 5 { out = cars.1.spot.y }
                when i == 6 { out = cars.4.spot.x }
                when i == 7 { out = ways.1.x }
                when i == 8 { out = moon.all.0.at.x }
                return out
            }""",
                  "moon": """layout rock { vec3 at
                vec3 speed }
            memory { all = 1 rock }
            def go() {
                all.0.at = vec3(1, 0, 0)
                all.0.speed = vec3(0, 1, 0)
                count k below 628 { each all as it for 0.01 {
                    far = root(at.x * at.x + at.y * at.y + at.z * at.z)
                    at' = speed
                    speed' = at * (0 - 1 / (far * far * far)) } } }"""}
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(source, "t"), "t_go(); for (int i = 0; i < 10; i++) printf(\"%g \", t_read(i));")
        self.assertEqual(done.stderr, "")
        right = [0, math.cos(10), 2 * math.cos(10), 3, 4, math.cos(10) - 1, 0, 2 - 2 / math.e, math.cos(6.28), 100 / math.e]
        for number, (one, wanted) in enumerate(zip((float(x) for x in done.stdout.split()), right, strict=True) if done.stdout else []):
            self.assertAlmostEqual(one, wanted, delta=3e-5 * max(1, abs(wanted)), msg=str(number))
        for code, words in (("each things as it for 0.1 { nothing' = 1 }", "no field 'nothing'"), ("each things as it for 0.1 { health' = 1 }", "is int"),
                            ("each things as it for 0.1 { place' = it.place\n health = 3 }", "four times"), ("each things as it for 0.1 { x = 1.0 }", "has to say how fast"),
                            ("each things as it and others as two for 0.1 { place' = things.0.place }", "no second list"), ("each things as it for { place' = it.place }", "for how long"),
                            ("each things as it for 0.1 { x = place'\n place' = it.place }", "not known yet"), ("each things as it { place' = it.place }", "with a time"),
                            ("each things as it for 0.1 { place.x' = 1 }", "whole field"), ("x' = 3", "with a time"), ("each things as it for 0.1 { place' = 3 }", "")):
            with self.subTest(code=code), self.assertRaises(CompileError) as wrong:
                compile_text(BASE.replace("PACKING", "item") + "def f() { " + code + " }", "t")
            self.assertIn(words, str(wrong.exception))

    def test_how_fast_a_group_that_was_given_changes(self):
        """A function for a whole group can say how fast it changes: a world in a package, and the memory of who uses it goes in with `into`"""
        source = {"main": """layout body { float place, float speed
                float wanted
                bool up }
            memory { mine = 3 body, packed by field
                others = 2 body }
            def go() {
                each mine as it at i { wanted = as_float(i)
                    up = i != 1 }
                each others as it { up = true }
                count k below 100 {
                    world.step(into mine, 1.0, 0.01)
                    world.step(into others, -2.0, 0.01)
                }
            }
            def read(int i) -> float {
                out = others.0.place
                when i < 3 { out = mine.i.place }
                return out
            }""",
                  "world": """constant weight = 2.0
            def step(many body all, float shove, float dt) {
                each all as it at i where it.up for dt {
                    place' = it.speed
                    speed' = (it.wanted + shove) / weight
                }
            }"""}
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(source, "t"), "t_go(); for (int i = 0; i < 4; i++) printf(\"%g \", t_read(i));")
        self.assertEqual(done.stderr, "")
        for one, wanted in zip((float(x) for x in done.stdout.split()), [0.25, 0, 0.75, -0.5], strict=True):
            self.assertAlmostEqual(one, wanted, delta=1e-5)
        pulls = {"main": "layout body { float place }\nmemory { all = 3 body }\ndef go() { world.step(into all) }",
                 "world": "def step(many body beads) { each beads as it at i for 0.1 { k = rest(i + 1, 3)\n place' = beads.k.place } }"}
        with self.assertRaises(CompileError) as wrong:
            compile_text(pulls, "t")
        self.assertIn("cannot pull each other yet", str(wrong.exception))

    ROPE = """layout bead { vec3 place, vec3 speed
                int kind }
            layout wind { vec3 push }
            constant many = 12
            memory { beads = room for 20 bead PACKED
                pair = 2 float
                winds = 1 wind
                old = 3 float }
            def pull(vec3 a, vec3 b) -> vec3 { return (b - a) * 300 }
            def pulled(int n) -> vec3 {
                out = vec3(0, 0, 0)
                when n > 0 { k = n - 1
                    out = out + pull(beads.n.place, beads.k.place) }
                when n < many - 1 { k = n + 1
                    out = out + pull(beads.n.place, beads.k.place) }
                return out
            }
            def begin() {
                count k below many { add bead(vec3(as_float(k) * 1.1, 0, 0), vec3(0, as_float(rest(k * 5, 7)) * 0.3, 1), k) to beads }
                pair.0 = 1
            }
            def go() {
                each beads as it at i where kind > 0 and i < many for 0.01 / 2 {
                    place' = speed
                    speed' = pulled(i) - speed * 0.1 + vec3(0, 0 - 9.8, 0)
                }
                each pair as x at i for 0.01 { o = 1 - i
                    x' = pair.o * helper.much(i) }
                each beads as beads_now for 0.01 { place' = vec3(0, 0, main.beads.0.place.x) }
                helper.go()
            }
            def read(int i) -> float {
                j = i / 3
                out = helper.level(i - 40)
                when i < 36 { out = beads.j.place.x
                    when rest(i, 3) == 1 { out = beads.j.place.y }
                    when rest(i, 3) == 2 { out = beads.j.place.z } }
                when i == 36 { out = pair.0 }
                when i == 37 { out = pair.1 }
                return out
            }"""
    HELPER = """layout tank { float high }
            memory { beads = 3 tank PACKED }
            def much(int i) -> float { return 1 + as_float(i) * 0.5 }
            def go() { each beads as it at i for 0.02 {
                k = rest(i + 1, 3)
                high' = beads.k.high - high + 1
            } }
            def level(int i) -> float {
                k = rest(i, 3)
                return beads.k.high
            }"""

    def test_who_pull_each_other(self):
        """A rope: all beads take their four tries together. Against the same sums in Python. In one of the functions that are called it looks at its own group, not in the each"""
        def add(a, b, much=1.0):
            return [x + y * much for x, y in zip(a, b)]

        def step(state, rate, time):
            first = rate(state)
            second = rate(add(state, first, time / 2))
            third = rate(add(state, second, time / 2))
            fourth = rate(add(state, third, time))
            return [x + time / 6 * (a + 2 * b + 2 * c + d) for x, a, b, c, d in zip(state, first, second, third, fourth)]

        def rope(state):
            out = [0.0] * 72
            for n in range(1, 12):
                for k in range(3):
                    out[n * 6 + k] = state[n * 6 + 3 + k]
                    force = sum((state[m * 6 + k] - state[n * 6 + k]) * 300 for m in (n - 1, n + 1) if 0 <= m < 12)
                    out[n * 6 + 3 + k] = force - state[n * 6 + 3 + k] * 0.1 - (9.8 if k == 1 else 0)
            return out
        state = [x for k in range(12) for x in (k * 1.1, 0, 0, 0, k * 5 % 7 * 0.3, 1)]
        pair, tanks = [1.0, 0.0], [0.0, 0.0, 0.0]
        for _ in range(200):
            state = step(state, rope, 0.005)
            pair = step(pair, lambda p: [p[1], p[0] * 1.5], 0.01)
            for n in range(12):
                state[n * 6 + 2] += 0.01 * state[0]
            tanks = step(tanks, lambda t: [t[(i + 1) % 3] - t[i] + 1 for i in range(3)], 0.02)
        right = [state[n * 6 + k] for n in range(12) for k in range(3)] + pair
        for packed in ("", ", packed by field", ", on gpu"):
            source = {"main": self.ROPE.replace(" PACKED", packed), "helper": self.HELPER.replace(" PACKED", packed)}
            with self.subTest(packed), tempfile.TemporaryDirectory() as folder:
                done = build_and_run(Path(folder), *compile_text(source, "t"), "t_begin(); for (int k = 0; k < 200; k++) t_go(); for (int i = 0; i < 42; i++) printf(\"%g \", t_read(i));")
                self.assertEqual(done.stderr, "")
                found = [float(x) for x in done.stdout.split()]
                for number, (one, wanted) in enumerate(zip(found, right)):
                    self.assertAlmostEqual(one, wanted, delta=2e-3 * max(1, abs(wanted)), msg=str(number))
                self.assertAlmostEqual(found[40], tanks[0], delta=1e-3)

    SLOPES = """def cost(float x) -> float { return x * x + 1 / x }
            def two(float a, float b) -> float { return a * b * b - a / b }
            def height(vec3 p) -> float { return root(p.x * p.x + p.y * p.y) * 2 - p.z }
            def spring(float damper) -> float {
                place = 1.0
                speed = 0.0
                off = 0.0
                count i below 500 {
                    speed = speed + (0 - place * 40 - speed * damper) * 0.01
                    place = place + speed * 0.01
                    off = off + place * place * 0.01
                }
                return off
            }
            def turn(float t, vec3 v, int n) -> vec3 {
                expects n < 10
                out = vec3(v.x * t, 2, v.y)
                out.z = out.z / (t * t + 1)
                when n > 2 and t > 1 { out = out * (t * 0.5) }
                when n == 1 { out.x = 3 }
                return -out + v * as_float(as_int(t))
            }
            def late(float a, float b) -> float {
                count k below 3 { b = b * 0.5 + a * a }
                return b
            }
            memory { answers = 40 float PACKED
                xs = 3 float PACKED }
            def fill() {
                each xs as x at i { x = as_float(i + 1) }
                each answers as me at i where i < 3 { me = d cost(xs.i) / d x }
                up = d height(vec3(3, 4, 0)) / d p
                answers.3 = up.x
                answers.4 = up.y
                answers.5 = up.z
                answers.6 = d2 cost(3) / d x2
                answers.7 = d two(2, 3) / d a
                answers.8 = d two(2, 3) / d b
                answers.9 = d2 two(2, 3) / d a d b
                answers.10 = d2 two(2, 3) / d b2
                t = d turn(2, vec3(5, 6, 7), 3) / dt
                answers.11 = t.x
                answers.12 = t.y
                answers.13 = t.z
                t = d turn(2, vec3(5, 6, 7), 1) / dt
                answers.14 = t.x
                answers.15 = t.z
                answers.16 = d late(3, 1) / d a
                answers.17 = d late(3, 1) / d b
                answers.18 = d tools.half(8) / d x + d tools.twice(2) / d x
                best = 1.0
                count k below 9 { best = best - (d spring(best) / d damper) / (d2 spring(best) / d damper2) }
                answers.19 = d spring(best) / d damper
                answers.20 = spring(best) - spring(best * 1.01)
                answers.21 = spring(best) - spring(best * 0.99)
                answers.22 = d spring(5) / d damper - (spring(5.01) - spring(4.99)) * 50
            }
            def answer(int i) -> float { return answers.i }"""
    TOOLS = """constant slow = 3
            def half(float x) -> float { return x / 2 * as_float(slow) }
            def twice(float x) -> float { return half(x * x) + d half(x) / d x * x }"""

    def test_the_slope_of_a_function(self):
        """d cost(3) / d x. Through when, count, other functions and other files, by one of many, for a vec3 at once, and the slope of a slope. With that it finds the best damper"""
        right = [1, 3.75, 6 - 1 / 9, 1.2, 1.6, -1, 2 + 2 / 27, 9 - 1 / 3, 12 + 2 / 9, 6 + 1 / 9, 4 - 4 / 27, -10, -1, 0.36, 0, 24 / 25, 6 * 1.75, 0.125, 1.5 + 7.5, 0, 0, 0, 0]
        for packed in ("", ", packed by field", ", on gpu"):
            with self.subTest(packed), tempfile.TemporaryDirectory() as folder:
                source = {"main": self.SLOPES.replace(" PACKED", packed), "tools": self.TOOLS}
                done = build_and_run(Path(folder), *compile_text(source, "t"), "t_fill(); for (int i = 0; i < 23; i++) printf(\"%g \", t_answer(i));")
                self.assertEqual(done.stderr, "")
                found = [float(x) for x in done.stdout.split()]
                for number, (one, wanted) in enumerate(zip(found, right, strict=True)):
                    self.assertAlmostEqual(one, wanted, delta=2e-3, msg=str(number))
                self.assertLess(found[20], 1e-6)
                self.assertLess(found[21], 1e-6)

    def test_the_slope_by_a_double_and_by_one_of_many(self):
        """d rosen(x, y) / d x with doubles, and d g(ys, t) / d ys.j: how fast g changes when ys.j does, through a count and another function. That is a column of a Jacobian"""
        source = """memory { ys = room for 3 double
                fs = room for 3 float
                out = 9 double
                floats = 3 float }
            def rosen(double x, double y) -> double { return (1.0 - x) * (1.0 - x) + 100.0 * (y - x * x) * (y - x * x) }
            def g(many double y, double t, int i) -> double {
                total = as_double(0)
                count k below count(y) { total = total + y.k * y.k * as_double(k + 1) }
                return total * t + y.(i) * first_times(y, i)
            }
            def first_times(many double y, int i) -> double { return y.i * y.0 }
            def h(many float y, int i) -> float { return y.i * y.i * y.0 }
            def fill() {
                add 1.5 to ys
                add -2.0 to ys
                add 0.5 to ys
                add 1.5 to fs
                add 2.5 to fs
                add 3.0 to fs
                out.0 = d rosen(as_double(-1.2), as_double(1)) / d x
                out.1 = d2 rosen(as_double(-1.2), as_double(1)) / d x d y
                out.2 = d2 rosen(as_double(-1.2), as_double(1)) / d x2
                count j below 3 { out.(j + 3) = d g(ys, as_double(2), 1) / d y.j }
                count j below 3 { floats.j = d h(fs, 1) / d y.j }
            }
            def answer(int i) -> double { return out.i }
            def answer_float(int i) -> float { return floats.i }"""
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(source, "t"), 't_fill(); printf("%.17g %.17g %.17g ", t_answer(0), t_answer(1), t_answer(2)); for (int i = 3; i < 6; i++) printf("%.17g ", t_answer(i)); '
                                 'for (int i = 0; i < 3; i++) printf("%g ", t_answer_float(i));')
        self.assertEqual(done.stderr, "")
        self.assertEqual([float(x) for x in done.stdout.split()], [-2 * 2.2 - 400 * -1.2 * (1 - 1.44), 480.0, 2 - 400 * (1 - 3 * 1.44), 10, -22, 6, 6.25, 7.5, 0])
        refuses(self, {"def g(many double y, double x) -> double { return y.0 * x }\ndef f(many double y) -> double { return d2 g(y, as_double(1), 0) / d y d x }": "a slope by one of many goes alone",
                      "def g(many double y) -> double { return y.0 }\ndef f(many double y) -> double { return d g(y) / d y }": "a slope by one of many says which one: d cost(ys) / d ys.k"})

    WRONG_BEFORE = """memory { out = 8 float
    ys = room for 3 float
    xs = 2 float
    bs = 2 float
    mistake = float
    w = 2 by 2 weight
    gaps = 2 float
    used = int
    mistake2 = float }
layout weight { float is
 float matters }
def think2() {
    each gaps as h at r {
        h = 0.0
        when r < used {
            gap = w.r.0.is - 1.0
            h = h + gap * gap
            gap2 = w.r.1.is - 1.0
            h = h + gap2 * gap2
        }
    }
    mistake2 = gaps.0 + gaps.1
}
def f1(float x) -> float { return as_float(x) * x }
def f2(float x) -> float { return as_float(as_double(x) * as_double(x)) }
def g(float a, bool b) -> float {
    r = a
    when b { r = a * 2.0 }
    return r
}
def f3(float x) -> float { return g(x, x > 1.0) }
def f5(many float zs) -> float {
    t = 0.0
    in order zs as z { t = t + z * z }
    return t
}
def f5b(many float zs) -> float {
    t = 0.0
    in order zs as z at i where i > 0 { t = t + z * z * as_float(i) }
    return t
}
def f6(many float zs) -> float { return sum(zs) * 3.0 }
def think() { mistake = as_float(xs.0) * xs.0 + xs.1 * as_float(xs.1 * 2.0) }
def fill() {
    add 1.0 to ys
    add 2.0 to ys
    add 3.0 to ys
    out.0 = d f1(3) / d x
    out.1 = d f2(3) / d x
    out.2 = d f3(2) / d x
    out.3 = d f5(ys) / d zs.1
    out.4 = d f6(ys) / d zs.1
    out.5 = d f5b(ys) / d zs.2
    out.6 = d f5b(ys) / d zs.0
    xs.0 = 3.0
    xs.1 = 0.5
    bs = d mistake / d xs after think()
    used = 2
    w.0.0.is = 0.5
    w.0.1.is = 2.0
    w.1.0.is = 8.0
    w.1.1.is = 1.5
    w.matters = d mistake2 / d w.is after think2()
}
def answer(int i) -> float { return out.i }
def blame(int i) -> float { return bs.i }
def each_blame(int i) -> float { return w.(i / 2).(rest(i, 2)).matters }"""

    def test_slopes_that_were_wrong(self):
        """docs/review-slopes.md 1 to 4: as_float of a float, a question given to a call, by one of many through in order and sum, forward and back, and g = g + x
        twice in a row of an each on the way back. Against a finite difference"""
        h = 1e-3
        ys = [1.0, 2.0, 3.0]
        moved = lambda f, k: (f([y + h * (i == k) for i, y in enumerate(ys)]) - f([y - h * (i == k) for i, y in enumerate(ys)])) / (2 * h)
        finite = lambda f, x: (f(x + h) - f(x - h)) / (2 * h)
        f5 = lambda zs: sum(z * z for z in zs)
        f5b = lambda zs: sum(z * z * i for i, z in enumerate(zs) if i > 0)
        mistake = lambda x0, x1: x0 * x0 + x1 * x1 * 2
        right = [finite(lambda x: x * x, 3), finite(lambda x: x * x, 3), finite(lambda x: x * 2 if x > 1 else x, 2), moved(f5, 1), moved(lambda zs: 3 * sum(zs), 1),
                 moved(f5b, 2), moved(f5b, 0), 0, finite(lambda x: mistake(x, 0.5), 3), finite(lambda x: mistake(3, x), 0.5)] + [finite(lambda x: (x - 1) ** 2, v) for v in (0.5, 2.0, 8.0, 1.5)]       # g = g + gap * gap twice in an each: once each
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(self.WRONG_BEFORE, "t"), 't_fill(); for (int i = 0; i < 8; i++) printf("%g ", t_answer(i)); printf("%g %g ", t_blame(0), t_blame(1)); for (int i = 0; i < 4; i++) printf("%g ", t_each_blame(i));')
        self.assertEqual(done.stderr, "")
        for number, (one, wanted) in enumerate(zip([float(x) for x in done.stdout.split()], right, strict=True)):
            self.assertAlmostEqual(one, wanted, delta=1e-3, msg=str(number))
        refuses(self, {"memory { ns = 3 int\n bs = 3 float\n mistake = float }\ndef think() { mistake = as_float(ns.0 * ns.1) }\ndef go() { bs = d mistake / d ns after think() }": "only a float has a slope"})

    WITHOUT_SLOPE = """layout cell { float out }
memory {
    xs = 2 float
    ts = 2 cell
    bs = 2 float
    cs = 2 float
    mistake = float
    mistake2 = float
    seen = float
    masked = int
}
def think() { mistake = xs.0 * xs.0 + without slope (xs.1 * xs.0) + xs.1 * without slope xs.1 }
def think2() {
    each ts as t at i { out = xs.i * xs.i }
    mistake2 = ts.0.out + without slope ts.1.out
}
def fill() {
    xs.0 = 3.0
    xs.1 = 0.5
    bs = d mistake / d xs after think()
    cs = d mistake2 / d xs after think2()
    think()
    seen = mistake
    slope = 2
    masked = 7 without slope
}
def answer(int i) -> float { return bs.i }
def other(int i) -> float { return cs.i }
def value() -> float { return seen }
def bits() -> int { return masked }"""

    def test_without_slope(self):
        """without slope x: the same value, and the way back stops there (stop-gradient, detach). x without bit(3) is still the bits"""
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(self.WITHOUT_SLOPE, "t"),
                                 't_fill(); printf("%g %g %g %g %g %d", t_answer(0), t_answer(1), t_other(0), t_other(1), t_value(), t_bits());')
        self.assertEqual(done.stderr, "")
        self.assertEqual(done.stdout.split(), ["6", "0.5", "6", "0", "10.75", "5"])          # 9 + 1.5 + 0.25, and by xs.0 only 2 xs.0
        refuses(self, {"memory { x = float }\ndef f() { x = without slope }": "without slope of what?",
                       "memory { x = float }\ndef f() { x = 2 * (without slope) }": "without slope of what?",
                       "def g(float x) -> float { return without slope x * x }\ndef f() -> float { return d g(3) / d x }": "its slope is asked for"})

    NET = """layout weight { float is
 float matters }
layout cell { float out }
memory {
    inputs = 8 float
    wanted = 4 float
    hidden = 12 cell
    outs = 4 float
    to_hidden = 9 weight
    to_out = 4 weight
    mistake = float
}
def bent(float x) -> float { return x / (1 + root(x * x + 0.01)) }
def fill() {
    each inputs as x at i { x = as_float(rest(i / 2 / (1 + rest(i, 2)), 2)) }          // 00 10 01 11
    each wanted as w at e { w = as_float(rest(e + e / 2, 2)) - 0.5 }                   // xor
    each to_hidden as me at i { is = as_float(rest(i * 7, 5)) * 0.3 - 0.55 }
    each to_out as me at i { is = as_float(rest(i * 3, 4)) * 0.4 - 0.5 }
}
def think() {
    each hidden as h at i {
        unit = rest(i, 3)
        e = i / 3
        w = unit * 3 + 2
        total = to_hidden.w.is
        count k below 2 {
            a = e * 2 + k
            v = unit * 3 + k
            total = total + inputs.a * to_hidden.v.is
        }
        when total < 0 { total = 0.0 }
        out = total
    }
    each outs as o at e {
        total = to_out.3.is
        count k below 3 {
            c = e * 3 + k
            total = total + hidden.c.out * to_out.k.is
        }
        o = bent(total)
    }
    total = 0.0
    in order outs as o at e {
        gap = o - wanted.e
        total = total + gap * gap
    }
    mistake = total / 4.0
}
def learn() {
    to_hidden.matters = d mistake / d to_hidden.is after think()
    to_out.matters = d mistake / d to_out.is after think()
}
def loss() -> float { return mistake }
def train() {
    count n below 300 {
        learn()
        each to_hidden as me { is = is - matters * 0.5 }
        each to_out as me { is = is - matters * 0.5 }
    }
    think()
}
def nudge(int k, float by) { to_hidden.k.is = to_hidden.k.is + by }
def nudge_out(int k, float by) { to_out.k.is = to_out.k.is + by }
def hidden_blame(int k) -> float { return to_hidden.k.matters }
def out_blame(int k) -> float { return to_out.k.matters }
"""
    FROM_TWO_SIDES = r"""t_fill(); t_learn();
        for (int k = 0; k < 13; k++) {
            float said = k < 9 ? t_hidden_blame(k) : t_out_blame(k - 9);
            if (k < 9) t_nudge(k, 1e-3f); else t_nudge_out(k - 9, 1e-3f);
            t_think(); float more = t_loss();
            if (k < 9) t_nudge(k, -2e-3f); else t_nudge_out(k - 9, -2e-3f);
            t_think(); float less = t_loss();
            if (k < 9) t_nudge(k, 1e-3f); else t_nudge_out(k - 9, 1e-3f);
            printf("%.7f %.7f\n", said, (more - less) / 2e-3f); }"""

    def test_the_blame_of_every_weight(self):
        """to_hidden.matters = d mistake / d to_hidden.is after think(): a small network with a bend that cuts off below 0, and what the compiler says about every weight is what moving it a little does.
        By one number it is the same as the slope d g(x) / d x of slopes.py"""
        for packed in ("", ", packed by field"):
            with self.subTest(packed), tempfile.TemporaryDirectory() as folder:
                source = self.NET.replace("12 cell", "12 cell" + packed).replace("9 weight", "9 weight" + packed)
                done = build_and_run(Path(folder), *compile_text(source, "t"), self.FROM_TWO_SIDES)
                self.assertEqual(done.stderr, "")
                pairs = [[float(x) for x in line.split()] for line in done.stdout.split("\n") if line]
                self.assertEqual(len(pairs), 13)
                self.assertGreater(max(abs(said) for said, _ in pairs), 0.1)
                self.assertEqual(sum(said == 0 for said, _ in pairs), 4)            # the cut off cell, and what only that sees
                for said, real in pairs:
                    self.assertAlmostEqual(said, real, delta=1e-4)
                done = build_and_run(Path(folder), *compile_text(source, "t"), 't_fill(); t_think(); printf("%g ", t_loss()); t_train(); printf("%g", t_loss());')
                before, after = (float(x) for x in done.stdout.split())
                self.assertGreater(before, 0.25)
                self.assertLess(after, 0.001)                                       # it learned xor
        one_by_one = """memory { xs = 4 float
                ys = 4 float
                mistake = float
                blames = 4 float
                slopes = 4 float }
            def g(float x) -> float {
                y = root(x * x + 1) - x / (2 + x * x)
                when y < 1 { y = y * 0.5 }
                return -y * y
            }
            def fill() { each xs as x at i { x = as_float(i) * 0.7 - 1 } }
            def think() {
                each ys as y at i { y = g(xs.i) }
                total = 0.0
                count i below 4 { total = total + ys.i * 3.0 - 1.0 }
                mistake = total
            }
            def go() {
                fill()
                blames = d mistake / d xs after think()
                each slopes as s at i { s = d g(xs.i) / d x * 3.0 }
            }
            def read(int i) -> float { return blames.i - slopes.i }
            def size(int i) -> float { return slopes.i }"""
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(one_by_one, "t"), "t_go(); for (int i = 0; i < 4; i++) printf(\"%g %g \", t_read(i), t_size(i));")
        found = [float(x) for x in done.stdout.split()]
        self.assertEqual(found[0::2], [0, 0, 0, 0])
        self.assertGreater(min(abs(x) for x in found[1::2]), 0.01)

    def test_the_way_back_on_all_cores(self):
        """pulls.py turns the way back through an each around: every weight adds up what its rows send. The same bits as row by row, packed or not,
        with a step that is a constant, a loop from 1 and a when that cuts off"""
        import compiler.pulls as pulls
        source = """constant cells = 3
            layout weight {
                float is
                float matters
            }
            layout cell { float out }
            memory {
                xs = 8 float
                wanted = 4 float
                hidden = 12 cell
                outs = 4 float
                to_hidden = 12 weight
                to_out = 4 weight
                mistake = float
            }
            def bend(float x) -> float { return x / (1 + root(x * x + 0.01)) }
            def fill() {
                each xs as x at i { x = as_float(rest(i * 7, 5)) * 0.3 - 0.6 }
                each wanted as x at i { x = as_float(rest(i * 3, 4)) * 0.25 - 0.3 }
                each to_hidden as me at i { is = as_float(rest(i * 3, 7)) * 0.2 - 0.5 }
                each to_out as me at i { is = as_float(rest(i * 5, 9)) * 0.15 - 0.55 }
            }
            def think() {
                each hidden as h at i {
                    s = i / (cells * 1)
                    c = rest(i, cells * 1)
                    b = c * 3
                    total = to_hidden.b.is
                    count k from 1 to 2 {
                        a = s * 2 + k - 1
                        v = c * 3 + k
                        total = total + xs.a * to_hidden.v.is
                    }
                    when total < 0 { total = total * 0.25 }
                    out = bend(total)
                }
                each outs as o at e {
                    total = to_out.3.is
                    count c below cells {
                        a = e * cells + c
                        total = total + hidden.a.out * to_out.c.is
                    }
                    o = total
                }
                total = 0.0
                in order outs as o at e {
                    gap = o - wanted.e
                    total = total + gap * gap
                }
                mistake = total / 4.0
            }
            def train() {
                count r below 5 {
                    to_hidden.matters = d mistake / d to_hidden.is after think()
                    to_out.matters = d mistake / d to_out.is after think()
                    each to_hidden as me { is = is - matters * 0.3 }
                    each to_out as me { is = is - matters * 0.3 }
                }
            }
            def b1(int k) -> float { return to_hidden.k.matters }
            def b2(int k) -> float { return to_out.k.matters }"""
        main = 't_fill(); t_train(); for (int k = 0; k < 12; k++) printf("%a ", t_b1(k)); for (int k = 0; k < 4; k++) printf("%a ", t_b2(k));'
        for packed in ("", ", packed by field"):
            with self.subTest(packed):
                program = source.replace("12 cell", "12 cell" + packed).replace("12 weight", "12 weight" + packed)
                said = []
                try:
                    for turn in (False, True):
                        pulls.TURN = turn
                        with tempfile.TemporaryDirectory() as folder:
                            c_text = compile_text(program, "t")
                            said.append(build_and_run(Path(folder), *c_text, main).stdout)
                        self.assertEqual("b_kept_rows_" in c_text[1], turn)
                finally:
                    pulls.TURN = True
                self.assertEqual(len(said[0].split()), 16)
                self.assertEqual(said[0], said[1])
                self.assertIn("b_kept_turned_", c_text[1])                         # the rows that one weight reads, behind each other

    def test_the_way_back_through_a_convolution(self):
        """A small convolutional network, written plainly: tables of 2 to 4 numbers in a row, sizes from constants, each conv1 as c at b, k, y, x and
        pictures.b.(y + dy).(x + dx). Every blame is what moving the weight a little does, and pulls.py turns all three way backs around (the weights by
        their own digits, and the blame of conv1 through y + dy and x + dx), with the same bits as row by row, packed or not"""
        import compiler.pulls as pulls
        main = r"""t_fill(); t_learn();
            for (int k = 0; k < 100; k++) {
                float said = t_blame(k);
                t_nudge(k, 1e-3f); t_think(); float more = t_loss();
                t_nudge(k, -2e-3f); t_think(); float less = t_loss();
                t_nudge(k, 1e-3f);
                printf("%a %.7f %.7f\n", said, said, (more - less) / 2e-3f); }
            for (int n = 0; n < 20; n++) { t_learn(); t_better(); }
            t_think(); printf("%a\n", t_loss());"""
        for packed in ("", ", packed by field"):
            with self.subTest(packed):
                program = CONV.replace("inner by inner float", "inner by inner float" + packed).replace("3 by 3 weight", "3 by 3 weight" + packed)
                said = []
                try:
                    for turn in (False, True):
                        pulls.TURN = turn
                        with tempfile.TemporaryDirectory() as folder:
                            c_text = compile_text(program, "t")
                            done = build_and_run(Path(folder), *c_text, main)
                        self.assertEqual(done.stderr, "")
                        said.append(done.stdout)
                        self.assertEqual(len(set(re.findall(r"b_kept_rows_\d+", c_text[1]))), 3 if turn else 0)
                finally:
                    pulls.TURN = True
                self.assertEqual(said[0], said[1])
                lines = said[1].split("\n")
                pairs = [[float(x) for x in line.split()[1:]] for line in lines[:100]]
                self.assertGreater(min(abs(blame) for blame, _ in pairs[:84]), 1e-4)
                for blame, real in pairs:
                    self.assertAlmostEqual(blame, real, delta=1e-3)
                self.assertLess(float.fromhex(lines[100]), 0.3)

    def test_what_a_convolution_cannot_say(self):
        for old, new, words in (("each conv1 as c at b, k, y, x {", "each conv1 as c at b, k, y {", "names after at"),
                                ("pictures.b.(y + dy).(x + dx)", "pictures.b.(y + pictures.0.(dy).0).(x + dx)", "inside the ( ) of another")):
            with self.subTest(new), self.assertRaises(CompileError) as wrong:
                compile_text(CONV.replace(old, new), "t")
            self.assertIn(words, str(wrong.exception))

    def test_the_blame_through_a_helper(self):
        """think() calls layer(l, 0.5) in a count: a helper that is given an int and a float and reads the weights itself. The compiler puts it in its place
        (layer = l, scale = 0.5, then its steps), so a net is layer(0); layer(1), and what it says about every weight is what moving it a little does"""
        source = """layout weight { float is
 float matters }
memory {
    xs = 3 float
    hidden = 6 float
    ws = 18 weight
    mistake = float
}
def fill() {
    each xs as x at i { x = as_float(i) * 0.4 - 0.3 }
    each ws as me at i { is = as_float(rest(i * 7, 11)) * 0.1 - 0.45 }
}
def layer(int l, float scale) {
    each hidden as h at i where i / 3 == l {
        c = rest(i, 3)
        total = 0.0
        count k below 3 {
            w = (l * 3 + c) * 3 + k
            seen = xs.k
            when l > 0 {
                before = k
                seen = hidden.before
            }
            total = total + seen * ws.w.is
        }
        h = total * scale
    }
}
def think() {
    count l below 2 { layer(l, 0.5) }
    total = 0.0
    count i below 3 {
        top = 3 + i
        total = total + hidden.top * hidden.top
    }
    mistake = total
}
def learn() { ws.matters = d mistake / d ws.is after think() }
def nudge(int i, float by) { ws.i.is = ws.i.is + by }
def blame(int i) -> float { return ws.i.matters }
def loss() -> float { return mistake }"""
        main = """t_fill(); t_learn();
            for (int i = 0; i < 18; i++) { float said = t_blame(i); t_nudge(i, 1e-3f); t_think(); float more = t_loss();
                t_nudge(i, -2e-3f); t_think(); float less = t_loss(); t_nudge(i, 1e-3f);
                printf("%.7f %.7f\\n", said, (more - less) / 2e-3f); }"""
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(source, "t"), main)
        self.assertEqual(done.stderr, "")
        pairs = [[float(x) for x in line.split()] for line in done.stdout.split("\n") if line]
        self.assertEqual(len(pairs), 18)
        self.assertGreater(min(abs(said) for said, _ in pairs), 1e-4)         # both layers get blame, through the helper
        for said, real in pairs:
            self.assertAlmostEqual(said, real, delta=1e-3)
        for think, words in (("count l below 2 { layer(l) }", "is given 1, and it wants 2"),):
            with self.subTest(think), self.assertRaises(CompileError) as wrong:
                compile_text(source.replace("count l below 2 { layer(l, 0.5) }", think), "t")
            self.assertIn(words, str(wrong.exception))

    def test_what_has_no_blame(self):
        start = "memory { xs = 4 float\n ys = 4 float\n mistake = float\n blames = 4 float }\n def go() { blames = d mistake / d xs after think() }\n"
        for think, words in (("def think() { mistake = xs.0 * xs.1 }", None),
                             ("def think() { choose { when xs.0 > 0 { mistake = 1.0 } otherwise { mistake = 0.0 } } }", "cannot do 'choose'"),
                             ("def think() { total = 1.0\n count i below 4 { total = total * xs.i }\n mistake = total }", "can only be added up"),
                             ("def think() { each ys as y at i { each xs as x { x = 0.0 } } }", "an each in an each"),
                             ("def think() { ys.0 = xs.0 }", "only 'mistake' can be written"),
                             ("def think() -> float { return 1.0 }", "says nothing back"),
                             ("def think() { mistake = sum_of(2) }\n def sum_of(int n) -> float { return xs.0 * as_float(n) }", "'sum_of' reads xs itself"),
                             ("def think() { mistake = twice(1) }\n def twice(int n) -> float { return sum_of(n) * 2 }\n def sum_of(int n) -> float { return xs.0 }", "'twice' reads xs itself")):
            with self.subTest(think):
                if words is None:
                    compile_text(start + think, "t")
                    continue
                with self.assertRaises(CompileError) as wrong:
                    compile_text(start + think, "t")
                self.assertIn(words, str(wrong.exception))
        for line, words in (("blames = d ys / d xs after think()", "one float in memory"), ("blames = d mistake / d nothing after think()", "should be a memory of this file")):
            with self.subTest(line), self.assertRaises(CompileError) as wrong:
                compile_text(start.replace("blames = d mistake / d xs after think()", line) + "def think() { mistake = xs.0 }", "t")
            self.assertIn(words, str(wrong.exception))

    THIN = """layout weight { float is
 float matters }
memory {
    inputs = 12 float
    wanted = 6 float
    low = 3 float
    outs = 6 float
    table = 10 weight
    a = 4 weight
    b = 2 weight
    kept = 10 float
    mistake = float
}
def fill() {
    each inputs as x at i { x = as_float(rest(i * 5, 7)) * 0.25 - 0.6 }
    each wanted as w at e { w = as_float(rest(e * 3, 5)) * 0.3 - 0.5 }
    each table as me at i { is = as_float(rest(i * 7, 9)) * 0.2 - 0.7 }
    each a as me at i { is = as_float(rest(i * 3, 5)) * 0.3 - 0.5 }
    each b as me { is = 0.0 }
}
def think() {
    each low as x at s {
        total = 0.0
        count k below 4 {
            p = s * 4 + k
            total = total + inputs.p * a.k.is
        }
        x = total
    }
    each outs as o at e {
        s = e / 2
        c = rest(e, 2)
        w = c * 5 + 4
        total = table.w.is
        count k below 4 {
            p = s * 4 + k
            v = c * 5 + k
            total = total + inputs.p * table.v.is
        }
        total = total + low.s * b.c.is
        o = total / (1 + root(total * total))
    }
    total = 0.0
    in order outs as o at e {
        gap = o - wanted.e
        total = total + gap * gap
    }
    mistake = total
}
def learn_all() {
    table.matters = d mistake / d table.is after think()
}
def learn_thin() {
    a.matters = d mistake / d a.is after think()
    b.matters = d mistake / d b.is after think()
}
def loss() -> float { return mistake }
def train_thin() {
    count n below 200 {
        learn_thin()
        each a as me { is = is - matters * 0.3 }
        each b as me { is = is - matters * 0.3 }
    }
    think()
}
def nudge(int k, float by) {
    when k < 4 { a.k.is = a.k.is + by }
    when k >= 4 {
        j = k - 4
        b.j.is = b.j.is + by
    }
}
def thin_blame(int k) -> float {
    blame = 0.0
    when k < 4 { blame = a.k.matters }
    when k >= 4 {
        j = k - 4
        blame = b.j.matters
    }
    return blame
}
def keep() {
    each kept as x at i { x = table.i.is }
    each table as me { matters = 0.0 }
}
def changed() -> int {
    n = 0
    count k below 10 { when as_bits(table.k.is) != as_bits(kept.k) { n = n + 1 } }
    return n
}
def table_blame() -> float {
    n = 0.0
    count k below 10 { n = n + table.k.matters * table.k.matters }
    return n
}
"""

    def test_thin_tables_learn_alone(self):
        """LoRA: table + b * a, and only a and b learn. The way back goes through a and b, the table gets no blame and keeps every bit, and what the
        compiler says about a and b is what moving them a little does. Two blame_of_ functions share the blame memory of what both see (back_outs)"""
        main = r"""t_fill(); t_think(); float first = t_loss();
            t_learn_all(); printf("%d ", t_table_blame() > 0);
            t_keep(); t_train_thin(); float last = t_loss();
            printf("%d %d %g %g\n", t_changed(), t_table_blame() > 0, first, last);
            t_fill(); t_nudge(4, 0.4f); t_nudge(5, -0.3f); t_learn_thin();
            for (int k = 0; k < 6; k++) {
                float said = t_thin_blame(k);
                t_nudge(k, 1e-3f); t_think(); float more = t_loss();
                t_nudge(k, -2e-3f); t_think(); float less = t_loss();
                t_nudge(k, 1e-3f);
                printf("%.7f %.7f\n", said, (more - less) / 2e-3f); }"""
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(self.THIN, "t"), main)
        self.assertEqual(done.stderr, "")
        lines = done.stdout.split("\n")
        said = lines[0].split()
        self.assertEqual(said[:3], ["1", "0", "0"])              # the table had blame once, then kept every bit and had none while a and b learned
        self.assertLess(float(said[4]), float(said[3]) * 0.5)
        pairs = [[float(x) for x in line.split()] for line in lines[1:] if line]
        self.assertEqual(len(pairs), 6)
        self.assertGreater(min(abs(said) for said, _ in pairs), 0.01)
        for said, real in pairs:
            self.assertAlmostEqual(said, real, delta=2e-3)

    def test_a_point_in_the_bits(self):
        """weights = 9 bits 8/2: read, written, added, in every kind of loop, and from another file. ./plexi test points has the rest"""
        source = {"main": """memory { weights = 9 bits 8/2
                seen = room for 9 bits 5/3
                wide = 2 bits 16/4 }
            def fill() {
                each weights as w at i { w = as_float(i) * 0.3 - 1 }
                clear seen
                in order weights as w where w > 0 { add w * 2 to seen }
                wide.0 = weights.8 * weights.8
                wide.1 = 1000
                other.fill()
            }
            def total() -> float {
                total = 0.0
                count i below count(seen) { total = total + seen.i * weights.i }
                in order other.near as x { total = total + x }
                return total + other.near.1 + wide.0 + wide.1
            }""", "other": """memory { near = 3 bits 6/2 }
            def fill() { each near as near_now at i {
                when i > 0 { near_now = main.weights.i * 0.5 } } }"""}
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(source, "t"), "t_fill(); t_fill(); printf(\"%g\", t_total());")
        self.assertAlmostEqual(float(done.stdout), 7.574951171875, delta=1e-4)

    def test_a_constant_vec3(self):
        """constant sky = vec3(0.1, 0.1, 0.2): as a whole, a part of it, from another file, in a table, in memory and on the GPU"""
        source = {"main": """constant sky = vec3(0.1, -0.5, 2)
            constant edge = vec4(1, 2, 3, 4)
            layout ball { vec3 color
                int n }
            memory { all = 3 vec3, on gpu
                balls = room for 4 ball }
            table kinds of ball { sky, 3
                vec3(1, 1, 1), 4 }
            def go() {
                each all as v at i { v = sky * as_float(i) }
                add ball(sky, 2) to balls
            }
            def answer() -> float {
                return all.2.y + edge.w + kinds.0.color.z + balls.0.color.x + other.tint.z + other.doubled().x + screen.dark.y
            }""", "other": """constant tint = vec3(1, -0.0, 3.5)
            def doubled() -> vec3 { return tint * 2 }
            def h(float sky) -> float { return sky * 2 }""", "screen": "constant dark = vec4(0, -1, 2.5, 7)"}
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(source, "t"), 't_go(); printf("%g", t_answer());')
        self.assertEqual(done.stdout, "9.6")
        refuses(self, {"constant d = vec3(1, 2, x)": "plain numbers", "constant d = vec3(1, 2)": "plain numbers", "constant d = vec3(1, 2, 3)\ndef f() -> float { return d.w }": "no field called 'w'",
                      "constant d = vec3(1, 2, 3)\ndef f() -> float {\n    d = 2.0\n    return d\n}": "already taken, by a constant"})

    WORKED_OUT = {"main": """constant step = 1.0 / 60
constant small_step = step / 4
constant whole = step * 60
constant dots = 1920 * 1080 / 2 - (3 + -2) * 4
constant far = dots * 1000000
constant same = -step
constant third = 2 / 3.0
constant close = 9.9999999999999999 * 1
constant flag = bit(4)
constant bits = flag + 1
constant speed = 100 km/h
memory { rows = bits by 2 float
    out = 9 double
    n = int64 }
def go() {
    out.0 = as_double(step)
    out.1 = as_double(small_step)
    out.2 = as_double(whole)
    out.3 = as_double(same)
    out.4 = as_double(third)
    out.5 = as_double(close)
    out.6 = as_double(count(rows))
    out.7 = as_double(other.half)
    out.8 = as_double(other.area)
    n = far
}
def a_step() -> float { return step }
def many() -> int { return dots }
""", "other": """constant wide = 10
constant area = wide * wide
constant half = 1.0 / 2
constant step = 3
"""}

    def test_a_constant_worked_out(self):
        """constant step = 1.0 / 60: exactly, and then 15 digits that count. From constants above it, as a size of memory, from another file, and when main sets a number it is made of"""
        import selfhost
        import vm
        from compiler import middle, understand
        wanted = [0.0166666666666667, 0.00416666666666667, 1.0, -0.0166666666666667, 0.666666666666667, 10.0, 34.0, 0.5, 100.0]
        ours = middle.lower(understand(selfhost.source())).text()
        for source, area in ((self.WORKED_OUT, 100.0), ({**self.WORKED_OUT, "main": "constant other.wide = 7\n" + self.WORKED_OUT["main"]}, 49.0)):
            made, _ = selfhost.compiled(ours, source)
            self.assertTrue(made.startswith("middle"), made[:300])
            for text in (middle.lower(understand(source)), made):
                machine = vm.Machine(text, home="/dev/null")
                machine.call("go")
                self.assertEqual(list(struct.unpack("<9d", struct.pack("<18I", *(v & 0xffffffff for v in machine.raw("out"))))), wanted[:-1] + [area])
                self.assertEqual(struct.unpack("<q", struct.pack("<2I", *(v & 0xffffffff for v in machine.raw("n"))))[0], 1036796000000)
                self.assertEqual(machine.call("many"), 1036796)
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(self.WORKED_OUT, "t"), 'printf("%d %d", t_a_step() == 1.0f / 60.0f, t_many());')
        self.assertEqual(done.stdout, "1 1036796")
        wrong = {"constant d = 1 / 60": "something is left over", "constant d = 1.0 / 0": "nothing can be divided by 0", "constant d = 2 * later\nconstant later = 3": "no constant 'later' above this line",
                 "constant a = 2.6 m\nconstant d = a / 2": "has a unit", "constant d = 2 *": "worked out from numbers", "constant d = (2 + 3": "", "constant d = 2 + 3)": "worked out from numbers",
                 "constant d = 1234567890123456789 * 2": "more digits than can be worked out", "constant d = 2 * \"a\"": "", "constant a = true\nconstant d = a + 1": "no constant 'a'"}
        refuses(self, wrong)
        for source in wrong:
            with self.subTest(ours=source):
                self.assertFalse(selfhost.compiled(ours, source)[0].startswith("middle"))

    def test_leave(self):
        """leave: what is refused, that it still can be a name, and a slope through it. test_selfhost runs it everywhere"""
        import vm
        from compiler import middle, understand
        cost = """def cost(float x) -> float {
            t = 0.0
            count i below 9 {
                when i == 3 { leave }
                t = t + x * x
            }
            return t
        }
        def f(float x) -> float { return d cost(x) / d x }
        def g(int leave) -> int { return leave + 1 }"""
        machine = vm.Machine(middle.lower(understand(cost)), home="/dev/null")
        self.assertEqual((machine.call("f", 2.0), machine.call("g", 2)), (12.0, 3))
        refuses(self, {"def f() { leave }": "here is none to leave", "memory { a = 3 int }\ndef f() { each a as x { leave } }": "here is none to leave",
                       "def f() { count i below 3 {\n leave\n b = 1\n } }": "must be the last line"})

    def test_layouts_of_their_file(self):
        """A file's own layout first, and physics.spring for the one of another file. What is refused, in both compilers. test_selfhost runs it everywhere"""
        import selfhost
        from compiler import middle, understand
        spring = "layout spring { float k }\ndef stiff(spring s) -> float { return s.k }\n"
        three = {"physics": spring, "other": spring}
        which = "other and physics each have a layout 'spring', so write which one: other.spring or physics.spring"
        wrong = [({"main": "memory { b = spring }", **three}, which), ({"main": "def f(spring s) -> float { return s.k }", **three}, which),
                 ({"main": "def f() { b = spring(2) }", **three}, which), ({"main": "def f() { b = spring }", **three}, which), ({"main": "layout bag { spring one }", **three}, which),
                 ({"main": "layout spring { int n }\ndef f() { a = physics.stiff(spring(2)) }", "physics": spring}, "expected physics.spring but this is spring"),
                 ({"main": "layout spring { int n }\ndef f(spring s) -> float { return physics.stiff(s) }", "physics": spring}, "expected physics.spring but this is spring"),
                 ({"main": "layout spring { int n }\nlayout spring { int m }", "physics": spring}, "already taken"),
                 ({"main": "memory { a = physics.sprong }", "physics": spring}, None), ({"main": "outside c { def f(spring s) }\nlayout spring { int n }", "physics": "outside d { def g(spring s) }\n" + spring}, None)]
        fine = [{"main": "def spring(int n) -> int { return n }\ndef f() -> float {\n a = spring(2)\n b = physics.spring(1.5)\n return b.k }", "physics": spring},
                {"main": "memory { a = physics.spring\n b = other.spring }\ndef f() { a = physics.spring(1) }", **three},
                {"main": "memory { a = 3 spring }\ndef f() { a.1 = spring(1) }", "physics": spring},                                # one, so its bare name is enough, as always
                {"main": "def f() { physics.go() }", "other": "layout spring { int n }\n", "physics": spring + "memory { a = 3 spring }\ndef go() { a.1 = spring(1.5) }"},
                {"main": "memory { spring = int }\ndef f() { spring = 3 }", "physics": spring}]
        ours = middle.lower(understand(selfhost.source())).text()
        for source, message in wrong:
            with self.subTest(wrong=source["main"]):
                with self.assertRaises(CompileError) as caught:
                    compile_text(source, "t")
                said = selfhost.compiled(ours, source)[0].strip()
                self.assertFalse(said.startswith("middle"))
                if message:
                    self.assertIn(message, str(caught.exception))
                    self.assertEqual(said, str(caught.exception))
        for source in fine:
            with self.subTest(fine=source["main"]):
                compile_text(source, "t")
                self.assertTrue(selfhost.compiled(ours, source)[0].startswith("middle"))

    def test_changes_and_answers(self):
        """def take(int n) changes -> int: its call is the whole right side of a line of its own. What is refused, in both compilers and in the same words. test_selfhost runs it everywhere"""
        import selfhost
        from compiler import middle, understand
        mine = "memory { at = int\n xs = 4 int\n out = room for 50 byte }\ndef take(int n) changes -> int {\n    at = at + n\n    return at\n}\n"
        before = mine + "def plain(int n) -> int { return n }\n"
        alone = "its call is the whole right side of a line of its own"
        both = {"def go() { n = take(3) + 1 }": alone, "def go() { n = -take(3) }": alone, "def go() { n = (take(3)) }": alone, "def go() { take(3) }": alone,
                "def go() { xs = 1 where take(3) > 2 }": alone, "def go() { in order xs as x where x > take(1) { at = x } }": alone,
                "def go() { each xs as x { x = take(3) } }": alone, "def go() { each xs as x {\n when x > 1 {\n n = take(3)\n x = n } } }": alone,
                "def go() {\n promises take(3) > 1\n at = 1 }": alone, "def go() {\n expects take(3) > 1\n at = 1 }": alone, "def go() { n = d take(3) / d n }": alone,
                "def go() { n = sum(take(3)) }": alone, "def go() { n = sum over j below 4 of take(j) }": alone, "def go() { n = plain(take(3)) }": alone,
                "def go() { n = take(take(3)) }": alone, "def go() { xs.(take(1)) = take(2) }": alone, "def go() { xs.(take(1)) = 2 }": alone,
                "def go() changes -> int { return take(3) }": alone, "def go() -> int { return take(3) }": alone, "def go() { when take(3) > 1 { at = 2 } }": alone,
                "def go() { repeat until take(3) > 1 { at = 2 } }": alone, "def go() { count i below take(3) { at = 2 } }": alone, "def go() { xs = take(3) where xs > 1 }": alone,
                "def f() changes -> int { at = 1 }": "'f' must end with a return", "def f() changes -> int {\n when at > 1 { return 2 }\n return 1 }": "return must be the last line",
                "def f() changes -> text { return \"a\" }": "returning text is not built yet", "def f() changes -> int { return 1.5 }": "expected int but this is float",
                "def f() changes -> int": "and then comes what it gives back", "def take(float x) -> float { return x }": "only one says changes ->",
                "def take(float x) changes -> float { return x }": "give back different things", "def f() changes -> int {\n n = f()\n return n }": "ends up calling itself",
                "def f(text w) changes -> int {\n at = count(w)\n return at }\ndef go() { n = f(part(out, 0, 1)) }": "a part can only go to a function that returns a value"}
        theirs = {  # who may change memory: the words of the two are not the same there
            "a function with -> never changes memory": before + "def go() -> int {\n n = take(3)\n return n }",
            "a file that does not say use": {"main": "def go() { b.go() }\n", "a": mine, "b": "def go() { n = a.take(3) }\n"},
            "files that run together": {"main": "def go() { together {\n a.update()\n b.update() } }\n", "a": mine + "def update() { n = take(1) }\n",
                                        "b": "use a\nmemory { seen = int }\ndef update() {\n seen = 1\n n = a.take(3) }\n"},
            "another file, in more maths": {"main": "def go() { n = a.take(3) * 2 }\n", "a": mine}}
        fine = ["def changes(int changes) -> int { return changes }", {"main": "def go() { b.go() }\n", "a": mine, "b": "use a\ndef go() { n = a.take(3) }\n"},
                "outside lib { def now() -> int }\n" + mine + "def took() changes -> int { return now() }\ndef go() { n = took() }",
                {"main": "def take(int n) -> int { return n * 2 }\ndef go() {\n n = a.take(3)\n m = take(2) + n }\n", "a": "contract { shows take }\n" + mine},
                {"main": "def start() { together {\n a.update()\n b.update() } }\n", "a": mine + "def update() {\n n = take(1)\n at = at + n }\n", "b": "memory { seen = int }\ndef update() { seen = a.at }\n"}]
        ours = middle.lower(understand(selfhost.source())).text()
        for code, message in both.items():
            with self.subTest(code=code):
                with self.assertRaises(CompileError) as caught:
                    compile_text(before + code, "t")
                self.assertIn(message, str(caught.exception))
                self.assertEqual(selfhost.compiled(ours, before + code)[0].strip(), str(caught.exception))
        for what, source in theirs.items():
            with self.subTest(what=what):
                with self.assertRaises(CompileError):
                    compile_text(source, "t")
                self.assertFalse(selfhost.compiled(ours, source)[0].startswith("middle"))
        for source in fine:
            with self.subTest(fine=source):
                compile_text(source, "t")
                self.assertTrue(selfhost.compiled(ours, source)[0].startswith("middle"))

    def test_a_story_waits_for_an_answer(self):
        """n = got(3) in a story, which goes on after a wait, in a file that also clears its news each turn"""
        import selfhost
        import vm
        from compiler import middle, understand
        source = {"main": "constant step = 0.1\ndef start() { s.go() }\n", "s": """memory { at = int
            seen = int
            turns = int }
            def got(int n) changes -> int {
                at = at + n
                return at
            }
            story adds() {
                wait 1
                count i below 3 {
                    n = got(3 + i)
                    wait 1
                    seen = seen * 100 + n
                }
            }
            def go() { adds() }
            def update() { turns = turns + 1 }"""}
        ours = middle.lower(understand(selfhost.source())).text()
        for text in (middle.lower(understand(source)), selfhost.compiled(ours, source)[0]):
            machine = vm.Machine(text, home="/dev/null")
            machine.call("start")
            for _ in range(60):
                machine.call("update", 0.1)
            self.assertEqual(list(machine.raw(next(n for n in machine.memories if n.endswith("seen")))), [30712])

    def test_a_constant_bool(self):
        """constant varied = false: a switch at the top of a file, in a when, in an each, from another file and as a value"""
        source = {"main": """constant varied = false
            constant loud = true
            memory { all = 4 int
                n = int }
            def go() {
                when not varied and loud { n = 3 }
                each all as v at i {
                    v = i
                    when other.doubled { v = i * 2 }
                }
            }
            def answer() -> int { return n + all.3 + as_int(loud) + as_int(varied) + as_int(same(varied)) }
            def same(bool b) -> bool { return b == varied }""", "other": "constant doubled = true"}
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(source, "t"), 't_go(); printf("%d", t_answer());')
        self.assertEqual(done.stdout, "11")
        refuses(self, {"constant d = maybe": "true or false", "constant d = true\ndef f() -> int { return d + 1 }": "",
                       "constant d = false\ndef f() {\n    d = true\n}": "already taken, by a constant"})

    def test_where_number_is_number(self):
        """A field and a variable with the same name: if the item has a name, it.number is the field and number the variable"""
        source = """layout orc { int number
                float life }
            memory { orcs = room for 9 orc }
            def go(int number) {
                count i below 5 { add orc(i, as_float(i) * 10) to orcs }
                each orcs as o where o.number == number { life = 100 }
            }
            def answer(int number) -> float {
                out = 0.0
                find orcs as o where o.number == number { out = o.life }
                in order orcs as o where o.number > number { out = out + o.life + as_float(number) }
                return out + orcs.3.life
            }"""
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(source, "t"), 't_go(3); printf("%g", t_answer(3));')
        self.assertEqual(done.stdout, "243")
        refuses(self, {"def g(int number) -> float {\n    out = 0.0\n    find orcs as o where number == number { out = o.life }\n    return out\n}": "as it where it.number == number"},
                     "layout orc { int number\n float life }\nmemory { orcs = room for 9 orc }\n")

    def test_where_p_term_is_term(self):
        """Inside each, a where about another row: once it says p.term, a bare term is the own field of the row that each is busy with.
        Without p.term in it, a bare name is a field of p, as everywhere in a where. examples/raft counted old votes before this"""
        source = """layout ship { int term
                int got
                int other }
            layout note { int term
                int to }
            memory {
                ships = room for 3 ship
                notes = room for 9 note
            }
            def go() {
                count i below 3 { add ship(i + 1, 0, 0) to ships }
                add note(1, 0) to notes
                add note(2, 0) to notes
                add note(2, 1) to notes
                add note(2, 1) to notes
                add note(9, 2) to notes
                add note(3, 2) to notes
                each ships as me at i {
                    in order notes as p where p.to == i and p.term == term { got = got + 1 }
                    in order notes as p where to == i and term == 2 { other = other + 1 }
                }
            }
            def answer() -> int { return ships.0.got * 100000 + ships.1.got * 10000 + ships.2.got * 1000 + ships.0.other * 100 + ships.1.other * 10 + ships.2.other }"""
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(source, "t"), 't_go(); printf("%d", t_answer());')
        self.assertEqual(done.stdout, "121120")

    def test_a_function_and_a_layout_with_the_same_name_inside(self):
        """group in the file chart is chart_group inside, and that can be a layout too"""
        source = {"main": "layout chart_group { int a }\nmemory { all = 3 chart_group }\ndef go() { all.1.a = 4 }\ndef answer() -> int { return chart.group() + all.1.a }",
                  "chart": "def group() -> int { return 3 }"}
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(source, "t"), 't_go(); printf("%d", t_answer());')
        self.assertEqual(done.stdout, "7")

    def test_only_some_rows(self):
        """mean(people.age where town == 3): only those rows go to the function. And two times in one line, and what is around it can be anything."""
        source = {"main": """layout person { int town
                vec3 at
                float age }
            memory { people = room for 90 person
                xs = 9 float
                out = 9 float }
            def mean(many float all) -> float { return sum(all) / as_float(count(all)) }
            def go() {
                count k below 90 { add person(rest(k, 3), vec3(1, as_float(k), 0), as_float(k)) to people }
                each xs as x at i { x = as_float(i) }
                count t below 3 { out.t = mean(people.age where people.town == t and (age > 10 or town == 2)) }
                out.3 = mean(people.at.y where age < 10) + mean(shop.prices where shop.prices > 2) * 100
                when count(people where town == 1) == 30 { out.4 = sum(xs where not (xs > 3)) }
                out.5 = shop.dearest(4)
            }
            def read(int i) -> float { return out.i }""",
                  "shop": """memory { prices = 5 float }
            def dearest(int n) -> float { return as_float(n) }
            def fill() { each prices as x at i { x = as_float(i) } }"""}
        source["main"] = source["main"].replace("each xs as x", "shop.fill()\n each xs as x")
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(source, "t"), "t_go(); for (int i = 0; i < 6; i++) printf(\"%g \", t_read(i));")
        self.assertEqual((done.stderr, done.stdout.split()), ("", "49.5 50.5 45.5 354.5 6 4".split()))
        for code, words in (("repeat until sum(value where value > 3) > 0 { }", "done once"), ("choose { when true { } when sum(value where value > 3) > 0 { } otherwise { } }", "done once"),
                            ("value.0 = sum(k where k > 3)", "many rows"), ("value.0 = as_int(sum(things.nothing where health > 3))", "no field 'nothing'")):
            with self.subTest(code=code), self.assertRaises(CompileError) as wrong:
                compile_text(BASE.replace("PACKING", "item") + "def f() { k = 1\n " + code + " }", "t")
            self.assertIn(words, str(wrong.exception))

    def test_many_for_functions(self):
        """A function gets a whole group, or one field of it. In both packings, also through another function, and names never get in each other's way."""
        tools = """def mean(many float all) -> float { expects count(all) > 0
                return sum(all) / as_float(count(all)) }
            def spread(many float all) -> float { middle = mean(all)
                total = 0.0
                in order all as x at i { total = total + (x - middle) * (all.i - middle) }
                return root(total / as_float(count(all))) }
            def best(many vec3 all) -> int { which = -1
                find all as it at i where it.y > 2 nearest -it.y { which = i } otherwise { }
                return which }
            def squares(many float all) -> float { return sum(all * all) }
            def wide(many vec3 all) -> float { return sum(all.x) + all.1.z }
            def moods(many orc all, float from_) -> int { n = 0
                in order all as one where mood > from_ and one.i < 4 { n = n + 1 }
                count i below count(all) { when all.i.i == i { n = n + 10 } }
                return n }
            """.replace("from_", "low")
        for packing in ("item", "field"):
            source = {"main": f"""layout orc {{ float mood
                    vec3 at
                    int i }}
                memory {{ orcs = room for 9 orc, packed by {packing}
                    xs = 5 float
                    out = 9 float }}
                def go() {{
                    count k below 5 {{ xs.k = as_float(k * k)
                        add orc(as_float(k) * 0.5, vec3(1, as_float(k), 3), k) to orcs }}
                    out.0 = tools.mean(xs)
                    out.1 = tools.mean(orcs.mood)
                    out.2 = tools.spread(orcs.at.y)
                    out.3 = as_float(tools.best(orcs.at))
                    out.4 = tools.squares(orcs.mood)
                    out.5 = tools.wide(orcs.at)
                    out.6 = as_float(tools.moods(orcs, 0.6)) }}""", "tools": tools}
            header, code = compile_text(source, "t")
            with tempfile.TemporaryDirectory() as folder:
                done = build_and_run(Path(folder), header, code, 't_go(); for (int i = 0; i < 7; i++) printf("%g ", t_out_get(i));')
                self.assertEqual((done.stdout, done.stderr), ("6 1 1.41421 4 7.5 8 52 ", ""))

    def test_news_before_the_turn(self):
        """main can let a file make news of what comes in from outside. Everybody hears it once, in the next step, however many steps a frame has."""
        keys = "layout pressed { int key }\nmemory { waits = room for 9 int }\ndef add_key(int key) { add key to waits }\n" \
               "def listen() { in order waits as it { announce pressed(it) }\n clear waits }\ndef update() { }"
        hears = "memory { sum = int\n many = int }\nwhen keys announces pressed as it { sum = sum * 10 + it.key\n many = many + 1 }\ndef update() { }"
        source = {"main": "def listen() { keys.listen() }\ndef key(int n) { keys.add_key(n) }", "keys": keys, "ann": hears, "zed": hears}
        header, code = compile_text(source, "t")
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), header, code, """t_start(); t_key(1); t_key(2); t_update(0.0f); t_key(3); t_update(0.051f); t_update(0.051f); t_key(4); t_update(0.02f);
                printf("%d %d %d %d", t_ann_sum_get(0), t_zed_sum_get(0), t_ann_many_get(0), t_zed_many_get(0));""")
            self.assertEqual((done.stdout, done.stderr), ("1234 1234 4 4", ""))

    def test_name_from_memory(self):
        """What a file is called can be in memory, even in the memory where the file goes."""
        with tempfile.TemporaryDirectory() as folder:
            code = f"""memory {{ path = room for 300 byte
                data = room for 40 byte
                bits = int }}
            def go() {{
                add "x{folder}/hello.txtz" to path
                add "some words" to data
                save data to part(path, 1, count(path) - 2) otherwise {{ stop "not saved" }}
                clear data
                load data from part(path, 1, count(path) - 6), ".txt" otherwise {{ stop "not there" }}
                load path from part(path, 1, count(path) - 2) otherwise {{ stop "not there either" }}
                bits = as_bits(from_bits(as_bits(0.5) + 1))
            }}"""
            result = run(code, 't_go(); printf("%d %d %d", t_data_count(), t_path_count(), t_bits_get(0));', "item")
            self.assertEqual((result.stdout, result.stderr), ("10 10 1056964609", ""))

    def test_part_outside_stops_with_a_message(self):
        result = run(self.LOAD, 'printf("%d", t_matches());', "item")
        self.assertIn("goes outside letters, which has 0 bytes", result.stderr)


class Promises(unittest.TestCase):
    CODE = """
        def between(float x, float low, float high) -> float {
            expects low <= high
            promises result >= low and result <= high
            when x < low { x = low }
            when x > high { x = high }
            return x
        }
        def bad(int n) -> int {
            promises result == n * 2        // n is what came in, not what became of it
            n = n + 1
            return n * 2 - n / 1
        }
        def ask(float low) -> float { return 1 + between(5, low, 3) }
        def grow(vec3 way) {
            expects way.x > 0
            promises count(few) == before(count(few)) + 1 and value.2 == before(value.2)
            add things.0 to few
            value.2 = value.2 + seen(way)
        }
        def seen(vec3 way) -> int {
            promises result == 0 or way.y > 9
            when way.y == 0 { few_seen = 0 }
            n = 0
            when way.y > 5 { n = 1 }
            return n
        }
        def each() { value = twice(value) }
        def twice(int n) -> int { expects n < 9 and not (n == 3)
            return n * 2 }
        """.replace("n * 2 - n / 1", "n * 2").replace("            when way.y == 0 { few_seen = 0 }\n", "")

    def says(self, main, wanted, code=0):
        for packing in ("item", "field"):
            for checks in (1, 0):
                header, source = compile_text(BASE.replace("PACKING", packing) + self.CODE, "t")
                with tempfile.TemporaryDirectory() as folder:
                    done = build_and_run(Path(folder), header, f"#define PLEXI_CHECKS {checks}\n" + source, main)
                if checks:
                    self.assertEqual(done.stderr, wanted)
                else:
                    self.assertEqual((done.returncode, done.stderr), (0, ""))

    def test_kept(self):
        self.says('printf("%g", t_ask(2)); t_grow((vec3){1, 0, 0}); t_each();', "")

    def test_broken(self):
        self.says("t_ask(4);", "line 31: between expects low <= high, but low is 4, high is 3\n")
        self.says("t_between(1, 0.1f, 0);", "C code: between expects low <= high, but low is 0.1, high is 0\n")
        self.says("t_bad(4);", "line 27: bad promises result == n * 2, but result is 10, n is 4\n")
        self.says("t_grow((vec3){0, 0, 0});", "C code: grow expects way.x > 0, but way.x is 0\n")
        self.says("t_grow((vec3){1, 6, 0});", "line 39: seen promises result == 0 or way.y > 9, but result is 1, way.y is 6\n")
        self.says("t_grow((vec3){1, 10, 0});", "line 34: grow promises count(few) == before(count(few)) + 1 and value.2 == before(value.2), "
                  "but count(few) is 1, count(few) before is 0, value.2 is 8, value.2 before is 7\n")
        self.says("t_value_put(4, 3); t_each();", "line 44: twice expects n < 9 and not (n == 3), but n is 3\n")

    CASES = {
        "def f(int n) -> int { n = 1 \n expects n > 0 \n return n }": "comes first",
        "def f(int n) { promises result > 0 }": "unknown name 'result'",
        "def f(int n) -> int { expects result > 0 \n return n }": "unknown name 'result'",
        "def f(int n) -> int { expects n \n return n }": "expected bool",
        "def f(int result) -> int { promises result > 0 \n return 1 }": "already taken",
        "def f(int n) -> int { promises before(result) > 0 \n return n }": "unknown name 'result'",
        "def f(int n) -> int { expects before(n) > 0 \n return n }": "no function called 'before'",
        "def f(int n) -> int { promises f(n) > 0 \n return n }": "calling itself",
    }

    def test_errors(self):
        for code, message in self.CASES.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text(BASE.replace("PACKING", "item") + code, "t")
            self.assertIn(message, str(caught.exception))


class Disk(unittest.TestCase):
    """What is saved comes back exactly, in either packing, and a wrong file changes nothing."""
    CODE = """
        def keep(int n) {
            save things to "FOLDER/things", n otherwise { value.0 = 1 }
            save few to "FOLDER/few" otherwise { value.0 = 1 }
            save one to "FOLDER/one" otherwise { value.0 = 1 }
            save letters to "FOLDER/letters" otherwise { value.0 = 1 }
            save value to "FOLDER/no/such/place" otherwise { value.1 = 2 }
        }
        def back(int n) {
            load things from "FOLDER/things", n, "" otherwise { value.2 = 3 }
            load few from "FOLDER/few" otherwise { value.3 = 4 }
            load one from "FOLDER/one" otherwise { value.4 = 5 }
            load letters from "FOLDER/letters" otherwise { value.5 = 6 }
        }
        def few_as_others() { load others from "FOLDER/few" otherwise { value.6 = 8 } }
        def things_as_few() { load few from "FOLDER/things-3" otherwise { value.8 = 9 } }
        def value_as_few() {
            save value to "FOLDER/value" otherwise { }
            load few from "FOLDER/value" otherwise { value.9 = 10 }
        }
        def fill(thing it) { things.4 = it
            one = it
            add it to few
            add "a" to letters
            add newline to letters
        }
        def empty(thing it) { things.4 = it
            one = it
            clear few
            clear letters }
        def v(int i) -> int { return value.i }"""
    FILL = "t_fill((thing){{1.5f, -2, 3}, {0.1f, 7}, 42}); t_keep(-3); t_empty((thing){{0, 0, 0}, {0, 0}, 0});"
    SHOW = """{ thing a = t_things_get(4), b = t_few_count() ? t_few_get(0) : (thing){{0, 0, 0}, {0, 0}, 0}, c = t_one_get(0);
        printf("%g %g %d %d ", a.place.y, a.inside.x, a.health, t_things_count());
        printf("%d %g %d ", t_few_count(), b.place.x, b.inside.n);
        printf("%g %d %d ", c.place.z, c.health, t_letters_count());
        for (int i = 0; i < 10; i++) printf("%d ", t_v(i)); }"""
    SAME = ["-2", "0.1", "42", "5", "1", "1.5", "7", "3", "42", "2"]

    def test_there_and_back(self):
        for first in ("item", "field"):
            for second in ("item", "field"):
                with self.subTest(first=first, second=second), tempfile.TemporaryDirectory() as folder:
                    code = self.CODE.replace("FOLDER", folder)
                    saved = run(code, self.FILL + self.SHOW, first)
                    self.assertEqual(saved.stdout.split()[:10], "0 0 0 5 0 0 0 0 0 0".split())
                    self.assertEqual(Path(folder, "letters").read_bytes(), b"a\n")
                    back = run(code, "t_back(-3);" + self.SHOW, second)
                    self.assertEqual(back.stdout.split(), self.SAME + ["7"] * 10)
                    self.assertEqual((saved.stderr, back.stderr), ("", ""))
                    self.assertEqual(sorted(p.name for p in Path(folder).iterdir()),
                                     ["few", "letters", "one", "things-3"])

    def test_wrong_files_change_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            code = self.CODE.replace("FOLDER", folder)
            run(code, self.FILL, "field")
            wrong = run(code, "t_back(-3); t_back(5); t_few_as_others(); t_things_as_few(); t_value_as_few();" + self.SHOW, "field")
            self.assertEqual(wrong.stdout.split(), self.SAME + "7 7 3 7 7 7 8 7 9 10".split())
            self.assertIn("this file was not saved from {vec3 place, {float x, int n} inside, int health}", wrong.stderr)
            good = Path(folder, "few").read_bytes()
            for name, damaged in {"short": good[:-1], "long": good + b"x", "head": good[:20], "empty": b"",
                                  "count": good.replace(b"\x01\0\0\0", b"\xff\xff\xff\xff", 1)}.items():
                with self.subTest(name=name):
                    self.assertNotEqual(damaged, good)
                    Path(folder, "few").write_bytes(damaged)
                    self.assertEqual(run(code, "t_back(-3);" + self.SHOW, "item").stdout.split()[4:14],
                                     "0 0 0 3 42 2 7 7 7 4".split())

    CASES = {
        'def f() { save things to "x" }': "say what happens",
        'def f() { save things from "x" otherwise { } }': "expected 'to'",
        'def f() { save nothing to "x" otherwise { } }': "'nothing' is not in memory",
        'def f() -> int { save things to "x" otherwise { } \n return 1 }': "cannot save anything",
        'def f() { save things to 3 otherwise { } }': "starts with text",
        'def f() { save things to "x", 1.5 otherwise { } }': "made of text and ints",
        'def f() { load few from "x", value otherwise { } }': "made of text and ints",
        'def f() { in order few as it { load few from "x" otherwise { } } }': "cannot grow or shrink",
    }

    def test_errors(self):
        for code, message in self.CASES.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text(BASE.replace("PACKING", "item") + code, "t")
            self.assertIn(message, str(caught.exception))

    def test_everything(self):
        """Go back in time, also for messages that still wait, and what happens next is the same again."""
        with tempfile.TemporaryDirectory() as folder:
            files = {"main": """layout more { int amount }
                def go() { together { a.update()
 b.update() } }
                def keep() { save everything to "FOLDER/all" otherwise { stop "no" } }
                def really_back() { load everything from "FOLDER/all" otherwise { a.fail() } }
                def heard() -> int { return b.heard + a.n * 100 }""".replace("FOLDER", folder),
                     "a": "memory { n = int }\ndef update() { n = n + 1\n tell b more(n) }\ndef fail() { n = -1 }",
                     "b": "memory { heard = int }\nwhen told more as it { heard = heard * 2 + it.amount }\ndef update() { }"}
            header, source = compile_text(files, "t")
            show = 'printf("%d ", t_heard());'
            done = build_and_run(Path(folder), header, source, "t_really_back();" + show + "t_a_n_put(0, 0);"
                                 "t_go(); t_go(); t_keep();" + show + ("t_go();" + show) * 2 + "t_really_back();" + show
                                 + ("t_go();" + show) * 2 + """
                FILE *f = fopen("FOLDER/all", "ab"); fputc(1, f); fclose(f); t_really_back();""".replace("FOLDER", folder) + show)
            self.assertEqual(done.stdout.split(), "-100 201 304 411 201 304 411 -89".split())
            self.assertIn("this file is damaged", done.stderr)

    OLD = """layout spot { float x
 float y }
    layout thing { int kind
 spot where_
 int gone
 vec3 color
 float size
 int count_ }
    memory { things = room for 5 thing, packed by field
        lost = int
        score = 3 int
        letters = room for 9 byte }"""
    NEW = """layout spot { float y
 float z
 float x }
    layout thing { vec3 color
 float kind
 int size
 int fresh
 spot where_ }
    memory { letters = room for 9 byte
        extra = 2 int(7)
        score = 2 int
        things = room for 3 thing }"""

    def test_everything_finds_its_place_by_name(self):
        """Fields moved, gone, new and of another type. Memory gone, new and smaller."""
        with tempfile.TemporaryDirectory() as folder:
            both = f'''
                def keep() {{ save everything to "{folder}/all" otherwise {{ stop "no" }} }}
                def back() {{ load everything from "{folder}/all" otherwise {{ score.0 = -1 }} }}
                def letter() {{ add "z" to letters }}'''
            old = (self.OLD + both + """
                def add_one(int i) { add thing(i, spot(1.5, 2.5), 9, vec3(1, 2, 3), 7.9, 4) to things }"""
                   ).replace("where_", "place").replace("count_", "amount")
            header, source = compile_text(old, "t")
            done = build_and_run(Path(folder), header, source, """
                for (int i = 0; i < 4; i++) t_add_one(i);
                t_letter(); t_letter(); t_score_put(1, 5); t_score_put(2, 6); t_keep();""")
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            header, source = compile_text((self.NEW + both).replace("where_", "place"), "t")
            show = """t_back(); printf("%d %d %d %d %d ", t_letters_count(), t_extra_get(1), t_score_get(0), t_score_get(1), t_things_count());
                if (t_things_count()) { thing a = t_things_get(2);
                printf("%g %g %g %g %d %d %g %g %g", a.color.x, a.color.y, a.color.z, a.kind, a.size, a.fresh, a.place.y, a.place.z, a.place.x); }"""
            done = build_and_run(Path(folder), header, source, show)
            self.assertEqual(done.stdout.split(), "2 7 0 5 3 1 2 3 2 7 0 2.5 0 1.5".split())
            for words in ("things has only room for 3 now, so 1 are gone", "score has only room for 2 now",
                          "things.fresh is new, so it is 0", "things.z is new"):
                self.assertIn(words, done.stderr)
            self.assertNotIn("things.x", done.stderr)
            # Whatever happens to the file: it is used or it is refused, and nothing breaks.
            good, luck = Path(folder, "all").read_bytes(), random.Random(1)
            older = good.replace(b"room ", b"")                 # how it was written before there was live editing
            Path(folder, "all").write_bytes(older)
            again = subprocess.run([Path(folder, "run")], capture_output=True, text=True)
            self.assertEqual(again.stdout, done.stdout)
            refused = 0
            for _ in range(600):
                bad = bytearray(good)
                for _ in range(luck.randint(1, 3)):
                    at = luck.randrange(len(bad))
                    bad[at:at + luck.randint(0, 3)] = luck.choice([b"", b"{", b"}", b" ", b"\0", b"\xff\xff", b"int", b", "])
                Path(folder, "all").write_bytes(bad)
                result = subprocess.run([Path(folder, "run")], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr[-2000:])
                refused += result.stdout.startswith("0 7 -1 0 0")
            self.assertGreater(refused, 300)
            Path(folder, "all").write_bytes(b"made by plexi\neverything {1 int other}\n\x08\0\0\0\1\0\0\0\1\0\0\0")
            other = subprocess.run([Path(folder, "run")], capture_output=True, text=True)
            self.assertIn("this file is from another program", other.stderr)

    def test_only_main_has_everything(self):
        with self.assertRaises(CompileError) as caught:
            compile_text({"main": "", "a": 'def f() { load everything from "x" otherwise { } }'}, "t")
        self.assertIn("only main can save or load everything", str(caught.exception))
        with self.assertRaises(CompileError) as caught:
            compile_text(BASE.replace("PACKING", "item") + 'def f() { in order few as it { load everything from "x" otherwise { } } }', "t")
        self.assertIn("cannot grow or shrink", str(caught.exception))

    def test_only_between_steps(self):
        with self.assertRaises(CompileError) as caught:
            compile_text({"main": "def go() { together { a.update() } }",
                          "a": 'memory { n = int }\ndef update() { save n to "n" otherwise { } }'}, "t")
        self.assertIn("nothing can be saved while files run together", str(caught.exception))


class Files(unittest.TestCase):
    """Two files: bank owns the money, main uses it."""
    BANK = """layout wish { int amount }
    memory {
        money  = 3 int
        wishes = inbox for 2 wish
    }
    def twice(int n) -> int { return n * 2 }
    def total() -> int { return sum(money) }
    def update() {
        in order wishes as it { money.0 = money.0 + it.amount }
        clear wishes
    }"""

    def test_message_reading_and_calling(self):
        main = """memory { money = int }
        def go() {
            add wish(5) to bank.wishes
            money = 1
            bank.update()
            bank.update()
        }
        def read() -> int { return bank.twice(bank.money.0) + bank.total() + count(bank.money) + money }"""
        header, source = compile_text({"main": main, "bank": self.BANK}, "t")
        self.assertEqual(self.output(header, source, 't_go(); printf("%d", t_read());').stdout, "19")

    def test_full_inbox_says_which_file(self):
        shop = "def buy() { add wish(1) to bank.wishes }\ndef update() {\nbuy()\nbuy()\nbuy() }"
        header, source = compile_text({"main": "def go() { shop.update() }", "shop": shop, "bank": self.BANK}, "t")
        self.assertIn("shop.plexi, line 1: bank.wishes is full", self.output(header, source, "t_go();").stderr)

    def output(self, header, source, main):
        with tempfile.TemporaryDirectory() as folder:
            return build_and_run(Path(folder), header, source, main)

    CASES = {
        "def f() { bank.money.0 = 1 }": "'bank.money' belongs to bank, so only bank can change it",
        "def f() { bank.money = 1 }": "belongs to bank",
        "def f() { clear bank.money }": "belongs to bank",
        "def f() { remove bank.money where 1 == 1 }": "belongs to bank",
        "def f() { add 1 to bank.money }": "belongs to bank",
        "def f() { clear bank.wishes }": "belongs to bank",
        "def f() -> int { return count(bank.wishes) }": "is an inbox, so only bank can read it",
        "def f() -> int { return bank.wishes.0.amount }": "is an inbox, so only bank can read it",
        "def f() { in order bank.wishes as it { } }": "is an inbox, so only bank can read it",
        "def f() { bank.update() }": "so only main, bank itself, or a file that says 'use bank' can tell it",
        "def f() -> int { return bank.nothing.0 }": "bank has no memory called 'nothing'",
        "def f() { bank.nothing() }": "there is no function called 'bank.nothing'",
    }

    def test_only_the_owner_changes_memory(self):
        for code, message in self.CASES.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text({"main": "", "shop": "\n" + code, "bank": self.BANK}, "t")
            self.assertIn(message, str(caught.exception))
            self.assertTrue(str(caught.exception).startswith("shop.plexi, line 2: "), str(caught.exception))


class Givens(unittest.TestCase):
    """Something given to a function by its name: a function, a file or a layout. Each gift makes a copy of its own"""
    SORTING = (Path(__file__).resolve().parent.parent.parent / "packages/sorting/sorting.plexi").read_text()
    FILES = {"main": """use moves
use sorting
layout enemy { float hp
 int kind }
memory {
    out = 4 float
    prices = 7 float
    order = 7 int
    weak = 3 int
    seen = 3 float
    enemies = 3 enemy
}
def bob(float q, float p) -> float { return q * q / 2 + p * p / 2 }
def stiff(float q, float p) -> float { return q * q * q * q / 4 + p * p / 2 }
def bigger(float a, float b) -> bool { return a > b }
def weaker(enemy a, enemy b) -> bool { return a.hp < b.hp }
def start() {
    each prices as x at i { x = as_float(rest(i * 5 + 5, 4)) }
    each seen as x at i { x = as_float(i) + 0.5 }
    each enemies as e at i { hp = as_float(rest(i * 2 + 1, 3)) }
    a = moves.leap(bob, 1.0, 0.0, 0.1)
    b = moves.leap(stiff, 1.0, 0.0, 0.1)
    out.0 = a.x
    out.1 = b.x
    sorting.sort(bigger, prices, into order)
    sorting.sort_rows(enemy, weaker, enemies, into weak)
    out.2 = moves.total(main)
    out.3 = as_float(moves.strongest(enemy, enemies))
}
def got(int k) -> float { return out.k }
def place(int k) -> int { return order.k }
def weakest(int k) -> int { return weak.k }
""", "moves": """def leap(def energy, float q, float p, float dt) -> vec3 {
    half = p - d energy(q, p) / d q * dt / 2
    there = q + d energy(q, half) / d p * dt
    return vec3(there, half - d energy(there, half) / d q * dt / 2, energy(there, half))
}
def total(file world) -> float { return sum(world.seen) }
def strongest(layout thing, many thing all) -> int {
    best = 0
    count i below count(all) { when all.i.hp > all.best.hp { best = i } }
    return best
}
def never(def f) -> float { return f(1.0) }
"""}

    def test_given_things(self):
        header, source = compile_text({**self.FILES, "sorting": self.SORTING}, "t")
        self.assertNotIn("t_moves_leap(", source)                  # only its copies are there
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), header, source, 't_start(); printf("%.6f %.6f %g %g |", t_got(0), t_got(1), t_got(2), t_got(3));'
                                 ' for (int k = 0; k < 7; k++) printf(" %d", t_place(k)); printf(" |"); for (int k = 0; k < 3; k++) printf(" %d", t_weakest(k));')
        self.assertEqual(done.stderr, "")
        prices = [(i * 5 + 5) % 4 for i in range(7)]
        hp = [(i * 2 + 1) % 3 for i in range(3)]
        order = sorted(range(7), key=lambda i: -prices[i])            # Python's sort keeps ties in the order they had, and so does ours
        weak = sorted(range(3), key=lambda i: hp[i])
        self.assertEqual(done.stdout, f"0.995000 0.995000 4.5 {hp.index(max(hp))} | {' '.join(map(str, order))} | {' '.join(map(str, weak))}")

    def test_what_givens_refuse(self):
        leap = "def twice(def f, float x) -> float { return f(x) * 2 }\n"
        cases = [
            ("def g(float x) -> float { return x }\n" + leap + "def start() { y = twice(3.0, 1.0) }", "'twice' wants a function for f: give the name of one, without ( ), like twice(spring, ...)"),
            (leap + "def start() { y = twice(nothing, 1.0) }", "'twice' wants a function for f"),
            ("def g(float x) -> float { return x }\n" + leap + "def start() { y = twice(g(1.0), 1.0) }", "without ( )"),
            (leap + "def start() { y = twice() }", "'twice' wants a function for f"),
            ("def look(file world) -> int { return 1 }\ndef start() { y = look(nowhere) }", "'look' wants a file for world: give the name of one, like look(world, ...)"),
            ("def first(layout thing, many thing all) -> int { return 0 }\nmemory { a = 3 float }\ndef start() { y = first(nothing, a) }", "'first' wants a layout for thing"),
            ("def deeper(def f, float x) -> float { return deeper(f, x) }\ndef g(float x) -> float { return x }\ndef start() { y = deeper(g, 1.0) }", "calling itself"),
        ]
        for source, message in cases:
            with self.subTest(source=source), self.assertRaises(CompileError) as caught:
                compile_text(source, "t")
            self.assertIn(message, str(caught.exception))

    def test_given_tables(self):
        """A table that is given knows its sides, is only read, and its two gifts never share a copy. selfhost's test_given_tables runs it everywhere"""
        source = {"main": GIVEN_TABLES, "lab": GIVEN_TABLES_LAB}
        with tempfile.TemporaryDirectory() as folder:
            vm.Machine(middle.lower(understand(source)), home=folder, saves=True).call("start")
            self.assertEqual((Path(folder) / "out").read_text(), GIVEN_TABLES_SAY)
        _, code = compile_text(source, "t")
        self.assertIn("two_with_a_b_c_2", code)                     # a_b and c, and a and b_c

    def test_what_tables_refuse(self):
        for source, message in GIVEN_TABLES_WRONG:
            with self.subTest(source=source), self.assertRaises(CompileError) as caught:
                understand(source)
            self.assertIn(message, str(caught.exception))

    def test_matrices(self):
        """A = [0, 1; 2, 3]: each number is worked out before the first is written. selfhost's test_matrices runs it everywhere"""
        with tempfile.TemporaryDirectory() as folder:
            vm.Machine(middle.lower(understand({"main": MATRICES, "moon": MATRICES_MOON})), home=folder, saves=True).call("start")
            self.assertEqual((Path(folder) / "out").read_text(), MATRICES_SAY)

    def test_what_matrices_refuse(self):
        for source, message in MATRICES_WRONG:
            with self.subTest(source=source), self.assertRaises(CompileError) as caught:
                understand(source)
            self.assertIn(message, str(caught.exception))

    def test_filled_tables(self):
        """lab.times(a, b, into c): a function fills a table, also one of another file. selfhost's test_filled_tables runs it everywhere"""
        with tempfile.TemporaryDirectory() as folder:
            vm.Machine(middle.lower(understand({"main": FILLED, "lab": FILLED_LAB})), home=folder, saves=True).call("start")
            self.assertEqual((Path(folder) / "out").read_text(), FILLED_SAY)

    def test_what_filling_refuses(self):
        for source, message in FILLED_WRONG:
            with self.subTest(source=source):
                if message is None:
                    understand(source)
                    continue
                with self.assertRaises(CompileError) as caught:
                    understand(source)
                self.assertIn(message, str(caught.exception))

    def test_only_copies_go_on(self):
        """A function that is given something, and that nobody calls, is not there, and is not checked either"""
        header, source = compile_text("def never(def f) -> float { return f(1.0) }\ndef start() { }", "t")
        self.assertNotIn("never", source)

    def test_each_field(self):
        """each field of a layout: written out for each field, with its name as text, its type, and its place. In a loop in a loop too. And int(x) is as_int(x)"""
        code = """layout sale { int store, float price
    double fine }
layout two { int a, int b }
memory { out = 20 float
    rows = room for 4 sale
    seen = room for 100 byte }
def fill(layout thing, many thing all) {
    one = thing
    each field of thing as f at k { one.f = f.kind(as_double(k) + 0.75) }
    add one to all
}
def start() {
    fill(sale, into rows)
    one = rows.0
    each field of sale as f at k {
        out.k = float(one.f)
        add f.name to seen
        each field of two as g at j { out.(3 + k * 2 + j) = float(k * 10 + j) }
    }
    out.9 = float(int(2.9)) + float(int(int64(3))) + float(int(byte(65)))
}
def got(int k) -> float { return out.k }
def letters() -> int { return count(seen) }
def letter(int k) -> int { return as_int(seen.k) }
"""
        header, source = compile_text(code, "t")
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), header, source, 't_start(); for (int k = 0; k < 10; k++) printf("%g ", t_got(k)); for (int k = 0; k < t_letters(); k++) printf("%c", t_letter(k));')
        self.assertEqual(done.stderr, "")
        self.assertEqual(done.stdout, "0 1.75 2.75 0 1 10 11 20 21 70 storepricefine")
        refuses(self, {"layout a { int x }\ndef start() { each field of b as f { } }": "there is no layout called 'b', so it has no fields to go through",
                       "layout a { int x }\ndef start() { each field of a as f k { } }": "write each field of a layout like this: each field of sale as f at k { ... }"})


class OwnNames(unittest.TestCase):
    """Every file has its own names. A file may change a package that it uses. A function changes memory that it is given only when the call says into"""
    FILES = {"main": """use helper
use keeper
layout number { float v }
constant keeper = 2
memory {
    weights = 6 float
    all = room for 4 number
}
def helper_begin() -> int { return 7 }
def start() {
    helper.fill(into weights, 1.5)
    helper.twice(into weights)
    add number(helper.number(3.0)) to all
    helper.half(into all)
    keeper.go()
}
def total() -> float { return sum(weights) + all.0.v }
def names() -> int { return helper_begin() * 100 + helper.begin() * 10 + keeper + keeper.counted() }
""", "helper": """def fill(many float table, float v) {
    each table as me at i { me = v + as_float(i) }
}
def twice(many float table) {
    count i below count(table) { table.i = table.i * 2.0 }
}
def half(many number table) {
    each table as me { v = v / 2.0 }
}
def number(float x) -> float { return x * 3.0 }
def begin() -> int { return 1 }
""", "keeper": """use counter
memory { times = room for 4 float }
def times(float k) -> float { return 2.0 * k }
def go() {
    add times(3.0) to times
    counter.add_one()
    counter.add_one()
}
def counted() -> int { return counter.n + count(times) - 1 }
""", "counter": """memory { n = int }
def add_one() { n = n + 1 }
"""}

    def test_names_of_their_own(self):
        header, source = compile_text(self.FILES, "t")
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), header, source, 't_start(); printf("%g %d", t_total(), t_names());')
        self.assertEqual(done.stderr, "")
        self.assertEqual(done.stdout, "52.5 714")

    def test_what_into_does_not_let(self):
        fill = "def fill(many float table) {\n each table as me { me = 1.0 }\n}\n"
        cases = [
            ({"main": "memory { a = 4 float }\n" + fill + "def start() { fill(a) }"}, "'fill' was given 'a' to look at. If it may change it, the call says so: fill(into a)"),
            ({"main": "memory { a = 4 float }\ndef look(many float table) {\n table.0 = 2.0\n}\ndef start() { look(a) }"}, "If it may change it, the call says so"),
            ({"main": "def f(float x) -> float { return x }\ndef start() { y = 1.0\n z = f(into y) }"}, "into goes with memory that a function fills"),
            ({"main": "use p\nuse q\ndef start() { p.go() }", "p": "use q\ndef go() { q.fill(into q.a) }", "q": "memory { a = 4 float }\n" + fill}, "'q.a' belongs to q, so only q can change it"),
            ({"main": "memory { a = 4 float }\n" + fill + "def few() -> int {\n fill(into a)\n return 1\n}"}, "returns a value, so it cannot change memory"),
            ({"main": "use p\nuse q\ndef start() { p.go() }", "p": "def go() { q.set() }", "q": "memory { n = int }\ndef set() { n = 5 }"}, "or a file that says 'use q' can tell it"),
            ({"main": "use p\nuse q\ndef start() { together {\n p.update()\n q.update() } }", "p": "use q\nmemory { a = int }\ndef update() { a = 1\n q.set() }",
              "q": "memory { n = int }\ndef set() { n = 5 }\ndef update() { n = n + 1 }"}, "while files run together, p changes only its own memory"),
        ]
        for files, message in cases:
            with self.subTest(files=files), self.assertRaises(CompileError) as caught:
                compile_text(files, "t")
            self.assertIn(message, str(caught.exception))


class Messages(unittest.TestCase):
    """shop tells bank. bank announces. shop and main never touch the memory of bank."""
    LAYOUTS = "layout pay { int amount }\nlayout rich { int money }\n"
    BANK = """memory { money = int }
    when told pay as it { money = money + it.amount }
    when told pay as it where amount > 5 { money = money + 100 }
    def update() { when money > 100 { announce rich(money) } }"""
    SHOP = """memory { heard = int }
    when bank announces rich as it { heard = heard + 1 }
    def update() { tell bank pay(3) }"""
    MAIN = """def go() { shop.update() 
 bank.update() }
    def big() { tell bank pay(6) }
    def money() -> int { return bank.money }
    def heard() -> int { return shop.heard }"""

    def files(self, **changed):
        return {"main": self.LAYOUTS + self.MAIN, "bank": self.BANK, "shop": self.SHOP, **changed}

    def test_tell_and_announce(self):
        header, source = compile_text(self.files(), "t")
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), header, source, """
                t_go(); t_go(); printf("%d %d ", t_money(), t_heard());
                t_big(); printf("%d ", t_money());          /* mail is only read in its turn */
                t_go(); printf("%d %d ", t_money(), t_heard());
                t_go(); t_go(); printf("%d %d", t_money(), t_heard());""")
        self.assertEqual((done.stdout, done.stderr), ("6 0 6 115 0 121 2", ""))

    def test_in_order_where(self):
        header, source = compile_text(BASE.replace("PACKING", "field") + """def go() -> int {
            found = 0
            in order things as it at i where health == 0 and i != 2 { found = found + 1 }
            return found
        }""", "t")
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(build_and_run(Path(folder), header, source, 'printf("%d", t_go());').stdout, "4")

    CASES = [
        ({"shop": "def f() { tell bank rich(1) }\ndef update() { }"}, "bank does not understand 'rich'"),
        ({"shop": "def f() { tell nobody pay(1) }\ndef update() { }"}, "there is no file called 'nobody'"),
        ({"shop": "def f() { tell shop pay(1) }\ndef update() { }"}, "tell is for another file"),
        ({"shop": "def f() { tell bank pay(1, 2) }\ndef update() { }"}, "takes 1 values but got 2"),
        ({"shop": "def f() { tell bank 5 }\ndef update() { }"}, "a message is written like"),
        ({"shop": "def f() -> int { tell bank pay(1) \n return 1 }\ndef update() { }"}, "cannot change memory"),
        ({"shop": "when bank announces pay as it { }\ndef update() { }"}, "bank never announces 'pay'"),
        ({"shop": "when told nothing as it { }\ndef update() { }"}, "no layout called 'nothing'"),
        ({"shop": "when told pay as it { }\ndef update(int n) { }"}, "needs a 'def update() { }'"),
        ({"shop": "when told pay as it { bank.money = 1 }\ndef update() { }"}, "belongs to bank"),
        ({"main": LAYOUTS + "def go() { shop.update() }"}, "main must call bank.update() in exactly one place"),
        ({"main": LAYOUTS + "def go() { shop.update()\nbank.update()\nbank.update() }"}, "in exactly one place"),
        ({"main": LAYOUTS + MAIN + "\nwhen told pay as it { }"}, "main gives the turns"),
        ({"bank": BANK + "\ndef shout() { announce rich(1) }", "main": LAYOUTS + MAIN + "\ndef x() { bank.shout() }"},
         "bank can only announce during its turn"),
    ]

    def test_errors(self):
        for changed, message in self.CASES:
            with self.subTest(message=message), self.assertRaises(CompileError) as caught:
                if "shop" in changed:
                    changed = {"shop": "memory { heard = int }\n" + changed["shop"]}      # main asks for it
                compile_text(self.files(**changed), "t")
            self.assertIn(message, str(caught.exception))


class Together(unittest.TestCase):
    """a and b read each other while both change. Each must see the other as it was."""
    ONE = """memory { n = 3 int
    heard = int }
    when told more as it { heard = heard * 10 + it.amount }
    def seen() -> int { return n.0 }
    def update() {
        n = n + OTHER.n.0
        n.1 = OTHER.seen()
        tell OTHER more(ME)
        tell OTHER more(ME + 1)
    }
    def start(int first) { n.0 = first }"""
    MAIN = """layout more { int amount }
    def go() { together {
        a.update()
        b.update()
    } }
    def start() { a.start(1)
 b.start(10) }
    def read_a(int i) -> int { return a.n.i }
    def read_b(int i) -> int { return b.n.i }
    def heard() -> int { return a.heard }"""

    def files(self, **changed):
        return {"main": self.MAIN, "a": self.ONE.replace("OTHER", "b").replace("ME", "1"),
                "b": self.ONE.replace("OTHER", "a").replace("ME", "3"), **changed}

    def test_others_are_seen_as_they_were(self):
        swapped = self.MAIN.replace("a.update()\n        b.update()", "b.update()\n        a.update()")
        self.assertNotEqual(swapped, self.MAIN)
        for main in (self.MAIN, swapped):
            header, source = compile_text(self.files(main=main), "t")
            with tempfile.TemporaryDirectory() as folder:
                done = build_and_run(Path(folder), header, source, """
                    t_start(); t_go(); printf("%d %d %d %d %d ", t_read_a(0), t_read_b(0), t_read_a(1), t_read_b(1), t_heard());
                    t_go(); printf("%d %d %d %d %d", t_read_a(0), t_read_b(0), t_read_a(1), t_read_b(1), t_heard());""")
            self.assertEqual((done.stdout, done.stderr), ("11 11 10 1 0 22 22 11 11 34", ""))

    CASES = [
        ("main", "def go() { together { \n a.update() \n a.update() \n } }", "cannot run together with itself"),
        ("main", "def go() { together { \n a.start(1) \n } }", "together can only hold turns"),
        ("a", "def seen() -> int { return 1 }\ndef update() { together { } }", "only main can let files run together"),
        ("a", "def seen() -> int { return 1 }\nwhen told more as it { }\ndef start(int x) { }\n"
              "def update() { add 1 to b.box }", "cannot be added to while files run together"),
    ]

    def test_errors(self):
        for file, code, message in self.CASES:
            files = self.files()
            files["b"] = files["b"].replace("heard = int", "heard = int\n box = inbox for 5 int")
            files[file] = ("layout more { int amount }\n" if file == "main" else "memory { n = 3 int\nheard = int }\n") + code
            with self.subTest(message=message), self.assertRaises(CompileError) as caught:
                compile_text(files, "t")
            self.assertIn(message, str(caught.exception))


class Names(unittest.TestCase):
    """Finding by name must give exactly what looking at all in order gives, whatever was changed in between."""
    CODE = """
    layout one { int kind
 int number
 int value
 float x }
    memory { ones = room for 300 one, packed by PACKING, named by kind and number
        seen = int }
    def put(int kind, int number, int value) { add one(kind, number, value, 0) to ones }
    def look(int a, int b) { seen = 0 - 1
        find ones as it at i named a, b { seen = it.value + i * 1000 } otherwise { seen = 0 - 2 } }
    def look_more(int number, int least) { seen = 0 - 1
        find ones as it named 1, number where value > least nearest it.x { seen = it.value } }
    def set(int kind, int number, int more) { ones.value = ones.value + more named kind, number }
    def set_some(int number) { ones.x = ones.x - 1 named number - 1 + 1, number where value > 5 }
    def rename(int a, int b, int c) { ones.number = c named a, b }
    def drop(int a, int b) { remove ones named a, b }
    def drop_some(int a, int b) { remove ones named a, b where value > 50 }
    def empty() { clear ones }
    """
    MAIN = """
    unsigned seed = 1, hash = 2166136261u;
    #define LUCK(n) (int)((seed = seed * 1664525u + 1013904223u) >> 9) % (n)
    for (int i = 0; i < 30000; i++) {
        int a = LUCK(4), b = LUCK(40), c = LUCK(100), what = LUCK(100);
        if (what < 25) { if (t_ones_count() < 300) t_put(a - 1, b - 5, c); }
        else if (what < 28) t_drop(a - 1, b - 5);
        else if (what < 30) t_drop_some(a - 1, b - 5);
        else if (what < 34) t_rename(a - 1, b - 5, LUCK(40));
        else if (what < 50) t_set(a - 1, b - 5, c);
        else if (what < 55) t_set_some(a);
        else if (what < 60) t_look_more(b, c);
        else if (what == 60 && c < 5) t_empty();
        else t_look(a - 1, b - 5);
        hash = (hash ^ (unsigned)t_seen_get(0)) * 16777619u;
        if (i % 100 == 0) for (int k = 0; k < t_ones_count(); k++) {
            one o = t_ones_get(k);
            hash = (((hash ^ (unsigned)o.number) * 16777619u) ^ (unsigned)(o.value + (int)o.x)) * 16777619u;
        }
    }
    printf("%u", hash);"""

    def test_same_as_looking_at_all(self):
        seen = set()
        for packing in ("item", "field"):
            header, source = compile_text(self.CODE.replace("PACKING", packing), "t")
            for how in ("", "#define PLEXI_NAMES 0\n"):
                with tempfile.TemporaryDirectory() as folder:
                    done = build_and_run(Path(folder), header, how + source, self.MAIN)
                self.assertEqual(done.stderr, "")
                seen.add(done.stdout)
        self.assertEqual(len(seen), 1)

    def test_from_other_files_together(self):
        """b and c both look in a, while a changes. They see the names as they were."""
        look = "memory { got = int }\ndef update() { got = 0 - 1\n find a.all as it named OWN { got = it.value } }"
        files = {"main": "layout one { int number\n int value }\ndef go() { together { a.update()\n b.update()\n c.update() } }",
                 "a": "memory { all = room for 9 one, named by number }\ndef update() { all.number = all.number + 1\n"
                      " find all as it named 2 { all.value = it.value * 10 named it.number } }\ndef put(int n) { add one(n, n + 5) to all }",
                 "b": look.replace("OWN", "1"), "c": look.replace("OWN", "2")}
        header, source = compile_text(files | {"main": files["main"] + "\ndef put(int n) { a.put(n) }"}, "t")
        for threads in (0, 1):
            with tempfile.TemporaryDirectory() as folder:
                done = build_and_run(Path(folder), header, f"#define PLEXI_THREADS {threads}\n" + source, """
                    t_put(1); for (int i = 0; i < 3; i++) { t_go(); printf("%d %d ", t_b_got_get(0), t_c_got_get(0)); }""")
            self.assertEqual((done.stdout, done.stderr), ("6 -1 -1 60 -1 -1 ", ""))

    CASES = {
        "def f() { find ones as it named 1 { } }": "a name in 'ones' is kind and number, so that is 2, not 1",
        "def f() { find ones as it named 1, 1.5 { } }": "expected int but this is float",
        "def f() { find ones as it named it.kind, 1 { } }": "unknown name 'it'",
        "def f() { ones.0.x = 1 named 1, 1 }": "needs a whole group",
        "def f() { x = 1 named 1 }": "is not in memory",
        "memory { extra = 5 one }\ndef f() { find extra as it named 1 { } }": "first say what the name",
        "memory { extra = 5 one, named by x }": "has no int 'x'",
        "memory { extra = one, named by kind }": "needs no name",
        "def f() { remove ones }": "expected 'where'",
    }

    def test_errors(self):
        for code, message in self.CASES.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text(self.CODE.replace("PACKING", "item") + code, "t")
            self.assertIn(message, str(caught.exception))


class Stories(unittest.TestCase):
    """Functions that take time. A step is a quarter of a second here."""
    MAIN = "constant step = 0.25\ndef go() { together { a.update() } }\ndef keep() { save everything to \"kept\" otherwise { } }\n" \
           "def back() { load everything from \"kept\" otherwise { } }"
    A = """
    memory { log = room for 900 int
        door = int }
    def say(int n) { add n to log }
    """

    def play(self, story, main):
        results = []
        for how in ("", "#define PLEXI_THREADS 1\n"):
            header, source = compile_text({"main": self.MAIN, "a": self.A + story}, "t")
            with tempfile.TemporaryDirectory() as folder:
                old = Path.cwd()
                os.chdir(folder)
                try:
                    done = build_and_run(Path(folder), header, how + source, "int seen = 0; (void)seen;\n" + main)
                finally:
                    os.chdir(old)
            self.assertEqual(done.stderr, "")
            results.append(done.stdout)
        self.assertEqual(len(set(results)), 1)
        return results[0]

    def steps(self, story, count):
        main = f"for (int i = 0; i < {count}; i++) {{ t_go(); while (seen < t_a_log_count()) printf(\"%d \", t_a_log_get(seen++)); printf(\"| \"); }}"
        return self.play(story, main).strip()

    BEGIN = "\ndef update() { when count(log) == 0 { %s } }"

    def test_waiting(self):
        self.assertEqual(self.steps("story s(int n) { say(n)\n wait 0.5\n say(n + 1)\n wait 0.3\n say(n + 2) }" + self.BEGIN % "s(1)\n s(10)", 7),
                         "| 1 10 | | 2 11 | | 3 12 | |")

    def test_taking(self):
        self.assertEqual(self.steps("story s() { say(0)\n take 1 as far { say(as_int(far * 100)) }\n say(7)\n take 0 as far { say(as_int(far)) } }"
                                    + self.BEGIN % "s()", 8), "| 0 | 25 | 50 | 75 | 100 7 | 1 | |")

    def test_questions_loops_and_choices(self):
        story = """story s() { i = 0
            say(5)
            repeat until i == 3 {
                i = i + 1
                choose {
                    when i == 2 { wait until door == 1
                        say(20) }
                    otherwise { wait 0.25
                        say(i) }
                }
            }
            say(99) }"""
        story += "\ndef update() { when count(log) == 0 { s() }\n when count(log) == 2 { door = 1 } }"
        self.assertEqual(self.steps(story, 6), "| 5 | 1 | 20 | 3 99 | |")

    def test_waiting_for_another_story(self):
        story = "story s(int n) { say(n)\n wait t(n + 1)\n say(n + 5) }\nstory t(int n) { say(n)\n wait n * 0.0 + 0.25\n say(0 - n) }"
        with self.assertRaises(CompileError):       # an int is not a float, also here
            self.steps(story, 1)
        said = self.steps(story.replace("n * 0.0 + ", "") + self.BEGIN % "s(1)\n s(3)", 8).replace("| ", "")
        self.assertEqual(sorted(said.split()[:4]), ["1", "2", "3", "4"])
        self.assertEqual(said.split()[4:], ["-2", "-4", "6", "8", "|"])

    def test_they_are_ordinary_memory(self):
        story = "story s(int n) { wait 0.75\n say(n) }" + """
            def update() {
                when door == 0 { s(1)\n s(2)\n s(3) }
                when door == 2 { say(count(s) * 100)
                    remove s where n == 2
                    find s as it where n == 3 { say(it.n * 1000) } }
                door = door + 1 }"""
        self.assertEqual(self.steps(story, 5), "| | 300 3000 | | 1 3 |")

    def test_saved_in_the_middle(self):
        story = "story s(int n) { far_away = n * 7\n wait 0.5\n say(far_away)\n take 0.5 as far { say(n) }\n say(0) }" + self.BEGIN % "s(4)\n say(1)"
        main = """for (int i = 0; i < 3; i++) t_go();
            t_keep();
            for (int round = 0; round < 2; round++) {
                for (int i = 0; i < 6; i++) t_go();
                for (int i = 0; i < t_a_log_count(); i++) printf("%d ", t_a_log_get(i));
                printf("(%d) ", t_a_s_count());
                t_back();
            }"""
        self.assertEqual(self.play(story, main), "1 28 4 4 0 (0) " * 2)

    def test_the_source_changes_in_the_middle(self):
        """It goes on at the same line, wherever that is now. If that line is gone, the story ends."""
        first = "story s() { say(1)\n wait 0.5\n say(2)\n wait 1\n say(3) }"
        cases = {first: "1 2 3 ", "story s() { wait 0.25\n say(9)\n wait 0.5\n more = 4\n say(more)\n wait 1\n say(33) }": "1 4 33 ",
                 "story s() { say(9)\n wait 0.75\n say(8) }": "1 "}
        with tempfile.TemporaryDirectory() as folder:
            for second, wanted in cases.items():
                for story, main in ((first, "t_go(); t_go(); t_keep();"),
                                    (second, "t_back(); for (int i = 0; i < 9; i++) t_go(); for (int i = 0; i < t_a_log_count(); i++) "
                                             'printf("%d ", t_a_log_get(i)); printf("%d", t_a_s_count());')):
                    header, source = compile_text({"main": self.MAIN.replace('"kept"', f'"{folder}/kept"'), "a": self.A + story + self.BEGIN % "s()"}, "t")
                    with tempfile.TemporaryDirectory() as built:
                        done = build_and_run(Path(built), header, source, main)
                self.assertEqual(done.stdout, wanted + "0", second)

    CASES = {
        "def f() { wait 2 }": "only a story can wait",
        "story s() { in order log as n { wait 1 } }": "cannot wait while it goes through a group",
        "story s() { take 1 as far { wait 1 } }": "cannot wait there",
        "story s() { take 1 as far { far = 2 } }": "cannot be changed",
        "story s() { wait 1\n clear s }": "removes from its own stories",
        "story s() { wait 1\n f() }\ndef f() { remove s where n == 1 }\nstory more(int n) { }": "unknown name 'n'",
        "story s() { wait 1\n f() }\ndef f() { clear s }": "removes from its own stories",
        "story s() -> int { }": "cannot return",
        "story s() { return 1 }": "does not say it returns",
        "story s() { x = \"a\"\n wait 1 }": "keeping text",
        "story s() { when 1 > 0 { x = 1 }\n when 1 > 0 { x = 2.5 } }": "can only be one thing",
        "story s(int log) { }": "already taken",
        "story s(int a, int a) { }": "same name",
        "story s(int n) { }\ndef f() { s(1.5) }": "expected int",
        "story s() { wait t(1) }": "no function called 't'",
        "story s() { wait 3 > 2 }": "expected float",
    }

    def test_errors(self):
        for code, message in self.CASES.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text({"main": self.MAIN, "a": self.A + "def update() { }\n" + code}, "t")
            self.assertIn(message, str(caught.exception))
        for files, message in (({"main": "story s() { }"}, "main gives the turns"),
                               ({"main": "def f() { a.update() }", "a": "story s() { wait 1 }\ndef update() { }"}, "how many seconds a step is"),
                               ({"main": "", "a": "story s() { }"}, "update"),
                               ({"main": "def f() { a.update() }", "a": "story s() { }\ndef update() { }", "b": "def update() { a.s() }"},
                                "only a can begin")):
            with self.subTest(files=files), self.assertRaises(CompileError) as caught:
                compile_text(files, "t")
            self.assertIn(message, str(caught.exception))


class SmallTypes(unittest.TestCase):
    """Yes and no, and dividing ints."""
    CODE = """
        layout door { int number
         bool is_open
         vec3 place
         bool is_locked }
        memory { doors = room for 9 door, packed by PACKING
            lamps = 5 bool
            is_day = bool(true)
            is_late = bool }
        def put(int number, bool is_open) { add door(number, is_open, vec3(1, 2, 3), not is_open) to doors }
        def turn() {
            each doors where is_open { is_locked = number == 2 }
            doors.is_open = false where number > 2
            lamps.1 = is_day
            in order lamps as lamp at i { when i == 4 { lamps.i = not lamp } }
            is_day = is_day == is_late
            find doors as it where is_open and not is_locked { is_late = it.is_open != false }
        }
        def keep(int how) { choose {
            when how == 0 { save everything to "kept" otherwise { stop "no" } }
            when how == 1 { load everything from "kept" otherwise { stop "no" } }
            when how == 2 { save doors to "doors" otherwise { stop "no" } }
            otherwise { load doors from "doors" otherwise { stop "no" } } } }
        def divide(int a, int b) -> int { return a / b }
        def left(int a, int b) -> int { return rest(a, b) }
        """

    def test_bytes(self):
        code = """memory { signs = room for 9 byte }
            def put(int n) { add as_byte(n) to signs }
            def sum_of(int i) -> int { return as_int(signs.i) * 1000 + 1 }"""
        done = run(code, """for (int i = -300; i < 600; i += 100) t_put(i);
            for (int i = 0; i < 9; i++) printf("%d ", t_sum_of(i));""", "item")
        self.assertEqual((done.stdout, done.stderr), ("1 1 1 1 100001 200001 255001 255001 255001 ", ""))

    def play(self, main):
        said = set()
        for packing in ("item", "field"):
            header, source = compile_text(self.CODE.replace("PACKING", packing), "t")
            with tempfile.TemporaryDirectory() as folder:
                old = Path.cwd()
                os.chdir(folder)
                try:
                    done = build_and_run(Path(folder), header, source, main)
                finally:
                    os.chdir(old)
            said.add((done.stdout, done.stderr))
        self.assertEqual(len(said), 1)
        return said.pop()

    SHOW = """
        #define SHOW() for (int i = 0; i < t_doors_count(); i++) printf("%d%d%d ", t_doors_get(i).number, t_doors_get(i).is_open, t_doors_get(i).is_locked); \\
            for (int i = 0; i < 5; i++) printf("%d", t_lamps_get(i)); printf(" %d%d|", t_is_day_get(0), t_is_late_get(0));
        t_put(1, true); t_put(2, true); t_put(3, true); t_put(4, false);
    """

    def test_yes_and_no(self):
        self.assertEqual(self.play(self.SHOW + "SHOW() t_turn(); SHOW()"), ("110 210 310 401 00000 10|110 211 300 401 01001 01|", ""))

    def test_saved(self):
        said, trouble = self.play(self.SHOW + "t_turn(); t_keep(0); t_keep(2); SHOW() t_turn(); t_put(5, 1); t_keep(3); SHOW() t_keep(1); SHOW()")
        first, second, third = said.strip("|").split("|")
        self.assertEqual((first, trouble), (third, ""))
        self.assertEqual(first.split()[:4], second.split()[:4])

    def test_an_int_becomes_a_bool(self):
        """While a game is changed, 7 becomes yes and 0 becomes no. And back, yes is 1."""
        one = "layout lamp { int number\n KIND is_on }\nmemory { lamps = room for 3 lamp }\ndef put(int n, KIND on) { add lamp(n, on) to lamps }\n" \
              "def keep() { save everything to \"FOLDER/kept\" otherwise { } }\ndef back() { load everything from \"FOLDER/kept\" otherwise { } }"
        with tempfile.TemporaryDirectory() as folder:
            for kind, main, wanted in (("int", "t_put(1, 7); t_put(2, 0); t_keep();", ""),
                                       ("bool", 'SHOW t_keep();', "1 0 "), ("int", "SHOW", "1 0 ")):
                header, source = compile_text(one.replace("KIND", kind).replace("FOLDER", folder), "t")
                with tempfile.TemporaryDirectory() as built:
                    done = build_and_run(Path(built), header, source, main.replace(
                        "SHOW", 't_back(); for (int i = 0; i < t_lamps_count(); i++) printf("%d ", t_lamps_get(i).is_on);'))
                self.assertEqual((done.stdout, done.stderr), (wanted, ""))

    def test_rounds_down(self):
        numbers = [0, 1, 2, 7, 8, 9, -1, -7, -8, -9, 2**31 - 1, -2**31]
        main = f"const int all[] = {{{', '.join(map(str, numbers[:-1]))}, INT32_MIN}};" + """
            for (int i = 0; i < 12; i++) for (int k = 1; k < 12; k++) printf("%d %d ", t_divide(all[i], all[k]), t_left(all[i], all[k]));"""
        wrap = lambda x: (x + 2**31) % 2**32 - 2**31
        wanted = [x for a in numbers for b in numbers[1:] for x in (wrap(a // b), a % b)]
        self.assertEqual(self.play(main.replace('"t.h"', '"t.h"')), (" ".join(map(str, wanted)) + " ", ""))

    def test_by_zero(self):
        self.assertIn("this divides by 0", self.play("t_divide(1, 0);")[1])
        self.assertIn("this divides by 0", self.play("t_left(1, 0);")[1])

    CASES = {"def f(int a) -> int { return a / 0 }": "nothing can be divided by 0", "def f(int a) -> int { return rest(a, 0) }": "divided by 0",
             "def f(int a) -> float { return a / 2 }": "expected float", "def f() { is_day = 1 }": "this is the memory 'is_day', and what goes in is another type",
             "memory { x = bool(1) }": "or true for a bool", "def f() { true = false }": "already taken", "memory { false = int }": "already taken",
             "def f(bool a) -> bool { return a < true }": "does not work on bool"}

    def test_errors(self):
        for code, message in self.CASES.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text(self.CODE.replace("PACKING", "item") + code, "t")
            self.assertIn(message, str(caught.exception))


class Each(unittest.TestCase):
    """All items at once. It must not matter how many cores help, how memory is packed, or how near things are found."""
    WAYS = [("", "item"), ("#define PLEXI_THREADS 0\n", "field"), ("#define PLEXI_THREADS 1\n", "item"),
            ("#define PLEXI_THREADS 1\n", "field"), ("#define PLEXI_NEAR 0\n#define PLEXI_NAMES 0\n", "item")]

    def play(self, code, main):
        said = set()
        for how, packing in self.WAYS:
            files = {f: t.replace("PACKING", packing) for f, t in (code if isinstance(code, dict) else {"main": code}).items()}
            header, source = compile_text(files, "t")
            with tempfile.TemporaryDirectory() as folder:
                done = build_and_run(Path(folder), header, how + source, main)
            self.assertEqual(done.stderr, "")
            said.add(done.stdout)
        self.assertEqual(len(said), 1, said)
        return said.pop()

    def test_tell_each_other(self):
        """Inside each, an item reaches another one of its own file with a message. It arrives in the next turn."""
        code = """layout bee { int number
 float food }
layout gift { int who
 float food }
memory { bees = room for 3000 bee, named by number, packed by PACKING }
def put(int number) { add bee(number, as_float(number)) to bees }
when told gift as it { bees.food = (bees.food + it.food) * 0.75 named it.who }
def update() { each bees { when food > 1 {
    tell main gift(rest(number * 7 + 1, 3000), food / 2)
    food = food / 2 } } }"""
        files = {"main": "def go() { hive.update() }\ndef put(int n) { hive.put(n) }", "hive": code.replace("tell main", "tell hive")}
        main = """for (int i = 0; i < 3000; i++) t_put(i);
            for (int i = 0; i < 20; i++) { t_go(); if (i == 0) printf("%g ", t_hive_bees_get(15).food); if (i == 1) printf("%g|", t_hive_bees_get(15).food); }
            for (int i = 0; i < 3000; i++) printf("%a ", t_hive_bees_get(i).food);"""
        self.assertTrue(self.play(files, main).startswith("7.5 3.1875|"))    # 2 gives him half of 2: (7.5 + 1) * 0.75, and then half again

    ANT = """layout ant { int number
 int kind
 int friend
 vec3 place
 float food }
layout note { int who
 int what }
memory { ants = room for 3000 ant, packed by PACKING, near by place and kind, named by number
    notes = room for 9000 note
    total = int }
def put(int number, int kind, vec3 place) { add ant(number, kind, 0, place, 1) to ants }
"""

    def test_everyone_sees_how_it_was(self):
        code = self.ANT + """
            def go() {
                each ants as me at i where number != 3 {
                    before = i - 1
                    when before >= 0 { friend = ants.before.friend + 1 }
                    food = food * 2
                    food = food + as_float(friend)
                }
            }"""
        main = """for (int i = 0; i < 6; i++) t_put(i, 0, (vec3){0, 0, 0});
            t_go(); t_go();
            for (int i = 0; i < 6; i++) printf("%d/%g ", t_ants_get(i).friend, t_ants_get(i).food);"""
        self.assertEqual(self.play(code, main), "0/4 1/7 2/8 0/1 1/7 2/8 ")

    def test_messages_keep_their_order(self):
        code = self.ANT + """
            def go() {
                each ants as me at i {
                    n = 0
                    repeat until n == kind { add note(number, n) to notes
                        n = n + 1 }
                    when number == 700 { add ant(5000, 9, 1, place, 7) to ants }
                    kind = kind + 1
                }
            }"""
        main = """for (int i = 0; i < 2500; i++) t_put(i, i % 3, (vec3){0, 0, 0});
            t_go();
            int at = 0, bad = 0;
            for (int i = 0; i < 2500; i++) for (int k = 0; k < i % 3; k++, at++) bad += t_notes_get(at).who != i || t_notes_get(at).what != k;
            printf("%d %d %d %d %d", at == t_notes_count(), bad, t_ants_count(), t_ants_get(2500).number, t_ants_get(2500).kind);"""
        self.assertEqual(self.play(code, main), "1 0 2501 5000 9")

    def test_nearest_is_the_same_as_looking_at_all(self):
        code = self.ANT + """
            def pick(int a, int b, vec3 here, float far) -> int {
                answer = -1
                find ants as it at i where kind == a nearest to here { answer = i }
                find ants as it at i where number > b and kind == a nearest to here within far { answer = answer * 7 + i }
                find ants as it at i nearest to here within far { answer = answer * 7 + i } otherwise { answer = answer - 5 }
                find ants as it named b nearest to here within far { answer = answer * 7 + it.kind }
                return answer
            }
            def go() {
                each ants as me {
                    find ants as it at i where kind == me.kind and number != me.number nearest to place { friend = i } otherwise { friend = -1 }
                    friend = friend * 7 + pick(kind + 1, number, place, food)
                }
            }
            def move(int seed) {
                ants.place = ants.place + shift(ants.number, seed)
                ants.kind = ants.kind + 1 where number == seed
                remove ants where number == seed * 3
            }
            def shift(int who, int seed) -> vec3 { return vec3(luck(who, seed) - 0.5, luck(seed, who) - 0.5, 0) * 9 }"""
        main = """
            unsigned seed = 1, hash = 2166136261u;
            #define LUCK(n) ((int)((seed = seed * 1664525u + 1013904223u) >> 9) % (n))
            for (int round = 0; round < 60; round++) {
                while (t_ants_count()) { t_empty(); }
                int count = round % 6 == 0 ? LUCK(20) : LUCK(round % 5 ? 300 : 2000), wide = 1 + LUCK(900), high = LUCK(3) ? 1 + LUCK(900) : 1, kinds = 1 + LUCK(200);
                float middle = LUCK(4) ? 0 : 1e6f, part = LUCK(2) ? 1 : 0.37f;
                if (LUCK(3)) kinds = 1 + LUCK(3);
                for (int i = 0; i < count; i++) {
                    float x = LUCK(wide) * part, y = LUCK(high) * part, z = LUCK(5) ? 0 : LUCK(50);
                    vec3 place = {middle + x, y - middle, z};
                    int kind = LUCK(kinds) - 1;
                    if (round == 13 && i == 5) place.x = 0.0f / (float)(LUCK(1));       /* no number */
                    if (round == 14 && i == 5) place.y = 1.0f / (float)(LUCK(1));       /* no end */
                    if (round == 15) place.x *= 1e30f;
                    t_put(i, kind, place);
                }
                for (int k = 0; k < 3; k++) {
                    t_go();
                    for (int i = 0; i < t_ants_count(); i++) hash = (hash ^ (unsigned)t_ants_get(i).friend) * 16777619u;
                    for (int q = 0; q < 30; q++) {
                        int a = LUCK(4) - 1, b = LUCK(100), x = LUCK(2000) - 500, y = LUCK(2000) - 500, far = LUCK(60) - 5;
                        hash = (hash ^ (unsigned)t_pick(a, b, (vec3){middle + x, y - middle, 0}, far)) * 16777619u;
                    }
                    t_move(LUCK(50));
                }
            }
            printf("%u", hash);"""
        self.play(code.replace("def move", "def empty() { clear ants }\ndef move"), main.replace("0.0f / (float)(LUCK(1))", "__builtin_nanf(\"\")").replace("1.0f / (float)(LUCK(1))", "__builtin_inff()"))

    def test_in_files_that_run_together(self):
        a = """layout ant { int number
 vec3 place }
layout hello { int who }
memory { ants = room for 900 ant, packed by PACKING, near by place
    got = int }
when told hello as it { got = got * 31 + it.who }
def put(int number, vec3 place) { add ant(number, place) to ants }
def update() { each ants as me { place = place + vec3(1, 0, 0) } }"""
        b = """layout bee { int number
 int sees }
memory { bees = room for 900 bee, packed by PACKING }
def put(int number) { add bee(number, 0) to bees }
def look(vec3 here) -> int { answer = -1
 find a.ants as it nearest to here { answer = it.number }
 return answer }
def update() { each bees { sees = sees * 3 + look(vec3(as_float(number) * 0.7, 0, 0))
 tell a hello(number) } }"""
        main = """def put(int n) { a.put(n, vec3(as_float(n), 0, 0))
 b.put(n)
 c.put(n) }
def go() { together { a.update()
 b.update()
 c.update() } }"""
        c = b.replace("layout bee { int number\n int sees }\n", "").replace("tell a hello(number)", "tell a hello(number + 1000)")
        out = self.play({"main": main, "a": a, "b": b, "c": c}, """for (int i = 0; i < 700; i++) t_put(i);
            for (int i = 0; i < 4; i++) t_go();
            unsigned hash = 1; for (int i = 0; i < 700; i++) hash = hash * 31 + (unsigned)(t_b_bees_get(i).sees * 2 + t_c_bees_get(i).sees);
            printf("%d %u %d", t_b_bees_get(100).sees, hash, t_a_got_get(0));""")
        self.assertEqual(out.split()[0], str(((70 * 3 + 69) * 3 + 68) * 3 + 67))

    def test_in_a_story(self):
        code = {"main": "constant step = 0.5\ndef go() { together { a.update() } }", "a": """layout ant { int number
 float food }
memory { ants = 300 ant, packed by PACKING }
story feed(float much) { n = 2
 repeat until n == 0 { wait 0.5
  each ants at i { more = much * as_float(i)
   food = food + more }
  n = n - 1 } }
def update() { when ants.1.food == 0 and count(feed) == 0 { feed(2) } }"""}
        self.assertEqual(self.play(code, 'for (int i = 0; i < 8; i++) t_go(); printf("%g %g", t_a_ants_get(1).food, t_a_ants_get(299).food);'), "4 1196")

    CASES = {
        "each ants { total = 1 }": "this is the memory 'total', and inside each only the row itself can change",
        "each ants { ants.0.food = 1 }": "it can only change its own fields",
        "each ants as me { me.food = 1 }": "write food = ..., without 'me'",
        "each ants { clear notes }": "it can only change itself",
        "each ants { remove ants where food > 1 }": "it cannot remove anything",
        "each ants { put(1, 1, place) }": "only use functions with ->",
        "each ants { each ants { food = 1 } }": "each inside each",
        "each ants { food = 1 where food > 2 }": "needs no 'where'",
        "x = 1\n each ants { x = 2 }": "'x' from outside cannot be changed",
        "food = 1\n each ants { food = 2 }": "both a field and a variable",
        "each ants { food = place }": "expected float",
        "each ants { colour = 1 }\n total = colour": "unknown name 'colour'",
        "each total { total = 1 }": "not a group",
        "find ants as it nearest to it.place { }": "cannot use 'it'",
        "find ants as it nearest to 5 { }": "expected vec3",
        "find ants as it nearest to vec3(1, 1, 1) within 1 > 2 { }": "expected float",
        "find notes as it nearest to vec3(1, 1, 1) { }": "say where a thing in 'notes' is",
        "in order ants as it { each ants { add ant(1, 1, 1, place, 1) to ants } }": "cannot grow or shrink",
    }

    def test_errors(self):
        for code, message in self.CASES.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text(self.ANT.replace("PACKING", "item") + "def f() { " + code + " }", "t")
            self.assertIn(message, str(caught.exception))
        for code, message in (("near by kind", "no vec3 'kind'"), ("near by place and food", "no int 'food'")):
            with self.assertRaises(CompileError) as caught:
                compile_text(self.ANT.replace("PACKING", "item").replace("near by place and kind", code), "t")
            self.assertIn(message, str(caught.exception))


class Outside(unittest.TestCase):
    """What is written in C: values go there and back, and only at moments when that is safe."""
    BLOCK = "outside c { def say(text what, int n, vec3 v)\n def pick(int n) -> vec3\n def ready(bool b) -> bool\n def tick() }"
    C = """
        #include <stdio.h>
        #include "outside.h"
        void c_say(const char *what, int32_t n, vec3 v) { printf("%s %d %g %g|", what, n, v.x, v.z); }
        vec3 c_pick(int32_t n) { return (vec3){n, n * 2, n * 3}; }
        bool c_ready(bool b) { return !b; }
        void c_tick(void) { printf("tick|"); }"""

    def play(self, files, main, outside=None):
        from compiler import outside_header, understand
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            header, source = compile_text(files, "t")
            (folder / "outside.h").write_text(outside_header(understand(files), "c"))
            (folder / "c.c").write_text(outside or self.C)
            subprocess.run(["gcc", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-c", f"-I{folder}", str(folder / "c.c"), "-o",
                            str(folder / "c.o")], check=True)
            (folder / "t.h").write_text(header)
            (folder / "t.c").write_text(source)
            (folder / "main.c").write_text('#include "t.h"\n#include <stdio.h>\nint main(void) {' + main + "}")
            subprocess.run(["gcc", "-std=gnu11", "-O2", "-Wall", "-Wextra", "-Werror", "-pthread", "-fsanitize=address,undefined",
                            f"-I{folder}", *(str(folder / f) for f in ("t.c", "main.c", "c.o")), "-o", str(folder / "run")], check=True)
            return subprocess.run([folder / "run"], capture_output=True, text=True)

    def test_there_and_back(self):
        lib = "memory { letters = room for 2000 byte }\n" + self.BLOCK + "\ndef fill(int n) { repeat until count(letters) == n { add 97 to letters } }"
        main = """use lib
        def go(int n) { lib.fill(n)
            lib.say(part(lib.letters, 1, n - 1), n, lib.pick(n))
            other.draw() }"""
        other = 'def draw() { when lib.ready(1 > 2) { lib.say("yes", 1, vec3(1, 2, 3)) }\n lib.tick() }'
        done = self.play({"main": main, "lib": lib, "other": other}, "t_go(4); t_go(1200);")
        self.assertEqual(done.stdout, "aaa 4 4 12|yes 1 1 3|tick|")
        self.assertIn("line 3: this text has 1199 letters, and only 1000 can go outside", done.stderr)

    CASES = {
        "def f() -> bool { return ready(1 > 2) }": "Only a function without -> can use it",
        "def f() { expects ready(1 > 2) }": "Only a function without -> can use it",
        "def f() { ready(1 > 2) }": "never used",
        "memory { many_things = 5 vec3 }\ndef f() { say(\"a\", 1, many_things) }": "cannot run on many",
        "def f() { together { a.update() } }": "nothing outside can be used while files run together",
        "def f() { say(1, 1, vec3(1, 1, 1)) }": "expected text",
        "outside c { def tick() }": "outside already",
        "outside d { def g() { } }": "it has no { } here",
        "outside d { def g(byte b) }": "outside only understands",
        "outside d { def g() -> text }": "cannot give text back",
        "use nothing": "no package called 'nothing'",
        "def tick() { }": "already taken",
    }

    def test_errors(self):
        for code, message in self.CASES.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text({"main": self.BLOCK + "\n" + code, "a": "def update() { deep() }\ndef deep() { door.knock() }",
                              "door": "outside wood { def knock() }"}, "t")
            self.assertIn(message, str(caught.exception))


class Touching(unittest.TestCase):
    """The fast search must give exactly what comparing all with each other gives, whatever the world looks like."""
    CODE = """
    layout crate { int kind
 vec3 at_
 vec3 half
 vec3 push
 float weight
 int friends }
    memory {
        crates = room for 700 crate, packed by PACKING, touching by middle and half
        pairs  = room for 300000 pair
    }
    layout pair { int one
 int two }
    def put(crate c) { add c to crates }
    def empty() { clear crates }
    def shove(crate me, crate it) -> vec3 { return (me.middle - it.middle) * it.weight }
    def look(float slow) {
        crates.friends = count(touching crates)
        crates.push = sum(shove(crates, touching crates) * slow) where kind == 1
        crates.weight = crates.weight + sum(touching crates.weight) * 0.1
        clear pairs
        in order touching crates as a at i and b at j { when a.kind + b.kind > 1 { add pair(i, j) to pairs } }
    }
    def move(vec3 by_) { crates.middle = crates.middle + by_ * crates.weight }
    def total() -> vec3 { return sum(crates.push) }
    """.replace("at_", "middle").replace("by_", "way")
    MAIN = """
    static unsigned seed = 1;
    #define LUCK(x) seed = seed * 1664525u + 1013904223u; float x = (seed >> 8) / 16777216.0f;
    static unsigned long long hash = 14695981039346656037u;
    #define MIX(v) do { unsigned bits_; __typeof__(v) v_ = v; memcpy(&bits_, &v_, 4); hash = (hash ^ bits_) * 1099511628211u; } while (0)
    long friends = 0;
    for (int world = 0; world < 60; world++) {
        t_empty();
        int many = world < 5 ? world : 20 + world * 11;
        if (world == 40) many = 700;
        float wide = 10 + 40 * (world % 7), deep = world % 3 ? 0 : 60, far = world % 5 == 4 ? 1e7f : 0;
        for (int i = 0; i < many; i++) {
            LUCK(a) LUCK(b) LUCK(c1) LUCK(d) LUCK(e) LUCK(f)
            float size = 1 + a * (world % 4) * 3;
            if (world % 2 && i % 97 == 5) size = 200;
            if (world == 33) size = 0.5f;
            crate c = {i % 3, {b * wide - 90, c1 * wide, d * deep}, {size, 1 + e, world % 3 == 1 ? 0 : 1}, {0, 0, 0}, 0.5f + f, 0};
            if (world == 33) c.middle = (vec3){(float)(i % 25), (float)(i / 25), 0};   /* exactly side by side */
            if (world % 3 == 1) c.middle.z = i % 2;       /* flat, in two layers */
            if (i % 50 == 7) c.middle.x += far;
            if (i == 11 && world % 6 == 5) c.middle.y = 0.0f / 0.0f * 1;
            if (i == 12 && world % 6 == 5) c.half.x = 1.0f / 0.0f;
            if (i == 13 && world % 6 == 5) c.half.x = -1;
            t_put(c);
        }
        for (int step = 0; step < 3; step++) {
            t_look(0.25f);
            t_move((vec3){0.5f, -0.25f, 0});
            for (int i = 0; i < t_crates_count(); i++) {
                crate c = t_crates_get(i);
                friends += c.friends;
                if (c.push.x == c.push.x && c.push.y == c.push.y) { MIX(c.push.x); MIX(c.push.y); }
                if (c.weight == c.weight) MIX(c.weight);
                MIX(c.friends);
            }
            for (int i = 0; i < t_pairs_count(); i++) { pair p = t_pairs_get(i); MIX(p.one); MIX(p.two); }
        }
    }
    printf("%ld %016llx", friends, hash);"""

    def test_same_as_comparing_all(self):
        seen = {}
        for packing in ("item", "field"):
            header, source = compile_text(self.CODE.replace("PACKING", packing), "t")
            for extra in ("", "#define PLEXI_SEARCH 0", "#define PLEXI_THREADS 0", "#define PLEXI_THREADS 1"):
                with tempfile.TemporaryDirectory() as folder:
                    done = build_and_run(Path(folder), header.replace("#ifndef", "#include <string.h>\n#ifndef", 1),
                                         extra + "\n" + source, self.MAIN)
                self.assertEqual(done.stderr, "")
                seen[packing, extra] = done.stdout
        self.assertEqual(len(set(seen.values())), 1, seen)
        self.assertGreater(int(done.stdout.split()[0]), 100000)

    def test_by_hand(self):
        header, source = compile_text(self.CODE.replace("PACKING", "field"), "t")
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), header, source, """
                for (int i = 0; i < 4; i++) t_put((crate){1, {i * 1.5f + (i == 3), 0, 0}, {1, 1, 1}, {0, 0, 0}, 1, 0});
                t_look(1);
                for (int i = 0; i < 4; i++) printf("%d %g ", t_crates_get(i).friends, t_crates_get(i).push.x);
                printf("%d %d %d", t_pairs_count(), t_pairs_get(1).one, t_pairs_get(1).two);""")
        self.assertEqual(done.stdout, "1 -1.5 2 0 1 1.5 0 0 2 1 2")

    CASES = {
        "def f() { crates.friends = touching crates.kind }": "use sum( )",
        "def f() { n = sum(touching crates.kind) }": "scratch memory",
        "def f() { crates.0.friends = sum(touching crates.kind) }": "many values cannot go into one place",
        "def f() -> int { return sum(sum(touching crates.kind)) }": "cannot change memory",
        "def f() { remove crates where sum(touching crates.kind) == 1 }": "in a field first",
        "def f() { remove crates where count(touching crates) == 1 }": "in a field first",
        "def f() { pairs.one = sum(touching pairs.one) }": "first say how big things in 'pairs' are",
        "def f() { in order touching crates as a and b { remove crates where kind == 1 } }": "cannot grow or shrink",
        "def f() { in order touching crates as a and b { look(1) } }": "asks again what touches",
        "def f() { in order touching crates as a and b { a = b } }": "cannot be changed",
        "memory { more = 5 crate, touching by middle and weight }": "no vec3 'weight'",
        "memory { more = crate, touching by middle and half }": "nothing to touch",
        "memory { more = 5 crate, touching by middle and half } \n"
        "def f() { crates.kind = sum(touching more.kind) }": "different groups",
    }

    def test_errors(self):
        for code, message in self.CASES.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text(self.CODE.replace("PACKING", "item") + code, "t")
            self.assertIn(message, str(caught.exception))

    def test_only_the_owner_can_ask(self):
        with self.assertRaises(CompileError) as caught:
            compile_text({"main": "def f() { in order touching b.crates as x and y { } }",
                          "b": self.CODE.replace("PACKING", "item")}, "t")
        self.assertIn("only b can ask", str(caught.exception))


class NearestFirst(unittest.TestCase):
    """in order ... nearest: the smallest comes first, and who is the same comes in the order of memory."""

    def test_like_sorting(self):
        dice = random.Random(5)
        for packing in ("item", "field"):
            for count in (0, 1, 39, 40, 700):
                values = [dice.choice([dice.uniform(-9, 9), dice.randint(-3, 3), 0.0, -0.0, 1e30, -1e-30]) for _ in range(count)]
                code = f"""layout dot {{ float far
                        int number
                        vec3 place }}
                    memory {{ dots = room for 700 dot, packed by {packing}
                        seen = room for 9000 int }}
                    def put(float far) {{ add dot(far, count(dots), vec3(far, 0, 0)) to dots }}
                    def go() {{
                        in order dots as it at i where rest(number, 7) != 2 nearest it.far {{ add i to seen
                            dots.i.far = -it.far
                            dots.i.number = it.number + 1 }}
                        add -1 to seen
                        dots.number = 0
                        in order dots as it at i nearest to vec3(1, 0, 0) within 2 {{ add i to seen
                            in order dots as other at k where i == 0 and it.far == other.far nearest -as_float(k) {{ add k to seen }} }}
                    }}"""
                with tempfile.TemporaryDirectory() as folder:
                    header, source = compile_text(code, "t")
                    puts = "".join(f"t_put({float(v)!r}f);" for v in values)
                    done = build_and_run(Path(folder), header, source, puts + 'printf("%d,", t_seen_count()); t_go(); for (int i = 0; i < t_seen_count(); i++) printf("%d,", t_seen_get(i));')
                self.assertEqual(done.stderr, "")
                values = [struct.unpack("f", struct.pack("f", v))[0] for v in values]
                wanted = [0] + sorted((i for i in range(count) if i % 7 != 2), key=lambda i: values[i]) + [-1]
                now = [v if i % 7 == 2 else -v for i, v in enumerate(values)]
                for i in sorted((i for i in range(count) if abs(values[i] - 1) <= 2), key=lambda i: round_to_float((round_to_float(values[i] - 1)) ** 2)):
                    wanted.append(i)
                    if i == 0:
                        wanted += [k for k in reversed(range(count)) if now[k] == now[0]]
                self.assertEqual([int(n) for n in done.stdout.split(",")[:-1]], wanted, (packing, count))

    def test_errors(self):
        for code, message in {"in order dots as it nearest it.number { }": "expected float",
                              "in order dots as it nearest it.far { remove dots where far > 1 }": "cannot grow or shrink",
                              "in order dots as it nearest to it.place { }": "the same for all"}.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text("layout dot { float far\n int number\n vec3 place }\nmemory { dots = room for 9 dot }\ndef f() { " + code + " }", "t")
            self.assertIn(message, str(caught.exception))


def round_to_float(value):
    return struct.unpack("f", struct.pack("f", value))[0]


class Many(unittest.TestCase):
    """C can look at a whole group with one call."""
    LIB = """layout dot { vec3 place
            int kind }
        layout ant { vec3 place
            int kind }
        memory { dots = room for 5 dot
            split = room for 5 dot, packed by field
            ants = room for 5 ant
            small = room for 9 byte
            scores = 3 float
            alone = dot }
        outside c { def show(many dot all, int scale, many float s, many byte b) }"""

    def test_c_gets_all(self):
        fill = """
        def fill(int n) { repeat until count(dots) == n { add dot(vec3(1, 2, as_float(count(dots))), count(dots) * 2) to dots
                add 97 to small }
            scores = 1.5 }"""
        main = """use lib
        def go(int n) { lib.fill(n)
            lib.show(lib.dots, 10, lib.scores, lib.small) }"""
        outside = """
            #include <stdio.h>
            #include "outside.h"
            void c_show(const dot *all, int32_t count, int32_t scale, const float *s, int32_t scores, const uint8_t *b, int32_t letters)
            {
                for (int i = 0; i < count; i++) printf("%g %d,", all[i].place.z, all[i].kind * scale);
                printf(" %d %g %d %.*s|", scores, s[2], letters, letters, (const char *)b);
            }"""
        done = Outside.play(self, {"main": main, "lib": self.LIB + fill}, "t_go(0); t_go(3); t_go(5);", outside)
        self.assertEqual((done.stdout, done.stderr), (" 3 1.5 0 |0 0,1 20,2 40, 3 1.5 3 aaa|0 0,1 20,2 40,3 60,4 80, 3 1.5 5 aaaaa|", ""))

    def test_errors(self):
        for given, message in {"split": "packed by", "ants": "dot", "scores": "dot", "alone": "whole group", "1": "whole group"}.items():
            with self.subTest(given=given), self.assertRaises(CompileError) as caught:
                compile_text({"main": self.LIB + f"\ndef go() {{ show({given}, 1, scores, small) }}"}, "t")
            self.assertIn(message, str(caught.exception))


class Clock(unittest.TestCase):
    """Files run by themselves, and main only adds what is special."""
    A = """memory { turns = int
            seen = int
            begun = int }
        def start() { begun = begun + 1 }
        def update() { turns = turns + 1
            seen = b.turns }"""
    B = "memory { turns = int }\ndef update() { turns = turns + 1 }"

    def play(self, files, main, shown):
        with tempfile.TemporaryDirectory() as folder:
            header, source = compile_text(files, "t")
            return build_and_run(Path(folder), header, source, main + f'printf("{" ".join(["%d"] * len(shown))}", {", ".join(shown)});').stdout

    def test_nothing_in_main(self):
        shown = ["t_a_turns_get(0)", "t_b_turns_get(0)", "t_a_seen_get(0)", "t_a_begun_get(0)", "t_ticks_get(0)"]
        done = self.play({"main": "// nothing", "a": self.A, "b": self.B}, "t_start(); t_update(0.051f); t_update(0.001f);", shown)
        self.assertEqual(done, "3 3 2 1 3")

    def test_what_main_adds(self):
        main = """constant step = 0.1
            memory { log = int }
            def start() { log = a.begun }
            def listen() { log = log * 10 + 2 }
            def stepped() { log = log * 10 + a.turns + 2 }
            def draw() { log = log * 10 + 9 }"""
        done = self.play({"main": main, "a": self.A, "b": self.B}, "t_start(); t_update(0.21f); t_update(0.01f);", ["t_log_get(0)"])
        self.assertEqual(done, "1234929")

    def test_left_alone(self):
        main = "memory { time = float }\ndef update(float dt) { time = dt\n a.update() }\ndef start() { }"
        done = self.play({"main": main, "a": self.A, "b": self.B}, "t_start(); t_update(1);",
                         ["t_a_turns_get(0)", "t_b_turns_get(0)", "t_a_begun_get(0)"])
        self.assertEqual(done, "1 0 0")


class SameWords(unittest.TestCase):
    def test_a_name_is_gone_after_its_loop(self):
        """test_prove.py found this one with a random program."""
        for before in ("in order things as who { value.0 = who.health }", "find things as who { value.0 = who.health }"):
            code = f"def f() {{ {before}\n each things as me {{ find others as who where who.health > me.health {{ health = who.health }} }} }}"
            result = run(code, 't_f(); printf("%d", t_things_get(1).health);', "field")
            self.assertEqual((result.stdout, result.stderr), ("0", ""))


class TwoLists(unittest.TestCase):
    """Lists that go along: number 3 comes with number 3."""
    CODE = """layout person { int number
 float size }
memory {
    people = room for 6 person, packed by PACKING
    ages   = room for 6 int
    pay    = 4 int
    more   = 4 float
    told   = room for 10 int
}
def start() {
    count i from 1 to 3 { add person(i, 0) to people
 add i * 10 to ages }
    count i below 4 { pay.i = i
 more.i = i * 0.5 }
}
def tell_all() { in order people as p, ages as age at i where age > 10 { add p.number * 1000 + age + i to told } }
def old_first() { in order ages as age, people as p nearest 0.0 - as_float(age) { add p.number to told } }
def grow() { each people as p, ages as age { size = age * 0.5 + number } }
def three() { in order pay as a, more as b { when b > 1 { add a to told } } }
"""

    def test_go_along(self):
        show = 'for (int i = 0; i < t_told_count(); i++) printf("%d ", t_told_get(i));'
        for packing in ("item", "field"):
            code = self.CODE.replace("PACKING", packing)
            main = f"t_start(); t_tell_all(); t_old_first(); t_three(); {show} t_grow(); printf(\"%g\", t_people_get(2).size);"
            code = code.replace("age * 0.5", "as_float(age) * 0.5").replace("+ number", "+ as_float(number)").replace("i * 0.5", "as_float(i) * 0.5")
            result = run(code, main, packing)
            self.assertEqual((result.stdout + result.stderr).strip(), "2021 3032 3 2 1 3 18")

    def test_not_equally_long(self):
        code = self.CODE[:self.CODE.index("def start")].replace("PACKING", "item") + \
            "def start() { add 1 to ages }\ndef f() { in order people as p, ages as age { } }"
        result = run(code, "t_start(); t_f();", "item")
        self.assertIn("people has 0 items and ages has 1, so they cannot go together", result.stderr)
        for line, message in {"in order pay as a, value as b { }": "'pay' has 4 items and 'value' has 10",
                              "in order pay as a, pay as b { }": "there twice",
                              "in order people as p, ages as a { add 1 to ages }": "cannot grow or shrink",
                              "in order pay as a, more as b { b = 1 }": "cannot be changed"}.items():
            with self.subTest(line=line), self.assertRaises(CompileError) as caught:
                run(self.CODE[:self.CODE.index("def start")].replace("PACKING", "item") + f"def f() {{ {line} }}", "", "item")
            self.assertIn(message, str(caught.exception))


class Meets(unittest.TestCase):
    """What happens when two things meet is said in a third file. Compared with looking at every pair."""
    THINGS = """layout ORC { int number
 int kind
 vec3 place
 float reach }
memory { all = room for 300 ORC, packed by PACKING NEAR }
when told seen as it { all.it.number.kind = it.kind }
def start() { count i below MANY { add ORC(i, rest(i, 3), vec3(luck(i, SEED) * 40, luck(i, SEED + 1) * 40, luck(i, SEED + 2) * 3), luck(i, SEED + 3) * 4) to all } }
def update() { all.place = all.place + vec3(0.1, 0, 0) }
"""
    MAIN = """def start() { orc.start()
 keg.start() }
def turn() { TOGETHER orc.update()
 keg.update()
 rules.update() }
"""
    RULES = """layout note { int a
 int b }
memory { notes = room for 30000 note
 twins = room for 30000 note }
when orc.all as o meets keg.all as k within o.reach where k.kind == o.kind or k.kind == 1 { add note(o.number, k.number) to notes
 tell keg seen(k.number, 1) }
when orc.all as one meets orc.all as other within 3 { add note(one.number, other.number) to twins }
def update() { }
"""
    BY_HAND = """layout note { int a
 int b }
memory { notes = room for 30000 note
 twins = room for 30000 note }
def far(vec3 a, vec3 b) -> float { return (a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y) + (a.z - b.z) * (a.z - b.z) }
def update() {
 in order orc.all as o { in order keg.all as k where (k.kind == o.kind or k.kind == 1) and far(k.place, o.place) <= o.reach * o.reach nearest far(k.place, o.place) {
   add note(o.number, k.number) to notes
   tell keg seen(k.number, 1) } }
 in order orc.all as o at i { in order orc.all as k at j where i < j and far(k.place, o.place) <= 9.0 nearest far(k.place, o.place) { add note(o.number, k.number) to twins } }
}
"""

    def test_same_as_every_pair(self):
        show = "".join(f'for (int i = 0; i < t_rules_{g}_count(); i++) printf("%d,%d ", t_rules_{g}_get(i).a, t_rules_{g}_get(i).b); printf("| ");' for g in ("notes", "twins"))
        for many, packing, near, together in ((5, "item", "", False), (200, "field", "", True), (200, "item", ", near by place", False),
                                              (250, "field", ", near by place and kind", True)):
            answers = set()
            for rules, extra in ((self.RULES, ["-DPLEXI_NEAR=1"]), (self.RULES, ["-DPLEXI_NEAR=0"]), (self.BY_HAND, [])):
                files = {"main": self.MAIN.replace("TOGETHER", "together {" if together else ""), "rules": rules}
                files["main"] = files["main"].replace("rules.update() }", "rules.update() } }" if together else "rules.update() }")
                for name, seed in (("orc", 1), ("keg", 50)):
                    text = self.THINGS.replace("ORC", name + "_thing").replace("PACKING", packing).replace("NEAR", near)
                    text = text.replace("MANY", str(many)).replace("SEED", str(seed)).replace("seen as it { all.it.number.kind = it.kind }",
                                                                                               "seen as it { all.kind = it.kind where number == it.number }")
                    files[name] = text.replace("told seen", f"told seen_{name}").replace("seen(", f"seen_{name}(") if name == "orc" else text
                files["rules"] = files["rules"] + "layout seen { int number\n int kind }\nlayout seen_orc { int number\n int kind }\n"
                header, source = compile_text(files, "t")
                with tempfile.TemporaryDirectory() as folder:
                    source = "\n".join(f"#define {e[2:].replace('=', ' ')}" for e in extra) + "\n" + source
                    result = build_and_run(Path(folder), header, source, "t_start(); for (int n = 0; n < 4; n++) t_turn();" + show)
                self.assertEqual(result.stderr, "")
                answers.add(result.stdout)
            self.assertEqual(len(answers), 1, (many, packing, near))
            self.assertGreater(len(answers.pop()), 10)

    def test_only_the_nearest(self):
        rules = self.RULES.replace("meets keg.all", "meets nearest keg.all").replace("meets orc.all", "meets nearest orc.all")
        by_hand = """layout note { int a
 int b }
memory { notes = room for 30000 note
 twins = room for 30000 note }
def far(vec3 a, vec3 b) -> float { return (a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y) + (a.z - b.z) * (a.z - b.z) }
def update() {
 in order orc.all as o { find keg.all as k where (k.kind == o.kind or k.kind == 1) and far(k.place, o.place) <= o.reach * o.reach nearest far(k.place, o.place) {
   add note(o.number, k.number) to notes
   tell keg seen(k.number, 1) } }
 in order orc.all as o at i { find orc.all as k at j where i != j and far(k.place, o.place) <= 9.0 nearest far(k.place, o.place) { add note(o.number, k.number) to twins } }
}
"""
        self.assertEqual(self.notes(rules), self.notes(by_hand))

    def notes(self, rules):
        files = {"main": self.MAIN.replace("TOGETHER", ""), "rules": rules + "layout seen { int number\n int kind }\nlayout seen_orc { int number\n int kind }\n"}
        for name, seed in (("orc", 1), ("keg", 50)):
            text = self.THINGS.replace("ORC", name + "_thing").replace("PACKING", "item").replace("NEAR", ", near by place").replace("MANY", "200").replace("SEED", str(seed))
            text = text.replace("all.it.number.kind = it.kind", "all.kind = it.kind where number == it.number")
            files[name] = text.replace("told seen", "told seen_orc") if name == "orc" else text
        header, source = compile_text(files, "t")
        show = "".join(f'for (int i = 0; i < t_rules_{g}_count(); i++) printf("%d,%d ", t_rules_{g}_get(i).a, t_rules_{g}_get(i).b);' for g in ("notes", "twins"))
        with tempfile.TemporaryDirectory() as folder:
            result = build_and_run(Path(folder), header, source, "t_start(); for (int n = 0; n < 3; n++) t_turn();" + show)
        self.assertEqual(result.stderr, "")
        self.assertGreater(len(result.stdout), 100)
        return result.stdout

    def test_errors(self):
        for rule, message in {
            "when orc.all as o meets nobody.all as k within 1 { }": "not a group in memory",
            "when orc.all as o meets keg.all as k { }": "expected 'within'",
            "when orc.all as o meets keg.all as k within 1 { k.kind = 1 }": "cannot be changed",
            "when orc.all as o meets keg.all as k within 1 { keg.all.kind = 1 }": "belongs to keg",
            "when orc.all as o meets keg.all as k within 1 where kind == 1 { }": "unknown name 'kind'",
        }.items():
            files = {"main": self.MAIN.replace("TOGETHER", ""), "rules": rule + "\ndef update() { }\nlayout seen { int number\n int kind }"}
            for name in ("orc", "keg"):
                files[name] = self.THINGS.replace("ORC", name + "_thing").replace("PACKING", "item").replace("NEAR", "").replace(
                    "MANY", "5").replace("SEED", "1").replace("when told seen as it { all.it.number.kind = it.kind }", "")
            with self.subTest(rule=rule), self.assertRaises(CompileError) as caught:
                compile_text(files, "t")
            self.assertIn(message, str(caught.exception))


class SameName(unittest.TestCase):
    """One word for different kinds of things. What it is given says which one."""
    CODE = """layout orc { vec3 place
 int life }
layout wall { vec3 place
 float high }
memory { all = 3 orc, packed by PACKING
 total = int }
def hit(orc a, wall b) -> int { return 1 }
def hit(orc a, orc b) -> int { return 2 + hit(a, wall) }
def hit(wall a, orc b) -> int { return b.hit(a) * 10 }
def hit() -> int { return 4 }
def size(int n) -> float { return 1 }
def size(float x) -> float { return x * 2 }
def size(vec3 v) -> float { return v.x }
def note(int n) { total = total + n }
def note(orc a) { total = total + a.life }
def go() { note(5)
 all.life = 7
 note(all.0) }
def sizes() { all.place.x = all.life.size()
 all.place.y = size(all.place.x) }
"""

    def test_says_which(self):
        for packing in ("item", "field"):
            main = """t_go(); t_sizes();
            printf("%d %d %g %g", t_a(), t_total_get(0), t_all_get(1).place.y, t_all_get(1).place.x);"""
            code = self.CODE.replace("PACKING", packing) + "def a() -> int { return hit(all.0, all.1) * 1000 + wall.hit(orc) * 10 + hit() }"
            result = run(code, main, packing)
            self.assertEqual((result.stdout + result.stderr).strip(), "3104 12 2 1")

    def test_in_another_file(self):
        files = {"main": """def start() { x = shapes.big(2.5) + shapes.big(1) + dot(1, 2, 3).big()
 total = as_int(x) }
memory { total = int }""", "shapes": """layout dot { float x
 float y
 float z }
def big(int n) -> float { return as_float(n) }
def big(dot d) -> float { return d.z }
def big(float x) -> float { return x }"""}
        header, source = compile_text(files, "t")
        with tempfile.TemporaryDirectory() as folder:
            result = build_and_run(Path(folder), header, source, 't_start(); printf("%d", t_total_get(0));')
        self.assertEqual(result.stdout, "6")

    def test_errors(self):
        for code, message in {"def f() -> int { return hit(1, 2) }": "no 'hit' for (int, int). There is hit(orc, wall) and hit(orc, orc)",
                              "def hit(orc x, wall y) { }": "already taken, also for (orc, wall)",
                              "def two(int a, float b) { }\ndef two(float a, int b) { }\ndef f() { two(1, 2) }": "fits both",
                              "def update() { }\ndef update(int n) { }": "already taken"}.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                run(self.CODE.replace("PACKING", "item") + code, "", "item")
            self.assertIn(message, str(caught.exception))


class Surely(unittest.TestCase):
    """A count asks once before the loop if every index is there. Then nothing may be different, also if they are not there: compiler/surely.py"""
    SOURCE = """memory {
    seen = 100 byte
    level = 100 int
    out = 100 int
    spots = 40 spot, packed by field
    n = 1 int
}
layout spot { int wide, int high }
def go(int from, int many, int by) {
    each seen as x at i { x = as_byte(rest(i * 37, 256)) }
    each level as x at i { x = i * 3 - 7 }
    each spots as me at i {
        wide = i
        high = i * i
    }
    total = 0
    count j below many {
        a = from + j
        b = j * by + 3
        k = level.2 + 1
        c = k + j
        total = total + (as_int(seen.a) - 128) * level.b - level.c
        when j < 5 { total = total + level.j }
    }
    count j from from to from + many - 1 {
        d = 99 - j
        out.j = level.d + total
    }
    count j below many { total = total + spots.j.high * spots.j.wide }
    n.0 = total
}
"""

    @staticmethod
    def wanted(start, many, by):
        level, seen, out = [i * 3 - 7 for i in range(100)], [min(i * 37 % 256, 255) for i in range(100)], [0] * 100

        def at(values, i):
            if not 0 <= i < len(values):
                raise IndexError
            return values[i]
        total = 0
        for j in range(many):
            total += (at(seen, start + j) - 128) * at(level, j * by + 3) - at(level, level[2] + 1 + j) + (at(level, j) if j < 5 else 0)
        for j in range(start, start + many):
            at(out, j)
            out[j] = at(level, 99 - j) + total
        for j in range(many):
            total += at([i ** 3 for i in range(40)], j)
        return total

    def test_the_same_with_one_question(self):
        source = self.SOURCE + "def start() {\n    go(FROM, MANY, BY)\n    page.whole(n.0, 0)\n    page.next()\n    page.show()\n}\n"
        self.assertIn("is_there_(", compile_text(self.SOURCE, "it")[1].split("void it_go(")[-1])
        with tempfile.TemporaryDirectory() as folder:
            stopped = 0
            for start, many, by in ((0, 40, 1), (60, 40, 2), (61, 40, 1), (-1, 10, 1), (0, 0, 1), (3, 10, -1), (3, 4, -1), (3, 5, -1), (0, 41, 1), (5, 30, 3), (5, 34, 3), (2147483600, 5, 1), (0, 10, 2147483647)):
                name = Path(folder) / "main.plexi"
                name.write_text("use page\n" + source.replace("FROM", str(start)).replace("MANY", str(many)).replace("BY", str(by)))
                import play
                from compiler import read_files
                program = play.build_plain(read_files(name), "main", Path(folder) / "built", Path(folder))
                done = subprocess.run([program], capture_output=True, text=True)
                with self.subTest((start, many, by)):
                    try:
                        self.assertEqual(done.stdout.strip(), str(self.wanted(start, many, by)))
                    except IndexError:
                        stopped += 1
                        self.assertEqual(done.returncode, 1)
                        self.assertIn("does not exist", done.stderr)
            self.assertGreater(stopped, 5)


class Lanes(unittest.TestCase):
    """Eight rows of an each side by side, when each adds up a count: emit_c.py in_lanes. The same numbers to the last bit, also for the
    rows that are left over, with a where, and when a place is not there in the middle of eight."""
    SOURCE = """layout weight { float is
 float matters }
memory {
    xs = 300 float
    ys = 900 float
    ws = 75 weight
    vs = 75 weight
}
def fill() {
    each xs as x at i { x = as_float(rest(i * 7, 13)) * 0.25 - 1.0 }
    each ys as y at i { y = as_float(rest(i * 5, 11)) * 0.5 - 2.0 }
}
def weigh(int far) {
    each ws as me at i {
        a = i / 15
        b = rest(i, 15)
        total = 0.0
        count h below 20 {
            a_h = a + h * 5
            b_h = b + h * 15 + far
            total = total + xs.a_h * ys.b_h
        }
        matters = total
        when total < 0 { matters = 0 - total }
    }
    each vs as me at i where i >= 20 and i < 70 {
        total = 0.0
        count h below 30 {
            c = i + h * 10
            total = total + ys.c
        }
        matters = total
    }
}
"""

    @staticmethod
    def wanted():
        xs = [(i * 7 % 13) * 0.25 - 1 for i in range(300)]
        ys = [(i * 5 % 11) * 0.5 - 2 for i in range(900)]
        ws = [abs(sum(xs[i // 15 + h * 5] * ys[i % 15 + h * 15] for h in range(20))) for i in range(75)]
        vs = [sum(ys[i + h * 10] for h in range(30)) if 20 <= i < 70 else 0 for i in range(75)]
        return ws + vs

    def test_the_same_numbers(self):
        header, source = compile_text(self.SOURCE, "t")
        self.assertEqual(source.count("from_lanes_ + 8 <= to_"), 2)
        with tempfile.TemporaryDirectory() as folder:
            show = "for (int i = 0; i < 75; i++) printf(\"%g \", t_ws_get(i).matters); for (int i = 0; i < 75; i++) printf(\"%g \", t_vs_get(i).matters);"
            done = build_and_run(Path(folder), header, source, "t_fill(); t_weigh(0);" + show)
            self.assertEqual(done.stderr, "")
            self.assertEqual([float(x) for x in done.stdout.split()], self.wanted())
            far = build_and_run(Path(folder), header, source, "t_fill(); t_weigh(611);" + show)        # row 4 reads ys.900, in the first eight
        self.assertEqual(far.returncode, 1)
        self.assertIn("does not exist", far.stderr)
        self.assertIn("line 21", far.stderr)


class Joins(unittest.TestCase):
    """Eaches right behind each other that do not wait for each other: the cores wait once for all of them (PLAN 21o, emit_c.py join_runs).
    Side by side when none touches what another writes, in one pass when one reads what one before it writes only in its own row.
    What reads another row of what came before is not joined. The same numbers with and without, on one core and on all."""
    SOURCE = """layout cell { float a
 float b }
memory {
    xs = 300 float
    ys = 300 float
    zs = 100 float
    cs = 200 cell
}
def step(int k) {
    each xs as x at i { x = as_float(rest(i * 7 + k, 13)) * 0.25 }
    each zs as z at i { z = as_float(rest(i * 3 + k, 5)) }
    each ys as y at i {
        j = rest(i * 7, 300)
        y = xs.i * 2.0 + xs.j
    }
    each cs as c at i {
        j = rest(i, 100)
        a = as_float(i) + zs.j
    }
    each cs as c at i { b = a * 3.0 }
    each cs as c at i { a = b + 1.0 }
}
"""

    @staticmethod
    def wanted(k):
        xs = [((i * 7 + k) % 13) * 0.25 for i in range(300)]
        zs = [float((i * 3 + k) % 5) for i in range(100)]
        ys = [xs[i] * 2 + xs[i * 7 % 300] for i in range(300)]
        bs = [(i + zs[i % 100]) * 3 for i in range(200)]
        return xs + zs + ys + [b + 1 for b in bs] + bs

    def test_joined(self):
        header, source = compile_text(self.SOURCE, "t")
        calls = re.findall(r"each_row_later_\(step_rows\d+_, [&\w]+, [\w ]+, \w+, \w+, \d, &\w+, (\d)\);|(each_rows_now_\(\);)|(each_row_\(step)", source[source.index("void t_step(int32_t k)"):])
        ways = "".join(way or ("|" if now else "-") for way, now, alone in calls)
        self.assertEqual(ways, "11|1122|")             # the third reads another row of xs, so it waits for the first two
        show = "".join(f'for (int i = 0; i < {n}; i++) printf("%g ", t_{name}_get(i){field});' for name, n, field in
                       (("xs", 300, ""), ("zs", 100, ""), ("ys", 300, ""), ("cs", 200, ".a"), ("cs", 200, ".b")))
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "t.h").write_text(header)
            (folder / "t.c").write_text(source)
            (folder / "main.c").write_text('#include "t.h"\n#include <stdio.h>\nint main(void) { t_step(0); t_step(4); ' + show + " return 0; }\n")
            for flags in ([], ["-DPLEXI_JOIN=0"], ["-DPLEXI_THREADS=1", "-fsanitize=thread"], ["-DPLEXI_THREADS=1", "-DPLEXI_CORES=3"]):
                with self.subTest(flags=flags):
                    subprocess.run(["gcc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-pthread", "-Wall", "-Wextra", "-Werror", *flags,
                                    f"-I{folder}", str(folder / "t.c"), str(folder / "main.c"), "-o", str(folder / "run")], check=True)
                    done = subprocess.run([folder / "run"], capture_output=True, text=True)
                    self.assertEqual(done.stderr, "")
                    self.assertEqual([float(x) for x in done.stdout.split()], self.wanted(4))


class Contracts(unittest.TestCase):
    """What a file says about itself is exactly what it does."""
    FILES = {"main": """layout hurt { int who }
layout died { int who }
memory { seen = int }
def start() { bank.start() }
def turn() { bank.update()
 shop.update()
 seen = bank.total() + bank.gold.0 }
""", "bank": """contract {
    shows gold, total
    told hurt
    announces died
    promises gold.0 <= 3
    promises sum(gold) >= before(sum(gold))
}
memory { gold = 4 int
 secret = int }
when told hurt as it { gold.0 = gold.0 + it.who
 announce died(it.who) }
def total() -> int { return sum(gold) }
def start() { gold.1 = 5 }
def update() { }
""", "shop": """contract {
    announces hurt
    told hurt
    uses bank
}
when bank announces died as it { announce hurt(1) }
when told hurt as it { }
def update() { tell bank hurt(1) }
"""}

    def build(self, c_code, **change):
        files = {name: text.replace(*change[name]) if name in change else text for name, text in self.FILES.items()}
        header, source = compile_text(files, "t")
        with tempfile.TemporaryDirectory() as folder:
            return build_and_run(Path(folder), header, source, c_code)

    def test_kept(self):
        for turns, wanted in ((1, "5"), (3, "9")):
            result = self.build(f't_start(); for (int i = 0; i < {turns}; i++) t_turn(); printf("%d", t_seen_get(0));')
            self.assertEqual((result.stdout, result.stderr), (wanted, ""))

    def test_a_broken_promise_stops_the_game(self):
        result = self.build("t_start(); for (int i = 0; i < 9; i++) t_turn();")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("gold.0 <= 3", result.stderr)
        result = self.build("t_start(); t_turn();", bank=("def update() { }", "def update() { gold.1 = 0 }"))
        self.assertIn("before(sum(gold))", result.stderr)

    def test_errors(self):
        for change, message in (
            ({"main": ("bank.gold.0", "bank.secret")}, "bank does not show 'secret' in its contract"),
            ({"bank": ("shows gold, total", "shows gold")}, "bank does not show 'total'"),
            ({"bank": ("shows gold, total", "shows gold, total, silver")}, "nothing with that name"),
            ({"bank": ("    told hurt\n", "")}, "bank listens to hurt, but its contract does not say: told hurt"),
            ({"bank": ("announces died", "announces died, hurt")}, "never does that"),
            ({"shop": ("    uses bank\n", "")}, "shop uses bank, but its contract does not say: uses bank"),
            ({"shop": ("uses bank", "uses bank, disk")}, "says: uses disk"),
            ({"shop": ("def update() { ", "memory { x = int }\ndef update() { save x to \"x\" otherwise { }\n ")}, "uses disk"),
            ({"shop": ("uses bank", "eats bread")}, "a contract has shows, told, announces, uses and promises"),
            ({"shop": ("when bank", "contract { uses bank }\nwhen bank")}, "one contract"),
        ):
            with self.subTest(change=change), self.assertRaises(CompileError) as caught:
                self.build("", **change)
            self.assertIn(message, str(caught.exception))

    def test_what_the_tool_prints_is_a_contract(self):
        """Every game in examples, with in each file the contract that it really has."""
        from compiler import read_files, understand
        from contract import written
        for game in sorted(p for p in (Path(__file__).resolve().parent.parent.parent / "examples").iterdir() if (p / "main.plexi").exists()):
            if game.name == "detector" and not (game / "model.plexi").exists():
                continue                                # made of a model that is not part of Plexi: examples/detector/get.sh
            with self.subTest(game=game.name):
                files = read_files(game)
                real = understand(files).contracts
                module = understand(files)
                made = {name: text if "contract {" in text else written(module, name) + "\n" + text for name, text in files.items()}
                self.assertEqual(understand(made).contracts, real)


class Rows(unittest.TestCase):
    """Maths in a path, things.(i + 1), and memory with more numbers in a row: grid = 3 by 4 int, grid.i.j"""
    CODE = """
layout dot { float x
    int n }
memory {
    xs = room for 10 int
    dots = 6 dot
    grid = 3 by 4 int
    cube = 2 by 3 by 4 float
    which = int
}
constant wide = 4
def fill() {
    count i below 10 { add i * i to xs }
    count i below 6 { dots.i.n = i * 3 }
    k = 2
    dots.(k * 2).x = 1.5
    dots.(k + 1).n = xs.(k + 1) + xs.(xs.(1) + 1)
    count i below 3 { count j below 4 { grid.i.j = i * 10 + j } }
    count i below 2 { count j below 3 { count n below 4 { cube.i.j.n = as_float(i * 100 + j * 10 + n) } } }
    which = 2
    grid.which.(wide - 1) = 99
    cube.(which - 1).(which).0 = -1.0
}
def at(int k) -> int { return xs.(k + 1) }
def n_of(int k) -> int { return dots.(k - 1).n }
def cell(int i, int j) -> int { return grid.i.j }
def deep(int i, int j, int n) -> float { return cube.i.(j).(n - 1) }
def walk() -> int {
    i = 0
    repeat until i >= 9 or xs.(i + 1) > 20 { i = i + 1 }
    return i
}
def total() -> int {
    t = 0
    count r below count(grid) { t = t + grid.(r / 4).(r - r / 4 * 4) }
    return t
}
def turn() {
    each cube as v at i, j, n where n > 0 and grid.(i).(n - 1) > 1 { v = as_float(grid.(2 - j).(3 - n)) }
}
def long_sum(many int all) -> int {
    t = 0
    count i below count(all) { t = t + all.i * (i + 1) }
    return t + all.(count(all) - 1)
}
def grid_sum() -> int { return long_sum(grid) }
"""

    def test_answers(self):
        for packing in ("item", "field"):
            with self.subTest(packing=packing):
                result = run(self.CODE, 't_fill(); printf("%d %d %d %d %g %g %d %d", t_at(2), t_n_of(4), t_cell(2, 3), t_cell(1, 2), t_deep(1, 2, 4), '
                                        't_deep(1, 2, 1), t_walk(), t_total());', packing)
                self.assertEqual(result.stderr, "")
                self.assertEqual(result.stdout.split(), "9 13 99 12 123 -1 4 214".split())
                result = run(self.CODE, 't_fill(); t_turn(); printf("%g %g %g %g", t_deep(0, 1, 1), t_deep(0, 1, 4), t_deep(1, 0, 2), t_deep(1, 2, 4));', packing)
                self.assertEqual(result.stdout.split(), "10 10 22 0".split())
                result = run(self.CODE, 't_fill(); printf("%d", t_grid_sum());', packing)       # a function that takes many int gets the long row
                grid = [i * 10 + j for i in range(3) for j in range(4)]
                grid[11] = 99
                self.assertEqual(result.stdout.split(), [str(sum(x * (i + 1) for i, x in enumerate(grid)) + 99)])

    def test_each_number_is_checked_by_itself(self):
        """In 3 by 4, grid.0.4 is not grid.1.0"""
        for call, words in (("t_cell(0, 4)", "a grid.i has no part 4, the last one is 3"), ("t_cell(3, 0)", "a grid has no part 3, the last one is 2"),
                            ("t_deep(0, -1, 1)", "a cube.i has no part -1, the last one is 2"), ("t_at(9)", "xs.10 does not exist, xs has 10 items")):
            with self.subTest(call=call):
                result = run(self.CODE, f"t_fill(); {call};", "item")
                self.assertIn(words, result.stderr)

    def test_what_is_wrong(self):
        refuses(self, {"def f() -> int { return grid.1 }": "'grid' is 3 by 4, so it needs 2 numbers: grid.i.j",
                       "def f() -> int { return grid.1.4 }": "'grid' is 3 by 4, so here the last one is 3, not 4",
                       "def f() -> int { return grid.(1.5).0 }": "this is float, but an index must be int",
                       "def f() -> float { v = vec3(1, 2, 3)\n return v.(1 + 1) }": "maths in ( ) is only for a row of memory",
                       "def f() -> int { return xs.(1 + ) }": "expected a value",
                       "def f() -> int { return xs.\"a\" }": "after a dot, use a field, a number, a variable or maths in ( )"},
                "memory {\n xs = 10 int\n grid = 3 by 4 int\n}\n")
        refuses(self, {"def f() { each grid as g at i { g = 1 }\n each grid as g at i, j, k { g = 1 } }": "'grid' has 2 numbers in a row, so say 2 after at",
                       "def f() { each xs as x at i, j { x = 1 } }": "'xs' has one number in a row, so say one after at"},
                "memory {\n xs = 10 int\n grid = 3 by 4 int\n}\n")
        refuses(self, {"memory { g = room for 3 by 4 int }": "a room grows, so it has only one count",
                       "memory { g = 3 by four int }": "there is no constant four"})


class Doubles(unittest.TestCase):
    """double: a number with twice the digits. Only on the cores, and never mixed with a float without saying so."""
    CODE = """
memory {
    ds = 4 double
    tenth = double
}
def tens() -> double {
    d = as_double(0)
    count i below 10 { d = d + 0.1 }
    return d
}
def tens_float() -> float {
    f = 0.0
    count i below 10 { f = f + 0.1 }
    return f
}
def put() { tenth = 0.1
    ds.1 = tenth * 3
    ds.2 = -ds.1 / 7 + 1 }
def at(int i) -> double { return ds.i }
def third() -> float { return as_float(as_double(1) / 3) }
def big() -> int { return as_int(as_double(3000000000.0) * 2) }
def side() -> double { return root(as_double(2)) }
def order(double a, double b) -> int {
    n = 0
    when a < b { n = n + 1 }
    when a <= b { n = n + 10 }
    when a == b { n = n + 100 }
    when a != b { n = n + 1000 }
    when a > b { n = n + 10000 }
    when a >= b { n = n + 100000 }
    return n
}
"""

    def test_answers(self):
        result = run(self.CODE, 't_put(); printf("%.17g %.9g %.17g %.17g %.9g %d %.17g %d %d %d", t_tens(), t_tens_float(), t_at(1), t_at(2),'
                     ' t_third(), t_big(), t_side(), t_order(1, 2), t_order(2, 2), t_order(3, 2));', "item")
        d, f = 0.0, struct.unpack("<f", struct.pack("<f", 0.0))[0]
        for _ in range(10):
            d = d + 0.1
            f = struct.unpack("<f", struct.pack("<f", f + struct.unpack("<f", struct.pack("<f", 0.1))[0]))[0]
        wanted = f"{d:.17g} {f:.9g} {0.1 * 3:.17g} {-(0.1 * 3) / 7 + 1:.17g} {struct.unpack('<f', struct.pack('<f', 1 / 3))[0]:.9g} 2147483647 {math.sqrt(2):.17g} 1011 100110 111000"
        self.assertEqual(result.stdout.strip(), wanted)

    def test_on_the_slow_machine(self):
        """The machine of the middle language does the same. A double is two words there: low and high"""
        import vm
        from compiler import middle, understand
        machine = vm.Machine(middle.lower(understand(self.CODE)), home="/dev/null")
        machine.call("put")
        number = lambda words: struct.unpack("<d", struct.pack("<ii", *words))[0]
        words = lambda x: struct.unpack("<ii", struct.pack("<d", x))
        self.assertEqual([number(machine.call(f)) for f in ("tens", "side")], [0.9999999999999999, math.sqrt(2)])
        self.assertEqual([number(machine.call("at", i)) for i in (1, 2)], [0.1 * 3, -(0.1 * 3) / 7 + 1])
        self.assertEqual([machine.call("big"), [machine.call("order", *words(a), *words(2)) for a in (1, 2, 3)]], [2147483647, [1011, 100110, 111000]])

    def test_no_silent_mixing(self):
        for code, wanted in {
            "def f(float x) -> double { return as_double(1) + x }": "'+' does not work on double and float",
            "def f(double x) -> float { return x }": "expected float but this is double",
            "def f(float x) -> double { return x }": "expected double but this is float",
            "def f() -> double { return sum(ds) }": "sum works on int, float, vec3 or vec4, not double",
            "memory { d = double(0.5) }": "begins at 0 for now",
            "def f() -> double { return 12345678901234567.0 * ds.0 }": "more digits than a double can hold exactly",
            "def f(text t) -> double { return as_double(t) }": "as_double",
            "def f(double x) -> vec3 { return vec3(x, x, x) }": "expected float but this is double",
        }.items():
            with self.subTest(code=code):
                with self.assertRaises(CompileError) as error:
                    compile_text(BASE.replace("PACKING", "item") + self.CODE + code, "t")
                self.assertIn(wanted, str(error.exception))

    def test_not_on_a_gpu(self):
        from compiler import understand
        from compiler.report import who_goes
        source = "memory { ds = 64 double, on gpu\n fs = 64 float, on gpu }\ndef f() { each ds as d { d = d * 2 } }\ndef g() { each fs as d { d = d * 2 } }"
        self.assertEqual(who_goes(understand(source)), ([("main", 4)], [("main", 3, "works with doubles, and a GPU of Apple has none")]))


class WholeDivision(unittest.TestCase):
    """as_float(3 / 4) was 0.0, and nothing said so: the / is in whole numbers first. Now that is refused, and the words say what to write"""
    WORDS = ("this / is in whole numbers, so 3 / 4 is already 0 before as_float sees it. For the share, write as_float(hits) / as_float(tries); "
             "for whole numbers on purpose, put hits / tries in a variable first")

    def test_refused(self):
        as_double = self.WORDS.replace("as_float", "as_double")
        refuses(self, {"def f(int hits, int tries) -> float { return as_float(hits / tries) }": "line 1: " + self.WORDS,
                       "def f() -> float { return as_float(3 / 4) }": self.WORDS,
                       "def f(int hits, int tries) -> float { return as_float((hits / tries)) * 2.0 }": self.WORDS,
                       "def f(int hits, int tries) -> double { return as_double(hits / tries) }": as_double,
                       "def f(int64 hits) -> double { return as_double(hits / 2) }": as_double})

    def test_the_share_and_whole_numbers(self):
        """The share is 0.75. Whole numbers on purpose, in a variable first, stay what they were: the row of a grid"""
        header, source = compile_text("""def share(int hits, int tries) -> float { return as_float(hits) / as_float(tries) }
def row(int i, int wide) -> float {
    row = i / wide
    return as_float(row) + 0.5
}
def wide_share(int hits, int tries) -> double { return as_double(hits) / as_double(tries) }
def go(int i) -> float { return as_float(rest(i, 4)) + as_float(i / 4 * 2) }""", "t")
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), header, source, 'printf("%g %g %g %g", t_share(3, 4), t_row(7, 3), t_wide_share(1, 3), t_go(9));')
        self.assertEqual((done.stdout, done.stderr), ("0.75 2.5 0.333333 5", ""))

    def test_float_and_int_say_as_float(self):
        refuses(self, {"def f(float x, int n) -> float { return x * n }": "'*' does not work on float and int: write as_float(n) to make the int a float",
                       "def f(float x, int n) -> bool { return n < x }": "'<' does not work on int and float: write as_float(n) to make the int a float",
                       "def f(double x, int n) -> double { return x + n }": "'+' does not work on double and int: write as_double(n) to make the int a double"})


class Int64(unittest.TestCase):
    """int64: a whole number of 64 bits, for places in files of more than 2 GB. What does not fit goes around, and / rounds down, as for an int"""
    CODE = """
layout spot {
    int64 place
    int   n
}
table far of int64 { 1, -2, 5000000000, -9223372036854775807 }
memory {
    ws = 4 int64
    seen = 3 spot
    biggest = int64
}
def put() {
    biggest = 9223372036854775807
    ws.1 = as_int64(3) * 3000000000
    ws.2 = -ws.1 / 7
    ws.3 = rest(ws.2, 1000)
    seen.1 = spot(far.2 * 2, 9)
    each seen as s at i { place = place + as_int64(i) }
}
def at(int i) -> int64 { return ws.i }
def place(int i) -> int64 { return seen.i.place }
def table(int i) -> int64 { return far.i }
def around() -> int64 { return biggest + 1 }
def small() -> int { return as_int(biggest) }
def cut() -> int64 { return as_int64(-2.75) }
def twice() -> double { return as_double(ws.1) * 2 }
def back() -> int64 { return as_int64(as_double(123456789012.9)) }
def order(int64 a, int64 b) -> int {
    n = 0
    when a < b { n = n + 1 }
    when a <= b { n = n + 10 }
    when a == b { n = n + 100 }
    when a != b { n = n + 1000 }
    when a > b { n = n + 10000 }
    when a >= b { n = n + 100000 }
    return n
}
"""
    ANSWERS = [0, 9000000000, -1285714286, 714, 5000000000 * 2 + 1, -2, 5000000000, -9223372036854775807, -2 ** 63, 2147483647, -2, 123456789012]

    def test_answers(self):
        for packing in ("item", "field"):
            result = run(self.CODE, 't_put(); printf("%lld %lld %lld %lld %lld %lld %lld %lld %lld %d %lld %lld %.17g %d %d %d", (long long)t_at(0), (long long)t_at(1),'
                         ' (long long)t_at(2), (long long)t_at(3), (long long)t_place(1), (long long)t_table(1), (long long)t_table(2), (long long)t_table(3),'
                         ' (long long)t_around(), t_small(), (long long)t_cut(), (long long)t_back(), t_twice(), t_order(1, 2), t_order(2, 2), t_order(3, 2));', packing)
            self.assertEqual(result.stdout.split(), [str(n) for n in self.ANSWERS] + ["18000000000", "1011", "100110", "111000"])

    def test_on_the_slow_machine(self):
        """The machine of the middle language does the same. An int64 is two words there: low and high"""
        import vm
        from compiler import middle, understand
        machine = vm.Machine(middle.lower(understand(self.CODE)), home="/dev/null")
        machine.call("put")
        number = lambda words: struct.unpack("<q", struct.pack("<ii", *words))[0]
        words = lambda x: struct.unpack("<ii", struct.pack("<q", x))
        found = [number(machine.call("at", i)) for i in range(4)] + [number(machine.call("place", 1))] + [number(machine.call("table", i)) for i in (1, 2, 3)]
        found += [number(machine.call("around")), machine.call("small"), number(machine.call("cut")), number(machine.call("back"))]
        self.assertEqual(found, self.ANSWERS)
        self.assertEqual([machine.call("order", *words(a), *words(2)) for a in (1, 2, 3)], [1011, 100110, 111000])

    CONSTANTS = {"main": """constant far = 3000000000
constant deep = -5000000000
constant lowest = -2147483648
constant few = 7
constant flag = bit(3)
table all of int64 { far, -far, deep, -deep, few, -few, flag, -flag, other.edge }
memory { out = 12 int64
    n = int }
def go() {
    in order all as a at i { out.i = a }
    out.9 = far * 2 + few
    out.10 = deep + other.edge
    n = lowest
}
def at(int i) -> int64 { return out.i }
def low() -> int { return n }
def is_far(int64 x) -> bool { return x > far }
""", "other": "constant edge = 9223372036854775807"}
    CONSTANT_ANSWERS = [3000000000, -3000000000, -5000000000, 5000000000, 7, -7, 8, -8, 2 ** 63 - 1, 6000000007, 2 ** 63 - 1 - 5000000000]

    def test_constants(self):
        """constant far = 3000000000 is an int64 by itself, also below 0, in a table and from another file. The same in C, and from both compilers"""
        import selfhost
        import vm
        from compiler import middle, understand
        with tempfile.TemporaryDirectory() as folder:
            done = build_and_run(Path(folder), *compile_text(self.CONSTANTS, "t"),
                                 't_go(); for (int i = 0; i < 11; i++) printf("%lld ", (long long)t_at(i)); printf("%d %d %d", t_low(), t_is_far(3000000001LL), t_is_far(3000000000LL));')
        self.assertEqual(done.stdout.split(), [str(n) for n in self.CONSTANT_ANSWERS] + ["-2147483648", "1", "0"])
        ours, _ = selfhost.compiled(middle.lower(understand(selfhost.source())).text(), self.CONSTANTS)
        self.assertTrue(ours.startswith("middle"), ours[:300])
        for text in (middle.lower(understand(self.CONSTANTS)), ours):
            machine = vm.Machine(text, home="/dev/null")
            machine.call("go")
            self.assertEqual([struct.unpack("<q", struct.pack("<ii", *machine.call("at", i)))[0] for i in range(11)] + [machine.call("low")], self.CONSTANT_ANSWERS + [-2147483648])

    def test_no_silent_mixing(self):
        for code, wanted in {
            "def f(int x) -> int64 { return as_int64(1) + x }": "'+' does not work on int64 and int",
            "def f(int64 x) -> int { return x }": "expected int but this is int64",
            "def f(int x) -> int64 { return x }": "expected int64 but this is int",
            "def f() -> int64 { return sum(ws) }": "sum works on int, float, vec3 or vec4, not int64",
            "memory { d = int64(5) }": "begins at 0 for now",
            "def f() -> int64 { return 9223372036854775808 + ws.0 }": "does not fit in an int64",
            "def f() -> int { return 3000000000 }": "3000000000 does not fit in an int",
            "constant huge = 9223372036854775808": "does not fit in an int64",
            "constant huge = -99999999999999999999": "does not fit in an int64",
            "constant huge = 3000000000\ndef f() -> int { return huge }": "3000000000 does not fit in an int",
            "constant deep = -3000000000\ndef f() -> int { return deep }": "-3000000000 does not fit in an int",
            "constant huge = 3000000000\ndef f() -> float { return huge }": "expected float but this is int64",
            "constant huge = 3000000000\ntable t of float { huge }": "expected float but this is int64",
            "constant huge = 3000000000\nmemory { m = huge int }": "a count is an int, and huge does not fit in one",
            "def f(text t) -> int64 { return as_int64(t) }": "as_int64",
            "def f() -> int64 { return ws.0 / 0 }": "nothing can be divided by 0",
            "def f(int64 x) -> float { return as_float(x) }": "expected int but this is int64",
        }.items():
            with self.subTest(code=code):
                with self.assertRaises(CompileError) as error:
                    compile_text(BASE.replace("PACKING", "item") + self.CODE + code, "t")
                self.assertIn(wanted, str(error.exception))

    def test_not_on_a_gpu(self):
        from compiler import understand
        from compiler.report import who_goes
        source = "memory { ws = 64 int64, on gpu\n fs = 64 int, on gpu }\ndef f() { each ws as w { w = w * 2 } }\ndef g() { each fs as w { w = w * 2 } }"
        self.assertEqual(who_goes(understand(source)), ([("main", 4)], [("main", 3, "works with an int64, and those stay on the cores for now")]))

    def test_load_after_2_gb(self):
        """load ... after an int64: a place behind 2 GB. The file is 2 GB of nothing, which takes no room on the disk"""
        result = run("""memory { some = room for 8 int }
            def go(int64 far) { load some from "/tmp/plexi_big" after far otherwise { add -1 to some } }
            def first() -> int { return some.0 }""", """
            FILE *f = fopen("/tmp/plexi_big", "wb"); fseeko(f, 2147483656LL, SEEK_SET); int32_t n[2] = {-5, 7}; fwrite(n, 4, 2, f); fclose(f);
            t_go(2147483656LL); printf("%d %d ", t_some_count(), t_first());
            t_go(4294967296LL); printf("%d %d", t_some_count(), t_first());
            remove("/tmp/plexi_big");""", "item")
        self.assertEqual(result.stdout, "2 -5 3 -5")

    def test_in_a_file(self):
        """read int64 from bytes at, and add it as int64: 8 bytes, the lowest first"""
        result = run("""file layout head { int kind
                int64 place }
            memory { out = room for 100 byte }
            def fill() {
                add head(7, -1234567890123) as head to out
                add as_int64(5000000000) as int64 to out
            }
            def go() -> int64 {
                it = read head from out at 0
                return it.place * 10 + read int64 from out at 12
            }""", 't_fill(); printf("%lld", (long long)t_go());', "item")
        self.assertEqual(result.stdout, str(-12345678901230 + 5000000000))


PUSH = """use page
layout cart { float place m }
memory { carts = room for 2 cart }
def push(cart it) -> float N { return 3 * it.place }
def start() {
    add cart(1.0) to carts
    f = push(carts.0)
    page.number(f, 4, 20)
    page.next()
    page.show()
}
"""

CARTS = """layout wheel {
    float turn rad
    float grip N
}
layout cart {
    float place m
    float speed m/s
    wheel front
}
memory {
    carts = room for 4 cart
    force = float N
}
def tells(float x N) -> float { return x }
"""
# A field has its unit wherever it is read, as a variable has: what is wrong, and what is right
FIELDS_WRONG = {
    "def f(cart it) -> float N { return 3 * it.place }": "line 15: this gives back m, and the function says N",
    "def f() -> float N { return 3 * carts.0.place }": "line 15: this gives back m, and the function says N",
    "def f() { each carts as it { force = 3 * it.place } }": "line 15: this gives m to something in N",
    "def f() { each carts as it for 0.01 s { d place / dt = place } }": "line 15: this gives m to place', which is in m/s",
    "def f(cart it) { force = it.front.grip + it.place }": "line 15: this adds N to m, and that cannot be: both need the same unit",
    "def f(cart it) -> float { return tells(it.speed) }": "line 15: tells wants N for x, and this gives m/s",
    "def f() {\n    c = carts.0\n    force = 3 * c.place\n}": "line 17: this gives m to something in N",
    "def f(cart it) { it.place = 3 s }": "line 15: this gives s to something in m",
    "def f(cart it) -> float N { return it.place * 2 kg/s3 }": "line 15: this gives back N/s, and the function says N",
}
FIELDS_RIGHT = """def a(cart it) -> float N { return 3 N/m * it.place }
def b() -> float N { return 3 kg/s2 * carts.0.place }
def c() { each carts as it for 0.01 s { d place / dt = speed } }
def d(cart it) { force = it.front.grip + 2 kg/s * it.speed }
def e(cart it) -> float { return tells(2 kg*m/s2 + it.front.grip) }
def g() {
    c = carts.1
    force = c.front.grip
    in order carts as it { force = it.place * 1 N/m }
}
"""


class Units(unittest.TestCase):
    """100k, 4.7u, 30 cm, 100 km/h: a size on a number, and a unit after it. The units are only checked, and what runs is a plain number in SI"""
    CODE = """
layout cart {
    float place m
    float speed m/s
}
memory {
    carts = 3 cart
    weight = float kg
}
constant fence = 2.6 m
def sizes() -> float { return 0.1 + 4.7u + 2.2M }
def thousand() -> int { return 100k }
def gap() -> float { return 30 cm + 2 m }
def fast() -> float { return 100 km/h }
def grams() -> float { return 2.5 kg in g }
def turn() -> float { return 90 deg }
def quick() -> float { return 5 ms }
def far() -> float { return 100k m }
def push(float force N, float t s) -> float m/s { return force * t / weight }
def side(float area m2) -> float m { return root(area) }
def high(float t s) -> float m { return 4.9 m/s2 * t * t }
def go() {
    weight = 1.5 kg
    each carts as it at i {
        place = 0.5 m * as_float(i) + side(4 cm2)
        speed = push(3 N, 2 s) + d high(1 s) / dt
        when place > fence { place = fence }
    }
}
def at(int i) -> float { return carts.i.speed }
"""

    def test_numbers(self):
        result = run(self.CODE, 't_go(); printf("%.9g %d %.9g %.9g %.9g %.9g %.9g %.9g %.9g %.9g", t_sizes(), t_thousand(), t_gap(), t_fast(), t_grams(), '
                     't_turn(), t_quick(), t_far(), t_at(2), t_side(9));', "item")
        f = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]
        sizes = f(f(f(0.1) + f(0.0000047)) + f(2200000.0))
        wanted = [sizes, 100000, f(f(0.3) + f(2.0)), f(27.7777777777778), f(f(2.5) * f(1000.0)), f(1.5707963267949), f(0.005), 100000.0,
                  f(f(f(f(3.0) * f(2.0)) / f(1.5)) + f(f(f(4.9) * f(1.0)) * 2)), 3.0]
        self.assertEqual(result.stdout.split(), [f"{w:.9g}" if isinstance(w, float) else str(w) for w in wanted])

    PLAIN = """
layout cart {
    float place
    float speed
}
memory {
    carts = 3 cart
    weight = float
}
constant fence = 2.6
def sizes() -> float { return 0.1 + 0.0000047 + 2200000.0 }
def thousand() -> int { return 100000 }
def gap() -> float { return 0.3 + 2.0 }
def fast() -> float { return 27.7777777777778 }
def grams() -> float { return 2.5 * 1000.0 }
def turn() -> float { return 1.5707963267949 }
def quick() -> float { return 0.005 }
def far() -> float { return 100000.0 }
def push(float force, float t) -> float { return force * t / weight }
def side(float area) -> float { return root(area) }
def high(float t) -> float { return 4.9 * t * t }
def go() {
    weight = 1.5
    each carts as it at i {
        place = 0.5 * as_float(i) + side(0.0004)
        speed = push(3.0, 2.0) + d high(1.0) / dt
        when place > fence { place = fence }
    }
}
def at(int i) -> float { return carts.i.speed }
"""

    def test_same_words_as_without(self):
        """Units are gone before anything else looks: the same C as when the numbers are written in SI"""
        self.assertEqual(compile_text(BASE.replace("PACKING", "item") + self.PLAIN, "t"), compile_text(BASE.replace("PACKING", "item") + self.CODE, "t"))

    def test_what_does_not_fit(self):
        for code, wanted in {
            "def f() -> float { return 2.5 kg + 3 m/s }": "this adds kg to m/s, and that cannot be: both need the same unit",
            "def f() -> float { return 2 m - 3 s }": "this takes s from m",
            "def f() { when 2 m > 3 s { value.0 = 1 } }": "this compares m to s",
            "memory { x = float m }\ndef f() { x = 3 s }": "this gives s to something in m",
            "def f() {\n a = 1 m\n a = 2 s\n}": "this gives s to something in m",
            "def f(float force N) -> float { return force }\ndef g() -> float { return f(3 kg) }": "f wants N for force, and this gives kg",
            "def f(float t s) -> float m { return t }": "this gives back s, and the function says m",
            "def f() -> float { return 100ms }": "100ms: a letter on a number is its size (f p n u k M G), and a unit comes after a space: 100 ms",
            "def f() -> float { return 5m/s }": "5m/s: a letter on a number is its size, and a unit comes after a space: 5 m/s",
            "def f() -> float { return 2 m + 3 m in cm }": "put the sum in ( ) first: (a + b) in cm",
            "def f() -> float { return 2 kg in m }": "this is in kg, so it cannot be in m",
            "def f() -> float { return root(2 m3) }": "the root of m3 has no unit",
            "def f() -> vec3 { return vec3(1 m, 2 s, 0) }": "a vec3 has one unit: this has m and s",
            "def f(float t s) -> float m { return t * 1 m/s }\ndef g() -> float { return d f(2 s) / dt + 1 m }": "this adds m/s to m",
            "layout cart2 {\n float place m\n}\nmemory { carts2 = 3 cart2 }\ndef f() { each carts2 as it { it.place = 2 s } }": "this gives s to something in m",
            "def f() -> float { return 1 m*m*m*m*m*m*m*m }": "this unit has too high a power",
            "def f() -> float { return 10m }": "10m: write 10 m for 10 metres, or 0.01 for 10 milli. m and T are units too, so they are not glued to a number",
            "def f() -> float { return 2.5T }": "2.5T: write 2.5 T for 2.5 tesla, or 2500000000000 for 2.5 tera",
            "def f() -> float { return 1500m }": "or 1.5 for 1500 milli",
            "def f() -> float { return 2 m + 4.7u }": "4.7u has a size but no unit, and it meets m: write 4.7u m if that is what it is",
            "def f() { when 2 m < 100k { value.0 = 1 } }": "100k has a size but no unit, and it meets m",
            "memory { x = float m }\ndef f() { x = 3n }": "3n has a size but no unit, and it meets m",
            "layout cart2 {\n float place m\n float speed m/s\n}\nmemory { carts2 = 3 cart2 }\ndef f() { each carts2 as it for 0.01 { d place / dt = it.place } }": "this gives m to place', which is in m/s",
            "layout cart2 {\n float place m\n float speed m/s\n}\nmemory { carts2 = 3 cart2 }\ndef f() { each carts2 as it for 0.01 { speed' = place' } }": "this gives m/s to speed', which is in m/s2",
            "layout cart2 {\n float place m\n}\nmemory { carts2 = 3 cart2 }\ndef f() { each carts2 as it for 0.01 m { place' = 1 m/s } }": "the step of an each ... for is a time, in s, and this is in m",
        }.items():
            with self.subTest(code=code):
                with self.assertRaises(CompileError) as error:
                    compile_text(BASE.replace("PACKING", "item") + code, "t")
                self.assertIn(wanted, str(error.exception))

    def test_a_field_has_its_unit(self):
        """it.place of a cart that is given is in m, as place is, so 3 * it.place is no force. It was not checked, and a PID controller went to 3.3e12 mm
        without a word. Now a field has its unit wherever it is read: it.place, carts.0.place, in each, fields of fields, and what is given to a function"""
        from compiler import read_files, understand
        with tempfile.TemporaryDirectory() as folder:
            name = Path(folder) / "main.plexi"
            name.write_text(PUSH)
            with self.assertRaises(CompileError) as error:
                understand(read_files(name))
            self.assertIn("line 4: this gives back m, and the function says N", str(error.exception))
            name.write_text(PUSH.replace("3 * it.place", "3 N/m * it.place"))
            understand(read_files(name))
        refuses(self, FIELDS_WRONG, CARTS)
        compile_text(CARTS + FIELDS_RIGHT, "t")

    def test_changes_in_time_with_units(self):
        """d place / dt of a place in m is in m/s, and so is place'. The step may say s. A size with no unit is fine where it meets no unit"""
        compile_text(BASE.replace("PACKING", "item") + """
layout cart2 {
    float place m
    float speed m/s
}
memory { carts2 = 3 cart2 }
def f() {
    x = 4.7u
    y = x * 2 m + 1 m
    each carts2 as it for 0.01 s {
        d place / dt = it.speed
        speed' = 0 - 4 N/m * place' * 1 s / 2 kg
    }
}""", "t")

    def test_what_is_not_checked(self):
        """Where no unit is written, nothing is checked: luck, a function without units, a number without a unit"""
        compile_text(BASE.replace("PACKING", "item") + """
def plain(float x) -> float { return x * 2 }
def f() -> float {
    a = 2 m + plain(3 s)
    b = a + 0.5 + luck(1, 2)
    c = b * 2 / 4 s
    return c + 1 m/s
}""", "t")

    POWERS = """
def a() -> float { return 1e-5 }
def b() -> float { return 2.5e3 }
def c() -> float { return 1.5915494309189534e-05 }
def d() -> double { return 6.674e-11 }
def e() -> float { return 1.5E+2 + 1e-5 s }
def g() -> float { return 2.5e3 m + 1.5e-3 km }
def h() -> float { return 0.0e5 + 12.5e-1 }
"""
    WRITTEN_OUT = """
def a() -> float { return 0.00001 }
def b() -> float { return 2500.0 }
def c() -> float { return 0.000015915494309189534 }
def d() -> double { return 0.00000000006674 }
def e() -> float { return 150.0 + 0.00001 }
def g() -> float { return 2500.0 + 1.5 }
def h() -> float { return 0.0 + 1.25 }
"""

    def test_powers_of_ten(self):
        """1e-5 is a float, as in Python, C and MATLAB: exactly the number written out, with or without a unit, so the same C and the same bits"""
        self.assertEqual(compile_text(BASE.replace("PACKING", "item") + self.POWERS, "t"), compile_text(BASE.replace("PACKING", "item") + self.WRITTEN_OUT, "t"))
        result = run(self.POWERS, 'printf("%a %a %a %a %a %a %a", t_a(), t_b(), t_c(), t_d(), t_e(), t_g(), t_h());', "item")
        f = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]
        wanted = [f(1e-5), 2500.0, f(1.5915494309189534e-05), 6.674e-11, f(150 + f(1e-5)), f(2500 + 1.5), f(1.25)]
        self.assertEqual([float.fromhex(x) for x in result.stdout.split()], wanted)

    def test_powers_of_ten_that_are_wrong(self):
        refuses(self, {
            "def f() -> float { return 1e3k }": "line 18: 1e3k: a number has a power of ten with e or a size letter, not both",
            "def f() -> float { return 2.5e-3u }": "2.5e-3u: a number has a power of ten with e or a size letter, not both",
            "def f() -> float { return 1e3m }": "1e3m: a number has a power of ten with e or a size letter, not both",
            "def f() -> float { return 1e }": "1e: an e on a number is a power of ten, with its digits right behind it, as in 1e3 or 1e-5",
            "def f() -> float { return 1e+ 2 }": "1e+: an e on a number is a power of ten, with its digits right behind it, as in 1e3 or 1e-5",
            "def f() -> float { return 2.5E- 1 }": "2.5E-: an e on a number is a power of ten",
            "def f() -> float { return 1e100 }": "1e100: the power of ten behind e goes from -99 to 99",
            "def f() -> float { return 1ex }": "1ex: a letter on a number is its size",
        }, BASE.replace("PACKING", "item"))

    def test_an_index_has_no_power(self):
        """After a dot a number is an index, so things.1.health stays what it was"""
        from compiler.lexer import lex
        self.assertEqual([t.text for t in lex("things.1.health + 1.5e-05 + 2E3")][:-2], ["things", ".", "1", ".", "health", "+", "1.5e-05", "+", "2E3"])
        self.assertEqual([t.kind for t in lex("1e5 1.5 15")][:3], ["float", "float", "int"])


class Said(unittest.TestCase):
    """add "n = ${n}, y = ${y, 2}", name to out: text made of values in one line, made into the adds there were already. A { alone is a letter"""
    CODE = """
memory {
    out  = room for 200 byte
    name = room for 10 byte
}
def go(int n, float y) {
    add "Plexi" to name
    add "n = ${n}, y = ${y, 2}, big ${123456789}; ", part(name, 0, count(name)), "!{}" to out
    count k below 3 { add " k${k}" to out }
    add " {x}, ", "{}" to out
    add " ${y, 0} ${0 - y, 1} ${as_int(y) * 1000} ${2.675, 2} ${0.5, 0} ${-0.04, 1} ${y * 0.001, 4} ${y}" to out
    save out to "FOLDER/out" otherwise { }
}
"""

    def test_text(self):
        with tempfile.TemporaryDirectory() as folder:
            for packing in ("item", "field"):
                result = run(self.CODE.replace("FOLDER", folder), "t_go(-42, 3.14159f);", packing)
                self.assertEqual(result.stderr, "")
                self.assertEqual(Path(folder, "out").read_text(), "n = -42, y = 3.14, big 123456789; Plexi!{} k0 k1 k2 {x}, {} 3 -3.1 3000 2.67 0 -0.0 0.0031 3")

    CASES = {
        'add "a ${n" to out': "a ${ in a text needs its }",
        'add "a ${n, x}" to out': "how many digits behind the point, 0 to 9",
        'add "a ${n, 12}" to out': "how many digits behind the point, 0 to 9",
        'add "a ${}" to out': "say what goes in the ${ }",
        'add "a", , "b" to out': "between two commas there is nothing",
        'add "a ${n}" to': "say where it goes",
        'add "a ${nope}" to out': "unknown name 'nope'",
        'stop n': "stop says what is in a memory of bytes",
    }

    def test_stop_with(self):
        """stop why: the words are what is in a memory of bytes"""
        code = "memory {\n    why = room for 50 byte\n}\ndef go(int n) {\n    add \"row ${n} has no end\" to why\n    stop why\n}\n"
        result = run(code, "t_go(12);", "item")
        self.assertEqual((result.returncode, result.stderr), (1, "line 23: row 12 has no end\n"))       # BASE comes first

    def test_errors(self):
        for line, message in self.CASES.items():
            with self.subTest(line=line), self.assertRaises(CompileError) as caught:
                compile_text("memory {\n    out = room for 10 byte\n    n = int\n}\ndef f() {\n    " + line + "\n}\n", "t")
            self.assertIn(message, str(caught.exception))
            self.assertIn("line 6", str(caught.exception))


class Letters(unittest.TestCase):
    """A text in the source can have any letter: its bytes are its UTF-8, so "é" is 2 bytes and never one byte"""
    CODE = """
table greek of byte {
    "αβγ"
}
memory {
    out = room for 200 byte
}
def put(text words) { add words to out }
def go() {
    add "héllo wörld, 😀 ", "ça" to out
    add "é" to out
    put(" Ωμέγα")
    add " ${count(out)} ${count(greek)} ${as_int(greek.0)} ${as_int(out.1)}" to out
    save out to "FOLDER/out" otherwise { stop "no file, désolé" }
}
"""

    def test_letters(self):
        with tempfile.TemporaryDirectory() as folder:
            for packing in ("item", "field"):
                result = run(self.CODE.replace("FOLDER", folder), "t_go();", packing)
                self.assertEqual(result.stderr, "")
                self.assertEqual(Path(folder, "out").read_text(), "héllo wörld, 😀 çaé Ωμέγα 37 6 206 195")

    def test_stop_says_letters(self):
        result = run(self.CODE.replace("FOLDER", "/no/such/place"), "t_go();", "item")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no file, désolé", result.stderr)

    def test_no_tab(self):
        with self.assertRaises(CompileError) as caught:
            compile_text('def f() {\n    stop "a\tb"\n}\n', "t")
        self.assertIn("plain characters", str(caught.exception))


class IndexNotation(unittest.TestCase):
    """y.i = sum(a.i.j * x.j for j), as physics writes it: a count before the line, in a fixed order, so the same bits as the loop by hand"""
    SOURCE = """
memory {
    a = 2 by 3 float
    b = 3 by 2 float
    c = 2 by 2 float
    x = 3 float
    y = 2 float
    w = 3 double
    g = 3 double
    one = 5 float
    by_hand = 2 float
    whole = int
    all = float
    cubed = float
    slope = float
    close = float
}
def cube(float v) -> float = sum(v * as_float(j) * v for j below 4)
def energy(many double q) -> double = sum(q.j * q.j * as_double(j + 1) for j below 3)
def fill() {
    a.i.j = as_float(i * 3 + j) + 0.1
    b.i.j = as_float(i - j) * 0.3
    x.i = as_float(i) + 0.5
    w.i = as_double(i) + as_double(1)
}
def start() {
    fill()
    y.i = sum(a.i.j * x.j for j)
    c.i.k = sum(a.i.j * b.j.k for j)
    count i below 2 {
        total = 0.0
        count j below 3 { total = total + a.i.j * x.j }
        by_hand.i = total
    }
    whole = sum(i * i for i from 1 to 4)
    all = sum(sum(a.i.j for j) for i)
    cubed = cube(2)
    slope = d cube(2.0) / d v
    g.k = d energy(w) / d q.k
    k = 1
    one.k = 7.0
    close = sum(a.1.j for j below 3) + sum(x.j for j)
}
"""

    def found(self, source):
        import vm
        from compiler import middle, understand
        machine = vm.Machine(middle.lower(understand({"main": source})))
        machine.call("start")
        floats = lambda name: [struct.unpack("f", struct.pack("I", word & 0xffffffff))[0] for word in machine.raw(name)]
        return machine, floats

    def test_as_physics_writes_it(self):
        machine, floats = self.found(self.SOURCE)
        self.assertEqual([round(v, 4) for v in floats("y")], [6.95, 20.45])
        self.assertEqual([round(v, 4) for v in floats("c")], [1.59, 0.6, 4.29, 0.6])
        self.assertEqual(floats("y"), floats("by_hand"))            # the same bits as the count by hand
        self.assertEqual(machine.raw("whole"), [30])
        self.assertAlmostEqual(floats("all")[0], 15.6, places=4)
        self.assertEqual(floats("cubed"), [24.0])
        self.assertEqual(floats("slope"), [24.0])                  # 12 v, the slope goes through the sum
        self.assertEqual(floats("one"), [0, 7, 0, 0, 0])            # k was there already, so this is one place and not every k
        self.assertAlmostEqual(floats("close")[0], 16.8, places=4)
        raw = machine.raw("g")                                      # a double is two words
        doubles = [struct.unpack("<d", struct.pack("<II", raw[2 * i] & 0xffffffff, raw[2 * i + 1] & 0xffffffff))[0] for i in range(3)]
        self.assertEqual(doubles, [2.0, 8.0, 18.0])                # d energy / d q.k = 2 q.k (k + 1)

    def test_said_wrong(self):
        from compiler import understand
        memory = "memory {\n    a = 2 by 3 float\n    x = 3 float\n    z = 5 float\n    t = float\n}\n"
        for source, says in (("def f(many float v) -> float { return sum(v.j for j) }", "how far does j go? Say it: sum(... for j below n)"),
                             ("def f() -> float { return sum(a.0.j * z.j for j) }", "j goes to 3 in 'a', but to 5 in 'z'. Say how far: for j below n"),
                             ("def g() {\n    i = 0\n    when i < 2 and sum(x.j for j) > 0 { t = 1 }\n}", "also behind 'and' or 'or'"),
                             ("def g() {\n    repeat until sum(x.j for j) > 3 { x.0 = x.0 + 1 }\n}", "asked again and again"),
                             ("def g() {\n    choose {\n        when t > 1 { t = 0 }\n        when sum(x.j for j) > 0 { t = 1 }\n    }\n}", "a sum in a when of a choose"),
                             ("def f() -> float { return sum(for j below 3) }", "a sum of what?"),
                             ("def f() -> float { return sum(x.j for j below) }", "a sum is said like this: sum(a.i.j * x.j for j below n)"),
                             ("def f() -> vec3 { return sum(vec3(1, 2, 3) for j below 3) }", "a sum with for adds up int, float or double")):
            with self.subTest(source=source):
                with self.assertRaises(CompileError) as caught:
                    understand({"main": memory + source})
                self.assertIn(says, str(caught.exception))


class Errors(unittest.TestCase):
    CASES = {
        "def f(int health) -> int { return things.health.n }": "both a field and a variable",
        "def f(int health) { remove things where health == 0 }": "both a field and a variable",
        "def f() { value.10 = 1 }": "the last one is 9, not 10",
        "def f(int i) { value.i+1 = 1 }": "expected '='",
        "def f() { value.\"a\" = 1 }": "after a dot, use a field, a number, a variable or maths in ( )",
        "def f() { things.health = others.health }": "'things' and 'others' are different groups",
        "def f() { things.0.health = value }": "many values cannot go into one place",
        "def f() -> int { value.0 = 1 \n return 1 }": "cannot change memory",
        "def f(int n) -> int { return n + value.0 } \n def g() { value = f(value) }": "uses memory",
        "def f(int n) -> int { return f(n) }": "calling itself",
        "def f() { things.health = 1.5 }": "expected int but this is float",
        "def f() { x = value }": "scratch memory",
        "def f() { value = sum(3) }": "sum needs many values",
        "def f() { value.0 = nope }": "unknown name 'nope'",
        "def f() { value.0 = 3000000000 }": "does not fit",
        "def f(many nothing n) { }": "unknown type",
        "def f(many int n) -> int { return count(n) }\ndef g() { value.0 = f(7) }": "wants a whole group of int",
        "def f(many int n) -> int { return count(n) }\ndef g() { value.0 = f(things.0.health) }": "wants a whole group of int",
        "def f(many int n) -> int { return count(n) }\ndef g() { value.0 = f(things.where_it_is) }": "wants a whole group of int",
        "def f(many int n) { n.0 = 1 }\ndef g() { f(things.health) }": "can only look at it",
        "def f(many int n) -> int { return count(n) }\ndef f(int n) { }": "already taken",
        "def g() { value.0 = 1 } \n def f() -> int { g() \n return 1 }": "cannot change memory",
        "def f() { in order few as x { clear few } }": "cannot grow or shrink",
        "def f() -> int { clear few \n return 1 }": "cannot change memory",
        "def f() { repeat until 1 { } }": "expected bool",
        "def f() { repeat value.0 == 1 { } }": "expected 'until'",
        "def f() { load letters from \"x\" }": "say what happens",
        "def f() { choose { otherwise { value.0 = 1 } } }": "needs at least one 'when'",
        "def f() { in order few as x { remove few where health == 0 } }": "cannot grow or shrink",
        "def g() { add things.0 to few } \n def f() { in order few as x { g() } }": "cannot grow or shrink",
        "def f() { in order value as x { x = 1 } }": "cannot be changed",
        "def f() { when value.0 == 1 { x = 1 } \n value.0 = x }": "unknown name 'x'",
        "def g(text t) { } \n def f() { g(part(letters, 0, 1)) }": "returns a value",
        "def f() { t = \"hello\" }": "not built yet",
        "def f() { find value as n nearest n { } }": "expected float",
        "def f() { find value as n { n = 1 } }": "cannot be changed",
        "def f() { find value as n { } \n value.0 = n }": "unknown name 'n'",
        "def root(float x) -> float { return x }": "already taken",
        "def f() { value.0 = luck(1) }": "takes 2 values",
        "def f() -> bool { return value.0 == \"a\" }": "a word column is an int",
        "def f() -> bool { return value.0 == 7 and sum(value) == 1 }": "put this sum in a variable",
        "def f() { value.0 = 1 \n when value.0 == 1 { return 1 } }": "return must be the last line",
        "layout bad { byte x }": "not built yet",
        "layout a { b x } \n layout b { a x }": "unknown type 'b'",
    }

    def test_errors(self):
        for code, message in self.CASES.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text(BASE.replace("PACKING", "item") + code, "t")
            self.assertIn(message, str(caught.exception))


# What people bring from other languages. Each is said where it cannot be Plexi, and both compilers say the same (test_selfhost.py)
HABITS_BEFORE = "memory { out = room for 100 byte\n    xs = room for 10 int }\ndef start() {\n    x = 1\n"
HABITS = [
    ('if x > 2 { x = 1 }', 'line 5: Plexi says `when`, not `if`: when speed > 3 { ... }'),
    ('if (x > 2) { x = 1 }', 'line 5: Plexi says `when`, not `if`: when speed > 3 { ... }'),
    ('when x > 0 { x = 2 } otherwise { x = 3 }', 'line 5: Plexi says `otherwise` inside a choose: choose { when speed > 3 { ... } otherwise { ... } }'),
    ('when x > 0 { x = 2 }\n    otherwise { x = 3 }', 'line 6: Plexi says `otherwise` inside a choose: choose { when speed > 3 { ... } otherwise { ... } }'),
    ('when x > 0 { x = 2 } else { x = 3 }', 'line 5: Plexi says `otherwise` inside a choose: choose { when speed > 3 { ... } otherwise { ... } }'),
    ('for i in range(10) { x = i }', 'line 5: Plexi says `count`, not `for`: count i below 10 { ... } goes from 0 to 9'),
    ('for v in xs { x = v }', 'line 5: Plexi says `in order`, not `for`: in order xs as x { ... }'),
    ('while x < 10 { x = x + 1 }', 'line 5: Plexi says `repeat until`, not `while`, and says when to stop: repeat until t >= 10 { ... }'),
    ('switch x { }', 'line 5: Plexi says `choose`, not `switch`: choose { when x == 1 { ... } otherwise { ... } }'),
    ('x++', 'line 5: Plexi has no ++ or +=: write i = i + 1'),
    ('x += 1', 'line 5: Plexi has no ++ or +=: write i = i + 1'),
    ('x -= 1', 'line 5: Plexi has no ++ or +=: write i = i + 1'),
    ('int n = 3', 'line 5: Plexi needs no type here: n = 3. The value says what it is'),
    ('x = xs[1]', 'line 5: Plexi says a.i, not a[i]: a.3, a.i, or a.(i + 1) for maths'),
    ('ys = []', 'line 5: Plexi has no [ ]: say how many there can be, xs = room for 10 int in memory, then add 3 to xs'),
    ('when x > 0 && x < 3 { x = 1 }', 'line 5: Plexi says `and`, not &&: when a > 0 and b > 0 { ... }'),
    ('when x > 0 || x < 3 { x = 1 }', 'line 5: Plexi says `or`, not ||: when a > 0 or b > 0 { ... }'),
    ('when !(x > 0) { x = 1 }', 'line 5: Plexi says `not`, not !: when not done { ... }. Different is !='),
    ('x = 7 % 2', 'line 5: Plexi says rest(a, b), not a % b: rest(7, 2) is 1'),
    ('x = x ** 2', 'line 5: Plexi has no ^ or **: write x * x, or pow(x, y) with use maths'),
    ('x = x ^ 2', 'line 5: Plexi has no ^ or **: write x * x, or pow(x, y) with use maths'),
    ('y = sqrt(2.0)', "line 5: there is no function called 'sqrt'. Plexi says root(x)"),
    ('y = len(xs)', "line 5: there is no function called 'len'. Plexi says count(xs)"),
    ('y = null', "line 5: unknown name 'null'. There is no nothing in Plexi: use 0, or find ... otherwise { ... } for what may not be there"),
    ('y = None', "line 5: unknown name 'None'. There is no nothing in Plexi: use 0, or find ... otherwise { ... } for what may not be there"),
    ('y = True', "line 5: unknown name 'True'. Plexi writes true and false in small letters"),
    ('xs.append(3)', "line 5: there is no function 'append' that begins with a int. Plexi says add 3 to xs"),
    ('y = x.append(3)', "line 5: there is no function 'append' that begins with a int. Plexi says add 3 to xs"),
    ('when x = 3 { x = 1 }', 'line 5: a question compares with ==, not =: when x == 3 { ... }'),
    ('repeat until x = 3 { x = x + 1 }', 'line 5: a question compares with ==, not =: when x == 3 { ... }'),
    ('x == 3', 'line 5: == asks if two are the same. To give a value, write one =: n = 3'),
    ('return', 'line 5: return gives something back: return x. A function without -> just ends at its }'),
    ('x = 3;', 'line 5: a line ends by itself in Plexi, so it needs no ;'),
    ('when x > 3: x = 1', 'line 5: Plexi puts a block in { }, not behind a colon: def start() { ... }'),
]
# Before def start(), at the top of a file
HABITS_ON_TOP = [
    ('function twice(n) { return n }', 'line 2: Plexi says def for a function: def twice(int n) -> int { return n * 2 }'),
    ('void start() { }', 'line 2: Plexi says def for a function: def twice(int n) -> int { return n * 2 }'),
    ('int twice(int n) { return n }', 'line 2: Plexi says def for a function: def twice(int n) -> int { return n * 2 }'),
]
# The four that our own compiler said in vaguer words (docs/review-jan1/teaching.md)
VAGUER = [
    ("memory { out = room for 100 byte }\ndef start() {\n    speed = 3\n    add as_byte(speeed) to out\n}\n", "line 4: unknown name 'speeed'"),
    ("memory { out = room for 100 byte }\ndef twice(int n) -> int {\n    x = n * 2\n}\ndef start() { add as_byte(twice(2)) to out }\n", "line 2: 'twice' must end with a return"),
    ("memory { out = room for 100 byte }\ndef fact(int n) -> int {\n    m = 1\n    when n > 1 { m = n * fact(n - 1) }\n    return m\n}\ndef start() { add as_byte(fact(3)) to out }\n",
     "line 4: 'fact' ends up calling itself, which is not allowed yet"),
    ("memory { out = room for 100 byte }\ndef half(int n) -> float { return n / 2 }\ndef start() { x = half(3) }\n", "line 2: expected float but this is int"),
]


def habit_sources():
    """(program, what is said) for every row"""
    for code, said in HABITS:
        yield HABITS_BEFORE + "    " + code + "\n    add as_byte(x) to out\n}\n", said
    for code, said in HABITS_ON_TOP:
        yield "memory { out = room for 100 byte }\n" + code + "\ndef start() { add 1 to out }\n", said
    yield from VAGUER


class OtherLanguages(unittest.TestCase):
    """if, for, while, ++, a[i], &&, %, sqrt, null: each says what Plexi writes instead, at the line where it is"""
    def test_every_row(self):
        for source, said in habit_sources():
            with self.subTest(source=source), self.assertRaises(CompileError) as caught:
                understand(source)
            self.assertEqual(str(caught.exception).splitlines()[0], said)

    def test_the_same_words_as_names(self):
        """A variable called range, append, while, if or len is still a variable, and a function called sqrt is yours"""
        source = (HABITS_BEFORE + "    range = 3\n    append = range + 1\n    while = append\n    if = while\n    len = if\n    x = len + sqrt(2)\n"
                  "    add as_byte(x) to out\n}\ndef sqrt(int n) -> int { return n * 2 }\n")
        understand(source)

# Big memories, see compiler/big.c: more than 16 MB, and the system gives it when the program starts. test_selfhost.py builds the same programs with our own compiler
BIG_ROWS = """layout thing {
    int a
    float b
}
memory {
    far = 1600000000 int
    rows = room for 100000000 thing, packed by field
    items = room for 100000000 thing
    words = room for 1000000000 byte
    more = room for 30000000 byte
    small = room for 1000 byte
    out = room for 100000 byte
    sevens = 5000000 int(7)
    wide = 4000000 double
}
def digit(int n) { add as_byte(48 + rest(n, 10)) to out }
def start() {
    far.1599999999 = 3
    far.0 = 4
    far.800000000 = far.0 + far.1599999999
    digit(far.800000000)
    digit(far.5)
    count k below 1000 {
        add thing(k, 0.5) to rows
        add thing(k, 1.5) to items
    }
    each rows as r { a = r.a + 1 }
    each items as r { b = r.b + 1 }
    total = 0
    in order rows as r { total = total + r.a }
    digit(total / 100000)
    digit(total / 100)
    add "hello" to words
    add "hello" to more
    add "hello" to small
    when part(words, 0, 5) == part(more, 0, 5) and part(small, 1, 4) == part(more, 1, 4) { add "same" to out }
    when part(words, 1, 4) == "ello" { add "ok" to out }
    add part(more, 2, 2) to out
    wide.3999999 = 5.0
    digit(as_int(wide.3999999))
    digit(sevens.4999999)
    digit(as_int(items.999.b * 2))
    save out to "answer" otherwise { stop "no" }
}
"""
BIG_EVERYTHING = """layout thing {
    int a
    float b
}
memory {
    rows = room for 10000000 thing, packed by field
    items = room for 10000000 thing
    flags = 5000000 int(7)
    words = room for 30000000 byte
    out = room for 1000 byte
}
def digit(int n) { add as_byte(48 + rest(n, 10)) to out }
def start() {
    count k below 1000 {
        add thing(k, 0.5) to rows
        add thing(k, 1.5) to items
    }
    add "hello" to words
    flags.9 = 4
    save everything to "all" otherwise { stop "no" }
    clear rows
    clear words
    flags.9 = 5
    items.7.a = 0
    load everything from "all" otherwise { stop "not back" }
    digit(items.7.a)
    digit(rows.8.a)
    digit(count(rows) / 1000)
    digit(flags.9)
    digit(flags.4999999)
    when part(words, 0, 5) == "hello" { add "same" to out }
    save rows to "rows" otherwise { stop "no" }
    clear rows
    load rows from "rows" otherwise { stop "rows not back" }
    digit(rows.9.a)
    save out to "answer" otherwise { stop "no" }
}
"""
BIG_FINDS = """layout thing {
    vec3 place
    vec3 size
    int kind
    int id
    int hits
}
memory {
    crates = room for 3000000 thing, touching by place and size, named by id, near by place and kind, packed by field
    out = room for 1000 byte
}
def digit(int n) { add as_byte(48 + rest(n, 10)) to out }
def start() {
    count k below 300 { add thing(vec3(as_float(k) * 1.5, 0, 0), vec3(1, 1, 1), rest(k, 3), k + 7, 0) to crates }
    hits = 0
    in order touching crates as a at i and b at j { hits = hits + 1 }
    digit(hits)
    digit(hits / 100)
    find crates as it named 207 { digit(it.kind) } otherwise { stop "none" }
    find crates as it where kind == 1 nearest to vec3(30.2, 0, 0) within 20 { digit(it.id) } otherwise { stop "none near" }
    save out to "answer" otherwise { stop "no" }
}
"""
BIG_ON_CARD = """layout thing {
    int a
    float b
}
memory {
    rows = room for 800000000 thing, packed by field, on gpu
    mid = room for 30000000 thing, on gpu
    part = room for 5000000 int, on gpu
    small = room for 1000 int, on gpu
    sums = 1 int
    out = room for 1000 byte
}
def digit(int n) { add as_byte(48 + rest(n, 10)) to out }
def start() {
    count k below 1000 {
        add thing(k, 0.5) to rows
        add thing(k, 1.5) to mid
        add k to small
        add k to part
    }
    save part to "numbers" otherwise { stop "no" }
    count turn below 20 {
        each rows as r at i { a = r.a + small.i }
        each mid as r at i { b = r.b + as_float(rows.i.a) * 0.5 }
        each rows as r at i { b = rows.(rest(i + 1, 1000)).b + 1 }
        load part from "numbers" after turn * 4 meanwhile { each small as s at i { s = s + part.(i / 2) - part.(i / 2) } } otherwise { stop "no file" }
        sums.0 = sums.0 + part.0 + count(part)
    }
    total = 0.0
    in order mid as r { total = total + r.b }
    in order rows as r { total = total + r.b }
    sums.0 = sums.0 + as_int(total)
    left = sums.0
    count k below 10 {
        digit(left)
        left = left / 10
    }
    save out to "answer" otherwise { stop "no" }
}
"""
BIG_ANSWERS = {BIG_ROWS: b"7055sameokll575", BIG_EVERYTHING: b"78147same9", BIG_FINDS: b"9226", BIG_ON_CARD: b"6330313591"}
# 6.4 GB in which 1,000 things are: too big to save everything, but one memory can be saved, because only what is in it goes in the file
TOO_BIG = BIG_EVERYTHING.replace("room for 10000000 thing\n", "room for 800000000 thing\n")
TOO_BIG_SAID = "line 1: everything together is more than 2 GB, and that is too big to save at once"
BIG_SAVE = TOO_BIG.replace('    save everything to "all" otherwise { stop "no" }\n', "").replace('    load everything from "all" otherwise { stop "not back" }\n', "").replace(
    "    clear rows\n    clear words\n    flags.9 = 5\n    items.7.a = 0\n", "").replace("save rows", "save items").replace("clear rows", "clear items").replace(
    "load rows", "load items").replace("rows.9.a", "items.9.a")
BIG_ANSWERS[BIG_SAVE] = b"78147same9"
NO_MMAP = """#include <errno.h>
#include <stddef.h>
#include <sys/types.h>
void *no_mmap(void *at, size_t size, int may, int how, int file, off_t from) { errno = ENOMEM; return (void *)-1; }
"""


def ran(program, folder):
    """(the file answer, what it said, how many MB it really used at most)"""
    with open(folder / "said", "w") as said:
        running = subprocess.Popen([program], cwd=folder, stderr=said)
        _, status, used = os.wait4(running.pid, 0)
        running.returncode = os.waitstatus_to_exitcode(status)
    answer = folder / "answer"
    return answer.read_bytes() if answer.exists() else None, (folder / "said").read_text(), used.ru_maxrss / (1e6 if sys.platform == "darwin" else 1e3)


class Big(unittest.TestCase):
    """A memory of 6 GB costs what is touched of it, and everything works with it as with a small one"""
    def built(self, source, folder, *flags):
        (folder / "answer").unlink(missing_ok=True)
        return ran(play.build_plain(source, "t", folder, extra=["-Werror", *flags]), folder)

    def test_answers(self):
        for number, (source, wanted) in enumerate(BIG_ANSWERS.items()):
            with self.subTest(number=number), tempfile.TemporaryDirectory() as folder:
                answer, said, used = self.built(source, Path(folder))
                self.assertEqual((answer, said), (wanted, ""))
                self.assertLess(used, 100)
                self.assertEqual(self.built(source, Path(folder), "-fsanitize=address,undefined", "-DPLEXI_GPU=0")[:2], (wanted, ""))

    def test_small_stays(self):
        """16 MB is small: its place is a plain number in the C, and nothing is asked. A byte more is big"""
        source = "memory { all = room for %d byte }\ndef go() { add 1 to all }\n"
        self.assertNotIn("BIG_(", compile_text(source % 16777216, "t")[1])
        self.assertIn('BIG_(all_big_, "all"', compile_text(source % 16777217, "t")[1])

    def test_no_room(self):
        """The system says no: the program stops when it starts, and says which memory it was"""
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "no.c").write_text(NO_MMAP)
            answer, said, _ = self.built(BIG_ROWS, Path(folder), "-Dmmap=no_mmap", str(Path(folder) / "no.c"))
        self.assertEqual((answer, said), (None, "there is no room for far: it wants 5.96 GB, and the system does not give that\n"))

    def test_too_big_to_save(self):
        with self.assertRaises(CompileError) as caught:
            emit(understand(TOO_BIG), "t")
        self.assertEqual(str(caught.exception), TOO_BIG_SAID)

    def test_live_and_watched(self):
        """A live program gives its big memories back when a new version takes over, and host/memory.c knows where they are"""
        source = BIG_EVERYTHING[:BIG_EVERYTHING.index("def digit")] + "def go(int n) { add thing(n, 0.5) to rows\n flags.3 = n }\n"
        header, code = emit(understand(source), "t", is_live=True, knows_lines=True)
        main = """#include "t.h"
            #include "memory.h"
            #include <stdio.h>
            int main(void) {
                t_go(5);
                if (!t_live_keep_("kept")) return 1;
                t_go(6);
                if (!t_live_back_("kept")) return 2;
                for (int i = 0; i < memory_map_count; i++) if (!memory_map[i].start) return 3;
                printf("%d %d %d %d ", t_rows_count(), t_flags_get(3), t_flags_get(4), *(const int *)memory_map[0].start);
                t_live_stop_();
                return 0; }"""
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            for file, text in (("t.h", header), ("t.c", code), ("main.c", main)):
                (folder / file).write_text(text)
            subprocess.run(["cc", *play.FLAGS, "-O2", "-fsanitize=address,undefined", "-DGAME_WATCHES_MEMORY", f"-I{folder}", f"-I{play.HERE / 'host'}", str(folder / "t.c"), str(folder / "main.c"),
                            "-o", str(folder / "t")], check=True)
            done = subprocess.run([folder / "t"], cwd=folder, capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "1 5 7 5 ", ""))


if __name__ == "__main__":
    unittest.main()
