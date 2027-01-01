"""Step 0, before all others: sizes and units on numbers.     gap = 30 cm      speed = 100 km/h      big = 100k      small = 4.7u

A letter written straight onto a number is its size, as engineers write it: 100k is 100000, 4.7u is 0.0000047. Only these:

    f  p  n  u  k  M  G        1e-15  1e-12  1e-9  1e-6  1e3  1e6  1e9

m and T are units too (metre, tesla), so they are never glued to a number: 10m could be read two ways, and it is a mistake that says both.
e is no size but a power of ten, as in Python, C and MATLAB: 1e-5 and 6.674e-11 are floats, worked out exactly, so 1.5e-05 is the same as 0.000015
and every compiler writes 0.000015. A number has an e or a size letter, never both (1e3k is a mistake), and the power goes from e-99 to e99.
A size with no unit that meets a unit (place + 4.7u, with place in m) is a mistake too: that is nearly always a unit that was forgotten.
A unit is a word of its own, after a space: 100 m is a hundred metres, 5 ms is five milliseconds, 100k m is a hundred kilometres. It is one word,
without spaces: km/h, kg*m/s2 (a 2 or a 3 behind a unit is its power). Units are there for checking, so that what goes in and what comes out fit:
what runs is a plain number in SI, the same as if it had been written without a unit. 100 km/h is 27.7777777777778, in m/s.

The words, and what they are in m, kg, s, A, K, mol and cd:

    m g s A K mol cd   N J W Pa Hz C V ohm F T   L min h day   rad deg

with f p n u m c k M G T before them for their size: km, mm, cm, ms, kg, kN, MPa, uF. A word that is a unit as it is wins: min, cd, Pa, mol and day.
rad is no unit at all, and deg is rad times pi / 180.

Where a unit is written, it is checked, and where it is not, nothing is:
    layout cart { float place m }        memory { shove = float N }        def push(float force N) -> float m/s2 { }        constant fence = 2.6 m
A variable has the unit of what it got first. + - and comparing need the same unit on both sides, * and / make a new one, root halves it.
A field has its unit wherever it is read, as a variable has: it.place of a cart that is given, carts.0.place, place in each, c.place after c = carts.0.
A number without a unit fits any unit (place + 0.5), and in * and / it is only a number. Something without a known unit (luck, a function or
package without units) is not checked. `mass in g` is the number that mass is in grams, 2500 for 2.5 kg, for who wants to show it.
place' (d place / dt, after leibniz.py) is in the unit of place per second, and the step of an each ... for 0.01 s must be a time.

Words in, words out, as in points.py. selfhost/units.plexi does the same job in plexi itself, with the same steps, so both say the same."""
from .errors import CompileError
from .lexer import Token

BASE = ["m", "kg", "s", "A", "K", "mol", "cd"]
# name: (how many of SI it is, as a decimal, and the powers of m kg s A K mol cd)
WORDS = {
    "m": ("1", (1, 0, 0, 0, 0, 0, 0)), "g": ("0.001", (0, 1, 0, 0, 0, 0, 0)), "s": ("1", (0, 0, 1, 0, 0, 0, 0)), "A": ("1", (0, 0, 0, 1, 0, 0, 0)),
    "K": ("1", (0, 0, 0, 0, 1, 0, 0)), "mol": ("1", (0, 0, 0, 0, 0, 1, 0)), "cd": ("1", (0, 0, 0, 0, 0, 0, 1)),
    "N": ("1", (1, 1, -2, 0, 0, 0, 0)), "J": ("1", (2, 1, -2, 0, 0, 0, 0)), "W": ("1", (2, 1, -3, 0, 0, 0, 0)), "Pa": ("1", (-1, 1, -2, 0, 0, 0, 0)),
    "Hz": ("1", (0, 0, -1, 0, 0, 0, 0)), "C": ("1", (0, 0, 1, 1, 0, 0, 0)), "V": ("1", (2, 1, -3, -1, 0, 0, 0)), "ohm": ("1", (2, 1, -3, -2, 0, 0, 0)),
    "F": ("1", (-2, -1, 4, 2, 0, 0, 0)), "T": ("1", (0, 1, -2, -1, 0, 0, 0)), "L": ("0.001", (3, 0, 0, 0, 0, 0, 0)),
    "min": ("60", (0, 0, 1, 0, 0, 0, 0)), "h": ("3600", (0, 0, 1, 0, 0, 0, 0)), "day": ("86400", (0, 0, 1, 0, 0, 0, 0)),
    "rad": ("1", (0, 0, 0, 0, 0, 0, 0)), "deg": ("0.0174532925199432957692369", (0, 0, 0, 0, 0, 0, 0)),
}
SIZES = {"f": -15, "p": -12, "n": -9, "u": -6, "m": -3, "c": -2, "k": 3, "M": 6, "G": 9, "T": 12}
ON_NUMBERS = "fpnumkMGT"                    # c is only for cm
SHOWN = [("N", "N"), ("J", "J"), ("W", "W"), ("Pa", "Pa"), ("C", "C"), ("V", "V"), ("ohm", "ohm"), ("F", "F"), ("T", "T")]

ANY = -1            # a number without a unit: it fits
UNKNOWN = -2        # nobody said: not checked
TOO_HIGH = -3       # m*m*m*m*m*m*m*m: is only wrong where it is used
SIZED = -1000       # -1000 - k: the number at k has a size letter and no unit, as 4.7u. It fits any unit, but not one that is there
SECOND = (0, 0, 1, 0, 0, 0, 0)
NONE = sum(8 << (4 * i) for i in range(7))      # every power 0. Each power is 4 bits, 8 is 0
DIGITS = 15         # so many that count, at most: what a double can hold

TYPES = {"float", "int", "double", "int64", "vec3", "vec4", "byte", "short", "ushort", "bool"}


def packed(powers):
    return sum((p + 8) << (4 * i) for i, p in enumerate(powers))


def powers_of(dim):
    return [((dim >> (4 * i)) & 15) - 8 for i in range(7)]


def fits(dim):
    return all(-8 <= p <= 7 for p in dim)


# Decimals, as whole numbers and how many places behind the point: "0.001" is (1, 3)

def decimal(text):
    """(digits, how many of them are behind the point): 4.7 is (47, 1), 1.5e-05 is (15, 6) and 2.5e3 is (2500, 0)"""
    text, _, power = text.replace("E", "e").partition("e")
    whole, _, after = text.partition(".")
    n, places = int(whole + after), len(after) - int(power or 0)
    return (n * 10 ** -places, 0) if places < 0 else (n, places)


def has_power(text):
    return "e" in text or "E" in text


def written_out(text):
    """1.5e-05 as plexi writes it without an e, exactly: 0.000015. 2.5e3 is 2500.0"""
    n, places = decimal(text)
    digits = str(n).rjust(places + 1, "0")
    whole, after = digits[:len(digits) - places], digits[len(digits) - places:].rstrip("0")
    return whole + "." + (after or "0")


def powers_checked(tokens):
    """1e5000 is too far: the power of ten behind e goes from -99 to 99"""
    for t in tokens:
        if t.kind == "float" and has_power(t.text) and abs(int(t.text.replace("E", "e").partition("e")[2])) > 99:
            wrong(t.line, f"{t.text}: the power of ten behind e goes from -99 to 99")


def without_powers(tokens):
    """Every 1e-5 that is left becomes 0.00001, so that the rest of the compiler only sees numbers as it always did"""
    return [Token("float", written_out(t.text), t.line) if t.kind == "float" and has_power(t.text) else t for t in tokens]


def times(a, b):
    return a[0] * b[0], a[1] + b[1]


def shown(n, d, may_be_int):
    """n / d, both whole and above 0, as plexi wants a number: digits until 16 of them count or nothing is left, then the 16th rounds the 15th"""
    whole, left = divmod(n, d)
    digits = [int(c) for c in str(whole)]
    point = len(digits)                     # digits before the point
    counting = whole > 0
    counted = len(str(whole)) if counting else 0
    while left != 0 and counted < DIGITS + 1:
        left = left * 10
        digit, left = divmod(left, d)
        digits.append(digit)
        if digit != 0:
            counting = True
        if counting:
            counted += 1
    if counted == DIGITS + 1 and len(digits) > point:
        last = digits.pop()
        if last >= 5:
            i = len(digits) - 1
            carry = True
            while carry and i >= 0:
                digits[i] += 1
                carry = digits[i] == 10
                if carry:
                    digits[i] = 0
                i -= 1
            if carry:
                digits.insert(0, 1)
                point += 1
    before = "".join(map(str, digits[:point])) or "0"
    after = digits[point:]
    while after and after[-1] == 0:
        after.pop()
    if may_be_int and not after and int(before) < 2147483648:
        return before
    return before + "." + ("".join(map(str, after)) or "0")


def unit_word(text):
    """(size as a decimal, powers), or None: km, ms, s2, cm2"""
    power = 1
    if len(text) > 1 and text[-1] in "23" and not text[-2].isdigit():
        power, text = int(text[-1]), text[:-1]
    if text in WORDS:
        size, powers = WORDS[text]
        size = decimal(size)
    elif len(text) > 1 and text[0] in SIZES and text[1:] in WORDS:
        size, powers = WORDS[text[1:]]
        size = decimal(size)
        exponent = SIZES[text[0]]
        size = (size[0] * 10 ** exponent, size[1]) if exponent > 0 else (size[0], size[1] - exponent)
    else:
        return None
    total = (1, 0)
    for _ in range(power):
        total = times(total, size)
    return total, [p * power for p in powers]


def is_word(token):
    return token.kind in ("name", "keyword")


def is_(token, word):
    """This word or sign, and not a text that says it (as is_token in plexi)"""
    return token.kind != "text" and token.text == word


def glued(a, b):
    """b is written straight behind a, without a space"""
    ca, cb = getattr(a.line, "column", None), getattr(b.line, "column", None)
    return ca is not None and cb is not None and int(a.line) == int(b.line) and cb == ca + len(a.text)


class Unit:
    """A unit that is written: where it ends, its size (above and below a line) and its powers"""
    def __init__(self, ends, up, down, dim):
        self.ends, self.up, self.down, self.dim = ends, up, down, dim


def read_unit(tokens, k):
    """A unit that begins at k, one word: km/h, kg*m/s2. None if there is none"""
    if k >= len(tokens) or not is_word(tokens[k]) or unit_word(tokens[k].text) is None:
        return None
    size, powers = unit_word(tokens[k].text)
    up, down, total = size, (1, 0), list(powers)
    k += 1
    while k + 1 < len(tokens) and (is_(tokens[k], "*") or is_(tokens[k], "/")) and glued(tokens[k - 1], tokens[k]) and glued(tokens[k], tokens[k + 1]) \
            and is_word(tokens[k + 1]) and unit_word(tokens[k + 1].text) is not None:
        size, powers = unit_word(tokens[k + 1].text)
        if is_(tokens[k], "*"):
            up = times(up, size)
            total = [a + b for a, b in zip(total, powers)]
        else:
            down = times(down, size)
            total = [a - b for a, b in zip(total, powers)]
        k += 2
    return Unit(k, up, down, packed(total) if fits(total) else TOO_HIGH)


def value_of(up, down):
    """(n, d) whole numbers: up / down, with the places behind the point"""
    n, d = up[0] * 10 ** down[1], down[0] * 10 ** up[1]
    return n, d


def name_of(dim):
    if dim == NONE:
        return "no unit"
    for word, _ in SHOWN:
        if packed(WORDS[word][1]) == dim:
            return word
    powers = powers_of(dim)
    if powers[1] != 0:                              # N/s, not m*kg/s3: a word and a power of s, where there is a mass
        for word, _ in SHOWN:
            for p in (-1, 1, -2, 2):
                if packed(WORDS[word][1]) + 256 * p == dim:
                    return word + ("*s" if p > 0 else "/s") + ("2" if abs(p) == 2 else "")
    above = [BASE[i] + (str(p) if p > 1 else "") for i, p in enumerate(powers) if p > 0]
    below = [BASE[i] + (str(-p) if p < -1 else "") for i, p in enumerate(powers) if p < 0]
    return ("*".join(above) or "1") + ("/" + "/".join(below) if below else "")


def is_sized(unit):
    return unit <= SIZED


def plain(unit):
    """A number with a size is a number like any other, once it did not meet a unit"""
    return ANY if is_sized(unit) else unit


def shifted(text, by):
    """The number text times 10 to the power by, as plexi writes it: 10 and -3 is 0.01"""
    digits, point = text.replace(".", ""), text.index(".") if "." in text else len(text)
    p, lead = point + by, 0
    if p <= 0:
        lead, p = 1 - p, 1
    padded = "0" * lead + digits
    padded += "0" * (p - len(padded))
    whole, rest = padded[:p].lstrip("0") or "0", padded[p:].rstrip("0")
    return whole + ("." + rest if rest else "")


def wrong(line, why):
    raise CompileError(line, why)


def with_units(files):
    for file, tokens in files.items():
        try:
            powers_checked(tokens)
        except CompileError as error:
            error.file = file
            raise
    if not any(uses_units(tokens) for tokens in files.values()):
        return {file: without_powers(tokens) for file, tokens in files.items()}
    try:
        found = Found(files)
    except CompileError:
        raise
    out = {}
    for file, tokens in files.items():
        try:
            Checker(file, tokens, found).run()
            out[file] = without_powers(rewritten(tokens))
        except CompileError as error:
            error.file = file
            raise
    return out


def uses_units(tokens):
    """A number with a letter straight on it or a unit after it, a unit in a declaration, or x in g"""
    for k in range(len(tokens) - 1):
        a, b = tokens[k], tokens[k + 1]
        if a.kind in ("int", "float") and is_word(b) and (glued(a, b) or read_unit(tokens, k + 1) is not None):
            return True
        if is_word(b) and declares_unit(tokens, k + 1):
            return True
        if is_word(a) and a.text == "in" and k > 0 and ends_value(tokens[k - 1]) and read_unit(tokens, k + 1) is not None:
            return True
    return False


def number_at(tokens, k, in_memory):
    """A number at k, and what is on it: (where it ends, n, d, unit dim or ANY, may be an int). None if k is no number"""
    t = tokens[k]
    if t.kind not in ("int", "float"):
        return None
    n, places = decimal(t.text)
    up, down, ends, dim = (n, places), (1, 0), k + 1, ANY
    if ends < len(tokens) and is_word(tokens[ends]) and glued(t, tokens[ends]):
        letter = tokens[ends].text
        if letter in ("e", "E") and not has_power(t.text):
            sign = tokens[ends + 1].text if ends + 1 < len(tokens) and tokens[ends + 1].text in ("+", "-") and glued(tokens[ends], tokens[ends + 1]) else ""
            wrong(t.line, f"{t.text}{letter}{sign}: an e on a number is a power of ten, with its digits right behind it, as in {t.text}e3 or {t.text}e-5")
        if letter not in SIZES or letter not in ON_NUMBERS:
            wrong(t.line, f"{t.text}{letter}: a letter on a number is its size (f p n u k M G), and a unit comes after a space: {t.text} {letter}")
        if has_power(t.text):
            wrong(t.line, f"{t.text}{letter}: a number has a power of ten with e or a size letter, not both")
        exponent = SIZES[letter]
        up = (up[0] * 10 ** exponent, up[1]) if exponent > 0 else (up[0], up[1] - exponent)
        ends += 1
        if ends < len(tokens) and (is_(tokens[ends], "*") or is_(tokens[ends], "/")) and glued(tokens[ends - 1], tokens[ends]):
            unit = tokens[ends].text + (tokens[ends + 1].text if ends + 1 < len(tokens) and is_word(tokens[ends + 1]) else "")
            wrong(t.line, f"{t.text}{letter}{unit}: a letter on a number is its size, and a unit comes after a space: {t.text} {letter}{unit}")
        if letter in ("m", "T"):
            name, size = ("metres", "milli") if letter == "m" else ("tesla", "tera")
            wrong(t.line, f"{t.text}{letter}: write {t.text} {letter} for {t.text} {name}, or {shifted(t.text, exponent)} for {t.text} {size}. "
                          f"m and T are units too, so they are not glued to a number")
    unit = None if in_memory else read_unit(tokens, ends)
    if unit is not None and ends < len(tokens) and glued(tokens[ends - 1], tokens[ends]):
        unit = None
    if unit is not None:
        if unit.dim == TOO_HIGH:
            wrong(t.line, "this unit has too high a power")
        up, down = times(up, unit.up), times(down, unit.down)
        ends, dim = unit.ends, unit.dim
    return ends, up, down, dim, t.kind == "int" and unit is None


def in_memory_count(tokens, k, in_memory):
    """In memory, a number right after = or for is how many, and a word after it is what"""
    return in_memory and k > 0 and (is_(tokens[k - 1], "=") or is_(tokens[k - 1], "for"))


def rewritten(tokens):
    """Every number with a size or a unit becomes the plain number, every unit of a declaration goes, and `x in g` becomes x * 1000.0"""
    out, k, depth, in_memory = [], 0, 0, False
    while k < len(tokens):
        t = tokens[k]
        if is_(t, "{") or is_(t, "}"):
            depth += 1 if t.text == "{" else -1
            in_memory = in_memory and depth > 0
        elif depth == 0 and t.kind == "keyword" and t.text == "memory":
            in_memory = True
        number = number_at(tokens, k, in_memory_count(tokens, k, in_memory)) if t.kind in ("int", "float") else None
        if number is not None and number[0] > k + 1:
            ends, up, down, _, may_be_int = number
            n, d = value_of(up, down)
            text = shown(n, d, may_be_int) if n != 0 else ("0" if may_be_int else "0.0")
            out.append(Token("float" if "." in text else "int", text, t.line))
            k = ends
            continue
        if is_(t, "in") and k > 0 and k + 1 < len(tokens) and ends_value(tokens[k - 1]) and read_unit(tokens, k + 1) is not None:
            unit = read_unit(tokens, k + 1)
            n, d = value_of(unit.down, unit.up)          # 1 / the size
            out.append(Token("symbol", "*", t.line))
            out.append(Token("float", shown(n, d, False), t.line))
            k = unit.ends
            continue
        if declares_unit(tokens, k):
            k = read_unit(tokens, k).ends
            continue
        out.append(t)
        k += 1
    return out


def ends_value(token):
    return token.kind in ("name", "keyword", "int", "float") and token.text not in ("in", "order") or is_(token, ")")


def declares_unit(tokens, k):
    """Is k the unit of a declaration: a field, a param, a memory, or what a function gives back? It stands after a name or a type, with a space"""
    if k < 2 or not is_word(tokens[k]) or read_unit(tokens, k) is None or glued(tokens[k - 1], tokens[k]):
        return False
    ends = read_unit(tokens, k).ends
    after = tokens[ends] if ends < len(tokens) else None
    if after is None or not (after.kind in ("newline", "end") or any(is_(after, w) for w in (",", ")", "{", "}"))):
        return False
    before, two = tokens[k - 1], tokens[k - 2]
    if not is_word(before):
        return False
    if before.text in TYPES:                        # memory { speed = float m/s }   -> float m/s {   room for 9 float m
        return is_(two, "=") or is_(two, "->") or is_(two, "for") or two.kind == "int" and k >= 3 and is_(tokens[k - 3], "for")
    return before.kind == "name" and is_word(two) and (two.text in TYPES or two.kind == "name") and (k < 3 or any(is_(tokens[k - 3], w) for w in ("(", ",", "{", "many")) or tokens[k - 3].kind == "newline")


def declared(tokens, k):
    unit = read_unit(tokens, k)
    if unit.dim == TOO_HIGH:
        wrong(tokens[k].line, "this unit has too high a power")
    return unit.dim


class Found:
    """Everything that has a unit, in all files: fields of layouts, memories, constants, and what functions take and give"""
    def __init__(self, files):
        self.files = set(files)
        self.layouts = set()
        self.fields, self.memories, self.shapes, self.constants, self.functions = {}, {}, {}, {}, {}
        for file, tokens in files.items():
            for k in range(len(tokens) - 1):
                if tokens[k].text == "layout" and tokens[k].kind == "keyword" and is_word(tokens[k + 1]):
                    self.layouts.add(tokens[k + 1].text)
        for file, tokens in files.items():
            try:
                self.look(file, tokens)
            except CompileError as error:
                error.file = file
                raise

    def look(self, file, tokens):
        depth, inside, layout, k = 0, None, None, 0
        while k < len(tokens):
            t = tokens[k]
            if is_(t, "{") or is_(t, "}"):
                depth += 1 if t.text == "{" else -1
                if depth == 0:
                    inside = None
            elif depth == 0 and t.kind == "keyword" and t.text == "memory":
                inside = "memory"
            elif depth == 0 and t.kind == "keyword" and t.text == "layout" and k + 1 < len(tokens):
                inside, layout = "layout", tokens[k + 1].text
            elif depth == 0 and t.kind == "keyword" and t.text == "constant" and k + 3 < len(tokens) and is_(tokens[k + 2], "="):
                at = k + 3 + (1 if is_(tokens[k + 3], "-") else 0)
                number = number_at(tokens, at, False)
                if number is not None:
                    self.constants[(file, tokens[k + 1].text)] = number[3]
            elif depth == 0 and t.kind == "keyword" and t.text == "def" and k + 1 < len(tokens):
                self.function(file, tokens, k + 1)
            elif inside == "layout" and depth == 1 and declares_unit(tokens, k):
                self.fields[(layout, tokens[k - 1].text)] = declared(tokens, k)
            elif inside == "layout" and depth == 1 and is_word(t) and t.text in TYPES and k + 1 < len(tokens) and is_word(tokens[k + 1]):
                self.fields.setdefault((layout, tokens[k + 1].text), UNKNOWN)
            elif inside == "layout" and depth == 1 and is_word(t) and t.text in self.layouts and k + 1 < len(tokens) and is_word(tokens[k + 1]):
                self.shapes[("layout " + layout, tokens[k + 1].text)] = t.text
            elif inside == "memory" and depth == 1 and is_word(t) and k + 2 < len(tokens) and is_(tokens[k + 1], "="):
                at = k + 2
                if (is_(tokens[at], "room") or is_(tokens[at], "inbox")) and at + 2 < len(tokens) and is_(tokens[at + 1], "for"):
                    at += 2
                if tokens[at].kind == "int":
                    at += 1
                if at < len(tokens) and is_word(tokens[at]) and tokens[at].text in self.layouts:
                    self.shapes[(file, t.text)] = tokens[at].text
                elif at + 1 < len(tokens) and tokens[at].text in TYPES and declares_unit(tokens, at + 1):
                    self.memories[(file, t.text)] = declared(tokens, at + 1)
                else:
                    self.memories[(file, t.text)] = UNKNOWN
            k += 1

    def function(self, file, tokens, k):
        name, params, result, k = tokens[k].text, [], UNKNOWN, k + 2
        while k < len(tokens) and not is_(tokens[k], ")") and tokens[k].kind != "newline":
            if declares_unit(tokens, k):
                params.append((tokens[k - 1].text, declared(tokens, k), None))
                k = read_unit(tokens, k).ends - 1
            elif is_word(tokens[k]) and k + 1 < len(tokens) and (is_(tokens[k + 1], ",") or is_(tokens[k + 1], ")")) and tokens[k].text not in TYPES:
                shape = tokens[k - 1].text if is_word(tokens[k - 1]) and tokens[k - 1].text in self.layouts else None      # cart it: its fields have their units
                params.append((tokens[k].text, UNKNOWN, shape))
            k += 1
        while k < len(tokens) and not is_(tokens[k], "{") and tokens[k].kind != "newline":
            if declares_unit(tokens, k):
                result = declared(tokens, k)
            k += 1
        self.functions[(file, name)] = (params, result)


# Checking: one line at a time, with a pile of what is still to be done and a pile of values, as people do it on paper.
# A value is its unit and whether it is a sum that nobody put in ( ).

LOWEST = {"or": 1, "and": 2, "not": 3, "==": 4, "!=": 4, "<": 4, ">": 4, "<=": 4, ">=": 4, "+": 6, "-": 6, "*": 7, "/": 7}
OPEN, CALL, MINUS, NOT = "(", "call", "minus", "not"


class GiveUp(Exception):
    """This line has something that units do not follow: it is not checked"""


class Checker:
    def __init__(self, file, tokens, found):
        self.file, self.tokens, self.found = file, tokens, found
        self.locals = []                    # (name, unit, depth, layout or None): a cart that is given, or c = carts.0
        self.loops = []                     # (item, layout, depth)
        self.function = None

    def run(self):
        tokens, depth, k, in_memory, in_layout = self.tokens, 0, 0, False, False
        while k < len(tokens):
            t = tokens[k]
            begins = k == 0 or tokens[k - 1].kind == "newline" or is_(tokens[k - 1], "{") or is_(tokens[k - 1], "}")
            if is_(t, "{"):
                depth += 1
            elif is_(t, "}"):
                self.locals = [one for one in self.locals if one[2] < depth]
                self.loops = [one for one in self.loops if one[2] < depth]
                depth -= 1
                if depth == 0:
                    in_memory = in_layout = False
                    self.function = None
            elif depth == 0 and t.kind == "keyword" and t.text == "memory":
                in_memory = True
            elif depth == 0 and t.kind == "keyword" and t.text == "layout":
                in_layout = True
            elif depth == 0 and t.kind == "keyword" and t.text == "def" and k + 1 < len(tokens):
                self.begin_function(k + 1)
            elif begins and depth > 0 and not in_memory and not in_layout:
                self.line(k, depth)
            k += 1

    def begin_function(self, k):
        name = self.tokens[k].text
        self.function = (self.file, name)
        params, _ = self.found.functions.get(self.function, ([], UNKNOWN))
        self.locals = [(p, unit, 1, shape) for p, unit, shape in params]
        self.loops = []

    def ends(self, k):
        """Where this line ends: its line break, or a { or } outside ( )"""
        deep = 0
        while k < len(self.tokens):
            t = self.tokens[k]
            if t.kind in ("newline", "end") and deep <= 0:
                return k
            if (is_(t, "{") or is_(t, "}")) and deep <= 0:
                return k
            if is_(t, "("):
                deep += 1
            if is_(t, ")"):
                deep -= 1
            k += 1
        return k

    def line(self, k, depth):
        tokens, end = self.tokens, self.ends(k)
        word = tokens[k].text
        if word in ("in", "find") and tokens[k].kind == "keyword" or is_(tokens[k], "each"):
            self.loop(k, end, depth)
            return
        try:
            if is_(tokens[k], "return"):
                if k + 1 < end and self.function in self.found.functions:
                    wanted = self.found.functions[self.function][1]
                    unit, _ = self.value(k + 1, end)
                    if known(wanted) and known(unit) and unit != wanted:
                        wrong(tokens[k].line, f"this gives back {name_of(unit)}, and the function says {name_of(wanted)}")
                return
            if is_(tokens[k], "when") or is_(tokens[k], "until"):
                self.value(k + 1, end)
                return
            if is_(tokens[k], "repeat") and k + 1 < end and is_(tokens[k + 1], "until"):
                self.value(k + 2, end)
                return
            gives = -1
            deep = 0
            for i in range(k, end):
                if is_(tokens[i], "("):
                    deep += 1
                elif is_(tokens[i], ")"):
                    deep -= 1
                elif is_(tokens[i], "=") and deep == 0 and gives < 0:
                    gives = i
            if gives > k:
                self.gives(k, gives, end, depth)
            elif is_word(tokens[k]) and tokens[k].kind == "name":
                self.value(k, end)
        except GiveUp:
            pass

    def loop(self, k, end, depth):
        """each carts as it, in order tokens as one, find x as it, take last of x as here: a name for one item of a memory"""
        tokens = self.tokens
        if is_(tokens[k], "each"):                  # each cars as it for 0.01 s: the step is a time
            for i in range(k, end - 1):
                if is_(tokens[i], "for") and tokens[i + 1].kind in ("int", "float"):
                    unit = number_at(tokens, i + 1, False)[3]
                    if known(unit) and unit != packed(SECOND):
                        wrong(tokens[i].line, f"the step of an each ... for is a time, in s, and this is in {name_of(unit)}")
        for i in range(k, end - 1):
            if is_(tokens[i], "as") and is_word(tokens[i + 1]):
                at = i - 1
                while at > k and not any(is_(tokens[at], w) for w in ("each", "order", "find", "of")):
                    at -= 1
                layout = self.shape_of(at + 1, i)
                if layout is not None:
                    self.loops.append((tokens[i + 1].text, layout, depth + 1, tokens[k].text == "each"))
                return

    def shape_of(self, a, b):
        """The layout of the memory written from a to b: carts, main.carts, x.cars"""
        tokens = self.tokens
        if b == a + 1:
            return self.found.shapes.get((self.file, tokens[a].text))
        if b == a + 3 and is_(tokens[a + 1], ".") and tokens[a].text in self.found.files:
            return self.found.shapes.get((tokens[a].text, tokens[a + 2].text))
        return None

    def gives(self, k, at, end, depth):
        """x = ..., it.place = ..., carts.i.place = ...: what is there and what comes in have to fit"""
        tokens = self.tokens
        unit, _ = self.value(at + 1, end)
        sized, unit = unit, plain(unit)
        if at == k + 2 and is_(tokens[k + 1], "'") and tokens[k].kind == "name":           # place' = it.speed: how fast place changes, in each ... for
            there, found = self.path(k, k + 1)
            if found and known(there):
                there = self.per_second(there, tokens[k].line)
                self.meets(sized, there)
                if known(unit) and there != unit:
                    wrong(tokens[k].line, f"this gives {name_of(unit)} to {tokens[k].text}', which is in {name_of(there)}")
            return
        if at == k + 1 and tokens[k].kind == "name":
            name = tokens[k].text
            for i in range(len(self.locals) - 1, -1, -1):
                if self.locals[i][0] == name:
                    there = self.locals[i][1]
                    self.meets(sized, there)
                    if there == ANY:
                        self.locals[i] = (name, unit, *self.locals[i][2:])
                    elif known(there) and known(unit) and there != unit:
                        wrong(tokens[k].line, f"this gives {name_of(unit)} to something in {name_of(there)}")
                    return
            there, found = self.path(k, at)
            if found:
                self.meets(sized, there)
                if known(there) and known(unit) and there != unit:
                    wrong(tokens[k].line, f"this gives {name_of(unit)} to something in {name_of(there)}")
                return
            self.locals.append((name, unit, depth, self.shape_given(at + 1, end)))
            return
        there, found = self.path(k, at)
        if found:
            self.meets(sized, there)
        if found and known(there) and known(unit) and there != unit:
            wrong(tokens[k].line, f"this gives {name_of(unit)} to something in {name_of(there)}")

    def shape_given(self, k, end):
        """c = carts.0, c = it, c = me: the layout of what c gets, so that c.place has the unit of place. None if it is no layout"""
        if k >= end or self.tokens[k].kind not in ("name", "keyword"):
            return None
        _, ends, _ = self.name(k)
        return self.layout if ends == end else None

    def meets(self, sized, unit):
        """4.7u next to something in m: that is nearly always a unit that is missing"""
        if is_sized(sized) and known(unit):
            k = SIZED - sized
            word = self.tokens[k].text + self.tokens[k + 1].text
            wrong(self.tokens[k].line, f"{word} has a size but no unit, and it meets {name_of(unit)}: write {word} {name_of(unit)} if that is what it is")

    def per_second(self, unit, line):
        return divided(unit, packed(SECOND), line)

    def path(self, k, end):
        """The unit of a name with dots, from k to end exactly, and whether that name was found at all"""
        unit, ends, found = self.name(k)
        if ends != end:
            return UNKNOWN, False
        return unit, found

    def name(self, k):
        """A name with dots behind it, beginning at k: (unit, where it ends, whether it was found). x.(i + 1) is skipped"""
        tokens, file = self.tokens, self.file
        first = tokens[k].text
        k_end = self.skip_path(k)
        parts = [tokens[i].text for i in range(k, k_end) if not is_(tokens[i], ".")]
        unit, layout, found, at = UNKNOWN, None, False, 1
        local = [one for one in self.locals if one[0] == first]
        loop = [one for one in self.loops if one[0] == first]
        own = [one for one in self.loops if one[3] and (one[1], first) in self.found.fields]
        if local and local[-1][3] is not None:
            layout, found = local[-1][3], True
        elif local:
            unit, found = local[-1][1], True
        elif first == "me" and self.loops:
            layout, found = self.loops[-1][1], True
        elif loop:
            layout, found = loop[-1][1], True
        elif own:
            unit, found = self.found.fields[(own[-1][1], first)], True
        elif (file, first) in self.found.memories:
            unit, found = self.found.memories[(file, first)], True
        elif (file, first) in self.found.shapes:
            layout, found = self.found.shapes[(file, first)], True
        elif (file, first) in self.found.constants:
            unit, found = self.found.constants[(file, first)], True
        elif first in self.found.files and len(parts) > 1:
            other, at = parts[1], 2
            if (first, other) in self.found.memories:
                unit, found = self.found.memories[(first, other)], True
            elif (first, other) in self.found.shapes:
                layout, found = self.found.shapes[(first, other)], True
            elif (first, other) in self.found.constants:
                unit, found = self.found.constants[(first, other)], True
            else:
                found = True
        for part in parts[at:]:                     # carts.i.place, it.place, here.x, xs.i: an index or x keeps what it was
            if layout is not None and ("layout " + layout, part) in self.found.shapes:
                layout = self.found.shapes[("layout " + layout, part)]
            elif layout is not None and (layout, part) in self.found.fields:
                unit, layout = self.found.fields[(layout, part)], None
        self.layout = layout                        # what is left, when the name is a cart and not a number
        if layout is not None:
            unit = UNKNOWN
        return unit, k_end, found

    def skip_path(self, k):
        tokens = self.tokens
        k += 1
        while k + 1 < len(tokens) and is_(tokens[k], "."):
            if is_(tokens[k + 1], "("):
                deep, k = 0, k + 1
                while k < len(tokens):
                    deep += 1 if is_(tokens[k], "(") else -1 if is_(tokens[k], ")") else 0
                    k += 1
                    if deep == 0:
                        break
            elif tokens[k + 1].kind in ("name", "keyword", "int"):
                k += 2
            else:
                break
        return k

    def value(self, k, end):
        """The unit of what is written from k to end, with a pile of work and a pile of values"""
        tokens = self.tokens
        work, values, calls = [], [], []           # calls: [function, params, how many values were given, line]
        wants_value = True
        while True:
            t = tokens[k] if k < end else None
            if wants_value:
                if t is None:
                    raise GiveUp
                if is_(t, "("):
                    work.append(OPEN)
                    k += 1
                elif is_(t, "-"):
                    work.append(MINUS)
                    k += 1
                elif is_(t, "not"):
                    work.append(NOT)
                    k += 1
                elif t.kind in ("int", "float"):
                    ends, _, _, unit, _ = number_at(tokens, k, False)
                    values.append((SIZED - k if unit == ANY and ends > k + 1 else unit, False))
                    k = ends
                    wants_value = False
                elif t.kind == "text":
                    values.append((UNKNOWN, False))
                    k += 1
                    wants_value = False
                elif is_(t, "true") or is_(t, "false"):
                    values.append((ANY, False))
                    k += 1
                    wants_value = False
                elif is_word(t):
                    k, pushed = self.word(k, end, work, values, calls)
                    wants_value = not pushed
                else:
                    raise GiveUp
                continue
            if t is None:
                while work:
                    if work[-1] in (OPEN, CALL):
                        raise GiveUp
                    self.apply(work.pop(), values)
                if len(values) != 1:
                    raise GiveUp
                return values[0]
            if t.kind == "symbol" and t.text in LOWEST or is_(t, "and") or is_(t, "or"):
                rank = LOWEST[t.text]
                while work and work[-1] not in (OPEN, CALL) and rank_of(work[-1]) >= rank:
                    self.apply(work.pop(), values)
                work.append((t.text, t.line))
                k += 1
                wants_value = True
            elif is_(t, "in") and read_unit(tokens, k + 1) is not None:
                while work and work[-1] not in (OPEN, CALL) and rank_of(work[-1]) > 5:
                    self.apply(work.pop(), values)
                unit = read_unit(tokens, k + 1)
                if unit.dim == TOO_HIGH:
                    wrong(t.line, "this unit has too high a power")
                there, is_sum = values.pop()
                if is_sum:
                    wrong(t.line, f"put the sum in ( ) first: (a + b) in {tokens[k + 1].text}")
                if known(there) and there != unit.dim:
                    wrong(t.line, f"this is in {name_of(there)}, so it cannot be in {name_of(unit.dim)}")
                values.append((ANY, False))
                k = unit.ends
            elif is_(t, ","):
                while work and work[-1] not in (OPEN, CALL):
                    self.apply(work.pop(), values)
                if not work or work[-1] != CALL:
                    raise GiveUp
                self.given(calls[-1], values.pop())
                k += 1
                wants_value = True
            elif is_(t, ")"):
                while work and work[-1] not in (OPEN, CALL):
                    self.apply(work.pop(), values)
                if not work:
                    raise GiveUp
                if work.pop() == OPEN:
                    unit, _ = values.pop()
                    values.append((unit, False))
                else:
                    call = calls.pop()
                    self.given(call, values.pop())
                    values.append((self.result(call), False))
                k += 1
            else:
                raise GiveUp

    def word(self, k, end, work, values, calls):
        """A name: a call, a slope, or a memory, a field, a variable"""
        tokens, file = self.tokens, self.file
        name, at = tokens[k].text, k + 1
        key = (file, name)
        if at + 1 < end and is_(tokens[at], ".") and is_word(tokens[at + 1]) and name in self.found.files and at + 2 < end and is_(tokens[at + 2], "("):
            key, at = (name, tokens[at + 1].text), at + 2
        if at < end and is_(tokens[at], "'"):
            over = []
            while at < end and is_(tokens[at], "'"):
                if at + 1 < end and tokens[at + 1].kind == "name":
                    over.append(tokens[at + 1].text)
                    at += 2
                else:
                    over.append(None)
                    at += 1
            if (at >= end or not is_(tokens[at], "(")) and over == [None]:        # place': how fast place changes, in each ... for
                unit, ends, _ = self.name(k)
                if ends != k + 1:
                    raise GiveUp
                values.append((self.per_second(unit, tokens[k].line) if known(unit) else unit, False))
                return at, True
            if at >= end or not is_(tokens[at], "("):
                raise GiveUp
            return self.begin_call(key, at, over, tokens[k].line, work, values, calls)
        if at < end and is_(tokens[at], "("):
            return self.begin_call(key, at, None, tokens[k].line, work, values, calls)
        unit, ends, _ = self.name(k)
        values.append((unit, False))
        return ends, True

    def begin_call(self, key, at, over, line, work, values, calls):
        tokens = self.tokens
        if at + 1 < len(tokens) and is_(tokens[at + 1], ")"):
            values.append((self.result([key, over, 0, line]), False))
            return at + 2, True
        work.append(CALL)
        calls.append([key, over, 0, line])
        return at + 1, False

    def given(self, call, value):
        """One more value for a function: does it fit what the function takes?"""
        key, over, i, line = call[:4]
        unit = plain(value[0])
        call[2] = i + 1
        call.append(unit)
        if key in self.found.functions and over is None:
            params = self.found.functions[key][0]
            if i < len(params):
                wanted = params[i][1]
                if known(wanted) and known(unit) and unit != wanted:
                    wrong(line, f"{key[1]} wants {name_of(wanted)} for {params[i][0]}, and this gives {name_of(unit)}")
        if key[1] == "vec3" and i > 0 and known(call[4]) and known(unit) and unit != call[4]:
            wrong(line, f"a vec3 has one unit: this has {name_of(call[4])} and {name_of(unit)}")

    def result(self, call):
        key, over, line = call[0], call[1], call[3]
        given = call[4:]
        name = key[1]
        if key[0] == self.file and over is None:
            if name in ("as_float", "as_int", "as_double", "as_int64", "rest") and given:
                return given[0] if given[0] != ANY else ANY
            if name == "vec3" and given:
                units = [u for u in given if known(u)]
                return units[0] if units else (ANY if all(u == ANY for u in given) else UNKNOWN)
            if name == "luck":
                return ANY
            if name == "root" and len(given) == 1:
                unit = given[0]
                if not known(unit):
                    return unit
                powers = powers_of(unit)
                if any(p % 2 for p in powers):
                    wrong(line, f"the root of {name_of(unit)} has no unit")
                return packed([p // 2 for p in powers])
        if key not in self.found.functions:
            return UNKNOWN
        params, unit = self.found.functions[key]
        if over is None or not known(unit):
            return unit
        for one in over:
            if one is None:
                if len(params) != 1:
                    return UNKNOWN
                one = params[0][0]
            wanted = [u for p, u, _ in params if p == one]
            if not wanted or not known(wanted[0]):
                return UNKNOWN
            unit = divided(unit, wanted[0], line)
        return unit

    def apply(self, op, values):
        if op in (MINUS, NOT):
            unit, is_sum = values.pop()
            values.append((unit if op == MINUS else ANY, is_sum if op == MINUS else False))
            return
        text, line = op
        b, _ = values.pop()
        a, _ = values.pop()
        if text in ("+", "-", "==", "!=", "<", ">", "<=", ">="):
            self.meets(a, b)
            self.meets(b, a)
            a, b = plain(a), plain(b)
            if known(a) and known(b) and a != b:
                what = "adds" if text == "+" else "takes" if text == "-" else "compares"
                link = "from" if text == "-" else "to"
                first, second = (b, a) if text == "-" else (a, b)
                wrong(line, f"this {what} {name_of(first)} {link} {name_of(second)}, and that cannot be: both need the same unit")
            if text in ("+", "-"):
                values.append((a if known(a) else b if known(b) else UNKNOWN if UNKNOWN in (a, b) else ANY, True))
            else:
                values.append((ANY, False))
        elif text in ("and", "or"):
            values.append((ANY, False))
        elif text == "*":
            values.append((multiplied(plain(a), plain(b), line), False))
        else:
            values.append((divided(plain(a), plain(b), line), False))


def rank_of(op):
    return 8 if op == MINUS else 3 if op == NOT else LOWEST[op[0]]


def known(unit):
    return unit >= 0


def multiplied(a, b, line):
    if UNKNOWN in (a, b):
        return UNKNOWN
    if a == ANY:
        return b
    if b == ANY:
        return a
    powers = [x + y for x, y in zip(powers_of(a), powers_of(b))]
    if not fits(powers):
        wrong(line, "this unit gets too high a power")
    return packed(powers)


def divided(a, b, line):
    if UNKNOWN in (a, b):
        return UNKNOWN
    if b == ANY:
        return a
    if a == ANY:
        a = NONE
    powers = [x - y for x, y in zip(powers_of(a), powers_of(b))]
    if not fits(powers):
        wrong(line, "this unit gets too high a power")
    return packed(powers)


def unit_words(tokens):
    """Every word that is a unit here, and what it is: for an editor, that shows it when you point at it"""
    found, k, depth, in_memory = [], 0, 0, False
    while k < len(tokens):
        t = tokens[k]
        if is_(t, "{") or is_(t, "}"):
            depth += 1 if t.text == "{" else -1
            in_memory = in_memory and depth > 0
        elif depth == 0 and t.kind == "keyword" and t.text == "memory":
            in_memory = True
        begins = None
        if t.kind in ("int", "float"):
            at = k + 1
            if at < len(tokens) and is_word(tokens[at]) and glued(t, tokens[at]):
                at += 1
            if not in_memory_count(tokens, k, in_memory) and read_unit(tokens, at) is not None and not glued(tokens[at - 1], tokens[at]):
                begins = at
        elif is_(t, "in") and k > 0 and ends_value(tokens[k - 1]) and read_unit(tokens, k + 1) is not None:
            begins = k + 1
        elif declares_unit(tokens, k):
            begins = k
        if begins is None:
            k += 1
            continue
        ends = read_unit(tokens, begins).ends
        for i in range(begins, ends):
            if is_word(tokens[i]):
                size, powers = unit_word(tokens[i].text)
                n, d = value_of(size, (1, 0))
                size, name = shown(n, d, True), name_of(packed(powers))
                found.append((tokens[i], name if size == "1" else f"{size} {name}"))
        k = ends
    return found
