"""Step 1a, before points.py: numbers in blocks that each have a point of their own.     weights = 200704 bits 4 by 32

4 bits for every number, and every 32 of them in a row share one point: a power of two that says how big that block is. Others call it block floating point, or
the MX formats. It is the mask of points.py (`bits 8/2`), but one for every block, so a block of small weights and a block of big ones both keep their digits.

    weights.i                       out_of_blocks_4(weights.(i / 2), weights_point.(i / 32), i)
    each weights as w at i {        first every block finds its biggest number, and its point; then every number is rounded into it
        w = net.one.i.is
    }

So the memory becomes bytes (2 numbers in each, with 4 bits; 4 with 2 bits) and a byte for each block: weights_point, 127 + the power of two. A point of 0 is a block
of zeros, so memory that nobody filled is 0, as it is everywhere else.

A table with blocks is filled all at once, with one `each` of one line, because a number on its own cannot know the point of its block. That one line is worked out
twice: once for the biggest of the block, and once to round into it. It cannot read the table it fills.

    count j below 784 { total = total + seen.(from + j) * weights.(w + j) }

A sum like this goes block by block (sum_at). Inside a block the codes are whole numbers, and their sum is exact; then it is multiplied by the two points once, and added
to total. With floats on the other side, floats times the codes, and the point once. Where both begin at a whole byte (the most of the time), each byte is read once,
and what is read goes up in a straight line, so a C compiler can do many at once and the GPU has nothing to unpack twice.

Words in, words out, as in points.py. selfhost/blocks.plexi does the same job in plexi itself."""
from .errors import CompileError
from .points import is_name, is_sign, said

WIDTHS = (2, 4, 8)


def is_kind(tokens, k):
    """bits 4 by 32, behind a number"""
    return (tokens[k].text == "bits" and is_name(tokens[k]) and k > 1 and k + 3 < len(tokens) and tokens[k + 1].kind == "int" and tokens[k + 2].text == "by"
            and tokens[k + 3].kind == "int")


def with_blocks(files):
    if not any(is_kind(tokens, k) for tokens in files.values() for k in range(len(tokens))):
        return files
    memories, out = {}, {}              # {file: {memory: (how many, bits, block)}}
    for file, tokens in files.items():
        try:
            out[file], memories[file] = found_in(tokens)
        except CompileError as error:
            error.file = file
            raise
    for file, tokens in out.items():
        try:
            out[file] = One(file, tokens, memories).run()
        except CompileError as error:
            error.file = file
            raise
    return out


def found_in(tokens):
    """weights = 200704 bits 4 by 32  becomes  weights = 100352 byte, and on the next line weights_point = 6272 byte, with what came behind on both"""
    out, mine, k, deep, is_memory = [], {}, 0, 0, False
    while k < len(tokens):
        token = tokens[k]
        if token.kind == "symbol" and token.text in "{}":
            deep += 1 if token.text == "{" else -1
            is_memory = is_memory and deep > 0
        elif deep == 0 and token.kind == "keyword" and token.text == "memory":
            is_memory = True
        if not is_kind(tokens, k):
            out.append(token)
            k += 1
            continue
        bits, block = int(tokens[k + 1].text), int(tokens[k + 3].text)
        if not is_memory or deep != 1:
            raise CompileError(token.line, "numbers in blocks are only for memory: weights = 200704 bits 4 by 32")
        if bits not in WIDTHS:
            raise CompileError(token.line, "a number in a block has 2, 4 or 8 bits")
        name, many = out[-3], out[-1]
        if not (is_name(name) and is_sign(out[-2], "=") and many.kind == "int"):
            raise CompileError(token.line, "say how many, then the bits: weights = 200704 bits 4 by 32")
        many_n, per = int(many.text), 8 // bits
        if block < 1 or block % per or many_n % block:
            raise CompileError(token.line, "a block is a whole number of bytes, and the memory a whole number of blocks")
        mine[str(name.text)] = many_n, bits, block
        out[-1] = type(many)("int", str(many_n // per), many.line)
        out.append(type(token)("name", "byte", token.line))
        k += 4
        rest = []
        while tokens[k].kind not in ("newline", "end") and not is_sign(tokens[k], "}"):
            rest.append(tokens[k])
            k += 1
        out += rest + said(f"\n{name.text}_point = {many_n // block} byte", token.line) + rest
    return out, mine


def helpers(bits, line):
    """Three functions for each width that a file uses"""
    half, per = 1 << (bits - 1), 8 // bits
    mask = (1 << bits) - 1
    code = f"different_bits(as_int(b_x), 128) - 128" if bits == 8 else f"different_bits(both_bits(shifted(as_int(b_x), -{bits} * rest(b_k, {per})), {mask}), {half}) - {half}"
    return said(f"""def out_of_blocks_{bits}(byte b_x, byte b_p, int b_k) -> float {{ return as_float({code}) * from_bits(shifted(as_int(b_p), 23)) }}
def point_of_blocks_{bits}(float b_most) -> byte {{ b_p = 0
when b_most > 0.0 {{ b_p = shifted(as_bits(b_most), -23) - {bits - 2}
when b_p < 1 {{ b_p = 1 }}
when b_p > 253 {{ b_p = 253 }}
when b_most * from_bits(shifted(254 - b_p, 23)) + 0.5 >= {half}.0 and b_p < 253 {{ b_p = b_p + 1 }} }}
return as_byte(b_p) }}
def code_of_blocks_{bits}(float b_x, byte b_p) -> int {{ b_n = 0
when as_int(b_p) > 0 {{ b_y = b_x * from_bits(shifted(254 - as_int(b_p), 23)) + 0.5
when b_y < {-half}.0 {{ b_y = {-half}.0 }}
when b_y > {half - 1}.0 {{ b_y = {half - 1}.0 }}
b_n = as_int(b_y)
when as_float(b_n) > b_y {{ b_n = b_n - 1 }} }}
return both_bits(b_n, {mask}) }}
def code_in_blocks_{bits}(byte b_x, int b_k) -> int {{ return {code} }}
""", line)


class One:
    def __init__(self, file, tokens, memories):
        self.file, self.tokens, self.memories = file, tokens, memories
        self.used, self.sums = {}, 0

    def memory_at(self, k):
        """((how many, bits, block), the words that name it, where its name ends), if one of these memories is written here"""
        tokens = self.tokens
        if not is_name(tokens[k]) or is_sign(tokens[k - 1], "."):
            return None
        mine = self.memories[self.file].get(str(tokens[k].text))
        if mine:
            return mine, [tokens[k]], k + 1
        if is_sign(tokens[k + 1], ".") and is_name(tokens[k + 2]) and str(tokens[k].text) in self.memories and str(tokens[k].text) != self.file:
            theirs = self.memories[str(tokens[k].text)].get(str(tokens[k + 2].text))
            if theirs:
                return theirs, tokens[k:k + 3], k + 3
        return None

    def index_at(self, k):
        """The number behind weights.: one word, or ( ... ). Where it ends"""
        if is_sign(self.tokens[k], "("):
            deep, j = 0, k
            while True:
                deep += is_sign(self.tokens[j], "(") - is_sign(self.tokens[j], ")")
                j += 1
                if deep == 0:
                    return j
        if self.tokens[k].kind in ("name", "int"):
            return k + 1
        raise CompileError(self.tokens[k].line, "a table with blocks has one number in a row: weights.i, or weights.(i + 1)")

    def counted(self):
        """count(weights) is how many numbers, not bytes: first of all, also inside the number of another one"""
        tokens, out, k = self.tokens, [], 0
        while k < len(tokens):
            found = self.memory_at(k) if tokens[k - 1].text == "(" and tokens[k - 2].text == "count" else None
            if found and is_sign(tokens[found[2]], ")"):
                out[-2:] = said(str(found[0][0]), tokens[k].line)
                k = found[2] + 1
                continue
            out.append(tokens[k])
            k += 1
        self.tokens = out

    def inside(self, a, b, line):
        """Another of these in the number of one, or in the line that fills one, is not read yet"""
        for j in range(a, b):
            if self.memory_at(j):
                raise CompileError(line, "a table with blocks inside the number or the line of another one: give it a name of its own first, on a line before")

    def run(self):
        self.counted()
        tokens, out, deep, k, is_memory = self.tokens, [], 0, 0, False
        while k < len(tokens):
            token = tokens[k]
            is_first = k == 0 or tokens[k - 1].kind == "newline" or is_sign(tokens[k - 1], "{") or is_sign(tokens[k - 1], "}")
            if deep == 0 and token.kind == "keyword" and token.text == "memory":
                is_memory = True
            if is_sign(token, "{"):
                deep += 1
            if is_sign(token, "}"):
                deep -= 1
                is_memory = is_memory and deep > 0
            if not is_memory and is_first and token.text == "count":
                summed = self.sum_at(k)
                if summed:
                    out += summed[0]
                    k = summed[1]
                    continue
            found = None if is_memory else self.memory_at(k)
            if not found:
                out.append(token)
                k += 1
                continue
            (many, bits, block), name, end = found
            line = token.line
            if is_sign(tokens[end], "."):                                       # weights.i
                after = self.index_at(end + 1)
                if is_first and is_sign(tokens[after], "="):
                    raise CompileError(line, "a table with blocks is filled all at once, so that every block can choose its point: each weights as w at i { w = ... }")
                if is_sign(tokens[after], "."):
                    raise CompileError(line, "a table with blocks has one number in a row: weights.i, or weights.(i + 1)")
                self.inside(end + 1, after, line)
                index = tokens[end + 1:after]
                out += self.read(name, bits, block, index, line)
                k = after
                continue
            if tokens[k - 1].text == "each" and tokens[end].text == "as":
                k = self.fill(k, name, bits, block, out)
                continue
            raise CompileError(line, "this has numbers in blocks, so ask for one at a time: weights.i, or fill all of it: each weights as w at i { w = ... }")
        line = tokens[-1].line
        out[-1:-1] = [t for bits in self.used for t in said("\n", line) + helpers(bits, line)]
        return out

    def read(self, name, bits, block, index, line):
        self.used[bits] = True
        per, point = 8 // bits, [*name[:-1], type(name[-1])("name", f"{name[-1].text}_point", line)]
        at = said("(", line) + index + said(f") / {per}", line)
        return (said(f"out_of_blocks_{bits}(", line) + name + said(".(", line) + at + said("), ", line) + point + said(".((", line) + index
                + said(f") / {block}), ", line) + index + said(")", line))

    def fill(self, k, name, bits, block, out):
        """each weights as w at i { w = ... }: one line, worked out twice"""
        tokens, line = self.tokens, self.tokens[k].line
        j = k + len(name)
        item, j = tokens[j + 1], j + 2
        place = None
        if tokens[j].text == "at":
            place, j = tokens[j + 1], j + 2
        shape = "a table with blocks is filled with one line, so that every block can choose its point: each weights as w at i { w = ... }"
        if not is_sign(tokens[j], "{"):
            raise CompileError(line, shape)
        j += 1
        while tokens[j].kind == "newline":
            j += 1
        if not (is_name(tokens[j]) and tokens[j].text == item.text and is_sign(tokens[j + 1], "=")):
            raise CompileError(line, shape)
        target = tokens[j]                      # the w of w = ..., kept as written for an editor
        begins = j = j + 2
        deep = 0
        while not (deep == 0 and (tokens[j].kind in ("newline", "end") or is_sign(tokens[j], "}"))):
            deep += is_sign(tokens[j], "(") - is_sign(tokens[j], ")")
            j += 1
        value = [type(t)(t.kind, t.text, line) for t in tokens[begins:j]]       # all of it is the line of the each
        while tokens[j].kind == "newline":
            j += 1
        if not is_sign(tokens[j], "}"):
            raise CompileError(line, shape)
        mine = {str(name[-1].text), str(item.text)}
        if any(is_name(t) and str(t.text) in mine and not (n > 0 and is_sign(value[n - 1], ".")) for n, t in enumerate(value)):
            raise CompileError(line, "a table with blocks cannot read itself while it is filled: its points change")
        self.inside(begins, j, line)
        self.used[bits] = True
        per = 8 // bits
        place_name = str(place.text) if place else "blk_i"
        point = [*name[:-1], type(name[-1])("name", f"{name[-1].text}_point", line)]
        out.pop()                                                                # the each, again below
        out += (said("each ", line) + point + said(f""" as blk_p at blk_k {{
blk_most = 0.0
count blk_j below {block} {{
""", line) + ([place] if place else said(place_name, line)) + said(f""" = blk_k * {block} + blk_j
blk_v = """, line) + value + said(f"""
when blk_v < 0.0 {{ blk_v = 0.0 - blk_v }}
when blk_v > blk_most {{ blk_most = blk_v }}
}}
blk_p = point_of_blocks_{bits}(blk_most)
}}
each """, line) + name + said(" as ", line) + [item] + said(f""" at blk_q {{
blk_n = 0
count blk_j below {per} {{
""", line) + ([place] if place else said(place_name, line)) + said(f""" = blk_q * {per} + blk_j
blk_n = blk_n + shifted(code_of_blocks_{bits}(""", line) + value + said(", ", line) + point + said(f".({place_name} / {block})), {bits} * blk_j)\n}}\n", line) + [target] + said(" = as_byte(blk_n)\n}", line))      # the item and place as written, for an editor
        return j + 1

    def sum_at(self, k):
        """count j below n { total = total + a.(x + j) * weights.(w + j) }: the sum of a block is whole numbers, and its point is multiplied once.
        (the new words, where to go on), or None if this is another count"""
        tokens = self.tokens
        loop = tokens[k + 1]
        if not (is_name(loop) and tokens[k + 2].text == "below"):
            return None
        j, deep = k + 3, 0
        while not (deep == 0 and is_sign(tokens[j], "{")):
            if tokens[j].kind in ("newline", "end"):
                return None
            deep += is_sign(tokens[j], "(") - is_sign(tokens[j], ")")
            j += 1
        many = tokens[k + 3:j]
        j += 1
        while tokens[j].kind == "newline":
            j += 1
        total = tokens[j]
        if not (total.kind == "name" and not self.memory_at(j) and is_sign(tokens[j + 1], "=") and tokens[j + 2].text == total.text and is_sign(tokens[j + 3], "+")):
            return None
        begins = j = j + 4
        deep, stars = 0, []
        while not (deep == 0 and (tokens[j].kind in ("newline", "end") or is_sign(tokens[j], "}"))):
            if deep == 0 and tokens[j].kind == "symbol" and tokens[j].text not in ".()":
                if tokens[j].text != "*":
                    return None
                stars.append(j)
            deep += is_sign(tokens[j], "(") - is_sign(tokens[j], ")")
            j += 1
        ends = j
        while tokens[j].kind == "newline":
            j += 1
        if len(stars) != 1 or not is_sign(tokens[j], "}") or not many or begins == stars[0] or stars[0] + 1 == ends:
            return None
        sides = [self.side(begins, stars[0], loop, total), self.side(stars[0] + 1, ends, loop, total)]
        if None in sides or all(side[0] == "other" for side in sides):
            return None
        return self.summed(sides, loop, (total, tokens[begins - 2]), many, tokens[k].line), j + 1

    def side(self, a, b, loop, total):
        """One half of the product: ("block", (how many, bits, block), its name, what is added to j, that j) or ("other", its words)"""
        tokens = self.tokens
        found = self.memory_at(a)
        if found and is_sign(tokens[found[2]], ".") and self.index_at(found[2] + 1) == b:
            index = tokens[found[2] + 1:b]
            is_loop = lambda t: is_name(t) and t.text == loop.text
            if len(index) == 1 and is_loop(index[0]):
                base, mine = [], index[0]
            elif len(index) > 4 and is_sign(index[0], "(") and is_sign(index[-1], ")"):
                inner = index[1:-1]
                if is_loop(inner[-1]) and is_sign(inner[-2], "+"):
                    base, mine = inner[:-2], inner[-1]
                elif is_loop(inner[0]) and is_sign(inner[1], "+"):
                    base, mine = inner[2:], inner[0]
                else:
                    return None
                if any(is_loop(t) for t in base):
                    return None
            else:
                return None
            at = found[2] + 1
            if any(self.memory_at(n) for n in range(at, b)):
                return None
            return "block", found[0], found[1], base, mine          # mine: the j in it, as written, for an editor
        for n in range(a, b):
            if self.memory_at(n) or (tokens[n].kind == "name" and tokens[n].text == total.text and not is_sign(tokens[n - 1], ".")):
                return None
        return "other", tokens[a:b]

    def summed(self, sides, loop, total, many, line):
        """Block by block: the whole numbers of a block (or floats times them, if the other half is a float), and then one multiply by its point.
        Where both begin at a whole byte, a byte is read once for all its numbers, and what is read goes up in a straight line"""
        self.sums += 1
        n = f"blk{self.sums}_"
        blocks = [side for side in sides if side[0] == "block"]
        letters = "ab"[:len(blocks)]
        group = max(8 // bits for _, (_, bits, _), *_ in blocks)
        total, total_again = total
        is_whole = len(blocks) == 2
        inner = n + ("n" if is_whole else "s")

        def words(*parts):
            return [t for part in parts for t in (said(part, line) if isinstance(part, str) else part)]

        def product(u):
            """One number of each half, multiplied. u: which one of a group, or None: as j says"""
            out, x = [], iter(letters)
            for k, side in enumerate(sides):
                out += words(" * " if k else "")
                if side[0] == "other":
                    other = side[1] if u is None else [t for one in side[1] for t in (words(f"({n}go + {n}t * {group} + {u})") if is_name(one) and one.text == loop.text else [one])]
                    out += words("(", other, ")")
                    continue
                _, (_, bits, _), name, _, mine = side
                at, per = next(x), 8 // bits
                if u is None:
                    code = words(f"code_in_blocks_{bits}(", name, f".(({n}{at} + ", [mine], f") / {per}), {n}{at} + ", [mine], ")")
                else:
                    byte = words("as_int(", name, f".({n}b{at} + {n}t * {group // per} + {u // per}))")
                    if bits == 8:
                        code = words("(different_bits(", byte, ", 128) - 128)")
                    else:
                        half = 1 << (bits - 1)
                        code = words("(different_bits(both_bits(", words("shifted(", byte, f", {-bits * (u % per)})") if u % per else byte, f", {half * 2 - 1}), {half}) - {half})")
                out += code if is_whole else words("as_float(", code, ")")
            return out

        out = []
        for at, (_, (_, bits, _), _, base, _) in zip(letters, blocks):
            self.used[bits] = True
            out += words(f"{n}{at} = ", words("(", base, ")") if base else "0", "\n")
        out += words(f"{n}end = (", many, f")\n{n}go = 0\nrepeat until {n}go >= {n}end {{\n{n}to = {n}end\n")
        for at, (_, (_, _, block), *_) in zip(letters, blocks):
            out += words(f"{n}k{at} = ({n}{at} + {n}go) / {block}\nwhen ({n}k{at} + 1) * {block} - {n}{at} < {n}to {{ {n}to = ({n}k{at} + 1) * {block} - {n}{at} }}\n")
        fits = "".join(f"rest({n}{at} + {n}go, {group}) == 0 and " for at in letters)
        out += words(f"{inner} = {'0' if is_whole else '0.0'}\nchoose {{\n")
        smallest = min(block for _, (_, _, block), *_ in blocks)
        for is_known in (True, False) if smallest % group == 0 and smallest // group >= 8 else (False,):
            out += words(f"when {fits}{n}to - {n}go == {smallest} {{\n" if is_known else f"when {fits}rest({n}to - {n}go, {group}) == 0 {{\n")
            for at, (_, (_, bits, _), *_) in zip(letters, blocks):
                out += words(f"{n}b{at} = {n}{at} + {n}go\n" if bits == 8 else f"{n}b{at} = ({n}{at} + {n}go) / {8 // bits}\n")
            out += words(f"count {n}t below {smallest // group if is_known else f'({n}to - {n}go) / {group}'} {{ {inner} = {inner}")
            for u in range(group):                                              # the numbers of one byte, one after another
                out += words(" + ", product(u))
            out += words(" }\n}\n")
        out += words("otherwise { count ", [loop], f" from {n}go to {n}to - 1 {{ {inner} = {inner} + ", product(None), " } }\n}\n")
        out += words([total], " = ", [total_again], f" + {f'as_float({inner})' if is_whole else inner}")      # the total as written, for an editor
        for at, (_, _, name, *_) in zip(letters, blocks):
            out += words(" * from_bits(shifted(as_int(", [*name[:-1], type(name[-1])("name", f"{name[-1].text}_point", line)], f".{n}k{at}), 23))")
        return out + words(f"\n{n}go = {n}to\n}}")
