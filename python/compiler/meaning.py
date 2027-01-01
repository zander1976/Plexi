"""What the checker produces: every name resolved, every type known.

`group` on an expression says how many values it stands for:
None is one value, "living" is one value for each item in living.
"touching living" is one value for each item that touches an item in living, so a list for each of them.
"""
from dataclasses import dataclass, field


@dataclass
class Const:
    text: str
    type: str
    group: object = None


@dataclass
class Text:
    text: str
    type: str = "text"
    group: object = None


@dataclass
class Count:
    memory: str
    type: str = "int"
    group: object = None


@dataclass
class Part:
    memory: str
    start: object
    length: object
    line: int
    type: str = "text"
    group: object = None


@dataclass
class Local:
    name: str
    type: str
    group: object = None


@dataclass
class Place:            # somewhere in memory
    memory: str
    index: object       # an expression, or None for "each item"
    fields: list
    type: str
    group: object
    line: int


@dataclass
class Inside:           # a field of a value that is not in memory
    value: object
    fields: list
    type: str
    group: object = None


@dataclass
class Call:
    name: str
    args: list
    type: object
    group: object
    line: int = 0


@dataclass
class WholeGroup:       # only something for C
    memory: str
    type: str = "many"
    group: object = None


@dataclass
class Outside:          # a function in C
    name: str
    args: list
    type: object
    line: int
    group: object = None


@dataclass
class Basic:            # luck, root, as_float, as_int: what every file knows
    name: str
    args: list
    type: str
    group: object
    line: int = 0       # for those that can go wrong: divided and rest


@dataclass
class Make:             # vec3(1, 2, 3)
    type: str
    args: list
    group: object


@dataclass
class Sum:
    value: object
    type: str
    group: object = None


@dataclass
class Binary:
    op: str
    left: object
    right: object
    type: str
    group: object


@dataclass
class Unary:
    op: str
    value: object
    type: str
    group: object


@dataclass
class SetLocal:
    name: str
    type: str
    value: object
    is_new: bool
    fields: list = field(default_factory=list)      # e.place.y = 1 only changes that part, and type is the type of that part


@dataclass
class SetPlace:
    target: Place
    value: object
    where: object
    names: object = None    # one int for each field of the name


@dataclass
class Remove:
    memory: str
    where: object
    names: object = None


@dataclass
class Clear:
    memory: str


@dataclass
class Spill:            # this much more in one int. All rows of an each can do it at once
    memory: str
    index: object
    fields: list
    value: object
    line: int


@dataclass
class DropLast:         # one less, and somebody asked already if there is one
    memory: str


@dataclass
class Reset:            # as it was when the program began
    memory: str


@dataclass
class Together:
    turns: list                                     # names of functions
    copies: list = field(default_factory=list)      # (copy, original), made before they start
    mail: list = field(default_factory=list)        # (outbox, mailbox), delivered when all are done


@dataclass
class CountUp:
    name: str
    first: object
    last: object
    is_below: bool
    body: list


@dataclass
class Repeat:
    until: object
    body: list


@dataclass
class Add:
    memory: str
    value: object
    line: int


@dataclass
class AddText:          # all letters of a text, behind each other in a room for bytes
    memory: str
    value: object
    line: int


@dataclass
class Load:
    memory: str
    path: list          # of text and int
    otherwise: list
    line: int
    after: object = None        # so many bytes come before it, and then it is only numbers. None: a file of our own


@dataclass
class Ahead:            # load ... after ... meanwhile: the file begins to come into the other half of this memory now
    memory: str
    path: list
    after: object
    line: int


@dataclass
class Landed:           # and here it is there. What came between saw the memory as it was. If it went wrong, memory has not changed
    memory: str
    otherwise: list
    line: int


@dataclass
class Save:
    memory: str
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
    memory: str = None


@dataclass
class Along:            # a second list that goes along with an InOrder or an Each
    memory: str
    item: str
    type: str
    is_sure: bool       # both always have the same number of items
    line: int


@dataclass
class InOrder:
    memory: str
    item: str
    type: str
    place: object
    where: object
    body: list
    nearest: object = None
    others: list = field(default_factory=list)      # of Along


@dataclass
class Find:
    memory: str
    item: str
    type: str
    place: object
    where: object
    nearest: object
    body: list
    otherwise: list
    names: object = None


@dataclass
class InPairs:          # both ways round is one pair, and the first is always earlier in memory
    memory: str
    items: list
    places: list
    type: str
    body: list


@dataclass
class Choose:
    cases: list
    otherwise: list


@dataclass
class Each:             # every item changes only itself, and sees all others as they were
    memory: str
    item: str
    type: str
    place: object
    where: object
    body: list
    others: list = field(default_factory=list)      # of Along


@dataclass
class SetMine:          # a field of the item of an Each. Without fields it is all of it, if that is only a number
    item: str
    fields: list
    type: str
    value: object


@dataclass
class NearestTo:
    place: object
    within: object
    field: str          # of the group: where an item is
    kind: object        # what the kind must be, if memory is near by one and the question says so


@dataclass
class Wait:             # these two are only there until story.py has seen them
    seconds: object
    until: object
    story: object       # the full name of the story to wait for
    begin: object
    step: object        # how long one step is
    words: str


@dataclass
class Take:
    seconds: object
    name: str
    body: list
    step: object
    words: str


@dataclass
class Return:
    value: object


@dataclass
class Run:
    call: Call


@dataclass
class Promise:
    is_expected: bool
    value: object       # a bool, or one for every item of a group. It can use the params as they came in, and `result`
    words: str
    line: int
    shown: list         # (words, value) for each value in it that is worth showing when it is broken


@dataclass
class Function:
    name: str
    params: list
    returns: object
    file: str
    body: list = field(default_factory=list)
    promises: list = field(default_factory=list)
    before: list = field(default_factory=list)      # SetLocal, for each before( ) in a promise
    touches_memory: bool = False
    announces: bool = False
    changes: bool = False       # memory, itself or through what it calls
    shrinks: set = field(default_factory=set)       # groups it can take something out of
    resizes: set = field(default_factory=set)       # groups whose count this can change, and searches it can do
    line: int = 1


@dataclass
class Module:
    layouts: dict       # name -> list of tree.Field, in the order they must be written
    groups: dict        # name -> tree.Group
    starts: dict        # name -> Const or None
    varies: set         # groups whose count can change while running
    owners: dict        # memory or function -> file
    hidden: set         # made by the compiler, C code outside cannot use these
    shown: dict         # name -> how the source writes it: physics_touches -> physics.touches
    functions: list     # in the order they must be written
    outside: dict       # library -> {C name: tree.Function}
    contracts: dict     # file -> {shows, told, announces, uses: [names]}, as it really is
    says: dict          # layout -> how to tell it in words, see says.py
    kept: dict          # file -> what its contract promises, true after each of its turns
