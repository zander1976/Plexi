# Text, so that Plexi can make its own tools

*1 January 2027. A design; nothing here is built. What Ben settled, and dynamic memory, are at the end. **(V)**: run or counted today. **(A)**: assumed. For [PLAN](PLAN.md) 30b, 97 to 104 and [NEXT](NEXT.md) 9 and 10.*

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

**How:** the pass counts how long it gets, and compares that with the room. **Cost:** small. Ben: this is the start, see the end of this page. And `--rooms` says how full each room got, so a size is no guess.

## What python/fuzz.py needs

| It does | In Plexi | There? |
|---|---|---|
| luck from a seed | `luck(seed, k)`, and `k` goes up | yes, and it makes its own programs (settled) |
| forms with holes, in a tree (`E`, `S`) | rows: a form, and the rows inside. A pile writes them | needs `table of text` |
| names in scope, lists that grow | rooms | yes; shorter with views |
| make it small: take away, try, put back | a row has `is_gone`. Putting back is one bool, easier than in Python | yes |
| files | `save` and `load`. New: make, empty and list a folder; is it there; how new | `packages/shell`, PLAN 100 |
| run `cc`, `node`, our compilers | `shell.run(words, 60, "said")`: one word a line, as `arguments` has them. The words go in as `many byte`. It answers with the exit code, or that it took too long. What it said is a file | `packages/shell`, PLAN 97. A tiny one worked (V) |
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

## Settled by Ben (1 January 2027)

1. **A full room stops the program, unless the line says `otherwise`.** This is a start: "we will start with stopping and work up to a real solution." The next section is the first step to that.
2. **Looking up by name is ordinary memory, `named by` a text.** No new kind of memory.
3. **The fuzzer in Plexi makes its own programs.** Python's stays as it is, and `fuzz_found` is the test for both.
4. **A text never ends with a \0.** It is where it begins and how long it is, in UTF-8. A \0 is a byte like any other.

**Does 4 hold? Inside Plexi, yes; where text leaves it, not yet.** Tried with `ab\0cd` (V). `==`, `count`, `part`, `add` and what `save` writes take all 5 bytes, in both compilers. `page.print` too (read, not run). These cut it or break:

| Where | What happens | What it should do |
|---|---|---|
| A file name, in the C of our own compiler (`piece_bytes_`, selfhost/runtime.h:287) | **the worst:** `save` writes to the name before the \0, another file, and says it is fine. `load` reads that one | run `otherwise`, as the C of Python's compiler does (files.c:28) |
| The same, `save` in the slow machine (vm.py:471) and WebAssembly (host.js) | Python breaks with a ValueError; with jsc the program goes on and fails at its end | `otherwise` |
| `stop why`, in the C of both (emit_c.py:1469, runtime.h:216) | says `ab`. The slow machine and WebAssembly say all of it | write so many bytes, not `%.*s` |
| A `text` that goes to C (`for_outside_`, emit_c.py:142, runtime.h:257): words of raylib, `net.open`, running a program | C sees 2 of 5 bytes. And more than 1,000 bytes stops the program | give C where and how long, as `many byte all` does now |

A file name and the words of a program cannot have a \0 in any system we know, so `shell.run` says no to one. It takes its words as `many byte`, so the 1,000 is no limit. The other `strlen` are on names that we or the system made.
And nobody checks that bytes from a file are good UTF-8: `texts.is_utf8` can be asked.

## "Can we have dynamic memory, do we want it?"

**We have most of it already, and did not know.** On this Mac, memory that nobody touched is not there. Measured with `ps` and `/usr/bin/time -l`, one run each, built by Python's compiler (V):

| Program | On paper | Really, after start |
|---|---|---|
| 1,000 bytes | 1 KB | 1.6 MB |
| `use texts` with one `split` / `use pictures`, nothing opened | 61 MB / 557 MB | 1.6 MB / 1.6 MB |
| 2 GB, never touched | 2 GB | 1.7 MB |
| 2 GB, one byte written in each 4 KB of the first 200 MB | 2 GB | 202 MB. **Only reading them: the same** |
| a room of 2 GB, and a file of 10 MB loaded | 2 GB | 22 MB with Python's compiler (the file is there twice), 12 MB with ours |
| the same, then `clear` | 2 GB | 22 and 12 MB: nothing goes back |
| 6 GB | | does not link, in both |
| plain C: 64 GB asked from the system with `mmap`, 200 MB touched, then given back | 64 GB | 1.7, 202, 1.7 MB, and the place is the same |

So a fixed size hurts less than we thought. `texts.cuts` could say 100 million, and `unfolded` (4 MB) 400 MB, for nothing. What does hurt: 4 GB for all memory together; memory that never goes back; and a number somebody has to guess.

| | a. Size known at the start: `room for what is in "sales.csv"` | b. Grows in steps, when told, and may move | **c. Address space for the most, real memory when touched** | d. A heap |
|---|---|---|---|---|
| All memory has a name | yes, the size is not in the source | yes | yes, and the size too | no |
| The same bits | yes | yes | yes, until the machine is full | yes, if no address is ever looked at |
| Views of text | safe, it never moves | none may be open when it grows | **safe, it never moves** | needs counting, or an owner for each |
| `on gpu` | one buffer, made at the start | a new buffer each step | works: Metal took 2 GB untouched, and 1,000 numbers written by the card made it 180 MB. 30 GB is the most for one buffer here (V). A card with its own memory needs all of it (A) | no |
| No operating system | no files, so no | maybe, but then twice the room for a moment | the most is the real size, and the compiler says if it fits | no: it can break up and fail late |
| Proof of time | with n for the size | the step that grows is as long as the copy | yes, but the first touch is slower: touch it all before the first tick (A) | no |
| Where it is best | a file of 20 GB, and it says at the start that it does not fit | WebAssembly | nearly everything we have | many things that come and go in any order: a browser, an editor with 1,000 files |

**Honestly against c:** you find out late that the machine is full, in the middle and not at the start; the Mac then goes slow, and Linux may end the program (A). A hash table touches its places all over, so its size has to follow how many there are, not the most. What Windows does, and what `save everything`, the tape and the slow machines do with a huge room, was not tried.

**I recommend c, and not b or d.** The words do not change: a room has a name and a most, and the most can be big. a can come later, for files that are bigger than any guess.

**First step (built, 1 January 2027, see "Big memories" in REFERENCE.md; if old programs are as fast as before is not measured yet):** the C of both compilers asks the system for big memories when the program starts (`mmap`), and does not put them in the one block of C. Small ones stay, so their places stay plain numbers.
Test: a program with 6 GB builds, takes a few MB, and gives the same bits; and the old programs are not slower (to measure when it is quiet). That also opens Qwen3 8B (4.6 GB). **Then:** `clear` of a big room gives its memory back,
`load` reads straight into the room, and the sizes in `packages` and `selfhost` go up.

### Ben's idea: `room for ?`, and the program says at the start how many it needs

**Open: do not build this yet.** Ben's doubt, after seeing it written out: all memory should be declared, in one straight line without gaps, and declared does not mean used.
A file or text of unknown size should just fit, and where memory lives (which core, which computer) belongs to the same question. That is closer to c alone, without `need`.

The idea as it was, a and c together:

```plexi
memory { enemies = room for ? enemy }
def start() {
    need 5000 enemies              // a number, or what was counted in a file
}
```

- Said once, before the first use. After that the room never moves and never grows, so views, rows and the GPU work as with a fixed size.
- If the machine does not have it, the program says so at the start, and not in the middle. (A system can still promise more than it has: to try.)
- Only the file that owns the memory says it, as with every other change. A package has a function for it.
- What it costs: a place in memory is a plain number in the C today. Here it is looked up, and with `packed by field` each field starts at a place that depends on the size.
  What is made from a memory (order, blames, `near by`) has to get its size from it too.
- Without an operating system, and for a proof of time, the size has to be given when it is built.
