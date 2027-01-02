# Tables that know their sides, and matrices in one line

The plan, and what is done of it. It is for NEXT 2 and 7, and PLAN 50c, 80, 88 and 92.
**[V]** was read in the code at 5bdfd0a. **[A]** was assumed before anything was built.

## Done

Steps 1, 3 and 4 below, and one helper of step 2. In python/compiler/givens.py and selfhost/givens.plexi:

- `table double p`, `table float p` and `table int p`: only looked at, with `lines(p)` and `columns(p)`, and given on to other functions. The tests are `test_given_tables` and `test_what_tables_refuse`, for both compilers.
- Names that meet. A variable cannot have the name of memory of its own file, so that was refused already. What was left: memory of *another* file is written `moon.a` in the copy, and a
  variable, an input or a field `moon` would be in the way. That is refused, and the message says which name. Where the call is, an input `a` is never taken for the memory `a`.
- Two different gifts never share a copy: `a_b` with `c` and `a` with `b_c` both said `f_with_a_b_c`, and now the second one is `f_with_a_b_c_2`. That was wrong for `def` and `file` too.
- A given function in the `( )` of another one, `f(a, f(b, 1))`, and the slope of one, `d f(a, x) / d x`, work now, for `def` too. Ours also finds the end of `for j` in a table of another file, or with a constant as its size.
- packages/state: `dot_turned` takes two tables. The 12,040 numbers that the tests of state and smoother read are the same to the last bit. `dot` and `turned_dot` stay: they also get one long row, `column`, and `linear.inverse`.

- `A = [0, 1; 2, 3]` (step 6), in python/compiler/matrices.py and selfhost/matrices.plexi, right behind the givens. Each number goes through a small function `as_it_is_double` into a variable, so a `0` is a
  double by the rules of today, and then all of them into `A`. The price: a unit in a place is not checked against the unit of `A`. Memory with one side is refused. A `[` only gets through the lexers right
  behind a `=`, so `a[i]`, `[]` and `;` say what they always said. The tests are `test_matrices` and `test_what_matrices_refuse`, and the two lexers agree on random text with `[`, `]` and `;` in it.

What we know now about the questions marked [A]: a slope sees an ordinary table, as hoped. Blame does not go into a function that reads the weight itself, and a table changes nothing about that.

- `into` for a table (step 5): `lab.times(a, b, into c)`, with the rules of `into` for a `many`. The copy writes to the memory itself. If that is of another file, its head says so to the checker with a
  word nobody can write: `def times_with_main_a_main_b_main_c_into() into_ main.c { }`. The tests are `test_filled_tables` and `test_what_filling_refuses`.

- packages/state has `state.model(A, B, C)`: main fills tables of its own, and the package takes them over. Their sides say how many states, inputs and outputs there are, so `begin` and its numbers go too.
  examples/control uses it. Run to its end in the slow machine with `put_a` and with this, all 2,408,359 numbers in memory are the same bits.

Not built: memory marked `given` (7). It is not small, and `state.model(A, B, C)` gives most of it with the rules of today. What is in the way:

- "Only the file changes its memory" is asked in both compilers at every change, and by what runs files together (the past of a memory is kept for memory that others read). A hole for main needs an answer there too.
- When does the check of the package run? After each matrix is too early for A and B, whose sides depend on each other, and after the last one nobody says that it was the last.
- The sides of `state.a` are 12 by 12, and a model of 2 states is 2 by 2. So the sides would have to be *at most* those of the memory, and `n` has to come from somewhere. A `table` that is given knows it.

The owner decided: the word is `table`, and a matrix is `[0, 1; 2, 3]`.
Not tried: Vulkan on a real card. The SPIR-V is written, but there was no MoltenVK on this Mac.

## Today: where the sides are lost

- `a = 12 by 12 double` has its sides in memory (packages/state/state.plexi:101). [V]
- `dot(many double p, int pw, ...)` gets memory by name. For each memory the checker makes a copy of the function (checker.py:2075, `with_memory`). There is no pointer. [V]
- In that copy `p` becomes `a`. many.py:116 then marks the first place as `is_long`: one long row. checker.py:2270 skips the sides when it sees that mark. **This is where they are lost.** [V]
- selfhost/compile.plexi:2094 does the same: "in a function that takes many float it is the long row". [V]

So the sides are not gone. The copy names the real memory, and the sides are known before anything runs. We need no hidden ints. That differs from NEXT 2, which says the sides are passed along.

## The choice: words in, words out, in givens

givens.py already copies a function for each `def`, `file` or `layout` it is given, and writes the name in (givens.py:21, 90, 239). selfhost/givens.plexi:86 has the same three kinds. [V] `table` becomes the fourth:

```plexi
def dot(table double p, table double s, int row, int col, int inner) -> double {
    return sum(p.row.j * s.j.col for j below inner)
}
x = dot(a, t1, i, k, n)        // the copy says a.row.j * t1.j.col
```

Why there and not in the checker:

- givens runs before sums, blames and slopes (picks.py:61, 67, 68, 69). [V] So they see an ordinary table. `sum(... for j)` alone finds its end (sums.py:219).
- Sizes are whole numbers by then: `sizes_from_constants` runs before `pick` (__init__.py:80, 83). [V]
- The checker then checks types, places and who may read, as for any memory. [A]

`many` stays as it is: one long row. Nothing old changes.

What the pass must add: read `table TYPE name` (three words; KINDS expects two, givens.py:62), look up memory and its sides, and say clearly what is wrong: not memory, one side only, or another type.

## What it does to the rest

| Part | Effect |
|---|---|
| Slopes, forward | slopes.py:72 knows `many` and plain inputs. It never sees `table`, because the copy has none. Reading memory in a slope works as it does now. [A] |
| Slopes, back | blames.py:906 refuses a `many` input. A copy with the table written in has only its int, float and bool inputs left, so that refusal goes away. [V for the refusal, A for the rest] Doubles are still refused there. |
| GPU | No new kind of input reaches emit_gpu.py or to_spirv.plexi. Each copy reads named memory. The limit "looks at too many different memories" (emit_gpu.py:340) stays. [V] |
| `part(...)` | It works on bytes only (checker.py:1774), and many.py:87 refuses it on one field. [V] First step: refuse `part` on a `table`. Use `many byte` for that. |

## `[`, `]` and `;`

- They are free in both lexers. They are not in SYMBOLS (lexer.py:17) or `is_symbol` (examples/lexer.plexi:81). [V]
- habits.py:41 catches them for people from other languages: `a[i]` gets "Plexi says a.i", `[]` gets "Plexi has no [ ]", `;` gets "a line ends by itself". selfhost/compile.plexi:662 says the same for `[`. [V]
- These messages are good, so keep them. `[` is a matrix only right behind `=`, and `;` only inside it. Everywhere else the old message stays.
- The lexers must let a line break pass inside `[ ]`, as inside `( )` (lexer.py:93).

`A = [0, 1; -k / m, -c / m]` is also words in, words out. It becomes one line per number. First all values go into variables, then into `A`. Without that, `A = [A.1.0, 0; A.0.0, 0]` would read what it just wrote. The sides must equal those of `A`.

## The order of steps

Each step is done in both compilers, and ends with the same words from both. Names of new tests are proposals.

1. **`table` inputs that are only read.** Also through another function that takes a `table`. Test: `p.i.j` in a 3 by 4 and a 4 by 2 gives the same bits as the hand-written `many` version, and each wrong gift gives the same message in both.
2. **Move packages/state** `dot`, `turned_dot` and `dot_turned` (state.plexi:198-208). `pw` and `sw` go; `inner` stays. Test: the state tests give the same bits as before.
3. **`lines(p)` and `columns(p)`**, written in as numbers. Test: both sides of a 3 by 4, in a count and in a `sum`.
4. **Slopes and GPU.** Test: the blame through a helper with a `table` equals the one written by hand; CPU and GPU give the same bits.
5. **`into` for a `table`**, so a helper can fill one. Test: without `into` a change is refused, as many.py:106 does now.
6. **Matrix in one line**, for memory of the same file. Test: 2 by 2 with maths, a line break inside, a swap that reads `A`, wrong sides, and `a[i]` still giving the old message.
7. **The same for a package**, after question 2. Then examples/control.
8. Named sides (PLAN 92) come later, on top of 1.

Step 1 is useful alone: new helpers need no widths and no `row * pw + j`.

## Risks

- **Room is not size.** state keeps `12 by 12` but uses `n by n`. `columns(p)` says 12, not `n`. The NEXT 2 example (`below columns(p)`) would add old numbers past `n`, or do more work. So state keeps `inner`.
- **Names that meet.** A copy writes `a` where `p` was. If the function has its own variable `a`, the meaning changes. many.py:71 renames variables for this; givens does not. Step 1 must rename or refuse. This is the easiest thing to get wrong.
- **More copies.** One for each set of tables, as `many` does now. 25 lines in state name `dot(`, so the C may grow a little. [A]
- **Names of copies.** givens makes `dot_with_a_t1`. Two different sets must never give one name.
- **`table` is a word already**: `table ... { }` in a file (parser.py:135). It only means an input inside the `( )` of a `def`, in front of a type and a name.
- **Numbers next to a double.** `0` and `-k / m` must fit a double table by the rules of today. A float `k` into a double stays an error. [A]

## Questions for the owner

1. **Is the word `table`?** Or should `many double p` keep its sides by itself? Recommended: `table`. Old code reads `p.(row * pw + j)` from a `many`, and would break.
2. **How does main set a matrix of a package?** `state.a = [...]` breaks "only the file changes its memory", and skips checks like "A is n by n" (state.plexi:257). Recommended: memory marked `given`, as NEXT 7 says, with the package's check run after it is set.
3. **`[0, 1; 2, 3]` or the `rows` block of NEXT 7?** NEXT 7 says no `[ ]` and no `;`; PLAN 88 is later and uses them. Recommended: `[ ]` only. One way to say it, and it is what people write on paper and in MATLAB.
