"""Meaning in, a question for a solver out: is there any input that breaks a promise?

This follows a function without running it, with unknown values for what goes in. Everything works like in the C
that emit_c.py writes: floats of 32 bits that round, ints of 32 bits that wrap around. So a proof is about
the real program, not about numbers as we learn them at school.

Ordinary numbers go in: not infinite, and not `not a number`. What comes out of a sum can be both.

Memory begins as anything it could be. A loop is followed once, from any state it could be in. Then nothing is known about what
the loop changes, except what the contract of the file promises. So such a promise has to be true again after every round. That
works because of one rule of plexi: only the owner changes memory. Nobody else can break the promise, so nobody else is looked at."""
import struct
import time

import z3

from . import matrix, meaning
from .checker import TOUCHING, find_all

LONGEST_LOOP = 100
FLOAT, NEAREST = z3.Float32(), z3.RNE()


class CannotFollow(Exception):
    """Why this function is too much for the proof."""


def number(text, kind):
    if kind == "float":
        return z3.simplify(z3.fpToFP(NEAREST, z3.RealVal(text), FLOAT))
    if kind == "bool":
        return z3.BoolVal(text == "true")
    return z3.BitVecVal(int(text), 8 if kind == "byte" else 32)


def unknown(kind, name, layouts):
    """Something that can be anything. A layout is a dict, with one of these for every field."""
    if kind == "float":
        return z3.FP(name, FLOAT)
    if kind == "int":
        return z3.BitVec(name, 32)
    if kind == "bool":
        return z3.Bool(name)
    if kind in layouts:
        return {f.name: unknown(f.type, f"{name}.{f.name}", layouts) for f in layouts[kind]}
    raise CannotFollow(f"{kind} goes in")


def leaves(value):
    if isinstance(value, dict):
        for part in value.values():
            yield from leaves(part)
    else:
        yield value


def choose(question, yes, no):
    if yes is no:
        return yes
    if isinstance(yes, dict):
        return {name: choose(question, yes[name], no[name]) for name in yes}
    if isinstance(yes, Cells):
        return Cells(lambda at: choose(question, yes.get(at), no.get(at)))
    return z3.If(question, yes, no)


def each_leaf(value, work):
    return {name: each_leaf(part, work) for name, part in value.items()} if isinstance(value, dict) else work(value)


class Cells:
    """One field of a group: give it a number, and it says what is there. After a change this is a new one, that asks the old one."""

    def __init__(self, ask):
        self.ask, self.known = ask, []

    def get(self, at):
        for before, value in self.known:
            if before.eq(at):
                return value
        value = self.ask(at)
        self.known.append((at, value))
        return value


GROUP = "@"                 # goes before the name of a group, among the names
ROW = "@row"                # which item it is about, where the source is about all of them


class Every:
    """Something that is true for every item. It is only used for the items that matter."""

    def __init__(self, group, question):
        self.group, self.question, self.done = group, question, []


class Follower:
    """Follows one function. Collects everything that must be true on the way."""

    def __init__(self, module, function, keeps=(), at_the_start=False, without=(), is_rough=False):
        """keeps are promises of a contract. Then this is about those, and nothing else. without has (promise, line): a promise that
        is not true all the time in the loop in that line, so there we do not count on it."""
        self.without = without
        # Rough: what floats become after adding or dividing can be anything, and so can the answer of a function. That is much
        # less to think about. What is true then is always true.
        self.is_rough = is_rough
        self.module, self.function, self.keeps = module, function, keeps
        self.always = []            # true for what is unknown, wherever we are
        self.is_quiet = False       # only what comes out matters now, and duties were there already
        self.made = 0
        self.asked = {}             # group -> every number that was asked for
        self.shows = []             # (words, value), to tell what goes wrong
        self.functions = {f.name: f for f in module.functions}
        self.known = []             # what we may count on
        self.duties = []            # (words, when we get there, what must be true then)
        self.inputs = {p.name: unknown(p.type, p.name, module.layouts) for p in function.params}
        for value in leaves(self.inputs):
            if z3.is_fp(value):
                self.known.append(z3.Not(z3.Or(z3.fpIsInf(value), z3.fpIsNaN(value))))
        for promise in function.promises:
            if promise.is_expected:
                self.known.append(self.value(promise.value, self.inputs, z3.BoolVal(True), function))
        names, yes = dict(self.inputs), z3.BoolVal(True)
        for name, group in module.groups.items():
            if group.rows or function.touches_memory and not name.endswith("_past_"):
                names[GROUP + name] = self.at_first(name) if at_the_start or group.rows else self.anything(name, module.shown[name])
        if not at_the_start:
            self.assume_kept(names, yes, None)
        self.names = names
        self.result = self.follow(function, names, yes, True)

    def follow(self, function, names, here, is_ours):
        """What this function gives back. `here` is when we get to this place at all."""
        came_in = dict(names)
        for before in function.before:
            came_in[before.name] = self.value(before.value, came_in, here, function)
        names |= {before.name: came_in[before.name] for before in function.before}
        result = self.statements(function.body, names, here, function)
        came_in |= {name: value for name, value in names.items() if name.startswith(GROUP)}
        came_in["result"] = result
        if is_ours and self.keeps:
            self.keep(came_in, here, "", None)
        for promise in function.promises if is_ours and not self.keeps else []:
            if not promise.is_expected:
                self.duty(f"promises {promise.words}", here, self.is_true(promise, came_in, here, function))
        return result

    # What is known, and what has to be true

    def know(self, fact):
        """From here on. What comes before may not count on it."""
        if not self.is_quiet:
            self.known.append(fact)

    def duty(self, words, here, true, kept=None):
        if self.is_quiet:
            return
        if self.keeps and not kept:          # if this is not true the program stops, and then no promise is broken
            self.know(z3.Implies(here, true))
            return
        self.duties.append((words, here, true, len(self.known), kept))

    def new(self, kind, name):
        self.made += 1
        return unknown(kind, f"{name}'{self.made}", self.module.layouts)

    def is_true(self, promise, names, here, function):
        """One yes or no. If it is about every item, then about any item, and that is just as good."""
        if promise.value.group is None:
            return self.value(promise.value, names, here, function)
        row = self.new("int", "the item")
        self.shows.append(("item", row))
        inside = self.is_there(promise.value.group, row, names)
        return z3.Implies(inside, self.value(promise.value, {**names, ROW: row}, z3.And(here, inside), function))

    def kept_at(self, line):
        return [(at, promise) for at, promise in enumerate(self.keeps) if (at, line) not in self.without]

    def keep(self, names, here, where, line):
        for at, promise in self.kept_at(line):
            self.duty(f"{promise.words}{where}", here, self.is_true(promise, names, here, self.function), (at, line))

    def assume_kept(self, names, here, line):
        for _, promise in self.kept_at(line):
            if promise.value.group is None:
                self.know(z3.Implies(here, self.quietly(promise.value, names)))
                continue
            names = dict(names)
            self.know(Every(promise.value.group, lambda row, promise=promise, names=names: z3.Implies(
                z3.And(here, self.is_there(promise.value.group, row, names)), self.quietly(promise.value, {**names, ROW: row}))))

    def quietly(self, value, names):
        was, self.is_quiet = self.is_quiet, True
        result = self.value(value, names, z3.BoolVal(True), self.function)
        self.is_quiet = was
        return result

    def facts(self, until):
        """Everything that is known by then. What is true for every item is said about each item that was asked for."""
        out = []
        for fact in self.known[:until]:
            if not isinstance(fact, Every):
                out.append(fact)
                continue
            for _ in range(3):                  # an answer can ask for another item
                for row in list(self.asked.get(fact.group, [])):
                    if not any(row.eq(before) for before, _ in fact.done):
                        fact.done.append((row, fact.question(row)))
            out += [true for _, true in fact.done]
        return out + self.always

    # Memory. A group is how many there are, and Cells for every field. One single thing is a group of one.

    def is_there(self, group, row, names):
        return z3.And(row >= 0, row < names[GROUP + group]["count"])

    def anything(self, name, shown):
        """What can be in memory: whatever fits in it."""
        group = self.module.groups[name]
        room = number(str(group.count or 1), "int")
        count = self.new("int", f"count({shown})") if group.is_room else room
        if group.is_room:
            self.always.append(z3.And(count >= 0, count <= room))
            self.shows.append((f"count({shown})", count))
        return {"count": count, "data": self.unknown_cells(name, group.type, shown, group.count is None)}

    def unknown_cells(self, name, kind, shown, is_one=False):
        if kind in self.module.layouts:
            return {f.name: self.unknown_cells(name, f.type, f"{shown}.{f.name}", is_one) for f in self.module.layouts[kind]}
        reads = []

        def ask(at):
            value = self.new(kind, shown)
            for before, was in reads:           # the same place has the same thing in it
                self.always.append(z3.Implies(before == at, was == value))
            reads.append((at, value))
            if is_one:
                self.shows.append((shown, value))
            return value
        return Cells(ask)

    def at_first(self, name):
        """What is there when the program begins."""
        group, start = self.module.groups[name], self.module.starts[name]
        zero = lambda kind: {f.name: zero(f.type) for f in self.module.layouts[kind]} if kind in self.module.layouts else \
            number("false" if kind == "bool" else "0", kind)
        if group.rows:
            return {"count": number(str(group.count), "int"), "data": self.from_table(group.type, group.rows)}
        value = number(start.text, group.type) if start else zero(group.type)
        return {"count": number("0" if group.is_room else str(group.count or 1), "int"),
                "data": each_leaf(value, lambda leaf: Cells(lambda at: leaf))}

    def from_table(self, kind, rows):
        if kind in self.module.layouts:
            return {f.name: self.from_table(f.type, [row[i] for row in rows]) for i, f in enumerate(self.module.layouts[kind])}
        values = [number(row.text, kind) for row in rows]

        def ask(at):
            if z3.is_bv_value(z3.simplify(at)):
                row = z3.simplify(at).as_signed_long()
                return values[row] if 0 <= row < len(values) else values[0]         # there is a duty that says it is never outside
            found = values[-1]
            for row in range(len(values) - 2, -1, -1):
                found = z3.If(at == row, values[row], found)
            return found
        return Cells(ask)

    def look(self, group, fields, at, names):
        data = names[GROUP + group]["data"]
        for name in fields:
            data = data[name]
        asked = self.asked.setdefault(group, [])
        if not any(at.eq(before) for before in asked):
            asked.append(at)
        return each_leaf(data, lambda cells: cells.get(at))

    def put(self, group, fields, names, change):
        """change(at, old) gives what is there now. old is only the part that fields say."""
        def inside(data, fields):
            if fields:
                return {**data, fields[0]: inside(data[fields[0]], fields[1:])}
            known = Cells(lambda at: change(at, each_leaf(data, lambda cells: cells.get(at))))
            return self.leaves_of(data, known, [])
        now = names[GROUP + group]
        names[GROUP + group] = {**now, "data": inside(now["data"], fields)}

    def leaves_of(self, data, known, path):
        if isinstance(data, dict):
            return {name: self.leaves_of(part, known, path + [name]) for name, part in data.items()}

        def ask(at):
            value = known.get(at)
            for name in path:
                value = value[name]
            return value
        return Cells(ask)

    def index(self, node, names, here, function):
        at = self.value(node.index, names, here, function)
        if not (isinstance(node.index, meaning.Const) and node.memory not in self.module.varies):
            self.duty(f"line {node.line}: {self.module.shown[node.memory]} has this item", here, self.is_there(node.memory, at, names))
        return at

    def value_place(self, node, names, here, function):
        if node.group and node.group.startswith(TOUCHING):
            raise CannotFollow("it looks at what touches")
        return self.look(node.memory, node.fields, names[ROW] if node.group else self.index(node, names, here, function), names)

    def value_count(self, node, names, *_):
        return names[GROUP + node.memory]["count"]

    def value_sum(self, node, *_):
        return self.new(node.type, "a sum")     # it can be anything

    def value_outside(self, node, *rest):
        for arg in node.args:
            if arg.type not in ("text", "many"):
                self.value(arg, *rest)
        return self.new(node.type, node.name) if node.type else None

    # Statements that change memory

    def set_place(self, node, names, here, function):
        target = node.target
        if target.group is None:
            at = self.index(target, names, here, function)
            new = self.value(node.value, names, here, function)
            self.put(target.memory, target.fields, names, lambda i, old: choose(i == at, new, old))
            return
        old_names = dict(names)

        def question(row, here):
            those = {**old_names, ROW: row}
            is_meant = [self.is_there(target.memory, row, old_names)]
            for field, value in zip(self.module.groups[target.memory].names or [], node.names or []):
                is_meant.append(self.look(target.memory, [field], row, those) == self.value(value, old_names, here, function))
            if node.where:
                is_meant.append(self.value(node.where, those, z3.And(here, *is_meant), function))
            return z3.And(*is_meant), those
        row = self.new("int", "any item")
        is_meant, those = question(row, here)
        self.value(node.value, those, z3.And(here, is_meant), function)        # for the duties

        def change(at, old):
            was, self.is_quiet = self.is_quiet, True
            is_meant, those = question(at, here)
            new = self.value(node.value, those, here, function)
            self.is_quiet = was
            return choose(is_meant, new, old)
        self.put(target.memory, target.fields, names, change)

    def add(self, node, names, here, function):
        new, now = self.value(node.value, names, here, function), names[GROUP + node.memory]
        room = number(str(self.module.groups[node.memory].count), "int")
        self.know(z3.Implies(here, now["count"] < room))        # or the program stops here
        self.put(node.memory, [], names, lambda at, old: choose(at == now["count"], new, old))
        names[GROUP + node.memory] = {**names[GROUP + node.memory], "count": now["count"] + 1}

    def remove(self, node, names, here, function):
        """What is left was there before, in another place, and was not meant."""
        old_names, now, name = dict(names), names[GROUP + node.memory], node.memory
        count = self.new("int", f"count({self.module.shown[name]})")
        self.always.append(z3.And(count >= 0, count <= now["count"]))

        def came_from(at, _):
            was, self.is_quiet = self.is_quiet, True
            row = self.new("int", "before")
            those, meant = {**old_names, ROW: row}, []
            for field, value in zip(self.module.groups[name].names or [], node.names or []):
                meant.append(self.look(name, [field], row, those) == self.value(value, old_names, here, function))
            if node.where:
                meant.append(self.value(node.where, those, here, function))
            self.always.append(z3.Implies(z3.And(at >= 0, at < count), z3.And(row >= 0, row < now["count"], z3.Not(z3.And(*meant)))))
            found = self.look(name, [], row, old_names)
            self.is_quiet = was
            return found
        self.put(name, [], names, came_from)
        names[GROUP + name] = {**names[GROUP + name], "count": count}

    def each(self, node, names, here, function):
        """Everybody at once, so follow one of them. What all others were does not change meanwhile."""
        old_names = dict(names)

        def one(row, here):
            those = {**old_names, "each ": True, node.item: self.look(node.memory, [], row, old_names)}
            those |= {other.item: self.look(other.memory, [], row, old_names) for other in node.others}
            if node.place:
                those[node.place] = row
            here = z3.And(here, self.is_there(node.memory, row, old_names))
            is_meant = z3.And(here, self.value(node.where, those, here, function)) if node.where else here
            before = those[node.item]
            self.statements(node.body, those, is_meant, function)
            return choose(is_meant, those[node.item], before)
        one(self.new("int", "any item"), here)

        def change(at, _):
            was, self.is_quiet = self.is_quiet, True
            found = one(at, here)
            self.is_quiet = was
            return found
        self.put(node.memory, [], names, change)

    # Loops: once, from anywhere

    def changes(self, body):
        """(names of variables, groups) that this can change."""
        waiting, seen, variables, groups = [body], set(), set(), set()
        while waiting:
            now = waiting.pop()
            for node in find_all(now, object):
                if isinstance(node, meaning.SetLocal) and now is body:
                    variables.add(node.name)
                elif isinstance(node, meaning.SetMine) and now is body:
                    variables.add(node.item)
                elif isinstance(node, meaning.SetPlace):
                    groups.add(node.target.memory)
                elif isinstance(node, (meaning.Add, meaning.AddText, meaning.Remove, meaning.Clear, meaning.DropLast, meaning.Spill, meaning.Reset, meaning.Load, meaning.Landed, meaning.Each)):
                    groups.add(node.memory)
                elif isinstance(node, meaning.Call) and node.name not in seen:
                    seen.add(node.name)
                    waiting.append(self.functions[node.name].body)
        return variables, groups

    def forget(self, body, names, here, line):
        """After any number of rounds. What the file promises is still true then, if every round keeps it."""
        variables, groups = self.changes(body)
        for name in variables & set(names):
            names[name] = each_leaf(names[name], lambda leaf: z3.FreshConst(leaf.sort(), name))
        for name in groups:
            if GROUP + name in names:
                names[GROUP + name] = self.anything(name, self.module.shown[name])
        self.assume_kept(names, here, line)

    def loop(self, node, names, here, function, begin):
        """begin(names) says what is so in a round: (when there is one, what is known then)"""
        self.keep(names, here, f", before the loop in line {node.line}", node.line)
        self.forget(node.body, names, here, node.line)
        those = dict(names)
        there = begin(those)
        self.statements(node.body, those, there, function)
        self.keep(those, there, f", after a round of the loop in line {node.line}", node.line)
        self.forget(node.body, names, here, node.line)

    def in_order(self, node, names, here, function):
        def begin(those):
            row = self.new("int", "any item")
            there = z3.And(here, self.is_there(node.memory, row, those))
            for name, item in [(node.memory, node.item), *[(o.memory, o.item) for o in node.others]]:
                those[item] = self.look(name, [], row, those)
            for name in self.module.layouts.get(self.module.groups[node.memory].type, []):
                if name.type in ("int", "float", "bool"):
                    self.shows.append((f"{node.item}.{name.name}", those[node.item][name.name]))
            if node.place:
                those[node.place] = row
            if isinstance(node.nearest, meaning.NearestTo):
                for value in filter(None, (node.nearest.place, node.nearest.within)):
                    self.value(value, those, here, function)
            if node.where:
                there = z3.And(there, self.value(node.where, those, there, function))
            return there
        self.loop(node, names, here, function, begin)

    def in_pairs(self, node, names, here, function):
        def begin(those):
            rows = [self.new("int", "any item") for _ in node.items]
            for item, place, row in zip(node.items, node.places, rows):
                those[item] = self.look(node.memory, [], row, those)
                those |= {place: row} if place else {}
            return z3.And(here, rows[0] < rows[1], *[self.is_there(node.memory, row, those) for row in rows])
        self.loop(node, names, here, function, begin)

    def repeat(self, node, names, here, function):
        self.loop(node, names, here, function,
                  lambda those: z3.And(here, z3.Not(self.value(node.until, those, here, function))))
        self.know(z3.Implies(here, self.quietly(node.until, names)))

    def find(self, node, names, here, function):
        found, row = self.new("bool", "found"), self.new("int", "what is found")
        there = z3.And(here, found)
        one, other = dict(names), dict(names)
        one[node.item] = self.look(node.memory, [], row, names)
        if node.place:
            one[node.place] = row
        true = [self.is_there(node.memory, row, names)]
        for field, value in zip(self.module.groups[node.memory].names or [], node.names or []):
            true.append(self.look(node.memory, [field], row, names) == self.value(value, names, here, function))
        if isinstance(node.nearest, meaning.NearestTo):
            for value in filter(None, (node.nearest.place, node.nearest.within)):
                self.value(value, names, here, function)
        if node.where:
            true.append(self.value(node.where, one, z3.And(here, *true), function))
        self.always.append(z3.Implies(there, z3.And(*true)))
        self.statements(node.body, one, there, function)
        self.statements(node.otherwise, other, z3.And(here, z3.Not(found)), function)
        self.join(names, found, one, other)

    def file(self, node, names, here, function):
        """The disk can say no. If not, memory is whatever was in the file."""
        works, other = self.new("bool", "the disk works"), dict(names)
        self.statements(node.otherwise, other, z3.And(here, z3.Not(works)), function)
        one = dict(names)
        if isinstance(node, (meaning.Load, meaning.Landed)):
            for name in [node.memory] if node.memory in self.module.groups else self.module.groups:
                if GROUP + name in one:
                    one[GROUP + name] = self.anything(name, self.module.shown[name])
        self.join(names, works, one, other)

    @staticmethod
    def join(names, question, yes, no):
        for name in names:
            names[name] = choose(question, yes[name], no[name])

    def statements(self, body, names, here, function):
        """Changes names. Gives back what is returned."""
        for node in body:
            if isinstance(node, meaning.Return):
                return self.value(node.value, names, here, function)
            if isinstance(node, meaning.SetLocal):
                new = self.value(node.value, names, here, function)
                names[node.name] = self.changed(names[node.name], node.fields, new) if node.fields else new
            elif isinstance(node, meaning.CountUp):
                self.count_up(node, names, here, function)
            elif isinstance(node, meaning.Choose):
                self.choices(node.cases, node.otherwise, names, here, function)
            elif isinstance(node, meaning.SetMine):
                names[node.item] = self.changed(names[node.item], node.fields, self.value(node.value, names, here, function))
            elif isinstance(node, meaning.Run):
                self.value(node.call, names, here, function)
            elif isinstance(node, meaning.Stop):
                self.know(z3.Not(here))
            elif isinstance(node, meaning.Clear):
                names[GROUP + node.memory] = {**names[GROUP + node.memory], "count": number("0", "int")}
            elif isinstance(node, meaning.Spill):
                if names.get("each "):
                    raise CannotFollow("everybody spills something into one place")
                target = meaning.Place(node.memory, node.index, node.fields, "int", None, node.line)
                self.set_place(meaning.SetPlace(target, meaning.Binary("+", target, node.value, "int", None), None), names, here, function)
            elif isinstance(node, meaning.DropLast):
                names[GROUP + node.memory] = {**names[GROUP + node.memory], "count": names[GROUP + node.memory]["count"] - 1}
            elif isinstance(node, meaning.Reset):
                names[GROUP + node.memory] = self.at_first(node.memory)
            elif isinstance(node, (meaning.Load, meaning.Save, meaning.Landed)):
                self.file(node, names, here, function)
            elif isinstance(node, meaning.Ahead):
                pass                                            # the file comes in at Landed
            elif isinstance(node, meaning.Leave):
                raise CannotFollow("it leaves a loop")
            elif type(node) in self.WAYS:
                self.WAYS[type(node)](self, node, names, here, function)
            else:
                raise CannotFollow("it adds text" if isinstance(node, meaning.AddText) else "it lets files run together")
        return None

    WAYS = {meaning.SetPlace: set_place, meaning.Add: add, meaning.Remove: remove, meaning.Each: each, meaning.InOrder: in_order,
            meaning.InPairs: in_pairs, meaning.Repeat: repeat, meaning.Find: find}

    def changed(self, whole, fields, new):
        return {**whole, fields[0]: self.changed(whole[fields[0]], fields[1:], new)} if fields else new

    def count_up(self, node, names, here, function):
        """If the source says how often, and that is not long, this goes through all of them."""
        numbers = range(int(node.first.text), int(node.last.text) + (not node.is_below)) if isinstance(node.first, meaning.Const) and \
            isinstance(node.last, meaning.Const) else None
        if numbers is None or len(numbers) > (8 if self.changes(node.body)[1] else LONGEST_LOOP):
            first, last = (self.value(v, names, here, function) for v in (node.first, node.last))

            def begin(those):
                at = those[node.name] = self.new("int", node.name)
                return z3.And(here, at >= first, at < last if node.is_below else at <= last)
            self.loop(node, names, here, function, begin)
            return
        for i in numbers:
            names[node.name] = number(str(i), "int")
            self.statements(node.body, names, here, function)

    def choices(self, cases, otherwise, names, here, function):
        if not cases:
            self.statements(otherwise, names, here, function)
            return
        question, body = cases[0]
        yes = self.value(question, names, here, function)
        one, other = dict(names), dict(names)
        self.statements(body, one, z3.And(here, yes), function)
        self.choices(cases[1:], otherwise, other, z3.And(here, z3.Not(yes)), function)
        self.join(names, yes, one, other)

    # Values

    def value(self, node, names, here, function):
        work = getattr(self, "value_" + type(node).__name__.lower(), None)
        if work is None:
            raise CannotFollow("it looks at text")
        if self.is_rough and node.type in ("float", *matrix.LAYOUTS) and isinstance(node, (meaning.Binary, meaning.Basic, meaning.Unary)) \
                and not (isinstance(node, meaning.Binary) and isinstance(node.right, meaning.Const) and node.op in "+-") or \
                self.is_rough and isinstance(node, meaning.Call) and node.type is not None:
            return self.new(node.type, "something")
        return work(node, names, here, function)

    def value_const(self, node, *_):
        return number(node.text, node.type)

    def value_local(self, node, names, *_):
        return names[node.name]

    def value_inside(self, node, *rest):
        value = self.value(node.value, *rest)
        for name in node.fields:
            value = value[name]
        return value

    def value_make(self, node, *rest):
        return {f.name: self.value(a, *rest) for f, a in zip(self.module.layouts[node.type], node.args)}

    def value_unary(self, node, *rest):
        value = self.value(node.value, *rest)
        if node.op == "not":
            return z3.Not(value)
        if node.type in matrix.VECTORS:
            return {axis: z3.fpMul(NEAREST, v, number("-1", "float")) for axis, v in value.items()}
        return -value

    def value_binary(self, node, names, here, function):
        left = self.value(node.left, names, here, function)
        if node.op in ("and", "or"):        # the right side is only looked at if the left side did not decide
            there = z3.And(here, left if node.op == "and" else z3.Not(left))
            right = self.value(node.right, names, there, function)
            return (z3.And if node.op == "and" else z3.Or)(left, right)
        right = self.value(node.right, names, here, function)
        if node.left.type == "mat4":
            return self.times(left, right, node.right.type)
        if node.type in matrix.VECTORS:
            if node.left.type == "float":
                left, right = right, left
            return {axis: self.sum(node.op, v, right[axis] if isinstance(right, dict) else right) for axis, v in left.items()}
        return self.sum(node.op, left, right, is_byte=node.left.type == "byte")

    # A vec4 or mat4 as lists, and back

    @staticmethod
    def columns(m):
        return [[*m[name].values(), m[name + "_w"]] for name in matrix.COLUMNS]

    @staticmethod
    def from_columns(columns):
        out = {}
        for name, column in zip(matrix.COLUMNS, columns):
            out |= {name: dict(zip("xyz", column)), name + "_w": column[3]}
        return out

    def times(self, m, right, kind):
        """In the same order as matrix.c, because floats round."""
        columns, one = self.columns(m), number("1.0", "float")
        if kind == "mat4":
            return self.from_columns([list(self.times(m, dict(zip("xyzw", c)), "vec4").values()) for c in self.columns(right)])
        given, out = list(right.values()), {}
        for row, axis in enumerate("xyz" if kind == "vec3" else "xyzw"):
            parts = [z3.fpMul(NEAREST, columns[i][row], v) for i, v in enumerate(given)] + [columns[3][row]] * (kind == "vec3")
            total = parts[0]
            for part in parts[1:]:
                total = z3.fpAdd(NEAREST, total, part)
            out[axis] = total
        return out

    def part_of(self, node, values, here):
        """m.i, and m after a change there."""
        kind, what = node.name.split("_")
        whole, at, size = values[0], values[1], matrix.SIZES[kind]
        if not isinstance(node.args[1], meaning.Const):
            self.duty(f"line {node.line}: a {kind} has this part", here, z3.And(at >= 0, at < size))
        parts = [dict(zip("xyzw", c)) for c in self.columns(whole)] if kind == "mat4" else list(whole.values())
        if what == "with":
            parts = [choose(at == i, values[2], part) for i, part in enumerate(parts)]
            return self.from_columns([list(p.values()) for p in parts]) if kind == "mat4" else dict(zip("xyzw", parts))
        found = parts[-1]
        for i in range(size - 2, -1, -1):
            found = choose(at == i, parts[i], found)
        return found

    @staticmethod
    def sum(op, a, b, is_byte=False):
        if op in ("+", "-", "*", "/"):
            if z3.is_fp(a):
                return {"+": z3.fpAdd, "-": z3.fpSub, "*": z3.fpMul, "/": z3.fpDiv}[op](NEAREST, a, b)
            return {"+": a + b, "-": a - b, "*": a * b}[op]
        if op in ("==", "!="):
            same = z3.fpEQ(a, b) if z3.is_fp(a) else a == b
            return same if op == "==" else z3.Not(same)
        if is_byte:
            return {"<": z3.ULT, "<=": z3.ULE, ">": z3.UGT, ">=": z3.UGE}[op](a, b)
        return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]

    def value_basic(self, node, *rest):
        values = [self.value(a, *rest) for a in node.args]
        if node.name.startswith("within:"):
            self.duty(f"line {node.line}: {node.name.split(':', 1)[1]} has this part", rest[1], z3.And(values[0] >= 0, values[0] < values[1]))
            return values[0]
        if node.name in ("divided", "rest"):
            self.duty(f"line {node.line}: never divides by 0", rest[1], values[1] != 0)
            a, b = values
            left = z3.SRem(a, b)
            is_below = z3.And(left != 0, (left ^ b) < 0)
            return z3.If(is_below, left + b, left) if node.name == "rest" else z3.If(is_below, a / b - 1, a / b)
        if node.name in matrix.PARTS:
            return self.part_of(node, values, rest[1])
        if node.name == "vec3_of":
            return {axis: values[0][axis] for axis in "xyz"}
        if node.name == "vec4_of":
            return {**values[0], "w": values[1]}
        if node.name == "mat4_of":
            return self.from_columns([list(v.values()) for v in values])
        if node.name == "root":
            return z3.fpSqrt(NEAREST, values[0])
        if node.name == "as_float":
            return z3.fpSignedToFP(NEAREST, values[0], FLOAT)
        if node.name == "from_bits":
            return z3.fpBVToFP(values[0], FLOAT)
        if node.name == "as_bits":
            raise CannotFollow("it looks at the bits of a float")
        if node.name in ("has", "with", "without", "both_bits", "different_bits"):
            a, b = values
            return {"has": (a & b) == b, "with": a | b, "without": a & ~b, "both_bits": a & b, "different_bits": a ^ b}[node.name]
        if node.name == "shifted":              # by 32 or more there is nothing left, for z3 too
            return z3.If(values[1] < 0, z3.LShR(values[0], -values[1]), values[0] << values[1])
        if node.name == "bit":
            return z3.If(values[0] < 0, z3.BitVecVal(0, 32), z3.BitVecVal(1, 32) << values[0])
        if node.name == "bool_as_int":
            return z3.If(values[0], z3.BitVecVal(1, 32), z3.BitVecVal(0, 32)) if z3.is_bool(values[0]) else values[0]
        if node.name == "byte_as_int":
            return z3.ZeroExt(32 - values[0].size(), values[0])
        if node.name == "as_byte":
            byte = lambda n: z3.BitVecVal(n, 8)
            return z3.If(values[0] < 0, byte(0), z3.If(values[0] > 255, byte(255), z3.Extract(7, 0, values[0])))
        if node.name == "luck":             # the same as luck_ in emit_c.py
            big = lambda n: z3.BitVecVal(n, 32)
            x = values[0] * big(2654435761) ^ (values[1] + big(2246822519)) * big(3266489917)
            x = (x ^ z3.LShR(x, 16)) * big(2246822507)
            x = (x ^ z3.LShR(x, 13)) * big(3266489909)
            x = x ^ z3.LShR(x, 16)
            return z3.fpMul(NEAREST, z3.fpSignedToFP(NEAREST, z3.LShR(x, 8), FLOAT), z3.FPVal(2.0 ** -24, FLOAT))
        x, most, least = values[0], z3.BitVecVal(2**31 - 1, 32), z3.BitVecVal(-2**31, 32)       # as_int
        edge = z3.FPVal(2.0 ** 31, FLOAT)
        return z3.If(z3.fpIsNaN(x), z3.BitVecVal(0, 32), z3.If(x >= edge, most, z3.If(
            x <= z3.fpNeg(edge), least, z3.fpToSBV(z3.RTZ(), x, z3.BitVecSort(32)))))

    def value_call(self, node, names, here, function):
        called = self.functions[node.name]
        values = {p.name: self.value(a, names, here, function) for p, a in zip(called.params, node.args)}
        values |= {name: value for name, value in names.items() if name.startswith(GROUP) and name != ROW}
        for promise in called.promises:
            if promise.is_expected:
                true = self.value(promise.value, values, here, called)
                shown = self.module.shown[called.name]
                self.duty(f"line {node.line}: {shown} expects {promise.words}", here, true)
        result = self.follow(called, values, here, False)
        if called.changes:
            names |= {name: value for name, value in values.items() if name.startswith(GROUP) and name != ROW}
        return result


def text_of(value):
    """A value from the solver as C can read it, exactly."""
    if z3.is_fp(value):
        bits = z3.simplify(z3.fpToIEEEBV(value)).as_long()
        return f"0x{bits:08x}"
    if z3.is_bool(value):
        return "1" if z3.is_true(value) else "0"
    return str(value.as_signed_long())


def in_words(value):
    if z3.is_fp(value):
        return "%g" % struct.unpack("f", struct.pack("I", z3.simplify(z3.fpToIEEEBV(value)).as_long()))[0]
    return str(z3.is_true(value)).lower() if z3.is_bool(value) else str(value.as_signed_long())


def example(follower, model, words):
    """A few of the values with which it goes wrong: what the promise is about first."""
    seen = {}
    for name, value in follower.shows:
        for leaf in leaves(value):
            told = model.eval(leaf)
            if z3.is_fprm_value(told) or not (z3.is_bv_value(told) or z3.is_fp_value(told) or z3.is_true(told) or z3.is_false(told)):
                continue                        # it does not matter for this
            if name != "item":
                seen[name] = in_words(told)     # the last time that we saw it
    ours = lambda name: not name.startswith("count(") or name[6:-1] in words or name[6:-1].split(".")[0] == follower.function.file
    seen = {name: value for name, value in seen.items() if ours(name)}
    first = sorted(seen, key=lambda name: (name.endswith("messages)"), name not in words))
    return ", ".join(f"{name} is {seen[name]}" for name in first[:5])


def prove(module, function, seconds):
    """Return ("proven", None), ("broken", inputs), ("maybe", an example) or ("unknown", why)."""
    try:
        follower = Follower(module, function)
    except CannotFollow as reason:
        return "unknown", str(reason)
    for words, here, true, known, _ in follower.duties:
        solver = z3.SolverFor("QF_FPBV")
        solver.set("timeout", int(seconds * 1000))
        solver.add(*follower.facts(known), here, z3.Not(true))
        answer = solver.check()
        if answer == z3.sat and function.touches_memory:
            return "maybe", (words, example(follower, solver.model(), words))
        if answer == z3.sat:
            model = solver.model()
            return "broken", [text_of(model.eval(v, model_completion=True)) for v in leaves(follower.inputs)]
        if answer == z3.unknown:
            return "unknown", f"no answer in {seconds:g} seconds about: {words}"
    return "proven", None


def prove_contract(module, promises, turns, starts, seconds):
    """Which promises of a file are true after every turn, all taken together? [None if proven, or (function, words, example)].

    First roughly, because that is quick. What cannot be proven like that gets a precise look."""
    why = look_at_contract(module, promises, turns, starts, seconds, True)
    if any(why):
        precise = look_at_contract(module, promises, turns, starts, seconds, False)
        why = [None if rough is None else found for rough, found in zip(why, precise)]
    return why


def look_at_contract(module, promises, turns, starts, seconds, is_rough):
    """This begins with all of them, everywhere, and leaves out what is not kept. What is left at the end keeps itself."""
    why, without, until = [None] * len(promises), {f.name: set() for f in turns}, time.monotonic() + seconds * (6 + 3 * len(promises))
    done = {f.name: 0 for f in turns}       # how many of the questions about it have an answer that cannot change any more
    again, first = True, {}                 # promise -> where it was not kept for the first time. That explains the most
    while again and None in why:
        again = False
        left = [i for i, reason in enumerate(why) if reason is None]
        for function in turns:
            name = function.name
            try:
                follower = Follower(module, function, [promises[i] for i in left], name in starts,
                                    {(left.index(i), line) for i, line in without[name] if i in left}, is_rough)
            except CannotFollow as reason:
                return [reason_ or (name, str(reason), None) for reason_ in why]
            for number_, (words, here, true, known, (at, line)) in enumerate(follower.duties):
                if number_ < done[name]:
                    continue
                if time.monotonic() > until:
                    return [reason_ or (name, "this takes too long", None) for reason_ in why]
                solver = z3.SolverFor("QF_FPBV")
                solver.set("timeout", int(seconds * 1000))
                solver.add(*follower.facts(known), here, z3.Not(true))
                answer = solver.check()
                if answer == z3.unsat:
                    continue
                if answer == z3.sat:
                    first.setdefault((name, left[at]), (name, words, example(follower, solver.model(), words)))
                if line is not None:
                    # Nothing counted on it before this loop, so all before it is still right.
                    done[name] = next(i for i, duty in enumerate(follower.duties) if duty[4][1] == line)
                    without[name].add((left[at], line))
                else:
                    done = {other: 0 for other in done}
                    why[left[at]] = first.get((name, left[at]), (name, words, None))
                again = True
                break
            if again:
                break
            done[name] = len(follower.duties)
    return why
