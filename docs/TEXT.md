# Text, so that Plexi can make its own tools

*1 January 2027. A design; nothing here is built. **(V)**: run or counted today. **(A)**: assumed. For [PLAN](PLAN.md) 30b, 97 to 104 and [NEXT](NEXT.md) 9 and 10.*

## What everybody takes for granted

| Taken for granted | Does it have to be? | How we find out |
|---|---|---|
| Text needs a heap | No. Our compiler makes all its text in rooms with a size (V) | how full each room got |
| A view breaks when the text grows | No. A room never moves, so `add` cannot hurt a view. In C++ growing can | 10 wrong programs, all refused |
| To keep a text you copy it | No. Keep where it is and how long: two ints | the same bytes out |
| An index is a letter | No. It is a byte. A letter is a question you ask | `./plexi test text` |
| A map is a thing of its own | No. It is a room that is `named by` a text | the same order in all ways |

**Where the usual way wins.** A server that runs for years cannot say how much will come: a heap is better there. `a + b` inside an expression is shorter than an `add` before it.
And a hash with a secret is safer against people who want to make it slow.

## What is there now (V)

Counted by a script that looks at the shape of lines, so roughly. `selfhost/` is 35,664 lines.

| | Pattern | How much | Where |
|---|---|---|---|
| 1 | **A line from pieces**, a call for each | 4,597 lines in `selfhost`; about 1,100 with one `add` a line. from_onnx: 809, and 469 could go | from_onnx/main.plexi:2950, to_c.plexi:925, blames.plexi:2515 |
| 2 | **A text as two numbers**, start and length | 244 calls in compile.plexi. One function of `texts` takes 9 things for 3 texts | compile.plexi:579, texts.plexi:530, to_c.plexi:25 |
| 3 | **One word against a row of words** | 1,951 comparisons in `selfhost`, 215 in from_onnx | in_files.plexi:175, from_onnx/main.plexi:1282 |
| 4 | **Finding by name**: a loop over all, or a hash table by hand | about 110 loops, 4 tables | blames.plexi:1336, from_onnx/main.plexi:394, table.plexi:545 |
| 5 | **The same small writers again**, for each room | digits: 15 times in `selfhost`. `put` chooses between 10 rooms | blames.plexi:389, compile.plexi:747, from_onnx/main.plexi:151 |

- PLAN says pattern 1 is "most of the 3,770 lines" of from_onnx. It is about a fifth, and an eighth could go.
- **Pattern 1 is mostly solved, and nobody moved.** `add "x = ${n}", newline to out` works, and a function can get the room: `put("a", into code)`. Both compilers. Neither `selfhost` nor from_onnx uses `${ }`.
  The writing part of `emit_layer_norm` went from 61 lines to 24, with the same 441 bytes. Python has 13.
- **Easiest to get wrong.** `put("m${n}")` writes `m${n}`, and nobody says anything. Two of the digit writers write `5` for -5 (if anybody gives them one was not checked). A start and length after a `clear` and new text give other letters, and no error.
- **Refused today:** a part to a function that gives nothing back, `w = part(...)`, a part of a `text`, `w.0`, a `text` in a layout or table, giving back a `text`.

## The design

### 1. A line from pieces

```plexi
put("        d = ")                                            // before, 5 lines
put_mem(xm)
put(".at - ")
put_mem(mean)
line(".r")

add "        d = m${xm}.at - m${mean}.r", newline to code      // works today
say("        d = m${xm}.at - m${mean}.r", into code)           // new: ${ } in a text for a function
add "x is ${name}", newline to out                             // new: ${ } takes a text
```

**Checks:** a `${` that is not written out is an error. That comes first, and alone. Three messages in said.plexi (258, 264, 290) have one on purpose, and are cut in two there. **How:** the pass that is there, `said.py` and `said.plexi`. A text for a function is written in a small room of the compiler, and a part of it is given.
No `line = "a" + name` (PLAN 98): `clear line` and `add` say it already. **Cost:** small.

### 2. Text as a value: a view

```plexi
def say_text_value(int start, int length) { letter = source.start ... }     // before
say_text_value(words.w.start, words.w.length)

layout word { text letters in source   int line }                           // after
def say_value(text w) { letter = w.0 ... }
say_value(words.k.letters)
```

`in source` says which room, so a view is two ints and no pointer, and it can be saved.

**What the compiler checks.** To *hurt* a room is to clear it, take away, load, or change a letter. `add` never hurts.

- **A variable:** from its line to the end of its `{ }`, nothing hurts its room, also not through a call. `load ... meanwhile` asks nearly the same now (`nothing_changes` in checker.py, checks.plexi).
- **Given to a function:** what it does, and what it calls, does not hurt the room. Then a part may go to any function.
- **In memory:** nobody knows how long it stays. So the letters of that room cannot be changed, and it can only be cleared or loaded when everything with views into it is empty. That is a count when it runs, and it stops with the line:
  `source cannot be cleared: tokens still looks at it`. in_files.plexi:888 clears in the wrong order for this.
- **Given back:** not yet.

**How:** words in, words out: a use becomes `part(source, w_at, w_long)`, a field becomes two ints. Only the checks go in both checkers. **Cost:** medium.

### 3. Lists of texts

```plexi
table kinds of text { "person", "car", "é" }       // now: one text with | in it, and a function that counts
lines = room for 1000 text in book                 // now: texts.cuts, always a million
texts.split(book, newline, into lines)
when op == "Add" or "Sub" or "Mul" { }             // now: op_is("Add") or op_is("Sub") or op_is("Mul")
```

A table becomes the bytes, and where each text begins. By hand that works today, with `é` too (V). Next to an `and`, the `or` of texts wants `( )`. **Checks:** those of 2. **How:** a pass. **Cost:** small, after 2.

### 4. Looking up by name

```plexi
in order bl_mems as m at i { when bl_same(m.name, word) { found = i } }     // before: looks at all

bl_mems = room for 4000 bl_mem, named by name                               // after: name is a text in source
find bl_mems as m at i named word { ... } otherwise { ... }
```

Not a new `map text to int` (PLAN 99): `named by` is there for ints, has a size, and gives what looking at all in order gives. So the order is the same everywhere. With a hash in an int and a `where` for the letters it works today, in both compilers (V).
The pass adds that hidden int, and always compares the letters. The loop above takes the *last* one and `find` the first, so look before you move one. **Checks:** those of 2. **Cost:** small to medium.
In our own compiler `named by` still looks at all inside a `->` function (SELFHOST.md), so there it is shorter, not quicker. Time was not measured.

### 5. Letters and bytes

A place, a length and `count` are bytes, always. REFERENCE says `count(name)` is "how many letters"; for `"é😀"` it is 6 (V), so that line is wrong. Letters stay in `packages/texts`. New: `in order letters of w as c at k`. Our tools need only bytes.
**Checks:** a letter is never cut in two. **How:** a pass that calls `texts`. **Cost:** small, and it can wait.

### 6. When it does not fit

A full room stops the program, with line and size (V). Keep that: a text cut short without a word is the worst answer. Who knows something better says so, and then it is all or nothing, as for `load`:

```plexi
add name, ": ${n}" to label otherwise { add "..." to short }
```

**How:** the pass counts how long it gets, and compares that with the room. **Cost:** small. And `--rooms` says how full each room got, so a size is no guess.

## What python/fuzz.py needs

| It does | In Plexi | There? |
|---|---|---|
| luck from a seed | `luck(seed, k)`, and `k` goes up | yes, with other programs for the same seed |
| forms with holes, in a tree (`E`, `S`) | rows: a form, and the rows inside. A pile writes them | needs `table of text` |
| names in scope, lists that grow | rooms | yes; shorter with views |
| make it small: take away, try, put back | a row has `is_gone`. Putting back is one bool, easier than in Python | yes |
| files | `save` and `load`. New: make, empty and list a folder; is it there; how new | `packages/shell`, PLAN 100 |
| run `cc`, `node`, our compilers | `shell.run(words, 60, "said")`: one word a line, as `arguments` has them. It answers with the exit code, or that it took too long. What it said is a file | `packages/shell`, PLAN 97. A tiny one worked (V) |
| 3 at a time | `shell.begin(...)`, and `shell.wait()` says which one ended | `packages/shell` |
| Python's compiler and slow machine | a script of some 40 lines (A) that does one way | no |
| are the bytes the same (sha256) | `part(a, ...) == part(b, ...)` | yes |
| a log in JSON, one `re.sub`, its own words | `add`, `texts.first_at`, `arguments` | yes, but for quotes in JSON |
| say how it goes | `page.print(out)`, later `show "..."` | yes |

Files and running are a package with C, and not words of the language: only tools need them, and a `->` function cannot call outside already. The slow machines answer 0 there, so the fuzzer itself runs only as C.

## The order

| | Step | Good for, alone | Its test |
|---|---|---|---|
| 1 | A `${` that is not written out is an error. from_onnx writes with `add` and `into` | about 400 lines less (A) | `./plexi test onnx`: the same bytes as Python |
| 2 | `packages/shell` | any tool | runs a program that is right, one that fails, one that never ends |
| 3 | Views in variables and to any function, `w.k`, `${name}` | `texts` loses its `_by` functions | 10 programs that hurt a view, refused by both |
| 4 | `text ... in`, `table of text`, rooms of text, `or` | from_onnx, in_files.plexi | the same bytes; the 91 kinds of COCO |
| 5 | **The fuzzer** (103) | one tool less in Python | the same answers for `fuzz_found`; finds a mistake put in on purpose, and makes it small |
| 6 | `named by` a text | blames.plexi, loop by loop | 10,000 words, the same as looking at all |
| 7 | `add ... otherwise`, `--rooms`, letters | the editor server (104) | rooms of every size from 0 up |

**Is ours better?** After step 5, count: lines against 653, rooms that were too small in 1,000 programs, and mistakes the compiler caught. More than 1,000 lines, or sizes changed more than twice: then the usual way won, and this page says so.

## Questions for Ben

1. **Does a full room stop the program, unless the line says `otherwise`?** I would say yes.
2. **Is a map a room that is `named by` a text, and not a new kind of memory?** I would say yes: one thing less to learn.
3. **May the fuzzer in Plexi make other programs than Python's for the same seed?** I would say yes. The same ones need a copy of Python's random numbers, and `fuzz_found` is the better test.
