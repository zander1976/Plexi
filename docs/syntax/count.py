# Counts lines that are not blank and not only a comment. Usage: python3 -I count.py FILE...
import sys
for path in sys.argv[1:]:
    n = 0
    for line in open(path):
        t = line.strip()
        if not t or t.startswith("//") or (t.startswith("#") and not t.startswith("#include")):
            continue
        n += 1
    print(n, path)
