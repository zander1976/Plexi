"""Make an editor understand plexi.

  ./plexi editor zed          makes a folder that Zed can install, and says how
  ./plexi editor colors       writes the colors for VS Code, Vim and bat again, from the words that the compiler knows

Zed gets the colors out of git, from the commit that is there now. So this also works for what is not on GitHub yet.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import words
from compiler.checker import TYPES
from compiler.lexer import ALWAYS, KEYWORDS

HERE = Path(__file__).resolve().parent.parent
GRAMMAR = "editors/tree-sitter-plexi"


def git(*said):
    return subprocess.run(["git", "-C", str(HERE), *said], capture_output=True, text=True)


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


def all_words():
    """Three lists: what is a word of the language, what is a type, and what is a value"""
    types = TYPES | {"short", "ushort"}
    values = set(words.KINDS) - types
    return sorted((KEYWORDS | set(words.WORDS) | {"by", "of", "on", "for", "from"}) - types - values - {"d", "d2"}), sorted(types), sorted(values)     # d is a slope only with a name behind it


def colors():
    """{file: what is in it}. These only look at one line. Nearly every word can also be a name: behind a dot, or in front of a dot or a =, it is one."""
    known, types, values = ("|".join(some) for some in all_words())
    hard = "|".join(sorted(ALWAYS))
    rules = [("comment.line.double-slash.plexi", r"//.*$"), ("string.quoted.double.plexi", r'"[^"]*"'),
             ("variable.other.member.plexi", r"(?<=[A-Za-z0-9_]\.)[A-Za-z]\w*(?!\w|\s*\()"),
             ("constant.numeric.plexi", r"(?<!\w)[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+|[fpnumkMGT](?!\w))?"),
             ("entity.name.function.plexi", r"(?<=\bdef )\s*[A-Za-z]\w*|(?<=\bstory )\s*[A-Za-z]\w*(?=\s*\()"),
             ("entity.name.type.plexi", r"(?<=\blayout )\s*[A-Za-z]\w*"),
             ("constant.language.plexi", rf"(?<![\w.])({values})\b"),
             ("storage.type.plexi", rf"(?<![\w.])({types})\b(?!\s*(=(?!=)|\.))"),
             ("keyword.control.plexi", rf"(?<![\w.])({hard})\b|(?<![\w.])({known})\b(?!\s*(=(?!=)|\.))"),
             ("entity.name.function.plexi", r"\b[A-Za-z]\w*(?=\()"),
             ("keyword.operator.plexi", r"->|[<>=!]=|[-+*/<>=]")]
    made = "made by ./plexi editor colors"
    about = {"name": "plexi", "displayName": "Plexi", "description": "Colors for Plexi, a small language for games", "version": "0.1.0", "publisher": "zander1976",
             "license": "GPL-2.0-or-later", "repository": {"type": "git", "url": "https://github.com/zander1976/Plexi"}, "engines": {"vscode": "^1.60.0"},
             "categories": ["Programming Languages"], "contributes": {
                 "languages": [{"id": "plexi", "aliases": ["Plexi"], "extensions": [".plexi"], "configuration": "./language-configuration.json"}],
                 "grammars": [{"language": "plexi", "scopeName": "source.plexi", "path": "./plexi.tmLanguage.json"}]}}
    typing = {"comments": {"lineComment": "//"}, "brackets": [["{", "}"], ["(", ")"]],
              "autoClosingPairs": [{"open": a, "close": b, "notIn": ["string", "comment"]} for a, b in ("{}", "()", '""')]}
    grammar = {"comment": made, "name": "Plexi", "scopeName": "source.plexi", "patterns": [{"name": name, "match": match} for name, match in rules]}
    as_json = lambda what: json.dumps(what, indent=2) + "\n"
    quoted = lambda match: "'" + match.replace("'", "''") + "'"
    vim_words = lambda group, some: f"syn keyword {group} {' '.join(some)}\n"
    known, types, values = all_words()
    vim = f"""\" Colors for Plexi, {made}
if exists("b:current_syntax") | finish | endif
{vim_words("plexiWord", known)}{vim_words("plexiType", types)}{vim_words("plexiValue", values)}syn match plexiNumber /\\<\\d\\+\\(\\.\\d\\+\\)\\?\\([eE][+-]\\?\\d\\+\\|[fpnumkMGT]\\>\\)\\?/
syn match plexiCall /\\<\\h\\w*\\ze(/
syn match plexiMember /\\.\\@1<=\\h\\w*/
syn match plexiName /\\(\\<def \\)\\@4<=\\h\\w*/
syn region plexiText start=/"/ end=/"/ oneline
syn match plexiComment "//.*$"
hi def link plexiWord Statement
hi def link plexiType Type
hi def link plexiValue Boolean
hi def link plexiNumber Number
hi def link plexiCall Function
hi def link plexiName Function
hi def link plexiText String
hi def link plexiComment Comment
setlocal commentstring=//\\ %s
let b:current_syntax = "plexi"
"""
    return {"editors/vscode/package.json": as_json(about), "editors/vscode/language-configuration.json": as_json(typing), "editors/vscode/plexi.tmLanguage.json": as_json(grammar),
            "editors/bat/Plexi.sublime-syntax": f"%YAML 1.2\n---\n# {made}\nname: Plexi\nfile_extensions: [plexi]\nscope: source.plexi\ncontexts:\n  main:\n" +
            "".join(f"    - match: {quoted(match)}\n      scope: {name}\n" for name, match in rules),
            "editors/vim/syntax/plexi.vim": vim, "editors/vim/ftdetect/plexi.vim": "au BufRead,BufNewFile *.plexi setfiletype plexi\n"}


def main():
    if sys.argv[1:] == ["colors"]:
        for name, text in colors().items():
            (HERE / name).parent.mkdir(parents=True, exist_ok=True)
            (HERE / name).write_text(text)
            print(name)
        return 0
    if sys.argv[1:] == ["zed"]:
        return zed(HERE / "build/plexi-for-zed")
    print(__doc__, end="")
    return 1


if __name__ == "__main__":
    sys.exit(main())
