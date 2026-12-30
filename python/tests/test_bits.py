"""./plexi test bits     memory of bits. `on = 8000 bit` has to do exactly the same as `8000 bool`, so every program here runs twice: once with each

What is behind it does 32 at once where it can, and one after the other where it can't. So there are programs here that a dice wrote, with everything next to each other:
rows that begin at the beginning of an int and rows that don't, limits, questions, counting."""
import random
import unittest

import vm
from compiler import CompileError, middle, understand

MANY = 192


class Dice:
    """Writes a program. The same seed is the same program"""
    def __init__(self, seed):
        self.dice = random.Random(seed)
        self.row = self.dice.choice((32, 64, 96, 24, 48))           # 24 and 48 do not begin at the beginning of an int
        self.names, self.number = [], 0

    def one(self, *these):
        return self.dice.choice(these)

    def new(self, begin):
        self.number += 1
        return f"{begin}{self.number}"

    def ints(self, i):
        """Lines with places in memory. All of them stay below MANY"""
        lines, places = [f"r = {i} / row", f"e = rest({i}, row)"], [i]
        for _ in range(self.dice.randint(0, 3)):
            name = self.new("k")
            lines.append(f"{name} = " + self.one("side.r * row + e", f"r * row + e", f"rest(r + 1, {MANY} / row) * row + e", f"rest({i} + 32, {MANY})", f"rest({i} + 7, {MANY})", f"{MANY} - 1 - {i}",
                                                 f"rest({i} * 5, {MANY})", "r * row", "side.r", f"{i} / 32 * 32 + rest({i}, 32)", f"r * row + rest(e + side.r, row)"))
            places.append(name)
        return lines, places

    def bool(self, places, more=(), deep=0):
        pick = self.dice.random()
        if deep > 2 or pick < 0.35:
            return f"{self.one('a', 'b', 'c')}.{self.one(*places)}"
        if pick < 0.45 and more:
            return self.one(*more)
        if pick < 0.55:
            return self.one("side.r > 1", "r == 2", "e > 3", "r * row + e != 40", "(a.i != b.i)", "(b.i == c.i)", "17 <= e", "true", "e < 20", "(side.r has bit(1))", "side.r != r")
        if pick < 0.65:
            return "not " + (self.one(*more) if more else f"a.{places[0]}")
        if pick < 0.75:
            return f"mixed({self.bool(places, more, 3)}, {self.bool(places, more, 3)}, side.r)"
        return f"({self.bool(places, more, deep + 1)} {self.one('and', 'or')} {self.bool(places, more, deep + 1)})"

    def each(self):
        name = self.one("a", "b", "c")
        lines, places = self.ints("i")
        more = ["x"]
        for _ in range(self.dice.randint(0, 2)):
            new = self.new("y")
            lines.append(f"{new} = {self.bool(places, more)}")
            more.append(new)
        for _ in range(self.dice.randint(1, 3)):
            line = f"{self.one(*more)} = {self.bool(places, more)}"
            lines.append(line if self.dice.random() < 0.6 else f"when {self.bool(places, more)} {{ {line} }}")
        where = self.one("", "", " where i >= low", " where i < high", " where i >= low and i < high", " where i > low and i <= side.2 * 30", " where rest(i, 3) == 1", " where i < 40 or i > high", " where not (i == low)")
        return f"each {name} as x at i{where} {{\n" + "\n".join(lines) + "\n}"

    def count(self):
        lines, places = self.ints("i")
        for _ in range(self.dice.randint(1, 2)):
            lines.append(f"when {self.bool(places)} {{ m = m {self.one('+', '-')} {self.one('1', '1', 'side.r', '3')} }}")
        if self.dice.random() < 0.2:
            lines.append(f"when {self.bool(places)} {{ m = m * 2 }}")
        return f"m = n.0\ncount i below {self.one(MANY, MANY, 64, 77)} {{\n" + "\n".join(lines) + "\n}\nn.0 = m"

    def program(self, kind):
        body = []
        for _ in range(self.dice.randint(3, 7)):
            body += [f"low = {self.dice.randint(-5, 150)}", f"high = low + {self.dice.randint(-3, 150)}"] if not body or self.dice.random() < 0.3 else []
            body.append(self.one(self.each, self.each, self.count)())
        body += ["a.5 = b.7 or not a.high_one", "when c.low_one { n.0 = n.0 + 1 }"]
        body = "\n".join(body).replace("high_one", "9").replace("low_one", "70")
        shows = "\n".join(f"count i below {MANY} {{ when {m}.i {{ h = h * 31 + i }}\n h = h * 3 }}" for m in "abc")
        return f"""constant row = {self.row}
memory {{ a = {MANY} {kind}
b = {MANY} {kind}
c = {MANY} {kind}
odd = 77 {kind}
side = 9 int
n = 1 int }}
def mixed(bool p, bool q, int how) -> bool {{
both = p and q
none = not p and not q
return (how has bit(0)) and both or p and (how has bit(1)) or how > 1 and none }}
def go() {{
each a as x at i {{ x = luck(i, 1) > 0.5 }}
each b as x at i {{ x = luck(i, 2) > 0.3 }}
each c as x at i {{ x = rest(i, 7) < 3 }}
each odd as x at i {{ x = a.i != b.i }}
each side as x at i {{ x = rest(i * 3 + 1, {MANY} / row) }}
{body}
n.0 = n.0 + count(odd) * 1000
}}
def seen() -> int {{
h = n.0
{shows}
count i below 77 {{ when odd.i {{ h = h * 5 + i }} }}
return h }}
"""


def answer(source, slow=None):
    machine = vm.Machine(middle.lower(understand(source, slow)), home="/dev/null")
    machine.call("go")
    return machine.call("seen")


class Bits(unittest.TestCase):
    def same(self, source):
        slow = []
        self.assertEqual(answer(source, slow), answer(source.replace(" bit\n", " bool\n")), source)
        return slow

    def test_programs_of_a_dice(self):
        quick, slow = 0, 0
        for seed in range(150):
            source = Dice(seed).program("bit")
            with self.subTest(seed):
                lines = self.same(source)
                each = [k for k, line in enumerate(source.split("\n"), 1) if line.startswith(("each a ", "each b ", "each c ", "each odd "))]
                late = {line for _, line, _ in lines}
                slow += sum(k in late for k in each)
                quick += sum(k not in late for k in each)
        self.assertGreater(quick, 200)                      # or this checks only the slow way
        self.assertGreater(slow, 50)

    def test_32_at_once(self):
        """What has to go 32 at once, because somebody counts on it"""
        slow = self.same("""memory { a = 320 bit
b = 320 bit
t = 10 int
n = 1 int }
def go() {
each t as x at i { x = i * 7 }
each a as x at i { x = i / 32 == 3 or rest(i / 32, 2) == 1 }
each b as x at i where i >= 5 and i < 200 {
    g = i / 64
    e = rest(i, 64)
    k = rest(g + 1, 5) * 64 + e
    x = a.k and (t.g has bit(1)) or not a.i
}
m = 0
count g below 5 { count e below 64 {
    k = g * 64 + e
    when a.k and b.k { m = m + 1 }
} }
n.0 = m }
def seen() -> int { return n.0 }
""")
        self.assertEqual(slow, [])

    def test_more_files(self):
        """One file asks for the bits of another one, and for its functions"""
        def files(kind):
            return {"main": f"""memory {{ here = 100 {kind}
}}
def go() {{
    chip.fill()
    each here as x at i {{ x = chip.other(chip.on.i, i / 32) }}
}}
def seen() -> int {{
    h = 0
    count i below 100 {{ when here.i {{ h = h * 7 + i }}
        when chip.on.i {{ h = h + i * i }} }}
    return h
}}
""", "chip": f"""contract {{ shows on, other, fill }}
memory {{ on = 100 {kind}
}}
def fill() {{ each on as x at i {{ x = rest(i, 3) == 0 }} }}
def other(bool a, int n) -> bool {{ return a != (n == 1) }}
"""}
        self.assertEqual(answer(files("bit")), answer(files("bool")))

    def test_nobody_is_there(self):
        """100 bits are in four ints with room for 128, but 100 is still outside. And -5 is not in the first one"""
        for many in (100, 128):
            for change in (f"on.k = true", "when on.k { n.0 = 2 }"):
                for k, fine in ((0, True), (many - 1, True), (many, False), (-1, False), (-5, False), (-32, False)):
                    source = f"memory {{ on = {many} bit\nn = 1 int\n}}\ndef go() {{ k = n.0 + {k}\n{change} }}\n"
                    machine = vm.Machine(middle.lower(understand(source)), home="/dev/null")
                    if fine:
                        machine.call("go")
                    else:
                        with self.assertRaises(Exception):
                            machine.call("go")

    def test_a_mistake_is_about_what_was_written(self):
        for wrong, says in (("each on as x at i { x = 3 }", "bool"), ("on.3 = 1", "bool"), ("each on as x at i { x = nobody }", "nobody"), ("each on as x at i { x = off.i }", "off")):
            with self.assertRaises(CompileError) as found:
                understand("memory { on = 64 bit\n}\ndef go() { " + wrong + " }\n")
            self.assertIn(says, str(found.exception))
            self.assertNotIn("_in_32", str(found.exception))


if __name__ == "__main__":
    unittest.main()
