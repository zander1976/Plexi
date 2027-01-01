# How it is said: a draft to come back to

Not decided. Nothing here is in either compiler. Ben, 31 Dec 2026: people who know maths, statistics or control should be able to say what they need the way they already think it. Dots, not `[i]`. Not the way other languages do it: the point is to rethink how we say things, so the language fits modern hardware by itself.

Two ideas under all of it:

- A place is a question, not an address. `a.i.k` asks for a number. It does not say where that number lives, so the compiler is free to keep the table in tiles, in blocks of 4 bits, or half on the GPU.
- The sides of a table can have names, the way a number has units. Metres only add to metres; a side called `seen` only meets a side called `seen`. The names are there so things line up, as units are there so they cancel.

## Three ways to say a table

| | Memory | A place | Times a table |
|---|---|---|---|
| A. Dots | `w = 784 by 64 float` | `w.r.c` | `each h as x at c { x = sum over r of seen.r * w.r.c }` |
| B. Named sides | `w = 784 seen by 64 hidden float` | `w.seen.hidden` | the same, and the compiler checks that `seen` meets `seen` |
| C. No places | as B | none | `h = seen through w`: the sides with the same name meet and are added up |

## The same things in each field

What is written on paper, then what Plexi might say (B or C). Sketches, not syntax.

| Field | On paper | Plexi might say |
|---|---|---|
| A net | y = relu(W x + b) | `y = relu(w through x + b)` |
| Sums | Σₖ aᵢₖ bₖⱼ | `c.i.j = sum over k of a.i.k * b.k.j` |
| Statistics | x ~ Normal(0, 1) | `x follows normal(0, 1)` |
| Bayes | P(A given B), posterior ∝ likelihood × prior | `chance of rain given clouds`, `belief = prior updated by seen` |
| Calculus | dx/dt = v, ∫ v dt | `x' = v` (slopes already use `'`), `area of v over t` |
| Control | G(s) = 1 / (s² + 2s + 1), u = −K x | `G = 1 / (s^2 + 2 s + 1)`, `step of G`, `u = -K through x` |
| A Kalman filter | x̂ = x + K (z − H x) | `guess = guess + gain through (seen - h through guess)` |
| Units | 9.8 m/s² | `9.8 m/s^2` (works today) |

## Left open

- Is `through` the right word, or is it `*` on tables with named sides?
- Do named sides feel like units to someone from maths, or like extra typing?
- Symbols on a package's own types (a distribution with `+`) fit here. Keywords made by packages (macros) wait until later.
- Whatever is chosen goes into both compilers, and the old way keeps working until the examples have moved.

## The frame: what, check, how

Ben, 1 Jan 2027: "do we really need things to make sense to humans at the algorithm level or do we just build the network and train and let math do its work?" Both, in three layers:

| Layer | For | What goes there | In Plexi |
|---|---|---|---|
| What | people | what it must do, the units, the physics that is known | contracts, `promises`, units, `d x / dt` |
| Check | both | that it is right and safe | proofs, tests, the same bits everywhere |
| How | the machine | weights, gates, schedules, whole algorithms, found by optimization; they need not make sense to a person | training, where it runs (29), `evolve`, `contest` |

People write the what and check the result; the machine finds the how in any form that works best for it. The how can stay unreadable because the check proves it keeps the what. Human structure wins where data is scarce, safety matters or the physics is known; learning wins where data is huge and nobody knows the rule (Sutton, The Bitter Lesson, 2019).
