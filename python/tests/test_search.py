"""./plexi test search     examples/search: all-MiniLM-L6-v2 in Plexi, its pieces of words and its 384 numbers, against plain Python (minilm.py)

The model (91 MB) is not in git: examples/search/model, or the one that Hugging Face keeps on this computer. Without it these are skipped.
minilm.py gave the same pieces as sentence-transformers and numbers within 0.0000002 of it. Set PLEXI_ST_PYTHON to a Python that has
sentence-transformers, and Plexi is compared with that too."""
import json
import math
import os
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

import minilm
import where
import play
from compiler import read_files

HERE = Path(__file__).resolve().parents[2]
SEARCH = where.example("search")
SHORT = ["Hello, world!", "Plexi has no pointers, and every `each` runs on all cores.",
         "Ça va? Naïve café — Ωμέγα 中文 😀 x² 한국어 İstanbul\u00adx", "unaffable tokenization"]
BOOK = """# Animals

A cat is a small animal with soft fur that purrs and catches mice.

# Machines

The compiler reads the source and writes machine code for the processor.

It rained all day, and the streets were full of water and grey clouds.
A cold wind came from the sea.

Bread is made of flour, water, salt and yeast, and baked in a hot oven.
"""


def model():
    """examples/search/model, or the one that Hugging Face keeps on this computer"""
    places = [SEARCH / "model"]
    hub = Path(os.environ.get("HF_HOME", Path.home() / ".cache/huggingface")) / "hub/models--sentence-transformers--all-MiniLM-L6-v2/snapshots"
    if hub.is_dir():
        places += sorted(hub.iterdir())
    return next((p for p in places if (p / "model.safetensors").exists() and (p / "vocab.txt").exists()), None)


def paragraphs(text):
    """As main.plexi cuts them: lines without an empty one between, and a line with # in front is no paragraph"""
    out, lines = [], []
    for line in text.split("\n"):
        if not line.strip() or line.startswith("#"):
            if lines:
                out.append("\n".join(lines))
            lines = []
        else:
            lines.append(line)
    if lines:
        out.append("\n".join(lines))
    return out


def some_paragraph(luck):
    pools = ["abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", "  \t", ".,;:!?()[]{}<>'\"-_/\\@#$%^&*+=|~`",
             "àáâãäåçèéêëìíîïñòóôõöùúûüýÿÀÉÎÕÜßæøœđłŁǅǖ", "αβγδεζηθΩΣέήίόύώ", "абвгдеёжзийклмнопрстуфхцчшщъыьэюяЁЖЯ",
             "中文字漢語日本語", "한국어가각힣", "ひらがなカタカナ", "😀🎉👍🏽❤️", "\u0301\u0308\u0327\u20dd", "\u00ad\u200b\u200d\u2060\ufeff\u0600",
             "\x0b\x0c\x7f\x85\x1c", "\u3000\u00a0\u2003", "—–…«»¿¡‽§¶†•", "€£¥₹∑∫√∞≠≤", "\ue000\U000f0000", "ﬁﬂ™Å№½²"]
    words = []
    for _ in range(luck.randrange(1, 40)):
        pool = luck.choice(pools)
        words.append("".join(luck.choice(pool) for _ in range(luck.randrange(1, 12))))
    if luck.random() < 0.1:
        words.append("x" * luck.randrange(95, 106))                   # longer than 100 letters: [UNK]
    return "a" + " ".join(words)


def run(home, *words):
    with tempfile.TemporaryDirectory() as folder:
        program = play.build_plain(read_files(SEARCH), "search", Path(folder) / "b", Path(folder), ["-w"])
        return subprocess.run([program, *words], cwd=home, capture_output=True, text=True)


@unittest.skipUnless(model(), "no all-MiniLM-L6-v2 here: sh examples/search/get.sh")
class Search(unittest.TestCase):
    def home(self, book=None):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        home = Path(folder.name)
        (home / "model").symlink_to(model())
        if book is not None:
            (home / "book.md").write_text(book, encoding="utf-8")
            (home / "books.txt").write_text("book.md\n")
        return home

    def test_pieces_like_bert(self):
        """Every paragraph of docs/*.md, and 300 of all kinds of letters: accents, Chinese, Korean, signs, what only says how to show, too long"""
        luck = random.Random(4)
        made = "\n\n".join(some_paragraph(luck) for _ in range(300))
        docs = "".join(p.read_text(encoding="utf-8") + "\n" for p in sorted((HERE / "docs").glob("*.md")))
        home = self.home(made + "\n\n" + docs)
        done = run(home, "pieces")
        self.assertEqual(done.stderr, "")
        vocab = minilm.load_vocab(model())
        right = [minilm.words(vocab, p) for p in paragraphs(made + "\n\n" + docs)]
        got = [[int(n) for n in line.split()] for line in done.stdout.splitlines()]
        self.assertEqual(len(got), len(right))
        wrong = [k for k, (a, b) in enumerate(zip(got, right)) if a != b]
        self.assertEqual(wrong, [])
        self.assertIn(256, [len(r) for r in right])                     # some are cut at 256
        self.assertIn(vocab["[UNK]"], [n for r in right for n in r])

    def embedded(self, texts):
        done = run(self.home(), "embed", *texts)
        self.assertEqual(done.stderr, "")
        lines = done.stdout.splitlines()
        return [[int(n) for n in lines[2 * k].split()[1:]] for k in range(len(texts))], [[float(x) for x in lines[2 * k + 1].split()[1:]] for k in range(len(texts))]

    def test_numbers_like_python(self):
        """The 384 numbers of each, against the same maths in doubles"""
        ids, vectors = self.embedded(SHORT)
        vocab, numbers = minilm.load_vocab(model()), minilm.Model(model())
        for text, got, vector in zip(SHORT, ids, vectors):
            self.assertEqual(got, minilm.words(vocab, text))
            right = minilm.embed(numbers, got)
            self.assertLess(max(abs(a - b) for a, b in zip(vector, right)), 1e-4)
            self.assertAlmostEqual(math.fsum(x * x for x in vector), 1, places=5)

    @unittest.skipUnless(os.environ.get("PLEXI_ST_PYTHON"), "set PLEXI_ST_PYTHON to a Python with sentence-transformers")
    def test_numbers_like_sentence_transformers(self):
        ids, vectors = self.embedded(SHORT)
        asked = ("import json, sys\nfrom sentence_transformers import SentenceTransformer\nm = SentenceTransformer(sys.argv[1], device='cpu')\n"
                 "t = json.loads(sys.stdin.read())\nprint(json.dumps([[m.tokenizer(x)['input_ids'] for x in t], m.encode(t, normalize_embeddings=True).tolist()]))\n")
        env = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
        done = subprocess.run([os.environ["PLEXI_ST_PYTHON"], "-I", "-c", asked, str(model())], input=json.dumps(SHORT), capture_output=True, text=True, env=env)
        right_ids, right = json.loads(done.stdout.strip().splitlines()[-1])
        self.assertEqual(ids, right_ids)
        for vector, other in zip(vectors, right):
            self.assertLess(max(abs(a - b) for a, b in zip(vector, other)), 1e-4)

    def test_search_finds_what_it_means(self):
        """Not one word is the same, and still the cat comes first. The vectors are kept, and made again when the book changes"""
        home = self.home(BOOK)
        done = run(home, "a", "pet", "that", "meows")
        self.assertEqual(done.stderr, "")
        out = done.stdout.splitlines()
        self.assertIn("paragraphs                             4", out)
        found = [line for line in out if "book.md:" in line]
        self.assertEqual(len(found), 4)                                 # only 4 paragraphs, so 4 come out
        self.assertIn("book.md:3  # Animals", found[0])
        scores = [float(line.split()[0]) for line in found]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue((home / "vectors.kept").exists())
        again = run(home, "where", "is", "the", "oven")
        self.assertNotIn("paragraphs", again.stdout)                    # taken from vectors.kept
        self.assertIn("book.md:12", [line for line in again.stdout.splitlines() if "book.md:" in line][0])
        (home / "book.md").write_text(BOOK + "\nSnow fell on the mountains in winter.\n", encoding="utf-8")
        changed = run(home, "cold", "white", "winter")
        self.assertIn("paragraphs                             5", changed.stdout.splitlines())
        self.assertIn("book.md:14", [line for line in changed.stdout.splitlines() if "book.md:" in line][0])


if __name__ == "__main__":
    unittest.main()
