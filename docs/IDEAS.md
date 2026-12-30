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
- *What it says about the language:* `gates.plexi` and `voting.plexi` pack bits by hand, and count them by hand. That is what a language should do. See 25 in the plan.

## Same answer everywhere
Files that run together see each other as at the start of the step, and messages arrive in a fixed order. So the number of
cores never shows. The same source gives the same game on this Mac and in WebAssembly, to the last bit.
*Before us:* games have worked with an old and a new state for long, and Bloom and synchronous languages like Esterel did it
for programs.
*Not tested:* other processors, and a real phone or car.

## What a program can reach is in its source
There is no way out but `load`, `save` and `outside`, so `python/package.py look` can say "this can not reach anything".
*Before us:* Haskell, Koka, Austral, and capabilities in seL4 and WASI.
*Where this goes:* a system where a game says what it needs before it starts, and gets nothing else.

## What a game needs from a system
To run in a browser it needs six things: the time, reading a file, keeping a file, saying what went wrong, stopping, and
drawing a box. Sound, letters and touch come from a package. That list is where our own system begins.
