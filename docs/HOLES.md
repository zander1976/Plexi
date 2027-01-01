# Slopes where there are holes (PLAN 62)

A slope needs a smooth curve. Real programs have corners, jumps and gaps: `abs`, `max`, `when`, a cast to int, a gate.
This page says what Plexi does there today (measured), what mathematicians do there, and one rule for Plexi.
No compiler was changed for this. The test program is `build/holes/holes.py`, its output `build/holes/table.md`.

## 1. What the compilers say today

Each hole was written as a small function `f(float x)`. We asked four ways:

- **slope py**: `d f(x) / d x`, the Python compiler.
- **slope own**: the same, the compiler in Plexi (selfhost/, compiled by Python: compiler A of `./plexi selfhost`).
- **back py / back own**: the way back, `bs = d mistake / d xs after think()`, with the body written inside think().

Next to it: the left and the right finite difference, `(f(x) - f(x - h)) / h` and `(f(x + h) - f(x)) / h`, h = 0.001, in floats.

All four columns agree at every point, to the bit. So today there is already one rule, and both compilers keep it.
The rule is: **the slope of the side that `when` takes at that exact point.**

| Hole | Plexi | x | left | right | Plexi says | Kind of hole |
|---|---|---|---|---|---|---|
| abs | `out = x; when x < 0 { out = 0 - x }` | 0 | -1 | 1 | **1** | corner |
| abs | same, with `x <= 0` | 0 | -1 | 1 | **-1** | corner |
| abs | `maths.float_abs(x)` | +0 | -1 | 1 | **1** | corner |
| abs | `maths.float_abs(x)` | -0 | -1 | 1 | **-1** | corner |
| relu | `out = x; when out < 0 { out = 0 }` | 0 | 0 | 1 | **1** | corner |
| relu | `out = 0.0; when x > 0 { out = x }` | 0 | 0 | 1 | **0** | corner |
| max(x, 1) | `when 1.0 > out { out = 1.0 }` | 1 | 0 | 1 | **1** | tie |
| max(x, 1) | same, with `>=` | 1 | 0 | 1 | **0** | tie |
| min(x, 2x) | `when x + x < out { ... }` | 0 | 2 | 1 | **1** | tie |
| clamp | `x * x`, at most 0.25 | 0.5 | 1 | 0 | **1** | corner |
| gate | `b = x > 0; when b { out = x * 3 }` | 0 | 1 | 3 | **1** | corner |
| step | `when x > 0 { out = 1.0 }` | 0 | 0 | 1000 | **0** | jump |
| step | same | 0.5 | 0 | 0 | 0 | flat |
| jump and slope | `out = x; when x > 0 { out = x + 1 }` | 0 | 1 | 1001 | **1** | jump |
| cast | `as_float(as_int(x))` | 2 | 1000 | 0 | **0** | jump |
| cast | same | 2.5 | 0 | 0 | 0 | flat |
| cast plus x | `as_float(as_int(x)) + x` | 2 | 1001 | 1 | **1** | jump |
| floor times x | `as_float(as_int(x)) * x` | 2 | 2001 | 2 | **2** | jump |
| rounding | `as_float(maths.nearest(x)) + x` | 0.5 | 1001 | 1 | **1** | jump |
| root | `root(x)` | 0 | none | 31.6 | **inf** | too steep |
| root of a square | `root(x * x)` | 0 | -1 | 1 | **NaN** | corner, 0 times inf |
| smoothed abs | `root(x * x + 0.000001)` | 0 | -0.41 | 0.41 | 0 | smooth |
| divide | `1 / x` | 0 | inf | -inf | **-inf** | pole |
| divide | `x / x` | 0 | NaN | NaN | NaN | gap (0 / 0) |

A right difference of 1000 is 1 / h: the curve jumps by 1. A smaller h gives a bigger number. That is a spike, not a slope.

What is refused today, in both compilers:

| Asked | Python says | Plexi in Plexi says |
|---|---|---|
| `d g(x) / d x`, g gives an int (`as_int(x)`) | 'g' says int, and only a float, double, vec3 or vec4 has a slope | only something that says a float, double, vec3 or vec4 has a slope |
| `d g(x) / d x`, g gives a bool (`x > 0`) | the same, with bool | the same |
| `d mistake / d ns after think()`, ns ints | takes it, gives 0 | takes it, gives 0 (review-slopes.md 4, being fixed) |

### What this shows

1. **`<` or `<=` changes the slope.** The maths is the same. The answer is not: abs at 0 says 1 or -1, max at a tie says 1 or 0. Nobody is told.
2. **The sign of zero picks the side.** `maths.float_abs` says 1 at +0 and -1 at -0.
3. **A jump gives 0, with no word.** Steps, casts and rounding all say 0. That is right next to the jump, but a net that learns through them learns nothing.
4. **Too steep and 0 / 0 come out as inf and NaN.** One NaN on the way back spoils every weight after it. `root(x * x)` is a plain `abs`, and it says NaN.
5. Forward and back always agree. That is good. Keep it.

examples/equilibrium (PLAN 62 asks if its net stuck at 0.25 is this) is not in this tree, so it was not checked.

## 2. What mathematicians do at a hole

### One-sided slopes (by direction)

Walk up to the point from one side only. Dini did this (1878). Written f'(x−) and f'(x+).

| f | at | left | right |
|---|---|---|---|
| \|x\| | 0 | -1 | 1 |
| max(x, 0) | 0 | 0 | 1 |
| root(x) | 0 | none | +inf |
| step | 0 | 0 | 0, plus a jump |

For programs built from + − × / and `when`, both sides always exist away from poles (Griewank's piecewise smooth functions).
Forward mode can find the right slope exactly: at a tie `a < b`, look at the slope of `a − b`. If it grows, x + h goes to the `a > b` side. Take that side.

### Subgradients (Clarke)

At a corner, take every slope between the left and the right one. That set is the subgradient.
Rockafellar defined it for convex curves (1970); Clarke for all curves that do not jump (1983).

| f | at | set | the middle |
|---|---|---|---|
| \|x\| | 0 | from -1 to 1 | 0 |
| max(x, 0) | 0 | from 0 to 1 | 0.5 |
| max(x, 1) | 1 | from 0 to 1 | 0.5 |
| min(x, 2x) | 0 | from 1 to 2 | 1.5 |

At the bottom of a valley 0 is in the set. So "slope 0" still means "best here". PyTorch's `maximum` gives 0.5 to each at a tie: the middle.
Downhill with any member of the set still works, with steps that get smaller.
A jump has no Clarke set: the curve is not Lipschitz there. Nor has root at 0.

### Is "the side that was taken" wrong?

No. For programs like ours, automatic slopes are right almost everywhere. Ties are a set of size zero.
(Kakade and Lee 2018; Lee, Yu, Rival and Yang 2020; Bolte and Pauwels 2020.)
But floats hit 0 exactly quite often: a relu starts at 0, weights start at 0.
Bertoin and others (2021) showed that relu'(0) = 0 or 1 changes how a float net learns. So the side matters in practice.

### Lebesgue: slice by value

Riemann cuts the x axis into strips. Lebesgue (1902) cuts by height: for each value, how much of x gives it?
A step curve is easy that way: area = value × width, summed.
So a curve full of holes can still have an area. It can have a "slope" in the weak sense too (next part).
For Plexi: `sum` and counts of a table are already Lebesgue-like. A histogram is slicing by value.

### Weak slopes, and Heaviside's step to a spike

Sobolev (1936) and Schwartz (1950): do not ask for the slope at a point. Ask what it does to a smooth bump φ, moved over it:
the weak slope g of f is the one where ∫ g φ = −∫ f φ' for every bump.

| f | weak slope | at 0 |
|---|---|---|
| \|x\| | sign(x) | does not matter: one point has no width |
| step H(x) (Heaviside) | δ(x), Dirac's spike | all the jump, in no width |
| as_int(x) | a spike at every whole number | size 1 each |

Heaviside used the step and its spike in circuits in the 1890s, before anyone could prove it.
Smoothing is the same idea. Blur f with a bump of width w. Every hole becomes a smooth curve. Let w go to 0, and the slope goes to the weak slope.
The step becomes a steep sigmoid, and its slope a tall narrow hill of area 1.
Chaudhuri and Solar-Lezama (2010) did this to whole programs with `if` ("smooth interpretation").
Duchi, Bartlett and Wainwright (2012) do it with noise: the mean slope under noise is the slope of the blurred curve.

### Training through a gate or a cast

A step has slope 0 almost everywhere. So nothing learns. Three ways out:

| Way | Forward | Way back | Source |
|---|---|---|---|
| straight-through | the real step or cast | pretend slope 1 (or 1 only inside −1..1) | Hinton 2012 lectures; Bengio, Léonard and Courville 2013; Yin and others 2019 |
| soft gate | sigmoid((x − t) / w), w shrinks while learning | its true slope | Chaudhuri and Solar-Lezama 2010 |
| soft choice | Gumbel-softmax of the choices | its true slope | Jang, Gu and Poole 2017; Maddison, Mnih and Teh 2017 |
| soft logic, then snap | and = a b, or = a + b − a b, then the gate it likes most | its true slope | Petersen and others 2022: this is `packages/gates` (`sharpen`, `snap`) |

Learning gates needs one of these.

## 3. A rule for Plexi

**At a hole, the compiler gives the slope of the side that is taken, as today, and it says so.**
The same numbers as today, so the same bits. What changes is what it says, and words to choose.

### What the compiler does at each kind of hole

| Kind | How it is found | Slope given | What it says | Refuses? |
|---|---|---|---|---|
| smooth | no tie | the slope | nothing | no |
| corner | a `when` comparison is exactly equal, and both sides give the same value | the side taken | `corner at line 2 (x < 0): left slope -1, right slope 1. You get 1, the right` | no |
| jump | exactly equal, and the sides give other values; or a cast, `nearest`, a bit | 0 from the cast, the rest as normal | `jump at line 2: slope 0 on both sides, the value jumps by 1` | no |
| too steep | `root` of 0, or a slope that is inf | inf | `no slope at line 2: root(0) is infinitely steep (right slope +inf, no left)` | stops when checks are on |
| 0 times inf | `root(x * x)` at 0 | NaN | `root(x*x) at 0: write maths.float_abs(x), or root(x*x + e)` | stops when checks are on |
| pole | `/ 0` | ±inf | `pole at line 2: left -inf, right +inf` | stops when checks are on |
| int or bool out | the type | — | as today | yes, as today |
| int memory on the way back | the type | — | `only floats learn: ns is int` | yes (the fix under way) |

"Found" is cheap: only a comparison that decides a slope, and only when its two sides are exactly equal.
In a normal build nothing is added: the same code as today. Under `./plexi check`, `./plexi test` and `./plexi vm` the ties are counted, and said once per line.
On the way back, the note is said once per line for the whole batch: "line 4: 37 rows sat on the corner, they got the right slope".

### Words to pick a side or a smoothing

Said like the field (f'(x−), f'(x+), ∂f):

| Word | Means | abs at 0 | max(x,1) at 1 | step at 0 |
|---|---|---|---|---|
| (nothing) | the side taken, and said | 1 or −1, by `<` / `<=` | 1 or 0 | 0 |
| `from right` | f'(x+), by the tangent | 1 | 1 | 0, and "jump" |
| `from left` | f'(x−) | −1 | 0 | 0, and "jump" |
| `middle` | the middle of the Clarke set | 0 | 0.5 | refused: a jump has no set |
| `both` | a pair, left and right, to show | (−1, 1) | (0, 1) | (0, 0), "jump by 1" |
| `smooth by 0.01` | each tie becomes a sigmoid of that width | 0 | 0.5 | 25 (1 / 4w) |
| `straight` | way back only: a cast or step passes its blame on, slope 1 | — | — | 1 |

For example: `d f(0) / d x from left`, `d f(0) / d x both`, `w.matters = d mistake / d w.is after think() straight`.
`from right` and `from left` give the same answer for `<` and `<=`. That ends point 1 above.
Where the words go in the way back is for later: `middle` and `smooth` fit well; `from left` needs a direction for every weight.

### Before and after

| Program | Before | After |
|---|---|---|
| abs by `when x < 0`, at 0 | 1, silent | 1, and "corner at line 2: left -1, right 1. You get 1, the right" |
| abs by `when x <= 0`, at 0 | −1, silent | −1, and "... You get -1, the left". `from right` gives 1 for both |
| max(x, 1) by `>=`, at 1 | 0, silent | 0, and the note. `middle` gives 0.5, as PyTorch |
| `maths.float_abs(-0.0)` | −1, silent | −1, and "-0 took the left". `from right` gives 1 |
| step at 0 | 0, silent | 0, and "jump by 1". `smooth by 0.01` gives 25 |
| `as_float(as_int(x))` in a net | blame 0, silent | blame 0, and "line 3: a cast, no blame goes through". `straight` gives 1 |
| `root(x)` at 0 | inf, then NaN in the weights | stops under checks: "no slope at line 2: root(0) is infinitely steep" |
| `root(x * x)` at 0 | NaN | stops under checks, and says to write `maths.float_abs(x)` |
| `1 / x` at 0 | −inf | stops under checks: "pole at line 2: left -inf, right +inf" |
| `d g(x) / d x`, g gives int | refused | refused, the same |
| `d mistake / d ns after think()`, ns int | 0 | refused (the fix under way) |

Everything away from a hole stays the same, to the bit.

### Left to do

- Say it in both compilers: slopes.py, blames.py and selfhost/slopes.plexi, selfhost/blames.plexi, the same words.
- The tie counter in the checked build, and its note.
- `from right` by the tangent of `a − b` at a tie (forward mode: no extra run).
- `middle`, `smooth by`, `straight`, then try them on packages/gates.
- Check examples/equilibrium when it is back.

## Sources

- U. Dini, *Fondamenti per la teorica delle funzioni di variabili reali*, 1878 (one-sided, Dini derivatives).
- H. Lebesgue, *Intégrale, longueur, aire*, thesis, 1902.
- O. Heaviside, *Electromagnetic Theory*, vol. 2, 1899 (the step and operational calculus).
- S. Sobolev, 1936, and L. Schwartz, *Théorie des distributions*, 1950–51 (weak slopes, the spike).
- R. T. Rockafellar, *Convex Analysis*, Princeton, 1970 (subgradients).
- F. H. Clarke, *Optimization and Nonsmooth Analysis*, Wiley, 1983.
- A. Griewank and A. Walther, *Evaluating Derivatives*, 2nd ed., SIAM, 2008; A. Griewank, "On stable piecewise linearization and generalized algorithmic differentiation", *Optimization Methods and Software* 28(6), 2013.
- S. Chaudhuri and A. Solar-Lezama, "Smooth interpretation", PLDI 2010.
- J. Duchi, P. Bartlett and M. Wainwright, "Randomized smoothing for stochastic optimization", *SIAM J. Optimization* 22(2), 2012.
- Y. Bengio, N. Léonard and A. Courville, "Estimating or propagating gradients through stochastic neurons for conditional computation", 2013, https://arxiv.org/abs/1308.3432
- S. Kakade and J. Lee, "Provably correct automatic subdifferentiation for qualified programs", NeurIPS 2018, https://arxiv.org/abs/1809.08530
- W. Lee, H. Yu, X. Rival and H. Yang, "On correctness of automatic differentiation for non-differentiable functions", NeurIPS 2020, https://arxiv.org/abs/2006.06903
- J. Bolte and E. Pauwels, "Conservative set valued fields, automatic differentiation, stochastic gradient methods and deep learning", *Math. Programming*, 2021, https://arxiv.org/abs/1909.10300; and "A mathematical model for automatic differentiation in machine learning", NeurIPS 2020.
- D. Bertoin, J. Bolte, S. Gerchinovitz and E. Pauwels, "Numerical influence of ReLU'(0) on backpropagation", NeurIPS 2021, https://openreview.net/forum?id=urrcVI-_jRm (the JAX relu docs point here).
- P. Yin and others, "Understanding straight-through estimator in training activation quantized neural nets", ICLR 2019, https://arxiv.org/abs/1903.05662
- E. Jang, S. Gu and B. Poole, "Categorical reparameterization with Gumbel-softmax", ICLR 2017, https://arxiv.org/abs/1611.01144; C. Maddison, A. Mnih and Y. W. Teh, "The Concrete distribution", ICLR 2017.
- F. Petersen, C. Borgelt, H. Kuehne and O. Deussen, "Deep differentiable logic gate networks", NeurIPS 2022, https://arxiv.org/abs/2210.08277
- PyTorch forum, "Gradient of maximum and minimum functions" (0.5 to each at a tie), https://discuss.pytorch.org/t/gradient-of-maximum-and-minimum-functions/141529
