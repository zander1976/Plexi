# Kalman, 1960: the filter paper and the optimal control paper

PLAN 42, reading 3. See docs/CLASSICS.md, "Reading the originals".

## What was read

| Source | Kind |
|---|---|
| R. E. Kalman, "A New Approach to Linear Filtering and Prediction Problems", Trans. ASME J. Basic Eng. 82 D (1960), pp. 35–45 | **the original**, read in full (transcription by J. Lukesh, 2002) |
| R. E. Kalman, "Contributions to the Theory of Optimal Control", Bol. Soc. Mat. Mexicana 5 (1960), pp. 102–119 | the original, **not read**: not found free online |
| P. Bernhard and M. Deschamps, "Kalman on dynamics and control", CRESE working paper 2017-10 | secondary, read in full. All notes on the control paper come from it |

## Paper 1, the filter. The gist in 5 bullets

- The Wiener filter was hard to use. It came as an impulse response, was hard to compute, and each new case needed a new derivation (p. 35, points 1–4).
- The best guess is a **projection**: the part of x that the past looks can explain. Only means and covariances are needed (Theorem 2, p. 37–38).
- Any random signal is modelled as **white noise through a linear system with a state** (p. 38–39).
- The guess is updated each tick from the last one. The covariance P obeys one nonlinear equation, and the gain follows from P with no more work (Theorem 3, eqs. 28–32, p. 41).
- The filter is the **dual** of the noise-free regulator. Swap time and transpose, and one becomes the other (Theorem 4 and Table 1, p. 42–43).

## Paper 2, optimal control (secondary only). The gist in 5 bullets

- The best push for a quadratic cost is u = -K x, with K from a Riccati equation in P (Bernhard–Deschamps, Theorem 5, p. 8).
- The finite-time Riccati equation may **blow up** before it reaches the start time. It has to be checked (p. 8).
- For all time, you need **controllability**. You also need **observability** of the cost: P > 0 and a stable loop only if the cost "sees" every mode (Theorem 6, p. 9).
- Kalman's own words: the main contribution is "the introduction and exploitation of the concepts of controllability and observability" (quoted on p. 9).
- He follows Carathéodory (fields of best paths), not Bellman, for continuous time (p. 8, note 13).

## What Plexi has today

| In Plexi | Where |
|---|---|
| `state.lqr()`, `state.kalman()`, `state.poles_with_both()` | packages/state |
| Duality used: kalman is lqr of the mirror (A', C'), same P to the last bit | packages/state, ./plexi test state |
| Controllability and observability ranks | `state.controllability()`, `state.observability()` |

## 3 ideas in the filter paper that are rarely used today

| # | Idea | Why it is dropped | What Plexi could offer |
|---|---|---|---|
| 1 | **The surprise is white.** y - C x̂ is white noise when the filter is right. Kalman calls this the first rigorous proof that the filter is a feedback loop (Remark m, p. 42). | People tune qn and rn by eye. Few test the surprises. | A check: `state.check_surprises()`. It tests that the surprises do not follow each other and have the size P says. If not, it says "model or noise wrong", and which sensor. |
| 2 | **Learn the model and the filter together.** "The two problems should be optimized jointly if possible; the author is not aware ... of any study of the joint optimization problem" (p. 40). | Models are fixed first, filters tuned after. | A package function: `state.learn(data)`. It makes the surprises as likely as it can, by the compiler's slopes through the filter, to learn A, qn and rn. This is where KalmanNet (PLAN 34a) fits. |
| 3 | **The filter from the first look.** The gain changes in time, from t0, and the same equations serve finite data (Remarks k, l, p. 42). P is an honest error bar at each tick (eq. 26–27, p. 41). | Most code uses the steady gain from the start. | A word: `state.estimate ± state.spread`, with P each tick. `state.kalman(from start)` keeps the time-varying gain. The compiler shows which it picked (best choice is the easiest). |

## 3 ideas in the control paper that are rarely used today (secondary)

| # | Idea | What Plexi could offer |
|---|---|---|
| 1 | **The cost must see every mode.** If Q puts no weight on an unstable mode, LQR may not stabilise it (Theorem 6.2, p. 9). | A check in `state.lqr()`: test detectability of (Q, A). Say which mode is unseen. |
| 2 | **Finite time and an end weight.** Landing a plane or a baking cycle is not "all time". The Riccati may blow up (p. 8, p. 24). | `state.lqr(until 5, end weight)` with a time-varying K, and a check that stops with the time it blew up. |
| 3 | **Linear equations instead of Riccati.** Carathéodory's field: n runs of a linear 2n system give all best paths. The discrete form, with A inverted once, is "almost never used" (p. 13 and note 23). | A second solver in packages/state for long, big, time-varying problems. The compiler picks and shows the pick. |

## Also noted

- Remark j (p. 42): the filter needs only n - p states, not n. A smaller filter, rarely used outside textbooks (later: Luenberger).
- Theorem 1 (p. 37): the conditional mean is best for **any** symmetric, growing loss, if the belief is symmetric. So squares are not the only reason. Gauss said the loss is a choice too (see gauss.md).
- Remark o (p. 43): "Why are observations and control dual quantities?" Still open, and a good question for the paper on one theory.
