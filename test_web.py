"""python3 test_web.py     a game in WebAssembly is the same game, to the last bit (macOS only: uses its JavaScript engine)"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import play
import web
from play import HERE, home

JSC = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc"
TEST = """
const files = {};
for (const name of FILES) files[name] = new Uint8Array(read(FOLDER + "/" + name, "binary"));
let said = "";
try {
    const game = wakeGame(new Uint8Array(read(WASM, "binary")), { files, say: (words) => { said += words; } });
    game.rehearse(FRAMES);
} catch (error) { said += " STOPPED: " + error; }
print(said);
"""


def in_browser_engine(path, frames):
    web.build(path, is_silent=True)
    with tempfile.NamedTemporaryFile("w", suffix=".js") as script:
        text = "if (typeof TextDecoder === 'undefined') globalThis.TextDecoder = class { decode(b) { return Array.from(b, (c) => String.fromCharCode(c)).join(''); } };\n"
        text += "if (typeof TextEncoder === 'undefined') globalThis.TextEncoder = class {};\n" + (web.WEB / "runtime.js").read_text()
        for name, value in (("FILES", list(web.files_of(path))), ("FOLDER", str(home(path))), ("WASM", str(web.BUILT / path.stem / "game.wasm")),
                            ("FRAMES", frames)):
            text += f"\nconst {name} = {json.dumps(value)};"
        script.write(text + TEST)
        script.flush()
        return subprocess.run([JSC, script.name], capture_output=True, text=True, timeout=300).stdout.strip()


class SameGame(unittest.TestCase):
    def test_all_games(self):
        for game, frames in (("jam", 3000), ("orcs", 3000), ("keg", 3000), ("village", 1500), ("meadow", 2000), ("learn", 60), ("fireflies", 200), ("pong", 3000), ("pong.tiny", 3000), ("swarm.tiny", 1000), ("crates", 90)):
            path = HERE / "examples" / game
            with self.subTest(game=game), tempfile.TemporaryDirectory() as folder:
                program = play.build(play.Choices().files(path), path.stem, Path(folder), at=home(path), is_silent=True)
                wanted = subprocess.run([program, str(frames), Path(folder) / "last.bmp"], capture_output=True, text=True, cwd=home(path)).stdout.strip()
                self.assertIn("checksum", wanted)
                self.assertEqual(in_browser_engine(path, frames), wanted)


if __name__ == "__main__":
    unittest.main()
