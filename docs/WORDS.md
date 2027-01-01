# Words to remember

Words the fields use, what they mean in plain words, and where they are in Plexi. Add a word when it first comes up.

| Word | Plain meaning | In Plexi |
|---|---|---|
| **WCET** (worst-case execution time) | the longest a piece of code can ever take, proven before it runs, not measured on average. Flight software is certified with it (aiT on the A380) | `every 1 ms within 400 us` on a story (PLAN 45); today `page.tick`, `look` and `tock` measure it while running |
| Real-time | late is as bad as wrong | stories with deadlines |
| Cyclic executive, time-triggered | a fixed timetable built before the program runs: which task runs in which microsecond | the compiler lays out the stories (PLAN 45) |
| Unikernel, single-image firmware | the program and its kernel compiled together into one image, so a system call is just a call | PLAN 45 |
| Interrupt | hardware stops the program to say something happened | an event that writes one memory (PLAN 45) |
| DMA | hardware that copies memory while the CPU does other things | logging into a ring that never waits |
| MMU | hardware that keeps programs out of each other's memory | not needed when the compiler knows every byte |
| HAL | a library that hides one chip's registers | a device as a `layout` at a fixed place, with units |
| Borrow checker | Rust's rule checker for who may change memory when | not needed: no pointers, each row writes only itself |
| Data race | two threads touch the same memory and the result depends on who is first | refused by the checker |
| Same bits, deterministic, reproducible | the same answer to the last bit, every run, on every machine | PLAN 23 |
| FMA (fused multiply-add) | `a * b + c` in one step, rounded once; faster, but different bits | turned off everywhere |
| ulp | one step of the last bit of a float | the maths functions are within 1.6 ulp |
| Denormal | very small floats near zero, slow on some hardware | decided once per program |
| von Neumann bottleneck | one processor pulling everything through one narrow path to memory (Backus, 1977) | the compiler puts work where the data is |
| Least squares | the line or model that makes the sum of squared misses smallest; the most likely answer with bell-shaped noise (Gauss) | `packages/fit`, `linear.least` |
| Gauss-Newton, Levenberg-Marquardt | least squares for curved models, step by step | the fit of `examples/brake` |
| Gaussian quadrature | exact integrals from a few well-chosen points | `packages/calculus` |
| Kalman filter | the best guess of a state from a model and noisy sensors | `packages/state`, `packages/filters` |
| LQR | the best feedback for a linear system, trading error against effort | `packages/state` |
| LQG | LQR and a Kalman filter together | `packages/state` |
| Riccati equation | the one equation that solves both LQR and the Kalman filter | `packages/state` |
| Duality | LQR and Kalman are mirror images of each other | a test shows the same bits both ways |
| Lyapunov function | an energy that only goes down, so the system is stable | PLAN 39a |
| Control barrier function | a function that keeps a system out of unsafe states | safe MPC, PLAN 39 |
| MPC | plan the next few seconds, do the first step, plan again | `examples/mpc`, `packages/qp` |
| State space | ẋ = A x + B u: a system as its state and how it changes | `packages/state` |
| Koopman | a nonlinear system acts linearly in a bigger space | PLAN 34k |
| KAN | a net with a learned curve on every edge | `packages/kan` |
| Grey box | physics for what we know, a net for the rest | `examples/mend`, PLAN 37 |
| Dequantization | finding a normal-computer way to do a "quantum-only" speedup | PLAN 43 |
| arXiv | the free site where researchers post papers, dated and permanent | where the papers go first |
