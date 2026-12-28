"""Step 2b: what every game needs, so nobody has to write it. Tree in, tree out.

If main has no update(float dt), this makes one. It takes steps that are all equally long, and in each step every file that
has an update() gets its turn, all together. What main can add, if it wants:

    def listen() { }    before the steps of a frame: what does the player do?
    def stepped() { }   after each step
    def draw() { }      after the steps: show it

A start() that nobody calls is called at the start, main's own as the last one. A file whose update() is called
somewhere is left alone, so main can always do all of this by itself.
"""
from . import tree
from .checker import find_all
from .lexer import lex
from .parser import parse

STEP = "constant step = 0.0166667"      # seconds, 60 in one


ORDER = [lambda turns: turns]       # the tests put another one here, because the order may not matter


def called(programs):
    return {call.name for program in programs.values() for call in find_all([program.functions, program.stories, program.listeners, program.meetings], tree.Call)}


def named(program, name):
    return next((f for f in program.functions if f.name == name and not f.params and not f.returns), None)


def add_clock(programs):
    main = programs["main"]
    known = called(programs)
    others = [name for name in sorted(programs) if name != "main"]
    turns = [name for name in others if named(programs[name], "update") and f"{name}.update" not in known]
    turns = ORDER[0](turns)
    has_hooks = any(named(main, hook) for hook in ("listen", "stepped", "draw"))
    if any(f.name == "update" for f in main.functions) or not (turns or has_hooks) or any(name.endswith(".update") for name in known):
        return programs
    lines = []
    if not any(c.name == "step" for program in programs.values() for c in program.constants):
        lines.append(STEP)
    if not any(g.name == "ticks" for g in main.groups):
        lines.append("memory { ticks = int }")
    call = lambda hook: f"{hook}()" if named(main, hook) else ""
    together = ["together {", *[f"{name}.update()" for name in turns], "}"] * bool(turns)
    lines += ["memory { time_left = float }",
              "def one_step() {", "ticks = ticks + 1", *together, call("stepped"), "}",
              "def live(float dt) {", "time_left = time_left + dt",
              "repeat until time_left < step {", "one_step()", "time_left = time_left - step", "}", "}",
              "def update(float dt) {", call("listen"), "live(dt)", call("draw"), "}"]
    starts = [name for name in others if named(programs[name], "start") and f"{name}.start" not in known]
    if not any(f.name == "start" for f in main.functions):
        lines.append("def start() { }")
    made = parse(lex("\n".join(lines) + "\n"))
    for node in find_all(made, object):         # nobody wrote these lines, so they are not a line of main
        if hasattr(node, "line"):
            node.line = 0
    main.constants += made.constants
    main.groups += made.groups
    main.functions += made.functions
    start = named(main, "start")
    if start:
        start.body[:0] = [tree.Run(tree.Call(f"{name}.start", [], start.line), start.line) for name in starts]
    return programs
