# 3. Does Plexi steer to the right thing, and teach why?

84 mistakes made on purpose, in  (one folder each; what came out is in ../out3/).
Each was run with `./plexi run FOLDER`. 12 of them also went through our own compiler (`selfhost/build.sh`).

Grades: **A** says what is wrong, why, and what to write instead. **B** right, but does not teach. **C** misleading, or the wrong thing/line.
**F** accepted and wrong at run time, or a crash/traceback. **ok** = defined, documented behaviour, not really a mistake.

| grade | count |
|---|---|
| A | 16 |
| B | 38 |
| C | 15 |
| F | 11 |
| ok | 4 |

## The F ones first (accepted, wrong answer, or a crash)

| # | mistake | smallest program | what happened |
|---|---|---|---|
| c79 | integer division, then made a float (the classic) | `hits = 3` `tries = 4` `p = as_float(hits / tries)` | prints `0.00`, exit 0. No word. The checker refuses `1 / 3 * 100.0` (c07) but lets this through because `as_float` hides it |
| c18b | NaN | `x = root(-1.0)` `y = x * 2` `when y > 0 ...` | prints `?` and `not positive`, exit 0. The NaN goes on through everything. Both compilers |
| c20 | float divide by zero | `def per(float a, float b) -> float { return a / b }` `per(7.0, 0.0)` | prints `too big`, exit 0. Int /0 stops with "this divides by 0" (c19); float /0 says nothing |
| c33 | int overflow | `n = 2147483647` `n = n + 1` | prints `-2147483648`, exit 0. Both compilers. "The same bits everywhere", but silently the wrong bits |
| c21 | huge allocation | `memory { a = room for 100000000000 int }` | no Plexi message. clang warning "changes value from 100000000000 to 1215752192", then an `ld: fixup error ... ADRP out of range` and a page of linker section dump. The worst output in the review |
| c08d | float compared with `==` | `x = 0.0` `count i below 10 { x = x + 0.1 }` `when x == 1.0` | "not equal", no warning. (c08b, `0.1 + 0.2 == 0.3`, happens to be "equal" in 32-bit floats, which teaches the wrong lesson) |
| c78 | typo makes a new variable | `speed = 3.0` `sped = speed + 1` | accepted, `sped` never read. Yet `double_of(n)` with its result unused *is* refused (c49). Same mistake class, opposite answers |
| c15 | "local" that is really memory (Python habit) | `memory { score = int }` `def add_points(int p) { score = 0 ... }` | accepted; the function silently overwrites memory. By design, but nothing shows a Python/C reader that `score = 0` is not a new local |
| c85 | counting down | `count i from 10 to 1 { t = t + 1 }` | runs 0 times, no word. A `count` with constant ends that runs 0 times is almost always a mistake |
| c45 | loop that cannot end | `x = 0` `repeat until x > 10 { x = x }` | hangs (stopped by my 60 s alarm). Only a clang `-Wself-assign` warning leaks out. Not decidable in general, but "the condition's names are never changed in the body" is |

## The C ones (misleading words, or about the wrong thing)

| # | mistake | program | exact message (line) | why C |
|---|---|---|---|---|
| c02 | `i++` | `i = 0` `i++` | `line 3: expected '=' but found '+'` | sends you looking for a missing `=` |
| c03 | `i += 1` | `i += 1` | `line 3: expected '=' but found '+'` | same; every C/Python/MATLAB person types this on day 1 |
| c27 | `if` | `if x > 2 { x = 1 }` | `line 3: expected '=' but found 'x'` | takes `if` as a variable. Should say "write `when`". Selfhost: `line 3: this is not built yet here` (worse: implies `if` is coming) |
| c28 | `for i in range(10)` | | `line 3: expected '=' but found 'i'` | should say "`count i below 10`" |
| c29 | `while` | `while t < 10 {...}` | `line 3: expected '=' but found 't'` | should say "`repeat until not (...)`" |
| c72 | C declaration | `int n = 3` | `line 2: expected '=' but found 'n'` | should say "just `n = 3`; the type comes from the value" |
| c34 | `=` in a condition | `when x = 3 {` | `line 3: expected '{' but found '='` | should say "compare with `==`" |
| c08 / c08c | `else` after `when` (if/else habit) | `when x > 0 { x = 2 } otherwise { x = 3 }` | `line 3: expected the line to end but found 'otherwise'`; on the next line: `expected a value but found 'otherwise'` | the fix is `choose { when ... otherwise ... }`; nothing says so. I made this mistake myself, twice, with the tutorial open |
| c70 / c80 | scientific notation | `x = 1e5` | `line 3: 1e5: a letter on a number is its size (f p n u k M G), and a unit comes after a space: 1 e5` | there is no `1e5` at all, and the suggested `1 e5` is nonsense. For G = 6.674e-11 or 1e-9 tolerances this hits every scientist. Should accept `1e5`, or say "write `100k`, or `66.74p`" |
| c39 | slope of an expression | `s = d (x * x) / d x` | `line 3: expected the line to end but found 'x'` | REFERENCE says this is refused with "make it a function". It is not: the parser reads `d(x*x)` as a call |
| c05 | alias a group | `b = orcs` `b.0.beers = 9` | `line 6: keeping many values in a variable needs scratch memory, which is not built yet` | "not built yet" says aliases will come. The lesson should be "there are no aliases: use `orcs.0.beers`, or give `orcs` to a function" |
| c09 | sum in a parallel loop | `each orcs as it { total = total + beers }` | `line 9: this is the memory 'total', and inside each only the row itself can change. A variable needs another name` | the why is good; the fix is wrong for the intent. A local inside `each` is lost. Say "`total = sum(orcs.beers)`, or `spill beers into ...`" |
| c22 | recursion, C style | `when n <= 1 { return 1 }` `return n * fact(n - 1)` | `line 3: return must be the last line` | right rule, but hides the real refusal (recursion). After the fix: `'fact' ends up calling itself, which is not allowed yet` |

## All cases

| # | mistake (habit) | message (Python compiler, `./plexi run`) | line | grade |
|---|---|---|---|---|
| c01 | `a[3] = 1` (C) | unexpected character '[' | 3 ok | B (selfhost: "this cannot be read": C) |
| c02 | `i++` | expected '=' but found '+' | 3 | C |
| c03 | `i += 1` | expected '=' but found '+' | 3 | C |
| c04 | add 5 to `room for 3` (growing list) | run: `line 4: xs is full, it has room for 3` | 4 | B |
| c05 | `b = orcs` alias | keeping many values in a variable needs scratch memory, which is not built yet | 6 | C |
| c06 | `-> float { return n / 2 }` | expected float but this is int | 2 | B (selfhost: "this is another type than what is wanted here") |
| c07 | `1 / 3 * 100.0` | '*' does not work on int and float | 3 | B: catches it, never says "1 / 3 is 0 here" |
| c08 | `}` newline `otherwise {` | expected a value but found 'otherwise' | 5 | C |
| c08b | `0.1 + 0.2 == 0.3` | accepted, "equal" | - | F (lucky) |
| c08c | `when {} otherwise {}` | expected the line to end but found 'otherwise' | 3 | C |
| c08d | sum of ten 0.1 `== 1.0` | accepted, "not equal" | - | F |
| c09 | `total = total + beers` in each | memory 'total' ... A variable needs another name | 9 | C |
| c10 | many rows write `board.(i%10)` | inside each, all items work at once, so it can only change its own fields. For something else, send a message | 8 | A |
| c11 | `2 m + 3 s` | this adds m to s, and that cannot be: both need the same unit | 3 | A |
| c12 | `braking(3 kg)` | braking wants m/s for speed, and this gives kg | 4 | A |
| c13 | slope by an int | 'f' has no float, double, vec3 or vec4 called 'n' | 4 | B: true, but "an int has no slope, a small change of it is not possible" is in the docs and not in the message |
| c14 | early returns in `when` | return must be the last line | 3 | B |
| c14b | no return at all | 'twice' must end with a return | 2 | A- (selfhost says line 4, other words) |
| c15 | memory name used as a local | accepted, writes memory | - | F (by design) |
| c16 | `count i from 0 to 10` over 10 | run: a.10 does not exist, a has 10 items | 6 | B: add "a.0 to a.9; `count i below count(a)`" |
| c17 | 1-based, MATLAB | run: a.10 does not exist, a has 10 items | 6 | B |
| c18b | NaN from `root(-1.0)` | accepted, prints `?` | - | F |
| c19 | int / 0 | run: line 2: this divides by 0 | 2 | B |
| c20 | float / 0 | accepted, prints "too big" | - | F |
| c21 | room for 1e11 | clang warning + linker dump | - | F |
| c22 | recursion with two returns | return must be the last line | 3 | C |
| c22b | recursion, one return | 'fact' ends up calling itself, which is not allowed yet | 4 | B: no why (fixed memory, no stack) and no instead (a `count`/`repeat` loop) |
| c23 | typo `speeed` | run: unknown name 'speeed'. check: ...Did you mean 'speed'? with ^^^ | 3 | B in run, A in check. Selfhost: "nobody knows this name, or it needs a row": no name at all |
| c24 | use a name after its block | unknown name 'inner' | 4 | B: should say "it lived only inside the `{ }` of line 3" |
| c25 | `n = 0` then `n = 2.5` | expected int but this is float | 4 | B: should say "n is int since line 3; write `n = 0.0`" |
| c26 | `"a" + "b"` | '+' does not work on text and text | 3 | B |
| c27 | `if` | expected '=' but found 'x' | 3 | C |
| c28 | `for i in range` | expected '=' but found 'i' | 3 | C |
| c29 | `while` | expected '=' but found 't' | 3 | C |
| c30 | `return 3` in `def start()` | this function does not say it returns anything | 2 | B+ |
| c31 | `->` function calls a changer | 'look' returns a value, so it cannot change memory | 4 | A |
| c32 | `total = total + i`, never set | unknown name 'total' | 3 | B: should say "set `total = 0` before the loop" |
| c33 | int overflow | accepted, -2147483648 | - | F |
| c34 | `when x = 3` | expected '{' but found '=' | 3 | C |
| c35 | `&&` | unexpected character '&' | 3 | B: should say "write `and`" |
| c36 | `x ^ 2` | unexpected character '^' | 4 | B: should say "write `x * x`" (or whatever power is) |
| c37 | `7 % 2` | unexpected character '%' | 2 | B: should say "write `rest(7, 2)`" |
| c38 | spill a float | only an int can be spilled into, and this is float. Floats round, so then it would matter who is first | 8 | A |
| c39 | `d (x * x) / d x` | expected the line to end but found 'x' | 3 | C |
| c40 | `;` at line end | unexpected character ';' | 2 | B |
| c41 | `null` | unknown name 'null' | 2 | B |
| c42 | `float * int` | '*' does not work on float and int | 5 | B: never names `as_float(n)` |
| c43 | `a.(-1)` (Python) | run: a.-1 does not exist, a has 10 items | 5 | B |
| c44 | each changes the row before it | inside each ... For something else, send a message | 5 | A |
| c45 | `repeat until` that never ends | hangs | - | F |
| c46 | `!x` | unexpected character '!' | 3 | B: "write `not x`" |
| c47 | `3 s > 2.6 m` | this compares s to m, and that cannot be | 5 | A |
| c48 | `sqrt` | there is no function called 'sqrt' | 3 | B: it is `root`; one table of "others call it" would fix it |
| c49 | result of `->` unused | this result is never used | 5 | B+ |
| c50 | `use bank` for own file | 'bank' is a file here, so it cannot be a package too | 1 | A- |
| c50b | `bank.money = 5` from main | 'bank.money' belongs to bank, so only bank can change it. Add a message to an inbox of bank instead | 1 | A |
| c53 | slope through `as_int` | accepted, gives the slope of the flat side (2.0) | - | ok (docs say "as_int has no slope"; it is not refused) |
| c55 | `10m` | 10m: write 10 m for 10 metres, or 0.01 for 10 milli... | 1 | A, the model message |
| c57 | each calls a changer | ...it can only use functions with ->. What changes must be visible here | 7 | A |
| c60 | `n == 2.0` | '==' does not work on int and float | 3 | B |
| c62 | `x = 2 m` then `x = 3 s` | this gives s to something in m | 3 | A- |
| c63 | `room for 0` | the count must be at least 1 | 1 | B |
| c64 | mutual recursion | 'even' ends up calling itself, which is not allowed yet | 9 | B |
| c66 | `t = "abc"` `t.1` | keeping text in a variable is not built yet | 2 | B |
| c67 | `count i below 3000000000` | 3000000000 does not fit in an int. Next to an int64 it is one | 4 | B: second sentence is hard to parse |
| c69 | float + double | '+' does not work on float and double | 4 | B |
| c70 | `1e400` | ...a unit comes after a space: 1 e400 | 3 | C |
| c71 | `def start():` (Python) | unexpected character ':' | 1 | B |
| c72 | `int n = 3` | expected '=' but found 'n' | 2 | C |
| c73 | `area_of(2)` to a float | accepted, right | - | ok |
| c74 | each reads a row the same each changed | reads the old value (2.0) | - | ok, documented |
| c75 | slope by a memory value | 'energy' has no float, double, vec3 or vec4 called 'k' | 6 | B: docs say "memory stands still"; the message could |
| c76 | `xs = []` `xs.append(3)` | unexpected character '[' | 2 | B: the key lesson (say how many: `room for N`) is missing |
| c77 | `count x from 0.0 to 1.0` | expected int but this is float | 3 | B |
| c78 | typo creates unused variable | accepted | - | F |
| c79 | `as_float(hits / tries)` | accepted, 0.00 | - | F |
| c80 | `1e5` | ...a unit comes after a space: 1 e5 | 3 | C |
| c85 | `count i from 10 to 1` | accepted, 0 times | - | F |
| c88 | `a.(0.0)` | this is float, but an index must be int | 5 | B |
| c89 | read past count, within room | run: a.5 does not exist, a has 3 items | 5 | A- (good: it knows count, not room) |
| c90 | slope by a name the function lacks | 'f' has no float ... called 'y' | 4 | B: could list what it has: "f has x" |
| c91 | `-7 / 2` | -4, `rest(-7,2)` = 1 | - | ok, documented (floored) |
| c92 | `a * a + a`, a in m | this adds m2 to m, and that cannot be | 4 | A |
| c93 | `->` function writes memory | this is the memory 'score', and a function that gives something back cannot change memory. A variable needs another name | 3 | A |

(c81-c84, c86-c87 were planned and not written.) Lines: every refusal pointed at the right line. No C grade here is for a wrong line; all are for wrong or missing words.

## Our own compiler (selfhost) on 12 of them

| # | Python compiler | selfhost | same? |
|---|---|---|---|
| c01 `a[3]` | unexpected character '[' (3) | `line 3: this cannot be read` | no, worse |
| c06 int for float | expected float but this is int (2) | `line 2: this is another type than what is wanted here` | no, worse: no types named |
| c09 sum in each | memory 'total' ... (9) | same words (9) | yes |
| c11 m + s | this adds m to s ... (3) | same (3) | yes |
| c13 slope by int | 'f' has no float ... 'n' (4) | same (4) | yes |
| c14b no return | 'twice' must end with a return (2) | `line 4: this function must return something at the end` | no: other line, no name |
| c22b recursion | 'fact' ends up calling itself, which is not allowed yet (4) | `line 2: this function ends up calling itself` | no: other line, no name |
| c23 typo | unknown name 'speeed' (3) | `line 3: nobody knows this name, or it needs a row` | no, much worse: which name? |
| c27 `if` | expected '=' but found 'x' (3) | `line 3: this is not built yet here` | no, both C |
| c18b NaN | `?`, exit 0 | `?`, exit 0 | same F |
| c33 overflow | -2147483648 | -2147483648 | same F (same bits, at least) |
| c79 int ratio | 0.00 | 0.00 | same F |

So: the newer checks (each, units, slopes) have one text shared by both. The old basic ones (parse errors, types, names, returns) were written twice and the selfhost copy is vaguer, never names the thing, and twice gives another line. Selfhost also drops the file name (`line 3:` only), and `./plexi run` drops it too (it prints the folder, not `main.plexi`).

## Patterns

**Handled well (the A's):** everything Plexi is *about*. Parallel rows (c10, c44, c57, c38), who owns memory (c31, c50b, c93), units (c11, c12, c47, c62, c92, c55). These say what, why, and often what to do. `10m` (c55) is the model for all messages: it names both readings and both fixes.

**Handled badly:** everything people bring *from other languages*. `if`, `for`, `while`, `else`, `++`, `+=`, `int n =`, `x[i]`, `&&`, `!`, `%`, `^`, `sqrt`, `1e5`, `null`, `[]`. Fourteen of the first twenty things a C, Python or MATLAB person types get "expected '=' but found ..." or "unexpected character". Each is one fixed table row away from an A: the compiler knows the word, it just has to say the Plexi one. This is the cheapest, biggest win in the review.

**Silent at run time (the F's):** numbers. Int overflow, NaN, float /0, float `==`, int division hidden by `as_float`, a huge `room for`. The language refuses `int * float` (strict) but lets `as_float(3 / 4)` give 0 (loose): strict where it annoys, loose where it hurts. For a language whose pitch is "the same bits everywhere" and "steers to correct", wrong bits that are the same everywhere is not enough.

**Teaching vs telling:** B is the common grade (38). The messages are true and point at the right line, but rarely give the "instead". Type messages never say `as_float`, index messages never say the valid range, "unknown name" never says "set it before the loop" or "it ended at the `}` on line N".

**`run` and `check` disagree:** `./plexi check` has "Did you mean 'speed'?" and a `^^^^` under the place; `./plexi run` has neither and prints the folder instead of `main.plexi`. New people use `run`.

**"not built yet" is overused:** aliases (c05), text variables (c66), recursion (c22b), and selfhost `if` (c27). Some of these are design choices (no aliases, no recursion because there is no stack). Saying "not yet" invites waiting; saying "no, because there is no hidden stack; write a loop" teaches the design.

## The changes that would help most

1. **A table of other languages' words**, used by the lexer and parser before any generic error: `if`→`when`, `else`→`choose { when .. otherwise .. }`, `for/in/range`→`count i below n`, `while`→`repeat until`, `++`/`+=`→`i = i + 1`, `int n = 3`→`n = 3`, `a[i]`→`a.i` / `a.(i + 1)`, `&& || !`→`and or not`, `%`→`rest(a, b)`, `^`/`**`→the power word, `sqrt`→`root`, `null/None`→"there is no nothing: use 0, or `find ... otherwise`", `[]`/`append`→`room for N` + `add`. About 20 rows. Fixes all 10 C-grades that are parse errors.
2. **Accept `1e5` and `6.674e-11`** (no unit letter is `e`), or at least drop the "1 e5" suggestion and say "write 100k or 66.74p". Scientists and the SPSS crowd will hit it in the first hour.
3. **Int overflow, float /0 and NaN stop with the line**, like int /0 already does, at least in the default (non-release) build. "Line 5: root of -1 is not a number" would be an A and fits the "a mistake is a clear message, not a slow death" line in TUTORIAL §4.
4. **Warn on `as_float(int / int)`** and on `int / int` that lands in a float: "3 / 4 is 0 in whole numbers; write `as_float(hits) / as_float(tries)`". And put the `as_float` fix into every "does not work on int and float" message.
5. **Refuse `==` between floats** (or warn), with "floats round: compare `abs(a - b) < 1u`" — the language already refuses spilling floats for exactly this reason (c38), so this is consistent.
6. **An unused variable is refused**, as an unused result already is (c49 vs c78). With "did you mean `speed`?" when it is one letter off a used name.
7. **`room for` checked against a limit** at compile time (say 1 GB), with the byte count: "a is 400 GB; this computer has 16". Never let the linker speak (c21).
8. **Make the "instead" part of every message**, in one shared place, and make selfhost use the same text and the same line. Start with the four selfhost regressions: unknown name (no name), type mismatch (no types), no return, recursion (other lines).
9. **`./plexi run` prints like `./plexi check`**: file name, "did you mean", and the `^^^` caret.
10. **Replace "not built yet" with the reason where it is a design choice**: recursion ("no hidden stack: write a loop, or a `room for` as your own stack"), aliases ("no pointers: use `orcs.0`, or give `orcs` to a function with `into`"). Fix the c09 hint to point at `sum(...)`/`spill`, and make `d (x * x) / d x` give the message the docs promise.

Blunt verdict: on its own ideas Plexi teaches better than any mainstream language I know. On the first hour of a newcomer it teaches worse than Python or Rust, because it knows what they typed and does not say so. And it lets five kinds of wrong number through in silence.
