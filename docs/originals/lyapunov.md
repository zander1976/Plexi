# Lyapunov, 1892: The General Problem of the Stability of Motion

PLAN 42, reading 1. See docs/CLASSICS.md, "Reading the originals".

## What was read

| Source | Kind |
|---|---|
| A. M. Lyapunov, *The General Problem of the Stability of Motion*, tr. A. T. Fuller, Taylor & Francis, 1992 (also Int. J. Control 55(3), 1992) | the original, not read here: not free online |
| L. Hatvani, "Aleksandr Lyapunov, the man who created the modern theory of stability", EJQTDE 2019, No. 26, pp. 1–9 | secondary, read in full |
| Later work that names the ideas (Rumyantsev on partial stability, centre manifolds, Lyapunov exponents) | secondary, from memory |

**Plainly: this page is from secondary sources.** Chapter names are given. Section (§) numbers are not, because they could not be checked. Check them in Fuller before a paper cites them.

## The gist in 5 bullets

- A motion is **stable** if every small push at the start keeps it close for all time. **Asymptotically stable** if the push also dies away. He was the first to say this exactly (Chapter I; Hatvani p. 5–7).
- **First method:** look at the straight-line model near the motion. He gives each solution a **characteristic number**: how fast it grows or dies, like e^(-μt). This works for A(t) that changes in time too, not only fixed A (Chapter I; Hatvani p. 6).
- **Second, direct method:** find an energy-like V that is positive and only goes down along the motion. Then it is stable, and you never solve the equations. This is Dirichlet's proof for mechanics, made general (Hatvani p. 7).
- **Instability** has a theorem of its own. With it he proved the converse of Lagrange–Dirichlet for analytic potentials: no minimum, so unstable (Hatvani p. 7).
- **Critical cases:** a pole on the axis (zero, or a pure imaginary pair) means the straight line **says nothing**. The higher terms decide. He worked out these cases for steady motions (Chapter II) and for periodic motions (Chapter III) (Hatvani p. 6).

## What Plexi has today

| In Plexi | Where |
|---|---|
| Poles of A and `state.is_stable` | packages/state |
| x'P x from LQR, an energy that goes down: Lyapunov's proof for free | packages/state, docs/CONTROL.md |
| `promises d energy / dt <= 0`, proven by the compiler | PLAN 39a |

## 3 ideas in the original that are rarely used today

| # | Idea | Why it is dropped | What Plexi could offer |
|---|---|---|---|
| 1 | **Stable in some quantities, not all.** Lyapunov defines stability with respect to chosen functions of the state, not the whole state. Later called partial stability (Rumyantsev). | Textbooks teach stability of the whole x. Real goals are often only part of it: the pole stays up, the cart may drift. | A word: `stable in lean, lean'`. The check looks for a V that goes down in those numbers only. It reports which numbers it could not prove. |
| 2 | **Critical cases.** If a pole of the straight-line model is on the axis, the first method proves nothing. Nonlinear terms can make it stable or unstable. | Tools print "stable" or "unstable" from eigenvalues and never say "cannot tell". | A check: `state.find_poles()` gives three answers: stable, unstable, **undecided**. Undecided names the pole and asks for V or higher terms. The compiler warns if a proof uses a straight line with a pole near 0. |
| 3 | **Stability of a motion, not a point.** Characteristic numbers of the time-varying model along a path (today: Lyapunov exponents). "Frozen" eigenvalues of A(t) can all look stable while the motion grows. | Exponents are used in chaos papers, not in control or games. People freeze A(t) and take eigenvalues. | A package function: `stability.along(model, path)`. It takes the slopes of the model from the compiler along a lap, runs QR steps, and returns the exponents. A check warns when frozen eigenvalues are used for a time-varying model. |

## Also noted

- The instability theorem could be a promise too: `promises unstable` with a V that grows. Useful to prove a design is wrong, fast.
- Lyapunov had no way to find V. Finding one is "fortune and art" (Barbashin, in Hatvani p. 8). Plexi can search for V by optimisation and then prove it. This is PLAN 39a.

## Next

- Read the Fuller translation for the exact definition with the functions Q (Chapter I) and the critical cases (Chapter II). Fix § numbers here.
- Candidate PLAN items: `stable in` (idea 1), "undecided" poles (idea 2), `stability.along` (idea 3).
