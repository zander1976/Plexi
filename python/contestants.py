"""Who takes part in contest.py. For each contract in contest/: which genes there are, and how genes become a program in plexi."""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
HELPERS = (1, 2, 4, 8, 16)


class Problem:
    """name.plexi in contest/ has the contract: fill(kind, seed), and is_right(). The program puts a def name() behind it."""
    name, kinds, genes = "", [], {}
    usual, sizes = 0, ()

    def contract(self):
        return (HERE / f"contest/{self.name}.plexi").read_text()

    def any_recipe(self, luck, size):
        return {gene: luck.choice(options) for gene, options in self.genes.items()}

    def change(self, recipe, luck):
        """Something small that is more clever than another choice."""

    def without_what_does_nothing(self, recipe):
        return recipe

    def guests(self):
        """What has no genes: written by somebody, in contest/ways."""
        return [{"own": p.stem} for p in sorted((HERE / f"contest/ways/{self.name}").glob("*.plexi"))]

    def source(self, recipe, size):
        if "own" in recipe:
            return {"main": self.begin(recipe, size) + (HERE / f"contest/ways/{self.name}/{recipe['own']}.plexi").read_text().replace("LENGTH", str(size)).replace(
                "GRID", str((size + 2) ** 2)).replace("WIDE", str(size + 2)).replace("CELLS", str(size * size))}
        return self.program(self.without_what_does_nothing(recipe), size)

    def cores(self, recipe):
        return recipe.get("helpers", 1)

    def on_gpu(self, recipe):
        return bool(recipe.get("gpu"))


# From genes to plexi. A sorter works in `both`: twice as much room as it needs. What it has begins at `from`, and `into` is the other half.

SWAP = "    from_was = from\n    from = into\n    into = from_was\n"


def digits(bits):
    out, calls, shift = "", "", 0
    for at, width in enumerate(bits):
        size, last = 2 ** width, at == len(bits) - 1
        digit = f"(both.a / {2 ** shift})" if shift else "both.a"
        digit = f"{digit} + {size // 2}" if last else f"rest({digit}, {size})"         # the last one has the sign in it
        out += f"""def pass{at}() {{
    tally{at} = 0
    count i below amount {{
        a = from + i
        d = {digit}
        tally{at}.d = tally{at}.d + 1
    }}
    a = from
    d = {digit}
    when tally{at}.d < amount {{                        // if they are all the same here, there is nothing to do
        so_far = 0
        count k below {size} {{
            many = tally{at}.k
            tally{at}.k = so_far
            so_far = so_far + many
        }}
        count i below amount {{
            a = from + i
            d = {digit}
            goes = tally{at}.d
            tally{at}.d = goes + 1
            b = into + goes
            both.b = both.a
        }}
    {SWAP.replace(chr(10) + '    ', chr(10) + '        ').strip()}
    }}
}}
"""
        calls += f"    pass{at}()\n"
        shift += width
    memory = "".join(f"    tally{at} = {2 ** width} int\n" for at, width in enumerate(bits))
    return memory, out + f"def order() {{\n{calls}}}\n"


INSERT = """def insert(int low, int until) {
    count at from low + 1 to until - 1 {
        x = both.at
        j = at - 1
        moving = both.j > x
        repeat until not moving {
            next = j + 1
            both.next = both.j
            j = j - 1
            moving = false
            when j >= low { moving = both.j > x }
        }
        next = j + 1
        both.next = x
    }
}
"""


def runs(cut):
    return "", INSERT + f"""def order() {{
    low = 0
    repeat until low >= amount {{
        until = low + {cut}
        when until > amount {{ until = amount }}
        insert(from + low, from + until)
        low = low + {cut}
    }}
    wide = {cut}
    repeat until wide >= amount {{
        low = 0
        repeat until low >= amount {{
            middle = low + wide
            when middle > amount {{ middle = amount }}
            until = middle + wide
            when until > amount {{ until = amount }}
            put_together(from + low, from + middle, from + middle, from + until, into + low)
            low = until
        }}
    {SWAP.replace(chr(10) + '    ', chr(10) + '        ').strip()}
        wide = wide * 2
    }}
}}
def put_together(int a, int a_end, int b, int b_end, int goes) {{
    repeat until a == a_end or b == b_end {{
        x = both.a
        y = both.b
        choose {{
            when y < x {{
                both.goes = y
                b = b + 1
            }}
            otherwise {{
                both.goes = x
                a = a + 1
            }}
        }}
        goes = goes + 1
    }}
    count i below a_end - a {{
        p = a + i
        q = goes + i
        both.q = both.p
    }}
    count i below b_end - b {{
        p = b + i
        q = goes + i
        both.q = both.p
    }}
}}
"""


def quick(cut):
    return "    lows = 64 int\n    ends = 64 int\n", INSERT + f"""def order() {{
    lows.0 = from
    ends.0 = from + amount - 1
    waiting = 1
    repeat until waiting == 0 {{
        waiting = waiting - 1
        low = lows.waiting
        high = ends.waiting
        choose {{
            when high - low < {cut} {{ insert(low, high + 1) }}
            otherwise {{
                middle = low + (high - low) / 2                 // the middle one of three
                a = both.low
                b = both.middle
                c = both.high
                pivot = b
                when (a > b) == (a < c) {{ pivot = a }}
                when (c > a) == (c < b) {{ pivot = c }}
                i = low
                j = high
                repeat until i > j {{
                    repeat until both.i >= pivot {{ i = i + 1 }}
                    repeat until both.j <= pivot {{ j = j - 1 }}
                    when i <= j {{
                        x = both.i
                        both.i = both.j
                        both.j = x
                        i = i + 1
                        j = j - 1
                    }}
                }}
                after = waiting + 1                             // the biggest one waits longest, so 64 is always enough
                choose {{
                    when j - low > high - i {{
                        lows.waiting = low
                        ends.waiting = j
                        lows.after = i
                        ends.after = high
                    }}
                    otherwise {{
                        lows.waiting = i
                        ends.waiting = high
                        lows.after = low
                        ends.after = j
                    }}
                }}
                waiting = waiting + 2
            }}
        }}
    }}
}}
"""


def shell(_):
    return "", """def order() {
    gap = amount / 2
    repeat until gap == 0 {
        count at from from + gap to from + amount - 1 {
            x = both.at
            j = at
            before = j - gap
            moving = both.before > x
            repeat until not moving {
                both.j = both.before
                j = before
                before = j - gap
                moving = false
                when before >= from { moving = both.before > x }
            }
            both.j = x
        }
        gap = gap * 4 / 9
    }
    insert(from, from + amount)
}
""" + INSERT


def heap(_):
    return "", """def sink(int start, int until) {                       // the biggest one goes to the top, every time
    i = start
    x = both.i
    going = true
    repeat until not going {
        big = from + (i - from) * 2 + 1
        going = big < until
        when going {
            other = big + 1
            when other < until { when both.other > both.big { big = other } }
            going = both.big > x
            when going {
                both.i = both.big
                i = big
            }
        }
    }
    both.i = x
}
def order() {
    count k below amount / 2 { sink(from + amount / 2 - 1 - k, from + amount) }
    count k below amount - 1 {
        last = from + amount - 1 - k
        top = from
        x = both.top
        both.top = both.last
        both.last = x
        sink(from, last)
    }
}
"""


def digits_at_home(bits):
    """From the list to another place and back. All digits are counted in one read, because how often they come does not change.
    An even number of turns needs one other place, an odd number two."""
    places = ["list"]
    for at in range(len(bits)):
        left = len(bits) - at
        places.append("list" if left == 1 else "spare2" if left == 2 and len(bits) % 2 else "list" if places[-1] == "spare1" else "spare1")
    memory = "".join(f"    {name} = LENGTH int\n" for name in sorted(set(places) - {"list"})) + "".join(f"    tally{at} = {2 ** b} int\n" for at, b in enumerate(bits))
    digit, shift = [], 0
    for at, width in enumerate(bits):
        d = f"x / {2 ** shift}" if shift else "x"
        digit.append(f"{d} + {2 ** width // 2}" if at == len(bits) - 1 else f"rest({d}, {2 ** width})")
        shift += width
    code = "".join(f"    tally{at} = 0\n" for at in range(len(bits))) + "    in order list as it {\n        x = it.is\n"
    code += "".join(f"        d{at} = {d}\n        tally{at}.d{at} = tally{at}.d{at} + 1\n" for at, d in enumerate(digit)) + "    }\n"
    for at, width in enumerate(bits):
        code += f"    so_far{at} = 0\n    count k below {2 ** width} {{\n        many = tally{at}.k\n        tally{at}.k = so_far{at}\n        so_far{at} = so_far{at} + many\n    }}\n"
    for at, d in enumerate(digit):
        here, there = places[at], places[at + 1]
        code += f"    in order {here} as it {{\n        x = it{'.is' * (here == 'list')}\n        d = {d}\n        goes = tally{at}.d\n        tally{at}.d = goes + 1\n" \
                f"        {there}.goes{'.is' * (there == 'list')} = x\n    }}\n"
    return f"memory {{\n{memory}}}\ndef sort() {{\n{code}}}\n"


NET = """
// Every number asks one other: which of us should be here? They all ask at once, and the same questions work for any list.
layout slot { int is }
memory { slots = SIZE slot, packed by field, on gpu }
def power(int k) -> int {
    out = 1
    count i below k { out = out * 2 }
    return out
}
def sort() {
    each slots as me at i {
        is = 2147483647
        when i < length { is = list.i.is }
    }
    count stage from 1 to BITS {
        count turn from 1 to stage {
            each slots as me at i {
                half = power(stage - turn)
                other = i + half
                first = rest(i / half, 2) == 0
                when turn == 1 { other = i / (half * 2) * half * 4 + half * 2 - 1 - i }        // the one across, like in a mirror
                when turn > 1 and not first { other = i - half }
                theirs = slots.other.is
                choose {
                    when first { when theirs < me.is { is = theirs } }
                    otherwise { when theirs > me.is { is = theirs } }
                }
            }
        }
    }
    each list as me at i { is = slots.i.is }
}
"""


def sorter(recipe, room):
    memory, code = {"digits": digits, "runs": runs, "quick": quick, "shell": shell, "heap": heap}[recipe["method"]](
        recipe["bits"] if recipe["method"] == "digits" else recipe.get("cut"))
    if recipe["looks"]:
        code = code.replace("def order() {", "def really_order() {") + """def is_done() -> bool {
    a = from + amount - 1
    i = from
    repeat until i >= a or both.i > next_one(i) { i = i + 1 }
    return i >= a
}
def next_one(int i) -> int {
    j = i + 1
    return both.j
}
def order() { when not is_done() { really_order() } }
"""
    return f"memory {{\n    both = {room * 2} int\n    from = int\n    into = int\n    amount = int\n{memory}}}\n{code}"


JOIN = """def joinSTEP() {
    a = from
    a_end = from + amount
    b = OTHER.from
    b_end = b + OTHER.amount
    goes = into
    repeat until a == a_end or b == b_end {
        x = both.a
        y = OTHER.both.b
        choose {
            when y < x {
                both.goes = y
                b = b + 1
            }
            otherwise {
                both.goes = x
                a = a + 1
            }
        }
        goes = goes + 1
    }
    count i below a_end - a {
        p = a + i
        q = goes + i
        both.q = both.p
    }
    count i below b_end - b {
        p = b + i
        q = goes + i
        both.q = OTHER.both.p
    }
    amount = amount + OTHER.amount
    from_was = from
    from = into
    into = from_was
}
"""


class Sort(Problem):
    name, kinds, usual = "sort", ["any", "nearly", "back", "few", "small"], 1000000
    genes = {"helpers": HELPERS, "divide": ("pieces", "ranges"), "method": ("digits", "digits", "runs", "quick", "shell", "heap"), "cut": (8, 16, 24, 32, 48, 64),
             "looks": (False, True), "home": (False, True)}

    def begin(self, recipe, length):
        return self.contract().replace("list = 1000 item, packed by field ", f"list = {length} item, packed by field{', on gpu' * self.on_gpu(recipe)} ") + f"\nconstant length = {length}\n"

    def any_bits(self, luck):
        left, out = 32, []
        while left:
            out.append(min(left, luck.randint(4, 14)))
            left -= out[-1]
        if out[-1] < 2:
            out[-2:] = [out[-2] + out[-1]]
        return out

    def any_recipe(self, luck, size):
        recipe = {**super().any_recipe(luck, size), "bits": self.any_bits(luck)}
        recipe["helpers"] = luck.choice([h for h in HELPERS if h * 64 <= size or h == 1])
        return recipe

    def change(self, recipe, luck):
        if luck.random() < 0.3 and len(recipe["bits"]) > 2:             # move one bit from one turn to another
            bits = list(recipe["bits"])
            a, b = luck.sample(range(len(bits)), 2)
            if bits[a] > 3 and bits[b] < 14:
                bits[a], bits[b] = bits[a] - 1, bits[b] + 1
            recipe["bits"] = bits

    def without_what_does_nothing(self, recipe):
        r = dict(recipe)
        if r["method"] == "net":
            return {"method": "net", "gpu": True}
        if r["method"] != "digits":
            r.pop("bits", None)
        if r["method"] not in ("runs", "quick"):
            r.pop("cut", None)
        if r["helpers"] > 1:
            r["home"] = False                   # the list is not theirs
        if r["method"] == "runs":
            r["home"] = False                   # putting together needs another place
        if r["helpers"] == 1:
            r.pop("divide", None)
        if r["home"] and r["method"] == "digits":
            r["looks"] = False
        return r

    def guests(self):
        return super().guests() + [{"method": "net", "gpu": True}] * (sys.platform == "darwin")

    def words(self, r):
        if r["method"] == "net":
            return "a net of questions, on the GPU"
        how = f"digits of {'+'.join(map(str, r['bits']))} bits" if r["method"] == "digits" else f"{r['method']}, insertion below {r['cut']}" if "cut" in r else r["method"]
        return how + (", in the list itself" if r["home"] else "") + (f", divided in {r['divide']}" if r["helpers"] > 1 else "") + ", looks first" * r["looks"]

    def program(self, recipe, length):
        """{file: text}. All of it is ordinary plexi."""
        main = self.begin(recipe, length)
        if recipe["method"] == "net":
            bits = max(1, (length - 1).bit_length())
            return {"main": main + NET.replace("SIZE", str(2 ** bits)).replace("BITS", str(bits))}
        if recipe.get("home"):                      # no other memory for the list, or as little as possible
            if recipe["method"] == "digits":
                return {"main": main + digits_at_home(recipe["bits"]).replace("LENGTH", str(length))}
            code = sorter(recipe, length)
            code = code[:code.index("    both = ")] + code[code.index("    from = int"):]
            return {"main": main + re.sub(r"\bboth\.(\w+)", r"list.\1.is", code) + f"def sort() {{\n    from = 0\n    amount = {length}\n    order()\n}}\n"}
        helpers = recipe["helpers"]
        if helpers == 1:
            return {"main": main + f"""def sort() {{
    in order list as it at i {{ both.i = it.is }}
    from = 0
    into = {length}
    amount = {length}
    order()
    in order list as it at i {{
        a = from + i
        list.i.is = both.a
    }}
}}
""" + sorter(recipe, length)}
        together = lambda phase, who: f"    phase = {phase}\n    together {{\n" + "".join(f"        helper{k}.update()\n" for k in who) + "    }\n"
        main += "\nmemory { phase = int }              // what everyone does now: 0 is the own part, and then how far away the one is to put together with\n"
        files = {}
        if recipe["divide"] == "pieces":
            most, starts = -(-length // helpers), []
            body, step = together(0, range(helpers)), 1
            size = {k: max(0, min(most, length - k * most)) for k in range(helpers)}
            need, join = dict(size), {k: "" for k in range(helpers)}
            now = dict(size)
            while step < helpers:
                who = list(range(0, helpers, step * 2))
                for k in who:
                    now[k] += now[k + step]
                    need[k] = max(need[k], now[k])
                    join[k] += JOIN.replace("OTHER", f"helper{k + step}").replace("STEP", str(step))
                body += together(step, who)
                step *= 2
            for k in range(helpers):
                files[f"helper{k}"] = sorter(recipe, max(1, need[k])) + f"""def begin() {{
    from = 0
    into = {max(1, need[k])}
    amount = {size[k]}
    count i below amount {{
        a = {k * most} + i
        both.i = main.list.a.is
    }}
    order()
}}
""" + join[k] + "def update() {\n    when main.phase == 0 { begin() }\n" + "".join(
                    f"    when main.phase == {2 ** i} {{ join{2 ** i}() }}\n" for i in range(5) if f"def join{2 ** i}()" in join[k]) + "}\n"
            main += f"""def sort() {{
{body}    each list as me at i {{
        a = helper0.from + i
        is = helper0.both.a
    }}
}}
"""
        else:
            for k in range(helpers):
                low = f"it.is >= main.cuts.{k - 1}" if k else ""
                high = f"it.is < main.cuts.{k}" if k < helpers - 1 else ""
                files[f"helper{k}"] = sorter(recipe, length) + f"""def begin() {{
    from = 0
    into = {length}
    amount = 0
    n = 0
    in order main.list as it {{
        when {' and '.join(filter(None, (low, high)))} {{
            both.n = it.is
            n = n + 1
        }}
    }}
    amount = n
    order()
}}
def update() {{ begin() }}
"""
            tries = helpers * 32
            which = "".join(f"""        when i >= starts.{k} {{
            a = helper{k}.from + i - starts.{k}
            out = helper{k}.both.a
        }}
""" for k in range(1, helpers))
            main += f"""memory {{
    cuts = {helpers} int
    starts = {helpers} int
    samples = {tries} int
}}
def sort() {{
    count i below {tries} {{                                // a few of them tell where to cut, so everyone gets about as many
        a = as_int(luck(i, was) * as_float(length))
        when a >= length {{ a = length - 1 }}
        x = list.a.is
        j = i
        going = j > 0
        repeat until not going {{
            k = j - 1
            going = samples.k > x
            when going {{
                samples.j = samples.k
                j = k
                when j == 0 {{ going = false }}
            }}
        }}
        samples.j = x
    }}
    count k below {helpers - 1} {{
        a = (k + 1) * 32
        cuts.k = samples.a
    }}
{together(0, range(helpers))}    starts.0 = 0
{"".join(f"    starts.{k} = starts.{k - 1} + helper{k - 1}.amount{chr(10)}" for k in range(1, helpers))}    each list as me at i {{
        out = 0
        when i < {'starts.1'} {{
            a = helper0.from + i
            out = helper0.both.a
        }}
{which}        is = out
    }}
}}
"""
            for k in range(1, helpers):             # exactly one of them has number i
                if k < helpers - 1:
                    main = main.replace(f"        when i >= starts.{k} {{\n", f"        when i >= starts.{k} and i < starts.{k + 1} {{\n")
        return {"main": main, **files}



# The way to the beer

FLOOD = """memory { line = CELLS int
    tail = int }
def visit(int i, int steps) {
    when map.i.ground != wall and map.i.far > steps {
        map.i.far = steps
        at = tail
        line.at = i
        tail = tail + 1
    }
}
def way() {
    tail = 0
    count i below cells {
        map.i.far = nowhere
        when map.i.ground == beer { visit(i, 0) }
    }
    head = 0
    repeat until head == tail {                     // who is closest goes first, so everyone is visited once
        i = line.head
        head = head + 1
        steps = map.i.far + 1
        x = rest(i, side)
        when x > 0 { visit(i - 1, steps) }
        when x < side - 1 { visit(i + 1, steps) }
        when i >= side { visit(i - side, steps) }
        when i < cells - side { visit(i + side, steps) }
    }
}
"""

SWEEP = """memory { moved = bool }
def less(int a, int b) -> int {
    when b < a { a = b }
    return a
}
def look(int i, int across, int along) {            // the one before in the row, and the one before in the column
    when map.i.ground != wall {
        best = map.i.far - 1
        x = rest(i, side) + across
        when x >= 0 and x < side {
            a = i + across
            best = less(best, map.a.far)
        }
        b = i + along * side
        when b >= 0 and b < cells { best = less(best, map.b.far) }
        when best + 1 < map.i.far {
            map.i.far = best + 1
            moved = true
        }
    }
}
def way() {
    each map as me { far = nowhere
        when ground == beer { far = 0 } }
    moved = true
    repeat until not moved {
        moved = false
        count i below cells { look(i, -1, -1) }
        count k below cells { look(cells - 1 - k, 1, 1) }
    }
}
"""

WAVE = """memory { sum_before = int
    more = bool }
def total_far() -> int {
    total = 0
    in order map as it { total = total + it.far }
    return total
}
def way() {
    each map as me { far = nowhere
        when ground == beer { far = 0 } }
    more = true
    sum_before = 0
    repeat until not more {
        count turn below TURNS {                    // everybody asks the four around, all at once
            each map as me at i where ground != wall {
                best = me.far
                x = rest(i, side)
                a = i - 1
                b = i + 1
                c = i - side
                d = i + side
                when x > 0 { when map.a.far + 1 < best { best = map.a.far + 1 } }
                when x < side - 1 { when map.b.far + 1 < best { best = map.b.far + 1 } }
                when c >= 0 { when map.c.far + 1 < best { best = map.c.far + 1 } }
                when d < cells { when map.d.far + 1 < best { best = map.d.far + 1 } }
                far = best
            }
        }
        now = total_far()
        more = now != sum_before
        sum_before = now
    }
}
"""

STRIP = """// One strip of the map. The first and last row are there once more, for the ones next to it to look at.
memory {
    mine   = SIZE int
    line   = SIZE int
    waits  = SIZE byte
    head   = int
    many   = int
    first  = SIDE int
    last   = SIDE int
    moved  = bool
}
constant startK = START
def visitK(int i, int steps) {
    at = startK + i
    when main.map.at.ground != wall and mine.i > steps {
        mine.i = steps
        when waits.i == 0 {
            waits.i = 1
            tail = head + many
            when tail >= SIZE { tail = tail - SIZE }
            line.tail = i
            many = many + 1
        }
    }
}
def update() {
    when main.round == 0 {
        head = 0
        many = 0
        count i below SIZE {
            mine.i = nowhere
            waits.i = 0
        }
        count i below SIZE {
            at = startK + i
            when main.map.at.ground == beer { visitK(i, 0) }
        }
    }
    when main.round > 0 {
ABOVEBELOW    }
    moved = many > 0
    repeat until many == 0 {
        now = head
        i = line.now
        head = head + 1
        when head == SIZE { head = 0 }
        many = many - 1
        waits.i = 0
        steps = mine.i + 1
        x = rest(i, side)
        when x > 0 { visitK(i - 1, steps) }
        when x < side - 1 { visitK(i + 1, steps) }
        when i >= side { visitK(i - side, steps) }
        when i < SIZE - side { visitK(i + side, steps) }
    }
    count x below side {
        first.x = mine.x
        i = SIZE - side + x
        last.x = mine.i
    }
}
"""


class Way(Problem):
    name, kinds, usual = "way", ["walls", "open", "maze", "many"], 512
    genes = {"method": ("flood", "sweep", "wave", "strips"), "helpers": HELPERS, "packed": ("item", "field"), "turns": (4, 8, 16, 32, 64), "gpu": (False, sys.platform == "darwin")}

    def begin(self, recipe, side):
        text = self.contract().replace("map = 4096 place, packed by item", f"map = {side * side} place, packed by {recipe.get('packed', 'item')}{', on gpu' * self.on_gpu(recipe)}")
        return text.replace("constant side = 64", f"constant side = {side}").replace("constant cells = 4096", f"constant cells = {side * side}")

    def without_what_does_nothing(self, recipe):
        r = dict(recipe)
        if r["method"] in ("flood", "sweep"):
            r["helpers"] = 1
        if r["method"] == "strips" and r["helpers"] == 1:
            r["helpers"] = 2
        if r["method"] != "wave":
            r["gpu"] = False
            r.pop("turns", None)
        if r["gpu"]:
            r["helpers"] = 1
        return r

    def words(self, r):
        return {"flood": "a flood from the beer, with a waiting line", "sweep": "sweeps over the map, there and back", "strips": "a flood in each strip",
                "wave": f"everyone asks the four around, {r.get('turns')} times in a row"}[r["method"]] + f", packed by {r['packed']}" + ", on the GPU" * r["gpu"]

    def program(self, recipe, side):
        main = self.begin(recipe, side)
        if recipe["method"] != "strips":
            return {"main": main + {"flood": FLOOD, "sweep": SWEEP, "wave": WAVE}[recipe["method"]].replace("CELLS", str(side * side)).replace("TURNS", str(recipe.get("turns")))}
        helpers, files = min(recipe["helpers"], side), {}
        rows = [side * (k + 1) // helpers - side * k // helpers for k in range(helpers)]
        for k in range(helpers):
            size, look = rows[k] * side, ""
            if k:
                look += f"        count x below side {{ visit{k}(x, helper{k - 1}.last.x + 1) }}\n"
            if k < helpers - 1:
                look += f"        count x below side {{ visit{k}({size - side} + x, helper{k + 1}.first.x + 1) }}\n"
            files[f"helper{k}"] = STRIP.replace("ABOVEBELOW", look).replace("SIZE", str(size)).replace("SIDE", str(side)).replace("START", str(sum(rows[:k]) * side)) \
                .replace("startK", f"start{k}").replace("visitK", f"visit{k}")
        turns = "".join(f"            helper{k}.update()\n" for k in range(helpers))
        which = "".join(f"        when i >= start{k} and i < {sum(rows[:k + 1]) * side} {{\n            a = i - start{k}\n            out = helper{k}.mine.a\n        }}\n" for k in range(helpers))
        main += f"""memory {{
    round = int
    more  = bool
}}
def way() {{
    round = 0
    more = true
    repeat until not more {{                        // until nobody has heard anything new from the ones next to him
        together {{
{turns}        }}
        more = {" or ".join(f"helper{k}.moved" for k in range(helpers))} or round == 0
        round = round + 1
    }}
    each map as me at i {{
        out = nowhere
{which}        far = out
    }}
}}
"""
        return {"main": main, **files}


# Everyone pulls everyone

class Pull(Problem):
    name, kinds, usual = "pull", ["cloud"], 6000
    genes = {"packed": ("item", "field"), "helpers": HELPERS, "gpu": (False, sys.platform == "darwin")}

    def begin(self, recipe, size):
        return self.contract().replace("all = 1000 thing, packed by item", f"all = {size} thing, packed by {recipe.get('packed', 'item')}{', on gpu' * self.on_gpu(recipe)}")

    def without_what_does_nothing(self, recipe):
        return {**recipe, "helpers": 1} if recipe["gpu"] else recipe

    def words(self, r):
        return f"everyone asks everyone, packed by {r['packed']}" + ", on the GPU" * r["gpu"]

    def program(self, recipe, size):
        return {"main": self.begin(recipe, size) + """def pull() {
    each all as me at i {
        sum_of = pulled(me.place)
        speed = speed + sum_of * 0.001
        place = place + speed * 0.01
    }
}
"""}


PROBLEMS = {p.name: p for p in (Sort(), Way(), Pull())}
