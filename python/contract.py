"""What is between the files of a game? For people, and for an LLM that wants to know a game without reading all of it.

    ./plexi contract examples/village            the contract of every file, as it really is
    ./plexi contract examples/village orcs       only the one of orcs

This is what the source does now, also if a file has no contract. Put it in the file and the compiler keeps it true: others can
then only use what it shows, and it can only do what it says.
"""
import sys
from pathlib import Path

from compiler import CompileError, read_files, understand
from compiler.errors import ITS_OWN

WORDS = ("shows", "told", "announces", "uses")


def signature(module, file, name):
    """How others see it: a function with what goes in and out, or memory with how many there are."""
    full = name if file == "main" else f"{file}_{name}"
    found = [f for f in module.functions if f.file == file and f.name.partition("__")[0] == full] or \
        [f for block in module.outside.values() for f in block.values() if f.name == name and full not in module.groups]
    if found:
        many = lambda p: "many " * getattr(p, "is_many", False)
        return [f"def {name}({', '.join(f'{many(p)}{p.type} {p.name}' for p in f.params)})" + (f" -> {f.returns}" if f.returns else "")
                for f in found]
    group = module.groups[full]
    fields = f" {{ {', '.join(f'{f.type} {f.name}' for f in module.layouts[group.type])} }}" if group.type in module.layouts else ""
    return [f"{name} = {'room for ' * group.is_room}{f'{group.count} ' if group.count else ''}{group.type}{fields}"]


def written(module, file):
    module = getattr(module, "as_written", module)          # with bits there is a second one, with 32 of them in an int
    real = module.contracts[file]
    lines = [f"// {file}.plexi", "contract {", *[f"    {word} {', '.join(real[word])}" for word in WORDS if real[word]], "}"]
    lines += [f"//     {line}" for name in real["shows"] for line in signature(module, file, name)]
    lines += [f"//     {word} {name}({', '.join(f'{f.type} {f.name}' for f in module.layouts[name])})"
              for word in ("told", "announces") for name in real[word]]
    return "\n".join(lines).replace(ITS_OWN, ".")


def main():
    path = Path(sys.argv[1])
    try:
        module = understand(read_files(path))
    except CompileError as error:
        print(f"{path}, {error}")
        return 1
    wanted = sys.argv[2:] or list(module.contracts)
    for file in wanted:
        if file not in module.contracts:
            print(f"there is no {file}.plexi in {path}")
            return 1
    print("\n\n".join(written(module, file) for file in wanted))
    return 0


if __name__ == "__main__":
    sys.exit(main())
