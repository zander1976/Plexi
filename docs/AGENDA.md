# Agenda: what the language needs next

*1 January 2027. [PLAN.md](PLAN.md) keeps everything (231 open, 117 done, and some of the open ones are there twice). This page is the order, for the language itself. The numbers are those of PLAN and [NEXT.md](NEXT.md).*

## How we choose

**The use case shapes the language.** Italian grew up with opera, and German fits metal. So we do not ask "what would be a nice feature", but "what does this job want to say, and can Plexi say it that way?"
Every job has one program that tests it. Where that program comes out ugly, the language changes, not the program.

| Job | The program that tests it | What it still misses most |
|---|---|---|
| Maths, physics | arm, orbits, fluid, lagrange | matrices as values, complex and quaternions, steps that keep energy |
| Control | control, mpc, smoother | `G = 2 / (s^2 + 12 s + 20)`, matrices as values, two models at once |
| Statistics, data | survey2, bakery | formulas (`fit y ~ x + group`), fields of words |
| Learning | assignment, gpt, tune | named axes, layers as functions, the way back through time |
| Games | quake, jam | collisions in the right order, save and it runs |
| Language tools | selfhost, from_onnx | text as a value, maps, files, running a program |
| Small computers | none yet | a proven tick, devices, interrupts |
| Many machines | raft, many | memory on another machine, overlap |
| Robot car, drone | mpc, mend, detector | streams from sensors, time stamps, poses, drivers |

## What everybody takes for granted

The first question for each thing we build is not how others do it, but what they take for granted, and if it has to be so. Then a test or a number says if ours is better. If the usual way is better, we take it.

| Taken for granted | Does it have to be? | How we find out |
|---|---|---|
| Parallel programs give slightly other answers each time | No: the same bits on cores and GPU | tested; what it costs is measured, other cards still to do |
| You write where things run | Maybe not: it can be chosen, because the answer cannot change | 29 and 105: chosen against picked by hand |
| Slopes need a library, or maths by hand | No: `d cost / d w` is a line of the language | tested; through time is still open (85) |
| The fastest way alone is the best way | No: a team took 3 cores and not 18 | contest/TEAM.md; in the language with 105 |
| A matrix is a thing of its own, with its own rules | Maybe not: it is memory with sides | the same control problem in MATLAB and in Plexi, lines and mistakes |
| Text needs a heap, and memory that grows | Open | 98 and 99: the fuzzer and the editor server without one |
| A robot needs programs that send each other messages through something in the middle | Open | 106 and 107, later |

## The circle

    write a job  ->  run it in the VM  ->  see why it is slow or ugly  ->  change the way, or the language  ->  same bits? keep it  ->  again

Most parts exist apart: contracts with many ways (`contest/`), teams chosen for how they do *together* (contest/TEAM.md: as fast as the three fastest ones, with 3 cores and not 18), the VM (`see`, `vm`), the C and
assembly of a line (`machine`), `evolve` and `improve`. What is missing is that they are one thing, and part of the language. That is step 3.

## The order

*Ben, later on 1 Jan 2027: two things side by side. What makes it easier to write our own tools (text, files, running programs), and one fireworks program that runs unchanged on cores, the GPU and then several computers. So many machines no longer wait. A package written once for float and double is double, unless the program says `in float`.*

*Before that, the same day: 1, 2, 3, then 5 (the maths). 4 (time, many machines) and 6 (the car) wait. Real robots are a source of ideas for examples (an extended Kalman filter, messages between programs).*

### 1. What every job trips over
- [x] Constants of 64 bits, and worked out: `constant step = 1.0 / 60` (NEXT 1, PLAN 88)
- [x] Constants of text: `constant dog = "dog"` (NEXT 1)
- [x] `leave`: a way out of a loop (NEXT 6). Left: stories, and the way back of a net
- [ ] *Begun: `0.0 - x` and `x * (1.0 / 3)` with a double `x`, in both compilers. Left: `1e24`, `total = 0 double`.* Numbers that fit where they stand (NEXT 4)
- [ ] *Begun: `table double p` knows its sides, in both compilers. Left: `into`, `[0, 1; 2, 3]` and `given` memory.* **Tables that know their sides, and `A = [0, 1; -k / m, -c / m]`** (the plan: [TABLES.md](TABLES.md); NEXT 2 and 7, PLAN 88, 50c). The biggest one: control, physics, statistics and learning all wait for it
- [x] A function that changes memory may answer: `def take_bits(int n) changes -> int`, and `n = take_bits(3)` on a line of its own (NEXT 3)
- [ ] Names that belong to their file, then two copies of a package (NEXT 5, 14). Two models, two filters, two robots

### 2. Text and data, so that Plexi can make its own tools
- [ ] Text as a value, built in one line (98, NEXT 10), and maps (99)
- [ ] Words from the command line, files, folders, streams in and out, run a program (97, 100, 101)
- [ ] JSON in layouts (102), our own formats straight from disk to memory (14b)
- [ ] The test of it: the fuzzer, then the editor server, in Plexi (103, 104)
- [ ] 108. The tree-sitter grammar reads every example, and a test says so. It was last touched for `1e-5`; sums with `for` and newer words have not been checked. The `tree-sitter` tool is not on this Mac

### 3. The machine chooses, and we can see why
- [ ] 105. **A contract with many ways, in the language:** one interface, several ways to do it, each with what it costs (time, cores, memory, traffic). The compiler or the running program picks the *team* that is best together, not each one alone. From `contest/`
- [ ] Cores, GPU and NPU chosen, not written (29), and the order and packing with it (31h, 35)
- [ ] The VM tells all of it in one report a person or an AI can read: steps, waits, memory, C and assembly (16). It now takes `see`, `machine` and `report`
- [ ] Save, and it runs (15). Change a constant while it runs, and play any run again (96)
- [ ] 110. One command that others can run on their card, and send us what it says: which card, did Vulkan really run, were the bits the same. Today the test skips Vulkan without a word when it is not there. Then ask for it in the README
- [ ] A scorecard for each job in the table above: lines, time, memory, what was ugly. Each version of the language is measured against the last one (109)

### 4. Time, and many at once
- [ ] A clock, deadlines, priorities, work that overlaps (30e). `every 1 ms within 400 us`
- [ ] A tick proven to end in time, on a small computer without an operating system (26c, 45)
- [ ] Ranges and units in one pass (81), intervals (84): what the proofs stand on
- [ ] Memory on another machine, as `on gpu` is today (30f, 49)

### 5. The maths that is left
- [ ] Complex, quaternions and poses as kinds of number (93, 41, 64)
- [ ] Transfer functions as written (89), physics that keeps its energy (94), collisions in order (91)
- [ ] The way back through time (85), named axes (92), probabilistic programs (95)

### 6. The car, all in Plexi
- [ ] 106. **Streams from sensors:** a lidar, a camera or an IMU writes into a ring of known size, each row with its time. Ask for "the newest", "since last time" or "at time t". A scan is an `each`, so it goes to the cores or the GPU as it is
- [ ] 107. What ROS 2 does, one at a time: messages (a layout), topics (`tell`, `announce`), transforms between frames (41), record and replay (26h), parameters (96), launch. The hard part is not these, it is the drivers
- [ ] First a bridge that speaks the ROS 2 wire format (26j), so the car drives with half of it in Plexi. Then one node at a time. Lidar first, from recorded data. `examples/lidar` (made-up scans) has the list of what the language misses at its top

## Not now
More kinds of learning (32), more examples of maths, CUDA, Vulkan and DirectX. They add programs, not language, or need another computer.

## openai/math
[The collection](https://github.com/openai/math) has 821 manuscripts of proofs by an AI, 42 percent of the main results checked in Lean by their own count. We read the catalogue, not the proofs. Nearly all of it is pure maths, and most of the fast
algorithms only win at sizes nobody has. What may be of use:

| Result | For us |
|---|---|
| 238. The Thorp shuffle mixes N cards in about log N rounds | the best fit: each row finds its own place, without memory. Look at it for the shuffle in `packages/data` |
| 124. Three machines, equal jobs that wait for each other, in polynomial time | background for 105. Ours have unequal jobs, so it does not apply as it is |
| 104. Faster ways to solve mean-payoff and parity games | making controllers that keep a promise (39) |
| 107, 130. Matrix multiplication and Fourier with fewer steps | theory only. The gain for Fourier begins at 10^-13 |
| How they check: a statement in Lean next to each paper | promises written out as Lean statements (68) |
