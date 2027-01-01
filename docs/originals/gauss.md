# Gauss, 1809 and 1821–23: least squares

PLAN 42, reading 2. See docs/CLASSICS.md, "Reading the originals" and the Gauss table above it.

## What was read

| Source | Kind |
|---|---|
| *Theoria combinationis observationum erroribus minimis obnoxiae* (1821–23), English on Wikisource, Part One arts. 1–22 and Part Two arts. 23–31 | **the original in translation**, read (only these arts.; the page stops at art. 31) |
| G. W. Stewart (tr.), *Theory of the Combination of Observations Least Subject to Errors*, SIAM 1995 | the full translation, not read: not free |
| *Theoria motus corporum coelestium* (1809), Book II, Section III | **not read**. Notes come from secondary accounts (Stigler, *History of Statistics*, 1986; Sorenson, "Least-squares estimation: from Gauss to Kalman", IEEE Spectrum 1970), from memory |

Art. numbers for Theoria motus and for Part Two after art. 31 are from secondary sources. Check them before a paper cites them.

## The gist in 5 bullets

- **Two kinds of error.** Regular (constant) errors are for the observer to find and remove. Only random errors are for the maths (TC art. 1–2).
- **1809:** if the mean of equal measurements is the most likely value, the errors must follow the bell. Then the most likely answer makes the sum of squares least (TM, Book II, Sect. III, about arts. 175–179, secondary).
- **1821:** a second proof, with **no bell at all**. Of all unbiased linear ways to combine the data, least squares has the smallest mean error (TC art. 17, 20–21). Today: the Gauss–Markov theorem.
- **Weights and error bars.** Weight is 1 / (mean error)^2. He gives the error of any linear combination of the answers, and its weight (TC art. 7, 16, 18, 28–29).
- **The way to compute it:** elimination into a triangle gives the answers and their weights together (TC art. 31 on, and TM, secondary).

## What Plexi has today

| In Plexi | Where |
|---|---|
| Least squares by Givens rows, weights, beliefs as rows, ridge | packages/fit |
| Gauss-Newton with the compiler's slopes and error bars | `fit.curve` |
| Elimination | `linear.solve` |

## 3 ideas in the original that are rarely used today

| # | Idea | Why it is dropped | What Plexi could offer |
|---|---|---|---|
| 1 | **The loss is a choice.** Gauss says squares are chosen because they are "the simplest", not because they are true. He names Laplace's absolute errors as the other choice (TC art. 6). In 1809 he notes that higher even powers go toward "smallest largest error" (TM, about art. 186, secondary). | Software gives squares and stops. The choice is hidden. | A word: `fit.solve(by squares)`, `by sizes`, `by largest`. The compiler picks squares, shows the pick, and one word changes it. A check: if a few rows carry most of the sum, it says so and suggests `by sizes`. |
| 2 | **Gauss's inequality.** For any error law with one peak, the chance of an error beyond λ times the mean error is at most 4 / (9 λ²), for λ ≥ 2/√3 (TC art. 10). Error bars with no bell. | Everyone assumes the bell. This bound is in few courses. | A package function: `fit.columns.1.sure_within(0.95)`. It gives the bell band and the Gauss band side by side. For 95 %, Gauss's band is about 3 mean errors, the bell's is 1.96. A check tests that the rows have one peak. |
| 3 | **Change the data without starting again.** Add a row, drop a row, change a weight, and update the answers and weights (TC Part Two, about arts. 35–36, secondary). And the weight of **any** function of the answers (TC art. 29). | Recursive adding lives on in Kalman. Dropping a row and asking "what did this row do?" is rare. | `fit.without(row)`: the answer if that row were gone. `fit.moved_by()`: how far each row moves the answer. `fit.spread_of(0.5 * slope.1 + slope.2)`: the error bar of any mix. Cheap from the triangle packages/fit already keeps. |

## Also noted

- TC art. 8: a constant error makes the mean error bigger: m'^2 = m^2 - k^2 after it is removed. A check could split a fit's error into "constant" and "random" before anything else.
- TC art. 15: twice the precision needs four times the data. A plain line `fit` could print: "for half the error bar, get 4 times the rows".
- Kalman 1960 (Theorem 1) says the same as idea 1 from the other side. See kalman.md.

## Next

- Read Stewart 1995 for Part Two arts. 32–40 and the Supplement (1826, least squares with conditions). Fix the art. numbers here.
- Read Theoria motus Book II, Section III in the original. Fix the art. numbers.
