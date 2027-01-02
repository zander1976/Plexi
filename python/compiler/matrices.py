"""A matrix in one line, as it is written on paper:   A = [0, 1; -k / m, -c / m]     Rows by ; and numbers by ,

Words in, words out, right behind givens.py, so a table that was given is ordinary memory here. Every number is worked out before the first one is
written, so A = [A.1.0, A.0.1; 0, 1] reads what A was:

    matrix_1_1 = as_it_is_double(0)
    matrix_1_2 = as_it_is_double(1)
    ...
    A.0.0 = matrix_1_1
    A.0.1 = matrix_1_2

as_it_is_double gives back what it gets, so a 0 is a double there, by the same rules as in A.0.0 = 0. Who may change A is asked of those lines, as always.
The sides have to be those of A. The lexer only lets a [ through behind a =, and everywhere else habits.py says what Plexi writes.
selfhost/matrices.plexi does the same, with the same words for what is wrong."""
from .givens import TABLE_TYPES, end_of, function_around, has_own, is_name, is_symbol, memory_of, wrong
from .habits import LIST
from .lexer import Token

GOES_IN = "a matrix goes into memory with rows and columns, in a function: a = 2 by 2 double in memory, and then a = [1, 0; 0, 1]"


def take_matrices(files):
    if not any(is_symbol(t, "[") for tokens in files.values() for t in tokens):
        return files
    memories = {file: memory_of(tokens) for file, tokens in files.items()}
    made, out = [0], {}
    for file, tokens in files.items():
        out[file] = written_out(file, tokens, memories, made)
    return out


def written_out(file, tokens, memories, made):
    out, k, types = [], 0, set()
    while k < len(tokens):
        if not is_symbol(tokens[k], "["):
            out.append(tokens[k])
            k += 1
            continue
        line, closes = tokens[k].line, end_of(tokens, k, "[", "]")
        starts = k - 2                                      # a = [   or other.a = [
        if k > 3 and is_symbol(tokens[k - 3], "."):
            starts = k - 4
        before = tokens[starts - 1]
        home, name = str(tokens[starts].text) if starts == k - 4 else file, str(tokens[k - 2].text)
        begins, ends = function_around(tokens, k)
        in_function = begins < k < ends and tokens[begins].text == "def"
        is_line = before.kind == "newline" or is_symbol(before, "{") or is_symbol(before, "}")
        if not in_function or not is_line or name not in memories.get(home, ()) or has_own(tokens, begins, ends, str(tokens[starts].text)):
            raise wrong(file, line, GOES_IN)
        sides, holds = memories[home][name]
        if len(sides) != 2:
            raise wrong(file, line, GOES_IN)
        if holds not in TABLE_TYPES:
            raise wrong(file, line, f"a matrix has double, float or int in it, and '{name}' holds {holds}")
        after = tokens[closes + 1]
        if after.kind not in ("newline", "end") and not is_symbol(after, "}"):
            raise wrong(file, line, "a matrix is the whole right side of its line, so nothing comes behind its ]")
        if closes == k + 1:
            raise wrong(file, line, LIST)
        rows = rows_of(file, tokens, k, closes)
        for at, row in enumerate(rows):
            if len(row) != len(rows[0]):
                raise wrong(file, line, f"each row of a matrix has as many numbers: the first has {len(rows[0])}, and row {at + 1} has {len(row)}")
        if [len(rows), len(rows[0])] != sides:
            raise wrong(file, line, f"'{name}' is {sides[0]} by {sides[1]}, and this matrix is {len(rows)} by {len(rows[0])}")
        target = tokens[starts:k - 1]
        del out[-(k - starts):]
        made[0] += 1
        types.add(holds)
        flat = [(i, j, a, b) for i, row in enumerate(rows) for j, (a, b) in enumerate(row)]
        for n, (_, _, a, b) in enumerate(flat):
            out += [Token("name", f"matrix_{made[0]}_{n + 1}", line), Token("symbol", "=", line), Token("name", f"as_it_is_{holds}", line), Token("symbol", "(", line),
                    *tokens[a:b], Token("symbol", ")", line), Token("newline", "end of line", line)]
        for n, (i, j, _, _) in enumerate(flat):
            if n:
                out.append(Token("newline", "end of line", line))
            out += [*target, Token("symbol", ".", line), Token("int", str(i), line), Token("symbol", ".", line), Token("int", str(j), line),
                    Token("symbol", "=", line), Token("name", f"matrix_{made[0]}_{n + 1}", line)]
        k = closes + 1
    last = out.pop()
    for kind in sorted(types):
        for kind_, text in (("keyword", "def"), ("name", f"as_it_is_{kind}"), ("symbol", "("), ("name", kind), ("name", "it"), ("symbol", ")"), ("symbol", "->"), ("name", kind),
                            ("symbol", "{"), ("keyword", "return"), ("name", "it"), ("symbol", "}"), ("newline", "end of line")):
            out.append(Token(kind_, text, last.line))
    return out + [last]


def rows_of(file, tokens, opens, closes):
    """[[(where a number begins, where it ends)]], for each row"""
    rows, begins, deep = [[]], opens + 1, 0
    for k in range(opens + 1, closes + 1):
        deep += is_symbol(tokens[k], "(") - is_symbol(tokens[k], ")")
        if k == closes or deep == 0 and (is_symbol(tokens[k], ",") or is_symbol(tokens[k], ";")):
            if k == begins:
                raise wrong(file, tokens[k].line, "a matrix has a number in each place, like [0, 1; 2, 3]")
            rows[-1].append((begins, k))
            begins = k + 1
            if is_symbol(tokens[k], ";"):
                rows.append([])
    return rows
