"""Is every index in a `count` there? Then ask once before the loop, and not again for each number.

    count j below 784 {                     fine_ = from + 0 and from + 783 are both in the group, and w + 0 and w + 783 too
        a = from + j                        if (fine_) { the loop without a question about a and b }
        b = w + j                           else       { the loop as it was, and that says which line is wrong }
        total = total + seen.a * first.b
    }

That works for an index that goes up or down in a straight line with j: then all others are between the first and the last one. A C compiler can do many at once in the
first loop, and it never can in the second one, because that may stop in the middle. The answers are the same."""
from dataclasses import replace

from . import meaning
from .checker import find_all

FEW = 8                 # for less than this the question costs more than it brings
STATEMENTS = (meaning.SetLocal, meaning.SetMine, meaning.SetPlace, meaning.Choose)


class CannotSay(Exception):
    pass


def simple(body):
    """Only variables, questions and one place in memory at a time. So nothing moves, and nothing here is long"""
    for node in body:
        if not isinstance(node, STATEMENTS) or isinstance(node, meaning.SetPlace) and (node.target.group is not None or node.where is not None):
            return False
        if isinstance(node, meaning.Choose) and not all(simple(part) for part in [*[body for _, body in node.cases], node.otherwise or []]):
            return False
    return True


class Surely:
    def __init__(self, count, value):
        """value writes an expression in C"""
        self.count, self.value = count, value
        self.sets, self.asks, self.sure = {}, [], {}
        for node in find_all(count.body, meaning.SetLocal):
            self.sets.setdefault(node.name, []).append(node)
        self.items = {node.item for node in find_all(count.body, meaning.SetMine)}
        self.stored = {node.target.memory for node in find_all(count.body, meaning.SetPlace)}

    def look(self):
        """The questions, as C with FIRST_ and LAST_. In sure come the places that need no question of their own after that, and which one that is, with J_ for j.
        That is counted with 64 bits, because if it could go round a C compiler cannot know that they are next to each other"""
        few = isinstance(self.count.first, meaning.Const) and isinstance(self.count.last, meaning.Const) and int(self.count.last.text) - int(self.count.first.text) < FEW
        if few or not simple(self.count.body):
            return []
        for place in find_all(self.count.body, meaning.Place):
            if place.group is not None or isinstance(place.index, meaning.Const):
                continue
            kept = list(self.asks)
            try:
                goes, text = self.line(place.index)
                self.ask(place.memory, text, goes)
                self.sure[id(place)] = text
            except CannotSay:
                self.asks = kept
        return self.asks if self.sure else []

    def ask(self, memory, text, goes):
        for end in ("FIRST_", "LAST_") if goes else ("",):
            new = f"is_there_({text.replace('J_', end)}, {memory}_filled_)"
            if new not in self.asks:
                self.asks.append(new)

    def line(self, node):
        """(does it change with j, the same in C with 64 bits)"""
        if isinstance(node, meaning.Basic) and node.name.startswith("within:"):        # cells.i.j: each number is asked about too, also once before
            goes, text = self.line(node.args[0])
            for end in ("FIRST_", "LAST_") if goes else ("",):
                new = f"is_inside_({text.replace('J_', end)}, {node.args[1].text})"
                if new not in self.asks:
                    self.asks.append(new)
            return goes, text
        if isinstance(node, meaning.Local):
            if node.name == self.count.name:
                return True, "(int64_t)J_"
            if node.name in self.sets:
                return self.line(self.found(node))
        if isinstance(node, meaning.Binary) and node.op in ("+", "-", "*") and node.type == "int":
            try:
                return False, self.same(node)
            except CannotSay:
                pass
            (one, left), (two, right) = self.line(node.left), self.line(node.right)
            if node.op == "*" and one and two:
                raise CannotSay
            return True, f"({left} {node.op} {right})"
        return False, self.same(node)

    def found(self, node):
        sets = self.sets[node.name]
        if len(sets) > 1 or not sets[0].is_new or sets[0].fields:
            raise CannotSay
        return sets[0].value

    def same(self, node):
        return self.value(self.before(node))

    def before(self, node):
        """The same expression, but with only names that are there before the loop. What it asks memory for is asked about first"""
        if node.group is not None or isinstance(node, meaning.Local) and node.name == self.count.name:
            raise CannotSay
        if isinstance(node, meaning.Const):
            return node
        if isinstance(node, meaning.Local):
            if node.name in self.items:
                raise CannotSay
            return self.before(self.found(node)) if node.name in self.sets else node
        if isinstance(node, meaning.Inside):
            return replace(node, value=self.before(node.value))
        if isinstance(node, meaning.Binary) and node.type == "int" and node.op in ("+", "-", "*"):
            return replace(node, left=self.before(node.left), right=self.before(node.right))
        if isinstance(node, meaning.Basic) and node.name in ("divided", "rest") and isinstance(node.args[1], meaning.Const) and int(node.args[1].text) > 0:
            return replace(node, args=[self.before(node.args[0]), node.args[1]])
        if isinstance(node, meaning.Place) and node.memory not in self.stored and node.type in ("int", "byte"):
            index = self.before(node.index)
            if not isinstance(index, meaning.Const):
                self.ask(node.memory, self.value(index), False)
            return replace(node, index=index)
        raise CannotSay
