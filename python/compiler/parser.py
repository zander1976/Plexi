"""Step 2: tokens in, tree out. One method per piece of grammar."""
from . import habits, tree
from .errors import CompileError
from .lexer import ALWAYS, LIKE_CALLS, dotted, words_of

# A line that ends with one of these is not finished, so the next one belongs to it.
GOES_ON = {"+", "-", "*", "/", "<", "<=", ">", ">=", "==", "!=", "=", ",", ".", "->", "and", "or", "not"}


def join_lines(tokens):
    kept = []
    for token in tokens:
        if token.kind == "newline" and kept and kept[-1].kind in ("symbol", "keyword") and kept[-1].text in GOES_ON:
            continue
        kept.append(token)
    return kept


CONTRACT = ("shows", "told", "announces", "uses")


class Parser:
    def __init__(self, tokens):
        self.tokens = join_lines(tokens)
        self.at = 0
        self.in_story = False       # wait and take are only special words there

    # Small helpers

    @property
    def now(self):
        return self.tokens[self.at]

    def next(self):
        token = self.now
        self.at = min(self.at + 1, len(self.tokens) - 1)        # behind the end is still the end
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

    def expect_word(self, text):
        """A word that only means something here, so everywhere else it can be a name."""
        if self.now.kind != "name" or self.now.text != text:
            raise CompileError(self.now.line, f"expected '{text}' but found '{self.now.text}'")
        return self.next()

    @property
    def after(self):
        return self.tokens[min(self.at + 1, len(self.tokens) - 1)]

    @staticmethod
    def is_name(token):
        return token.kind == "name" or token.kind == "keyword" and token.text not in ALWAYS

    def accept_before(self, text, *following):
        """This word, but only if one of these comes next. Otherwise it is a name that somebody gave."""
        return self.accept(text) if self.after.text in following else None

    def name(self, what):
        if not self.is_name(self.now):
            raise CompileError(self.now.line, f"expected {what} but found '{self.now.text}'")
        return self.next()

    def memory_name(self):
        """touches, or physics.touches for memory in another file"""
        name = self.name("a memory name").text
        return dotted([name, self.name("a memory name").text]) if self.accept(".") else name

    def skip_lines(self):
        while self.now.kind == "newline":
            self.next()

    def end_line(self):
        if self.now.kind == "newline":
            self.next()
        elif self.now.text != "}":
            if self.now.text in ("otherwise", "else"):
                raise CompileError(self.now.line, habits.ELSE)
            raise CompileError(self.now.line, f"expected the line to end but found '{self.now.text}'")

    def block(self, read_one, has_commas=False):
        """{ one per line }, and for what a layout is made of also { vec3 place, int health }"""
        self.expect("{")
        items = []
        self.skip_lines()
        while not self.accept("}"):
            items.append(read_one())
            while has_commas and self.accept(","):
                items.append(read_one())
            self.end_line()
            self.skip_lines()
        return items

    # Top level

    def program(self):
        constants, layouts, groups, functions, listeners, uses, outside, stories, meetings = [], [], [], [], [], [], [], [], []
        contract, shapes = None, []
        self.skip_lines()
        while self.now.kind != "end":
            if self.accept("layout"):
                layouts.append(self.layout())
            elif self.accept("constant"):
                constants.append(self.constant())
            elif self.accept("memory"):
                life = self.next().text if self.is_name(self.now) else None
                made = self.block(self.group)
                for group in made:
                    group.life = life
                groups.extend(made)
            elif self.accept("def"):
                functions.append(self.function())
            elif self.accept("when"):
                rule = self.listener()
                (meetings if isinstance(rule, tree.Meeting) else listeners).append(rule)
            elif self.now.text == "use" and self.now.kind == "keyword":
                line = self.next().line
                uses.append((self.name("the name of a package").text, line))
            elif self.now.text == "contract" and self.now.kind == "name":
                if contract:
                    raise CompileError(self.now.line, "a file has one contract, and this is the second one")
                contract = self.contract()
            elif self.now.text == "file" and self.after.text == "layout":
                self.next()
                shapes.append(self.file_layout())
            elif self.now.text == "table" and self.now.kind == "name":
                groups.append(self.table())
            elif self.now.text == "story" and self.now.kind == "name":
                stories.append(self.story())
            elif self.accept("outside"):
                library = self.name("the name of what is outside")
                outside.append(tree.Outside(library.text, self.block(self.outside), library.line))
            else:
                self.function_habit()
                raise CompileError(self.now.line,
                                   f"expected constant, layout, memory, def or when but found '{self.now.text}'")
            self.end_line()
            self.skip_lines()
        return tree.Program(constants, layouts, groups, functions, listeners, uses, outside, stories, meetings, contract, shapes)

    def listener(self):
        line = self.now.line
        sender = None
        if self.after.text in (".", "as"):
            return self.meeting(line)
        if not self.accept("told"):
            sender = self.name("told, or the name of a file").text
            self.expect("announces")
        layout = self.name("what kind of message").text
        self.expect("as")
        item = self.name("a name for the message").text
        where = self.expression() if self.accept("where") else None
        return tree.Listener(sender, layout, item, where, self.block(self.statement), line)

    def contract(self):
        line, lists, promises = self.next().line, {word: [] for word in CONTRACT}, []

        def one_line():
            word = self.now
            if word.text == "promises":
                promises.append(self.statement())
            elif word.text in CONTRACT:
                self.next()
                lists[word.text].append((self.name("a name").text, word.line))
                while self.accept(","):
                    lists[word.text].append((self.name("a name").text, word.line))
            else:
                raise CompileError(word.line, f"a contract has {', '.join(CONTRACT)} and promises, not '{word.text}'")
        self.block(one_line)
        return tree.Contract(lists, promises, line)

    def meeting(self, line):
        groups, items = [self.memory_name()], []
        self.expect("as")
        items.append(self.name("a name for the first one").text)
        self.expect_word("meets")
        only_nearest = self.now.text == "nearest" and self.is_name(self.after) and self.after.text != "as" and self.next() is not None
        groups.append(self.memory_name())
        self.expect("as")
        items.append(self.name("a name for the second one").text)
        self.expect_word("within")
        within = self.expression()
        where = self.expression() if self.accept("where") else None
        return tree.Meeting(groups, items, within, where, self.block(self.statement), line, only_nearest)

    def message(self):
        line = self.now.line
        value = self.atom()
        if not isinstance(value, tree.Call) or "." in value.name:
            raise CompileError(line, "a message is written like goal(1, 2), where goal is a layout")
        return value

    def constant(self):
        name = self.name("a constant name")
        self.expect("=")
        if self.now.text == "bit" and self.after.text == "(":       # constant is_solid = bit(0)
            self.next()
            self.expect("(")
            which = self.next()
            if which.kind != "int" or int(which.text) > 31:
                raise CompileError(which.line, "an int has bit(0) to bit(31)")
            self.expect(")")
            value = 1 << int(which.text)
            return tree.Constant(name.text, tree.Number(str(value - (1 << 32) if value >> 31 else value), False, name.line), name.line)
        if self.now.text in ("vec3", "vec4") and self.after.text == "(":   # constant sky = vec3(0.1, 0.1, 0.2)
            made = self.expression()
            plain = lambda a: isinstance(a, tree.Number) or isinstance(a, tree.Unary) and a.op == "-" and isinstance(a.value, tree.Number)
            if not isinstance(made, tree.Call) or len(made.args) != int(made.name[3]) or not all(map(plain, made.args)):
                raise CompileError(name.line, f"a constant {made.name if isinstance(made, tree.Call) else 'vec3'} is made of plain numbers: {name.text} = vec3(0.1, 0.1, 0.2)")
            return tree.Constant(name.text, made, name.line)
        if self.now.text in ("true", "false") and self.now.kind == "name":      # constant varied = false
            return tree.Constant(name.text, self.atom(), name.line)
        if self.now.kind == "text":                                 # constant dog = "dog": text_constants.py has put it where it is used
            return tree.Constant(name.text, self.atom(), name.line)
        sign = "-" if self.accept("-") else ""
        if self.now.kind not in ("int", "float"):
            raise CompileError(self.now.line, "a constant must be a plain number, true or false, a text in quotes, or a vec3 or vec4 of plain numbers")
        number = self.atom()
        number.text = sign + number.text
        return tree.Constant(name.text, number, name.line)

    def layout(self):
        name, says = self.name("a layout name"), []

        def one_line():
            if self.now.text == "says" and self.after.kind == "text":
                self.next()
                says.append(self.text("words in quotes"))
                return None
            return self.field()
        fields = [field for field in self.block(one_line, True) if field]
        if len(says) > 1:
            raise CompileError(name.line, f"'{name.text}' says two things")
        return tree.Layout(name.text, fields, name.line, says[0] if says else None)

    def file_layout(self):
        """file layout head { 4 byte magic = "PACK"   int version = 29   skip 8   ushort first }"""
        self.expect("layout")
        name = self.name("a layout name")

        def one_line():
            line = self.now.line
            if self.now.text == "skip" and self.after.kind == "int":
                self.next()
                return tree.FilePart("byte", None, int(self.next().text), None, line)
            count = int(self.next().text) if self.now.kind == "int" else 1
            kind, name = self.name("a type").text, self.name("a field name").text
            value = None
            if self.accept("="):
                sign = "-" if self.accept("-") else ""
                value = self.atom()
                if not isinstance(value, (tree.Number, tree.Text)):
                    raise CompileError(line, "what it should be is a plain number, or text in quotes")
                if isinstance(value, tree.Number):
                    value.text = sign + value.text
            return tree.FilePart(kind, name, count, value, line)
        parts = self.block(one_line, True)
        if not any(part.name for part in parts):
            raise CompileError(name.line, f"layout '{name.text}' has no fields")
        return tree.FileLayout(name.text, parts, name.line)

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
        is_inbox = self.accept_before("inbox", "for") is not None
        is_room = is_inbox or self.accept_before("room", "for") is not None
        if is_room:
            self.expect("for")
            if self.now.kind != "int":
                raise CompileError(self.now.line, "'room for' and 'inbox for' need a count")
        count = int(self.next().text) if self.now.kind == "int" else None
        sizes = [count] if count is not None and self.now.text == "by" else None
        while sizes and self.accept("by"):         # cells = 20 by 30 cell
            if self.now.kind != "int":
                raise CompileError(self.now.line, "after 'by' comes how many there are, like 20 by 30 float")
            sizes.append(int(self.next().text))
            count *= sizes[-1]
        if sizes and is_room:
            raise CompileError(name.line, "a room grows, so it has only one count. Make it 20 by 30 float without room")
        kind = self.name("a type")
        start = None
        if self.accept("("):
            start = self.expression()
            self.expect(")")
        packing, box, names, near, on_gpu = "item", None, None, None, False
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
            if self.now.text == "on" and self.now.kind == "name":
                self.next()
                self.expect_word("gpu")
                on_gpu = True
                continue
            self.expect("packed")
            self.expect("by")
            word = self.name("item or field")
            if word.text not in ("item", "field"):
                raise CompileError(word.line, "packing is 'by item' or 'by field'")
            packing = word.text
        return tree.Group(name.text, count, kind.text, packing, start, is_room, is_inbox, name.line, box, names, near, None, on_gpu, sizes=sizes)

    def table(self):
        """table states of state { look = 12, 10, stand }"""
        self.next()
        name = self.name("a name for the table")
        self.expect_word("of")
        kind, packing = self.name("a type"), "item"
        if self.accept(","):
            self.expect("packed")
            self.expect("by")
            packing = self.name("item or field").text
            if packing not in ("item", "field"):
                raise CompileError(name.line, "packing is 'by item' or 'by field'")
        rows = self.block(self.table_row)
        if not rows:
            raise CompileError(name.line, "a table cannot change, so an empty one is of no use")
        return tree.Group(name.text, len(rows), kind.text, packing, None, False, False, name.line, rows=rows)

    def table_row(self):
        name = None
        if self.is_name(self.now) and self.after.text == "=" and self.after.kind == "symbol":
            name = self.name("a name for this row")
            self.expect("=")
        line, values = self.now.line, [self.expression()]
        while self.accept(","):
            values.append(self.expression())
        return name and name.text, line, values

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
        may_change = []
        while self.now.text == "into_":             # only givens.py writes that
            self.next()
            may_change.append(self.memory_name())
        body = self.block(self.statement)
        first = next((i for i, one in enumerate(body) if not isinstance(one, tree.Promise)), len(body))
        return tree.Function(name.text, params, returns, body[first:], name.line, body[:first], may_change)

    def promised(self, is_outside=False):
        """name(int a, int b) -> int"""
        name = self.name("a function name")
        self.expect("(")
        params = []
        while not self.accept(")"):
            if params:
                self.expect(",")
            is_many = self.now.text == "many"
            if is_many:
                self.next()
            kind = self.name("a type")
            param = self.name("a parameter name")
            params.append(tree.Field(kind.text, param.text, param.line))
            params[-1].is_many = is_many
        return name, params, self.name("a return type").text if self.accept("->") else None

    # Statements

    def begins_with_name(self):
        """to = 5, order.x = 5 and clear(5) are not about the words to, order and clear."""
        after = self.after.text if self.after.kind == "symbol" else ""
        if self.in_story and self.now.text in ("wait", "take") and after == "(":
            return False
        return self.is_name(self.now) and (after in ("=", ".") or after == "(" and self.now.text not in LIKE_CALLS)

    def token_at(self, n):
        return self.tokens[min(self.at + n, len(self.tokens) - 1)]

    def function_habit(self):
        """function twice(n), void start() or int twice(int n): a function as other languages write it"""
        word, after = self.now.text, self.after
        if self.now.kind == "name" and self.is_name(after) and (word in habits.FUNCTION_WORDS or word in habits.DECLARED and self.token_at(2).text == "("):
            raise CompileError(self.now.line, habits.DEF)

    def asks_with_one(self):
        """when x = 3 {: from here to the { of this line"""
        n = 0
        while self.token_at(n).kind not in ("newline", "end") and self.token_at(n).text != "{":
            if self.token_at(n).kind == "symbol" and self.token_at(n).text == "=":
                raise CompileError(self.token_at(n).line, habits.ASK)
            n += 1

    def habit(self):
        """A line that begins the way another language does. Where it can be Plexi, it is not"""
        now, after, line = self.now, self.after, self.now.line
        word = now.text if now.kind in ("name", "keyword") else None
        given = after.kind == "symbol" and after.text in ("=", ".")       # if = 3 is a variable called if
        if word is None:
            return
        if word == "otherwise" or word == "elif" and not given or word == "else" and after.text in ("{", "if"):
            raise CompileError(line, habits.ELSE)
        if word == "for" and self.is_name(after):
            raise CompileError(line, habits.FOR_RANGE if self.token_at(3).text == "range" else habits.FOR_IN)
        messages = {"if": habits.IF, "while": habits.WHILE, "switch": habits.SWITCH}
        if now.kind == "name" and word in messages and not given:
            raise CompileError(line, messages[word])
        if now.kind == "name" and word in habits.DECLARED and self.is_name(after) and self.token_at(2).text == "=":
            raise CompileError(line, habits.DECLARE)
        self.function_habit()
        if word == "return" and (after.kind in ("newline", "end") or after.text == "}"):
            raise CompileError(line, habits.RETURN)
        if self.is_name(now) and after.kind == "symbol" and after.text == "==":
            raise CompileError(line, habits.SAME)
        if word == "when" or word == "repeat" and after.text == "until":
            self.asks_with_one()

    def statement(self):
        line = self.now.line
        self.habit()
        if self.begins_with_name():
            return self.change(line)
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
            if self.accept("as"):
                kind = self.name("a file layout").text
                self.expect("to")
                return tree.AddAs(value, kind, self.memory_name(), line)
            self.expect("to")
            return tree.Add(value, self.memory_name(), line)
        if self.accept("load"):
            return self.file(tree.Load, "from", line)
        if self.accept("save"):
            return self.file(tree.Save, "to", line)
        if self.now.text == "leave" and self.now.kind == "name" and (self.after.kind in ("newline", "end") or self.after.text == "}"):      # alone on its line. Elsewhere it is a name
            self.next()
            return tree.Leave(line)
        if self.accept("stop"):
            if self.now.kind == "name":                                  # stop why: what is in a text memory
                return tree.Stop(None, line, self.memory_name())
            return tree.Stop(self.text("a message in quotes, or a memory of bytes with the words"), line)
        if self.accept("in"):
            return self.in_order(line)
        if self.accept("find"):
            return self.find(line)
        if self.now.text == "count" and self.is_name(self.after):
            return self.count_up(line)
        if self.now.text == "each" and self.now.kind == "name" and self.is_name(self.after):
            return self.each(line)
        if self.accept("when"):
            return tree.Choose([self.case()], [], line)
        if self.accept("choose"):
            return self.choose(line)
        if self.now.text == "spill" and self.now.kind == "name":
            self.next()
            value = self.expression()
            self.expect_word("into")
            return tree.Spill(value, tree.Path(self.path_parts(self.name("a place in memory").text), line), line)
        if self.now.text == "take" and self.after.text == "last" and self.tokens[self.at + 2].text == "of":
            return self.take_last(line)
        if self.now.text in ("wait", "take") and self.now.kind == "name":
            if self.in_story:
                return self.wait(line) if self.now.text == "wait" else self.take(line)
            raise CompileError(line, f"only a story can {self.now.text}, because it takes time")
        return self.change(line)

    def take_last(self, line):
        """take last of waiting as here { } otherwise { }. It is a when, and in it: here = the last one, and there is one less."""
        for _ in range(3):
            self.next()
        group = self.memory_name()
        self.expect("as")
        item = self.name("a name for the last one").text
        body, otherwise = self.block(self.statement), []
        if self.now.text == "otherwise" and self.now.kind == "keyword":
            self.next()
            otherwise = self.block(self.statement)
        row, count = f"{item}_last_", tree.Count(group, line, False)
        ready = [tree.Assign(tree.Path([row], line), tree.Binary("-", count, tree.Number("1", False, line), line), None, line),
                 tree.Assign(tree.Path([item], line), tree.Path([*words_of(group), row], line), None, line), tree.DropLast(group, line)]
        return tree.Choose([(tree.Binary(">", count, tree.Number("0", False, line), line), ready + body)], otherwise, line)

    def count_up(self, line):
        self.next()
        name = self.name("a name for the number").text
        first = tree.Number("0", False, line)
        has_first = self.accept("from") is not None
        if has_first:
            first = self.expression()
        is_below = self.now.text == "below" and self.now.kind == "name"
        if is_below:
            self.next()
        elif not has_first:
            raise CompileError(line, f"say where it begins and ends, like: count {name} from 1 to 4, or: count {name} below 4, which begins at 0")
        else:
            self.expect("to")
        return tree.CountUp(name, first, self.expression(), is_below, self.block(self.statement), line)

    def change(self, line):
        """x = 5, or a function that does something"""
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
            text = f'"{token.text}"' if token.kind == "text" else "result" if token.text.endswith("_gives_") else token.text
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
        after = []
        if kind is tree.Load and self.now.text == "after":
            self.next()
            after = [self.expression()]
        meanwhile = None
        if kind is tree.Load and self.now.text == "meanwhile" and self.after.text == "{":       # load ... after ... meanwhile { this, while it reads } otherwise { }
            self.next()
            meanwhile = self.block(self.statement)
        if self.now.text != "otherwise":
            raise CompileError(line, "files can go wrong, so say what happens then: otherwise { ... }")
        self.expect("otherwise")
        if meanwhile is not None:
            return kind(group, path, self.block(self.statement), line, after[0] if after else None, meanwhile)
        return kind(group, path, self.block(self.statement), line, *after)

    def in_order(self, line):
        self.expect("order")
        if self.is_name(self.after) and self.after.text != "as" and self.accept("touching"):
            return self.in_pairs(line)
        group = self.memory_name()
        if self.accept("from"):
            return self.in_file(group, line)
        self.expect("as")
        item = self.name("a name for each item").text
        others = self.others()
        place = self.name("a name for the position").text if self.accept("at") else None
        where = self.expression() if self.accept("where") else None
        nearest = self.nearest()
        return tree.InOrder(group, item, place, where, self.block(self.statement), line, nearest, others)

    def in_file(self, kind, line):
        """in order cut from bytes at 100 for size as it at i { }: a count, and in it: it = read cut number i from bytes at 100"""
        group = self.memory_name()
        self.expect("at")
        at = self.expression()
        self.expect("for")
        long = self.expression()
        self.expect("as")
        item = self.name("a name for each item").text
        place = self.name("a name for the position").text if self.accept("at") else f"{item}_row_"
        begins = tree.Path([f"{item}_begins_"], line)               # worked out once, whatever happens inside
        first = tree.Assign(tree.Path([item], line), tree.Read(kind, group, begins, tree.Path([place], line), line), None, line)
        return tree.Several([tree.Assign(begins, at, None, line), tree.CountUp(place, tree.Number("0", False, line), tree.RowsIn(kind, long, line), True, [first, *self.block(self.statement)], line)], line)

    def others(self):
        """in order names as name, ages as age: lists that go along"""
        others = []
        while self.accept(","):
            group = self.memory_name()
            self.expect("as")
            others.append((group, self.name("a name for each item").text))
        return others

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
        return self.nearest_to() if self.after.text not in ("{", ".", "*", "/", "+") and self.accept("to") else self.expression()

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
        others = self.others() if item else []
        place = self.name("a name for the position").text if self.accept("at") else None
        places = [place] if place and self.now.text == "," else None
        while places and self.accept(","):         # each cells as c at y, x
            places.append(self.name("a name for the position").text)
        if places:
            place = "_".join(places) + "_at_"
        where = self.expression() if self.accept("where") else None
        return tree.Each(group, item, place, where, self.block(self.statement), line, others, places)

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
        self.asks_with_one()
        question = self.expression()
        return question, self.block(self.statement)

    def choose(self, line):
        self.expect("{")
        self.skip_lines()
        cases = []
        while self.accept("when"):
            cases.append(self.case())
            self.skip_lines()
        if not cases:
            raise CompileError(line, "choose needs at least one 'when', and an 'otherwise' at the end if something is left to do")
        otherwise = []                  # without one, nothing happens when no when is true
        if self.accept("otherwise"):
            otherwise = self.block(self.statement)
            self.skip_lines()
        self.expect("}")
        return tree.Choose(cases, otherwise, line)

    # Expressions, loosest binding first

    LEVELS = [["or"], ["and"], ["<", "<=", ">", ">=", "==", "!=", "has"], ["+", "-", "with", "without"], ["*", "/"]]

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
            return self.behind(inside)
        is_called = self.now.text == "(" and self.now.kind == "symbol"
        if is_called and token.kind == "keyword" and token.text == "count":
            self.expect("(")
            is_touching = self.after.text not in (")", ".") and self.accept("touching") is not None
            group = self.memory_name()
            self.expect(")")
            return tree.Count(group, token.line, is_touching)
        if is_called and token.kind == "keyword" and token.text == "part":
            self.expect("(")
            group = self.memory_name()
            self.expect(",")
            start = self.expression()
            self.expect(",")
            length = self.expression()
            self.expect(")")
            return tree.Part(group, start, length, token.line)
        if is_called and token.kind == "keyword" and token.text == "sum":
            self.expect("(")
            inside = self.expression()
            self.expect(")")
            return tree.Sum(inside, token.line)
        if token.kind == "keyword" and token.text == "touching" and self.now.kind == "name":
            return tree.Touching(tree.Path(self.path_parts(self.name("a memory name").text), token.line), token.line)
        if token.text == "read" and self.is_name(self.now) and self.after.text in ("from", "number"):
            kind, number = self.next().text, None
            if self.now.text == "number":
                self.next()
                number = self.expression()
            self.expect("from")
            group = self.memory_name()
            self.expect("at")
            return tree.Read(kind, group, self.expression(), number, token.line)
        if self.is_name(token):
            if self.accept("("):
                return self.behind(tree.Call(token.text, self.arguments(), token.line))
            parts = self.path_parts(token.text)
            if len(parts) > 1 and isinstance(parts[-1], str) and self.accept("("):      # maths.between(...) or here.length()
                return self.behind(tree.Call(dotted(parts), self.arguments(), token.line, tree.Path(parts[:-1], token.line)))
            return tree.Path(parts, token.line)
        raise CompileError(token.line, f"expected a value but found '{token.text}'")

    def behind(self, value):
        """way(v).x and (a + b).length(), as many as there are"""
        while self.now.text == "." and self.now.kind == "symbol":
            line = self.now.line
            parts = self.path_parts(None)[1:]
            is_call = isinstance(parts[-1], str) and self.accept("(")
            inside = parts[:-1] if is_call else parts
            value = tree.Inside(value, inside, line) if inside else value
            if is_call:
                value = tree.Call(dotted(["?", parts[-1]]), self.arguments(), line, value)
        return value

    def arguments(self):
        args = []
        while not self.accept(")"):
            if args:
                self.expect(",")
            if self.now.kind == "name" and self.now.text == "into" and (self.after.kind == "name" or self.after.kind == "keyword" and self.after.text not in ALWAYS):
                # fill(into weights). Alone it is a name
                line = self.next().line
                args.append(tree.Into(self.expression(), line))
            else:
                args.append(self.expression())
        return args

    def path_parts(self, first):
        parts = [first]
        while self.accept("."):
            if self.now.kind == "int":
                parts.append(int(self.next().text))
            elif self.now.kind in ("name", "keyword"):
                parts.append(self.next().text)
            elif self.now.text == "(" and self.now.kind == "symbol":
                line = self.next().line
                parts.append(tree.Index(self.expression(), line))
                self.expect(")")
            else:
                raise CompileError(self.now.line, "after a dot, use a field, a number, a variable or maths in ( )")
        return parts


def parse(tokens):
    """One file. A size made of constants is a number by now when it came through understand(). Alone, a name it cannot know counts as 1:
    who parses one file alone wants to know what is in it, not how big"""
    from .sizes import sizes_in, constants_of, without_settings
    from .said import said
    from .worked_out import with_constants_worked_out
    tokens = with_constants_worked_out({"main": without_settings(tokens)})["main"]
    return Parser(said(sizes_in(tokens, "main", constants_of({"main": tokens}), lenient=True))).program()
