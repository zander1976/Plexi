# Next: 15 changes that take away the most ugliness

From [LESSONS.md](LESSONS.md), the examples, and the "Look again" part of [PLAN.md](PLAN.md).
The rules: "when Plexi code comes out ugly, improve the language", and "make the best choice the easiest choice".

## How they are ranked

Score = **hurts** × **fields** / **cost**. Each is 1 to 5.

- **hurts**: how often it shows up in LESSONS, PLAN and the examples.
- **fields**: how many kinds of people it helps (control, stats, ML, games, physics, tools, text).
- **cost**: how hard it is in *both* compilers (`python/compiler/` and `selfhost/`). 1 is a day. 5 is weeks.

| # | Change | Hurts | Fields | Cost | Score | PLAN |
|---|---|---|---|---|---|---|
| 1 | Constants of every kind | 3 | 5 | 1 | **15** | none (30c says "not yet") |
| 2 | Tables that know their sides | 5 | 5 | 3 | **8.3** | NOTATION B, 38, 308 |
| 3 | A function that changes memory may answer | 5 | 4 | 2.5 | **8** | 318, 300, 283 |
| 4 | Numbers that fit where they stand | 4 | 4 | 2 | **8** | 241, 30c |
| 5 | Names that belong to their file | 5 | 5 | 3.5 | **7.1** | 231, 289, 295, 299, 304, 305 |
| 6 | A way out of a loop | 2 | 5 | 1.5 | **6.7** | none |
| 7 | A whole table written at once | 4 | 4 | 2.5 | **6.4** | 294, NOTATION |
| 8 | A row that owns a slice | 4 | 4 | 4 | **4** | 303, 291, 328 |
| 9 | Give a function a room to fill | 4 | 3 | 3 | **4** | 282, 248, 222 |
| 10 | Text as a value | 4 | 3 | 3 | **4** | 30b, 307, 247, 245 |
| 11 | Slopes of a whole thing | 3 | 4 | 3 | **4** | 311 |
| 12 | Unknowns with names | 3 | 4 | 3 | **4** | 50j is near |
| 13 | One name, many kinds | 2 | 4 | 2 | **4** | none |
| 14 | Two copies of a package | 3 | 4 | 4.5 | **2.7** | 309, 226, 30a "left" |
| 15 | The way back through time | 3 | 3 | 5 | **1.8** | 21q, 216, 319 |

Ties at 4 are ordered so that what others need comes first (8 and 9 before 11 and 12).

Already done, so not on the list: Leibniz slopes (`d cost / d w`, commit f45aef0), text made of values in `add` (`${n}`), tables with more numbers in a row (`20 by 30 cell`, `cells.y.x`), slopes of the double version of a function.

---

## 1. Constants of every kind

**The pain.**
- examples/mend: "`constant varied = false` is not allowed: a constant is a number or a vec". So mend passes `varied == 1`.
- examples/fireworks: "a constant cannot be text ('a constant must be a plain number, or a vec3 or vec4'), so a name to change sits in a call".
- REFERENCE, int64: "Not yet: ... a constant".
- The two compilers do not even agree. Python allows a vec3. `selfhost/compile.plexi:6194` says "a constant must be a plain number".

**Before**
```plexi
constant varied = 1                  // means yes
track.make(first, 128, drag, noise, seed, varied == 1)
fireworks.shell("dog", ...)          // the name hides in a call
```

**After**
```plexi
constant varied = true
constant dog    = "dog"
constant far    = 3000000000         // an int64
constant g      = 9.80665 double
track.make(first, 128, drag, noise, seed, varied)
```

**Cost: small.** `python/compiler/parser.py:219` (the rule), `checker.py` (the kind of a constant), `emit_c.py`, `emit_gpu.py`. `selfhost/compile.plexi:6194`, `to_c.plexi`, `to_wasm.plexi`, `to_spirv.plexi`. A text constant is a `table of byte` the compiler already knows how to make.

**Done so far, both compilers:** `true` and `false`, and an int64 (`constant far = 3000000000`, also below 0). A number with a point already keeps all its digits next to a double, so `double` behind it may not be needed. Also worked out: `constant step = 1.0 / 60`, `constant small_step = step / 4`. And text: `constant dog = "dog"`, words in, words out (`text_constants.py`,
`text_constants.plexi`). **Left:** nothing. A text made of other texts (`dog + "s"`) is not planned.

**PLAN:** none.

---

## 2. Tables that know their sides

**The pain.**
- packages/matrix, nets: "`matrix.times(a, 3, b, 4, i)`: the shapes are passed by hand".
- packages/state: "a table does not know it is n by n: fixed `12 by 12`, and every helper takes the width (`dot(a, 12, t1, 24, ...)`)".
- PLAN 308: "main cannot say `room for model.size float` yet" (detector).

A table *has* sides in memory (`a = 12 by 12 double`). It loses them when it goes to a function as `many double`. Then every helper needs a width, and `p.(row * pw + j)` comes back. That is `[i]` again, in dots.

**Before** (packages/state/state.plexi)
```plexi
def dot(many double p, int pw, many double s, int sw, int row, int col, int inner) -> double {
    total = as_double(0)
    count j below inner { total = total + p.(row * pw + j) * s.(j * sw + col) }
    return total
}
x = dot(a, 12, t1, 24, i, k, n)
```

**After**
```plexi
def dot(table double p, table double s, int row, int col) -> double =
    sum over j below columns(p) of p.row.j * s.j.col

x = dot(a, t1, i, k)
```

`table double p` takes a table with its sides. `lines(p)` and `columns(p)` are known. `p.row.j` works as in memory, with the same checks. With named sides (NOTATION B) the compiler also checks that `columns(p)` meets `lines(s)`.

**Cost: medium.** `python/compiler/many.py` (a `many` today is one long row), `givens.py`, `sizes.py`, `checker.py`, `emit_c.py`, `emit_gpu.py`. `selfhost/givens.plexi`, `compile.plexi`, `to_c.plexi`, `to_spirv.plexi`. The sides are passed as hidden ints, so nothing is a pointer.

**PLAN:** NOTATION.md (B, named sides), 38 (layers by shape), 308.

---

## 3. A function that changes memory may answer

**The pain.**
- examples/mend: "A function that looks at the clock cannot say anything back, so `score` leaves its answer in memory and every call is two lines (`score(...)` then `x = scored`)".
- PLAN 300: reading bits is "a look (`low_bits_at(at_bit, 5)`) and then a line `at_bit = at_bit + 5`, every time: 13 times in `packages/pictures`, and each one can be forgotten".
- PLAN 283: examples/digits keeps how many were right in memory for the same reason.

**Before** (examples/mend/main.plexi)
```plexi
memory { scored = float }            // only there to carry an answer
score(kalman, test_first, checked, q_tuned)
by_size.k = scored
score(alone, test_first, checked, 0)
by_size.(4 + k) = scored
```

**After**
```plexi
def score(int way, int first, int n, float q) changes -> float { ... return root(total / n) }

by_size.k       = score(kalman, test_first, checked, q_tuned)
by_size.(4 + k) = score(alone,  test_first, checked, 0)
n = take_bits(5)                     // pictures: no second line to forget
```

`changes ->` says it out loud. The safe rule from PLAN 318 stays: such a call is only the *whole* right side of its own line. Never inside other maths, a `where` or an `each`. So `->` alone still means "no change", and order stays safe.

**Cost: small to medium.** `python/compiler/checker.py` (purity rules), `clock.py`, `middle.py` (a call with a result and effects), `emit_c.py`. `selfhost/checks.plexi`, `compile.plexi`, `middle.plexi`, `run.plexi`, `to_c.plexi`, `to_wasm.plexi`.

**Done, both compilers:** `def take_bits(int n) changes -> int`, and `n = take_bits(3)`. It became words in, words out (`answers.py`, `answers.plexi`): a line that calls and a line that reads
its answer from memory, so all rules for a function that changes memory hold by themselves. `packages/pictures` reads its bits with it. **Left:** `score` in examples/mend, the colors of tree-sitter,
and a call in a text (`"${take_bits(3)}"`) is refused with other words.

**PLAN:** 318 (designed, "so it waits"), 300, 283.

---

## 4. Numbers that fit where they stand

**The pain.**
- examples/brake: "`100.0 / 3.6` is a float, so `as_double(100) / 3.6`; 1e24 is 'more digits than a double can hold' and becomes `as_double(1000000000000.0) * 1000000000000.0`".
- PLAN 241: "`0.0 - x` with a double `x` is an error: a number only becomes a double right next to one. So it is `as_double(0) - x`".
- packages/state has `zero()` and `as_double(0)` in nearly every function.

**Before** (examples/brake/main.plexi)
```plexi
v0 = as_double(100) / 3.6
total = as_double(0)
exact = (1.0 / (2.0 * road.2)) * maths.log(1.0 + road.2 * (as_double(100) / 3.6) * (as_double(100) / 3.6) / (road.1 * g()))
```

**After**
```plexi
v0 = 100 / 3.6 double                 // or: the variable is a double, so the number is too
total = 0 double
mass = 1e24 kg
exact = 1 / (2 * road.drag) * log(1 + road.drag * v0 * v0 / (road.grip * g))
```

The rule: a *written* number takes the kind of what it meets, in the whole expression, not only next to it. A float or int *in a variable* still never becomes a double by itself. That rule from REFERENCE stays. `1e24` and `1e-9` are written numbers.

**Cost: small to medium.** `python/compiler/lexer.py` (`1e24`), `checker.py` (the kind of a written number, from the outside in), `units.py`. `selfhost/compile.plexi`, `units.plexi`.

**Done so far, both compilers:** `0.0 - x` and `0 - x` with a double `x`, and numbers written together, `1.0 / 3` or `-2.0 / 4`, are done in doubles where a double is wanted (`is_written` in
`checker.py`, `of_numbers` in `compile.plexi`). **Left:** `1e24` (more digits than a double can hold exactly), `total = 0 double`, `100 / 3.6 * f` where a float variable `f` meets a double (refused,
as it should), and `1 / 3` into a double (refused: write `1.0 / 3`).

**PLAN:** 241 (Look again), 30c.

---

## 5. Names that belong to their file

**The pain.** The most often seen in PLAN "Look again".
- examples/optimizers: "the layout `cell` clashed with table's `cell`: layouts are global".
- packages/state: "the memory names x, u, y, a, b, c, d, q, r are the package's names inside too, so the QR of the eigenvalues says `pp`, `qq`, `xx`".
- examples/brake: "a memory called `start` meets `def start()`".
- PLAN 299, 304, 305: `number` in `tensors` and in `writer` cannot both be there. A model from ONNX with its own `sine` clashes with yours.

**Before** (packages/state, the QR of the eigenvalues)
```plexi
pp = h.(k).(k) - ...                 // p, q and x are taken by memory
qq = ...
xx = ...
```

**After**
```plexi
p = h.k.k - ...                      // a variable; memory is my.p
my.x = my.a through my.x             // memory of the file, said with a dot
layout pair { ... }                  // this file's pair
other.pair                           // another file's pair
```

Inside a function, a plain name is a variable first. The file's memory is also found by its plain name when no variable has it, as today. A name can be a layout, a function and memory in different files without a clash. C names get the file in front (they already do in part: `chart_squares_`).

**Cost: medium.** `python/compiler/c_names.py`, `checker.py` (one list of names becomes one per file), `parser.py` (a dot in a type: `other.pair`), `givens.py`, `in_files.py`. `selfhost/compile.plexi` (the name lists), `in_files.plexi`, `to_c.plexi`.

**Done, both compilers:** layouts. A file's own first, `other.pair` for another one's, also as a type. Words in, words out (`homes.py`, `homes.plexi`): only where names meet, the one of physics becomes
`physics_its_own_spring` inside. Functions, constants and files were done before.

**Left:** memory names that do not block variables. That is bigger: `x = 1` is the memory `x` today, so a variable `x` needs a way to say it is new, and the memory needs `my.x`. Inputs and the names of a
loop could go first, because those are always new. But the steps before the checker (units, givens, points, blames, rates, picks) know a memory by its bare word, so each has to learn what is a
variable where, in both compilers.

**PLAN:** 231, 289, 295, 299, 304, 305.

---

## 6. A way out of a loop

**Done, both compilers:** `leave` in `count`, `repeat` and `in order`, right on every writer that could be tried: Metal too. Vulkan was not tried, MoltenVK is not on this Mac. Slopes of a function go through it. **Left:** the way back of a net (`after think()`) and stories refuse it.

**The pain.**
- packages/state: "no `break` either, so hqr is `repeat until is_found`".
- examples/gpt: "`count s below places` plus `when s <= t` for `count s from 0 to t`".

**Before** (packages/state/state.plexi:715)
```plexi
is_found = false
repeat until is_found {
    ...
    when mm == low { is_found = true }
    when not is_found { ... the rest, one level deeper ... }
}
```

**After**
```plexi
count round below 30 {
    ...
    when mm == low { leave }
    ... the rest, not deeper ...
}
```

`leave` ends the loop it stands in. A `count` still always ends, so proofs and the time of a tick (WCET, PLAN 45) keep working: `leave` only makes it shorter. The way back (slopes) also learns a `count` whose end is a variable, for gpt.

**Cost: small.** `python/compiler/parser.py`, `middle.py`, `emit_c.py`, `emit_gpu.py`, `proof.py`, `blames.py` (a count to a variable). `selfhost/compile.plexi`, `middle.plexi`, `to_c.plexi`, `to_wasm.plexi`, `to_spirv.plexi`, `blames.plexi`. `leave` becomes a word of the language, so check which programs use it as a name first.

**PLAN:** none.

---

## 7. A whole table written at once

**The pain.**
- packages/state: "a model is `put_a(i, j, v)` number by number, because only the package may change its memory; engineers write `A = [0 1; 0 0]`".
- PLAN 294: "the gain on the goal is read from `state.gain.0.0` by hand".

**Before** (examples/control/main.plexi)
```plexi
state.put_q(0, 0, 10.0)
state.put_q(1, 1, 1.0)
state.put_q(2, 2, 100.0)
state.put_q(3, 3, 1.0)
state.put_r(0, 0, 0.01)
state.put_c(0, 0, 1.0)
state.put_c(1, 2, 1.0)
```

**After**
```plexi
state.q = diagonal(10, 1, 100, 1, 0)
state.r = 0.01
state.c = rows
    1 0 0 0 0
    0 0 1 0 0
```

`rows` is a table written as on paper: one line per row, spaces between numbers. No `[ ]`, no `;`. The compiler counts the sides and checks them against `state.c` (needs 2). A package marks memory that others may set with `given`: `memory { given a = most by most double }`. Its own checks (`n by n`) run when it is set.

**Cost: medium.** `python/compiler/parser.py` (`rows` block, like `table`), `checker.py` (sides, and who may write `given` memory), `emit_c.py`. `selfhost/compile.plexi`, `to_c.plexi`. `table ... { }` in the source already does most of the parsing.

**PLAN:** 294, NOTATION.md.

---

## 8. A row that owns a slice

**The pain.**
- examples/mend: "A row of an `each` may only change itself, so the runs, 100 steps each, are made on one core: the row of a run cannot fill its steps in `truth.run.t`".
- PLAN 303: a JPEG square "each dot works the whole line out again for its own one: 8 times the work of libjpeg there".
- PLAN 291: "`it = waves_pair(a, b)` is not allowed, so `packages/waves` has `made = ...`, `x = made.x`, `y = made.y` three times".

**Before**
```plexi
count run below runs {               // one core, because a row may not fill 100 places
    count t below 100 { truth.(run * 100 + t) = ... }
}
```

**After**
```plexi
each line of truth as steps at run {  // truth = runs by 100 float
    count t below 100 { steps.t = ... }
}
each squares as it at i { it = waves_pair(a, b) }     // the whole item at once
```

`each line of truth` gives each row its own line of a table. Lines do not overlap, so the compiler knows it is safe on all cores and the GPU.

**Cost: large.** `python/compiler/checker.py` (the `each` rules), `pulls.py`, `together.py`, `emit_gpu.py`, `each.c`. `selfhost/pulls.plexi`, `kernels.plexi`, `to_spirv.plexi`, `compile.plexi`. On the GPU one write becomes one per field (`packed by field`).

**PLAN:** 303, 291, 328 (raft's log as `entries.s.place`).

---

## 9. Give a function a room to fill

**The pain.**
- PLAN 282: "Two lines for every file with data: `data.look(name)` and then `load x from name after data.after`, ... because a function cannot get a memory to fill".
- PLAN 248: "`texts.cuts` has room for a million pieces ... A program cannot say how big, and cannot give a room of its own to fill".
- PLAN 222: "`tensors.put` cannot keep the first 4 rows of a thin table that has room for 8".

**Before**
```plexi
data.look("digits.bin")
load seen from "digits.bin" after data.after otherwise { stop "no digits" }
texts.split(book, 0, n)              // into texts.cuts, a million, fixed
```

**After**
```plexi
data.load(seen, "digits.bin")
texts.split(book, into my_cuts)      // my_cuts = room for 4000000 text_cut, mine
```

`def split(text book, room text_cut into)`: the function gets your memory by name. 30a already gives a `file` and a `def` this way, as a copy the compiler writes. A room is the same idea.

**Cost: medium.** `python/compiler/givens.py`, `checker.py` (who writes what). `selfhost/givens.plexi`, `compile.plexi`. Rides on 30a.

**PLAN:** 282, 248, 222, 30a.

---

## 10. Text as a value

**The pain.**
- packages/video: "a `part(...)` cannot be passed to a function that returns nothing".
- packages/survey: "a `text` parameter cannot be read letter by letter".
- PLAN 307: "the 91 kinds of COCO, is one text with a `|` between them and a function that counts. A `table` of texts would be better".

**Before**
```plexi
constant kinds = "person|bicycle|car|..."       // not allowed either: see 1
name = texts.nth_between(kinds, "|", k)
texts.split_by(book, 0, n, ...)                 // because split(part(...)) is not allowed
```

**After**
```plexi
table kinds of text { "person", "bicycle", "car", ... }
name = kinds.k
texts.split(part(book, 0, n), into my_cuts)
first = word.0                                  // a letter of a text you were given
```

**Cost: medium.** `python/compiler/parser.py` (`table of text`), `checker.py` (a `part` may go to any call, as long as it does not outlive what it looks at), `emit_c.py`. `selfhost/compile.plexi`, `to_c.plexi`, `to_wasm.plexi`.

**PLAN:** 30b, 307, 247, 245.

---

## 11. Slopes of a whole thing

Covers "one float return" too.

**The pain.**
- examples/control: "`model.rate'at(top, 0.0, i, j)` ... five numbers a call. In Leibniz it reads `A = d rate / d at` ... all of it at once".
- examples/mend: "A `->` function gives back one float, so the filter cannot be a `step` that gives back its state ... (T² steps)".
- PLAN 311: "Every slope of a function is its own call".

**Before** (examples/mpc/plan.plexi:109)
```plexi
each_of(j, d car.next_ey(ey, eth, v, d, kappa) / d ey, d car.next_ey(ey, eth, v, d, kappa) / d eth, 0,
           d car.next_ey(ey, eth, v, d, kappa) / d v,  d car.next_ey(ey, eth, v, d, kappa) / d d)
... four more lines like it
```

**After**
```plexi
jac_a = d car.next(x, kappa) / d x           // car.next gives back a whole state layout
A     = d model.rate(top, 0) / d at          // a table, n by n
B     = d model.rate(top, 0) / d wanted
```

A function may give back a layout, and the slope goes through it. `d layout / d layout` is a table with one line per field out and one column per field in. The compiler works out all of it in one pass.

**Cost: medium.** `python/compiler/leibniz.py`, `slopes.py`, `blames.py` (a layout back). `selfhost/leibniz.plexi`, `slopes.plexi`, `blames.plexi`. Needs 2 and 7 so the answer has somewhere to go.

**PLAN:** 311.

---

## 12. Unknowns with names

**The pain.**
- packages/fit, curves: "unknowns are `x.0`, `x.1`, `x.2`: what they mean is only in a comment, and the results are `fit.best.1`".
- REFERENCE: `def stopping(many double x, int i)` — "The many must be called x". Same for `ode` (`y`), `lowest`, `bayes`.

**Before** (examples/brake/main.plexi)
```plexi
def stopping(many double x, int i) -> double { ... x.0 ... x.1 ... x.2 ... }   // reaction, grip, drag
same_reaction = fit.best.0
give_or_take(fit.best.j * times, fit.unsure.j * times, 3, 64)
```

**After**
```plexi
layout brake { double reaction s, double grip, double drag }

def stopping(brake x, int i) -> double { ... x.reaction ... x.drag ... }
fit.least_squares(stopping, into best)        // best = brake
same_reaction = best.reaction
```

Fit, ode and lowest take `layout thing` (30a) instead of a `many` with a fixed name. Slopes are by field: `d stopping / d x.drag`. Units ride along, so a Q that weighs metres against radians says so (50j).

**Cost: medium.** `python/compiler/givens.py`, `slopes.py` (a slope by a field), `units.py`. `selfhost/givens.plexi`, `slopes.plexi`. Then `packages/fit`, `ode`, `lowest`, `bayes` move over.

**PLAN:** 50j is near. Nothing else.

---

## 13. One name, many kinds

**The pain.**
- packages/calculus: "`area_of(many double ...)` cannot stand next to `area_of(many float ...)` ('already taken'), so it is `area_of_doubles`".
- packages/bayes: "`draw` is taken by games ... a name cannot be used with and without a group".

**Before**
```plexi
def area_of(many float ys, float step) -> float { ... }
def area_of_doubles(many double ys, double step) -> double { ... }
```

**After**
```plexi
def area_of(many float ys, float step) -> float { ... }
def area_of(many double ys, double step) -> double { ... }
```

Overloading by type already works for one value (`maths.sin` of a float and a double). This is the same, for a group.

**Cost: small to medium.** `python/compiler/checker.py`, `many.py`, `c_names.py`. `selfhost/compile.plexi`. Easier after 5.

**PLAN:** none.

---

## 14. Two copies of a package

**The pain.**
- packages/state: "a package holds one model, so `to_discrete` replaces the continuous one, as MATLAB would give a new `sysd`".
- PLAN 309: "`packages/system` holds one transfer function, so in `examples/mpc` the wheels are one".
- PLAN 226: "Thin tables are 12 memories and 12 times the same call in `examples/writer/brain.plexi`".

**Before**
```plexi
state.begin(5, 1, 2)
...
state.to_discrete(0.01)              // the continuous model is gone
```

**After**
```plexi
use state as cart
use state as cart_sampled

cart.begin(5, 1, 2)
cart_sampled.from_discrete(cart, 0.01)
use lora as layer by 12              // 12 copies, layer.3.learn()
```

Each copy has its own memory. The compiler writes a copy per name, as 30a already does for a `file` given to a function. Nothing is a pointer.

**Cost: large.** `python/compiler/in_files.py`, `c_names.py`, `givens.py`, `emit_c.py`, `emit_gpu.py`. `selfhost/in_files.plexi`, `givens.plexi`, `compile.plexi`, `to_c.plexi`. Build size grows with copies.

**After names that belong to their file (5):** easier: a type may have a dot, and a copy `cart` of `state` can have layouts of its own, which get another name by themselves. Harder: then `cart.pair` and
`cart_sampled.pair` are two types, so `cart_sampled.from_discrete(cart, ...)` cannot pass one to the other, and a bare `pair` in main is refused. So copies should share the layouts of the package
(copy its memory and functions, not its `layout` lines), and `cart.pair` should mean that one. `homes.py` has to know which files are copies. C that a package brings has one memory and one name, so
such a package cannot be copied yet.

**PLAN:** 309, 226, 30a ("Left: a package for any layout as a whole").

---

## 15. The way back through time

**The pain.**
- examples/mend: "The way back ... cannot go through time ... So learning is forward, one run for every weight: 58 weights cost 58 runs a slope, 170 cost 170 (0.1 s against 3 s to learn)".
- PLAN 319: "A network is written twice: once in think() ... and once as a function for one board".
- PLAN 216: the way back reads no `.(...)`, so a convolution is index maths by hand.

**Before**
```plexi
count w below 170 {                  // 170 runs, one per weight
    slopes.w = d track.follow(mix, run, 99, q, mended, 0) / d mix.w
}
```

**After**
```plexi
slopes = d track.follow(mix, run, 99, q, mended) / d mix     // one run forward, one back
```

The compiler keeps each step of the `count` and goes back from the last one (reverse mode, as PyTorch does through time). With 11 the state can be a layout.

**Cost: largest.** `python/compiler/blames.py`, `slopes.py`, `middle.py`, `pulls.py`. `selfhost/blames.plexi` (3,290 lines already), `slopes.plexi`. Memory for every step needs a plan (keep, or work out again, as in PLAN 35).

**PLAN:** 21q, 216, 319. 47 looks at learning without it.

---

## Just below the line

- Closures: examples/brake "a function cannot be made on the spot". After 12 this hurts less.
- A value worked out once: packages/calculus, Gauss's points "worked out each time".
- "About these people" once: packages/survey "every call repeats `person, people`".
- `10m` glued to a number: docs/REVIEW.md has it.
- A safe softmax the language knows: examples/gpt.

## A good order to build them

1. **1, 4, 6**: small, and in every field. One week.
2. **3**: designed already (PLAN 318).
3. **2, then 7**: together they end `put_a` and the widths.
4. **5, then 13**: names per file first, then overloading is easy.
5. **9, 10, 8**: memory and text.
6. **11, 12**: slopes of whole things. Then **14** and **15**.
