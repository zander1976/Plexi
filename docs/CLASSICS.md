# The great ideas of the past, and what may still be waiting

Ben, 1 Jan 2027: "we need to look at this, as well as all the great math people and physics people of the past. I am sure there is lots of stuff that hasn't made sense yet."

Several of today's strongest ideas are old mathematics that waited decades for computers. This list keeps, for each one: what was found, what it became, what may still be unused, and what Plexi could do with it. Add to it; the first one to study properly is Lyapunov.

| Who | Year | What they found | What it became | What may still be waiting, and the Plexi angle |
|---|---|---|---|---|
| Lyapunov | 1892 | The General Problem of the Stability of Motion: an energy that only goes down means stable | neural Lyapunov functions, safe control with barrier functions | `promises d energy / dt <= 0`, proven by the compiler (PLAN 39a); learning an energy and the controller together |
| Lagrange | 1788 | Motion from energy: L = kinetic - potential | robot dynamics, Lagrangian nets | write the energies, the compiler derives the motion by its own slopes (40a) |
| Hamilton | 1833 | Motion as energy moving between place and momentum | Hamiltonian Monte Carlo, symplectic steps, Hamiltonian nets | steps that keep energy (40b); HMC is in packages/bayes |
| Noether | 1918 | Every symmetry gives something that stays the same | conservation checks | simulations that check themselves (40c) |
| Kolmogorov and Arnold | 1957 | Any function of many numbers is built from functions of one | KANs (2024) | 32j, 34f: readable formulas from data |
| Koopman | 1931 | A nonlinear system acts linearly in a larger space | data-driven control (Brunton and others) | LQR and Kalman for nonlinear robots through a learned lifting |
| Boole | 1854 | Logic as algebra | Shannon's circuits (1937), all of computing | gate networks found by optimization (34i) |
| Bayes | 1763 | How a belief changes with what is seen | modern statistics, much of learning | packages/bayes; Bayes as the meaning under training |
| Markov | 1906 | Chains where the next depends only on now | language models, PageRank, samplers | hidden Markov models in packages/learn |
| Laplace | 1780s | Differential equations turned into algebra | transfer functions, control design | packages/system |
| Fourier | 1822 | Any signal is a sum of waves | filters, sound, pictures, fast convolution | packages/waves; convolution by FFT for big kernels |
| Euler | 1748 | e^(i pi) + 1 = 0: turning and growing are one | complex numbers, rotations, the first integrator | packages/complex; quaternions for robots |
| Newton | 1669 | Roots by slopes | solvers, optimization | one root and system solver on the compiler's slopes |
| Gauss, Green, Stokes | 1800s | What flows out equals what spreads inside | fluids, fields, electromagnetism | vector calculus with checks by both sides of the theorems |
| Poincare | 1880s | Understanding motion without solving it; chaos | dynamical systems | why long slopes blow up; short rides (examples/through) |
| Pontryagin, Bellman | 1950s | The best control over time | optimal control, reinforcement learning | MPC, the lab |
| Kalman | 1960 | The best guess of a state from noisy sensors | GPS, robots, the car | packages/filters; KalmanNet (34a) |
| Wiener, Ashby | 1940s | Cybernetics: control, feedback and learning as one subject | control theory and AI split apart | Plexi puts them back together |
| Turing | 1952 | Patterns from simple chemical rules | neural cellular automata | growing patterns with `each` over cells |
| Ramanujan | 1910s | Series that converge very fast | fast special functions | faster packages/maths |
| Galois | 1830 | Groups: the symmetries of a problem | nets that respect symmetries | pictures, molecules, robots |

## Gauss

Ben: "I think Gauss is a genius and I am sure we will find some gold in his works." What he found, and where it is or could be in Plexi:

| Found | When | In Plexi |
|---|---|---|
| Least squares, and its link to the bell curve (fitting = most likely with bell-shaped errors) | about 1795, 1809 | packages/fit (with a weight per row, beliefs as rows, ridge), linear.least; examples/brake |
| Gaussian elimination | | linear.solve |
| The FFT, unpublished; found again by Cooley and Tukey 160 years later | about 1805 | packages/waves |
| Gauss's law, the divergence theorem | 1813 | vector calculus (planned) |
| Gaussian quadrature: exact integrals from very few points | 1814 | `calculus.area_by_gauss` and `calculus.gauss(n)`, 1 to 64 points, exact to t^(2n-1); `area(...)` of the language uses 5 |
| Gauss-Newton: fitting a model to data | | `fit.curve`, with Levenberg-Marquardt damping, the Jacobian from the compiler's slopes and error bars; examples/brake (PLAN 37). Next: robot mapping, camera calibration |
| Theorema Egregium: curvature measured from inside a surface | 1827 | rotations and other curved spaces (Lie groups) |

## One theory under estimation, control and learning

Not the physics one, but a real one in our area, begun by Gauss: least squares is the most likely answer when errors are bell-shaped; a Kalman filter is least squares over time, which is Bayes with bells; LQR is the Kalman filter's mirror (they are dual, and one Riccati equation solves both); training a net is finding the most likely weights, with a prior as weight decay; and the Lyapunov energy of LQR is the quadratic the Riccati solution gives. So estimation, control and learning are one theory of quadratic energies and bell-shaped beliefs. Plexi can make that visible: `lqr`, `kalman`, `fit` and `learn` on one foundation, with a page that shows how they connect.

## Reading the originals

Ben, 1 Jan 2027: "we are going to want to work through each of their books and see if we find anything." One at a time: read the original (a good translation is fine), note what Plexi already has, what it lacks, and anything that looks unused. Each reading gets a short page under `docs/originals/` with what was found and what became a PLAN item. Lyapunov first.

- [originals/lyapunov.md](originals/lyapunov.md): stable in some numbers only, "undecided" when a pole is on the axis, stability along a path (secondary sources only).
- [originals/gauss.md](originals/gauss.md): the loss is a choice, Gauss's 4/9 error bars with no bell, drop a row without starting again.
- [originals/kalman.md](originals/kalman.md): check that the surprises are white, learn model and filter together, the gain from the first look; the control paper from a secondary source.

| Order | Work | Why now |
|---|---|---|
| 1 | Lyapunov, *The General Problem of the Stability of Motion* (1892) | safe control, PLAN 39a |
| 2 | Gauss, *Theoria Motus* (1809) and *Theoria Combinationis* (1821–23) | least squares and the one theory above |
| 3 | Kalman, "A New Approach to Linear Filtering and Prediction Problems" (1960) | packages/filters, the duality with LQR |
| 4 | Lagrange, *Mécanique analytique* (1788) | motion from energy, PLAN 40a |
| 5 | Hamilton, "On a General Method in Dynamics" (1834–35) | steps that keep energy |
| 6 | Noether, "Invariante Variationsprobleme" (1918) | simulations that check themselves |
| 7 | Koopman, "Hamiltonian Systems and Transformation in Hilbert Space" (1931) | PLAN 34k |
| 8 | Wiener, *Cybernetics* (1948); Ashby, *An Introduction to Cybernetics* (1956) | control and learning as one subject |
| 9 | Pontryagin and others, *The Mathematical Theory of Optimal Processes* (1962); Bellman, *Dynamic Programming* (1957) | MPC and reinforcement learning |
| 10 | Boole, *The Laws of Thought* (1854); Shannon, "A Symbolic Analysis of Relay and Switching Circuits" (1938) | gate networks |
| 11 | Kolmogorov (1957) and Arnold on superposition | KANs |
| 12 | Poincaré, *Les méthodes nouvelles de la mécanique céleste* (1892–99) | understanding motion without solving it |
| 13 | Fourier, *Théorie analytique de la chaleur* (1822); Laplace on probability (1812) | waves, transfer functions, Bayes |
| 14 | Turing, "The Chemical Basis of Morphogenesis" (1952) | patterns from simple rules |
| 15 | Bayes, "An Essay towards solving a Problem in the Doctrine of Chances" (1763) | the root of it |

Read so far, in `docs/originals/`:

| Work | Best idea for Plexi | Page |
|---|---|---|
| Fisher 1922, foundations of theoretical statistics | a check that a summary is sufficient: "you can stream this, rows not needed" | [fisher.md](originals/fisher.md) |
| Shannon 1948, a mathematical theory of communication | `bit` and `nat` as real units; a capacity check for channels and for weights | [shannon.md](originals/shannon.md) |
| Jaynes 1957, information theory and statistical mechanics | priors from what you know (`knowing mean x = 3`), and a failed prediction means a missing fact | [jaynes.md](originals/jaynes.md) |
| Tukey 1977, Exploratory Data Analysis (secondary) | `data.look`: five numbers, box, outliers and a suggested log, by default | [tukey.md](originals/tukey.md) |
| Student (Gosset) 1908, the probable error of a mean | every test checked by simulation, as he did with cards | [gosset.md](originals/gosset.md) |
| Backus 1978 | an algebra of programs, and Plexi's turns are already his "one state change per step". From secondary sources; the scans had no text. | [backus.md](originals/backus.md) |
| Heaviside, *Electromagnetic Theory* II | build Z from parts as if they were resistors; the expansion theorem by the compiler's slopes; √p. | [heaviside.md](originals/heaviside.md) |
| Cauchy 1847 | the first gradient descent, with a step from the target, u / |slope|², and "fit the places, not their rates". In translation. | [cauchy.md](originals/cauchy.md) |
| Iverson 1979 | the inner product with any pair (min and + is shortest paths), dualities the compiler can use, proof by every case. | [iverson.md](originals/iverson.md) |

## More people worth knowing

Ben, 1 Jan 2027: "are there any other math people we should know."

| Who | What | Why for Plexi |
|---|---|---|
| Tesla | AC power, the induction motor, resonance, wireless power | resonant circuits and wireless power are real (phone chargers; MIT, 2007). "Free energy" is not: energy is conserved (Noether, symmetry in time). Simulate his coils and lines with Maxwell |
| Maxwell | light, radio and all of electromagnetism in four equations | wave and field simulation |
| Heaviside | the engineer's operator calculus; Maxwell in today's form | transfer functions, packages/system |
| Kirchhoff | circuit laws | circuit simulation |
| Shannon | information theory | compression, gates, learning |
| Nyquist, Bode | sampling, stability margins | control and signals |
| Fisher | maximum likelihood, design of experiments | stats, SPSS |
| Gosset ("Student") | the t-test | SPSS |
| Tukey | FFT, box plots, look at the data first | data tools |
| Efron | the bootstrap: error bars by resampling | stats without formulas |
| Boltzmann | energy and probability are one | energy-based models |
| Hopfield, Hinton | nets as energy (Nobel 2024) | ties to Lyapunov |
| Jaynes | Bayes as logic, maximum entropy | the meaning under learning |
| Pearl | cause versus correlation | causal questions in stats |
| Metropolis, Ulam | Monte Carlo | sampling, Bayes |
| Cauchy | gradient descent (1847) | all of training |
| Legendre | least squares in print first (1805) | history with Gauss |
| Courant, Galerkin | finite elements, the CFL step limit | heat, stress and fluids |
| Runge, Kutta | the standard ODE steps | packages/ode, fireworks |
| von Neumann | stored-program computers, game theory, stability of simulations | everything |
| Feynman | simulating physics with quantum computers (1981) | a quantum package |
| Shor, Grover | factoring and search on quantum computers (1994, 1996) | see below |

## Quantum, and what a normal computer can do

Shor finds a repeating period: the machine holds every value at once, and a quantum Fourier transform makes the wrong ones cancel. A normal computer can do the same steps, but n qubits need 2^n numbers (30 qubits, about 8 GB; 50, more than any computer). The rest of Shor is ordinary number theory, and its Fourier transform is the FFT's idea. Some "quantum-only" speedups were later matched on normal computers (Tang, 2018: dequantization), which fits our search for new ways (gates).

For Plexi: a small quantum simulator package, the state as complex numbers on the GPU with `each` over the amplitudes; Shor on 15 or 21, Grover's search, interference you can see. About 25 to 30 qubits on a Mac.

## To come back to

- Heaviside was right about the telegraph (the distortionless line, loading coils) and was not listened to; others patented it later. Circuits and mechanics are the same ODEs (inductance is mass, 1/C is a spring, R is a damper), so one state-space model can be either. Ben did his whole exam that way.
- Von Neumann's computer: one memory, one processor, fetching across a narrow path ("the von Neumann bottleneck", Backus, 1977: "Can Programming Be Liberated from the von Neumann Style?"). Ben: "are we happy with that? not sure." Plexi already leans away (concurrent by default, no hidden stack or heap, `each`, gates, the machine finds the how). Worth asking what a language for dataflow, computing in memory and gate hardware would look like.
- Cauchy: gradient descent (1847), the root of all training.

## Big threads that could be contributions

Ben, 1 Jan 2027: "If we pull enough of this stuff together then maybe we can make some great contributions."

1. **Write the energy.** Lagrange, Hamilton, Lyapunov, Boltzmann, Hopfield and least squares all start from one energy. Write it once; the compiler derives the motion, the controller (LQR, MPC), the filter, the fit and the learning, and proves stability from the same energy. Optimizing is minimizing an energy (Ben: "Can energy be used to optimize?"): gradient descent is a ball rolling downhill, momentum is Polyak's heavy ball (1964), Nesterov is an ODE with a certain friction (Su, Boyd and Candes, 2014), the loss is a Lyapunov function of the descent, annealing is Boltzmann's temperature, HMC a frictionless ball. So an optimizer can be described as mass, friction and temperature, chosen by the compiler. And why not energy instead of gradients (Ben)? The energy is the what; a gradient is only one how. The compiler can pick: a quadratic energy is solved at once (least squares, Riccati: no rounds), a small one by Newton (curvature, few steps), a huge one by gradients, a discrete one (gates) by annealing or Boltzmann sampling, and a network can be trained by letting it settle (equilibrium propagation, Scellier and Bengio, 2017; Hopfield; forward-forward, Hinton, 2022) without a way back at all.
2. **Numbers that know how sure they are.** Units and shapes are checked already; add the belief: `1.8 m ± 0.1`, carried through sums, fits and filters (Gauss, Bayes, Kalman), so every answer comes with honest error bars.
3. **A controller ships with its proof.** Lyapunov and barrier functions checked by the compiler before the code runs; learned parts allowed only where the proof still holds (the mend result: safest when the filter can overrule the net).
4. **Same bits everywhere.** CPU, GPU and both compilers give identical results; most of ML cannot reproduce its own runs. A paper on its own.
5. **Declare a symmetry.** Noether and Galois: say what does not change, and the compiler checks conservation and builds nets that respect it.
6. **Past von Neumann.** The compiler places work where the data is (cores, GPU, NPU, gates) and moves as little as it can; the person never writes the how.
7. **Nets you can check completely.** Gate networks small enough that every input is tried, so a learned part is proven, not hoped.
8. **Cause, not just correlation.** Pearl's ideas in the stats tools, so "does this cause that" is a question the language helps ask correctly.

## Learning and solving by energy, where gradients are not made for

Ben, 1 Jan 2027: "Lets keep that list of energy papers too and how we could use energy to solve stuff that gradient isn't made for." The experiment is PLAN 47.

| Way | How it learns | Paper |
|---|---|---|
| Equilibrium propagation | settle to low energy, nudge the output toward the answer, settle again; the difference tells each weight | Scellier and Bengio, "Equilibrium Propagation", 2017 |
| Predictive coding | each layer predicts the one below; learning lowers the total prediction error | Rao and Ballard, 1999; Whittington and Bogacz, 2017 |
| Boltzmann machines | real data low energy, made-up data high | Ackley, Hinton and Sejnowski, 1985; Hinton, contrastive divergence, 2002 |
| Hopfield nets | an energy that only goes down; memories and puzzles | Hopfield, 1982 (Nobel 2024 with Hinton) |
| Hebbian learning | cells that fire together wire together | Hebb, 1949 |
| Forward-forward | each layer: goodness high on real data, low on fake | Hinton, 2022 |
| Evolution strategies | random changes, keep the better | Salimans and others (OpenAI), 2017 |
| Tsetlin machines | reward and penalize clauses by counting | Granmo, 2018 (in examples/gatenet: 93% on digits) |
| Closed form | random layers, least squares for the last | extreme learning machines (Huang, 2006); reservoir computing (Jaeger, 2001) |
| Kalman filter training | weights as the state, examples as measurements | Singhal and Wu, 1989 |
| Annealing | random jumps, cooling slowly | Kirkpatrick, Gelatt and Vecchi, 1983 |
| Ising machines | hardware that settles into the lowest energy | coherent Ising machines; quantum annealers |
| Energy-based models | a tutorial of the whole field | LeCun and others, "A Tutorial on Energy-Based Learning", 2006 |

Where energy does what gradients are not made for:

- **No slopes at all:** gates, yes/no choices, routes, schedules (annealing, Tsetlin, evolution).
- **Hardware without a way back:** analog, neuromorphic, FPGA; local rules only need neighbours.
- **Learning on a small chip:** nothing is kept for a way back (45).
- **Quadratic energies:** solved at once, no rounds (least squares, Riccati).
- **Many good answers:** sampling says how sure, not only one answer (Boltzmann, HMC).
- **Stability for free:** an energy that goes down is a Lyapunov function, so settling is also a proof.
- **Rugged landscapes:** temperature jumps out of bad valleys where a slope gets stuck.
