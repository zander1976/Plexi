# Plexi consistency review, 1 Jan 2027 (clone at 70d10c8, against REVIEW.md at a45b6e3)

Method: grep over `examples/` and `packages/` (counts skip lines that are only a comment). "new" = the 88 .plexi files added since a45b6e3
(18,087 lines). Claims marked *ran* were checked with small programs in  (a to h) using `./plexi run`.

## 1. What REVIEW.md raised: where it stands now

| # | REVIEW.md problem | Status | Evidence |
|---|---|---|---|
| 1 | `'` has five meanings | **Fixed, one hole** | Leibniz in both compilers (python/compiler/leibniz.py, selfhost/leibniz.plexi); 207 `d f(...) / d x` slopes; old form refused (leibniz.py:91-100). Hole: an input named by a keyword is not caught. `model.rate'at(top, 0.0, i, j)` (examples/control/main.plexi:92) still compiles, right next to `d model.rate(...) / d wanted` on :93. leibniz.py:95 and selfhost/leibniz.plexi:66 only look at `kind == name`, and `at` is a keyword. *ran* (scratch a: `rate'at(...)` printed 4.0; scratch d: `rate'wanted` refused). Comments still teach the old form: packages/fit/fit.plexi:205, packages/bayes/bayes.plexi:41 and :557, examples/mend/track.plexi:12, examples/control/model.plexi:6 |
| 2 | `10m` means 0.01 | **Fixed** | python/compiler/units.py:274 and selfhost/units.plexi:699; `place + 4.7u` with no unit is refused (units.py:595). *ran* |
| 3 | `bits 4 by 32` clashes with tables | **Open** | REFERENCE.md:2086-2088 now argues for it; examples/five/blocks.plexi:9-14 |
| 4 | `least`/`most` mean several things | **Worse** | `most` is now the bigger of two (packages/numbers/numbers.plexi:20), the biggest of a group (packages/stats/stats.plexi:71), **the mode** (bayes.plexi:111, 142, 187), **maximise a likelihood** (packages/likely/likely.plexi:94), and a size constant in 14 new files (`constant most = 64 // chains` examples/anneal/school.plexi:12, examples/fireworks/stars.plexi:9, examples/lagrange/kkt.plexi:16 ...) |
| 5 | `chance_bell` is a layout and a stats function | Open | stats.plexi:227 |
| 6 | two `beta_height` | Open | packages/chance/chance.plexi:194, stats.plexi:257 |
| 7 | `size` = abs and = how big | **Worse** | `size_of` means abs in packages/state/state.plexi:187 but vector length in examples/attitude/main.plexi:43; `rotations.size` is the quaternion norm (rotations.plexi:47); `linear.size` is n (linear.plexi:31) |
| 8 | `many` as a variable name | Open | `many = 10` examples/brake/main.plexi:187; `linear.least(..., int many_lines, ...)` linear.plexi:238 |
| 9 | transfer function `1 / (0.2 s + 1)` | Partly, and now two ways | `system.over/under` (system.plexi:58, 62) plus a new `state.from_transfer(tops, lows)` (state.plexi:305). `system.from("...")` was not done |
| 10 | `mat4` column first, tables row first | Open | REFERENCE.md:291 |
| 11 | abs, written many ways | **Worse** | 22 private `def size_of` (9 of them new): examples/orbits/main.plexi:130, circuits:91, fireworks/shells.plexi:49, attitude:43, lagrange/main.plexi:112, lagrange/kkt.plexi:42, elements/main.plexi:49, arm/main.plexi:58, lyapunov:104, packages/state:187, plus linear, ode, system, qp, tensors, lowest, matrix. Also `maths.float_abs`/`double_abs` (maths.plexi:21, 501), `numbers.without_sign` (numbers.plexi:9), koopman's `size` (koopman/main.plexi:126), and by hand `when m < 0 { m = 0 - m }` (anneal/ising.plexi:105). 137 calls to `size_of` |
| 12 | min/max/clamp, written many ways | **Worse** | 7 `most_of`, 3 `least_of` (new: packages/gp/gp.plexi:80), 20 `def between`. Two orders for clamp: `between(x, low, high)` (numbers.plexi:35, lyapunov/main.plexi:78, control/main.plexi:56) and `between(low, x, high)` (gp.plexi:85) |
| 13 | `0 - x` next to `-x` | Open, and taught | REFERENCE.md:355 `push = 0 - stiffness * it.place ...`, :477 `maths.exp(0.0 - b * t)`, :1459. New code: 30 `0 -` and 65 `0.0 -` against 18 unary; `truth = 0 - 0.1` (causal/doors.plexi:85). Unary minus works, also before `d f / d x` and calls. *ran* (scratch g) |
| 14 | `numbers` and `maths` both have log/exp/power | **Open, and the bits differ** | numbers.plexi:58, 78, 110 are their own code. Over 1000 inputs from 0.37 to 13.4, `numbers.log` ≠ `maths.log` 33 times and `numbers.grown` ≠ `maths.exp` 70 times (as_bits). *ran* |
| 15 | turns (space) against radians (maths) | Open, spread | `space.turned(axis, turns)` (space.plexi:60) against `rotations.from_axis(axis, angle)` in radians (rotations.plexi:59). rotations does not `use space` and writes the length by hand twice (:60, :135) |
| 16 | dot product, many ways | **Worse** | `space.along`, `linear.along` (linear.plexi:492), `lowest.along` (lowest.plexi:69), `state.dot` (state.plexi:199), `dot` (examples/forward/digits.plexi:44) |
| 17 | `page.*` against `${ }` | **Worse** | 1,798 `page.` calls in new code, 5 `${ }`. `${x, 2, 40}` was not done. See 2A |
| 18 | flat `a.(r * wide + c)` against `a.r.c` | Both, still | new code: 79 flat, 101 `by` tables. `traces.(k * rows + j)` circuits/main.plexi:177; `jac.(r * n + j)` arm/main.plexi:141 |
| 19 | `matrix` and `linear` | Open | both packages; REFERENCE.md:1418 still teaches `matrix.times(a, 3, b, 4, i)` |
| 20 | sizes from constants | Partly | `constant sites = 8 * 8` → "expected the line to end but found '*'"; `side * side` → "there is no constant sites" (wrong message). But REFERENCE.md:427 allows `constant pictures.most_dots = 1920 * 1080` for *another* file's constant. *ran* (scratch h) |
| 21 | units in comments | Open | new code: 31 constants and 4 fields with the unit in a comment: `constant mass = 1650.0 // kg` (barrier/cruise.plexi:13-18), `float far // meters` (barrier/main.plexi:27), `constant most_torque = 0.6 // N m` (lyapunov:34). Good: circuits/main.plexi:36 `float v V`, fireworks/shells.plexi:16 |
| 22 | `as_int(x)` and `int(x)` | Open | `as_double(` 811 against `double(` 3; REFERENCE.md:2234 |
| 23 | one name for a package's answer | **Worse** | see 2F |
| 24 | `begin` everywhere | Partly | 181 `.begin(`; still `qp.from_nothing()` (new: barrier/main.plexi:111, 193), `system.rest_now` (system.plexi:76), `texts.clear_made` (texts.plexi:466) |
| 25 | file words `read`/`write` | Open | new code: `chart.keep(` 30 times, `data.look(`, `gates.take(`/`gates.keep(`, `table.open(`, `teach.draw(` |
| 26 | `wait 2 s` | Open | REFERENCE.md:247 `wait 2 // seconds` |
| 27 | `for 0.01 s` | Works, not used | *ran*: `for 0.01 m` → "the step of an each ... for is a time". Used by 1 `each` in the whole repo |
| 28 | `def f(x) -> float = ...` | Done, used half-way | 31 one-line `=` against 146 new `{ return ... }` one-liners, mixed in the same file: arm/main.plexi:57 against :75 |
| 29 | `sum(... for k below n)` | Open | *ran*: "expected ')' but found 'for'" |
| 30 | `y = x when c otherwise 0` | Open | *ran*: "expected the line to end but found 'when'" |
| 31 | one layout per distribution | Partly | packages/bayes has `normal/beta/gamma` with `height/below/at/between/sample` (bayes.plexi:108-227), but they wrap `chance`/`stats`, and `normal` and `chance_bell` are two layouts for one thing (bayes.plexi:120 turns one into the other). `finance.bell_height/bell_below` (finance.plexi:30, 34) and `bell_luck` (examples/gp/made_up.plexi:32) write the bell again in doubles |

Score: 3 fixed (1, 2, 28), 5 partly, 16 open, 7 worse. What got worse is all package and example code, not the compiler.

## 2. New inconsistencies since a45b6e3

**A. `${ }` is silently literal outside `add ... to`.** `page.words("x is ${x, 2}")` prints `x is ${x, 2}` with no error (*ran*). And
`add "x is ${x, 2}", newline to out` printed nothing at all under `./plexi run` in my test. So the form REVIEW.md said to teach cannot be
seen, and the one that can be seen (`page`) needs one call per piece. So every example writes its own "label, then numbers at columns"
helper. There are 20: `said` (causal/doors.plexi:55, simpson.plexi:41, instrument.plexi:34, the same code three times), `say`
(motion:96, seeing:85, lagrange:142, tune:63), `tell` (barrier:138, five:156), `tell_reach` (arm:161), `line_of` (bootstrap:32,
mend:172), `show_row` (bayes/line_fit.plexi:48), `row_of`/`greek_row` (quant:142, 179), `show` (control:62, workshop:44, guesses:101).
LESSONS.md:80 records three examples that printed a number on top of its words for the same reason.

**B. A literal in a local is a float, and it silently loses digits.** `x = 0.02` then `as_double(x) * 2` gives 0.03999999910593033. With
`constant tick = 0.02`, `as_double(tick) * 2` gives 0.04 (*ran*). There is no typed local: `double d = 2` → "expected '=' but found 'd'".
`double(2)` works but is used 3 times; `as_double(<literal>)` is used 536 times, 340 of them new (arm/kinematics.plexi:27-35 is nine in a row).

**C. Constants written as functions, though a constant would work.** There are 31 `def k() -> double { return as_double(N) }` with the unit in a comment:
`def young() -> double { return as_double(210) * 1000000000.0 } // Pa, steel` (elements/main.plexi:170), `kp()`/`kd()` (arm/main.plexi:264-265),
`g()` (koopman/main.plexi:68), `zero()`/`one()` (state.plexi:184-185). But `constant young = 210G Pa` works in a double sum today:
`as_double(2) * young / 1G` printed 420.000000000000 (*ran*). And `constant tick` takes the double it meets (B). LESSONS.md:114, 118 and 151
say constants are floats: that is out of date, and it sends people to the workaround.

**D. One word, several meanings (new packages):**

| Word | Meanings | Lines |
|---|---|---|
| `sure` | a tolerance | `lowest.descent(def cost, double sure, int longest)` lowest.plexi:105, `ode.stiff(..., double sure)` ode.plexi:177, `linear.conjugate(..., double sure, ...)` linear.plexi:464 |
| | a confidence level | `between(beta d, float sure)` bayes.plexi:162, `resample.between(float sure)` resample.plexi:118 |
| `walk` | Metropolis | bayes.plexi:534, chance.plexi:312 |
| | a line search | lowest.plexi:81 |
| | the Gauss-Newton loop | fit.plexi:249 |
| `between` | clamp | numbers.plexi:35, worlds.plexi:31 and 6 examples |
| | credible interval | bayes.plexi:120, 162, 223, resample.plexi:118 |
| | clamp with the arguments in another order | gp.plexi:85 |
| `most` | see 1, #4 | five meanings |
| `at` | the row in `each`; a place in bytes; the quantile `at(d, p)` (bayes.plexi:119, 161, 209) | and a parameter name, `many float at` (control/model.plexi:12), which is exactly what breaks the refusal in 1, #1 |
| `along` | dot product (space, linear, lowest) | and a load along a beam, `def along() -> double // N/m` (elements/main.plexi:173) |

**E. Several names for one thing across packages:**

| Thing | Names |
|---|---|
| identity turn | `space.still()` (space.plexi:54), `rotations.none()` (rotations.plexi:35) |
| length of a vec3 or quaternion | `space.length`, `rotations.size`, complex `a.size()`, attitude's `size_of(vec3)` |
| inverse | `space.undone(mat4)`, `linear.invert()`, `matrix.invert()`, `state.invert_small`, `rotations.mirrored` (conjugate) |
| pi | `as_double(3.141592653589793)` (elements:47), `maths.pi_double()` (circuits:82), `as_double(4) * maths.atan(as_double(1))` (arm:57), `4.0 * maths.half_pi_double()` (koopman) |
| the normal distribution | `normal` (bayes), `chance_bell` (chance), `bell_*` (stats, finance), `gaussian` (`bayes.learn_gaussian`) |
| checking what comes in | `expects` (bayes 25, resample 14) against `when ... { stop "..." }` (state 36 and 0 `expects`: state.plexi:220; gp 6, likely 5). The contract form is what the checker can prove |

**F. Results and flags of solver packages have no common name.** Answer: `qp.answer`, `system.answer`, `linear.answer`, `state.answers`,
`fit.best`, `likely.best`, `gp.found`, `lowest.x`, `ode.y`, `kan.fitted`, `resample.again`. Done: `is_done` (qp, lowest, ode), `is_sure`
(likely, fit), `is_fine` (gp), `is_steady` (system). Limit on rounds: `longest` (lowest, linear), `rounds` (iterations in most, but the number of
resamples in `resample.fill(def stat, int n, int rounds, int seed)`), and constants `most_rounds` (arm:22, kan:20).

**G. Slopes by name made the caller's parameter names part of a package's API.** "The many must be called x" (fit.plexi:205);
`likely.score_at(def loglik, many double xs, int j)` returns `d loglik(xs) / d x.j` (likely.plexi:56), so the user's function must call its
input `x`; a gp kernel's parameter must be `h` (LESSONS.md:162). REFERENCE.md does not say this at the functions themselves.

**H. In `each`, a field is written bare and read with `it.`.** `flips = it.flips + 1` and `side_was = -it.side_was` (attitude/main.plexi:78-79),
`turn = it.turn.stepped(...)` (:74). REFERENCE.md:328 says a bare name reads the field too, so reading has two spellings, and a local with
the same name is captured (LESSONS.md:102, quantum's `y`).

**I. The docs do not match the code:**
- REFERENCE.md:362 "A `'` means nothing else", but control/main.plexi:92 compiles `rate'at`, and REFERENCE uses `'` for transpose at :566 (`L L' = A`), :644 (`J'J`), :764-766 (`A'`, `x'P x`, `K'R K`).
- Six new packages have no REFERENCE entry at all: finance, gp, likely, quantum, resample, rotations (0 mentions each).
- LESSONS.md:60 says `constant varied = false` is not allowed. REFERENCE.md:169 says it is, and it works (*ran*).
- LESSONS.md repeats rows, and the copy uses the old spelling: :18/:20 (`model'x`), :71/:73, :75/:76, :99/:116 (`maths.exp'(x)`).
- A wrong unit on `d place / dt = it.speed` is reported as "this gives m to place', which is in m/s" (*ran*): the message uses the short form the user did not write.
- `page.number`/`page.precise` print "too big" for any whole part ≥ 2^31 (`2.0 * 210G`, *ran*), with no line. Engineers' numbers (Pa, Hz, J) pass this often.

**J. Transfer functions: two packages, two ways** (1, #9). **Matrices: three** (`linear`, `matrix`, and `state`'s own `dot`/`invert_small`
on flat tables, though state uses linear: state.plexi:184-205 rewrites `linear.size_of` and `linear.sign_of`, linear.plexi:67, 77).

## 3. Changes that would make the most code nicer, ranked

| # | Change | Reach | Before (real line) | After |
|---|---|---|---|---|
| 1 | `${ }` in every text, an error where it cannot be, and one statement that prints a line to the terminal (with the column form `${x, 3, 52}`) | 1,798 `page.` calls in new code, 20 helpers, the "number on top of its words" bug | `line_of("   r", resample.seen, 3)` with `def line_of` = `page.words(name)` `page.number(x, digits, 52)` `page.next()` (bootstrap/main.plexi:32-36, 51) | `show "   r${resample.seen, 3, 52}"` and no helper |
| 2 | Doubles without ceremony: `double x = 1` for a local, a local made from a literal takes the type it meets, and a warning for `as_double` of a float that came from a literal | 536 `as_double(<literal>)`, 340 new, and the silent 0.0399999991 of 2B | `r00 = as_double(1)` (arm/kinematics.plexi:27) | `double r00 = 1` |
| 3 | Use constants with units for doubles (works today, so it is examples and LESSONS only); and allow `constant sites = side * side` | 31 constant-functions, 31 unit comments in new code | `def young() -> double { return as_double(210) * 1000000000.0 } // Pa, steel` (elements/main.plexi:170); `constant mass = 1650.0 // kg` (barrier/cruise.plexi:13) | `constant young = 210G Pa`; `constant mass = 1650 kg` |
| 4 | abs, min, max and clamp once, for int, float and double, in the language or `maths`; delete the private copies. Use the field's words (`abs`, `min`, `max`, `clamp`): `most`/`least` already mean five things, `between` two | 22 `size_of`, 7 `most_of`, 3 `least_of`, 20 `between` (two argument orders), 2 `sign_of` | `apart = most_of(apart, size_of(as_double(traces.(k * rows + j)) - his))` (circuits/main.plexi:365) | `apart = max(apart, abs(traces.k.j - his))` (with #7) |
| 5 | Unary minus in REFERENCE and all code; `./plexi tidy` can do it | 94 `0 -`, 65 new `0.0 -` | `x2 = 0.0 - long_1() * maths.sin(q0) * w0 - half_2() * maths.sin(both) * wb` (arm/dynamics.plexi:38); `push = 0 - stiffness * it.place - damping * it.speed` (REFERENCE.md:355) | `x2 = -long_1() * maths.sin(q0) * w0 - half_2() * maths.sin(both) * wb`; `push = -stiffness * it.place - damping * it.speed` |
| 6 | `sum(... for j below n)`, the shape `area` already has | every hand-written dot, matrix product and state-space row | `total = as_double(0)` / `count j below inner { total = total + p.(row * pw + j) * s.(j * sw + col) }` / `return total` (state.plexi:200-202) | `return sum(p.row.j * s.j.col for j below inner)` |
| 7 | Tables in slopes and in packages (LESSONS.md:109: `d mistake / d w1.is` refuses a `by` table), then move flat indexing over | 79 flat indexes in new code, 184 in all | `when top == 0 and traces.((k + 1) * rows + j) < traces.(k * rows + j) { top = k }` (circuits/main.plexi:177) | `when top == 0 and traces.(k + 1).j < traces.k.j { top = k }` |
| 8 | One word, one meaning in packages: `sure` only for a confidence level, `tolerance` (or `close`) for a solver; `walk` only for Metropolis; `mode` for the peak of a distribution; `clamp` against `between` for an interval | the APIs of lowest, ode, linear, fit, bayes, likely | `def descent(def cost, double sure, int longest)` (lowest.plexi:105); `def most(normal d) -> float` (bayes.plexi:111) | `def descent(def cost, double tolerance, int rounds)`; `def mode(normal d) -> float` |
| 9 | One set of names for solver results: `begin`, `answer` (or `answers`), `is_done`, `rounds` | 11 packages | `qp.from_nothing()` (barrier/main.plexi:111); `gp.found`, `lowest.x`, `likely.best` | `qp.begin()`; `gp.answer`, `lowest.answer`, `likely.answer` |
| 10 | One home for each distribution, in doubles too: `bayes.normal` etc. become the only API, and `numbers.log/grown` call `maths` (today they differ in the last bit) | stats, chance, finance, gp examples; every `numbers.grown` caller | `def bell_below(double x) -> double {` (finance.plexi:34) and `numbers.grown(0 - total)` (examples/lab/policy.plexi:108) | `normal(0, 1).below(x)`; `maths.exp(-total)` |

Also tiny, do it now: make the `'` refusal catch keyword inputs (leibniz.py:95, selfhost/leibniz.plexi:66), rewrite control/main.plexi:92 as
`d model.rate(top, 0.0, i) / d at.j` (works, *ran* scratch b), remove the old spelling from comments and the duplicate LESSONS rows, and
add REFERENCE sections for the six packages that have none.

Order: 1 and 2 touch the most lines and are what make new examples ugly every time. 3 and 5 need no compiler work. 4 is small in the compiler
and deletes about 60 functions. 6 and 7 are the notation work REVIEW.md already planned. 8-10 are package-only renames, best done in one pass.
