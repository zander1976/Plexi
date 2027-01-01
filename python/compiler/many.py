"""A function that takes a whole group:   def mean(many float all) -> float { ... }

It can be called with memory, or with one field of it: mean(prices), mean(orcs.mood). For each kind of memory this makes a version of the
function that knows where that memory is and how it is packed. So nothing is copied, there is no pointer, and in what comes after this there
is nothing special: the name of the parameter has become the name of memory.
"""
from copy import deepcopy
from dataclasses import fields as parts_of
from dataclasses import is_dataclass, replace

from . import tree
from .errors import CompileError
from .lexer import in_place_of
from .matrix import LAYOUTS

VECTORS = {"vec3": "xyz", "vec4": "xyzw"}


def every(value):
    if isinstance(value, (list, tuple)):
        for v in value:
            yield from every(v)
    elif is_dataclass(value):
        yield value
        for part in parts_of(value):
            yield from every(getattr(value, part.name))


def names_given(function):
    """All names that this function gives to something."""
    found = {p.name for p in function.params}
    for node in every(function.body):
        if isinstance(node, tree.Assign) and isinstance(node.target, tree.Path) and len(node.target.parts) == 1:
            found.add(node.target.parts[0])
        for part in ("item", "place", "name"):
            name = getattr(node, part, None)
            if isinstance(name, str) and isinstance(node, (tree.InOrder, tree.Find, tree.Each, tree.CountUp)):
                found.add(name)
        if isinstance(node, tree.InPairs):
            found |= {n for n in (*node.items, *node.places) if n}
        for _, item in getattr(node, "others", ()):
            found.add(item)
    return found


def fields_set_in_each(function, fields):
    """each table as me { is = 0 }: there `is` is a field of the item, and no new variable. The item and the place of an `each` are its own too, and keep their names"""
    found = set()
    for node in every(function.body):
        if isinstance(node, tree.Each):
            found |= {n for n in (node.item, node.place) if isinstance(n, str)}
            found |= {inner.target.parts[0] for inner in every(node.body)
                      if isinstance(inner, tree.Assign) and isinstance(inner.target, tree.Path) and len(inner.target.parts) == 1}
    return found


def shapes(layouts, groups, owners, short_of, file):
    """({kind: its fields}, {memory as this file calls it: its kind}), for version"""
    known = {kind: {str(f.name) for f in fields} for kind, fields in (*layouts.items(), *LAYOUTS.items())}
    return known, {(short_of(n) if owners[n] == file else f"{owners[n]}.{short_of(n)}"): group.type for n, group in groups.items() if n in owners}


def version(function, given, memories, line, fills=(), layouts=None, kinds_of=None):
    """A copy of this function. given: {parameter: (memory as this file calls it, [fields])}. memories: what this file calls its own memory.
    fills: the parameters that the call gave with into, so the copy may change them. layouts: {kind: its fields}, and kinds_of: {memory as
    this file calls it: its kind}. A name after a dot that is a field there stays a field: in spots.0.long the long is not the parameter
    long, which this copy calls long_v"""
    made = deepcopy(replace(function, params=[p for p in function.params if p.name not in given]))
    kinds = {p.name: p.type for p in function.params}
    layouts, kinds_of = layouts or {}, kinds_of or {}
    mine = names_given(function) - memories - set(given) - fields_set_in_each(function, set())
    new = {name: f"{name}_v" for name in mine}            # or a variable i would be in the way of a field i
    every_field = set().union(*layouts.values())

    def after(kind, part):
        """A part after a dot, in something of this kind (None: not known here): a field stays, a variable has its new name"""
        if not isinstance(part, str) or part not in new or part in (every_field if kind is None else layouts.get(kind, ())):
            return part
        return in_place_of(part, new[part])
    made.params = [replace(p, name=in_place_of(p.name, new[p.name])) for p in made.params]
    for node in every([made.body, made.promises]):
        items = []                                      # what is called an item, but is only one field of it here
        for part in ("group",):
            name = getattr(node, part, None)
            if name in given:
                if isinstance(node, tree.Part) and given[name][1]:
                    raise CompileError(line, f"'{function.name}' looks at '{name}' with part, and that needs bytes that are behind each other")
                items = [node.item] if hasattr(node, "item") else getattr(node, "items", [])
                setattr(node, part, given[name][0])
                if given[name][1]:
                    node.has_bare_fields = False
                    for path in every([getattr(node, p, None) for p in ("where", "nearest", "body")]):
                        if isinstance(path, tree.Path) and path.parts[0] in items:
                            path.parts[1:1] = given[name][1]
        if getattr(node, "others", None):
            for at, (name, item) in enumerate(node.others):
                if name in given:
                    for path in every(node.body):
                        if isinstance(path, tree.Path) and path.parts[0] == item:
                            path.parts[1:1] = given[name][1]
                    node.others[at] = (given[name][0], item)
    for node in every([made.body, made.promises]):
        if isinstance(node, tree.Count) and node.group in new:       # of a text
            node.group = in_place_of(node.group, new[node.group])
        if isinstance(node, tree.Assign) and node.target.parts[0] in given and node.target.parts[0] not in fills:
            raise CompileError(node.line, f"'{node.target.parts[0]}' belongs to somebody else, so '{function.name}' can only look at it. "
                                          f"If it may change it, the call says so: {function.name}(into ...)")
        if isinstance(node, tree.Path):
            first, rest = node.parts[0], node.parts[1:]
            if first in given:
                memory, path = given[first]
                is_whole = not rest or isinstance(rest[0], str) and rest[0] in VECTORS.get(kinds[first], "") and rest[0] not in new
                rest = [in_place_of(p, new.get(p, p)) for p in rest[:1]] + rest[1:]     # all.i.i: the row i, and its field i
                if not is_whole and (isinstance(rest[0], (int, tree.Index)) or rest[0] in new.values()):      # xs.i is a row of the long row
                    rest[0] = tree.Index(rest[0].value if isinstance(rest[0], tree.Index) else tree.Path([rest[0]], node.line) if isinstance(rest[0], str) else
                                         tree.Number(str(rest[0]), False, node.line), node.line, is_long=True)
                node.parts = [*memory.split("."), *(path + rest if is_whole else rest[:1] + path + rest[1:])]
            elif first in new:
                node.parts = [in_place_of(first, new[first]), *[after(None, p) for p in rest]]
            else:
                kind, parts = kinds_of.get(first), [first]
                for p in rest:                  # cells.i.j: both are rows of cells. other.cells.i: cells is memory of other
                    parts.append(after(kind, p))
                    is_row = kind is not None and p not in layouts.get(kind, ())
                    kind = kind if is_row else kinds_of.get(".".join(map(str, parts)))
                node.parts = parts
        for part in ("item", "place", "name"):
            name = getattr(node, part, None)
            if isinstance(name, str) and name in new and isinstance(node, (tree.InOrder, tree.Find, tree.Each, tree.CountUp)):
                setattr(node, part, in_place_of(name, new[name]))
        if isinstance(node, tree.InPairs):
            node.items, node.places = [in_place_of(n, new.get(n, n)) for n in node.items], [in_place_of(n, new.get(n, n)) for n in node.places]
        if getattr(node, "others", None):
            node.others = [(name, in_place_of(item, new.get(item, item))) for name, item in node.others]
    return made
