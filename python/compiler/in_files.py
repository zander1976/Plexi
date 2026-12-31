"""Step 2a: how things look in a file. Tree in, tree out, and behind this there is nothing special: only ordinary functions.

    file layout cut { int plane, short front, short back, skip 12, ushort first, ushort walls }

    here = read cut from bytes at 100                       here = read cut number 7 from bytes at 100
    in order cut from bytes at 100 for size as it { }       add it as cut to out

A file layout is a layout too, so what was read is a value like all others. For each one this writes a function that puts it together from
bytes, and one that takes it apart. The lowest byte goes first, and there are no gaps that nobody wrote down. Bytes come from outside, so
what does not fit stops the program and says so: also when all other checks are off.
"""
from . import tree
from .checker import find_all
from .errors import CompileError
from .lexer import lex, words_of
from .parser import parse

SIZES = {"byte": 1, "short": 2, "ushort": 2, "int": 4, "int64": 8, "float": 4, "vec3": 12}
MEANS = {"byte": "int", "short": "int", "ushort": "int", "int": "int", "int64": "int64", "float": "float", "vec3": "vec3"}        # what it is once it was read


def size_of(shape):
    return sum(SIZES[part.type] * part.count for part in shape.parts)


def check(shape):
    for part in shape.parts:
        if part.type not in SIZES:
            raise CompileError(part.line, f"in a file there can be {', '.join(SIZES)}, and not '{part.type}'")
        if part.value is None:
            continue
        if isinstance(part.value, tree.Text) and (part.type != "byte" or part.count != len(part.value.text.encode())):
            raise CompileError(part.line, f'"{part.value.text}" is {len(part.value.text.encode())} byte')
        if isinstance(part.value, tree.Number) and (part.count != 1 or part.type == "vec3" or part.value.is_float != (part.type == "float")):
            raise CompileError(part.line, f"this value is not one {part.type}")


def together(kind, at):
    """The words that make a value of the bytes from `at` on"""
    whole = lambda n: " + ".join(f"as_int(all.at{at + k})" if k == 0 else f"shifted(as_int(all.at{at + k}), {8 * k})" for k in range(n))
    if kind == "byte":
        return f"as_int(all.at{at})"
    if kind == "short":
        return f"rest({whole(2)} + 32768, 65536) - 32768"
    if kind == "vec3":
        return f"vec3({', '.join(together('float', at + k) for k in (0, 4, 8))})"
    if kind == "int64":                         # two ushorts and an int, so nothing goes around on the way
        return f"as_int64({together('ushort', at)}) + as_int64({together('ushort', at + 2)}) * 65536 + as_int64({together('int', at + 4)}) * 4294967296"
    return {"ushort": whole(2), "int": whole(4), "float": f"from_bits({whole(4)})"}[kind]


def reader(shape, is_plain):
    """def read_cut_(many byte all, int at) -> cut"""
    size, used, values, tests, at = size_of(shape), set(), [], [], 0
    for part in shape.parts:
        if part.count != 1:                     # more of them stay where they are, and this says where that is
            value = f"at + {at}"
            if isinstance(part.value, tree.Text):
                tests.append((f'part(all, it.{part.name}, {part.count}) != "{part.value.text}"', f"{shape.name}: {part.name} should be {part.value.text}"))
        else:
            value = together(part.type, at)
            used |= set(range(at, at + SIZES[part.type]))
            if part.value is not None:
                wanted = str(part.value.text.encode()[0]) if isinstance(part.value, tree.Text) else part.value.text
                tests.append((f"it.{part.name} != {wanted}", f"{shape.name}: {part.name} should be {part.value.text}"))
        if part.name:
            values.append(value)
        at += SIZES[part.type] * part.count
    made = values[0] if is_plain else f"{shape.name}({', '.join(values)})"
    return "\n".join([
        f"def made(many byte all, int at) -> {MEANS[shape.name] if is_plain else shape.name} {{",
        f'when at < 0 or at > count(all) - {size} {{ stop "there is no whole {shape.name} here: the bytes end before it does" }}',
        *[f"at{k} = at + {k}" for k in sorted(used)], f"it = {made}",
        *[f'when {question} {{ stop "{words}" }}' for question, words in tests], "return it", "}", ""])


def writer(shape, group, is_plain):
    """def write_cut_out_(cut it): behind each other in the room `out` of this file"""
    lines = []

    def put(kind, value):
        if kind == "byte":
            lines.append(f"add as_byte({value}) to {group}")
        elif kind == "vec3":
            for axis in "xyz":
                put("float", f"{value}.{axis}")
        elif kind == "int64":                   # divided rounds down, so the rest is from 0 to 255, also below 0
            for k in range(8):
                lines.append(f"add as_byte(as_int(rest({value} / {256 ** k}, 256))) to {group}")
        else:
            for k in range(SIZES[kind]):
                whole = f"as_bits({value})" if kind == "float" else value
                lines.append(f"add as_byte(both_bits(shifted({whole}, {-8 * k}), 255)) to {group}")
    for part in shape.parts:
        value = "it" if is_plain else f"it.{part.name}"
        if not part.name:
            lines.append(f"count k below {part.count} {{ add as_byte(0) to {group} }}")
        elif isinstance(part.value, tree.Text) and part.count > 1:
            lines.append(f'add "{part.value.text}" to {group}')
        elif part.count != 1:
            raise CompileError(part.line, f"'{part.name}' is a row of {part.count}, and a {shape.name} only knows where that is. So add those bytes yourself")
        elif part.value is not None:
            put(part.type, str(part.value.text.encode()[0]) if isinstance(part.value, tree.Text) else part.value.text)
        else:
            low, high = {"byte": (0, 255), "short": (-32768, 32767), "ushort": (0, 65535)}.get(part.type, (None, None))
            if low is not None:
                lines.append(f'when {value} < {low} or {value} > {high} {{ stop "{shape.name}: {part.name or "it"} does not fit in {SIZES[part.type]} byte" }}')
            put(part.type, value)
    return "\n".join([f"def made({MEANS[shape.name] if is_plain else shape.name} it) {{", *lines, "}", ""])


def function(text, name, line):
    made = parse(lex(text)).functions[0]
    for node in find_all(made, object):
        if hasattr(node, "line"):
            node.line = line
    made.name = name
    return made


def spell_out(programs):
    shapes, homes = {}, {}
    for file, program in programs.items():
        for shape in program.shapes:
            try:
                check(shape)
            except CompileError as error:
                error.file = file
                raise
            shapes[shape.name], homes[shape.name] = shape, file
            program.layouts.append(tree.Layout(shape.name, [tree.Field(MEANS[p.type] if p.count == 1 else "int", p.name, p.line) for p in shape.parts if p.name],
                                               shape.line))
    plain = {kind: tree.FileLayout(kind, [tree.FilePart(kind, "it", 1, None, 0)], 0) for kind in SIZES}

    def shape_of(name, line):
        if name not in shapes and name not in plain:
            raise CompileError(line, f"there is no file layout with the name '{name}'")
        return shapes.get(name) or plain[name]

    for file, program in programs.items():
        have = {f.name for f in program.functions}

        def reads(name, line):
            """What this file calls the function that reads one"""
            shape, home = shape_of(name, line), homes.get(name, file)
            called = f"read_{name}_"
            if not any(f.name == called for f in programs[home].functions):
                programs[home].functions.append(function(reader(shape, name in plain), called, shape.line or line))
            return called if home == file else f"{home}.{called}"
        try:
            for node in find_all([program.functions, program.stories, program.listeners, program.meetings], (tree.Read, tree.AddAs, tree.RowsIn)):
                shape = shape_of(node.kind, node.line)
                size = size_of(shape)
                if isinstance(node, tree.RowsIn):
                    if f"rows_{size}_" not in have:
                        have.add(f"rows_{size}_")
                        program.functions.append(function(f"""def made(int long) -> int {{
                            when long < 0 or rest(long, {size}) != 0 {{ stop "this is not a whole number of {node.kind}: one is {size} byte" }}
                            return long / {size} }}\n""", f"rows_{size}_", node.line))
                    node.become = tree.Call(f"rows_{size}_", [node.long], node.line)
                elif isinstance(node, tree.Read):
                    at = node.at
                    if node.number is not None:
                        at = tree.Binary("+", at, tree.Binary("*", node.number, tree.Number(str(size), False, node.line), node.line), node.line)
                    node.become = tree.Call(reads(node.kind, node.line), [tree.Path(words_of(node.group), node.line), at], node.line)
                else:
                    name = f"write_{node.kind}_{node.group}_"
                    if "." in node.group:
                        raise CompileError(node.line, "that room belongs to another file, so only that file can add to it")
                    if name not in have:
                        have.add(name)
                        program.functions.append(function(writer(shape, node.group, node.kind in plain), name, shape.line or node.line))
                    node.become = tree.Run(tree.Call(name, [node.value], node.line), node.line)
        except CompileError as error:
            error.file = file
            raise
        for part in ("functions", "stories", "listeners", "meetings"):
            setattr(program, part, replaced(getattr(program, part)))
    return programs


def replaced(value):
    """The same tree, with what became something else in its place"""
    if isinstance(value, list):
        return [part for one in value for part in (replaced(one.statements) if isinstance(one, tree.Several) else [replaced(one)])]
    if isinstance(value, tuple):
        return tuple(replaced(one) for one in value)
    if hasattr(value, "become"):
        return replaced(value.become)
    if hasattr(value, "__dataclass_fields__"):
        for part in value.__dataclass_fields__:
            setattr(value, part, replaced(getattr(value, part)))
    return value
