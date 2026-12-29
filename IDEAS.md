# Ideas that could matter outside of tiny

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
*Proof so far:* `examples/galaxy`, `examples/learn` and 12 random programs, on one Mac. *Not solved:* every `each` is a trip of its own. A step of `learn` makes
twelve, so a small network is faster on the cores. Those should go together in one trip.

## MLIR, and the part for networks (NPU)
We tried both on 28 December 2026, outside of the compiler.
- *MLIR* works here: one loop by hand went from its `gpu` words to SPIR-V, and with SPIRV-Cross to Metal. What came out is nearly what `emit_gpu.py` writes itself,
  but without the line that forbids fusing sums. So for a Mac it is two big tools more for the same result. For graphics cards of NVIDIA and AMD it would save much.
- *The NPU* can only be reached through Core ML, and only with a whole network, not a loop. Eight layers of 512 wide, 256 at once, through Core ML: cores 0.55 ms,
  GPU 0.92, NPU 0.24. For 1024 wide and 1024 at once: 3.8, 2.3 and 2.0. The small network of `learn` stayed on the cores, also when we asked for the NPU.
- It counts with 16 bits, and answers were up to 0.001 off. So it can never be a word in `memory`, because those do not change the answer. It has to be said in the
  code, where everyone can see that this answer is *about* right.

## Same answer everywhere
Files that run together see each other as at the start of the step, and messages arrive in a fixed order. So the number of
cores never shows. The same source gives the same game on this Mac and in WebAssembly, to the last bit.
*Before us:* games have worked with an old and a new state for long, and Bloom and synchronous languages like Esterel did it
for programs.
*Not tested:* other processors, and a real phone or car.

## What a program can reach is in its source
There is no way out but `load`, `save` and `outside`, so `package.py look` can say "this can not reach anything".
*Before us:* Haskell, Koka, Austral, and capabilities in seL4 and WASI.
*Where this goes:* a system where a game says what it needs before it starts, and gets nothing else.

## What a game needs from a system
To run in a browser it needs six things: the time, reading a file, keeping a file, saying what went wrong, stopping, and
drawing a box. Sound, letters and touch come from a package. That list is where our own system begins.
