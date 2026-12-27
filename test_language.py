"""python3 test_language.py     the rules: right answers in both packings, and clear errors"""
import subprocess
import tempfile
import unittest
from pathlib import Path

from compiler import CompileError, compile_text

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
    subprocess.run(["gcc", "-std=gnu11", "-O2", "-fwrapv", "-Wall", "-Wextra", "-Werror",
                    "-fsanitize=address,undefined", f"-I{folder}", str(folder / "t.c"),
                    str(folder / "main.c"), "-o", str(folder / "run")], check=True)
    return subprocess.run([folder / "run"], capture_output=True, text=True)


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

    def test_and_stops_early(self):
        self.check("def f(int i) -> bool { return i >= 0 and value.i == 7 }",
                   'printf("%d %d", t_f(-1), t_f(1));', "0 1")

    LOAD = """def go(text path) { load letters from path otherwise { value.0 = 0 } }
        def matches() -> bool { return part(letters, 1, 2) == "bc" }"""

    def test_load(self):
        self.check(self.LOAD, """
            FILE *f = fopen("/tmp/tiny_test", "w"); fputs("abcd", f); fclose(f);
            t_go((text){(const uint8_t *)"/tmp/tiny_test", 14});
            printf("%d %d ", t_letters_count(), t_matches());
            f = fopen("/tmp/tiny_test", "w"); fputs("abcde", f); fclose(f);
            t_go((text){(const uint8_t *)"/tmp/tiny_test", 14});
            printf("%d ", t_letters_count());
            t_go((text){(const uint8_t *)"/tmp/no_such_file", 17});
            printf("%d ", t_letters_count());
            t_go((text){(const uint8_t *)"/tmp", 4});
            printf("%d", t_letters_count());""", "4 1 0 0 0")

    def test_part_outside_stops_with_a_message(self):
        result = run(self.LOAD, 'printf("%d", t_matches());', "item")
        self.assertIn("goes outside letters, which has 0 bytes", result.stderr)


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
        self.assertIn("shop.tiny, line 1: bank.wishes is full", self.output(header, source, "t_go();").stderr)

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
        "def f() { bank.update() }": "only main can tell another file",
        "def f() -> int { return bank.nothing.0 }": "bank has no memory called 'nothing'",
        "def f() { bank = 1 }": "already taken",
        "def f() { bank.nothing() }": "there is no function called 'bank.nothing'",
    }

    def test_only_the_owner_changes_memory(self):
        for code, message in self.CASES.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text({"main": "", "shop": "\n" + code, "bank": self.BANK}, "t")
            self.assertIn(message, str(caught.exception))
            self.assertTrue(str(caught.exception).startswith("shop.tiny, line 2: "), str(caught.exception))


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


class Errors(unittest.TestCase):
    CASES = {
        "def f(int health) -> int { return things.health.n }": "both a field and a variable",
        "def f(int health) { remove things where health == 0 }": "both a field and a variable",
        "def f() { value.10 = 1 }": "the last one is 9, not 10",
        "def f(int i) { value.i+1 = 1 }": "expected '='",
        "def f() { value.(1) = 1 }": "no math in a path",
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
        "def f(many int n) { }": "not built yet",
        "def g() { value.0 = 1 } \n def f() -> int { g() \n return 1 }": "cannot change memory",
        "def f() { in order few as x { clear few } }": "cannot grow or shrink",
        "def f() -> int { clear few \n return 1 }": "cannot change memory",
        "def f() { repeat until 1 { } }": "expected bool",
        "def f() { repeat value.0 == 1 { } }": "expected 'until'",
        "def f() { load letters from \"x\" }": "say what happens",
        "def f() { choose { when value.0 == 1 { } } }": "then an 'otherwise'",
        "def f() { in order few as x { remove few where health == 0 } }": "cannot grow or shrink",
        "def g() { add things.0 to few } \n def f() { in order few as x { g() } }": "cannot grow or shrink",
        "def f() { in order value as x { x = 1 } }": "cannot be changed",
        "def f() { when value.0 == 1 { x = 1 } \n value.0 = x }": "unknown name 'x'",
        "def g(text t) { } \n def f() { g(part(letters, 0, 1)) }": "returns a value",
        "def f() { t = \"hello\" }": "not built yet",
        "def f() -> bool { return value.0 == \"a\" }": "does not work on int and text",
        "def f() -> bool { return value.0 == 7 and sum(value) == 1 }": "put this sum in a variable",
        "def f() { value.0 = 1 \n when value.0 == 1 { return 1 } }": "return must be the last line",
        "layout bad { bool x }": "not built yet",
        "layout a { b x } \n layout b { a x }": "unknown type 'b'",
    }

    def test_errors(self):
        for code, message in self.CASES.items():
            with self.subTest(code=code), self.assertRaises(CompileError) as caught:
                compile_text(BASE.replace("PACKING", "item") + code, "t")
            self.assertIn(message, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
