"""./plexi test selfhost     the compiler written in plexi compiles itself, and says the same as the one in Python"""
import os
import hashlib
import json
import random
import cmath
import math
import re
import struct
from fractions import Fraction
import shutil
import subprocess
import sys
import struct
import tempfile
import unittest
from pathlib import Path

import needs
import play
import selfhost
import test_seeing
import vm
from compiler import CompileError, compile_text, middle, understand
from contestants import PROBLEMS
from test_language import CARTS, CONV, FIELDS_RIGHT, FIELDS_WRONG, FILLED, FILLED_LAB, FILLED_SAY, FILLED_WRONG, GIVEN_TABLES, PUSH, GIVEN_TABLES_LAB, GIVEN_TABLES_SAY, GIVEN_TABLES_WRONG, MATRICES, MATRICES_MOON, MATRICES_SAY, MATRICES_WRONG
from test_language import CONV, habit_sources
from test_language import BIG_ANSWERS, BIG_ON_CARD, BIG_ROWS, NO_MMAP, TOO_BIG, TOO_BIG_SAID, ran

KNOWS_VULKAN = selfhost.vulkan()
# Linked into a program that goes to the card: at the end it writes in the file trips how often the card did something, so a test knows it was not all on the cores
TRIPS = """#include <stdatomic.h>
#include <stdio.h>
extern atomic_int gpu_trips_;
__attribute__((destructor)) static void trips_told_(void) { FILE *f = fopen("trips", "w"); if (f) { fprintf(f, "%d", (int)gpu_trips_); fclose(f); } }
"""


def on_card(source, *names):
    """The same program with these memories `on gpu`: "name" in main, or "file.name" in another file"""
    source = dict(source) if isinstance(source, dict) else {"main": source}
    for name in names:
        file, name = name.split(".") if "." in name else ("main", name)
        text = source[file]
        begin = text.index("memory {")
        end = text.index("}", begin + 8) + 1                  # memory has no other {
        part, n = re.subn(rf"^(\s*(memory \{{\s*)?{name}\s*=[^\n}}]*?)\s*(//[^\n]*)?(\s*\}})?$", r"\1, on gpu\4", text[begin:end], count=1, flags=re.M)
        assert n == 1, name
        source[file] = text[:begin] + part + text[end:]
    return source


def expression(luck, kind, depth):
    """Something random that is right, so both compilers have to agree what it is."""
    if depth == 0 or luck.random() < 0.15:
        return luck.choice({"int": ["n", "m", "7", "0", "-3", "all.k.number", "one.number", "alone", "twice(n)", "count(all)", "as_int(letters.k)", "big"],
                            "float": ["x", "0.1", "-2.5", "all.2.real", "one.real", "tiny_bit", "half(x)", "(3 * x)", "(x - 2)", "luck(n, 4)"],
                            "bool": ["true", "all.k.yes", "one.yes", 'is_word("ab")', 'letters.k == "c"', 'part(letters, 0, 2) == "ab"']}[kind])
    e = lambda k: expression(luck, k, depth - 1)
    if kind == "bool":
        return luck.choice([lambda: f"({e('int')} {luck.choice(['<', '<=', '>', '>=', '==', '!='])} {e('int')})",
                            lambda: f"({e('float')} {luck.choice(['<', '<=', '>', '>=', '==', '!='])} {e('float')} + x)",
                            lambda: f"({e('bool')} and {e('bool')} or {e('bool')})", lambda: f"not ({e('bool')})",
                            lambda: f"({e('int')} has {luck.choice(['flag', 'high', 'letters.k', e('int')])})", lambda: "(letters.k has flag)",
                            lambda: f"(n != 0 and {e('int')} / n > 3 or {e('bool')})"])()
    if kind == "int":
        return luck.choice([lambda: f"{e('int')} {luck.choice('+-*')} {e('int')} {luck.choice('+-*')} {e('int')}", lambda: f"({e('int')} - {e('int')}) * {e('int')}",
                            lambda: f"rest({e('int')}, 9)", lambda: f"rest(as_bits(x + {e('float')}) / 2, 1000)", lambda: f"({e('int')}) / 5", lambda: f"-({e('int')})", lambda: f"as_int({e('float')} * 1.0)",
                            lambda: f"({e('int')} {luck.choice(['with', 'without'])} {e('int')} {luck.choice(['with', 'without', '+'])} flag)", lambda: f"both_bits({e('int')}, {e('int')})",
                            lambda: f"different_bits({e('int')}, {e('int')})", lambda: f"shifted({e('int')}, {luck.choice(['3', '-3', '31', '-31', '32', '-40', 'n', e('int')])})",
                            lambda: f"bit({e('int')})", lambda: f"as_int(letters.k {luck.choice(['with', 'without'])} letters.2)",
                            lambda: f"more({e('int')}, {e('float')}, letters.k)"])()
    return luck.choice([lambda: f"{e('float')} {luck.choice('+-*/')} {e('float')} {luck.choice('+-*/')} x", lambda: f"(x - {e('float')}) * {e('float')}",
                        lambda: float_of(e('int')), lambda: f"from_bits(as_bits(x * {e('float')}) - 1)", lambda: f"root({e('float')} * 1.0)", lambda: f"-(x + {e('float')})"])()


def float_of(whole):
    """as_float(n / 5) is refused, as the / is in whole numbers first. 1 + n / 5 is whole on purpose"""
    return f"as_float(1 + {whole})" if whole.endswith(") / 5") else f"as_float({whole})"


BEGIN = """constant big = 70000
constant tiny_bit = 0.001
constant flag = bit(4)
constant high = bit(31)
layout thing { int number
    float real
    bool yes }
memory { all = 9 thing, packed by field
    alone = int(5)
    letters = room for 40 byte
    ints = 40 int
    floats = 40 float
    bools = 40 bool
    more_things = room for 90 thing }
def twice(int a) -> int { return a * 2 }
def half(float a) -> float { return a / 2 }
def is_word(text word) -> bool { return part(letters, 0, 2) == word }
def more(int a, float b, byte c) -> int {
    when b > 0 { a = a + as_int(c) }
    return a }
def start() {
    add "abcdefghijkl" to letters
    each all as me at i { number = i * 77 - 200
        real = luck(i, 3) * 9 - 4
        yes = luck(i, 5) < 0.5 }
}
"""


def program(luck):
    lines = []
    for at in range(12):
        lines += [f"    ints.{at} = {expression(luck, 'int', 3)}", f"    floats.{at} = {expression(luck, 'float', 3)}", f"    bools.{at} = {expression(luck, 'bool', 3)}"]
        if at % 3 == 0:
            lines += [f"    when {expression(luck, 'bool', 2)} {{", f"        m = {expression(luck, 'int', 2)}", f"        one.real = {expression(luck, 'float', 1)} * 1.0", "    }"]
        if at % 4 == 1:
            lines += [f"    count j from {luck.randrange(-2, 3)} to {luck.randrange(0, 6)} {{ m = m + j * {expression(luck, 'int', 1)} }}",
                      f"    in order all as it at p where it.number > {expression(luck, 'int', 1)} {{ m = m - it.number + p", "        add it to more_things }",
                      f"    choose {{ when m > n {{ n = n + 1 }}\n when {expression(luck, 'bool', 1)} {{ n = n + 2 }}\n otherwise {{ n = n + 3 }} }}",
                      f"    each all as me at i where me.number > m {{ number = me.number + all.k.number - i\n when me.yes {{ real = real + {expression(luck, 'float', 1).replace('luck(n', 'luck(i').replace('half(x)', 'half(me.real)')} }} }}"]
        if at == 6:
            lines += ["    all.k = one", "    ints.20 = count(more_things)", "    alone = m", "    all.yes = false", "    add part(letters, 1, 3) to letters"]
    return BEGIN + "def go(int n, float x, int k) {\n    m = n - 1\n    one = all.k\n" + "\n".join(lines) + "\n    ints.30 = n\n    ints.31 = m\n    floats.30 = one.real\n}\n"


TABLES = """constant solid = bit(0)
constant slow = bit(3)
constant half = 0.5
def go(int a) -> int { return states.a.next }
table states of state, packed by field {
    stand = 12, -10, look, true, 1       // what it does
    look  = 13, solid with slow, turn, false, -0.0
    turn  = bit(31),
            -2147483647, stand, true, -half
}
table others of state {
    1, 2, turn, true, 3.25
    9, 8, 7, false, 0.1
}
table level of byte, packed by item {
    "#.#"
    newline, 200
    "..#"
}
table numbers of int { ten = 10, 20, 30
  last = 40 }
layout state { int picture
    int wait
    int next
    bool yes
    float part }
memory { out = room for 9000 byte }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def start() {
  in order states as s { number(s.picture)
    number(s.wait)
    number(go(s.next))
    when s.yes { number(7) }
    number(as_bits(s.part)) }
  in order others as s { number(s.picture)
    number(s.wait)
    number(s.next)
    when s.yes { number(7) }
    number(as_bits(s.part)) }
  in order level as b { add b to out }
  number(count(level))
  number(numbers.last)
  number(last)
  each_one = count(numbers)
  number(each_one)
  save out to "out" otherwise { stop "no" }
}
"""


# Eight rows of an each side by side (lane_ in selfhost/to_c.plexi): a count that reads memory, with a where, a when, and rows left over
LANES = """layout weight { float is
 float matters }
memory {
    out = room for 9000 byte
    xs = 300 float
    ys = 900 float
    ws = 75 weight
    vs = 75 weight
}
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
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
        count h from 1 to 30 {
            c = i + h * 10 - 10
            total = total + ys.c * as_float(rest(i, 3) + 1)
        }
        matters = total
    }
}
def start() {
    each xs as x at i { x = as_float(rest(i * 7, 13)) * 0.25 - 1.0 }
    each ys as y at i { y = as_float(rest(i * 5, 11)) * 0.5 - 2.0 }
    weigh(FAR)
    count i below 75 {
        number(as_bits(ws.i.matters))
        number(as_bits(vs.i.matters))
    }
    save out to "out" otherwise { stop "no" }
}
"""

# Eaches right behind each other that do not wait for each other (find_joins in selfhost/to_c.plexi): side by side, in one pass, and one that
# reads another row of what came before, so it waits
JOINS = """layout cell { float a
 float b }
memory {
    out = room for 9000 byte
    xs = 300 float
    ys = 300 float
    zs = 100 float
    cs = 200 cell
}
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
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
def start() {
    step(0)
    step(4)
    count i below 300 { number(as_bits(xs.i)) }
    count i below 300 { number(as_bits(ys.i)) }
    count i below 100 { number(as_bits(zs.i)) }
    count i below 200 {
        number(as_bits(cs.i.a))
        number(as_bits(cs.i.b))
    }
    save out to "out" otherwise { stop "no" }
}
"""

DOUBLES = """memory { out = room for 9000 byte
    ds = 8 double }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def third(double d) -> double { return d / 3 }
def start() {
    d = as_double(0)
    count i below 10 { d = d + 0.1 }
    number(as_int((d - 1) * 1000000000 * 1000000000))
    ds.3 = -third(d) + root(as_double(2))
    each ds as x at i { x = x + as_double(i) * 0.25 - 0.000000001 }
    count i below 8 {
        number(as_int(ds.i * 1000000000))
        number(as_bits(as_float(ds.i)))
    }
    when d < 1 { number(1) }
    when d >= 1.0 { number(2) }
    when d == 1 { number(3) }
    when d != 1 { number(4) }
    number(as_int(as_double(3000000000.0)))
    number(as_int(as_double(-1.5)))
    number(as_int(as_double(as_float(7)) * 3))
    save out to "out" otherwise { stop "no" }
}
"""


INT64 = """layout spot {
    int64 place
    int   n
}
table far of int64 { 1, -2, 5000000000, -9223372036854775807, 9223372036854775807 }
memory { out = room for 9000 byte
    ws = 6 int64
    spots = 3 spot }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def wide(int64 x) {
    number(as_int(rest(x, 4294967296) - 2147483648))
    number(as_int(x / 4294967296))
}
def twice(int64 x) -> int64 { return x * 2 + 1 }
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
def start() {
    big = 9223372036854775807
    small = -big - 1
    wide(big + 1)
    wide(small - 1)
    wide(big * 3)
    wide(small / -1)
    wide(rest(small, -1))
    wide(-small)
    count i below count(far) {
        count j below count(far) {
            a = far.i
            b = far.j
            wide(a + b)
            wide(a - b)
            wide(a * b)
            wide(a / b)
            wide(rest(a, b))
            number(order(a, b))
        }
    }
    wide(as_int64(-7) / 2)
    wide(rest(as_int64(-7), 2))
    wide(as_int64(7) / -2)
    wide(rest(as_int64(7), -2))
    number(as_int(big))
    number(as_int(small))
    number(as_int(as_int64(-12345)))
    each ws as w at i { w = as_int64(i) * 3000000000 - 1 }
    each ws as w at i where i > 2 { w = twice(w) }
    in order ws as w { wide(w) }
    spots.1 = spot(far.2 * 2, 9)
    each spots as s at i { place = place + as_int64(i) - 4 }
    in order spots as s {
        wide(s.place)
        number(s.n)
    }
    x = 3000000000
    x = x + 5
    when x > 3000000004 { number(1) }
    when 2 < x { number(2) }
    wide(x)
    wide(-x)
    save out to "out" otherwise { stop "no" }
}
"""

INT64_DOUBLES = """memory { out = room for 9000 byte }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def wide(int64 x) {
    number(as_int(rest(x, 4294967296) - 2147483648))
    number(as_int(x / 4294967296))
}
def d(double x) {
    h = as_float(x)
    number(as_bits(h))
    number(as_bits(as_float(x - as_double(h))))
}
def start() {
    big = 9223372036854775807
    wide(as_int64(as_double(1) / 0))
    wide(as_int64(as_double(-1) / 0))
    wide(as_int64(as_double(0) / 0))
    wide(as_int64(-2.75))
    wide(as_int64(as_double(-2.75)))
    wide(as_int64(as_double(123456789012.9)))
    wide(as_int64(3000000000.0))
    wide(as_int64(as_double(9300000000.0) * 1000000000))
    wide(as_int64(as_double(-9300000000.0) * 1000000000))
    wide(as_int64(as_float(1) / 0))
    d(as_double(big))
    d(as_double(big - 1023))
    d(as_double(-big))
    d(as_double(as_int64(9007199254740993)))
    d(as_double(as_int64(-9007199254740995)))
    d(as_double(as_int64(-5)) / 2)
    save out to "out" otherwise { stop "no" }
}
"""


COMPLEX = {"main": """use complex
memory { out = room for 9000 byte
    sound = 8 float
    waves = 8 complex }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def f(float x) { number(as_bits(x)) }
def start() {
    each sound as s at i { s = as_float(rest(i * 5, 7)) - 3.0 }
    each waves as w at k {                       // a slow Fourier transform: each wave asks every number
        total = complex(0, 0)
        count i below 8 {
            turn = complex.turned(-6.2831855 * as_float(k * i) / 8.0)
            total = total.plus(turn.scaled(sound.i))
        }
        x = total.x
        y = total.y
    }
    in order waves as w {
        f(w.x)
        f(w.y)
        f(w.size())
        f(w.angle())
    }
    a = complex(1, 2)
    b = complex(3, -4)
    c = a.times(b).minus(a.over(b)).plus(b.mirrored())
    f(c.x)
    f(c.y)
    f(a.size2())
    save out to "out" otherwise { stop "no" }
}
""", "complex": (selfhost.HERE / "packages/complex/complex.plexi").read_text(), "maths": (selfhost.HERE / "packages/maths/maths.plexi").read_text()}


def int64_answers():
    """What INT64 writes, worked out by Python: what does not fit goes around, and / and rest round down"""
    out = []
    wrap = lambda x: (x + 2 ** 63) % 2 ** 64 - 2 ** 63
    number = lambda n: out.append(wrap(n) % 2 ** 32)
    wide = lambda x: (number(x % 2 ** 32 - 2 ** 31), number(x // 2 ** 32))
    big, small = 2 ** 63 - 1, -2 ** 63
    far = [1, -2, 5000000000, -big, big]
    for x in (big + 1, small - 1, big * 3, small // -1, 0, -small):
        wide(wrap(x))
    for a in far:
        for b in far:
            for x in (a + b, a - b, a * b, a // b, a % b):
                wide(wrap(x))
            number(sum(n for n, yes in ((1, a < b), (10, a <= b), (100, a == b), (1000, a != b), (10000, a > b), (100000, a >= b)) if yes))
    for x in (-7 // 2, -7 % 2, 7 // -2, 7 % -2):
        wide(x)
    for x in (2 ** 31 - 1, -2 ** 31, -12345):
        number(x)
    ws = [i * 3000000000 - 1 for i in range(6)]
    ws = [w * 2 + 1 if i > 2 else w for i, w in enumerate(ws)]
    for x in ws:
        wide(x)
    spots = [(0, 0), (5000000000 * 2, 9), (0, 0)]
    for i, (place, n) in enumerate(spots):
        wide(place + i - 4)
        number(n)
    number(1)
    number(2)
    wide(3000000005)
    wide(-3000000005)
    return b"".join(n.to_bytes(4, "little") for n in out)


LAST = """layout place { int x
    int y }
memory { waiting = room for 500 place, packed by field
  numbers = room for 10 int
  seen = 400 int
  out = room for 9000 byte }
def visit(int x, int y) {
    when x >= 0 and y >= 0 and x < 20 and y < 20 {
        at = y * 20 + x
        when seen.at == 0 and rest(x * 7 + y * 3, 5) != 0 {
            seen.at = 1
            add place(x, y) to waiting } } }
def start() {
    visit(1, 0)
    steps = 0
    repeat until count(waiting) == 0 {
        take last of waiting as here {
            visit(here.x + 1, here.y)
            visit(here.x - 1, here.y)
            visit(here.x, here.y + 1)
            visit(here.x, here.y - 1)
            steps = steps * 3 + here.x * 20 + here.y }
    }
    take last of numbers as n { add "wrong" to out }
    take last of numbers as n { add "wrong" to out } otherwise { add "empty " to out }
    add 65 to numbers
    add 66 to numbers
    take last of numbers as n { add as_byte(n) to out
      take last of numbers as m { add as_byte(m) to out }
    } otherwise { add "wrong" to out }
    in order seen as s { add as_byte(48 + s) to out }
    count k below 4 { add as_byte(both_bits(shifted(steps, -8 * k), 255)) to out }
    save out to "out" otherwise { stop "no" }
}
"""


PLAIN = """memory { dots = 200 byte
  heights = 50 int
  parts = 50 float
  lights = 9 bool
  out = room for 9000 byte }
def color(int x, int y) -> byte { return as_byte(65 + rest(x * y, 20)) }
def start() {
    each dots as dot at i { dot = color(rest(i, 20), i / 20) }
    each dots as dot at i where rest(i, 7) == 0 and i > 0 {
        before = i - 1
        dot = dots.before }
    each heights as h at i { h = i * i }
    each heights as h at i { other = 49 - i
        h = h + heights.other
        h = h * 2 }
    each parts as p at i { p = as_float(heights.i) / 7 }
    each lights as l at i { l = i > 3 }
    in order dots as d { add d to out }
    in order heights as h { add as_byte(rest(h, 251)) to out }
    in order parts as p { add as_byte(rest(as_bits(p), 256)) to out }
    in order lights as l { when l { add "x" to out } }
    save out to "out" otherwise { stop "no" }
}
"""


SPILL = """layout ant { int at
    int carries }
layout ground { int smell
    int food }
memory { ants = 300 ant, packed by field
    field = 50 ground
    small = 7 int, packed by item
    one = int
    out = room for 9000 byte }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def start() {
    each ants as a at i { at = rest(i * 7919, 50)
        carries = rest(i, 5) }
    count round below 5 {
        each ants as a at i {
            here = a.at
            spill a.carries - 1 into field.here.smell
            spill 1 into field.here.food
            digit = rest(a.at, 7)
            spill 1 into small.digit
            spill i into one
            at = rest(a.at + 17, 50) }
    }
    spill 5 into small.3
    in order field as f { number(f.smell)
        number(f.food) }
    in order small as s { number(s) }
    in order ants as a { number(a.at) }
    number(one)
    save out to "out" otherwise { stop "no" }
}
"""


SHOW = """
memory { out = room for 90000 byte }
def show(int n) {
    when n < 0 { add "-" to out }
    size = 1
    repeat until n / size / 10 == 0 or n < 0 and n / size / 10 == -1 { size = size * 10 }
    repeat until size == 0 { digit = rest(n / size, 10)
        add as_byte(48 + digit) to out
        size = size / 10 }
    add " " to out
}
def start() {
    ready()
    go(NUMBER, 0.75, WHICH)
    in order ints as one { show(one) }
    in order floats as one { when one == one { show(as_bits(one)) } }
    in order bools as one { when one { add "yes " to out } }
    in order more_things as one { show(one.number) }
    add part(letters, 0, count(letters)) to out
    save out to "out", -17, ".txt" otherwise { stop "no" }
}
"""


def totals(report, many=3):
    """All lines together: steps, reads, writes, from the big cache, from memory"""
    rows = [line.split() for line in report.splitlines()[1:]]
    return [sum(int(row[k]) for row in rows) for k in range(1, many + 1)]


# vec3, layouts in layouts, and tables of them
NEST = """layout ball { spot at
    vec3 color
    int hits }
layout spot { vec3 place
    vec3 speed
    bool is_far }
constant gravity = -9.5
table kinds of ball {
    spot(vec3(1, 2, 3), vec3(0, 0, 0), true), vec3(0.5, 1, 0), 3
}
memory { balls = 5 ball, packed by field
    others = room for 5 ball
    camera = vec3
    out = room for 9000 byte }
table ways of vec3 { vec3(1, 0, 0), vec3(0, 1, 0)
    vec3(0, 0, -1) }
def along(vec3 a, vec3 b) -> float { return a.x * b.x + a.y * b.y + a.z * b.z }
def moved(spot s, float dt) -> spot {
    s.speed.y = s.speed.y + gravity * dt
    s.place = s.place + s.speed * dt
    s.is_far = along(s.place, s.place) > 30
    return s
}
def number(float x) { n = as_bits(x)
    count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def tell_it(vec3 v) { number(v.x)
    number(v.y)
    number(v.z) }
def start() {
    each balls as b at i {
        at = spot(vec3(as_float(i), 1, 0) * 2, vec3(1, 0, as_float(i)), false)
        color = -ways.0 / 3 + 0.5 * vec3(1, 2, 3)
        hits = i }
    camera = vec3(1, 2, 3)
    camera.y = 7
    balls.2.at.speed.z = 100
    balls.3.at = kinds.0.at
    count round below 4 {
        each balls as b { at = moved(b.at, 0.1)
            when b.at.is_far { hits = hits + 1 }
            color.x = color.x + at.place.x }
    }
    in order balls as b { tell_it(b.at.place)
        tell_it(b.at.speed)
        tell_it(b.color)
        add as_byte(b.hits) to out
        when b.hits > 3 { add b to others } }
    in order others as o { tell_it(o.at.place - camera) }
    in order ways as w { tell_it(w) }
    save out to "out" otherwise { stop "no" }
}
"""

# Something for every row, without saying how
ROWS = """layout thing { vec3 place
    vec3 speed
    int life
    int kind
    bool is_big }
memory {
    all = room for 100 thing, packed by field
    fixed = 7 thing
    heights = 20 float
    counts = room for 30 int
    small = 5 byte
    out = room for 9000 byte
}
constant limit = 3
def far(vec3 a, vec3 b) -> float {
    d = a - b
    return d.x * d.x + d.y * d.y + d.z * d.z
}
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def tell_it(vec3 v) {
    number(as_bits(v.x))
    number(as_bits(v.y))
    number(as_bits(v.z))
}
def moved(vec3 p, vec3 v, float by) -> vec3 { return p + v * by }
def total() -> int { return sum(all.life) + sum(fixed.life * 2) + sum(all.kind) }
def looks_for(int wanted) -> int {
    answer = -1
    in order all as it at i where kind == wanted and life > 1 { answer = answer + i * it.life }
    return answer
}
def show() {
    in order all as one { tell_it(one.place)
        number(one.life) }
    in order fixed as one { tell_it(one.speed) }
    in order heights as one { number(as_bits(one)) }
    number(total())
    tell_it(sum(all.place))
    number(count(all))
}
def start() {
    count i below 40 { add thing(vec3(as_float(i), as_float(i * i), 1), vec3(1, luck(i, 3), 0.5), rest(i * 7, 5), rest(i, 4), i > 20) to all }
    count i below 7 { fixed.i.life = i * i }
    all.place = moved(all.place, all.speed, 0.25)
    all.life = all.life - 1 where is_big and life > limit
    all.place.y = 100.0 / as_float(all.life) where life != 0
    all.speed = vec3(0, 1, 0) where kind == 2
    fixed.speed = vec3(1, 2, 3) * as_float(fixed.life)
    heights = 4
    heights = heights * 0.5 + sum(heights)
    small = as_byte(9)
    show()
    remove all where life == 0 or place.x > 30.5
    show()
    find all as it at i where kind == 3 { number(i)
        tell_it(it.place) } otherwise { number(-5) }
    find all as it where life > 100 { number(1) } otherwise { number(-7) }
    find all as it at i nearest far(it.place, vec3(9, 9, 9)) { number(i)
        number(it.kind) }
    find all as it at i where is_big nearest far(it.place, vec3(9, 9, 9)) { number(i) } otherwise { number(3) }
    find counts as c { number(c) } otherwise { number(77) }
    each fixed as f at i {
        find all as it at k where it.life == i { life = it.kind + 100 + k } otherwise { life = -1 }
        is_big = sum(all.life) > 40 and life > 100
    }
    number(looks_for(2))
    number(sum(fixed.life))
    in order fixed as f where is_big { number(f.life) }
    remove fixed where life == -1
    number(count(fixed))
    clear fixed
    add thing(vec3(1, 2, 3), vec3(1, 2, 3), 4, 5, true) to fixed
    number(sum(fixed.kind) + count(fixed))
    remove all where true
    find all as it { number(1) } otherwise { number(2) }
    number(sum(all.life))
    save out to "out" otherwise { }
}
"""

# Two files that both have kegs, size and width
FILES = {"main": """layout spot { int x
    vec3 at
}
memory {
    kegs = 4 spot
    size = int
    out = room for 1000 byte
}
constant width = 5
def update_all() {
    orcs.step(2)
    kegs.1.x = orcs.total(4) + orcs.width
    kegs.2.x = orcs.kegs.0.x
    kegs.3.x = orcs.size + width
    in order kegs as one { orcs.step(one.x) }
}
def number(int n) {
    when n < 0 { add "-" to out }
    when n < 0 { n = -n }
    size = 1000000
    repeat until size == 0 {
        add as_byte(48 + rest(n / size, 10)) to out
        size = size / 10
    }
    add " " to out
}
def start() {
    update_all()
    in order kegs as one { number(one.x) }
    in order orcs.kegs as one { number(one.x) }
    number(orcs.size)
    save out to "out" otherwise { }
}
""", "orcs": """constant width = 7
constant deep = 2
memory {
    kegs = 3 spot
    size = int
}
def step(int by) {
    size = size + by * deep
    kegs.0.x = main.size + size
    each kegs as one { x = x + 1 }
}
def total(int more) -> int { return size + more + helper(more) }
def helper(int a) -> int { return a * width }
"""}

# mat4 and vec4, and what a function expects and promises
MATS = """use space
layout box { mat4 pose
    vec4 color }
memory { boxes = 5 box
    many = room for 9 vec4
    view = mat4
    out = room for 9000 byte }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def tell(vec3 v) { number(as_bits(v.x))
    number(as_bits(v.y))
    number(as_bits(v.z)) }
def tell4(vec4 v) { tell(vec3(v))
    number(as_bits(v.w)) }
def tell_all(mat4 m) { tell(m.right)
    tell(m.up)
    tell(m.back)
    tell(m.place)
    number(as_bits(m.right_w + m.up_w + m.back_w + m.place_w)) }
def clamped(int n, int low, vec3 v) -> int {
    expects low < 9 and v.x > -3       // yes
    promises result >= low
    promises result >= n or
             low > n
    old = n
    n = 7
    when old < low { old = low }
    low = 100
    return old
}
def start() {
    view = space.lens(0.2, 1.5, 0.1, 100) * space.seen_from(vec3(1, 2, 3), vec3(0, 0.5, 0))
    each boxes as b at i {
        pose = space.moved(vec3(as_float(i), 0, 1)) * space.turned(vec3(0, 1, 0.5), 0.1 * as_float(i)) * space.sized(vec3(1, 2, 3))
        color = vec4(1, 0.5, as_float(i), 1) * 0.25 + -vec4(vec3(1, 2, 3), 0.5)
    }
    in order boxes as b { tell_all(view * b.pose)
        tell(b.pose * vec3(1, 2, 3))
        tell4(view * vec4(b.pose.place, 1))
        add b.color / 3 to many }
    tell4(sum(many))
    tell4(many.2 - many.0)
    tell_all(space.undone(boxes.3.pose))
    tell_all(mat4(many.0, many.1, many.2, many.3))
    tell_all(mat4(vec3(1, 2, 3), many.1.w * vec3(1, 1, 1), vec3(4, 5, 6), vec3(7, 8, 9)))
    number(clamped(1, 5, vec3(1, 1, 1)) + clamped(8, 5, vec3(1, 1, 1)))
    save out to "out" otherwise { }
}
"""

# Three files that run together and tell each other things
TALKING = {"main": """memory { out = room for 90000 byte
    ticks = int }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def show() {
    number(count(walls.bricks))
    in order walls.bricks as b { number(b.at)
        number(b.hurt) }
    in order ball.balls as b { number(as_bits(b.place.x))
        number(b.hits) }
    number(score.points)
    number(score.last)
}
def start() {
    walls.start()
    ball.start()
    count i below 12 {
        ticks = ticks + 1
        when i == 3 { tell score bonus(100, 7) }
        together {
            ball.update()
            score.update()
            walls.update()
        }
        show()
    }
    save out to "out" otherwise { }
}

""",
           "ball": """layout one_ball { vec3 place
    vec3 speed
    int hits }
layout bounce { int who
    float how }
memory { balls = 9 one_ball, packed by field
    lost = int }
def start() {
    count i below 9 { balls.i = one_ball(vec3(as_float(i), 0, 0), vec3(0.5 + as_float(i) * 0.25, 0, 0), 0) }
}
def wall_at(vec3 place) -> int {
    found = -1
    find walls.bricks as b at i where b.at == as_int(place.x) and walls.is_good(i) { found = i }
    return found
}
def update() {
    each balls as b at i {
        w = wall_at(b.place)
        place = b.place + b.speed
        when w >= 0 {
            tell walls hit(w, 1 + i)
            tell score hit(w, i)
            speed = b.speed * -1
            hits = b.hits + 1
        }
        when b.place.x > 14 { place = vec3(0, 0, 0) }
    }
    lost = lost + 1
    when rest(lost, 4) == 0 { announce bounce(lost, 0.5) }
    when score.points > 40 { announce bounce(-lost, 1) }
}
when told slow as it where it.much > 0 { balls.speed = balls.speed * 0.9 }

""",
           "walls": """contract {
    shows bricks, start, is_good
    told hit
    uses ball, score
}
layout brick { int at
    int hurt }
layout hit { int which
    int hard }
memory { bricks = room for 20 brick }
def start() { count i below 10 { add brick(i + 2, 0) to bricks } }
def is_good(int i) -> bool { return bricks.i.hurt < 9 }
when told hit as it {
    i = it.which
    bricks.i.hurt = bricks.i.hurt + it.hard
    tell score hit(-1, it.hard)
}
def update() {
    remove bricks where hurt > 20
    when count(bricks) < 9 { tell ball slow(1) }
}

""",
           "score": """layout slow { int much }
layout bonus { int much
    int from }
memory { points = int
    last = int }
def change(int by) { points = points + by
    last = last * 31 + by }
when told hit as it where it.which < 0 { change(it.hard) }
when ball announces bounce as it { last = last * 7 + it.who }
when told bonus as it { change(it.much)
    last = last + it.from }
when told hit as it where which >= 0 { last = last * 3 + it.hard }
def update() { when ball.lost > 5 { points = points + count(walls.bricks) } }
"""}


IN_FILES = """// How things look in a file, all kinds of it
file layout head {
    4 byte magic = "PACK"
    int version = 29            // a remark
    float size
}
constant four = 4
file layout small { short a
    ushort b
    float c

    skip 3
    vec3 d
    byte tag = "x"
    byte e
    int low = -7
}
file layout pair { short left, short right }
layout trio { int a, vec3 b
    float c,
    int d }
memory { out = room for 1000 byte
    got = room for 10 small
    h = head
    chosen = int
    n = int }
def long_of(text it) -> int { return count(it) * 10 }
def ends(text word, int more) -> int {
    last = count(word) - 1
    return long_of(word) + last + more
}
def start() {
    add head(0, 29, 2.5) as head to out
    add 7 as ushort to out
    begin = count(out)
    count k below 3 {
        add pair(k * (2 + 1) - 4, -k) as pair to out
    }
    in order pair from out at begin for count(out) - begin as it at i { n = n + it.left * 100 + it.right + i }
    in order ushort from out at (begin - 2) for 2 as it { when it == 7 { n = n + 1000 } }
    h = read head from out at 0
    n = n + read ushort from out at 3 * four
    last = read pair number 1 + 1 from out at begin
    when last.left == 2 and last.right == -2 and (read float from out at 8) == 2.5 { n = n + 10000 }
    add small(-32768, 65535, 0.1, vec3(1, -2, 3.5), 120, 255, -7) as small to out
    add small(-1, 0, -1.5, vec3(9, 8, 7), 120, 0, -7) as small to out
    from_here = count(out) - 58
    in order small from out at from_here for 58 as it {
        add it to got
        from_here = 0
    }
    when got.0.a == -32768 and got.0.b == 65535 and got.0.c == 0.1 and got.1.d.y == 8 and got.0.e == 255 and got.1.a == -1 { n = n + 100000 }
    add n as int to out
    add vec3(1, -2, 0.1) as vec3 to out
    chosen = 1
    got.chosen.a = got.chosen.a + 5
    n = n + got.chosen.low + got.chosen.a
    chosen = 0
    n = n + as_int(got.chosen.d.y)
    three = trio(1, vec3(2, 3, 4), 0.5, 5)
    n = n + three.d + ends("four", 1) + ends(part(out, 0, 3), 2)
    add n as int to out
    when h.size == 2.5 and h.magic == 0 and h.version == 29 and part(out, h.magic, 2) == "PA" { add "yes" to out }
    save out to "out" otherwise { stop "cannot save" }
}
"""

NEAR = """// Names that last, and who is near
layout orc { vec3 place
    int kind
    int number
    float mood }
memory {
    orcs = room for 60 orc, packed by field, near by place and kind, named by kind and number
    rocks = 9 orc, named by number, near by place
    out = room for 4000 byte
}
def write(int n) { add n as int to out }
def start() {
    count i below 40 { add orc(vec3(luck(i, 1) * 20, luck(i, 2) * 20, luck(i, 3)), rest(i, 3), i / 3, 0) to orcs }
    count i below 9 { rocks.i = orc(vec3(as_float(i), 5, 0), 7, 100 + i, 0.5) }
    here = vec3(10, 10, 0)
    find orcs as it at i nearest to here { write(i) } otherwise { write(-1) }
    find orcs as it at i where kind == 1 nearest to here within 3 { write(i) } otherwise { write(-1) }
    find orcs as it at i where kind == 1 nearest to vec3(900, 0, 0) within 30.0 { write(i) } otherwise { write(-2) }
    find orcs as it at i nearest to orcs.7.place within 0 { write(i) } otherwise { write(-3) }
    find orcs as it at i nearest to here within -4 { write(i) } otherwise { write(-4) }
    find rocks as it at i nearest to here + vec3(-7, 0, 0) { write(it.number) }
    find orcs as it at i named 2, 5 {
        write(i)
        find rocks as other named 100 + it.kind { write(other.number) } otherwise { write(-5) }
    }
    find orcs as it named 2, 5 where mood > 3 { write(it.number) } otherwise { write(-6) }
    count k below 5 { orcs.mood = as_float(k) + 0.5 named rest(k, 3), k + 1 }
    orcs.mood = orcs.mood * 2 + orcs.place.x named 1, 2 where number > 0
    remove orcs named 2, 5
    remove orcs named 0, 3 where place.x < 0
    remove orcs where kind == 0 and number > 9
    write(count(orcs))
    in order orcs as it {
        write(it.number)
        write(as_bits(it.mood))
    }
    save out to "out" otherwise { stop "cannot save" }
}
"""

TOUCH = """// Who touches whom: flat things and solid ones, and some that are much bigger than the rest
constant biggest = 3
constant cell = 4
constant mine = 5
constant found = 6
constant gap = 7
layout thing { vec3 place
    vec3 half
    vec3 push
    float weight }
memory {
    flats  = room for 90 thing, packed by field, touching by place and half
    solids = 80 thing, touching by place and half
    crowd = 300 thing, touching by place and half
    out = room for 90000 byte
}
def write(int n) { add n as int to out }
def shove(thing me, thing other) -> vec3 { return (me.place - other.place) * other.weight }
def look() {
    in order touching flats as a at i and b at j {
        write(i * 1000 + j)
        write(as_bits(a.weight + b.weight))
        when i < 9 { flats.i.weight = a.weight + 1 }
    }
    in order touching solids as a at i and b at j {
        when j > i + 5 { in order touching flats as c and d at k { when k == 7 { write(as_bits(c.weight)) } } }
        write(i * 1000 + j)
    }
    flats.push = sum(shove(flats, touching flats))
    solids.push = sum(shove(solids, touching solids)) * 0.5 where weight > 0.2
    in order flats as it { write(as_bits(it.push.x + it.push.y)) }
    in order solids as it { write(as_bits(it.push.x + it.push.z)) }
}
def start() {
    look()
    count i below 90 {
        size = luck(i, 4) * 8
        when i == 40 { size = 60.0 }
        add thing(vec3(luck(i, 1) * 200 - 100, luck(i, 2) * 200 - 100, 0), vec3(size, size + 1, 0), vec3(0, 0, 0), luck(i, 5)) to flats
    }
    count i below 80 {
        row = i / 8
        solids.i = thing(vec3(luck(i, 6) * 30 - 15, as_float(row), luck(i, 7) * 30), vec3(1, luck(i, 8) * 2, 3), vec3(0, 0, 0), luck(i, 9))
    }
    solids.3 = solids.4
    solids.5.half = vec3(100, 0, 0)
    look()
    // Each touches about 16 others, and the first 40 stand on one heap: those touch many more
    each crowd as it at i {
        wide = 60.0
        when i < 40 { wide = 9.0 }
        place = vec3(luck(i, 11) * wide, luck(i, 12) * wide, 0)
        half = vec3(3 + luck(i, 13), 3 + luck(i, 14), 0)
        weight = luck(i, 15)
    }
    crowd.push = sum(shove(crowd, touching crowd))
    in order crowd as it { write(as_bits(it.push.x + it.push.y)) }
    total = 0
    in order touching crowd as a at i and b at j { total = total + rest(i * 31 + j * 7, 97) }
    write(total)
    flats.place = flats.place + flats.push * 0.01
    look()
    save out to "out" otherwise { stop "cannot save" }
}
"""

MEET = {"main": """// Two kinds of things that do not know each other, and a file that knows both
memory { out = room for 90000 byte }
def write(int n) { add n as int to out }
def take_all() {
    in order news.heard as it { write(it.kind * 1000000 + it.a * 1000 + it.b) }
    news.forget()
}
def start() {
    cats.begin()
    mice.begin()
    count i below 5 {
        together {
            cats.update()
            mice.update()
            rules.update()
            news.update()
        }
        take_all()
    }
    in order mice.all as mouse, mice.names as name at i { write(as_bits(mouse.place.x) + name + i) }
    in order mice.all as it where it.number > 3 nearest to vec3(10, 10, 0) within 9 { write(it.number) }
    in order mice.all as it at i nearest it.place.x.flat() { write(i) }
    write(count(news.level_rows))
    news.next_level()
    write(count(news.level_rows) + news.lives)
    save out to "out" otherwise { stop "cannot save" }
}
""", "cats": """layout cat { vec3 place
    bool is_hungry }
memory { all = 7 cat }
def begin() { count i below 7 { all.i = cat(vec3(luck(i, 1) * 20, luck(i, 2) * 20, 0), i > 2) } }
def update() { all.place = all.place + vec3(1, 0, 0) }
""", "mice": """layout mouse { vec3 place
    int number }
layout scared { int number
    vec3 by }
memory {
    all = 30 mouse, near by place, named by number
    names = 30 int
}
def begin() {
    count i below 30 { all.i = mouse(vec3(luck(i, 3) * 20, luck(i, 4) * 20, 0), i) }
    count i below 30 { names.i = i * i }
}
when told scared as it { find all as one at i named it.number { all.i.place = one.place + (one.place - it.by).way() } otherwise { } }
def way(vec3 it) -> vec3 { return it / (1 + it.long()) }
def long(vec3 it) -> float { return root(it.x * it.x + it.y * it.y) }
def update() { }
""", "news": """layout story { int kind
    int a
    int b }
memory { heard = room for 5000 story }
memory level { level_rows = room for 90 int
    lives = int(3) }
memory step { now = room for 50 story }
when told story as it {
    when count(now) < 50 { add it to now }
}
def update() {
    in order now as it { add it to heard }
    add count(now) to level_rows
    when count(level_rows) > 2 { lives = 1 }
}
def forget() { clear heard }
def next_level() { clear level }
""", "rules": """constant near = 6
when cats.all as cat meets mice.all as mouse within 4 {
    tell news story(1, size_of(cat), mouse.number)
    tell mice scared(mouse.number, cat.place)
}
when cats.all as cat meets nearest mice.all as mouse within near where cat.is_hungry { tell news story(2, size_of(mouse), mouse.number) }
when mice.all as one meets mice.all as other within 1.5 { tell news story(3, one.number, other.number) }
def size_of(cat it) -> int { return 7 + as_int(it.place.x) }
def size_of(mouse it) -> int { return it.number * 2 }
def update() { }
"""}
MEET["main"] = MEET["main"].replace("it.place.x.flat()", "flat(it.place.x)") + "def flat(float x) -> float { return as_float(as_int(x / 3)) }\n"

STORIES = {"main": """// Functions that take time, with every kind of waiting inside every kind of block
constant step = 0.1
memory { out = room for 90000 byte }
def write(int n) { add n as int to out }
def start() {
    count i below 90 {
        when i == 3 { crowd.begin_all() }
        when i == 40 { crowd.stop_one(2) }
        together {
            crowd.update()
            bell.update()
        }
        in order crowd.said as it { write(i * 100000 + it) }
        crowd.forget()
        write(count(crowd.walk) * 10000 + count(crowd.sing) * 100 + count(crowd.steps))
    }
    in order crowd.all as it { write(as_bits(it.place.x + it.place.y * 3)) }
    write(bell.heard)
    save out to "out" otherwise { stop "cannot save" }
}
""", "crowd": """layout one { vec3 place
    int number }
layout ring { int who }
memory {
    all = 5 one, named by number
    said = room for 900 int
    gate = bool
}
story sing(int who, int lines) {
    count line below lines {
        add who * 1000 + line to said
        wait 0.2 + luck(who, line) * 0.2
    }
    announce ring(who)
}
story walk(int who, vec3 goal) {
    begin = vec3(0, 0, 0)
    find all as it named who { begin = it.place }
    take 0.7 as far {
        all.place = begin + (goal - begin) * far named who
        middle = far * 2
        when middle > 1 { begin.y = begin.y + 0.01 }
    }
    add who * 1000 + 500 to said
}
story steps(int who) {
    tries = 0
    repeat until tries >= 3 {
        tries = tries + 1
        choose {
            when who == 1 { wait walk(who, vec3(as_float(tries), 1, 0)) }
            when who == 2 {
                sing(who, 2)
                when tries > 1 { wait until count(sing) == 0 }
            }
            when who == 3 { add 77 to said }
            otherwise {
                count k from 1 to tries {
                    when k == 2 { wait 0.3 }
                    add who * 1000 + k * 10 + tries to said
                }
            }
        }
    }
    when who == 3 {
        wait sing(9, 3)
        gate = true
    }
    wait until gate
    add who * 1000 + 999 to said
}
def begin_all() {
    count i below 5 {
        all.i = one(vec3(as_float(i), 0, 0), i)
        steps(i)
    }
    walk(4, vec3(9, 9, 0))
}
def stop_one(int n) { remove sing where who == n and lines == 2 }
def forget() { clear said }
def update() { }
""", "bell": """memory { heard = int }
when crowd announces ring as it { heard = heard * 3 + it.who }
def update() { }
"""}

MANY = {"main": """use numbers
use stats
// Functions that take a whole memory, or one field of it
layout thing { int kind
    vec3 place
    float a
    float b }
memory {
    things = room for 60 thing, packed by field
    others = 25 float
    kinds = room for 60 int
    spots = 6 vec3
    out = room for 4000 byte
}
def write(float x) { add as_bits(x) as int to out }
def highest(many vec3 all) -> float {
    out_of = all.0.y
    in order all as it at i { when it.y > out_of and all.i.x > -99.0 { out_of = it.y } }
    return out_of + sum(all.x) * 0.5
}
def twice(many thing all, int which) -> float {
    found = 0.0
    find all as it at i where kind == which { found = it.a * 2 + as_float(i) }
    return found + all.0.b + as_float(count(all))
}
def both(many float one, many float two) -> float { return stats.mean(one) - stats.mean(two) }
def start() {
    count i below 60 {
        a = luck(i, 1) * 10
        add thing(rest(i, 3), vec3(a, luck(i, 5), 0), a, a * 0.5 + luck(i, 2)) to things
        add rest(i, 3) to kinds
    }
    count i below 25 { others.i = luck(i, 3) * 12 }
    count i below 6 { spots.i = vec3(1, as_float(i * i), 0) }
    write(stats.mean(things.a))
    write(stats.variance(others))
    write(stats.middle(things.b))
    write(stats.at_part(things.a, 0.9))
    write(stats.goes_with(things.a, things.b))
    write(stats.different_by_chance(things.a, others))
    write(stats.kinds_by_chance(things.a, things.kind, 3))
    write(stats.kinds_by_chance(things.a, kinds, 3))
    write(highest(things.place) + highest(spots))
    write(twice(things, 2))
    write(both(things.a, others) + both(others, things.b) + stats.mean(things.place.y))
    save out to "out" otherwise { stop "cannot save" }
}
""", "stats": (selfhost.HERE / "packages/stats/stats.plexi").read_text(), "numbers": (selfhost.HERE / "packages/numbers/numbers.plexi").read_text(), "maths": (selfhost.HERE / "packages/maths/maths.plexi").read_text()}


def raft_program(seeds=((1, 0), (4, 1), (1063, 2))):
    """examples/raft as files by name: the run of a few seeds, and what each one left behind (its trail, and what went wrong where)"""
    main = (selfhost.HERE / "examples/raft/main.plexi").read_text()
    run = re.search(r"\ndef run\(int seed, int mistake\) \{.*?\n\}\n", main, re.S).group(0)
    known = "\n".join(line for line in main.splitlines() if line.startswith(("constant steps", "constant calm_from")))
    calls = "\n".join(f"    run({seed}, {mistake})\n    write(cluster.trail)\n    write(checks.wrong * 100000 + checks.wrong_at)" for seed, mistake in seeds)
    return {"main": f"use cluster\nuse raft\nuse checks\n{known}\nmemory {{ out = room for 4000 byte }}\ndef write(int x) {{ add x as int to out }}\n{run}\n"
                    f"def start() {{\n{calls}\n    save out to \"out\" otherwise {{ stop \"cannot save\" }}\n}}\n",
            "raft": (selfhost.HERE / "examples/raft/raft.plexi").read_text(),
            "checks": "use raft\n" + (selfhost.HERE / "examples/raft/checks.plexi").read_text(),
            "cluster": (selfhost.HERE / "packages/cluster/cluster.plexi").read_text()}

OWN = {"main": """use helper
use keeper
use counter
// Every file has names of its own, and a package can fill memory that it is given
layout number { float v }
constant counter = 2.5                          // a constant can have the name of a file: counter.total() is the file
memory {
    all = room for 8 number
    weights = 16 float
    others = 6 float
    out = room for 4000 byte
}
def write(float x) { add as_bits(x) as int to out }
def helper_begin() -> float { return 7.0 }      // main has helper_begin, and helper has begin
def start() {
    helper.fill(into weights, 1.5)              // a package fills memory of main, because main says into
    helper.fill(into others, -2.0)
    helper.twice(into weights)
    add number(helper.number(3.0)) to all       // helper has a function number, main a layout number
    keeper.go()                                 // keeper uses counter, which changes its own memory
    write(sum(weights) + sum(others))
    write(all.0.v + helper_begin() + helper.begin() + counter + counter.total())
    write(keeper.times(2.0) + keeper.times.0 + keeper.times.1)
    write(helper.mean(weights))
    save out to "out" otherwise { stop "cannot save" }
}
""", "helper": """def fill(many float table, float v) {
    each table as me at i { me = v + as_float(i) }
}
def twice(many float table) {
    count i below count(table) { table.i = table.i * 2.0 }
}
def mean(many float table) -> float { return sum(table) / as_float(count(table)) }
def number(float x) -> float { return x * 3.0 }
def begin() -> float { return 1.0 }
""", "keeper": """use counter
memory { times = room for 4 float }
def times(float k) -> float { return 2.0 * k }  // a function can have the name of memory: it is called, so it is always clear
def go() {
    add times(3.0) to times
    add times(0.5) to times
    counter.add_one()
    counter.add_one()
}
""", "counter": """memory { n = int }
def add_one() { n = n + 1 }
def total() -> float { return as_float(n) }
"""}
MATHS = {"main": """use waves
use system
use stats
use judge
use space
layout planet { vec3 q
    vec3 p }
memory { out = room for 90000 byte
    sound = room for 256 float
    truth = room for 300 int
    guess = room for 300 int
    score = room for 300 float
    tried = room for 1 planet
    leapt = room for 1 planet }
def write(float x) { count k below 4 { add as_byte(both_bits(shifted(as_bits(x), -8 * k), 255)) to out } }
def orbit(vec3 q, vec3 p) -> float { return space.along(p, p) / 2 - 1 / space.length(q) }
def start() {
    count i below 256 { add space.sine(as_float(i) * 0.07) + 0.3 * space.sine(as_float(i) * 0.31) + luck(i, 0) to sound }
    waves.take(sound)
    waves.hann()
    waves.split()
    in order waves.out as w {
        write(w.x)
        write(w.y)
    }
    write(waves.loudest(1000))
    waves.back()
    in order waves.again as w { write(w.x) }
    system.begin()
    system.over(2)
    system.over(3)
    system.under(1)
    system.under(3)
    system.under(5)
    system.under(4)
    system.exactly(1, 4)
    in order system.poles as p {
        write(p.x)
        write(p.y)
    }
    in order system.answers as a { write(a) }
    stats.count_in(sound, -1, 2, 9)
    in order stats.counted as c { write(as_float(c)) }
    write(stats.bell_below(0.3, 0, 1) + stats.tries_up_to(4, 10, 0.3) + stats.times_up_to(3, 2.5) + stats.tries_exactly(2, 7, 0.4))
    count i below 300 {
        t = 0
        when luck(i, 3) < 0.3 { t = 1 }
        add t to truth
        add as_float(t) + stats.bell_luck(i, 4, 0, 1) to score
        g = 0
        when as_float(t) + stats.bell_luck(i, 4, 0, 1) > 0.5 { g = 1 }
        add g to guess
    }
    judge.confusion(truth, guess, 2)
    write(judge.f1_of_all())
    judge.curves(truth, score)
    write(judge.area)
    write(judge.exact_area)
    add planet(vec3(1, 0, 0), vec3(0, 0.8, 0)) to tried
    add planet(vec3(1, 0, 0), vec3(0, 0.8, 0)) to leapt
    count k below 200 {
        each tried as it for 0.1 {
            q' = d orbit(it.q, it.p) / d p
            p' = vec3(0, 0, 0) - d orbit(it.q, it.p) / d q
        }
        each leapt as it {
            half = it.p - d orbit(it.q, it.p) / d q * 0.05
            q = it.q + d orbit(it.q, half) / d p * 0.1
            p = half - d orbit(q, half) / d q * 0.05
        }
    }
    write(orbit(tried.0.q, tried.0.p))
    write(orbit(leapt.0.q, leapt.0.p))
    save out to "out" otherwise { stop "cannot save" }
}
"""}
for name in ("waves", "system", "stats", "judge", "space", "numbers", "maths"):
    MATHS[name] = (selfhost.HERE / f"packages/{name}/{name}.plexi").read_text()


# packages/pictures, with memory as big as main says, and packages/seeing
SEEING = test_seeing.PROGRAM.replace('    pictures.open("a.png")', '    pictures.open("in.jpg")\n    add part(pictures.dots, 0, pictures.wide * pictures.high * 3) to out\n    pictures.open("a.png")')


# packages/random: Philox, the same everywhere. Floats and ints in one each, that can go to a card, and doubles in another, that stay on the cores
RANDOM = {"main": """use random
layout asked { int bits, float even, float bell, int pick, int fourth }
memory { rows = 512 asked
    exact = 256 double
    bells = 256 double
    out = room for 16000 byte }
def write(int x) { count k below 4 { add as_byte(both_bits(shifted(x, -8 * k), 255)) to out } }
def write_double(double x) {                    // its 53 bits, in two ints: x is from -16 up to 16
    top = as_int(x * 67108864.0)
    write(top)
    write(as_int((x * 67108864.0 - as_double(top)) * 1073741824.0))
}
def start() {
    each rows as r at i {
        bits = random.bits(2027, i, i * 77 - 9000)
        even = random.even(-3, i, 5)
        bell = random.bell_in(1, i / 7, i, i)
        pick = random.pick(i, 4, 1, 1000)
        all = random.four(8, 1, i, 2)
        fourth = all.d
    }
    each exact as x at i { x = random.even_double(5, i, i) }
    each bells as x at i { x = random.bell_double(5, i, i) }
    in order rows as r {
        write(r.bits)
        write(as_bits(r.even))
        write(as_bits(r.bell))
        write(r.pick)
        write(r.fourth)
    }
    in order exact as x { write_double(x) }
    in order bells as x { write_double(x) }
    save out to "out" otherwise { stop "cannot save" }
}
"""}
for name in ("random", "maths"):
    RANDOM[name] = (selfhost.HERE / f"packages/{name}/{name}.plexi").read_text()

# packages/chance: luck with a seed for each row, how sure, Bayes, walks. And the filters of waves
CHANCE = {"main": """use chance
use stats
use numbers
use waves
memory { out = room for 90000 byte
    rows = room for 64 int
    xs = room for 30 float
    sound = room for 300 float
    heads = int }
def write(float x) { count k below 4 { add as_byte(both_bits(shifted(as_bits(x), -8 * k), 255)) to out } }
def range(chance_range r) {
    write(r.low)
    write(r.high)
}
def darts(int row) -> int {
    who = chance.stream(11, row)
    n = 0
    count k below 200 { when luck(who, 2 * k) * luck(who, 2 * k) + luck(who, 2 * k + 1) * luck(who, 2 * k + 1) < 1 { n = n + 1 } }
    return n
}
def likely(float p, float seen) -> float {
    r = 1 - p
    when seen > 0.5 { r = p }
    return r
}
def log_likely(float p) -> float {
    r = -1000000.0
    when p > 0 and p < 1 { r = as_float(heads) * numbers.log(p) + as_float(20 - heads) * numbers.log(1 - p) }
    return r
}
def start() {
    count i below 64 { add 0 to rows }
    each rows as r at i { r = darts(i) }
    in order rows as r { write(as_float(r) + as_float(chance.stream(r, -7))) }
    write(chance.bell_at(0.975) + chance.bell_at(0.001) + chance.t_at(0.95, 3))
    range(chance.share_between(150, 200, 0.95))
    count i below 30 { add stats.bell_luck(chance.stream(5, i), 0, 3, 1) to xs }
    range(chance.mean_between(xs, 0.9))
    chance.bootstrap(xs, 40, 7)
    in order chance.again as a { write(a) }
    range(chance.again_between(0.9))
    b = chance.beta_after(chance_beta(2, 2), 13, 7)
    range(chance.beta_between(b, 0.95))
    write(chance.beta_height(b, 0.6) + chance.beta_spread(b))
    n = chance.bell_after(chance_bell(0, 10), xs, 1)
    range(chance.bell_between(n, 0.95))
    chance.grid(0, 1, 101)
    count k below 20 {
        side = 0
        when luck(3, k) < 0.6 { side = 1 }
        heads = heads + side
        chance.grid_times(likely, as_float(side))
    }
    write(chance.grid_mean())
    range(chance.grid_between(0.9))
    chance.walk(log_likely, 0.5, 0.2, 300, 20, 4)
    in order chance.walked as w { write(w) }
    chance.walks(log_likely, 0.5, 0.2, 32, 30, 4)
    in order chance.ends as w { write(w) }
    count i below 300 { add numbers.bell(i, 9) + 0.5 * luck(i, 8) to sound }
    waves.low_pass(1000, 50, 0.7)
    waves.filter(sound)
    in order waves.filtered as y { write(y) }
    waves.band_pass(1000, 120, 3)
    waves.filter(sound)
    in order waves.filtered as y { write(y) }
    waves.high_pass(1000, 200, 0.7)
    waves.filter(sound)
    in order waves.filtered as y { write(y) }
    write(waves.gain(150, 1000))
    save out to "out" otherwise { stop "cannot save" }
}
"""}
for name in ("chance", "stats", "numbers", "waves", "space", "maths"):
    CHANCE[name] = (selfhost.HERE / f"packages/{name}/{name}.plexi").read_text()


# The MATLAB side: packages/linear, ode and lowest, and heat on a small plate. Doubles, each, and the slopes of the compiler by one of many
SOLVERS = {"main": """use linear
use ode
use lowest
use maths
memory { out = room for 90000 byte
    a = 64 double
    b = 8 double
    zeros = 64 double
    first = room for 2 double
    plate = 25 double
    next = 25 double
    strength = double }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def f(float x) { number(as_bits(x)) }
def d(double x) {
    h = as_float(x)
    m = as_float(x - as_double(h))
    f(h)
    f(m)
    f(as_float((x - as_double(h)) - as_double(m)))
}
def vdp(many double y, double t, int i) -> double {
    rate = y.1
    when i == 1 { rate = strength * (1.0 - y.0 * y.0) * y.1 - y.0 }
    return rate
}
def rosenbrock(many double x) -> double { return (1.0 - x.0) * (1.0 - x.0) + 100.0 * (x.1 - x.0 * x.0) * (x.1 - x.0 * x.0) }
def around(many double u, int i) -> double {
    total = as_double(0) - 4.0 * u.i
    when rest(i, 5) > 0 { total = total + u.(i - 1) }
    when rest(i, 5) < 4 { total = total + u.(i + 1) }
    when i >= 5 { total = total + u.(i - 5) }
    when i < 20 { total = total + u.(i + 5) }
    return total
}
def solving(many double u, int i) -> double { return u.i - 0.5 * around(u, i) }
def start() {
    each a as x at i { x = as_double(1) / as_double(i / 5 + rest(i, 5) + 1) + as_double(rest(i * 7, 3)) }
    each b as x at i { x = as_double(i) - 2.5 }
    linear.lu(a, 5)
    linear.solve(b)
    count i below 5 { d(linear.answer.i) }
    d(linear.determinant())
    linear.invert()
    count i below 25 { d(linear.inverse.i) }
    linear.qr(a, 6, 4)
    count i below 24 { d(linear.orthogonal.i) }
    linear.least(a, b, 6, 4)
    count i below 4 { d(linear.answer.i) }
    d(linear.left_over)
    each a as x at i { x = as_double(1) / as_double(i / 5 + rest(i, 5) + 1) }
    linear.cholesky(a, 5)
    count i below 25 { d(linear.lower.i) }
    linear.eigen(a, 5)
    count i below 5 { d(linear.values.i) }
    count i below 25 { d(linear.vectors.i) }
    linear.svd(a, 6, 4)
    count i below 4 { d(linear.singular.i) }
    linear.conjugate(solving, a, zeros, 25, 0.000000000001, 100)
    count i below 25 { d(linear.found.i) }
    strength = as_double(1)
    add as_double(2) to first
    add as_double(0) to first
    ode.begin(first, as_double(0))
    ode.rk4(vdp, 0.01, 50)
    d(ode.y.0)
    ode.rk45(vdp, as_double(2), 0.000001)
    d(ode.y.1)
    strength = as_double(100)
    ode.stiff(vdp, as_double(6), 0.0001)
    d(ode.y.0)
    number(ode.steps)
    first.0 = as_double(-1.2)
    first.1 = as_double(1)
    lowest.begin(first)
    lowest.lbfgs(rosenbrock, 0.000001, 100)
    d(lowest.x.0)
    number(lowest.rounds)
    lowest.begin(first)
    lowest.simplex(rosenbrock, 0.1, 0.000001, 300)
    d(lowest.x.1)
    each plate as u at i { u = maths.sin(as_double(rest(i, 5) + 1) * 0.5) * as_double(i / 5 + 1) }
    count k below 3 {
        each next as u at i { u = plate.i + 0.2 * around(plate, i) }
        each plate as u at i { u = next.i }
    }
    linear.conjugate(solving, plate, plate, 25, 0.000000000001, 100)
    count i below 25 { d(linear.found.i) }
    save out to "out" otherwise { stop "cannot save" }
}
"""}
for name in ("linear", "ode", "lowest", "maths"):
    SOLVERS[name] = (selfhost.HERE / f"packages/{name}/{name}.plexi").read_text()

# Tables to ask things of (26f): a .csv made from a seed, read into rows by the names of the fields, a loop over the fields, int(x), filter, sort, group, join and
# write. Smaller rooms, so the slow machine in plexi has room for it
FRAMES = {"main": """use table
use sorting
layout sale {
    int   day
    int   store
    int   product
    float amount
}
layout store { int store, int town, float area }
layout sold { int town, float amount }
layout mixed { int64 big, double fine, int store }
memory {
    out    = room for 200000 byte
    made   = room for 100000 byte
    sales  = room for 3000 sale, packed by field
    stores = room for 20 store
    both   = room for 3000 sold, packed by field
    order  = room for 3000 int
    mixes  = room for 10 mixed
}
def word(int n) {
    choose {
        when n == 0 { add "bread" to made }
        when n == 1 { add "Zürich" to made }
        when n == 2 { add "cake, big" to made }
        otherwise { add "tart" to made }
    }
}
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def f(float x) { number(as_bits(x)) }
def write_file(text name) {
    load made from name otherwise { stop "cannot load" }
    add part(made, 0, count(made)) to out
    clear made
}
def show(layout thing, many thing rows) {
    in order rows as one { each field of thing as w at k {
        number(k)
        f(float(one.w))
    } }
}
def start() {
    add "store,area,town", newline to made
    count s from 1 to 9 {
        add "${s},${s * 7}.5,", newline to made
        take last of made as gone { }
        word(rest(s, 4))
        add newline to made
    }
    save made to "stores.csv" otherwise { stop "cannot save" }
    clear made
    add "day;store;product;amount", newline to made
    count r below 2500 {
        who = r * 7919 + 2026
        add "${1 + as_int(luck(who, 0) * 365)};${1 + as_int(luck(who, 1) * 10)};", newline to made
        take last of made as gone { }
        word(as_int(luck(who, 2) * 4))
        add ";${as_int(luck(who, 3) * 1000)}.${as_int(luck(who, 4) * 100)}", newline to made
        when rest(r, 500) == 7 { add newline to made }
    }
    save made to "sales.csv" otherwise { stop "cannot save" }
    clear made
    table.read("sales.csv", sale, into sales)
    table.read("stores.csv", store, into stores)
    number(count(sales))
    number(count(sales where day > 300 and amount > 500))
    sorting.down(sales.amount, into order)
    count i below 50 { number(order.i) }
    sorting.up(sales.amount, into order)
    count i below 50 { number(order.i) }
    table.group_by("store", sales.store, sales.amount)
    table.write_groups("by_store.csv")
    write_file("by_store.csv")
    table.group_by("product", sales.product where day < 100, sales.amount where day < 100)
    table.write_groups("by_product.csv")
    write_file("by_product.csv")
    table.join(sales.store, stores.store)
    number(count(table.pairs))
    in order table.pairs as p { add sold(stores.(p.right).town, sales.(p.left).amount) to both }
    table.group_by("town", both.town, both.amount)
    show(table_group, table.groups)
    table.write("both.csv", sold, both)
    write_file("both.csv")
    table.write("stores_again.csv", store, stores)
    write_file("stores_again.csv")
    add "big,fine,store", newline, "3000000000,0.1,7", newline, "-5,2.25e-3,-1", newline, "12,-3.4e38,0", newline, "0,1e-30,9", newline to made
    save made to "mixed.csv" otherwise { stop "cannot save" }
    clear made
    table.read("mixed.csv", mixed, into mixes)
    in order mixes as m {
        number(as_int(m.big / 1000))
        number(int(m.fine * 1000000))
        number(m.store)
    }
    table.write("mixed_again.csv", mixed, mixes)
    write_file("mixed_again.csv")
    save out to "out" otherwise { stop "cannot save" }
}
"""}
for name in ("table", "sorting"):
    FRAMES[name] = (selfhost.HERE / f"packages/{name}/{name}.plexi").read_text()
for old, new in (("table_letters = 64000000", "table_letters = 200000"), ("table_rows    = 4000000", "table_rows    = 20000"), ("table_words   = 1000000", "table_words   = 1000"),
                 ("table_slots   = 2097152", "table_slots   = 2048"), ("table_spoken  = 16000000", "table_spoken  = 20000"), ("table_groups  = 100000", "table_groups  = 1000"),
                 ("table_keys    = 262144", "table_keys    = 4096"), ("room for 4000000 cell", "room for 1000 cell"), ("room for 1000000 int", "room for 1000 int")):
    assert old in FRAMES["table"], old
    FRAMES["table"] = FRAMES["table"].replace(old, new)

# A trial as SPSS has it: words found by their word, whatever order the file has, missing cells and codes, a left join and a crosstab
TRIAL = {"main": """use table
layout patient { int group, float bp, float age, int site }
layout place { int site, float beds }
memory {
    out    = room for 20000 byte
    made   = room for 2000 byte
    trial  = room for 100 patient, packed by field
    sites  = room for 10 place
}
def number(float x) { add "${x, 3} " to out }
def start() {
    add "age,site,group,bp", newline, "30,A,placebo,140", newline, "40,B,drug,", newline, "99,A,drug,125", newline, "NA,C,placebo,138", newline, "61,,drug,121", newline to made
    save made to "trial.csv" otherwise { stop "cannot save" }
    clear made
    add "site,beds", newline, "B,20", newline, "A,10", newline to made
    save made to "sites.csv" otherwise { stop "cannot save" }
    table.missing("age", "99")
    table.read("trial.csv", patient, into trial)
    table.read("sites.csv", place, into sites)
    number(as_float(count(trial where group == "drug")))
    number(as_float(count(trial where "placebo" != group)))
    it = table.describe(trial.bp)
    number(as_float(it.n))
    number(as_float(it.missing))
    number(it.mean)
    number(it.sd)
    number(as_float(table.count_missing(trial.age)))
    number(as_float(count(trial where table.is_missing(site))))
    table.join_left(trial.site, sites.site)
    in order table.pairs as p { number(as_float(p.right)) }
    table.cross("group", trial.group, "site", trial.site)
    in order table.crossed as c { number(as_float(c.count)) }
    number(table.cross_squares)
    table.write("back.csv", patient, trial)
    load made from "back.csv" otherwise { stop "cannot load" }
    add part(made, 0, count(made)) to out
    save out to "out" otherwise { stop "cannot save" }
}
"""}
for name in ("table", "sorting"):
    TRIAL[name] = FRAMES[name]


# Sine, e to the power and the rest, written in Plexi itself (packages/maths): the same bits in every machine. Far away sines too (Payne and Hanek)
# A conv net in small: a convolution that cuts off below 0, pooling that takes the biggest of four, a dense layer, and cross entropy through maths.exp and
# maths.log (which also have a double version). The blame of every weight, and the same from two sides: mistake with the weight a bit more, and a bit less
CONV_NET = {"main": """use maths
layout weight { float is
 float matters }
layout cell { float v }
memory {
    seen = 72 float
    name = 2 int
    conv = 64 cell
    pool = 16 cell
    logits = 6 cell
    losses = 2 float
    w1 = 20 weight
    w2 = 27 weight
    mistake = float
    out = room for 4000 byte
}
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def think() {
    each conv as me at i {
        k = i / 32
        f = rest(i / 16, 2)
        y = rest(i / 4, 4)
        x = rest(i, 4)
        b = f * 10 + 9
        total = w1.b.is
        count dy below 3 {
            count dx below 3 {
                a = k * 36 + (y + dy) * 6 + x + dx
                w = f * 10 + dy * 3 + dx
                total = total + seen.a * w1.w.is
            }
        }
        when total < 0 { total = 0 }
        v = total
    }
    each pool as me at i {
        k = i / 8
        f = rest(i / 4, 2)
        y = rest(i / 2, 2)
        x = rest(i, 2)
        a = ((k * 2 + f) * 4 + y * 2) * 4 + x * 2
        b = a + 1
        c = a + 4
        d = c + 1
        m = conv.a.v
        when conv.b.v > m { m = conv.b.v }
        when conv.c.v > m { m = conv.c.v }
        when conv.d.v > m { m = conv.d.v }
        v = m
    }
    each logits as me at i {
        k = i / 3
        c = rest(i, 3)
        b = c * 9 + 8
        total = w2.b.is
        count j below 8 {
            a = k * 8 + j
            w = c * 9 + j
            total = total + pool.a.v * w2.w.is
        }
        v = total
    }
    each losses as me at k {
        first = k * 3
        top = logits.first.v
        total = 0.0
        count c below 3 {
            a = first + c
            total = total + maths.exp(logits.a.v - top)
        }
        right = first + name.k
        me = maths.log(total) + top - logits.right.v
    }
    total = 0.0
    in order losses as it { total = total + it }
    mistake = total / 2
}
def nudge(int k, float by) {
    j = k - 20
    when k < 20 { w1.k.is = w1.k.is + by }
    when k >= 20 { w2.j.is = w2.j.is + by }
    think()
}
def start() {
    each seen as x at i { x = luck(i, 5) - 0.3 }
    name.0 = 2
    name.1 = 0
    each w1 as me at i { is = (luck(i, 16) - 0.4) * 0.8 }
    each w2 as me at i { is = (luck(i, 7) - 0.5) * 0.9 }
    w1.matters = d mistake / d w1.is after think()
    w2.matters = d mistake / d w2.is after think()
    number(as_bits(mistake))
    in order w1 as it { number(as_bits(it.matters)) }
    in order w2 as it { number(as_bits(it.matters)) }
    count k below 47 {
        nudge(k, 0.001)
        more = mistake
        nudge(k, -0.002)
        less = mistake
        nudge(k, 0.001)
        number(as_bits((more - less) / 0.002))
    }
    save out to "out" otherwise { stop "no" }
}""", "maths": (selfhost.HERE / "packages/maths/maths.plexi").read_text()}

# Three layers in a count, each layer an each that reads the one before it. The way back has to go from the last step of the count to the first
LAYERS = """constant layers = 3
constant wide = 4
layout weight {
    float is
    float matters
}
memory {
    given = wide float
    says = layers * wide float
    w = layers * wide * wide weight
    mistake = float
    out = room for 4000 byte
}
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def think() {
    each says as x at i where i < wide {
        total = 0.0
        count k below wide { total = total + given.k * w.(i * wide + k).is }
        x = total / (1 + root(total * total + 1))
    }
    count l from 1 to layers - 1 {
        each says as x at i where i >= l * wide and i < (l + 1) * wide {
            total = 0.0
            count k below wide { total = total + says.((l - 1) * wide + k) * w.(i * wide + k).is }
            x = total / (1 + root(total * total + 1))
        }
    }
    total = 0.0
    count k below wide {
        gap = says.((layers - 1) * wide + k) - 0.3
        total = total + gap * gap
    }
    mistake = total
}
def nudge(int k, float by) {
    w.k.is = w.k.is + by
    think()
}
def start() {
    each given as x at i { x = luck(i, 3) - 0.5 }
    each w as me at i { is = (luck(i, 11) - 0.5) * 1.6 }
    w.matters = d mistake / d w.is after think()
    number(as_bits(mistake))
    in order w as it { number(as_bits(it.matters)) }
    count k below layers * wide * wide {
        nudge(k, 0.001)
        more = mistake
        nudge(k, -0.002)
        less = mistake
        nudge(k, 0.001)
        number(as_bits((more - less) / 0.002))
    }
    save out to "out" otherwise { stop "no" }
}
"""

FUNCTIONS = {"main": """use maths
memory { out = room for 40000 byte }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def f(float x) { number(as_bits(x)) }
def start() {
    count i below 24 {
        x = as_float(i - 12) * 0.731 + 0.001
        far = from_bits(1065353216 + i * 50000000)
        f(sin(x))
        f(cos(x))
        f(maths.tan(x))
        f(maths.sin(far))
        f(maths.cos(-far))
        f(maths.atan(x))
        f(maths.atan2(x, 1.5 - x))
        f(maths.asin(x * 0.11))
        f(maths.acos(x * 0.11))
        f(maths.exp(x))
        f(maths.log(far))
        f(maths.log2(x * x))
        f(maths.log10(far))
        f(maths.pow(x * x, x))
        f(maths.sinh(x))
        f(maths.cosh(x))
        f(maths.tanh(x))
        f(erf(x * 0.5))
    }
    save out to "out" otherwise { stop "no" }
}
""", "maths": (selfhost.HERE / "packages/maths/maths.plexi").read_text()}
FUNCTIONS_DOUBLE = {"main": """use maths
memory { out = room for 40000 byte }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def f(float x) { number(as_bits(x)) }
def d(double x) {
    h = as_float(x)
    m = as_float(x - as_double(h))
    f(h)
    f(m)
    f(as_float((x - as_double(h)) - as_double(m)))
}
def start() {
    count i below 24 {
        y = as_double(i - 12) * 0.731 + 0.001
        far = as_double(from_bits(1065353216 + i * 50000000)) * 1234567.0
        d(sin(y))
        d(cos(y))
        d(maths.tan(y))
        d(maths.sin(far))
        d(maths.cos(-far))
        d(maths.atan(y))
        d(maths.atan2(y, 1.5 - y))
        d(maths.asin(y * 0.11))
        d(maths.acos(y * 0.11))
        d(maths.exp(y))
        d(maths.log(far))
        d(maths.log2(y * y))
        d(maths.log10(far))
        d(maths.pow(y * y, y))
        d(maths.sinh(y))
        d(maths.cosh(y))
        d(maths.tanh(y))
    }
    save out to "out" otherwise { stop "no" }
}
""", "maths": FUNCTIONS["maths"]}

GIVENS = {"main": """use moves
use sorting
// A function, a file and a layout given to a function, by name: each gift is a copy of its own
layout enemy { float hp
 int kind }
memory {
    prices = 7 float
    order = 7 int
    weak = 3 int
    seen = 3 float
    enemies = 3 enemy
    out = room for 4000 byte
}
def write(float x) { add as_bits(x) as int to out }
def bob(float q, float p) -> float { return q * q / 2 + p * p / 2 }
def stiff(float q, float p) -> float { return q * q * q * q / 4 + p * p / 2 }
def bigger(float a, float b) -> bool { return a > b }
def weaker(enemy a, enemy b) -> bool { return a.hp < b.hp }
def start() {
    each prices as x at i { x = as_float(rest(i * 5 + 5, 4)) }
    each seen as x at i { x = as_float(i) + 0.5 }
    each enemies as e at i { hp = as_float(rest(i * 2 + 1, 3)) }
    q = 1.0
    p = 0.0
    count k below 50 {
        next = moves.leap(bob, q, p, 0.1)
        q = next.x
        p = next.y
    }
    write(q)
    write(moves.leap(stiff, 1.0, 0.0, 0.1).z)
    sorting.sort(bigger, prices, into order)
    sorting.sort_rows(enemy, weaker, enemies, into weak)
    count k below 7 { write(as_float(order.k)) }
    count k below 3 { write(as_float(weak.k)) }
    write(moves.total(main) + as_float(moves.strongest(enemy, enemies)))
    save out to "out" otherwise { stop "cannot save" }
}
""", "moves": """def leap(def energy, float q, float p, float dt) -> vec3 {
    half = p - d energy(q, p) / d q * dt / 2
    there = q + d energy(q, half) / d p * dt
    pushed = half - d energy(there, half) / d q * dt / 2
    return vec3(there, pushed, energy(there, pushed))
}
def total(file world) -> float { return sum(world.seen) }
def strongest(layout thing, many thing all) -> int {
    best = 0
    count i below count(all) { when all.i.hp > all.best.hp { best = i } }
    return best
}
""", "sorting": (selfhost.HERE / "packages/sorting/sorting.plexi").read_text()}

KEEP = """// What is saved comes back the same, and what is damaged or from another program does not
layout inner { vec4 paint
    bool is_wet }
layout thing { vec3 place
    int number
    inner inside }
memory {
    few  = room for 7 thing, packed by field
    all  = 3 thing
    one  = thing
    ages = 4 float(2)
    letters = room for 90 byte
    out  = room for 4000 byte
}
def write(int n) { add n as int to out }
def show() {
    in order few as it { write(as_bits(it.place.y + it.inside.paint.w) + it.number) }
    in order all as it { write(as_bits(it.place.x) + it.number) }
    in order ages as it { write(as_bits(it)) }
    write(count(letters) * 100 + one.number)
    when one.inside.is_wet { write(77) }
}
def fill(int n) {
    clear few
    count i below n { add thing(vec3(1, as_float(i) * 0.5, luck(n, i)), i - 2, inner(vec4(1, 2, 3, luck(i, n)), i > 1)) to few }
    count i below 3 { all.i = thing(vec3(as_float(i + n), 0, 0), i * n, inner) }
    one = thing(vec3(9, 9, 9), n, inner(vec4(0, 0, 0, 1), true))
    ages.2 = as_float(n) / 3
    add "abc" to letters
}
def start() {
    fill(5)
    show()
    save few to "few" otherwise { write(1) }
    save all to "all", 7 otherwise { write(2) }
    save one to "one" otherwise { write(3) }
    save ages to "ages" otherwise { write(4) }
    fill(2)
    show()
    load few from "few" otherwise { write(5) }
    load all from "all", 7, "" otherwise { write(6) }
    load one from "one" otherwise { write(7) }
    load ages from "ages" otherwise { write(8) }
    show()
    load few from "ages" otherwise { write(9) }
    load ages from "nothing" otherwise { write(10) }
    load all from "few" otherwise { write(11) }
    show()
    save everything to "whole" otherwise { write(12) }
    size = count(out)
    fill(3)
    load everything from "whole" otherwise { write(13) }
    write(size - count(out))
    show()
    load everything from "few" otherwise { write(14) }
    save out to "out" otherwise { stop "cannot save" }
}
"""


SQUARES = """// Who is the nearest one, asked inside each. All of these have to be the same as when it looks at everyone
// Names that the compiler could use itself in what it adds
constant size  = 3
constant low   = 4
constant best  = 5
constant many  = 6
constant now   = 7
constant ring  = 8
layout fly {
    vec3 place
    int  color
    int  friend
    int  close
    int  other
}
memory {
    flies = room for 700 fly, near by place and color
    spots = 90 vec3
    whose = 90 int
    out   = room for 90000 byte
}
def write(int n) { add n as int to out }
def look() {
    each flies as me at i {
        find flies as it at k where color == 2 nearest to me.place { friend = k } otherwise { friend = -1 }
        find flies as it at k where k != i nearest to me.place within 6 { close = k } otherwise { close = -2 }
        find flies as it at k where k != i and it.color == me.color + 5 nearest to me.place * 1.5 { other = k } otherwise { other = -3 }
    }
    each whose as who at i { find flies as it at k where color != 1 nearest to spots.i within as_float(i) - 3 { who = k } otherwise { who = -1 } }
    in order flies as it { write(it.friend * 1000000 + it.close * 1000 + it.other) }
    in order whose as who { write(who) }
}
def start() {
    each spots as spot at i { spot = vec3(luck(i, 1) * 300 - 100, luck(i, 2) * 300 - 100, luck(i, 3) * 9) }
    look()
    count i below 30 { add fly(vec3(luck(i, 4) * 40, luck(i, 5) * 40, 0), rest(i, 4), 0, 0, 0) to flies }
    look()
    // On whole numbers, so many are as far
    count i below 400 { add fly(vec3(as_float(as_int(luck(i, 6) * 25)), as_float(as_int(luck(i, 7) * 90)), as_float(rest(i, 2))), rest(i, 7), 0, 0, 0) to flies }
    look()
    // One far away, so nearly all are in one square
    flies.7.place = vec3(90000, 5, 0)
    look()
    // All on a line, then all on one spot
    flies.place = vec3(flies.place.x, 3, 0)
    look()
    flies.place = vec3(1, 1, 1)
    look()
    flies.place = vec3(luck(flies.color, flies.friend) * 50, luck(flies.friend, flies.color) * 70, 2)
    flies.9.place.x = 0.0 / flies.9.place.z * 0.0
    flies.9.place.y = 1 / (flies.9.place.z - 2)
    flies.11.place.x = flies.9.place.y - flies.9.place.y
    look()
    remove flies where color == 2
    look()
    save out to "out" otherwise { stop "no" }
}
"""

EQUATIONS = """use matrix
memory {
    out = 400 float
    a   = 400 float
    all = room for 1600 byte
}
def start() {
    matrix.begin(40)
    count r below 40 {
        count c below 40 { matrix.put(r, c, luck(r, c) - 0.5) }
        matrix.wants(r, luck(r, 100) * 9)
    }
    matrix.solve()
    each a as x at i { x = luck(i, 7) }
    each out as x at i { x = matrix.times(a, 20, a, 20, i) }
    count i below 40 { out.i = matrix.answer.i }
    in order out as x {
        n = as_int(x * 100000)
        count k below 4 {
            add as_byte(rest(n, 100)) to all
            n = n / 100
        }
    }
    save all to "out" otherwise { stop "no" }
}
"""

TEXTS = """use texts
layout line {
    int from
    int long
    bool hit
}
memory {
    book  = room for 4000 byte
    said  = room for 20000 byte
    lines = room for 20 line
}
def say_int(int n) {
    texts.clear_made()
    texts.add_int(n)
    texts.add_text(" ")
    add part(texts.made, 0, count(texts.made)) to said
}
def say_made() {
    add part(texts.made, 0, count(texts.made)) to said
    add newline to said
}
def start() {
    texts.clear_made()
    texts.add_text("  Hello, w")
    texts.add_letter(246)
    texts.add_text("rld, ")
    texts.add_letter(128512)
    texts.add_letter(12288)
    texts.add_text(" 12.5e-1, -42 ")
    add part(texts.made, 0, count(texts.made)) to book
    add as_byte(255) to book
    n = count(book)
    say_int(n)
    say_int(texts.letters_in(book, 0, n))
    say_int(texts.first_bad(book, 0, n))
    say_int(texts.first_at(book, 0, n, "rld"))
    say_int(texts.last_at(book, 0, n, ", "))
    say_int(texts.times_in(book, 0, n, "l"))
    say_int(texts.trimmed_from(book, 0, n))
    say_int(texts.trimmed_long(book, 0, n - 1))
    say_int(texts.before_letter(book, 0, 24))
    say_int(texts.letter_start(book, 0, 13, n))
    count c below 40 { say_int(texts.kind_of(c * 4099 + 7)) }
    say_int(texts.upper_of(233))
    say_int(texts.lower_of(916))
    texts.split(book, 0, n, ", ")
    count k below count(texts.cuts) { say_int(texts.cuts.k.long) }
    texts.split_white(book, 0, n)
    count k below count(texts.cuts) { say_int(texts.cuts.k.from) }
    texts.clear_made()
    texts.add_upper(book, 0, n)
    say_made()
    texts.clear_made()
    texts.add_replaced(book, 0, n, "l", "LL")
    say_made()
    texts.clear_made()
    texts.add_cuts(book, "|")
    say_made()
    texts.clear_made()
    texts.add_number(0.125, 2)
    texts.add_text(" ")
    texts.add_number(-0.0000003, 9)
    texts.add_text(" ")
    texts.add_number(1000000000000000000000000000000.0, 1)
    say_made()
    at = texts.first_at(book, 0, n, "12")
    say_int(texts.int_of(book, at + 9, 3))
    say_int(as_int(texts.number_of_text(book, at, 7) * 1000))
    texts.pattern("w.rld, \\u{1f600}")
    said_ok = texts.is_rule_good()
    when said_ok { say_int(1) }
    say_int(texts.match_at(book, 0, n))
    say_int(texts.match_long(book, 9, n))
    texts.pattern("^ *[A-Z][a-z]+,")
    count k below 4 { add line(k * 3, n - k * 3, false) to lines }
    each lines as it { hit = texts.found_in(book, from, long) }
    count k below 4 { when lines.k.hit { say_int(k) } }
    texts.pattern("(a|a)*b(")
    add part(texts.rule_wrong, 0, count(texts.rule_wrong)) to said
    clear book
    add "Ça va? Ωμέγα, Жук 😀 ÿ", newline to said
    add "Ça va? Ωμέγα, Жук 😀 ÿ" to book
    n = count(book)
    say_int(texts.letters_in(book, 0, n))
    texts.pattern("[α-ωΑ-Ω]+")
    at = texts.match_at(book, 0, n)
    say_int(at)
    say_int(texts.match_long(book, at, n))
    texts.pattern("[^\\u{0}-\\u{ff}]+ [^а-я ]")
    say_int(texts.match_at(book, 0, n))
    texts.pattern("[à-ÿ]$")
    when texts.found_in(book, 0, n) { say_int(1) }
    texts.clear_made()
    texts.add_upper(book, 0, n)
    say_made()
    save said to "out" otherwise { stop "no" }
}
"""

AREAS = """use space
memory { out = room for 400 byte }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def speed(float t) -> float { return 2 * t }
def push(float t) -> float { return 1.5 }
def place_at(float t) -> float { return area(area(push(u) for u from 0 to s) for s from 0 to t) }
def start() {
    w = 1.5
    g = 9.81
    number(as_bits(area(t * t for t from 0 to 3)))
    number(as_bits(area(speed(t) for t from 0 to 4)))
    number(as_bits(area(w * t for t from 0 to 2)))
    number(as_bits(area(space.sine(t) for t from 0 to 0.5)))
    number(as_bits(area(t * t * t * t * t * t * t * t * t for t from -1 to 2)))
    number(as_bits(area(1 / (1 + t * t) for t from 0 to 1)))
    number(as_bits(place_at(2)))
    number(as_bits(d place_at(2) / dt))
    number(as_bits(d2 place_at(2) / dt2))
    number(as_bits(area(area(g * w for u from 0 to s) for s from 0 to 3)))
    save out to "out" otherwise { stop "no" }
}
"""


SUMS = """memory {
    out = room for 400 byte
    a = 2 by 3 float
    b = 3 by 2 float
    c = 2 by 2 float
    x = 3 float
    y = 2 float
    w = 3 double
}
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def cube(float v) -> float = sum(v * as_float(j) * v for j below 4)
def energy(many double q) -> double = sum(q.j * q.j * as_double(j + 1) for j below 3)
def dot(many double p, int pw, many double s, int sw, int row, int col, int inner) -> double {
    return sum(p.(row * pw + j) * s.(j * sw + col) for j below inner)
}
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
    count i below 2 { number(as_bits(y.i)) }
    count i below 2 { count k below 2 { number(as_bits(c.i.k)) } }
    number(as_bits(sum(sum(a.i.j for j) for i)))
    number(sum(i * i for i from 1 to 4))
    number(as_bits(cube(2)))
    number(as_bits(d cube(2.0) / d v))
    count k below 3 { number(as_bits(as_float(d energy(w) / d q.k))) }
    number(as_bits(as_float(dot(w, 1, w, 1, 0, 0, 3))))
    save out to "out" otherwise { stop "no" }
}
"""


CHART = """use chart
memory {
    xs = 40 float
    ys = 40 float
}
def start() {
    each xs as x at i { x = as_float(i) * 0.31 }
    each ys as y at i { y = as_float(rest(i * 7, 11)) * 300000000 + as_float(i) * 0.1 - 1 }
    chart.begin("Two & <a>", "hours", "how much")
    chart.dots("people", xs, ys)
    chart.line("others", ys, xs)
    chart.straight("what fits", 0.5, 0.35)
    chart.keep("out")
}
"""


CHART_MORE = """use chart
memory {
    table = 25 int
    tall = 7 float
    low = 7 float
}
def start() {
    each table as n at i { n = rest(i * 13, 17) * (1 + 40 * as_int(rest(i, 6) == 0)) }
    each tall as x at i { x = as_float(i) * 0.15 }
    each low as x at i { x = 0.9 - as_float(rest(i * 3, 7)) * 0.2 }
    chart.begin("Columns", "kind", "0 to 1")
    chart.columns("tall", tall)
    chart.columns("low", low)
    chart.keep("columns")
    chart.begin("What was guessed", "guessed", "was")
    chart.squares(table, 5)
    chart.keep("squares")
}
"""


LETTERS = """
table greek of byte {
    "αβγ"
}
memory { out = room for 200 byte }
def put(text words) { add words to out }
def start() {
    add "héllo wörld, 😀 ", "ça" to out
    add "é" to out
    put(" Ωμέγα")
    add " ${count(out)} ${count(greek)} ${as_int(greek.0)} ${as_int(out.1)}" to out
    save out to "out" otherwise { stop "no file, désolé" }
}
"""


SAID = """
memory {
    out  = room for 300 byte
    name = room for 10 byte
    n    = int
    y    = float
}
def start() {
    n = -42
    y = 3.14159
    add "Plexi" to name
    add "n = ${n}, y = ${y, 2}, big ${123456789}; ", part(name, 0, count(name)), "!{}" to out
    count k below 3 { add " k${k}" to out }
    add " ${y, 0} ${0 - y, 1} ${as_int(y) * 1000} ${2.675, 2} ${0.5, 0} ${-0.04, 1} ${y * 0.001, 4} ${y} ${n * n, 3}" to out
    save out to "out" otherwise { stop "no" }
}
"""


MANY_NUMBERS = """
constant high = 5
constant wide = 6
memory {
    out = room for 9000 byte
    picture = 3 by 5 by 6 float, packed by field
    soft = 3 by 5 by 6 float
    a = 4 by 3 int
    b = 3 by 5 int
    c = 4 by 5 int
    marks = 30 int
}
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def around(int k, int y, int x) -> float {
    total = picture.k.y.x
    when x > 0 { total = total + picture.k.y.(x - 1) }
    when x < wide - 1 { total = total + picture.k.y.(x + 1) }
    when y > 0 { total = total + picture.k.(y - 1).x }
    when y < high - 1 { total = total + picture.(k).(y + 1).(x) }
    return total / 5
}
def start() {
    count k below 3 { count y below high { count x below wide { picture.k.y.x = as_float(k * 7 + y * y - x) * 0.25 } } }
    each soft as s at k, y, x { s = around(k, y, x) }
    count i below 4 { count j below 3 { a.i.j = i - j * 2 } }
    count i below 3 { count j below 5 { b.i.j = i * j + 1 } }
    count i below 4 { count j below 5 {
        total = 0
        count m below 3 { total = total + a.i.m * b.m.j }
        c.i.j = total
    } }
    count i below 30 { marks.i = rest(i * 7, 30) }
    count i below 29 { number(marks.(marks.(i + 1))) }
    count k below 3 { count y below high { count x below wide { number(as_bits(soft.k.y.x)) } } }
    count i below 4 { count j below 5 { number(c.i.j) } }
    number(c.(count(a) / 3 - 1).(high - 1))
    save out to "out" otherwise { stop "no" }
}
"""

BLOCKS = """
memory {
    out = room for 9000 byte
    ws = 256 bits 4 by 32
    two = 128 bits 2 by 16
    eight = 64 bits 8 by 32
    xs = 256 bits 8 by 32
    fl = 300 float
}
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def start() {
    each ws as w at i { w = as_float(rest(i * 37, 101) - 50) * 0.013 * as_float(1 + i / 32) }
    each two as t at i { t = as_float(rest(i * 11, 7)) - 3.5 }
    each eight as e at i { e = as_float(i) * 100.0 - 3000.0 }
    total = 0.0
    count i below count(ws) { total = total + ws.i * two.(rest(i, count(two))) }
    number(as_bits(total))
    each xs as x at i { x = as_float(rest(i * 29, 61)) * 0.37 - 9.0 }
    each fl as f at i { f = as_float(rest(i * 17, 23)) * 0.11 - 1.2 }
    count s below 5 {
        whole = 0.25
        count j below 200 - s * 37 { whole = whole + xs.(s * 7 + j) * ws.(j + s * 16) }
        number(as_bits(whole))
        part_sum = 0.0
        count j below 100 { part_sum = part_sum + two.(s * 3 + j) * fl.(j * 2) }
        number(as_bits(part_sum))
        mixed = 0.0
        count j below 64 + s {
            mixed = mixed + ws.(j + s) * two.j
        }
        number(as_bits(mixed))
        none = 1.0
        count j below s - s { none = none + fl.j * eight.j }
        number(as_bits(none))
    }
    count i below count(ws) { number(as_bits(ws.i)) }
    count i below count(two) { number(as_bits(two.i)) }
    count i below count(eight) { number(as_bits(eight.(count(eight) - 1 - i))) }
    save out to "out" otherwise { stop "no" }
}
"""

DATA = """use data
memory {
    got   = 3000 int
    pics  = room for 600 byte
    seen  = 600 float
    tilted = 600 float
    words = room for 200 byte
    all   = room for 40000 byte
}
def bytes_of(int n) {
    m = n
    count k below 3 {
        add as_byte(rest(m, 256)) to all
        m = m / 256
    }
}
def start() {
    count k below 600 { add as_byte(rest(k * 7 + 3, 256)) to pics }
    learn = data.share(3000, 0, 2500, 9)
    each got as r at i { r = data.batch_row(learn, i / 100, 100, rest(i, 100)) }
    each seen as x at i { x = data.moved(pics, 1, rest(i, 300), 10, 10, 3, data.jiggle(i, 2, 2, 0), -1, data.coin(i, 2)) }
    each tilted as x at i { x = data.turned(pics, 1, rest(i, 300), 10, 10, 3, data.tilt(i, 2, 15), data.jiggle(i, 2, 2, 0), 1) }
    add "{a: 1}" to words
    add carriage_return to words
    add newline to words
    add newline to words
    add "{b: 22}" to words
    data.find_lines(words)
    in order got as r { bytes_of(r) }
    in order seen as x { bytes_of(as_int(x * 10000)) }
    in order tilted as x { bytes_of(as_int(x * 10000000)) }
    in order data.lines as it {
        bytes_of(it.from)
        bytes_of(it.long)
    }
    save all to "out" otherwise { stop "no" }
}
"""


LIGHT = {"main": """use scene
use trace
memory { out = room for 4000 byte
    dots = room for 48 vec3
    rays = room for 48 int }
def write(float x) { add as_bits(x) as int to out }
def start() {
    scene.begin(40, 3)
    count k below 48 {
        add vec3(0, 0, 0) to dots
        add 0 to rays
    }
    count pass below 2 {
        each dots as d at i { d = d + trace.path(i, 8, 6, pass, 26).light }
        each rays as r at i { r = r + trace.path(i, 8, 6, pass, 26).rays }
    }
    in order dots as d {
        write(d.x)
        write(d.y)
        write(d.z)
    }
    in order rays as r { add r as int to out }
    in order scene.nodes as n where n.low.x < n.high.x { write(n.low.x + n.high.y) }
    write(as_float(scene.leaves))
    save out to "out" otherwise { stop "cannot save" }
}
""", "scene": (selfhost.HERE / "examples/light/scene.plexi").read_text(), "trace": (selfhost.HERE / "examples/light/trace.plexi").read_text()}
for name in ("chance", "stats", "numbers", "space", "maths"):
    LIGHT[name] = (selfhost.HERE / f"packages/{name}/{name}.plexi").read_text()


# Runge-Kutta in floats, so it can go to the card: Van der Pol, planets around a sun, and heat on a plate. Memory `on gpu`
RK4_FLOATS = """layout swing { float x
 float v
 float strength
 float energy }
layout planet { vec3 q
 vec3 p }
memory { out = room for 90000 byte
    swings = 2048 swing, on gpu
    planets = 2048 planet, on gpu
    plate = 1024 float, on gpu
    next = 1024 float, on gpu }
def write(float x) { add as_bits(x) as int to out }
def orbit(vec3 q, vec3 p) -> float { return (p.x * p.x + p.y * p.y + p.z * p.z) / 2 - 1 / root(q.x * q.x + q.y * q.y + q.z * q.z) }
def around(int i) -> float {
    total = -4 * plate.i
    when rest(i, 32) > 0 { total = total + plate.(i - 1) }
    when rest(i, 32) < 31 { total = total + plate.(i + 1) }
    when i >= 32 { total = total + plate.(i - 32) }
    when i < 992 { total = total + plate.(i + 32) }
    return total
}
def start() {
    each swings as s at i {
        x = luck(i, 1) * 4 - 2
        v = luck(i, 2) - 0.5
        strength = luck(i, 3) * 3
    }
    each planets as it at i {
        q = vec3(1 + luck(i, 4) * 0.5, 0, luck(i, 5) * 0.1)
        p = vec3(0, 0.7 + luck(i, 6) * 0.3, 0)
    }
    each plate as u at i { u = luck(i, 7) * 100 }
    count k below 300 {
        each swings as s for 0.01 {
            x' = s.v
            v' = s.strength * (1 - s.x * s.x) * s.v - s.x
        }
        each planets as it for 0.02 {
            q' = d orbit(it.q, it.p) / d p
            p' = vec3(0, 0, 0) - d orbit(it.q, it.p) / d q
        }
        each next as u at i { u = plate.i + 0.2 * around(i) }
        each plate as u at i { u = next.i }
    }
    each swings as s { energy = s.x * s.x + s.v * s.v }
    in order swings as s {
        write(s.x)
        write(s.v)
        write(s.strength)
        write(s.energy)
    }
    in order planets as it {
        write(it.q.x)
        write(it.q.y)
        write(it.q.z)
        write(it.p.x)
        write(it.p.y)
        write(it.p.z)
    }
    in order plate as u { write(u) }
    save out to "out" otherwise { stop "cannot save" }
}
"""
# Where a program with memory `on gpu` is run to compare: the Python compiler's C on one core and all, in its slow machine, and on the card both ways
ON_CARD = ("Python", "C", "all cores", "Metal", "Vulkan")
WRONG_SLOPES = """use maths
memory { out = room for 400 byte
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
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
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
def start() {
    add 1.0 to ys
    add 2.0 to ys
    add 3.0 to ys
    number(as_bits(d f1(3) / d x))
    number(as_bits(d f2(3) / d x))
    number(as_bits(d f3(2) / d x))
    number(as_bits(d f5(ys) / d zs.1))
    number(as_bits(d f6(ys) / d zs.1))
    number(as_bits(d f5b(ys) / d zs.2))
    number(as_bits(d f5b(ys) / d zs.0))
    xs.0 = 3.0
    xs.1 = 0.5
    bs = d mistake / d xs after think()
    number(as_bits(bs.0))
    number(as_bits(bs.1))
    number(as_bits(d maths.sin(10000.5) / d x))
    number(as_bits(d maths.erf(0.0) / d x))
    number(as_bits(d maths.pow(1.0, 2.5) / d x))
    number(as_bits(d maths.pow(3.0, 0.0) / d y))
    number(as_bits(d maths.atan2(0.0, 2.0) / d y))
    number(as_bits(d maths.atan2(2.0, 0.0) / d x))
    used = 2
    w.0.0.is = 0.5
    w.0.1.is = 2.0
    w.1.0.is = 8.0
    w.1.1.is = 1.5
    w.matters = d mistake2 / d w.is after think2()
    count i below 4 { number(as_bits(w.(i / 2).(rest(i, 2)).matters)) }
    save out to "out" otherwise { stop "no" }
}
"""

# docs/review-selfhost.md: what Python refused and ours took, or said other words or another line. Now both say the same
REVIEWED = [
    'layout thing { int a\n    int b\n    int c\n    int d }\nmemory { out = room for 100 byte\n    things = room for 10 thing, named by a and b and c and d }\ndef start() { add 1 to out }\n',
    'layout thing { int a\n    int b\n    int c\n    int d }\nmemory { out = room for 100 byte\n    things = room for 10 thing, named by a and a }\ndef start() { add 1 to out }\n',
    'memory { out = room for 100 byte\n    tab = room for 10 int }\ndef start() { add tab to out }\n',
    'memory { out = room for 100 byte\n    vec3 = room for 10 int }\ndef start() { add 1 to out }\n',
    'constant k = 1\nconstant k = 2\nmemory { out = room for 100 byte }\ndef start() { add as_byte(k) to out }\n',
    'layout other { int a\n    int a }\nmemory { out = room for 100 byte }\ndef start() { add 1 to out }\n',
    'layout other { }\nmemory { out = room for 100 byte }\ndef start() { add 1 to out }\n',
    'memory { out = room for 100 byte }\ndef two(int a) -> int { return a * 2 }\ndef start() { two(3) }\n',
    'layout thing { int a }\nconstant things = 3\nmemory { out = room for 100 byte\n    things = room for 10 thing }\ndef start() { add 1 to out }\n',
    'constant thing = 3\nlayout thing { int a }\nmemory { out = room for 100 byte }\ndef start() { add 1 to out }\n',
    'layout thing { int a }\nmemory { out = room for 100 byte\n    thing = room for 3 int }\ndef start() { add 1 to out }\n',
    'layout a { int x } memory { out = room for 100 byte }\ndef start() { add 1 to out }\n',
    'memory { out = room for 100 byte }\ndef start() { add as_byte(other.two()) to out }\nfile other\ndef two() -> int { return 2 }\n',
    'layout thing { int a }\nlayout thing { int b\n    int c }\nmemory { out = room for 100 byte\n    things = room for 10 thing }\ndef start() { add thing(7) to things }\n',
    'constant cells = 3\nmemory { out = room for 100 byte\n    cells = room for 10 int }\ndef start() { add 7 to cells }\n',
    'memory { bytes = room for 100 byte }\nfile layout head { int long\n    int long }\ndef start() { add head(1, 12) as head to bytes }\n',
    'memory { out = room for 100 byte\n    out = room for 10 int }\ndef start() { add 1 to out }\n',
    'layout thing { int a }\nconstant thing = 3\nmemory { out = room for 100 byte }\ndef start() { add 1 to out }\n',
    'layout vec3 { int a }\nmemory { out = room for 100 byte }\ndef start() { add 1 to out }\n',
    'constant tab = 3\nmemory { out = room for 100 byte }\ndef start() { add 1 to out }\n',
    'layout t { int tab }\nmemory { out = room for 100 byte }\ndef start() { add 1 to out }\n',
    'memory { out = room for 100 byte\n    cells = room for 10 int }\nconstant cells = 3\ndef start() { add 1 to out }\n',
]


class SelfHost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.b, cls.c, _ = selfhost.chain()

    def made(self, text):
        return selfhost.compiled(self.b, text)[0]

    def test_itself(self):
        self.assertTrue(self.b.startswith("middle 1"))
        self.assertGreater(len(self.b.splitlines()), 5000)
        self.assertEqual(self.b, self.c)

    def test_same_as_python(self):
        """Random programs. Both compilers make something that does exactly the same."""
        luck, done = random.Random(8), 0
        while done < 150:
            source = program(luck)
            try:
                theirs = vm.Machine(middle.lower(understand(source)))
            except CompileError as error:
                self.fail(f"{error}\n{source}")
            text = self.made(source)
            self.assertTrue(text.startswith("middle"), text + source)
            mine, said = vm.Machine(text), []
            for machine in (theirs, mine):
                try:
                    machine.call("start")
                    for n, x in ((3, 0.5), (-40, -7.25), (0, 1e20), (123456789, 0.0)):
                        machine.call("go", n, x, abs(n) % 9)
                    said.append("")
                except vm.Wrong as error:
                    said.append(str(error))
            self.assertEqual(*said, source)
            for name in ("all", "alone", "letters", "ints", "floats", "bools", "more_things"):
                plain = lambda values: [0x7fc00000 if v & 0x7fffffff > 0x7f800000 else v for v in values]
                self.assertEqual(plain(mine.raw(name)), plain(theirs.raw(name)), (name, source))
            done += 1

    def test_contests(self):
        """Contracts and the programs that won, compiled by plexi in plexi."""
        for name, size, recipes in (("sort", 3000, [r for r in PROBLEMS["sort"].guests() if "own" in r] + [{"method": m, "cut": 16, "helpers": 1, "looks": False, "home": False, "bits": [11, 11, 10],
                                                                                "divide": "pieces"} for m in ("digits", "quick", "heap", "shell", "runs")]),
                                    ("way", 32, [r for r in PROBLEMS["way"].guests() if "own" in r] + [{"method": m, "helpers": 1, "packed": "field", "turns": 8, "gpu": False} for m in ("flood", "sweep", "wave")])):
            problem = PROBLEMS[name]
            for recipe in recipes:
                source = problem.source(recipe, size)
                self.assertEqual(list(source), ["main"])
                text = self.made(source["main"])
                self.assertTrue(text.startswith("middle"), (text[:200], recipe))
                machine = vm.Machine(text)
                for kind in range(len(problem.kinds)):
                    machine.call("fill", kind, 5)
                    machine.call(name)
                    self.assertTrue(machine.call("is_right"), (recipe, kind))

    def test_every_way(self):
        """The same random programs as C, as WebAssembly, and in the slow machine that is written in plexi. They write what they found in a file, and so does host/vm.c."""
        luck, to_c, to_wasm = random.Random(3), selfhost.c_writer(self.b), selfhost.wasm_writer(self.b)
        slow = selfhost.as_wasm(to_wasm, self.made(selfhost.part("run")))
        for at in range(25):
            source = program(luck).replace("def start()", "def ready()") + SHOW.replace("NUMBER", str(luck.randrange(-99, 99))).replace("WHICH", str(at % 12))
            text = self.made(source)                                # from 9 on there is no such row
            self.assertTrue(text.startswith("middle"), text)
            with tempfile.TemporaryDirectory() as folder:
                folder, said = Path(folder), ""
                (folder / "p.c").write_text(selfhost.as_c(to_c, text))
                (folder / "p.wasm").write_bytes(selfhost.as_wasm(to_wasm, text))
                (folder / "run.wasm").write_bytes(slow)
                (folder / "run.middle").write_text(text)
                subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-w", "-fsanitize=address", f"-I{selfhost.HERE / 'selfhost'}", str(folder / "p.c"), "-o",
                                str(folder / "p")], check=True)

                def found():
                    file = folder / "out-17.txt"
                    out = file.read_bytes() if file.exists() else b""
                    file.unlink(missing_ok=True)
                    return out

                machine = vm.Machine(text, home=folder, saves=True)
                try:
                    machine.call("start")
                except vm.Wrong as error:
                    said = f"{error}\n"
                right = found()
                self.assertEqual(bool(said), at % 12 >= 9, said)
                self.assertEqual(bool(right), not said)
                self.assertEqual(subprocess.run([folder / "p"], cwd=folder, capture_output=True, text=True).stderr, said)
                self.assertEqual(found(), right, source)
                self.assertEqual(selfhost.run_wasm(folder / "p.wasm", folder), said)
                self.assertEqual(found(), right, source)
                self.assertEqual(selfhost.run_wasm(folder / "run.wasm", folder), "")
                self.assertEqual(found(), right, source)
                report = (folder / "run.report").read_text()
                self.assertEqual(report.splitlines(True)[0] if said else "", said)
                if not said:                                        # and both slow machines count the same
                    self.assertEqual(totals(report), [machine.summary()[n] for n in ("steps", "reads", "writes")])

    def everywhere(self, source, ways=("Python", "vm.c", "C", "all cores", "wasm", "run.plexi"), arguments=(), files=None):
        """What a program saves in out: compiled by Python, and by plexi in plexi as C on one core and on all, as WebAssembly and in both slow machines.
        With memory `on gpu` also "Metal" (the Python compiler's kernels) and "Vulkan" (SPIR-V of ours, on a Mac through MoltenVK), when they are here.
        arguments: what it was started with, for load given from arguments. files: {name: bytes} that are in its folder"""
        text, to_c, to_wasm = self.made(source), selfhost.c_writer(self.b), selfhost.wasm_writer(self.b)
        self.assertTrue(text.startswith("middle"), text)
        found = {}
        ways = [way for way in ways if (way != "Metal" or needs.gpu()) and (way != "Vulkan" or KNOWS_VULKAN or needs.left_out("Vulkan: it is not here, see test_vulkan.py"))]
        for way in ways:
            with tempfile.TemporaryDirectory() as folder:
                folder, said = Path(folder), ""
                for name, data in (files or {}).items():
                    (folder / name).write_bytes(data)
                if way in ("Python", "vm.c"):
                    vm.Machine(middle.lower(understand(source)) if way == "Python" else text, home=folder, saves=True, arguments=arguments).call("start")
                elif way in ("C", "all cores"):
                    looks_for = ["-fsanitize=address,undefined"] if way == "C" else ["-DPLEXI_THREADS=1", "-fsanitize=thread"]       # two that touch the same memory
                    (folder / "p.c").write_text(selfhost.as_c(to_c, text))
                    subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-w", *looks_for, f"-I{selfhost.HERE / 'selfhost'}", str(folder / "p.c"), "-o", str(folder / "p")], check=True)
                    said = subprocess.run([folder / "p", *arguments], cwd=folder, capture_output=True, text=True).stderr
                elif way in ("Metal", "Vulkan"):                   # memory `on gpu` goes to the card: Metal from the Python compiler, SPIR-V from ours
                    (folder / "trips.c").write_text(TRIPS)
                    if way == "Metal":
                        program = play.build_plain(source, "p", folder / "built", extra=["-O2", "-DPLEXI_GPU=1", str(folder / "trips.c")])
                    else:
                        (folder / "p.c").write_text(selfhost.as_c(to_c, text))
                        (folder / "program_spirv.h").write_bytes(selfhost.written(selfhost.spirv_writer(self.b), text, "program_spirv.h"))
                        program = folder / "p"
                        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-w", "-DPLEXI_GPU_HERE", "-DPLEXI_GPU=1", f"-I{folder}", f"-I{selfhost.HERE / 'selfhost'}",
                                        f"-I{selfhost.HERE / 'host'}", str(folder / "p.c"), str(selfhost.HERE / "host/gpu_vulkan.c"), str(folder / "trips.c"), *KNOWS_VULKAN,
                                        "-lm", "-o", str(program)], check=True)
                    said = subprocess.run([program, *arguments], cwd=folder, capture_output=True, text=True, env={**os.environ, "MVK_CONFIG_LOG_LEVEL": "1"}).stderr
                    self.assertGreater(int((folder / "trips").read_text()), 0, f"{way}: nothing went to the card")
                else:
                    (folder / "p.wasm").write_bytes(selfhost.as_wasm(to_wasm, text if way == "wasm" else self.made(selfhost.part("run"))))
                    (folder / "run.middle").write_text(text)
                    said = selfhost.run_wasm(folder / "p.wasm", folder, arguments)
                self.assertEqual(said, "", way)
                found[way] = (folder / "out").read_bytes()
        self.assertEqual(len(set(found.values())), 1, {way: hashlib.sha256(out).hexdigest()[:16] for way, out in found.items()})
        return found["C"]

    LEAVES = """memory { xs = 40 int, on gpu
 ws = 1600 float
 found = 6 int
 rows = 40 int, on gpu
 sums = 40 float
 out = room for 2000 byte }
def start() {
    each xs as x at i { x = i * i }
    each ws as w at i { w = as_float(rest(i * 7, 13)) * 0.1 }
    count i below 1000 {
        when xs.i == 9 { leave }
        found.0 = found.0 + 1
    }
    count i from 1 to 5 {
        count j below 5 {
            when j == i { leave }
            found.1 = found.1 + 1
        }
        when i == 4 { leave }
    }
    repeat until found.2 > 100 {
        found.2 = found.2 + 1
        choose {
            when found.2 == 7 { leave }
            otherwise { found.3 = found.3 + 1 }
        }
    }
    in order xs as x at k where x > 0 {
        when x > 10 { leave }
        found.4 = found.4 + x
    }
    count i below 9 {
        find xs as x where x == i * i and i > 2 { leave }
        found.5 = found.5 + 1
    }
    each rows as r at i {
        n = 0
        count j below 50 {
            when j * j > i * 10 { leave }
            n = n + j
        }
        r = n
    }
    each sums as s at i {
        t = 0.0
        count j below 40 {
            when j > i { leave }
            t = t + ws.(j * 40 + i)
        }
        s = t
    }
    in order found as f { add "${f} " to out }
    in order rows as r { add "${r} " to out }
    in order sums as s { add "${as_int(s * 1000)} " to out }
    save out to "out" otherwise { stop "no" }
}
"""

    def test_leave(self):
        """leave goes out of the count, repeat or in order it stands in: the same everywhere, also on a card, and in rows that C takes eight at a time"""
        def until(i):
            return sum(j for j in range(50) if j * j <= i * 10)
        out = self.everywhere(self.LEAVES, ("Python", "vm.c", "C", "all cores", "wasm", "run.plexi", "Metal", "Vulkan"))
        numbers = [int(n) for n in out.split()]
        self.assertEqual(numbers[:46], [3, 10, 7, 6, 14, 3] + [until(i) for i in range(40)])
        for i in range(40):
            self.assertAlmostEqual(numbers[46 + i], 1000 * sum(0.1 * ((j * 40 + i) * 7 % 13) for j in range(i + 1)), delta=2)

    ANSWERS = {"main": """layout spot { int x, int y }
memory { bits = 4 int
 at_bit = int
 tens = 10 int
 row = int
 spots = 3 spot
 speed = float
 stack = room for 30 int
 out = room for 2000 byte }

// The next n bits
def take_bits(int n) changes -> int {
    expects n > 0
    promises result >= 0 and at_bit == before(at_bit) + n
    v = both_bits(shifted(bits.0, -at_bit), shifted(1, n) - 1)
    at_bit = at_bit + n
    return v
}
def next_row() changes -> int {
    row = row + 1
    return row - 1
}
def twice() changes -> int {
    a = take_bits(1)
    b = take_bits(
        2)
    return a * 10 + b
}
def moved(float by) changes -> float m/s {
    speed = speed + by
    return speed
}
def a_spot(int x) changes -> spot {
    row = 0
    return spot(x, x * 2)
}
def is_done() changes -> bool { at_bit = 0
 return at_bit == 0 }
def fill(many int all, int with) changes -> int {
    count i below count(all) { all.i = with + i }
    return count(all)
}
def last_of() changes -> int {
    n = 0
    take last of stack as one { n = one } otherwise { n = -1 }
    return n
}
def start() {
    bits.0 = 46387
    n = take_bits(3)
    add "${n} " to out
    count i below 2 { n = take_bits(2) }
    add "${n} ${at_bit} " to out
    row = 5
    tens.(row) = next_row()
    tens.row = next_row()
    m = twice()
    add "${m} ${at_bit} " to out
    v = moved(1.5)
    v = moved(2)
    add "${v} " to out
    spots.1 = a_spot(7)
    spots.2.y = take_bits(1)
    one = spot(1, 2)
    one.x = next_row()
    add "${spots.1.y} ${spots.2.y} ${one.x} " to out
    when n > 0 { ok = is_done()
        when ok { add "yes " to out } }
    k = fill(into tens, 30)
    add "${k} " to out
    k = fill(into bits, 3)
    in order tens as t { add "${t} " to out }
    in order bits as t { add "${t} " to out }
    count i below 20 { add i * i to stack }
    t = 0
    count j below 9 {
        t = t + stack.j
        m = last_of()
        t = t * 3 + m
    }
    add "${t} ${count(stack)} ${reader.far}" to out
    k = reader.skip(4)
    k = reader.skip(k)
    add " ${k} ${reader.far}" to out
    save out to "out" otherwise { stop "no" }
}
""", "reader": """memory { far = int }
def skip(int n) changes -> int {
    far = far + n
    return far * 2
}
"""}

    def test_answers(self):
        """def take_bits(int n) changes -> int, and n = take_bits(3): a function that changes memory gives something back, the same everywhere"""
        out = self.everywhere(self.ANSWERS)
        self.assertEqual(out.decode(), "3 1 7 1 10 3 14 1 0 yes 10 30 31 32 33 34 35 36 37 38 39 3 4 5 6 3404977 11 0 24 12")

    TABLES_ON_CARD = """memory {
    a = 3 by 4 float, on gpu
    b = 4 by 3 float, on gpu
    c = 3 by 3 float, on gpu
    k = 3 by 4 int, on gpu
    most = 3 int, on gpu
    w = 2 by 3 float
    x = 4 by 3 float
    mistake = float
    blames = 2 by 3 float
    out = room for 4000 byte
}
def dot(table float p, table float s, int row, int col) -> float {
    t = 0.0
    count j below columns(p) { t = t + p.row.j * s.j.col }
    return t
}
def biggest(table int p, int row) -> int {
    best = p.row.0
    count j below columns(p) { when p.row.j > best { best = p.row.j } }
    return best
}
def line_of(table float p, table float s, int row, int at) -> float { return sum(p.row.j * s.at.j for j) }
def one_of(table float s, float m, int at, int j) -> float { return m * s.at.j * as_float(columns(s)) }
def think() {
    mistake = 0
    count n below 4 { count r below 2 {
        y = one_of(x, w.r.0, n, 0) + one_of(x, w.r.1, n, 1) + one_of(x, w.r.2, n, 2) - 1.0
        mistake = mistake + y * y
    } }
}
def start() {
    each a as v at i, j { v = as_float(i * 4 + j) * 0.3 }
    each b as v at i, j { v = as_float(i - j * 2) + 0.7 }
    each k as v at i, j { v = rest(i * 5 + j * 7, 11) }
    each w as v at i, j { v = as_float(i + j) * 0.25 }
    each x as v at i, j { v = as_float(i * j) - 0.5 }
    each c as v at i, j { v = dot(a, b, i, j) }
    each most as v at i { v = biggest(k, i) }
    count i below 3 {
        count j below 3 { add "${as_bits(c.i.j)} " to out }
        add "${most.i} " to out
    }
    blames = d mistake / d w after think()
    bits = as_bits(line_of(w, x, 1, 2))
    add "${bits} " to out
    count i below 2 { count j below 3 { add "${as_bits(blames.i.j)} " to out } }
    save out to "out" otherwise { stop "no" }
}
"""

    def test_given_tables(self):
        """def dot(table double p, ...): the same everywhere, through slopes, on the card, and with names that meet"""
        self.assertEqual(self.everywhere({"main": GIVEN_TABLES, "lab": GIVEN_TABLES_LAB}, ("Python", "vm.c", "C", "all cores", "wasm")).decode(), GIVEN_TABLES_SAY)
        self.everywhere(self.TABLES_ON_CARD, ("Python", "vm.c", "C", "all cores", "wasm", "run.plexi", "Metal", "Vulkan"))
        self.assertGreater(len(selfhost.written(selfhost.spirv_writer(self.b), self.made(self.TABLES_ON_CARD), "program_spirv.h")), 1000)

    FILLED_ON_CARD = """memory {
    w = 30 by 40 float, on gpu
    v = 40 by 30 float, on gpu
    sums = 30 by 30 float, on gpu
    out = room for 20000 byte
}
def fill(table float p, float by) { each p as x at i, j { x = as_float(i * 2 - j) * by } }
def times(table float p, table float s, table float made) {
    each made as x at i, j {
        x = 0
        count k below columns(p) { x = x + p.i.k * s.k.j }
    }
}
def start() {
    fill(into w, 0.3)
    fill(into v, 0.7)
    times(w, v, into sums)
    in order sums as x { add "${as_bits(x)} " to out }
    save out to "out" otherwise { stop "no" }
}
"""

    def test_filled_tables(self):
        """lab.times(a, b, into c): the same everywhere, in a table of another file, a slope reads what was filled, and the card fills one too"""
        self.assertEqual(self.everywhere({"main": FILLED, "lab": FILLED_LAB}, ("Python", "vm.c", "C", "all cores", "wasm")).decode(), FILLED_SAY)        # run.plexi has no doubles
        out = self.everywhere(self.FILLED_ON_CARD, ("Python", "vm.c", "C", "all cores", "wasm", "run.plexi", "Metal", "Vulkan"))
        self.assertEqual(len(out.split()), 900)

    def test_what_filling_refuses(self):
        for source, message in FILLED_WRONG:
            with self.subTest(source=source):
                self.assertIn(message or "middle", self.made(source))

    MATRIX_ON_CARD = """memory {
    w = 2 by 2 float, on gpu
    xs = 64 vec3, on gpu
    out = room for 4000 byte
}
def start() {
    c = 0.8
    each xs as x at i { x = vec3(as_float(i), 1, 0) }
    w = [c, -0.6; 0.6, c]
    w = [w.1.1, w.1.0; w.0.1, w.0.0]
    each xs as x { x = vec3(w.0.0 * x.x + w.0.1 * x.y, w.1.0 * x.x + w.1.1 * x.y, 1) }
    in order xs as x { add "${as_bits(x.x)} ${as_bits(x.y)} " to out }
    save out to "out" otherwise { stop "no" }
}
"""

    def test_matrices(self):
        """A = [0, 1; -k / m, -c / m]: the same everywhere, a slope reads it, and so does the card"""
        self.assertEqual(self.everywhere({"main": MATRICES, "moon": MATRICES_MOON}, ("Python", "vm.c", "C", "all cores", "wasm")).decode(), MATRICES_SAY)        # run.plexi has no doubles
        self.everywhere(self.MATRIX_ON_CARD, ("Python", "vm.c", "C", "all cores", "wasm", "run.plexi", "Metal", "Vulkan"))

    def test_what_matrices_refuse(self):
        for source, message in MATRICES_WRONG:
            with self.subTest(source=source):
                self.assertIn(message, self.made(source))

    def test_what_tables_refuse(self):
        for source, message in GIVEN_TABLES_WRONG:
            with self.subTest(source=source):
                self.assertIn(message, self.made(source))

    HOMES = {"main": """layout spring { int n }
layout bag { physics.spring far, spring near }
table firm of physics.spring {
    1.5
    2.5
}
memory {
    b = 20 spring
    c = room for 30 physics.spring, packed by field
    t = bag
    beam = int
    out = room for 2000 byte
}
def made(physics.spring s, spring m) -> physics.spring { return physics.spring(s.k + as_float(m.n)) }
def one(layout thing) -> thing { return thing(3) }
def all_of(many physics.spring all) -> float { return sum(all.k) }
def start() {
    each b as x at i { x = spring(i * 2) }
    b.1 = spring(3)
    s = made(physics.make(1.5), b.1)
    add s to c
    add physics.spring(2) to c
    add firm.1 to c
    t = bag(s, spring(4))
    t.near = spring
    none = spring
    here = one(spring)
    there = one(physics.spring)
    each c as x at i { x = made(x, b.i) }
    k = 0
    each field of physics.spring as f at j { k = k + j + 1 }
    beam = 7
    other = physics.beam(5)
    add "${s.k * 2} ${all_of(c) * 2} ${physics.stiff(s) * 2} ${t.far.k * 2} ${t.near.n} ${none.n} ${here.n} ${there.k * 2} ${k} ${beam} ${other.wide} " to out
    tell physics physics.hit(2.5)
    physics.update()
    add "${physics.felt * 2}" to out
    save out to "out" otherwise { stop "no" }
}
""", "physics": """layout spring { float k }
layout beam { int wide }
layout hit { float hard }
memory { felt = float }
when told hit as it { felt = felt + it.hard }
def stiff(spring s) -> float { return s.k }
def make(float k) -> spring { return spring(k) }
def update() { }
"""}

    def test_layouts_of_their_file(self):
        """main has a layout spring and memory called beam, and physics layouts with those names: physics.spring as a type everywhere, the same on every way"""
        out = self.everywhere(self.HOMES)
        self.assertEqual(out.decode(), "9 32 9 9 0 0 3 6 1 7 5 5")

    def test_lanes(self):
        """Eight rows of an each at once in C: the same bits as everywhere else, and when a place is outside in the middle of eight, the same words as the slow machine"""
        out = self.everywhere(LANES.replace("FAR", "0"))
        self.assertEqual(len(out), 600)
        text = self.made(LANES.replace("FAR", "611"))               # row 4 reads ys.900, in the first eight
        c = selfhost.as_c(selfhost.c_writer(self.b), text)
        self.assertEqual(c.count("from_lanes$ + 8 <= to$"), 2)
        self.assertIn("// sure", c)                                 # known before the count begins
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "p.c").write_text(c)
            subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-w", "-fsanitize=address,undefined", f"-I{selfhost.HERE / 'selfhost'}", str(folder / "p.c"), "-o", str(folder / "p")], check=True)
            said = subprocess.run([folder / "p"], cwd=folder, capture_output=True, text=True).stderr
            with self.assertRaises(vm.Wrong) as wrong:
                vm.Machine(text, home=folder, saves=True).call("start")
        self.assertIn("ys.900 does not exist", said)
        self.assertEqual(said, f"{wrong.exception}\n")
    def test_joins(self):
        """Eaches that do not wait for each other are joined, and the same bytes come out everywhere. Every each is two here: the new rows
        are made apart, and then brought back in their own row, so those two always go in one pass"""
        out = self.everywhere(JOINS)
        self.assertEqual(len(out), 4 * (300 + 300 + 100 + 400))
        c = selfhost.as_c(selfhost.c_writer(self.b), self.made(JOINS))
        c = c[c.rindex("void f$step("):c.rindex("void f$start(")]
        calls = re.findall(r"each_row_later_\(w\$\d+, given\$, sizeof given\$, 0, n\$\w+, 1, &took\$, (\d)\); }( each_rows_now_\(\);)?|(each_row_\()", c)
        self.assertEqual("".join(way + "|" * bool(now) if way else "-" for way, now, alone in calls), "1212|12122222|")

    def test_the_way_back_through_a_convolution(self):
        """The conv net of test_language: the way back that the compiler writes, turned around by pulls, and a few steps of learning. The same bits in
        Python, vm.c, C on one core and on all, WebAssembly and run.plexi"""
        source = CONV.replace("    mistake  = float\n", "    mistake  = float\n    out      = room for 2000 byte\n") + """
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def start() {
    fill()
    count n below 3 {
        learn()
        better()
    }
    learn()
    in order w1 as me { number(as_bits(me.matters)) }
    in order bias1 as me { number(as_bits(me.matters)) }
    in order w2 as me { number(as_bits(me.matters)) }
    in order w3 as me { number(as_bits(me.matters)) }
    number(as_bits(mistake))
    save out to "out" otherwise { stop "no" }
}
"""
        self.assertIn("b_kept_rows_", self.made(source))
        out = self.everywhere(source)
        self.assertEqual(len(out), 4 * 101)
        self.assertGreater(len(set(struct.unpack("<101f", out))), 75)

    def test_maths(self):
        """waves, the poles of system (with doubles inside), stats, judge and Hamilton's slopes: the same to the last bit everywhere. run.plexi has no doubles yet"""
        self.everywhere(MATHS, ("Python", "vm.c", "C", "all cores", "wasm"))

    def test_a_conv_net(self):
        """The blame of every weight of a small conv net (max pooling, cross entropy through maths.exp and maths.log): the same bits everywhere, and the same
        as moving each weight a little and looking at the mistake"""
        out = self.everywhere(CONV_NET)
        got = struct.unpack(f"<{len(out) // 4}f", out)
        self.assertEqual(len(got), 1 + 47 + 47)
        blames, sides = got[1:48], got[48:]
        self.assertGreater(max(abs(b) for b in blames), 0.05)
        for k, (blame, side) in enumerate(zip(blames, sides)):
            self.assertAlmostEqual(blame, side, delta=2e-3 + 0.02 * abs(side), msg=k)

    def test_the_way_back_through_layers_in_a_count(self):
        """count l from 1 to layers - 1 { each says ... reads says of layer l - 1 }: every layer gets its slope, the same as moving each weight a little, in
        both compilers and to the last bit everywhere. It once went first to last, and all but the last layer got 0. count ... below too"""
        below = LAYERS.replace("count l from 1 to layers - 1 {\n", "count m below layers - 1 {\n        l = m + 1\n")
        self.assertNotEqual(below, LAYERS)
        for source in (LAYERS, below):
            with self.subTest(below=source is below):
                got = struct.unpack("<97f", self.everywhere(source))
                blames, sides = got[1:49], got[49:]
                self.assertGreater(min(abs(b) for b in blames[:16]), 1e-3)          # the first layer too
                for k, (blame, side) in enumerate(zip(blames, sides)):
                    self.assertAlmostEqual(blame, side, delta=2e-4 + 0.01 * abs(side), msg=k)

    def test_chance(self):
        """packages/chance and the filters of waves: luck for each row from a seed, how sure, Bayes and walks, the same to the last bit everywhere"""
        out = self.everywhere(CHANCE)
        self.assertGreater(len(out), 4 * (64 + 40 + 300 + 32 + 900))

    def test_random(self):
        """packages/random: Philox in ints, floats, a bell and doubles, the same to the last bit everywhere, and with the rows `on gpu` too"""
        out = self.everywhere(RANDOM, ("Python", "vm.c", "C", "all cores", "wasm"))           # run.plexi cannot make an int of a double yet
        self.assertEqual(len(out), 512 * 20 + 512 * 8)
        self.assertEqual(self.everywhere(on_card(RANDOM, "rows"), ON_CARD), out)
        floats = dict(RANDOM, main="\n".join(line for line in RANDOM["main"].splitlines() if "exact" not in line and "bells" not in line))
        self.assertEqual(self.everywhere(floats), out[:512 * 20])

    def test_a_conv_net_on_the_card(self):
        """The conv net and its blames with the layers `on gpu`: Metal (kernels of the Python compiler) and Vulkan (SPIR-V of ours) give the same bits as the cores"""
        self.assertEqual(self.everywhere(on_card(CONV_NET, "conv", "pool", "logits", "losses"), ON_CARD), self.everywhere(CONV_NET, ("C",)))

    def test_learning_on_the_card(self):
        """The conv net of test_language learns a few steps with its layers and weights `on gpu`: the same bits on the card as on the cores"""
        source = CONV.replace("    mistake  = float\n", "    mistake  = float\n    out      = room for 2000 byte\n") + """
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def start() {
    fill()
    count n below 3 {
        learn()
        better()
    }
    learn()
    in order w1 as me { number(as_bits(me.matters)) }
    in order w3 as me { number(as_bits(me.matters)) }
    number(as_bits(mistake))
    save out to "out" otherwise { stop "no" }
}
"""
        self.everywhere(on_card(source, "conv2", "outs", "w1", "w3"), ON_CARD)

    def test_chance_on_the_card(self):
        """Luck for each row from a seed, with the rows and the walkers `on gpu`: the same bits on the card"""
        self.assertEqual(self.everywhere(on_card(CHANCE, "rows", "chance.ends"), ON_CARD), self.everywhere(CHANCE, ("C",)))

    def test_maths_on_the_card(self):
        """Hamilton's slopes by Runge-Kutta and by leaps `on gpu`, with waves and the rest on the cores: the same bits on the card"""
        source = on_card(MATHS, "tried", "leapt")                # 1024 of the same planet, so the card has something to do, and the first is what is kept
        for name in ("tried", "leapt"):
            source["main"] = source["main"].replace(f"room for 1 planet", "room for 1024 planet").replace(
                f"    add planet(vec3(1, 0, 0), vec3(0, 0.8, 0)) to {name}\n", f"    count k below 1024 {{ add planet(vec3(1, 0, 0), vec3(0, 0.8, 0)) to {name} }}\n")
        self.assertEqual(self.everywhere(source, ON_CARD), self.everywhere(MATHS, ("C",)))

    def test_rk4_on_the_card(self):
        """2048 Van der Pol oscillators and 2048 planets, stepped by Runge-Kutta (each ... for) in floats, and heat on a plate: the same bits on the card"""
        out = self.everywhere(RK4_FLOATS, ON_CARD)
        self.assertEqual(len(out), 4 * (2048 * 4 + 2048 * 6 + 1024))
        self.assertEqual(len(set(struct.unpack(f"<{len(out) // 4}f", out))) > 4000, True)

    def test_solvers(self):
        """packages/linear, ode and lowest, and heat on a plate: LU, QR, Cholesky, Jacobi, the SVD, conjugate gradients, RK4, RK45, BDF2 with Newton and
        the slopes of the compiler, L-BFGS and Nelder and Mead. The same bits everywhere. run.plexi has no doubles yet"""
        out = self.everywhere(SOLVERS, ("Python", "vm.c", "C", "all cores", "wasm"))
        self.assertEqual(len(out), 12 * (5 + 1 + 25 + 24 + 4 + 1 + 25 + 5 + 25 + 4 + 25 + 3 + 2 + 25) + 4 * 2)
        three = struct.unpack("<15f", out[:60])
        x = [three[k] + three[k + 1] + three[k + 2] for k in range(0, 15, 3)]
        a = [[Fraction(1, i // 5 + i % 5 + 1) + (i * 7) % 3 for i in range(r * 5, r * 5 + 5)] for r in range(5)]
        for r in range(5):
            self.assertAlmostEqual(float(sum(a[r][c] * Fraction(x[c]) for c in range(5))), r - 2.5, delta=1e-12)

    def test_frames(self):
        """Tables to ask things of: read a .csv into rows, filter, sort, group, join and write, the same to the last bit everywhere. Numbers are read as doubles, so not run.plexi"""
        out = self.everywhere(FRAMES, ("Python", "vm.c", "C", "all cores", "wasm"))
        self.assertIn(b"store,rows,total,mean,min,max", out)
        self.assertIn("big,fine,store\n3000000000,0.1,7\n-5,0.00225,-1\n12,-3.4e38,0\n0,1e-30,9\n".encode(), out)

    def test_trial(self):
        """A word is found by its word (table.code), missing cells and codes are nan and never a number, and describe, join_left and cross. The same bits everywhere"""
        out = self.everywhere(TRIAL, ("Python", "vm.c", "C", "all cores", "wasm"))
        self.assertEqual(out.decode(), "3.000 3.000 4.000 1.000 131.000 9.416 2.000 1.000 1.000 0.000 1.000 -1.000 -1.000 1.000 1.000 0.000 1.000 0.000 1.000 2.000 "
                                       "group,bp,age,site\nplacebo,140,30,A\ndrug,,40,B\ndrug,125,,A\nplacebo,138,,C\ndrug,121,61,\n")

    def test_light(self):
        """examples/light: a tree of boxes built level by level, and paths through it with luck from a seed: the same picture to the last bit everywhere"""
        out = self.everywhere(LIGHT)
        light = struct.unpack("<144f", out[:576])
        rays = struct.unpack("<48i", out[576:768])
        self.assertGreater(min(light), 0)                       # every dot sees some light
        self.assertTrue(all(2 <= r <= 2 * 2 * 7 for r in rays))     # 2 paths of up to 7 rays, and a ray to the light after each
        self.assertEqual(struct.unpack("<f", out[-4:])[0], 16)  # 40 balls, 4 in a leaf: 16 leaves

    def test_light_on_the_card(self):
        """examples/light with its dots `on gpu`: the tree, and paths with luck from a seed, on Metal and on Vulkan, the same picture to the last bit as on the cores"""
        self.assertEqual(self.everywhere(on_card(LIGHT, "dots", "rays"), ON_CARD), self.everywhere(LIGHT, ("C",)))

    def test_functions(self):
        """sin, cos, tan, atan2, exp, log, pow, tanh, erf... in Plexi (packages/maths), with maths. in front or without: the same bits everywhere, and close to the C library"""
        out = self.everywhere(FUNCTIONS)
        got = struct.unpack(f"<{len(out) // 4}f", out)
        x = [(i - 12) * 0.731 + 0.001 for i in range(24)]
        for i in range(24):
            self.assertAlmostEqual(got[18 * i], math.sin(x[i]), delta=1e-6)
            self.assertAlmostEqual(got[18 * i + 9], math.exp(x[i]), delta=1e-6 * math.exp(x[i]))
            self.assertAlmostEqual(got[18 * i + 16], math.tanh(x[i]), delta=1e-6)
            self.assertAlmostEqual(got[18 * i + 17], math.erf(x[i] * 0.5), delta=1e-6)
        out = self.everywhere(FUNCTIONS_DOUBLE, ("Python", "vm.c", "C", "all cores", "wasm"))
        got = struct.unpack(f"<{len(out) // 4}f", out)
        three = [got[k] + got[k + 1] + got[k + 2] for k in range(0, len(got), 3)]
        y = [(i - 12) * 0.731 + 0.001 for i in range(24)]
        for i in range(24):
            self.assertLessEqual(abs(three[17 * i] - math.sin(y[i])), math.ulp(math.sin(y[i])))          # one step of the last bit, at most
            self.assertLessEqual(abs(three[17 * i + 9] - math.exp(y[i])), math.ulp(math.exp(y[i])))

    def test_doubles(self):
        """Numbers with twice the digits: the same to the last bit everywhere. run.plexi has none yet, and says so"""
        out = self.everywhere(DOUBLES, ("Python", "vm.c", "C", "all cores", "wasm"))
        self.assertEqual(int.from_bytes(out[:4], "little", signed=True), -111)
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "p.wasm").write_bytes(selfhost.as_wasm(selfhost.wasm_writer(self.b), self.made(selfhost.part("run"))))
            (Path(folder) / "run.middle").write_text(self.made(DOUBLES))
            self.assertIn("run.plexi has no doubles yet", selfhost.run_wasm(Path(folder) / "p.wasm", folder))

    def test_int64(self):
        """A whole number of 64 bits: the same to the last bit everywhere, also run.plexi, and the same as Python works it out"""
        self.assertEqual(self.everywhere(INT64), int64_answers())

    def test_int64_and_doubles(self):
        """From an int64 to a double and back: cut toward 0, and the nearest there is if it does not fit. run.plexi has no doubles yet, and says so"""
        out = self.everywhere(INT64_DOUBLES, ("Python", "vm.c", "C", "all cores", "wasm"))
        whole = [struct.unpack("<ii", out[k:k + 8]) for k in range(0, 80, 8)]
        self.assertEqual([(a + 2 ** 31) + b * 2 ** 32 for a, b in whole], [2 ** 63 - 1, -2 ** 63, 0, -2, -2, 123456789012, 3000000000, 2 ** 63 - 1, -2 ** 63, 2 ** 63 - 1])
        floats = struct.unpack("<12f", out[80:])
        self.assertEqual([floats[k] + floats[k + 1] for k in range(0, 12, 2)], [2.0 ** 63, 2.0 ** 63 - 1024, -2.0 ** 63, 9007199254740992.0, -9007199254740996.0, -2.5])
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "p.wasm").write_bytes(selfhost.as_wasm(selfhost.wasm_writer(self.b), self.made(selfhost.part("run"))))
            (Path(folder) / "run.middle").write_text(self.made(INT64_DOUBLES))
            self.assertIn("run.plexi has no doubles yet", selfhost.run_wasm(Path(folder) / "p.wasm", folder))

    def test_load_after_2_gb(self):
        """load ... after an int64: a place behind 2 GB, straight from the file. In C and the slow machine, which read only that part of it"""
        source = """memory { some = room for 8 int
                out = room for 100 byte }
            def start() {
                far = as_int64(2147483647) + 9
                load some from "big" after far otherwise { add -1 as int to out }
                add count(some) as int to out
                in order some as it { add it as int to out }
                load some from "big" after far * 2 otherwise { add -2 as int to out }
                save out to "out" otherwise { }
            }"""
        text, to_c, numbers = self.made(source), selfhost.c_writer(self.b), (-5, 7, 1 << 30, 99)
        for way in ("Python", "vm.c", "C"):
            with tempfile.TemporaryDirectory() as folder:
                folder = Path(folder)
                with (folder / "big").open("wb") as big:            # 2 GB of nothing, which takes no room on the disk
                    big.seek(2 ** 31 + 8)
                    big.write(struct.pack("<4i", *numbers))
                if way == "C":
                    (folder / "p.c").write_text(selfhost.as_c(to_c, text))
                    subprocess.run(["cc", "-std=gnu11", "-O2", "-w", f"-I{selfhost.HERE / 'selfhost'}", str(folder / "p.c"), "-o", str(folder / "p")], check=True)
                    self.assertEqual(subprocess.run([folder / "p"], cwd=folder, capture_output=True, text=True).stderr, "")
                else:
                    vm.Machine(middle.lower(understand(source)) if way == "Python" else text, home=folder, saves=True).call("start")
                self.assertEqual(struct.unpack("<6i", (folder / "out").read_bytes()), (4, *numbers, -2), way)

    def test_complex(self):
        """packages/complex: numbers with a side, and a slow Fourier transform with them. The same bits everywhere, and close to what Python finds"""
        got = struct.unpack("<35f", self.everywhere(COMPLEX))
        sound = [(i * 5) % 7 - 3 for i in range(8)]
        for k in range(8):
            wave = sum(sound[i] * cmath.exp(-2j * math.pi * k * i / 8) for i in range(8))
            self.assertAlmostEqual(complex(*got[4 * k:4 * k + 2]), wave, delta=2e-5)
            self.assertAlmostEqual(got[4 * k + 2], abs(wave), delta=2e-5)
        a, b = 1 + 2j, 3 - 4j
        self.assertAlmostEqual(complex(*got[32:34]), a * b - a / b + b.conjugate(), delta=1e-5)
        self.assertEqual(got[34], 5.0)

    def test_blocks(self):
        """weights = 256 bits 4 by 32: numbers in blocks of their own point, packed in bytes. The same bits everywhere"""
        out = self.everywhere(BLOCKS)
        self.assertEqual(len(out), 4 * (1 + 20 + 256 + 128 + 64))
        lib = "memory { w = 192 bits 4 by 32 }\ndef fill() { each w as v at i { v = as_float(rest(i * 5, 9)) - 4.0 } }\n"
        main = """memory {
    out = room for 400 byte
    xs = 128 bits 8 by 16
    sums = 40 float
}
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def start() {
    lib.fill()
    each xs as x at i { x = as_float(rest(i * 3, 11)) * 0.5 }
    each sums as r at i {
        t = 0.0
        count j below 60 { t = t + xs.(i + j) * lib.w.(j + i * 2) }
        r = t
    }
    in order sums as r { number(as_bits(r)) }
    save out to "out" otherwise { stop "no" }
}
"""
        self.assertEqual(len(self.everywhere({"main": main, "lib": lib})), 160)          # another file's table, and in an each on all cores

    def test_letters(self):
        """A text in the source with letters of UTF-8: the same bytes, whoever compiles it"""
        self.assertEqual(self.everywhere(LETTERS), "héllo wörld, 😀 çaé Ωμέγα 37 6 206 195".encode())

    def test_said(self):
        """add "n = ${n}, y = ${y, 2}" to out: the same text, whoever compiles it and wherever it runs"""
        self.assertEqual(self.everywhere(SAID), b"n = -42, y = 3.14, big 123456789; Plexi!{} k0 k1 k2 3 -3.1 3000 2.67 0 -0.0 0.0031 3 1764.000")

    def test_arguments(self):
        """load given from arguments: the words it was started with, each with a newline. The same everywhere, and none is fine too"""
        source = """
memory {
    given = room for 100 byte
    out   = room for 200 byte
}
def start() {
    load given from arguments otherwise { stop "too many" }
    lines = 0
    count k below count(given) { when given.k == newline { lines = lines + 1 } }
    add "${lines} words, ${count(given)} bytes: ", part(given, 0, count(given)) to out
    save out to "out" otherwise { stop "no" }
}
"""
        self.assertEqual(self.everywhere(source, arguments=("one", "two words", "3")), b"3 words, 16 bytes: one\ntwo words\n3\n")
        self.assertEqual(self.everywhere(source), b"0 words, 0 bytes: ")
        self.assertIn("the arguments can only be read", self.made(source.replace('save out to "out"', "save out to arguments")))

    def big(self, source, folder, *flags):
        text = self.made(source)
        self.assertTrue(text.startswith("middle"), text)
        (folder / "p.c").write_text(selfhost.as_c(selfhost.c_writer(self.b), text))
        (folder / "answer").unlink(missing_ok=True)
        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-pthread", "-w", f"-I{selfhost.HERE / 'selfhost'}", *flags, str(folder / "p.c"), "-lm", "-o", str(folder / "p")], check=True)
        return ran(folder / "p", folder)

    def test_big_memories(self):
        """More than 16 MB: the system gives it when the program starts, see python/compiler/big.c. 6 GB costs what is touched, and the answers are those of Python's compiler"""
        for number, (source, wanted) in enumerate(BIG_ANSWERS.items()):
            with self.subTest(number=number), tempfile.TemporaryDirectory() as folder:
                answer, said, used = self.big(source, Path(folder))
                self.assertEqual((answer, said), (wanted, ""))
                self.assertLess(used, 100)
                self.assertEqual(self.big(source, Path(folder), "-fsanitize=address,undefined")[:2], (wanted, ""))
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "no.c").write_text(NO_MMAP)
            answer, said, _ = self.big(BIG_ROWS, Path(folder), "-Dmmap=no_mmap", str(Path(folder) / "no.c"))
        self.assertEqual((answer, said), (None, "there is no room for far: it wants 5.96 GB, and the system does not give that\n"))
        self.assertEqual(self.made(TOO_BIG).strip(), TOO_BIG_SAID)

    def test_big_stays_small(self):
        """16 MB is still small, a byte more is big. Texts know where they begin in 32 bits, so the big memories they are in can be 2 GB together"""
        source = "memory { all = room for %d byte }\ndef start() { add 1 to all }\n"
        for many, is_big in ((16777216, False), (16777217, True)):
            self.assertEqual("BIG_(" in selfhost.as_c(selfhost.c_writer(self.b), self.made(source % many)), is_big)
        source = """memory { one = room for 1500000000 byte
            two = room for 1500000000 byte }
            def start() { add "a" to one
                add "a" to two
                when part(one, 0, 1) == part(two, 0, 1) { stop "the same" } }"""
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(self.big(source, Path(folder))[1], "there is no room for two: all big memories that this program takes texts from can be 2 GB together\n")
            self.assertEqual(self.big(source.replace("1500000000", "1000000000"), Path(folder))[1], "line 5: the same\n")
            said = []                                       # the slow machines keep what they have, and say no
            for writer in (selfhost.wasm_writer, lambda b: selfhost.compiled(b, selfhost.part("run"))[0]):
                with self.assertRaises(vm.Wrong) as wrong:
                    selfhost.written(writer(self.b), self.made(BIG_ROWS), "program.wasm")
                said.append(str(wrong.exception))
        self.assertIn("all memory together is more than 2 GB, and that is too big for WebAssembly", said[0])

    def test_big_on_card(self):
        """What a card gets to see of a big memory: where it begins, at a page. Here the card is a few lines of C that do nothing, so the cores do all of it.
        What is more than 2 GB does not go to a card at all"""
        card = """#include "gpu.h"
            #include <stdio.h>
            #include <stdlib.h>
            atomic_int gpu_trips_, gpu_journeys_;
            bool gpu_ready_(const char *code, bool waits) { return true; }
            void gpu_begin_(void) { }
            void gpu_add_(const char *code, const gpu_work_ *work) {
                gpu_trips_++;
                for (int i = 0; i < work->count; i++) if (!work->memories[i].start || (uintptr_t)work->memories[i].start % 16384 || work->memories[i].size >> 31) exit(3);
            }
            int32_t gpu_end_(void) { return 0; }
            void gpu_stop_(void) { }
            """ + TRIPS
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "card.c").write_text(card)
            (folder / "program_spirv.h").write_text("")
            answer, said, _ = self.big(BIG_ON_CARD, folder, "-DPLEXI_GPU_HERE", "-DPLEXI_GPU=1", f"-I{folder}", f"-I{selfhost.HERE / 'host'}", str(folder / "card.c"))
            self.assertEqual((answer, said), (BIG_ANSWERS[BIG_ON_CARD], ""))
            self.assertGreater(int((folder / "trips").read_text()), 0)

    def test_stop_with(self):
        """stop why: it says what is in a memory of bytes, the same words in every way"""
        source = SAID.replace("    save out", "    add \"row ${n * 2} has no end\" to why\n    stop why\n    save out").replace("    y    = float", "    y    = float\n    why  = room for 50 byte")
        text, to_c, to_wasm = self.made(source), selfhost.c_writer(self.b), selfhost.wasm_writer(self.b)
        self.assertTrue(text.startswith("middle"), text)
        found = {}
        for way in ("Python", "vm.c", "C", "wasm", "run.plexi"):
            with tempfile.TemporaryDirectory() as folder:
                folder = Path(folder)
                if way in ("Python", "vm.c"):
                    with self.assertRaises(vm.Wrong) as wrong:
                        vm.Machine(middle.lower(understand(source)) if way == "Python" else text, home=folder, saves=True).call("start")
                    found[way] = f"{wrong.exception}\n"
                elif way == "C":
                    (folder / "p.c").write_text(selfhost.as_c(to_c, text))
                    subprocess.run(["cc", "-std=gnu11", "-O2", "-w", f"-I{selfhost.HERE / 'selfhost'}", str(folder / "p.c"), "-o", str(folder / "p")], check=True)
                    found[way] = subprocess.run([folder / "p"], cwd=folder, capture_output=True, text=True).stderr
                else:
                    (folder / "p.wasm").write_bytes(selfhost.as_wasm(to_wasm, text if way == "wasm" else self.made(selfhost.part("run"))))
                    (folder / "run.middle").write_text(text)
                    found[way] = selfhost.run_wasm(folder / "p.wasm", folder)
                    if way == "run.plexi":                          # it says it in the first line of its report
                        found[way] += (folder / "run.report").read_text().splitlines(True)[0]
        self.assertEqual(found, dict.fromkeys(found, "line 17: row -84 has no end\n"))
        self.assertIn("stop says what is in a memory of bytes", self.made(source.replace("stop why", "stop n")))

    def test_tables_with_rows(self):
        """picture = 3 by 5 by 6 float, picture.k.(y + 1).x: rows of many numbers, and maths in a path. The same everywhere"""
        out = self.everywhere(MANY_NUMBERS)
        numbers = [int.from_bytes(out[k:k + 4], "little", signed=True) for k in range(0, len(out), 4)]
        a = [[i - j * 2 for j in range(3)] for i in range(4)]
        b = [[i * j + 1 for j in range(5)] for i in range(3)]
        product = [sum(a[i][m] * b[m][j] for m in range(3)) for i in range(4) for j in range(5)]
        self.assertEqual(numbers[29 + 90:29 + 90 + 20], product)
        self.assertEqual(numbers[-1], product[3 * 5 + 4])
        self.assertEqual(numbers[:3], [(((i + 1) * 7) % 30 * 7) % 30 for i in range(3)])

    def test_file_layouts(self):
        """The same bytes in and out, whoever compiles it"""
        out = self.everywhere(IN_FILES)
        self.assertTrue(out.startswith(b"PACK" + (29).to_bytes(4, "little")), out)
        self.assertEqual(out[-3:], b"yes", out)

    def test_names_and_who_is_near(self):
        self.assertGreater(len(self.everywhere(NEAR)), 200)

    def test_squares(self):
        """near by: the nearest one is found in squares, and it is the one that you find when you look at everyone"""
        self.assertGreater(len(self.everywhere(SQUARES)), 10000)

    def test_slopes_that_were_wrong(self):
        """docs/review-slopes.md: as_float of a float, a question given to a call, by one of many through in order and sum, forward and back, and maths at its
        special points. The same bits everywhere, the right numbers, and an int memory has no slope"""
        found = struct.unpack("<19f", self.everywhere({"main": WRONG_SLOPES, "maths": (selfhost.HERE / "packages/maths/maths.plexi").read_text()},
                                                        ("Python", "vm.c", "C", "all cores", "wasm")))      # run.plexi has no doubles yet, and maths has
        right = [6, 6, 2, 4, 3, 12, 0, 6, 2, math.cos(10000.5), 2 / math.sqrt(math.pi), 2.5, math.log(3), 0.5, -0.5, -1, 2, 14, 1]
        for number, (one, wanted) in enumerate(zip(found, right, strict=True)):
            self.assertAlmostEqual(one, wanted, delta=1e-4 * max(1, abs(wanted)), msg=str(number))
        self.assertIn("only a float has a slope", self.made("memory { ns = 3 int\n bs = 3 float\n mistake = float }\ndef think() { mistake = as_float(ns.0 * ns.1) }\n"
                                                             "def go() { bs = d mistake / d ns after think() }"))

    def test_areas(self):
        """area(f(t) for t from a to b), also an area of an area and slopes back through it: the same to the last bit everywhere"""
        found = self.everywhere({"main": AREAS, "space": (selfhost.HERE / "packages/space/space.plexi").read_text(), "numbers": (selfhost.HERE / "packages/numbers/numbers.plexi").read_text(), "maths": (selfhost.HERE / "packages/maths/maths.plexi").read_text()})
        self.assertEqual(len(found), 40)
        self.assertAlmostEqual(struct.unpack("<f", found[:4])[0], 9, places=4)

    def test_sums(self):
        """y.i = sum(a.i.j * x.j for j) and c.i.k = ..., a sum in a sum, and slopes through one: the same to the last bit everywhere"""
        found = self.everywhere(SUMS, ways=("Python", "vm.c", "C", "all cores", "wasm"))          # run.plexi has no doubles
        self.assertEqual(len(found), 4 * 14)
        self.assertAlmostEqual(struct.unpack("<f", found[:4])[0], 6.95, places=5)
        self.assertEqual(struct.unpack("<14f", found)[9], 24.0)                        # d cube / d v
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
                self.assertIn(says, self.made(memory + source).splitlines()[0])

    def test_a_chart(self):
        """packages/chart: a picture with many numbers in it, the same to the last letter"""
        found = self.everywhere({"main": CHART, "chart": (selfhost.HERE / "packages/chart/chart.plexi").read_text(), "numbers": (selfhost.HERE / "packages/numbers/numbers.plexi").read_text(), "maths": (selfhost.HERE / "packages/maths/maths.plexi").read_text()})
        self.assertGreater(len(found), 5000)

    def test_squares_and_columns(self):
        """packages/chart: a confusion matrix as squares, and columns side by side, the same to the last letter"""
        for keep in ("squares", "columns"):
            found = self.everywhere({"main": CHART_MORE.replace(f'chart.keep("{keep}")', 'chart.keep("out")'), "chart": (selfhost.HERE / "packages/chart/chart.plexi").read_text(),
                                     "numbers": (selfhost.HERE / "packages/numbers/numbers.plexi").read_text(), "maths": (selfhost.HERE / "packages/maths/maths.plexi").read_text()})
            self.assertTrue(found.startswith(b"<svg"))
            self.assertEqual(found.count(b"<rect class='sq'"), 25 if keep == "squares" else 0)
            self.assertEqual(found.count(b"<rect class='bar c"), 0 if keep == "squares" else 14)

    def test_data(self):
        """packages/data: the mixed order, moved and turned pictures and lines are the same everywhere"""
        found = self.everywhere({"main": DATA, "data": (selfhost.HERE / "packages/data/data.plexi").read_text(), "maths": (selfhost.HERE / "packages/maths/maths.plexi").read_text()})
        self.assertEqual(len(found), 3 * (3000 + 600 + 600 + 4))
        rows = [int.from_bytes(found[3 * k:3 * k + 3], "little") for k in range(3000)]
        self.assertEqual(sorted(rows[:2500]), sorted(set(rows[:2500])))

    TEXTS = {"main": r"""use names
constant dog = "dog"
constant pet = dog
constant saved = "out"
constant input = "in.txt"
constant magic = "PLEX"
constant deg = "25°C, \n"
layout animal { int legs, int cat }
file layout top_of_file {
    4 byte a = magic
    byte   b = names.letter
    byte   c
}
table kinds of byte {
    pet, " ",
    names.dog,
    names.mouse }
memory {
    out = room for 2000 byte
    given = room for 100 byte
    animals = 3 animal
}
def says(text what, bool loud) -> bool {
    return what == dog
}
def mixed(text mouse, int horse) {          // of this function, not the ones of names
    add mouse to out
    add "${horse}" to out
}
def start() {
    n = 7
    load given from input otherwise { stop dog }
    add part(given, 0, count(given)) to out
    top = read top_of_file from given at 0
    add as_byte(top.c) to out
    add dog to out
    add pet to out
    add deg to out
    add mouse to out
    when says(dog, true) and says(pet, true) and not says(names.dog, true) { add "yes ${n} ", dog, " ", names.dog, "${n, 2}", mouse, "!" to out }
    add letter to out
    when out.4 == letter { add letter to out }
    mixed(dog, 12)
    mixed("x", 3)
    count k below count(kinds) { add kinds.k to out }
    when part(out, 0, 4) == magic { add " starts " to out }
    each animals as a { cat = 4 }
    count i below 3 { when animals.i.cat == 4 and n == 7 { add "4" to out } }
    add names.both to out
    save out to saved otherwise { stop pet }
    when n == 8 { stop mouse }
}
""", "names": """constant dog = "DOG"
constant mouse = "mouse"
constant horse = "horse"
constant cat = "cat"
constant letter = "i"
constant both = mouse
"""}

    def test_a_constant_text(self):
        """constant dog = "dog": wherever a text in quotes can stand, from another file too, and the same everywhere. What is wrong is refused by both"""
        self.assertEqual(self.everywhere(self.TEXTS, files={"in.txt": b"PLEXi2 in the file "}).decode(),
                         "PLEXi2 in the file 2dogdog25°C, \\nmouseyes 7 dog DOG7.00mouse!iidog12x3dog DOGmouse starts 444mouse")
        for source, *others in (
                ('constant dog = "dog"\ndef start() { x = dog + 1 }',),
                 ('constant dog = "dog"\ndef start() { dog = 1 }',),
                 ('constant dog = "dog"\nconstant dog = "cat"\ndef start() { }',),
                 ('constant dog = "dog"\nmemory { dog = int }\ndef start() { }',),
                 ('constant dog = "dog"\nmemory { x = dog float }\ndef start() { }',),
                 ('constant dog = "dog"\nmemory { x = room for dog float }\ndef start() { }',),
                 ('constant dog = "dog"\nmemory { x = 3 int }\ndef start() { x.dog = 1 }',),
                 ('constant dog = "dog"\nmemory { x = room for 9 byte }\ndef start() { add "${dog}" to x }',),
                 ('constant dog = "dog"\nmemory { x = room for 9 byte }\ndef start() { add "a ${dog, 2}" to x }',),
                 ('constant dog = "a ${b}"\ndef start() { }',),
                 ('constant dog = "dog" + "cat"\ndef start() { }',),
                 ('constant dog = "dog"\nconstant x = dog * 2\ndef start() { }',),
                 ('constant x = dog\nconstant dog = "dog"\ndef start() { }',),
                 ('constant dog = "dog"\ndef start() { when dog { } }',),
                 ('constant dog = "dog"\ndef f(int a) { }\ndef start() { f(dog) }',),
                 ('constant dog = "dog"\nmemory { x = int }\ndef start() { x = dog }',),
                 ('constant dog = "dog"\ndef start() { count i below dog { } }',),
                 ('constant dog = "dog"\ndef f(int dog) { }\ndef start() { f(1) }',),
                 ('def start() { stop a }', ('b', 'constant a = "x"'), ('c', 'constant a = "y"')),
                 ('def start() { stop b.a }', ('b', 'constant c = "x"')),
                 ('memory { n = int }\ndef f(text t) { n = 1 }\ndef start() { a = 3\n f(a)\n }', ('b', 'constant a = "x"')),
                 ('memory { n = int }\ndef f(text t) { n = 1 }\ndef start() { a = 3\n n = b.a * 2\n }', ('b', 'constant a = "x"')),
                 ('constant b.a = "z"\ndef start() { stop b.a }', ('b', 'constant a = "x"')),
                 ('constant dog = "dog\ndef start() { }',)):
            files = {"main": source, **dict(others)}
            with self.subTest(source=source):
                with self.assertRaises(CompileError):
                    understand(files)
                self.assertFalse(self.made(files).startswith("middle"))

    WRITTEN = """constant half = 0.5
constant three = 3
layout pair { double a, double b }
memory { A = 2 by 2 double
    xs = 40 double
    out = room for 2000 byte }
def same(double v) -> double { return v }
def third() -> double { return 1.0 / 3 }
def which(int v) -> double { return 1 }
def which(double v) -> double { return v }
def keep(double v) {                    // its 64 bits, by three floats that are it together
    a = as_float(v)
    b = as_float(v - as_double(a))
    c = as_float(v - as_double(a) - as_double(b))
    each_byte(as_bits(a))
    each_byte(as_bits(b))
    each_byte(as_bits(c))
}
def each_byte(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def start() {
    x = as_double(3) / 7
    A = [0, 1; -2.0 / 4, half]
    keep(A.1.0)
    keep(A.1.1)
    keep(0.0 - x)
    keep(1.0 / 3)
    keep(x * (1.0 / 3))
    keep(1.0 / 3 * x)
    keep(1.0 / 3 + x - 2 * 3)
    keep(-(1.0 / 3))
    keep((1.0 + 2) * (three - 0.1) / 7)
    keep(-((1.0 / 3) / 3) / 3 - 1)
    keep(same(2000000000 * 2))
    keep(third() + as_double(half / 3))
    keep(which(0.1 * 3))
    keep(pair(0.1 + 0.2, -(2 * 3)).a)
    t = x
    t = 1e-5 / 3
    keep(t)
    each xs as one at i { one = 2.0 / 3 * as_double(i) }
    keep(xs.39)
    f = 1.0 / 3                         // a float, and it stays one
    keep(as_double(f))
    when x > 1.0 / 7 * 3.5 or x == 3.0 / 7 { keep(7) }
    save out to "out" otherwise { stop "no" }
}
"""

    def test_written_numbers_are_doubles(self):
        """1.0 / 3 where a double is wanted is worked out in doubles, the same everywhere. A float in a variable, and a / between whole numbers, never become one by themselves"""
        x, third = 3 / 7, 1 / 3
        out = self.everywhere(self.WRITTEN, ("Python", "vm.c", "C", "all cores", "wasm"))         # run.plexi has no doubles yet
        floats = struct.unpack(f"<{len(out) // 4}f", out)
        self.assertEqual([a + b + c for a, b, c in zip(floats[::3], floats[1::3], floats[2::3])],
                         [-0.5, 0.5, 0.0 - x, third, x * third, third * x, third + x - 6, -third, 3.0 * (3 - 0.1) / 7, -(third / 3) / 3 - 1, 4e9, third + 0.5 / 3, 0.1 * 3, 0.1 + 0.2, 1e-5 / 3,
                          2 / 3 * 39, struct.unpack("<f", struct.pack("<f", third))[0], 7.0])
        start = "memory { d = double\n f = float }\ndef go() {\n    x = as_double(3)\n    y = 0.5\n    "
        for line in ("d = y", "d = y / 3", "d = 1.0 / 3 * y", "d = y + 1.0 / 3", "d = x * y", "d = x + (1.0 / 3 - y)", "d = 1 / 3", "d = x * (1 / 3)", "f = x * (1.0 / 3)", "d = f", "d = as_double(1 / 3)",
                     "z = 1.0 / 3\n    d = z", "d = 12345678901234567.0 / 3"):
            with self.subTest(line=line):
                with self.assertRaises(CompileError):
                    understand(start + line + "\n}\n")
                self.assertFalse(self.made(start + line + "\n}\n").startswith("middle"))

    def test_constants_set_by_main(self):
        """constant model.size = 3 * 4 + 1: the constant of the other file, also in its memory. What is wrong is said in the same words by both"""
        model = "constant size = 12\nconstant other = 2\nmemory {\n    x = size int\n}\ndef go() { x.0 = 1 }\n"
        main = "use model\nSET\nmemory {\n    n = int\n}\ndef start() { n = model.size * 100 + count(model.x) }\n"
        for setting, right in (("constant model.size = 3 * 4 + 1", 1313), ("constant model.size = 0", None), ("constant model.size = 3 - 4", None), ("constant model.nope = 3", None),
                               ("constant nobody.size = 3", None), ("constant model.size = 70000 * 70000", None), ("constant model.size = 2147483647 + 1", None),
                               ("constant model.size = 3 * other", None), ("constant model.size 3", None), ("constant main.size = 3", None)):
            files = {"main": main.replace("SET", setting), "model": model}
            text = self.made(files)
            if right is None:
                with self.assertRaises(CompileError) as theirs:
                    understand(files)
                self.assertEqual(text.strip(), str(theirs.exception), setting)
                continue
            for machine in (vm.Machine(text), vm.Machine(middle.lower(understand(files)))):
                machine.call("start")
                self.assertEqual(machine.raw("n"), [right], setting)
        files = {"main": main.replace("SET", ""), "model": "constant other.size = 3\n" + model}
        with self.assertRaises(CompileError) as theirs:
            understand(files)
        self.assertEqual(self.made(files).strip(), str(theirs.exception))
        self.assertIn("only main can set a constant of another file", str(theirs.exception))

    def test_pictures_and_seeing(self):
        """packages/pictures with memory as big as main says, a JPEG and two PNGs, and packages/seeing: gray, blur, Sobel, a histogram, Lucas-Kanade
        and resize. The same bytes everywhere, and the same as test_seeing finds with the compiler in Python"""
        a, b = test_seeing.pictures(random.Random(7))
        files = {"in.jpg": (test_seeing.HERE / "colors_420.jpg").read_bytes(), "a.png": test_seeing.as_png(a), "b.png": test_seeing.as_png(b)}
        found = self.everywhere({"main": SEEING, "pictures": (selfhost.HERE / "packages/pictures/pictures.plexi").read_text(),
                                 "seeing": (selfhost.HERE / "packages/seeing/seeing.plexi").read_text()}, files=files)
        n, jpeg = test_seeing.WIDE * test_seeing.HIGH, 37 * 23 * 3
        self.assertEqual(len(found), jpeg + 4 * (7 * n + 256 + 37 * 29))
        self.assertEqual(hashlib.sha256(found[:jpeg]).hexdigest(), json.loads((test_seeing.HERE / "pillow.json").read_text())["colors_420.jpg"][2])
        gray = test_seeing.gray_of(b)
        self.assertEqual(list(struct.unpack(f"<{n}i", found[jpeg:jpeg + 4 * n])), gray)
        self.assertEqual(list(struct.unpack(f"<{n}i", found[jpeg + 4 * n:jpeg + 8 * n])), test_seeing.blur(gray))

    def test_seeing_on_the_card(self):
        """packages/seeing has its pictures `on gpu`: blur, Sobel, the histogram, Lucas-Kanade and resize on Metal and on Vulkan, the same bytes as on the cores"""
        a, b = test_seeing.pictures(random.Random(7))
        files = {"in.jpg": (test_seeing.HERE / "colors_420.jpg").read_bytes(), "a.png": test_seeing.as_png(a), "b.png": test_seeing.as_png(b)}
        self.everywhere({"main": SEEING, "pictures": (selfhost.HERE / "packages/pictures/pictures.plexi").read_text(),
                         "seeing": (selfhost.HERE / "packages/seeing/seeing.plexi").read_text()}, ("C", "all cores", "Metal", "Vulkan"), files=files)

    def test_texts(self):
        """packages/texts: UTF-8, kinds of letters, cutting, numbers and a pattern, the same to the last letter everywhere. Numbers are read with doubles, which run.plexi has not yet"""
        found = self.everywhere({"main": TEXTS, "texts": (selfhost.HERE / "packages/texts/texts.plexi").read_text()}, ("Python", "vm.c", "C", "all cores", "wasm"))
        self.assertIn("( has no )".encode(), found)
        self.assertIn("  HELLO, WÖRLD".encode(), found)
        self.assertIn("Ça va? Ωμέγα, Жук 😀 ÿ\n".encode(), found)
        self.assertIn("21 8 4 20 1 ÇA VA? ΩΜΈΓΑ, ЖУК 😀 Ÿ\n".encode(), found)

    def test_equations(self):
        """packages/matrix: 40 equations at once. On all cores nobody may touch what somebody else is changing"""
        self.assertEqual(len(self.everywhere({"main": EQUATIONS, "matrix": (selfhost.HERE / "packages/matrix/matrix.plexi").read_text()})), 1600)

    def test_who_touches_whom(self):
        self.assertGreater(len(self.everywhere(TOUCH)), 5200)

    def test_things_that_meet(self):
        """Nearest first, when two things meet, one name for more functions, a dot before a function, and memory that ends"""
        self.assertGreater(len(self.everywhere(MEET)), 400)

    def test_stories(self):
        self.assertGreater(len(self.everywhere(STORIES)), 400)

    def test_functions_that_take_memory(self):
        self.assertEqual(len(self.everywhere(MANY)), 44)

    def test_given_by_name(self):
        """A function, a file and a layout given to a function: the same everywhere"""
        out = self.everywhere(GIVENS)
        found = struct.unpack("<13f", out)
        self.assertEqual(found[2:], (2.0, 6.0, 1.0, 5.0, 0.0, 4.0, 3.0, 1.0, 0.0, 2.0, 6.5))
        self.assertAlmostEqual(found[0], math.cos(5.0), delta=0.01)        # 50 leaps of 0.1 on a spring: cos(5)

    def test_raft(self):
        """Five machines and a network that loses, doubles and holds back: the same run, to the last parcel, whoever compiles it and wherever it runs"""
        out = self.everywhere(raft_program())
        told = struct.unpack("<6i", out)
        self.assertEqual(told[1], -1)                       # Raft as it should be: nothing wrong
        self.assertEqual(told[3], 100029)                   # a voter that says yes twice: two leaders in one term, at step 29
        self.assertEqual(told[5], 301112)                   # figure 8: a committed value changed, at step 1112

    def test_names_of_their_own(self):
        """Every file has its own names, a package may change a package it uses, and a function fills memory when the call says into"""
        out = self.everywhere(OWN)
        self.assertEqual(struct.unpack("<4f", out), (291.0, 21.5, 11.0, 18.0))

    def test_save_and_load_anything(self):
        """The same as the C of Python, and each can load what the other saved"""
        text, found = self.made(KEEP), {}
        self.assertTrue(text.startswith("middle"), text)
        main = '#include "t.h"\nint main(void) { t_start(); return 0; }\n'
        for way in ("Python", "vm.c", "C", "wasm"):
            with tempfile.TemporaryDirectory() as folder:
                folder = Path(folder)
                if way == "vm.c":
                    vm.Machine(text, home=folder, saves=True).call("start")
                elif way == "wasm":
                    (folder / "p.wasm").write_bytes(selfhost.as_wasm(selfhost.wasm_writer(self.b), text))
                    self.assertNotIn("Exception", selfhost.run_wasm(folder / "p.wasm", folder))      # it does say that one file is not there
                else:
                    parts = {"t.c": selfhost.as_c(selfhost.c_writer(self.b), text)}
                    if way == "Python":
                        parts = dict(zip(("t.h", "t.c"), compile_text(KEEP, "t"))) | {"main.c": main}
                    for name, inside in parts.items():
                        (folder / name).write_text(inside)
                    subprocess.run(["cc", "-std=gnu11", "-O1", "-fwrapv", "-ffp-contract=off", "-w", "-pthread", "-fsanitize=address,undefined", f"-I{selfhost.HERE / 'selfhost'}",
                                    *[str(folder / n) for n in parts if n.endswith(".c")], "-o", str(folder / "p")], check=True)
                    subprocess.run([folder / "p"], cwd=folder, check=True, capture_output=True)
                found[way] = [(folder / name).read_bytes() for name in ("out", "few", "all7", "one", "ages")]
        for way, files in found.items():
            self.assertEqual(files, found["Python"], way)

    def test_load_after(self):
        """Numbers as they are in a file, from any byte on: as many as there are, or as fit"""
        out = self.everywhere("""memory { raw = room for 1000 byte
                some = room for 10 int
                few = 3 int
                parts = room for 9 float
                letters = room for 4 byte
                out = room for 1000 byte }
            def say(int n) { add n as int to out }
            def start() {
                add "abc" to raw
                count k below 6 { add k * 1000000 - 7 as int to raw }
                add 2.5 as float to raw
                add "z" to raw
                save raw to "raw" otherwise { say(-100) }
                skip = 1
                load some from "ra", "w" after skip + 2 otherwise { say(-101) }
                say(count(some))
                in order some as it { say(it) }
                load few from "raw" after 7 otherwise { say(-102) }
                in order few as it { say(it) }
                load parts from "raw" after 27 otherwise { say(-103) }
                say(count(parts))
                when parts.0 == 2.5 { say(25) }
                load letters from "raw" after 0 otherwise { say(-104) }
                add part(letters, 0, count(letters)) to out
                load letters from "raw" after 32 otherwise { say(-105) }
                say(count(letters))
                load some from "raw" after 33 otherwise { say(33) }
                load some from "raw" after 0 - 1 otherwise { say(35) }
                say(count(some))
                save out to "out" otherwise { }
            }""")
        numbers = lambda *all: b"".join(n.to_bytes(4, "little", signed=True) for n in all)
        self.assertEqual(out, numbers(7, *[k * 1000000 - 7 for k in range(6)], 0x40200000, -7 + 1000000, -7 + 2000000, -7 + 3000000, 1, 25) + b"abc\xf9" + numbers(0, 33, 35, 7))

    def test_a_path_with_spaces(self):
        """taken.c.name . from, a field of a field of a variable with a space before a dot, also in a part inside add ... to: the same everywhere"""
        out = self.everywhere("""layout span {
    int from
    int long
}
layout card {
    span name
    int kind
}
layout hold {
    card c
    int n
}
memory {
    names = room for 100 byte
    out = room for 100 byte
    held = room for 4 hold
}
def start() {
    add "hello world" to names
    add hold(card(span(6, 5), 1), 2) to held
    taken = held.0
    add part(names, taken.c.name.from, taken.c.name.long) to out
    add "-", part(names, taken.c.name . from, taken . c . name . long), "!" to out
    in order held as t { add part(names, t.c.name . from, t.c . name.long), " ${t.c.name . long}" to out }
    save out to "out" otherwise { }
}""")
        self.assertEqual(out, b"world-world!world 5")

    def test_each_field_count_of_its_name(self):
        """count(f.name) in each field is how many letters the name has, as count of a text is: not a memory called store. The same everywhere"""
        out = self.everywhere("""layout sale { int store, float price
    double fine }
memory { out = room for 100 byte }
def start() {
    each field of sale as f at k {
        add f.name to out
        add as_byte(48 + count(f.name)) to out
    }
    save out to "out" otherwise { }
}""")
        self.assertEqual(out, b"store5price5fine4")

    def test_each_field(self):
        """each field of a layout, in a loop in a loop and given, and int(x): the same everywhere. A loop that is written wrong: both compilers say the same"""
        out = self.everywhere("""layout sale { int store, float price
    double fine }
layout two { int a, int b }
memory { out = room for 1000 byte
    rows = room for 4 sale }
def number(int n) { count k below 4 { add as_byte(both_bits(shifted(n, -8 * k), 255)) to out } }
def fill(layout thing, many thing all) {
    one = thing
    each field of thing as f at k { one.f = f.kind(as_double(k) + 0.75) }
    add one to all
}
def start() {
    fill(sale, into rows)
    one = rows.0
    each field of sale as f at k {
        number(as_bits(float(one.f)))
        add f.name to out
        each field of two as g at j { number(k * 10 + j) }
    }
    number(int(2.9) + int(int64(3)) + int(byte(65)))
    save out to "out" otherwise { }
}""", ("Python", "vm.c", "C", "all cores", "wasm"))
        self.assertIn(b"store", out)
        self.assertIn(b"fine", out)
        for source, words in (("layout a { int x }\ndef start() { each field of b as f { } }", "line 2: there is no layout called 'b', so it has no fields to go through"),
                              ("layout a { int x }\ndef start() { each field of a as f k { } }", "line 2: write each field of a layout like this: each field of sale as f at k { ... }")):
            with self.subTest(source=source):
                self.assertTrue(self.made(source).startswith(words), self.made(source)[:200])
                with self.assertRaises(CompileError) as caught:
                    understand(source)
                self.assertTrue(str(caught.exception).startswith(words), str(caught.exception))

    def test_load_meanwhile(self):
        """load ... after ... meanwhile: the next piece comes into the other half while the program works on this one. Everywhere the same as reading it after,
        also with an int64 after, a piece that is not whole, one that is not there, and one in a function that is called in between"""
        source = """memory { raw = room for 1000 byte
                piece = room for 10 int
                small = room for 7 byte
                total = room for 10 int
                out = room for 1000 byte }
            def say(int n) { add n as int to out }
            def other(int from) {                       // a file of its own while the other one comes in
                load small from "raw" after from meanwhile { say(count(small)) } otherwise { say(-7) }
                in order small as b { say(as_int(b)) }
            }
            def start() {
                count k below 37 { add k * 1000 - 7 as int to raw }
                save raw to "raw" otherwise { say(-100) }
                load piece from "raw" after 0 otherwise { say(-1) }
                at = 1
                repeat until at > 4 {
                    load piece from "r", "aw" after as_int64(at) * 40 meanwhile {
                        say(count(piece))
                        each total as t at i where i < count(piece) { t = t + piece.i }
                        in order piece as p { say(p) }
                        other(at * 3)
                        at = at + 1
                    } otherwise { say(-2) }
                }
                load piece from "raw" after 100000 meanwhile { say(count(piece)) } otherwise { say(-3) }
                say(count(piece))
                in order total as t { say(t) }
                save out to "out" otherwise { }
            }"""
        out = self.everywhere(source.replace("total = room for 10 int", "total = 10 int"))
        numbers = struct.unpack(f"<{len(out) // 4}i", out)
        self.assertEqual(numbers[:11], (10, *[k * 1000 - 7 for k in range(10)]))
        self.assertIn(-3, numbers)
        self.assertEqual(numbers[-10:], tuple(sum((p * 10 + k) * 1000 - 7 for p in range(4) if p * 10 + k < 37) for k in range(10)))

    def test_file_layouts_that_are_wrong(self):
        for line, words in (("h = read nobody from out at 0", "there is no file layout with"), ("add h as nobody to out", "there is no file layout with")):
            with self.subTest(line=line):
                source = IN_FILES.replace("    h = read head from out at 0\n", f"    {line}\n")
                number = source[:source.index(line)].count("\n") + 1
                self.assertTrue(self.made(source).startswith(f"line {number}: {words}"), self.made(source)[:200])
                with self.assertRaises(CompileError) as caught:
                    understand(source)
                self.assertTrue(str(caught.exception).startswith(f"line {number}: {words}"), str(caught.exception))

    def test_files_that_are_cut_off(self):
        """What comes from outside is looked at, always. Both compilers say the same"""
        for old, new, words in (("h = read head from out at 0", "h = read head from out at count(out) - 11", "there is no whole head here: the bytes end before it does"),
                                ("h = read head from out at 0", "h = read head from out at -1", "there is no whole head here"),
                                ("h = read head from out at 0", "h = read head from out at 4", "head: magic should be PACK"),
                                ("add head(0, 29, 2.5) as head to out", "add \"PACK\" to out\n    add 30 as int to out\n    add 1 as int to out", "head: version should be 29"),
                                ("for count(out) - begin as it", "for 7 as it", "this is not a whole number of pair: one is 4 byte"),
                                ("add 7 as ushort to out", "add 65536 as ushort to out", "ushort: it does not fit in 2 byte"),
                                ("120, 255, -7)", "120, 256, -7)", "small: e does not fit in 1 byte")):
            with self.subTest(new=new):
                self.assertEqual(IN_FILES.count(old), 1)
                source = IN_FILES.replace(old, new)
                for text in (middle.lower(understand(source)), self.made(source)):
                    with tempfile.TemporaryDirectory() as folder, self.assertRaises(Exception) as caught:
                        vm.Machine(text, home=folder, saves=True).call("start")
                    self.assertIn(words, str(caught.exception))

    def test_tables(self):
        self.assertIn(b"#.#\n\xc8..#", self.everywhere(TABLES))

    def test_part_by_number(self):
        """v.k of a vec3: in all ways the same, and the same words if there is no such part. That was only in Python once, and nobody knew."""
        source = "memory { out = room for 100 byte\n sum = float }\ndef start() {\n v = vec3(3, 5, 9)\n count k below MANY { sum = sum + v.k * as_float(k + 1) }\n" \
                 " when sum == 10000000040.0 - 10000000000.0 - 0 { add 7 to out }\n add as_byte(as_int(sum)) to out\n save out to \"out\" otherwise { stop \"no\" }\n}\n"
        self.assertEqual(self.everywhere(source.replace("MANY", "3"))[-1], 40)
        text = self.made(source.replace("MANY", "4"))
        words = "line 5: a vec3 has no part 3, the last one is 2"
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "p.c").write_text(selfhost.as_c(selfhost.c_writer(self.b), text))
            subprocess.run(["cc", "-std=gnu11", "-w", f"-I{selfhost.HERE / 'selfhost'}", str(folder / "p.c"), "-lm", "-o", str(folder / "p")], check=True)
            self.assertEqual(subprocess.run([folder / "p"], cwd=folder, capture_output=True, text=True).stderr.strip(), words)
            (folder / "p.wasm").write_bytes(selfhost.as_wasm(selfhost.wasm_writer(self.b), text))
            self.assertEqual(selfhost.run_wasm(folder / "p.wasm", folder).strip(), words)

    def test_take_last(self):
        """A row that waits, and the last one goes first."""
        out = self.everywhere(LAST)
        self.assertTrue(out.startswith(b"empty BA01"), out)

    def test_each_number(self):
        """each for what has no fields"""
        self.assertIn(b"AACDEFGHHJKL", self.everywhere(PLAIN))

    def test_spill(self):
        """Everybody at once, into the same places"""
        self.assertEqual(len(self.everywhere(SPILL)), (50 * 2 + 7 + 300 + 1) * 4)

    def test_nested(self):
        """vec3 and layouts in layouts are only numbers next to each other"""
        self.assertEqual(len(self.everywhere(NEST)), 5 * 37 + 2 * 12 + 3 * 12)

    def test_rows(self):
        """find, remove, sum, a field of all rows at once, and fields without anything in front behind where"""
        self.assertGreater(len(self.everywhere(ROWS)), 1000)

    def test_matrices(self):
        """mat4, with everything in packages/space. A promise is about what came in, also if the function changed it"""
        files = {"main": MATS, "space": (selfhost.HERE / "packages/space/space.plexi").read_text()}
        self.assertGreater(len(self.everywhere(files)), 400)
        for old, new in (("clamped(8, 5, vec3(1, 1, 1))", "clamped(8, 5, vec3(-7, 1, 1))"), ("promises result >= low", "promises result > low + 1")):
            text = self.made(files | {"main": MATS.replace(old, new)})
            with self.assertRaises(vm.Wrong) as mine:
                vm.Machine(text).call("start")
            with self.assertRaises(vm.Wrong) as theirs:
                vm.Machine(middle.lower(understand(files | {"main": MATS.replace(old, new)}))).call("start")
            words = [str(one.exception).split(": ", 1)[1].replace(" ", "") for one in (theirs, mine)]        # Python also says from where it was asked, and what the numbers were
            self.assertTrue(words[0].startswith(words[1]), words)

    def test_together(self):
        """Everybody sees the others as they were, and messages come in the same order"""
        self.assertGreater(len(self.everywhere(TALKING)), 1000)
        for file, code in (("main", "def more() { tell ball hit(1, 2) }"), ("main", "when told hit as it { }"), ("main", "def more() { tell nobody hit(1, 2) }"), ("main", "def more() { together { ball.start() } }"),
                           ("main", "def more() { together { ball.update()\n ball.update() } }"), ("ball", "def more() { together { walls.update() } }"), ("ball", "def more() { tell ball slow(1) }"),
                           ("ball", "def more() -> int { tell walls hit(1, 2)\n return 1 }"), ("ball", "when ball announces bounce as it { }"), ("ball", "when told nothing as it { }"), ("ball", "when nobody announces hit as it { }"),
                           ("ball", "when told hit as it { save balls to \"a\" otherwise { } }"), ("ball", "def more() { each balls { tell walls hit(1, 0.5) } }")):
            files = TALKING | {file: TALKING[file] + code + "\n"}
            with self.assertRaises(CompileError, msg=code) as theirs:
                understand(files)
            said, where = self.made(files), f"line {theirs.exception.line}: "
            self.assertTrue(said.startswith(where if file == "main" else f"{file}.plexi, " + where), (code, said[:200], str(theirs.exception)))

    def test_files(self):
        """Names belong to their file, and what goes wrong says which file."""
        self.assertEqual(self.everywhere(FILES), b"0000000 0000043 0000005 0000009 0000119 0000005 0000005 0000118 ")
        text = self.made(FILES | {"orcs": FILES["orcs"].replace("return a * width", "return a / (size - size)")})
        to_c, to_wasm = selfhost.c_writer(self.b), selfhost.wasm_writer(self.b)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "p.c").write_text(selfhost.as_c(to_c, text))
            subprocess.run(["cc", "-std=gnu11", "-w", f"-I{selfhost.HERE / 'selfhost'}", str(folder / "p.c"), "-o", str(folder / "p")], check=True)
            said = [subprocess.run([folder / "p"], cwd=folder, capture_output=True, text=True).stderr]
            (folder / "run.middle").write_text(text)
            for one in (text, self.made(selfhost.part("run"))):
                (folder / "p.wasm").write_bytes(selfhost.as_wasm(to_wasm, one))
                said.append(selfhost.run_wasm(folder / "p.wasm", folder))
            said[-1] = (folder / "run.report").read_text().splitlines()[0]          # the slow machine says it in its report
            with self.assertRaises(vm.Wrong) as wrong:
                vm.Machine(text, home=folder).call("start")
            said.append(str(wrong.exception))
        line = 1 + FILES["orcs"][:FILES["orcs"].index("return a * width")].count("\n")
        self.assertEqual({one.strip() for one in said}, {f"orcs.plexi, line {line}: this divides by 0"})
        for main, orcs in (("orcs.kegs.0.x = 1", ""), ("orcs.nothing()", ""), ("x = orcs.nothing", ""), ("", "main.update_all()"), ("", "main.kegs.0.x = 2"), ("", "x = main.nothing"), ("", "clear main.out")):
            files = FILES | {"main": FILES["main"] + f"def more() {{\n    {main}\n}}\n", "orcs": FILES["orcs"] + f"def more() {{\n    {orcs}\n}}\n"}
            with self.assertRaises(CompileError, msg=main + orcs) as theirs:
                understand(files)
            where = f"line {theirs.exception.line}: "
            self.assertTrue(self.made(files).startswith(where if main else "orcs.plexi, " + where), (self.made(files), where))

    def test_numbers(self):
        """A number in the source is the float that is closest to it, exactly, and not nearly."""
        luck, to_wasm = random.Random(5), selfhost.wasm_writer(self.b)
        words = ["0.1", "0.3", "16777217.0", "16777219.0", "0.000001", "3.14159265358979", "123456.789", "0.5", "1.0", "0.0", "2147483647.0", "0.99999997", "0.99999999", "0.000000000000000000000000001"]
        words += [f"{luck.randrange(10 ** luck.randrange(1, 9))}.{luck.randrange(10 ** 9):09}" for _ in range(300)]
        source = f"memory {{ all = {len(words)} int\n out = room for 9000 byte }}\n" + "def start() {\n" + "".join(f"    x = {w}\n    all.{i} = as_bits(x)\n" for i, w in enumerate(words)) + """
    each_number()
    save out to "out" otherwise { stop "no" }
}
def each_number() {
    in order all as one { count k below 4 {
        add as_byte(rest(one, 256)) to out
        one = one / 256 } }
}
"""
        text = self.made(source.replace("in order all as one { count", "in order all as it { one = it\n count"))
        self.assertTrue(text.startswith("middle"), text)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "p.wasm").write_bytes(selfhost.as_wasm(to_wasm, text))
            self.assertEqual(selfhost.run_wasm(folder / "p.wasm", folder), "")
            self.assertEqual((folder / "out").read_bytes(), b"".join(vm.bits(w).to_bytes(4, "little") for w in words))

    def test_powers_of_ten(self):
        """1e-5 is the number written out, in both compilers, with a unit or without: the same bits in the slow machine and in WebAssembly.
        1e3k, 1e and 1e+ are refused by both, with the same words at the same line"""
        words = ["1e-5", "2.5e3", "1.5915494309189534e-05", "6.674e-11", "1E-30", "3.4e38", "0.0e5", "12.5e-1", "1.5E+2", "7e0", "00.5e1", "2.5e3 m", "1.5e-3 km", "1e-5 s"]
        source = (f"memory {{ all = {len(words)} int\n out = room for 9000 byte\n wide = 2 double }}\n" + "def start() {\n" +
                  "".join(f"    x{i} = {w}\n    all.{i} = as_bits(x{i})\n" for i, w in enumerate(words)) + "    wide.0 = 6.674e-11\n    wide.1 = 2.5e-3\n" + """
    in order all as it { one = it
        count k below 4 {
            add as_byte(rest(one, 256)) to out
            one = one / 256 } }
    save out to "out" otherwise { stop "no" }
}
""")
        text = self.made(source)
        self.assertTrue(text.startswith("middle"), text)
        theirs, mine = vm.Machine(middle.lower(understand(source)), saves=False), vm.Machine(text, saves=False)
        for machine in (theirs, mine):
            machine.call("start")
        plain = [w.split()[0] for w in words]
        wanted = [struct.unpack("<I", struct.pack("<f", float(Fraction(w.split()[0]) * {"km": 1000}.get(w.split()[-1], 1))))[0] for w in words]
        self.assertEqual(mine.raw("all"), theirs.raw("all"))
        self.assertEqual([v & 0xffffffff for v in mine.raw("all")], wanted, plain)
        self.assertEqual(mine.raw("wide"), theirs.raw("wide"))
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "p.wasm").write_bytes(selfhost.as_wasm(selfhost.wasm_writer(self.b), text))
            self.assertEqual(selfhost.run_wasm(folder / "p.wasm", folder), "")
            self.assertEqual((folder / "out").read_bytes(), b"".join(w.to_bytes(4, "little") for w in wanted))
        good = "memory { out = room for 9 byte }\ndef start() {\n    x = 1.0\n"
        for code in ("x = 1e3k", "x = 2.5e-3u", "x = 1e3m", "x = 1e", "x = 1e+ 2", "x = 2.5E- 1", "x = 1e100", "x = 1e-100", "x = 1ex", "x = 1each", "x = 1e5 s + 1e"):
            source = good + "    " + code + "\n}\n"
            with self.subTest(code=code), self.assertRaises(CompileError) as no:
                understand(source)
            self.assertEqual(self.made(source).strip(), str(no.exception).splitlines()[0], code)

    def test_a_field_has_its_unit(self):
        """it.place of a cart that is given is in m in both compilers, and so is carts.0.place, a field in each, a field of a field, and a cart in a variable.
        The same words at the same line, and N/s where there is a force per second"""
        from compiler import read_files
        with tempfile.TemporaryDirectory() as folder:
            name = Path(folder) / "main.plexi"
            name.write_text(PUSH)
            files = read_files(name)
            with self.assertRaises(CompileError) as no:
                understand(files)
            self.assertEqual(self.made(files).strip(), str(no.exception).splitlines()[0])
        for code in FIELDS_WRONG:
            source = CARTS + code + "\ndef start() { }\n"
            with self.subTest(code=code), self.assertRaises(CompileError) as no:
                understand(source)
            self.assertEqual(self.made(source).strip(), str(no.exception).splitlines()[0], code)
        self.assertTrue(self.made(CARTS + FIELDS_RIGHT + "def start() { }\n").startswith("middle"))

    def test_circle(self):
        """The slow machine in plexi runs the compiler in plexi, and that makes itself. No Python, and nothing made for this processor."""
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run(["/bin/sh", str(selfhost.HERE / "selfhost/from_wasm.sh"), folder], capture_output=True, text=True)
            self.assertIn("compiled it again, and it is the same.", done.stdout, done.stderr)
            self.assertEqual((Path(folder) / "plexi.middle").read_text(), self.b)
            # Without the slow machine in between it is the same as well, and the program that writes WebAssembly can write itself
            (Path(folder) / "program.middle").unlink()
            seed = selfhost.HERE / "selfhost/seed"
            self.assertEqual(selfhost.run_wasm(seed / "plexi.wasm", folder), "")
            self.assertEqual((Path(folder) / "program.middle").read_text(), self.b)
            shutil.copy(seed / "to_wasm.middle", Path(folder) / "program.middle")
            self.assertEqual(selfhost.run_wasm(seed / "to_wasm.wasm", folder), "")
            self.assertEqual((Path(folder) / "program.wasm").read_bytes(), (seed / "to_wasm.wasm").read_bytes())

    def test_same_caches(self):
        """The compiler compiles itself in both slow machines, and they see the same memory come from the same place."""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "program.plexi").write_text(selfhost.source())
            (folder / "run.middle").write_text(self.b)
            self.assertEqual(selfhost.run_wasm(selfhost.HERE / "selfhost/seed/run.wasm", folder), "")
            machine = vm.Machine(self.b, home=folder)
            machine.call("start")
            s = machine.summary()
            self.assertEqual(totals((folder / "run.report").read_text(), 5), [s["steps"], s["reads"], s["writes"], s["near"] + s["near_puts"], s["far"] + s["far_puts"]])

    def test_without_python(self):
        """The seed is what the source makes, and with it a C compiler is enough."""
        for name, text in selfhost.seed().items():
            self.assertEqual(text, (selfhost.HERE / "selfhost/seed" / name).read_bytes(), "./plexi selfhost seed")
        done = subprocess.run(["/bin/sh", str(selfhost.HERE / "selfhost/build.sh")], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin"})
        self.assertIn("it is the same.\nThe seed is up to date.", done.stdout, done.stderr)

    def test_examples_alone(self):
        """Real examples, built by selfhost/build.sh alone: their packages, the C of those (page, raylib), and the host of a game come along.
        What they say and the files they write are the same as with the Python compiler. Times are left out"""
        import play
        from compiler import read_files
        plain, games = ("lab", "odds", "bayes", "filters", "raft", "survey", "lqr"), ("cellar", "crates")
        if not shutil.which("sdl2-config"):
            games = ("cellar",)
            needs.left_out("crates: SDL is not here")
        without_times = lambda text: re.sub(r"\s*[\d.]+ ms\b", "", text)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for name in plain + games:
                for who in ("ours", "python"):
                    shutil.copytree(selfhost.HERE / "examples" / name, folder / who / name)
            pairs = [str(word) for name in plain + games for word in (folder / "ours" / name, folder / "ours" / f"{name}.program")]
            done = subprocess.run(["/bin/sh", str(selfhost.HERE / "selfhost/build.sh"), *pairs], capture_output=True, text=True, env={**os.environ, "PLEXI_SILENT": "1"})
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            for name in plain + games:
                home, theirs_home = folder / "ours" / name, folder / "python" / name
                frames = ["300"] if name in games else []
                if name in games:
                    theirs = play.build(read_files(theirs_home), name, folder / "built", at=theirs_home, is_silent=True)
                else:
                    theirs = play.build_plain(read_files(theirs_home), name, folder / "built", theirs_home)
                said = subprocess.run([folder / "ours" / f"{name}.program", *frames], cwd=home, capture_output=True, text=True, stdin=subprocess.DEVNULL)
                they_said = subprocess.run([theirs, *frames], cwd=theirs_home, capture_output=True, text=True, stdin=subprocess.DEVNULL)
                self.assertEqual((said.returncode, without_times(said.stdout)), (they_said.returncode, without_times(they_said.stdout)), name)
                self.assertGreater(len(said.stdout), 20, name)
                made = {p.relative_to(home): p.read_bytes() for p in home.rglob("*") if p.is_file()}
                they_made = {p.relative_to(theirs_home): p.read_bytes() for p in theirs_home.rglob("*") if p.is_file()}
                self.assertEqual(sorted(made), sorted(they_made), name)
                for file in made:
                    self.assertEqual(made[file], they_made[file], f"{name}/{file}")

    def test_says_no(self):
        """What is wrong is never compiled quietly, and Python says no at the same line."""
        good = "layout p { int far\n int n }\nmemory { map = 9 p\n t = int\n r = room for 3 int }\ndef f(int a) -> int { return a }\n"
        elsewhere = 0
        for line, code in ((6, "def g() { x = f(1, 2) }"), (6, "def g() { x = nothing }"), (6, "def g() { x = f(0.5) }"), (6, "def g() -> int { t = 1\n return 1 }"),
                           (6, "def g() { h() }\ndef h() { g() }"), (6, "def g() -> int { return g() }"), (6, "def g() { map.3.nope = 1 }"), (6, "def g() { when 1 { } }"),
                           (7, "def g() -> int {\n t = 5\n return 1 }"), (6, "def g() { add 0.5 to r }"), (6, "def g() { add 1 to map }"), (6, "def g() { add 1 to t }"), (6, "def g() { t = 1 + true }"),
                           (6, "def g() { x = (1 + 2 }"), (6, "def g() { t = 1 +* 2 }"), (6, "def g() { map = 3 }"), (6, "def f(int b) -> int { return b }"), (6, "def g() { each map as me { t = 1 } }"),
                           (6, "def g() -> int { x = 1 }"), (6, "hello"), (6, "def g() { stop 3 }"), (6, "def g() {"), (6, "def g() { t = \"a\" }"), (6, "def g() { $ }"), (7, "def g() { when true { z = 1 }\n t = z }"), (6, "def g() { when = 1 }"), (6, "layout q { int memory }"), (6, "constant c = bit(32)"), (6, "def g() { spill 1 into map }"), (6, "def g() { spill 0.5 into t }"), (6, "def g() -> int { spill 1 into t\n return 1 }"),
                           (6, "def g() { each map as m { spill 1 into map.0.n } }"), (6, "def g() { take last of map as m { } }"), (6, "def g() { remove t where true }"), (6, "def g() { clear t }"), (6, "def g() { remove r }"), (6, "def g() { find map as m where n { } }"), (6, "def g() { t = sum(3) }"), (6, "def g() { t = sum(map.0.n) }"),
                           (6, "def g() -> int { map.n = map.far\n return 1 }"), (6, "def g() { map.n = 1 where far }"), (6, "def g() { n = 1\n find map as m where n == 1 { } }"), (6, "def g() { find map as m { m = 3 } }"), (6, "def g() -> int { take last of r as m { }\n return 1 }"),
                           (6, "table e of int { 1 }\ndef g() { e.0 = 2 }"), (6, "table e of p { 1, 2, 3 }"), (6, "table e of p { 1 }"), (6, "table e of int { 0.5 }"), (6, "table e of byte { 256 }"),
                           (7, "constant a = 3\ntable e of int { a = 1 }"), (6, "table e of int { t }"), (6, "table e of p { 1, 2 }\ndef g() { each e { n = 1 } }"), (6, "table map of int { 1 }"), (6, "def g() { t = 1 with 0.5 }"), (6, "def g() { when true has 1 { } }"),
                           (6, "memory { s = room for 3 byte }\ndef g() { add quote with 256 to s }")):
            text = self.made(good + code + "\n")
            self.assertRegex(text, r"^line \d+: [\w']", code)
            with self.assertRaises(CompileError, msg=code) as theirs:
                understand(good + code + "\n")
            if int(text.split(":")[0][5:]) != theirs.exception.line:
                elsewhere += 1
        self.assertLessEqual(elsewhere, 1)          # of two functions that call each other, both can be the wrong one

    def test_says_the_same_no(self):
        """The smallest programs of docs/review-selfhost.md: both refuse them, with the same words at the same line"""
        for source in REVIEWED:
            with self.subTest(source=source), self.assertRaises(CompileError) as theirs:
                understand(source)
            self.assertEqual(self.made(source).strip(), str(theirs.exception).splitlines()[0], source)

    def test_other_languages(self):
        """if, for, ++, a[i], &&, sqrt, null and the others: both say what Plexi writes instead, in the same words at the same line.
        And an unknown name, a type, a missing return and a function that calls itself are said with their names, as Python does"""
        for source, said in habit_sources():
            if "    xs.append(3)" in source:
                continue            # a function behind a dot as a line of its own is not built here yet
            with self.subTest(source=source):
                self.assertEqual(self.made(source).strip(), said)

    def test_whole_division_said(self):
        """as_float(3 / 4) is 0: both refuse it, and x * n of a float and an int, with the same words at the same line. In a variable first it is fine"""
        good = "memory { out = room for 9 byte }\ndef g(int hits, int tries, float x, int64 w) {\n"
        for code in ("f = as_float(3 / 4)", "f = as_float(hits / tries)", "f = as_float((hits / tries)) * x", "d = as_double(hits / tries)", "d = as_double(w / 2)",
                     "f = x * hits", "f = hits < x", "f = x == (hits / 2)", "d = as_double(1) + hits"):
            source = good + "    " + code + "\n}\n"
            with self.subTest(code=code), self.assertRaises(CompileError) as theirs:
                understand(source)
            self.assertEqual(self.made(source).strip(), str(theirs.exception).splitlines()[0], code)
        for code in ("row = hits / tries\n    f = as_float(row)", "f = as_float(hits) / as_float(tries)", "f = as_float(rest(hits, tries))", "f = as_float(hits / tries * 2)"):
            self.assertTrue(self.made(good + "    " + code + "\n}\n").startswith("middle"), code)

    def test_big_numbers_said(self):
        """${p, 2} of a big float, and the lowest int: the digits are made in an int64, so all of them are there, everywhere"""
        source = ('memory { out = room for 200 byte }\ndef start() {\n    p = 1000000000000.0\n    q = -2147483648.0\n    n = 0 - 2147483647 - 1\n'
                  '    add "${p, 2} ${q, 0} ${p} ${n} ${2.675, 2} ${0.5, 0} ${-0.04, 1} ${3.14159, 3}|" to out\n    save out to "out" otherwise { }\n}\n')
        self.assertIn(b"999999995904.00 -2147483648 2147483647 -2147483648 2.67 0 -0.0 3.142|", self.everywhere(source))

    def test_damaged(self):
        """Take words out of its own source, or put others in. It always comes to an end, with an answer or with a no, and never stops halfway."""
        luck, words = random.Random(2), selfhost.source().split(" ")
        for _ in range(60):
            broken = list(words)
            for _ in range(luck.choice([1, 1, 3])):
                at = luck.randrange(len(broken))
                broken[at] = luck.choice(["", "{", "}", "(", ")", "def", "=", broken[at] + " " + broken[at], luck.choice(words), "when", "."])
            text = self.made(" ".join(broken))
            self.assertRegex(text, r"^(middle 1|(\w+\.plexi, )?line \d+: [\w'])")


if __name__ == "__main__":
    unittest.main()
