"""Step 3a: a story is a function that takes time. This makes ordinary memory and an ordinary function of it.

Every story that is running is one item in a group with the name of the story. It holds what the story was told, its own
variables, and where it is. So there is nothing hidden: a story can be counted, found, removed, saved and loaded.

The story itself is cut in pieces, where it waits. `at_` says which piece is next. The number of a piece where a story can
rest comes from the words of that line, not from its place. So if the source changes while the game runs, a story goes on
at the same line, wherever that is now. If that line is gone, the story ends.
"""
from dataclasses import fields as parts_of
from dataclasses import is_dataclass, replace
from zlib import crc32

from . import meaning, tree
from .errors import CompileError


def find_all(value, kind):
    from .checker import find_all as look       # checker.py uses this file too
    return look(value, kind)

ENDED = -1
ROW = "row_i_"          # which running story this is about
SCOPES = (meaning.InOrder, meaning.Find, meaning.InPairs, meaning.Each)
BOOKKEEPING = [("int", "at_"), ("float", "waited_"), ("float", "goal_"), ("int", "child_")]


def number(value):
    return meaning.Const(str(value), "int")


def waits(value):
    if isinstance(value, (meaning.Wait, meaning.Take)):
        return True
    if isinstance(value, (list, tuple)):
        return any(map(waits, value))
    return is_dataclass(value) and any(waits(getattr(value, part.name)) for part in parts_of(value))


class Teller:
    def __init__(self, full, kept, line):
        self.full, self.kept, self.line = full, kept, line       # kept: the names that live in memory
        self.pieces = {0: []}
        self.current = self.pieces[0]
        self.made = 0
        self.resting = {}

    def place(self, name, kind):
        return meaning.Place(self.full, meaning.Local(ROW, "int"), [name], kind, None, self.line)

    def set(self, name, kind, value):
        return meaning.SetPlace(self.place(name, kind), value, None)

    def go(self, piece):
        return self.set("at_", "int", number(piece))

    REST = property(lambda self: meaning.SetLocal("goes_on_", "int", number(0), False))

    def piece(self, words=None):
        """A new piece. One where the story can rest gets a number from its words."""
        if words is None:
            self.made += 1
            name = self.made
        else:
            self.resting[words] = self.resting.get(words, 0) + 1
            name = (crc32(f"{words} {self.resting[words]}".encode()) & 0x3FFFFFFF) + 1_000_000
            if name in self.pieces:
                raise CompileError(self.line, "two waits here got the same number by bad luck, change one a little")
        self.pieces[name] = []
        return name

    def jump(self, piece):
        """What comes now goes in another piece."""
        self.current.append(self.go(piece))
        self.current = self.pieces[piece]

    def tell(self, statements):
        for node in statements:
            self.line = getattr(node, "line", self.line)
            if not waits(node):
                self.current.append(self.remember(node, frozenset()))
            elif isinstance(node, SCOPES):
                raise CompileError(self.line, "a story cannot wait while it goes through a group. Let each of them have a "
                                              "story of its own")
            elif isinstance(node, meaning.Wait):
                self.wait(node)
            elif isinstance(node, meaning.Take):
                self.take(node)
            elif isinstance(node, meaning.Repeat):
                self.repeat(node)
            else:
                self.choose(node)

    def question(self, value, yes, no):
        return meaning.Choose([(value, yes)], no)

    def begin_waiting(self, seconds, words):
        rest = self.piece(words)
        self.current += [self.set("goal_", "float", self.remember(seconds, frozenset())), self.set("waited_", "float", meaning.Const("0.0", "float")),
                         self.REST]
        self.jump(rest)

    def more_time(self, step):
        waited = self.place("waited_", "float")
        return self.set("waited_", "float", meaning.Binary("+", waited, step, "float", None))

    def wait(self, node):
        after = self.piece()
        if node.story:
            self.current += [self.set("child_", "int", self.place_of_count(node.story)), self.remember(node.begin, frozenset())]
            rest = self.piece(node.words)
            self.jump(rest)
            same = meaning.Binary("==", meaning.Inside(meaning.Local("other_", node.story), ["id_"], "int"), self.place("child_", "int"),
                                  "bool", None)
            self.current.append(meaning.Find(node.story, "other_", node.story, None, same, None, [self.REST], [self.go(after)]))
        elif node.until is not None:
            self.jump(self.piece(node.words))
            self.current.append(self.question(self.remember(node.until, frozenset()), [self.go(after)], [self.REST]))
        else:
            self.begin_waiting(node.seconds, node.words)
            enough = meaning.Binary(">=", self.place("waited_", "float"), self.place("goal_", "float"), "bool", None)
            self.current += [self.more_time(node.step), self.question(enough, [self.go(after)], [self.REST])]
        self.current = self.pieces[after]

    @staticmethod
    def place_of_count(story):
        return meaning.Place(f"{story}_begun", number(0), [], "int", None, 0)

    def take(self, node):
        if waits(node.body):
            raise CompileError(self.line, "inside take everything happens every step, so it cannot wait there")
        self.begin_waiting(node.seconds, node.words)
        after, one = self.piece(), meaning.Const("1.0", "float")
        far = self.place(node.name, "float")
        part = meaning.Binary("/", self.place("waited_", "float"), self.place("goal_", "float"), "float", None)
        is_less = meaning.Binary("<", far, one, "bool", None)
        self.current += [self.more_time(node.step), self.set(node.name, "float", part),
                         self.question(meaning.Unary("not", is_less, "bool", None), [self.set(node.name, "float", one)], []),
                         *[self.remember(n, frozenset()) for n in node.body],
                         self.question(is_less, [self.REST], [self.go(after)])]
        self.current = self.pieces[after]

    def repeat(self, node):
        head, body, after = self.piece(), self.piece(), self.piece()
        self.jump(head)
        self.current.append(self.question(self.remember(node.until, frozenset()), [self.go(after)], [self.go(body)]))
        self.current = self.pieces[body]
        self.tell(node.body)
        self.current.append(self.go(head))
        self.current = self.pieces[after]

    def choose(self, node):
        after, cases, bodies = self.piece(), [], []
        for question, body in [*node.cases, (None, node.otherwise)]:
            start = self.piece()
            bodies.append((start, body))
            if question is not None:
                cases.append((self.remember(question, frozenset()), [self.go(start)]))
        self.current.append(meaning.Choose(cases, [self.go(bodies[-1][0])]))
        for start, body in bodies:
            self.current = self.pieces[start]
            self.tell(body)
            self.current.append(self.go(after))
        self.current = self.pieces[after]

    def remember(self, node, hidden):
        """The variables of a story are in memory. Names inside a loop over a group are not: they are gone after it."""
        if isinstance(node, (list, tuple)):
            return type(node)(self.remember(n, hidden) for n in node)
        if not is_dataclass(node):
            return node
        if isinstance(node, meaning.Local) and node.name in self.kept and node.name not in hidden:
            return self.place(node.name, node.type)
        if isinstance(node, SCOPES):
            inside = node.items + node.places if isinstance(node, meaning.InPairs) else [node.item, node.place]
            hidden = hidden | {n for n in inside if n}
            if isinstance(node, meaning.Each):              # all items have variables of their own
                hidden = hidden | {n.name for n in find_all(node.body, meaning.SetLocal)}
        made = replace(node, **{part.name: self.remember(getattr(node, part.name), hidden) for part in parts_of(node)})
        if hasattr(node, "line"):
            made.line = node.line
        if isinstance(node, meaning.SetLocal) and node.name in self.kept and node.name not in hidden:
            made = meaning.SetPlace(meaning.Place(self.full, meaning.Local(ROW, "int"), [node.name, *node.fields], node.type, None, self.line),
                                    made.value, None)
            made.line = node.line
        return made

    def result(self, body):
        self.tell(body)
        self.current += [self.go(ENDED), self.REST]
        at = self.place("at_", "int")
        cases = [(meaning.Binary("==", at, number(name), "bool", None), piece) for name, piece in self.pieces.items()]
        is_resting = meaning.Binary("==", meaning.Local("goes_on_", "int"), number(0), "bool", None)
        return [meaning.SetLocal("goes_on_", "int", number(1), True),
                meaning.Repeat(is_resting, [meaning.Choose(cases, [self.go(ENDED), self.REST])])]


def turn(full, move, line):
    """What update() does with a story: move all that are there now, and forget those that ended."""
    i, n = meaning.Local(f"{full}_i_", "int"), meaning.Local(f"{full}_n_", "int")
    at = meaning.Place(full, None, ["at_"], "int", full, line)
    steps = [meaning.SetLocal(i.name, "int", number(0), True), meaning.SetLocal(n.name, "int", meaning.Count(full), True),
             meaning.Repeat(meaning.Binary(">=", i, n, "bool", None), [
                 meaning.Run(meaning.Call(move, [i], None, None, line)),
                 meaning.SetLocal(i.name, "int", meaning.Binary("+", i, number(1), "int", None), False)]),
             meaning.Remove(full, meaning.Binary("==", at, number(ENDED), "bool", full))]
    for one in steps:
        one.line = line
    return steps


def hidden_fields(line):
    return [tree.Field(kind, name, line) for kind, name in BOOKKEEPING]
