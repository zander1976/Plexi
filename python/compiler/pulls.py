"""After blames.py: the way back through an `each`, on all cores.

blames.py writes the way back through `each first as me at i { ... }` as one row after the other, because every row sends its blame to the weights it read,
and two rows may send to the same weight:

    count i below count(first) {           (that row again, and its blame)
        count j below senses { to_first.w.matters = to_first.w.matters + d }
    }

This turns it around, when it can see that it is right, into `each` that go at once:

    1. each b_kept_rows_101 as b_keep_101 at i { }        every row works out its blame again, and keeps the few numbers that it sends on (often one)
    2. each to_first as b_101_0_0_pull at b_101_0_0_t where ... { }
                                                           every weight finds the rows that send to it, and adds what they send

For 2 the place of a weight is taken apart again. w = rest(i, cells) * 15 + j has digits, like a number has: rest(i, cells) and j. A weight knows its own digits
back (rest(i, cells) = w / 15 and j = rest(w, 15)), and what is not in w (here i / cells) it counts through. Only one way may give w: every digit is worth
more than all smaller ones together can make. The compiler knows that before anything runs.

A weight adds in the same order as before: the rows from first to last, and in a row in the order of its loops. So every number is the same, to the last bit,
on one core, all cores and the GPU. Where it cannot see that, the rows go one after the other, as before: when the place of a weight is not made of digits,
a loop goes as far as a row says, two lines send to the same weight, or what is sent needs more than the row keeps.

A weight that counts through i / cells reads every cells-th row. So the rows also go into a copy that is turned around, where those come behind each other.

The row can have more digits: in conv = 2 by 3 by 4 by 4 float, each conv as c at b, k, y, x has b = i / 48, k = rest(i / 16, 3) and so on. And two parts of a
place may be worth as much: back_pool.(((b * 3 + c) * 6 + (y + dy)) * 6 + (x + dx)) has y + dy, which is one digit. Then y is counted, only as far as dy can
follow, and dy is what is left. A weight still adds in the order of the rows, so the bits stay the same.

selfhost/pulls.plexi does the same, and writes the same words.
"""
import re

TURN = True                     # False: as before, one row after the other (to compare, in the tests)
MOST = 1 << 22                  # places that are looked at while compiling, to see that two lines do not send to the same weight
MARK = "b_rows_of_each"
ROW_I, ROW_Q, ROW_M = 0, 1, 2   # what a place is made of: the row, or its digits: i / step and rest(i, step), or more. A loop is 1000 + its step
TOKEN = re.compile(r"\s*(?:(\d+\.\d+)|(\d+)|([A-Za-z_][A-Za-z0-9_]*)|(<=|>=|==|!=|[(){}.,'=+\-*/<>]))")
ZEROS = ("0", "0.0", "false")


class Give(Exception):
    """This each stays one row after the other"""


def tokens_of(line):
    out, at = [], 0
    while line[at:].strip():
        m = TOKEN.match(line, at)
        if not m:
            raise Give()
        at = m.end()
        out.append(("float" if m.group(1) else "int" if m.group(2) else "name" if m.group(3) else "sign", m.group(0).strip()))
    return out


def closing(toks, k):
    """Where the ) is that closes the ( at k. len(toks): there is none"""
    deep = 0
    for j in range(k, len(toks)):
        deep += (toks[j][1] == "(") - (toks[j][1] == ")")
        if deep == 0:
            return j
    return len(toks)


def words(toks):
    return " ".join(t for _, t in toks)


def less(at, n):
    """at - n, also when n is below 0"""
    return f"({at} - {n})" if n >= 0 else f"({at} + {-n})"


def more(name, n):
    return name if n == 0 else f"{name} + {n}" if n > 0 else f"{name} - {-n}"


class Step:
    def __init__(self, kind, toks, parent, at):
        self.kind, self.toks, self.parent, self.at = kind, toks, parent, at      # kind: set, count, when. toks: without count, when and {
        self.target = self.value = None


# A value of ints: {atom: times}, plus. Or None

def added(a, b, sign=1):
    if a is None or b is None:
        return None
    out = dict(a[0])
    for atom, n in b[0].items():
        out[atom] = out.get(atom, 0) + sign * n
        if out[atom] == 0:
            del out[atom]
    return out, a[1] + sign * b[1]


def scaled(a, n):
    return None if a is None else ({atom: v * n for atom, v in a[0].items()} if n else {}, a[1] * n)


class Pull:
    def __init__(self, memories, constants, number, blamed, files, on_gpu, sizes):
        """memories: {name: (how many or None, kind)}, constants: {name: int}, sizes: {name: [20, 30]} for cells = 20 by 30 cell"""
        self.memories, self.constants, self.number, self.blamed, self.files, self.on_gpu = memories, constants, number, blamed, files, on_gpu
        self.sizes, self.digits = sizes, []         # digits: (atom, worth, how many) of the place, the biggest first

    def numbers_of(self, memory):
        return len(self.sizes.get(memory, [1]))

    def path_end(self, toks, k):
        """toks[k] is a memory with many: (its numbers, each as words, and where they end). pool.k.c.y.x has four, back_pool.(a * 4 + b) one"""
        parts, j = [], k + 1
        for _ in range(self.numbers_of(toks[k][1])):
            if j + 1 >= len(toks) or toks[j][1] != ".":
                return None, j
            if toks[j + 1][1] == "(":
                ends = closing(toks, j + 1)
                parts.append(toks[j + 1:ends + 1])
                j = ends + 1
            elif toks[j + 1][0] in ("name", "int"):
                parts.append(toks[j + 1:j + 2])
                j += 2
            else:
                return None, j
        return parts, j

    def target_of(self, s):
        """back_pool.(k * 16 + y) = ..., or weights.k.dy.dx.matters = ...: (the memory, its numbers, the field or None)"""
        t = s.target
        memory = t[0][1]
        if self.memories.get(memory, (None,))[0] is None:
            raise Give()
        numbers, end = self.path_end(t, 0)
        if numbers is None or not (end == len(t) or end + 2 == len(t) and t[end][1] == "." and t[end + 1][0] == "name"):
            raise Give()
        return memory, numbers, t[end + 1][1] if end < len(t) else None

    def as_digits(self, v):
        """The place as a whole, in its digits"""
        if v is None or ROW_I not in v[0] or not self.digits:
            return v
        n = v[0][ROW_I]
        rest_of = {a: x for a, x in v[0].items() if a != ROW_I}
        return added((rest_of, v[1]), ({atom: worth * n for atom, worth, _ in self.digits}, 0))

    def split(self, a, m):
        """a / m and rest(a, m), when a is made of digits of the place: (rest(i, 100) / 10 is digit 2 of 3), or (None, None)"""
        a = self.as_digits(a)
        sizes = {atom: size for atom, _, size in self.digits}
        if a is None or a[1] != 0 or not a[0]:
            return None, None
        high, low, top = {}, {}, 0
        for atom, n in a[0].items():
            if atom not in sizes or n <= 0:
                return None, None
            if n % m == 0:
                high[atom] = n // m
            else:
                low[atom] = n
                top += n * (sizes[atom] - 1)
        if top >= m:
            return None, None
        return (high, 0), (low, 0)

    def ints(self, toks, name_value):
        """What an int is made of, or None. The words are as blames.py writes them: (a + b), (-a), rest(a, b), count(xs)"""
        values, ops, opens, k = [], [], [], 0
        while k < len(toks):
            kind, text = toks[k]
            if kind == "int":
                values.append(({}, int(text)))
            elif kind == "name" and k + 1 < len(toks) and toks[k + 1][1] == "(":
                opens.append((text, len(values), len(ops)))
                k += 1
            elif kind == "name" and k + 1 < len(toks) and toks[k + 1][1] in (".", "'"):
                return None                                          # something in memory, or a slope: not known while compiling
            elif kind == "name":
                values.append(name_value(text))
            elif text == "(":
                opens.append(("", len(values), len(ops)))
            elif text in "+-*/" and kind == "sign":
                ops.append(text if values and opens and len(values) > opens[-1][1] else "neg")
            elif text == ",":
                pass
            elif text == ")":
                if not opens:
                    return None
                name, v, o = opens.pop()
                inside, signs = values[v:], ops[o:]
                del values[v:], ops[o:]
                if name == "rest" and len(inside) == 2 and not signs:
                    a, b = inside
                    if a is None or b is None or b[0] or b[1] <= 0:
                        values.append(None)
                    elif not a[0]:
                        values.append(({}, a[1] % b[1]))
                    else:
                        values.append(self.split(a, b[1])[1])
                elif name == "count" and len(inside) == 1 and not signs and toks[k - 1][1] in self.memories and self.memories[toks[k - 1][1]][0] is not None:
                    values.append(({}, self.memories[toks[k - 1][1]][0]))
                elif name == "" and len(inside) == 1 and signs in ([], ["neg"]):
                    values.append(inside[0] if not signs else scaled(inside[0], -1))
                elif name == "" and len(inside) == 2 and len(signs) == 1:
                    values.append(self.joined(signs[0], inside[0], inside[1]))
                else:
                    values.append(None)
            else:
                return None
            k += 1
        if opens or ops or len(values) != 1:
            return None
        return values[0]

    def joined(self, sign, a, b):
        if a is None or b is None:
            return None
        if sign == "+":
            return added(a, b)
        if sign == "-":
            return added(a, b, -1)
        if sign == "*":
            return scaled(b, a[1]) if not a[0] else scaled(a, b[1]) if not b[0] else None
        if not b[0] and b[1] != 0 and not a[0]:
            return {}, a[1] // b[1]
        if not b[0] and b[1] > 0:
            return self.split(a, b[1])[0]
        return None

    # Reading the rows

    def read(self, lines):
        steps, here = [], None
        for at, line in enumerate(lines):
            toks = tokens_of(line)
            if not toks:
                raise Give()
            first = toks[0][1]
            if len(toks) == 1 and first == "}":
                if here is None:
                    raise Give()
                here = here.parent
                continue
            if first in ("count", "when") and toks[-1][1] == "{":
                step = Step(first, toks[1:-1], here, at)
                steps.append(step)
                here = step
                continue
            if any(t in ("{", "}") for _, t in toks) or toks[0][0] != "name" or first in ("each", "in", "repeat", "take", "add", "clear", "choose", "otherwise", "when", "count"):
                raise Give()
            eq = next((k for k, t in enumerate(toks) if t == ("sign", "=")), None)
            if eq is None or eq == 0:
                raise Give()
            step = Step("set", toks, here, at)
            step.target, step.value = toks[:eq], toks[eq + 1:]
            steps.append(step)
        if here is not None:
            raise Give()
        return steps

    def around(self, step, kind):
        """The counts or the whens around a step, outside first"""
        out, up = [], step.parent
        while up is not None:
            if up.kind == kind:
                out.append(up)
            up = up.parent
        return list(reversed(out))

    # One each

    def turn(self, head, lines):
        """head: count i below count(first) {. lines: what is inside. Gives (what is declared, the lines that take its place)"""
        h = tokens_of(head)
        if not (len(h) == 8 and [t for _, t in h[:5]] == ["count", h[1][1], "below", "count", "("] and h[6][1] == ")" and h[7][1] == "{"):
            raise Give()
        place, rows = h[1][1], h[5][1]
        if rows not in self.memories or self.memories[rows][0] is None:
            raise Give()
        many = self.memories[rows][0]
        steps = self.read(lines)
        # i / step and rest(i, step): the place has digits. More steps are more digits, when each step goes into the next one
        self.digits, found = [], set()
        known = lambda text: ({}, self.constants[text]) if text in self.constants else None
        for s in steps:
            toks = s.value if s.kind == "set" else s.toks
            for k in range(len(toks) - 2):
                by = None                                               # where the step is: (from, to)
                if toks[k][1] == place and toks[k + 1][1] == "/" and (k == 0 or toks[k - 1][1] != "."):
                    by = (k + 2, k + 3 if toks[k + 2][1] != "(" else closing(toks, k + 2) + 1)
                if toks[k][1] == "rest" and toks[k + 1][1] == "(" and toks[k + 2][1] == place and k + 4 < len(toks) and toks[k + 3][1] == ",":
                    by = (k + 4, closing(toks, k + 1))
                if by is None:
                    continue
                n = self.ints(toks[by[0]:by[1]], known)
                if n is None or n[0] or n[1] <= 0:
                    raise Give()
                found.add(n[1])
        if found:
            bounds = sorted(found | {1, many})
            if bounds[-1] != many or any(b % a for a, b in zip(bounds, bounds[1:])):
                raise Give()
            self.digits = [(len(bounds) - j, bounds[j - 1], bounds[j] // bounds[j - 1]) for j in range(len(bounds) - 1, 0, -1)]
        step = self.step = self.digits[0][1] if len(self.digits) == 2 else None     # with two digits the rows can be turned around
        sets = [s for s in steps if s.kind == "set"]
        assigned = {}                   # name -> the lines that set it, but not the first one, if it only says that it begins at 0
        firsts = {}                     # name -> the first line that sets it
        for s in sets:
            if len(s.target) == 1:
                name = s.target[0][1]
                if name not in firsts:
                    firsts[name] = s
                    if len(s.value) == 1 and s.value[0][1] in ZEROS:
                        assigned.setdefault(name, [])
                        continue
                assigned.setdefault(name, []).append(s)
        loops = {s.toks[0][1]: s for s in steps if s.kind == "count"}
        atom_of = {s.toks[0][1]: 1000 + k for k, s in enumerate(steps) if s.kind == "count"}
        made = {}                       # int name -> what it is made of

        def name_value(text):
            if text == place:
                return {ROW_I: 1}, 0                    # as_digits takes it apart, at the end
            if text in loops:
                return {atom_of[text]: 1}, 0
            if text in self.constants:
                return {}, self.constants[text]
            return made.get(text)

        as_digits = self.as_digits

        for s in sets:
            if len(s.target) != 1:
                continue
            name = s.target[0][1]
            if assigned[name] != [s]:
                continue
            up, home = s.parent, firsts[name].parent
            while up is not None and up is not home and up.kind != "when":
                up = up.parent
            if up is not None and up is not home:
                continue                                        # it is set inside a when: that is not always so
            v = as_digits(self.ints(s.value, name_value))
            if v is not None:
                made[name] = v

        def kind_of(name):
            first = firsts.get(name)
            if first is None or len(first.value) != 1:
                return None
            return {"0": "int", "0.0": "float", "false": "bool"}.get(first.value[0][1])

        def range_of(loop):
            t = loop.toks
            if len(t) >= 3 and t[1][1] == "below":
                hi = self.ints(t[2:], name_value)
                if hi is None or hi[0]:
                    raise Give()
                return 0, hi[1]
            to = next((k for k, x in enumerate(t) if x[1] == "to"), None)
            if len(t) < 3 or t[1][1] != "from" or to is None:
                raise Give()
            lo, hi = self.ints(t[2:to], name_value), self.ints(t[to + 1:], name_value)
            if lo is None or hi is None or lo[0] or hi[0]:
                raise Give()
            return lo[1], hi[1] + 1

        pushes = []
        for s in sets:
            first = s.target[0][1]
            if first in self.blamed:
                pushes.append(s)
            elif len(s.target) > 1 or first in self.memories:
                raise Give()                                # something else in memory changes: that stays as it was
        if not pushes:
            raise Give()
        sent_to = {self.target_of(s)[::2] for s in pushes}
        groups = {}                     # (memory, field) -> [slots]
        kept, kept_conds = set(), set()
        for s in pushes:
            t = s.target
            memory, numbers, field = self.target_of(s)
            v = s.value
            if len(v) < len(t) + 2 or v[:len(t)] != t or v[len(t)] != ("sign", "+"):
                raise Give()
            sent = v[len(t) + 1:]
            where, worth = ({}, 0), 1                       # pool.k.c.y.x is ((k * 4 + c) * 10 + y) * 10 + x
            for number, size in reversed(list(zip(numbers, self.sizes.get(memory, [0])))):
                where = added(where, scaled(self.ints(number, name_value), worth))
                worth *= size
            where = as_digits(where)
            if where is None:
                raise Give()
            counts, conds = self.around(s, "count"), self.around(s, "when")
            ranges = {atom_of[c.toks[0][1]]: range_of(c) for c in counts}
            ranges.update({ROW_I: (0, many)} if not self.digits else {atom: (0, size) for atom, _, size in self.digits})
            needs, inline, todo, seen = set(), set(), [sent], set()
            for c in conds:
                if self.around(c, "count"):
                    todo.append(c.toks)
                else:
                    kept_conds.add(c)
            while todo:
                toks = todo.pop()
                for k, (kind, text) in enumerate(toks):
                    if kind != "name" or text in seen:
                        continue
                    before = toks[k - 1][1] if k else ""
                    after = toks[k + 1][1] if k + 1 < len(toks) else ""
                    if before == ".":
                        p = k                                           # where the path begins
                        while p >= 2 and toks[p - 1][1] == "." and toks[p - 2][0] in ("name", "int"):
                            p -= 2
                        owner = toks[p][1]
                        if not (p < k and owner in self.memories and self.memories[owner][0] is not None and (k - p) // 2 <= self.numbers_of(owner)):
                            continue                                    # a field
                    elif after in ("(", "'") or text in ("and", "or", "not", "true", "false"):
                        continue                                        # a function, or a word
                    elif text in self.memories:
                        part = None
                        if self.memories[text][0] is not None:
                            numbers, end = self.path_end(toks, k)
                            if numbers is not None and end + 1 < len(toks) and toks[end][1] == ".":
                                part = toks[end + 1][1]
                        if (text, part) in sent_to or (text, None) in sent_to and self.memories[text][1] == "float":
                            raise Give()                                # it reads what is being sent to
                        continue
                    elif text in self.constants or text in self.files:
                        continue
                    seen.add(text)
                    if text == place or text in loops or text in made:
                        if text in loops and loops[text] not in counts:
                            raise Give()
                        if text != place and text not in loops and any(atom not in ranges for atom in made[text][0]):
                            raise Give()                                # made in a loop that is not around this line
                        needs.add(text)
                        continue
                    defs = assigned.get(text, [])
                    if not defs or text not in firsts:
                        raise Give()
                    if any(set(self.around(a, "count")) & set(counts) for a in defs):
                        # worked out in the same loop: that line again
                        if len(defs) != 1 or any(x[1] == text for x in defs[0].value) or self.around(defs[0], "when") or defs[0].at > s.at:
                            raise Give()
                        inline.add(defs[0])
                        todo.append(defs[0].value)
                        continue
                    if any(a.at > s.at for a in defs) or kind_of(text) is None:
                        raise Give()                                    # it changes after it was sent
                    kept.add(text)
                    needs.add(text)
            # where it goes, taken apart: the biggest digit first
            parts, plus = [], where[1]
            for atom, n in sorted(where[0].items(), key=lambda x: (-x[1], x[0])):
                if n <= 0 or atom not in ranges:
                    raise Give()
                lo, hi = ranges[atom]
                plus += n * lo
                parts.append((atom, n, hi - lo, lo))
            digits = []                 # parts that are worth as much are one digit: y + dy in a convolution
            for part in parts:
                if digits and digits[-1][0] == part[1]:
                    digits[-1] = (part[1], digits[-1][1] + part[2] - 1, digits[-1][2] + [part])
                else:
                    digits.append((part[1], part[2], [part]))
            for j, (n, size, _) in enumerate(digits):
                if any(part[2] <= 0 for part in parts) or n <= sum(m * (sz - 1) for m, sz, _ in digits[j + 1:]):
                    raise Give()
            row_atoms = [ROW_I] if not self.digits else [atom for atom, _, _ in self.digits]
            free = [a for a in row_atoms + [atom_of[c.toks[0][1]] for c in counts] if a not in where[0]]
            groups.setdefault((memory, field), []).append(
                {"step": s, "parts": parts, "digits": digits, "plus": plus, "free": free, "ranges": ranges, "sent": sent, "inline": inline, "needs": needs, "conds": conds,
                 "counts": counts})
        # Do two lines send to the same place? And is every place there?
        for (memory, field), slots in groups.items():
            n = self.memories[memory][0]
            if n > MOST:
                raise Give()
            taken = set()
            for slot in slots:
                places = 1
                for _, _, size, _ in slot["parts"]:
                    places *= size
                if places > MOST:
                    raise Give()
                mine = {slot["plus"]}
                for _, m, size, _ in slot["parts"]:
                    mine = {x + m * d for x in mine for d in range(size)}
                if min(mine) < 0 or max(mine) >= n or mine & taken:
                    raise Give()
                taken |= mine
        kept = sorted(kept, key=lambda name: firsts[name].at)
        kept_conds = sorted(kept_conds, key=lambda c: c.at)
        return self.write(place, rows, many, steps, groups, kept, kept_conds, kind_of, made, loops, firsts, atom_of)

    # Writing

    def write(self, place, rows, many, steps, groups, kept, kept_conds, kind_of, made, loops, firsts, atom_of):
        N, step = self.number, self.step
        keeps, turned = f"b_kept_rows_{N}", f"b_kept_turned_{N}"
        field_of = {name: f"b_kept_{N}_{k}" for k, name in enumerate(kept)}
        cond_of = {c: f"b_kept_{N}_{len(kept) + k}" for k, c in enumerate(kept_conds)}
        gpu = ", on gpu" if rows in self.on_gpu else ""
        is_turned = lambda slot: step is not None and ROW_Q in slot["free"] and ROW_M not in slot["free"]
        any_turned = any(is_turned(slot) for slots in groups.values() for slot in slots)
        declare = [f"layout b_kept_{N} {{", *[f"    {kind_of(name)} {field_of[name]}" for name in kept], *[f"    bool {cond_of[c]}" for c in kept_conds], "}",
                   "memory {", f"    {keeps} = {many} b_kept_{N}, packed by field{gpu}", *[f"    {turned} = {many} b_kept_{N}, packed by field{gpu}"] * any_turned, "}"]
        # 1. every row again, without sending, and it keeps what it sends on
        sent = {id(slot["step"]) for slots in groups.values() for slot in slots}
        live = set(kept)
        for s in steps:
            if s.kind != "set":
                live |= {t for kind, t in s.toks if kind == "name"}
        changed = True
        while changed:
            changed = False
            for s in steps:
                if s.kind == "set" and id(s) not in sent and s.target[0][1] in live:
                    for kind, t in s.value:
                        if kind == "name" and t not in live:
                            live.add(t)
                            changed = True
        is_kept = lambda s: s.kind == "set" and id(s) not in sent and s.target[0][1] in live
        out = [f"each {keeps} as b_keep_{N} at {place} {{"]
        # a count or when stays when something stays inside it, or it is kept
        stays = set()
        for s in steps:
            if is_kept(s) or s in cond_of:
                up = s.parent if s.kind == "set" else s
                while up is not None:
                    stays.add(up)
                    up = up.parent
        ends = {}                       # a step -> the names that are kept at its end
        for name in kept:
            ends.setdefault(firsts[name].parent, []).append(name)
        open_ = []

        def close_to(parent):
            while open_ and open_[-1] is not parent:
                inner = open_.pop()
                out.extend(f"{field_of[name]} = {name}" for name in ends.get(inner, []))
                out.append("}")
        for s in steps:
            if s.parent is not None and s.parent not in stays:
                continue                                    # inside one that is not there
            close_to(s.parent)
            if s.kind == "set":
                if is_kept(s):
                    out.append(words(s.toks))
                continue
            if s in cond_of:
                out.append(f"{cond_of[s]} = {words(s.toks)}")
            if s in stays:
                out.append(f"{s.kind} {words(s.toks)} {{")
                open_.append(s)
        close_to(None)
        out.extend(f"{field_of[name]} = {name}" for name in ends.get(None, []))
        out.append("}")
        if any_turned:
            q = many // step
            out += [f"each {turned} as b_turn_{N} at b_j_{N} {{", f"b_i_{N} = rest(b_j_{N}, {q}) * {step} + b_j_{N} / {q}",
                    *[f"{name} = {keeps}.b_i_{N}.{name}" for name in [*field_of.values(), *cond_of.values()]], "}"]
        # 2. every place gathers what was sent to it. Two lines never send to the same place, so each line has an each of its own, over the places it sends to
        for g, ((memory, field), slots) in enumerate(groups.items()):
            for z, slot in enumerate(slots):
                pre = f"b_{N}_{g}_{z}"
                item, at, total = f"{pre}_pull", f"{pre}_t", f"{pre}_x"
                taken = less(at, slot["plus"])
                tests, digits = [f"{taken} >= 0"], []
                for n, size, _ in slot["digits"]:
                    digits.append(f"{taken} / {n}")
                    tests.append(f"{taken} / {n} < {size}")
                    taken = f"rest({taken}, {n})"
                tests.append(f"{taken} == 0")
                out.append(f"each {memory} as {item} at {at} where {' and '.join(tests)} {{")
                out.append(f"{total} = {field if field else item}")
                names = {}
                for j, (n, size, parts) in enumerate(slot["digits"]):
                    out.append(f"{pre}_d{j} = {digits[j]}")
                    if len(parts) == 1:
                        names[parts[0][0]] = more(f"{pre}_d{j}", parts[0][3])
                closes = 0
                # a digit of more parts, like y + dy: all but the last are counted through, in the order of the rows and loops, and the last is what is left
                # The one before the last only goes as far as the last one can follow, so nothing is counted that is not there.
                counted = sorted(slot["free"] + [part[0] for _, _, parts in slot["digits"] if len(parts) > 1 for part in parts[:-1]])
                left_of = lambda j, parts: f"{pre}_d{j}" + "".join(f" - {names[a] if lo == 0 else less(names[a], lo)}" for a, _, _, lo in parts)
                bounded = {parts[-2][0]: (j, parts) for j, (_, _, parts) in enumerate(slot["digits"]) if len(parts) > 1}
                for atom in counted:
                    lo, hi = slot["ranges"][atom]
                    name = next(c.toks[0][1] for c in slot["counts"] if atom_of[c.toks[0][1]] == atom) if atom >= 1000 else \
                        f"{pre}_{'iqm'[atom]}" if atom < 3 else f"{pre}_r{atom}"
                    if atom in bounded:
                        j, parts = bounded[atom]
                        left, last = left_of(j, parts[:-2]), parts[-1][2] - 1
                        out += [f"{pre}_l{j} = {left} - {last}", f"when {pre}_l{j} < 0 {{ {pre}_l{j} = 0 }}",
                                f"{pre}_h{j} = {left}", f"when {pre}_h{j} > {hi - lo - 1} {{ {pre}_h{j} = {hi - lo - 1} }}",
                                f"count {name} from {more(f'{pre}_l{j}', lo)} to {more(f'{pre}_h{j}', lo)} {{"]
                    else:
                        out.append(f"count {name} below {hi} {{" if lo == 0 else f"count {name} from {lo} to {hi - 1} {{")
                    closes += 1
                    names[atom] = name
                for j, (n, size, parts) in enumerate(slot["digits"]):
                    if len(parts) > 1:
                        atom, _, size, lo = parts[-1]
                        names[atom] = f"{pre}_g{j}"
                        out.append(f"{names[atom]} = {more(left_of(j, parts[:-1]), lo)}")
                for c in slot["counts"]:
                    name = c.toks[0][1]
                    if names[atom_of[name]] != name:
                        out.append(f"{name} = {names[atom_of[name]]}")
                if not self.digits:
                    if names[ROW_I] != place:
                        out.append(f"{place} = {names[ROW_I]}")
                else:
                    out.append(f"{place} = " + " + ".join(names[atom] if worth == 1 else f"{names[atom]} * {worth}" for atom, worth, _ in self.digits))
                for name in sorted((x for x in slot["needs"] if x in made and x != place and x not in loops), key=lambda x: firsts[x].at):
                    out.append(f"{name} = {self.formula(made[name], names)}")
                home, row = keeps, place
                if is_turned(slot) and (slot["needs"] & set(kept) or any(c in cond_of for c in slot["conds"])):
                    home, row = turned, f"{pre}_at"
                    out.append(f"{row} = {names[ROW_M]} * {many // step} + {names[ROW_Q]}")
                for name in sorted((x for x in slot["needs"] if x in field_of), key=lambda x: firsts[x].at):
                    out.append(f"{name} = {home}.{row}.{field_of[name]}")
                tests = [f"{home}.{row}.{cond_of[c]}" if c in cond_of else f"({words(c.toks)})" for c in slot["conds"]]
                if tests:                                   # what the row did not do, is not done here either
                    out.append(f"when {' and '.join(tests)} {{")
                    closes += 1
                for a in sorted(slot["inline"], key=lambda a: a.at):
                    out.append(words(a.toks))
                out.append(f"{total} = {total} + {words(slot['sent'])}")
                out += ["}"] * closes
                out.append(f"{field if field else item} = {total}")
                out.append("}")
        return declare, out

    def formula(self, value, names):
        """An int that the row worked out, from the digits that are there now"""
        text = "(0" + (f" + {value[1]}" if value[1] >= 0 else f" - {-value[1]}")
        for atom, n in sorted(value[0].items()):
            text += f" + ({names[atom]}) * {n}" if n > 0 else f" - ({names[atom]}) * {-n}"
        return text + ")"


def turn_around(text, memories, constants, blamed, files, on_gpu=(), sizes=None):
    """text: what blames.py wrote for one blame_of. Every each in it that can go at once does"""
    lines = text.split("\n")
    if MARK not in lines:
        return text
    if not TURN:
        return "\n".join(line for line in lines if line != MARK)
    number = next((int(m.group(1)) for line in lines for m in [re.match(r"def blame_of_(\d+)\(\) \{$", line)] if m), 0)
    memories = dict(memories)
    blamed = {memory for memory, _ in blamed}
    for line in lines:
        m = re.match(r"    (back_\w+) = (\d+) float(, on gpu)?$", line)
        if m:
            memories[m.group(1)] = (int(m.group(2)), "float")
            blamed.add(m.group(1))
    out, more_lines, k, made = [], [], 0, 0
    while k < len(lines):
        if lines[k] != MARK:
            out.append(lines[k])
            k += 1
            continue
        depth, j = 0, k + 1
        while True:
            depth += lines[j].count("{") - lines[j].count("}")
            if depth == 0:
                break
            j += 1
        made += 1
        try:
            declared, turned = Pull(memories, constants, number * 100 + made, blamed, files, set(on_gpu), sizes or {}).turn(lines[k + 1], lines[k + 2:j])
            more_lines += declared
            out += turned
        except Give:
            out += lines[k + 1:j + 1]
        k = j + 1
    if more_lines:
        at = next(i for i, line in enumerate(out) if line.startswith("def blame_of_"))
        out[at:at] = more_lines
    return "\n".join(out)
