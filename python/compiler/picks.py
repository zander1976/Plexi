"""Step 1b: only some rows of a memory, given to a function:   stats.mean(people.age where town == 3)

Words in, words out. The rows are copied to memory of their own right before the line where it says that, and the function gets that. So this

    a = stats.mean(people.age where town == 3)

becomes

    clear picked_1
    in order people as one_picked_1 where town == 3 { add one_picked_1.age to picked_1 }
    a = stats.mean(picked_1)

Without a field it is about the numbers themselves:   stats.mean(prices where prices > 10)
That is a copy, and you can see it in ./plexi layout. selfhost/picks.plexi does the same job in plexi itself."""
from .answers import take_answers
from .areas import take_areas
from .sums import take_sums
from .bits import as_bools, pack
from .givens import take_givens, take_fields
from .blames import take_blames
from .errors import CompileError
from .points import with_points
from .blocks import with_blocks
from .leibniz import take_leibniz
from .matrices import take_matrices
from .lexer import Token
from .rates import take_steps
from .units import with_units
from .slopes import take_slopes
from .still import take_stills


def is_name(token):
    return token.kind in ("name", "keyword")


def look_around(files):
    """({file: {memory: (how many, its type)}}, {layout: {field: its type}})"""
    memories, layouts = {}, {"vec3": dict.fromkeys("xyz", "float"), "vec4": dict.fromkeys("xyzw", "float")}
    for file, tokens in files.items():
        mine = memories.setdefault(file, {})
        depth, inside = 0, None                 # inside: "memory", or the fields of a layout
        for at, token in enumerate(tokens):
            words = [t.text for t in tokens[at:at + 6]] + [""] * 6
            if token.kind == "symbol" and token.text in "{}":
                depth += 1 if token.text == "{" else -1
                inside = inside if depth else None
            elif depth == 0 and token.text == "memory" and token.kind == "keyword":
                inside = "memory"
            elif depth == 0 and token.text == "layout" and token.kind == "keyword":
                inside = layouts.setdefault(words[1], {})
            elif inside == "memory" and depth == 1 and is_name(token) and words[1] == "=":
                room = 2 if words[2] in ("room", "inbox") and words[3] == "for" else 0
                if tokens[at + 2 + room].kind == "int":
                    mine[token.text] = words[2 + room], words[3 + room]
            elif isinstance(inside, dict) and depth == 1 and is_name(token) and is_name(tokens[at + 1]) and (at == 0 or tokens[at - 1].text in ("{", ",") or tokens[at - 1].kind == "newline"):
                inside[words[1]] = token.text
    return memories, layouts


def pick(files, same=None, slow=None):
    """files: {name: tokens}. In same come pairs of words that are the same memory, for who wants to know what every word means (an editor)"""
    files = take_matrices(take_fields(take_givens(take_answers(take_leibniz(files)), same)))
    files = with_units(files)
    files = with_blocks(files)
    files = with_points(files, same)
    files = as_bools(files) if same is not None else pack(files, slow)              # an editor wants to see what was written
    files = take_areas(files, same)
    files = take_sums(files, same)
    files = take_blames(files, look_around, same)
    files = take_slopes(files, look_around, same if same is not None else [])
    files = take_stills(files)
    files = take_steps(files, look_around, same if same is not None else [])
    if not any(t.text == "where" and t.kind == "keyword" for tokens in files.values() for t in tokens):
        return files
    memories, layouts = look_around(files)
    out = {}
    for file, tokens in files.items():
        try:
            out[file] = Picker(file, tokens, memories, layouts, same if same is not None else []).run()
        except CompileError as error:
            error.file = file
            raise
    return out


class Picker:
    def __init__(self, file, tokens, memories, layouts, same):
        self.file, self.tokens, self.memories, self.layouts, self.same = file, tokens, memories, layouts, same
        self.out, self.made = [], []

    def run(self):
        begins = 0                              # where in out the line begins that we are in
        parens, blocks, at = 0, [], 0           # blocks: the word before each {, because in a choose the lines are not one behind the other
        while at < len(self.tokens):
            token = self.tokens[at]
            if token.kind == "symbol" and token.text in ("(", ")"):
                parens += 1 if token.text == "(" else -1
            if token.text == "where" and token.kind == "keyword" and parens > 0:
                at = self.one(at, begins, blocks)
                continue
            self.out.append(token)
            at += 1
            if parens == 0 and (token.kind == "newline" or token.kind == "symbol" and token.text in "{}"):
                if token.text == "{":
                    blocks.append(self.out[begins].text)
                elif token.text == "}" and blocks:
                    blocks.pop()
                begins = len(self.out)
        if self.made:
            self.out[-1:-1] = [t for number, (many, kind) in enumerate(self.made, 1)
                               for t in self.words(["memory", "{", f"picked_{number}", "=", "room", "for", many, kind, "}", "\n"], self.out[-1].line)]
        return self.out

    def words(self, texts, line):
        kinds = {"\n": "newline", "{": "symbol", "}": "symbol", ".": "symbol", "=": "symbol"}
        keywords = {"memory", "room", "for", "clear", "in", "order", "as", "where", "add", "to"}
        return [Token(kinds.get(t) or ("keyword" if t in keywords else "int" if t.isdigit() else "name"), "end of line" if t == "\n" else t, line) for t in texts]

    def about_one(self, tokens, group, item, fields):
        """prices where prices > 10: here that is the one that we look at now. And so is people.town, but not people.3"""
        out, at, size = [], 0, len(group)
        while at < len(tokens):
            texts = [t.text for t in tokens[at:at + size + 2]] + [""] * 2
            if texts[:size] == group and is_name(tokens[at]) and (at == 0 or tokens[at - 1].text != ".") and (texts[size] != "." or texts[size + 1] in fields):
                out += self.words([item], tokens[at].line)
                self.same += [(t.text, first) for t, first in zip(tokens[at:at + size], group) if first != "."]
                at += size
            else:
                out.append(tokens[at])
                at += 1
        return out

    def one(self, at, begins, blocks):
        line = self.tokens[at].line
        first = len(self.out)                   # the memory is what is in front of it: people.age, or file.people.age
        while first > 0 and (is_name(self.out[first - 1]) or self.out[first - 1].text == ".") and self.out[first - 1].kind != "text":
            first -= 1
        path = [t.text for t in self.out[first:] if t.text != "."]
        known = self.memories[self.file]
        group = path[:1]
        if group and group[0] not in known and group[0] in self.memories and len(path) > 1:
            known, group = self.memories[path[0]], path[:2]
        if not group or group[-1] not in known:
            raise CompileError(line, "only memory with many rows can have a 'where' here, like people.age where town == 3")
        many, kind = known[group[-1]]
        many_of = kind
        fields = path[len(group):]
        for name in fields:
            if name not in self.layouts.get(kind, {}):
                raise CompileError(line, f"{kind} has no field '{name}'" if kind in self.layouts else f"a {kind} is one number, and not a field of it, so give it a name first")
            kind = self.layouts[kind][name]
        starts = self.out[begins].text if begins < len(self.out) else ""
        if starts in ("repeat", "in", "each", "find", "return") or starts == "when" and blocks and blocks[-1] == "choose":
            raise CompileError(line, "rows can only be picked in a line that is done once, so do it in a line of its own first: a = mean(people.age where town == 3)")
        self.made.append((many, kind))
        name = f"picked_{len(self.made)}"
        item = f"one_{name}"
        end, deep = at + 1, 0
        while deep > 0 or self.tokens[end].text not in (",", ")"):
            if self.tokens[end].kind == "end":
                raise CompileError(line, "this 'where' has no end")
            deep += {"(": 1, ")": -1}.get(self.tokens[end].text, 0) if self.tokens[end].kind == "symbol" else 0
            end += 1
        dotted = lambda parts: [w for part in parts for w in (".", part)][1:]
        before = self.words(["clear", name, "\n", "in", "order", *dotted(group), "as", item], line) + self.about_one(self.tokens[at:end], dotted(group), item, self.layouts.get(many_of, {})) + \
            self.words(["{", "add", *dotted([item, *fields]), "to", name, "}", "\n"], line)
        self.out[first:] = self.words([name], line)
        self.out[begins:begins] = before
        return end
