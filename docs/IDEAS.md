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
