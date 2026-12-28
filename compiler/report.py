"""Print where every byte goes."""


def goes_outside(module):
    """Groups that C looks at as a whole. Those must stay packed by item."""
    from . import meaning
    from .checker import find_all
    return {n.memory for n in find_all(module.functions, meaning.WholeGroup)}


def size_of(kind, layouts):
    if kind in layouts:
        return sum(size_of(f.type, layouts) for f in layouts[kind])
    return {"int": 4, "float": 4, "bool": 4, "byte": 1}[kind]


def report(module):
    out = []
    copied = []
    for name, group in module.groups.items():
        if name in module.hidden:
            if name.endswith("_past_"):
                copied.append(module.shown[name])
            continue
        count, each = group.count or 1, size_of(group.type, module.layouts)
        out.append(f"{module.shown[name]}: {'inbox for ' if group.is_inbox else 'room for ' if group.is_room else ''}{count:,} {group.type}, {each} bytes each, {count * each:,} bytes, "
                   f"packed by {group.packing}")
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
    return "\n".join(out)
