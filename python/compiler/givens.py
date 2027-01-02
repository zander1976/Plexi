"""Step 1, before all others: something given to a function. A function, a file, a layout, or a table:

    def leap(def energy, float q, float p, float dt) -> vec3 { ... energy'p(q, p) ... }
    def learn(file world) { ... world.seen ... }
    def biggest(layout thing, many thing all) -> int { ... }
    def dot(table double p, table double s, int row, int col) -> double { return sum(p.row.j * s.j.col for j below columns(p)) }

    next = physics.leap(spring, q, p, 0.1)

There is nothing that points somewhere. Each call says what it gives, by its name, and that is known before anything runs. So for every
different gift there is a copy of the function, with the name written in where the word was, and the call goes to that copy:

    def leap_with_main_spring(float q, float p, float dt) -> vec3 { ... main.spring'p(q, p) ... }
    next = physics.leap_with_main_spring(q, p, 0.1)

After that it is ordinary Plexi, so every check sees what it always sees: who reads and writes what, slopes, `->`. The function with the words
itself is not there any more: only its copies are. A table is memory with rows and columns, and it can be looked at: in the copy for a, p.row.j is
a.row.j, and lines(p) and columns(p) are its two sides, as numbers. With fill(into a) the function may change it too. Others call this a template, or monomorphisation. Words in, words out.
selfhost/givens.plexi does the same job in plexi itself."""
from .errors import CompileError
from .lexer import Token, in_place_of

KINDS = ("def", "file", "layout")
TABLE_TYPES = ("double", "float", "int")
MAY_CHANGE = "into_"            # nobody can write a name that ends with _. The checker knows by it that this function may change memory of another file
ROUNDS = 20                     # a copy that calls itself with something new each time would go on for ever


def is_name(token):
    return token.kind in ("name", "keyword")


def is_symbol(token, text):
    return token.kind == "symbol" and token.text == text


def wrong(file, line, why):
    error = CompileError(line, why)
    error.file = file
    return error


def end_of(tokens, at, opens, closes):
    """The place of what closes the first `opens` from `at` on"""
    deep, seen = 0, False
    for k in range(at, len(tokens)):
        deep += is_symbol(tokens[k], opens) - is_symbol(tokens[k], closes)
        seen = seen or deep > 0
        if seen and deep == 0:
            return k
    return len(tokens) - 1


def given_functions(files):
    """{(file, name): (where def is, where ( is, [(place in the params, kind, word)])}, for functions that are given something.
    Of `table double p` the kind is "table double", with its type"""
    found = {}
    for file, tokens in files.items():
        deep = 0
        for at, token in enumerate(tokens[:-3]):
            deep += is_symbol(token, "{") - is_symbol(token, "}")
            if deep == 0 and token.kind == "keyword" and token.text == "def" and is_name(tokens[at + 1]) and is_symbol(tokens[at + 2], "("):
                ends, place, givens, k = end_of(tokens, at + 2, "(", ")"), 0, [], at + 3
                while k < ends:
                    if is_symbol(tokens[k], ","):
                        place += 1
                    elif tokens[k].text in KINDS and is_name(tokens[k]) and is_name(tokens[k + 1]) and (is_symbol(tokens[k + 2], ",") or k + 2 == ends):
                        givens.append((place, str(tokens[k].text), str(tokens[k + 1].text)))
                    elif tokens[k].text == "table" and is_name(tokens[k]) and k + 2 < ends and is_name(tokens[k + 1]) and is_name(tokens[k + 2]) and (is_symbol(tokens[k + 3], ",") or k + 3 == ends):
                        if tokens[k + 1].text not in TABLE_TYPES:
                            raise wrong(file, tokens[k].line, f"a table that is given holds double, float or int, like table double {tokens[k + 2].text}")
                        givens.append((place, f"table {tokens[k + 1].text}", str(tokens[k + 2].text)))
                        k += 2
                    k += 1
                if givens:
                    found[file, str(tokens[at + 1].text)] = (at, at + 2, givens)
    return found


def pieces(tokens, opens, closes):
    """The places of the parts between ( and ), as (from, to)"""
    out, begins, deep = [], opens + 1, 0
    for k in range(opens + 1, closes):
        deep += (is_symbol(tokens[k], "(") or is_symbol(tokens[k], "[")) - (is_symbol(tokens[k], ")") or is_symbol(tokens[k], "]"))
        if deep == 0 and is_symbol(tokens[k], ","):
            out.append((begins, k))
            begins = k + 1
    if begins < closes or out:
        out.append((begins, closes))
    return out


def as_seen_from(where, home, name, old):
    """The words for `name` of the file `home`, written in the file `where`, where the word `old` was"""
    if home == where:
        return [Token("name", in_place_of(old.text, name), old.line)]
    return [Token("name", in_place_of(old.text, home), old.line), Token("symbol", ".", old.line), Token("name", in_place_of(old.text, name), old.line)]


def memory_of(tokens):
    """{memory: ([its sides], its type)} of a file: `a = 4 by 3 float` is [4, 3], `x = room for 12 double` is [12], and one thing alone has none"""
    out, deep, inside = {}, 0, False
    for at, token in enumerate(tokens[:-2]):
        if is_symbol(token, "{") or is_symbol(token, "}"):
            deep += 1 if token.text == "{" else -1
            inside = inside and deep > 0
        elif deep == 0 and token.kind == "keyword" and token.text == "memory":
            inside = True
        elif inside and deep == 1 and is_name(token) and is_symbol(tokens[at + 1], "=") and (tokens[at - 1].kind == "newline" or is_symbol(tokens[at - 1], "{")):
            k, sides = at + 2, []
            if is_name(tokens[k]) and tokens[k].text in ("room", "inbox") and is_name(tokens[k + 1]) and tokens[k + 1].text == "for":
                k += 2
            while tokens[k].kind == "int":
                sides.append(int(tokens[k].text))
                k += 1
                if not (is_name(tokens[k]) and tokens[k].text == "by"):
                    break
                k += 1
            out[str(token.text)] = sides, str(tokens[k].text)
    return out


def function_around(tokens, at):
    """Where the def is that this word is in, and where its } is"""
    while at > 0 and not (tokens[at].kind == "keyword" and tokens[at].text == "def"):
        at -= 1
    return at, end_of(tokens, at, "{", "}")


def has_own(tokens, begins, ends, word):
    """Has the function from begins to ends a variable, an input or a row with this name?"""
    closes, deep = end_of(tokens, begins, "(", ")"), 1           # the ( of the def is open
    for k in range(begins + 3, ends):
        t, before, after = tokens[k], tokens[k - 1], tokens[k + 1]
        deep += is_symbol(t, "(") - is_symbol(t, ")")
        if not is_name(t) or t.text != word or is_symbol(before, "."):
            continue
        if k < closes:
            if is_name(before) and (k + 1 == closes or is_symbol(after, ",")):
                return True
        elif is_symbol(after, "=") and not is_symbol(tokens[k + 2], "[") or is_name(before) and before.text in ("as", "at", "count", "for") and not is_symbol(after, "."):
            return True
        elif deep == 0 and is_symbol(before, ",") and not is_symbol(after, "."):        # each cells as c at y, x
            return True
    return False


def table_given(file, line, tokens, scope, got, name, type_, word, memories):
    """(the file, the name, (rows, columns), may the function change it) of the memory that is given for `table double p`: a, other.a or into a"""
    is_into = len(got) > 1 and is_name(got[0]) and got[0].text == "into" and is_name(got[1])
    got = got[1:] if is_into else got
    at_home = what = None
    if len(got) == 1 and is_name(got[0]):
        at_home, what = file, str(got[0].text)
    elif len(got) == 3 and is_name(got[0]) and is_symbol(got[1], ".") and is_name(got[2]):
        at_home, what = str(got[0].text), str(got[2].text)
    if what not in memories.get(at_home, ()) or has_own(tokens, *scope, str(got[0].text)):
        raise wrong(file, line, f"'{name}' wants a table of {type_} for {word}: give the name of memory with rows and columns, like a = 3 by 4 {type_}")
    sides, holds = memories[at_home][what]
    if len(sides) != 2:
        raise wrong(file, line, f"'{name}' wants rows and columns for {word}, so two sides like 3 by 4 {type_}, and '{what}' has {len(sides)}")
    if holds != type_:
        raise wrong(file, line, f"'{name}' wants a table of {type_} for {word}, and '{what}' holds {holds}")
    if is_into and at_home != file and (at_home, what) not in fills_of(tokens, scope[0]):
        raise wrong(file, line, f"'{at_home}.{what}' belongs to {at_home}, so only {at_home} can let another function change it")
    return at_home, what, sides, is_into


def fills_of(tokens, begins):
    """What this function was given with into, of another file: def fill_with_main_a_into(int n) into_ main.a { }"""
    k, found = end_of(tokens, begins, "(", ")") + 1, set()
    while k + 3 < len(tokens) and is_name(tokens[k]) and tokens[k].text == MAY_CHANGE:
        found.add((str(tokens[k + 1].text), str(tokens[k + 3].text)))
        k += 4
    return found


def well_used(file, tokens, known, name, words, fields):
    """A table that is given is only read, or also filled if the call said into. And its file is no name in this function"""
    at, opens, _ = known
    closes = end_of(tokens, opens, "(", ")")
    ends = end_of(tokens, closes, "{", "}")
    for word, (kind, home, *more) in words.items():
        if not kind.startswith("table"):
            continue
        is_into = more[2]
        has_rows = any(is_name(t) and t.text in ("each", "where") for t in tokens[closes:ends])
        if home != file and (has_own(tokens, at, ends, home) or has_rows and home in fields):
            raise wrong(file, tokens[at].line, f"'{name}' has a name '{home}' of its own, or a field, and {word} comes from the file {home}: give one of them another name")
        for k in range(closes, ends):
            t, before, after = tokens[k], tokens[k - 1], tokens[k + 1]
            if not is_name(t) or t.text != word or is_symbol(before, "."):
                continue
            is_line = before.kind == "newline" or is_symbol(before, "{") or is_symbol(before, "}")
            if is_symbol(after, "."):
                good = (is_into or not is_line) and not (is_name(before) and before.text in ("clear", "into"))
            else:                               # count(p), or given on
                good = (is_symbol(before, "(") or is_symbol(before, ",")) and (is_symbol(after, ")") or is_symbol(after, ","))
                if is_into:
                    good = good or is_name(before) and (before.text == "into" and (is_symbol(after, ")") or is_symbol(after, ",")) or before.text == "each" and after.text == "as") \
                        or is_line and is_symbol(after, "=") and is_symbol(tokens[k + 2], "[")
            if not good and is_into:
                raise wrong(file, t.line, f"'{name}' can read the table {word}, and change it with {word}.i.j = 1, {word} = [1, 0; 0, 1], each {word} as x {{ x = 1 }}, or give it on with into")
            if not good:
                raise wrong(file, t.line, f"'{name}' can only look at the table {word}: {word}.i.j, lines({word}) and columns({word}), or give it on to another function. If it may change it, the call says so: {name}(into ...)")


def opens_call(tokens, k):
    """Where the ( is, if a function is called here: leap(   or its slope, as leibniz.py writes it: cost'x(   cost'x'y(. Or None"""
    if not is_name(tokens[k]) or k > 0 and tokens[k - 1].kind == "keyword" and tokens[k - 1].text == "def":
        return None
    at = k + 1
    while at + 1 < len(tokens) and is_symbol(tokens[at], "'"):
        at += 2 if is_name(tokens[at + 1]) else 1
    return at if at < len(tokens) and is_symbol(tokens[at], "(") else None


def take_givens(files, same=None):
    generic = given_functions(files)
    if not generic:
        return files
    functions = {}                              # {file: names of its functions}
    for file, tokens in files.items():
        functions[file] = {str(tokens[k + 1].text) for k in range(len(tokens) - 2)
                           if tokens[k].kind == "keyword" and tokens[k].text == "def" and is_name(tokens[k + 1]) and is_symbol(tokens[k + 2], "(")}
    layouts = {str(tokens[k + 1].text) for tokens in files.values() for k in range(len(tokens) - 1) if tokens[k].kind == "keyword" and tokens[k].text == "layout"}
    known = functions, layouts, {file: memory_of(tokens) for file, tokens in files.items()}, {name for fields in layout_fields(files).values() for name, _ in fields}
    written = files                             # where generic says things are: below, the files change
    files = {file: list(tokens) for file, tokens in files.items()}
    links = [] if same is not None else None    # for an editor: (a word somebody wrote, a word that came in its place)
    made, waiting = {}, list(files)             # what is copied already: {(file, its name): what came in place of each word}. And the files that may still call one
    for _ in range(ROUNDS):
        more = {file: [] for file in files}     # copies, that go to the end of the file of the function
        for file in waiting:
            files[file] = calls_changed(file, files[file], written, generic, known, made, more, links)
        waiting = [file for file in files if more[file]]
        if not waiting:
            break
        for file, copies in more.items():
            if copies:
                ends = files[file].pop()
                files[file] += copies + [ends]
    else:
        file, name = next(iter(generic))
        raise wrong(file, written[file][generic[file, name][0] + 1].line, f"'{name}' gives itself something new each time, so its copies would never end")
    out = {}
    for file, tokens in files.items():
        cut = sorted((at, end_of(tokens, at, "{", "}")) for (home, name), (at, _, _) in given_functions({file: tokens}).items())
        kept, k = [], 0
        for at, ends in cut:
            kept += tokens[k:at]
            k = ends + 1
        out[file] = kept + tokens[k:]
    if links is not None:
        same += what_stays(out, links)
    return out


def what_stays(out, links):
    """For an editor: each word somebody wrote, with a word that came in its place and is still there. A word given on goes on to its copy.
    One that slopes.py names again is taken only when there is nothing else"""
    where = {id(t.text): (file, k) for file, tokens in out.items() for k, t in enumerate(tokens) if is_name(t)}
    onward, pairs = {}, []
    for a, b in links:
        onward.setdefault(id(a), (a, []))[1].append(b)
    for a, nexts in onward.values():
        found, waiting, seen = [], list(nexts), set()
        while waiting:
            b = waiting.pop(0)
            if id(b) in seen:
                continue
            seen.add(id(b))
            if id(b) in where:
                found.append(b)
            waiting += onward.get(id(b), (b, []))[1]
        plain = [b for b in found if not is_symbol(out[where[id(b)][0]][where[id(b)][1] + 1], "'")]
        pairs += [(a, b) for b in (plain or found)[:1]]
    return pairs


def calls_changed(file, tokens, files, generic, known, made, more, links, within=None):
    """within: (all words of the file, the function we are in), for what stands in the ( ) of a call"""
    functions, layouts, memories, fields = known
    out, k = [], 0
    own = {at: end_of(tokens, at, "{", "}") for at, _, _ in given_functions({file: tokens}).values()}
    while k < len(tokens):
        if k in own:                            # the words of one that is given something mean nothing yet
            out += tokens[k:own[k] + 1]
            k = own[k] + 1
            continue
        token = tokens[k]
        opens = opens_call(tokens, k)
        home = str(tokens[k - 2].text) if opens and k > 1 and is_symbol(tokens[k - 1], ".") else file
        if not opens or (home, str(token.text)) not in generic:
            out.append(token)
            k += 1
            continue
        name, line = str(token.text), token.line
        _, _, givens = generic[home, name]
        closes = end_of(tokens, opens, "(", ")")
        parts = pieces(tokens, opens, closes)
        words_around, scope = within or (tokens, function_around(tokens, k))
        names, words, places, gifts = [], {}, {place for place, _, _ in givens}, {}
        for place, kind, word in givens:
            if kind.startswith("table"):
                got = tokens[slice(*parts[place])] if place < len(parts) else []
                at_home, what, sides, is_into = table_given(file, line, words_around, scope, got, name, kind[6:], word, memories)
                words[word] = kind, at_home, what, sides, is_into
                gifts[word] = [t for t in got[is_into:] if is_name(t)]
                names.append((what if at_home == home else f"{at_home}_{what}") + "_into" * is_into)
                continue
            example = {"def": "spring", "file": "world", "layout": "enemy"}[kind]
            why = f"'{name}' wants a {('function', 'file', 'layout')[KINDS.index(kind)]} for {word}: give the name of one, {'without ( ), ' if kind == 'def' else ''}like {name}({example}, ...)"
            if place >= len(parts):
                raise wrong(file, line, why)
            a, b = parts[place]
            got = tokens[a:b]
            if len(got) == 1 and is_name(got[0]):
                at_home, what = file, str(got[0].text)
            elif len(got) == 3 and is_name(got[0]) and is_symbol(got[1], ".") and is_name(got[2]):
                at_home, what = ("main" if got[0].text == "main" else str(got[0].text)), str(got[2].text)
            else:
                at_home = what = None
            if kind == "def" and (what is None or what not in functions.get(at_home, ())):
                raise wrong(file, line, why)
            if kind == "file":
                if what is None or len(got) != 1 or what not in files:
                    raise wrong(file, line, why)
                at_home = what
            if kind == "layout" and (what is None or len(got) != 1 or what not in layouts):
                raise wrong(file, line, why)
            words[word] = kind, at_home, what
            gifts[word] = [t for t in got if is_name(t)]
            names.append(what if kind != "def" or at_home == home else f"{at_home}_{what}")
        copy = named = f"{name}_with_{'_'.join(names)}"
        again = 1                               # a_b and c, or a and b_c: two gifts never have one name
        while copy in functions.get(home, ()) and made.get((home, copy), (None,))[0] != (name, words):
            again += 1
            copy = f"{named}_{again}"
        out.append(Token(token.kind, in_place_of(token.text, copy), line))
        out += tokens[k + 1:opens + 1]
        kept = [part for i, part in enumerate(parts) if i not in places]
        for i, (a, b) in enumerate(kept):
            if i:
                out.append(Token("symbol", ",", line))
            out += calls_changed(file, tokens[a:b], files, generic, known, made, more, links, (words_around, scope))
        out.append(tokens[closes])
        if (home, copy) not in made:
            made[home, copy] = (name, words), {}
            well_used(home, files[home], generic[home, name], name, words, fields)
            more[home] += copied(files[home], generic[home, name], copy, words, home, made[home, copy][1], links)
            functions.setdefault(home, set()).add(copy)
        if links is not None:                   # what was given is what came in its place
            for word, given in gifts.items():
                links += [(a.text, b.text) for a, b in zip(given[::-1], made[home, copy][1].get(word, [None])[1:][::-1])]       # bob goes with the bob of main.bob
                links += [(given[-1].text, b.text) for b in made[home, copy][1].get(("all", word), []) if given]
        k = closes + 1
    return out


def copied(tokens, known, copy, words, home, firsts, links):
    """The function, with its new name, without what it was given, and with what was given in place of the words"""
    at, opens, givens = known
    closes = end_of(tokens, opens, "(", ")")
    ends = end_of(tokens, closes, "{", "}")
    places = {place for place, _, _ in givens}
    out = [tokens[at], Token("name", in_place_of(tokens[at + 1].text, copy), tokens[at + 1].line), tokens[opens]]
    if links is not None:
        links.append((tokens[at + 1].text, out[1].text))
    kept = [part for i, part in enumerate(pieces(tokens, opens, closes)) if i not in places]
    for i, (a, b) in enumerate(kept):
        if i:
            out.append(Token("symbol", ",", tokens[a].line))
        out += written_in(tokens, a, b - 1, words, home, firsts)
    out.append(tokens[closes])
    if not is_symbol(tokens[closes + 1], "->"):      # with -> it changes nothing
        for given in words.values():
            if given[0].startswith("table") and given[4] and given[1] != home:
                out += [Token("name", MAY_CHANGE, tokens[at].line), Token("name", given[1], tokens[at].line), Token("symbol", ".", tokens[at].line), Token("name", given[2], tokens[at].line)]
    out += written_in(tokens, closes + 1, ends, words, home, firsts)
    if links is not None:                       # the words in ( ) are what came in their place
        for k in range(opens + 1, closes):
            if tokens[k].text in KINDS and is_name(tokens[k + 1]):
                links += [(tokens[k + 1].text, b.text) for b in firsts.get(("all", str(tokens[k + 1].text)), [])]
            elif tokens[k].text == "table" and is_name(tokens[k + 2]):
                links += [(tokens[k + 2].text, b.text) for b in firsts.get(("all", str(tokens[k + 2].text)), [])]
    out.append(Token("newline", "end of line", tokens[ends].line))
    return out


def written_in(tokens, a, b, words, home, firsts):
    """The words from a to b, with what was given in place of the words. In firsts: the names that came in place of each word, the first time"""
    out, k = [], a
    while k <= b:
        token = tokens[k]
        word = words.get(str(token.text)) if is_name(token) else None
        before = len(out)
        side = {"lines": 0, "columns": 1}.get(str(token.text)) if is_name(token) and k + 3 <= b and not is_symbol(tokens[k - 1], ".") else None
        if side is not None and is_symbol(tokens[k + 1], "(") and is_name(tokens[k + 2]) and is_symbol(tokens[k + 3], ")") and words.get(str(tokens[k + 2].text), ("",))[0].startswith("table"):
            out.append(Token("int", str(words[str(tokens[k + 2].text)][3][side]), token.line))
            k += 4
            continue
        if word is None or is_symbol(tokens[k - 1], "."):
            out.append(token)
        elif word[0] == "def" or word[0].startswith("table"):
            out += as_seen_from(home, word[1], word[2], token)
        elif word[0] == "layout":
            out.append(Token("name", in_place_of(token.text, word[2]), token.line))
        elif is_symbol(tokens[k + 1], "."):          # a file: world.seen
            if word[1] == home:
                k += 1                                  # its own: only seen
            else:
                out.append(Token("name", in_place_of(token.text, word[1]), token.line))
        else:
            out.append(token)
        if word is not None and len(out) > before and out[-1] is not token:
            firsts.setdefault(("all", str(token.text)), []).extend(t for t in out[before:] if is_name(t))
        is_slope = k + 1 < len(tokens) and is_symbol(tokens[k + 1], "'")      # slopes.py names that one again, so another one is better
        if word is not None and len(out) > before and out[-1] is not token and (str(token.text) not in firsts or firsts[str(token.text)][0] and not is_slope):
            if str(token.text) not in firsts or firsts[str(token.text)][0]:
                firsts[str(token.text)] = [is_slope] + [t for t in out[before:] if is_name(t)]
        k += 1
    return out


TYPE_CALLS = {"int": "as_int", "float": "as_float", "double": "as_double", "int64": "as_int64", "byte": "as_byte"}


def layout_fields(files):
    """{layout: [(field, its type)]}, as the layouts say them"""
    out = {}
    for tokens in files.values():
        deep, inside = 0, None
        for at, token in enumerate(tokens):
            if is_symbol(token, "{"):
                deep += 1
            elif is_symbol(token, "}"):
                deep -= 1
                inside = inside if deep else None
            elif deep == 0 and token.kind == "keyword" and token.text == "layout" and at + 1 < len(tokens) and is_name(tokens[at + 1]):
                inside = out.setdefault(str(tokens[at + 1].text), [])
            elif inside is not None and deep == 1 and is_name(token) and is_name(tokens[at + 1]) and (is_symbol(tokens[at - 1], "{") or is_symbol(tokens[at - 1], ",") or tokens[at - 1].kind == "newline"):
                inside.append((str(tokens[at + 1].text), str(token.text)))
    return out


def is_field_loop(tokens, k):
    """each field of sale as f { }, or each field of sale as f at k { }"""
    return (k + 5 < len(tokens) and tokens[k].text == "each" and is_name(tokens[k]) and tokens[k + 1].text == "field" and is_name(tokens[k + 1])
            and tokens[k + 2].text == "of" and is_name(tokens[k + 3]) and tokens[k + 4].kind == "keyword" and tokens[k + 4].text == "as" and is_name(tokens[k + 5]))


def take_fields(files):
    """Step 1 too, right after the givens: a loop over the fields of a layout is written out, once for each field, before anything else sees it.

        each field of thing as f at k { one.f = f.kind(table.cell(r, f.name)) }

    In the copy for `float price`, the third field: `f` is price, `f.name` is the text "price", `f.kind` is float and `k` is 2. Each copy is
    a `when true { }`, so what is made in one is gone in the next. And in a function, `int(x)` is `as_int(x)`, also float, double, int64 and byte"""
    if not any(t.text in TYPE_CALLS or t.text == "field" for tokens in files.values() for t in tokens):
        return files
    fields = layout_fields(files)
    out = {}
    for file, tokens in files.items():
        for _ in range(ROUNDS):                         # a loop in a loop is written out the next round
            tokens, more = fields_written(file, tokens, fields)
            if not more:
                break
        out[file] = types_called(tokens)
    return out


def fields_written(file, tokens, fields):
    out, k, more = [], 0, False
    while k < len(tokens):
        if not is_field_loop(tokens, k) or (k > 0 and is_symbol(tokens[k - 1], ".")):
            out.append(tokens[k])
            k += 1
            continue
        line, layout, word, number = tokens[k].line, str(tokens[k + 3].text), str(tokens[k + 5].text), None
        opens = k + 6
        if tokens[opens].kind == "keyword" and tokens[opens].text == "at" and is_name(tokens[opens + 1]):
            number, opens = str(tokens[opens + 1].text), opens + 2
        if not is_symbol(tokens[opens], "{"):
            raise wrong(file, line, "write each field of a layout like this: each field of sale as f at k { ... }")
        if layout not in fields:
            raise wrong(file, line, f"there is no layout called '{layout}', so it has no fields to go through")
        closes = end_of(tokens, opens, "{", "}")
        body = tokens[opens + 1:closes]
        for place, (name, kind) in enumerate(fields[layout]):
            out += [Token("keyword", "when", line), Token("name", "true", line), Token("symbol", "{", line)]
            j = 0
            while j < len(body):
                t = body[j]
                after = is_name(t) and not (j > 0 and is_symbol(body[j - 1], "."))
                is_name_of = is_name(t) and str(t.text) == word and after and j + 2 < len(body) and is_symbol(body[j + 1], ".") and body[j + 2].text == "name"
                if is_name_of and j >= 2 and str(body[j - 2].text) == "count" and is_symbol(body[j - 1], "(") and not (j >= 3 and is_symbol(body[j - 3], ".")) \
                        and j + 3 < len(body) and is_symbol(body[j + 3], ")"):
                    del out[-2:]                        # count(f.name): how many letters the name has
                    out.append(Token("int", str(len(name.encode())), t.line))
                    j += 4
                    continue
                if is_name(t) and str(t.text) == word and after and j + 2 < len(body) and is_symbol(body[j + 1], ".") and body[j + 2].text in ("name", "kind"):
                    out.append(Token("text", name, t.line) if body[j + 2].text == "name" else Token("name", kind, t.line))
                    j += 3
                    continue
                if is_name(t) and str(t.text) == word:
                    out.append(Token("name", in_place_of(t.text, name), t.line))
                elif is_name(t) and str(t.text) == number:
                    out.append(Token("int", str(place), t.line))
                else:
                    more = more or is_field_loop(body, j)
                    out.append(t)
                j += 1
            out += [Token("symbol", "}", line), Token("newline", "end of line", line)]
        k = closes + 1
    return out, more


def types_called(tokens):
    """int(x) in a function is as_int(x)"""
    out, deep, in_def = [], 0, False
    for k, t in enumerate(tokens):
        if deep == 0 and t.kind == "keyword" and t.text == "def":
            in_def = True
        if is_symbol(t, "{"):
            deep += 1
        elif is_symbol(t, "}"):
            deep -= 1
            in_def = in_def and deep > 0
        is_call = in_def and deep > 0 and t.kind == "name" and t.text in TYPE_CALLS and k + 1 < len(tokens) and is_symbol(tokens[k + 1], "(") and not is_symbol(tokens[k - 1], ".")
        out.append(Token("name", in_place_of(t.text, TYPE_CALLS[str(t.text)]), t.line) if is_call else t)
    return out
