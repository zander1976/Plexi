# What the examples taught the language

Every example is a test of the language, not only of the code. When Plexi code comes out ugly, the language is what should change. This page keeps what each piece of work found, so it is not lost in a report. Add to it with every new example.

## What works, and must stay

| Seen in | What it showed |
|---|---|
| examples/causal | Pearl needed no new syntax: `count(town where young and pill and well)` over `count(town where young and pill)` is P(well given pill, young), and the do of a made-up world is one more bool per row with the same `luck(who, 2)`. Awkward: a file cannot call a printing helper of another file (it changes that file), so `said` and `heading` are copied into three files; a field and a variable of the same name (`young`) inside a `where` is refused, so the shares are `young_share`; and the graph itself lives only in comments (PLAN 66) |
| examples/fireworks | `place' = speed` and `speed' = gravity - drag` inside `each ... for main.step` is the physics as a book writes it, and the compiler runs it on the GPU, stepped by Runge-Kutta, 100,000 stars at 1.2 ms a frame |
| packages/bayes | No new syntax was needed: layouts, overloading by type and the dot made `beta(1, 1).after(7, 3)` read well, and a beta cannot go where a normal is wanted |
| packages/teach | One word picks the optimizer (`teach.learn_by(teach.muon)`): the best choice is the easiest one |
| packages/learn | Forests, boosting, HMMs and t-SNE needed no compiler change at all: trees live in tables, a node is a row, grown level by level with `each` |
| examples/control | A model from the physics by the compiler's slopes (`model.rate'at(top, 0.0, i, j)`): nobody linearises by hand, and A is the cart the game really runs |
| packages/state | A table of doubles with dots (`state.a.i.j`, `12 by 12 double`) reads like the book, and lqr and kalman are one solver for a table and its mirror: the same P to the last bit |
| examples/mend | The slope by one weight went through 99 steps of a Kalman filter with a net inside each, in an `each` of a row per run and weight, the first time: `d track.follow(w, run, ..., j) / d w`. A filter along a whole run as one `->` function made 200 runs at once one line |
| everything | The same bits on one core, all cores, the GPU, WebAssembly and our own compiler made every comparison fair (optimizers, detectors, samplers) |
| packages/fit, curves | A function given to a function, and the compiler's `d model(x, i, j) / d x` of it, made Gauss-Newton a page: nobody writes a Jacobian, and Rosenbrock, Michaelis-Menten, a decay and a sine all just work |
| packages/stats, fit, state | A layout given back from a function made whole answers one line: `stats.welch(a, b)` is R's t.test (t, df, p, the interval), `fit.line(x, y)` R's summary(lm), `state.step_info()` MATLAB's stepinfo. The review programs lost 8, 4 and 10 lines of formulas by hand. Awkward: a function that gives something back may not have a variable with the name of its package's memory (`start`, `over`, `wanted`), so the locals get odd names |

| packages/fit, curves | A function given to a function, and the compiler's `model'x(x, i, j)` of it, made Gauss-Newton a page: nobody writes a Jacobian, and Rosenbrock, Michaelis-Menten, a decay and a sine all just work |
| examples/gp | A kernel given to `gp.learn` and `d kernel(found, xs.a, xs.b) / d h.k` in an `each` made the slopes of the evidence for any kernel, also a sum of a bell and a line: nobody writes dK/dθ |
| packages/fit, beliefs | A prior is one more row, so weights, ridge and Bayes needed nothing new: the same Givens triangle, and the same QR for curves |
| examples/circuits | `i' = (battery - it.r * it.i - it.v) / coil` and `v' = it.i / small_cap` in one `each ... for` is Kirchhoff, and the units check it: V over ohm*s is A/s. Four RLCs are four rows, and Heaviside's expansion theorem agrees with the stepped ODE to 5 uV in floats and 6 nV in doubles |

| examples/particles | The EKF's Jacobian is `d plan.far(b.x, b.y, b.heading, k) / d heading`: the slope of a ray cast through 14 walls and a `when`, with nobody writing it. 10,000 particles, a fixed-order prefix sum (100 blocks as an `each`, then each row adds its own block) and systematic resampling as a binary search per row are five `each` lines, all on the GPU |

| packages/rotations | A quaternion is a plain layout of four floats with functions, and `q.times(p).rotate(v)` reads like the book; the whole package compiled the first time, with no compiler change |

| examples/shannon | Huffman's tree is a table of rows with the numbers of two other rows, and a letter's code is a walk `up`: no pointers needed. Each block of 4 bits through a noisy line is a row of an `each` with its own luck, so Hamming (7,4) gives the same counts on one core and all |

| packages/state, smoother | A table of 1001 by 12 by 12 doubles made P at every tick `state.kept_p.t.i.j`, and the RTS smoother and EM (Shumway and Stoffer) ran right the first time: the likelihood rises every round, with nothing new in the language |
| examples/brake | The model adds up its own integral over `calculus.nodes`, and the slopes go straight through the sum: physics as an integral, fitted, with no derivative by hand and no special case for no air |
| examples/lagrange | `d slope(z, i) / d z.j` of `slope = d box_l(z) / d z.i` is the compiler's slope of its own slope: the KKT matrix of Newton on (x, lambda), also of a 32-link chain, and nobody writes it. Worked the first time |

| examples/arm | M, Coriolis and gravity from two energies by Lagrange: `d kinetic(q0, q1, e0, e1, load) / d w0` is M, `d2 kinetic / d q1 d w0` the turning pushes; the DH Jacobian is `d kinematics.frame(arm, q, n, r) / d q.j`, equal to the book's to 1e-15 |

| examples/orbits | `H(q, p)` written once as `def planets(many double q, many double p)`, and `d energy(tq, tp) / d p.i` gives Hamilton's equations for RK4, leapfrog and Yoshida alike: one function given to three steps, no force written by hand |

| examples/fluid | Lattice Boltzmann needed nothing new: "everyone sees the others as they were before" is exactly the streaming step, so one `each` over `high by wide cell` with `cells.(y - 1).(x + 1).nw` is move and meet, with no second copy of the grid |
| packages/nets | An optimiser is one `each` in a function that gets the layout and the memory: `nets.adam(weight, into w1, t, rate)` works for any layout with `is`, `matters`, `m` and `v`, on all cores and the GPU with the same bits, and the slope goes through `nets.bce(z, y)` by itself. The review net went from 97 lines to 75 with the same numbers |

## What was awkward

| Seen in | Lesson | What it points to |
|---|---|---|
| packages/matrix, nets | `matrix.times(a, 3, b, 4, i)`: the shapes are passed by hand | tables that know their shape, with named sides (docs/NOTATION.md) |
| the slopes | `'` means five things: change in time, slope by the only input, by a named input, by one of many, and blame | Leibniz: `d place / dt`, `d cost / d w`; `x'` only for time (docs/REVIEW.md) |
| units | `10m` is 0.01, and a number without a unit fits any unit, so `place + 10m` meant as metres passes silently | `m` and `T` may not be glued to a number (docs/REVIEW.md) |
| packages/gates | `w.matters = d mistake / d w.is after think()` through `count l ... { each says ... reads layer l - 1 }` went first to last, so every layer but the last got 0, silently; only a check against moving one weight found it | done in both compilers: a `count` with an `each` inside goes from its last step to its first on the way back. Every way back needs a test against moving the weight, with more than one layer |
| packages/survey | every call repeats `person, people`; `as_double(...)` everywhere | a way to say "about these people" once; numbers that mix sensibly |
| packages/survey | a `text` parameter cannot be read letter by letter | text views (PLAN 30b) |
| several | `${ }` only works in `add ... to`, and `./plexi check` says a variable used only inside `${ }` is never looked at | text made of values anywhere; the checker fixed. The checker part is fixed: `./plexi check` is quiet about `${r}`, `${total}` and `${mean, 2}` in a loop (looked again 1 Jan) |
| examples/optimizers | the layout `cell` clashed with table's `cell`: layouts are global | layouts that belong to their package |
| examples/remember | a folder called `time` broke the C build (`time.h`) | names of generated files that cannot shadow the system's. Fixed: the folder of the C we write is `-iquote`, so `time.h` and `stdio.h` of a program are only found by `#include "..."` (python/play.py, read.py; `test_cli`). Our own compiler calls its C `made.c` already |
| packages/layers | `maths.tanh` got a slope of 0 (`float_abs` works on bits); parts of the way back run on one core (reads across a border, pooling, steps in time) | complete and parallel slopes |
| packages/bayes | `draw` is taken by games, so a sample is `sample`; a name cannot be used with and without a group | fewer reserved words; overloading on groups |
| examples/mend | The way back (`d mistake / d w after think()`) cannot go through time: a `count` is turned back one turn at a time in the order it ran, a variable in a loop may only add up, and an `each` cannot read the step before it. So learning is forward, one run for every weight: 58 weights cost 58 runs a slope, 170 cost 170 (0.1 s against 3 s to learn) | reverse slopes through a recursion: keep each step, go back from the last |
| examples/mend | A `->` function gives back one float, so the filter cannot be a `step` that gives back its state: all 99 steps are one function, with `what` to pick what it says, and the place at every step for the chart works the run out again from the start (T² steps) | a function that gives back a layout, with slopes through it |
| examples/mend | A function that looks at the clock cannot say anything back, so `score` leaves its answer in memory and every call is two lines (`score(...)` then `x = scored`) | a function that may give back a value and still be impure, marked as such |
| examples/mend | A row of an `each` may only change itself, so the runs, 100 steps each, are made on one core: the row of a run cannot fill its steps in `truth.run.t` | rows that own a slice of another memory (`truth.run`) |
| examples/mend | `constant varied = false` is not allowed: a constant is a number or a vec | bool constants |
| ./plexi play | the live host saves all 40 MB every second, and the picture freezes about 6 frames each time | save only what changed |
| where it runs (29) | an `each` with `where` is counted with all its rows, so the compiler sent the lab to the GPU and it was 25% slower | the cost of an `each` from the rows that really run |
| packages/video | a `part(...)` cannot be passed to a function that returns nothing; main cannot load into a package's memory | text and files as values |
| examples/fireworks (the dog shell) | a constant cannot be text ("a constant must be a plain number, or a vec3 or vec4"), so a name to change sits in a call; a star cannot be dark, so an eye is dim blue | text constants; a colour of no light. A constant can be `true` or `false` now (`constant varied = false`), in both compilers; text still cannot |
| examples/gpt | code bent around the compiler: `squared(x)` for `x * x`, `count s below places` plus `when s <= t` for `count s from 0 to t`, an extra `by heads by head_size` so `c / head_size` is not needed, softmax shifted and capped at ±40 by hand so the loss is not NaN | slopes of any expression; counts up to a variable; a safe softmax the language knows |
| packages/state | a model is `put_a(i, j, v)` number by number, because only the package may change its memory; engineers write `A = [0 1; 0 0]` | tables as values with a size (docs/NOTATION.md) |
| packages/state | a table does not know it is n by n: fixed `12 by 12`, and every helper takes the width (`dot(a, 12, t1, 24, ...)`) | tables that know their shape |
| packages/state | a package holds one model, so `to_discrete` replaces the continuous one, as MATLAB would give a new `sysd` | a package's memory as a value, or two copies of a package |
| packages/state | the memory names x, u, y, a, b, c, d, q, r are the package's names inside too, so the QR of the eigenvalues says `pp`, `qq`, `xx`; no `break` either, so hqr is `repeat until is_found` | names that belong to a file's memory only after a dot; a way out of a loop |
| examples/control | a slope by a double through `maths.sin` is refused: the float version keeps the slope. The model is floats | slopes for each version of a function |
| examples/control | `model.rate'at(top, 0.0, i, j)` and `d rate(top, 0.0, i) / d wanted`: five numbers a call. In Leibniz it reads `A = d rate / d at` and `B = d rate / d wanted`, at `top`, all of it at once | the move to `d y / d x` (docs/REVIEW.md), and a Jacobian as one value |

| examples/control | `model.rate'at(top, 0.0, i, j)` and `rate'wanted(top, 0.0, i)`: five numbers a call. In Leibniz it reads `A = d rate / d at` and `B = d rate / d wanted`, at `top`, all of it at once | the move to `d y / d x` (docs/REVIEW.md), and a Jacobian as one value |
| examples/circuits | No henry, siemens or ohm sign (`10 mohm*s` is 10 mH, `10 mH` is an error); the law is `C dv/dt = i` but only `v' = i / C` can be written; a function that does an LU cannot give back H(jw), so it is left in `answered.0`; complex numbers are floats only, so a `phasor` layout of doubles with `times_of`, `over_of` by hand; no dB; `ode` has no units | H, S, Wb and Ω; a law with its factor on the left; complex doubles with + - * /; docs/PLAN 65 |
| our own compiler | broken C for `part(names, taken.c.name.from, ...)` inside `add`; a memory named `bit` refused | the two compilers must agree |
| our own compiler | broken C for `part(names, taken.c.name.from, ...)` inside `add`; a memory named `bit` refused | the two compilers must agree. Looked again 1 Jan: a memory `bit`, and `add part(names, taken.c.name.from, taken.c.name.long), "!" to words` in a `count`, build and give the same in both. If it comes back, keep the program that did it |
| examples/pole | `./plexi run` of a game said nothing at all, because run only does `start()` | fixed: it says that it is a game and to `./plexi play` it (or release). R starts the carts again, and the screen says what the green boxes are |
| games, tests | a function that reads the clock cannot give back a value (`-> float`), so it is `score(...)` and then `x = scored`, two lines | not changed, on purpose, see below |
| examples/causal, examples/arm, examples/bootstrap | Three things the tools got wrong on new code: our own compiler took `town = 1000 patient` as many rows but not `town = people patient` (a constant), so it refused `count(town where well)` that Python took; the editor lost the names in a one-line body `-> double = frame(arm, q)`; and `resample.jackknife` was never called, so the editor could not read it. The last one also taught something: the jackknife of a median says 0.47 where the bootstrap says 5.38 (Efron 1982) | fixed in selfhost/picks.plexi and python/names.py; every function of a package is called by an example |
| examples/hopfield, examples/shannon, examples/attitude | Three new examples printed a number on top of its words (`picture-1.76`, `alike1.000000`, `for127`): `page.number(x, digits, column)` says where the number ends, and nothing says when it runs into what is already there. Each test caught it only because it read the line | the page should refuse, or move on by one space, when a number would touch the words before it. Seen again in examples/gp (11 times), koopman (3), anneal (1): it is the most common slip of all |
| examples/anneal | Inside an `each`, a field of a row cannot say which row: `order.c.start_at` and `time_of.c.exam` are refused, so the tour and the timetable first copy them to names and then index with those. Two lines where one was meant | let a field of the row be the index, as a name already can |
| python/tests/test_rotations.py | Plexi has no `1e-5` or `6.674e-11`: `1.5e-05` is refused as "a letter on a number is its size". Sizes are `10u`, `4.7k`, but only f p n u k M G, so 1e-20 or 6.674e-11 cannot be written at all, and every Python, C, R and MATLAB user writes e. Our own docs say "to 1e-10" | done in both compilers: `e` is the power of ten, as in Python (`1e-5`, `2.5e3`, `6.674e-11` are floats, exactly as if written out), and `1e3k`, `1e` and `1e+` are refused in the same words |

## Why a function with `->` cannot read the clock

The rule is in `go_outside` (python/compiler/checker.py) and in selfhost/compile.plexi: a function with `->` may not call anything `outside`, and the clock
(`page.microseconds()`) is outside. That is not an accident. A function with `->` is a value of what it is given and what is in memory, nothing else, and much
rests on that: it may be called in a `where`, in an `each` on every core and on the GPU, in any order and as often as the compiler likes; `./plexi prove`
runs it on numbers it picks; slopes (`d f(x) / d x`) are taken through it; and any file may call it, also while files run `together`. A clock in there gives another
answer every time, so each of those would be quietly wrong (a `where` on the GPU would see as many clocks as rows). So a function that reads the clock stays
a function without `->`, and its answer goes into memory.

What could come instead, the same as for `n = take_bits(3)` in PLAN ("Look again"): a function that says it asks the world, `def took() asks -> float`.
It may read outside and change its own memory, and it can only be called as the whole right side of its own line in a function without `->`,
`spent = took()`, never inside more maths, a `where`, an `each`, a slope or a proof. The checker treats that line like a call of a function without `->`
followed by reading its answer, so nothing it promises changes. That is a new word, a check in both compilers and a line in the middle language, so it waits
until the owner says yes.

| examples/brake, packages/fit | `d maths.exp(x) / d x` of a double was an error ("expected float"): only the float one had a slope, so a decay could not be fitted in doubles | done: a version for doubles with the same names gets its slope too, in both compilers |

| packages/quantum | `room for most complex` with a constant `most` stops with "65536complex: a letter on a number is its size": the constant is put in as if glued to the layout name. `room for most * 1 complex` works | constants in a count must not be read as a number with a unit |
| packages/quantum | inside `each amps as a`, a bare `y` is the field `a.y` of complex, so a local called `y` (the work register) is "expected float but this is int"; and `bit` is a type, so a mask cannot be called that | names inside `each` that say which is a field |
| packages/quantum | complex has no `+` and `*`, so a gate is `complex((a.x + other.x) * half_root, ...)` by hand; a measurement cannot give back what it saw, so it is `quantum.measure(q, seed, k)` then `quantum.measured` | operators for layouts; impure functions that give back a value |

| examples/shannon | `expects` may only stand at the top of a function, so a check in the middle (a code longer than 31 bits) is `when ... { stop }`; no queue by weight, so Huffman finds the two rarest by looking at all rows, n squared; `as_double(0) - p * log2(p)` to start a sum of doubles | checks anywhere; a heap in packages/sorting; double literals that need no `as_double` |

| packages/resample | A row of an `each` has no scratch memory and a function cannot take a slice of a group, so a sample cannot be handed to `stats.middle`: the statistic is a function of a line number, reading rows through `resample.row(line, k)`, and the median of a sample is counted out in n² | slices of a group as values (`waits.(rows)`), scratch memory for a row |

| examples/forward | `d mistake1 / d w1.is` wants a flat memory: a table `wide by 784 weight` is refused ("needs 2 numbers"), so weights are `200704 weight` and read as `w1.(c * 784 + j)` | slopes by a whole table |
| examples/forward | layouts are for the whole program, so `back.plexi` cannot have its own `cell` and `weight`; `ask()` changes memory, so it leaves its count in `said_right`; `at r, j` with j unused is a warning | layouts of a file; impure functions that answer |

| examples/fluid | the nine ways are nine fields, so moving and bouncing back is nine lines of `came(cells...e, w, walls has to_w)`, and a fraction of 4/9 is a function (`weight_still()`), as REFERENCE only promises constants that are plain numbers (a float `4.0 / 9` was not tried); the sizes are constants, so the test rewrites the source for a small channel; `save` cannot make the folder build/ | a layout with a row of numbers by direction (`f.d` for a `d` of a table of ways), constant expressions, sizes given when it starts, folders made by save |

| examples/elements | a double literal must be made by hand (`as_double(12)`, `as_double(210) * 1000000000.0`, `maths.log(as_double(2))`), and constants are floats, so E, L and P are one-line functions with no units: `210 GPa` cannot be said of a double | numbers that take the kind they meet; units on doubles and on constants that are doubles |
| examples/elements | `add` is a word of Plexi, so the stiffness goes in by `band.put`; a table that is nonzero only near its slope is `near.i.d` with the column worked out by hand; an element's 6 by 6 K is a row of 36 | a band table the language knows (`K(i, j)` with the half that is the same left out), and small tables as values |
| examples/brake, packages/fit | `maths.exp'(x)` of a double was an error ("expected float"): only the float one had a slope, so a decay could not be fitted in doubles | done: a version for doubles with the same names gets its slope too, in both compilers |
| examples/brake | `100.0 / 3.6` is a float, so `as_double(100) / 3.6`; 1e24 is "more digits than a double can hold" and becomes `as_double(1000000000000.0) * 1000000000000.0` | numbers that become doubles by themselves, and a way to write 1e24 |
| examples/arm | a constant is a float, so a link 0.8 m long is `def long_2() -> double`; a `->` function has no table of its own, so a 3 by 4 DH frame is 12 variables and 12 `when which ==` lines, and every number of it works the whole chain out again; no `break`, so IK is `when not is_there` in a count | double constants; small tables as values (docs/NOTATION.md); a function that gives back a layout |
| examples/brake | a memory called `start` meets `def start()`: memory and functions share one list of names | names that know what they are |
| packages/calculus | `area_of(many double ...)` cannot stand next to `area_of(many float ...)` ("already taken"), so it is `area_of_doubles` | overloading by the kind of a group |
| packages/calculus | a function that gives something back cannot keep anything, so Gauss's points are not kept "on first use": `area_by_gauss` works them out each time (cheap), or `calculus.gauss(n)` fills them first | a value that is worked out once, at compile time or the first time it is asked |
| examples/brake | a function cannot be made on the spot, so an integrand that depends on the unknowns cannot go to `area_by_gauss`; the model writes the 8-point sum itself | functions that take what is around them (closures), or `area(...)` in doubles |
| our own compiler (docs/review-selfhost.md) | 13 programs Python refused and ours took, or said with other words or at another line: `tab` as a memory, a constant twice, a layout with no fields, two declarations on one line, a `file other` a person wrote. And `${p, 2}` of 1e12 was `2.47` in both | done: ours says Python's words at Python's line (test_says_the_same_no); files are joined with a byte 1 before `file`, which nobody can write; the digits of `${}` are made in an int64. Still: one list of names that knows what each is, not a check per kind |

| examples/equilibrium | A memory cannot be copied whole (`h_free = h` is "different groups" even with the same size and layout), so each copy is an `each` of one line; two files cannot each have their own `layout weight`; and the editor (names.py) finds no `is` in `w1.j.k.is` and refuses `d mistake / d w1.is` of a table, which the compiler takes, so the weights are one long row | copying a memory as a value; layouts that belong to their file |
| examples/equilibrium | Settling has no way back, so equilibrium propagation needed nothing new; but the settling net cannot be trained by slopes to compare, because the way back cannot go through the 30 rolls of `count` (as in mend), so it is compared with a forward net instead. And `g = g + gap * gap` on a row's own field inside an `each` sent twice the blame back for every such line (2x, 4x), so the forward net was stuck at 0.25 until the sum went into a variable | reverse slopes through a recursion |

| examples/lyapunov | a grid check of dV/dt is one `each` of a row per point, but finding c, the smallest V where it fails, is a `find ... nearest` on one core, and the counts after it are `count` loops with `when`; a constant `ticks` is refused as "taken" with no word of by whom, and a layout `start` meets `def start()` | a smallest and a count over an `each` that run where it ran (a reduction on the GPU); say who took a name |

| examples/barrier | a safety filter is one call in every other language; here it is three: `robot.ask(...)` fills the question, main calls `qp.solve` (only main may change qp's memory), then reads `qp.answer` | a function that changes a package's memory and gives back a value; a package's memory as a value |
| examples/barrier | a chart line needs its name as text, so each alpha has its own `drive("alpha 0.3", ...)` line; h'' of a barrier is a slope of a function that has a slope in it (`d rate / d place`, with `rate` made of `d h / d place`): not yet run in either compiler | text made of values anywhere; slopes of slopes through vec3, checked |

| packages/state, smoother | a parameter `rounds` clashed with the package's memory `rounds`; scratch tables `w1`..`w4` and `1001` ticks fixed in memory, because a function cannot give back a table | names of memory only after a dot; tables as values with a size |
| packages/fit, curves | unknowns are `x.0`, `x.1`, `x.2`: what they mean is only in a comment, and the results are `fit.best.1` | unknowns with names, like the fields of a layout, and units on them |
| docs/review-slopes.md | five kinds of wrong slope gave a number and no error: `as_float` of a float cut it, `g(x, x > 1)` lost the `x`, by one of many through `in order` and `sum` gave 0, an int memory was blamed as 0, `g = g + x` twice in a row of an `each` sent the blame back 2 and 4 times, and maths was wrong far away and at its special points (erf at 0, pow at x = 1, atan2 on the lines). Fixed in both compilers and in maths, with the value kept to the bit (`y / x` is 0 on the line, but has the slope) | a slope that cannot be right is refused, never 0; every slope rule checked against a finite difference |

| the same bits, checked harder (23) | a test of the same bits has to ask the card as well, raw bytes and not a sum of 32 bits. Once it did, Metal was not there at all for a program that uses `packages/system`: a layout with doubles that no kernel touches went into the Metal source, Metal refused all of it, and the cores did everything while the answer looked right. And MoltenVK with `MVK_CONFIG_FAST_MATH_ENABLED=1` gave other bits in 6 of 10 random programs | a test that says where it ran (trips on the card); the host says what the card may do (fast math never, by `VK_EXT_layer_settings`), and the C says it too (`#pragma STDC FP_CONTRACT OFF`), not only the flags |

| examples/lagrange | no slope through a function that is given functions (`lagrangian(def f, def g, z)`: "no function called 'lagrangian'"), so each case writes its own L and a one-line slope; a memory called `start` hides `def start()` with "this has no start()"; `use kkt` of a file in the folder is refused, it is there without | slopes through given functions; one list of names that says which clash |

| examples/particles | a file called `room` breaks every `room.far(...)` with "expected the line to end but found 'room'" (`room for` is a word of the language); a variable `x` in a function clashes with the field `x` of an `each` further down, and the error points at the `each` | words of the language that may still be names after a dot; the clash shown where the variable is made |

| examples/orbits | `each ... for dt` only steps floats and vecs, and `ode.rk4` wants one `y`, so RK4 in doubles on q and p is 16 lines by hand; 3 doubles of a body are `q.(3 * a + 1)` with `x`, `y`, `z` ints, and every slope `d H / d q.i` runs all of H again (15 runs a push). No e-notation in page, so `tiny()` | a `dvec3`; Hamiltonian steps in the language (`for dt by leaps`, PLAN 40b); one slope that gives all of `d H / d q` at once; `page.small` |

| examples/attitude | a layout cannot change in `each ... for dt` (only float, vec3, vec4), so the quaternion is not in the Runge-Kutta: it is stepped after, by the mean spin of the step; and in an `each` a field is written `rate = ...` but read `it.rate` | layouts that change like a vec4, and steps that know the shape of rotations (PLAN 41, SO(3)) |
| packages/rotations | floats only (a layout of doubles and a vec3 of doubles are missing), and angles are radians here but turns in packages/space | angles that carry their unit (PLAN 41) |

| examples/hopfield | Hopfield's one cell at a time is `count i below cells { each states as x at t, j where j == i { ... } }`: a row of a question cannot turn its own cells in order, so each sweep is 100 `each`es over all rows, and the field, which is minus `d E / d s.i`, is written by hand because slopes go through inputs and the state is memory; `constant probes = 1881` is 4 * (1 + ... + 30) + (1 + ... + 6) by hand | rows that own a slice of another memory (`states.t`); slopes by memory; sums in constants |
| examples/hopfield | a `table ... of byte` of pictures takes one text a line: ten on a line is refused ("expected the line to end") | texts next to each other on a line |

| examples/koopman | `constant tick = 0.02` is a float, so every use in doubles is `as_double(tick)`, and `turn = 6.283185307179586` is a float too (`4.0 * maths.half_pi_double()`) | constants and literals that take the type they meet |
| examples/koopman | A slope by a memory number (`d rate(top, i) / d held`) is refused, so the push became an argument of rate() | slopes by memory, as `d rate / d x after ...` |
| examples/koopman | RK4 of two numbers in a `->` function gives back one, so `after(..., which)` runs the step twice, once for the lean and once for the spin | a function that gives back a small layout |

| examples/anneal | A chain cannot hold its trip in its own row (a layout has no room for 200 cities, and a row cannot own `order.c`), so a step is two `each`es: every chain picks a jump and says yes or no, then all 200 places of every trip follow it. A 2-opt jump changes 4 roads but touches 200 cells | rows that own a slice of another memory (as examples/mend) |
| examples/anneal | `constant sites = side * side` is refused, so it is `1024` with a comment; a function that picks from luck needs `chance.stream(seed + 104729, c)` so that two uses of the same (seed, row) do not share numbers | constants made of constants; luck with a name for what it is for |

| examples/likelihood | `d2 f(a, b) / d a d b` made a 2 by 2 Newton for a Weibull read as the book, but by one of many (`d loglik(x) / d x.j`) there is no second slope, so packages/likely gets the information as a slope of the compiler's score by a small step (about 10 digits) | second slopes by one of many: a Hessian as one value |
| examples/likelihood | a memory named `start` is taken by `def start()`, `part` is a word, and giving two of a memory of three as a `many double` was not clear (not tried), so each case has its own `two_from`, `three_from` | the same as brake: names that know what they are; slices as values |

| packages/gp | a `->` function cannot hold a table (no scratch memory), so the evidence with its Cholesky cannot be one function that the compiler differentiates: the package writes R&W 5.9 around the kernel's slope | scratch memory in `->` functions, and slopes through a Cholesky |
| packages/gp | a kernel cannot take a part of h (`h.2` onwards) to pass to another kernel, and the h of a kernel must be called `h` and may not be a memory name; `maths.erf` has no double, and a literal may have only 15-16 digits, so `log(2 pi)` is typed short | slices of a many; erf for doubles |
| packages/nets | The layout must be named twice (`nets.adam(weight, into w1, ...)`), and the field names are fixed by the package. The stable BCE first used `float_abs(z)`, and its slope at z = 0 is +1, so with `when z > 0` the slope at 0 was wrong by 1: it is a `choose` with both sides written out | a layout that a `many` brings with it; a `max` with a slope; a word for the side a corner takes |

## What the owner asked for, in his words

- "Make it so the best choice is the easiest choice."
- "I don't like arrays like [i]. I like dots."
- "the point is to rethink each part and have the language just work with modern hardware"
- "I want it to be relevant for people that know math or stats or control systems, so they can just express what they need in the language."
- "if we can't write a compiler or a vm or ml or games or anything else then we missed the point."
