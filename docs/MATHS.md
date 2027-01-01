# The maths of eleven videos, and what Plexi should take from them

Ben, 1 Jan 2027: "each of those videos had lots of advanced math in it ... think about how to add all of it into the language. its all stuff engineers need to use".

The transcripts could not be downloaded. This page is built from each video's public description and chapter list, from Ben's own notes while watching, and from his eight photos (derivatives, fractional derivatives, Stokes, a truss bridge). The maths is checked against public sources, listed at the end of each part.

**How to read a part.** Each topic has five short pieces:

1. **The idea**, in three sentences.
2. **Who uses it**, with one real problem.
3. **Plexi today**, with the files.
4. **What to add**: a type, a word, a package function or a check. Before and after code. "After" is a proposal: it does not run yet.
5. **Cost and value.** Cost is for *both* compilers (`python/compiler/` and `selfhost/`). Value is for engineers, games, stats and ML.

**A warning about the news.** Several videos report results from late 2026: a proof of the Riemann hypothesis checked in Lean, an anonymous proof of a large part of Langlands, and ω = 9/4 for matrix multiplication. We could not check these. The video descriptions themselves say "not peer reviewed" or "the Clay Institute has not awarded the prize". Nothing on this page depends on them being true.

**Ben's two questions, short answers** (the long ones are parts 10 and 11):

| Question | Answer |
|---|---|
| Is there work that joins continuous and discrete? | Yes, a lot. Time-scale calculus (one derivative for smooth time, steps and q-steps), the calculus of finite differences, the Boolean derivative, and discrete exterior calculus. Part 11 puts them under one `d`. |
| Can partial derivatives ignore holes? | Holes of zero size, yes: a partial only looks along one line, and a weak derivative ignores points and lines where nothing is defined. A jump, no: it becomes a spike. Part 10. |

| # | Topic | From | Value for Plexi |
|---|---|---|---|
| 1 | Primes as waves, zeta, Fermat | 9VXY7mM7lFs, notes | medium |
| 2 | Tensors and the cost of multiplying tables | 2X8vXQYtyig | medium |
| 3 | Langlands and adeles | 9A9Y6ix3pGk, ygWL7FNsMDI | low (small pieces: medium) |
| 4 | The 17 branches, category theory, topology | nx6wqxmvd64, notes | a checklist |
| 5 | Discrete maths, modular numbers, NAND | H0Jt6AF6q9c | **high** |
| 6 | Hypercomplex numbers, all of them | ZKHfebkBI-k | **high** |
| 7 | Many kinds of derivative | 7TRekf-eOTY, photos 1 to 4 | **high** |
| 8 | Fractional derivatives, with memory | photos 6 and 7 | **high** (tyres, batteries) |
| 9 | Slopes on logic gates (Ben's idea) | notes | **high** |
| 10 | "It doesn't have to behave", and holes (Ben's idea) | notes | **high** |
| 11 | **One `d` for every kind of variable** | notes, the questions | **high** |
| 12 | Stokes, meshes, the finite element method | photos 5 and 8 | medium to high |
| 13 | p-adic numbers, 2-adic, the strong triangle | notes | medium (2-adic: high) |
| 14 | AI and proofs, Lean | PFJg8_-cTds, 9VXY7mM7lFs | **high** |
| 15 | JEPA and world models | mZ540swqZSs | **high** |
| 16 | Quant finance | CsoeQ8NX6uM | **high** |

---

## 1. Primes as waves: zeta, the explicit formula, Fermat

Video: *9VXY7mM7lFs*. Notes: "primes and zeta", "Fermat".

**The idea.**
- Count the primes up to x and you get a staircase. Riemann (1859) showed it is a smooth curve plus a sum of waves, one for each zero ρ of the zeta function: ψ(x) = x − Σ x^ρ / ρ − log 2π − ½ log(1 − x⁻²) (von Mangoldt, 1895).
- The Riemann hypothesis says every zero has real part ½, so no wave grows faster than √x.
- Fermat left two famous things. The *last theorem* (no aⁿ + bⁿ = cⁿ for n > 2; Wiles, 1995) is pure maths. The *little theorem* (a^p = a in boxes of p) is in every phone: prime tests and RSA.

**Who uses it.** The Riemann hypothesis and the last theorem: nobody outside number theory. Honest. The *tools* are everywhere: "jumpy thing = smooth part + waves" is Fourier. One real problem: a hash of the game state both players agree on (`packages/duet`) wants a big prime and fast power mod p.

**Plexi today.** `packages/waves/waves.plexi` (FFT, filters), `packages/complex/complex.plexi`; `int`, `int64`, `rest(k, n)`, bits with `has`, `with`, `without` (REFERENCE, Rules). No primes, gcd or power mod p (`grep -r sieve packages` finds nothing).

**What to add.** In `packages/numbers`: `primes_below`, `gcd`, `power_mod`, `is_prime` (Miller-Rabin, exact for int64). `examples/primewaves`: the staircase rebuilt from 100 zeros, each x a row on the GPU. A video to watch.

```plexi
// before
def is_prime(int n) -> bool {
    out = n > 1
    count k from 2 to n - 1 { when rest(n, k) == 0 { out = false } }
    return out
}
```
```plexi
// after (proposed)
each flags as f at n { f = numbers.is_prime(n) }
g = numbers.gcd(84, 36)                          // 12
h = numbers.power_mod(7, 560, 561)               // Fermat's little theorem, exact in int64
```

**Cost** low. **Value** medium.

Sources: [Riemann hypothesis](https://en.wikipedia.org/wiki/Riemann_hypothesis); [Explicit formulae](https://en.wikipedia.org/wiki/Explicit_formulae_for_L-functions); [A computational history of primes and zeros, arXiv 1810.05244](https://arxiv.org/abs/1810.05244); [Fermat's little theorem](https://en.wikipedia.org/wiki/Fermat%27s_little_theorem); [Miller-Rabin](https://en.wikipedia.org/wiki/Miller%E2%80%93Rabin_primality_test).

---

## 2. Tensors, and the cost of multiplying tables

Video: *2X8vXQYtyig*.

**The idea.**
- Multiplying two n by n tables the school way is n³ multiplies. Strassen (1969) did 2 by 2 with 7, so n^2.81.
- The best exponent ω is the *rank* of one tensor: how few simple pieces it splits into. Published: ω < 2.371339 (Alman and others, 2024), then 2.371177 (2026, with AlphaEvolve). The video reports a claim of 9/4; unchecked.
- The record methods win only for astronomically big n. Real speed comes from caches and the GPU.

**Who uses it.** Every layer of a net is a table times a table; the record exponents, nobody. One real problem: a low-rank copy (W ≈ U V) makes a net smaller and faster (SVD compression, LoRA).

**Plexi today.** `packages/matrix`, `packages/linear` (with **svd**). One order for sums (README). No low rank; no tensor type (NEXT 2).

**What to add.** `linear.low_rank(a, rows, cols, r)` (Eckart-Young, with what was lost); Strassen for big doubles, picked by size and shown.

```plexi
// after (proposed)
small = linear.low_rank(w, 512, 512, 32)
each out as o at k { o = matrix.times_at(small.u, matrix.times(small.v, x), 512, 32, k) }   // 8 times fewer multiplies
```

**Cost** low. **Value** medium.

Sources: [Complexity of matrix multiplication](https://en.wikipedia.org/wiki/Computational_complexity_of_matrix_multiplication); [arXiv 2404.16349](https://arxiv.org/abs/2404.16349); [arXiv 2608.16884](https://arxiv.org/abs/2608.16884); [Low-rank approximation](https://en.wikipedia.org/wiki/Low-rank_approximation).

---

## 3. Langlands and adeles

Videos: *9A9Y6ix3pGk*, *ygWL7FNsMDI*. Notes: "adeles", "Langlands".

**The idea.**
- Some counting questions ("how many cube sizes leave 2 over, in a box of p") follow a hidden wave: a *modular form*, a function with a symmetry. Its coefficients answer the count for every prime at once (the video's form is η(6z)η(18z), in the LMFDB).
- Langlands (1967) guessed this is always so: number puzzles (Galois representations) and symmetric waves (automorphic forms) are two views of one thing.
- The *adeles* are its stage: the real numbers and every p-adic number (part 13) side by side, so all primes are looked at together.

**Who uses it.** Honest: no engineer needs Langlands or adeles. The small pieces *are* used: **Fourier on a group** (waves that respect a symmetry: CLASSICS big thread 5), the **Chinese remainder theorem** (keep a number as remainders by a few primes: residue number systems in DSP hardware), and the **number-theoretic transform** (an FFT in boxes of p, no rounding). One real problem: a long filter that gives the same whole numbers on every machine, with no float rules.

**Plexi today.** `packages/waves` is the FFT on a circle, in floats. Nothing on other groups, no `mod p`.

**What to add.** `mod p` numbers (part 5), `waves.exact_times` (NTT), `numbers.from_remainders` (CRT), and a page "Fourier on a group".

```plexi
// after (proposed)
memory { a = 1024 int mod 998244353, b = 1024 int mod 998244353 }
c = waves.exact_times(a, b)             // no rounding, every machine the same
```

**Cost** medium. **Value** low for Langlands; medium for NTT and CRT.

Sources: [Langlands program](https://en.wikipedia.org/wiki/Langlands_program); [Adele ring](https://en.wikipedia.org/wiki/Adele_ring); [LMFDB 108.1.c.a](https://www.lmfdb.org/ModularForm/GL2/Q/holomorphic/108/1/c/a/); [Quanta, a Rosetta stone](https://www.quantamagazine.org/a-rosetta-stone-for-mathematics-20240506/); [Residue number system](https://en.wikipedia.org/wiki/Residue_number_system); [NTT](https://en.wikipedia.org/wiki/Discrete_Fourier_transform_over_a_ring).

---

## 4. The 17 branches, category theory, topology

Video: *nx6wqxmvd64*. A map, so here is where each branch lives in Plexi.

| Branch | Plexi today | Gap | Part |
|---|---|---|---|
| Arithmetic | int, int64, float, double, `bits 8/2`, units | `mod p`, the 2-adic view | 5, 13 |
| Algebra | functions, `lowest`, Newton by slopes | polynomial roots | — |
| Geometry | `packages/space`, `vec3`, `mat4` | rotations (PLAN 41), poses | 6 |
| Trigonometry | `packages/maths`, `space.sine` in turns | angle units | 6 |
| Calculus | `d f / d x`, `area(...)`, `packages/calculus` | discrete, fractional, holes | 7 to 11 |
| Differential equations | `each ... for`, `ode`, `energy` | noise steps, memory | 8, 16 |
| Linear algebra | `linear`, `matrix`, `state` | low rank, tables with sides | 2 |
| Probability, statistics | `chance`, `bayes`, `stats`, `fit`, `judge` | backtest honesty | 16 |
| Combinatorics | nothing | `choose`, `each permutation` | 5 |
| Graph theory | nothing | `packages/graphs` | 5 |
| Number theory | `rest(k, n)` | gcd, power mod, primes | 1, 5 |
| Game theory | `examples/lab`, `tictactoe` | regret matching | — |
| Topology | nothing | counting holes in meshes | below, 12 |
| Abstract algebra | complex, gates | hypercomplex, `mod p` | 5, 6 |
| Set theory, logic | bits as sets, `promises`, z3 | `for all` | 14 |
| Category theory | nothing | see below | — |

**Category theory.** It studies things only by their arrows and how arrows compose. Honest: little direct use for an engineer. The piece that matters is "things compose": the slope of f after g is the slope of f times the slope of g, which is exactly what the compiler's reverse mode does (Elliott, "The simple essence of automatic differentiation", in docs/VIDEOS.md). Plexi's functions, layouts and units compose already. A page, no feature.

**Topology.** The maths of what stays the same when you bend without tearing: a mug is a donut, because both have one hole. The useful piece: **count the holes of a mesh**. For a closed mesh, points − edges + faces = 2 − 2 × holes (Euler). A game level or a 3D print with a wrong count has a crack. And the holes are exactly what the discrete `d` of part 12 cannot see (homology), so topology and Ben's "holes" meet there. Add `mesh.holes()` as a check. Persistent homology (shapes in data): low value for now.

Sources: [Category theory](https://en.wikipedia.org/wiki/Category_theory); [Elliott, arXiv 1804.00746](https://arxiv.org/abs/1804.00746); [Euler characteristic](https://en.wikipedia.org/wiki/Euler_characteristic); [Homology](https://en.wikipedia.org/wiki/Homology_(mathematics)); [regret matching, Hart and Mas-Colell 2000](https://doi.org/10.1111/1468-0262.00153).

---

## 5. Discrete maths: logic, NAND, sets, graphs, counting, modular numbers

Video: *H0Jt6AF6q9c*. Notes: "discrete maths and modular arithmetic", "NAND".

**The idea.**
- Maths of things you can count: true and false, sets, whole numbers, networks of points and lines.
- Its tools: truth tables, "for all" and "there is", counting without listing, induction, remainders ("in boxes of p").
- NAND alone builds every other gate (Sheffer, 1913). So every circuit, and every gate net, is NANDs in the end.

**Who uses it.**

| Piece | One problem |
|---|---|
| Logic, NAND | a controller as gates, checked on every input |
| Sets | "in group A and not in B" over 1M rows (SPSS filters) |
| Graphs | a monster finds the shortest way through a level |
| Counting | how many ways to pick 5 of 40 (exact tests) |
| Modular numbers | a hash both players agree on (`duet`) |
| Recurrences | y(k) = a y(k−1) + b u(k): a low-pass filter |
| Big O | 1,000 monsters checking each other is 1,000,000 checks (`packages/crowd` fixes it) |

**Plexi today.** Bits: `has`, `with`, `without`, `both_bits`, `different_bits`, `shifted`, only 32: "an `int64` has no bits" (REFERENCE, Networks of gates). `packages/gates` with `check_all`. No graphs, `choose`, `mod p` or bit count.

**What to add.**
1. `ones(x)` (popcount), and the bit words for `int64`: the inner loop of comparing bit embeddings.
2. `int mod p`: + − * in boxes of p; `inverse`, `power_mod`.
3. `packages/graphs`: Dijkstra, A*, breadth first, topological order, spanning tree, max flow; one search per row.
4. `choose(n, k)`, `log_choose`, `each permutation of 8 as p`.
5. `gates.as_nand()`: a snapped net as NANDs only, for Verilog.

```plexi
// before: 64 bits are two ints and a loop of 32
def distance(int a0, int a1, int b0, int b1) -> int {
    out = 0
    count k below 32 {
        when different_bits(a0, b0) has bit(k) { out = out + 1 }
        when different_bits(a1, b1) has bit(k) { out = out + 1 }
    }
    return out
}
```
```plexi
// after (proposed)
def distance(int64 a, int64 b) -> int { return ones(different_bits(a, b)) }      // one instruction
graphs.shortest(roads, start, into ways)
n = choose(40, 5)                                                                 // 658008
```

**Cost** low for 1, 4, 5; medium for 2 and 3. **Value** high.

Sources: Rosen, *Discrete Mathematics and Its Applications*; [Sheffer stroke](https://en.wikipedia.org/wiki/Sheffer_stroke); [Dijkstra 1959](https://doi.org/10.1007/BF01386390); [Hamming weight](https://en.wikipedia.org/wiki/Hamming_weight).

---

## 6. Hypercomplex numbers: all of them

Video: *ZKHfebkBI-k*. Notes: polar form; epsilon and dual numbers; "q rotate and slide"; split-complex; Clifford; octonions, in physics too; biquaternions and Maxwell; spinors; Grassmann; sedenions; tessarines; split-octonions; hyperbolic quaternions.

**The idea.**
- Add new "directions" with a rule for squaring them: i² = −1 turns (complex), j² = +1 stretches (split-complex), ε² = 0 carries a slope (dual).
- Each doubling (Cayley-Dickson) loses a rule: complex loses order, quaternions lose ab = ba, octonions lose (ab)c = a(bc), sedenions get zero divisors (two non-zero numbers that multiply to 0). Hurwitz (1898): only 1, 2, 4 and 8 dimensions divide nicely.
- Clifford (geometric) algebra makes one algebra for any space, and most others are pieces of it. In 3D projective geometric algebra (PGA) one number, a *motor*, is a turn and a move.

| Number | Rule | One problem | Value |
|---|---|---|---|
| Complex, polar form | i² = −1; z = r e^(iθ): times multiplies lengths, adds angles | poles of a system; the FFT; PLAN 43 | **high** |
| Dual numbers | ε² = 0: f(x + ε) = f(x) + f′(x) ε | forward slopes with no limit taken | **high** |
| Split-complex | j² = +1 | a Lorentz boost; hyperbolic angles | low: a page |
| Quaternions, "q rotate" | v′ = q v q* | no gimbal lock: drones, the car's IMU | **high** (PLAN 41) |
| Slerp, "slide" | the shortest arc from q to r | smooth cameras and animation | **high** |
| Spinors | q and −q are one turn; q comes back after 720° | slerp must take the short way (if q·r < 0, use −r): a classic bug | **high**, as a check |
| Dual quaternions, PGA motors | turn and move in one | robot arms; skinning without the "candy wrapper" | **high** |
| Clifford / geometric algebra | one product for dot and cross | graphics and robotics in one language | medium |
| Biquaternions, Maxwell | complex quaternions | Maxwell's four equations as one, ∇F = J (spacetime algebra) | low: a page |
| Tessarines | 4D, ab = ba, zero divisors | some signal papers | low |
| Hyperbolic quaternions | Macfarlane 1891, not associative | history | none |
| Octonions, split-octonions | 8D, not associative | string theory, G2 | none (honest) |
| Sedenions | 16D, zero divisors | none | a lesson in what breaks |
| Grassmann numbers | θ² = 0, θη = −ηθ | fermions; the wedge product of part 12 | low |

**Plexi today.** `packages/complex` (a layout; "one that is part of the language with + and *, is not there yet"); `packages/space` (`vec3`, `mat4`, `turned`); no quaternion (`grep -ri quaternion packages` finds nothing); PLAN 41 not begun; slopes are reverse mode only.

**What to add.** `complex` and `dual` as numbers with `+ − * /` (needs NEXT 13); PLAN 41's `rotation` with the spinor check in `blend`; `pose` (a motor) with slopes on SE(3); a warning when order matters.

```plexi
// before
z = complex(1, 2)
w = z.times(z).plus(complex.turned(0.5))
```
```plexi
// after (proposed)
z = 1 + 2i
w = z * z + exp(0.5i)
v2 = rotation(from_axis(up, 30 deg)) * v             // q v q*, said once
tip = pose(q, vec3(1, 0, 0) m) * elbow * wrist * vec3(0, 0.2, 0) m
s = d cost(dual 3) / d damper                        // forward, with ε² = 0
```

**Cost** medium. **Value** high.

Sources: [Cayley-Dickson](https://en.wikipedia.org/wiki/Cayley%E2%80%93Dickson_construction); [Hurwitz's theorem](https://en.wikipedia.org/wiki/Hurwitz%27s_theorem_(composition_algebras)); [AD with dual numbers](https://en.wikipedia.org/wiki/Automatic_differentiation#Automatic_differentiation_using_dual_numbers); [Split-complex](https://en.wikipedia.org/wiki/Split-complex_number); [Tessarine](https://en.wikipedia.org/wiki/Tessarine); [Hyperbolic quaternion](https://en.wikipedia.org/wiki/Hyperbolic_quaternion); [Biquaternion](https://en.wikipedia.org/wiki/Biquaternion); [Spacetime algebra](https://en.wikipedia.org/wiki/Spacetime_algebra); [Gunn, PGA, arXiv 1901.05873](https://arxiv.org/abs/1901.05873); [Dorst and De Keninck, May the Forque Be with You](https://bivector.net/PGADYN.html); [Sola, micro Lie theory, arXiv 1812.01537](https://arxiv.org/abs/1812.01537); [Kavan and others 2007](https://doi.org/10.1145/1230100.1230107); [Grassmann number](https://en.wikipedia.org/wiki/Grassmann_number).

---

## 7. Many kinds of derivative

Video: *7TRekf-eOTY*. Notes: limits, partial derivatives, gradient, Taylor series, finite differences, quantum calculus, delta derivative, weak derivative. Photos 1 to 4.

**The idea.**
- A derivative is "how much does this change when that changes a little". Each kind changes "a little": a limit, one whole step (Δ), a step that *multiplies* (q), a half step (fractional, part 8), or no step at all (dual numbers).
- The discrete kinds have the same rules (photos 1 and 2). Δf(x) = f(x+1) − f(x); falling powers x^(3 falling) = x(x−1)(x−2) give Δ x^(n falling) = n x^(n−1 falling), like d xⁿ/dx = n xⁿ⁻¹. The area becomes a sum from a to b−1, and the product rule becomes Δ(fg) = Δf · g + Ef · Δg, with the shift E f(x) = f(x+1).
- The q-derivative (photos 3 and 4): D_q f(x) = (f(qx) − f(x)) / (qx − x), D_q xⁿ = [n]_q xⁿ⁻¹ with [n]_q = 1 + q + … + q^(n−1). At q = 1, [5]_q = 5: the ordinary rule comes back. And Taylor ties steps and slopes together: f(x+h) = Σ hⁿ/n! f⁽ⁿ⁾(x), which is E = e^(hD).

| Kind | One problem |
|---|---|
| Limit, partial, gradient | `d cost / d damper`; `d mistake / d w` for a net |
| Higher order, Taylor | Newton's steps; linearising for LQR; the error of a step |
| Finite difference Δ, falling powers, sums | sensors every 10 ms; Σ k² exactly; checking the compiler's slopes |
| The shift E | a digital filter is a polynomial in E (the z-transform) |
| q-derivative | steps that grow by a factor: octaves, log-spaced samples, prices in % |
| Delta (time-scale) derivative | a controller with uneven samples (part 11) |
| Vector: grad, curl, div | heat on a brake disc, air over a wing (part 12) |
| Weak, subgradient | a tyre leaving the road; ReLU and max (part 10) |
| Fractional | tyres, batteries, dampers with memory (part 8) |
| Exterior | Stokes exact on meshes (part 12) |
| Derivation, arithmetic derivative | the compiler's own rules; p′ = 1 is a toy (OEIS A003415) |

**Plexi today.** Leibniz slopes, `d2`, vec3 slopes, Jacobians by `d rates(y, t, i) / d y.j` (REFERENCE, "The slope of a function"); `area(...)`; Runge-Kutta in `each ... for`; `packages/calculus` (`change_at`, `twice_at`, `add_up`). Nothing for Δ as a word, E, falling powers, q, or a slope check.

**What to add.** `check d f(x) / d x` (the compiler's slope against a central difference); `calculus.falling`, `sum_of` exact for polynomials; `q_number`; `taylor(f, x, n)` from the compiler's `d2`, `d3`. The rest of the table is parts 8 to 12.

```plexi
// before
s = d cost(3) / d damper
f = (cost(3.001) - cost(2.999)) / 0.002
when without_sign(s - f) > 0.001 { stop "slope looks wrong" }
```
```plexi
// after (proposed)
check d cost(3) / d damper                           // "compiler 5.889, steps 5.889, 6 digits agree"
total = calculus.sum_of(k * k for k from 0 to 99)     // 328350, exactly, by falling powers
model = taylor(car.next(x, kappa), x, 2)              // value, Jacobian, Hessian
```

**Cost** low (ordinary Plexi written by the compiler, like `area`). **Value** high.

Sources: [Falling factorials](https://en.wikipedia.org/wiki/Falling_and_rising_factorials); [Calculus of finite differences](https://en.wikipedia.org/wiki/Finite_difference#Calculus_of_finite_differences); [Shift operator](https://en.wikipedia.org/wiki/Shift_operator); Boole, *A Treatise on the Calculus of Finite Differences* (1860); Graham, Knuth and Patashnik, *Concrete Mathematics*, ch. 2; [q-derivative](https://en.wikipedia.org/wiki/Q-derivative); Kac and Cheung, *Quantum Calculus* (2002); [Arithmetic derivative, OEIS A003415](https://oeis.org/A003415).

---

## 8. Fractional derivatives, with memory

Photos 6 and 7. Notes: "integration is a negative derivative, same line".

**The idea.**
- The orders of a derivative lie on one line: 1 is the slope, 2 the slope of the slope, 0 the function, and −1 the area. Ben's note is right: **integration is the derivative of order −1**. Fractional calculus fills in the line between, like order ½.
- A fractional derivative **has memory**: the whole past counts, the near past most. Riemann-Liouville (photo 7), for 0 < α < 1: D^α f(t) = 1/Γ(1−α) · d/dt ∫₀ᵗ f(s) / (t−s)^α ds. The weight 1/(t−s)^α is large for the recent past and fades, but never to zero.
- For samples every h seconds, Grünwald-Letnikov is a plain sum over the past: D^α f(t) ≈ h^(−α) Σₖ wₖ f(t − k h), with w₀ = 1 and wₖ = wₖ₋₁ (1 − (α+1)/k). At α = 1 it is (f(t) − f(t−h))/h; at α = −1 all weights are 1, a running sum: the area. One formula, the whole line.

**The family (photo 6).**

| Name | What is different | Use it for |
|---|---|---|
| Grünwald-Letnikov | a sum over past samples | **samples**: sensors, tapes. Our default |
| Riemann-Liouville | integral first, then the slope | maths; odd starting values |
| Caputo | slope first, then the integral | **ODEs**: starts from the real place and speed |
| Riesz, Weyl | both sides, or from the far past | space (fractional diffusion), waves |
| Hadamard, Erdélyi-Kober, Katugampola | a log or a power of time | scaling laws |
| Marchaud, Hilfer | in between the others | maths |
| Caputo-Fabrizio, Atangana-Baleanu | a kernel with no spike | popular since 2015; honest: some say these are not true fractional derivatives (Ortigueira and Machado) |

For smooth functions Grünwald-Letnikov, Riemann-Liouville and Caputo agree up to starting terms. So Plexi needs two: Grünwald-Letnikov for samples, Caputo for ODEs. The others are a page.

**Who uses it.**
- **Tyres and rubber**: rubber remembers how it was stretched. Fractional models fit tyre and damper data with few numbers.
- **Batteries**: a real cell's impedance goes like (iω)^α, not like a capacitor ("constant phase element", Warburg diffusion). A fractional model gives a better state of charge.
- **Viscoelastic dampers**: Bagley and Torvik (1983), fractional Kelvin-Voigt models for polymer dampers in buildings and cars.
- **Control**: fractional PID, PI^λ D^μ (Podlubny, 1999); CRONE (Oustaloup).
- One real problem for Ben: a tyre whose grip fades as it heats is a memory; a fractional term can learn it from a tape with two numbers.

**Plexi today.** Nothing fractional. But the pieces are here: `packages/calculus` works on sampled rows, `each` rows run at once, and a tape keeps the past (REFERENCE, "Keep everything on a tape"). Slopes through the weights give `d mistake / d alpha` for fitting α.

**What to add.**
1. `calculus.fractional_at(xs, step, alpha, i)`: Grünwald-Letnikov, with a *short memory* option (keep the last L samples, Podlubny's rule: a ring of fixed size, no heap, so it fits firmware).
2. The order on the same line as `d2`: `d0.5 charge / dt0.5`, and `d-1 v / dt-1` is the area. Caputo inside `each ... for`, with the history the compiler keeps.
3. `system.fractional_pid(kp, ki, lambda, kd, mu)`, and a fit of α in `packages/fit`.

```plexi
// before: memory by hand, one weight at a time
total = 0.0
w = 1.0
count k below 200 {
    total = total + w * charge.(i - k)
    w = w * (1 - (0.5 + 1) / (k + 1))
}
half = total / root(0.01)
```
```plexi
// after (proposed)
half = calculus.fractional_at(charge, 0.01, 0.5, i)           // order 0.5, the whole past
each cells as c for 0.01 s {
    d0.5 c.stress / dt0.5 = c.stiffness * c.stretch             // a rubber bush with memory (Caputo)
}
far = d-1 speed / dt-1                                         // order -1: how far it went. Same line
alpha = fit.best.alpha                                         // the order, fitted from a tape
```

**Cost** low for 1 and 3 (a package); medium for 2 (the compiler keeps the history of each row, in both). **Value** high: the car, batteries, firmware.

Sources: [Grünwald-Letnikov](https://en.wikipedia.org/wiki/Gr%C3%BCnwald%E2%80%93Letnikov_derivative); [MathWorld](https://mathworld.wolfram.com/Grunwald-LetnikovFractionalDerivative.html); [Riemann-Liouville integral](https://en.wikipedia.org/wiki/Riemann%E2%80%93Liouville_integral); [Caputo derivative (Fractional calculus)](https://en.wikipedia.org/wiki/Fractional_calculus); Podlubny, *Fractional Differential Equations* (1999); [Bagley and Torvik 1983, J. Rheology](https://doi.org/10.1122/1.549724); [Constant phase element](https://en.wikipedia.org/wiki/Constant_phase_element); [Fractional-order control](https://en.wikipedia.org/wiki/Fractional-order_control); [GL with fixed memory, arXiv 1304.0616](https://arxiv.org/abs/1304.0616); Ortigueira and Machado, "What is a fractional derivative?", J. Comput. Phys. 293 (2015).

---

## 9. Slopes on logic gates (Ben's idea)

Notes: "partial derivatives on logic operators".

**The idea.**
- This exists, and it is old: the **Boolean derivative** (Boolean difference). For a function of bits, ∂f/∂x = f(x = 0) xor f(x = 1): 1 exactly when flipping x flips the answer.
- It is the ordinary difference, f(x+1) − f(x), done in the two-number world GF(2), where 1 + 1 = 0 and − is xor. So it is Δ of part 7 for bits.
- It began with Reed and Muller (1954, error-correcting codes) and became a theory with Akers (1959). For and, ∂(a and b)/∂a = b. For xor, always 1. For or, not b.

**Who uses it.** Chip testing: which faults the outputs can see (Sellers, Hsiao and Bearnson, 1968). Cryptography: how much one bit changes a hash (the avalanche test). One real problem for us: in a trained gate net, which gates does this answer need? Those with ∂vote/∂gate = 1. The rest can go.

**A finding.** `packages/gates` softens a gate into a sum of 1, a, b and ab (REFERENCE: "xor `a + b - 2 a b`"): the multilinear extension. Its ordinary slope at a 0/1 corner is f(a=1) − f(a=0), which is −1, 0 or 1. **Its size is exactly the Boolean derivative.** For xor, d/da (a + b − 2ab) = 1 − 2b: ±1, never 0. So the soft net already knows the exact bit slope at every corner; softening only adds the steps *in between*.

**Can it replace softening?** Partly. Worth an experiment (PLAN 47, 61):
- One gate's bit slope is cheap. Through a whole net it is not a simple product, because two flips on two paths can cancel. The exact way is to flip and look: run the net again with one gate flipped, 64 rows in an int64, `each` over gates. Fast for small nets.
- It says *which* bit matters, not *how much* to move, because a gate kind is one of 16, not a number. So learning becomes a search: at a wrong row, change a gate whose slope is 1 to a kind that fixes it, and keep it if the batch gets better. Close to Tsetlin machines (in `examples/gatenet`: 93%, no slopes).
- The test: soft-then-snap (today), exact bit slopes with a search, and Tsetlin, on the same digits, same bits.

**Plexi today.** `packages/gates` (soft, Adam, `sharpen`, `snap`, `check_all`). REFERENCE: a slope "goes by a float, a double, a vec3 or a vec4"; `x > 3` has no slope. A bool has none today.

**What to add.** A slope by a bool is the Boolean derivative (part 11 makes this one rule).

```plexi
// before: flip by hand
flipped = vote(true, b, c) != vote(false, b, c)
```
```plexi
// after (proposed)
def vote(bool a, bool b, bool c) -> bool { return (a and b) or c }
s = d vote(a, b, c) / d a                      // a bool: b and not c
each gates as g at k { g.matters = d gates.answer(row) / d gates.out.k }
gates.learn_by_flips(sense, kind_of, rows, step)      // search by exact bit slopes, no softening
```

**Cost** low for the word (two calls and a xor, ordinary Plexi, both compilers); medium for `learn_by_flips`. **Value** high: gates that learn by exact slopes.

Sources: [Boolean differential calculus](https://en.wikipedia.org/wiki/Boolean_differential_calculus); [Encyclopedia of Mathematics](https://encyclopediaofmath.org/wiki/Boolean_differential_calculus); [Akers 1959, DOI 10.1137/0107041](https://doi.org/10.1137/0107041); Reed 1954, IRE Trans. Information Theory; [Rudeanu, survey](https://www.maths.tcd.ie/EMIS/journals/ASUO/mathematics/pdf17/RUDEANU-boolederiv.pdf); Steinbach and Posthoff, *Boolean Differential Calculus* (2017); [Petersen and others, arXiv 2210.08277](https://arxiv.org/abs/2210.08277); [Granmo, Tsetlin machine, arXiv 1804.01508](https://arxiv.org/abs/1804.01508).

---

## 10. "It doesn't have to behave", and holes (Ben's idea)

Notes: "It doesn't have to behave, so maybe that's the answer". Question: "partial derivatives can ignore holes it seems?"

**The idea.**
- The usual derivative wants a smooth function. Many in part 7 do not: Δ needs two values, D_q needs f at x and qx, a weak derivative only needs f to be added up, a subgradient only needs a corner to have sides, the Boolean derivative only needs two bits.
- So where the usual slope does not exist, the compiler need not give up or guess. It can use one of these, and **say which**.
- **Can partials ignore holes?** Partly, and this is the careful answer:
  - A partial only looks along *one line*. A hole that is not on that line is never seen. That is why a function can have every partial at a point and still not be smooth there (f = xy / (x² + y²) at 0: both partials are 0, yet f jumps).
  - A weak derivative ignores any hole of *zero size* (a point, a line): it is defined "almost everywhere", by what the function adds up to.
  - A *jump* is not ignored: its weak derivative is a spike (δ) of the jump's height. That spike is real, an impulse.
  - The danger: ignoring can hide the thing that matters. A step's slope is 0 everywhere except the jump, so a plain slope says "nothing to learn". That is exactly why gates cannot be learned by plain slopes, and why part 9 matters.

**Who uses it.** ML: ReLU and max (PyTorch quietly takes a side); quantized nets use "straight-through", a guess that works. Physics and games: contacts, a tyre leaving the road, a switch. Control: bang-bang, saturation. One real problem: `examples/equilibrium`'s net "stuck at 0.25" (PLAN 62) may be a slope of 0 at a hole.

**Plexi today.** REFERENCE: "exactly on a corner you get the slope of the side that it takes"; "`as_int(x)` jumps, so it has no slope. Neither has `x > 3`"; "In `when x < 0 { x = 0 }` the slope is 0 as soon as x is 0." PLAN 62 asks for one rule, shown.

**What to add.** One rule, a name for each way, picked and shown:

| Where | What the compiler says | Rule |
|---|---|---|
| Smooth | the slope | ordinary |
| A corner (abs, max, `when`) | "left −1, right 1, took 1" | one-sided; `at corner middle` is a subgradient |
| A hole off the line | nothing: a partial does not see it | partial |
| A jump | "a jump of 1 at 0: slope 0, spike 1 there" | weak: the spike goes to `area` or an impulse |
| A cast, a round | "no slope; `as straight` passes it through" | straight-through, asked by name |
| A bool | the Boolean derivative | part 9 |

```plexi
// before: silent
s = d relu(0) / d x                               // 1, and nobody knows why
```
```plexi
// after (proposed)
s = d relu(0) / d x                               // note: "a corner at 0: left 0, right 1, took right"
s = d relu(0) / d x at corner middle              // 0.5, a subgradient, on purpose
q = d snap_to_grid(x) / d x as straight           // 1, straight-through, on purpose
hit = d bounce(t) / dt weak                       // the jump becomes an impulse of known size
```

**Cost** medium (both slope writers find corners and jumps: `python/compiler/leibniz.py`, `slopes.py`; `selfhost/leibniz.plexi`, `slopes.plexi`). **Value** high: PLAN 62, and honest slopes through games and physics.

Sources: [Weak derivative](https://en.wikipedia.org/wiki/Weak_derivative); [Partial derivative, the xy/(x²+y²) example](https://en.wikipedia.org/wiki/Partial_derivative); [Clarke, *Optimization and Nonsmooth Analysis* (1983)](https://doi.org/10.1137/1.9781611971309); [straight-through estimator, arXiv 1308.3432](https://arxiv.org/abs/1308.3432); [Distribution (mathematics)](https://en.wikipedia.org/wiki/Distribution_(mathematics)).

---

## 11. One `d` for every kind of variable

Ben: "it seems like we are getting closer to having stuff that all works together like the logic gates and how they are un differentiable but there is some work about unifying continuous and discrete."

**The idea.**
- Every derivative in parts 7 to 10 is the same sentence: **(f at the next place − f here) / (the next place − here)**. Only "the next place" changes with the kind of variable.
- Time-scale calculus (Hilger, 1988) says this exactly. Take any set of times T. σ(t) is the next time, μ(t) = σ(t) − t the gap. The delta derivative is f^Δ(t) = (f(σ(t)) − f(t)) / μ(t), and where the gap is 0, the limit. On the real line it is d/dt, on the whole numbers it is Δ, on 1, q, q², … it is D_q. One theory, and its theorems hold for all of them at once.
- Bits fit the same sentence in GF(2): the next bit is x + 1 = not x, the gap is 1, and − is xor. That is the Boolean derivative. And on a mesh, "the next place" is the boundary: the discrete exterior derivative of part 12.

**The proposal: one `d`, meaning the right thing by the kind.**

| Kind of variable | `d f / d x` means | Next place | Old name |
|---|---|---|---|
| `float`, `double` | the limit, as today | x + h, h → 0 | d/dx |
| `int` | f(x + 1) − f(x) | x + 1 | Δ, finite difference |
| `bool`, bits | f(x false) xor f(x true) | not x | Boolean derivative |
| on a q-grid (`every ×1.01`) | (f(qx) − f(x)) / (qx − x) | q x | D_q, quantum calculus |
| on a time scale (samples with gaps) | (f(next) − f(now)) / gap | the next sample | delta derivative |
| on a mesh (points, edges, faces) | the boundary sum | the edge's ends | exterior d (part 12) |
| with an order (`d0.5`) | a weighted sum over the past | all of the past | fractional (part 8) |

What makes it good:
- **Same words, the rules follow.** The product rule is f′g + fg′ for floats and Δf·g + Ef·Δg for ints (photo 2); the compiler writes the right one. A user never has to know which.
- **The compiler shows what it picked**, as the "best choice is the easiest" rule asks: "`d score / d level`: level is an int, so this is a difference, score(level + 1) − score(level)".
- **The area follows too**: `area` over an int is a sum from a to b − 1, over a time scale a sum of value times gap, over a float the Gauss-Legendre of today. Slope and area stay each other's way back on every kind.
- **It is the bridge Ben asked for.** A net can be half floats and half gates: slopes where there are floats, Boolean derivatives where there are bits, and both on one line of code. Learning can then use each where it is exact: slopes for weights, flips (part 9) for gates.

Other work that joins continuous and discrete (to read, PLAN 42 style):

| Work | What it joins |
|---|---|
| Boole, *Calculus of Finite Differences* (1860) | d/dx and Δ, with the same rules |
| Hilger (1988); Bohner and Peterson (2001) | d/dt, Δ and D_q as one derivative |
| Akers (1959); Steinbach and Posthoff | slopes for bits |
| Discrete exterior calculus (Hirani 2003; Desbrun and others) | smooth fields and meshes, Stokes exact |
| Multilinear and Lovász extensions | a bit function as a smooth one that agrees on the corners (what `packages/gates` does) |
| Straight-through, REINFORCE (Williams 1992), Gumbel-softmax (Jang 2016) | slopes that pass through a choice |
| Tropical geometry (Zhang and others, 2018) | ReLU nets as max-plus polynomials: piecewise linear maths |

**Plexi today.** `d` works by float, double, vec3, vec4 (REFERENCE). `d place / dt` is always smooth time with Runge-Kutta. An int gives "no slope".

```plexi
// before: three words for one idea
s = d cost(3) / d damper                                  // float
gain = score(level + 1) - score(level)                    // int, by hand
flip = vote(true, b, c) != vote(false, b, c)              // bool, by hand
```
```plexi
// after (proposed)
s    = d cost(3) / d damper          // float: the slope
gain = d score(level) / d level      // int: a difference. Note: "level is an int, so score(level + 1) - score(level)"
flip = d vote(a, b, c) / d a         // bool: the Boolean derivative
each samples as s at k on times {    // a time scale: uneven gaps from a sensor
    rate = d s.speed / dt            // (next - now) / gap, not Runge-Kutta
}
```

**Cost** medium: the checker picks by kind (both compilers), each rule is short ordinary Plexi; int and bool first, time scales next. **Value** high: one idea for a course, and the bridge between gates and nets.

Sources: [Time-scale calculus](https://en.wikipedia.org/wiki/Time-scale_calculus); Hilger, "Ein Maßkettenkalkül mit Anwendung auf Zentrumsmannigfaltigkeiten", PhD thesis, Würzburg (1988); Bohner and Peterson, *Dynamic Equations on Time Scales* (2001); [Boolean differential calculus](https://en.wikipedia.org/wiki/Boolean_differential_calculus); [GF(2)](https://en.wikipedia.org/wiki/GF(2)); [Lovász extension (Submodular set function)](https://en.wikipedia.org/wiki/Submodular_set_function); [Gumbel-softmax, arXiv 1611.01144](https://arxiv.org/abs/1611.01144); [Williams 1992, REINFORCE](https://doi.org/10.1007/BF00992696); [Tropical geometry of deep nets, arXiv 1805.07091](https://arxiv.org/abs/1805.07091).

---

## 12. Stokes, meshes, and the finite element method

Photos 5 (a truss bridge by finite elements) and 8 (the general Stokes theorem).

**The idea.**
- The general Stokes theorem: ∫_Ω dω = ∫_∂Ω ω. What changes inside a region adds up to what crosses its edge. The gradient theorem, Green, Stokes and divergence (Gauss) are all this one line, in 1, 2 and 3 dimensions.
- Discrete exterior calculus (DEC) keeps this exact on a mesh. Values live on points, edges, faces and cells, and `d` is just the table of which edge touches which point, with +1 and −1. Stokes is then true by construction, to the last bit, because it is counting.
- The finite element method (FEM) cuts a bridge, a car frame or a heat sink into small pieces, writes each piece's stiffness, adds them into one big table K, and solves K u = f for how everything moves.

**Who uses it.** Civil and mechanical engineers (trusses, frames, a suspension arm), heat and fluids, graphics (mesh smoothing, cloth, geodesics by heat: Crane and others), electromagnetics (Maxwell exact on meshes). One real problem: how much each bar of a truss bridge stretches under a truck, and which bar fails first.

**Plexi today.** `packages/linear` solves A x = b (lu, chol) for up to a few hundred unknowns; `packages/matrix` to 300 equations (matrix.plexi: "matrix can have 1 to 300 equations"). `examples/flag` is a cloth of 960 points. No mesh type, no sparse tables, no div or curl.

**What to add.**
1. **`packages/mesh`**: points, edges, faces as memories; `mesh.d` (the incidence tables), `grad`, `div`, `curl`, the Laplacian; `mesh.holes()` (part 4); a Stokes check that is exact.
2. **`packages/fem`**: bars and beams first (the truss of photo 5), then triangles; assembly into a sparse table; solve by conjugate gradient, one row per `each`.
3. **`examples/truss`**: a bridge, a truck driven across, the stress of every bar as a color. A video.

```plexi
// before: each bar's stiffness put into a big table by hand, with index maths
```
```plexi
// after (proposed)
layout bar { int from, int to, float area m2, float stiff Pa }
memory { bridge = 40 bar, joints = 22 vec3, push = 22 vec3 }
fem.truss(bridge, joints, push, fixed)             // K u = f, assembled and solved
each bridge as b at k { b.stress = fem.stress_of(k) }
check mesh.stokes(deck, flow)                      // inside and edge agree, exactly
```

**Cost** medium for `mesh`, medium to high for `fem` (sparse tables, needs NEXT 2). **Value** medium to high: engineers, graphics, and the "what, check, how" idea (Stokes as a check).

Sources: [Generalized Stokes theorem](https://en.wikipedia.org/wiki/Generalized_Stokes_theorem); [Discrete exterior calculus](https://en.wikipedia.org/wiki/Discrete_exterior_calculus); [Desbrun, Hirani, Leok and Marsden, arXiv math/0508341](https://arxiv.org/abs/math/0508341); [Crane, de Goes, Desbrun, Schröder, *Digital Geometry Processing with DEC* (SIGGRAPH course)](https://www.cs.cmu.edu/~kmcrane/Projects/DDG/); [Finite element method](https://en.wikipedia.org/wiki/Finite_element_method); [Direct stiffness method (trusses)](https://en.wikipedia.org/wiki/Direct_stiffness_method).

---

## 13. p-adic numbers, 2-adic, the strong triangle

Notes: "p-adic", "2-adic", "p-adic space", "strong triangle inequality".

**The idea.**
- In p-adic numbers "small" means "divisible by p many times": 2¹⁰⁰ is tiny 2-adically. Digits go on forever to the *left*.
- The distance keeps the **strong triangle inequality**, |x + y| ≤ max(|x|, |y|) (an ultrametric). Every triangle has two equal long sides, every point of a ball is its centre, and balls nest like a tree.
- **2-adic is what a computer does already.** An int is a 2-adic number cut to 32 digits: −1 is …1111, and + − * wrapping around are exactly right in boxes of 2³².

**Who uses it.** Compilers: dividing by a constant uses the inverse of an odd number mod 2³², found by Newton in 2-adic form (Hensel lifting). Data: an ultrametric is a tree; hierarchical clustering gives one (Murtagh). One real problem: REFERENCE says "Int overflow wraps around silently". In the 2-adic view wrapping is exact in + − *, and wrong only when the value is compared, divided or made a float. So the compiler can warn at exactly the right place.

**Plexi today.** `int`, `int64` wrap silently (REFERENCE, Not built yet). No p-adic anything.

**What to add.** The 2-adic check; `numbers.inverse_mod_power_of_two` (Hensel, 5 steps for 32 bits); a page on ultrametrics.

```plexi
// before: silent everywhere
h = h * 16777619 + byte                          // a hash: wrapping wanted
avg = (a + b) / 2                                // wrapping here is a bug
```
```plexi
// after (proposed)
h = h * 16777619 + byte                          // fine: exact mod 2^32
avg = (a + b) / 2                                // warning: "a + b may wrap, and / is not exact mod 2^32"
inv = numbers.inverse_mod_power_of_two(3)        // 2863311531
```

**Cost** low (Hensel), medium (the check needs value ranges in both checkers). **Value** medium; high for firmware.

Sources: [p-adic number](https://en.wikipedia.org/wiki/P-adic_number); [Ultrametric space](https://en.wikipedia.org/wiki/Ultrametric_space); [Hensel's lemma](https://en.wikipedia.org/wiki/Hensel%27s_lemma); [Granlund and Montgomery, PLDI 1994](https://doi.org/10.1145/178243.178249); [Murtagh and Contreras, arXiv 1005.2638](https://arxiv.org/abs/1005.2638).

---

## 14. AI and proofs: Lean

Videos: *PFJg8_-cTds*, *9VXY7mM7lFs*. Notes: "Lean language".

**The idea.**
- Lean is a programming language where a proof is a program and a small trusted kernel checks every step. Mathlib is its library of checked maths.
- In 2026 AI systems wrote very long proofs this way (as the videos report). The machine checks; humans still want to understand.
- For engineers: a claim a machine has checked beats a claim that was tested.

**Who uses it.** Chips (floating point proven after the 1994 Pentium FDIV bug), seL4 (a proven kernel), CompCert (a proven C compiler). One real problem: "this controller never asks for more than 400 N" on *every* input.

**Plexi today.** `expects`, `promises`, `contract`; `python/prove.py` tries 300,000 inputs, then asks z3 (REFERENCE, Promises; docs/PROOFS.md); all ten promises of `examples/village` proven; `gates.check_all`. REFERENCE: "It cannot follow memory, loops or text yet". No `for all`, no Lean.

**What to add.** `for all` and `there is` in promises; proof by trying every input for up to 24 input bits, as an `each` on the GPU; later, promises written out as Lean statements.

```plexi
// after (proposed)
def steer(int8 seen) -> int8 {
    promises for all seen: result between -100 and 100       // all 256 tried on every build: proven
}
def sorted_after(many float all) {
    promises for all i below count(all) - 1: all.i <= all.(i + 1)
}
```

**Cost** low (try all), medium (`for all` to z3), high (Lean). **Value** high: proven deadlines and controllers.

Sources: [Lean and Mathlib](https://leanprover-community.github.io/); [seL4](https://sel4.systems/); [CompCert](https://compcert.org/); [Z3](https://github.com/Z3Prover/z3); [Pentium FDIV bug](https://en.wikipedia.org/wiki/Pentium_FDIV_bug).

---

## 15. JEPA and world models

Video: *mZ540swqZSs*. Notes: "JEPA".

**The idea.**
- JEPA hides part of a picture or video and guesses the *summary* (embedding) of what is hidden, not its pixels.
- The danger is *collapse*: one summary for everything is always "right". A slow copy of the weights with no slope through it, or a loss that keeps summaries spread (VICReg), stops it.
- V-JEPA 2 learned from a million hours of video; a small predictor then learned what a robot's actions do, and the robot plans by imagining (MPC in embedding space).

**Who uses it.** Robots, self-driving, games; where will a car be.

**Plexi today.** `d mistake / d w after think()`; conv nets (`examples/assignment`), `examples/writer`, `packages/teach`, `packages/data`, MPC (`examples/mpc`, `packages/qp`). No stop-slope, slow copy or VICReg.

**What to add.** `without slope` (detach); `teach.follow` (the slow copy); `teach.vicreg` and `teach.bit_spread`; a collapse warning.

```plexi
// after (proposed)
def mistake_of() {
    guess  = predictor(encoder(seen, w), p)
    target = without slope encoder(hidden, slow)
    mistake = distance(guess, target) + teach.vicreg(guess, 256, 64)
}
count step below 10000 {
    blame = d mistake / d w after mistake_of()
    each w as v at i { v = v - blame.i * 0.001 }
    teach.follow(slow, w, 0.996)
}
```

**Cost** medium (`without slope` in both slope writers), low (package). **Value** high.

Sources: [LeCun 2022](https://openreview.net/forum?id=BZ5a1r-kVsf); [I-JEPA, arXiv 2301.08243](https://arxiv.org/abs/2301.08243); [V-JEPA, arXiv 2404.08471](https://arxiv.org/abs/2404.08471); [V-JEPA 2, arXiv 2506.09985](https://arxiv.org/abs/2506.09985); [VICReg, arXiv 2105.04906](https://arxiv.org/abs/2105.04906); [BYOL, arXiv 2006.07733](https://arxiv.org/abs/2006.07733).

---

## 16. Quant finance: chance, risk, options, backtests

Video: *CsoeQ8NX6uM*.

**The idea.**
- Work with returns; their spread is the risk. Real returns have fatter tails than the bell curve, so crashes come more often than it says.
- An option's fair price is its average payoff over many futures, priced so no free money is left (Black-Scholes, 1973). Its slopes (the "Greeks") say how to hedge.
- Most strategies that look good were found by trying many and keeping the best. Kelly (1956) says how much to bet; more than Kelly loses in the long run (LTCM).

**Who uses it.** Funds, but the tools are general: Monte Carlo, noisy ODEs, risk, honest testing. Ben's SPSS work: many tries fool a drug trial too. One real problem: the best of 1,000 random rules looks great; the deflated Sharpe ratio says whether it means anything.

**Plexi today.** `packages/chance`, `examples/odds` (16.7 million darts, same answer every time), `stats`, `bayes`, `fit`; slopes through `maths.erf` and `exp`. PLAN 63 written, not begun. No Kelly, Sharpe, drawdown or look-ahead check.

**What to add.** Noise in `each ... for` (Euler-Maruyama, then Milstein); `packages/money` (returns, Sharpe, deflated Sharpe, drawdown, value at risk, Kelly, Black-Scholes); a **look-ahead check**: in `each ... in time order`, reading a row after t is an error. The video's "$4 million because of one small mistake" is this bug.

```plexi
// before: this runs, and the backtest is a lie
each days as d at t { signal = prices.(t + 1) - prices.t }
```
```plexi
// after (proposed)
each days as d at t in time order {
    signal = prices.(t + 1) - prices.t          // error: "t + 1 is after t: a backtest may only look back"
}
each paths as s for 1 day { d price / dt = 0.05 * s.price + 0.2 * s.price * noise }
delta = d money.black_scholes(s, 105, 0.5, 0.2, 0.03) / d s
good = money.deflated_sharpe(best.sharpe, 1000, 2520)
```

**Cost** medium (noise step and check), low (package). **Value** high.

Sources: [Black and Scholes 1973](https://doi.org/10.1086/260062); [Kelly 1956](https://doi.org/10.1002/j.1538-7305.1956.tb03809.x); [Deflated Sharpe ratio, SSRN 2460551](https://papers.ssrn.com/abstract=2460551); [Euler-Maruyama](https://en.wikipedia.org/wiki/Euler%E2%80%93Maruyama_method); [LTCM](https://www.federalreservehistory.org/essays/ltcm-near-failure).

---

## What is beautiful, and what to leave

| Topic | Honest verdict | The piece worth taking |
|---|---|---|
| Riemann hypothesis, Fermat's last theorem | no engineering use | the waves demo; Fermat's *little* theorem |
| Record ω for multiplying tables | no practical use | low rank; Strassen for big doubles |
| Langlands, adeles | no engineering use | Fourier on groups; CRT; the exact NTT |
| Octonions, split-octonions, sedenions, hyperbolic quaternions | no engineering use | a warning when order matters |
| Grassmann, biquaternions, tessarines | physics pages | Maxwell as one equation, as a page |
| Category theory | little direct use | "things compose": Plexi has it |
| Most of the fractional family | maths | Grünwald-Letnikov and Caputo only |
| Arithmetic derivative | a toy | a page on the product rule |
| p-adics beyond 2 | little | the 2-adic view of ints, Hensel |

---

## Top 10 to build first

Ranked by value over cost, and by what is needed first (same bits, proofs, control and JEPA, 4 learning without the way back).

| Rank | PLAN | What | Cost | Value | Part |
|---|---|---|---|---|---|
| 1 | 64 | `ones(x)` and 64-bit bit words | low | high | 5 |
| 2 | 65 | One `d` by kind: int is Δ, bool is the Boolean derivative | medium | high | 9, 11 |
| 3 | 66 | `check d f / d x`, and slopes at holes that say what they took | low + medium | high | 7, 10 |
| 4 | 67 | `without slope`, `teach.follow`, `teach.vicreg` | medium | high | 15 |
| 5 | 68 | Proof by trying everything, `promises for all` | low to medium | high | 14 |
| 6 | 69 | Fractional derivatives with memory | low + medium | high | 8 |
| 7 | 70 | The look-ahead check and `packages/money` | medium | high | 16 |
| 8 | 71 | `complex` and `dual` as numbers | medium | high | 6 |
| 9 | 72 | `rotation` with the spinor check, and `pose` | medium | high | 6 |
| 10 | 73 | `packages/graphs` | medium | high | 5 |

PLAN-style lines:

- [ ] 64. Bits of 64 (docs/MATHS.md, 5): `ones(x)` (popcount), and `different_bits`, `both_bits`, `shifted` for `int64`, both compilers, one instruction in C and Metal. Comparing bit embeddings is xor and a count; "an `int64` has no bits" goes away; `gates` packs 64 in an int.
- [ ] 65. One `d` for every kind of variable (MATHS 9, 11; Ben: "partial derivatives on logic operators", "unifying continuous and discrete"): `d f / d x` of an int is f(x + 1) − f(x), of a bool the Boolean derivative f(x false) xor f(x true) (Akers, 1959), and the compiler says which it took; `area` over an int is the sum. Then time scales (uneven samples, Hilger 1988) and q-grids. Then `gates.matters` and `gates.learn_by_flips`, exact bit slopes with a search, against soft-then-snap and Tsetlin (PLAN 47, 61).
- [ ] 66. Slopes that say what they took (MATHS 7, 10; Ben: "it doesn't have to behave"): `check d f(x) / d x` against a central difference; and PLAN 62's one rule: at a corner "left −1, right 1, took 1", `at corner middle` for a subgradient, `weak` for a jump as a spike, `as straight` for a cast. Both slope writers.
- [ ] 67. JEPA pieces (MATHS 15): `without slope f(x)` in both slope writers; `teach.follow`, `teach.vicreg`, `teach.bit_spread`; a collapse warning.
- [ ] 68. Proof by trying everything (MATHS 14): `promises for all x: ...` for up to 24 input bits, checked on every input as an `each` on the GPU, like `gates.check_all` for any function; more bits go to z3 in `python/prove.py`. Later, promises as Lean.
- [ ] 69. Fractional derivatives with memory (MATHS 8; Ben: "integration is a negative derivative, same line"): `calculus.fractional_at` (Grünwald-Letnikov, with a fixed short memory for firmware), `d0.5 x / dt0.5` on the same line as `d2` with `d-1` the area, Caputo inside `each ... for`, a fractional PID, and α fitted from a tape. For tyres, batteries and dampers .
- [ ] 70. Honest backtests (MATHS 16): `each ... in time order` may read only rows at or before its own; `packages/money` with returns, Sharpe, deflated Sharpe, drawdown, value at risk, Kelly and Black-Scholes with Greeks by slopes. Joins PLAN 63.
- [ ] 71. Complex and dual numbers in the language (MATHS 6): `1 + 2i`, `+ − * /`, `conj`, `abs`, `angle`, `exp`, float and double, slopes through them; `dual` for forward slopes (ε² = 0), which Plexi may pick when inputs are few. Needs NEXT 13.
- [ ] 72. Rotations and poses (MATHS 6; Ben: "q rotate and slide"): PLAN 41's `rotation` with `q * v` as q v q*, `blend` that always takes the short way (q and −q are one turn: spinors), and `pose`, a turn and a move (a PGA motor or dual quaternion), with slopes on SE(3).
- [ ] 73. `packages/graphs` (MATHS 5): points and lines as two memories; Dijkstra, A*, breadth first, topological order, spanning tree, max flow; one search per row. Then `gates.as_nand()` for Verilog.

**Just below the line** (74 on, when there is room):
- Whole numbers done right (MATHS 1, 3, 5, 13): `int mod p`, gcd, `power_mod`, `is_prime`, CRT, the exact NTT, Hensel inverses, and the 2-adic wrap check. Then `examples/primewaves`.
- Meshes and FEM (MATHS 12): `packages/mesh` with the discrete `d`, grad, div, curl, `holes()` and an exact Stokes check; `packages/fem` and `examples/truss` (photo 5).
- Small packages, no compiler change: falling powers and `sum_of`, `q_number`, `taylor(f, x, n)`, `choose` and `each permutation`, `linear.low_rank`, regret matching, Strassen for big doubles.
