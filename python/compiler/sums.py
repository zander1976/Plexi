"""Step 1a, behind areas.py and before the slopes: index notation, as physics writes it (Einstein 1916).

    y.i = sum(a.i.j * x.j for j)                 line i of a times x, for every i
    c.i.k = sum(a.i.j * b.j.k for j)             a product of two tables
    total = sum(p.(row * pw + j) * s.(j * sw + col) for j below inner)

Words in, words out. A sum with `for` becomes a count just before its line, that adds up in a fixed order: j = 0, 1, 2 ... So it is the same bits on
every core and on the GPU, and a slope goes through it as through any count. So

    y.i = sum(a.i.j * x.j for j below 3)

becomes, in a function

    each y as sum_row_1 at i {
        summed_2 = zero_of_sum(j, (a.i.j * x.j), 0)  // a 0 of the type of what is added up. It is not worked out
        count j below 3 { summed_2 = summed_2 + (a.i.j * x.j) }
        sum_row_1 = summed_2
    }

- `for j` alone: how far j goes is the size of the table where j is a place: in `a.i.j`, with `a = 4 by 3 float`, that is 3. All of them must agree.
- `for j below n` and `for j from 1 to n` are said like a count.
- `y.i = ...` with an i that is not there yet is about every i: an `each` of y. So is `c.i.k = ...`, at i and k.
selfhost/areas.plexi does the sums with the same words."""
from .errors import CompileError
from .lexer import Token, in_place_of
from .slopes import said

TYPES = {"float", "int", "double", "int64", "vec3", "vec4", "mat4", "byte", "short", "ushort", "bool", "text"}
SAID = "a sum is said like this: sum(a.i.j * x.j for j below n)"


def is_name(token):
    return token.kind in ("name", "keyword")


def is_symbol(token, text):
    return token.kind == "symbol" and token.text == text


def is_word(token, text):
    return token.kind in ("name", "keyword") and token.text == text


def opens_sum(tokens, at):
    return is_word(tokens[at], "sum") and is_symbol(tokens[at + 1], "(") and not (at and is_symbol(tokens[at - 1], "."))


def closing(tokens, opens):
    deep, k = 0, opens
    while tokens[k].kind != "end":
        deep += is_symbol(tokens[k], "(") - is_symbol(tokens[k], ")")
        if deep == 0:
            return k
        k += 1
    return k


def split_for(inside):
    """Where the `for` of this sum is, outside all ( )"""
    deep = 0
    for k, t in enumerate(inside):
        deep += is_symbol(t, "(") - is_symbol(t, ")")
        if deep == 0 and t.kind == "keyword" and t.text == "for" and (k == 0 or not is_symbol(inside[k - 1], ".")) and k + 1 < len(inside) and \
                inside[k + 1].kind == "name" and (k + 2 == len(inside) or is_word(inside[k + 2], "below") or is_word(inside[k + 2], "from")):
            return k
    return None


def has_sum_for(tokens):
    return any(opens_sum(tokens, at) and split_for(tokens[at + 2:closing(tokens, at + 1)]) is not None for at in range(len(tokens) - 1))


def tables_of(tokens):
    """{memory: ([how many in each place], type)} of a file: `a = 4 by 3 float` is [4, 3], `x = 12 double` is [12]"""
    out, depth, inside = {}, 0, False
    for at, token in enumerate(tokens[:-1]):
        if is_symbol(token, "{") or is_symbol(token, "}"):
            depth += 1 if token.text == "{" else -1
            inside = inside and depth > 0
        elif depth == 0 and token.kind == "keyword" and token.text == "memory":
            inside = True
        elif inside and depth == 1 and is_name(token) and is_symbol(tokens[at + 1], "=") and (at == 0 or tokens[at - 1].kind == "newline" or is_symbol(tokens[at - 1], "{")):
            k, sizes = at + 2, []
            while tokens[k].kind == "int":
                sizes.append(int(tokens[k].text))
                k += 1
                if not is_word(tokens[k], "by"):
                    break
                k += 1
            if sizes and is_name(tokens[k]):
                out[str(token.text)] = sizes, str(tokens[k].text)
    return out


def kept_of(tokens):
    """Memory and constants of a file"""
    out, depth, inside = set(), 0, False
    for at, token in enumerate(tokens[:-1]):
        if is_symbol(token, "{") or is_symbol(token, "}"):
            depth += 1 if token.text == "{" else -1
            inside = inside and depth > 0
        elif depth == 0 and token.kind == "keyword" and token.text == "memory":
            inside = True
        elif depth == 0 and token.kind == "keyword" and token.text == "constant" and is_name(tokens[at + 1]):
            out.add(str(tokens[at + 1].text))
        elif inside and depth == 1 and is_name(token) and is_symbol(tokens[at + 1], "="):
            out.add(str(token.text))
    return out


def take_sums(files, same):
    if not any(is_word(t, "sum") for tokens in files.values() for t in tokens) and not any(is_symbol(t, "=") for tokens in files.values() for t in tokens):
        return files
    return Sums(files, same).run()


class Sums:
    def __init__(self, files, same):
        self.files, self.same, self.made = files, same, 0
        self.tables = {file: tables_of(tokens) for file, tokens in files.items()}
        self.kept = {file: kept_of(tokens) for file, tokens in files.items()}
        self.constants = set().union(*self.kept.values())
        from .picks import look_around
        self.fields = look_around(files)[1]

    def run(self):
        out = {}
        for file, tokens in self.files.items():
            try:
                tokens = self.whole_tables(file, tokens)
                while (at := self.outermost(tokens)) is not None:
                    tokens = self.rewrite(file, tokens, at)
            except CompileError as error:
                error.file = file
                raise
            out[file] = tokens
        return out

    # y.i = ... for every i

    def whole_tables(self, file, tokens):
        tables, at, begins = self.tables[file], 0, None
        while at < len(tokens) - 1:
            t = tokens[at]
            if t.kind == "keyword" and t.text == "def":
                begins = at
            starts = at > 0 and (tokens[at - 1].kind == "newline" or is_symbol(tokens[at - 1], "{") or is_symbol(tokens[at - 1], "}"))
            if begins is not None and starts and t.kind == "name" and str(t.text) in tables and is_symbol(tokens[at + 1], "."):
                sizes, kind = tables[str(t.text)]
                places, k = [], at + 1
                while is_symbol(tokens[k], ".") and tokens[k + 1].kind == "name":
                    places.append(tokens[k + 1])
                    k += 2
                fields = self.fields.get(kind, {})
                if len(places) == len(sizes) and is_symbol(tokens[k], "=") and not any(str(p.text) in fields for p in places) and \
                        self.are_new(file, tokens, begins, at, places):
                    tokens = self.each_of(tokens, at, k, places)
            at += 1
        return tokens

    def are_new(self, file, tokens, begins, at, places):
        """i and k are nowhere before in the function: no input, no variable, no loop. And no memory or constant"""
        levels, header = [set()], set()         # what a { } has is gone after its }. The words in front of a { (count j, at i) are of the inside
        for w in tokens[begins:at]:
            if is_symbol(w, "{"):
                levels.append(header)
                header = set()
            elif is_symbol(w, "}"):
                levels.pop() if len(levels) > 1 else None
                header = set()
            elif w.kind == "newline":
                levels[-1] |= header
                header = set()
            elif is_name(w):
                header.add(str(w.text))
        seen = set().union(*levels, header)
        names = [str(p.text) for p in places]
        return len(set(names)) == len(names) and not any(n in seen or n in self.kept[file] or n in self.constants or n in self.files for n in names)

    def each_of(self, tokens, at, equals, places):
        line, k, deep = tokens[at].line, equals + 1, 0
        while not (deep == 0 and (tokens[k].kind in ("newline", "end") or is_symbol(tokens[k], "}"))):
            deep += is_symbol(tokens[k], "(") + is_symbol(tokens[k], "{") - is_symbol(tokens[k], ")") - is_symbol(tokens[k], "}")
            k += 1
        self.made += 1
        row = f"sum_row_{self.made}"
        head = said(f"each {tokens[at].text} as {row} at {', '.join(str(p.text) for p in places)} {{ {row} = ", line)
        if self.same is not None:
            self.same.append((str(tokens[at].text), row))
        return tokens[:at] + head + tokens[equals + 1:k] + said(" }", line) + tokens[k:]

    # sum(... for j below n)

    @staticmethod
    def outermost(tokens):
        for at in range(len(tokens) - 1):
            if opens_sum(tokens, at) and split_for(tokens[at + 2:closing(tokens, at + 1)]) is not None:
                return at
        return None

    def read(self, file, tokens, at):
        """(what is added up, j, the words of the count after j)"""
        closes = closing(tokens, at + 1)
        inside = [t for t in tokens[at + 2:closes] if t.kind != "newline"]
        split = split_for(inside)
        line = tokens[at].line
        what, rest = inside[:split], inside[split + 1:]
        if not what:
            raise CompileError(line, f"a sum of what? {SAID}")
        if not rest or rest[0].kind != "name":
            raise CompileError(line, SAID)
        by, how = rest[0], rest[1:]
        if how and not (is_word(how[0], "below") or is_word(how[0], "from")) or len(how) == 1:
            raise CompileError(line, SAID)
        if not how:
            how = said(f"below {self.how_far(file, what, by)}", line)
        return what, by, how, closes

    def how_far(self, file, what, by):
        """for j alone: the size of the tables where j is a place"""
        found = []
        for k, t in enumerate(what):
            if t.kind != "name" or (k and is_symbol(what[k - 1], ".")):
                continue
            home, name, m = file, str(t.text), k + 1
            if name in self.files and name != file and m + 1 < len(what) and is_symbol(what[m], ".") and what[m + 1].kind == "name":
                home, name, m = name, str(what[m + 1].text), m + 2
            sizes = self.tables.get(home, {}).get(name, (None,))[0]
            if sizes is None:
                continue
            place = 0
            while m + 1 < len(what) and is_symbol(what[m], ".") and place < len(sizes):
                nxt = what[m + 1]
                if is_symbol(nxt, "("):
                    m = closing(what + [Token("end", "", 0)], m + 1) + 1
                elif nxt.kind in ("name", "int", "keyword"):
                    if nxt.kind == "name" and nxt.text == by.text:
                        found.append((sizes[place], name))
                    m += 2
                else:
                    break
                place += 1
        if not found:
            raise CompileError(by.line, f"how far does {by.text} go? Say it: sum(... for {by.text} below n). Alone it needs a table with {by.text} as a place, like a.i.{by.text}")
        if any(size != found[0][0] for size, _ in found):
            raise CompileError(by.line, f"{by.text} goes to {found[0][0]} in '{found[0][1]}', but to " +
                               next(f"{size} in '{name}'" for size, name in found if size != found[0][0]) + f". Say how far: for {by.text} below n")
        return found[0][0]

    def statement_start(self, tokens, at):
        k = at
        while k > 0 and not (tokens[k - 1].kind == "newline" or is_symbol(tokens[k - 1], "{") or is_symbol(tokens[k - 1], "}")):
            k -= 1
        line = tokens[at].line
        words = tokens[k:at]
        if any(w.kind == "keyword" and w.text in ("repeat", "where", "until") for w in words):
            raise CompileError(line, "this sum would be asked again and again, so it cannot go before the line: put it in a variable first")
        if any(w.kind == "keyword" and w.text in ("and", "or") for w in words):
            raise CompileError(line, "a sum is worked out before its line, also behind 'and' or 'or': put it in a variable first, or in a when of its own")
        if words and words[0].kind == "keyword" and words[0].text in ("when", "otherwise"):
            deep, b = 0, k - 1
            while b >= 0:
                if is_symbol(tokens[b], "}"):
                    deep += 1
                elif is_symbol(tokens[b], "{"):
                    if deep == 0:
                        break
                    deep -= 1
                b -= 1
            if b > 0 and is_word(tokens[b - 1], "choose"):
                raise CompileError(line, "a sum in a when of a choose: put it in a variable before the choose")
        if not any(w.kind == "keyword" and w.text == "def" for w in tokens[:k]):
            raise CompileError(line, "a sum with for goes in a function")
        return k

    def zero(self, what, names):
        """What is added up, for the type only: a sum in it is its own ( ), and its j goes in names too"""
        out, k, ended = [], 0, what + [Token("end", "", 0)]
        while k < len(what):
            if opens_sum(ended, k):
                closes = closing(ended, k + 1)
                inner = what[k + 2:closes]
                split = split_for(inner)
                if split is not None:
                    if str(inner[split + 1].text) not in [str(n.text) for n in names]:
                        names.append(inner[split + 1])
                    out += [what[k + 1]] + self.zero(inner[:split], names) + [what[closes]]
                    k = closes + 1
                    continue
            out.append(what[k])
            k += 1
        return out

    def rewrite(self, file, tokens, at):
        what, by, how, closes = self.read(file, tokens, at)
        line = tokens[at].line
        starts = self.statement_start(tokens, at)
        self.made += 1
        name = f"summed_{self.made}"
        names = [by]
        zero = self.zero(what, names)
        more = [Token("name", name, line), Token("symbol", "=", line), Token("name", "zero_of_sum", line), Token("symbol", "(", line)]
        for n in names:
            more += [n, Token("symbol", ",", line)]
        more += said("(", line) + zero + said("), 0)\n", line)
        more += said(f"count {by.text} ", line) + how + said(f" {{ {name} = {name} + (", line) + what + said(") }\n", line)
        if self.same is not None:
            self.same.append(("sum", name))
        here = [Token("name", in_place_of(tokens[at].text, name), line)]
        return tokens[:starts] + more + tokens[starts:at] + here + tokens[closes + 1:]
