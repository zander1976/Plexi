# Plexi in your editor

What you get: mistakes while you type (all of them, not only the first), "did you mean", what every name is when you point at it, go to where it is made, everywhere
it is used, give it another name in all files at once, what can come next, what kind of thing a variable is, and lines that begin where they should.

It all comes from `./plexi server`. That is a *language server*: it speaks the same language with every editor. It asks the real compiler, so your editor can
never think something else than what is built.

## Zed

    ./plexi editor zed

Then in Zed: cmd-shift-p, `zed: install dev extension`, and choose the folder that it made (`build/plexi-for-zed`). Zed builds the last part itself and needs Rust from
[rustup](https://rustup.rs) for that. For the most exact colors, and the kind of each variable behind its name, put this in your settings:

    "languages": { "Plexi": { "semantic_tokens": "combined", "inlay_hints": { "enabled": true } } }

Zed also tidies a file when you save it. If you do not want that, add `"format_on_save": "off"` there.

## Others

Any editor that can use a language server can start `/where/it/is/plexi server`. These two are written from what those editors say about themselves. Nobody tried them yet.

Neovim (0.11 or later), in `init.lua`:

    vim.filetype.add({ extension = { plexi = "plexi" } })
    vim.lsp.config("plexi", { cmd = { "/where/it/is/plexi", "server" }, filetypes = { "plexi" }, root_markers = { "main.plexi" } })
    vim.lsp.enable("plexi")

Helix, in `languages.toml`:

    [language-server.plexi]
    command = "/where/it/is/plexi"
    args = ["server"]

    [[language]]
    name = "plexi"
    scope = "source.plexi"
    file-types = ["plexi"]
    comment-token = "//"
    language-servers = ["plexi"]

## Only colors

These look at one line and know no names, but they need nothing else. They are made from the words that the compiler knows: `./plexi editor colors` writes them again.

| Where | How |
|---|---|
| Vim | `mkdir -p ~/.vim/syntax ~/.vim/ftdetect`, then copy `editors/vim/syntax/plexi.vim` and `editors/vim/ftdetect/plexi.vim` there |
| `bat` | `mkdir -p "$(bat --config-dir)/syntaxes"`, copy `editors/bat/Plexi.sublime-syntax` there, then `bat cache --build` |
| VS Code | copy the folder `editors/vscode` to `~/.vscode/extensions/plexi` and start it again. Nobody tried this one yet |
| GitHub | does not know Plexi, so `.gitattributes` asks for the colors of GLSL, which looks a lot like it |

VS Code can not talk to `./plexi server` yet. That needs a bigger extension.

## How it is made

| File | What it does |
|---|---|
| `python/compiler/lexer.py` | Every name knows where it was written. Everywhere else it is only text, so the rest of the compiler did not change |
| `python/compiler/checker.py` | When it finds out what a name is, it writes that down, if somebody asked |
| `python/names.py` | Looks at a whole program, also when it is half written: a line that cannot be read is left out, and then it looks again |
| `python/server.py` | Talks to the editor |
| `python/words.py` | What each word of plexi means, in a sentence |
| `editors/tree-sitter-plexi` | Only the shape, for colors. After a change: `tree-sitter generate --js-runtime native` in that folder |
| `editors/zed` | Tells Zed how to start it |

`./plexi test server` talks to it the way an editor does, and looks if every name in all our own files is known.
