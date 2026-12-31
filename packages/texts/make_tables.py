"""Writes the letter tables at the end of packages/texts/texts.plexi from Python's unicodedata. python3 make_tables.py > tables.plexi, then put that behind the line "From here on everything is written by a program"."""
import unicodedata
K = {"Lu":1,"Ll":2,"Lt":3,"Lm":3,"Lo":3,"Mn":4,"Mc":4,"Me":4,"Nd":5,"Nl":6,"No":6,
     "Zs":7,"Zl":7,"Zp":7,"Pc":8,"Pd":8,"Ps":8,"Pe":8,"Pi":8,"Pf":8,"Po":8,"Sm":9,"Sc":9,"Sk":9,"So":9}
def kind(c):
    ch = chr(c)
    return 7 if ch.isspace() else K.get(unicodedata.category(ch), 0)
runs, prev = [], None
for c in range(0x110000):
    k = kind(c)
    if k != prev:
        runs.append(c * 16 + k); prev = k
def ranges(f):
    rs = []
    for c in range(0x110000):
        d = f(c) - c
        if not d: continue
        if rs:
            s, e, dd, st = rs[-1]
            if dd == d and c == e + 1 and st in (0, 1): rs[-1] = [s, c, d, 1]; continue
            if dd == d and c == e + 2 and st in (0, 2): rs[-1] = [s, c, d, 2]; continue
        rs.append([c, c, d, 0])
    return [x if i % 4 != 3 else max(x, 1) for r in rs for i, x in enumerate(r)]
up = lambda c: ord(chr(c).upper()) if len(chr(c).upper()) == 1 else c
lo = lambda c: ord(chr(c).lower()) if len(chr(c).lower()) == 1 else c
def table(name, numbers, about):
    out = [f"// {about}", f"table {name} of int {{"]
    for i in range(0, len(numbers), 16):
        out.append("    " + ", ".join(str(n) for n in numbers[i:i + 16]) + ("," if i + 16 < len(numbers) else " }"))
    return "\n".join(out)
print(f"// From here on everything is written by a program, from the Unicode data of Python: Unicode {unicodedata.unidata_version}.")
print(table("letter_runs", runs, "Where a run of letters of one kind begins, times 16, plus its kind. Sorted, so it can be looked up by halves"))
print(table("upper_runs", ranges(up), "Four numbers each: the first and last letter, what to add, and 1 for all of them or 2 for every second one"))
print(table("lower_runs", ranges(lo), "The same, to make it small"))
keys, starts, letters = [], [], []
for c in range(0x110000):
    if 0xAC00 <= c <= 0xD7A3: continue                  # Hangul: worked out, not looked up
    plain = [ord(x) for x in unicodedata.normalize("NFD", chr(c)) if unicodedata.category(x) != "Mn"]
    if plain != [c]:
        keys.append(c * 4 + len(plain)); starts.append(len(letters)); letters += plain
print(table("plain_keys", keys, "Letters that are other letters without their accents (NFD, without the marks Mn): the letter times 4, plus how many are left, 0 to 3"))
print(table("plain_starts", starts, "Where those begin in plain_letters"))
print(table("plain_letters", letters, "What is left of them"))
