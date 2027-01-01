# Syntax on trial: eight real programs, three ways each

Nothing here is built. This page tests proposed syntax on programs that run today, before anything goes into a compiler.

- **Today**: `programs/NAME/main.plexi`. Each one runs with `./plexi run programs/NAME`. Its output is pasted below, and all of it is in `programs/outputs.txt`.
- **Proposed**: `programs/NAME/proposed.draft`. **Not runnable.** It is written with the syntax this page judges.
- **The field's own tool**: R, MATLAB, PyTorch, C++, numpy or Stan, next to it in the same folder. None of them were run here.
- **Lines**: lines that are not blank and not only a comment. `python3 -I count.py FILE` counts them.

## The claim

Most proposals are one idea used three ways:

| | Idea | Tables | Tensors | Matrices |
|---|---|---|---|---|
| (a) | index notation with named axes | `mean(trial.bp per group)` | `q.b.t.f = sum(x.b.t.j * wq.j.f for j)` | `x.i = sum(F.i.j * x.j for j)` |
| (b) | `where` / `by` | `trial where age > 30` | `for s where s <= t` (causal mask) | `rms(guess - truth where t >= 50)` |
| (c) | `~` and `ask` | `fit(bp ~ dose + age, trial)` | | `told.t ~ normal(place, gps)`, `ask speed given told` |

## Line counts

| # | Program | Field | Today (runs) | Proposed (draft) | Field's tool |
|---|---|---|---|---|---|
| 1 | `ttest` | statistics | 54 | 18 | R 4 |
| 2 | `step` | control | 71 | 16 | MATLAB 10 |
| 3 | `attention` | ML | 95 | 29 | PyTorch 14 |
| 4 | `jepa` | ML | 104 | 32 | PyTorch 22 |
| 5 | `kalman` | filters | 57 | 44 (matrices) or 31 (`~`, `ask`) | MATLAB 12 |
| 6 | `particles` | games | 70 | 31 | C++ 40 |
| 7 | `orbit` | physics | 52 | 18 | numpy 11 |
| 8 | `bayes` | Bayes | 31 | 17 | Stan 7 + R 4 |
| | **all** | | **534** | **205** | **124** |

Today's Plexi is 4.3 times as long as the field's tool. With every proposal it would be 1.7 times (kalman counted as 44). Plexi also says things the tools do not: memory up front, units, the same bits on every core and the GPU, and slopes from the compiler. `particles` is the only program where the proposed Plexi is shorter than the field's tool.

---

## 1. `ttest`: a Welch t test and a regression (statistics)

Sixteen patients, drug or placebo. It is the review program of 1 Jan.

```
Welch two-sample t test: bp by group
  drug     n 8  mean 123.50  sd 6.63
  placebo  n 8  mean 138.25  sd 3.92
  t = -5.415, df = 11.36, p = 0.00019
  95% CI of the difference: -20.72 to -8.78
lm(bp ~ dose + age), n = 16
  (intercept)   118.829    6.211    19.13    0.0000
  dose          -0.779    0.057    -13.56    0.0000
  age           0.345    0.110    3.14    0.0078
  R2 = 0.937, residual se = 2.499
```

| Today | Proposed | R |
|---|---|---|
| `trial.bp where group == 0`, written 5 times | `drug = trial where group == "drug"`, once | `t.test(bp ~ group, d)` |
| `fit.begin(2)`, a loop of 4 lines, `fit.solve()` and 4 lines of rows | `show fit(bp ~ dose + age, trial)` | `summary(lm(bp ~ dose + age, d))` |
| `add "..." newline to out`, then `page.piece` and `page.show` | `show "..."` | printed by itself |

**Reads like the field:** `where group == "drug"`, a subset with a name, `bp ~ dose + age` and `mean(bp per group)`. R reads better still: it prints a whole table by itself.

## 2. `step`: LQR and PID on a mass, spring and damper (control)

```
LQR: K = [990.05, 44.62]
  ends at 10.000 mm, overshoot 3.8 %, rises in 0.069 s, settles in 0.190 s
PID: kp 300, ki 500, kd 30
  ends at 10.000 mm, overshoot 11.1 %, rises in 0.135 s, settles in 1.252 s
```

| Today | Proposed | MATLAB |
|---|---|---|
| `state.put_a(1, 0, as_double(0 - stiffness / mass))`, 9 such lines | `A = [0, 1; -stiffness / mass, -damping / mass]` | `A = [0 1; -k/m -c/m]` |
| a PID of about 20 lines, stepped with `each carts as it for tick` | `pid = 300 N/m + 500 N/m/s / s + 30 N*s/m * s` | `pid(300, 500, 30)` |
| `state.closed_loop()` then `state.step(0, 5)` | `show step(feedback(pid * G, 1)) * goal` | `stepinfo(feedback(P*G, 1))` |

**A clash was found:** `12 s` is already 12 seconds. So in a transfer function it must be `12 * s`, never `12 s`. MATLAB writes `12*s` too.
**Reads like the field:** the matrices and `G = 1 / (mass * s^2 + damping * s + stiffness)`. Today's `d speed / dt = ...` PID also reads well, and it keeps its units. The transfer function loses the units of the state.

## 3. `attention`: one causal head learns to average the tokens so far (ML)

```
step 1: loss 0.11907
step 200: loss 0.00037
step 400: loss 0.00000
weight of token 0 seen from token 3: 0.250 (1/4 is 0.250)
```

Today, each of q, k, v, the scores, the sums and y is an `each` of 5 lines:

```
each q as a at b, t, f {
    total = 0.0
    count j below features { total = total + x.b.t.j * wq.j.f.is }
    a = total
}
```

Proposed, all of the head in 5 lines:

```
q.b.t.f = sum(x.b.t.j * wq.j.f for j)
k.b.t.f = sum(x.b.t.j * wk.j.f for j)
v.b.t.f = sum(x.b.t.j * wv.j.f for j)
a.b.t.s = softmax(sum(q.b.t.f * k.b.s.f for f) / root(feature) for s where s <= t)
return sum(a.b.t.s * v.b.s.f for s)
```

PyTorch: `q, k, v = x @ wq, x @ wk, x @ wv` and `(q @ k.transpose(-1, -2) / D ** 0.5).masked_fill(mask == 0, -inf).softmax(-1)`.
**Reads like the field:** the proposed version is the paper's formula, with the letters showing. PyTorch is shorter, but you have to know that `transpose(-1, -2)` and `softmax(-1)` pick the right sides. In the proposed version the letters say it, and named axes check it: `x.b.t.j * wq.j.f` is refused if `wq` is `token by feature`.

## 4. `jepa`: guess the summary of the next frame of a moving bump (ML)

Two frames are seen and the third is hidden. The encoder learns. Its slow copy makes the target, and no slope goes through the copy. A VICReg term stops every summary from being the same.

```
step 1: miss 0.1062, spread 0.221 0.338 0.343
step 500: miss 0.0248, spread 0.893 0.922 0.926
step 1500: miss 0.0334, spread 0.951 0.947 0.994
new shapes: miss 0.0282, if nothing moved 0.3115
```

The guess is 11 times better than "nothing moved", and the summaries keep their spread (about 0.95). They did not collapse.

| Today | Proposed | PyTorch |
|---|---|---|
| `slow` is its own memory, and nobody asks for its slope | `target.b = without slope teacher.of(frames.b.2)` | `with torch.no_grad(): target = teacher(...)` |
| `each slow as s at c, f { s = 0.99 * s + 0.01 * w.c.f.is }` | `teacher follows student by 0.99` | 2 lines of `mul_` and `add_` |
| `w.matters = d loss / d w.is after think()`, then Adam, for each table | `learn student, guesser to lower mistake() by adam(rate 0.003) for 1500 steps` | `opt.zero_grad(); loss.backward(); opt.step()` |
| `think()` may only write `each` rows and the loss, so `miss` needs a second function | `return mean(...) + mean(relu(1 - spread.f) for f)` | |

**Found:** Plexi already has stop-gradient for free. What is not asked for gets no blame, so a separate slow copy needs no word at all. `without slope` only matters when the *same* weights are on both sides, as in SimSiam. The slow copy is already one line today, so `follows` saves nothing.

## 5. `kalman`: place and speed of a car from a GPS that is 2 m off (filters)

```
after 5 s: GPS off by 2.043 m, the filter by 0.309 m
it thinks the speed is 10.278 m/s give or take 0.264 (it is 10.342), and the gain is [0.068, 0.024]
```

Today it is written out for 2 states, with 11 scalars (`p00`, `p01`, `p11`, `n00` ...). It is correct, but it only works for 2 states.

Proposed (1), the book's form, for any number of states:

```
x.i = sum(F.i.j * x.j for j)
P.i.j = sum(F.i.k * P.k.l * F.j.l for k, l) + Q.i.j
K.i = sum(P.i.k * H.k for k) / (sum(H.k * P.k.l * H.l for k, l) + gps^2)
```

MATLAB: `P = F * P * F' + Q`. **A clash was found:** in Plexi `'` means d/dt, so it cannot also mean "turned around". Index notation needs no transpose at all: `F.j.l` is F turned, because the letters say which side meets which.

Proposed (2), say what is known and ask:

```
model road {
    place' = speed
    speed' ~ normal(0, shaken)
    told.t ~ normal(place, gps)
}
it = ask road.speed given told          // "a Kalman filter: the model is lines and bells"
```

**Reads like the field:** (1) reads like the textbook and MATLAB. (2) reads like a modeller, but it needs a compiler that sees that lines and bells make a Kalman filter. That is a lot of work.

## 6. `particles`: 1,000 balls in a box, bouncing off each other (games)

This is the review's right version: pairs one after another. The parallel version gained 47 times the energy.

```
frame 0: energy per ball 617.69, below 10 m 93, touching pairs 76
frame 120: energy per ball 616.09, below 10 m 230, touching pairs 28
frame 299: energy per ball 613.70, below 10 m 375, touching pairs 120
```

| Today | Proposed | C++ |
|---|---|---|
| `vec3` with z = 0, and `root(gap.x * gap.x + gap.y * gap.y)` | `vec2`, `length`, `dot`, `normal_of` | written by hand |
| `in order touching balls as a at i and b at j { ... balls.i.speed = ... }` | `when ball a hits ball b { ... }` | a grid and 3 loops, by hand |
| 4 lines of `when place.x < radius and speed.x < 0 { ... }` | `when ball hits box(0, 0, wide, high) as side { ... }` | 4 `if`s |
| nothing guards the energy | `contract { sum(energy(balls)) stays within 2 % }` | nothing |

**Reads like the field:** the events read like Unity's `OnCollisionEnter`. The contract is new: no game engine checks that energy is kept. The contract would have stopped the review's parallel version early, before the energy grew 47 times.

## 7. `orbit`: a planet for 800 turns, Runge-Kutta against leapfrog (physics)

```
after 200 turns: Runge-Kutta -0.0025692, leapfrog 0.0031863
after 400 turns: Runge-Kutta -0.0051530, leapfrog 0.0031538
after 800 turns: Runge-Kutta -0.0103958, leapfrog 0.0031847
```

The language's own step (`each ... for tick`, Runge-Kutta) loses energy steadily. Leapfrog keeps it within a band. This was tried first at a step of 0.05 for 40 turns, and there Runge-Kutta was better. So "symplectic by default" is right for long runs, not always.

| Today | Proposed | numpy |
|---|---|---|
| leapfrog written as 3 lines in an `each`, next to `place' = it.speed` | `each planet for tick { place' = speed, speed' = pull(place) }`: speed' depends on place alone, so the compiler picks leapfrog, says so, and `by rk4` overrides it | 3 lines |
| `e = energy(rk.0) - first`, `when e < 0 { e = -e }`, `when e > worst ...` | `contract { energy(planet.0) stays within 0.5 % }` | by hand |
| `at * (-1 / (far * far * far))` | `-at / length(at)^3` | `-q / norm(q)**3` |

## 8. `bayes`: how fast is the car, from a belief and 12 radar readings (Bayes)

```
noise known:   speed 23.027 give or take 0.423, 95% from 22.20 to 23.86
noise unknown: speed 22.987 give or take 0.486, 95% from 21.96 to 23.92
               noise about 1.621 (made with 1.5), the walk took 29.9 % of its steps
```

| Today | Proposed | Stan |
|---|---|---|
| `total = normal(20, 2).log_height(x.0) + normal(0, 1).log_height(x.1)` | `speed ~ normal(20, 2)` and `noise ~ lognormal(0, 1)` | the same two lines |
| `x.0` is the speed and `x.1` the log of the noise, said only in a comment | the unknowns have names | the same |
| `bayes.walk(...)`, `bayes.pick(0)`, then 3 calls for each number | `it = ask radar.speed, radar.noise given seen by walk(seed 41)` | `stan(...)` and `print(fit)` |

**Reads like the field:** the `model` block is Stan, line for line. Today's `log_height` is what `~` means underneath, so `~` can be sugar. In 1 Jan's work `~` was left out. What this program shows is that its value is the named unknowns, not the lines saved.

---

## Each proposal, judged

"Helps" counts the eight programs (out of 8). "Saves" is lines, counted from the drafts. Under cost, **new** is new words or signs, and **rule** is a new rule in both compilers.

| Proposal | Helps | Saves | Cost | Clashes with Plexi's rules |
|---|---|---|---|---|
| `show "r = ${r, 3}"` | 8 | 4 or 5 in each: `use page`, the `out` memory, `page.piece`, `page.show`, `newline to out` | 1 new word, low | none: it is an effect, so only in functions without `->`, and never in an `each` (the order would not be fixed) |
| reductions `sum / mean / softmax (... for j where ...)` and index letters on the left | 5 (attention, jepa, kalman, ttest, particles) | 60 in attention, 50 in jepa, the 2-state limit in kalman | new rule, medium to high: both compilers and both slope writers | memory: the tables in between need a home (see below). `each`: `y.i = ...` *is* an `each`, and everyone sees the old values. Same bits: j goes in a fixed order. A letter that is also a variable is an error |
| named axes, checked like units | 3 (attention, jepa, kalman) | 0 lines, but finds the bugs that come from a wrong side | medium: the checker already does this for units | none. `batch by token by feature` is already written. The names are the constants |
| `where` in a subset with a name, and in a reduction | 4 (ttest, attention, kalman, particles) | 6 in ttest | low: `where` exists | a view, not a copy. So it lives only as long as the memory it looks at, as `part(...)` does |
| `per` for groups (`mean(bp per group)`) | 1 (ttest) | 2 | low once reductions exist: it is `m.g = mean(bp.r for r where group.r == g)` | `by` already has 5 meanings (below), so not `by` |
| `x^2` | 6 | 0, but `squared(x)` and `x * x * x` go | low | none: `^` is refused today with a good message |
| a layer: a function with its own weights, and slopes through it | 2 (attention, jepa), and the review's `net` | 15 to 20 each, and a net can be `layer1(); layer2()` | high: the way back must go into `->` functions that read their file's weights, and two sets of one layer (student and teacher) must be declared in memory | memory up front: `student = encoder` in `memory` declares its weights, so nothing is hidden |
| `learn w to lower loss by adam(...) for n steps` | 2 | 6 to 8 each | medium: a new statement with `before`, `after` and `every` | it hides the loop, but the loop is still there. It needs another word than `by` |
| matrix literals `[0, 1; -k / m, -c / m]` | 2 (step, kalman) | 8 in step | medium: needs local tables of a fixed size, which Plexi does not have yet (LESSONS asks for them many times) | no hidden heap: the size is known when compiling. `[ ]` is never an index, so the message for `x[i]` stays |
| `contract { energy stays within 1% }` | 2 (orbit, particles) | 4 in orbit, and it catches the 47 times bug | low: `contract` and `before()` exist | none |
| `vec2`, `length`, `dot` | 2 | 3 | low (PLAN 93) | none |
| symplectic by default | 1 (orbit) | 3, and the drift goes | medium | "the compiler picks, shows it, one word overrides" fits. It must say what it picked |
| `~` in a `model` (the sum of log heights) | 2 (bayes, kalman) | 2, and the unknowns get names | low to medium: `model` is a `->` function that gives a log height | a `model` is pure, so it runs on every core and a slope goes through it (the roll needs that) |
| `ask ... given` | 2 (bayes, kalman) | 6 in bayes | medium for a formula or a walk (the packages exist). High for "this is a Kalman filter" | it must say which way it took |
| events `when a hits b` | 1 (particles) | 5, and pairs in order become the easy way | medium: `when` would have a fourth meaning | it is `announce` and `when ... announces` of today, made by `touching` |
| transfer functions `G = 2 / (s^2 + 12 * s + 20)` | 1 (step) | 10 | medium | `12 s` is 12 seconds, so `s` must always have a `*` |
| `without slope` | 1 (jepa), and only with shared weights | 0 here | low: in both slope writers | none |
| `teacher follows student by 0.996` | 1 | 0: it is one line today | new words | `by` again |
| pipeline `trial \| where age > 18 \| by group \| mean(score)` | 0 | 0 | a new sign | `mean(trial.score where age > 18 per group)` already says it, in one reading order |

### What the tables in between cost

`q.b.t.f = ...` inside a layer makes a table that was not declared. Plexi's rule is that memory is declared up front. The way out: its sides are the letters, and the letters are named axes with constant sizes, so the size is known when compiling. The compiler gives it a home in the layer's memory, as a `back_...` blame memory gets one today, and `./plexi layout` shows it. There is no heap, and no size is hidden from `layout`. This is the rule to agree on before anything is built.

### `by` has too many meanings already

Today `by` is used in `784 by 64 float`, `near by place`, `packed by field`, `touching by place` and `bits 4 by 32`. The proposals add `follows ... by 0.99`, `learn ... by adam` and `mean(x by group)`. Keep `by` for the sides of a table only. Use `per` for groups (it reads "mean bp per group") and `with` for methods (`learn ... with adam`, `for tick with rk4`).

## Are (a), (b) and (c) one idea each?

| Claim | Verdict | Why |
|---|---|---|
| (a) index notation with named axes | **yes, and it is bigger than claimed** | The same `sum(... for j)` form is a matrix product (kalman), attention (attention), a variance over the batch (jepa) and a mean per group (ttest). One rule covers 5 of the 8 programs. The named axes are a second, smaller idea (checking, like units) on top of it |
| (b) `where` / `by` | **split it** | `where` is one idea (a mask), and it goes *inside* (a): `for s where s <= t` is the causal mask, `where t >= 50` the part that counts, `where group == "drug"` a subset. Groups (`by`, now `per`) are a reduction into an axis, so they are (a) too. Batches needed no syntax in these 8: a batch is an axis (`batch by token by feature`), and `data.batch_row` fills it |
| (c) `~` and `ask` | **split it** | `~` is sugar for a log height, it is cheap, and it reads like Stan. `ask` is a second idea, the compiler picking the inference (a formula, Kalman, a walk or a roll), and it is costly. "Prediction" in ML was not helped by either: a net predicts by running forward |

So the claim holds as **two** ideas, not three: **reductions with letters and `where`** (a + b), and **a model of bells with `~`** (c). Everything else is one-field sugar.

## Ranked

| Rank | Proposal | Verdict |
|---|---|---|
| 1 | `show` | winner: every program, the lowest cost |
| 2 | reductions `sum/mean/softmax(... for j where ...)`, with index letters | winner: the biggest gain, in 5 of 8 programs and the three hardest fields |
| 3 | `x^2` | winner: 6 of 8, nearly free |
| 4 | slopes through a layer's functions, and layers declared in memory | winner for ML: without it, (2) cannot make a net short |
| 5 | named axes checked | winner: no lines saved, but it is units for tensors, and Plexi's kind of check |
| 6 | matrix literals, and local tables of a fixed size | winner: control and filters, and the local tables are asked for everywhere |
| 7 | `contract ... stays within` | winner: cheap, and it finds real bugs |
| 8 | `vec2`, `length`, `dot` | small winner |
| 9 | `~` in a `model` | small winner: the unknowns get names |
| 10 | `learn ... with adam ... for n steps` | maybe: it saves lines, but adds a statement with three blocks |
| 11 | symplectic by default | maybe: right for long runs, wrong to assume for short ones (see orbit) |
| 12 | `when a hits b` | maybe: it fixes the game trap, but `when` gets a fourth meaning |
| 13 | `ask ... given` | later: first a formula and a walk, Kalman last |
| 14 | transfer functions | later: one field, and `s` clashes with seconds |
| 15 | `without slope` | cheap, keep it for shared weights, but it is not needed today |
| 16 | `follows by` | loser: it is one line today |
| 17 | `by` for groups | loser: it clashes, use `per` |
| 18 | the pipeline `\|` | loser: nothing it says is new |

## The smallest set

**`show`, `^`, reductions with letters and `where` (with named axes checked), slopes through a layer's functions, and matrix literals with local tables of a fixed size.**

These are estimates, counted by hand from the drafts with only these five changes:

| Program | Today | Smallest set | Everything | Field's tool |
|---|---|---|---|---|
| ttest | 54 | ~28 | 18 | 4 |
| step | 71 | ~40 | 16 | 10 |
| attention | 95 | ~36 | 29 | 14 |
| jepa | 104 | ~44 | 32 | 22 |
| kalman | 57 | 44 | 44 | 12 |
| particles | 70 | ~62 | 31 | 40 |
| orbit | 52 | ~46 | 18 | 11 |
| bayes | 31 | ~27 | 17 | 11 |
| **all** | **534** | **~327** | **205** | **124** |

That is about 60 % of the total gain with 5 of 18 proposals, and most of it is in ML, statistics and control. The rest of the gain is spread thin: games and physics each need their own sugar (events, `vec2`, contracts, the symplectic choice), each for one or two programs.

## What to check before building

- In the attention draft, softmax with a `where` leaves the masked places at 0. The way back through it must give them 0 too. Today's `e` and `z` version does that.
- `q.b.t.f = ...` with `b` also a variable name: the draft says that is an error. Check it reads well in the examples that use `i`, `j`, `k` as counters.
- Which of the drafts' sums `./plexi tidy` could write from today's `each` plus `count` plus `total`, so the examples move by a tool, as the slopes did.
