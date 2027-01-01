"""Step 1a: how fast things change, and somebody else takes the steps:

    each cars as it for 0.01 {
        push   = 0 - stiffness * it.place - damping * it.speed
        place' = it.speed
        speed' = push / mass
    }

place' is how fast place changes. In a book it is a dot above the x. One simple step, place + place' * 0.01, is always a bit wrong, and with a stiff
spring it flies away. So the body is asked four times: now, twice in the middle, and at the end. The best mix of those four is the step (Runge-Kutta).
In between, place and speed are what is tried, so the body itself says nothing special. Words in, words out:

    each cars as it {
        rate_time = 0.01
        first_of_place = place                  and the same for speed
        rate_of_place = place * 0
        sum_of_place = rate_of_place
        count rate_try below 4 {
            rate_part = rate_time * 0.5         0 the first time, and all of it the last time
            rate_weight = 2.0                   1 the first and the last time
            place = first_of_place + rate_of_place * rate_part
            rate_of_place = first_of_place * 0
            ... the body, and in there place' is rate_of_place
            sum_of_place = sum_of_place + rate_of_place * rate_weight
        }
        place = first_of_place + sum_of_place * (rate_time / 6)
    }

And if they pull each other, like the balls of a rope, all of them have to try at the same moment. That is so if the body looks at its own group, or calls a function that
does. Then what is tried is written in the group itself, and what has to be kept is in a memory next to it, one row for each of them:

    each rated_beads_0 as rated_it at rate_row { kept_first_place = beads.rate_row.place ... }
    count rate_try below 4 {
        each beads as it at rate_row { place = <first> + <rate> * rate_part }           everybody goes to where it would be
        each rated_beads_0 as rated_it at rate_row { it = beads.rate_row ... the body ... }     and only then everybody says how fast it changes
    }
    each beads as it at rate_row { place = <first> + <sum> * (rate_time / 6) }

Nobody behind this knows about it, so it runs on all cores and on the GPU like every other each. selfhost/rates.plexi does the same job in plexi itself."""
from .errors import CompileError
from .lexer import Token, lex

SMOOTH = ("float", "vec3", "vec4")
ONCE = ("add", "tell", "announce", "spill")


def is_mark(token):
    return token.kind == "symbol" and token.text == "'"


def is_name(token):
    return token.kind in ("name", "keyword")


def begins_line(tokens, at):
    return at == 0 or tokens[at - 1].kind == "newline" or tokens[at - 1].kind == "symbol" and tokens[at - 1].text in ("{", "}")


def said(text, line):
    return [Token(t.kind, t.text, line) for t in lex(text)[:-1]]


def take_steps(files, look_around, same):
    if not any(is_mark(t) or t.text == "each" for tokens in files.values() for t in tokens):
        return files
    memories, layouts = look_around(files)
    out = {}
    for file, tokens in files.items():
        try:
            out[file] = one_file(tokens, memories[file], layouts, same, files, file)
        except CompileError as error:
            error.file = file
            raise
    return out


def one_file(tokens, memories, layouts, same, files, file):
    out, at, more = [], 0, []                       # more: the memories that are needed next to a group
    given = {}                                      # the groups that the function we are in was given: def step(many cart all, float dt)
    while at < len(tokens):
        token = tokens[at]
        if token.kind == "keyword" and token.text == "def":
            given = groups_given(tokens, at)
        if is_mark(token):
            raise CompileError(token.line, "a change in time, d place / dt or place', is only in an each with a time: each cars as it for 0.01 { d place / dt = speed }. For the slope of a function write d f(x) / d x")
        if token.text == "each" and token.kind == "name" and begins_line(tokens, at) and is_name(tokens[at + 1]):
            opens, time = header(tokens, at)
            if time:
                closes = end_of(tokens, opens)
                body, names, fields, kind = read_body(tokens, at, time, opens, closes, {**memories, **given}, layouts, same)
                if looks_at_own(tokens, at, opens, closes, files, file):
                    if tokens[at + 1].text in given:
                        raise CompileError(token.line, f"{tokens[at + 1].text} was given to this function, and its rows cannot pull each other yet. Do it in the file that has the memory")
                    out += together(tokens, at, time, opens, closes, body, names, fields, kind, more, file)
                else:
                    out += tokens[at:time] + steps(tokens, time, opens, closes, body, names)
                at = closes
                continue
        out.append(token)
        at += 1
    for text in more:
        out[-1:-1] = said(text, out[-1].line)
    return out


def groups_given(tokens, at):
    """{name: ("", its type)} for each `many cart name` between the ( and ) of this def"""
    out = {}
    while tokens[at].kind != "end" and tokens[at].text != ")":
        if tokens[at].text == "many" and is_name(tokens[at + 1]) and is_name(tokens[at + 2]):
            out[tokens[at + 2].text] = ("", tokens[at + 1].text)
        at += 1
    return out


def header(tokens, at):
    """Where its { is, and where it says `for`, or 0"""
    time = 0
    while tokens[at].kind != "end" and not (tokens[at].kind == "symbol" and tokens[at].text == "{") and tokens[at].kind != "newline":
        if tokens[at].kind == "keyword" and tokens[at].text == "for" and not time:
            time = at
        at += 1
    if time and tokens[at].text != "{":
        raise CompileError(tokens[time].line, "after the time comes what happens: each cars as it for 0.01 { d place / dt = speed }")
    return at, time


def end_of(tokens, opens):
    deep, at = 0, opens
    while tokens[at].kind != "end":
        if tokens[at].kind == "symbol":
            deep += {"{": 1, "}": -1}.get(tokens[at].text, 0)
            if deep == 0:
                return at
        at += 1
    raise CompileError(tokens[opens].line, "this { has no }")


def read_body(tokens, at, time, opens, closes, memories, layouts, same):
    """The body with rate_of_place for place'. And what changes, and what fields there are"""
    line = tokens[at].line
    group = tokens[at + 1].text
    item = tokens[at + 3].text if tokens[at + 2].text == "as" else ""
    kind = memories.get(group, ("", ""))[1]
    fields = {} if kind in SMOOTH else layouts.get(kind, {})
    if time + 1 == opens:
        raise CompileError(line, "for how long? each cars as it for 0.01 { place' = speed }")
    names, body = {}, []                            # names: {what changes: the word where it says that first}
    for k in range(opens + 1, closes):
        token = tokens[k]
        is_first = begins_line(tokens, k)
        if is_mark(token):
            continue
        if is_name(token) and is_mark(tokens[k + 1]):
            name = token.text
            if tokens[k - 1].text == "." and tokens[k - 1].kind == "symbol":
                raise CompileError(token.line, f"only the whole field has a ': {name}' and not something.{name}'")
            if is_first and tokens[k + 2].text == "=":
                mine = kind if name == item and not fields else fields.get(name)
                if mine is None:
                    raise CompileError(token.line, f"{kind or group} has no field '{name}', so it cannot say how fast that changes")
                if mine not in SMOOTH:
                    raise CompileError(token.line, f"'{name}' is {mine}, and only float, vec3 and vec4 can change a little at a time")
                if name in names:
                    same.append((token.text, names[name].text))
                else:
                    names[name] = token
            elif name not in names:
                raise CompileError(token.line, f"{name}' is not known yet. Say what it is above this line")
            else:
                same.append((token.text, names[name].text))
            body += said(f"rate_of_{name}", token.line)[:1]
            continue
        if is_first and token.kind != "text" and token.text in ONCE and tokens[k + 1].text != "=":
            raise CompileError(token.line, "every step is tried four times, so this would happen four times. Do it in an each of its own")
        if is_first and is_name(token) and (token.text in fields or token.text == item) and tokens[k + 1].text in ("=", ".") and not is_mark(tokens[k + 3]):
            raise CompileError(token.line, f"every step is tried four times, so {token.text} would change four times. Say how fast it changes ({token.text}' = ...), or do it in an each of its own")
        body.append(token)
    if not names:
        raise CompileError(line, "this each has a time, so it has to say how fast something changes: place' = speed")
    return body, names, fields, kind


TRY = ("rate_part = rate_time * 0.5\nrate_weight = 2.0\nwhen rate_try == 0 { rate_part = 0 }\nwhen rate_try == 3 { rate_part = rate_time }\n"
       "when rate_try == 0 or rate_try == 3 { rate_weight = 1 }")


def steps(tokens, time, opens, closes, body, names):
    """Everybody alone: one each, with four tries in it"""
    line, end = tokens[time].line, tokens[closes].line
    out = said("{\nrate_time = ", line)[:-1] + tokens[time + 1:opens] + said("\n", line)[:1]
    for name, word in names.items():
        out += said(f"first_of_{name} = ", line)[:-1] + [word] + \
            said(f"\nrate_of_{name} = first_of_{name} * 0\nsum_of_{name} = rate_of_{name}", line)
    out += said("count rate_try below 4 {\n" + TRY, line)
    for name in names:
        out += said(f"{name} = first_of_{name} + rate_of_{name} * rate_part", line)
    for name in names:
        out += said(f"rate_of_{name} = first_of_{name} * 0", line)
    out += said("\n", line)[:1] + body + said("\n", end)[:1]
    for name in names:
        out += said(f"sum_of_{name} = sum_of_{name} + rate_of_{name} * rate_weight", end)
    out += said("}", end)
    for name in names:
        out += said(f"{name} = first_of_{name} + sum_of_{name} * (rate_time / 6)", end)
    return out


def looks_at_own(tokens, at, opens, closes, files, file):
    """Does the body look at others of its group? Also in a function that it calls, and in one that that one calls"""
    group, item = tokens[at + 1].text, tokens[at + 3].text if tokens[at + 2].text == "as" else ""
    if group == item:
        return False
    starts = {(name, words[k + 1].text): k for name, words in files.items() for k in range(len(words) - 2)
              if words[k].kind == "keyword" and words[k].text == "def" and words[k + 2].text == "("}
    waiting, seen = [(file, opens, closes)], set()
    while waiting:
        here, first, last = waiting.pop()
        words = files[here]
        for k in range(first, last):
            if not is_name(words[k]):
                continue
            is_behind = words[k - 1].text == "." and words[k - 1].kind == "symbol"
            if words[k].text == group and (here == file and not is_behind or is_behind and words[k - 2].text == file):
                return True
            called = (words[k - 2].text if is_behind else here, words[k].text)
            if words[k + 1].text == "(" and called in starts and called not in seen:
                seen.add(called)
                begins = starts[called]
                while files[called[0]][begins].text != "{":
                    begins += 1
                waiting.append((called[0], begins, end_of(files[called[0]], begins)))
    return False


def how_many(tokens, group):
    """(how many there are or fit in, is it on the GPU). From where the memory is made"""
    inside = deep = 0
    for k, token in enumerate(tokens):
        if token.kind == "symbol" and token.text in "{}":
            deep += 1 if token.text == "{" else -1
            inside = inside and deep > 0
        elif deep == 0 and token.kind == "keyword" and token.text == "memory":
            inside = True
        elif inside and deep == 1 and token.text == group and tokens[k + 1].text == "=" and begins_line(tokens, k):
            many, on_gpu, k = 1, False, k + 2
            while tokens[k].kind not in ("newline", "end") and tokens[k].text != "}":
                if tokens[k].kind == "int" and many == 1:
                    many = int(tokens[k].text)
                on_gpu = on_gpu or tokens[k].text == "gpu"
                k += 1
            return many, on_gpu
    return 1, False


def together(tokens, at, time, opens, closes, body, names, fields, kind, more, file):
    """Everybody at the same moment"""
    line, end = tokens[at].line, tokens[closes].line
    group = tokens[at + 1].text
    item = tokens[at + 3].text if tokens[at + 2].text == "as" else "rate_it"
    k = at + (4 if tokens[at + 2].text == "as" else 2)
    row = "rate_row"
    if tokens[k].text == "and":
        raise CompileError(line, f"while {group} pull each other, there can be no second list next to them. Ask for it with a number: at i")
    if tokens[k].text == "at":
        row, k = tokens[k + 1].text, k + 2
    where = tokens[k + 1:time] if tokens[k].text == "where" else []
    kinds = {name: kind if name == item and not fields else fields[name] for name in names}
    many, on_gpu = how_many(tokens, group)
    mine = f"rated_{group}_{len(more)}"
    more.append(f"\nlayout {mine}_of_{file} {{ {', '.join(f'{t} kept_first_{n}, {t} kept_rate_{n}, {t} kept_sum_{n}' for n, t in kinds.items())} }}\n"
                f"memory {{ {mine} = {many} {mine}_of_{file}, packed by field{', on gpu' * on_gpu}\n}}\n")

    def own(words):
        """A field without anything before it is one of the item. Only in its own each that goes without saying"""
        out = []
        for j, token in enumerate(words):
            is_own = is_name(token) and token.text in fields and token.text != item and not (j and words[j - 1].kind == "symbol" and words[j - 1].text == ".") and words[j + 1:j + 2] and words[j + 1].text != "("
            out += said(f"{item}.", token.line)[:2] + [token] if is_own else [token]
        return out

    is_there = f"{row} < count({group})"
    whole = lambda name: name if fields else item
    value = lambda name: f"{group}.{row}.{name}" if fields else f"{group}.{row}"
    own_value = lambda name: f"{item}.{name}" if fields else item      # so the item is always used, also when nobody asks for it
    out = said("rate_time = ", line)[:-1] + tokens[time + 1:opens] + said("\n", line)[:1]
    real = {w.text: w for w in reversed([*names.values(), *tokens[at + 1:time]])}        # the words as they stand there, so an editor knows what they are
    out += [real.get(w.text, w) for w in said(f"each {mine} as rated_it at {row} where {is_there} {{\n" + "\n".join(f"kept_first_{n} = {value(n)}\nkept_rate_{n} = {value(n)} * 0\nkept_sum_{n} = {value(n)} * 0" for n in names) + "\n}", line)]
    out += said(f"count rate_try below 4 {{\n{TRY}", line)
    out += [real.get(w.text, w) for w in said(f"each {group} as {item} at {row} {{\n", line)] + said("\n".join(f"{whole(n)} = {mine}.{row}.kept_first_{n} + {mine}.{row}.kept_rate_{n} * rate_part" for n in names) + "\n}", line)
    out += [real.get(w.text, w) for w in said(f"each {mine} as rated_it at {row} where {is_there} {{\n{item} = {group}.{row}\n", line)] + said("\n".join(f"rate_of_{n} = {own_value(n)} * 0" for n in names), line)
    if where:
        out += said("when ", line)[:1] + own(where) + said(" {", line)
    out += said("\n", line)[:1] + own(body) + said("\n", end)[:1]
    if where:
        out += said("}", end)
    out += said("\n".join(f"kept_rate_{n} = rate_of_{n}\nkept_sum_{n} = rated_it.kept_sum_{n} + rate_of_{n} * rate_weight" for n in names) + "\n}\n}", end)
    out += said(f"each {group} as {item} at {row} {{\n" + "\n".join(f"{whole(n)} = {mine}.{row}.kept_first_{n} + {mine}.{row}.kept_sum_{n} * (rate_time / 6)" for n in names) + "\n", end)
    return out                                      # its } is the one that was there
