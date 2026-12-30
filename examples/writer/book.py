"""python3 examples/writer/book.py     makes text.txt, the book the language model learns from: all programs in this project, in a fixed mixed order."""
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent.parent
files = [p for part in ("examples", "packages") for p in (HERE / part).rglob("*.plexi") if "writer" not in p.parts]
files.sort(key=lambda p: hashlib.sha256(str(p.relative_to(HERE)).encode()).hexdigest())
text = "\n\n".join(p.read_text().strip() for p in files).replace("\t", "    ")
text = "".join(c if c == "\n" or " " <= c <= "~" else "?" for c in text)
Path(__file__).with_name("text.txt").write_text(text)
print(f"{len(files)} programs, {len(text):,} letters")
