"""What the parser produces. Plain data, no behaviour."""
from dataclasses import dataclass, field


@dataclass
class Field:
    type: str
    name: str
    line: int
    is_many: bool = False   # a whole group, see many.py


@dataclass
class Layout:
    name: str
    fields: list
    line: int
    says: object = None     # how to tell it in words, see says.py


@dataclass
class FilePart:         # in a file layout: ushort first, 16 byte name, int version = 29, skip 12 (that has no name)
    type: str
    name: str
    count: int
    value: object
    line: int


@dataclass
class FileLayout:       # file layout cut { ... }. in_files.py makes ordinary things of this and of the next three
    name: str
    parts: list
    line: int


@dataclass
class Read:             # read cut number 7 from bytes at 100
    kind: str
    group: str
    at: object
    number: object
    line: int


@dataclass
class RowsIn:           # how many cuts are in this many bytes
    kind: str
    long: object
    line: int


@dataclass
class Several:          # one line in the source, and these one after the other
    statements: list
    line: int


@dataclass
class AddAs:            # add it as cut to out
    value: object
    kind: str
    group: str
    line: int


@dataclass
class Group:            # living = 10000 enemy, packed by field
    name: str
    count: object       # None means exactly one
    type: str
    packing: str        # "item" or "field"
    start: object       # starting value, or None for zero
    is_room: bool       # room for 10000 enemy: starts empty
    is_inbox: bool      # inbox for 100 push: also a room, and other files can add to it
    line: int
    box: object = None  # touching by position and half: the names of those two fields
    names: object = None    # named by kind and number: the fields that together are a name
    near: object = None     # near by position and kind: where it is, and maybe what it is
    life: object = None     # memory level { ... }: all of that is gone at once, with clear level
    on_gpu: bool = False    # on gpu: the GPU may work on it, if that is faster
    rows: object = None     # table states of state { look = 12, 10, stand }: [(name or None, line, values)]. Nobody can change it. The checker makes it one Const or list for each item
    sizes: object = None    # cells = 20 by 30 cell: [20, 30]. Then count is 600, and cells.i.j is row i * 30 + j


@dataclass
class Constant:
    name: str
    value: object
    line: int


@dataclass
class Function:
    name: str
    params: list
    returns: object     # None means it returns nothing
    body: list
    line: int
    promises: list = field(default_factory=list)    # of Promise, also what it expects
    may_change: list = field(default_factory=list)  # memory of other files, that it was given with into. Only givens.py says so


@dataclass
class Promise:          # promises result >= 0
    is_expected: bool   # expects x >= 0
    value: object
    words: str          # how the source writes it
    line: int


@dataclass
class Meeting:          # when orcs.all as orc meets kegs.all as keg within 1.5 where Q { ... }
    groups: list        # two of them
    items: list         # what they are called
    within: object
    where: object
    body: list
    line: int
    only_nearest: bool = False      # each of the first group only meets the one that is closest


@dataclass
class Contract:         # contract { shows all, near   told hurt   announces died   uses land, disk   promises count(all) < 100 }
    lists: dict         # shows, told, announces, uses -> [(name, line)]
    promises: list
    line: int


@dataclass
class Program:
    constants: list
    layouts: list
    groups: list
    functions: list
    listeners: list
    uses: list          # (package, line)
    outside: list
    stories: list
    meetings: list
    contract: object    # or None
    shapes: list = field(default_factory=list)      # file layouts


@dataclass
class Each:             # each gnomes as me at i where work < 0 { work = 5 }, all at once
    group: str
    item: object
    place: object
    where: object
    body: list
    line: int
    others: list = field(default_factory=list)
    places: object = None   # each cells as c at y, x: in cells = 20 by 30 cell, y is the row / 30 and x what is left


@dataclass
class NearestTo:        # find ... nearest to here within 50
    place: object
    within: object


@dataclass
class Story:            # story sing(int who) { ... }, a function that takes time
    name: str
    params: list
    body: list
    line: int


@dataclass
class Wait:             # wait 2, wait until count(beers) > 0, wait sing(7)
    seconds: object     # a Call can be a story, the checker knows
    until: object
    words: str
    line: int


@dataclass
class Take:             # take 0.5 as far { ... }, every step, and far goes to 1
    seconds: object
    name: str
    body: list
    words: str
    line: int


@dataclass
class Outside:          # outside raylib { def circle(vec3 middle, float size) }
    library: str
    functions: list     # tree.Function without a body
    line: int


@dataclass
class Listener:         # when points announces goal as it where kind == is_ball { ... }
    sender: object      # the file, or None for "when told"
    layout: str
    item: str
    where: object
    body: list
    line: int


# Statements

@dataclass
class Assign:
    target: object
    value: object
    where: object
    line: int
    names: object = None    # named is_orc, 7


@dataclass
class Remove:
    group: str
    where: object
    line: int
    names: object = None


@dataclass
class Clear:            # clear touches
    group: str
    line: int


@dataclass
class Spill:            # spill 1 into ground.here: many can do that at once, and it all counts
    value: object
    target: object
    line: int


@dataclass
class DropLast:         # one less in this room. Part of take last, see parser.py
    group: str
    line: int


@dataclass
class Repeat:           # repeat until question { ... }, the question comes first every time
    until: object
    body: list
    line: int


@dataclass
class Together:         # together { ball.update() ... }, all at the same time
    body: list
    line: int


@dataclass
class Tell:             # tell physics jump(is_ball, 0, middle)
    file: str
    message: object
    line: int


@dataclass
class Announce:         # announce goal(left_side, is_ball)
    message: object
    line: int


@dataclass
class Return:
    value: object
    line: int


@dataclass
class Run:              # calling a function for what it does
    call: object
    line: int


@dataclass
class Add:              # add token(1, 2) to tokens
    value: object
    group: str
    line: int


@dataclass
class Load:             # load source from "levels/", number, ".txt" otherwise { ... }
    group: str
    path: list          # text and ints, put behind each other
    otherwise: list
    line: int
    after: object = None        # load numbers from "model" after 8: what is there, without the first 8 bytes
    meanwhile: list = None      # load ... after ... meanwhile { this } otherwise { }: this happens while it reads, and sees it as it was


@dataclass
class Save:             # save source to path otherwise { ... }
    group: str
    path: list
    otherwise: list
    line: int


@dataclass
class Leave:             # out of the count, repeat or in order that it stands in
    line: int


@dataclass
class Stop:
    message: str
    line: int
    memory: str = None      # stop why: the words are in this memory of bytes


@dataclass
class InOrder:          # in order source as letter at place { ... }
    group: str
    item: str
    place: object       # None if not asked for
    where: object       # None means all of them
    body: list
    line: int
    nearest: object = None      # the one for which this is smallest comes first
    others: list = field(default_factory=list)      # (group, item): lists that go along, so number 3 comes with number 3
    has_bare_fields: bool = True    # after where, health is the health of the item


@dataclass
class Find:             # find bodies as it at i where kind == is_beer nearest apart(me, it.position) { ... } otherwise { ... }
    group: str
    item: str
    place: object
    where: object
    nearest: object     # the one for which this is smallest, or None for the first one
    body: list
    otherwise: list
    line: int
    names: object = None
    has_bare_fields: bool = True


@dataclass
class InPairs:          # in order touching bodies as a at i and b at j { ... }
    group: str
    items: list         # two names
    places: list        # two names, None if not asked for
    body: list
    line: int


@dataclass
class CountUp:          # count i from 1 to 4 { ... }, and count i below 4 { ... }
    name: str
    first: object
    last: object
    is_below: bool      # then it stops before the last one
    body: list
    line: int


@dataclass
class Choose:           # the first case that is true runs, and only that one
    cases: list         # (question, statements)
    otherwise: list
    line: int


# Expressions

@dataclass
class Text:
    text: str
    line: int


@dataclass
class Count:
    group: str
    line: int
    is_touching: bool = False   # count(touching bodies): for each body, how many others touch it


@dataclass
class Into:             # fill(into weights): this call lets the function change that memory
    value: object
    line: int


@dataclass
class Part:             # part(source, start, length)
    group: str
    start: object
    length: object
    line: int


@dataclass
class Number:
    text: str
    is_float: bool
    line: int


@dataclass
class Path:             # living.0.health is ["living", 0, "health"]
    parts: list
    line: int


@dataclass(eq=False)
class Index:            # living.(i + 1).health: maths in a path. One row, worked out where the path is read
    value: object
    line: int
    checked: object = None      # what the checker made of it
    is_long: bool = False       # in a function that takes many float: the long row, also of cells = 20 by 30 cell

    def __str__(self):
        return "(...)"


@dataclass
class Touching:         # touching bodies.position: for each body, all others that touch it
    path: Path
    line: int


@dataclass
class Call:
    name: str
    args: list
    line: int
    before: object = None       # what is before the last dot: v.scaled(3) is maybe scaled(v, 3), or scaled(3) in a file v


@dataclass
class Inside:           # way(v).x
    value: object
    parts: list
    line: int


@dataclass
class Sum:
    value: object
    line: int


@dataclass
class Binary:
    op: str
    left: object
    right: object
    line: int


@dataclass
class Unary:
    op: str
    value: object
    line: int
