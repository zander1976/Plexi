"""vec3, vec4 and mat4: what they are made of, and what a number after a dot means there.

A mat4 is four columns, and each has a name: right, up, back and place. So m.place is a vec3, and m.place.x is the same number
as m.3.0. The fourth number of a column is only for a lens. It is called m.3.3, or m.place_w.
"""
from . import meaning, tree
from .errors import CompileError

COLUMNS = ("right", "up", "back", "place")
VEC3 = [tree.Field("float", axis, 0) for axis in "xyz"]
VEC4 = [tree.Field("float", axis, 0) for axis in "xyzw"]
MAT4 = [tree.Field(kind, name + more, 0) for name in COLUMNS for kind, more in (("vec3", ""), ("float", "_w"))]
LAYOUTS = {"vec3": VEC3, "vec4": VEC4, "mat4": MAT4}
VECTORS = ("vec3", "vec4")
SIZES = {"vec3": 3, "vec4": 4, "mat4": 4}
INSIDE = {"vec3": "float", "vec4": "float", "mat4": "vec4"}
PARTS = {f"{kind}_{what}" for kind in SIZES for what in ("part", "with")}      # these can be asked for a part that is not there


def dig(layouts, variables, kind, path, line):
    """Follow a path into something of this kind. Returns (fields, more, the kind it ends at).

    Fields are names, as far as those go. After that `more` has (index, the kind it is an index in) for what is left."""
    fields, more, path = [], [], list(path)
    while path:
        part = path.pop(0)
        names = {f.name: f.type for f in layouts.get(kind, [])}
        if part in names:
            if more:            # m.i.x
                more.append((meaning.Const(str(list(names).index(part)), "int"), kind))
            else:
                fields.append(part)
            kind = names[part]
            continue
        if isinstance(part, tree.Index):
            raise CompileError(line, "maths in ( ) is only for a row of memory, like things.(i + 1)")
        if kind not in SIZES or isinstance(part, str) and part not in variables:
            raise CompileError(line, f"{kind} has no field called '{part}'")
        if isinstance(part, str) and variables[part] != "int":
            raise CompileError(line, f"'{part}' is {variables[part]}, but an index must be int")
        if isinstance(part, int) and part >= SIZES[kind]:
            raise CompileError(line, f"a {kind} has no part {part}, the last one is {SIZES[kind] - 1}")
        if kind == "mat4" and path and path[0] in tuple("xyzw") and variables.get(path[0]) == "int":
            raise CompileError(line, f"'{path[0]}' is both a field and a variable, rename one")
        if isinstance(part, int) and not more:
            if kind in VECTORS:
                path.insert(0, "xyzw"[part])
                continue
            row = "xyzw".index(path[0]) if path and path[0] in tuple("xyzw") else path[0] if path else None
            if isinstance(row, int) and row < 4:                    # m.3.0 is m.place.x
                path[:1] = [COLUMNS[part], "xyz"[row]] if row < 3 else [COLUMNS[part] + "_w"]
                continue
        index = meaning.Const(str(part), "int") if isinstance(part, int) else meaning.Local(part, "int")
        more.append((index, kind))
        kind = INSIDE[kind]
    return fields, more, kind


def look(value, more, line):
    """The part of this value where `more` leads."""
    for index, kind in more:
        value = meaning.Basic(f"{kind}_part", [value, index], INSIDE[kind], value.group, line)
    return value


def change(value, more, new, line):
    """This value, with something else where `more` leads."""
    if not more:
        return new
    index, kind = more[0]
    inside = change(look(value, more[:1], line), more[1:], new, line)
    return meaning.Basic(f"{kind}_with", [value, index, inside], kind, value.group, line)


def times(left, right):
    """What * gives, or None."""
    if left == "mat4" and right in LAYOUTS:
        return right
    for one, other in ((left, right), (right, left)):
        if one in VECTORS and other == "float":
            return one
    return None


def make(name, args, group, line):
    """vec4(v, 1), vec3(v4), and mat4 from its columns. None if it is made in the ordinary way."""
    kinds = [a.type for a in args]
    if name == "vec3" and kinds == ["vec4"]:
        return meaning.Basic("vec3_of", args, "vec3", group, line)
    if name == "vec4" and len(kinds) == 2 and kinds[0] == "vec3":
        number = args[1]
        if isinstance(number, meaning.Const) and number.type == "int":
            number = meaning.Const(number.text + ".0", "float")
        if number.type == "float":
            return meaning.Basic("vec4_of", [args[0], number], "vec4", group, line)
    if name != "mat4":
        return None
    if kinds == ["vec3"] * 4:
        last = [meaning.Const(text, "float") for text in ("0.0", "0.0", "0.0", "1.0")]
        return meaning.Make("mat4", [part for pair in zip(args, last) for part in pair], group)
    if kinds == ["vec4"] * 4:
        return meaning.Basic("mat4_of", args, "mat4", group, line)
    raise CompileError(line, "a mat4 is made of four columns: right, up, back and place. All vec3, or all vec4")
