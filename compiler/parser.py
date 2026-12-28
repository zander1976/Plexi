"""Step 2: tokens in, tree out. One method per piece of grammar."""
from . import tree
from .errors import CompileError


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.at = 0
        self.in_story = False       # wait and take are only special words there

    # Small helpers

    @property
    def now(self):
        return self.tokens[self.at]

    def next(self):
        token = self.now
        self.at += 1
        return token

    def accept(self, text):
        if self.now.kind in ("symbol", "keyword") and self.now.text == text:
            return self.next()
        return None

    def expect(self, text):
        token = self.accept(text)
        if token is None:
            raise CompileError(self.now.line, f"expected '{text}' but found '{self.now.text}'")
        return token

    def name(self, what):
        if self.now.kind != "name":
            raise CompileError(self.now.line, f"expected {what} but found '{self.now.text}'")
        return self.next()

    def memory_name(self):
        """touches, or physics.touches for memory in another file"""
        name = self.name("a memory name").text
        return f"{name}.{self.name('a memory name').text}" if self.accept(".") else name

    def skip_lines(self):
        while self.now.kind == "newline":
            self.next()

    def end_line(self):
        if self.now.kind == "newline":
            self.next()
        elif self.now.text != "}":
            raise CompileError(self.now.line, f"expected the line to end but found '{self.now.text}'")

    def block(self, read_one):
        """{ one per line }"""
        self.expect("{")
        items = []
        self.skip_lines()
        while not self.accept("}"):
            items.append(read_one())
            self.end_line()
            self.skip_lines()
        return items

    # Top level

    def program(self):
        constants, layouts, groups, functions, listeners, uses, outside, stories = [], [], [], [], [], [], [], []
        self.skip_lines()
        while self.now.kind != "end":
            if self.accept("layout"):
                layouts.append(self.layout())
            elif self.accept("constant"):
                constants.append(self.constant())
            elif self.accept("memory"):
                groups.extend(self.block(self.group))
            elif self.accept("def"):
                functions.append(self.function())
            elif self.accept("when"):
                listeners.append(self.listener())
            elif self.now.text == "use" and self.now.kind == "keyword":
                line = self.next().line
                uses.append((self.name("the name of a package").text, line))
            elif self.now.text == "story" and self.now.kind == "name":
                stories.append(self.story())
            elif self.accept("outside"):
                library = self.name("the name of what is outside")
                outside.append(tree.Outside(library.text, self.block(self.outside), library.line))
            else:
                raise CompileError(self.now.line,
                                   f"expected constant, layout, memory, def or when but found '{self.now.text}'")
            self.end_line()
            self.skip_lines()
        return tree.Program(constants, layouts, groups, functions, listeners, uses, outside, stories)

    def listener(self):
        line = self.now.line
        sender = None
        if not self.accept("told"):
            sender = self.name("told, or the name of a file").text
            self.expect("announces")
        layout = self.name("what kind of message").text
        self.expect("as")
        item = self.name("a name for the message").text
        where = self.expression() if self.accept("where") else None
        return tree.Listener(sender, layout, item, where, self.block(self.statement), line)

    def message(self):
        line = self.now.line
        value = self.atom()
        if not isinstance(value, tree.Call) or "." in value.name:
            raise CompileError(line, "a message is written like goal(1, 2), where goal is a layout")
        return value

    def constant(self):
        name = self.name("a constant name")
        self.expect("=")
        sign = "-" if self.accept("-") else ""
        if self.now.kind not in ("int", "float"):
            raise CompileError(self.now.line, "a constant must be a plain number")
        number = self.atom()
        number.text = sign + number.text
        return tree.Constant(name.text, number, name.line)

    def layout(self):
        name = self.name("a layout name")
        return tree.Layout(name.text, self.block(self.field), name.line)

    def field(self):
        if self.now.kind == "int" or self.now.text == "many":
            raise CompileError(self.now.line, "a count inside a layout is not built yet")
        kind = self.name("a type")
        name = self.name("a field name")
        return tree.Field(kind.text, name.text, name.line)

    def group(self):
        name = self.name("a memory name")
        self.expect("=")
        if self.now.text == "many":
            raise CompileError(self.now.line, "'many' in memory is not built yet, give a count")
        is_inbox = self.accept("inbox") is not None
        is_room = is_inbox or self.accept("room") is not None
        if is_room:
            self.expect("for")
            if self.now.kind != "int":
                raise CompileError(self.now.line, "'room for' and 'inbox for' need a count")
        count = int(self.next().text) if self.now.kind == "int" else None
        kind = self.name("a type")
        start = None
        if self.accept("("):
            start = self.expression()
            self.expect(")")
        packing, box, names, near = "item", None, None, None
        while self.accept(","):
            if self.accept("touching"):
                self.expect("by")
                box = [self.name("the field that says where the middle is").text]
                self.expect("and")
                box.append(self.name("the field that says how far it is from the middle to the edges").text)
                continue
            if self.accept("named"):
                self.expect("by")
                names = [self.name("a field").text]
                while self.accept("and"):
                    names.append(self.name("a field").text)
                continue
            if self.now.text == "near" and self.now.kind == "name":
                self.next()
                self.expect("by")
                near = [self.name("the field that says where it is").text]
                if self.accept("and"):
                    near.append(self.name("the field that says what it is").text)
                continue
            self.expect("packed")
            self.expect("by")
            word = self.name("item or field")
            if word.text not in ("item", "field"):
                raise CompileError(word.line, "packing is 'by item' or 'by field'")
            packing = word.text
        return tree.Group(name.text, count, kind.text, packing, start, is_room, is_inbox, name.line, box, names, near)

    def story(self):
        self.next()
        name, params, returns = self.promised()
        if returns:
            raise CompileError(name.line, "nobody stands still until a story is over, so it cannot return anything")
        self.in_story = True
        body = self.block(self.statement)
        self.in_story = False
        return tree.Story(name.text, params, body, name.line)

    def outside(self):
        self.expect("def")
        name, params, returns = self.promised(is_outside=True)
        if self.now.text == "{":
            raise CompileError(name.line, "what is outside is written in C, so it has no { } here")
        return tree.Function(name.text, params, returns, [], name.line, [])

    def function(self):
        name, params, returns = self.promised()
        body = self.block(self.statement)
        first = next((i for i, one in enumerate(body) if not isinstance(one, tree.Promise)), len(body))
        return tree.Function(name.text, params, returns, body[first:], name.line, body[:first])

    def promised(self, is_outside=False):
        """name(int a, int b) -> int"""
        name = self.name("a function name")
        self.expect("(")
        params = []
        while not self.accept(")"):
            if params:
                self.expect(",")
            is_many = self.now.text == "many"
            if is_many and not is_outside:
                raise CompileError(self.now.line, "'many' only works for what is outside. Here, name the memory itself")
            if is_many:
                self.next()
            kind = self.name("a type")
            param = self.name("a parameter name")
            params.append(tree.Field(kind.text, param.text, param.line))
            params[-1].is_many = is_many
        return name, params, self.name("a return type").text if self.accept("->") else None

    # Statements

    def statement(self):
        line = self.now.line
        if self.now.text in ("expects", "promises") and self.now.kind == "keyword":
            is_expected = self.next().text == "expects"
            start = self.at
            return tree.Promise(is_expected, self.expression(), self.words(start), line)
        if self.accept("return"):
            return tree.Return(self.expression(), line)
        if self.accept("remove"):
            group, names = self.memory_name(), self.names()
            if not names and self.now.text != "where":
                self.expect("where")
            return tree.Remove(group, self.expression() if self.accept("where") else None, line, names)
        if self.accept("together"):
            return tree.Together(self.block(self.statement), line)
        if self.accept("tell"):
            return tree.Tell(self.name("the name of a file").text, self.message(), line)
        if self.accept("announce"):
            return tree.Announce(self.message(), line)
        if self.accept("clear"):
            return tree.Clear(self.memory_name(), line)
        if self.accept("repeat"):
            self.expect("until")
            return tree.Repeat(self.expression(), self.block(self.statement), line)
        if self.accept("add"):
            value = self.expression()
            self.expect("to")
            return tree.Add(value, self.memory_name(), line)
        if self.accept("load"):
            return self.file(tree.Load, "from", line)
        if self.accept("save"):
            return self.file(tree.Save, "to", line)
        if self.accept("stop"):
            return tree.Stop(self.text("a message in quotes"), line)
        if self.accept("in"):
            return self.in_order(line)
        if self.accept("find"):
            return self.find(line)
        if self.now.text == "each" and self.now.kind == "name" and self.tokens[self.at + 1].kind == "name":
            return self.each(line)
        if self.accept("when"):
            return tree.Choose([self.case()], [], line)
        if self.accept("choose"):
            return self.choose(line)
        if self.now.text in ("wait", "take") and self.now.kind == "name" and self.tokens[self.at + 1].text not in ("=", "."):
            if self.in_story:
                return self.wait(line) if self.now.text == "wait" else self.take(line)
            if self.tokens[self.at + 1].text != "(":
                raise CompileError(line, f"only a story can {self.now.text}, because it takes time")
        target = self.atom()
        if isinstance(target, tree.Call):
            return tree.Run(target, line)
        if not isinstance(target, tree.Path):
            raise CompileError(line, "expected a statement")
        self.expect("=")
        value, names = self.expression(), self.names()
        where = self.expression() if self.accept("where") else None
        return tree.Assign(target, value, where, line, names)

    def wait(self, line):
        start = self.at
        self.next()
        if self.accept("until"):
            question = self.expression()
            return tree.Wait(None, question, self.words(start), line)
        seconds = self.expression()
        return tree.Wait(seconds, None, self.words(start), line)

    def take(self, line):
        start = self.at
        self.next()
        seconds = self.expression()
        self.expect("as")
        name = self.name("a name for how far it is, from 0 to 1").text
        words = self.words(start)
        return tree.Take(seconds, name, self.block(self.statement), words, line)

    def names(self):
        """named is_orc, 7"""
        if not self.accept("named"):
            return None
        names = [self.expression()]
        while self.accept(","):
            names.append(self.expression())
        return names

    def words(self, start):
        """The source from this token up to here, in one line."""
        out = ""
        for token in self.tokens[start:self.at]:
            if token.kind == "newline":
                continue
            text = f'"{token.text}"' if token.kind == "text" else token.text
            is_tight = text in (")", ",", ".") or out.endswith(("(", ".")) or out == "" or \
                (text == "(" and out[-1].isalnum() and out.split()[-1] not in ("and", "or", "not"))
            out += text if is_tight else " " + text
        return out

    def text(self, what):
        if self.now.kind != "text":
            raise CompileError(self.now.line, f"expected {what} but found '{self.now.text}'")
        return self.next().text

    def file(self, kind, word, line):
        group = self.memory_name()
        self.expect(word)
        path = [self.expression()]
        while self.accept(","):
            path.append(self.expression())
        if self.now.text != "otherwise":
            raise CompileError(line, "files can go wrong, so say what happens then: otherwise { ... }")
        self.expect("otherwise")
        return kind(group, path, self.block(self.statement), line)

    def in_order(self, line):
        self.expect("order")
        if self.accept("touching"):
            return self.in_pairs(line)
        group = self.memory_name()
        self.expect("as")
        item = self.name("a name for each item").text
        place = self.name("a name for the position").text if self.accept("at") else None
        where = self.expression() if self.accept("where") else None
        nearest = self.nearest()
        return tree.InOrder(group, item, place, where, self.block(self.statement), line, nearest)

    def find(self, line):
        group = self.memory_name()
        self.expect("as")
        item = self.name("a name for what is found").text
        place = self.name("a name for the position").text if self.accept("at") else None
        names = self.names()
        where = self.expression() if self.accept("where") else None
        nearest = self.nearest()
        body, otherwise = self.block(self.statement), []
        if self.now.text == "otherwise" and self.now.kind == "keyword":
            self.next()
            otherwise = self.block(self.statement)
        return tree.Find(group, item, place, where, nearest, body, otherwise, line, names)

    def nearest(self):
        if not self.accept("nearest"):
            return None
        return self.nearest_to() if self.accept("to") else self.expression()

    def nearest_to(self):
        place, within = self.expression(), None
        if self.now.text == "within" and self.now.kind == "name":
            self.next()
            within = self.expression()
        return tree.NearestTo(place, within)

    def each(self, line):
        self.next()
        group = self.memory_name()
        item = self.name("a name for each item").text if self.accept("as") else None
        place = self.name("a name for the position").text if self.accept("at") else None
        where = self.expression() if self.accept("where") else None
        return tree.Each(group, item, place, where, self.block(self.statement), line)

    def in_pairs(self, line):
        group = self.memory_name()
        self.expect("as")
        items, places = [], []
        for which in ("one", "the other"):
            if items:
                self.expect("and")
            items.append(self.name(f"a name for {which}").text)
            places.append(self.name("a name for the position").text if self.accept("at") else None)
        return tree.InPairs(group, items, places, self.block(self.statement), line)

    def case(self):
        question = self.expression()
        return question, self.block(self.statement)

    def choose(self, line):
        self.expect("{")
        self.skip_lines()
        cases = []
        while self.accept("when"):
            cases.append(self.case())
            self.skip_lines()
        if not cases or self.now.text != "otherwise":
            raise CompileError(line, "choose needs at least one 'when', then an 'otherwise' at the end")
        self.expect("otherwise")
        otherwise = self.block(self.statement)
        self.skip_lines()
        self.expect("}")
        return tree.Choose(cases, otherwise, line)

    # Expressions, loosest binding first

    LEVELS = [["or"], ["and"], ["<", "<=", ">", ">=", "==", "!="], ["+", "-"], ["*", "/"]]

    def expression(self, level=0):
        if level == len(self.LEVELS):
            return self.unary()
        left = self.expression(level + 1)
        while self.now.kind in ("symbol", "keyword") and self.now.text in self.LEVELS[level]:
            op = self.next()
            left = tree.Binary(op.text, left, self.expression(level + 1), op.line)
        return left

    def unary(self):
        line = self.now.line
        for op in ("-", "not"):
            if self.accept(op):
                return tree.Unary(op, self.unary(), line)
        return self.atom()

    def atom(self):
        token = self.next()
        if token.kind in ("int", "float"):
            return tree.Number(token.text, token.kind == "float", token.line)
        if token.kind == "text":
            return tree.Text(token.text, token.line)
        if token.text == "(" and token.kind == "symbol":
            inside = self.expression()
            self.expect(")")
            return inside
        if token.kind == "keyword" and token.text == "count":
            self.expect("(")
            is_touching = self.accept("touching") is not None
            group = self.memory_name()
            self.expect(")")
            return tree.Count(group, token.line, is_touching)
        if token.kind == "keyword" and token.text == "part":
            self.expect("(")
            group = self.memory_name()
            self.expect(",")
            start = self.expression()
            self.expect(",")
            length = self.expression()
            self.expect(")")
            return tree.Part(group, start, length, token.line)
        if token.kind == "keyword" and token.text == "sum":
            self.expect("(")
            inside = self.expression()
            self.expect(")")
            return tree.Sum(inside, token.line)
        if token.kind == "keyword" and token.text == "touching":
            return tree.Touching(tree.Path(self.path_parts(self.name("a memory name").text), token.line), token.line)
        if token.kind == "name":
            if self.accept("("):
                return tree.Call(token.text, self.arguments(), token.line)
            parts = self.path_parts(token.text)
            if len(parts) == 2 and isinstance(parts[1], str) and self.accept("("):
                return tree.Call(".".join(parts), self.arguments(), token.line)     # maths.between(...)
            return tree.Path(parts, token.line)
        raise CompileError(token.line, f"expected a value but found '{token.text}'")

    def arguments(self):
        args = []
        while not self.accept(")"):
            if args:
                self.expect(",")
            args.append(self.expression())
        return args

    def path_parts(self, first):
        parts = [first]
        while self.accept("."):
            if self.now.kind == "int":
                parts.append(int(self.next().text))
            elif self.now.kind in ("name", "keyword"):
                parts.append(self.next().text)
            else:
                raise CompileError(self.now.line,
                                   "after a dot, use a field, a number or a variable (no math in a path)")
        return parts


def parse(tokens):
    return Parser(tokens).program()
