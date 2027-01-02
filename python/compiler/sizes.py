"""How many there are in memory may come from constants: cells = most * games cell, room for longest + 1 float, room for model.size float.

That is worked out before anything else, words in, words out: the size becomes one whole number, so the rest of the compiler only ever sees
`cells = 73728 cell`. A size is whole numbers and int constants with * + and -, and * goes first. A name is the file's own constant, or else the
only one there is with that name; model.size is the constant size of the file model. selfhost/compile.plexi does the same in read_size.
"""
from .errors import CompileError
from .lexer import Token
from .homes import take_homes
from .text_constants import with_text_constants
from .worked_out import with_constants_worked_out

TYPES_BEHIND = ("name", "keyword")
TYPE_WORDS = {"float", "int", "double", "int64", "vec3", "vec4", "mat4", "byte", "short", "ushort", "bool", "text"}


def constants_of(words):
    """{file: {name: (value, kind)}} for every `constant name = number` and `constant name = bit(n)`"""
    found = {}
    for file, tokens in with_constants_worked_out(words, lenient=True).items():
        own = found.setdefault(file, {})
        for i, t in enumerate(tokens):
            if not (t.kind == "keyword" and t.text == "constant" and (i == 0 or tokens[i - 1].kind == "newline")):
                continue
            if i + 3 >= len(tokens) or tokens[i + 2].text != "=":
                continue
            name, k = tokens[i + 1].text, i + 3
            if tokens[k].text == "bit" and k + 2 < len(tokens) and tokens[k + 1].text == "(" and tokens[k + 2].kind == "int":
                own[name] = (1 << int(tokens[k + 2].text), "int")
                continue
            sign = 1
            if tokens[k].text == "-":
                sign, k = -1, k + 1
            if tokens[k].kind == "int":
                value = sign * int(tokens[k].text)
                own[name] = (value, "int" if -BIGGEST - 1 <= value <= BIGGEST else "int64")
            elif tokens[k].kind == "float":
                own[name] = (None, "float")
    return found


def is_size_start(tokens, i):
    """Is what comes at i a size? A number is. A name is when * + - . or the name of a type comes behind it: `cells = most cell`"""
    t = tokens[i]
    if t.kind == "int":
        return True
    if t.kind != "name" or i + 1 >= len(tokens) or t.text in TYPE_WORDS:     # `x = float m` is a float in metres, not a count of float
        return False
    after = tokens[i + 1]
    return after.text in ("*", "+", "-", ".") and after.kind == "symbol" or after.kind in TYPES_BEHIND


def read_size(tokens, i, file, constants, lenient=False):
    """The size that begins at i: (its value, where it ends)"""
    total, term, sign, line = 0, 1, 1, tokens[i].line
    while True:
        t = tokens[i]
        if t.kind == "int":
            value, i = int(t.text), i + 1
        elif t.kind == "name":
            if i + 2 < len(tokens) and tokens[i + 1].text == "." and tokens[i + 2].kind == "name" and (tokens[i].text in constants or lenient):
                place, name, i = constants.get(t.text, {}), tokens[i + 2].text, i + 3
                if name not in place and lenient:
                    place = {name: (1, "int")}
                if name not in place:
                    raise CompileError(t.line, f"{t.text} has no constant {name}, and a count is a number or a constant")
                value, kind = place[name]
            else:
                name, i = t.text, i + 1
                if name in constants.get(file, {}):
                    value, kind = constants[file][name]
                else:
                    elsewhere = [place[name] for place in constants.values() if name in place] or ([(1, "int")] if lenient else [])
                    if len(elsewhere) != 1:
                        raise CompileError(t.line, f"a count is a number or a constant, and there is no constant {name}" if not elsewhere else
                                           f"there is a constant {name} in more than one file, so say which: like model.{name}")
                    value, kind = elsewhere[0]
            if kind != "int" and lenient:
                value, kind = 1, "int"
            if kind == "int64":
                raise CompileError(t.line, f"a count is an int, and {name} does not fit in one")
            if kind != "int":
                raise CompileError(t.line, f"a count is a whole number, and {name} is not")
        else:
            raise CompileError(t.line, "a count is a number or a constant, like 20 or most * 2")
        term *= value
        if tokens[i].text == "*" and tokens[i].kind == "symbol":
            i += 1
            continue
        total += sign * term
        term = 1
        if tokens[i].text in ("+", "-") and tokens[i].kind == "symbol":
            sign = 1 if tokens[i].text == "+" else -1
            i += 1
            continue
        if total < 0 and lenient:
            total = 0
        if total < 0:
            raise CompileError(line, "a count cannot be below 0")
        return total, i


BIGGEST = 2147483647


def is_setting(tokens, i):
    """constant pictures.most_dots = 1920 * 1080: main sets a constant of another file"""
    return (tokens[i].kind == "keyword" and tokens[i].text == "constant" and (i == 0 or tokens[i - 1].kind == "newline") and i + 4 < len(tokens)
            and tokens[i + 2].text == "." and tokens[i + 2].kind == "symbol")


def setting_value(tokens, i):
    """The whole numbers with * + and - behind the = of a setting at i: (value, where the line ends)"""
    line = tokens[i].line
    if tokens[i + 4].text != "=" or tokens[i + 1].kind not in TYPES_BEHIND or tokens[i + 3].kind not in TYPES_BEHIND:
        raise CompileError(line, "main sets a constant of another file like this: constant pictures.most_dots = 1920 * 1080")
    k, total, term, sign = i + 5, 0, 1, 1
    while True:
        t = tokens[k]
        if t.kind != "int":
            raise CompileError(line, "a constant of another file is set to whole numbers with * + and -, like 1920 * 1080")
        value = int(t.text)
        if value > BIGGEST or (value > 0 and term > BIGGEST // value):
            raise CompileError(line, "this does not fit in an int")
        term *= value
        k += 1
        if tokens[k].text == "*" and tokens[k].kind == "symbol":
            k += 1
            continue
        total += sign * term
        term = 1
        if total > BIGGEST or total < -BIGGEST:
            raise CompileError(line, "this does not fit in an int")
        if tokens[k].text in ("+", "-") and tokens[k].kind == "symbol":
            sign = 1 if tokens[k].text == "+" else -1
            k += 1
            continue
        if tokens[k].kind not in ("newline", "end"):
            raise CompileError(line, "a constant of another file is set to whole numbers with * + and -, like 1920 * 1080")
        return total, k


def settings_from_main(words):
    """constant pictures.most_dots = 1920 * 1080 in main: the constant most_dots of pictures is that, also where it says how big its memory
    is. Words in, words out, before anything else: the line goes, and the number of the constant in its own file is the new one. Only main can,
    and only for a constant that is a plain whole number. selfhost/compile.plexi (set_from_main) does the same"""
    made = dict(words)
    tokens = words.get("main", [])
    out, i = [], 0
    while i < len(tokens):
        if not is_setting(tokens, i):
            out.append(tokens[i])
            i += 1
            continue
        try:
            value, end = setting_value(tokens, i)
        except CompileError as error:
            error.file = "main"
            raise
        if value < 0:
            error = CompileError(tokens[i].line, "a constant of another file is set to a whole number of 0 or more")
            error.file = "main"
            raise error
        other, name, line = tokens[i + 1].text, tokens[i + 3].text, tokens[i].line
        theirs = made.get(other) if other != "main" else None
        found = None
        for k, t in enumerate(theirs or []):
            if (t.kind == "keyword" and t.text == "constant" and (k == 0 or theirs[k - 1].kind == "newline") and k + 4 < len(theirs)
                    and theirs[k + 1].text == name and theirs[k + 2].text == "=" and theirs[k + 3].kind == "int" and theirs[k + 4].kind in ("newline", "end")):
                found = k + 3
        if found is None:
            error = CompileError(line, "that file has no constant of this name that is a plain whole number, so main cannot set it" if theirs is not None else
                                 "there is no file with this name, with a constant to set")
            error.file = "main"
            raise error
        made[other] = theirs[:found] + [Token("int", str(value), theirs[found].line)] + theirs[found + 1:]
        i = end                         # the newline stays
    if "main" in made:
        made["main"] = out
    for file, tokens in words.items():
        for i in range(len(tokens)):
            if is_setting(tokens, i) and file != "main":
                error = CompileError(tokens[i].line, "only main can set a constant of another file")
                error.file = file
                raise error
    return made


def without_settings(tokens):
    """One file alone, for an editor: what main sets is left out"""
    out, i = [], 0
    while i < len(tokens):
        if is_setting(tokens, i):
            while i < len(tokens) and tokens[i].kind not in ("newline", "end"):
                i += 1
            continue
        out.append(tokens[i])
        i += 1
    return out


def sizes_from_constants(words, same=None, said=None):
    """words: {file: tokens}. The same, with every size in memory made of constants as one whole number. same and said are for an editor: the words
    that became another name, and the names that became a text"""
    words = settings_from_main(take_homes(words, same))                 # main first: what is worked out from its number comes out right too
    words = with_constants_worked_out(with_text_constants(words, said))
    constants = constants_of(words)
    made = {}
    for file, tokens in words.items():
        try:
            made[file] = sizes_in(tokens, file, constants)
        except CompileError as error:
            error.file = file
            raise
    return made


def sizes_in(tokens, file, constants, lenient=False):
    if True:
        out, i, depth, in_memory = [], 0, 0, False
        while i < len(tokens):
            t = tokens[i]
            if t.kind == "keyword" and t.text == "memory" and depth == 0:
                in_memory = True
            if t.text == "{" and t.kind == "symbol":
                depth += 1
            elif t.text == "}" and t.kind == "symbol":
                depth -= 1
                if depth == 0:
                    in_memory = False
            # name = [room for | inbox for] SIZE [by SIZE]* type, on a line of its own inside memory { }
            begins = in_memory and depth == 1 and t.text == "=" and i > 0 and tokens[i - 1].kind in ("name", "keyword") and (i < 2 or tokens[i - 2].kind == "newline" or tokens[i - 2].text == "{")
            if not begins:
                out.append(t)
                i += 1
                continue
            out.append(t)
            i += 1
            if tokens[i].text in ("room", "inbox") and tokens[i + 1].text == "for":
                out += tokens[i:i + 2]
                i += 2
                must = True
            else:
                must = False
            while True:
                if not (must or is_size_start(tokens, i)):
                    break
                if tokens[i].kind == "int" and not (tokens[i + 1].text in ("*", "+", "-") and tokens[i + 1].kind == "symbol"):
                    out.append(tokens[i])            # a plain number stays as it was
                    i += 1
                else:
                    if tokens[i].kind not in ("int", "name"):
                        break                        # the parser says what is wrong
                    line = tokens[i].line
                    value, i = read_size(tokens, i, file, constants, lenient)
                    out.append(Token("int", str(value), line))
                if tokens[i].text == "by" and tokens[i].kind in TYPES_BEHIND:
                    out.append(tokens[i])
                    i += 1
                    must = True
                    continue
                break
        return out
