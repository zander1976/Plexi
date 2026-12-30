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
            out[file] = one_file(tokens, memories[file], layouts, same)
        except CompileError as error:
            error.file = file
            raise
    return out


def one_file(tokens, memories, layouts, same):
    out, at = [], 0
    while at < len(tokens):
        token = tokens[at]
        if is_mark(token):
            raise CompileError(token.line, "a ' says how fast something changes, and that only means something in an each with a time: each cars as it for 0.01 { place' = speed }")
        if token.text == "each" and token.kind == "name" and begins_line(tokens, at) and is_name(tokens[at + 1]):
            opens, time = header(tokens, at)
            if time:
                closes = end_of(tokens, opens)
                out += tokens[at:time] + steps(tokens, at, time, opens, closes, memories, layouts, same)
                at = closes
                continue
        out.append(token)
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
        raise CompileError(tokens[time].line, "after the time comes what happens: each cars as it for 0.01 { place' = speed }")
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


def steps(tokens, at, time, opens, closes, memories, layouts, same):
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
        if is_name(token) and token.text == group and token.text != item and not (tokens[k - 1].text == "." and tokens[k - 1].kind == "symbol"):
            raise CompileError(token.line, f"while one of {group} takes its step the others stand still, so that would be a bit wrong. Look at them in an each before this one, and keep what you need")
        if is_first and token.kind != "text" and token.text in ONCE and tokens[k + 1].text != "=":
            raise CompileError(token.line, "every step is tried four times, so this would happen four times. Do it in an each of its own")
        if is_first and is_name(token) and (token.text in fields or token.text == item) and tokens[k + 1].text in ("=", ".") and not is_mark(tokens[k + 3]):
            raise CompileError(token.line, f"every step is tried four times, so {token.text} would change four times. Say how fast it changes ({token.text}' = ...), or do it in an each of its own")
        body.append(token)
    if not names:
        raise CompileError(line, "this each has a time, so it has to say how fast something changes: place' = speed")
    end = tokens[closes].line
    out = said("{\nrate_time = ", line)[:-1] + tokens[time + 1:opens] + said("\n", line)[:1]
    for name, word in names.items():
        out += said(f"first_of_{name} = ", line)[:-1] + [word] + \
            said(f"\nrate_of_{name} = first_of_{name} * 0\nsum_of_{name} = rate_of_{name}", line)
    out += said("count rate_try below 4 {\nrate_part = rate_time * 0.5\nrate_weight = 2.0\nwhen rate_try == 0 { rate_part = 0 }\nwhen rate_try == 3 { rate_part = rate_time }\n"
                "when rate_try == 0 or rate_try == 3 { rate_weight = 1 }", line)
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
