# The examples, by field

*A plan for PLAN 48, 1 January 2027. Ben agreed to the drop, the three joins and the name `lqr`, and those are done (see "Decided"). The folders of the fields wait until the compiler branches are merged.*

81 folders and 4 loose files. "No test" means: `check` is run on it, and nothing looks at what it says. **[C]** means: this rewrite was made in a copy and `./plexi check` took it. It was not run, so the numbers still have to be compared.

**In short:** 11 folders, one for each field. 14 examples to rewrite, 3 to join with another one, 1 to drop, and `lexer.plexi` goes to `selfhost/`, where it belongs. The rest stays as it is.

## Decided, and done

- **Found by name.** `./plexi run curb`, `examples/curb` and `examples/control/curb` are the same, wherever it sits, for every command that takes a program. Old names work too, and it says what the new one is. If two match, it names them. All of it is in `python/where.py`.
- **Dropped:** pong.plexi. Its name leads to pong.
- **Joined:** motion is `orbits/motion.plexi`, tones is `filters/tones.plexi`, and steps is `./plexi from onnx MODEL.onnx --steps`. Their numbers and pictures are the same as before, and now they are tested.
- **New name:** control is lqr. `survey2` keeps its name for now, and no example was rewritten.
- **Tests do not skip in silence.** `./plexi test` says how many were skipped, and why. A test skips only for what is not in this project, and `python/tests/needs.py` is where it asks. When an example is gone, its test fails.

The table below is how it was before this.

## The table

| Example | What it does | Verdict |
|---|---|---|
| **maths** (5) | | |
| lagrange | the best x under a constraint: a box, a portfolio, a hanging chain | **rewrite**: `risk` as 4 by 4 and `sum(... for j)`, main:31, 57, 62, 196 [C] |
| workshop | the MATLAB tour: solve, ode, lowest, heat on a plate | keep |
| optimisers | SGD, momentum, Adam and AdamW in one valley | keep |
| anneal | a trip, a magnet and a timetable, without slopes | keep; ising:13 says a constant cannot be worked out, and now it can |
| shannon | entropy, Huffman, Hamming | **rewrite**: `leave` for `is_done`, main:98 [C] |
| **physics** (7) | | |
| orbits | motion from the energy, and what stays the same (Noether) | keep |
| motion | the same idea, smaller, with a picture. No test | **join** with orbits: its picture is what orbits lacks |
| attitude | a spinning racket that flips | keep |
| fluid | vortices behind a post | keep |
| elements | finite elements: a rod, a beam, a plate | **rewrite**: the 4 by 4 of a beam as one matrix, for 11 `when`s, main:175-191 [C, the matrix alone] |
| circuits | RC, RLC, Bode, Heaviside | **rewrite**: `A = [...]` and `state.model`, main:183-188; `h = find_answer(w)`, main:192 [C] |
| quantum | Bell, Grover, Shor | keep |
| **control** (12) | | |
| control, to be called lqr | a pole on a cart: LQR and Kalman | keep; the best one for the new matrices. Q, R and noise wait for the package |
| pole | the same cart as a game, with units | keep |
| curb | one wheel drives up a curb | keep; `weight` and `spring` can have units, main:16 |
| ride | the same car as a game | keep |
| lyapunov | how far over can it still be saved? | **rewrite**: units that are comments now, main:30-35; `A = [...]`, main:106-112 |
| koopman | a pendulum as a line in 9 numbers | **rewrite**: sums as on paper, main:187-191, 270 [C]; line_a and lift_a given whole, main:241-252 |
| smoother | Kalman back and forth, and EM | **rewrite**: A and C in one line, main:37-44; needs a discrete `state.model` |
| mend | a small net mends a Kalman filter | keep |
| particles | a lost robot finds itself | **rewrite**: the covariance of ekf.plexi is 12 lines by hand, ekf:36-41 and 58-63 |
| mpc | a car plans 2 seconds ahead around things | keep |
| barrier | a safety filter around any controller | keep |
| arm | robot arms, the Jacobian, a path | keep; the frames stay by hand until a matrix is a value |
| **signals** (4) | | |
| tones | which notes are in a sound? No test | **join** with filters: the same three notes |
| filters | keep one note of three | keep, and it begins with tones |
| seeing | blur, edges, and what moved | keep |
| lidar | made-up scans in a ring. No test | keep: it is the list for PLAN 106. It needs a test |
| **statistics** (12) | | |
| survey | a regression, as in SPSS or R | keep |
| survey2 | a whole SPSS job: clean, merge, crosstab | keep, but call it `trial`: a 2 says nothing |
| bakery | a million sales: filter, group, join | keep |
| bootstrap | how sure, without a formula | keep |
| brake | a stopping distance from physics and data | keep; the README shows it. Units would fit |
| causal | does the pill help? | keep |
| bayes | from a coin to a line | keep |
| likelihood | Fisher, in three cases | keep |
| gp | a curve and how unsure it is | keep |
| odds | darts for pi, and a mean of few numbers | keep |
| guesses | how good is a guesser? No test of its own | keep |
| quant | the price of options | keep |
| **learning** (20) | | |
| gates | AND, OR, XOR: the smallest net | keep: the first one to read |
| learn | a net paints a gnome while you look | keep |
| digits | the smallest net for the digits | keep: the second one to read |
| pieces | digits from a file bigger than memory | keep |
| assignment | a conv net and a report, as in a course | keep |
| tune | LoRA: one more thing, small | keep |
| five | one net, five ways to write numbers | keep; it has the digits for 7 others |
| gatenet | nets of bits and gates | keep; digits.plexi is nearly that of five |
| kan | a curve on each edge | keep; head.plexi is for the most part assignment/net.plexi |
| forward | learning without backprop (Hinton) | keep |
| equilibrium | learning by settling | keep |
| hopfield | memory as a valley, and dreams | **rewrite**: six sums as on paper, boltzmann:48-81 [C, two of them] |
| jepa | guess the summary, not the dots | keep; `sum(...)` is refused in what is learned (see below) |
| gpt | a small GPT from scratch | **rewrite**: 12 sizes by hand become `batch * context`, net:15-30 [C] |
| writer | learns to write Plexi, in a window | **rewrite**: 7 sizes by hand, brain:17-26 |
| talker | talks with Llama or Qwen, and an agent | keep |
| search | finds by meaning | keep |
| detector | what is in a picture, with RF-DETR | **rewrite**: `leave` for `is_over`, main:132-152: it looks through 27,300 rows 300 times, also when it is over |
| lab | 4096 carts learn to keep a pole up | keep |
| tictactoe | learns by playing itself | keep |
| **games** (10 + 2 files) | | |
| cellar, duel | walk in a cellar; throw kegs over a network | keep; **step** below |
| crates, pong | a heap of 10,000; pong in parts | keep; **step** below |
| quake | a real level of Quake | **rewrite**, only the loops: `leave`, bot:224, walk:121, 228, ray:93, level:300; **step** |
| jam, keg, village, orcs | a puzzle, a tower game, a 3D village, a brawl | keep |
| meadow | sheep, and how files fit together | keep: it teaches |
| swarm.plexi | a game in one file, drawn by the host | keep |
| pong.plexi | pong in one file | **drop**: pong shows more. Four tests use it, and get swarm or pong |
| **graphics** (5) | | |
| fireflies, fireworks | who is closest; New Year's Eve | keep; **step** in fireworks |
| flag, galaxy | a cloth; 20,000 stars that pull | keep; **step** in flag |
| light | a path tracer, the same bits everywhere | keep; `leave` at trace:150 |
| **tools** (3 + 1 file) | | |
| from_onnx | a model becomes a Plexi program | keep: `./plexi from onnx` is this |
| steps | what is inside a model of ONNX. No test | **join** with from_onnx, as one of its words |
| given | give a function, a file, a layout | **rewrite**: it says it shows all, and `table` is not in it |
| enemy.plexi | 41 lines for `./plexi layout` | keep |
| **machines** (2) | | |
| many | training on many, the same bits | keep |
| raft | five machines agree | keep |
| **hardware** (1) | | |
| chip | one net on cores, GPU and NPU | keep |
| *lexer.plexi* | the first step of our compiler | move to `selfhost/lexer.plexi` |

**step**: `constant step = 0.0166667` can be `1.0 / 60`, in cellar:20, duel:14, fireworks:38, flag:13, pole:17, ride:16, crates:12 (and physics:5), pong:27, quake:34. One commit for all of them. It changes the last bits, so a tape of before no longer plays the same.

## What the rewrites ask of the language

- **`sum(... for j)` is refused in what a net learns from** ("'summed_1' is a ?", tried in jepa main:84). So jepa, and the nets like it, keep their loops. This is the biggest gain of all for learning.
- **packages/state takes tables only for A, B and C of a continuous model.** Smoother and koopman need a discrete one, and control, koopman, lyapunov and smoother set Q, R and noise number by number (control:98-102, 152-158).
- **`as_double(0)`** and its like are there 353 times, in 27 files. Wait for "numbers that fit where they stand" (AGENDA 1).
- No example uses `physics.spring`, or the packages `physics`, `complex`, `input` and `matrix`. Crates, orcs and pong each have their own physics.plexi.

## What a move breaks

`./plexi check examples/FIELD/curb` works today: tried with curb and control in one more folder. `run` reads packages from the root and runs in the folder of the program (python/play.py:172-181), so it should work too, but only `check` was tried. A folder without `main.plexi` is an error, and nothing finds an example by its name yet.

| What | Where |
|---|---|
| Tests | 70 files in python/tests have paths. **The danger: many skip when a file is not there**, so after a move they skip, and still look green |
| Loops over `examples/` | test_cli.py:68 fails on a folder of a field. test_language.py:4772 and test_read.py:126 then test nothing, and say nothing |
| The compiler | lexer.plexi: selfhost/build.sh:28, selfhost/from_wasm.sh:42, python/selfhost.py:26, python/names.py:77, test_lexer.py:88 |
| Commands | python/cli.py:87 (from_onnx), python/measure.py:27 (enemy.plexi), bench/crates.py:46, bench/many_orcs.py:49, 65 |
| Digits | `../five/mnist/` in assignment, digits, forward, gatenet, kan, pieces, tune. **Nothing breaks if all eight move together** |
| The docs as data | `../../docs` in gpt main:33, shannon main:269, talker main:46, search/books.txt; and the tests of agent, gpt and shannon that copy that depth |
| Scripts | `../..` in detector/get.sh:10 and many/machines.sh:11, 14, 15; `parent.parent.parent` in writer/book.py, which also orders its book by path: made again, it is another book |
| .gitignore | 26 lines. Models, digits and levels are not in git: they stay behind, and then git sees them |
| Text | 29 files in docs, README.md, the comments on top of each example. The editors have no paths |

Two names are in the way: `examples/control` is an example and would be a field too, so it becomes `lqr` first. And the field is `machines`, because `many` is taken. Names stay unique over all fields: programs are built by their last name.

## Small steps, each green

*Done: 1, 4 (without `trial`) and the drop and the joins of 8. Of 2: cli.py, the loops, and the tests that can skip. Left of 2: the other tests, two in bench/, and .gitignore.*

Before step 1, write down how many tests are skipped. After each step that number has to be the same.

1. **Find by name.** One function, `where("curb")`, looks in `examples/` and one folder deeper, and refuses two of one name. `./plexi` uses it for `curb` and `examples/curb`, so old commands keep working. `every()` gives all examples. Nothing moves.
2. **Tests, bench and cli.py ask `where()` and `every()`.** Still nothing moves. .gitignore gets `examples/**/five/mnist/` and so on.
3. **`lexer.plexi` to `selfhost/`**, alone, with the five places above. The seed has to give the same bytes.
4. **`control` becomes `lqr`, `survey2` becomes `trial`.** Alone, because their names are in tests and docs.
5. **One field for each commit**, the easy ones first: graphics, signals, physics, maths, statistics, control, machines, hardware, games, tools. The `../../docs` of shannon goes with maths.
6. **Learning last, all 20 at once**, with its docs paths. In each checkout, move `five/mnist`, and the models of talker, search and detector, by hand. The same for `quake/id1` with games.
7. **Docs and comments**, with one script. LESSONS and the done parts of PLAN may keep old names: step 1 finds them.
8. **Then** the joins, the drop, and the rewrites: one for each commit, each with its numbers compared before and after.

Steps 1 to 4 can be done while others work. Steps 5 to 7 cannot.

## Jobs without a good example, and five new ones

Small computers have none, the robot car has no messages between programs, and the language tools are all very big.

1. **control/ekf**: a car follows GPS and wheel speed with an extended Kalman filter. F and H are `d move / d x`, and `P = F P F' + Q` is written with `sum( )` (checked in a small copy). PLAN 50g.
2. **hardware/motor**: a motor held at its speed, a tick of 1 ms with a fixed amount of work, pins and a sensor made up. It shows what 26c and 45 still need.
3. **machines/nodes**: a lidar, a map and a driver as three programs that send each other messages with a time. PLAN 106 and 107, and the first step to the car.
4. **tools/log**: reads a log of a server, counts the errors for each hour, and says what is odd. Small, and it tests text, maps and files (97 to 99).
5. **games/bridge**: build a bridge of `physics.spring`s and drive over it. The first example that uses `packages/physics`.
