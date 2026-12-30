"""python3 examples/writer/book.py     makes text.txt, the book the language model learns from: all programs in this project, in a fixed mixed order. And tune.txt, the tutorial,
for learning one more thing later. The programs change, so text.txt is then another book than the one the tests know."""
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent.parent
files = [p for part in ("examples", "packages") for p in (HERE / part).rglob("*.plexi") if "writer" not in p.parts]
files.sort(key=lambda p: hashlib.sha256(str(p.relative_to(HERE)).encode()).hexdigest())
text = "\n\n".join(p.read_text().strip() for p in files).replace("\t", "    ")
text = "".join(c if c == "\n" or " " <= c <= "~" else "?" for c in text)
Path(__file__).with_name("text.txt").write_text(text)
print(f"{len(files)} programs, {len(text):,} letters")
# Something else to learn later: the tutorial, in words. That is how a model that knows one thing is taught a second one ("fine-tuning")
other = (HERE / "docs/TUTORIAL.md").read_text().replace("\t", "    ")
other = "".join(c if c == "\n" or " " <= c <= "~" else "?" for c in other)
Path(__file__).with_name("tune.txt").write_text(other)
print(f"and the tutorial, {len(other):,} letters")
