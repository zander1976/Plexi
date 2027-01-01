# Heaviside: *Electromagnetic Theory*, the operator parts

Read 1 Jan 2027. PLAN 42.

**Source.** Oliver Heaviside, *Electromagnetic Theory*, Vol. II (1899). The scan and its text at archive.org, item `electromagnetict02heavrich`. Read from the original: the Preface, §§ 223–224, 241, 245, 280, 282. The text is OCR, so a few letters are wrong; the quotes below were checked against the sense.

## The gist

- Write the circuit as if every part were a plain resistor. Then put back each part's real "resistance operator" Z, a function of p = d/dt (§ 245).
- "Every R becomes a Z." The algebra is the same, so the answer on paper is the same (§ 245).
- That operator answer *is* the full answer. It holds the problem and its solution (§ 280, Preface).
- Turning it into numbers ("algebrisation") is a separate job. The expansion theorem does it: a sum over the roots of Z = 0, using dZ/dp (§ 282).
- Mathematics is experimental. Try, compare, and prove later (§§ 223, 280). He found p^½ 1 = 1/√(πt) by comparing with Fourier's answer (§ 241).

## Quotes

| § | He says |
|---|---|
| 245 | "work out the given problem as if the independent branches were mere resistances; then give to the Z's their actual functional expressions in terms of p" |
| 245 | put p = ni for a steady wave: then the answer is (a + bi) e. That is today's impedance with jω |
| 280 | the operational solution "contains within itself not only the full statement of the problem, but also its solution" |
| 280 | "It is the How, rather than the Why, with which we are mainly concerned in the first place" |
| 241 | the 1 is "that function of the time which is zero before and unity after t = 0": the step that now has his name |

## 3 ideas rarely used today

| Idea | Where | Today | What Plexi could offer |
|---|---|---|---|
| **Parts as operators, joined by plain algebra.** Series adds Z. Parallel adds 1/Z. Any net of coils, condensers and cables | § 245 | Taught for sine waves only (jω). Simulators build matrices instead, and you never see the formula | **a package**, `packages/circuits`: `z = resistor(10) + coil(0.2)`, `parallel(z, condenser(0.001))`. It gives a `packages/system` transfer function. Springs and dampers are the same (mass is a coil). So one word works for cars too |
| **The expansion theorem with dZ/dp.** The answer to a step is a sum over the roots of Z: e^(pt) / (p dZ/dp) | § 282 | Done by hand with partial fractions, or by `residue` in MATLAB | **a word**: the compiler already has slopes. `system.exactly` could use `d z(p) / d p` at each pole, so it also works when Z is not a polynomial (a cable has √p in it) |
| **Half and other fractional powers of p.** p^½ for heat, cables, batteries and tyres | §§ 241, Ch. VIII (Preface) | Rare outside research. "Fractional-order" control is a small field | **a package** and a word: `p^0.5` in a transfer function, stepped by Grünwald–Letnikov sums (a weighted sum of the past, an `each` over history). A battery or a brake pad model in one line |

One more that fits Plexi's own way: **his "experiment first" check.** He trusted an answer when two ways agreed (§ 241, § 280).

| Check | How in Plexi |
|---|---|
| The exact answer and the stepped answer agree | `system.exactly(10, 4)` and `system.pushed(10, 4)` already exist. Make it a `promises`, run on every test: they agree to so many digits, or the build says where they part |

## What Plexi already has

| Heaviside | Plexi |
|---|---|
| operator in p | `packages/system`: powers of s, up to s^8 |
| roots and partial fractions | `system.find_poles()`, `system.parts`, `system.exactly` |
| p = ni, steady waves | `system.shaken` (Bode) |
| step and impulse | `system.pushed`, `system.knocked` |

## What it lacks

- Building Z from parts. Today you type the polynomial by hand.
- Z that is not a polynomial: √p, e^(−p T) (a delay), a cable.
- Nets of parts with Kirchhoff's two laws (§ 245 eq. 40–44).

## Secondary

None used. The section titles come from the book's own table of contents.
