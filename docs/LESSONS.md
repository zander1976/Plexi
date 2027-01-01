# What the examples taught the language

Every example is a test of the language, not only of the code. When Plexi code comes out ugly, the language is what should change. This page keeps what each piece of work found, so it is not lost in a report. Add to it with every new example.

## What works, and must stay

| Seen in | What it showed |
|---|---|
| examples/fireworks | `place' = speed` and `speed' = gravity - drag` inside `each ... for main.step` is the physics as a book writes it, and the compiler runs it on the GPU, stepped by Runge-Kutta, 100,000 stars at 1.2 ms a frame |
| packages/bayes | No new syntax was needed: layouts, overloading by type and the dot made `beta(1, 1).after(7, 3)` read well, and a beta cannot go where a normal is wanted |
| packages/teach | One word picks the optimizer (`teach.learn_by(teach.muon)`): the best choice is the easiest one |
| packages/learn | Forests, boosting, HMMs and t-SNE needed no compiler change at all: trees live in tables, a node is a row, grown level by level with `each` |
| everything | The same bits on one core, all cores, the GPU, WebAssembly and our own compiler made every comparison fair (optimizers, detectors, samplers) |

## What was awkward

| Seen in | Lesson | What it points to |
|---|---|---|
| packages/matrix, nets | `matrix.times(a, 3, b, 4, i)`: the shapes are passed by hand | tables that know their shape, with named sides (docs/NOTATION.md) |
| the slopes | `'` means five things: change in time, slope by the only input, by a named input, by one of many, and blame | Leibniz: `d place / dt`, `d cost / d w`; `x'` only for time (docs/REVIEW.md) |
| units | `10m` is 0.01, and a number without a unit fits any unit, so `place + 10m` meant as metres passes silently | `m` and `T` may not be glued to a number (docs/REVIEW.md) |
| packages/survey | every call repeats `person, people`; `as_double(...)` everywhere | a way to say "about these people" once; numbers that mix sensibly |
| packages/survey | a `text` parameter cannot be read letter by letter | text views (PLAN 30b) |
| several | `${ }` only works in `add ... to`, and `./plexi check` says a variable used only inside `${ }` is never looked at | text made of values anywhere; the checker fixed |
| examples/optimizers | the layout `cell` clashed with table's `cell`: layouts are global | layouts that belong to their package |
| examples/remember | a folder called `time` broke the C build (`time.h`) | names of generated files that cannot shadow the system's |
| packages/layers | `maths.tanh` got a slope of 0 (`float_abs` works on bits); parts of the way back run on one core (reads across a border, pooling, steps in time) | complete and parallel slopes |
| packages/bayes | `draw` is taken by games, so a sample is `sample`; a name cannot be used with and without a group | fewer reserved words; overloading on groups |
| ./plexi play | the live host saves all 40 MB every second, and the picture freezes about 6 frames each time | save only what changed |
| where it runs (29) | an `each` with `where` is counted with all its rows, so the compiler sent the lab to the GPU and it was 25% slower | the cost of an `each` from the rows that really run |
| packages/video | a `part(...)` cannot be passed to a function that returns nothing; main cannot load into a package's memory | text and files as values |
| examples/fireworks (the dog shell) | a constant cannot be text ("a constant must be a plain number, or a vec3 or vec4"), so a name to change sits in a call; a star cannot be dark, so an eye is dim blue | text constants; a colour of no light |
| examples/gpt | code bent around the compiler: `squared(x)` for `x * x`, `count s below places` plus `when s <= t` for `count s from 0 to t`, an extra `by heads by head_size` so `c / head_size` is not needed, softmax shifted and capped at ±40 by hand so the loss is not NaN | slopes of any expression; counts up to a variable; a safe softmax the language knows |
| our own compiler | broken C for `part(names, taken.c.name.from, ...)` inside `add`; a memory named `bit` refused | the two compilers must agree |

## What the owner asked for, in his words

- "Make it so the best choice is the easiest choice."
- "I don't like arrays like [i]. I like dots."
- "the point is to rethink each part and have the language just work with modern hardware"
- "I want it to be relevant for people that know math or stats or control systems, so they can just express what they need in the language."
- "if we can't write a compiler or a vm or ml or games or anything else then we missed the point."
