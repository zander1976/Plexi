"""Everything about a game that changes how fast it is, but never what happens in it: GAME/chosen.toml.
evolve.py writes that file, and play.py uses it. Without it, everything is as the source says."""
import tomllib
from dataclasses import dataclass, field

from compiler import CompileError, find_package, read_files
from compiler.report import goes_outside

SWITCHES = {"search": "PLEXI_SEARCH", "names": "PLEXI_NAMES", "near": "PLEXI_NEAR", "threads": "PLEXI_THREADS", "gpu": "PLEXI_GPU"}


@dataclass
class Choices:
    ways: dict = field(default_factory=dict)        # package -> which way, "simple" is the package itself
    packing: dict = field(default_factory=dict)     # memory -> "item" or "field"
    switches: dict = field(default_factory=dict)    # search, names, threads -> 0 or 1. Not there means plexi picks
    optimize: str = ""                              # what the C compiler is told

    @classmethod
    def read(cls, home):
        file = home / "chosen.toml"
        if not file.exists():
            return cls()
        try:
            found = tomllib.loads(file.read_text())
        except tomllib.TOMLDecodeError as error:
            raise CompileError(1, f"chosen.toml: {error}") from None
        known = {part: found.get(part, "" if part == "optimize" else {}) for part in ("ways", "packing", "switches", "optimize")}
        if set(found) - set(known) or set(known["switches"]) - set(SWITCHES) or known["optimize"] not in ("", "-O2", "-O3") or \
                set(known["packing"].values()) - {"item", "field"} or set(known["switches"].values()) - {0, 1}:
            raise CompileError(1, "chosen.toml has something in it that nobody understands. evolve.py can make a new one")
        return cls(**known)

    def write(self, home, words):
        lines = [f"# {line}" for line in words]
        if self.optimize:
            lines.append(f'optimize = "{self.optimize}"')
        for part in ("ways", "packing", "switches"):
            chosen = getattr(self, part)
            if chosen:
                lines += ["", f"[{part}]", *[f'"{name}" = {value if isinstance(value, int) else chr(34) + value + chr(34)}'
                                             for name, value in sorted(chosen.items())]]
        (home / "chosen.toml").write_text("\n".join(lines) + "\n")

    def files(self, path):
        """The text of the game, with the chosen way for each package."""
        files = read_files(path)
        for package, way in self.ways.items():
            if way == "simple" or package not in files:
                continue
            folder = find_package(package, path if path.is_dir() else path.parent)
            file = folder / "ways" / f"{way}.plexi" if folder and way.isidentifier() else None
            if not file or not file.exists():
                raise CompileError(1, f"chosen.toml wants the way '{way}' of {package}, and that is not there")
            if not may_be_swapped(folder):
                raise CompileError(1, f"{package} does not say same_answer = true, so another way could change the game")
            files[package] = file.read_text()
        return files

    def change(self, module):
        """Pack memory another way. Names that are gone from the game do not matter any more."""
        fixed = goes_outside(module)
        for name, shown in module.shown.items():
            if shown in self.packing and name not in fixed and name in module.groups and not name.endswith("_"):
                for one in (name, f"{name}_past_"):
                    if one in module.groups:
                        module.groups[one].packing = self.packing[shown]

    def flags(self):
        return [f"-D{SWITCHES[name]}={value}" for name, value in self.switches.items()] + [self.optimize] * bool(self.optimize)


def may_be_swapped(folder):
    file = folder / "package.toml"
    return file.exists() and tomllib.loads(file.read_text()).get("same_answer") is True
