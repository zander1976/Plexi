# Is Plexi one language? A review

Read on 31 Dec 2026, at a45b6e3. What was read: REFERENCE.md in full, NOTATION.md, README.md, PLAN.md (skimmed), and the .plexi files of
examples crates, mpc, lab, assignment, writer, odds, survey, bakery and light, and of packages maths, numbers, linear, ode, calculus, system,
teach, chance, stats, table and space. Nothing was built or run for this. Counts are from `grep` over `examples/` and `packages/`.

Short answer: the core is consistent and good. Memory, `each`, messages, `->`, `into`, dots for places, and "the same bits everywhere" fit
together well. The untidy parts are at the edges: the tick mark `'`, a few words that mean three things (`by`, `for`, `least`, `at`), the
size letter `m`, and packages that each made their own little helpers for the same thing.

While this review was written, Ben said three things. This page works them out:

- Leibniz is the rule: `d place / dt = speed`, `d cost(3) / d damper`, `d mistake / d weights`. `x'` and `x''` stay only as short forms of
  `d x / dt` and `d2 x / dt2`, for time. A slope by a name with `'` is retired. Part 3 sets the three ways of paper side by side, and gives the grammar.
- One rule should tie slopes and units together, so that `10m` can never be read two ways.
- `f(x) = x * x` is welcome for a function of one line.

---

## 1. One sign, two meanings. Two signs, one meaning

### One sign or word that means more than one thing

| Sign or word | Meanings today | A real line |
|---|---|---|
| `'` | (a) how fast a field changes in time, in `each ... for` | `place' = it.speed` (packages/worlds/worlds.plexi:53) |
| | (b) the slope of a function, by its only input | `cost'(3)` (REFERENCE.md:425) |
| | (c) the slope by a named input | `car.next_eth'd(ey, eth, v, d, kappa)` (REFERENCE.md:490) |
| | (d) the slope by one number of many, with an extra last argument | `rates'y(y, t, i, j)` (REFERENCE.md:442) |
| | (e) blame over a whole memory, after a run | `to_first.matters = mistake'to_first.is after think()` (REFERENCE.md:571) |
| | (f) on paper, in our own docs: turned around (transpose) | `linear.lower, with L L' = A` (REFERENCE.md:511) |
| | and it is hard to read: `car.barrier's(...)` looks like "the barrier's" | examples/mpc/plan.plexi:176 |
| | and in one file `s'` is a change in time and `next_s'v` is a slope | examples/mpc/main.plexi:132, plan.plexi:111 |
| `by` | sides of a table | `cells = 20 by 30 cell` |
| | size of a block that shares a point | `weights = 200704 bits 4 by 32`: this reads like a table of 4 by 32 |
| | how memory is packed, and which notes it keeps | `packed by field`, `near by place`, `named by kind`, `touching by position` |
| `for` | how long a step of time is | `each cars as it for 0.01` |
| | the name that an area goes over | `area(speed(t) for t from 0 to 3)` |
| | how big a room is | `room for 100 token`, `inbox for 3000 box` |
| | how many bytes, in a file layout | `in order cut_in_file from bytes at 100 for size as it at i` |
| `/` | divide; part of a unit word; where the point is in bits | `x / 2`, `100 km/h`, `bits 8/2` (and soon: `d x / dt`) |
| `at` | the name of the row in `each` | `each hits as h at i` |
| | a place in bytes | `read ushort from bytes at 20` |
| | in package names: an inverse, an index, a point in time | `chance.bell_at(0.975)` (z for a share), `calculus.change_at(xs, 0.01, i)`, `system.ends_at` |
| `least` | the smaller of two | `numbers.least(a, b)` (packages/numbers/numbers.plexi:15) |
| | the smallest of a group | `stats.least(all)` (packages/stats/stats.plexi:64) |
| | least squares | `linear.least(a, b, 5, 3)` (REFERENCE.md:510) |
| | and `lowest` is a package that finds the lowest place of a function | `lowest.lbfgs(cost, ...)` |
| `most` | a size | `constant most = 9 // up to s^8` (packages/system), `constant most = 100000` (packages/calculus) |
| | the bigger of two, the biggest of a group | `numbers.most(a, b)`, `stats.most(all)` |
| `chance_bell` | a layout: a belief about a number | `first = chance_bell(1200, 50)` (examples/odds) |
| | a function in stats: the chance of a t as big as this | `def chance_bell(float t) -> float` (packages/stats/stats.plexi:227) |
| `beta_height` | two functions with the same name and other inputs | `chance.beta_height(after, share)` and `stats.beta_height(a, b, x, left_over)` |
| `size` | how far from 0 (abs) | `size_of(x)` in ode, linear and system, `a.size()` in complex |
| | how big something is | `constant size`, `seeing.resize`, `for size` |
| `many` | a word of the language | `def mean(many float all)` |
| | a variable | `many = count(people where town == t)` (examples/survey:43), `ode.rk4(def rates, double dt, int many)` |
| `m` on a number | milli when glued, metres after a space | `100m is 0.1`, `30 cm + 2 m` (REFERENCE.md:381-382). See part 3 |
| `s` after a number | seconds, always | but the docs write a transfer function as `1 / (0.2 s + 1)` (examples/mpc/main.plexi comment, car.plexi:19). Written as code, that is 0.2 seconds plus 1, and a number without a unit fits any unit, so it would pass |
| `.` with two numbers | a `mat4` is column first | `m.3.0 is the same one: column first, then row` (REFERENCE.md:284) |
| | a table is row first | `cells.y.x is the one in line y and place x` (REFERENCE.md:1709) |

Most of these are fine in practice. The ones that really hurt are `'`, `m`, `bits 4 by 32`, `least`, `chance_bell`, and `mat4` being the other way round from tables.

### Two or more signs for one thing

| One thing | Written as | Where |
|---|---|---|
| how far from 0 | `numbers.without_sign`, `size_of` (ode, linear, system: 85 calls), `away` and `away_from_0` (examples/light), and by hand: `when off < 0 { off = -off }` | mpc/main.plexi `note()`, lab/policy.plexi `bent()` |
| the smaller, the bigger | `numbers.least/most`, `scene.lower/higher` (light/scene.plexi:134,140), `most_of` in ode and linear (43 calls) | |
| minus x | `0 - x` (84 times) and `-x` (103 times) | `it.lean < 0 - falls` (lab/world.plexi) next to `off = -off` (mpc) |
| e to the x, log, power | `numbers.grown`, `numbers.log`, `numbers.power` (53 calls) and `maths.exp`, `maths.log`, `maths.pow` (12 calls) | lab/policy.plexi: `numbers.grown(0 - total)` |
| sine | `space.sine(turns)` (70 calls) and `maths.sin(radians)` (8), and a wrapper to go between | `def sin_of(float a) -> float { return space.sine(a / 6.2831853) }` (mpc/car.plexi) |
| a dot product | `space.along(a, b)` for vec3, `linear.along(a, b, n)` for doubles, and by hand | light/trace.plexi `times` |
| the same `where`, in one block | `count(people where town == t)` and `people.age where people.town == t` | examples/survey/main.plexi:43-44 |
| text on the page | `page.words`, `page.number`, `page.whole`, `page.next` (239 calls) and `add "row ${r}, mean ${m, 2}" to out` (44) | examples/odds is all page calls; examples/light is all `${ }` |
| read a CSV | `table.open`, `table.column`, `table.number(r, c)` and `table.read("sales.csv", sale, into sales)` | survey uses the first, bakery the second |
| words of a table | `table.kinds`, `table.letters` and `table.word(n)`, `table.spoken` | survey and bakery |
| a table of numbers | flat, by hand: `a.(r * wide + c)` (linear, assignment) and `a = 4 by 3 float`, `a.r.c` | REFERENCE.md:503 and 1708 |
| solve A x = b | `matrix.solve()` in floats and `linear.lu` + `linear.solve` in doubles, both with `determinant()` and `invert()` | REFERENCE.md:521 |
| a size from constants | `felt = 4096000 float // records * looks` although `records * looks float` works now | examples/lab/policy.plexi |
| | `constant most = 100000` and then `room for 100000 float` | packages/calculus |
| a unit | a real unit, `constant fence = 2.6 m` (REFERENCE.md:396), and a comment, `constant fence = 2.4 // meters` | examples/lab/world.plexi. 46 lines in examples and packages say a unit in a comment |
| make a number of another type | `as_int(x)` and `int(x)` | REFERENCE.md:1929. Fine, but pick one for the docs |

---

## 2. Where the parts are written differently for no good reason

| Part | What differs | Proposal |
|---|---|---|
| Names of functions | Some say what comes out (`grown`, `sine`, `mean`), some say a verb (`solve`, `invert`), some are MATLAB (`lu`, `qr`, `svd`, `rk45`), some are ours for the same idea (`without_sign`, `size_of`, `away`). | One small set in the language or in `maths`: `least`, `most`, `without_sign`. Remove the private copies (`size_of`, `most_of`, `lower`, `higher`, `away`). Keep MATLAB names where the world knows them (`lu`, `svd`, `rk45`). |
| Two packages for one job | `numbers` and `maths` (log, exp, power); `matrix` and `linear` | `numbers.log` etc. call `maths`, and say so. `matrix` becomes floats of `linear`, or goes. |
| Angles | `space` is in turns, `maths` in radians | Both are good. Say it in the name: `space.sine_of_turns` is long; better `maths.sin(x)` in radians, and units do the rest: `sin(0.25 turn)` if `turn` becomes a unit word (2 pi rad). |
| How sizes are said | `room for 100 x`, `100 x`, `4 by 3 x`, `bits 8/2`, `bits 4 by 32` | `bits 4 by 32` is the one that clashes with tables. Say `bits 4 in blocks of 32`. |
| How a package is asked | Most keep their answer in their own memory (`linear.answer`, `qp.answer`, `system.answer`), some give it back (`chance.share_between` returns a `chance_range`). | This follows from a rule of the language (a function that changes memory gives nothing back), so it is not random. Keep it, and name the answer the same in every package: `answer`, or `answers` for a row. |
| Begin and clear | `system.begin`, `ode.begin`, `teach.begin`, `qp.from_nothing`, `system.rest_now`, `texts.clear_made`, `clear line` | `begin` everywhere, and `clear` for the language word. |
| Files | the words `load`, `save`, `open`, `read`, `look`, `take`, `keep`, `write`, `draw`, `show`: `load x from`, `pictures.open`, `table.read`, `data.look`, `tensors.take`, `chart.keep`, `pictures.keep`, `table.write`, `teach.draw("loss.svg")`, `page.keep` | Two words for packages, as in the language: `read` (a file into the package) and `write` (to a file). `load` and `save` stay the words of the language for memory. `show` is only for the screen or the terminal. |
| Text | `page.words/number/whole/next/ends_at` and `add "${x, 2}" to out` do the same | `${ }` is the one to teach. `page` keeps columns (`ends_at`), which `${ }` cannot do yet: add `${x, 2, 40}` (ends at letter 40), then `page.number` can go from the docs. |
| choose / when / otherwise | Consistent. `otherwise` always means "and if not": no `when` was true, the file could not be read, nothing was found. | Keep. Add one small thing for maths people: a value that depends on a condition, in one line (see part 4, "conditions"). |
| each / count / repeat / in order | Consistent and each means something different: all at once, a number of times, until, one after another. | Keep. Only the name of the row varies (`it`, `me`, `x`, `d`): fine. |
| load / save | Consistent, always with `otherwise`. | Keep. |
| Stories | `wait 2` is seconds by a comment. | `wait 2 s`, and check the unit. |
| Contracts | `expects`, `promises`, `contract`: one idea at three levels. | Keep. |
| Units | There, but most examples still say units in comments (46 lines). And see part 3. | Move the examples; the compiler already checks. |
| Slopes | Five forms with `'`. | Part 3. |
| on gpu | One phrase in memory, nothing else changes. | Keep exactly as it is. |

---

## 3. Slopes and units: one rule, Leibniz, and `'` only for time

### The rule that ties them together

Three kinds of thing can stand next to a number or a name. Each has its own shape, and no shape can be read as another:

| Shape | Means | Examples |
|---|---|---|
| a big size letter glued to a number | how big | `100k`, `3M`, `2G` |
| a small size letter glued to a number | how small, never a unit | `4.7u`, `100n`, `10p` |
| a word after a space | a unit | `10 m`, `5 ms`, `100 km/h`, `9.81 m/s2` |
| `d`, a space, a name | a change of that name | `d place / dt`, `d cost(3) / d damper` |

So a space means "a new word", and gluing means "part of this number". `km/h` has no spaces, so it is one unit word. `d place / dt` has spaces around `/`, so it is maths, as the units already say today ("With spaces, `/` and `*` are ordinary maths again", REFERENCE.md:400).

### Units: the trouble with `10m`

Today `10m` is 0.01 and `10 m` is ten metres. One space decides. And a number without a unit fits any unit, so this passes without a word:

    layout cart { float place m }
    ...
    place = place + 10m              // meant: ten metres. It adds 0.01

The same trap is well known from SPICE, where `1M` is milli and `1MEG` is mega. The size letters that are also units are exactly `m` (metre) and `T` (tesla). The others (`f p n u c k M G`) are no unit on their own.

What could be done:

| Option | Reads like an engineer writes | Checker can enforce | Cost |
|---|---|---|---|
| A. Warn when a glued size meets something with units: "10m is 0.01 with no unit. Did you mean 10 m?" | yes | only where the other side has a unit. `x = 10m` into a new variable is not caught | small, in units.py and units.plexi |
| B. A joiner: `10k_m`, `10m_s` | no. Nobody writes that | yes | small, but every engineer has to learn it |
| C. Full words: `10 metre`, `10 milli` | no, too long | yes | small |
| D. `m` and `T` may not be glued. `10m` is an error: "10m: 0.01, or 10 m (metres)? Write 0.01 or 10e-3, or 10 m". Every other size letter stays glued. And A as well: a glued size next to a unit is a warning | yes: `4.7u`, `100k`, `100n` stay, and `10 m` is what SI writes anyway (SI asks for a space between number and unit) | yes, always, at the letter | small: the lexer step in units.py and units.plexi, and one line of REFERENCE (`quick = 5m s` becomes `5 ms`) |

**Recommended: D.** It keeps the way engineers write, removes the only two letters that can be read two ways, and costs a few lines in both compilers. It does not need the joiner `_` that nobody writes. A goes with it, because a small size next to a unit (`place + 4.7u` with `place` in m) is nearly always a missing unit.

The bigger hole stays open on purpose: a plain number without a unit fits any unit (`place + 0.5`). That is what lets units come in a little at a time. Once the examples have moved, `./plexi check --units` could ask for a unit on every number that meets a unit, as a choice.

### Slopes: which of the three ways of paper

Paper has three ways. Newton's dot (ẋ) is for time. Lagrange's prime (f′(x)) is for a function of one input. Leibniz's d over d (dx/dt, ∂f/∂y) works for both, and says what it goes by.

| Use today | Prime, as today | Newton's dot | Leibniz | **Chosen: Leibniz, and `x'` only for time** |
|---|---|---|---|---|
| change in time, in `each ... for` | `place' = speed` | `ẋ`: cannot be typed well, see below | `d place / dt = speed` | `d place / dt = speed`, or short: `place' = speed` |
| second change in time | `place''` (not allowed there today) | `ẍ` | `d2 place / dt2` | `d2 place / dt2`, or short: `place''`. Not allowed in `each ... for`, see below |
| slope of a function of one input | `cost'(3)` | none | `d cost(3) / d damper` | `d cost(3) / d damper` |
| second slope | `cost''(3)` | none | `d2 cost(3) / d damper2` | the same |
| by a named input | `comfort'damper(spring, damper)` | none | `d comfort(spring, damper) / d damper` | the same |
| by one of many | `rates'y(y, t, i, j)` | none | `d rates(y, t, i) / d y.j` | the same |
| vec3: the way up (gradient) | `height'(place)` | none | `d height(place) / d place` | the same |
| blame over a memory | `mistake'w.is after think()` | none | `d mistake / d w.is after think()` | the same |
| what `'` means | five things | | nothing | one thing: d x / dt |

**Newton's dot cannot be typed well.** `x.` is already a place (`cars.0.s`, `sky.z`), so a dot behind a name would mean "a part of it" everywhere but here. `ẋ` is one letter in Unicode only for a few letters, a dot put over any letter (U+0307) cannot be typed on most keyboards and cannot be seen in many fonts, and names in Plexi are words: nobody puts a dot over `place`. In plain text engineers write ẋ as `x'`, and that is what the short form keeps.

**Why this choice.** `'` gets exactly one meaning, the one engineers already type for ẋ, and only where time goes by. Every slope by a name says by what, in the form of the book, and `car.barrier's(...)` (examples/mpc/plan.plexi:176), which reads as "the barrier's", goes. The price: one thing, a change in time, has two spellings. That is the one place where a short form earns it: 27 lines like `lean' = it.going` in a row (packages/worlds/worlds.plexi:51-55) stay short. The docs show `d place / dt` first and say that `place'` is the same.

Hamilton, as it stands in the book (examples/orbits/motion.plexi):

    d q / dt = d energy(it.q, it.p) / d p                  // dq/dt = ∂H/∂p
    d p / dt = 0 - d energy(it.q, it.p) / d q              // dp/dt = -∂H/∂q
    q' = d energy(it.q, it.p) / d p                         // the same first line, short

Newton's method gets two lines longer, and says what it means:

    slope = d wobble(best) / d damper
    bend = d2 wobble(best) / d damper2
    best = best - slope / bend                              // was: best - wobble'(best) / wobble''(best)

### The grammar, for both compilers

In words that both parsers can follow. `NAME` is a name, maybe with dots (`car.next_ey`, `to_first.is`, `y.j`). `CALL` is `NAME ( ... )`.

    slope       = "d"  TOP "/" BOTTOM                 one value, like a call
                | "d2" TOP "/" BOTTOM2
                | "d" TOP "/" "d" NAME "at" ARGS      the same as d NAME(ARGS) / d NAME, see below
    TOP         = CALL | NAME
    BOTTOM      = "dt" | "d" "t" | "d" NAME | "d" LETTER glued: "dx"
    BOTTOM2     = "dt2" | "d" NAME "2" glued: "d damper2"
    blame       = "d" NAME "/" "d" NAME "after" CALL
    change      = "d" NAME "/" "dt" "=" expression     a line, only inside each ... for
                | "d2" NAME "/" "dt2" "=" ...         refused there, with the fix
                | NAME "'" "=" expression             short for the first
                | NAME "''" "=" ...                   short for the second: refused the same way
    short       = NAME "'"  inside an expression of each ... for: that d NAME / dt, as `spot' = vec3(1, place', 0)` today

How `d x / dt` is told from a division:

1. `d`, then a name with no sign between them (`d place`, `d cost(`, `d mistake`, `d car.next_ey(`), begins a slope. Today a name followed straight by a name is never good Plexi, and units only follow numbers, so no program that works now changes its meaning. This is decided by the next word alone: no looking far ahead.
2. `d` alone stays an ordinary name. There are 749 of those (the steering `d` in examples/mpc, a dot `d` in examples/light). `d2` alone too (packages/pictures). Only `d2` followed by a name is a second slope.
3. Once the top has said "slope", the `/` and what follows are the bottom, never a division. So `dt` there is never the variable `dt` (which `update(float dt)` has), and `dx` is never the loop counter `dx` of a convolution. Glued is allowed only for one letter (`dt`, `dx`). A longer name has a space: `d weights`, not `dweights`.
4. A second slope has `d2` on top and a `2` glued behind the name at the bottom, as units write powers (`m/s2`).
5. The whole slope is one value, as tight as a call: `a * d f(x) / d x * b` is `a * (df/dx) * b`. Put brackets in when it reads better. `./plexi check` can show them.
6. The top is a name or a call. `d (x * x) / d x` is not allowed: make it a function. It may come later.

**`at`.** `d cost / d damper at 3` reads as paper reads "at damper = 3", and the grammar allows it: after a complete bottom, `at` cannot mean anything else. With more inputs it is `at (spring, 3)`, in the order of the function. It means exactly `d cost(3) / d damper`. I would teach the call form, because it does not change for many inputs or for `d y.j`, and `at` already names the row of an `each` in 1,467 places. But both are cheap, since the step of words turns one into the other.

### What `t` is

- **Inside `each ... for step`:** `dt` is the time of that step, the number after `for`. The time has no name, as today, and there is no variable `t` to read. `x'` is the same as `d x / dt`. Both are only allowed here, and the compiler says so elsewhere: "a change in time is only inside each ... for. For a slope of a function write d f(x) / d x".
- **A function slope:** `d place(3) / dt` is the slope of `place` by its input called `t` (REFERENCE.md:459 has `place'(3)` for this). If `place` has no input `t`, that is an error that names its inputs. It is a slope by a name, so `place'(3)` is retired like the others, even if the input is called t.
- **Second change in time inside `each ... for`** (`d2 place / dt2`, `place''`): refused, with the fix: "write `d place / dt = speed` and `d speed / dt = ...`". Plexi has no memory without a name, and a second order needs a speed somewhere. Outside, `d2 place(3) / dt2` of a function is fine.

### Units on both forms

The unit of `d x / d y` is the unit of x over the unit of y, and it is said as a unit word says it. This makes the old "Not yet: units on `x'` in `each ... for`" (REFERENCE.md:408) easy:

| Line | x is | Unit |
|---|---|---|
| `d place / dt = it.speed` or `place' = it.speed` | m | m/s, so `it.speed` must be m/s |
| `d2 place / dt2`, `place''` | m | m/s2 |
| `d cost(3) / d damper` | cost in J, damper in N*s/m | J/(N*s/m), as `*` and `/` make it today |
| `d mistake / d w.is after think()` | no units | none |

- The step can say its unit: `each cars as it for 0.01 s`. If it does, it must be time. If it does not, the step is taken as seconds, and nothing is checked that was not checked before.
- Both short and long form go through the same check, because the short form becomes the long one first.

### Is there a reason to use `'` for anything else?

None that I found. Transpose (A′) is MATLAB's, but Plexi has no value that is a whole matrix. "Another x" (x′ as a new name) would give `'` a second meaning again. So `'` means d/dt, and nothing else.

### Moving over

1. **Both compilers accept the new form.** A step before anything else, as `areas.py` / `selfhost/areas.plexi` and `in_files.py` do: words in, words out. It writes the Leibniz forms as the old words, so `slopes.py`, `rates.py`, `blames.py`, `pulls.py` and their `selfhost/` twins change nothing at first. That matters, because some of them look at `'` as a word (selfhost/blames.plexi:3140 looks for `= NAME ' NAME`, selfhost/pulls.plexi:623 and 905). The step has to find where a call's `( )` ends, to move its arguments behind the name. `python/names.py` (the editor) needs it too.
2. **A tool rewrites the old form.** `./plexi tidy slopes FILE` (or `./plexi check --fix`) writes `cost'damper(...)` as `d cost(...) / d damper`, and `mistake'w after think()` as `d mistake / d w after think()`, from the words alone. Only `cost'(x)` needs the name of the one input, so it asks the checker. Changes in time (`place' =`) are left as they are: they are good.
3. **The examples, packages and docs move.** About 46 .plexi files in examples, packages and selfhost have a `'` behind a name (a rough grep, with comments in it). In examples and packages that is about 47 slopes by a named input, 27 changes in time that may stay, and the `cost'(x)` and `after` forms. Then REFERENCE.md ("How fast it changes", "The slope of a function", "What it adds up to", "How much each weight matters") and TUTORIAL.md, which `test_tutorial.py` checks.
4. **Same bits.** After step 1 the words are the same as before, so what runs is the same. `./plexi test both`, the tapes and `./plexi test game` show it.
5. **Then the old slope by a name is refused**, in both compilers, with a message that says the new form: "`cost'damper(...)` is now `d cost(...) / d damper`". `x'` and `x''` in `each ... for` stay. Inside, the step keeps a word for slopes that nobody can write, so `'` means only d/dt at the level of what people write.

Cost: the step in 1 is a few hundred lines in each compiler. The rest is mechanical. Units on `d x / dt` come in the same change, in units.py and units.plexi.

### `f(x) = x * x`

| Today | New |
|---|---|
| `def cost(float damper) -> float { return damper * damper + 1 / damper }` | `def cost(float damper) -> float = damper * damper + 1 / damper` |

- Keep `def`: every function is found the same way, in the file and in the editor. Keep the types of the inputs: they carry units (`float force N`).
- With `-> float` it is a rewrite of words (to `{ return ... }`), so it is cheap in both compilers. Without `-> float`, the result type has to be worked out by the checker in both compilers: more work. Do it with `->` first.
- A function of one line never changes memory, so `=` means "is", and it can only be a `->` function.

---

## 4. Each core idea: on paper, in Plexi today, and a proposal

Dots stay for places. Nothing here uses `[i]`.

| Idea | On paper | Plexi today | Proposal |
|---|---|---|---|
| change in time | dx/dt = v, ẋ = v | `place' = it.speed` in `each ... for 0.01` | `d place / dt = it.speed` (or short, `place' = it.speed`), `for 0.01 s` |
| slope, partial | ∂f/∂y | `f'y(x, y)` | `d f(x, y) / d y` |
| gradient | ∇f, ∂L/∂W | `height'(place)`, `mistake'w.is after think()` | `d height(place) / d place`, `d mistake / d w.is after think()` |
| second slope | d²f/dx² | `f''(x)` | `d2 f(x) / d x2` |
| function | f(x) = x² | `def f(float x) -> float { return x * x }` | `def f(float x) -> float = x * x` |
| power | x², xⁿ | `x * x`, `maths.pow(x, y)`, `numbers.power` | maybe `x^2` later, for a whole constant power (becomes `x * x`). Units already write `m2`, so `^` is not needed there |
| sum | Σₖ aᵢₖ bₖⱼ | `total = 0.0`, `count k below n { total = total + a.i.k * b.k.j }` | `sum(a.i.k * b.k.j for k below n)`, in the shape `area` already has. Same order of adding as the loop, so the same bits. NOTATION's `sum over k of` would be a second shape: better the one that is there |
| product | Πₖ | a loop | `product(... for k below n)` |
| integral | ∫₀³ v(t) dt | `area(speed(t) for t from 0 to 3)` | keep. It is already paper-like, and the same shape as the sum above |
| vector, matrix | vᵢ, Aᵢⱼ, A x | `a.r.c`, `4 by 3 float`, `matrix.times(a, 3, b, 4, i)`, flat `a.(r * wide + c)` in packages | keep dots. Move `linear` and `matrix` to `by` tables. Make `mat4` and tables agree which number comes first, or say it loudly: a `mat4` is a table of columns. For A x: the `sum(...)` above is enough inside `each`. `through` (NOTATION) can wait until named sides exist |
| distribution | x ~ N(0, 1), pdf, cdf, quantile | `numbers.bell(who, t)`, `stats.bell_luck`, `stats.bell_height(x, mean, spread)`, `stats.bell_below`, `chance.bell_at(p)`, `chance_bell` layout, `chance.beta_height(b, x)` | one layout for each kind (`bell`, `beta`, `even`, `tries`, `times`) and the same four words for all: `.height(x)`, `.below(x)`, `.at(p)`, `.luck(who, k)`. So `bell(0, 1).below(1.96)` and `x = bell(0, 1).luck(who, k)`. The dot before a function already allows it. Only packages change. Keep seeded luck: `x ~ N(0,1)` alone hides the seed, and the seed is what makes runs the same |
| transfer function | G(s) = 1 / (0.2 s + 1) | `system.over(1)`, `system.under(0.2)`, `system.under(1)` | not `1 / (0.2 s + 1)` as code: `s` is seconds, and it would pass as a number. Options: a text that the package reads, `system.from("1 / (0.2 s + 1)")` (reads like paper, checked when it runs); or rows: `system.of(over(1), under(0.2, 1))`. The text is closest to paper, and costs nothing in the compilers. Also a package is one thing: two transfer functions need two copies of a package (PLAN) |
| state space | ẋ = A x + B u | by hand in `each ... for` | `each state as x at i for dt { d x / dt = sum(a.i.k * state.k for k below n) + b.i * u }`. An `each ... for` may already read the other rows (REFERENCE.md:362). It needs only `sum(... for ...)` |
| condition | f(x) = x if x > 0, else 0 | `out = 0.0`, `when x > 0 { out = x }`, `return out` (light's `away`, policy's `bent`) | a value in one line: `y = x when x > 0 otherwise 0`, with the two words that `choose` already uses. And `least`, `most`, `without_sign` for the usual cases |
| Bayes | posterior ∝ likelihood × prior | `chance.beta_after(chance_beta(1, 1), 7, 3)`, `chance.grid_times(likely, seen)` | fine as it is. With one layout a kind: `beta(1, 1).after(7, 3)` |

---

## 5. Changes, ranked

Help: how much it makes programs clearer or catches mistakes. Cost: in both compilers together.

| # | Change | Help | Cost | What old form keeps working |
|---|---|---|---|---|
| 1 | `m` and `T` may not be glued to a number. A small glued size next to a unit is a warning | high: a silent wrong answer goes | very small (units.py, units.plexi) | none for `10m`: it becomes an error with the fix. `4.7u`, `100k` stay |
| 2 | Leibniz for every slope (`d f(x) / d y`, `d mistake / d w after think()`); `x'` kept only for `d x / dt` | high: `'` gets one meaning, slopes take the shape of the book, units on changes in time become easy | medium: one new step of words in each compiler, a rewrite tool, about 46 files | `x'` and `x''` in `each ... for` stay. A slope by a name with `'` works until the examples have moved, then it is refused with the new form in the message |
| 3 | one set of `least`, `most`, `without_sign` (and `numbers` calls `maths`) | medium: 150+ calls to private copies go | small: packages only | the package functions can stay and call the one set |
| 4 | one layout a distribution, with `height`, `below`, `at`, `luck`; rename `stats.chance_bell` | medium for statistics people | small: packages only | old names can stay one release |
| 5 | `sum(... for k below n)` and `product(...)` | high for maths and nets | small to medium: like `area`, a step of words (areas.py, areas.plexi). The way back must follow it: it is an adding `count`, which it knows | loops stay |
| 6 | `def f(float x) -> float = ...` | medium | small: words in, words out | `{ return ... }` stays |
| 7 | `y = x when x > 0 otherwise 0` | medium | small to medium (parser, both; the way back already knows `when`) | `choose` stays |
| 8 | `bits 4 in blocks of 32` instead of `bits 4 by 32` | small, but it clears `by` | very small | the old form can be read for a while |
| 9 | the examples say units (`2.4 m`, `wait 2 s`, `for 0.01 s`) instead of in comments | medium: the checker starts to work for them | work in examples only | nothing to keep |
| 10 | `${x, 2, 40}` for columns, then `page.number/words` leave the docs | medium | small | `page` stays |
| 11 | packages read with `read` and write with `write`; all begin with `begin` | small | small, packages only | old names as calls to the new |
| 12 | `linear`/`matrix` with `by` tables; one of them | medium for MATLAB people | medium: needs the way back through `by` tables (PLAN 21m) first | flat `a.(r * wide + c)` always works |
| 13 | `system.from("1 / (0.2 s + 1)")` | medium for control people | small, package only | `over` and `under` stay |

Do 1 first: it is tiny and it stops a silent wrong answer. Then 2, with 6 in the same step of words. Then 5 and 7.

---

## 6. What is already consistent and good, and must not change

- **A name is a value, and there are no pointers.** `into` says who may change what, and the compiler makes a version for each memory.
- **Dots for places, all the way:** `cars.0.s`, `cells.y.x`, `edges.(k + 1)`, `physics.touches`. One rule reads a field, a row and a file. "A place is a question, not an address" (NOTATION) is the idea to keep.
- **`->` means "changes nothing".** It is why `each`, `where`, slopes and the GPU are safe. PLAN already says no to breaking it for bit readers: keep saying no.
- **`each`: everyone sees the others as they were.** No locks, the same bits on one core, all cores and the GPU.
- **`on gpu`, `packed by field`, `named by`, `near by`: where, never what.** Changing them cannot change the answer.
- **`otherwise` means one thing**: "and if that did not happen", in `choose`, `load`, `find` and `take last`.
- **`count i below n` and `count i from 1 to n`**: both say exactly which numbers, and both end.
- **Slopes by the compiler, not by hand**, and the way back as ordinary Plexi that `./plexi layout` shows. Only the spelling changes in part 3, and `x'` for a change in time stays.
- **`area(... for t from 0 to 3)`**: already paper-shaped. The sum should copy it.
- **Seeded luck**: `chance.stream(seed, i)` and `luck(who, k)`. Every row has its own luck, and runs are the same. Any `~` notation must keep the seed.
- **Units cost nothing when the program runs**, and code without units says nothing. Only the two letters in part 3 change.
- **`load` and `save` always want `otherwise`**, in both compilers.
- **Functions, files and layouts given by name** (`def energy`, `file world`, `layout thing`) become copies before anything else: nothing is decided while it runs.
- **Both compilers say the same words**, and every new form here is planned as a step of words that both can do.
