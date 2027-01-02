# One function for float and double

A design. No compiler was changed. **[V]** was read in the code at 661fa3b, or run. **[A]** is assumed.

## Does it have to be written twice?

Most languages say: write it twice, or write `mean<T: Number>(xs: &[T]) -> T`. That answers: can this *call* be in floats and the next one in doubles? An engineer asks something else: how exact is this *program*?

So **a package has one kind of number, called `number`, and the program picks it.** The data it is given may be of either kind.

```plexi
use stats                  // double, because nothing else was said
use linear in float        // half the memory
```

The usual way is better for one thing: both kinds of one package in one program. We refuse that until a package can be there twice (NEXT 14). Fortran programs already have one working precision, `real(wp)`. Here the user of a package picks it, and the data may differ.

Ours is better if: no function of stats or linear is there twice, except small helpers; float programs keep their bits; each wrong use gets one message that says what to write. If not, drop it.

## What the writer writes

`from_first` of packages/stats (stats.plexi:48), before and after:

```plexi
def from_first(many float all) -> float {      def from_first(many number all) -> number {
    first = all.0                                  first = number(all.0)
    total = 0.0                                    total = number(0)
    ... more = x - first - lost                    ... more = number(x) - first - lost
    return total / as_float(count(all))            return total / number(count(all))
```

`solve` of packages/linear (linear.plexi:120), with its memory:

```plexi
memory { answer = 16384 double }               memory { answer = 16384 number }
def solve(many double b) {                     def solve(many number b) {
```

Tried by replacing words: [V]
- Seven functions of stats, written with `number` and turned back to float, gave the same as today's in all 24 answers.
- All of linear in float needs **one** other line: `lost()` (linear.plexi:67) is 2^-52, and has to be 2^-23. Then `lu`, `solve`, `eigen` and `svd` of one 3 by 3 agree with the doubles to 6 or 7 digits.

## How it works

| Question | Answer |
|---|---|
| Which kind? | What main says. Else the kind of the package that uses it. Else double. If two disagree, it is refused. |
| The data? | The checker already makes a copy for each memory and writes its name in (checker.py:2110), so `all.i` has its own kind there. [V] Only the test for the same type (2126) must let both in. `number(x)` makes a float a double, and leaves a double as it is (1926). |
| One value? | `chance_t(number t, ...)` wants the kind of the package. A float variable for a double is refused, as today. |
| A written number? | It takes the kind of what it meets. `total = 0` alone meets nothing, so `number(0)`. |
| Memory of its own? | One kind for the program, so one memory, and it is clear which `linear.answer` you read. One copy for each kind would not be. |
| Slopes? | `number` is gone before slopes.py runs, so they work as now. Blames are for floats only (blames.py:928), so what learns stays float. Refuse a slope by a `many number` at first. [A] |
| Code size? | One copy of the package. `use stats` without a call is already 111 KB of C; an empty program is 6 KB. [V] Always writing both would about double that. |
| Words in, words out? | Almost. `number` becomes `float` or `double` first of all, next to where main sets a constant of a package (sizes.py:142, compile.plexi:6938). Not words: `in float` behind `use`, and `many number` in the checker (ours: `make_version`, compile.plexi:2982). |

Many files have `number` as a name (`page.number`). So it is a kind only where a type stands, and `number(` only in a file that does that. Two functions with one name, as `maths.sin` (`which`, checker.py:353), stay for what really differs: `lost`, a longer series, `order_of` by bits (stats.plexi:101).

**The GPU.** Apple's has no doubles, so such an `each` stays on the cores (emit_gpu.py:170). For `xs = 100000 double, on gpu`, `./plexi check` says "Nothing is wrong." [V] The answer is right, but it can be much slower, and nobody says why. Going to float by itself is worse: then the answer depends on the machine. So refuse it.

**Messages:**

```
main: linear is in float here, and gp uses it in double. Write one of them in main: use linear in double
stats, line 54: 'all' may hold floats, and this is in double: write number(x)
nets, line 9: 'pushed' is on gpu and holds doubles, and this GPU has none: write 'use nets in float', or take 'on gpu' away
```

## Measured: float, mixed and double

How far off, as a part of the right answer (exact fractions, in Python). x has one digit behind the point and a spread of 20; y is x / 2 and noise. *Mixed*: float data, double sums and answers. In the order of packages/stats. [V]

| | n | mean | variance | slope | start of line |
|---|---|---|---|---|---|
| **x near 100**, float | 10 | 6e-9 | 9e-9 | 6e-8 | 9e-6 |
| | 1,000 | 6e-9 | 7e-9 | 4e-7 | 1e-6 |
| | 1,000,000 | 4e-8 | 5e-8 | **6e-4** | **2e-3** |
| mixed | 10 | 1e-9 | 5e-8 | 5e-8 | 3e-6 |
| | 1,000 | 5e-10 | 1e-8 | 2e-8 | 4e-8 |
| | 1,000,000 | 2e-11 | 5e-10 | 4e-10 | 1e-9 |
| double | all three | < 1e-15 | < 1e-15 | < 1e-12 | < 1e-12 |
| **x near 1,000,000**, float | 1,000,000 | 5e-9 | 3e-8 | 5e-4 | **48** |
| mixed | 1,000,000 | 5e-12 | 7e-8 | 2e-6 | **0.2** |
| double | 1,000,000 | < 1e-15 | 1e-15 | 4e-13 | 4e-8 |

- Mean and variance are good in floats, because stats remembers what was lost. A plain sum is off by 1e-5 and 6e-4.
- **The line is not.** `goes_with` adds plainly (stats.plexi:157). When it remembers too, still in floats, the slope of a million rows goes from 6e-4 to 1e-7. [V]
- Mixed repairs the sums, not the data. Near 1,000,000 a float has steps of 0.06: with 10 values the variance is off by 7e-4, in float and mixed alike.

**Statistics in double by default? Yes.** R and SPSS work in doubles, [A] and people will compare. The cost:
- GPU: none for stats, which has no `each`. bayes has 24. [V] There `in float` is the way back.
- Memory: none if the data stays float. That is good for big tables. Measurements with many digits belong in double.
- Time: not measured.

## Smaller kinds

`bits 8/2` and `bits 4 by 32` are for *memory*: read one, and it is a float. So they fit as **data**, not as `number`. `many number all` could take `xs = 1000 bits 8/2`, and add in float or double.

Today that is refused: "'xs' has bits with a point, so ask for one at a time". [V] Needed: points.py and blocks.py run before the checker makes its copies, so for such memory the copy must come earlier, in givens, as for `table`. And a package needs a second word for what it only *keeps*, so bayes can keep logs in few bits and add in float. The form shuts out neither.

| In few bits | |
|---|---|
| Good | Logs and weights that are kept. A guess of bayes (`words_score`, bayes.plexi:749) adds counts times logs, and only the biggest sum matters. |
| With care | How many bits. 1,000 logs of chances from 0.001 to 0.2 add up to -2550. Rounded first, that is off by 0.003 in `16/4`, by 1 in `8/4` and `8 by 32`, by 48 in `4 by 32` (one run, in Python). Two kinds that are close can change places. |
| No | A product of small chances: in `8/1`, 13 of those 1,000 are 0, so all of it is. The sums of a variance, a t test or a solve: they take away numbers that are almost the same. |

## Steps

1. **The line of stats remembers what was lost.** No new language. Test: a million rows, slope within 1e-6.
2. **`number` and `use ... in`**, for linear, which stays double. Both compilers. Test: in double the C is the same text as before; in float it solves the same questions to 5 digits; both give the same messages.
3. **`many number` takes both kinds.** Test: float data in linear gives the bits of the same data copied to doubles by hand.
4. **The GPU message**, also for a plain `double, on gpu`. Test: both ways out build.
5. **numbers, stats, chance and bayes together**, because they use each other, and what uses them. First all programs say `in float`. Test: every answer keeps its bits. Then double, with longer series and smaller limits (stats.plexi:370 stops at 2e-7). Test: R, to 12 digits.
6. **matrix goes into linear**; qp, ode and gp get `number`. Test: their own tests, in both kinds.

## Risks

- **A double that is not one.** A series made for floats gives 7 good digits in a double, and looks exact. Step 5 is real maths, not replacing words. This is the biggest risk.
- **Programs of others.** `stats.mean(xs)` becomes a double. Most are refused, but `as_float(stats.mean(xs))` changes its last digit without a word.
- **Longer constants change floats.** 1/120 in full is another float than the `0.0083333333` of packages/numbers. [V] Check each one.
- **Written numbers.** The branch constants-text has constant texts, and I found nothing in its commits yet about numbers next to doubles. With `number(0)` this design does not need it.

## Questions for the owner

1. **Is double the default for every package that says `number`, or only for statistics?** Recommended: every one. What must be fast or on the GPU says `in float`.
2. **May float data go into a double package without a word?** Recommended: yes, for `many number` only. One float variable still needs `double(x)`.
3. **May step 1 change today's answers of `slope` and `goes_with`?** Recommended: yes. With a million rows they are wrong in the fourth digit.
