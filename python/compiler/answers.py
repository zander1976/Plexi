"""A function that changes memory may give something back, if it says so:   def take_bits(int n) changes -> int { ... return v }     n = take_bits(3)

Words in, words out, right behind leibniz.py. What it gives back goes through memory of its own file, as you would write it by hand:

    memory { take_bits_gives_ = int }
    def take_bits(int n) { ... take_bits_gives_ = v }
    take_bits(3)
    n = take_bits_gives_

So behind this it is a function that changes memory like any other, with the same rules for who may call it and where. What is left to look after
here is that its call is the whole right side of a line: then nothing else on that line can be worked out before or after it. A name that ends with _
cannot be written by anybody, so nobody else has it. selfhost/answers.plexi does the same, with the same words for what is wrong."""
from .errors import CompileError
from .lexer import Token, in_place_of

WORDS = ("name", "keyword")
NOT_IN = ("each", "memory", "layout", "outside")        # blocks where such a line cannot stand


def is_symbol(token, text):
    return token.kind == "symbol" and token.text == text


def is_word(token, text):
    return token.kind in WORDS and token.text == text


def alone(name):
    return f"'{name}' changes memory and gives something back, so its call is the whole right side of a line of its own: n = {name}(...). " \
           "Never in more maths, a where, an each, a promise, a slope, a sum or another call"


def closing(tokens, k):
    """The ) or } of what opens at k, or the last token"""
    opens, deep = tokens[k].text, 0
    closes = ")" if opens == "(" else "}"
    while tokens[k].kind != "end":
        deep += is_symbol(tokens[k], opens) - is_symbol(tokens[k], closes)
        if deep == 0:
            break
        k += 1
    return k


def take_answers(files):
    if not any(is_word(a, "changes") and is_symbol(b, "->") for tokens in files.values() for a, b in zip(tokens, tokens[1:])):
        return files
    known, out = {"files": {str(file) for file in files}}, {}
    for work in (declared, rewritten):             # first who says it, in all files
        for file, tokens in files.items():
            try:
                out[file] = work(tokens, file, known)
            except CompileError as error:
                error.file = file
                raise
    return out


def declared(tokens, file, known):
    """In known come {(file, name): the words of its type}"""
    plain = set()
    for at, token in enumerate(tokens[:-3]):
        if not (is_word(token, "def") and tokens[at + 1].kind in WORDS and is_symbol(tokens[at + 2], "(")):
            continue
        name, k = str(tokens[at + 1].text), closing(tokens, at + 2) + 1
        if k + 1 >= len(tokens) or not (is_word(tokens[k], "changes") and is_symbol(tokens[k + 1], "->")):
            plain.add(name)
        else:
            opens = k + 2
            while tokens[opens].kind not in ("newline", "end") and not is_symbol(tokens[opens], "{"):
                opens += 1
            if not is_symbol(tokens[opens], "{") or opens == k + 2:
                raise CompileError(token.line, f"'{name}' says changes ->, and then comes what it gives back and a {{")
            kind = tokens[k + 2:opens]
            if is_word(kind[0], "text"):
                raise CompileError(token.line, "returning text is not built yet")
            if [str(t.text) for t in known.setdefault((file, name), kind)] != [str(t.text) for t in kind]:
                raise CompileError(token.line, f"there are two '{name}' that say changes ->, and they give back different things. Give one of them another name")
        if name in plain and (file, name) in known:
            raise CompileError(token.line, f"there are two '{name}', and only one says changes ->. Give one of them another name")


def called(tokens, k, file, known):
    """(file, name) if the word at k is a call of such a function, or its slope"""
    if tokens[k].kind not in WORDS or not (is_symbol(tokens[k + 1], "(") or is_symbol(tokens[k + 1], "'")):
        return None
    name = str(tokens[k].text)
    if k > 1 and is_symbol(tokens[k - 1], ".") and not (k > 2 and is_symbol(tokens[k - 3], ".")) and (str(tokens[k - 2].text), name) in known:
        return str(tokens[k - 2].text), name                                # bits.take(3)
    is_other = k > 1 and is_symbol(tokens[k - 1], ".") and str(tokens[k - 2].text) in known["files"]
    if (file, name) not in known or is_other or k and (is_word(tokens[k - 1], "def") or is_word(tokens[k - 1], "announce") or k > 1 and is_word(tokens[k - 2], "tell")):
        return None
    return file, name


def is_place(tokens):
    """n, orcs.i.health or by_size.(4 + k)"""
    if not tokens or tokens[0].kind not in WORDS:
        return False
    k = 1
    while k < len(tokens):
        if not is_symbol(tokens[k], ".") or k + 1 >= len(tokens):
            return False
        k = closing(tokens, k + 1) + 1 if is_symbol(tokens[k + 1], "(") else k + 2
    return True


def rewritten(tokens, file, known):
    out, blocks, made = [], [], set()
    begins, came = 0, 0                     # where this line begins: in tokens, and in out
    body = None                             # of a function that says it: (its name, where its last line begins, where it ends)
    k, deep = 0, 0
    while k < len(tokens):
        token = tokens[k]
        who = called(tokens, k, file, known)
        if who:
            first = k if tokens[k - 1].text != "." or k == begins else k - 2
            ends = closing(tokens, k + 1) + 1 if is_symbol(tokens[k + 1], "(") else len(tokens)
            is_alone = ends < len(tokens) and (tokens[ends].kind in ("newline", "end") or is_symbol(tokens[ends], "}")) and blocks and \
                not any(word in NOT_IN for word in blocks) and first > begins and is_symbol(tokens[first - 1], "=") and is_place(tokens[begins:first - 1]) and \
                not any(called(tokens, i, file, known) for i in [*range(begins, first), *range(k + 1, ends)])
            if not is_alone:
                raise CompileError(token.line, alone(who[1]))
            del out[came:]
            out += tokens[first:ends] + [Token("newline", "end of line", token.line)] + tokens[begins:first] + tokens[first:k]
            out.append(Token("name", f"{who[1]}_gives_", token.line))
            k = ends
            continue
        if is_word(token, "def") and not blocks and k == begins and (file, str(tokens[k + 1].text)) in known:
            name = str(tokens[k + 1].text)
            closes = closing(tokens, k + 2)
            if is_word(tokens[closes + 1], "changes"):
                opens = closes + 3
                while not is_symbol(tokens[opens], "{"):
                    opens += 1
                if name not in made:                # two with one name share it
                    made.add(name)
                    out += [Token("keyword", "memory", token.line), Token("symbol", "{", token.line), Token("name", f"{name}_gives_", token.line),
                            Token("symbol", "=", token.line), *tokens[closes + 3:opens], Token("symbol", "}", token.line), Token("newline", "end of line", token.line)]
                body = name, last_line(tokens, opens), closing(tokens, opens)
                if not is_word(tokens[body[1]], "return"):
                    raise CompileError(token.line, f"'{name}' must end with a return")
                out += tokens[k:closes + 1]
                blocks.append("def")
                out.append(tokens[opens])
                k = begins = opens + 1
                came = len(out)
                continue
        if body and is_word(token, "return") and token.kind == "keyword" and k == begins:
            if k != body[1]:
                raise CompileError(token.line, "return must be the last line")
            out += [Token("name", in_place_of(token.text, f"{body[0]}_gives_"), token.line), Token("symbol", "=", token.line)]
            k += 1
            continue
        if body and is_word(token, "result") and is_word(tokens[begins], "promises") and not is_symbol(tokens[k - 1], "."):
            token = Token("name", f"{body[0]}_gives_", token.line)
        out.append(token)
        deep += is_symbol(token, "(") - is_symbol(token, ")")
        k += 1
        if deep <= 0 and (token.kind == "newline" or is_symbol(token, "{") or is_symbol(token, "}")):
            if is_symbol(token, "{"):
                blocks.append(str(tokens[begins].text))
            elif is_symbol(token, "}") and blocks:
                blocks.pop()
                body = body if blocks else None
            begins, came = k, len(out)
    return out


def last_line(tokens, opens):
    """Where the last line of this block begins"""
    last = k = opens + 1
    deep, is_new = 0, True
    ends = closing(tokens, opens)
    while k < ends:
        token = tokens[k]
        if token.kind == "newline":
            is_new = is_new or deep == 0
        else:
            if is_new and deep == 0:
                last, is_new = k, False
            deep += (is_symbol(token, "{") or is_symbol(token, "(")) - (is_symbol(token, "}") or is_symbol(token, ")"))
        k += 1
    return last
