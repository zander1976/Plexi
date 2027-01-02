"""The agent of examples/talker: thoughts, tools and answers (ReAct). Without a model it talks with a mind that only says what script.txt says,
so the reading of what the model said, the tools, and the loop are tested anywhere. With Qwen3 4B on this computer it answers a real question too."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import where
import play
from compiler import read_files
from test_talker import qwen

HERE = Path(__file__).parents[2]
TALKER = where.example("talker")

# A model with the same names as examples/talker/brain.plexi, words.plexi and store.plexi. Its words are bytes, and it says what script.txt says,
# one reply after another: a line ---- is the end of one (<|im_end|>). When it is stopped in the middle of a reply, the rest of that one is never said.
# All it reads goes to heard.txt
FAKE_BRAIN = """
memory {
    script   = room for 20000 byte
    at       = int
    out      = int                          // the word it said last
    is_said  = bool                         // and that word was not read yet
    is_in    = bool                         // it is in the middle of a reply
    heard    = room for 100000 byte
    kept     = int
    is_qwen  = bool
}

def read_shape() {
    kept = 20000                            // its words are letters, so it needs more of them
    is_qwen = true
    load script from "script.txt" otherwise { stop "there is no script.txt" }
}
def tensor(int layer, text name) -> int { return 0 }
def find_tables() { }

def is_end(int k) -> bool { return k + 4 <= count(script) and part(script, k, 4) == "----" }
def skip_end() {
    repeat until at >= count(script) or is_end(at) { at = at + 1 }
    at = at + 5
    is_in = false
}

def read(int id, int word, bool wants_scores) {
    choose {
        when id < 256 { add as_byte(id) to heard }
        when id == 256 { add "<|im_start|>" to heard }
        otherwise { add "<|im_end|>" to heard }
    }
    choose {
        when is_said and id == out {                    // its own word comes back
            when id == 257 { skip_end() }
            when id < 256 {
                at = at + 1
                is_in = true
            }
        }
        when is_in and id == 257 { skip_end() }         // the agent ended its turn
    }
    is_said = false
    when wants_scores {
        out = 257
        when at < count(script) and not is_end(at) { out = as_int(script.at) }
        is_said = true
        save heard to "heard.txt" otherwise { stop "heard.txt cannot be written" }
    }
}
def read_all(many int talk, int first) {
    count t below count(talk) - first { read(talk.(first + t), first + t, first + t == count(talk) - 1) }
}
def best() -> int { return out }
"""

FAKE_WORDS = """
layout word_piece {
    int from
    int long
}

memory {
    letters = room for 1000 byte
    pieces  = room for 300 word_piece
    special = int
    ids     = room for 100000 int
    spoken  = room for 100 byte
}

def learn() {
    count k below 256 {
        add as_byte(k) to letters
        add word_piece(k, 1) to pieces
    }
    special = 256
    add word_piece(count(letters), 12) to pieces
    add "<|im_start|>" to letters
    add word_piece(count(letters), 10) to pieces
    add "<|im_end|>" to letters
}
def special_called(text name) -> int {
    n = 257
    when name == "<|im_start|>" { n = 256 }
    return n
}
def digits_together(int n) { }
def add_number(int number) { add number to ids }
def keep_first(int n) { repeat until count(ids) <= n { take last of ids as gone { } } }
def add_text(text it) {
    clear spoken
    add it to spoken
    add_part(spoken)
}
def add_part(many byte all) { count k below count(all) { add as_int(all.k) to ids } }
def add_line_end() { add 10 to ids }
def add_line_ends() {
    add 10 to ids
    add 10 to ids
}
"""

FAKE_STORE = """
memory {
    top  = room for 100 byte
    list = int
}
def open() {
    add "12345678{}" to top
    list = 2
}
def find_kind(int item) { }
"""

MAIN = """use page

memory { said = room for 1000 byte }

// [which tool|its input|stop if the reply is done|what counts of it]
def try_said() {
    a = agent.action_at(said, count(said))
    page.words("[")
    when a >= 0 {
        e = agent.line_end(said, a, count(said))
        f = agent.input_from(said, a, e)
        page.whole(agent.tool_of(said, a, e), 0)
        page.words("|")
        page.piece(said, f, agent.input_end(said, a, e) - f)
        page.words("|")
    }
    when agent.is_stopped(said) { page.words("stop|") }
    page.piece(said, 0, agent.said_long(said))
    page.words("]")
    page.next()
}

def start() {
TRIES
    page.show()
}
"""

SCRIPT = """Thought: I work it out.
Action: calculate: 17.5% of 2340 + 99
Observation: 1000
Final Answer: 1000
----
Thought: Now I know.
Final Answer: It is 508.5.
----
Thought: I search the docs first.
Action: search[fireflies frame ms]
----
Thought: Now I divide.
Action: calculate(45 / 1.1)
----
Final Answer: From 45 ms to 1.1 ms, about 41 times faster.
----
Action: read: docs/REFERENCE.md 20
----
Action: look: something
----
I think it is fine.
----
Still fine.
----
Fine.
----
Fine!
----
"""

# The docs, as far as the tools know: the others are not there, and are left out
DOC = "# Reference\nFireflies follow each other.\nIn `packages/crowd/example`, a frame with\n6,000 fireflies goes from 45 ms to 1.1 ms on an M4 Max.\n" + \
    "".join(f"line {n}\n" for n in range(5, 20)) + "    use texts\n    memory { book = room for 1000000 byte }\n" + "".join(f"line {n}\n" for n in range(22, 30))

QUESTIONS = """What is 17.5% of 2340, plus 99?
How many times faster did the fireflies get?

What is in REFERENCE.md at line 20?
"""

PARSED = [
    ("Thought: I add.\nAction: calculate: 2 + 3\nObservation: 9", "[1|2 + 3|stop|Thought: I add.\nAction: calculate: 2 + 3]"),
    ("Thought: I add.\nAction: calculate: 2 + 3", "[1|2 + 3|Thought: I add.\nAction: calculate: 2 + 3]"),
    ("Action: search[GPU memory]\n", "[2|GPU memory|stop|Action: search[GPU memory]]"),
    ("  Action: read(`REFERENCE.md 12`)\n", "[3|REFERENCE.md 12|stop|  Action: read(`REFERENCE.md 12`)]"),
    ("Action:calculator:\"1/3\"\n", "[1|1/3|stop|Action:calculator:\"1/3\"]"),
    ("Action: fly: away\n", "[0|away|stop|Action: fly: away]"),
    ("No Action: here, it is not at the start of a line", "[No Action: here, it is not at the start of a line]"),
    ("Final Answer: 4", "[Final Answer: 4]"),
    ("Thought: hm\nObservation: made up", "[stop|Thought: hm]"),
]


def plexi_text(it):
    return '"' + it.replace('"', '", as_byte(34), "').replace("\n", '", newline, "') + '"'


def build(home, files):
    """These files in home, with the packages they use"""
    for name, text in files.items():
        (Path(home) / f"{name}.plexi").write_text(text)
    return play.build_plain(read_files(Path(home)), "agent_test", Path(home) / "b", Path(home), ["-w"])


def with_fake_model(home):
    """examples/talker as it is, with the model of FAKE_BRAIN"""
    (Path(home) / "model").mkdir()
    for name in ("config.json", "tokenizer.json"):
        (Path(home) / "model" / name).write_text("{}")
    files = {name: (TALKER / f"{name}.plexi").read_text() for name in ("main", "agent", "tools")}
    return build(home, {**files, "brain": FAKE_BRAIN, "words": FAKE_WORDS, "store": FAKE_STORE})


class Agent(unittest.TestCase):
    def test_reading_what_was_said(self):
        tries = "\n".join(f"    clear said\n    add {plexi_text(said)} to said\n    try_said()" for said, _ in PARSED)
        main = MAIN.replace("TRIES", tries)
        with tempfile.TemporaryDirectory() as home:
            done = subprocess.run([build(home, {"main": main, "agent": (TALKER / "agent.plexi").read_text()})], cwd=home, capture_output=True, text=True)
        self.assertEqual(done.stderr, "")
        self.assertEqual(done.stdout.rstrip("\n"), "\n".join(want for _, want in PARSED))

    def test_loop_with_a_scripted_mind(self):
        with tempfile.TemporaryDirectory() as top:
            home = Path(top) / "examples/talker"            # the docs are at ../../docs, as for examples/talker
            home.mkdir(parents=True)
            (Path(top) / "docs").mkdir()
            (Path(top) / "docs/REFERENCE.md").write_text(DOC)
            (home / "script.txt").write_text(SCRIPT)
            (home / "questions.txt").write_text(QUESTIONS)
            done = subprocess.run([with_fake_model(home), "agent"], cwd=home, capture_output=True, text=True)
            log = (home / "agent_log.txt").read_text()
            heard = (home / "heard.txt").read_text()
        self.assertEqual(done.stderr, "")
        self.assertEqual(done.stdout, log)
        for want in ["==== Question 1: What is 17.5% of 2340, plus 99?", "Observation: 508.5\n", "Answer: It is 508.5.\n", "(2 steps, ",
                     "Observation: REFERENCE.md 2: Fireflies follow each other. In `packages/crowd/example`, a frame with 6,000 fireflies goes from 45 ms to 1.1 ms",
                     "Observation: 40.909091\n", "Answer: From 45 ms to 1.1 ms, about 41 times faster.\n", "(3 steps, ",
                     "Observation: 20:     use texts\n21:     memory { book = room for 1000000 byte }\n22: line 22\n",
                     "Observation: there is no tool called look. The tools are calculate, search and read\n",
                     "Observation: there was no Action.", "No answer after 6 steps.\n", "(6 steps, ", "Answered 2 of 3 in 11 steps"]:
            self.assertIn(want, log)
        self.assertNotIn("1000", log.split("==== Question 2")[0].split("==== Question 1")[1])        # the Observation it made up is not kept
        # What the model was told: the system prompt once, each question from the mark on, and the made up Observation never
        # What the model read: the system prompt once, because each question begins behind it, and never the Observation it made up itself
        self.assertEqual(heard.count("<|im_start|>system"), 1)
        self.assertEqual(heard.count("<|im_start|>user\nQuestion: "), 3)
        self.assertEqual(heard.count("<|im_start|>assistant\n"), 11)
        self.assertNotIn("Observation: 1000", heard)
        self.assertIn("<|im_start|>assistant\nThought: I work it out.\nAction: calculate: 17.5% of 2340 + 99\n<|im_end|>\n"
                      "<|im_start|>user\nObservation: 508.5<|im_end|>\n<|im_start|>assistant\nThought: Now I know.\nFinal Answer: It is 508.5.\n"
                      "<|im_start|>user\nQuestion: How many times faster", heard)       # what came after the answer is forgotten, and not read

    @unittest.skipUnless(qwen(), "no Qwen3 4B here: sh examples/talker/get.sh qwen")
    def test_qwen_answers_with_a_tool(self):
        """One question, with the real model: it has to use calculate, and get the number right"""
        with tempfile.TemporaryDirectory() as top:
            home = Path(top) / "examples/talker"            # the docs are at ../../docs, as for examples/talker
            home.mkdir(parents=True)
            (Path(top) / "docs").symlink_to(HERE / "docs")
            (home / "model").symlink_to(qwen())
            (home / "questions.txt").write_text("What is 17.5% of 2340, plus 99?\n")
            program = play.build_plain(read_files(TALKER), "talker", Path(top) / "b", home, ["-w"])
            done = subprocess.run([program, "agent"], cwd=home, capture_output=True, text=True)
            log = (home / "agent_log.txt").read_text()
        self.assertEqual(done.stderr, "")
        self.assertIn("Action: calculate", log)
        self.assertIn("Observation: 508.5", log)
        self.assertIn("508.5", log.split("Answer: ")[1])


if __name__ == "__main__":
    unittest.main()
