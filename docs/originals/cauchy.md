# Cauchy 1847: "Méthode générale pour la résolution des systèmes d'équations simultanées"

Read 1 Jan 2027. PLAN 42.

**Source.** *Comptes rendus* 25 (1847), pp. 536–538; *Œuvres* I, 10, pp. 399–402. Read in the English translation by Richard J. Pulskamp (2021), from his Cauchy pages at Royal Holloway. So this is a translation, not the French. Page numbers [536]–[538] are the original's.

It is three pages. It is the first gradient descent.

## The gist

- Elimination often cannot be done, and when it can, the last equation is a mess. So solve the system directly ([536]).
- Take a function u that is never below 0. Its zeros are the answers. Make u go down until it is 0 ([536]).
- Step against the slopes: x − θX, y − θY, z − θZ, where X, Y, Z are the slopes of u. For small θ, u goes down by θ(X² + Y² + Z²) ([537], eq. 3).
- Choose θ by solving one equation in one unknown, D_θ u = 0 (the lowest point along the line). Or just take θ small ([537], eq. 5).
- Many equations u = 0, v = 0, w = 0, even more than unknowns: solve u² + v² + w² = 0. When close, switch to Newton ([538], eq. 8).

## Quotes

| Page | He says |
|---|---|
| [536] | "it will suffice to make the function u decrease indefinitely, until it vanishes" |
| [537] | values "more and more small, which will converge toward a minimum value of u" (no proof given) |
| [537] | near the answer: θ = u / (X² + Y² + Z² ...), eq. 6 |
| [538] | fit the orbit to the observed longitudes and latitudes, because they "are always more exact than their derivatives relative to time" |

## 3 ideas rarely used today

| Idea | Where | Today | What Plexi could offer |
|---|---|---|---|
| **The step from the target, θ = u / \|slope\|².** If you know the lowest value (0 here), you know how far to go. No learning rate to tune | [537] eq. 6 | Found again by Polyak (1969). Rare in training; most people tune a rate by hand | **a word** in `packages/lowest`: `lowest.to_zero(cost, ...)`. It needs only the cost and the compiler's slopes. Good for fits that can be exact, and for nets big enough to fit all the data |
| **The best step along the line, by one equation in θ.** D_θ u(x − θX) = 0 | [537] eq. 5 | Line searches exist, but training mostly skips them | **a check and a word**: the compiler can write `d cost(x - theta * g) / d theta` itself, and solve it with Newton in one unknown. Show the θ it picked, as "best choice is the easiest" asks |
| **Fit the raw numbers, not their rates.** Measured places are better than slopes worked out from them | [538] | Often forgotten: people difference noisy data, then fit | **a check**: a warning when a fit's target is `calculus.change_at(...)` of measured data. "Fit the places; let the model make the slopes." slopes go through a function that steps in time, so the model can be a small simulation |

Also worth keeping: **descent first, Newton when close** ([538]). That is a plan, not two methods. `fit.curve` (Levenberg–Marquardt) does this mix already.

## Cauchy and Lyapunov

u only goes down, and u ≥ 0. That is a Lyapunov energy for the search itself. So Plexi can say it the same way as for a robot:

| Check | In Plexi |
|---|---|
| each round lowers the cost | `promises cost(after) <= cost(before)` on a descent step, checked while you play, and proved for simple costs (PLAN 39a) |

## What Plexi already has

- `lowest.descent` (only downhill), `lowest.lbfgs`, `lowest.simplex`.
- Exact slopes by the compiler: `d cost(x) / d x.j`.
- Newton for roots, `fit.curve` for many equations in few unknowns.

## What it lacks

- The target step (eq. 6).
- An exact line search written by the compiler.
- A single word for "solve these equations", that builds the sum of squares and the switch to Newton itself.

## Secondary

Lemaréchal, "Cauchy and the gradient method", *Documenta Mathematica*, Extra Volume "Optimization Stories" (2012), pp. 251–254, is the usual history. Its mirrors were down on this day, so it was not read.
