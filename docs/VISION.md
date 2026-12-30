# All ideas of Plexi on one page

*29 December 2026. "Works" means it runs and there is a test for it. "Tried" means we did it once and it is not part of Plexi. "Idea" means nobody has built it here.*

## The one sentence

**You say what has to be true. Where it lives, how it is done, and who does it can be changed by anybody, and by programs, because none of that can change the answer.**

Everything below follows from that. The order is: what you write, what may be changed under it, who does the changing, and who watches.

## 1. What you write

| Idea | State | How we know | Who was there before |
|---|---|---|---|
| Only the owner changes memory. Everybody else sees it as it was, or sends a message | works | proof by hand in PROOFS.md, race detector, 6 games in 20 orders | Smalltalk, Erlang, Lustre |
| All at once is normal: `each`. One after the other is what you have to ask for: `in order` | works | same bits on one core, 16 cores and the GPU | shaders, ISPC, Futhark, APL |
| Files are independent and run at the same time | works | same bits with and without threads | actors, Bloom |
| Two things meet in a third file: `when wolves meet sheep` | works | `examples/meadow` | CLOS, Jai talks, collision rules in engines |
| What waits is data: a story is an item in a group, so it can be counted and saved | works | `examples/jam` | Lua, Temporal |
| No heap, no pointers, no recursion. All memory you name is known before the start | works | `./plexi layout` prints the total | Fortran 77, MISRA C, Zig in part |
| How long memory lives has a name: `memory level`, `memory step` | works | tests | arenas in C, Jai's temporary storage |
| Small enough to read all of it. A game can also be read, and played, as text | works | `python/read.py`, TUTORIAL.md | Smalltalk, text adventures |

## 2. What can change without changing the answer

| Idea | State | How we know | Who was there before |
|---|---|---|---|
| How memory is packed: `packed by field` or `item` | works | 0.94 to 1.03 times hand-written C, one case 1.2 | Jai, Odin, databases |
| How things are found: `near by`, `named by`, `touching by` | works | the slow way stays in, and says the same | database indexes |
| Cores or GPU: `on gpu`. A running game tries both and keeps the fastest | works, only on a Mac | same bits. A small language model learns 11 times faster than on all cores | Halide, Taichi, Legion. We did not find one that races them while it runs, but we did not look hard |
| What comes behind each other goes to the GPU in one trip, and if one goes wrong the cores go on from there | works | `python/tests/test_gpu.py` | graphs in Metal, CUDA and TensorFlow |
| The NPU | tried | twice as fast as the cores on a middle network, but about 0.001 off. So this one *does* change the answer, and has to be said in the code | Core ML |
| More than one computer | idea | the "ranges" way of `python/contest.py` is already how Hadoop would divide it, only between cores | MapReduce |

## 3. Who changes it

| Idea | State | How we know | Who was there before |
|---|---|---|---|
| A contract with many ways: one simple and surely right, others clever | works | `packages/crowd`, five ways, 400 trials | Eiffel, PetaBricks |
| Programs that write themselves compete under a contract | works for three contracts | `python/contest.py`: see below | genetic programming, PetaBricks, AlphaDev, AlphaEvolve |
| More than one winner: fastest, least memory, least work, one core | works | `python/contest.py sort` | multi-objective search, for example NSGA-II |
| A team: ways are chosen for how they do together, not alone | works for three jobs | contest/TEAM.md: as fast as the three fastest, with 3 cores instead of 18 and an eighth of the memory | co-scheduling in big computers. We did not look far |
| A person or an AI puts in a way of their own, and nobody has to trust it | works | `contest/ways/sort/one_read.plexi` is written by an AI, and is judged like all others | AlphaEvolve |
| Evolution of a whole game: packing, ways, cores | works | `python/evolve.py`, 45 ms became 1.1 ms in fireflies | autotuners |
| An AI that sits with a problem for a night, by itself | half | `python/improve.py` gives the brief, judges, and keeps a diary. Claude did three rounds by hand with this report: 2.3 times as fast for the way between walls, 1.2 and 1.08 for sorting. No model is connected, because then things go online | AlphaEvolve |
| The team as one program: three files, each with its own way, chosen by `python/evolve.py` | idea | now they are three programs | |
| Different ways for different sizes, chosen when it runs | idea | the table in contest/RESULTS.md shows that it would pay | PetaBricks, every good `sort` |

## 4. Who watches

| Idea | State | How we know | Who was there before |
|---|---|---|---|
| Promises are checked, and then proven | works in part | village 10 of 10, meadow 7 of 7. It gives up on sums over a group | Dafny, SPARK |
| Change the program while it runs | works | `python/play.py` | Smalltalk, Lisp, Erlang |
| See each line as Plexi, C and assembly, and where time and cache go | works, for the cores | `python/machine.py`, `python/report.py` | Compiler Explorer, Instruments |
| Teach how a computer works by guessing and measuring | works, no student has tried it | `python/lessons.py` | |
| An AI reads what happens as a story, and as numbers | half | `python/read.py` and `python/report.py` print text. `python/vm.py --json` gives fetches, guesses and time by line, and it can stop anywhere. Nothing puts all three together | |
| A machine of our own, that runs a program slowly and shows every fetch, cache miss, wrong guess and trip | works | `python/vm.py`: same bits as the C for ten games. Its clock is a guess, see the reference | Valgrind, gem5, llvm-mca |
| It says *why*, and somebody makes a better way from that | works, once | the flood waited for wrong guesses, not for memory. `no_guess.plexi` takes 1.2 ms instead of 2.7. An AI read the report and wrote it | VTune for people |

## 5. Meaningful things made with it

- **A compiler for most of Plexi, written in Plexi** (`selfhost/`). It compiles itself, and gives the same again. From a seed of C that it made itself, it needs only a C compiler, and no Python.
  Without recursion and without a tree. It also compiles whole games, `examples/cellar` and `examples/quake`, and those play the same as the ones that Python makes, to the last bit. See SELFHOST.md.
- **A tape of everything that comes in**, made by the compiler and not by the game. It plays any game again to the last bit, and says from which frame and in which memory a changed program is different. See the reference.
- **A game for two computers that only sends buttons**, because the same question has the same answer everywhere.
- **The full circle.** The slow machine and a WebAssembly writer are in Plexi too. WebAssembly runs the slow machine, that runs the compiler, that makes a real program, that makes the same again.
- **A language model** (`examples/writer`): 3 layers, 524,288 weights. How it answers, how it learns and how it writes are all in Plexi, in one file with not one word about cores or the GPU except in
  memory. It read the programs of this project for about a minute, and writes lines that look like Plexi. They mean nothing. A real one is thousands to millions of times bigger.
- **A contest** (`python/contest.py`): the contract says "in order, and still the same list", and nothing else. The results are in contest/RESULTS.md.
- Eleven games and demos, one of them in real 3D.

## What should be in the middle? WebAssembly, the JVM, LLVM, MLIR, or our own?

There already is something of our own in the middle: what `checker.py` hands over, the *meaning* (`python/compiler/meaning.py`). C, WebAssembly and Metal are all made from it. That should stay the middle, because
of what the others have thrown away when you get to them:

| | "all at once" | how memory is packed | a promise | GPU | runs nearly everywhere |
|---|---|---|---|---|---|
| our meaning | yes | not decided yet | yes | yes | only through the others |
| MLIR | yes | can be | no | yes | no, and it is big |
| LLVM | no, only loops | decided | no | in parts | yes |
| WebAssembly | no, only loops | decided | no | not itself, through WebGPU | yes |
| JVM | no | decided by the JVM | no | no | yes |

If memory is decided and the loop is a loop, nobody can try the GPU or another packing any more. So: **our own in the middle, and the others as places to go.** WebAssembly is right for "runs anywhere,
and can do nothing it did not ask for". C is right for "as fast as possible, today". MLIR is worth it on the day we want NVIDIA, AMD or a TPU.

Since 29 December it can be written down as text, and read back (`python/compiler/middle.py`). It is flat, one small step on each line, but it keeps the two things the others lose: memory has a name, a row and a field
instead of an address, so another packing needs no compiler, and `each ... done` still says "all at once". `python/vm.py` runs that text and shows everything. C and Metal are still made from the meaning, not from
the text. For the part of Plexi that compiles itself, C is made from the text, and that C is as fast.

**What nobody can control, us neither:** no Mac lets a program decide what is in the cache. You can only lay out memory and choose the order, and then measure. The NPU is closed: Apple decides what runs on it.

## Is it a breakthrough?

No single line of these tables is new. What may be new is that they need each other:

- Because only the owner changes memory, everything can go at once.
- Because everything can go at once, the GPU gives the same bits.
- Because it is the same bits, a program can try any way and see right away if it is wrong.
- Because wrong is always caught, it does not matter who wrote it. So genes and an AI can be let loose on it.

That chain is what we would show to somebody. It would be broken by one honest example where the first line makes an ordinary program impossible or ugly. We have only made games, a sorter and two networks, and only
one person and an AI have used it. So that is not known.

## What hurts now

1. ~~Constants are the same for all files.~~ Repaired on 29 December: a constant belongs to its file, and `level.size` says which one is meant.
2. `each` cannot write somewhere else, only in itself. Since 29 December it can `spill` whole numbers into other memory, on the cores. Sorting on the GPU needs exactly that, and more, and so the GPU was 17 times slower than the best way on the cores.
3. No layout with a size of its own. The three layers of the language model are one long list, and the places in it are worked out by hand.
4. A program for another computer than a Mac has no GPU.
