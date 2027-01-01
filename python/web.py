"""Make one web page of a game. It has everything in it, so it works from a link, from a mail, or from your own disk.

    ./plexi web examples/jam             build/web/jam.html
    ./plexi web examples/jam serve       also show it to phones and cars in the same network, until you stop it

Needs a linker for WebAssembly: brew install lld. Saved games stay in the browser. It runs on one core.
"""
import base64
import http.server
import json
import shutil
import socket
import subprocess
import sys
from functools import partial
from pathlib import Path

from choices import Choices
from compiler import CompileError, understand
from compiler.report import size_of
from play import HERE, has_own_window, home, what_is_outside, write_c

WEB = HERE / "host/web"
BUILT = HERE / "build/web"
FLAGS = ["--target=wasm32-unknown-unknown", "-nostdlib", "-ffreestanding", "-fno-math-errno", "-mbulk-memory", "-O3", "-ffp-contract=off", "-w", "-DPLEXI_THREADS=0",
         "-isystem", str(WEB / "include")]
LEFT_OUT = {".plexi", ".py", ".toml", ".md"}


def linker():
    found = shutil.which("wasm-ld") or shutil.which("/opt/homebrew/opt/lld/bin/wasm-ld")
    if not found:
        raise CompileError(1, "a web page needs wasm-ld, and that is not here. brew install lld")
    return found


def files_of(path):
    """{name: bytes} of what the game can load."""
    if not path.is_dir():
        return {}
    found = {}
    for file in sorted(path.rglob("*")):
        inside = file.relative_to(path)
        if file.is_file() and file.suffix not in LEFT_OUT and inside.parts[0] not in ("saved", "packages") and \
                not any(p.startswith(".") for p in inside.parts):
            found[inside.as_posix()] = file.read_bytes()
    return found


def build(path, is_silent=False, extra=()):
    """Returns (the wasm, {C name: [kinds]} that the page has to have, the module)."""
    chosen, linked = Choices.read(home(path)), linker()
    source = chosen.files(path)
    module = understand(source)
    folder = BUILT / path.stem
    shutil.rmtree(folder, ignore_errors=True)
    # The silent version is only C, so it comes along in the wasm. Otherwise the page does what is outside.
    parts = write_c(source, path.stem, folder, change=chosen.change, at=home(path), is_silent=True)
    c_files = [p for p in parts.game if p.endswith(".c")] + [str(WEB / "web.c")] + (parts.host[1:] if is_silent else [])
    flags = [p for p in parts.game if p.startswith(("-D", "-I", "-std", "-f"))] + parts.host_flags[:3]      # -iquote FOLDER and -I host (game.h)
    objects = []
    for number, file in enumerate(c_files):
        objects.append(str(folder / f"{number}.o"))
        subprocess.run(["cc", *FLAGS, *flags, *extra, "-c", file, "-o", objects[-1]], check=True)
    wasm = folder / "game.wasm"
    subprocess.run([linked, *objects, "--no-entry", "--allow-undefined", "--strip-all", "--gc-sections", "-z", "stack-size=1048576",
                    "-o", str(wasm)], check=True)
    kinds = {} if is_silent else {name: [[size_of(p.type, module.layouts) // 4 if p.is_many else p.type for p in f.params], f.returns]
                                  for functions in module.outside.values() for name, f in functions.items()}
    return wasm.read_bytes(), kinds, module


def make_page(path):
    wasm, kinds, module = build(path, extra=["-DPLEXI_CHECKS=0"])
    packages = []
    for library in module.outside:
        folder, about = what_is_outside(library, home(path))
        if "web" not in about:
            raise CompileError(1, f"{library} does not work on a web page. It could, with web = ... in its package.toml")
        packages.append((folder / about["web"]).read_text().strip())
    pack = lambda data: base64.b64encode(data).decode()
    game = {"name": path.stem, "wasm": pack(wasm), "files": {n: pack(b) for n, b in files_of(path).items()}, "kinds": kinds,
            "boxes": not has_own_window(module)}
    page = (WEB / "page.html").read_text()
    for name, text in (("TITLE", path.stem), ("RUNTIME", (WEB / "runtime.js").read_text()), ("PACKAGES", ",\n".join(packages)),
                       ("GAME_PARTS", json.dumps(game).replace("<", "\\u003c"))):
        assert page.count(name) == 1, name
        page = page.replace(name, text)
    file = BUILT / f"{path.stem}.html"
    file.write_text(page)
    return file


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *words):
        pass


def serve(file):
    """Only the pages in build/web, nothing else of this computer."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))         # sends nothing, but then we know our own address
            here = probe.getsockname()[0]
        except OSError:
            here = "localhost"
    folder = file.parent / "show"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    shutil.copy2(file, folder / "index.html")
    server = http.server.ThreadingHTTPServer(("", 8000), partial(Quiet, directory=str(folder)))
    print(f"Open http://{here}:8000 in anything on the same network. Control-C stops it.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def main():
    if len(sys.argv) not in (2, 3) or not Path(sys.argv[1]).exists() or sys.argv[2:] not in ([], ["serve"]):
        print(__doc__)
        return 2
    path = Path(sys.argv[1]).absolute()
    try:
        file = make_page(path)
    except CompileError as error:
        print(f"{path}, {error}")
        return 1
    print(f"{file}, {file.stat().st_size / 1000:,.0f} KB")
    if len(sys.argv) == 3:
        serve(file)
    return 0


if __name__ == "__main__":
    sys.exit(main())
