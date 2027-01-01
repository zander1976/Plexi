"""Step 1a, too: memory of bits.     on = 8000 bit

It means exactly the same as `8000 bool`, only 32 of them are in one int. So who writes a program thinks about one, and what comes out of here does 32 at once:

    each on as x at i {                     each on as word_of_x at row_of_x {
        a = i / many * many                     i = row_of_x * 32
        b = a + i                               ... the ints stay as they are: this is where 32 begin
        x = left.b and not right.i              word_of_x = both_bits(<32 of left>, different_bits(<32 of right>, -1))
    }                                       }

That works if the 32 next to each other look at 32 that are next to each other too, or all at the same one. So every int gets a kind: `same` for all 32, `begins` if it is
same and can be divided by 32, `next` if it is one more for each of the 32, and `begun` if that begins at the beginning of an int. Anything else is `other`, and then the
32 are done one after the other. That is always right, and slow. ./plexi check says which ones those are.

Counting works too:    count i below 320 { when on.i and not off.i { n = n + 1 } }     adds how many of 32 bits are on.

Words in, words out. Nobody behind this knows about bits. selfhost/bits.plexi does the same job in plexi itself."""
from .errors import CompileError
from .lexer import Token, lex

SAME, BEGINS, NEXT, BEGUN, OTHER = "same", "begins", "next", "begun", "other"
COMPARES = ("<", ">", "<=", ">=", "==", "!=")
HELP = """def all_if_bits(bool b_yes) -> int { b_1 = 0
when b_yes { b_1 = -1 }
return b_1 }
def how_many_bits(int b_n) -> int { b_n = b_n - both_bits(shifted(b_n, -1), 1431655765)
b_n = both_bits(b_n, 858993459) + both_bits(shifted(b_n, -2), 858993459)
b_n = both_bits(b_n + shifted(b_n, -4), 252645135)
return shifted(b_n * 16843009, -24) }
def bits_from_bits(int b_k) -> int { b_1 = -1
when b_k > 31 { b_1 = 0 }
when b_k > 0 and b_k < 32 { b_1 = shifted(-1, b_k) }
return b_1 }
def bits_at_least(int b_e, int b_k) -> int { b_1 = -1
when b_k > b_e { b_1 = 0
when b_k - 32 < b_e { b_1 = shifted(-1, b_k - b_e) } }
return b_1 }
"""


class No(Exception):
    """These 32 cannot be done at once, and why"""


def is_name(token):
    return token.kind in ("name", "keyword")


def is_sign(token, text):
    return token.kind == "symbol" and token.text == text


def mix(line, *parts):
    out = []
    for part in parts:
        if isinstance(part, str):
            new = [Token(t.kind, t.text, line) for t in lex(part)[:-1]]
            out += new[:-1] if new and new[-1].kind == "newline" and not part.endswith("\n") else new
        elif isinstance(part, Token):
            out.append(part)
        else:
            out += part
    return out


def has_bits(files):
    return any(t.text == "bit" and is_name(t) and k and tokens[k - 1].kind in ("int", "name") for tokens in files.values() for k, t in enumerate(tokens[:-1]) if not is_sign(tokens[k + 1], "("))


def needed(tokens, places):
    """Without the lines a = ... and int_of_a = ... that nobody asks for any more"""
    while True:
        begins = [k for k, t in enumerate(tokens) if (t.text.startswith("int_of_") or t.text in places) and k and k + 1 < len(tokens) and is_sign(tokens[k + 1], "=") and tokens[k - 1].kind == "newline"]
        asked = {t.text for k, t in enumerate(tokens) if k not in begins}
        for k in reversed(begins):
            if tokens[k].text not in asked:
                stop = next(j for j in range(k, len(tokens) + 1) if j == len(tokens) or tokens[j].kind == "newline")
                tokens = tokens[:k - 1] + tokens[stop:]
                break
        else:
            return tokens


class Bits:
    def __init__(self, files, slow=None):
        self.files, self.slow = files, slow if slow is not None else []
        self.memories, self.constants, self.functions, self.wide, self.used, self.number = {}, {}, {}, {}, set(), 0
        for file, tokens in files.items():
            self.look(file, tokens)

    def look(self, file, tokens):
        mine, depth, inside = self.memories.setdefault(file, {}), 0, None
        for at, token in enumerate(tokens):
            if token.kind == "symbol" and token.text in "{}":
                depth += 1 if token.text == "{" else -1
                inside = inside if depth else None
            elif depth == 0 and token.kind == "keyword" and token.text == "memory":
                inside = "memory"
            elif depth == 0 and token.kind == "keyword" and token.text == "constant" and is_sign(tokens[at + 2], "=") and tokens[at + 3].kind == "int":
                self.constants[file, tokens[at + 1].text] = int(tokens[at + 3].text)
            elif depth == 0 and token.kind == "keyword" and token.text == "def" and is_sign(tokens[at + 2], "("):
                self.functions[file, tokens[at + 1].text] = at
            elif inside == "memory" and depth == 1 and token.text == "bit" and is_name(token) and not is_sign(tokens[at + 1], "="):      # bit = int is a memory called bit
                if tokens[at - 1].kind != "int" or not is_sign(tokens[at - 2], "="):
                    raise CompileError(token.line, "bits are always there, so say only how many: on = 8000 bit")
                mine[tokens[at - 3].text] = int(tokens[at - 1].text)

    def run(self):
        out = {}
        for file in self.files:
            try:
                out[file] = self.file(file)
            except CompileError as error:
                error.file = file
                raise
        for (file, name), text in self.wide.items():
            out[file][-1:-1] = text
        for file in self.used:
            out[file][-1:-1] = mix(out[file][-1].line, HELP)
        return out

    # One file, one word after the other

    def file(self, file):
        self.now, self.tokens = file, self.files[file]
        out, depth, inside, begins = [], 0, "", 0
        at = 0
        while at < len(self.tokens):
            token = self.tokens[at]
            if token.kind == "symbol" and token.text in "{}":
                depth += 1 if token.text == "{" else -1
            if depth == 0 and token.kind == "keyword" and token.text in ("memory", "def", "when") or depth == 0 and token.text in ("story", "contract"):
                inside, begins = token.text, at
            if inside == "memory" and depth == 1 and token.text == "bit" and is_name(token) and self.tokens[at - 1].kind == "int":
                many = int(self.tokens[at - 1].text)
                out[-1] = Token("int", str((many + 31) // 32), out[-1].line)
                out.append(Token("name", "int", token.line))
                at += 1
            elif depth > 0 and inside != "memory" and self.memories_here():
                new, at = self.word(at, begins)
                out += new
            else:
                out.append(token)
                at += 1
        for name in self.memories[file]:
            line = self.tokens[-1].line
            many = self.memories[file][name]
            words = (many + 31) // 32
            out[-1:-1] = mix(line, f"def bit_of_{name}(int b_i) -> bool {{ b_1 = shifted(b_i, -5)\n{f'when b_i >= {many} {{ b_1 = -1 }}' if many % 32 else ''}\nreturn both_bits(shifted({name}.b_1, 0 - rest(b_i, 32)), 1) == 1 }}\n",
                             f"def bits_of_{name}(int b_i) -> int {{ b_1 = b_i / 32\nb_2 = rest(b_i, 32)\nb_3 = shifted({name}.b_1, 0 - b_2)\nwhen b_2 > 0 and b_1 < {words - 1} {{ b_4 = b_1 + 1\nb_3 = b_3 with shifted({name}.b_4, 32 - b_2) }}\nreturn b_3 }}\n")
        return out

    def memories_here(self):
        return any(self.memories.values())

    def bit_at(self, at, tokens=None):
        """on.k or gates.on.k: (file, memory, the word for which one, where it ends). None: this is something else"""
        tokens = tokens or self.tokens
        if not is_name(tokens[at]) or at and is_sign(tokens[at - 1], "."):
            return None
        file, name, end = self.now, tokens[at].text, at + 1
        if name not in self.memories[file]:
            if not (name in self.memories and is_sign(tokens[at + 1], ".") and tokens[at + 2].text in self.memories[name]):
                return None
            file, name, end = name, tokens[at + 2].text, at + 3
        if not is_sign(tokens[end], ".") or not (is_name(tokens[end + 1]) or tokens[end + 1].kind == "int"):
            return file, name, None, end
        return file, name, tokens[end + 1], end + 2

    def begins_line(self, at):
        return self.tokens[at - 1].kind == "newline" or self.tokens[at - 1].kind == "symbol" and self.tokens[at - 1].text in "{}"

    def called(self, file, name):
        return name if file == self.now else f"{file}.{name}"

    def word(self, at, begins):
        token = self.tokens[at]
        first = self.begins_line(at)
        if first and token.text == "each" and token.kind == "name" and is_name(self.tokens[at + 1]):
            if self.tokens[at + 1].text in self.memories[self.now]:
                return self.each(at, begins)
        if first and token.kind == "keyword" and token.text == "count" and is_name(self.tokens[at + 1]):
            new = self.count(at, begins)
            if new:
                return new
        if token.text == "count" and is_sign(self.tokens[at + 1], "("):
            found = self.bit_at(at + 2)
            if found and found[2] is None and is_sign(self.tokens[found[3]], ")"):
                return mix(token.line, str(self.memories[found[0]][found[1]])), found[3] + 1
        found = self.bit_at(at)
        if not found:
            return [token], at + 1
        file, name, which, end = found
        if which is None:
            before = self.tokens[at - 1].text
            if before in ("save", "load") or self.tokens[begins].text == "contract":
                return self.tokens[at:end], end
            raise CompileError(token.line, f"'{name}' are bits, 32 in one int. So look at one of them, like {name}.i, or go through all with each")
        if first and is_sign(self.tokens[end], "="):
            stop = self.line_end(end)
            self.number += 1
            n, line = self.number, token.line
            if file != self.now:
                raise CompileError(line, f"only the file {file} can change '{name}'")
            value = self.plain(end + 1, stop, begins)
            many = self.memories[file][name]                # shifted, so -5 is not in int 0 but nowhere, and it says so
            over = mix(line, "when ", which, f" >= {many} {{ word_bit_{n} = -1 }}\n") if many % 32 else ""
            return mix(line, f"is_bit_{n} = ", value, f"\nword_bit_{n} = shifted(", which, f", -5)\n", over, f"{name}.word_bit_{n} = {name}.word_bit_{n} without bit(rest(", which, f", 32))\nwhen is_bit_{n} {{ {name}.word_bit_{n} = {name}.word_bit_{n} with bit(rest(", which, ", 32)) }"), stop
        return mix(token.line, self.called(file, f"bit_of_{name}"), "(", which, ")"), end

    def plain(self, at, stop, begins):
        """These words, one bit at a time"""
        out = []
        while at < stop:
            new, at = self.word(at, begins)
            out += new
        return out

    def line_end(self, at):
        """Where this line ends. A } on the same line ends it too"""
        while self.tokens[at].kind not in ("newline", "end") and not is_sign(self.tokens[at], "}"):
            at += 1
        return at

    def block_end(self, opens):
        deep, at = 1, opens + 1
        while deep:
            if self.tokens[at].kind == "end":
                raise CompileError(self.tokens[opens].line, "this { has no }")
            deep += {"{": 1, "}": -1}.get(self.tokens[at].text, 0) if self.tokens[at].kind == "symbol" else 0
            at += 1
        return at - 1

    # each

    def each(self, at, begins):
        tokens, line, name = self.tokens, self.tokens[at].line, self.tokens[at + 1].text
        many, k = self.memories[self.now][name], at + 2
        if tokens[k].text != "as":
            raise CompileError(line, f"give one of these a name: each {name} as x")
        item, k = tokens[k + 1], k + 2
        if tokens[k].text == "and":
            raise CompileError(line, "bits do not go along with others. Ask for theirs with a number: at i")
        index = None
        if tokens[k].text == "at" and is_name(tokens[k]):
            index, k = tokens[k + 1], k + 2
        where = None
        if tokens[k].text == "where":
            where, k = k + 1, k + 1
        while not is_sign(tokens[k], "{"):
            k += 1
        opens, closes = k, self.block_end(k)
        i = index or mix(line, f"index_of_{item.text}")[0]
        row, x = f"row_of_{item.text}", item.text
        limits = self.limits(where, opens, index.text) if where and index else None
        before, rows = [], []
        if limits:
            self.number += 1
            n = self.number
            before = mix(line, f"low_bit_{n} = ", limits[0] or "0", f"\nhigh_bit_{n} = ", limits[1] or str(many), f"\nfirst_bit_{n} = low_bit_{n} / 32\nbehind_bit_{n} = (high_bit_{n} + 31) / 32\n")
            rows = mix(line, f" where {row} >= first_bit_{n} and {row} < behind_bit_{n}")
        head = mix(line, before, "each ", tokens[at + 1], f" as word_of_{x} at {row}", rows, f" {{\n")
        try:
            wide = Wide(self, begins, i.text, BEGUN, {x})
            body = wide.block(opens + 1, closes)
            mask, asks = "", []
            if where and not limits:
                mask, asks = f"asks_of_{x}", mix(line, f"asks_of_{x} = ", wide.bool(where, opens), "\n")
                if many % 32:
                    asks = mix(line, f"asks_of_{x} = both_bits(different_bits(bits_from_bits({many} - {row} * 32), -1), ", wide.bool(where, opens), ")\n")
            elif limits:
                mask = f"both_bits(bits_from_bits(low_bit_{n} - {row} * 32), different_bits(bits_from_bits(high_bit_{n} - {row} * 32), -1))"
            elif many % 32:
                mask = f"different_bits(bits_from_bits({many} - {row} * 32), -1)"
            self.used.add(self.now)
            done = mix(line, head, needed(mix(line, "\n", i, f" = {row} * 32\nint_of_{i.text} = {row}\n{x}_in_32 = word_of_{x}\n", asks, body), wide.places()), "\n",
                       f"mask_of_{x} = {mask}\nword_of_{x} = both_bits({x}_in_32, mask_of_{x}) with both_bits(word_of_{x}, different_bits(mask_of_{x}, -1))\n}}" if mask else f"word_of_{x} = {x}_in_32\n}}")
            return done, closes + 1
        except No as why:
            self.slow.append((self.now, line, str(why)))
        asks = (mix(line, i, f" < {many}") if many % 32 else []) + (mix(line, " and " if many % 32 else "", "(", self.plain(where, opens, begins), ")") if where else [])
        asks, close = (mix(line, "when ", asks, " {\n"), "\n}") if asks else ([], "")
        body = self.plain(opens + 1, closes, begins)
        for k in range(len(body) - 3, 0, -1) if index else ():      # i / 256 is the same for all of these 32: row / 8
            if body[k].text == index.text and is_sign(body[k + 1], "/") and body[k - 1].text not in (".", "*", "/"):
                stop = k + 3
                while is_name(body[k + 2]) and stop + 1 < len(body) and is_sign(body[stop], "."):
                    stop += 2
                value = self.fixed(body[k + 2:stop])
                if value and value > 0 and value % 32 == 0:
                    body[k:stop] = mix(line, f"({row} / {value // 32})")
        return mix(line, head, f"all_of_{x} = word_of_{x}\ncount lane_of_{x} below 32 {{\n", i, f" = {row} * 32 + lane_of_{x}\n", asks, item,
                   f" = both_bits(shifted(word_of_{x}, 0 - lane_of_{x}), 1) == 1\n", body, f"\nall_of_{x} = all_of_{x} without bit(lane_of_{x})\nwhen ", item, f" {{ all_of_{x} = all_of_{x} with bit(lane_of_{x}) }}{close}\n}}\nword_of_{x} = all_of_{x}\n}}"), closes + 1

    def limits(self, at, end, index):
        """i >= a and i < b: (a, b) as words. None: it asks something else"""
        parts, deep, start = [], 0, at
        for k in range(at, end + 1):
            deep += {"(": 1, ")": -1}.get(self.tokens[k].text, 0) if self.tokens[k].kind == "symbol" else 0
            if k == end or deep == 0 and self.tokens[k].text == "and":
                parts.append(self.tokens[start:k])
                start = k + 1
            elif deep == 0 and self.tokens[k].text in ("or", "not"):
                return None
        low, high = None, None
        for part in parts:
            if len(part) < 3 or part[0].text != index or any(t.text in COMPARES + (index,) for t in part[2:]):
                return None
            sign, limit = part[1].text, part[2:]
            if sign in (">=", ">") and low is None:
                low = mix(part[0].line, "(", limit, ")", "" if sign == ">=" else " + 1")
            elif sign in ("<", "<=") and high is None:
                high = mix(part[0].line, "(", limit, ")", "" if sign == "<" else " + 1")
            else:
                return None
        return low, high

    # count i below 320 { when on.i { n = n + 1 } }

    def count(self, at, begins):
        tokens, line = self.tokens, self.tokens[at].line
        if tokens[at + 2].text != "below":
            return None
        k = at + 3
        while not is_sign(tokens[k], "{"):
            if tokens[k].kind in ("newline", "end"):
                return None
            k += 1
        many = self.fixed(tokens[at + 3:k])
        closes = self.block_end(k)
        if not any(self.bit_at(j) for j in range(k, closes)):
            return None
        i = tokens[at + 1]
        try:
            wide = Wide(self, begins, i.text, BEGUN, set(), at)
            body = wide.block(k + 1, closes)
            if not wide.counted:
                raise No("nothing is counted here")
            for name, *spots in wide.adds:
                if any(is_name(tokens[j]) and tokens[j].text == name and not any(j in other[1:] for other in wide.adds) for j in range(k, closes)):
                    raise No(f"'{name}' is counted, and looked at too")
            if many is None or many % 32:
                raise No("it can only do 32 at once if there are 32, 64, 96... to count")
        except No as why:
            if not any(t.text in ("each", "count") and self.begins_line(j) for j, t in enumerate(tokens[k:closes], k) if is_name(t)):
                self.slow.append((self.now, line, str(why)))
            return None
        self.used.add(self.now)
        return mix(line, f"count row_of_{i.text} below {many // 32} {{\n", needed(mix(line, "\n", i, f" = row_of_{i.text} * 32\nint_of_{i.text} = row_of_{i.text}\n", body), wide.places()), "\n}"), closes + 1

    def fixed(self, tokens):
        """What is always the same number, or None"""
        value = Sum(self, tokens, lambda name: None).all()
        return value[1]


class Sum:
    """What kind is this int? (kind, its value if that is always the same)"""
    def __init__(self, bits, tokens, kind_of):
        self.bits, self.tokens, self.kind_of, self.at = bits, list(tokens), kind_of, 0

    def now(self):
        return self.tokens[self.at].text if self.at < len(self.tokens) else ""

    def take(self):
        self.at += 1
        return self.tokens[self.at - 1]

    def all(self):
        if not self.tokens:
            return OTHER, None
        found = self.plus()
        return found if self.at == len(self.tokens) else (OTHER, None)

    @staticmethod
    def of(value):
        return (BEGINS if value % 32 == 0 else SAME), value

    def plus(self):
        left = self.times()
        while self.now() in ("+", "-") and self.at < len(self.tokens):
            sign = self.take().text
            right = self.times()
            if left[1] is not None and right[1] is not None:
                left = self.of(left[1] + right[1] if sign == "+" else left[1] - right[1])
                continue
            a, b = left[0], right[0]
            if OTHER in (a, b) or b in (NEXT, BEGUN) and (sign == "-" or a in (NEXT, BEGUN)):
                left = OTHER, None
            elif a in (NEXT, BEGUN) or b in (NEXT, BEGUN):
                left = (BEGUN if {a, b} == {BEGUN, BEGINS} else NEXT), None
            else:
                left = (BEGINS if a == b == BEGINS else SAME), None
        return left

    def times(self):
        left = self.one()
        while self.now() in ("*", "/") and self.at < len(self.tokens):
            sign = self.take().text
            right = self.one()
            a, b = left[0], right[0]
            if left[1] is not None and right[1] is not None and (sign == "*" or right[1]):
                left = self.of(left[1] * right[1] if sign == "*" else int(left[1] / right[1]))
            elif sign == "/" and a == BEGUN and b == BEGINS and right[1]:
                left = SAME, None                       # 32 that begin at a whole int have the same number of whole ones before them
            elif {a, b} <= {SAME, BEGINS}:
                left = (BEGINS if sign == "*" and BEGINS in (a, b) else SAME), None
            else:
                left = OTHER, None
        return left

    def one(self):
        if self.at >= len(self.tokens):
            return OTHER, None
        token = self.take()
        if token.kind == "int":
            return self.of(int(token.text))
        if is_sign(token, "-"):
            kind, value = self.one()
            return self.of(-value) if value is not None else (kind if kind in (SAME, BEGINS) else OTHER, None)
        if is_sign(token, "("):
            inside = self.plus()
            if self.now() != ")":
                return OTHER, None
            self.take()
            return inside
        if not is_name(token):
            return OTHER, None
        path = [token.text]
        while self.now() == "." and self.at + 1 < len(self.tokens):
            self.take()
            path.append(self.take().text)
        if self.now() == "(":
            return self.call(path)
        value = self.bits.constants.get((self.bits.now, path[0]) if len(path) == 1 else tuple(path) if len(path) == 2 else None)
        if value is not None and self.kind_of(path[0]) is None:
            return self.of(value)
        if len(path) == 1:
            return self.kind_of(path[0]) or SAME, None
        if any(self.kind_of(part) in (NEXT, BEGUN, OTHER) for part in path) or path[0] in self.bits.memories[self.bits.now] or path[0] in self.bits.memories and path[1] in self.bits.memories[path[0]]:
            return OTHER, None
        return SAME, None

    def call(self, path):
        self.take()
        given = []
        while self.now() != ")":
            if self.at >= len(self.tokens):
                return OTHER, None
            before = self.at
            given.append(self.plus())
            if self.now() == ",":
                self.take()
            elif self.now() != ")" or self.at == before:
                return OTHER, None
        self.take()
        if path == ["rest"] and len(given) == 2 and given[0][0] == BEGUN and given[1][0] == BEGINS and given[1][1]:
            return BEGUN, None
        return (SAME if all(kind in (SAME, BEGINS) for kind, _ in given) else OTHER), None


class Wide:
    """The same lines for 32 at once"""
    def __init__(self, bits, begins, index, kind, wide, at=0):
        self.bits, self.index, self.kind, self.wide, self.counted = bits, index, kind, set(wide), False
        self.tokens, self.begins, self.at_least, self.kinds, self.adds = bits.tokens, begins, at, {}, []

    def kind_of(self, name):
        return self.kind if name == self.index else self.kinds.get(name)

    def places(self):
        return {name for name, kind in self.kinds.items() if kind in (BEGUN, NEXT)} | {self.index}

    def sum(self, start, end):
        return Sum(self.bits, self.tokens[start:end], self.kind_of).all()[0]

    def block(self, at, end, mask=""):
        self.learn(at, end)
        return self.lines(at, end, mask)

    def learn(self, at, end):
        """The kinds of the ints. Before these lines too: what is always a whole number of 32 is worth knowing"""
        lines = []
        for k in self.about(at, end):
            lines.append((k, self.bits.line_end(k + 2)))
        counts = {self.tokens[k + 1].text for k in range(self.begins, end) if self.tokens[k].text == "count" and is_name(self.tokens[k + 1]) and is_name(self.tokens[k])}
        kinds = {}
        for _ in range(6):
            for k, stop in lines:
                name = self.tokens[k].text
                if name in self.wide or name == self.index and k < at:
                    continue
                self.kinds = kinds
                new = self.sum(k + 2, stop)
                if new == OTHER and self.is_same(k + 2, stop):
                    new = SAME                              # a yes or no about what is the same, or something with floats
                old = kinds.get(name)
                if name in counts:
                    new = SAME
                if old is None or old == new:
                    kinds[name] = new
                elif {old, new} == {BEGINS, SAME}:
                    kinds[name] = SAME
                elif {old, new} == {BEGUN, NEXT}:
                    kinds[name] = NEXT
                else:
                    kinds[name] = OTHER
        self.kinds = kinds

    def about(self, at, end):
        """Where the variables get a value that these lines can see. One with the same name in a block that is over is another variable"""
        open_ones, found, number, seen = [{}], [], 0, set()
        for k in range(self.begins, end):
            token = self.tokens[k]
            if k == at:
                seen = {one for block in open_ones for one in block.values()}
            if token.kind == "symbol" and token.text in "{}":
                open_ones.append({}) if token.text == "{" else open_ones.pop()
            elif is_name(token) and is_sign(self.tokens[k + 1], "=") and k and self.bits.begins_line(k):
                which = next((block[token.text] for block in open_ones if token.text in block), None)
                if which is None:
                    number += 1
                    which = open_ones[-1][token.text] = number
                found.append((k, which))
        return [k for k, which in found if k >= at or which in seen]

    def lines(self, at, end, mask):
        out = []
        while at < end:
            token = self.tokens[at]
            line = token.line
            if token.kind == "newline":
                out.append(token)
                at += 1
                continue
            stop = self.bits.line_end(at)
            if is_name(token) and is_sign(self.tokens[at + 1], "="):
                out += self.set(at, stop, mask)
                at = stop
            elif token.text == "when" and token.kind == "keyword":
                opens = at
                while not is_sign(self.tokens[opens], "{"):
                    opens += 1
                closes = self.bits.block_end(opens)
                if self.is_same(at + 1, opens):
                    out += mix(line, "when ", self.bits.plain(at + 1, opens, self.begins), " {", self.lines(opens + 1, closes, mask), "}")
                else:
                    self.bits.number += 1
                    new = f"when_bits_{self.bits.number}"
                    asks = self.bool(at + 1, opens)
                    out += mix(line, f"{new} = ", mix(line, f"both_bits({mask}, ", asks, ")") if mask else asks, "\n", self.lines(opens + 1, closes, new))
                at = closes + 1
            elif token.text == "count" and token.kind == "keyword" and is_name(self.tokens[at + 1]):
                opens = at
                while not is_sign(self.tokens[opens], "{"):
                    opens += 1
                closes = self.bits.block_end(opens)
                if self.sum(at + 3, opens) not in (SAME, BEGINS) and self.tokens[at + 2].text == "below":
                    raise No("how often it counts is not the same for all 32")
                self.kinds[self.tokens[at + 1].text] = SAME
                out += mix(line, self.tokens[at:opens], "{", self.lines(opens + 1, closes, mask), "}")
                at = closes + 1
            else:
                raise No(f"'{token.text}' cannot be done for 32 at once")
        return out

    def is_bool(self, at, end):
        """Is this a yes or no? By its words"""
        if any(t.kind == "keyword" and t.text in ("and", "or", "not", "has") or t.kind == "symbol" and t.text in COMPARES for t in self.tokens[at:end]):
            return True
        first = self.tokens[at]
        if first.text in ("true", "false") or first.text in self.wide:
            return True
        found = self.bits.bit_at(at)
        if found and found[3] == end:
            return True
        called = self.called(at)
        return bool(called) and self.gives_bool(called[:2])

    def is_same(self, at, end):
        """Is this for all 32 the same?"""
        for k in range(at, end):
            token = self.tokens[k]
            if is_name(token) and not (k and is_sign(self.tokens[k - 1], ".")):
                if token.text in self.wide or self.kind_of(token.text) in (NEXT, BEGUN, OTHER):
                    return False
        for k in range(at, end - 1):
            if is_sign(self.tokens[k], ".") and self.kind_of(self.tokens[k + 1].text) in (NEXT, BEGUN, OTHER) and is_name(self.tokens[k + 1]):
                return False
        return True

    def set(self, at, stop, mask):
        name, line = self.tokens[at], self.tokens[at].line
        if name.text in self.wide or self.is_bool(at + 2, stop) and not self.is_same(at + 2, stop):
            is_new = name.text not in self.wide
            if is_new and self.at_least and self.is_there(name.text):
                raise No(f"'{name.text}' is there before this loop")
            self.wide.add(name.text)
            value = self.bool(at + 2, stop)
            new = f"{name.text}_in_32"
            if mask and is_new:
                raise No(f"'{name.text}' begins in a when that is not the same for all 32")
            if mask:
                return mix(line, f"{new} = both_bits({mask}, ", value, f") with both_bits({new}, different_bits({mask}, -1))")
            return mix(line, f"{new} = ", value)
        if mask:
            text = [t.text for t in self.tokens[at:stop]]
            if self.at_least and len(text) > 4 and text[2] == name.text and text[3] in ("+", "-") and self.sum(at + 4, stop) in (SAME, BEGINS):
                self.counted = True
                self.adds.append((name.text, at, at + 2))
                rest = self.tokens[at + 4:stop]
                much = [] if [t.text for t in rest] == ["1"] else mix(line, " * (", rest, ")")
                return mix(line, name, " = ", name, f" {text[3]} how_many_bits({mask})", much)
            raise No(f"'{name.text}' is an int that is not the same for all 32")
        if self.kinds.get(name.text) == OTHER:
            raise No(f"'{name.text}' does not go up by one from bit to bit")
        if any(t.text == name.text for t in self.tokens[at + 2:stop]) and self.at_least:
            raise No(f"'{name.text}' adds up something else than bits")
        return self.tokens[at:at + 2] + self.bits.plain(at + 2, stop, self.begins) + self.whole(name, line, at + 2, stop)

    def is_there(self, name):
        """Is there a variable with this name when the loop begins? What was in a block that is over does not count"""
        seen, head = [set()], True
        for k in range(self.begins, self.at_least):
            token = self.tokens[k]
            if token.kind == "symbol" and token.text in "{}":
                head = False
                seen.append(set()) if token.text == "{" else seen.pop()
            elif is_name(token) and (head and not is_sign(self.tokens[k + 1], "(") or is_sign(self.tokens[k + 1], "=") and self.bits.begins_line(k)):
                seen[-1].add(token.text)
        return any(name in one for one in seen)

    def whole(self, name, line, at, stop):
        """Who asks for bit a of something that begins at the beginning of an int, wants to know which int. Every part of a sum like row * 800 + j can be divided by 32,
        so this says row * 25 + int_of_j. Then a compiler of C sees that the ints are next to each other"""
        if self.kind_of(name.text) != BEGUN:
            return []
        parts, deep, start = [], 0, at
        for k in range(at, stop + 1):
            deep += {"(": 1, ")": -1}.get(self.tokens[k].text, 0) if k < stop and self.tokens[k].kind == "symbol" else 0
            if k == stop or k > start and deep == 0 and self.tokens[k].text in ("+", "-") and self.tokens[k].kind == "symbol" and self.tokens[k - 1].text not in ("*", "/"):
                parts.append((start, k))
                start = k + 1
        out = []
        for a, b in parts:
            out += mix(line, f" {self.tokens[a - 1].text} " if out else "", self.part(a, b, line))
        return mix(line, f"\nint_of_{name.text} = ", out)

    def part(self, at, end, line):
        """Something that can be divided by 32, divided by 32"""
        value = self.bits.fixed(self.tokens[at:end])
        if value is not None and value >= 0:
            return mix(line, str(value // 32))
        if end == at + 1 and self.kind_of(self.tokens[at].text) == BEGUN:
            return mix(line, f"int_of_{self.tokens[at].text}")
        if self.tokens[at].text == "rest" and is_sign(self.tokens[at + 3], ",") and self.closes(at + 1) == end - 1 and self.kind_of(self.tokens[at + 2].text) == BEGUN:
            value = self.bits.fixed(self.tokens[at + 4:end - 1])
            if value and value > 0:
                return mix(line, f"rest(int_of_{self.tokens[at + 2].text}, {value // 32})")
        deep, last = 0, None
        for k in range(at, end):
            deep += {"(": 1, ")": -1}.get(self.tokens[k].text, 0) if self.tokens[k].kind == "symbol" else 0
            if deep == 0 and self.tokens[k].kind == "symbol" and self.tokens[k].text in ("*", "/"):
                last = k
        if last and self.tokens[last].text == "*":
            value = self.bits.fixed(self.tokens[last + 1:end])
            if value and value > 0 and value % 32 == 0:
                return mix(line, self.bits.plain(at, last, self.begins), "" if value == 32 else f" * {value // 32}")
        return mix(line, "(", self.bits.plain(at, end, self.begins), ") / 32")

    # Yes and no, for 32 at once. `or` is weaker than `and`, and that is weaker than `not`

    def split(self, at, end, word):
        parts, deep, start = [], 0, at
        for k in range(at, end):
            deep += {"(": 1, ")": -1}.get(self.tokens[k].text, 0) if self.tokens[k].kind == "symbol" else 0
            if deep == 0 and self.tokens[k].text == word and self.tokens[k].kind == "keyword":
                parts.append((start, k))
                start = k + 1
        return parts + [(start, end)]

    def bool(self, at, end):
        line = self.tokens[at].line
        parts = self.split(at, end, "or")
        if len(parts) > 1:
            out = self.bool(*parts[0])
            for part in parts[1:]:
                out = mix(line, out, " with ", self.bool(*part))
            return mix(line, "(", out, ")")
        parts = self.split(at, end, "and")
        if len(parts) > 1:
            out = self.bool(*parts[0])
            for part in parts[1:]:
                out = mix(line, "both_bits(", out, ", ", self.bool(*part), ")")
            return out
        if self.tokens[at].text == "not" and self.tokens[at].kind == "keyword":
            return mix(line, "different_bits(", self.bool(at + 1, end), ", -1)")
        if self.is_same(at, end):
            return mix(line, "all_if_bits(", self.bits.plain(at, end, self.begins), ")")
        if is_sign(self.tokens[at], "(") and is_sign(self.tokens[end - 1], ")") and self.closes(at) == end - 1:
            return self.bool(at + 1, end - 1)
        if end == at + 1 and self.tokens[at].text in self.wide:
            return mix(line, f"{self.tokens[at].text}_in_32")
        found = self.bits.bit_at(at)
        if found and found[3] == end:
            file, name, which, _ = found
            kind = self.kind_of(which.text)
            if kind == BEGUN:
                return mix(line, self.bits.called(file, name), f".int_of_{which.text}")
            if kind == NEXT:
                return mix(line, self.bits.called(file, f"bits_of_{name}"), "(", which, ")")
            raise No(f"which one of '{name}' is not the same for all 32, and does not go up by one")
        called = self.called(at)
        if called and called[3] == end:
            return self.call(called, line)
        found = self.compares(at, end, line)
        if found:
            return found
        if any(self.bits.bit_at(k) for k in range(at, end)) and any(t.text in COMPARES for t in self.tokens[at:end]):
            raise No("two bits are compared. Say it with and, or and not")
        raise No("a question about numbers that are not the same for all 32")

    def compares(self, at, end, line):
        """a < b, if both are the same for all 32, or one of them goes up by one. And a != b for two yes or no"""
        deep, sign = 0, None
        for k in range(at, end):
            deep += {"(": 1, ")": -1}.get(self.tokens[k].text, 0) if self.tokens[k].kind == "symbol" else 0
            if deep == 0 and self.tokens[k].kind == "symbol" and self.tokens[k].text in COMPARES:
                sign = k
        if sign is None:
            return None
        how = self.tokens[sign].text
        if how in ("==", "!=") and self.is_bool(at, sign) and self.is_bool(sign + 1, end):
            both = mix(line, "different_bits(", self.bool(at, sign), ", ", self.bool(sign + 1, end), ")")
            return both if how == "!=" else mix(line, "different_bits(", both, ", -1)")
        a, b = self.sum(at, sign), self.sum(sign + 1, end)
        left, right = self.bits.plain(at, sign, self.begins), self.bits.plain(sign + 1, end, self.begins)
        if a in (SAME, BEGINS) and b in (SAME, BEGINS):
            return mix(line, "all_if_bits(", left, how, right, ")")
        if a in (SAME, BEGINS) and b in (NEXT, BEGUN):
            a, b, left, right, how = b, a, right, left, {"<": ">", ">": "<", "<=": ">=", ">=": "<="}.get(how, how)
        if a not in (NEXT, BEGUN) or b not in (SAME, BEGINS):
            return None
        least, more = mix(line, "bits_at_least(", left, ", ", right, ")"), mix(line, "bits_at_least(", left, " - 1, ", right, ")")
        if how in ("==", "!="):
            only = mix(line, "different_bits(", least, ", ", more, ")")             # more is a part of least
            return only if how == "==" else mix(line, "different_bits(", only, ", -1)")
        out = least if how in (">=", "<") else more
        return out if how in (">=", ">") else mix(line, "different_bits(", out, ", -1)")

    def closes(self, at):
        deep = 0
        while True:
            deep += {"(": 1, ")": -1}.get(self.tokens[at].text, 0) if self.tokens[at].kind == "symbol" else 0
            if deep == 0:
                return at
            at += 1

    def called(self, at):
        """gates.gate(a, b): (file, name, where the ( is, where it ends)"""
        if not is_name(self.tokens[at]):
            return None
        file, name, k = self.bits.now, self.tokens[at].text, at + 1
        if is_sign(self.tokens[k], ".") and is_name(self.tokens[k + 1]):
            file, name, k = name, self.tokens[k + 1].text, k + 2
        if not is_sign(self.tokens[k], "(") or (file, name) not in self.bits.functions:
            return None
        return file, name, k, self.closes(k) + 1

    def gives_bool(self, which):
        tokens, at = self.bits.files[which[0]], self.bits.functions[which]
        while not is_sign(tokens[at], ")"):
            at += 1
        return is_sign(tokens[at + 1], "->") and tokens[at + 2].text == "bool"

    def call(self, called, line):
        file, name, opens, end = called
        if not self.gives_bool((file, name)):
            raise No(f"{name} does not say yes or no")
        params = self.bits_function(file, name)
        given, deep, start = [], 0, opens + 1
        for k in range(opens + 1, end):
            deep += {"(": 1, ")": -1}.get(self.tokens[k].text, 0) if self.tokens[k].kind == "symbol" else 0
            if deep < 0 or deep == 0 and is_sign(self.tokens[k], ","):
                given.append((start, k))
                start = k + 1
        out = []
        for (a, b), kind in zip(given, params):
            if kind != "bool" and not self.is_same(a, b) and self.sum(a, b) not in (SAME, BEGINS):
                raise No(f"{name} gets a number that is not the same for all 32")
            out += mix(line, ", " if out else "", self.bool(a, b) if kind == "bool" else self.bits.plain(a, b, self.begins))
        return mix(line, self.bits.called(file, f"{name}_bits"), "(", out, ")")

    def bits_function(self, file, name):
        """The same function, but every bool in it is 32 of them. Returns the kinds of what goes in"""
        bits = self.bits
        tokens, at = bits.files[file], bits.functions[file, name]
        params, k = [], at + 3
        while not is_sign(tokens[k], ")"):
            if tokens[k].text == "many":
                raise No(f"{name} looks at a whole group")
            params.append((tokens[k].text, tokens[k + 1]))
            k += 2
            k += is_sign(tokens[k], ",")
        if (file, name) in bits.wide:
            return [kind for kind, _ in params]
        opens = k + 3
        kept = bits.now, bits.tokens
        bits.now, bits.tokens = file, tokens
        bits.wide[file, name] = []                  # so a function that asks itself does not go on for ever. The checker says no to that
        try:
            closes = bits.block_end(opens)
            inside = Wide(bits, at, "", OTHER, {one.text for kind, one in params if kind == "bool"})
            last = closes - 1
            while tokens[last].kind == "newline":
                last -= 1
            gives = last
            while not (tokens[gives].text == "return" and bits.begins_line(gives)):
                gives -= 1
            line = tokens[at].line
            inside.learn(opens + 1, gives)
            body = inside.lines(opens + 1, gives, "")
            answer = inside.bool(gives + 1, last + 1)
            says = [mix(line, f"{'int' if kind == 'bool' else kind} ", mix(line, one.text + "_in_32") if kind == "bool" else one) for kind, one in params]
            bits.wide[file, name] = mix(line, f"def {name}_bits(", *[w for k, one in enumerate(says) for w in ([", "] if k else []) + [one]], ") -> int {\n", body, "\nreturn ", answer, "\n}\n")
            bits.used.add(file)
        except No:
            del bits.wide[file, name]
            raise
        finally:
            bits.now, bits.tokens = kept
        return [kind for kind, _ in params]


def as_bools(files):
    """The same program with every bit as a bool. It means the same, so this is what an editor looks at, and where mistakes are found"""
    out = {}
    for file, tokens in files.items():
        out[file] = [Token("name", type(t.text)("bool") if type(t.text) is str else t.text.__class__("bool", t.text.file, t.text.place), t.line)
                     if t.text == "bit" and is_name(t) and k and tokens[k - 1].kind == "int" else t for k, t in enumerate(tokens)]
    return out


def pack(files, slow=None):
    return Bits(files, slow).run() if has_bits(files) else files
