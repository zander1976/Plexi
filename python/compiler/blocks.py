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
""", line)


class One:
    def __init__(self, file, tokens, memories):
        self.file, self.tokens, self.memories = file, tokens, memories
        self.used = {}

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
