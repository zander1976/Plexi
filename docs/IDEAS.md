# Ideas that could matter outside of Plexi

What we tried, what came of it, and who was there before. If an idea is old, that is good to know: then somebody tested it.

## What waits is data
A function that is waiting is an item in a group. It can be counted, found, stopped and saved, and it survives a change of
its own source. Other languages hide this in threads, coroutines or promises, where nobody can ask "who is waiting, and for
what?".
*Before us:* Lua and Unity have coroutines for games. Smalltalk could save a whole running system. Temporal and others keep
long jobs in a database. We do not know a language where ordinary waiting functions are ordinary memory that ordinary code
can ask about.
*Proof so far:* one game, `examples/jam`. *Not solved:* a story cannot wait inside a loop over a group.

## The code says what, the memory says how it is found
`packed by field`, `touching by position and half` and `named by kind and number` stand where memory is made. Changing them
never changes an answer, and the slow way stays in as the judge.
*Before us:* databases, since the seventies. Jai and Odin can switch how a group is packed.
*Proof so far:* all games play the same to the last bit in every packing.

## Contracts with many ways
A package has one simple version that is surely right, and any number of clever ones. A trial finds the wrong ones, and the clock
picks the winner. So it does not matter if a person or an LLM wrote it.
*Before us:* superoptimizers, PetaBricks (a language where the compiler picks between algorithms), and testing against a
simple model.
*What we learned:* one good new way gained more than any search over the ways we had.

## A loop that says order does not matter
`each` lets an item see everything as it was and change only itself. So any number of cores gives the same answer without a
lock, and messages still come in order. It is short enough to be the normal way, not the special one.
*Before us:* shaders on graphics cards, ISPC, Futhark, and parallel loops everywhere. Those leave it to you not to break it,
or do not allow messages.
*Proof so far:* fireflies, gnomes, and orcs that hit each other, with a race detector watching.

## Cores or GPU is a question for memory, and the clock answers it
`on gpu` stands where memory is made, like `packed by field`. Because both give the same bits, a running game can try both and keep the fastest, and nobody
can see which one did it.
*Before us:* Futhark, Halide, Taichi, Mojo and CUDA all put loops on a GPU. Halide also keeps what and how apart. Most let you choose the place in the code, and
say that the last bits can differ. We have not looked hard for one that races them inside the running program.
*Proof so far:* `examples/galaxy`, `examples/learn` and 12 random programs, on one Mac. Loops behind each other go in one trip.
*Not solved:* an item cannot write in another item, and sorting on the GPU needs that.

## MLIR, and the part for networks (NPU)
We tried both on 28 December 2026, outside of the compiler.
- *MLIR* works here: one loop by hand went from its `gpu` words to SPIR-V, and with SPIRV-Cross to Metal. What came out is nearly what `emit_gpu.py` writes itself,
  but without the line that forbids fusing sums. So for a Mac it is two big tools more for the same result. For graphics cards of NVIDIA and AMD it would save much.
- *The NPU* can only be reached through Core ML, and only with a whole network, not a loop. Eight layers of 512 wide, 256 at once, through Core ML: cores 0.55 ms,
  GPU 0.92, NPU 0.24. For 1024 wide and 1024 at once: 3.8, 2.3 and 2.0. The small network of `learn` stayed on the cores, also when we asked for the NPU.
- *What the NPU taught us* (30 December): Core ML takes a model from memory, without files. It keeps looking at the weights after loading but does not hold on to them, so who lets go of them gets
  answers as if all weights were 0, and no mistake is said. It knows the bend `softsign`, but only on the cores: every layer went there and back. As three small steps (how big, plus 1, divide)
  it stays on the NPU, and that made the whole network six times faster, together with turning the table around over there and not on the cores.
- It counts with 16 bits, and answers were up to 0.001 off. So it can never be a word in `memory`, because those do not change the answer. It has to be said in the
  code, where everyone can see that this answer is *about* right.

## Eight rows side by side
*30 December 2026, M4 Max, `examples/writer`, a training step on all cores, the same program.* The slope of a weight is a sum: `count here below spots { total = total + asks.(a + here * 128).blame * calm1.(b + here * 128).is }`. The next row has the same `a` and the next `b`. One row after the other reads one number of every line of memory, 2,048 times.

| what changed | ms a step on the cores | bits |
|---|---|---|
| one row after the other | 175 | 18d5206e |
| 8 rows side by side: the count goes round once, and inside it the 8 rows each take their next number | 90 | 18d5206e |
| the GPU, for comparison (not changed) | 13 | 18d5206e |

- The compiler does it (`in_lanes` in `emit_c.py`), the source did not change. 25 `each` of the writer have it: all of `weigh`, and most of `answer` and `ask_who_is_to_blame`.
- It may, because the rows of an `each` do not look at each other, and there are no pointers: the compiler knows every memory a row reads, and that nothing it writes is read by another row. A C compiler cannot know that.
- Every row adds in its own order, as before, so the answer is the same to the last bit, on one core, all cores and the GPU. The VM and our own compiler need nothing for that. (Lanes *inside* one sum change the order, so there everybody has to agree on the same fixed order.)
- If a row could read outside memory, those 8 go the ordinary way, and the message is the usual one. 4 rows at once: 98 ms, 16: 90.
- *What is left:* 92 times a step the cores wait for each other, but only 6 ms of the 90 is one core alone, so 21o is worth a few ms at most. More is in reading each number for more than one row: `weigh` is a product of two tables, and 4 by 8 rows (also the next `a`) would read a third as much. Our own compiler does not have lanes yet: it would need the same shape check, and names that become `name[l_]`.

## A language model, and what it taught the compiler
*30 December 2026, one Mac (M4 Max), Llama 3.2 with 1.2 billion numbers of 4 bits, one word at a time.* The first version of `examples/talker` was right and slow: 31 ms for each word. MLX of Apple takes 2.1.

| what changed | ms a word |
|---|---|
| every row of a table is one long sum on one GPU thread, 65 trips a word | 31 |
| rows cut in pieces, so thousands of threads have something to do | 20 |
| a journey goes on through loops, `when` and functions: 1 trip a word | 8.0 |
| what does not look at its own old value is written in place, without a copy | 7.4 |
| pieces of 128 numbers instead of 256 | 6.9 |

- Only the second line is about how the program is written. The others are the compiler, so every program with memory `on gpu` has them now, and the source did not change.
- `each x as v at i where i >= from and i < end` visits only those rows. No new words were needed: what the source said already was enough to know it.
- If something goes wrong on a journey, the cores go through the same code again, skip what is done, and do the rest. So one text of the loop is enough for both.
- *What is left:* MLX is still 3 times faster. It adds with 32 threads that work as one, and lets work that does not depend on each other overlap. Plexi does each `each` after the one before it.
- *The NPU:* others measured 47 to 62 words a second for this model there, with about 2 watt where the GPU takes 20. We did not measure that. So it is not for speed, it is for the battery.

*31 December 2026, the same Mac, Qwen3 4B Instruct (2507) with 4 billion numbers of 4 bits, 2.26 GB.* The same `examples/talker`, with three things more: places that are too big for an int in bytes are counted in ints and halves, scales are bfloat16 instead of float16, and what each head asks and has is made equally loud first.

| | ms a word | the words |
|---|---|---|
| Plexi, float32 | 16 | 43 of 43 the same as MLX |
| MLX, bfloat16 | 7 to 8 | |

- The first scores are 0.31 apart from MLX, but 0.00009 apart from MLX made to work in float32 too. So all of that is bfloat16, and every word is still the same.
- The gap is 2 times here, and 3 times for Llama 1B: a bigger model spends more of its time reading the 4-bit tables, and that part is as good as MLX's already.

## A model of somebody else, as a program of our own

*30 December 2026.* RF-DETR finds things in pictures, and in Ben's car it found him. Roboflow trained it with PyTorch and gave it away as ONNX: a list of 1,424 steps with 27 million weights. ONNX Runtime goes through that list while it runs. `./plexi from onnx` writes it down as Plexi instead: a memory for every table and a function with an `each` for every step, so the model is a program like any other, and the compiler sees all of it.

- *What only depends on sizes is gone.* 594 of the 1,424 steps give the same for every picture: 427 constants, and Shape, Sqrt and Div of sizes, Cast, Slice, Where on masks. They are worked out once, before the program is written. 129 more (Reshape, Unsqueeze) are no step at all: the same memory, other sizes. 701 are left.
- *The weights stay where they are.* `load w from "model.onnx" after 41169` takes each table from the file of the model, without a copy. The ONNX file is read by a protobuf reader in Plexi (`packages/onnx`), and by its twin in Python that writes the program.
- *Right:* the boxes are 0.0001 off from ONNX Runtime, the scores of all 91 kinds too, and each of the more than 800 results on the way is at most 0.0085 percent of its biggest number. D-FINE Nano, another detector with other steps (Pad, MaxPool, Resize), as well: the same 300 kinds, boxes 0.005 dots off. On a photo: the same stop sign at 0.96, the same fire hydrant at 0.97, to the dot.
- *Slow:* 1 s for a picture on the cores, where ONNX Runtime takes 32 ms. The first version took 1.8: the weights of a MatMul were read with steps of 384, and turning them around once when the program begins made both go through memory in order. The rest is the same as in `examples/talker`: sums one after the other, 700 small `each` one after the other, every step its own memory. On the GPU it is 2 s. What to do is in the program for anybody to see, and that is the point: 21r.

| step | how many | in Plexi |
|---|---|---|
| Constant, and Sqrt, Cast, Slice, Shape, Div, Concat, Where... of sizes and masks | 594 | worked out before |
| Reshape, Unsqueeze, Cast of floats | 129 | the same memory |
| MatMul, Gemm, Conv | 140 | a sum for each number |
| Add, Mul, Div, Sub, Erf, Sigmoid, Relu, Sin, Cos, Exp, Not, Greater, Where... | 327 | one `each` |
| LayerNormalization, Softmax, ReduceSum, ReduceMax | 66 | two or three `each` |
| Transpose, Slice, Concat, Expand, Gather, Tile, GatherElements, Split | 165 | where each number comes from |
| GridSample, TopK | 3 | written out |

## One network, five ways to write down its numbers
*30 December 2026, one Mac (M4 Max), `examples/five`.* Ben asked why a network needs floats, if it only adds things up. So here are five, that all learn the same 60,000 digits that people wrote, and are asked
10,000 others. Learning and answering is all Plexi, except for the second one: that answers on the NPU. The times are for all 10,000 answers together. The computer was not quiet, so they are rough.

| | right of 10,000 | weights in KB | one core, ms | all cores | GPU |
|---|---|---|---|---|---|
| floats of 32 bits | 9829 | 1052 | 1060 | 94 | 14 |
| floats of 16 bits, NPU | 9829 | 526 | | | 5.7 (NPU) |
| 8 bits, all weights of a cell share one size | 9830 | 267 | 760 | 69 | 12 |
| only -1, 0 and 1, and cells that are on or off | 9686 | 69 | 17 | 1.6 | 0.7 |
| only gates, like AND and XOR | 9677 | 375 | 33 | 3.5 | 0.7 |

- **For answering, floats are not needed.** With 8 bits it knows the same digits: 9830 and 9829. All 784 weights of a cell share one size, like all houses of a street share the first half of an address.
- **Without multiplying it is 60 times faster on a core,** and it costs 1.4 percent of the digits. 32 weights are two ints, and a sum is counting bits. But it has to learn like that from the beginning.
- **Gates learn too.** A gate is four answers, for 00, 01, 10 and 11. While learning those are numbers between 0 and 1, and at the end they are rounded. 32,000 gates know 9677 digits, after 25 seconds of learning. The 375 KB are nearly
  all for who looks at whom, as three ints for each gate. The gates themselves are 16 KB. The idea is from Petersen and others, 2022.
- Whole numbers add up to the same in any order. So on one core, all cores and the GPU every answer is the same, and nobody has to forbid the compiler anything. With floats that costs speed: it is one reason why the first row is slow.
- Learning still uses floats, in all five. The steps are so small that they vanish in 8 bits. But see below.
- *What is not fair:* the last two are other networks than the first three, and one run each. 16 bits went to code of Apple, that knows the chip better than we do. And 8 bits could be faster: the processor has instructions for exactly this, and we do
  not use them yet.
- *What it showed about us:* for the first row Plexi picks the cores by itself, and the GPU is 4 times faster. It decides too early.

**Later the same day** the compiler learned three things, and the table looks different. The network and the answers are the same.

| ms for 10,000 answers | one core | all cores | GPU |
|---|---|---|---|
| floats of 32 bits | 970 | 86 | 5.9 |
| 8 bits | 55 | 4.7 | 3.5 |
| only -1, 0 and 1 | 19 | 1.7 | 0.7 |

- *An index was asked about for every number.* `count j below 784 { a = from + j ... }` now asks once, before the loop, if the first and the last one are there. If they are, there is a second loop without questions, and a C compiler can do 16 at once in
  that one. If not, the old loop runs, and says which line is wrong.
- *Whole numbers can be added in any order,* so 8 bits went 15 times faster on a core. Floats cannot: they have to be added one after the other, or the answer is different on another computer. That is the price of floats that nobody talks about.
- So with 8 bits one core does what all cores together needed for floats before, and more, and the GPU is quicker with 8 bits than the NPU with 16 (5.6 ms).

### A mask for the point
Ben asked if a number could have a mask, as an address on a network has: so many bits are the street, and the rest is the house. `weights = 200704 bits 8/1` is that. It means "a float, rounded to the closest of these 256", so there is nothing new to learn.

What makes it quick is a small proof. `total = total + weights.a * seen.b`, 784 times: each of those is at most 128 * 128 steps, and all together stay below 2 to the power of 24. A float has room for exactly so many. So it would never round, and
then whole numbers in any order give the same answer. If the proof fails, it stays with floats. So whoever writes the program never has to choose between right and quick.

| ms for 10,000 answers, 9830 right | one core | all cores | GPU |
|---|---|---|---|
| 8 bits by hand, with shifts and 262144 in it (132 lines) | 55 | 4.7 | 3.5 |
| `bits 8/1`, and it reads like the one with floats | 45 | 4.1 | 4.4 to 7 |
| the same, but added as floats | 1349 | 124 | |

- A dice wrote 1,800 programs with such sums. Each ran with whole numbers and with floats, and not one bit was different. The first 30 found a mistake: `total = 0.0` inside a loop did not begin again.
- *Before us:* fixed point is as old as computers, and Doom did everything in 16/16. Ada has types for it. That the compiler goes from floats to whole numbers because it can prove that nobody sees it: we have not found that elsewhere, but did not look
  hard enough for a paper.
- *Not yet:* 4 bits still take a byte, and the proof stops at 1,024 numbers of 8 bits. A language model has longer rows than that. Then the sum has to be cut in pieces.

### Blocks with a point of their own
Ben, 31 Dec: "make it so the best choice is the easiest choice". With `bits 8/1` somebody still has to know where the point goes. `weights = 200704 bits 4 by 32` does not ask: every 32 weights find their own point when the table
is filled, from the biggest of them, as the MX formats of OCP do. The program reads like the one with floats. The same network as above, after the same 10 rounds of learning, the Mac busy, one run each:

| ms for 10,000 answers | right of 10,000 | weights in KB | all cores | GPU |
|---|---|---|---|---|
| floats of 32 bits | 9829 | 1052 | 36 | 10 |
| `bits 8/1`, one point for all | 9830 | 267 | 5.2 | 5.6 |
| `bits 8 by 32` | 9828 | 273 | 181 | 36 |
| `bits 4 by 32` | 9829 | 142 | 210 | 42 |
| `bits 2 by 32` | 9676 | 76 | 200 | 43 |

- *4 bits are enough,* if 32 share a point: the same digits as floats, in an eighth of the memory. 2 bits lose 1.5 percent, as -1, 0 and 1 did.
- *But it is the slowest row.* Every weight is taken out of its byte, its point read, and made a float, and then floats are added, one after the other. `bits 8/1` is fast because the sums are whole numbers;
  for blocks that proof has to be made per block, and then one multiply by the point. That is next, and the reason the GPU is only 4 times slower and not 40: there the reading is not what costs.
- *And then it was made.* A sum goes block by block now: inside a block the codes are whole numbers, exact, and then one multiply by the two points. With what it sees in `bits 8 by 32` too,
  the first layer in `bits 4 by 16` (so a block never has two cells) and the first layer's answers kept again in `bits 8 by 32`, both big layers are whole numbers. The Mac busy, two runs each:

| ms for 10,000 answers | right of 10,000 | weights in KB | all cores | GPU |
|---|---|---|---|---|
| floats of 32 bits | 9829 | 1052 | 35 to 43 | 5.8 to 6.0 |
| blocks, floats one by one (before) | 9829 | 142 | 195 to 229 | 17.9 to 18.4 |
| blocks, whole sums per block | 9829 | 148 | 42 to 45 | 7.4 |

  Not as fast as floats yet: where the blocks of the two tables do not begin together, it goes 16 at a time, and floats on the cores add 8 cells side by side, which a loop that stops at every block cannot.
- Nothing was tuned on the 10,000: the point is chosen from the weights alone.

### And then learning without floats
Ben's next question: can it learn in bits too? `examples/five/voting.plexi` has the same 32,000 gates with the same wires, and there is no float in it.

- For bits a slope is a question: *if this one was the other way around, would the answer be too?* For `a and b` that is so for a if b is on. That is exact, it is a bit itself, and 32 examples ask it at once.
- From the ten answers it goes back through the layers. For each example a gate hears "flip", "stay" or nothing. If the two gates behind it do not agree, it hears nothing.
- Each of the four answers of a gate has a whole number from -301 to 300. Every flip or stay moves it by 1, and its sign is the answer. That is all.

| right of 10,000, with three different wirings | | | | seconds to learn |
|---|---|---|---|---|
| learned with floats and slopes, 40 rounds | 9677 | 9686 | 9684 | 25 |
| learned with votes, 100 rounds | 9663 | 9664 | 9668 | 13 |

- So it is 0.17 percent worse, and a round is five times faster. The two numbers that it needs (300 votes, and 40 gates more to be sure) were picked with 10,000 digits from the learning set. The first tries did look at the real test, and those
  settings were not used.
- *Before us:* others learn with bits as well, under the name Boolean logic deep learning. We did not compare with them yet, and do not know if somebody did exactly this. That has to be looked up before it goes in a paper.
- *What we do not know:* if this still works for something hard. Digits are easy.
- *What it says about the language:* `gates.plexi` and `voting.plexi` packed bits by hand, and counted them by hand. That is what a language should do, so now it does.

### Bits that you do not see
`on = 8000 bit` means the same as `8000 bool`. You write what happens to *one*, and the compiler does 32 at once. It gives every whole number in a loop a kind: the same for all 32, one more for each of the 32, or something else. If there is nothing
of the last kind, `and` becomes one instruction for 32 bits, `when` becomes a mask, and counting becomes "how many bits are on". If there is, the 32 go one after the other: that is always right, and `./plexi check` says which line it is and why.

- Three files went from 727 lines to 582, with the same answers to the last bit.
- A dice wrote 2,000 programs with everything mixed up. Each ran with `bit` and with `bool`, and there was no difference.
- On the GPU the gates take 0.25 ms for a layer, and 0.23 packed by hand. The big sum of -1, 0 and 1 is as quick as by hand.
- *What was not fast at first:* the place of an int was worked out as `(row * 800 + j) / 32`. The C compiler could not see that these ints are next to each other. As `row * 25 + j` it can.
- *What is still slower than by hand:* counting for 32 columns at once, and turning bytes into bits. The table above is from before, packed by hand. With `bit` the last two rows are 29 and 87 ms on one core, 2.5 and 8 on all, and 0.9 and 1.2 on the GPU.
- *Before us:* bit slicing is old, from Biham's DES in 1997, and ispc gives every number a kind like this (uniform and varying) for the lanes of a processor. Here the lanes are bits, and nobody writes the kinds down.

## Learning quicker, because of what the language knows
*30 December 2026, one Mac (M4 Max), `examples/five`, floats of 32 bits, while learning.* Ben asked if the language can give new ways to learn and to answer quicker. Not a new kind of network: the same one, but quicker, because the compiler knows
things that a library does not. Plexi has no pointers, the size of all memory is known, the rows of an `each` do not look at each other, and the compiler writes the way back itself (24l). So here are seven ideas, and one of them is tried.

1. **Sums in eight lanes, in an order that the language says.** A sum of floats has to go one after the other now, or the answer is different on another computer. If Plexi says *what* the order is, eight lanes and then the lanes together, it is the same
   everywhere and still quick. PyTorch can be quick or the same on the GPU and the cores, not both. Tried, see below. (21k)
2. **Learning with whole numbers forwards.** The weights that the cells see (`used`) are already a second copy. As `bits 8/1` the sums are whole numbers, because the compiler can prove that they fit (25b), and answering is 20 times quicker on a core.
   Others do this to make a small network later, and then learning gets slower. Here it would get quicker. Test: `five` learns with it, and knows about as many digits.
3. **Eight rows of an `each` at once.** Rows do not look at each other, the language says so, so the compiler may do eight of them in one vector. Every row still adds in its own order, so this changes no bit at all. It helps where idea 1 does not: the slope
   of a weight is a sum through memory with big steps. (21n)
4. **The step of a weight right after its slope.** `better` is the same for every weight and looks at no other. The compiler writes the slope (24l), so it can do the step in the same loop, and `matters` is never written to memory and read again. (21p)
5. **No work where the slope is surely 0.** A cell that bends like `when x < 0 { x = 0 }` has a slope of 0 there, and the compiler knows that from the source. Then the whole row of blame behind that cell is 0, and about half of the cells are like that.
   Test: `five`, the time of `blame()`.
6. **The compiler picks the bits for answering.** It knows what a pixel can be (a byte / 255), and after learning it knows how big the weights are. So it could pick `bits 8/1` itself, check that the answers are the same on the 10,000, and keep floats if not.
7. **The same weights everywhere, as a test.** With 1 and 2 learning gives the same bits on one core, all cores and the GPU (WebAssembly not tried). So a step on the GPU can be checked on a core, and a mistake in a GPU is found by comparing, not by guessing.

**Idea 1, tried by hand.** In `examples/five/net.plexi` the six big sums were written with eight totals (four for the sum over the 100 digits of a step), that are added at the end as (0+1)+(2+3) and so on. That is what the compiler would write.

| ms for a step of 100 digits | answer, one core | blame, one core | a round of 60,000, one core | all cores | GPU |
|---|---|---|---|---|---|
| one after the other | 13.8 | 14.6 | 15.6 s | 1.7 s | 1.7 s |
| eight lanes, by hand | 6.2 | 8.9 | 9.3 s | 1.2 s | 1.0 s |

| after learning | right of 10,000 |
|---|---|
| 1 round, one after the other | 9683, the same on one core, all cores and the GPU |
| 1 round, eight lanes | 9675, the same on one core, all cores and the GPU |
| 10 rounds, one after the other (22 s on all cores) | 9829 |
| 10 rounds, eight lanes (12 s) | 9841 |

- So a step is 1.6 times quicker on one core, and it learns as well. The answers are other ones, because the order is another one, but again the same everywhere.
- *By hand is not the end.* In C (`bench/lanes.c`) the first sum takes 8.7 ms in order, 4.5 with eight lanes, and 1.35 with eight lanes as NEON vectors. The last two give the same bits. So the compiler can get 6 times as quick as now, where Plexi by hand
  got 2: every index still has a check of its own for overflow, and the C compiler does not see that the eight are next to each other.
- *What it costs:* a sum of fewer than eight numbers, or a total that is used inside the loop, stays one after the other. Nothing is fused (x * y + z rounds twice), on all machines, as before.
- *Before us:* ReproBLAS and Intel's CNR mode give the same sums with a fixed order too, as a library or a setting. That a *language* says the order of its sums, so that nobody can get it wrong, we did not find. We did not look for a paper yet.
- *The computer was not quiet,* so the times are rough. One run each.
## Data to learn from, without a loader
*31 December 2026, one Mac (M4 Max), `packages/data` and `examples/digits`.* Ben asked for what PyTorch has for data, "but done well". PyTorch has a `Dataset` (an object that gives row i), a `DataLoader` (batches, a new order each
round, workers that read ahead, `collate` to glue rows together, `pin_memory` for the GPU), transforms that move and turn pictures, `random_split`, and torchvision and Hugging Face to bring known sets. Most of that is there because
a row is an object somewhere in memory, and Python is too slow to make them one after the other while the GPU waits.

In Plexi a set is memory with a known size, and a row is a number. So most of it is not needed, and the rest is a function:

| PyTorch | Plexi |
|---|---|
| `Dataset`, `collate` | memory of your own. `data.look` reads what is in front of the file, and `load ... after data.after` puts the rest in memory as it is: 55 MB of digits in 5 to 11 ms |
| `shuffle=True`, a list of all rows mixed | `data.batch_row(part, step, size, i)`: a mixed order that is a function (Feistel). Nothing is kept, and the GPU asks it too, with the same rows as the cores |
| `random_split`, `manual_seed` | `data.share(rows, from, many, key)`: parts that never share a row, the same on every run, without a seed somewhere else |
| workers, `pin_memory`, reading ahead | not needed while it fits in memory: a batch is rows of an `each`, and they are read where they are |
| transforms that make a moved copy | `data.moved` while the first layer reads, so there is no copy |

- What it costs, against `examples/five`, that mixes with one multiplication: 6.4 ms for a round of 55,000 rows, 1 for five. Moving the pictures is 24 ms more for a round. A round of learning is 2,000 ms, so both are about 1 percent.
- Learning with moved pictures (up to 1 dot) or without: 9,443 and 9,429 of 10,000, after three rounds. That is about the same, as expected for so little moving.
- The source of `examples/digits` that reads data is 11 lines, with the check that it is really 28 by 28 by 784. In `examples/five` it is 23, with the sizes written down by hand, and the same order every round only shifted.
- *Not yet:* PNG and JPEG, sets bigger than memory (then reading ahead does matter), tokens for text, idx files of other numbers than bytes. And two lines for every file, `look` and `load`, because a function cannot get a memory to fill.

## A shadow is light that is missing
*`examples/quake/glow.plexi`.* The walls of Quake have their light from a program that ran for minutes in 1996, so nobody who walks by has a shadow. We do not throw that light away, and we do not light the level again. For everybody who is close it
is known which three lamps shine on them most. A dot on a wall with somebody between itself and such a lamp loses the light of *that lamp*, worked out with the same formula as in 1996. Everything else stays as it was made.

- The rays ask the real triangles, so a dog has the shadow of a dog. First they ask if they come through a ball around it, so nearly all of them are done after one question.
- A lamp is not a point: every dot asks another place in it. That makes shadows soft, for nothing.
- 3 ms for a picture of 640 by 400 on the GPU of an M4 Max, and 1.5 without. On the cores it is the same picture, to the last bit, and 70 ms.
- *What is not right:* light that bounced around the corner is not known for each lamp, so a shadow never goes below 30 percent. That number is picked by eye.

**A ray that goes on is a mirror** (`examples/quake/photo.plexi`). Because every dot is a ray, things that are hard with triangles are one more question here.

- *Water:* one ray goes on below it, one goes back up, and the flatter you look, the more you see of the second. *Fog:* how far did it go? *Colored light* was in the files all the time, but a picture of 256 colors could not show it.
- *Light that bounces:* the lamps in the files bounced three times already, when the level was made. Shots and explosions did not. Now each of them sends 12 rays, and where one lands there is a small lamp with the color of that wall (Keller, 1997).
- *Bumps:* nobody made them for these pictures. But what is dark in a picture of a wall is deep, most of the time. The light in the file does not say where it came from, so for each wall the game finds the lamp that gives it most, once, at the beginning.
- *Rain* (key R): there is no list of drops. The world is full of thin walls that nobody sees, and rain runs down on them. A ray asks each one it goes through: is there a drop here, now? A map of 128 by 128 rays straight up says where the sky is,
  so it rains through a hole in a roof, and only there. Puddles use the same mirror as water.
- All of it together: 5 to 6.5 ms for a picture of 640 by 400 on the GPU of an M4 Max, 28 to 46 on the cores. It is the same picture, to the last bit. The old look takes 1.1 and 14.
- *A lesson:* the first version of the bumps did nothing at all, because the lamps were still off when the game looked for them. The pictures looked great, and we believed them. A test that took the bumps away and asked "is it another picture?" said no.

## One little line for "how fast"

`place'` in an `each` with a time is how fast place changes, and Plexi takes the steps. `cost'(damper)` is how fast an answer changes, and Plexi writes the function for it. It is the same sign in a book, and the same idea: you say what is so,
and somebody else does the sums.

- Both are words in, words out, before the compiler really begins. Nothing behind it knows about them, so cores, GPU, browser and both compilers had it at once.
- Forward: every variable gets a partner that says how fast it changes, one line before the line itself. A `when` or a `count` does not need a rule. It is the slope of what happens.
- Our compiler in Plexi has no functions that call themselves. So "the slope of a * b" is a pile of notes: take the top one, write it down, or put smaller notes in its place. It is as long as the one in Python, and does the same.
- *Before us:* Wengert wrote down how in 1964. Slang has it in the compiler, Swift has tried it, and in Julia the package Zygote can write `f'(x)` just like this. So the sign is not new. That it is only words in, words out, and that the same sign takes the steps in time, we have not seen elsewhere.
- Backwards: `to_first.matters = d mistake / d to_first.is after think()`. The same rules turned around, as words in, words out: think() once more with a new name for every value (`total_v3`),
  a blame next to everything, then every line from the last to the first. Where a forward slope asks once for each weight, this asks once for the mistake. `examples/learn` lost
  its 75 lines of blame written by hand, and learns the same, as fast.
- The way back of an `each` as an `each`. Every row sends blame to what it read, and two rows can read the same weight, so blames writes it row by row. Turned around it is
  "every weight adds up what came to it" (pulls.py, and selfhost/pulls.plexi with the same words). The place of a weight, like `w = rest(i, cells) * 15 + j`, has digits as a number has:
  the weight knows them back (`w / 15`, `rest(w, 15)`), and counts through what is not in it (`i / cells`). Only one way may give w: every digit is worth more than all smaller
  ones together can make, and the compiler checks that before anything runs. A weight adds in the old order, the rows from first to last, so not one bit changes.

| ms, M4 Max, the Mac busy | row by row | turned around |
|---|---|---|
| `examples/learn`, a step, all cores | 1.7 | 1.1 |
| the same, one core | 2.5 | 4.0 |
| its way back alone, all cores | 1.55 | 1.0 |
| the same, one core | 2.2 | 3.7 |
| the same, `on gpu` | 1.57 | 1.55 |
| `examples/gates`, a step, all cores / one core | 0.0006 / 0.00045 | 0.0013 / 0.0008 |

- On one core it is slower: every weight adds up its own rows one after the other, and the 8 rows at once of the C writer read 8 neighbouring numbers one by one, not as one vector.
  `examples/tictactoe` hardly changes (13.8 s, 14.1), because its time is in playing. The GPU is not quicker yet at this size.

## Same answer everywhere
Files that run together see each other as at the start of the step, and messages arrive in a fixed order. So the number of
cores never shows. The same source gives the same game on this Mac and in WebAssembly, to the last bit.
*Before us:* games have worked with an old and a new state for long, and Bloom and synchronous languages like Esterel did it
for programs.
*Not tested:* other processors, and a real phone or car.

## A double is two ints in the middle
Our language in the middle has only registers of 32 bits. A `double` is not a new kind of register there: it is a layout of two ints, `low` and `high`, like a vec3 is
three floats. So memory, copying, functions and both compilers already knew what to do with it, and only the steps that compute need to know: `addd`, `ltd`,
`decimal`. The compiler in Plexi has no doubles itself, so it cannot work out the bits of `0.1`. It writes `decimal 0 1 1`, which means 1 / 10, and the machine does that
division. That is exact as long as the digits are below 2 ** 53, so both compilers allow only those: then every machine gets the same bits.
*Before us:* soft floats, and the i64 pairs of early WebAssembly and of JavaScript engines for 32-bit machines.

## What a program can reach is in its source
There is no way out but `load`, `save` and `outside`, so `python/package.py look` can say "this can not reach anything".
*Before us:* Haskell, Koka, Austral, and capabilities in seL4 and WASI.
*Where this goes:* a system where a game says what it needs before it starts, and gets nothing else.

## What a game needs from a system
To run in a browser it needs six things: the time, reading a file, keeping a file, saying what went wrong, stopping, and
drawing a box. Sound, letters and touch come from a package. That list is where our own system begins.
