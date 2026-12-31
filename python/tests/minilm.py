"""all-MiniLM-L6-v2 in plain Python, with nothing but struct, array and unicodedata: what examples/search has to give.

    words(vocab, text)      the numbers of its pieces, [CLS] first and [SEP] last, at most 256, as the tokenizers of Hugging Face do it
                            (BertNormalizer and BertPreTokenizer, what sentence-transformers uses)
    embed(model, ids)       384 numbers, the mean of what the last layer gives, made 1 long, as sentence-transformers does it

It works in doubles, so it is the maths without the rounding of float32. Slow (a word takes about 0.2 s), so only for a few short texts."""
import array
import json
import math
import operator
import struct
import unicodedata
from pathlib import Path

WIDE, HEADS, LAYERS, LONGEST = 384, 12, 6, 256


def load_vocab(folder):
    return {w: i for i, w in enumerate((Path(folder) / "vocab.txt").read_text(encoding="utf-8").split("\n")) if w or i == 0}


def is_chinese(c):
    return (0x4E00 <= c <= 0x9FFF or 0x3400 <= c <= 0x4DBF or 0x20000 <= c <= 0x2A6DF or 0x2A700 <= c <= 0x2B73F or
            0x2B740 <= c <= 0x2B81F or 0x2B820 <= c <= 0x2CEAF or 0xF900 <= c <= 0xFAFF or 0x2F800 <= c <= 0x2FA1F)


def is_sign(ch):
    c = ord(ch)
    return 33 <= c <= 47 or 58 <= c <= 64 or 91 <= c <= 96 or 123 <= c <= 126 or unicodedata.category(ch).startswith("P")


def is_white(ch):
    return ch in " \t\n\r" or unicodedata.category(ch) == "Zs"


def is_control(ch):
    """Cc, Cf, Cn, Co and Cs. The BertTokenizer of Python leaves Cn, Co and Cs in, the one in Rust does not"""
    return ch not in "\t\n\r" and unicodedata.category(ch).startswith("C")


def basic(text):
    """Clean, Chinese letters alone, no accents, small letters, and signs alone"""
    out = []
    for ch in text:
        c = ord(ch)
        if c == 0 or c == 0xFFFD or is_control(ch):
            continue
        out.append(" " if is_white(ch) else f" {ch} " if is_chinese(c) else ch)
    text = "".join(out)
    words = []
    for word in text.split():
        word = "".join(ch.lower() for ch in unicodedata.normalize("NFD", word) if unicodedata.category(ch) != "Mn")   # letter by letter: Σ is σ, also at the end
        piece = ""
        for ch in word:
            if is_sign(ch):
                if piece:
                    words.append(piece)
                words.append(ch)
                piece = ""
            else:
                piece += ch
        if piece:
            words.append(piece)
    return words


def pieces(vocab, word):
    """WordPiece: the longest piece that is known, then ## and the longest again. Nothing fits: [UNK] for the whole word"""
    if len(word) > 100:
        return [vocab["[UNK]"]]
    out, start = [], 0
    while start < len(word):
        end = len(word)
        found = None
        while start < end:
            piece = word[start:end] if start == 0 else "##" + word[start:end]
            if piece in vocab:
                found = vocab[piece]
                break
            end -= 1
        if found is None:
            return [vocab["[UNK]"]]
        out.append(found)
        start = end
    return out


def words(vocab, text):
    ids = [n for w in basic(text) for n in pieces(vocab, w)]
    return [vocab["[CLS]"]] + ids[:LONGEST - 2] + [vocab["[SEP]"]]


class Model:
    def __init__(self, folder):
        data = (Path(folder) / "model.safetensors").read_bytes()
        n = struct.unpack("<Q", data[:8])[0]
        self.list = json.loads(data[8:8 + n])
        self.numbers = array.array("f")
        self.numbers.frombytes(data[8 + n:])

    def where(self, name):
        return self.list[name]["data_offsets"][0] // 4

    def row(self, name, r, wide):
        at = self.where(name) + r * wide
        return self.numbers[at:at + wide]

    def times(self, name, xs, tall, wide):
        """xs times the table, turned, plus its bias: what nn.Linear does"""
        bias = self.row(name + ".bias", 0, tall)
        out = [[0.0] * tall for _ in xs]
        for o in range(tall):
            r = self.row(name + ".weight", o, wide)
            for t, x in enumerate(xs):
                out[t][o] = sum(map(operator.mul, r, x)) + bias[o]
        return out

    def norm(self, name, xs):
        g, b = self.row(name + ".weight", 0, WIDE), self.row(name + ".bias", 0, WIDE)
        out = []
        for x in xs:
            mean = sum(x) / WIDE
            var = sum((v - mean) ** 2 for v in x) / WIDE
            s = 1 / math.sqrt(var + 1e-12)
            out.append([(v - mean) * s * g[k] + b[k] for k, v in enumerate(x)])
        return out


def embed(model, ids):
    n = len(ids)
    xs = [[a + b + c for a, b, c in zip(model.row("embeddings.word_embeddings.weight", i, WIDE),
                                        model.row("embeddings.position_embeddings.weight", p, WIDE),
                                        model.row("embeddings.token_type_embeddings.weight", 0, WIDE))] for p, i in enumerate(ids)]
    xs = model.norm("embeddings.LayerNorm", xs)
    each = WIDE // HEADS
    for layer in range(LAYERS):
        at = f"encoder.layer.{layer}."
        q = model.times(at + "attention.self.query", xs, WIDE, WIDE)
        k = model.times(at + "attention.self.key", xs, WIDE, WIDE)
        v = model.times(at + "attention.self.value", xs, WIDE, WIDE)
        seen = [[0.0] * WIDE for _ in range(n)]
        for h in range(HEADS):
            cut = slice(h * each, (h + 1) * each)
            for a in range(n):
                looks = [sum(map(operator.mul, q[a][cut], k[b][cut])) / math.sqrt(each) for b in range(n)]
                top = max(looks)
                looks = [math.exp(x - top) for x in looks]
                total = sum(looks)
                for d in range(each):
                    seen[a][h * each + d] = sum(looks[b] * v[b][h * each + d] for b in range(n)) / total
        out = model.times(at + "attention.output.dense", seen, WIDE, WIDE)
        xs = model.norm(at + "attention.output.LayerNorm", [[a + b for a, b in zip(x, o)] for x, o in zip(xs, out)])
        mid = model.times(at + "intermediate.dense", xs, 4 * WIDE, WIDE)
        mid = [[x * 0.5 * (1 + math.erf(x / math.sqrt(2))) for x in m] for m in mid]
        out = model.times(at + "output.dense", mid, WIDE, 4 * WIDE)
        xs = model.norm(at + "output.LayerNorm", [[a + b for a, b in zip(x, o)] for x, o in zip(xs, out)])
    mean = [sum(x[k] for x in xs) / n for k in range(WIDE)]
    size = math.sqrt(sum(m * m for m in mean))
    return [m / max(size, 1e-12) for m in mean]
