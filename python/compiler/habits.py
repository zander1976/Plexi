"""What people bring from other languages, and what Plexi says instead. selfhost/compile.plexi has the same words, at the same places.
Only where it cannot be Plexi: a variable called range, while or append still works."""

IF = "Plexi says `when`, not `if`: when speed > 3 { ... }"
ELSE = "Plexi says `otherwise` inside a choose: choose { when speed > 3 { ... } otherwise { ... } }"
FOR_RANGE = "Plexi says `count`, not `for`: count i below 10 { ... } goes from 0 to 9"
FOR_IN = "Plexi says `in order`, not `for`: in order xs as x { ... }"
WHILE = "Plexi says `repeat until`, not `while`, and says when to stop: repeat until t >= 10 { ... }"
SWITCH = "Plexi says `choose`, not `switch`: choose { when x == 1 { ... } otherwise { ... } }"
STEP = "Plexi has no ++ or +=: write i = i + 1"
DECLARE = "Plexi needs no type here: n = 3. The value says what it is"
INDEX = "Plexi says a.i, not a[i]: a.3, a.i, or a.(i + 1) for maths"
LIST = "Plexi has no [ ]: say how many there can be, xs = room for 10 int in memory, then add 3 to xs"
AND = "Plexi says `and`, not &&: when a > 0 and b > 0 { ... }"
OR = "Plexi says `or`, not ||: when a > 0 or b > 0 { ... }"
NOT = "Plexi says `not`, not !: when not done { ... }. Different is !="
REST = "Plexi says rest(a, b), not a % b: rest(7, 2) is 1"
POWER = "Plexi has no ^ or **: write x * x, or pow(x, y) with use maths"
SEMICOLON = "a line ends by itself in Plexi, so it needs no ;"
COLON = "Plexi puts a block in { }, not behind a colon: def start() { ... }"
SAME = "== asks if two are the same. To give a value, write one =: n = 3"
ASK = "a question compares with ==, not =: when x == 3 { ... }"
RETURN = "return gives something back: return x. A function without -> just ends at its }"
DEF = "Plexi says def for a function: def twice(int n) -> int { return n * 2 }"

# Behind "unknown name 'null'" and "there is no function called 'sqrt'", when nobody made one with that name
NAMES = {"null": ". There is no nothing in Plexi: use 0, or find ... otherwise { ... } for what may not be there"}
for _word in ("None", "nil", "NULL", "undefined", "nullptr"):
    NAMES[_word] = NAMES["null"]
for _word in ("True", "False", "TRUE", "FALSE"):
    NAMES[_word] = ". Plexi writes true and false in small letters"
FUNCTIONS = {"sqrt": ". Plexi says root(x)", "len": ". Plexi says count(xs)", "length": ". Plexi says count(xs)",
             "append": ". Plexi says add 3 to xs", "push": ". Plexi says add 3 to xs", "push_back": ". Plexi says add 3 to xs"}

DECLARED = {"int", "float", "double", "int64", "bool", "byte", "text", "vec3", "vec4", "let", "var", "auto", "string", "char", "long"}
FUNCTION_WORDS = {"function", "fn", "func", "fun", "void"}


def character(text, at):
    """A letter that is no Plexi, or None"""
    letter, after = text[at], text[at + 1:at + 2]
    if letter == "[":
        return LIST if after == "]" else INDEX
    return {"]": INDEX, "&": AND, "|": OR, "!": NOT, "%": REST, "^": POWER, ";": SEMICOLON, ":": COLON}.get(letter)


def symbols(text, at):
    """+= -= *= /= ++ and ** are one thing elsewhere, and never Plexi"""
    letter, after = text[at], text[at + 1:at + 2]
    if letter == "*" and after == "*":
        return POWER
    if letter in "+-*/" and after == "=" or letter == "+" and after == "+":
        return STEP
    return None


def name_habit(name):
    return NAMES.get(str(name), "")


def function_habit(name):
    return FUNCTIONS.get(str(name).split(".")[-1], "")
