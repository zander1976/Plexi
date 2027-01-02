"""Print where every byte goes."""


def goes_outside(module):
    """Groups that C looks at as a whole. Those must stay packed by item."""
    from . import meaning
    from .checker import find_all
    return {n.memory for n in find_all(module.functions, meaning.WholeGroup)}


def size_of(kind, layouts):
    if kind in layouts:
        return sum(size_of(f.type, layouts) for f in layouts[kind])
    return {"int": 4, "float": 4, "bool": 4, "byte": 1, "double": 8, "int64": 8}[kind]


# To find things quickly there are notes next to a group. How big those are is known before the program runs, so they are
# memory like all other memory. Each piece begins at a new line of the cache, see carve_ in emit_c.py.

def pieces(*bytes_):
    return sum((size + 63) // 64 * 64 for size in bytes_)


def notes_for_names(room):
    buckets = 8
    while buckets < room:
        buckets *= 2
    return pieces(buckets * 4, buckets * 4, room * 4)


def notes_for_near(room):
    return pieces((max(room, 256) + 1) * 4, room * 3 * 4)


def notes_for_touching(room, each):
    return pieces(room * 4, (room * 4 + 11) * 4, (room // 128 + 1) * 16, *[room * 4] * 3, room * each, *[(room + 4) * 4] * 7)


def notes(module):
    """{group: bytes}, only for what the program asks."""
    from .emit_c import Emitter
    asked, out = Emitter(module, "x"), {}
    for name, group in module.groups.items():
        room = group.count or 1
        size = (notes_for_names(room) if name in asked.named else 0) + (notes_for_near(room) if name in asked.near else 0) + (
            notes_for_touching(room, size_of(group.type, module.layouts)) if name in asked.searched else 0)
        if size:
            out[name] = size
    return out


def who_goes(module):
    """For memory on gpu: ([(file, line)] that the GPU can do, [(file, line, why)] that it cannot)"""
    from .emit_c import Emitter
    emitter = Emitter(module, "x")
    emitter.source()
    return list(dict.fromkeys(emitter.gpu.goes)), list(dict.fromkeys(emitter.gpu.stays))        # together makes some functions twice


def trips_begin(module):
    """Where a new trip to the GPU begins: {(file, line)}. What can go and is not in here goes along with the one before."""
    from .emit_c import Emitter
    emitter = Emitter(module, "x")
    emitter.source()
    return emitter.gpu.begins


def report(module):
    from .errors import ITS_OWN
    from . import meaning
    from .checker import find_all
    out = []
    copied = []
    ahead = {n.memory for n in find_all(module.functions, meaning.Ahead)}
    for name, group in module.groups.items():
        if name in module.hidden:
            if name.endswith("_past_"):
                copied.append(module.shown[name])
            continue
        count, each = group.count or 1, size_of(group.type, module.layouts)
        out.append(f"{module.shown[name]}: {'inbox for ' if group.is_inbox else 'room for ' if group.is_room else ''}{count:,} {group.type.replace(ITS_OWN, ".")}, {each} bytes each, {count * each:,} bytes, "
                   f"packed by {group.packing}{', on gpu' * group.on_gpu}"
                   f"{f', twice: load ... meanwhile reads into the other half, so {2 * count * each:,} bytes' * (name in ahead)}")
        start = 0
        for item in module.layouts.get(group.type, []):
            size = size_of(item.type, module.layouts)
            if group.packing == "field":
                where = f"starts at {start * count:>9,}, next one {size} bytes later"
            else:
                where = f"starts at {start:>9,}, next one {each} bytes later"
            out.append(f"  {item.name:<12} {size:>3} bytes  {where}")
            start += size
    if copied:
        out.append(f"copied at the start of every together: {', '.join(copied)}")
    if any(group.on_gpu for group in module.groups.values()):
        goes, stays = who_goes(module)
        out += [f"may go to the GPU: {', '.join(f'{file}.plexi line {line}' for file, line in goes) or 'nothing'}"]
        out += [f"stays on the cores: {file}.plexi line {line}, because it {why}" for file, line, why in stays]
    sizes = {name: (group.count or 1) * size_of(group.type, module.layouts) for name, group in module.groups.items()}
    copies, extra = sum(size for name, size in sizes.items() if name in module.hidden), sum(notes(module).values())
    out.append(f"all together: {sum(sizes.values()) - copies:,} bytes for what is above, {copies:,} for copies and messages that are on their way, "
               f"and {extra:,} to find things quickly. That is all there when the program starts")
    return "\n".join(out)
