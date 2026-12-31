"""Step 1, before all others: something given to a function. A function, a file, or a layout:

    def leap(def energy, float q, float p, float dt) -> vec3 { ... energy'p(q, p) ... }
    def learn(file world) { ... world.seen ... }
    def biggest(layout thing, many thing all) -> int { ... }

    next = physics.leap(spring, q, p, 0.1)

There is nothing that points somewhere. Each call says what it gives, by its name, and that is known before anything runs. So for every
different gift there is a copy of the function, with the name written in where the word was, and the call goes to that copy:

    def leap_with_main_spring(float q, float p, float dt) -> vec3 { ... main.spring'p(q, p) ... }
    next = physics.leap_with_main_spring(q, p, 0.1)

After that it is ordinary Plexi, so every check sees what it always sees: who reads and writes what, slopes, `->`. The function with the words
itself is not there any more: only its copies are. Others call this a template, or monomorphisation. Words in, words out.
selfhost/givens.plexi does the same job in plexi itself."""
from .errors import CompileError
from .lexer import Token, in_place_of

KINDS = ("def", "file", "layout")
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
    """{(file, name): (where def is, where ( is, [(place in the params, kind, word)])}, for functions that are given something"""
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


def take_givens(files, same=None):
    generic = given_functions(files)
    if not generic:
        return files
    functions = {}                              # {file: names of its functions}
    for file, tokens in files.items():
        functions[file] = {str(tokens[k + 1].text) for k in range(len(tokens) - 2)
                           if tokens[k].kind == "keyword" and tokens[k].text == "def" and is_name(tokens[k + 1]) and is_symbol(tokens[k + 2], "(")}
    layouts = {str(tokens[k + 1].text) for tokens in files.values() for k in range(len(tokens) - 1) if tokens[k].kind == "keyword" and tokens[k].text == "layout"}
    files = {file: list(tokens) for file, tokens in files.items()}
    links = [] if same is not None else None    # for an editor: (a word somebody wrote, a word that came in its place)
    made, waiting = {}, list(files)             # what is copied already: {(file, its name): what came in place of each word}. And the files that may still call one
    for _ in range(ROUNDS):
        more = {file: [] for file in files}     # copies, that go to the end of the file of the function
        for file in waiting:
            files[file] = calls_changed(file, files[file], files, generic, functions, layouts, made, more, links)
        waiting = [file for file in files if more[file]]
        if not waiting:
            break
        for file, copies in more.items():
            if copies:
                ends = files[file].pop()
                files[file] += copies + [ends]
    else:
        file, name = next(iter(generic))
        raise wrong(file, files[file][generic[file, name][0] + 1].line, f"'{name}' gives itself something new each time, so its copies would never end")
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


def calls_changed(file, tokens, files, generic, functions, layouts, made, more, links):
    out, k = [], 0
    own = {at: end_of(tokens, at, "{", "}") for at, _, _ in given_functions({file: tokens}).values()}
    while k < len(tokens):
        if k in own:                            # the words of one that is given something mean nothing yet
            out += tokens[k:own[k] + 1]
            k = own[k] + 1
            continue
        token = tokens[k]
        is_called = is_name(token) and k + 1 < len(tokens) and is_symbol(tokens[k + 1], "(") and not (k > 0 and tokens[k - 1].kind == "keyword" and tokens[k - 1].text == "def")
        home = str(tokens[k - 2].text) if is_called and k > 1 and is_symbol(tokens[k - 1], ".") else file
        if not is_called or (home, str(token.text)) not in generic:
            out.append(token)
            k += 1
            continue
        name, line = str(token.text), token.line
        _, _, givens = generic[home, name]
        closes = end_of(tokens, k + 1, "(", ")")
        parts = pieces(tokens, k + 1, closes)
        names, words, places, gifts = [], {}, {place for place, _, _ in givens}, {}
        for place, kind, word in givens:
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
        copy = f"{name}_with_{'_'.join(names)}"
        out.append(Token(token.kind, in_place_of(token.text, copy), line))
        out.append(tokens[k + 1])
        kept = [part for i, part in enumerate(parts) if i not in places]
        for i, (a, b) in enumerate(kept):
            if i:
                out.append(Token("symbol", ",", line))
            out += tokens[a:b]
        out.append(tokens[closes])
        if (home, copy) not in made:
            made[home, copy] = {}
            more[home] += copied(files[home], generic[home, name], copy, words, home, made[home, copy], links)
            functions.setdefault(home, set()).add(copy)
        if links is not None:                   # what was given is what came in its place
            for word, given in gifts.items():
                links += [(a.text, b.text) for a, b in zip(given[::-1], made[home, copy].get(word, [None])[1:][::-1])]       # bob goes with the bob of main.bob
                links += [(given[-1].text, b.text) for b in made[home, copy].get(("all", word), []) if given]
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
    out += written_in(tokens, closes, ends, words, home, firsts)
    if links is not None:                       # the words in ( ) are what came in their place
        for k in range(opens + 1, closes):
            if tokens[k].text in KINDS and is_name(tokens[k + 1]):
                links += [(tokens[k + 1].text, b.text) for b in firsts.get(("all", str(tokens[k + 1].text)), [])]
    out.append(Token("newline", "end of line", tokens[ends].line))
    return out


def written_in(tokens, a, b, words, home, firsts):
    """The words from a to b, with what was given in place of the words. In firsts: the names that came in place of each word, the first time"""
    out, k = [], a
    while k <= b:
        token = tokens[k]
        word = words.get(str(token.text)) if is_name(token) else None
        before = len(out)
        if word is None or is_symbol(tokens[k - 1], "."):
            out.append(token)
        elif word[0] == "def":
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
