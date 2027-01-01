"""Step 0, before all others: slopes as they are written on paper, as Leibniz wrote them. And a function of one line, def f(float x) -> float = x * x.

    d place / dt = it.speed                 in each ... for: how fast place changes. Short: place' = it.speed
    d cost(3) / d damper                    the slope of cost at 3, by its input damper
    d2 cost(3) / d damper2                  the slope of the slope
    d2 rosen(x, y) / d x d y                by y, and that by x
    d rates(y, t, i) / d y.j                by one number of many: y.j
    d height(place) / d place               with a vec3: the way up
    d mistake / d to_first.is after think() how much each weight matters

Words in, words out. Each becomes the words that the steps behind it have always read, so slopes.py, rates.py, blames.py and pulls.py
change nothing:

    d place / dt                ->  place'
    d cost(3) / d damper        ->  cost'damper(3)
    d2 cost(3) / d damper2      ->  cost'damper'damper(3)
    d2 rosen(x, y) / d x d y    ->  rosen'x'y(x, y)
    d rates(y, t, i) / d y.j    ->  rates'y(y, t, i, j)
    d mistake / d w after ...   ->  mistake'w after ...

`d` followed straight by a name begins a slope: a name behind a name is never Plexi otherwise. `d` alone stays a name like any other. Once the top
has said slope, the `/` and what follows are the bottom, never a division, so `dt` there is never the variable dt. Glued is only for one letter:
`dt`, `dx`. A second slope has `d2` on top and a 2 behind the name at the bottom, as units write powers.

What people write with ' means only a change in time now: `place'` and `place''`. A slope by a name written with ' is refused, and the message
says how it is written now. `./plexi tidy slopes` rewrites old programs.

A function of one line is words too: def f(float x) -> float = x * x  is  def f(float x) -> float { return x * x }. It gives something, so it changes
nothing, and = means "is". selfhost/leibniz.plexi does the same job in plexi itself, with the same words."""
from .errors import CompileError
from .lexer import Token, in_place_of

TYPES = {"float", "int", "double", "int64", "vec3", "vec4", "byte", "short", "ushort", "bool", "many"}
HOW = "a slope is said like this: d cost(3) / d damper, and a change in time d place / dt"


def is_name(token):
    return token.kind in ("name", "keyword")


def is_symbol(token, text):
    return token.kind == "symbol" and token.text == text


def take_leibniz(files):
    if not any(is_symbol(t, "'") or is_symbol(t, "->") or t.kind == "name" and t.text in ("d", "d2") for tokens in files.values() for t in tokens):
        return files
    out = {}
    for step in ("refuse", "rewrite"):             # first what is written the old way, in all files, then the new way
        for file, tokens in files.items():
            try:
                if step == "refuse":
                    for at in range(len(tokens) - 3):
                        if is_name(tokens[at]) and is_symbol(tokens[at + 1], "'"):
                            refuse_prime(tokens, at)
                else:
                    out[file] = rewritten(tokens, 0, len(tokens))
            except CompileError as error:
                error.file = file
                raise
    return out


def closing(tokens, k):
    """The ) of the ( at k"""
    deep = 0
    while tokens[k].kind != "end":
        deep += is_symbol(tokens[k], "(") - is_symbol(tokens[k], ")")
        if deep == 0:
            return k
        k += 1
    raise CompileError(tokens[k].line, "this ( has no )")


def dotted_end(tokens, k):
    """A name with dots behind it that begins at k: where it ends"""
    k += 1
    while is_symbol(tokens[k], ".") and is_name(tokens[k + 1]):
        k += 2
    return k


def begins_slope(tokens, at):
    t = tokens[at]
    if not (t.kind == "name" and t.text in ("d", "d2") and tokens[at + 1].kind == "name"):
        return False
    before = tokens[at - 1] if at else None
    return before is None or not (is_symbol(before, ".") or is_name(before) and before.text in TYPES)


NEVER_BY = {"and", "or", "not", "where", "when", "otherwise", "return", "layout", "memory", "def", "constant", "choose",
            "in", "as", "to", "by", "for", "from"}      # rate'at(...) is a slope by at; x' and (...) is not


def refuse_prime(tokens, at):
    """name' followed by ( or a name is a slope by a name, the old way"""
    t, nxt = tokens[at], tokens[at + 2]
    f = t.text
    if nxt.kind == "name" or nxt.kind == "keyword" and nxt.text not in NEVER_BY and is_symbol(tokens[at + 3], "("):
        why = f"{f}'{nxt.text}: a ' only means a change in time now. Write d {f}(...) / d {nxt.text}, or d {f} / d {nxt.text} after ... for a memory"
    elif is_symbol(nxt, "("):
        why = f"{f}'(...): a ' only means a change in time now. Write d {f}(...) / d and the name of its input"
    elif is_symbol(nxt, "'") and (is_symbol(tokens[at + 3], "(") or tokens[at + 3].kind == "name"):
        why = f"{f}''(...): a ' only means a change in time now. Write d2 {f}(...) / d and the name of its input, with a 2 behind it"
    else:
        return
    raise CompileError(t.line, why + ". ./plexi tidy slopes rewrites it")


def rewritten(tokens, a, b):
    out, at = [], a
    while at < b:
        t = tokens[at]
        if is_symbol(t, "->") and (line := one_line(tokens, at)) is not None:
            gives, ends = line                  # def f(float x) -> float = x * x   is   def f(float x) -> float { return x * x }
            out += tokens[at:gives] + [Token("symbol", "{", tokens[gives].line), Token("keyword", in_place_of(tokens[gives].text, "return"), tokens[gives].line)]
            out += rewritten(tokens, gives + 1, ends) + [Token("symbol", "}", tokens[ends].line)]
            at = ends
            continue
        if begins_slope(tokens, at):
            made = slope(tokens, at)
            if made is not None:
                words, at = made
                out += words
                continue
        out.append(t)
        at += 1
    return out


def one_line(tokens, at):
    """def f(float x) -> float = x * x: where its = is, and the end of its line. None if it has a { as always"""
    k = at + 1
    while tokens[k].kind not in ("newline", "end") and not is_symbol(tokens[k], "{"):
        if is_symbol(tokens[k], "="):
            ends = k + 1
            while tokens[ends].kind not in ("newline", "end"):
                ends += 1
            return k, ends
        k += 1
    return None


def slope(tokens, at):
    """The words of the slope that begins at at, and where it ends. None if it is no slope after all"""
    t = tokens[at]
    line, second = t.line, t.text == "d2"
    top = at + 1
    k = dotted_end(tokens, top)
    top_words = tokens[top:k]
    args = None
    if is_symbol(tokens[k], "("):
        closes = closing(tokens, k)
        args = rewritten(tokens, k + 1, closes)
        k = closes + 1
    if not is_symbol(tokens[k], "/"):
        return None                         # float d m: a unit, not a slope
    k += 1
    b = tokens[k]
    index, path, other = None, None, None
    if second:
        if b.kind == "name" and b.text == "d" and is_name(tokens[k + 1]) and tokens[k + 2].kind == "name" and tokens[k + 2].text == "d" and is_name(tokens[k + 3]):
            by, other, k = tokens[k + 1].text, tokens[k + 3], k + 4           # d2 f(x, y) / d x d y: by y, and that by x
        elif b.kind == "name" and b.text == "dt2":
            by, k = in_place_of(b.text, "t"), k + 1
        elif b.kind == "name" and b.text == "d" and is_name(tokens[k + 1]) and len(tokens[k + 1].text) > 1 and tokens[k + 1].text.endswith("2"):
            by, k = in_place_of(tokens[k + 1].text, tokens[k + 1].text[:-1]), k + 2
        elif b.kind == "name" and len(b.text) == 3 and b.text[0] == "d" and b.text[2] == "2":
            by, k = in_place_of(b.text, b.text[1]), k + 1
        else:
            raise CompileError(line, "a second slope is said like this: d2 cost(3) / d damper2, with a 2 behind the name")
    else:
        if b.kind == "name" and b.text == "d" and is_name(tokens[k + 1]):
            by = tokens[k + 1].text
            ends = dotted_end(tokens, k + 1)
            path = tokens[k + 1:ends]
            k += 2
            if is_symbol(tokens[k], ".") and args is not None:
                if is_symbol(tokens[k + 1], "("):
                    closes = closing(tokens, k + 1)
                    index = tokens[k + 1:closes + 1]
                    k = closes + 1
                elif is_name(tokens[k + 1]) or tokens[k + 1].kind == "int":
                    index = [tokens[k + 1]]
                    k += 2
                if is_symbol(tokens[k], "."):
                    raise CompileError(line, "by one number of many, as d rates(y, t, i) / d y.j: one dot, and which one behind it")
            elif args is None:
                k = ends
        elif b.kind == "name" and len(b.text) == 2 and b.text[0] == "d":
            by, k = in_place_of(b.text, b.text[1]), k + 1
        else:
            raise CompileError(line, HOW)
    name = "".join(str(w.text) for w in top_words)
    mark = Token("symbol", "'", line)
    if args is None:
        if second:
            raise CompileError(line, f"d2 {name} / dt2: a second change in time is not one line. Write d {name} / dt = speed, and d speed / dt = ...")
        if by == "t" and (path is None or len(path) == 1):
            return top_words + [mark], k
        if is_name(tokens[k]) and tokens[k].text == "after":
            return top_words + [mark] + path, k
        shown = "".join(str(w.text) for w in path) if path else by
        raise CompileError(line, f"d {name} / d {shown}: of what? d {name}(...) / d {shown} for a function, or d {name} / d {shown} after think() for a memory")
    by_word = Token("name", by, line) if path is None else path[0]
    words = top_words + [mark, by_word]
    if second:
        words += [mark, other or by_word]
    words.append(Token("symbol", "(", line))
    words += args
    if index is not None:
        if args:
            words.append(Token("symbol", ",", line))
        words += index
    words.append(Token("symbol", ")", line))
    return words, k
