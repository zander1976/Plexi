# Plexi, used by four fields

Four programs, each written from scratch the way someone in that field would want to write it. All of them run with
`./plexi run docs/review-jan1/programs/NAME`, and each was checked against numpy (scipy is not installed).

| # | field | folder | lines (no comments/blank) | other language | matches the reference? |
|---|---|---|---|---|---|
| 1 | statistician | `scratch2/stat` (+ `trial.csv`) | 62 | R 4, SPSS syntax 5 | yes: the regression matches to every digit shown, and the means and t look right |
| 2 | control engineer | `scratch2/msd` | 82 | MATLAB 14 | yes: K = [990.05, 44.62], overshoot 3.8 % / 11.1 %, settling 0.19 s / 1.252 s |
| 3 | game developer | `scratch2/balls` (parallel) and `scratch2/balls2` (pairs in order) | 70 | C++ about 90, Unity C# about 25 | `balls` is physically wrong (energy goes up 47 times), `balls2` is right |
| 4 | machine learning | `scratch2/net` | 87 | PyTorch about 30 | yes: 94.5 % right on the test set, the loss goes down steadily |

The four programs were easy to get running, with few errors each. Reading the docs takes longer than writing the code:
REFERENCE.md is 2,258 lines, and you have to search it for names like `different_by_chance`, `goes_with` and `along`.

---

## 1. Statistician: a two-group trial and a regression

Program: `docs/review-jan1/programs/stat/main.plexi`. It has 16 patients (drug or placebo, dose, age, bp). It does a Welch t test with a 95 % CI,
then `bp ~ dose + age` with standard errors.

Output:
```
Welch two-sample t test: bp by group
  drug     n 8  mean 123.50  sd 6.63
  placebo  n 8  mean 138.25  sd 3.92
  t = -5.415, df = 11.36, p = 0.00019
  95% CI of the difference: -20.72 to -8.78
lm(bp ~ dose + age), n = 16
  term          estimate   std.error    p
  (intercept)   118.829
  dose          -0.779    0.057     0.0000
  age           0.345    0.110     0.0078
  R2 = 0.937, residual se = 2.499
```
numpy gives 118.829 / -0.7788 / 0.3451, SE 6.211 / 0.0574 / 0.1099, s = 2.499, R² = 0.9369. All the same.

**What worked.** `table.read("trial.csv", patient, into trial)` is clean: the layout is the schema, and a column name that
is missing is caught (`this table has no column called bpx`). `stats.mean(trial.bp where group == 0)` reads well. `fit` gives
slope, SE and p per column, and the numbers are right.

**Awkward, wrong, or a trick was needed:**
- **You cannot name a group by its word.** `where group == "drug"` gives `'==' does not work on int and text`. A word column
  becomes an int numbered in the order first seen, so "drug" is 0 only because it is on the first row. If the file is sorted
  differently, the labels silently swap. There is no `table.code("drug")`. This is the biggest trap for a statistician.
- **There is no t test that gives its result as one value.** `stats.t_of` gives t, `different_by_chance` gives p, the df is not given at all,
  and there is no CI for a difference. I wrote out the Welch df formula and used `chance.t_at(0.975, df)` by hand (6 lines). R gives
  all of this in `t.test`, and SPSS in `T-TEST`.
- **The intercept has no standard error.** `fit.start` is a bare float, while the slopes have `finding(slope, unsure, chance)`. Every
  regression table has an SE for the intercept.
- **The same subset is written 8 times.** `trial.bp where group == 0` appears 8 times, and each one copies the rows. You cannot
  give a subset a name: `drug = trial.bp where group == 0` says `'drug' and 'trial' are different groups`, which does not say
  what is wrong. The workaround is `clear drug` plus `in order trial as p where group == 0 { add p.bp to drug }`.
- **p-values cannot be shown small.** `${p, 4}` prints `0.0000` for p = 4e-9. There is no `%g` or `<0.0001` form.
- **No `where` inside `${ }`.** `${stats.spread(trial.bp where group == 0), 2}` gives `expected ',' but found 'where'`. I had to
  put it in a variable first.
- **Printing is a detour.** `add ... to page.letters` is refused (`belongs to page ... Add a message to an inbox of page`, which is
  wrong advice for someone who only wants to print). You need your own `out = room for 4000 byte`, then `page.piece(out, 0, count(out))`,
  then `page.show()`. That is 3 lines and one memory just to print.
- **Columns in tables are lined up by hand, with spaces inside strings.** `page.ends_at` exists, but only for text and numbers one at a time.

**Line count.** R: `d <- read.csv(...); t.test(bp ~ group, d); summary(lm(bp ~ dose + age, d))`, 3 to 4 lines with better output.
SPSS: `GET DATA`, `T-TEST GROUPS=group('drug' 'placebo') /VARIABLES=bp.`, `REGRESSION /DEPENDENT bp /METHOD=ENTER dose age.`, about 5 lines.
Plexi: 62. Most of the difference is output formatting and statistics assembled by hand, not the language itself.

---

## 2. Control engineer: a mass-spring-damper, LQR and PID

Program: `docs/review-jan1/programs/msd/main.plexi`. The plant is m = 1 kg, c = 1 N s/m, k = 10 N/m, stepped to 1 cm. LQR comes from `packages/state`
with a reference gain N. PID is stepped by `each carts as it for tick { d place / dt = ... }` with units. Overshoot and 2 % settling time
are worked out by hand.

```
LQR: K = [990.05, 44.62]
  ends at 10.000 mm, overshoot 3.8 %, settles in 0.190 s
PID: kp 300, ki 500, kd 30
  ends at 10.000 mm, overshoot 11.1 %, settles in 1.252 s
```
Checked against a Hamiltonian CARE and RK4 in numpy: K is the same to 5 digits, the PID step info is exactly the same, and LQR settling
is 0.188 there (the difference is only the time grid of `state.step`).

**What worked.** It compiled the first time. The ODE block is how an engineer thinks:
```
each carts as it for tick {
    d place / dt = it.speed
    d speed / dt = (push(it) - stiffness * it.place - damping * it.speed) / mass
    d summed / dt = goal - it.place
}
```
RK4 comes for free. Writing `d2 place / dt2` gives a good error: `a second change in time is not one line. Write d place / dt = speed ...`.
Units on constants (`300 N/m`, `1 N*s/m`) read like a datasheet.

**Awkward, wrong, or a trick was needed:**
- **BUG: units on layout fields are lost when read through a parameter.** `push(cart it)` with `ki * it.place` (N/m/s times m gives N/s)
  added to newtons compiled, ran, and blew up to 3.3e12 mm. With a plain parameter `float x m`, the same expression is caught. Reduced test
  (`scratch2/u1`): `def f1(cart it) -> float N { return kp * it.place + 2 s }` says `gives back s`, which means `kp * it.place`
  had no unit at all. The checker that should have caught exactly this mistake was silently off, because units on fields reached as
  `it.field` are dropped.
- **The unit error names a base-unit product.** `adds N to m*kg/s3`. An engineer wrote `N/m/s`, and the message should say `N/s`.
- **Matrices are entered one cell per call, and every number is wrapped.** `state.put_a(1, 0, as_double(0 - stiffness / mass))` is
  written 9 times. MATLAB is `A = [0 1; -k/m -c/m]`. On top of the noise, `packages/state` is in doubles and everything else in floats,
  so `as_double` / `as_float` appear 14 times in this program.
- **There is no closed loop, no `feedback`, and no `stepinfo`.** To step A - BK I overwrote A and B entry by entry (`state.a` cannot be
  assigned: `belongs to state`), worked out N = k + K0 by hand for this plant, and wrote my own overshoot and settling loop.
  `packages/system` has `highest` and `settled` for transfer functions, but `packages/state` has nothing like it.
- **There is no PID.** That is fine, it is 3 lines. But the derivative on the measurement and the integral state are left to the user, with no guidance on anti-windup.
- I wrote `0 - x` instead of `-x` because the docs and packages do (`0 - b * t`, `0 - stiffness * it.place`). I did not test whether `-x` on an expression is accepted, but the docs teach the longer form.

**Line count.** MATLAB: `A=...; B=...; C=...; sys=ss(A,B,C,0); K=lqr(A,B,Q,R); Nb=-1/(C/(A-B*K)*B); stepinfo(ss(A-B*K,B*Nb,C,0)); C=pid(300,500,30); stepinfo(feedback(C*tf(sys),1))`,
about 14 lines. Plexi: 82.

---

## 3. Game developer: 4000 bouncing, colliding balls

Programs: `docs/review-jan1/programs/balls/main.plexi` (the parallel, idiomatic way) and `docs/review-jan1/programs/balls2/main.plexi`
(the same, with pairs in order). The box is 200 × 120, with gravity, elastic equal-mass collisions and wall bounces. It runs 300 frames at 60 Hz.

```
parallel (balls):       frame 0: energy/ball 623.71 ... frame 240: 12232.92  frame 299: 29288.98
pairs in order (balls2): frame 0: energy/ball 623.02 ... frame 299: 619.03
```

**What worked.** `room for 4000 ball, packed by field, touching by place and half` is a broadphase in one clause, and
`sum(shove(balls, touching balls))` is short. `in order touching balls as a at i and b at j` gives each pair once, the way
C++ would do it. `luck(who, k)` for deterministic seeds is nice. It ran headless with no setup.

**Awkward, wrong, or a trick was needed:**
- **The idiomatic parallel form is physically wrong here, and nothing warns you.** `balls.speed = balls.speed + sum(shove(...))` adds up every
  pairwise impulse from the old speeds at once (Jacobi). In a pile on the floor that pumps energy in: it grows 47 times in 5 seconds.
  The sequential pair loop (Gauss-Seidel, what Box2D does) is stable. The docs present `sum(shove(...))` as *the* way ("How it is found
  is not your problem"). For impulses it *is* your problem. A game dev will write the parallel form first, because the language steers to it.
- **`count(touching balls)` is not allowed inside `each`.** The error is clear: `ask what touches in a line of its own, before this`. But the
  reason (the broadphase is built per query) is not obvious, and it costs a separate pass plus a field (`hits`) in the layout.
- **There is no `vec2`.** A 2-D game carries `z = 0` everywhere, with `half = vec3(r, r, 0)`, and relies on the rule "flat things touch if they have the same z".
- **Vector maths is hard to find.** `space.along` is dot, `space.across` is cross, `space.way` is normalize. Nobody will search for those.
  I wrote `root(gap.x * gap.x + gap.y * gap.y)` instead.
- **`constant frame = 1.0 / 60` is refused** with `expected the line to end but found '/'`. You have to write `0.016666667`. Constants
  cannot be expressions, although main can set other files' constants with `*` `+` `-`.
- **A local cannot share a name with file memory.** The local `out` in `shove` hit memory `out`: `this is the memory 'out', and a function that
  gives something back cannot change memory. A variable needs another name`. The message is clear, but `out`, `log` and `result` are names everyone uses.
- There are no circles or radii in `touching`, only boxes, so the circle test is done by hand in `shove`. That is fine, but the docs should say it.

**Line count.** Plain C++ with a uniform grid: about 90 lines. Unity with `Rigidbody2D` and `CircleCollider2D`: about 25, because the engine
solves contacts (with iterations). Plexi: 70, broadphase included. That is good, but it is only correct with the sequential form.

---

## 4. Machine learning: a 2-16-1 net on a ring

Program: `docs/review-jan1/programs/net/main.plexi`. It has 768 random points (512 to train, 256 to test), the label is "inside a ring", and the net is
tanh then sigmoid with BCE loss. Adam is written by hand, 2000 full-batch steps.

```
step 500: loss 0.1520, train 95.5 %, test 90.2 %
step 2000: loss 0.0433, train 99.2 %, test 94.5 %
```

**What worked.** Backprop is one line per weight table, and it goes through `maths.tanh`, `maths.exp` and `maths.log`:
```
w1.matters = d loss / d w1.is after forward()
```
Two-index `each h as a at i, k` with `w1.k.0.is` reads like the maths. The errors were good: a helper that reads `w1` gives
`'cell' reads w1 itself, and the blame cannot go into a function yet. Write that part in think() ...`, and forgetting `after` gives
`d loss / d w1.is: of what? ... after think() for a memory`. (Both say `think()`, where my function is `forward()`.)

**Awkward, wrong, or a trick was needed:**
- **You write it as a compiler needs it, not as a model.** There is no `Linear(2, 16)`. The bias is a hidden third column, `w1.k.2.is`, and the
  layout `weight {is, matters, m, v}` mixes parameter, gradient and optimizer state. That is clever for memory, but to an ML reader it is optimizer internals inside the model.
- **Adam is written twice**, once per weight table. A `many weight` function with `into` would work, but no package gives
  `adam(into w1, t)`. SGD, Adam, the BCE loss, accuracy and train/test splitting are all handwritten.
- **Helper functions cannot touch weights**, so `forward()` cannot be split into `layer1()` and `layer2()` functions that read their own weights.
  That rules out the most natural structure.
- **The int/float rules are not consistent.** `total / train` (float / int constant) is fine, but `as_float(hits) / n` (float / int variable)
  gives `'/' does not work on float and int`, with no hint to use `as_float(n)`.
- The loss is summed with `count i below train` in a serial loop, because a `sum()` over an expression of two groups is not available here.
- `maths.log(p + 0.0000001)`: there is no stable `log_sigmoid` or BCE-with-logits, so the usual clamp trick is needed.

**Line count.** PyTorch: about 30 (`nn.Sequential(Linear(2,16), Tanh(), Linear(16,1))`, `BCEWithLogitsLoss`, `optim.Adam`, a loop, accuracy).
Plexi: 87. Without the handwritten Adam and accuracy it would be about 60.

---

## Errors met, all in one place

| error | helped? |
|---|---|
| `'page.letters' belongs to page ... Add a message to an inbox of page instead` | no: it suggests messages, when the user only wants to print |
| `'==' does not work on int and text` (word column vs "drug") | half: it is right, but it does not say how to get a word's number |
| `expected ',' but found 'where'` (inside `${ }`) | no |
| `'drug' and 'trial' are different groups` (assigning a `where` subset) | no |
| `table.plexi, line 288: this table has no column called bpx` | yes, but it points into the package, not at my line |
| `d2 place / dt2: a second change in time is not one line. Write ...` | yes, very |
| `'state.a' belongs to state, so only state can change it` | yes about the rule, but it gives no way to do what I wanted (set A) |
| `this adds N to m*kg/s3 ...` | partly: the unit should be shown as N/s |
| **no error** for the unit mistake through `it.place` | this is a bug |
| `expected the line to end but found '/'` (constant 1.0 / 60) | no |
| `this is the memory 'out', and a function that gives something back cannot change memory ...` | yes |
| `inside each ... ask what touches in a line of its own, before this` | yes |
| `'/' does not work on float and int` | half: it should suggest `as_float(n)` |
| `'cell' reads w1 itself, and the blame cannot go into a function yet ...` | yes (apart from saying "think()") |
| `d loss / d w1.is: of what? ...` | yes |

`./plexi run` shows only the first error, without a caret, while `./plexi check` shows all of them with a caret. `run` should do what `check` does.

---

## The changes that would help most, ranked

1. **Fix units on layout fields.** `it.place` through a parameter, and in `each ... for`, must keep its unit. Today the one check that
   would have caught my PID bug is silently off. Also show units in the user's terms (`N/s`, not `m*kg/s3`). This is a correctness bug in a headline feature.
2. **Warn about, or stop steering into, parallel impulses.** `sum(shove(x, touching x))` to change speeds is Jacobi and adds energy in piles. Either
   warn when a `touching` sum feeds speeds, document that `in order touching ... as a, b` is the right form for impulses, or give `touching`
   a solver with a few sequential passes. As it is, the easiest form is the wrong one, which goes against "make the best choice the easiest".
3. **Give results as records, not one scalar per function.** `stats.welch(a, b)` should give `{t, df, p, low, high, mean_diff}`, and
   `fit` should give an intercept `finding` too. `state.stepinfo()` should give overshoot, rise, settling and peak. Each of the three science programs
   rebuilt these by hand, and that is where most of the extra lines went.
4. **One-line printing.** Let `say "..."` (or `print`) take the same `${ }` pieces and go to stdout, with no memory and no `page.piece`.
   Allow any expression in `${ }`, `where` too, and add a `%g`-like format, so that p = 4e-9 does not print as 0.0000.
5. **Word columns by name.** `where group == "drug"`, or `table.code("drug")`. Numbering words in the order first seen is a silent label-swap
   waiting to happen when a file is sorted.
6. **Matrix literals and fewer number conversions in `packages/state`.** `state.a = [0, 1; -k/m, -c/m]`, plus floats or automatic widening
   so that `as_double` is not on every line. Add `state.closed_loop()` (A - BK with N), so a step of the closed loop is one call.
7. **Let helper functions read weights in backprop**, or at least a layer function that gets its weights with `into`, so a net can
   be `layer1(); layer2()`. Ship `nets.adam(into w, t)`, `nets.sgd`, a stable BCE and softmax cross entropy, and `judge.right` over a range.
8. **Consistent int→float.** Either widen an int to float in a float expression everywhere (as is already done for int constants), or refuse
   it everywhere. Either way, the error should say `as_float(n)`.
9. **Constants from constant expressions** (`constant frame = 1.0 / 60`), and let a local variable hide file memory inside a function
   (or at least name the clash before it becomes a puzzle for common names like `out`).
10. **Names people search for.** Add `dot`, `cross`, `length` and `normalize` as aliases (and `vec2`), `ttest` next to `different_by_chance`, and
    `cor` next to `goes_with`. A plain name is good for teaching, but the field's name must also be there, or nobody finds it.
    That follows "say it like the field".
