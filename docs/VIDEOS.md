# Videos to watch, by paper

Free talks and lectures, by topic. Watch top to bottom. More videos on learning (3Blue1Brown, Karpathy, Tedrake) are in docs/READING.md, "Videos to watch".

How these were checked (1 Jan 2027): every link came up in a web search with this title. The pages were not opened, so most lengths are not known yet ("?"). "Not sure" in the last column means the speaker or topic is a guess from the title.

## Start here

| # | Title | Speaker | Length | Link | Watch this for |
|---|---|---|---|---|---|
| 1 | Control Bootcamp (playlist) | Steve Brunton | many short videos | https://www.youtube.com/playlist?list=PLMrJAkhIeNNR20Mz-VpzgfQs5zrYi085m | the whole of control, in short pieces |
| 2 | Bootstrapping with T-Diagrams (Computerphile) | David Brailsford | ? | https://www.youtube.com/watch?v=PjeE8Bc96HY | how a compiler learns to compile itself |

## Same bits everywhere

| # | Title | Speaker | Length | Link | Watch this for |
|---|---|---|---|---|---|
| 1 | Lightning Talk: When Computers Can't Math | Elizabeth Harasymiw, CppCon 2024 | short | https://www.youtube.com/watch?v=ZJKO0eoGAvM | why floats round, in a few minutes |
| 2 | Towards Cross-Platform Floating-Point Determinism | Guy Davidson | ? | https://www.youtube.com/watch?v=lSENIlWVP1g | what C++ does and does not promise about floats |
| 3 | Cross-Platform Floating-Point Determinism Out of the Box | Sherry Ignatchenko, CppCon 2024 | ? | https://www.youtube.com/watch?v=7MatbTHGG6Q | same bits on every machine, for games |
| 4 | Same Bits Without Losing MIPS: Reproducible Numerics at Full Hardware Speed | Andrew Drakeford | ? | https://www.youtube.com/watch?v=-5yzXMyyV98 | our paper's question, someone else's answer: read against it |
| 5 | Parallel Reproducible Summation | ? | ? | https://www.youtube.com/watch?v=4WkixfwWl7o | adding up on many cores with the same answer (not sure of speaker) |
| 6 | Floating Point Non Associativity in Machine Learning | ? | ? | https://www.youtube.com/watch?v=gte2Zv5UfGs | why training gives other bits on a GPU (not sure of speaker) |
| 7 | The Simple Essence of Automatic Differentiation | Conal Elliott | ? | https://www.youtube.com/watch?v=ne99laPUxN4 | slopes by the compiler, the clean idea |
| 8 | Reverse Mode AD and Optimization of GPU Kernels via Enzyme (SC'21) | the Enzyme team | ? | https://www.youtube.com/watch?v=6OeDhADBPCs | slopes done inside a compiler, on GPUs |
| 9 | Schism: A Self-Hosting Scheme to WebAssembly Compiler | Eric Holk | ? | https://www.youtube.com/watch?v=V7IxiMjKWZM | a small language that compiles itself |

## Deadlines the compiler proves

| # | Title | Speaker | Length | Link | Watch this for |
|---|---|---|---|---|---|
| 1 | Real-Time Systems, Mod-01 Lec-09 Rate Monotonic Scheduler | Rajib Mall, IIT Kharagpur (NPTEL) | ? | https://www.youtube.com/watch?v=GVqIN8HxkBI | which job runs first when all have deadlines |
| 2 | in2140 CPU III, scheduling II (RM and EDF) | University of Oslo | ? | https://www.youtube.com/watch?v=5h5ejf2RXpA | rate monotonic next to earliest deadline first |
| 3 | Embedded Systems (WCET, static and measured) | ? | ? | https://www.youtube.com/watch?v=lTYEkmeWx4k | the two ways to find the worst time (not sure of speaker) |
| 4 | Efficient DO-178C Verification: WCET Analysis | a tool vendor | ? | https://www.youtube.com/watch?v=n8-Vq4Pn2dc | how aircraft software proves its timing |

No good free university lecture on WCET found yet. Look for talks by Reinhard Wilhelm (aiT) or the WCET workshop at ECRTS.

## A learned controller proven on every input

| # | Title | Speaker | Length | Link | Watch this for |
|---|---|---|---|---|---|
| 1 | Linear Quadratic Regulator (LQR) for the Inverted Pendulum on a Cart | Steve Brunton | ? | https://www.youtube.com/watch?v=1_UobILf3cc | the LQR our gate net copies |
| 2 | The Kalman Filter [Control Bootcamp] | Steve Brunton | ? | https://www.youtube.com/watch?v=s_9InuQAx-g | the best guess of the state from noisy sensors |
| 3 | Control Bootcamp: Linear Quadratic Gaussian (LQG) | Steve Brunton | ? | https://www.youtube.com/watch?v=H4_hFazBGxU | LQR and Kalman together |
| 4 | Lectures on Nonlinear Systems (lectures 2 to 4 are Lyapunov) | Jean-Jacques Slotine, MIT | about 20 lectures | https://www.mit.edu/~nsl/videos/lectures.html | Lyapunov from the man who wrote the book |
| 5 | 4. Lyapunov Stability of Linear Systems | ? | ? | https://www.youtube.com/watch?v=XB77QAGPS3E | a short Lyapunov start, if Slotine is too long (not sure of speaker) |
| 6 | Using Logic Gates as Neurons: Deep Differentiable Logic Gate Networks | an explainer channel | ? | https://www.youtube.com/watch?v=VulM891DhI4 | the gate nets idea, explained simply |
| 7 | Convolutional Differentiable Logic Gate Networks (NeurIPS oral) | Felix Petersen | 5 min | https://www.youtube.com/watch?v=FKQfMwFZvIE | gate nets, in the author's own words |
| 8 | Differentiable Logic Gate Networks and RL (CoRL 2024) | Felix Petersen | ? | https://www.youtube.com/watch?v=YEAQlkV9JAw | gate nets as controllers |
| 9 | Introduction to FPGAs and Programmable Logic | VHDLwhiz | 45 min | https://www.youtube.com/watch?v=lmvdPQQAehQ | what an FPGA is, before we write Verilog |
| 10 | FPGA Introduction Part 1 (the LUT) | ? | ? | https://www.youtube.com/watch?v=fxpa4le_bXQ | the look-up table, the brick of an FPGA |

## Data-driven MPC

| # | Title | Speaker | Length | Link | Watch this for |
|---|---|---|---|---|---|
| 1 | Model Predictive Control, Part 1: Introduction | Lasse Peters, Bonn | ? | https://www.youtube.com/watch?v=XaD8Lngfkzk | what MPC is |
| 2 | Model Predictive Control, Part 2: Numerical Methods | Lasse Peters, Bonn | ? | https://www.youtube.com/watch?v=TtGCEzYxM_A | how MPC is solved fast |
| 3 | MPC from Basics to Learning-based Design (1/2) | ELO-X school 2022 | ? | https://www.youtube.com/watch?v=CNwV5GbTEGM | MPC that learns from data |
| 4 | Data-Driven Control with Machine Learning (playlist) | Steve Brunton | many | https://www.youtube.com/playlist?list=PLMrJAkhIeNNQkv98vuPjO2X2qJO_UPeWR | control from recorded data |
| 5 | Proof of fundamental lemma of data-driven control (Week 7, Lecture 34) | a course, likely NPTEL | ? | https://www.youtube.com/watch?v=9rKld1hT5d4 | why a Hankel table of old data can predict (not sure of speaker) |
| 6 | 2025 LIDS Seminar: Florian Dörfler | Florian Dörfler, ETH | ? | https://www.youtube.com/watch?v=BOOZGA63Gxg | the DeePC group's newest view (topic is adaptive control, not sure it covers DeePC) |
| 7 | Direct Adaptive Learning of the LQR | Florian Dörfler | ? | https://www.youtube.com/watch?v=RMT-IbHgjBQ | LQR straight from data |
| 8 | A Tutorial on Data-Enabled Predictive Control (slides, 3-hour tutorial) | Florian Dörfler | slides | https://speakerdeck.com/floriandoerfler/a-tutorial-on-data-enabled-predictive-control-deepc | DeePC itself; slides only, no video found |
| 9 | Vehicle Dynamics for Racing: Simulation-Driven Design (Penn ESE 6150) | Penn Electric Racing | ? | https://www.youtube.com/watch?v=aB9-W-LwC_Q | how a race car turns and grips |
| 10 | iRacing Driving School, Chapter 2A: Vehicle Dynamics | iRacing | ? | https://www.youtube.com/watch?v=blUk8W3ogRo | load transfer and tyre grip, from the driver's seat |
| 11 | Beginner's Guide To Racing Lines | ? | ? | https://www.youtube.com/watch?v=dkmU_M5C_zo | why the fastest line is not the shortest (not sure of speaker) |
| 12 | Learning to race using a predictive control (ICRA21) | Ugo Rosolia, Caltech | ? | https://www.youtube.com/watch?v=hC9FbAerr00 | MPC that gets faster each lap from its own data |
| 13 | Indy Autonomous Challenge (ICRA21) | Markus Lienkamp, TUM | ? | https://www.youtube.com/watch?v=7QUajkhnav0 | a real driverless race car team |
| 14 | Control Barrier Functions for Safe Robot Autonomy (ICRA 2022) | Aaron Ames, Caltech | ? | https://www.youtube.com/watch?v=EU3fciGisDc | barrier functions: safety as a rule the controller keeps |
| 15 | UW ECE Colloquium 2020 | Aaron Ames, Caltech | ? | https://www.youtube.com/watch?v=ek_cFzxyhE0 | Lyapunov and barrier functions, together |

## Learning without the way back

| # | Title | Speaker | Length | Link | Watch this for |
|---|---|---|---|---|---|
| 1 | Energy-based Approaches to Representation Learning | Yann LeCun | ? | https://www.youtube.com/watch?v=m17B-cXcZFI | what "energy" means for a net |
| 2 | Deep Learning, Graphical Models, Energy-Based Models, Structured Prediction, Pt. 1 | Yann LeCun | ? | https://www.youtube.com/watch?v=oOB4evKlEmQ | the long form; parts 2 to 4 follow |
| 3 | Benjamin Scellier, Telluride Day 3 | Benjamin Scellier | ? | https://www.youtube.com/watch?v=aO8rRt3sqPQ | equilibrium propagation from its inventor |
| 4 | Equilibrium Propagation for Complete Directed Neural Networks | Matilde Tristany Farinha, ETH | ? | https://www.youtube.com/watch?v=TqWftg8JPSM | a newer take on equilibrium propagation |

## Side topics (statistics, SPSS, physics, games, quantum)

| # | Title | Speaker | Length | Link | Watch this for |
|---|---|---|---|---|---|
| 1 | Statistical Rethinking 2023, 01: The Golem of Prague | Richard McElreath | ? | https://www.youtube.com/watch?v=FdnMWdICdRs | Bayes and causes, the best course there is; go on to 02 |
| 2 | Statistical Rethinking 2023, 02: The Garden of Forking Data | Richard McElreath | ? | https://www.youtube.com/watch?v=R1vcdhPBlXA | Bayes by counting |
| 3 | The standard error, Clearly Explained | Josh Starmer, StatQuest | ? | https://www.youtube.com/watch?v=XNgt7F6FqDU | the bootstrap, with pictures |
| 4 | Using Bootstrapping to Calculate p-values | Josh Starmer, StatQuest | ? | https://www.youtube.com/watch?v=N4ZQQqyIf6k | p-values with no formulas |
| 5 | Intro and Outline of A Brief Introduction to Causal Inference (1.1) | Brady Neal (course at causalcourse.com) | ? | https://www.youtube.com/watch?v=CfzO4IEMVUk | cause, not just correlation |
| 6 | Intro to Finite Elements, Lecture 1 | ? | ? | https://www.youtube.com/watch?v=guI1by6Vj_8 | splitting a part into small pieces to solve it (not sure of speaker) |
| 7 | Mod-01 Lec-04 Introduction to Finite Element Method | R. Krishnakumar, IIT Madras (NPTEL) | ? | https://www.youtube.com/watch?v=_-5W9RvrjvA | finite elements, the university way |
| 8 | Visualizing quaternions (4d numbers) with stereographic projection | Grant Sanderson, 3Blue1Brown | 32 min | https://www.youtube.com/watch?v=d4EgbgTm0Bg | seeing quaternions; then the interactive part 2 at eater.net/quaternions |
| 9 | How Quantum Computers Break Encryption: Shor's Algorithm Explained | minutephysics | short | search the title on YouTube (link not found) | Shor in a few minutes |
| 10 | Quantum Computing for Computer Scientists | Microsoft Research (not sure) | ? | https://www.youtube.com/watch?v=F_Riqjdh2oM | qubits as a programmer sees them |
| 11 | Shor's Factoring Algorithm, Lecture 16 of Quantum Computation at CMU | Ryan O'Donnell | about 80 min | search the title on YouTube (link not found) | Shor in full, step by step |
| 12 | Peter Shor Explains Shor's Algorithm to a Kid | Peter Shor | under 1 min | https://www.youtube.com/shorts/e5beq7cN0bM | the key idea, from Shor himself |
