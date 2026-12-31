"""./plexi test text     packages/texts against Python: UTF-8, kinds of letters for all of Unicode, finding and cutting, numbers to text and back, and patterns"""
import ctypes
import random
import re
import struct
import subprocess
import tempfile
import time
import unicodedata
import unittest
from pathlib import Path

from compiler import compile_text, read_files

HERE = Path(__file__).resolve().parent.parent.parent
MAIN = """use texts

layout line {
    int from
    int long
    bool hit
}

memory {
    book  = room for 8000000 byte
    rule  = room for 4000 byte
    other = room for 4000 byte
    lines = room for 400000 line
}

def put(int b) { add as_byte(b) to book }
def put_rule(int b) { add as_byte(b) to rule }
def put_other(int b) { add as_byte(b) to other }
def put_line(int from, int long) { add line(from, long, false) to lines }
def forget() {
    clear book
    clear rule
    clear other
    clear lines
}

def at_letter(int at) -> int { return texts.letter_at(book, at, count(book)) }
def size_at(int at) -> int { return texts.letter_size(book, at, count(book)) }
def before_at(int at) -> int { return texts.before_letter(book, 0, at) }
def start_at(int at) -> int { return texts.letter_start(book, 0, at, count(book)) }
def after_n(int n) -> int { return texts.after_letters(book, 0, count(book), n) }
def letters_all() -> int { return texts.letters_in(book, 0, count(book)) }
def bad_all() -> int { return texts.first_bad(book, 0, count(book)) }
def good_all() -> bool { return texts.is_utf8(book, 0, count(book)) }

def first_rule(int from, int long) -> int { return texts.first_at(book, from, long, part(rule, 0, count(rule))) }
def last_rule() -> int { return texts.last_at(book, 0, count(book), part(rule, 0, count(rule))) }
def times_rule() -> int { return texts.times_in(book, 0, count(book), part(rule, 0, count(rule))) }
def starts_rule() -> bool { return texts.starts_with(book, 0, count(book), part(rule, 0, count(rule))) }
def ends_rule() -> bool { return texts.ends_with(book, 0, count(book), part(rule, 0, count(rule))) }
def same_rule() -> bool { return texts.is_same_text(book, 0, count(book), part(rule, 0, count(rule))) }
def trim_from() -> int { return texts.trimmed_from(book, 0, count(book)) }
def trim_long() -> int { return texts.trimmed_long(book, 0, count(book)) }

def split_rule() { texts.split_by(book, 0, count(book), rule, 0, count(rule)) }
def split_comma() { texts.split(book, 0, count(book), ", ") }
def split_white() { texts.split_white(book, 0, count(book)) }
def split_lines() { texts.split_lines(book, 0, count(book)) }
def cut_from(int k) -> int { return texts.cuts.k.from }
def cut_long(int k) -> int { return texts.cuts.k.long }
def cuts() -> int { return count(texts.cuts) }

def replace_rule() {
    texts.clear_made()
    texts.add_replaced_by(book, 0, count(book), rule, 0, count(rule), other, 0, count(other))
}
def join_cuts() {
    texts.clear_made()
    texts.add_cuts_by(book, other, 0, count(other))
}
def make_upper() {
    texts.clear_made()
    texts.add_upper(book, 0, count(book))
}
def make_lower() {
    texts.clear_made()
    texts.add_lower(book, 0, count(book))
}
def make_int(int n) {
    texts.clear_made()
    texts.add_int(n)
}
def make_number(float x, int behind) {
    texts.clear_made()
    texts.add_number(x, behind)
}
def replace_ab() {
    texts.clear_made()
    texts.add_replaced(book, 0, count(book), "ab", "xyz")
}
def join_dash() {
    texts.clear_made()
    texts.add_cuts(book, "--")
}
def make_letters() {
    texts.clear_made()
    texts.add_text("[")
    texts.add_view(book, 0, count(book))
    texts.add_letter(233)
    texts.add_letter(128512)
}
def make_plain() {
    texts.clear_made()
    texts.add_plain(book, 0, count(book))
}
def made_byte(int k) -> int { return as_int(texts.made.k) }
def made() -> int { return count(texts.made) }

def is_int_all() -> bool { return texts.is_int(book, 0, count(book)) }
def int_all() -> int { return texts.int_of(book, 0, count(book)) }
def is_number_all() -> bool { return texts.is_number(book, 0, count(book)) }
def number_all() -> float { return texts.number_of_text(book, 0, count(book)) }

def make_rule() { texts.pattern_of(rule, 0, count(rule)) }
def rule_good() -> bool { return texts.is_rule_good() }
def wrong_size() -> int { return count(texts.rule_wrong) }
def wrong_byte(int k) -> int { return as_int(texts.rule_wrong.k) }
def found_line(int k) -> bool { return texts.found_in(book, lines.k.from, lines.k.long) }
def whole_line(int k) -> bool { return texts.whole_match(book, lines.k.from, lines.k.long) }
def long_at(int k) -> int { return texts.match_long(book, lines.k.from, lines.k.from + lines.k.long) }
def match_line(int k) -> int { return texts.match_at(book, lines.k.from, lines.k.long) }
def states() -> int { return count(texts.set_from) }

// All lines at once, on all cores
def mark_all() {
    each lines as it { hit = texts.found_in(book, from, long) }
}
def hit_of(int k) -> bool { return lines.k.hit }
"""
f32 = lambda x: struct.unpack("f", struct.pack("f", x))[0]
KINDS = {"Lu": 1, "Ll": 2, "Lt": 3, "Lm": 3, "Lo": 3, "Mn": 4, "Mc": 4, "Me": 4, "Nd": 5, "Nl": 6, "No": 6, "Zs": 7, "Zl": 7, "Zp": 7,
         "Pc": 8, "Pd": 8, "Ps": 8, "Pe": 8, "Pi": 8, "Pf": 8, "Po": 8, "Sm": 9, "Sc": 9, "Sk": 9, "So": 9}
TRICKY = [b"\xc0\x80", b"\xc1\xbf", b"\xe0\x80\x80", b"\xe0\x9f\xbf", b"\xed\xa0\x80", b"\xed\xbf\xbf", b"\xf0\x80\x80\x80", b"\xf4\x90\x80\x80", b"\xf5\x80\x80\x80",
          b"\xff", b"\xfe", b"\x80", b"\xbf", b"\xe2\x82", b"\xf0\x9f\x98", b"\xc3", "é".encode(), "€".encode(), "😀".encode(), "e\u0301".encode(), "\U0010ffff".encode(),
          "\ud7ff".encode(), "\ue000".encode(), b"a", b" ", b"\n", "\u3000".encode(), "\u00a0".encode()]


def letter_of(b, at):
    """The letter that begins here in Python's strict UTF-8, and its size. (-1, 1): no letter"""
    for n in range(1, 5):
        try:
            s = b[at:at + n].decode("utf-8")
            if len(s) == 1:
                return ord(s), n
        except UnicodeDecodeError:
            pass
    return -1, 1


def some_bytes(luck, many):
    out = b""
    for _ in range(many):
        r = luck.random()
        out += luck.choice(TRICKY) if r < 0.4 else bytes([luck.randrange(256)]) if r < 0.5 else chr(luck.choice([luck.randrange(32, 127), luck.randrange(160, 0x800), luck.randrange(0x800, 0xd800), luck.randrange(0x10000, 0x110000)])).encode()
    return out


def some_text(luck, many, letters="ab é😀,\t\n\u3000x"):
    return "".join(luck.choice(letters) for _ in range(many))


class Base(unittest.TestCase):
    made_by = {}

    @classmethod
    def setUpClass(cls):
        if "c" in Base.made_by:
            cls.c = Base.made_by["c"]
            return
        Base.folder = tempfile.TemporaryDirectory()
        cls.folder = Base.folder
        home = Path(cls.folder.name)
        (home / "main.plexi").write_text(MAIN)
        header, code = compile_text(read_files(home), "s")
        (home / "s.h").write_text(header)
        (home / "s.c").write_text(code)
        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv", "-Wall", "-Wextra", "-Werror", "-shared", "-fPIC", str(home / "s.c"), "-o", str(home / "s.so")], check=True)
        cls.c = Base.made_by["c"] = ctypes.CDLL(str(home / "s.so"))

    def f(self, name, result=ctypes.c_int32, args=(ctypes.c_int32,)):
        one = getattr(self.c, "s_" + name)
        one.restype, one.argtypes = result, list(args)
        return one

    def book(self, b, rule=b"", other=b""):
        self.c.s_forget()
        put, put_rule, put_other = (self.f(n, None) for n in ("put", "put_rule", "put_other"))
        for x in b:
            put(x)
        for x in rule:
            put_rule(x)
        for x in other:
            put_other(x)

    def made(self):
        size, one = self.f("made", args=()), self.f("made_byte")
        return bytes(one(k) for k in range(size()))

    def cuts(self, b):
        many, a, n = self.f("cuts", args=()), self.f("cut_from"), self.f("cut_long")
        return [b[a(k):a(k) + n(k)] for k in range(many())]


class Text(Base):
    def test_kinds_of_all_letters(self):
        """Every one of the 1,114,112 numbers of Unicode, big and small too"""
        kind, up, low = self.f("texts_kind_of"), self.f("texts_upper_of"), self.f("texts_lower_of")
        wrong = 0
        for c in range(0x110000):
            ch = chr(c)
            u, l = ch.upper(), ch.lower()
            right = (7 if ch.isspace() else KINDS.get(unicodedata.category(ch), 0), ord(u) if len(u) == 1 else c, ord(l) if len(l) == 1 else c)
            wrong += (kind(c), up(c), low(c)) != right
        self.assertEqual(wrong, 0)
        self.assertEqual([kind(-1), kind(0x110000), up(-5), low(0x200000)], [0, 0, -5, 0x200000])
        self.assertEqual([up(ord(x)) for x in "aéßǆω"], [ord(x) for x in "AÉßǄΩ"])

    def test_without_accents(self):
        """Every letter of Unicode without its accents, as NFD without the marks Mn: what BERT does to small letters"""
        size, one = self.f("texts_plain_size"), self.f("texts_plain_of", args=(ctypes.c_int32, ctypes.c_int32))
        wrong = 0
        for c in range(0x110000):
            right = [ord(x) for x in unicodedata.normalize("NFD", chr(c)) if unicodedata.category(x) != "Mn"]
            wrong += [one(c, n) for n in range(size(c))] != right
        self.assertEqual(wrong, 0)
        self.book("Ça va? Ǖ, 한국, Ωμέγα, e\u0301 ok".encode() + b"\xff")
        self.c.s_make_plain()
        self.assertEqual(self.made(), "Ca va? U, \u1112\u1161\u11ab\u1100\u116e\u11a8, Ωμεγα, e ok".encode() + b"\xff")

    def test_letters_in_utf8(self):
        luck = random.Random(1)
        at_letter, size_at, before, start, after_n = (self.f(n) for n in ("at_letter", "size_at", "before_at", "start_at", "after_n"))
        letters, bad, good = self.f("letters_all", args=()), self.f("bad_all", args=()), self.f("good_all", ctypes.c_bool, ())
        for round in range(300):
            b = some_bytes(luck, luck.randrange(0, 12))
            self.book(b)
            steps, at = [], 0
            while at < len(b):
                code, n = letter_of(b, at)
                self.assertEqual((at_letter(at), size_at(at)), (code, n), (b, at))
                steps.append(at)
                at += n
            self.assertEqual(letters(), len(steps), b)
            first_bad = next((s for s in steps if letter_of(b, s)[0] < 0), -1)
            self.assertEqual(bad(), first_bad, b)
            self.assertEqual(good(), first_bad < 0)
            try:
                text = b.decode("utf-8")
                self.assertEqual(letters(), len(text))
            except UnicodeDecodeError as error:
                self.assertEqual(bad(), error.start, b)
            for k, s in enumerate(steps):
                self.assertEqual(after_n(k), s)
                if k:
                    self.assertEqual(before(s), steps[k - 1], (b, s))
                for inside in range(s, s + letter_of(b, s)[1]):
                    self.assertEqual(start(inside), s, (b, inside))
            self.assertEqual(after_n(len(steps) + 3), len(b))
            if steps:
                self.assertEqual(before(len(b)), steps[-1])
        make = self.f("make_letters", None, ())
        self.book("aé😀".encode())
        make()
        self.assertEqual(self.made(), "[aé😀é😀".encode())

    def test_finding(self):
        luck = random.Random(2)
        first, last, times = self.f("first_rule", args=(ctypes.c_int32,) * 2), self.f("last_rule", args=()), self.f("times_rule", args=())
        starts, ends, same = (self.f(n, ctypes.c_bool, ()) for n in ("starts_rule", "ends_rule", "same_rule"))
        trim_from, trim_long = self.f("trim_from", args=()), self.f("trim_long", args=())
        for _ in range(400):
            b = some_text(luck, luck.randrange(0, 30), "aab é😀\t\n\u3000\u00a0").encode()
            word = some_text(luck, luck.randrange(0, 3), "ab é").encode()
            self.book(b, word)
            begin = luck.randrange(0, len(b) + 1)
            self.assertEqual(first(begin, len(b) - begin), b.find(word, begin), (b, word))
            self.assertEqual(last(), b.rfind(word))
            self.assertEqual(times(), b.count(word) if word else 0)
            self.assertEqual((starts(), ends(), same()), (b.startswith(word), b.endswith(word), b == word))
            s = b.decode()
            front = len(s) - len(s.lstrip())
            self.assertEqual(trim_from(), len(s[:front].encode()), b)
            self.assertEqual(trim_long(), len(s.strip().encode()), b)

    def test_cutting_and_making(self):
        luck = random.Random(3)
        split_rule, split_comma, split_white, split_lines = (self.f(n, None, ()) for n in ("split_rule", "split_comma", "split_white", "split_lines"))
        replace_rule, replace_ab, join_cuts, join_dash, upper, lower = (self.f(n, None, ()) for n in ("replace_rule", "replace_ab", "join_cuts", "join_dash", "make_upper", "make_lower"))
        for _ in range(400):
            s = some_text(luck, luck.randrange(0, 30), "aab, é😀ß\t\n\r\u3000\u00a0ǆ")
            b = s.encode()
            sep = some_text(luck, luck.randrange(1, 3), "ab, ").encode()
            new = some_text(luck, luck.randrange(0, 3), "xé").encode()
            self.book(b, sep, new)
            split_rule()
            self.assertEqual(self.cuts(b), b.split(sep), (b, sep))
            join_cuts()
            self.assertEqual(self.made(), new.join(b.split(sep)))
            split_comma()
            self.assertEqual(self.cuts(b), b.split(b", "))
            join_dash()
            self.assertEqual(self.made(), b"--".join(b.split(b", ")))
            split_white()
            self.assertEqual(self.cuts(b), [x.encode() for x in s.split()], s)
            split_lines()
            lines = b.split(b"\n")
            if lines and lines[-1] == b"":
                lines.pop()
            self.assertEqual(self.cuts(b), [x[:-1] if x.endswith(b"\r") else x for x in lines], b)
            replace_rule()
            self.assertEqual(self.made(), b.replace(sep, new))
            replace_ab()
            self.assertEqual(self.made(), b.replace(b"ab", b"xyz"))
            upper()
            self.assertEqual(self.made(), "".join(c.upper() if len(c.upper()) == 1 else c for c in s).encode())
            lower()
            self.assertEqual(self.made(), "".join(c.lower() if len(c.lower()) == 1 else c for c in s).encode())

    def test_numbers_to_text(self):
        luck = random.Random(4)
        make_int = self.f("make_int", None)
        for n in [0, 1, -1, 9, 10, -10, 2147483647, -2147483648, 1000000000] + [luck.randrange(-2 ** 31, 2 ** 31) for _ in range(2000)]:
            make_int(n)
            self.assertEqual(self.made(), str(n).encode())
        make_number = self.f("make_number", None, (ctypes.c_float, ctypes.c_int32))
        cases = [(0.125, 2), (0.375, 2), (2.5, 0), (3.5, 0), (-0.0, 2), (-0.001, 2), (1e38, 2), (3.4028235e38, 0), (1e-45, 50), (1.17549435e-38, 45), (0.1, 9), (123.456, 3), (9.995, 2), (0.5, 0), (1.5, 0)]
        cases += [(struct.unpack("f", struct.pack("I", luck.getrandbits(32)))[0], luck.randrange(0, 12)) for _ in range(3000)]
        cases += [(f32(luck.uniform(-1000, 1000)), luck.randrange(0, 7)) for _ in range(3000)]
        for x, behind in cases:
            make_number(x, behind)
            x = f32(x)
            right = "nan" if x != x else f"{x:.{behind}f}"
            self.assertEqual(self.made().decode(), right, (x, behind))

    def test_text_to_numbers(self):
        luck = random.Random(5)
        is_int, int_all = self.f("is_int_all", ctypes.c_bool, ()), self.f("int_all", args=())
        is_number, number_all = self.f("is_number_all", ctypes.c_bool, ()), self.f("number_all", ctypes.c_float, ())
        whole, number = re.compile(r"[+-]?[0-9]+"), re.compile(r"[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?")
        words = ["0", "-0", "+7", "2147483647", "-2147483648", "2147483648", "-2147483649", "007", "", "-", "+", "1.5", ".5", "5.", ".", "1e10", "1e", "1e+", "2.5E-3", "-.5e+2", " 1", "1 ", "1,5", "e5",
                 "3.4028235e38", "1e39", "1e-46", "1.4e-45", "0.1", "123456789012345678901234567890", "0.000000000000000000000000000000000000001", "9" * 400]
        words += ["".join(luck.choice("0123456789.-+eE ") for _ in range(luck.randrange(0, 8))) for _ in range(3000)]
        words += [repr(f32(luck.uniform(-1, 1) * 10 ** luck.randrange(-40, 39))) for _ in range(3000)]
        words += [f"{luck.randrange(10 ** 9)}.{luck.randrange(10 ** 9)}e{luck.randrange(-50, 50)}" for _ in range(3000)]
        exact = off = 0
        for w in words:
            self.book(w.encode())
            good = bool(whole.fullmatch(w)) and -2 ** 31 <= int(w) < 2 ** 31
            self.assertEqual(is_int(), good, w)
            self.assertEqual(int_all(), int(w) if good else 0, w)
            good = bool(number.fullmatch(w))
            self.assertEqual(is_number(), good, w)
            if good:
                right, mine = f32(float(w)), number_all()
                if right == mine:
                    exact += 1
                else:
                    a, b = (struct.unpack("i", struct.pack("f", v))[0] for v in (right, mine))
                    self.assertLessEqual(abs(a - b), 1, (w, right, mine))
                    off += 1
            else:
                self.assertEqual(number_all(), 0)
        self.assertLess(off, exact / 1000, (off, exact))
        Text.number_exact = (exact, off)


def as_python(pattern):
    """\\u{e9} is written \\u00e9 in Python"""
    return re.sub(r"\\u\{([0-9a-fA-F]+)\}", lambda m: f"\\U{int(m.group(1), 16):08x}", pattern)


def some_pattern(luck, depth=0):
    """Patterns that mean the same in Python's re"""
    atoms = ["a", "b", "c", "é", "😀", ".", "[ab]", "[a-c]", "[^ab]", "[é😀a]", "[^é]", "[^a😀]", "[à-ü]", "[^a-zà-ÿ]", "[α-ωΑ-Ω]", "[\\u{80}-\\u{10ffff}]", "[^\\u{100}-\\u{fffff}]", "[ -é]", "\\d", "\\w", "\\s", "\\D", "\\S", "x", " ", "\\.", "[^c]"]
    r = luck.random()
    if depth > 3 or r < 0.35:
        out = luck.choice(atoms)
    elif r < 0.55:
        out = some_pattern(luck, depth + 1) + some_pattern(luck, depth + 1)
    elif r < 0.7:
        out = "(" + some_pattern(luck, depth + 1) + "|" + some_pattern(luck, depth + 1) + ")"
    elif r < 0.8:
        out = "(" + some_pattern(luck, depth + 1) + ")"
    else:
        out = "(" + some_pattern(luck, depth + 1) + ")" + luck.choice(["*", "+", "?", "{2}", "{0,2}", "{1,3}", "{2,}", "{0}"])
    return out


class Patterns(Base):
    def rule(self, pattern, lines):
        b = "\n".join(lines).encode()
        self.book(b, pattern.encode())
        put_line = self.f("put_line", None, (ctypes.c_int32,) * 2)
        at = 0
        spans = []
        for line in lines:
            n = len(line.encode())
            put_line(at, n)
            spans.append((at, n))
            at += n + 1
        self.f("make_rule", None, ())()
        return spans

    def wrong(self):
        size, one = self.f("wrong_size", args=()), self.f("wrong_byte")
        return bytes(one(k) for k in range(size())).decode()

    def test_patterns_like_python(self):
        luck = random.Random(6)
        found, whole, long_at, match = self.f("found_line", ctypes.c_bool), self.f("whole_line", ctypes.c_bool), self.f("long_at"), self.f("match_line")
        mark, hit = self.f("mark_all", None, ()), self.f("hit_of", ctypes.c_bool)
        tried = 0
        for _ in range(250):
            pattern = some_pattern(luck)
            front, back = luck.random() < 0.15, luck.random() < 0.15     # here ^ and $ are for the whole pattern, so a | inside needs ( ) in Python
            if front or back:
                pattern = "^" * front + "(" + pattern + ")" + "$" * back
            lines = [some_text(luck, luck.randrange(0, 9), "abcé😀x .1\tüÿĀωΩЖ\u0800\uffff\U00010000\U0010ffff") for _ in range(20)]
            spans = self.rule(pattern, lines)
            self.assertTrue(self.f("rule_good", ctypes.c_bool, ())(), (pattern, self.wrong()))
            python = re.compile(as_python(pattern), re.ASCII)
            mark()
            for k, line in enumerate(lines):
                tried += 1
                self.assertEqual(found(k), bool(python.search(line)), (pattern, line))
                self.assertEqual(hit(k), bool(python.search(line)), (pattern, line))
                self.assertEqual(whole(k), bool(python.fullmatch(line)), (pattern, line))
                first = python.search(line)
                self.assertEqual(match(k), -1 if not first else spans[k][0] + len(line[:first.start()].encode()), (pattern, line))
                bare = re.compile(as_python(pattern[:-1] if pattern.endswith("$") else pattern), re.ASCII)
                ends = [n for n in range(len(line) + 1) if bare.fullmatch(line, 0, n)]
                if pattern.endswith("$"):
                    ends = [n for n in ends if n == len(line)]
                self.assertEqual(long_at(k), len(line[:max(ends)].encode()) if ends else -1, (pattern, line))
        self.assertGreater(tried, 4000)

    def test_letters_by_number_and_escapes(self):
        spans = self.rule("\\u{e9}+\\u{1F600}\\n?[\\u{e9}x]\\t\\\\\\*", ["éé😀é\t\\*", "é😀\nx\t\\*", "😀x\t\\*"])
        whole = self.f("whole_line", ctypes.c_bool)
        self.assertEqual([whole(0), whole(1), whole(2)], [True, True, False])

    def test_wrong_patterns(self):
        for pattern, why in [("(a", "( has no )"), ("a)", ") has no ("), ("*a", "* + and ? need something in front of them"), ("a|", "| needs something on both sides"), ("[ab", "[ has no ]"),
                             ("a{2", "{ has no }"), ("a{3,1}", "in x{a,b} b cannot be smaller than a"), ("a^b", "^ and $ can only be at the beginning and the end"), ("[a-\\d]", "a range in [ ] needs a letter on both sides"),
                             ("\\u{zz}", "\\u{ } has a letter that is no hexadecimal digit"), ("[z-a]", "a range in [ ] has to go up, like a-z"), ("a{200}", "x{ } can be at most 100 times for now"), ("()", "( ) or | ) has nothing inside"), ("a(", "( has no )"), ("(a|", "| needs something on both sides")]:
            self.rule(pattern, ["a"])
            self.assertFalse(self.f("rule_good", ctypes.c_bool, ())(), pattern)
            self.assertEqual(self.wrong(), why, pattern)
            self.assertFalse(self.f("found_line", ctypes.c_bool)(0))

    def test_no_time_bomb(self):
        """(a|a)*b and (a+)+b take Python's re twice as long for every a more. Here every byte is read once"""
        found = self.f("found_line", ctypes.c_bool)
        for pattern in ("(a|a)*b", "(a+)+b", "(a*)*b", "(x+x+)+y"):
            spans = self.rule(pattern, ["a" * 5000 + "x" * 5000, "a" * 100 + "b"])
            began = time.perf_counter()
            self.assertEqual([found(0), found(1)], [False, "a" in pattern])
            self.assertLess(time.perf_counter() - began, 0.05, pattern)


if __name__ == "__main__":
    unittest.main()
