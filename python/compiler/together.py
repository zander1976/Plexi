"""Step 3b: meaning in, meaning out. Makes it safe for files to have their turn at the same time.

In `together { ... }` a file changes its own memory, and sees all others as they were when it began.
So for each function that runs in there, this makes a copy that reads other memory:

    as "turn"   its own memory as it is now, other files as they were
    as "past"   everything as it was. For a function with -> that another file asks

Only memory that one file reads while its owner changes it needs an "as it was" copy.
Messages to other files are kept apart by sender, and delivered at the end in a fixed order.
After this step nothing is special any more: emit_c only sees ordinary memory and functions.
"""
from copy import deepcopy
from dataclasses import fields as parts_of
from dataclasses import is_dataclass, replace

from . import meaning
from .checker import find_all
from .errors import CompileError

READS = (meaning.Place, meaning.Count, meaning.Part, meaning.InOrder, meaning.InPairs, meaning.Find, meaning.Along)
WRITES = (meaning.Remove, meaning.Clear, meaning.DropLast, meaning.Spill, meaning.Reset, meaning.Add, meaning.AddText, meaning.Load, meaning.Landed, meaning.Each)


def every_node(value):
    if isinstance(value, (list, tuple)):
        for v in value:
            yield from every_node(v)
    elif is_dataclass(value):
        yield value
        for part in parts_of(value):
            yield from every_node(getattr(value, part.name))


class Arranger:
    def __init__(self, module):
        self.module = module
        self.functions = {f.name: f for f in module.functions}
        self.needed = {}                # (function, mode) -> meaning.Function, in the order found
        self.read, self.written = set(), set()
        self.sent = set()               # (mailbox, sender)

    def is_mailbox(self, name):
        return self.module.groups[name].is_inbox and name.endswith("_")

    def mode_of(self, caller, mode, called):
        """How a function called from this one must run. None if it never looks at memory."""
        function = self.functions[called]
        if not function.touches_memory:
            return None
        return "turn" if mode == "turn" and function.file == caller.file else "past"

    # First find out what happens at the same time

    def visit(self, name, mode, turn=None):
        """turn: the file whose turn it is. It changes its own memory, and nobody else's"""
        if (name, mode) in self.needed:
            return
        function = self.functions[name]
        turn = turn or function.file
        self.needed[name, mode] = function
        for node in every_node(function):
            if isinstance(node, meaning.Call):
                inner = self.mode_of(function, mode, node.name)
                if inner:
                    self.visit(node.name, inner, turn)
            elif function.file != turn and isinstance(node, (*WRITES, meaning.SetPlace)) and not (isinstance(node, meaning.Add) and self.is_mailbox(node.memory)):
                raise self.error(function, getattr(node, "line", function.line), f"while files run together, {turn} changes only its own memory, and "
                                 f"'{function.name if function.file == 'main' else self.module.shown.get(function.name, function.name)}' of {function.file} changes memory. Do it before or after the together")
            elif isinstance(node, meaning.Add) and self.module.owners[node.memory] != function.file:
                if not self.is_mailbox(node.memory):
                    raise self.error(function, node.line, f"'{self.module.shown[node.memory]}' cannot be added to while "
                                                          f"files run together. Use tell, or do this after the together")
                self.sent.add((node.memory, function.file))
            elif isinstance(node, meaning.Outside):
                raise self.error(function, node.line, "nothing outside can be used while files run together. Remember here "
                                                      "what has to happen, and let main ask for it after the together")
            elif isinstance(node, meaning.Save):
                raise self.error(function, node.line, "nothing can be saved while files run together, because another "
                                                      "one could be loading it. Let main do this after the together")
            elif isinstance(node, WRITES):
                self.written.add(node.memory)
            elif isinstance(node, meaning.SetPlace):
                self.written.add(node.target.memory)
            elif isinstance(node, READS) and (mode == "past" or self.module.owners[node.memory] != function.file):
                self.read.add(node.memory)

    @staticmethod
    def error(function, line, message):
        error = CompileError(line, message)
        error.file = function.file
        return error

    # Then make the copies

    def add_group(self, name, original, words):
        self.module.groups[name] = replace(self.module.groups[original], start=None)
        self.module.starts[name] = None
        self.module.owners[name] = self.module.owners[original]
        self.module.shown[name] = words
        self.module.varies.add(name)
        self.module.hidden.add(name)

    def copy(self, function, mode):
        made = deepcopy(function)
        made.name = f"{function.name}_{mode}_"
        self.module.hidden.add(made.name)
        for node in every_node(made):
            if isinstance(node, meaning.Call):
                inner = self.mode_of(function, mode, node.name)
                if inner:
                    node.name = f"{node.name}_{inner}_"
            if isinstance(node, meaning.Add) and (node.memory, function.file) in self.sent:
                node.memory = self.outbox(node.memory, function.file)
                continue
            for part in ("memory", "group"):
                name = getattr(node, part, None)
                if name in self.copied and (mode == "past" or self.module.owners[name] != function.file):
                    setattr(node, part, f"{name}_past_")
        return made

    @staticmethod
    def outbox(mailbox, sender):
        return f"{mailbox}from_{sender}_"

    def run(self):
        blocks = list(find_all(self.module.functions, meaning.Together))
        for block in blocks:
            for name in block.turns:
                self.visit(name, "turn")
        self.copied = sorted(self.read & self.written)
        for name in self.copied:
            self.add_group(f"{name}_past_", name, self.module.shown[name])
        for mailbox, sender in sorted(self.sent):
            self.add_group(self.outbox(mailbox, sender), mailbox, f"{self.module.shown[mailbox]} from {sender}")
        self.module.functions += [self.copy(function, mode) for (_, mode), function in self.needed.items()]
        for block in blocks:
            block.turns = [f"{name}_turn_" for name in block.turns]
            block.copies = [(f"{name}_past_", name) for name in self.copied]
            block.mail = [(self.outbox(*sent), sent[0]) for sent in sorted(self.sent)]
        return self.module


def arrange(module):
    return Arranger(module).run()
