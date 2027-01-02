"""Step 3: tree in, meaning out. Every rule of the language is enforced here."""
from dataclasses import fields as parts_of
from dataclasses import dataclass, is_dataclass, replace

from . import habits, many, matrix, meaning, says, story, tree
from .errors import ITS_OWN, CompileError
from .lexer import ALWAYS, LIKE_CALLS, Word, dotted, place_of, words_of

NUMBERS = ("int", "float", "double", "int64")
BASIC = ("int", "float", "double", "int64", "bool", "byte", "text")
BYTES = {"newline": 10, "tab": 9, "carriage_return": 13, "quote": 34}     # hard to type inside quotes
EVERYTHING = "everything"
BIT_WORDS = ("has", "with", "without")
MAILBOX = 1000          # how many messages of one kind can wait. Too many stops the program with a message
TOUCHING = "touching "   # goes before the name of a group, see meaning.py
BASICS = {"luck": (["int", "int"], "float"), "root": (["float"], "float"), "as_float": (["int"], "float"),
          "as_int": (["float"], "int"), "rest": (["int", "int"], "int"), "as_byte": (["int"], "byte"),
          "as_bits": (["float"], "int"), "from_bits": (["int"], "float"),
          "bit": (["int"], "int"), "shifted": (["int", "int"], "int"),
          "both_bits": (["int", "int"], "int"), "different_bits": (["int", "int"], "int")}        # the same 32 bits, looked at in another way
TYPES = {"int", "float", "double", "int64", "bool", "byte", "text", *matrix.LAYOUTS}
VALUES = {"true", "false"} | set(BYTES)
C_WORDS = set("""auto break case char const continue default do double else enum extern for goto if
inline long register restrict short signed sizeof static struct switch typedef union unsigned void
volatile while main
""".split())
TURNS = {"update", "start", "listen", "stepped", "draw"}      # of these, a file has only one
ARITHMETIC = ("+", "-", "*", "/", "<", "<=", ">", ">=", "==", "!=")
WHOLE_DIVISIONS = {("as_float", "divided"), ("as_double", "divided"), ("as_double", "int64_divided")}    # as_float(hits / tries) is 0 or 1
WIDE = {"as_double", "as_int64"}   # a number with twice the digits, from an int or a float. An int64 is a whole number of 64 bits
MATHS = {"sin", "cos", "tan", "asin", "acos", "atan", "atan2", "exp", "log", "log2", "log10", "pow", "sinh", "cosh", "tanh", "erf", "abs", "min", "max", "clamp", "sign"}   # with use maths, sin(x) is maths.sin(x)
CALLED = set(BASICS) | WIDE | LIKE_CALLS          # what is written like a call, so no function or layout can have that name


@dataclass
class Note:
    word: object        # knows its file and place
    what: str           # file, layout, field, constant, memory, function, story, outside, and in a function: given, variable, item, number
    of: object          # which one: the full name, (layout, field), or for what is in a function the Word where it begins
    kind: str           # its type
    is_made: bool       # this is where it is made


def exact_double(text, line):
    """0.1 as a double, written as 0.1. Its digits without the point have to be below 2 ** 53, so that
    (digits) / 10 ** (how many after the point) is the double that is closest, in every compiler and on every machine."""
    whole, _, after = text.lstrip("-").partition(".")
    if int(whole + after) >= 2 ** 53 or len(after) > 22:
        raise CompileError(line, f"{text} has more digits than a double can hold exactly: at most 15 or 16")
    return text if after else text + ".0"


class Checker:
    """Layouts are shared by all files. Memory, functions and constants belong to the file they are in."""

    def __init__(self, programs, notes=None, errors=None):
        self.programs = programs        # {file: tree.Program}
        self.layout_names = {str(layout.name) for program in programs.values() for layout in program.layouts}
        main = programs.get("main")
        self.main_names = set() if main is None else {str(n) for n in [*(c.name for c in main.constants), *(g.name for g in main.groups),
                                                                       *(f.name for f in main.functions), *(s.name for s in main.stories)]}
        self.short = {}                 # full name -> what its file calls it: system_begin_ -> begin
        self.function_names = {}        # (file, name) -> full name of the function, when memory of that file has the name already
        self.notes = notes              # a list for what every name is, see note()
        self.errors = errors            # a list too: then a function with a mistake is no reason to stop looking at the others
        self.owners = {}                # memory or function -> the file it belongs to
        self.shown = {}
        self.takes_many = set()         # functions that take a whole group. Only versions of them are made, see many.py
        self.spills = []                # (file, [the each around it], memory, its field, line)
        self.early_news = []            # (file, line, function) where main lets a file announce something before its turn
        self.talking = set()            # files that listen or announce
        self.turns = {}                 # update of a file -> how many places call it
        self.layouts = dict(matrix.LAYOUTS)
        self.says = {}                  # layout -> how to tell it in words
        self.homes = {}                 # layout -> the file it was made in
        self.groups = {}
        self.starts = {}
        self.varies = set()
        self.constants = {name: meaning.Const(str(value), "byte") for name, value in BYTES.items()}
        self.constants |= {word: meaning.Const(word, "bool") for word in ("true", "false")}
        self.sources = {}
        self.same_name = {}             # function -> all that have this name, each for other kinds of things
        self.outside = {}               # library -> {C name: tree.Function}
        self.doors = {}                 # full name -> (C name, tree.Function)
        self.stories = {}               # full name -> tree.Story
        self.prefix = {}                # file -> how many statements of its update() are about messages
        self.kept = {}                  # file -> how many of the promises of its update() are from its contract
        self.reached = {}               # file -> {what it uses of other files: the line}
        self.done = {}
        self.in_progress = []
        self.used = set()               # memory and functions by full name, layouts and constants

    def note(self, word, what, of, kind="", is_made=False):
        """For an editor: this name, written here, is this thing. Nobody asks when a game is built."""
        if self.notes is not None and isinstance(word, Word) and word.file:
            self.notes.append(Note(word, what, of, kind, is_made))

    def note_type(self, word):
        self.note(word, "layout", str(word))

    def note_full(self, name, what, full, kind="", is_made=False):
        """touches, or physics.touches"""
        if self.notes is not None:
            *file, last = words_of(name)
            if file:
                self.note(file[0], "file", str(file[0]))
            self.note(last, what, full, kind, is_made)

    def claim(self, name, line):
        if name in self.used | TYPES | VALUES | ({"main"} if name == "main" else set()):
            raise CompileError(line, f"the name '{name}' is already taken{self.taken_by('main', name)}")
        self.used.add(name)

    def taken_by(self, file, name):
        """Who has this name: ', by memory in level'. Nothing if that is clear, or if we do not know"""
        full = self.full_name(file, name)
        shown = str(self.shown.get(full, name))
        if name in TYPES | VALUES | CALLED:
            return ": it is a word of Plexi"
        for them, what in ((self.groups, "memory"), (self.sources, "a function"), (self.constants, "a constant")):
            if full in them:
                return f", by {what}" + (f" {shown}" if shown != name else "") + (f" in line {them[full].line}" if getattr(them[full], "line", 0) else "")
        return ", by a layout" if name in self.layouts else ", by a file" if name in self.programs else ""

    def full_name(self, file, name):
        """What main has keeps its short name, so a program of one file is nothing special. group in the file chart is chart_group, and if that is the
        name of a layout, or main has something called chart_group, it is chart_group_. No name in the source ends with _, so that one is free"""
        if file == "main":
            return name
        full = f"{file}_{name}"
        while full in self.layout_names or full in self.main_names:
            full += "_"
        return full

    def short_of(self, full):
        """What the file of this full name calls it"""
        if full in self.short:
            return self.short[full]
        owner = self.owners[full]
        return full if owner == "main" else full[len(owner) + 1:]

    def function_named(self, file, name):
        """The full name of the function that this file calls `begin` or `system.begin`. A function can have the name of memory: one is called"""
        other, dot, rest = name.partition(".")
        if dot:
            return self.function_names.get((other, rest), self.full_name(other, rest)) if other in self.programs else None
        return self.function_names.get((file, name), self.full_name(file, name))

    def own(self, file, name, line):
        full = self.full_name(file, name)
        if self.own_constant(file, name) or name in TYPES or full in self.programs:
            raise CompileError(line, f"the name '{name}' is already taken{self.taken_by(file, name)}")
        if file != "main" and full in self.used | TYPES | VALUES:            # group in the file chart is chart_group inside
            raise CompileError(line, f"'{name}' of {file} is called {full} inside, and that name is already taken{self.taken_by('main', full)}. So rename one of them")
        self.claim(full, line)
        self.owners[full] = file
        self.shown[full] = name if file == "main" else f"{file}.{name}"
        self.short[full] = str(name)
        return full

    def own_constant(self, file, name):
        """A constant of this file, or a word like newline that is one everywhere"""
        return self.constants.get(name if name in VALUES else self.full_name(file, name))

    def constant(self, file, name, line):
        known = self.any_constant(file, name, line)
        if isinstance(known, meaning.Text):         # text_constants.py left it: no text can stand here, or something else has this name too
            raise CompileError(line, f"'{name}' is a constant text, and it cannot stand here. If something else here is called that too, write its file in front of it")
        return known

    def any_constant(self, file, name, line):
        """step is the one of this file, and else the only one there is. level.size says which one is meant. None if there is none."""
        other, dot, rest_of_name = name.partition(".")
        if dot:
            known = self.constants.get(self.full_name(other, rest_of_name)) if other in self.programs else None
            if known:
                self.note_full(name, "constant", self.full_name(other, rest_of_name), known.type)
            return known
        known = self.own_constant(file, name)
        if known:
            self.note(name, "constant", name if name in VALUES else self.full_name(file, name), known.type)
            return known
        have = [other for other in self.programs if self.full_name(other, name) in self.constants]
        if len(have) > 1:
            raise CompileError(line, f"'{name}' is a constant in {have[0]} and in {have[1]}, so say which one: {have[0]}.{name}" if have[0] != "main" else
                               f"'{name}' is a constant in main and in {have[1]}, so say which one: main.{name}")
        if not have:
            return None
        full = self.full_name(have[0], name)
        self.note(name, "constant", full, self.constants[full].type)
        return self.constants[full]

    def uses_of(self, file):
        """The packages that this file says it uses"""
        return {str(name) for name, _ in self.programs[file].uses} if file in self.programs else set()

    def find(self, file, name):
        """The full name of what this file calls `touches` or `physics.touches`."""
        other, dot, rest = name.partition(".")
        if not dot:
            return self.full_name(file, name)
        return self.full_name(other, rest) if other in self.programs else None

    def run(self):
        self.go_through(self.programs, self.add_file)
        self.go_through(self.programs, lambda file: [self.add_constant(file, c) for c in self.programs[file].constants])
        self.go_through(self.programs, lambda file: [self.name_rows(file, g) for g in self.programs[file].groups if g.rows])
        self.add_layouts()
        self.go_through(self.programs, lambda file: [self.add_group(file, g) for g in self.programs[file].groups])
        self.go_through(self.programs, lambda file: [self.add_story(file, s) for s in self.programs[file].stories])
        self.go_through(self.programs, self.add_mailboxes)
        self.go_through(self.programs, self.add_outside)
        self.go_through(self.programs, self.add_promises)
        self.go_through(self.programs, self.add_turn)
        self.go_through(self.programs, self.add_step)
        self.go_through(self.programs, lambda file: [self.add_function(file, f) for f in self.programs[file].functions])
        for name in self.stories:
            self.go_through([self.owners[name]], lambda _: self.tell_story(name))
        for name in list(self.sources):
            if name not in self.takes_many:
                self.function(name, 0)
        if self.notes is not None:
            self.nobody_asked()
        self.finish_stories()
        for file in sorted(self.talking):
            if self.turns.get(self.full_name(file, "update"), 0) != 1:
                raise CompileError(1, f"{file} uses messages or stories, so main must call {file}.update() in exactly one place")
        together = {turn for node in find_all(list(self.done.values()), meaning.Together) for turn in node.turns}
        for file, line, name in self.early_news:
            if self.full_name(file, "update") not in together:
                error = CompileError(line, f"{file} can only announce during its turn, which is update(). Or before it, if it has its turn inside together")
                error.file = "main"
                raise error
        for spill in self.spills:
            self.go_through([spill[0]], lambda _: self.nobody_looks(*spill[1:]))
        contracts = {file: self.contract_of(file) for file in self.programs}
        self.go_through(self.programs, lambda file: self.keep_contract(file, contracts[file]))
        return meaning.Module(self.layouts, self.groups, self.starts, self.varies, self.owners, getattr(self, "hidden", set()), self.shown,
                              list(self.done.values()), self.outside, contracts, self.says,
                              {file: self.done[self.full_name(file, "update")].promises[-many:] for file, many in self.kept.items()})

    def nobody_asked(self):
        """Of a function that takes a whole group versions are made for who calls it. If nobody does, it can still be wrong: look at one.
        As if each group came with into, because a call may say that"""
        for name in sorted(self.takes_many):
            if any(made.startswith(f"{name}__") for made in self.sources):
                continue
            function, file, given = self.sources[name], self.owners[name], {}
            for param in function.params:
                if param.is_many:
                    full = f"{name}_{param.name}_some_"
                    self.groups[full], self.owners[full] = tree.Group(full, MAILBOX, param.type, "item", None, True, False, function.line), file
                    self.shown[full], self.starts[full] = str(param.name), None
                    given[param.name] = (full if file == "main" else full[len(file) + 1:], [])
            made = f"{name}__some"
            memories = {n if o == "main" else n[len(o) + 1:] for n, o in self.owners.items() if o == file and n in self.groups}
            try:
                layouts, kinds_of = many.shapes(self.layouts, self.groups, self.owners, lambda n: n if self.owners[n] == "main" else n[len(self.owners[n]) + 1:], file)
                self.go_through([file], lambda _: self.sources.update({made: many.version(function, given, memories, function.line, set(given), layouts, kinds_of)}))
            except CompileError as error:
                if self.errors is None:
                    raise
                self.errors.append(error)
                continue
            self.same_name[made], self.owners[made], self.shown[made] = [made], file, self.shown[name]
            self.function(made, function.line)

    def nobody_looks(self, around, memory, fields, line):
        """While all are still spilling, half of it is there. So in the same each nobody can look at it."""
        waiting, seen = [around[0].where, around[0].body], set()
        while waiting:
            for node in find_all(waiting.pop(), object):
                looks = isinstance(node, meaning.Place) and node.memory == memory and (not fields or not node.fields or node.fields[:1] == fields)
                if looks or isinstance(node, (meaning.InOrder, meaning.Find)) and node.memory == memory or isinstance(node, meaning.Sum) and node.value.group == memory:
                    raise CompileError(line, f"in this each, something also looks at '{self.shown[memory]}'. Nobody knows how much is spilled there already, so do that in an each behind this one")
                if isinstance(node, meaning.Call) and node.name not in seen:
                    seen.add(node.name)
                    waiting.append(self.done[node.name])

    @staticmethod
    def go_through(files, work):
        for file in files:
            try:
                work(file)
            except CompileError as error:
                error.file = error.file or file         # the innermost one is right
                raise

    # Declarations

    def add_file(self, file):
        if file != "main":
            if not (file.isascii() and file.replace("_", "").isalnum() and file[0].isalpha()) or file in ALWAYS | TYPES - set(matrix.LAYOUTS) | {"told"}:
                raise CompileError(1, f"'{file}' cannot be used as a file name")

    def add_constant(self, file, constant):
        full = self.full_name(file, constant.name)
        self.shown.setdefault(full, constant.name)
        if self.own_constant(file, constant.name) or constant.name in TYPES:
            raise CompileError(constant.line, f"the name '{constant.name}' is already taken{self.taken_by(file, constant.name)}")
        self.claim(full, constant.line)
        self.short[full] = str(constant.name)
        if isinstance(constant.value, tree.Call):         # vec3(0.1, 0.1, 0.2)
            parts = [self.number(a) if isinstance(a, tree.Number) else self.number(tree.Number("-" + a.value.text, a.value.is_float, a.line)) for a in constant.value.args]
            self.constants[full] = meaning.Make(constant.value.name, [self.fit(p, "float", constant.line) for p in parts], None)
        elif isinstance(constant.value, tree.Path):          # true or false
            self.constants[full] = meaning.Const(constant.value.parts[0], "bool")
        elif isinstance(constant.value, tree.Text):
            self.constants[full] = meaning.Text(constant.value.text)
        else:
            self.constants[full] = self.number(constant.value)      # far = 3000000000 is an int64 by itself, as anywhere else
        self.note(constant.name, "constant", full, self.constants[full].type, True)

    def add_function(self, file, function):
        self.cannot_be_called(function.name, function.line, file)
        full = self.full_name(file, function.name)
        if (file, str(function.name)) not in self.function_names and (full in self.groups or full in self.constants):
            other = full + "_"          # times() next to memory times: a call has ( behind it, so it is always clear which one is meant
            while other in self.used or other in self.layout_names:
                other += "_"
            self.function_names[file, str(function.name)] = other
        full = self.function_names.get((file, str(function.name)), full)
        self.note(function.name, "function", full, "", True)
        if any(p.is_many for p in function.params):
            if full in self.sources:
                raise CompileError(function.line, f"the name '{function.name}' is already taken")
            for param in function.params:
                if param.is_many and param.type not in TYPES and param.type not in self.layouts:
                    raise CompileError(param.line, f"unknown type '{param.type}'")
                if param.is_many and param.type in self.layouts:
                    self.note_type(param.type)          # only its versions are looked at, and they have no such parameter
            self.takes_many.add(full)
        elif full in self.takes_many:
            raise CompileError(function.line, f"the name '{function.name}' is already taken")
        if full not in self.sources:
            if (file, str(function.name)) in self.function_names:
                self.claim(full, function.line)
                self.owners[full], self.shown[full], self.short[full] = file, function.name if file == "main" else f"{file}.{function.name}", str(function.name)
                self.sources[full] = function
            else:
                self.sources[self.own(file, function.name, function.line)] = function
            self.same_name[full] = [full]
            return
        # The same word for other kinds of things. Which one is meant is clear from what it is given.
        kinds = [p.type for p in function.params]
        if function.name in TURNS or any([p.type for p in self.sources[name].params] == kinds for name in self.same_name[full]):
            raise CompileError(function.line, f"the name '{function.name}' is already taken" + (
                "" if function.name in TURNS else f", also for {self.words_for(kinds)}"))
        name = f"{full}__{'_'.join(kinds) or 'nothing'}"
        self.claim(name, function.line)
        self.owners[name] = file
        self.sources[name] = function
        self.same_name[full].append(name)
        for one in self.same_name[full]:
            self.shown[one] = f"{'' if file == 'main' else file + '.'}{function.name}{self.words_for([p.type for p in self.sources[one].params])}"

    @staticmethod
    def words_for(kinds):
        return f"({', '.join(kind or 'nothing' for kind in kinds)})"

    def which(self, name, args, line):
        """Of the functions with this name, the one for these kinds of things. It is decided here, so while running it costs nothing."""
        names = self.same_name[name]
        if len(names) == 1:
            return name
        fits = []
        for one in names:
            wanted = [p.type for p in self.sources[one].params]
            if wanted == [a.type for a in args]:
                return one
            if len(wanted) == len(args) and all(a.type == w or w in ("float", "double") and a.type == "int" and isinstance(a, meaning.Const) or w in ("double", "int64") and a.type == ("float" if w == "double" else "int") and isinstance(a, meaning.Const)
                                                or w == "double" and is_written(a) for a, w in zip(args, wanted)):
                fits.append(one)
        if len(fits) == 1:
            return fits[0]
        given, some = self.words_for([a.type for a in args]), " and ".join(self.shown[one] for one in fits or names)
        raise CompileError(line, f"{given} fits both {some}. Write 1.0 for a float" if fits else
                                 f"there is no '{self.sources[name].name}' for {given}. There is {some}")

    def cannot_be_called(self, name, line, file=None):
        """A layout of this file is made with its name. One of another file is no reason that this file cannot have a function with that name"""
        if name in CALLED or name in self.layouts and (file is None or self.homes.get(str(name), file) == file or name in matrix.LAYOUTS):
            raise CompileError(line, f"the name '{name}' is already taken{self.taken_by('main', name)}")

    def add_outside(self, file):
        for name, line in self.programs[file].uses:
            self.note(name, "file", str(name))
            if name not in self.programs:
                raise CompileError(line, f"there is no package called '{name}'")
        for block in self.programs[file].outside:
            known = self.outside.setdefault(block.library, {})
            for function in block.functions:
                for param in function.params:
                    if param.is_many and param.type not in self.layouts and param.type not in ("int", "float", "byte"):
                        raise CompileError(function.line, f"many {param.type} cannot go outside, only layouts, vec3, ints, floats and bytes")
                simple = ("int", "float", "bool", "vec3")
                if any(p.type not in simple + ("vec4", "mat4", "text") for p in function.params if not p.is_many) or \
                        function.returns not in simple + (None,):
                    raise CompileError(function.line, "outside only understands int, float, bool, vec3, vec4, mat4 and text, "
                                                      "and cannot give text back, or a vec4 or mat4")
                name = f"{block.library}_{function.name}"
                if name in known:
                    raise CompileError(function.line, f"'{function.name}' is outside already")
                known[name] = function
                self.doors[self.own(file, function.name, function.line)] = name, function
                self.note(function.name, "outside", self.full_name(file, function.name), "", True)
                for param in function.params:
                    self.note_type(param.type)
                    self.note(param.name, "given", param.name, param.type, True)
                if function.returns:
                    self.note_type(function.returns)

    # Stories, see story.py

    def add_story(self, file, node):
        name = self.own(file, node.name, node.line)
        self.note(node.name, "story", name, "", True)
        if file == "main":
            raise CompileError(node.line, "main gives the turns, so it cannot have stories. Put this in another file")
        for param in node.params:
            self.check_stored_type(param.type, param.line)
        if len({p.name for p in node.params}) < len(node.params):
            raise CompileError(node.line, "two things here have the same name")
        self.layouts[name] = [tree.Field("int", "id_", node.line), *node.params, *story.hidden_fields(node.line)]
        self.groups[name] = tree.Group(name, MAILBOX, name, "item", None, True, False, node.line)
        self.starts[name] = None
        self.varies.add(name)
        counter = f"{name}_begun"
        self.claim(counter, node.line)
        self.owners[counter], self.shown[counter] = file, f"{file}.{node.name}_begun"
        self.groups[counter] = tree.Group(counter, None, "int", "item", None, False, False, node.line)
        self.starts[counter] = None
        self.stories[name] = node
        self.talking.add(file)

    def tell_story(self, name):
        """Its variables are only known when it has been checked. Then they become fields, and the story a function."""
        node, file = self.stories[name], self.owners[name]
        checked = meaning.Function(f"{name}_move_", [tree.Field("int", story.ROW, node.line)], None, file, line=node.line)
        checker = FunctionChecker(self, tree.Function(node.name, node.params, None, node.body, node.line, []), checked)
        checker.kept = {}
        checker.run()
        if name in checked.shrinks:
            raise CompileError(node.line, f"'{node.name}' removes from its own stories while they move. Let update() do that")
        params = {p.name for p in node.params}
        for variable, (kind, line) in checker.kept.items():
            self.check_stored_type(kind, line)
            if variable not in params:
                self.layouts[name].append(tree.Field(kind, variable, line))
        checked.body = story.Teller(name, set(checker.kept) | params, node.line).result(checked.body)
        checked.touches_memory = checked.changes = True
        self.hidden = getattr(self, "hidden", set()) | {checked.name}
        self.done[checked.name] = checked

    def zero(self, kind):
        if kind in self.layouts:
            return meaning.Make(kind, [self.zero(f.type) for f in self.layouts[kind]], None)
        return meaning.Const("0.0" if kind in ("float", "double") else "0", kind)

    def finish_stories(self):
        """The variables of a story begin as 0, but which there are is only known now."""
        for made in find_all(list(self.done.values()), meaning.Make):
            if made.type in self.stories:
                made.args = made.args + [self.zero(f.type) for f in self.layouts[made.type][len(made.args):]]
        for name, node in reversed(self.stories.items()):
            update, move = self.done[self.full_name(self.owners[name], "update")], self.done[f"{name}_move_"]
            at = self.prefix[self.owners[name]]
            update.body[at:at] = story.turn(name, move.name, node.line)
            update.touches_memory = update.changes = True
            update.announces |= move.announces

    def layout_meant(self, file, name, line):
        """The layout that a bare name means here, or None. Its own one first, see homes.py"""
        if name in self.layouts and self.homes.get(str(name)) in (None, file):
            return name
        found = ([name] if name in self.layouts else []) + [one for one in self.layouts if one.endswith(f"{ITS_OWN}{name}")]
        own = f"{file}{ITS_OWN}{name}"
        if own not in found and len(found) > 1:
            homes = [self.homes[one] for one in found]
            raise CompileError(line, f"{' and '.join(homes)} each have a layout '{name}', so write which one: {' or '.join(f'{one}.{name}' for one in homes)}")
        return own if own in found else found[0] if found else None

    def add_layouts(self):
        """A layout can use one from another file, so take whichever is ready first."""
        waiting = [(file, layout) for file, program in self.programs.items() for layout in program.layouts]
        while waiting:
            ready = next((w for w in waiting if all(f.type in BASIC or f.type in self.layouts
                                                    for f in w[1].fields)), waiting[0])
            waiting.remove(ready)
            self.go_through([ready[0]], lambda file: self.add_layout(ready[1]))
            self.homes[ready[1].name] = ready[0]

    def add_layout(self, layout):
        if layout.name in CALLED | C_WORDS:
            raise CompileError(layout.line, f"the name '{layout.name}' is already taken")
        self.claim(layout.name, layout.line)
        self.note(layout.name, "layout", str(layout.name), "", True)
        if not layout.fields:
            raise CompileError(layout.line, f"layout '{layout.name}' has no fields")
        seen = set()
        for item in layout.fields:
            self.check_stored_type(item.type, item.line)
            if item.name in seen:
                raise CompileError(item.line, f"field '{item.name}' appears twice")
            if item.name in VALUES:
                raise CompileError(item.line, f"the name '{item.name}' is already taken")
            seen.add(item.name)
            self.note(item.name, "field", (str(layout.name), str(item.name)), item.type, True)
        self.layouts[layout.name] = layout.fields
        if layout.says is not None:
            says.check(self.layouts, layout.fields, layout.says, layout.line)
            self.says[layout.name] = layout.says

    def name_rows(self, file, table):
        """The name of a row is a constant: its number. So a row can speak of one that comes later."""
        at = 0
        for name, line, values in table.rows:
            if name:
                self.add_constant(file, tree.Constant(name, tree.Number(str(at), False, line), line))
            at += self.items_in(table, values)

    @staticmethod
    def items_in(table, values):
        return sum(len(v.text.encode()) if isinstance(v, tree.Text) else 1 for v in values) if table.type in BASIC + ("vec3",) else 1

    def add_rows(self, file, table):
        """Of a layout, a line is one item. Of a number, every value is one, and a text is all its letters."""
        items = []
        for _, line, values in table.rows:
            if table.type in ("text", "bool") or table.type not in BASIC + ("vec3",):
                values = values if table.type in BASIC else [tree.Call(table.type, values, line)]
            for value in values:
                if isinstance(value, tree.Text) and table.type == "byte":
                    items += [meaning.Const(str(b), "byte") for b in value.text.encode()]
                else:
                    items.append(self.fixed_value(file, value, table.type, line))
        table.rows, table.count = items, len(items)

    def fixed_value(self, file, node, kind, line):
        """What is known before the program runs: a Const, or a list of those for a layout."""
        known = self.constant(file, dotted(node.parts), line) if isinstance(node, tree.Path) and len(node.parts) <= 2 else None
        if isinstance(known, meaning.Make) and known.type == kind:
            return list(known.args)
        if known:
            return self.fit(known, kind, line)
        if isinstance(node, tree.Number):
            return self.fit(self.number(node), kind, line)
        if isinstance(node, tree.Unary) and node.op == "-":
            value = self.fixed_value(file, node.value, kind, line)
            if isinstance(value, meaning.Const) and kind in NUMBERS:
                return meaning.Const(value.text[1:] if value.text.startswith("-") else "-" + value.text, kind)
        if isinstance(node, tree.Text) and kind == "byte" and len(node.text.encode()) == 1:
            return meaning.Const(str(node.text.encode()[0]), "byte")
        if isinstance(node, tree.Binary) and node.op in ("with", "without") and kind == "int":
            a, b = (int(self.fixed_value(file, side, kind, line).text) for side in (node.left, node.right))
            return meaning.Const(str(a | b if node.op == "with" else a & ~b), "int")
        if isinstance(node, tree.Call) and node.name == "bit" and len(node.args) == 1 and kind == "int":
            which = int(self.fixed_value(file, node.args[0], "int", line).text)
            return meaning.Const(str(0 if not 0 <= which <= 31 else -(1 << 31) if which == 31 else 1 << which), "int")
        if isinstance(node, tree.Call) and node.name == kind and kind in self.layouts:
            fields = self.layouts[kind]
            self.note_type(node.name)
            if len(node.args) != len(fields):
                raise CompileError(line, f"a {kind} has {len(fields)} fields, and here are {len(node.args)} values")
            return [self.fixed_value(file, value, f.type, line) for value, f in zip(node.args, fields)]
        raise CompileError(line, f"a table is made before the program runs, so this has to be a plain {kind}, or a constant")

    def add_group(self, file, group):
        name = self.own(file, group.name, group.line)
        self.note(group.name, "memory", name, group.type, True)
        self.note_type(group.type)
        for part in [*(group.box or []), *(group.names or []), *(group.near or [])]:
            self.note(part, "field", (str(group.type), str(part)))
        if group.type != "byte":
            self.check_stored_type(group.type, group.line)
        if group.rows:
            self.add_rows(file, group)
        if group.is_room:
            self.varies.add(name)
            if group.start is not None:
                raise CompileError(group.line, "this starts empty, so it cannot have a starting value")
        if group.count == 0:
            raise CompileError(group.line, "the count must be at least 1")
        if group.box:
            found = {f.name: f.type for f in self.layouts.get(group.type, [])}
            if group.count is None:
                raise CompileError(group.line, "one thing alone has nothing to touch, give a count")
            for part in group.box:
                if found.get(part) != "vec3":
                    raise CompileError(group.line, f"touching needs two vec3 fields, and {group.type} has no vec3 '{part}'")
        if group.names:
            found = {f.name: f.type for f in self.layouts.get(group.type, [])}
            if group.count is None:
                raise CompileError(group.line, "one thing alone needs no name to be found, give a count")
            for part in group.names:
                if found.get(part) != "int":
                    raise CompileError(group.line, f"a name is made of ints, and {group.type} has no int '{part}'")
            if len(group.names) > 3 or len(set(group.names)) < len(group.names):
                raise CompileError(group.line, "a name is one, two or three different fields")
        if group.near:
            found = {f.name: f.type for f in self.layouts.get(group.type, [])}
            if group.count is None:
                raise CompileError(group.line, "one thing alone has nobody near, give a count")
            if found.get(group.near[0]) != "vec3":
                raise CompileError(group.line, f"near needs a vec3 that says where it is, and {group.type} has no vec3 '{group.near[0]}'")
            if len(group.near) > 1 and found.get(group.near[1]) != "int":
                raise CompileError(group.line, f"a kind is an int, and {group.type} has no int '{group.near[1]}'")
        self.starts[name] = None
        if group.start is not None:
            start, sign = group.start, ""
            if group.type == "bool" and isinstance(start, tree.Path) and start.parts in (["true"], ["false"]):
                self.starts[name] = self.constants[start.parts[0]]
                self.groups[name] = group
                return
            if isinstance(start, tree.Unary) and start.op == "-":
                start, sign = start.value, "-"
            if group.type in ("double", "int64"):
                raise CompileError(group.line, f"a {group.type} in memory begins at 0 for now, so give it its number in a function")
            if not isinstance(start, tree.Number) or group.type not in NUMBERS:
                raise CompileError(group.line, "a starting value must be a plain number, or true for a bool")
            self.starts[name] = self.fit(self.number(tree.Number(sign + start.text, start.is_float, start.line)),
                                         group.type, group.line)
        self.groups[name] = group

    def check_type(self, name, line):
        self.note_type(name)
        if name not in BASIC and name not in self.layouts:
            raise CompileError(place_of(name, line), f"unknown type '{name}'")

    def check_stored_type(self, name, line):
        self.check_type(name, line)
        if name in ("byte", "text"):
            raise CompileError(line, f"{name} in a layout is not built yet")

    # Contracts. What a file says about itself has to be exactly what it does. So whoever reads only that knows enough.

    def add_promises(self, file):
        """What a file promises about its memory is true after each of its turns."""
        contract = self.programs[file].contract
        if contract and contract.promises:
            update = next((f for f in self.programs[file].functions if f.name == "update"), None)
            if update is None:
                raise CompileError(contract.line, "what a file promises is looked at after its turn, so it needs an update()")
            update.promises += contract.promises
            self.kept[file] = len(contract.promises)

    def reach(self, file, full, line):
        """Somebody uses what belongs to another file."""
        owner, name = self.owners[full], self.name_in_file(full)
        if owner == file:
            return
        self.reached.setdefault(file, {}).setdefault(full, line)
        contract = self.programs[owner].contract
        if contract and contract.lists is not None and not name.endswith("_") and name not in TURNS and name not in {n for n, _ in contract.lists["shows"]}:
            raise CompileError(line, f"{owner} does not show '{name}' in its contract, so only {owner} can use it")

    def name_in_file(self, full):
        source = self.sources.get(full)
        return source.name if source else self.short_of(full)

    def contract_of(self, file):
        """What this file really does: {word: names}."""
        program = self.programs[file]
        others = {self.name_in_file(full) for reached in self.reached.values() for full in reached if self.owners[full] == file}
        mine = [name[len(self.full_name(file, "")):] for name in self.groups if self.owners[name] == file and name.endswith("_") and not name.endswith("_gives_")]
        everything = [program.functions, program.listeners, program.stories, program.meetings]
        uses = {self.owners[full] for full in self.reached.get(file, {})}
        uses |= {"disk"} if any(contains(everything, kind) for kind in (tree.Load, tree.Save)) else set()
        uses |= {"C"} if program.outside else set()
        return {"shows": sorted(n for n in others if not n.endswith("_") and n not in TURNS),
                "told": sorted(n[5:-1] for n in mine if n.startswith("told_")),
                "announces": sorted(n[5:-1] for n in mine if n.startswith("news_")), "uses": sorted(uses)}

    def keep_contract(self, file, real):
        contract = self.programs[file].contract
        if contract is None or contract.lists is None:
            return
        for name, line in contract.lists["shows"]:
            full = self.full_name(file, name)
            self.note(name, "memory" if full in self.groups else "outside" if full in self.doors else "function", full)
            if full not in self.groups and full not in self.sources and full not in self.doors:
                raise CompileError(line, f"the contract shows '{name}', but there is nothing with that name here")
        for word, does in (("told", "listens to"), ("announces", "announces"), ("uses", "uses")):
            said = dict(contract.lists[word])
            for name in real[word]:
                if name not in said:
                    where = next((line for full, line in self.reached.get(file, {}).items() if word == "uses" and self.owners[full] == name), contract.line)
                    raise CompileError(where, f"{file} {does} {name}, but its contract does not say: {word} {name}")
            for name, line in said.items():
                self.note(name, "file" if word == "uses" else "layout", str(name))
                if name not in real[word]:
                    raise CompileError(line, f"the contract says: {word} {name}. But {file} never does that")

    # Messages. A message is a layout, sent by adding it to memory that the compiler makes for it.
    # These names end in an underscore, so they can never be the same as a name in the source.

    def add_mailboxes(self, file):
        program = self.programs[file]
        told = {node.layout: node.line for node in program.listeners if node.sender is None}
        news = {node.message.name: node.line for node in find_all([program.functions, program.listeners, program.stories, program.meetings], tree.Announce)}
        for kind, wanted, words in (("told", told, f"{file}'s {{}} messages"), ("news", news, f"{file}'s {{}} news")):
            for layout, line in wanted.items():
                if layout not in self.layouts:
                    raise CompileError(line, f"there is no layout called '{layout}', and a message needs one")
                name = f"{kind}_{layout}_"
                self.add_group(file, tree.Group(name, MAILBOX, layout, "item", None, True, kind == "told", line))
                self.shown[self.full_name(file, name)] = words.format(layout)
        if news or program.listeners or program.meetings:
            self.talking.add(file)

    def add_turn(self, file):
        """update() is the turn of a file: drop its old news, react to messages, then do its own work."""
        if file not in self.talking:
            return
        program = self.programs[file]
        lines = [node.line for node in program.listeners + program.stories + program.meetings] or [1]
        if file == "main":
            raise CompileError(lines[0], "main gives the turns, so it cannot listen or announce. It can tell")
        update = next((f for f in program.functions if f.name == "update"), None)
        if update is None or update.params or update.returns:
            raise CompileError(lines[0], "a file that listens, announces, has stories or says what happens when two things meet needs a 'def update() { }', which is its turn")
        before, after = [], []
        for name in [g for g in self.groups if self.owners[g] == file and g.endswith("_") and not g.endswith("_gives_")]:
            clear = tree.Clear(name if file == "main" else name[len(file) + 1:], update.line)
            (after if self.groups[name].is_inbox else before).append(clear)
        for node in program.listeners:
            self.note_type(node.layout)
            self.note(node.sender, "file", node.sender)
            group = f"told_{node.layout}_"
            if node.sender is not None:
                group = f"{node.sender}.news_{node.layout}_"
                if node.sender not in self.programs:
                    raise CompileError(node.line, f"there is no file called '{node.sender}'")
                if node.sender == file:
                    raise CompileError(node.line, "a file cannot listen to its own news")
                if self.find(file, group) not in self.groups:
                    raise CompileError(node.line, f"{node.sender} never announces '{node.layout}'")
            before.append(tree.InOrder(group, node.item, None, node.where, node.body, node.line))
        after += [self.meeting(file, node) for node in program.meetings]
        update.body[:0] = before + after
        self.prefix[file] = len(before + after)

    def meeting(self, file, node):
        """Two things of different files meet, and a third file says what happens then. It is a loop in a loop: for each of the
        first group in order, those of the second one that are near, the nearest first. In one group every pair comes once."""
        names = [self.find(file, group) for group in node.groups]
        for name, shown in zip(names, node.groups):
            if name not in self.groups or self.groups[name].count is None:
                raise CompileError(node.line, f"'{shown}' is not a group in memory")
        one, other = node.items
        here = tree.Path([one, self.place_of(names[0], node.line)], node.line)
        where, places = node.where, (None, None)
        if names[0] == names[1]:
            places = ("first_", "second_")
            once = tree.Binary("!=" if node.only_nearest else "<", tree.Path([places[0]], node.line), tree.Path([places[1]], node.line), node.line)
            where = once if where is None else tree.Binary("and", once, where, node.line)
        near = tree.NearestTo(here, node.within)
        inner = tree.Find(node.groups[1], other, places[1], where, near, node.body, [], node.line, has_bare_fields=False) if node.only_nearest else \
            tree.InOrder(node.groups[1], other, places[1], where, node.body, node.line, near, [], False)
        return tree.InOrder(node.groups[0], one, places[0], None, [inner], node.line)

    def place_of(self, name, line):
        """The field that says where a thing in this group is."""
        group = self.groups[name]
        if group.near:
            return group.near[0]
        places = [f.name for f in self.layouts.get(group.type, []) if f.type == "vec3"]
        if len(places) != 1:
            raise CompileError(line, f"say where a thing in '{self.shown[name]}' is, where it is made: near by position")
        return places[0]

    def lives(self, file, life):
        """The memory of this file that is gone when this is over."""
        return [name for name, group in self.groups.items() if group.life == life and self.owners[name] == file]

    def add_step(self, file):
        """What is in memory step { } is only for one turn, so update() begins without it."""
        for name in {g.life: g for g in self.programs[file].groups if g.life}:
            if self.full_name(file, name) in self.groups:
                raise CompileError(1, f"the name '{name}' is already taken")
        groups = [g for g in self.programs[file].groups if g.life == "step"]
        if not groups:
            return
        update = next((f for f in self.programs[file].functions if f.name == "update" and not f.params), None)
        if file == "main" or update is None:
            raise CompileError(groups[0].line, "main has no steps of its own, so say there when it is over, with clear" if file == "main" else
                               "memory step is emptied when update() begins, and there is no update() here")
        update.body.insert(0, tree.Clear("step", update.line))
        self.prefix[file] = self.prefix.get(file, 0) + 1

    # Functions

    def function(self, name, line):
        if name in self.done:
            return self.done[name]
        if name in self.in_progress:
            raise CompileError(line, f"'{self.shown[name]}' ends up calling itself, which is not allowed yet")
        source = self.sources[name]
        self.in_progress.append(name)
        file = self.owners[name]
        checked = meaning.Function(name, source.params, source.returns, file, line=source.line)
        try:
            self.go_through([file], lambda _: FunctionChecker(self, source, checked).run())
        except CompileError as error:
            if self.errors is None:
                raise
            self.errors.append(error)
        self.in_progress.pop()
        self.done[name] = checked
        return checked

    # Shared by declarations and functions

    @staticmethod
    def number(node):
        """A whole number that is too big for an int is an int64"""
        if not node.is_float and abs(int(node.text)) > 2**63 - 1:           # a constant has its - in the text
            raise CompileError(node.line, f"{node.text} does not fit in an int64")
        if not node.is_float and not -2**31 <= int(node.text) <= 2**31 - 1:
            return meaning.Const(node.text, "int64")
        return meaning.Const(node.text, "float" if node.is_float else "int")

    @staticmethod
    def fit(value, wanted, line):
        """Check a type. A whole number written in the source may be used as a float."""
        if value.type == wanted:
            return value
        if wanted == "float" and isinstance(value, meaning.Const) and value.type == "int":
            return meaning.Const(value.text + ".0", "float")
        if wanted == "double" and is_written(value):
            return written_as_double(value, line)         # 0.1 written in the source is 0.1 with all its digits, and so is 1.0 / 3
        if wanted == "int64" and isinstance(value, meaning.Const) and value.type == "int":
            return meaning.Const(value.text, "int64")
        if wanted in ("int", "byte") and isinstance(value, meaning.Const) and value.type == "int64":
            raise CompileError(line, f"{value.text} does not fit in an int. Next to an int64 it is one")
        if wanted == "byte":
            as_byte = byte_from(value)
            if as_byte is not None:
                return as_byte
        raise CompileError(line, f"expected {wanted} but this is {value.type or 'nothing'}")


def is_written(value):
    """A number in the source, or made of those with + - * / alone: 1.0 / 3. A / between whole numbers is not one (it is a Basic): it rounds down"""
    if value.type not in ("int", "float"):
        return False
    if isinstance(value, meaning.Binary):
        return is_written(value.left) and is_written(value.right)
    return isinstance(value, meaning.Const) or isinstance(value, meaning.Unary) and is_written(value.value)


def written_as_double(value, line):
    """The same, done in doubles from the start. A float in a variable never comes here"""
    if isinstance(value, meaning.Const):
        return meaning.Const(exact_double(value.text, line), "double")
    if isinstance(value, meaning.Unary):
        return meaning.Unary(value.op, written_as_double(value.value, line), "double", value.group)
    return meaning.Binary(value.op, written_as_double(value.left, line), written_as_double(value.right, line), "double", value.group)


def whole_division(name):
    """as_float(hits / tries) is 0 when there are fewer hits than tries: the / is done in whole numbers, and only then made a float"""
    return (f"this / is in whole numbers, so 3 / 4 is already 0 before {name} sees it. For the share, write {name}(hits) / {name}(tries); "
            f"for whole numbers on purpose, put hits / tries in a variable first")


def byte_from(value):
    """"a" or 97 written in the source can be used as a byte. Anything else is None."""
    if isinstance(value, meaning.Text) and len(value.text.encode()) == 1:
        return meaning.Const(str(value.text.encode()[0]), "byte")
    if isinstance(value, meaning.Const) and value.type == "int" and 0 <= int(value.text) < 256:
        return meaning.Const(value.text, "byte")
    return None


CHANGES = (meaning.Remove, meaning.Clear, meaning.DropLast, meaning.Spill, meaning.Reset, meaning.Add, meaning.AddText, meaning.Load, meaning.Each, meaning.Landed)


def flat(checked):
    return checked if isinstance(checked, list) else [checked]


def find_all(value, kind):
    """Every node of this kind inside value, however deep."""
    if isinstance(value, kind):
        yield value
    if isinstance(value, (list, tuple)):
        for v in value:
            yield from find_all(v, kind)
    elif is_dataclass(value):
        for part in parts_of(value):
            yield from find_all(getattr(value, part.name), kind)


def contains(value, kind):
    return next(find_all(value, kind), None) is not None


def worth_showing(value, names, before):
    """The values inside a condition that explain why it is not true, with how the source calls them."""
    kept = {b.name: b.value for b in before}
    printable = ("int", "float", "vec3", "bool")
    if isinstance(value, meaning.Local) and value.name in kept:
        for words, _ in worth_showing(kept[value.name], names, before):
            if value.type in printable:
                yield f"{words} before", value
            break
    elif isinstance(value, (meaning.Local, meaning.Inside)):
        fields = []
        inner = value
        while isinstance(inner, meaning.Inside):
            fields, inner = inner.fields + fields, inner.value
        if isinstance(inner, meaning.Local) and value.type in printable:
            yield ".".join([inner.name] + fields), value
        elif not isinstance(inner, meaning.Local):
            yield from worth_showing(inner, names, before)
    elif isinstance(value, meaning.Count):
        yield f"count({names[value.memory]})", value
    elif isinstance(value, meaning.Place):
        index = [] if value.index is None or names[value.memory] and value.index == meaning.Const("0", "int") else \
            [names[value.index.memory] if isinstance(value.index, meaning.Place) else getattr(value.index, "name", None) or value.index.text]
        if value.type in printable and value.group is None:
            yield ".".join([names[value.memory]] + index + value.fields), value
    elif isinstance(value, (meaning.Binary, meaning.Unary, meaning.Call, meaning.Make, meaning.Basic)):
        for part in ([value.left, value.right] if isinstance(value, meaning.Binary) else
                     [value.value] if isinstance(value, meaning.Unary) else value.args):
            yield from worth_showing(part, names, before)


class FunctionChecker:
    def __init__(self, module, source, result):
        self.module = module
        self.source = source
        self.result = result
        self.file = result.file
        self.locals = {}
        self.fixed = set()          # names that cannot be set again
        self.where_group = None     # inside "where", bare names can be fields of this
        self.where_item = None      # the same, for one item that has a name
        self.said_in_where = set()  # fields written as it.field in the where that is being read
        self.said_through = set()   # the fields that are written as item.field in there
        self.mine = None            # inside "each", bare names are fields of this item, and it can change those
        self.loops = []             # the loops around this line, for leave
        self.kept = None            # in a story: variable -> (type, line)
        self.births = {}            # where each of the locals begins, for who asks what a name is
        self.is_asking = False      # in anything a function expects or promises
        self.in_promise = False     # before( ) only means something there
        self.reading = None         # in load ... meanwhile { }: the memory that the file comes into

    def run(self):
        for param in self.source.params:
            self.module.check_type(param.type, param.line)
            self.new_local(param.name, param.type, param.line, "given")
        if self.source.returns:
            self.module.check_type(self.source.returns, self.source.line)
            if self.source.returns == "text":
                raise CompileError(self.source.line, "returning text is not built yet")
        for promise in self.source.promises:
            self.promise(promise)
        first = None
        for statement in self.source.body:
            try:
                self.result.body += flat(self.statement(statement))
            except CompileError as error:
                if self.module.errors is None:
                    raise
                first = first or error          # what comes next can be wrong only because of this one
        if first:
            raise first
        ends_in_return = bool(self.source.body) and isinstance(self.source.body[-1], tree.Return)
        if self.source.returns and not ends_in_return:
            raise CompileError(self.source.line, f"'{self.source.name}' must end with a return")

    def promise(self, node):
        before = dict(self.locals)
        if not node.is_expected:
            self.in_promise = True
            if self.source.returns:
                self.new_local("result", self.source.returns, node.line)
        self.is_asking = True
        value = self.expression(node.value)
        if value.type != "bool" or value.group and value.group.startswith(TOUCHING):
            raise CompileError(node.line, f"expected bool but this is {value.type or 'nothing'}" if value.type != "bool" else
                               "what touches is too much for a promise. Put it in a field first")
        self.in_promise = self.is_asking = False
        self.locals = before
        shown = {}
        for words, part in worth_showing(value, self.module.shown, self.result.before):
            shown.setdefault(words, part)
        self.result.promises.append(meaning.Promise(node.is_expected, value, node.words, node.line, list(shown.items())))

    def before(self, node):
        """before(count(bodies)) in a promise is how it was when the function began."""
        if len(node.args) != 1:
            raise CompileError(node.line, "before needs one value")
        now, self.locals = self.locals, {name: kind for name, kind in self.locals.items() if name != "result"}
        value = self.expression(node.args[0])
        self.locals = now
        if value.group is not None or value.type is None or value.type == "text":
            raise CompileError(node.line, "before needs one value that can be kept")
        name = f"before{len(self.result.before)}_"
        self.result.before.append(meaning.SetLocal(name, value.type, value, True))
        return meaning.Local(name, value.type)

    def note_local(self, name):
        if self.module.notes is not None:
            what, begin = self.births.get(name, ("variable", name))
            self.module.note(name, what, begin, self.locals[name])

    def note_fields(self, kind, path):
        """middle.x behind something of this kind"""
        if self.module.notes is None:
            return
        for part in path:
            found = next((f.type for f in self.module.layouts.get(kind, []) if f.name == part), None)
            if not found and part in self.locals:
                self.note_local(part)
            if found:
                self.module.note(part, "field", (str(kind), str(part)), found)
            elif kind in self.module.layouts:       # one.r.j.out: r and j say which row, and the row is still a cell
                continue
            kind = found or matrix.INSIDE.get(kind)

    def new_local(self, name, kind, line, what="variable"):
        # A function, a layout or a file is never written like a variable, so those can have the same name.
        if name in self.locals or self.module.own_constant(self.file, name) or name in TYPES - {"text", "byte"} or self.module.find(self.file, name) in self.module.groups:
            who = ", by a variable in this function" if name in self.locals else self.module.taken_by(self.file, name)
            raise CompileError(line, f"the name '{name}' is already taken{who}")
        self.locals[name] = kind
        self.births[name] = what, name
        self.module.note(name, what, name, kind, True)

    def keep(self, name, kind, line):
        """A story has to remember this while it waits, so the name has one type everywhere."""
        if self.kept is not None and not self.mine and self.kept.setdefault(name, (kind, line))[0] != kind:
            raise CompileError(line, f"in a story '{name}' can only be one thing, and before it was {self.kept[name][0]}")

    # Statements

    def statement(self, node):
        checked = self.any_statement(node)
        for one in checked if isinstance(checked, list) else [checked]:
            one.line = getattr(one, "line", None) or node.line      # so the report can say which line takes long
        return checked

    def any_statement(self, node):
        if isinstance(node, tree.Leave):
            return self.leave(node)
        if not isinstance(node, (tree.CountUp, tree.Repeat, tree.InOrder, tree.InPairs, tree.Each)):
            return self.one_statement(node)
        self.loops.append(type(node))
        try:
            return self.one_statement(node)
        finally:
            self.loops.pop()

    def leave(self, node):
        if self.kept is not None:
            raise CompileError(node.line, "a story cannot leave a loop yet")
        if not self.loops or self.loops[-1] in (tree.Each, tree.InPairs):
            raise CompileError(node.line, "leave goes out of a count, a repeat or an in order, and here is none to leave")
        return meaning.Leave(node.line)

    def one_statement(self, node):
        if isinstance(node, tree.Promise):
            raise CompileError(node.line, "what a function expects and promises comes first, before anything it does")
        if isinstance(node, tree.Return):
            if node is not self.source.body[-1]:
                raise CompileError(node.line, "return must be the last line")
            if not self.source.returns:
                raise CompileError(node.line, "this function does not say it returns anything")
            return meaning.Return(self.one(node.value, self.source.returns, node.line))
        if isinstance(node, tree.Wait):
            return self.wait(node)
        if isinstance(node, tree.Take):
            return self.take(node)
        if isinstance(node, tree.Run) and self.module.find(self.file, node.call.name) in self.module.stories:
            return self.begin(node.call)
        if isinstance(node, tree.Run):
            call = self.call(node.call)
            if not isinstance(call, (meaning.Call, meaning.Outside)) or call.type is not None:
                raise CompileError(node.line, "this result is never used")
            self.may_change_memory(node.line)
            self.only_mine(node.line, "it can only use functions with ->. What changes must be visible here")
            if isinstance(call, meaning.Call):
                called = self.module.function(call.name, node.line)
                self.result.changes |= called.changes
                self.result.shrinks |= called.shrinks
            return meaning.Run(call)
        if isinstance(node, tree.Remove):
            return self.remove(node)
        if isinstance(node, tree.Together):
            return self.together(node)
        if isinstance(node, tree.Tell):
            return self.tell(node)
        if isinstance(node, tree.Announce):
            self.result.announces = True
            return self.add(tree.Add(node.message, f"news_{node.message.name}_", node.line))
        if isinstance(node, (tree.Clear, tree.Load, tree.Save)):
            self.only_mine(node.line, "it can only change itself")
        if isinstance(node, tree.Clear):
            self.changes_memory(node.line)
            if self.module.find(self.file, node.group) not in self.module.groups:
                names = self.module.lives(self.file, node.group)
                if names:
                    return self.clear_all(names)
            name, _ = self.group_named(node.group, node.line)
            self.must_be_mine(name, node.line)
            self.resizes(name)
            self.result.shrinks.add(name)
            return meaning.Clear(name)
        if isinstance(node, tree.Spill):
            return self.spill(node)
        if isinstance(node, tree.DropLast):
            self.only_mine(node.line, "it can only change itself")
            self.changes_memory(node.line)
            name, group = self.group_named(node.group, node.line)
            self.must_be_mine(name, node.line)
            if not group.is_room:
                raise CompileError(node.line, f"'{node.group}' always has {group.count} items. Only a 'room for' can get smaller")
            self.resizes(name)
            self.result.shrinks.add(name)
            return meaning.DropLast(name)
        if isinstance(node, tree.CountUp):
            return self.count_up(node)
        if isinstance(node, tree.Repeat):
            return meaning.Repeat(self.one(node.until, "bool", node.line), self.block(node.body))
        if isinstance(node, tree.Add):
            return self.add(node)
        if isinstance(node, tree.Load):
            return self.load(node)
        if isinstance(node, tree.Save):
            return self.save(node)
        if isinstance(node, tree.Stop):
            if node.memory is None:
                return meaning.Stop(node.message, node.line)
            full = self.whole_memory(node.memory, node.line)
            if full == EVERYTHING or self.module.groups[full].type != "byte" or self.module.groups[full].count is None:
                raise CompileError(node.line, "stop says what is in a memory of bytes, like why = room for 100 byte")
            return meaning.Stop(None, node.line, full)
        if isinstance(node, tree.InOrder):
            return self.in_order(node)
        if isinstance(node, tree.InPairs):
            return self.in_pairs(node)
        if isinstance(node, tree.Find):
            return self.find(node)
        if isinstance(node, tree.Each):
            return self.each(node)
        if isinstance(node, tree.Choose):
            return self.choose(node)
        return self.assign(node)

    def clear_all(self, names):
        """clear level: rooms are empty, and all else is what it was in the beginning."""
        out = []
        for name in names:
            if self.module.groups[name].is_room:
                self.resizes(name)
                self.result.shrinks.add(name)
            out.append((meaning.Clear if self.module.groups[name].is_room else meaning.Reset)(name))
        return meaning.Choose([(meaning.Const("true", "bool"), out)], [])

    def count_up(self, node):
        first, last = self.one(node.first, "int", node.line), self.one(node.last, "int", node.line)
        before, fixed = dict(self.locals), self.fixed
        self.new_local(node.name, "int", node.line, "number")
        self.fixed = self.fixed | {node.name}
        if self.kept is None or self.mine:
            made = meaning.CountUp(node.name, first, last, node.is_below, self.block(node.body))
        else:                           # a story can wait in here, so it has to remember how far it is
            self.keep(node.name, "int", node.line)
            end = f"{node.name}_end_"
            self.keep(end, "int", node.line)
            number, one = meaning.Local(node.name, "int"), meaning.Const("1", "int")
            more = meaning.SetLocal(node.name, "int", meaning.Binary("+", number, one, "int", None), False)
            is_done = meaning.Binary(">=" if node.is_below else ">", number, meaning.Local(end, "int"), "bool", None)
            steps = [meaning.SetLocal(end, "int", last, True), meaning.SetLocal(node.name, "int", first, True),
                     meaning.Repeat(is_done, [*self.block(node.body), more])]
            for one_step in [more, *steps]:
                one_step.line = node.line
            made = meaning.Choose([(meaning.Const("true", "bool"), steps)], [])
        self.locals, self.fixed = before, fixed
        return made

    def begin(self, call):
        """sing(7): from the next time that stories move, one more is running."""
        self.only_mine(call.line, "it cannot begin a story yet. Do that in order")
        name = self.module.find(self.file, call.name)
        if not self.is_mine(name):
            raise CompileError(call.line, f"only {self.module.owners[name]} can begin its own stories. Tell it what happened")
        self.module.note_full(call.name, "story", name)
        self.changes_memory(call.line)
        self.resizes(name)
        wanted = [p.type for p in self.module.stories[name].params]
        args = self.fit_all(call, [self.expression(arg) for arg in call.args], wanted)
        if any(a.group is not None for a in args):
            raise CompileError(call.line, "this begins one story, so it cannot take many values")
        counter = meaning.Place(f"{name}_begun", meaning.Const("0", "int"), [], "int", None, call.line)
        made = meaning.Make(name, [counter, *args], None)
        one_more = meaning.SetPlace(counter, meaning.Binary("+", counter, meaning.Const("1", "int"), "int", None), None)
        # Two statements where the source has one
        return meaning.Choose([(meaning.Const("true", "bool"), [meaning.Add(name, made, call.line), one_more])], [])

    def step(self, line):
        step = self.module.constant(self.file, "step", line)
        if step is None or step.type != "float":
            raise CompileError(line, "to wait, say how many seconds a step is, like: constant step = 0.0166667")
        return step

    def wait(self, node):
        self.not_while_reading(node.line)
        self.changes_memory(node.line)
        if node.until is not None:
            return meaning.Wait(None, self.one(node.until, "bool", node.line), None, None, None, node.words)
        if isinstance(node.seconds, tree.Call) and self.module.find(self.file, node.seconds.name) in self.module.stories:
            name = self.module.find(self.file, node.seconds.name)
            return meaning.Wait(None, None, name, self.begin(node.seconds), None, node.words)
        return meaning.Wait(self.one(node.seconds, "float", node.line), None, None, None, self.step(node.line), node.words)

    def take(self, node):
        self.not_while_reading(node.line)
        self.changes_memory(node.line)
        seconds, before = self.one(node.seconds, "float", node.line), dict(self.locals)
        self.new_local(node.name, "float", node.line, "number")
        self.keep(node.name, "float", node.line)
        fixed, self.fixed = self.fixed, self.fixed | {node.name}
        body = self.block(node.body)
        self.locals, self.fixed = before, fixed
        return meaning.Take(seconds, node.name, body, self.step(node.line), node.words)

    def block(self, statements):
        """A variable first set inside { } is gone after the }."""
        before = dict(self.locals)
        for s in statements[:-1]:
            if isinstance(s, tree.Leave):
                raise CompileError(s.line, "leave must be the last line before the }, because nothing after it ever happens")
        checked = [one for s in statements for item in self.whole_item(s) for one in flat(self.statement(item))]
        self.locals = before
        return checked

    def whole_item(self, node):
        """In each things as it: it = pair(1, 2.5), or it = other, is all its fields at once. That is a variable, and then field after field"""
        if not (isinstance(node, tree.Assign) and self.mine and node.target.parts == [self.mine] and node.where is None and node.names is None):
            return [node]
        kind = self.locals.get(self.mine)
        fields = self.module.layouts.get(kind)
        if not fields or kind in BASIC + ("vec3", "vec4", "mat4"):     # those are all of it already, see assign
            return [node]
        self.note_local(node.target.parts[0])               # for an editor it is still the item
        whole = f"{self.mine}_whole_"
        return [tree.Assign(tree.Path([whole], node.line), node.value, None, node.line),
                *[tree.Assign(tree.Path([f.name], node.line), tree.Path([whole, f.name], node.line), None, node.line) for f in fields]]

    def group_named(self, name, line):
        """Return (full name, group)."""
        full = self.module.find(self.file, name)
        group = self.module.groups.get(full)
        if group is None or group.count is None:
            raise CompileError(place_of(name, line), f"'{name}' is not a group in memory")
        self.module.note_full(name, "memory", full, group.type)
        self.module.reach(self.file, full, line)
        self.result.touches_memory = True
        return full, group

    def is_mine(self, full):
        return self.module.owners[full] == self.file

    def must_be_mine(self, full, line):
        """The rule that keeps many files sane: every piece of memory is changed by one file only. Or by a function that it was given to with into:
        the compiler made a version of that function for this memory alone, so it still knows every place that changes it."""
        if self.module.groups[full].rows:
            raise CompileError(line, f"'{self.module.shown.get(full, full)}' is a table, and a table never changes")
        if full in getattr(self.source, "fills", ()):
            return
        if full in [self.module.find(self.file, name) for name in self.source.may_change]:
            return
        if full in getattr(self.source, "looks", ()):
            shown = self.module.shown.get(full, full)
            raise CompileError(line, f"'{self.source.name}' was given '{shown}' to look at. If it may change it, the call says so: {self.source.name}(into {shown})")
        if not self.is_mine(full):
            owner, shown = self.module.owners[full], self.module.shown.get(full, full)
            raise CompileError(line, f"'{shown}' belongs to {owner}, so only {owner} can change it. "
                                     f"Add a message to an inbox of {owner} instead")

    def can_read(self, full, line):
        if self.module.groups[full].is_inbox and not self.is_mine(full):
            owner = self.module.owners[full]
            raise CompileError(line, f"'{self.module.shown[full]}' is an inbox, so only {owner} can read it")

    def resizes(self, name):
        self.module.varies.add(name)
        self.result.resizes.add(name)

    def together(self, node):
        self.changes_memory(node.line)
        if self.file != "main":
            raise CompileError(node.line, "only main can let files run together")
        turns = []
        for one in node.body:
            if not isinstance(one, tree.Run) or not one.call.name.endswith(".update"):
                raise CompileError(one.line, "together can only hold turns, like ball.update()")
            if self.module.find(self.file, one.call.name) in self.module.doors:
                raise CompileError(one.line, "what is outside cannot run together with anything")
            name = self.statement(one).call.name
            if name in turns:
                raise CompileError(one.line, f"'{one.call.name}' cannot run together with itself")
            turns.append(name)
        return meaning.Together(turns)

    def tell(self, node):
        self.module.note(node.file, "file", str(node.file))
        if node.file not in self.module.programs:
            raise CompileError(node.line, f"there is no file called '{node.file}'")
        if node.file == self.file and not self.mine:        # inside each, this is how one item reaches another
            raise CompileError(node.line, "tell is for another file. This one can just do it")
        group = f"{node.file}.told_{node.message.name}_"
        if self.module.find(self.file, group) not in self.module.groups:
            raise CompileError(node.line, f"{node.file} does not understand '{node.message.name}'. "
                                          f"It needs a 'when told {node.message.name} as ... {{ }}'")
        return self.add(tree.Add(node.message, group, node.line))

    def add(self, node):
        self.changes_memory(node.line)
        name, group = self.group_named(node.group, node.line)
        if not group.is_inbox:
            self.must_be_mine(name, node.line)
        if group.type == "byte" and not group.is_inbox:
            words = self.expression(node.value)
            if words.type == "text" and not (isinstance(words, meaning.Text) and len(words.text.encode()) == 1):       # one letter is a byte
                self.only_mine(node.line, "it cannot add text to other memory yet. Do that in order")
                self.resizes(name)
                return meaning.AddText(name, words, node.line)
        value = self.one(node.value, group.type, node.line)
        self.resizes(name)
        if self.mine and name.endswith("_"):            # a mailbox, and all items can send at the same time
            group.count += self.mine_count
        return meaning.Add(name, value, node.line)

    def load(self, node):
        self.changes_memory(node.line)
        name = self.whole_memory(node.group, node.line)
        if name == EVERYTHING:
            self.result.resizes |= set(self.module.groups)
        else:
            self.must_be_mine(name, node.line)
            if self.module.groups[name].is_room:
                self.resizes(name)
                self.result.shrinks.add(name)
        path, after = self.file_name(node), None
        if node.after is not None:
            if name == EVERYTHING or self.module.groups[name].type not in ("byte", "int", "float"):
                raise CompileError(node.line, "only bytes, ints or floats can be loaded with after, because they come as they are in the file")
            after = self.expression(node.after)                 # an int, or an int64 for a place behind 2 GB
            after = self.module.fit(after, "int64" if after.type == "int64" else "int", node.line)
            if after.group is not None:
                raise CompileError(node.line, "expected one value but this is many")
        if node.meanwhile is not None:
            return self.meanwhile(node, name, path, after)
        return meaning.Load(name, path, self.block(node.otherwise), node.line, after)

    def meanwhile(self, node, name, path, after):
        """load pictures from "train" after next meanwhile { learn } otherwise { }: the file comes into the other half of pictures while this happens.
        Here pictures is still as it was. So nothing in here may change it, also not through what it calls, and nothing may be saved"""
        if after is None or name == EVERYTHING or not self.module.groups[name].is_room:
            raise CompileError(node.line, "meanwhile goes with load ... after, into a room for bytes, ints or floats")
        self.not_while_reading(node.line)
        self.reading = name
        try:
            body = self.block(node.meanwhile)
        finally:
            self.reading = None
        self.nothing_changes(body, name, {})
        return [meaning.Ahead(name, path, after, node.line), *body, meaning.Landed(name, self.block(node.otherwise), node.line)]

    def not_while_reading(self, line):
        if self.reading is not None:
            raise CompileError(line, "this cannot happen in meanwhile, because a file is being read. Do it after the otherwise")

    def nothing_changes(self, nodes, name, seen, line=0, called=False):
        """What happens in meanwhile, also in what it calls, does not change the memory that is being read into, and saves nothing"""
        for node in nodes if isinstance(nodes, list) else [nodes]:
            if not is_dataclass(node):
                if isinstance(node, (list, tuple)):
                    self.nothing_changes(list(node), name, seen, line, called)
                continue
            here = line if called else getattr(node, "line", None) or line
            if isinstance(node, meaning.Save):
                raise CompileError(here, "nothing can be saved in meanwhile, because a file is being read. Save after the otherwise")
            target = node.target.memory if isinstance(node, meaning.SetPlace) else getattr(node, "memory", None) if isinstance(node, CHANGES) else None
            if target == name or target == EVERYTHING and isinstance(node, meaning.Load):
                raise CompileError(here, f"'{self.module.shown[name]}' is being read into, so nothing in meanwhile can change it")
            inner = [node.name] if isinstance(node, meaning.Call) else node.turns if isinstance(node, meaning.Together) else []
            for f in inner:
                if f not in seen and f in self.module.done:
                    seen[f] = True
                    self.nothing_changes(self.module.done[f].body, name, seen, here, True)
            for part in parts_of(node):
                self.nothing_changes(getattr(node, part.name), name, seen, here, called)

    def save(self, node):
        if self.source.returns:
            raise CompileError(node.line, f"'{self.source.name}' returns a value, so it cannot save anything")
        name = self.whole_memory(node.group, node.line)
        if name != EVERYTHING:
            self.can_read(name, node.line)
        return meaning.Save(name, self.file_name(node), self.block(node.otherwise), node.line)

    def whole_memory(self, name, line):
        """A group, one single thing, or everything: all memory of all files, also messages that still wait."""
        full = self.module.find(self.file, name)
        if name == EVERYTHING and full not in self.module.groups:
            if self.file != "main":
                raise CompileError(line, "only main can save or load everything, because it belongs to all files")
            self.result.touches_memory = True
            return name
        if full not in self.module.groups:
            raise CompileError(place_of(name, line), f"'{name}' is not in memory")
        self.module.note_full(name, "memory", full, self.module.groups[full].type)
        self.module.reach(self.file, full, line)
        self.result.touches_memory = True
        return full

    def file_name(self, node):
        pieces = [self.expression(piece) for piece in node.path]
        if pieces[0].type != "text":
            raise CompileError(node.line, "a file name starts with text, like \"levels/\", number, \".txt\"")
        if any(p.type not in ("text", "int") or p.group is not None for p in pieces):
            raise CompileError(node.line, "a file name is made of text and ints")
        return pieces

    def in_order(self, node):
        name, group = self.group_named(node.group, node.line)
        self.can_read(name, node.line)
        before, fixed, resized = dict(self.locals), set(self.fixed), self.result.resizes
        self.new_local(node.item, group.type, node.line, "item")
        self.fixed.add(node.item)
        others = self.along(node, name, group)
        if node.place:
            self.new_local(node.place, "int", node.line, "number")
            self.fixed.add(node.place)
        where = None
        if node.where is not None:
            self.where_item = node.item if node.has_bare_fields else None
            self.said_through, self.said_in_where = said_through(node), said_in_where(node)
            where = self.one(node.where, "bool", node.line)
            self.where_item, self.said_in_where = None, set()
        nearest = self.nearest(node, name, where)
        self.result.resizes = set()
        body = self.block(node.body)
        for full in [name] + [o.memory for o in others]:
            if full in self.result.resizes:
                raise CompileError(node.line, f"'{self.module.shown[full]}' cannot grow or shrink while going through it")
        self.result.resizes |= resized
        self.locals, self.fixed = before, fixed
        return meaning.InOrder(name, node.item, group.type, node.place, where, body, nearest, others)

    def along(self, node, name, group):
        """Lists that go along have to be equally long. If that is only known when it runs, the program looks then."""
        others = []
        for shown, item in node.others:
            other, its = self.group_named(shown, node.line)
            self.can_read(other, node.line)
            if other == name:
                raise CompileError(node.line, f"'{shown}' is there twice")
            is_sure = not (group.is_room or its.is_room)
            if is_sure and its.count != group.count:
                raise CompileError(node.line, f"'{node.group}' has {group.count} items and '{shown}' has {its.count}, "
                                              f"so they cannot go together")
            self.new_local(item, its.type, node.line, "item")
            self.fixed.add(item)
            others.append(meaning.Along(other, item, its.type, is_sure, node.line))
        return others

    def each(self, node):
        """All items at once. Whatever the body does, it can only change the item itself, so nobody gets in the way."""
        self.changes_memory(node.line)
        if self.mine:
            raise CompileError(node.line, "each inside each does not work, because then two would change the same item")
        name, group = self.group_named(node.group, node.line)
        self.must_be_mine(name, node.line)
        if group.type not in self.module.layouts and not node.item:
            raise CompileError(node.line, f"'{node.group}' has no fields, so give an item a name: each {node.group} as it {{ it = ... }}")
        before, fixed, resized = dict(self.locals), set(self.fixed), self.result.resizes
        item = node.item or "me_"
        self.locals[item] = group.type
        if node.item:
            del self.locals[item]
            self.new_local(item, group.type, node.line, "item")
        others = self.along(node, name, group)
        if node.place:
            self.new_local(node.place, "int", node.line, "number")
        asked, place_names = (node.where, list(node.places)) if node.places else (None, [])    # at y, x: in the where they are written out, so an editor hears of them below
        if node.places:
            node = self.many_places(node, group)
        self.fixed = set(self.locals)           # everything from outside is shared by all of them
        self.mine, self.mine_count = item, group.count
        self.said_through = said_through(node)
        self.mine_memory, self.mine_each = name, []
        self.result.resizes = set()
        where = None if node.where is None else self.one(node.where, "bool", node.line)
        body = self.block(node.body)
        for path in find_all(asked, tree.Path) if asked is not None else []:
            if path.parts and path.parts[0] in place_names and self.module.notes is not None:
                what, begin = self.births.get(path.parts[0], ("number", path.parts[0]))
                self.module.note(path.parts[0], what, begin, "int")
        self.result.resizes |= resized
        self.mine = None
        self.locals, self.fixed = before, fixed
        made = meaning.Each(name, item, group.type, node.place, where, body, others)
        self.mine_each.append(made)
        return made

    def many_places(self, node, group):
        """each cells as c at y, x: y and x are worked out from the row, in the where and at the beginning of the body"""
        sizes = getattr(group, "sizes", None) or []
        if len(node.places) != len(sizes):
            raise CompileError(node.line, f"'{node.group}' has {len(sizes) or 1} number{'s' * (len(sizes) > 1)} in a row, so say {len(sizes) or 1} after at" if sizes else
                               f"'{node.group}' has one number in a row, so say one after at. Make it like 20 by 30 to have more")
        made = {}
        for k, place in enumerate(node.places):
            stride = 1
            for size in sizes[k + 1:]:
                stride *= size
            value = tree.Path([node.place], node.line)
            if stride > 1:
                value = tree.Binary("/", value, tree.Number(str(stride), False, node.line), node.line)
            if k > 0:
                value = tree.Call("rest", [value, tree.Number(str(sizes[k]), False, node.line)], node.line)
            made[place] = value
        seen = []
        where = None if node.where is None else instead(node.where, made, seen)
        for word in seen:                       # for an editor: the y in the where is the y after at
            self.module.note(word, "number", word, "int")
        body = [tree.Assign(tree.Path([place], node.line), value, None, node.line) for place, value in made.items()] + list(node.body)
        return tree.Each(node.group, node.item, node.place, where, body, node.line, node.others)

    def spill(self, node):
        """spill 1 into ground.here. Adding whole numbers gives the same in any order, so inside each it can go into other memory too."""
        self.may_change_memory(node.line)
        self.result.changes = True
        target = self.path(node.target)
        if not isinstance(target, meaning.Place) or target.group is not None:
            raise CompileError(node.line, "say where, like: spill 1 into ground.here")
        self.must_be_mine(target.memory, node.line)
        if target.type != "int":
            raise CompileError(node.line, f"only an int can be spilled into, and this is {target.type}. " + (
                "Floats round, so then it would matter who is first" if target.type == "float" else "That has no more or less"))
        if self.mine and target.memory == self.mine_memory:
            raise CompileError(node.line, "inside each, an item can only spill into other memory. In its own, the others would not know what they see")
        value = self.one(node.value, "int", node.line)
        if self.mine:
            self.module.spills.append((self.file, self.mine_each, target.memory, target.fields[:1], node.line))
        return meaning.Spill(target.memory, target.index, target.fields, value, node.line)

    def only_mine(self, line, what):
        if self.mine:
            raise CompileError(line, f"inside each, all items work at once, so {what}")

    def nearest_to(self, node, name, item, where):
        """nearest to here. If memory is near by a kind and the question asks for one, that helps to find it."""
        group = self.module.groups[name]
        field = self.module.place_of(name, node.line)
        place = self.one(node.nearest.place, "vec3", node.line)
        within = None if node.nearest.within is None else self.one(node.nearest.within, "float", node.line)
        for value in (place, within):
            if any(local.name in (item, node.place) for local in find_all(value, meaning.Local)):
                raise CompileError(node.line, f"'nearest to' is about a place that is the same for all, so it cannot use '{item}'")
        kind, waiting = None, [where] if group.near and len(group.near) > 1 else []
        while waiting:
            part = waiting.pop()
            if isinstance(part, meaning.Binary) and part.op == "and":
                waiting += [part.left, part.right]
            elif isinstance(part, meaning.Binary) and part.op == "==":
                for one, other in ((part.left, part.right), (part.right, part.left)):
                    is_kind = isinstance(one, meaning.Inside) and one.fields == [group.near[1]] and \
                        isinstance(one.value, meaning.Local) and one.value.name == item
                    # It is worked out before looking, so only what can never go wrong.
                    if is_kind and (isinstance(other, meaning.Const) or (isinstance(other, meaning.Local) and other.name != node.place) or (
                            isinstance(other, meaning.Inside) and isinstance(other.value, meaning.Local) and other.value.name != item)):
                        kind = other
        return meaning.NearestTo(place, within, field, kind)

    def nearest(self, node, name, where):
        if isinstance(node.nearest, tree.NearestTo):
            return self.nearest_to(node, name, node.item, where)
        return None if node.nearest is None else self.one(node.nearest, "float", node.line)

    def find(self, node):
        name, group = self.group_named(node.group, node.line)
        self.can_read(name, node.line)
        names = self.names(node, name)          # first, so these are never fields of what we look for
        before, fixed = dict(self.locals), set(self.fixed)
        self.new_local(node.item, group.type, node.line, "item")
        self.fixed.add(node.item)
        if node.place:
            self.new_local(node.place, "int", node.line, "number")
            self.fixed.add(node.place)
        where = None
        if node.where is not None:
            outer, self.where_item = self.where_item, node.item if node.has_bare_fields else None
            outer_said, self.said_through, self.said_in_where = self.said_in_where, said_through(node), said_in_where(node)
            where = self.one(node.where, "bool", node.line)
            self.where_item, self.said_in_where = outer, outer_said
        nearest = self.nearest(node, name, where)
        body = self.block(node.body)
        self.locals, self.fixed = before, fixed
        return meaning.Find(name, node.item, group.type, node.place, where, nearest, body, self.block(node.otherwise), names)

    def names(self, node, full):
        """What comes after named: one int for each field of the name."""
        if node.names is None:
            return None
        wanted, shown = self.module.groups[full].names, self.module.shown[full]
        if not wanted:
            raise CompileError(node.line, f"first say what the name of a thing in '{shown}' is, where it is made: "
                                          f"named by number")
        if len(node.names) != len(wanted):
            raise CompileError(node.line, f"a name in '{shown}' is {' and '.join(wanted)}, so that is {len(wanted)}, "
                                          f"not {len(node.names)}")
        return [self.one(n, "int", node.line) for n in node.names]

    def in_pairs(self, node):
        name, group = self.touching_group(node.group, node.line)
        before, fixed, resized = dict(self.locals), set(self.fixed), self.result.resizes
        for item, kind in list(zip(node.items, [group.type] * 2)) + [(p, "int") for p in node.places if p]:
            self.new_local(item, kind, node.line, "item" if item in node.items else "number")
            self.fixed.add(item)
        self.result.resizes = set()
        body = self.block(node.body)
        if name in self.result.resizes:
            raise CompileError(node.line, f"'{node.group}' cannot grow or shrink while going through it")
        if TOUCHING + name in self.result.resizes:
            raise CompileError(node.line, f"this asks again what touches in '{node.group}' while going through the answer")
        self.result.resizes |= resized | {TOUCHING + name}
        self.locals, self.fixed = before, fixed
        return meaning.InPairs(name, node.items, node.places, group.type, body)

    def touching_group(self, name, line):
        """Looking for what touches uses notes that belong to the group, so only its owner can do that."""
        full, _ = self.group_named(name, line)
        return full, self.may_ask_touching(full, line)

    def may_ask_touching(self, full, line):
        name, group = self.module.shown[full], self.module.groups[full]
        if group.box is None:
            raise CompileError(line, f"first say how big things in '{name}' are, where it is made: "
                                     f"touching by position and half")
        self.changes_memory(line)
        self.only_mine(line, "ask what touches in a line of its own, before this")
        if not self.is_mine(full):
            raise CompileError(line, f"only {self.module.owners[full]} can ask what touches in '{name}'")
        return group

    def choose(self, node):
        cases = [(self.one(question, "bool", node.line), self.block(body)) for question, body in node.cases]
        return meaning.Choose(cases, self.block(node.otherwise))

    def changes_memory(self, line):
        self.may_change_memory(line)
        self.result.changes = True

    def may_change_memory(self, line):
        if self.source.returns:
            raise CompileError(line, f"'{self.source.name}' returns a value, so it cannot change memory")
        self.result.touches_memory = True

    def remove(self, node):
        self.changes_memory(node.line)
        self.only_mine(node.line, "it cannot remove anything. Set a field, and remove them after this")
        name, _ = self.group_named(node.group, node.line)
        self.must_be_mine(name, node.line)
        self.resizes(name)
        self.result.shrinks.add(name)
        names = self.names(node, name)
        return meaning.Remove(name, None if node.where is None else self.where(node.where, name, node.line), names)

    def where(self, node, group, line):
        self.where_group = group
        condition = self.expression(node)
        self.where_group = None
        if any(n.group and n.group.startswith(TOUCHING) for n in find_all(condition, (meaning.Place, meaning.Const))):
            raise CompileError(line, "put what you want to know about touching in a field first, then use that after where")
        if condition.type != "bool":
            raise CompileError(line, "'where' needs a yes or no question")
        if condition.group not in (None, group):
            raise CompileError(line, f"this 'where' asks about '{self.module.shown[condition.group]}', "
                                     f"not '{self.module.shown[group]}'")
        return condition

    def set_mine(self, node):
        if node.where is not None or node.names is not None:
            raise CompileError(node.line, "this is about one item, so it needs no 'where' or 'named'")
        first = node.target.parts[0]
        if first in self.locals or self.module.find(self.file, first) in self.module.groups:
            raise CompileError(node.line, f"'{first}' is both a field and a variable, rename one")
        fields, more, kind = self.dig(self.locals[self.mine], node.target.parts, node.line)
        self.note_fields(self.locals[self.mine], node.target.parts)
        value, kept = self.one(node.value, kind, node.line), self.dig(self.locals[self.mine], fields, node.line)[2]
        mine = meaning.Inside(meaning.Local(self.mine, self.locals[self.mine]), fields, kept)
        return meaning.SetMine(self.mine, fields, kept, matrix.change(mine, more, value, node.line))

    def assign(self, node):
        if self.mine and node.target.parts[0] in {f.name for f in self.module.layouts.get(self.locals[self.mine], [])}:
            return self.set_mine(node)
        if self.mine and node.target.parts == [self.mine] and self.locals[self.mine] in BASIC + ("vec3",):       # it has no fields that matter, so it is about all of it
            if node.where is not None or node.names is not None:
                raise CompileError(node.line, "this is about one item, so it needs no 'where' or 'named'")
            self.note_local(node.target.parts[0])
            return meaning.SetMine(self.mine, [], self.locals[self.mine], self.one(node.value, self.locals[self.mine], node.line))
        if self.mine and node.target.parts[0] == self.mine:
            raise CompileError(node.line, f"write {'.'.join(map(str, node.target.parts[1:])) or 'the field'} = ..., without '{self.mine}'")
        lone = len(node.target.parts) == 1 and self.memory_at(node.target.parts)[0] is not None     # out = 1 - p, where memory has out: that is the memory, not a new variable
        if lone and self.source.returns:
            raise CompileError(node.line, f"{self.lone_memory(node)}a function that gives something back cannot change memory. A variable needs another name")
        if lone and self.mine:
            raise CompileError(node.line, f"{self.lone_memory(node)}inside each only the row itself can change. A variable needs another name")
        if self.memory_at(node.target.parts)[0] is not None:
            self.only_mine(node.line, "it can only change its own fields. For something else, send a message")
        if self.memory_at(node.target.parts)[0] is None:
            return self.assign_local(node)
        self.changes_memory(node.line)
        target, more = self.path(node.target), []
        while isinstance(target, meaning.Basic):        # m.i.j is a part of a part of m
            more.insert(0, (target.args[1], target.args[0].type))
            target = target.args[0]
        self.must_be_mine(target.memory, node.line)
        value = self.expression(node.value)
        try:
            value = self.module.fit(value, matrix.INSIDE[more[-1][1]] if more else target.type, node.line)
        except CompileError:
            if not lone or node.target.parts[0].endswith("_gives_"):           # what a function with changes -> gives back, see answers.py
                raise
            raise CompileError(node.line, f"{self.lone_memory(node)}what goes in is another type. A variable needs another name") from None
        self.no_list(value, node.line)
        if value.group is not None and value.group != target.group:
            if target.group is None:
                raise CompileError(node.line, "many values cannot go into one place")
            raise CompileError(node.line, f"'{self.module.shown[target.group]}' and "
                                          f"'{self.module.shown[value.group]}' are different groups")
        where = None
        if node.where is not None:
            if target.group is None:
                raise CompileError(node.line, "'where' needs a whole group on the left")
            where = self.where(node.where, target.group, node.line)
        if node.names is not None and target.group is None:
            raise CompileError(node.line, "'named' needs a whole group on the left")
        return meaning.SetPlace(target, matrix.change(target, more, value, node.line), where, self.names(node, target.memory))

    @staticmethod
    def lone_memory(node):
        return f"this is the memory '{node.target.parts[0]}', and "

    def assign_local(self, node):
        parts = node.target.parts
        is_part = len(parts) > 1 and parts[0] in self.locals
        if len(parts) > 1 and not is_part or node.where is not None or node.names is not None:
            raise CompileError(node.line, f"'{node.target.parts[0]}' is not in memory")
        name = node.target.parts[0]
        if name in self.fixed:
            self.only_mine(node.line, f"'{name}' from outside cannot be changed")
            raise CompileError(node.line, f"'{name}' cannot be changed here, because it is not a variable. " + (
                "To change what is in memory, begin with the name of that memory" if is_part else "A loop or a question gave it"))
        if name in self.locals:
            self.note_local(name)
        if is_part:
            self.note_fields(self.locals[name], parts[1:])
            return self.change_part(node, name, parts[1:])
        value = self.expression(node.value)
        self.no_list(value, node.line)
        if value.type == "text":
            raise CompileError(node.line, "keeping text in a variable is not built yet")
        if value.group is not None:
            raise CompileError(node.line, "keeping many values in a variable needs scratch memory, "
                                          "which is not built yet")
        if value.type is None:
            raise CompileError(node.line, "this function returns nothing")
        is_new = name not in self.locals
        if is_new:
            self.new_local(name, value.type, node.line)
            self.keep(name, value.type, node.line)
        value = self.module.fit(value, self.locals[name], node.line)
        return meaning.SetLocal(name, self.locals[name], value, is_new)

    def change_part(self, node, name, path):
        """spot.y = 3, for a variable"""
        whole = meaning.Local(name, self.locals[name])
        fields, more, kind = self.dig(whole.type, path, node.line)
        kept = self.dig(whole.type, fields, node.line)[2]
        inside = meaning.Inside(whole, fields, kept) if fields else whole
        value = matrix.change(inside, more, self.one(node.value, kind, node.line), node.line)
        return meaning.SetLocal(name, kept, value, False, fields)

    # Expressions

    def one(self, node, wanted, line):
        value = self.module.fit(self.expression(node), wanted, line)
        if value.group is not None:
            raise CompileError(line, "expected one value but this is many")
        return value

    def expression(self, node):
        if isinstance(node, tree.Number):
            return self.module.number(node)
        if isinstance(node, tree.Text):
            return meaning.Text(node.text)
        if isinstance(node, tree.Count) and node.is_touching:
            name, _ = self.touching_group(node.group, node.line)
            self.result.resizes.add(TOUCHING + name)
            return meaning.Sum(meaning.Const("1", "int", TOUCHING + name), "int", name)
        if isinstance(node, tree.Count) and self.locals.get(node.group) == "text":
            self.note_local(node.group)
            return meaning.Basic("letters", [meaning.Local(node.group, "text")], "int", None)
        if isinstance(node, tree.Count):
            name, _ = self.group_named(node.group, node.line)
            self.can_read(name, node.line)
            return meaning.Count(name)
        if isinstance(node, tree.Part):
            return self.part(node)
        if isinstance(node, tree.Path):
            return self.path(node)
        if isinstance(node, tree.Touching):
            return self.touching(node)
        if isinstance(node, tree.Call):
            return self.call(node)
        if isinstance(node, tree.Inside):
            value = self.expression(node.value)
            self.note_fields(value.type, node.parts)
            return self.inside(value, node.parts, node.line)
        if isinstance(node, tree.Sum):
            return self.sum(node)
        if isinstance(node, tree.Unary):
            return self.unary(node)
        return self.binary(node)

    def part(self, node):
        name, group = self.group_named(node.group, node.line)
        self.can_read(name, node.line)
        if group.type != "byte":
            raise CompileError(node.line, "part works on bytes")
        start, length = (self.one(n, "int", node.line) for n in (node.start, node.length))
        return meaning.Part(name, start, length, node.line)

    def sum(self, node):
        value = self.expression(node.value)
        if value.group is None:
            raise CompileError(node.line, "sum needs many values but this is one")
        if value.type not in NUMBERS + matrix.VECTORS or value.type in ("double", "int64"):
            raise CompileError(node.line, f"sum works on int, float, vec3 or vec4, not {value.type}")
        # Adding up what touches an item gives one value for each item.
        is_list = value.group.startswith(TOUCHING)
        return meaning.Sum(value, value.type, value.group[len(TOUCHING):] if is_list else None)

    def touching(self, node):
        value = self.path(node.path)
        if not isinstance(value, meaning.Place) or value.group is None:
            raise CompileError(node.line, "touching needs a whole group, like touching bodies")
        self.may_ask_touching(value.memory, node.line)
        self.result.resizes.add(TOUCHING + value.memory)
        value.group = TOUCHING + value.memory
        return value

    @staticmethod
    def no_list(value, line):
        if value.group and value.group.startswith(TOUCHING):
            raise CompileError(line, "each of them can touch many others, so use sum( ) to make it one value")

    def unary(self, node):
        value = self.expression(node.value)
        allowed = ("bool",) if node.op == "not" else NUMBERS + matrix.VECTORS
        if value.type not in allowed:
            raise CompileError(node.line, f"'{node.op}' does not work on {value.type}")
        if node.op == "-" and isinstance(value, meaning.Const):     # so -1 can be used as a float, like 1
            text = value.text[1:] if value.text.startswith("-") else "-" + value.text
            return meaning.Const(text, value.type)
        return meaning.Unary(node.op, value, value.type, value.group)

    def binary(self, node):
        left, right = self.expression(node.left), self.expression(node.right)
        left, right = self.word_by_word(node, left, right)
        if node.op in BIT_WORDS:
            return self.bits(node, left, right)
        if left.type == "float":
            right = self.as_float(right)
        if right.type == "float":
            left = self.as_float(left)
        if left.type == "double":
            right = self.as_double(right, node.line)
        if right.type == "double":
            left = self.as_double(left, node.line)
        if "int64" in (left.type, right.type):
            left, right = self.as_int64(left), self.as_int64(right)
        if left.type in matrix.VECTORS and node.op in "*/":
            right = self.as_float(right)
        if right.type in matrix.VECTORS and node.op == "*":
            left = self.as_float(left)
        if left.type == "byte":
            right = byte_from(right) or right
        if right.type == "byte":
            left = byte_from(left) or left
        if node.op in ("and", "or") and contains(right, meaning.Sum):
            raise CompileError(node.line, f"put this sum in a variable before using it after '{node.op}'")
        if node.op == "/" and left.type == right.type == "int":
            return self.divided("divided", [left, right], node.line)
        if node.op == "/" and left.type == right.type == "int64":
            return self.divided("int64_divided", [left, right], node.line)
        kind = self.result_type(node.op, left.type, right.type)
        if kind is None and node.op in ARITHMETIC and sorted((left.type, right.type)) in (["float", "int"], ["double", "int"]):
            wide = "double" if "double" in (left.type, right.type) else "float"
            raise CompileError(node.line, f"'{node.op}' does not work on {left.type} and {right.type}: write as_{wide}(n) to make the int a {wide}")
        if kind is None:
            raise CompileError(node.line, f"'{node.op}' does not work on {left.type} and {right.type}")
        return meaning.Binary(node.op, left, right, kind, self.shared_group([left, right], node.line))

    def word_by_word(self, node, left, right):
        """group == "drug": a word column is an int, so the word is asked for its number, table.code("drug"). Never by the order first seen"""
        if node.op not in ("==", "!=") or {left.type, right.type} != {"int", "text"}:
            return left, right
        words = node.right if right.type == "text" else node.left
        if "table" not in self.module.uses_of(self.file) | self.module.uses_of("main"):
            raise CompileError(node.line, "a word column is an int, and its words have numbers in packages/table. With use table, == and a word ask for the number of that word")
        asked = self.expression(tree.Call("table.code", [words], node.line, tree.Path(["table"], node.line)))
        return (left, asked) if right.type == "text" else (right, asked)        # the word last, as in the compiler in plexi

    def bits(self, node, left, right):
        """has, with and without. What comes out of the last two is the kind of the left side, so it fits where that came from."""
        if not {left.type, right.type} <= {"int", "byte"}:
            raise CompileError(node.line, f"'{node.op}' looks at bits, so it wants int or byte, not {left.type} and {right.type}")
        fits = right.type == "byte" or isinstance(right, meaning.Const) and 0 <= int(right.text) <= 255
        if left.type == "byte" and node.op == "with" and not fits:
            raise CompileError(node.line, "a byte has only 8 bits, and what comes after 'with' can have more")
        group = self.shared_group([left, right], node.line)
        both = [meaning.Basic("byte_as_int", [v], "int", v.group) if v.type == "byte" else v for v in (left, right)]
        if node.op == "has":
            return meaning.Basic("has", both, "bool", group)
        made = meaning.Basic(node.op, both, "int", group)
        return meaning.Basic("as_byte", [made], "byte", group) if left.type == "byte" else made

    def wide(self, node, args, group):
        """as_double(x): the same number, with room for twice the digits. From a float that adds nothing, but from then on nothing is lost.
        as_int64(x): a whole number of 64 bits, from an int, or from a float or a double cut toward 0, the nearest there is if it is too big"""
        if node.name == "as_int64":
            if len(args) != 1 or args[0].type not in ("int", "int64", "float", "double"):
                raise CompileError(node.line, "as_int64 wants one int, int64, float or double")
            if args[0].type == "int64":
                return args[0]
            if args[0].type == "int":
                return self.as_int64(args[0]) if isinstance(args[0], meaning.Const) else meaning.Basic("as_int64", args, "int64", group)
            wide = args[0] if args[0].type == "double" else meaning.Basic("as_double", args, "double", group)
            return meaning.Basic("double_as_int64", [wide], "int64", group)
        if len(args) != 1 or args[0].type not in ("int", "float", "int64", "double"):
            raise CompileError(node.line, "as_double wants one int, float, int64 or double")
        if args[0].type == "double":            # itself, so a program may not know which it has: double(one.f) in each field of
            return args[0]
        if args[0].type == "int64":
            return meaning.Basic("int64_as_double", args, "double", group)
        if is_written(args[0]):
            return self.as_double(args[0], node.line)
        return meaning.Basic("as_double", args, "double", group)

    def zero_of_sum(self, node):
        """sums.py starts sum(... for j below n) from zero_of_sum(j, (what), 0): the 0 as the type of what is added up, with j an int (and the j of a
        sum in it). What is added up is not worked out"""
        before, fixed = dict(self.locals), self.fixed
        try:
            for name in node.args[:-2]:
                self.new_local(name.parts[0], "int", node.line, "number")
                self.fixed = self.fixed | {name.parts[0]}
            value = self.expression(node.args[-2])
        finally:
            self.locals, self.fixed = before, fixed
        if value.group is not None:
            raise CompileError(node.line, "a sum with for adds up one number each time, and this is many")
        if value.type not in ("int", "int64", "float", "double"):
            raise CompileError(node.line, "a sum with for adds up int, float or double")
        return self.module.fit(self.module.number(node.args[-1]), value.type, node.line)

    def divided(self, name, args, line):
        """For ints and int64s: divided rounds down, and rest is what is left then."""
        if isinstance(args[1], meaning.Const) and int(args[1].text) == 0:
            raise CompileError(line, "nothing can be divided by 0")
        return meaning.Basic(name, args, "int64" if name.startswith("int64_") else "int", self.shared_group(args, line), line)

    @staticmethod
    def as_double(value, line=0):
        """A number written in the source next to a double is one too, with all its digits, and so is what is worked out from those alone"""
        return written_as_double(value, line) if is_written(value) else value

    @staticmethod
    def as_int64(value):
        """A whole number written in the source next to an int64 is one too"""
        if isinstance(value, meaning.Const) and value.type == "int":
            return meaning.Const(value.text, "int64")
        return value

    @staticmethod
    def as_float(value):
        if isinstance(value, meaning.Const) and value.type == "int":
            return meaning.Const(value.text + ".0", "float")
        return value

    @staticmethod
    def result_type(op, left, right):
        if op in ("and", "or"):
            return "bool" if left == right == "bool" else None
        if op in ("<", "<=", ">", ">=", "==", "!="):
            if left == right == "text":
                return "bool" if op in ("==", "!=") else None
            if left == right == "bool":
                return "bool" if op in ("==", "!=") else None
            return "bool" if left == right and left in NUMBERS + ("byte",) else None
        if op in "+-":
            return left if left == right and left in NUMBERS + matrix.VECTORS else None
        if op == "/":
            return left if left in ("float",) + matrix.VECTORS and right == "float" or left == right == "double" else None
        return left if left == right and left in NUMBERS else matrix.times(left, right)

    def shared_group(self, values, line):
        groups = sorted({v.group for v in values if v.group is not None})
        if len(groups) == 2 and groups[1] == TOUCHING + groups[0] or groups[1:] and groups[0] == TOUCHING + groups[1]:
            return TOUCHING + min(groups, key=len)      # each item, with each that touches it
        if len(groups) > 1:
            groups = [g.removeprefix(TOUCHING) for g in groups]
            raise CompileError(line, f"'{self.module.shown[groups[0]]}' and "
                                     f"'{self.module.shown[groups[1]]}' are different groups")
        return groups[0] if groups else None

    def with_dot(self, node):
        """here.length() is length(here). It is looked for in this file, in the one where that kind of thing was made, in a file
        with its name, and in the packages that this file uses. If the word before the dot is a file, it is about that file."""
        name, first = node.name.rpartition(".")[2], node.before
        is_file = isinstance(first, tree.Path) and len(first.parts) == 1 and first.parts[0] in self.module.programs
        if is_file and first.parts[0] not in self.locals:
            return node
        kind = self.expression(first).type
        places = [self.file, self.module.homes.get(kind), kind, *[package for user in (self.file, "main") for package, _ in self.module.programs[user].uses]]
        for file in places:
            full = self.module.full_name(file, name) if file in self.module.programs else None
            made = [self.module.sources[one] for one in self.module.same_name.get(full, [])]
            if any(one.params and one.params[0].type == kind for one in made):
                word = words_of(node.name)[-1]
                return tree.Call(word if file == self.file else dotted([str(file), word]), [first, *node.args], node.line)
        if is_file:
            return node
        others = [file for file in self.module.programs if file != "main" and self.module.full_name(file, name) in self.module.sources]
        hint = f". There is one in {others[0]}, so write {others[0]}.{name}( )" if others else ""
        raise CompileError(node.line, f"there is no function '{name}' that begins with a {kind}{hint or habits.function_habit(name)}")

    def call(self, node):
        if node.name == "zero_of_sum" and node.before is None and len(node.args) >= 3 and all(isinstance(a, tree.Path) and len(a.parts) == 1 for a in node.args[:-2]):
            return self.zero_of_sum(node)
        if node.before is not None:
            node = self.with_dot(node)
        if self.in_promise and node.name == "before":
            return self.before(node)
        if self.module.find(self.file, node.name) in self.module.doors:
            self.module.note_full(node.name, "outside", self.module.find(self.file, node.name))
            return self.go_outside(node, self.module.find(self.file, node.name))
        if self.module.function_named(self.file, node.name) in self.module.takes_many:
            self.module.note_full(node.name, "function", self.module.function_named(self.file, node.name))
            node = self.with_memory(node)
        for arg in node.args:
            if isinstance(arg, tree.Into):
                raise CompileError(arg.line, f"into goes with memory that a function fills, and '{node.name}' takes no memory there. It would be: def {node.name}(many float table)")
        args = [self.expression(arg) for arg in node.args]
        if len(args) == 1 and isinstance(args[0], meaning.Basic) and (node.name, args[0].name) in WHOLE_DIVISIONS:
            raise CompileError(node.line, whole_division(node.name))
        group = self.shared_group(args, node.line)
        # A layout of another file has this name, and this file has a function with it: the function is meant
        is_function = self.module.homes.get(node.name) not in (None, self.file) and self.module.function_named(self.file, node.name) in self.module.sources
        if node.name in self.module.layouts and not is_function:
            self.module.note_type(node.name)
        if node.name in matrix.LAYOUTS:
            made = matrix.make(node.name, args, group, node.line)
            if made:
                return made
        if node.name in self.module.layouts and not is_function:
            wanted = [f.type for f in self.module.layouts[node.name]]
            return meaning.Make(node.name, self.fit_all(node, args, wanted), group)
        if node.name == "as_int" and len(args) == 1 and args[0].type == "byte":
            return meaning.Basic("byte_as_int", args, "int", group)
        if (node.name, len(args), args[0].type if args else None) in (("as_int", 1, "int"), ("as_float", 1, "float")):
            return args[0]                      # itself, so a program may not know which of the two it has, and an int keeps all its digits
        if node.name == "as_int" and len(args) == 1 and args[0].type == "bool":       # as_int(true) is 1
            return meaning.Basic("bool_as_int", args, "int", group)
        if node.name in WIDE:
            return self.wide(node, args, group)
        if node.name == "as_int" and len(args) == 1 and args[0].type == "int64":       # the nearest int there is
            return meaning.Basic("int64_as_int", args, "int", group)
        if node.name == "rest" and len(args) == 2 and "int64" in (args[0].type, args[1].type):
            return self.divided("int64_rest", self.fit_all(node, [self.as_int64(a) for a in args], ["int64", "int64"]), node.line)
        if node.name in BASICS and args and args[0].type == "double" and node.name in ("as_float", "as_int", "root"):
            name, kind = {"as_float": ("double_as_float", "float"), "as_int": ("double_as_int", "int"), "root": ("double_root", "double")}[node.name]
            return meaning.Basic(name, args, kind, group)
        if node.name in BASICS:
            wanted, kind = BASICS[node.name]
            if node.name == "rest":
                return self.divided("rest", self.fit_all(node, args, wanted), node.line)
            return meaning.Basic(node.name, self.fit_all(node, args, wanted), kind, group)
        written = node.name             # what the editor shows: a bare exp is maths.exp, but it stands where exp is written
        if node.name in MATHS and self.module.function_named(self.file, node.name) not in self.module.sources:
            if "maths" not in self.module.programs or self.file == "maths":
                raise CompileError(node.line, f"{node.name} is in the package maths: write 'use maths' at the top, and {node.name}(x) works as it is")
            node = replace(node, name=dotted(["maths", node.name]))         # the editor still knows where exp was written
        name = self.module.function_named(self.file, node.name)
        if name not in self.module.sources:
            raise CompileError(node.line, f"there is no function called '{node.name}'{habits.function_habit(node.name)}")
        self.module.note_full(written, "function", name)
        name = self.module.which(name, args, node.line)
        self.module.reach(self.file, name, node.line)
        function = self.module.function(name, node.line)
        if function.changes and function.file != self.file != "main" and function.file not in self.module.uses_of(self.file):
            raise CompileError(node.line, f"'{node.name}' changes things in {function.file}, so only main, {function.file} itself, or a file that "
                                          f"says 'use {function.file}' can tell it to do that. Or add a message to an inbox")
        args = self.fit_all(node, args, [p.type for p in function.params])
        self.result.resizes |= function.resizes
        self.module.turns[name] = self.module.turns.get(name, 0) + 1
        if function.announces and function.file != self.file and not name.endswith("_update"):
            if self.file != "main":
                raise CompileError(node.line, f"{function.file} can only announce during its turn, which is update()")
            self.module.early_news.append((function.file, node.line, name))
        self.result.announces |= function.announces
        # A part is a view of memory, so it must never meet code that could change that memory.
        if function.returns is None and any(isinstance(a, meaning.Part) for a in args):
            raise CompileError(node.line, "a part can only go to a function that returns a value")
        if function.touches_memory:
            if group is not None:
                raise CompileError(node.line, f"'{node.name}' uses memory, so it cannot run on many at once. "
                                              f"Use each")
            self.result.touches_memory = True
        if group is not None and function.returns is None:
            raise CompileError(node.line, f"'{node.name}' returns nothing, so it cannot run on many")
        return meaning.Call(name, args, function.returns, group, node.line)

    def with_memory(self, node):
        """mean(orcs.mood) becomes a call of a mean that is made for orcs.mood. fill(into weights) one of a fill that may change weights"""
        name = self.module.function_named(self.file, node.name)
        function, file = self.module.sources[name], self.module.owners[name]
        if len(node.args) != len(function.params):
            raise CompileError(node.line, f"'{node.name}' takes {len(function.params)} values but got {len(node.args)}")
        given, words, others, fills, looks = {}, [], [], set(), set()
        for arg, param in zip(node.args, function.params):
            if not param.is_many:
                others.append(arg)
                continue
            is_into = isinstance(arg, tree.Into)
            arg = arg.value if is_into else arg
            full, fields = self.memory_at(arg.parts) if isinstance(arg, tree.Path) else (None, [])
            group = self.module.groups.get(full)
            if group is None or group.count is None or any(not isinstance(f, str) or f in self.locals for f in fields) or \
                    self.type_of_field(group.type, fields, node.line) != param.type:
                raise CompileError(node.line, f"'{node.name}' wants a whole group of {param.type}, or one field of a group that is {param.type}")
            self.can_read(full, node.line)
            if is_into:             # only who may change it can let another change it, and then this call changes it too
                self.changes_memory(node.line)
                self.must_be_mine(full, node.line)
                fills.add(full)
            else:
                looks.add(full)
            self.note_memory(arg.parts, full, fields)
            self.module.reach(self.file, full, node.line)
            owner = self.module.owners[full]
            short = self.module.short_of(full)
            given[param.name] = (short if owner == file else f"{owner}.{short}", list(fields))
            words.append("_".join([full, *fields, *(["into"] if is_into else [])]))
        made = f"{name}__{'__'.join(words)}"
        if made not in self.module.sources:
            memories = {self.module.short_of(n) for n, o in self.module.owners.items() if o == file and n in self.module.groups}
            layouts, kinds_of = many.shapes(self.module.layouts, self.module.groups, self.module.owners, self.module.short_of, file)
            self.module.sources[made] = many.version(function, given, memories, node.line, {p.name for p, a in zip(function.params, node.args) if p.is_many and isinstance(a, tree.Into)},
                                                     layouts, kinds_of)
            self.module.sources[made].fills, self.module.sources[made].looks = fills, looks - fills
            self.module.same_name[made] = [made]
            self.module.owners[made] = file
            self.module.shown[made] = self.module.shown[name]
            self.module.short[made] = self.module.short_of(name) + made[len(name):]
            self.module.used.add(made)
            if self.module.full_name(file, self.module.short[made]) != made:       # group of chart next to a layout chart_group is chart_group_
                self.module.function_names[file, self.module.short[made]] = made
        short = self.module.short_of(made)
        return replace(node, name=short if file == self.file else f"{file}.{short}", args=others)

    def type_of_field(self, kind, fields, line):
        for field in fields:
            if kind in many.VECTORS and field in many.VECTORS[kind]:
                kind = "float"
                continue
            kind = next((f.type for f in self.module.layouts.get(kind, []) if f.name == field), None)
        return kind

    def go_outside(self, node, name):
        """C can do anything, so nothing we promise holds there. That is why a function with -> can never use it,
        and nothing that runs together. together.py looks after that second part."""
        if self.source.returns or self.is_asking:
            raise CompileError(node.line, f"'{node.name}' is outside, so its answer can be different every time. "
                                          f"Only a function without -> can use it")
        self.only_mine(node.line, "nothing outside can be used")
        self.module.reach(self.file, name, node.line)
        self.result.touches_memory = True
        door, function = self.module.doors[name]
        if len(node.args) != len(function.params):
            raise CompileError(node.line, f"'{node.name}' takes {len(function.params)} values but got {len(node.args)}")
        args = [self.whole_group(arg, p, node) if p.is_many else self.module.fit(self.expression(arg), p.type, node.line)
                for arg, p in zip(node.args, function.params)]
        if any(a.group is not None for a in args):
            raise CompileError(node.line, f"'{node.name}' is outside, so it cannot run on many at once")
        return meaning.Outside(door, args, function.returns, node.line)

    def whole_group(self, arg, param, node):
        """C gets the place where it begins and how many there are. It can look, but it may not keep it."""
        full, rest = self.memory_at(arg.parts) if isinstance(arg, tree.Path) else (None, [])
        group = self.module.groups.get(full)
        if group is None or rest or group.count is None or group.type != param.type:
            raise CompileError(node.line, f"'{node.name}' wants a whole group of {param.type}")
        self.can_read(full, node.line)
        self.note_memory(arg.parts, full, [])
        self.module.reach(self.file, full, node.line)
        if group.packing == "field" and group.type in self.module.layouts:
            raise CompileError(node.line, f"'{self.module.shown[full]}' is packed by field, and C needs whole items after another")
        return meaning.WholeGroup(full)

    def fit_all(self, node, args, wanted):
        if len(args) != len(wanted):
            raise CompileError(node.line, f"'{node.name}' takes {len(wanted)} values but got {len(args)}")
        return [self.module.fit(a, w, node.line) for a, w in zip(args, wanted)]

    # Paths

    def memory_at(self, parts):
        """Return (full name, rest of the path) if this path starts at memory, or (None, parts)."""
        if parts[0] in self.locals:
            return None, parts
        for size in (1, 2):
            name = self.module.find(self.file, ".".join(map(str, parts[:size])))
            if len(parts) >= size and name in self.module.groups:
                return name, parts[size:]
        return None, parts

    def note_memory(self, parts, full, rest):
        """balls.i.middle: what every word of it is"""
        if self.module.notes is None:
            return
        group = self.module.groups[full]
        self.module.note_full(dotted(parts[:len(parts) - len(rest)]), "memory", full, group.type)
        if rest and group.count is not None and rest[0] not in self.fields_of(full):
            if rest[0] in self.locals:
                self.note_local(rest[0])
            elif self.own_number(rest[0]):
                self.module.note(rest[0], "memory", self.own_number(rest[0]), "int")
            rest = rest[1:]                 # a constant is noted when it is looked up
        self.note_fields(group.type, rest)

    def path(self, node):
        for part in node.parts[1:]:
            if isinstance(part, tree.Index):            # living.(i + 1): the row is worked out first
                part.checked = self.expression(part.value)
                if part.checked.type != "int":
                    raise CompileError(part.line, f"this is {part.checked.type}, but an index must be int")
        first = node.parts[0]
        fields = self.fields_of(self.where_group) if self.where_group else {}
        item_here = self.where_item or (None if self.where_group else self.mine)
        if item_here:
            fields = {f.name for f in self.module.layouts.get(self.locals[item_here], [])}
        if first in fields and first in self.locals and item_here and first in self.said_through:
            fields = set()                  # where o.number == number: the field is written as o.number there, so number is the variable
        if first in fields and self.mine and item_here != self.mine and first not in self.locals and first in self.said_in_where and \
                first in {f.name for f in self.module.layouts.get(self.locals.get(self.mine), [])}:
            mine = meaning.Local(self.mine, self.locals[self.mine])     # where p.term == term inside each: p's is written as p.term,
            self.note_fields(mine.type, node.parts)                     # so term alone is the field of the row that each is busy with
            return self.inside(mine, node.parts, node.line)
        if first in fields:
            if first in self.locals or self.module.find(self.file, first) in self.module.groups:
                raise CompileError(node.line, f"'{first}' is both a field and a variable. Give the item a name, and say which one: as it where it.{first} == {first}" if first in self.locals else
                                   f"'{first}' is both a field and a variable, rename one")
            if item_here:
                item = meaning.Local(item_here, self.locals[item_here])
                self.note_fields(item.type, node.parts)
                return self.inside(item, node.parts, node.line)
            self.note_fields(self.module.groups[self.where_group].type, node.parts)
            return self.place(self.where_group, None, node.parts, node.line)
        if first in self.locals:
            local = meaning.Local(first, self.locals[first])
            self.note_local(first)
            self.note_fields(local.type, node.parts[1:])
            if len(node.parts) == 1:
                return local
            return self.inside(local, node.parts[1:], node.line)
        if len(node.parts) == 1 and self.module.own_constant(self.file, first):
            return self.module.constant(self.file, first, node.line)
        if isinstance(self.module.own_constant(self.file, first), meaning.Make):          # sky.z
            known = self.module.constant(self.file, first, node.line)
            self.note_fields(known.type, node.parts[1:])
            return self.inside(known, node.parts[1:], node.line)
        if len(node.parts) > 2 and first in self.module.programs and isinstance(self.module.constants.get(self.module.full_name(first, node.parts[1])), meaning.Make):
            known = self.module.constant(self.file, dotted(node.parts[:2]), node.line)           # screen.sky.z
            self.note_fields(known.type, node.parts[2:])
            return self.inside(known, node.parts[2:], node.line)
        name, rest = self.memory_at(node.parts)
        if name:
            self.can_read(name, node.line)
            self.note_memory(node.parts, name, rest)
            self.module.reach(self.file, name, node.line)
            return self.memory_path(name, rest, node.line)
        known = self.module.constant(self.file, dotted(node.parts), node.line) if len(node.parts) <= 2 else None
        if known:
            return known
        if first in self.module.programs and len(node.parts) > 1:
            raise CompileError(node.line, f"{first} has no memory called '{node.parts[1]}'")
        kind = self.module.layout_meant(self.file, first, node.line) if len(node.parts) == 1 and first not in self.module.stories else None
        if kind:
            self.module.note(first, "layout", str(kind))
            return self.module.zero(kind)              # entity, without anything behind it, is one where everything is 0
        raise CompileError(node.line, f"unknown name '{first}'{habits.name_habit(first)}")

    def own_number(self, name):
        """Is this one single int in memory of this file? Then its full name"""
        full = self.module.find(self.file, name) if isinstance(name, str) else None
        group = self.module.groups.get(full)
        return full if group and group.count is None and group.type == "int" else None

    def memory_path(self, name, rest, line):
        shown = self.module.shown[name]
        group = self.module.groups[name]
        if not group.rows:              # a table is always the same, so who only looks there does not depend on memory
            self.result.touches_memory = True
        if group.count is None:
            return self.place(name, meaning.Const("0", "int"), rest, line)
        if not rest:
            return self.place(name, None, rest, line)
        head = rest[0]
        if getattr(group, "sizes", None) and not (isinstance(head, tree.Index) and head.is_long):
            return self.place(name, self.rows_of(name, group.sizes, rest, line), rest[len(group.sizes):], line)
        if isinstance(head, tree.Index):
            return self.place(name, head.checked, rest[1:], line)
        if isinstance(head, int):
            if head >= group.count:
                raise CompileError(line, f"'{shown}' has {group.count} items, so the last one is "
                                         f"{group.count - 1}, not {head}")
            return self.place(name, meaning.Const(str(head), "int"), rest[1:], line)
        is_field = head in self.fields_of(name)
        if is_field and head in self.locals:
            raise CompileError(line, f"'{head}' is both a field and a variable, rename one")
        if is_field:
            return self.place(name, None, rest, line)
        if head in self.locals:
            if self.locals[head] != "int":
                raise CompileError(line, f"'{head}' is {self.locals[head]}, but an index must be int")
            return self.place(name, meaning.Local(head, "int"), rest[1:], line)
        number = self.own_number(head)
        if number:                      # weapons.holds, where holds is one int in memory of this file
            self.result.touches_memory = True
            return self.place(name, meaning.Place(number, meaning.Const("0", "int"), [], "int", None, line), rest[1:], line)
        known = self.module.constant(self.file, head, line)         # states.stand.picture, where stand is a constant or the name of a row
        if known and known.type == "int":
            if int(known.text) < 0:
                raise CompileError(line, f"'{head}' is {known.text}, and the first item is 0")
            return self.memory_path(name, [int(known.text), *rest[1:]], line)
        raise CompileError(line, f"'{shown}' has no field called '{head}', and there is no such variable")

    def rows_of(self, name, sizes, rest, line):
        """cells.i.j in cells = 20 by 30 cell is row i * 30 + j. Each one is a number, a variable, a constant or ( maths )"""
        shown = self.module.shown[name]
        if len(rest) < len(sizes) or any(part in self.fields_of(name) for part in rest[:len(sizes)] if isinstance(part, str)):
            raise CompileError(line, f"'{shown}' is {' by '.join(map(str, sizes))}, so it needs {len(sizes)} numbers: "
                                     f"{shown}.{'.'.join('ijklmn'[:len(sizes)])}")
        row = None
        for position, (part, size) in enumerate(zip(rest, sizes)):
            if isinstance(part, tree.Index):
                one = part.checked
            elif isinstance(part, int):
                one = meaning.Const(str(part), "int")
            elif part in self.locals:
                if self.locals[part] != "int":
                    raise CompileError(line, f"'{part}' is {self.locals[part]}, but an index must be int")
                one = meaning.Local(part, "int")
            elif self.own_number(part):
                self.result.touches_memory = True
                one = meaning.Place(self.own_number(part), meaning.Const("0", "int"), [], "int", None, line)
            else:
                one = self.module.constant(self.file, part, line)
                if not one or one.type != "int":
                    raise CompileError(line, f"'{shown}' has no field called '{part}', and there is no such variable")
            if isinstance(one, meaning.Const) and not 0 <= int(one.text) < size:
                raise CompileError(line, f"'{shown}' is {' by '.join(map(str, sizes))}, so here the last one is {size - 1}, not {one.text}")
            if not isinstance(one, meaning.Const):          # each number is checked by itself: in 3 by 4, g.0.4 is not g.1.0
                kind = shown + "".join("." + "ijklmn"[k] for k in range(position))
                one = meaning.Basic("within:" + kind, [one, meaning.Const(str(size), "int")], "int", one.group, line)
            row = one if row is None else meaning.Binary("+", meaning.Binary("*", row, meaning.Const(str(size), "int"), "int", None), one, "int", None)
        return row

    def place(self, name, index, fields, line):
        start = self.module.groups[name].type
        fields, more, _ = self.dig(start, fields, line)
        place = meaning.Place(name, index, fields, self.dig(start, fields, line)[2], name if index is None else None, line)
        return matrix.look(place, more, line)

    def inside(self, value, path, line):
        fields, more, _ = self.dig(value.type, path, line)
        if fields:
            value = meaning.Inside(value, fields, self.dig(value.type, fields, line)[2])
        return matrix.look(value, more, line)

    def fields_of(self, group):
        return {f.name for f in self.module.layouts.get(self.module.groups[group].type, [])}

    def dig(self, kind, path, line):
        return matrix.dig(self.module.layouts, self.locals, kind, path, line)


def instead(node, made, seen=None):
    """The same tree, with these names as what they stand for: y becomes (row / 30), and cells.y.x becomes cells.(row / 30).(...). The names it took away go in seen"""
    seen = [] if seen is None else seen
    if isinstance(node, tree.Path):
        if len(node.parts) == 1 and node.parts[0] in made:
            seen.append(node.parts[0])
            return made[node.parts[0]]
        rest = []
        for p in node.parts[1:]:
            if isinstance(p, str) and p in made:
                seen.append(p)
                rest.append(tree.Index(made[p], node.line))
            else:
                rest.append(instead(p, made, seen))
        return tree.Path([node.parts[0], *rest], node.line)
    if isinstance(node, tree.Index):
        return tree.Index(instead(node.value, made, seen), node.line)
    if isinstance(node, list):
        return [instead(n, made, seen) for n in node]
    if is_dataclass(node):
        return replace(node, **{f.name: instead(getattr(node, f.name), made, seen) for f in parts_of(node)})
    return node


def said_through(node):
    """number, if it says it.number somewhere in this find, each or in order"""
    item = getattr(node, "item", None)
    return {p.parts[1] for p in find_all([node.where, node.body], tree.Path) if item and len(p.parts) > 1 and p.parts[0] == item}


def said_in_where(node):
    """term, if the where itself says it.term: then a bare term in it is not of it"""
    item = getattr(node, "item", None)
    return {p.parts[1] for p in find_all([node.where], tree.Path) if item and len(p.parts) > 1 and p.parts[0] == item}


def check(programs, notes=None, errors=None):
    return Checker(programs, notes, errors).run()
