"""Text made of values, in one line:   add "x = ${x}, y = ${y, 2}, and ", name, "!" to out

Words in, words out, before the parser: such an `add` becomes plain adds, one after the other. What stands between ${ } is a number:
${x} is the whole number (as as_int does it), ${y, 2} has 2 digits behind the point (rounded). The digits are made in an int64,
so a big float (1e12, up to 2^61) or the lowest int has all its digits. A float is cut at 2^30 for that: no doubles, so run.plexi can do it too. A comma outside the quotes gives
the next piece as it is, so a text, a part(...) or a byte. A { or } alone is a letter as always, so CSS and JSON stay as they are.
The digits are written by a few lines of plain Plexi, so nothing new is needed where it runs. selfhost/said.plexi does the same.

Here too:   load given from arguments   the words the program was started with, each with a newline behind it. That is a file
whose name is empty, which no real file can have, so every runtime knows it without anything new in the middle.
"""
from .errors import CompileError
from .lexer import Place, Token, Word, lex

WHOLE = """said_N_w = as_int64(as_int(xvaluex))
when said_N_w < 0 {
    add "-" to xtox
    said_N_w = 0 - said_N_w
}
"""
POINT = """said_N_v = as_float(xvaluex)
when said_N_v < 0.0 {
    add "-" to xtox
    said_N_v = 0.0 - said_N_v
}
said_N_h = as_int(said_N_v / 1073741824.0)
said_N_l = said_N_v - as_float(said_N_h) * 1073741824.0
said_N_w = as_int64(said_N_h) * 1073741824 + as_int64(as_int(said_N_l))
said_N_f = as_int((said_N_l - as_float(as_int(said_N_l))) * xscalex.0 + 0.5)
when said_N_f >= xscalex {
    said_N_w = said_N_w + 1
    said_N_f = said_N_f - xscalex
}
"""
DIGITS = """said_N_p = as_int64(1)
repeat until said_N_w / said_N_p < 10 { said_N_p = said_N_p * 10 }
repeat until said_N_p == 0 {
    add as_byte(48 + as_int(rest(said_N_w / said_N_p, 10))) to xtox
    said_N_p = said_N_p / 10
}
"""
BEHIND = """add "." to xtox
said_N_q = xscalex / 10
repeat until said_N_q == 0 {
    add as_byte(48 + rest(said_N_f / said_N_q, 10)) to xtox
    said_N_q = said_N_q / 10
}
"""


def said(tokens):
    """The same words, with every add of text made of values written out"""
    out, k, made, head = [], 0, 0, None
    while k < len(tokens):
        t = tokens[k]
        if k == 0 or tokens[k - 1].kind == "newline" or tokens[k - 1].text in "{}":
            head = t.text                                   # what the statement begins with
        if t.kind == "name" and t.text == "arguments" and k > 0 and tokens[k - 1].kind == "keyword":
            if head == "load" and tokens[k - 1].text == "from":
                out.append(Token("text", "", t.line))
                k += 1
                continue
            if head == "save" and tokens[k - 1].text == "to":
                raise CompileError(t.line, "the arguments can only be read: load given from arguments")
        found = statement_at(tokens, k) if t.kind == "keyword" and t.text == "add" else None
        if not found:
            out.append(t)
            k += 1
            continue
        pieces, target, end = found
        made = write_out(out, pieces, target, t.line, made)
        k = end
    return out


def statement_at(tokens, k):
    """add a, b to x at k: (pieces, the words of x, where the line goes on), when it has a comma or a ${ in its text, else None"""
    if k > 0 and not (tokens[k - 1].kind == "newline" or tokens[k - 1].text == "{"):
        return None
    pieces, piece, depth, at = [], [], 0, k + 1
    while at < len(tokens) and tokens[at].kind not in ("newline", "end"):
        word = tokens[at]
        if word.kind == "symbol" and word.text in "()":
            depth += 1 if word.text == "(" else -1
        if depth == 0 and word.kind == "keyword" and word.text == "to":
            break
        if depth == 0 and word.kind == "symbol" and word.text == ",":
            pieces.append(piece)
            piece = []
        else:
            piece.append(word)
        at += 1
    else:
        return None
    pieces.append(piece)
    has_values = any(len(p) == 1 and p[0].kind == "text" and "${" in p[0].text for p in pieces)
    if len(pieces) == 1 and not has_values:
        return None
    end = at + 1
    while end < len(tokens) and tokens[end].kind not in ("newline", "end") and not (tokens[end].kind == "symbol" and tokens[end].text == "}"):
        end += 1
    target = tokens[at + 1:end]
    if not target:
        raise CompileError(tokens[at].line, "say where it goes: add ... to name")
    for piece in pieces:
        if not piece:
            raise CompileError(tokens[k].line, "between two commas there is nothing: add a, b to out")
    return pieces, target, end


def write_out(out, pieces, target, line, made):
    first = True
    for piece in pieces:
        parts = [("as it is", piece)] if not (len(piece) == 1 and piece[0].kind == "text") else cut(piece[0].text, piece[0].line)
        for kind, what in parts:
            if not first:
                out.append(Token("newline", "end of line", line))
            first = False
            if kind == "as it is":
                out += [Token("keyword", "add", line), *what, Token("keyword", "to", line), *target]
            elif kind == "text":
                out += [Token("keyword", "add", line), Token("text", what, line), Token("keyword", "to", line), *target]
            else:
                made += 1
                value, digits = what
                template = (WHOLE if digits == 0 else POINT) + DIGITS + (BEHIND if digits else "")
                out += filled(template.rstrip("\n"), made, value, digits, target, line)
    return made


def cut(text, line):
    """A text with ${ } in it: [("text", words), ("value", (words, digits))]"""
    parts, plain, k = [], "", 0
    while k < len(text):
        if text.startswith("${", k):
            end = text.find("}", k)
            if end < 0:
                raise CompileError(line, "a ${ in a text needs its }")
            if plain:
                parts.append(("text", plain))
            plain = ""
            parts.append(("value", value_of(text[k + 2:end], line, k + 3)))
            k = end + 1
        else:
            plain += text[k]
            k += 1
    if plain:
        parts.append(("text", plain))
    return parts


def value_of(inside, line, behind_quote=0):
    """x, or y, 2: the words of the value, and how many digits behind the point. The names know where they are in the text, so an editor
    and ./plexi check see that ${n} looks at n"""
    digits, depth, comma = 0, 0, -1
    for k, letter in enumerate(inside):
        depth += {"(": 1, ")": -1}.get(letter, 0)
        if letter == "," and depth == 0:
            comma = k
    if comma >= 0:
        behind = inside[comma + 1:].strip()
        if not (behind.isdigit() and len(behind) == 1):
            raise CompileError(line, "behind the comma comes how many digits behind the point, 0 to 9: like ${y, 2}")
        digits, inside = int(behind), inside[:comma]
    if not inside.strip():
        raise CompileError(line, "say what goes in the ${ }: a number, like ${x} or ${y, 2}")
    try:
        words = [w for w in lex(inside) if w.kind not in ("newline", "end")]
    except CompileError as wrong:
        raise CompileError(line, str(wrong).split(": ", 1)[-1])
    file, column = getattr(line, "file", None), getattr(line, "column", None)
    for w in words:
        at, long = w.line.column, w.line.length
        w.line = line
        if file and column is not None:
            w.line = Place(int(line), column + behind_quote + at, long, file)
            if w.kind in ("name", "keyword"):
                w.text = Word(w.text, file, w.line)
    return words, digits


def filled(template, made, value, digits, target, line):
    """The lines of the template, with the value, where it goes and the scale written in"""
    words = []
    for w in lex(template.replace("said_N_", f"said_{made}_").replace("xscalex", str(10 ** digits))):
        if w.kind == "end":
            continue
        if w.kind == "name" and w.text == "xvaluex":
            words += value
        elif w.kind == "name" and w.text == "xtox":
            words += target
        else:
            words.append(Token(w.kind, str(w.text), line))
    while words and words[-1].kind == "newline":
        words.pop()
    return words
