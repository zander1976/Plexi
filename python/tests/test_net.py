"""./plexi test net     two programs, each with a player of its own, over a bad line. Both have to see exactly the same game"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from compiler import read_files
from play import HERE, build, with_tape

MAIN = """use duet
use dice
constant step = 0.0166667
memory { over = bool
    presses = int
    done = int }
def start() {
    duet.begin(net.open("127.0.0.1", PORT))
    gnomes.start()
}
def update(float dt) {
    when dice.roll(10) == 0 { presses = dice.roll(32) }
    duet.listen(presses)
    count k below 4 { when duet.is_ready() {
        duet.go()
        gnomes.move()
        done = done + 1 } }
    when done > 3000 and not over {
        over = true
        save gnomes.trace to "saved/", duet.who_am_i(), "" otherwise { stop "cannot save" }
    }
}
"""
DICE = """#include <stdlib.h>
#include "outside_dice.h"
int32_t dice_roll(int32_t most) { return (int32_t)(arc4random() % (uint32_t)most); }
"""
# The same line, but it loses one in three, sends one in five twice, and keeps one back until later
BAD = """
static ssize_t send_badly(int line, const void *bytes, size_t size, int how, const struct sockaddr *to, socklen_t length)
{
    static char kept[2000];
    static size_t kept_size;
    uint32_t luck = arc4random() % 30;
    if (luck < 10) {
        return (ssize_t)size;
    }
    if (luck < 14 && !kept_size) {
        memcpy(kept, bytes, kept_size = size);
        return (ssize_t)size;
    }
    if (luck < 20) {
        sendto(line, bytes, size, how, to, length);
    }
    sendto(line, bytes, size, how, to, length);
    if (kept_size && luck > 24) {
        sendto(line, kept, kept_size, how, to, length);
        kept_size = 0;
    }
    return (ssize_t)size;
}
#define sendto send_badly
"""


class Net(unittest.TestCase):
    def play(self, home, is_bad, port):
        dice, net = home / "packages/dice", home / "packages/net"
        dice.mkdir(parents=True)
        (home / "saved").mkdir()
        (dice / "package.toml").write_text('about = "luck"\nversion = "1"\n[outside.dice]\ncode = ["dice.c"]\n')
        (dice / "dice.c").write_text(DICE)
        (dice / "dice.plexi").write_text("outside dice {\n def roll(int most) -> int\n}\n")
        shutil.copytree(HERE / "packages/net", net)
        if is_bad:
            code = (net / "net.c").read_text()
            (net / "net.c").write_text(code.replace("\nenum { MOST", BAD + "\nenum { MOST", 1))
        (home / "main.plexi").write_text(MAIN.replace("PORT", str(port)))
        (home / "gnomes.plexi").write_text((HERE / "examples/duel/gnomes.plexi").read_text())
        program = build(read_files(home), "both", home / "built", ["-fsanitize=address,undefined"], home, True, tapes=True)
        both = [subprocess.Popen([program, "9000"], cwd=home, env={**os.environ, "PLEXI_RECORD": str(home / f"tape{i}")}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for i in range(2)]
        said = [one.communicate(timeout=100)[0] for one in both]
        self.assertEqual([one.returncode for one in both], [0, 0], said)
        first, second = ((home / "saved" / str(i)).read_bytes() for i in range(2))
        many = min(len(first), len(second))
        self.assertGreater(many, 3000 * 4)
        begins = first.index(b"\n", first.index(b"\n") + 1) + 5
        self.assertEqual(first[begins:many], second[begins:many])
        self.assertGreater(len({first[i:i + 4] for i in range(begins, many, 4)}), 500)          # and something happened
        for i in range(2):                                                                      # later, alone, without a network
            self.assertIn("all the same", with_tape(home, "replay", home / f"tape{i}")[0])

    def test_a_good_line(self):
        with tempfile.TemporaryDirectory() as folder:
            self.play(Path(folder), False, 7310)

    def test_a_bad_line(self):
        with tempfile.TemporaryDirectory() as folder:
            self.play(Path(folder), True, 7320)

    def test_from_somebody_else(self):
        """Whatever arrives, it only listens to what plexi sent."""
        import socket
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            (home / "main.plexi").write_text("use net\nmemory { heard = int\n turns = int\n over = bool\n score = int }\ndef start() { when net.open(\"127.0.0.1\", 7330) == 0 { stop \"no\" } }\n"
                                            "def update(float dt) { turns = turns + 1\n repeat until not net.next() { heard = heard + net.part(1) }\n score = heard\n wait_a_bit() }\n"
                                            "def wait_a_bit() { clear all\n add packet(1, 2, 3, 4) to all\n net.send(all) }\nmemory { all = room for 3 packet }\n")
            program = build(read_files(home), "alone", home / "built", ["-fsanitize=address,undefined"], home, True)
            running = subprocess.Popen([program, "3000"], cwd=home, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            good = b"plex" + b"abcd" + (2).to_bytes(4, "little") + b"".join(n.to_bytes(4, "little") for n in (1, 5, 0, 0, 1, 6, 0, 0))
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as line:
                import time
                time.sleep(0.5)
                for words in (b"", b"plex", b"hello", good[:-1], good + b"x", good[:8] + b"\xff\xff\xff\xff" + good[12:], b"\0" * 1300, b"Plex" + good[4:], good):
                    line.sendto(words, ("127.0.0.1", 7330))
            said = running.communicate(timeout=60)[0]
            self.assertTrue(re.match(r"score 11, ", said), said)


if __name__ == "__main__":
    unittest.main()
