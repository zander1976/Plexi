"""Make an editor understand plexi.

  ./plexi editor zed          makes a folder that Zed can install, and says how

Zed gets the colors out of git, from the commit that is there now. So this also works for what is not on GitHub yet.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
GRAMMAR = "editors/tree-sitter-plexi"


def git(*words):
    return subprocess.run(["git", "-C", str(HERE), *words], capture_output=True, text=True)


def zed(to):
    if git("rev-parse", "HEAD").returncode or git("status", "--porcelain", "--", GRAMMAR).stdout.strip():
        print(f"{GRAMMAR} has changes that are not in git, and Zed takes it from there. Commit those first")
        return 1
    commit = git("log", "-1", "--format=%H").stdout.strip()
    if to.exists():
        for old in ("extension.toml", "Cargo.toml", "src", "languages", "LICENSE"):         # what Zed built there can stay
            shutil.rmtree(to / old) if (to / old).is_dir() else (to / old).unlink(missing_ok=True)
    shutil.copytree(HERE / "editors/zed", to, dirs_exist_ok=True, ignore=shutil.ignore_patterns("target", "grammars", "*.wasm"))
    about = to / "extension.toml"
    text = about.read_text()
    first, grammar = text.split("[grammars.plexi]")
    grammar = re.sub(r'repository = ".*"', f'repository = "{HERE.as_uri()}"', grammar, count=1)
    about.write_text(first + "[grammars.plexi]" + re.sub(r'rev = ".*"', f'rev = "{commit}"', grammar, count=1))
    source = to / "src/plexi.rs"
    source.write_text(source.read_text().replace('MADE_BY: &str = ""', f'MADE_BY: &str = "{HERE / "plexi"}"'))
    print(f"""Made {to}

In Zed: cmd-shift-p, then "zed: install dev extension", and choose that folder. Zed builds it itself, and needs Rust (rustup) for that.
The first time it downloads what it needs, so that takes a while.""")
    return 0


def main():
    if sys.argv[1:] == ["zed"]:
        return zed(HERE / "build/plexi-for-zed")
    print(__doc__, end="")
    return 1


if __name__ == "__main__":
    sys.exit(main())
