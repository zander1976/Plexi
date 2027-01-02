"""Step 3c: meaning in, meaning out. A name that means something in C, or that the C writer uses, gets an underscore behind it.

So nobody who writes plexi has to know what is special in C. No name in the source ends in an underscore, so these are free.
"""
from dataclasses import fields as parts_of
from dataclasses import is_dataclass

C_WORDS = set("""auto break case char const continue default do double else enum extern for goto if inline int float bool long register
restrict return short signed sizeof static struct switch typedef union unsigned void volatile while asm typeof true false text main
exit abort memcpy memmove memset memcmp fprintf snprintf printf stderr stdin stdout errno assert unix linux size_t offsetof
""".split())
ONE = ("name", "item", "place")
MANY = ("items", "places")


def give_c_names(module):
    from . import meaning
    fields_taken = C_WORDS
    taken = C_WORDS | set(module.layouts) | {name + more for name in module.groups for more in ("_items_", "_filled_", "_big_")}
    named = (meaning.Local, meaning.SetLocal, meaning.InOrder, meaning.Along, meaning.InPairs, meaning.Find, meaning.Each, meaning.SetMine,
             meaning.CountUp)
    local = lambda name: name + "_" if isinstance(name, str) and name in taken else name
    field = lambda name: name + "_" if name in fields_taken else name
    seen = set()

    def visit(value):
        if isinstance(value, (list, tuple)):
            for one in value:
                visit(one)
            return
        if not is_dataclass(value) or id(value) in seen:
            return
        seen.add(id(value))
        for part in parts_of(value):
            visit(getattr(value, part.name))
        if isinstance(value, named):
            for part in ONE:
                if hasattr(value, part):
                    setattr(value, part, local(getattr(value, part)))
            for part in MANY:
                if hasattr(value, part):
                    setattr(value, part, [local(name) for name in getattr(value, part)])
        if isinstance(getattr(value, "fields", None), list):
            value.fields = [field(name) for name in value.fields]

    for layout in module.layouts.values():
        for one in layout:
            one.name = field(one.name)
    for group in module.groups.values():
        for part in ("box", "names", "near"):
            if getattr(group, part):
                setattr(group, part, [field(name) for name in getattr(group, part)])
    for function in module.functions:
        for param in function.params:
            param.name = local(param.name)
        visit(function.before)
        visit(function.promises)
        visit(function.body)
    return module
