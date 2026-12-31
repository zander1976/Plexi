# The list

What we are working on, in order. Ticked means: built, tested, and saved in git. Something new in the language is only done when both compilers know it, unless it says otherwise.

- [x] 1. Bits as words: `has`, `with`, `without`
- [x] 2. Tables in the source: `table states of state { ... }`
- [x] 3. Take the last one off a row: `take last of waiting as here { } otherwise { }`
- [x] 4. A picture from memory on the screen: `raylib.picture`. Python only, our own compiler cannot build games yet
- [x] 5. A room of our own, `examples/cellar`: each column of the screen asks for its wall
- [x] 6. Monsters in the cellar: a table of states, all thinking at once, and sound that spreads
- [x] 7. Two players and a tape in the cellar
- [x] 8. Our own compiler learns what the cellar needs. It builds the whole game now, the same to the last bit: `./plexi selfhost play examples/cellar`
- [x] 9. Ants: `spill 1 into ground.here`, many add to the same place and the order does not matter
- [x] 10. The slow and timing tests, when the computer is quiet. Measure WebAssembly again, and refresh `contest/RESULTS.md`
- [x] 12. Constants belong to a file, like memory does. Now all files share one set of names, so `lens` in the cellar was "already taken" by a function in `packages/space`. Same for the names of rows
- [x] 11. The tutorial and reference say for each part: what it is, what it is meant for, and what to take with you to other languages

Next: an engine like Quake, all in Plexi. Why and how is in [ENGINE.md](ENGINE.md).

- [x] 13. Real levels of Quake: `examples/quake`. Walls, light, doors, lifts, monsters and a shotgun, on the GPU
- [x] 13b. Sound, things to pick up, six weapons, armor, keys, and monsters that open doors
- [x] 13d. Water, slime and lava, trains, torches, traps, and lights that flicker or switch. Who dies can open a door, so the last level has an end
- [x] 13c. Our own compiler writes SPIR-V, and with Vulkan everything is the same to the last bit, Quake too: `./plexi test vulkan`
- [x] 13k. A modern Quake, when the old one is done. The old look stays (key M). Soft shadows from rays with the real shape, light from shots and explosions that bounces once (`glow.plexi`), real colors, colored light from the files, water that mirrors, fog, smooth walls close by, bumps and shine made from the pictures that are there (`photo.plexi`), rain and puddles (`rain.plexi`, key R). 5 to 6.5 ms a picture. Better models need somebody who can draw: that is 13m
- [ ] 13m. Better models for the monsters. *Open for Ben:* draw our own, or look for free ones?
- [ ] 13e. Show the picture with Vulkan too, a computer with its own card, and then DirectX 12. How is in [GRAPHICS.md](GRAPHICS.md)
- [x] 14. A layout for a *file*: say once how the bytes lie, and read, write and check it. In both compilers. `examples/quake` uses it, and our own compiler builds that game too
- [x] 13f. Our own compiler uses all cores for `each`
- [x] 13g. And for `together`: files that run at the same moment
- [x] 13h. Our own compiler finds who touches whom on all cores, and builds `pong` and `crates` too
- [x] 13i. `near by` finds things faster there too, with squares
- [x] 13j. And `named by`: a table of names, written in Plexi behind the source (selfhost/touching.plexi), so C, WebAssembly and the slow machine all have it. Same answers, in the same order. 3,000 cars, a million finds and changes by name: 2.3 s before, 0.09 s now in C; 182 million steps before, 17 million now in the slow machine (3,000 of them)
- [ ] 14b. Our own formats, that go from disk to memory without reading them one by one
- [x] 14c. Plexi in an editor: `./plexi server`, and an extension for Zed. The whole language, because it asks the compiler
- [ ] 15. Save, and it runs: only compile the function that changed, to our language in the middle, and let the slow machine take over at once
- [ ] 16. While it runs there, count what is slow. An AI or `evolve` looks at that, changes how things are packed and where they run, and only then machine code is made. Begun: `./plexi see` (python/see.py) gives a model all of it in one JSON, or a line now and then while it runs: the order of the steps by core and row, the loops and how much of them run on one core, the waits at the end of each `each` and if it needs the one before, how lines walk through memory, and a list of what to rethink. A change of packing it tries by itself. In `examples/learn` it found that the way back written by the compiler (24l) runs on one core. Left: an `each` for the way back (it pulls instead of adds into the weights, and keeps adding 4 to 8 at once), and the machine should know that C does simple loops several at once
- [ ] 17. Know what you can see from where, and light that moves
- [x] 18. A bot that plays a level of Quake from beginning to end: eight of the nine
- [x] 18b. When you die, the level begins again, as in Quake. A bot may stay in the same one while it finds something to do, and then it begins again too. Buttons that you have to shoot, and an axe for when nothing is left. The bot knows both
- [x] 13l. The lightning gun, and monsters that hit each other. The fish of level 5 wait: LibreQuake has no picture of one yet
- [ ] 18c. A bot that fights well enough for level 8. It steps aside now, stands still to shoot, and fetches health and shots when it needs them. That gives 43 deaths in 42 levels where it was 53, so not much: it could be luck. In level 8 it gets from 81 monsters down to 7, and then it dies in the hall. It begins there with 25 shots, and who comes from the level before has all guns
- [ ] 19. Go back in time, for more players over a bad network
- [ ] 20. Our language in the middle to CUDA. It needs a computer with an NVIDIA card to test it
- [ ] 21. Neural networks: a bigger model than `examples/writer`, against PyTorch and MLX on the same computer
- [x] 21b. Talk with a real language model: `examples/talker` reads the file of Llama 3.2 (safetensors), its words and its 1.2 billion numbers, and thinks on the GPU. All in Plexi. 300 words in a row are the same as from MLX
- [x] 21d. One network in five ways: floats of 32 and 16 bits, 8 bits, -1/0/1 and only gates. `examples/five`, and what came out is in IDEAS
- [x] 21h. Gates that learn with bits and whole numbers only, no floats and no slopes: `examples/five/voting.plexi`. 96.6 percent, and 96.8 with floats
- [ ] 21i. Who did this before us, and does it work for something harder than digits?
- [x] 21e. 8 bits as fast as they can be. A core did 10,000 digits in 804 ms and now in 55, and with floats it is 970. Two things: a `count` asks once before the loop if every index is there (`compiler/surely.py`), and `byte - 128` is written so
      that a C compiler takes the instruction that multiplies and adds 16 small numbers. On the GPU the first one helps too: 12 ms became 3.5, and floats went from 13 to 6
- [x] 21f. Who is quicker is found out sooner. Work that takes long gets two tries on the cores and two on the GPU, not seven. And the first time that something runs it asks the other cores for help after 0.05 ms, where it used to do all of it alone
- [ ] 21j. `surely.py` in the compiler that is written in Plexi. It gives the same answers without it, only slower
- [ ] 21k. Sums of floats are slow on a core, because they have to be added one after the other to be the same everywhere. A `sum` that is always added in eight rows would be the same everywhere too, and quick. Tried by hand in `examples/five`: a step of learning 1.6 times quicker on one core, it learns as well (9841 right), and the answers are the same on cores and GPU. In C with NEON the first sum is 6 times quicker, with the same bits (`bench/lanes.c`). Next: the compiler writes the lanes, in the VM, the GPU and both compilers alike, see IDEAS
- [ ] 21q. Learning quicker because of what the language knows: seven ideas in IDEAS (whole numbers forwards, eight rows of an `each` at once, the step of a weight inside the way back, no work where the slope is surely 0, the compiler picks the bits, the same weights everywhere as a test). One by one, each with `five` or `writer` before and after
- [ ] 21. Neural networks: a bigger model than `examples/writer`, against PyTorch and MLX on the same computer
- [ ] 21c. Bigger models (more than 4 GB, and the family Qwen), and many words of the question at once
- [x] 22. The NPU: `packages/npu` writes a network the way Core ML reads it, and `examples/chip` compares. All steps on the NPU, ten times faster than Plexi itself, and 0.001 off
- [ ] 22b. The language model on the NPU. It needs more kinds of steps (attention, and memory of its own), and weights over 2 GB, so in parts. Others say: slower than the GPU, but with a tenth of the power
- [ ] 22c. Why is our own network so much slower than Core ML on the same cores and GPU? What `examples/talker` learned about big sums should help everybody
- [ ] 21m. Train, fine-tune and run, as an ordinary user would. Ben, 30 Dec: "I am not trying to make a frontier model. I am trying to have basic ability to fine tune or train and run models, and how to do this efficiently in my programming language specifically." So: a model is written once (forward only), the compiler gives the backward pass (24l), weights are saved and loaded in a standard format (safetensors), a loaded model can be fine-tuned, and all of it is quick on cores and GPU. Done: `packages/tensors` keeps and reads safetensors (F32, F16, BF16, the same bytes as Python), `examples/writer` keeps (K), takes back (L) and fine-tunes on the tutorial (T), and `./plexi test writer` does all three. Numbers in IDEAS. The backward pass by the compiler is 24l (Python first). Left: speed (21n, 21o, 21p)
- [x] 21n. A step of `examples/writer` on the cores: 175 ms, now 90, and the same bits. When a row of an `each` works out some numbers and adds up a count, the compiler lets 8 rows go side by side: the count goes round once, and each row takes the number beside the one of the row before (`in_lanes` in emit_c.py, `./plexi test language Lanes`). Every row still adds in its own order. Left: our own compiler, and 4 by 8 rows for a product of two tables (see IDEAS, Eight rows side by side)
- [ ] 21o. A step is many small `each` one after the other, and the cores wait for each other at every one (a third of the time in the profile). Rows that do not depend on the `each` before could go on without waiting, on the GPU too (what MLX does, see IDEAS). With 24e and 22c. Measured after 21n: 92 waits a step, and only 6 of 90 ms outside them, so it is worth a few ms at most on the cores
- [ ] 21p. Learning needs the same 4 numbers for every weight (what it is, how much it matters, the last step, the usual step), and the same `better` for all. A `weight` that is a kind of float, and one line `better all weights`, instead of 9 times the same lines. With 24l
- [x] 24. A program that is not a game: `./plexi run`, `packages/table`, `packages/page`, `packages/fit` for a line through many columns, and only some of the rows to a function. `examples/survey` asks what others ask in SPSS and R
- [x] 24b. `packages/chart`: dots, lines and bars as a picture for a browser or a report
- [x] 24c. `packages/matrix`: tables of any size times each other, and up to 300 equations at once
- [x] 24f. `packages/system`: transfer functions and what happens when you push, like `tf` and `step` in MATLAB. `examples/curb`
- [x] 24g. Say how fast something changes, and Plexi takes the steps, also when it is not a straight line: `each cars as it for 0.01 { place' = it.speed }`. In both compilers, on all cores and on the GPU. `examples/ride`: a car on springs, and 120 dampers that try to be the best while you drive
- [x] 24i. The same when things pull each other, like a rope: all of them try together, if somebody looks at the own group (also in a function, also in another file). Against the same sums in Python: right to 3 digits after 200 steps in all packings and on the GPU. The energy of a rope of 10 balls: 1909.15 at first, 1909.10 after 1,000 steps. `examples/flag` is a cloth of 960 points
- [x] 24j. The slope of a function, worked out by the compiler: `cost'(damper)`, `cost''(damper)`, `cost'damper(spring, damper)`, and with a vec3 all three at once. In both compilers, on cores and GPU. A dice wrote 3,000 functions with `when`, loops and other functions: 12,000 slopes, none wrong. In a simulation of 500 steps it finds the best damper in 8 tries
- [x] 24l. The slope by a whole memory at once, as a network needs it: `to_first.matters = mistake'to_first.is after think()`. python/compiler/blames.py writes the way back, words in, words out, before slopes.py. A small network learns xor with it, every blame is what moving the weight does (to 1e-4), the same bits on the GPU. `examples/learn` without its blame by hand: the same mistake after 250 steps (0.00762), 0.00103 against 0.00107 after 1500, 2.0 ms a step against 2.7 (rough, others ran too). Both compilers: selfhost/blames.plexi writes the same blame_of_1() (test_both has no programs left that only Python can do, 90 random networks the same in both, and the small `examples/learn` the same to the last bit after 30 steps). Missing: the way back of an `each` as an `each` on all cores (now row by row), the biggest of a row (softmax), vec3 in between, `choose`
- [x] 24k. A controller: `examples/pole`, a pole that stands on a cart, and a map of 1,440 controllers that all get the same pushes
- [x] 24h. Bode pictures: `system.shaken` says how it answers slow and quick shaking, and `chart.by_tens` draws 1, 10, 100, 1000. `packages/trace` is a line that grows while something happens, for as long as you like in 512 places. `examples/curb`, `examples/learn`
- [ ] 24e. Sums on the GPU
- [x] 24d. Numbers with twice the digits: `double`, with `as_double`, and `as_float`, `as_int`, `root` of one. In both compilers, in C, in host/vm.c and in WebAssembly. A literal next to one keeps all its digits, a float in a variable needs `as_double`. It stays on the cores (the GPU of Apple has none), and `page.precise` writes 15 digits. A million times 0.1: as a float 100958.34, as a double off by 0.0000013. In the slow machine that took about 1.6 times as long (rough, the machine was busy). Not yet: tables of doubles, a start in memory, and `selfhost/run.plexi`
- [x] 25. Bits in memory: `on = 8000 bit` is really one bit each. You write what happens to one, and Plexi does 32 at once. Both compilers know it, and the Python one packs. `gates`, `voting` and `signs` went from 727 lines to 582 with
      the same answers. On the GPU the gates and the sums are as quick as packed by hand, but reading the pictures and counting the votes of the ten answers is not. So it was a good idea, and 25c and 25d are left
- [x] 25c. The packing in the compiler that is written in Plexi too: `selfhost/bits.plexi`. 32 bits are one int there now, reading, writing, `count(on)`, `each`, other files and contracts. 160 programs of the dice in `test_bits` give the same answer and the same ints in memory as the compiler in Python
- [ ] 25f. In the compiler in Plexi the 32 bits of an `each` still go one after the other. `bits.py` finds out when they can go at once (the kinds same, begins, next, begun), and that part is not there yet
- [ ] 25d. Counting *across* the 32: how many of these 800 rows are on, for 32 columns at once. By hand that is ten ints that add up like on paper, and `chip.plexi` is about 4 times slower without it on the cores
- [x] 25b. Whole numbers with a point: `weights = 200704 bits 8/2` has 8 bits, 2 of them before the point. Like the mask of an IP address. It means a float that is rounded when it is written. If a sum always fits in 24 bits, Plexi adds whole numbers, and the answer is the same to the last bit. Both compilers know it, and the Python one proves. `examples/five` with 8 bits: 4.1 ms, where adding floats takes 124 and by hand it was 4.7
- [ ] 25e. 4 bits, and 2, packed in one byte. And sums of more than 1,024 numbers, cut in pieces that fit
- [ ] 26. After learning (21m) and games, everything Ben asked for on 31 Dec: "We want to be able to run matlab type simulations naturally in the language, we want to be able to run statistics (frequency, distribution, etc) and machine learning and concurrency and smart memory usage and game development and distributed systems". And all of these, said yes to the same day. Then: "get all the math in at the same time": Fourier, Laplace, Hamiltonians, physics simulations and statistics go together with learning, now, not after games. Ben's course work is the yardstick: fine-tune a picture model on an imbalanced set and show the data, the curves and precision, recall, F1 and the confusion matrix; an agent loop with tools around a language model; logistic regression, nearest neighbours, a decision tree
- [ ] 26a. Units in the type: m, s, m/s, kg. Metres plus seconds is a mistake, and the integral of m/s over time is in m. Ben, 31 Dec: "we should actually be able to use eng notation and even units in the language. 1 kg * 1000g/1kg type thing. or just speed it 100km/s or just number = 100k". Then: "the size is the priority, 100m is 100 milli. the meters and stuff is there to make sure units cancel correctly". So a letter on the number is its size (`100m` is 0.1, `100k`), and a unit is a word after it (`100 m`, `100k m`), there for the compiler to check that units cancel. Only while compiling: what runs is plain numbers in SI
- [ ] 26b. Signals and sound: FFT, filters, synths, finding the pitch. Buffers of a known size, in time, without a heap
- [ ] 26c. In time, small: microcontrollers, and a proof that one tick always takes less than so long, because there is no hidden heap or stack
- [ ] 26d. Seeing without learning: filters, edges, optical flow, calibrating a camera. Every pixel is an `each`
- [ ] 26e. Solvers: linear programs and QP, sparse matrices, heat and fluids, finite elements. The MATLAB side
- [ ] 26f. Tables to ask things of, like pandas or Polars: filter, join, group by. Memory by field is already how they keep it
- [ ] 26g. Chance: Bayes, Monte Carlo, how sure an answer is. Luck with a seed is the same every time, and millions of tries go at once
- [ ] 26h. Many computers: record and replay, as `./plexi record` does for games, so a mistake between machines can be seen again exactly
- [ ] 26i. Proofs for code that has to be safe: a barrier that holds, a number that stays in its range (`./plexi prove`)
- [ ] 26j. Talking to the rest, the problems ROS has to solve rather than ROS: messages between programs, who listens to whom, clocks that agree, data that comes late or twice, our own formats (14b), calling C
- [ ] 26k. Energy as a cost: watts for each answer, so the slow machine's view (16) can choose cores, GPU or NPU for the battery
- [ ] 26l. Light: ray and path tracing, every ray an `each`
- [x] 27. Games that learn, as Ben did in C and Python. `examples/gates`: AND, OR and XOR at once, with the compiler's backward pass. `examples/tictactoe`: perfect play found twice, all 19,683 boards backwards in ten `each` steps, and minimax with alpha-beta on a stack in memory (no function calls itself). They agree on all 5,478 boards a game can reach. Two learners play themselves and nobody tells them how to play: a notebook of all boards (500,000 games in 0.3 to 0.7 s), and a network 18-64-1 that plays 128 games at once as an `each` and learns with `mistake'to_cells.is after think()` (153,600 games, 27 to 46 s with the Mac busy). The judge tries every answer to every move: neither loses a single board, as X or as O, and 1,000 games against perfect play are all draws. The network picks a best move on 4,422 of the 4,520 boards. 96 percent of its time is the backward pass, on one core (16). Not yet: a small tree search guided by the network (AlphaZero), and the 8 mirror images of a board
- [ ] 28. A lab where AI learns by playing: the pole on a cart (`examples/pole`), the rope, the car, a Quake bot, tic-tac-toe. Each one is already a state and a step `for dt`, so the same code is the game, the simulation and the place to learn. Thousands of copies at once, as `pole` already does for its map. Ben, 31 Dec: "Robotics, physics simulations, mathematics, control systems, ai, ml, statistics, game development, ai training lab (let it play games like learn to balance stuff) ... make it naturally part of the language"
- [ ] 29. Where things run is chosen, not written: today a program says `on gpu`. With the slow machine's view (16, `./plexi see`) the compiler knows who reads what, how often and how much, so it can put each memory where it costs least (cores, GPU, NPU, which cache) and keep data from going back and forth. A GPU or Core ML kernel is then just an `each` that landed there. `on gpu` stays as a wish
- [ ] 31. Weights, held well. Ben, 31 Dec: "Codebook, sparsity, LoRA and deltas all sound good. As well as others you can think of. Lets implement them all ... make it so the best choice is the easiest choice". The plain `weights = 4096 by 4096 float` gets what the compiler picks from what it knows and measures, checked so the answers stay; `./plexi check` says what it picked and why; one word chooses otherwise
- [ ] 31a. Change it while it loads: safetensors, ONNX, MLX 4-bit (later GGUF) become the layout the compiler wants (bits, blocks, the order the sums read, no zeros), and that is kept once in our own format (14b), so the next time it is only a copy from disk. Old models get the good layout too
- [ ] 31b. Blocks with their own point: every 32 weights share one mask (as `bits 8/2`, but per block, like the MX formats), 8, 4 and 2 bits
- [ ] 31c. A codebook: each weight is a place in a table of 16 or 256 numbers, like the palette of a GIF
- [ ] 31d. Zeros that are not there: known zeros are not kept or added, and 2 of every 4 where a GPU can use that
- [ ] 31e. LoRA: the big model stays as it is (4 bits, straight from the file), and only two thin tables per layer learn. Yardstick: fine-tune Qwen3 4B on this Mac
- [ ] 31f. Only what changed: a fine-tuned model kept as its difference from the base
- [ ] 31g. What learning needs per weight (the slope and Adam's two numbers) beside it, in few bits too (21p)
- [ ] 31h. The compiler picks the bits, blocks and order of every table itself (from 29 and 21q idea 6), checks the answers, and says so
- [ ] 30. What the language still lacks before it is whole, asked by Ben on 31 Dec ("language wise what are we missing? what about distributed systems and math ... or string processing and utf8"). In this order:
- [ ] 30a. Something to do as a value: give a function to a function (an integrator for any energy, a lab for any game, sort by your own order). And packages for any layout (`data`, `qp`, `physics` that do not care what an item is)
- [ ] 30b. Text: UTF-8 letters, not bytes (count, cut and step by letter, never half of one), what kind a letter is and its case in any script, building text in a room of known size, numbers to text and back, find, split, replace, trim, join, patterns that the compiler checks and runs fast, tokens for language models (BPE), sorting text. All as views like `part`, so no copies
- [ ] 30c. Numbers: complex, big ints and maths modulo a number (as in RSA), 64-bit int, and units (26a)
- [ ] 30d. Maths: LU, QR, SVD and eigenvalues, sparse tables; ODEs with steps that adapt and stiff ones; grids for heat, fluids and waves (needs memory with several indices); Adam and L-BFGS as words, not a `better` in every example; a number with how sure it is (3.2 plus or minus 0.1)
- [ ] 30e. Time and work at once: a real clock (microseconds, deadlines, a tick proven to end in time), work that overlaps (read the next batch while the GPU learns, 21o), and talking over a network
- [ ] 30f. Many machines: memory on another machine is the same question as memory `on gpu`, with a slower way between (29). The slow machine pretends a network too: late, lost and doubled messages, a machine that falls over, and because a run is always the same, every mistake can be seen again (as FoundationDB tests). Yardsticks in Plexi: Raft, and a key-value store in pieces
- [ ] 30g. The outside: calling C, and being called from C or Python, sound in and out, a camera in, our own formats (14b)
- [ ] 30h. Tools in Plexi, as a test of the language (Ben: "if we can't write a compiler or a vm or ml or games or anything else then we missed the point"): tests, a formatter, a debugger on `./plexi see`, docs from comments, save and it runs (15)
- [ ] 23. The paper: what we asked, what we measured, and what did not work

## Look again

What we decided early and what gets in the way now. When an example or a tool is hard to make, the first question is if the language is wrong. Ticked: changed.

- [x] A mistake knew its line, but not where in that line. Now every name knows its place
- [x] One field on each line of a layout. Everybody writes `{ vec3 place, int health }` at least once, so that is right now
- [x] A function for a whole group (`many float all`) was only looked at when somebody used it, so a package could be wrong and nobody knew. `./plexi check` and the editor look at all of them
- [x] `helth = 3` makes a new variable, and nobody said anything. If nothing looks at it, `./plexi check` and the editor say so now
- [x] "One answer for each kind in one line", like `each people by town`: looked at again, and no. `examples/survey` says it in four lines that everybody can read, and new grammar has to be better than that
- [x] A function `group` in the file `chart` and a layout `chart_group` got the same name inside, and the compiler said the name was taken, and not by whom. Now they do not collide, and when another name is taken the error says by whom. Both compilers
- [ ] The files of `selfhost/` are glued together to one text. A program can be a folder, so this should be one
- [x] `walk.plexi` took the same steps as Quake in one long function. Now it is a few small questions: `slowed`, `hurried`, `stepping`. What it does is the same, and swimming was easy to add
- [x] `find_file("progs/dog.mdl", 13)`: who writes a text had to count its letters. Now `count(name)` does. Both compilers
- [x] `weapons.holds` did not work when `holds` is in memory. It needed a line more, and that line said nothing. Both compilers
- [ ] In `each`, `me.state` is the new value once you wrote `state = ...`, and only others are how they were. That is in the reference now, but it still made a mistake in Quake. Should it be an error to ask for it then?
- [ ] `a.(b + 1)` still does not work. Our own compiler reads a path once from left to right, and that is worth keeping
- [x] A color could not be a constant. Now `constant sky = vec3(0.1, 0.1, 0.2)` (and `vec4`), and `sky.z` too. `examples/ride`, `pole` and `flag` lost their color functions, and their pictures are the same. Both compilers
- [x] `where number == number` could not be said. Give the item a name: `as it where it.number == number`, and the bare `number` is the variable. Without one, the error says so. Both compilers
- [ ] A package cannot use another package that changes its own memory: `tensors` could not ask `json` to read a text, because only main may tell another file to change. A package's own copy of `json`, or memory that is given along, would do
- [ ] A function cannot get a memory to fill, only one to read (`many float all`). So filling 9 tables from a file is 9 times the same lines in `examples/writer/brain.plexi`
- [ ] Names of layouts, functions and files are one list for all files: `number` in `tensors` and a layout `number` in `writer`, or a constant `numbers` and `packages/numbers`, cannot both be there
- [ ] The server for editors is in Python. In Plexi it needs a way to read what comes in while it runs, like `outside` does for a window
- [ ] A memory cannot be as big as a constant says: `many = most game` is an error, so `cells = 73728 cell` in `examples/tictactoe/net.plexi` is rows * wide worked out by hand, and changing `wide` means changing three numbers. Both compilers would need it
- [ ] An `each` over items with fields cannot begin one again with `g = game`: every field has to be set to 0 by itself
- [ ] A network is written twice: once in think() for 1,152 boards, as the backward pass wants it, and once as a function for one board, to play (`value_of`). The backward pass cannot go into a function that reads the weights itself. Until 31 Dec it did not even say so: the weights got no blame at all, and the network learned nothing. Now it is an error that says what to do
- [x] The checks of functions that take a whole memory were only in Python. Our own compiler has nearly all checks now: `./plexi test both`

The Mac goes first: Metal and the NPU. Vulkan, DirectX and CUDA wait (13e, 20).

Waits for Ben: putting the games online.
