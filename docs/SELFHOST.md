# Plexi in Plexi

**30 December 2026: it knows the language.** The compiler in `selfhost/` is written in Plexi and compiles itself. What comes out is the same, byte for byte. It also compiles every game in `examples/`, every program of the tutorial and the lessons, and `packages/stats`, and they do the same as when Python compiles them.

```
sh selfhost/build.sh                 needs only a C compiler. No Python
sh selfhost/build.sh a.plexi a        compiles a program
sh selfhost/build.sh examples/lab lab    a folder, with the packages it uses and their C. More pairs: more programs with one compiler
./plexi selfhost                  the same on the slow machine, vm.py
sh selfhost/from_wasm.sh             the full circle: WebAssembly runs the slow machine, that runs the compiler, that makes a real program
```

## The full circle

Since 29 December the slow machine is written in Plexi too (`selfhost/run.plexi`), and so is a program that writes WebAssembly (`selfhost/to_wasm.plexi`). So this works:

    node or a browser or jsc
      runs   seed/run.wasm        the slow machine
        runs   seed/plexi.middle     the compiler
          reads  its own source, and makes itself again
        runs   seed/to_c.middle     the C writer
          makes  C, and a C compiler makes a real program of that
    the real program compiles the source once more: the same, byte for byte

It takes about a second on this Mac. Nothing in it was made for one kind of processor, except by the C compiler in the last step. What a new machine needs is something that runs WebAssembly with three
functions from outside (`selfhost/host.js`: read a file, write a file, say what is wrong) and a C compiler. It was only tried on this one Mac so far.

**Why our own language in the middle, and not WebAssembly for everything?** WebAssembly only knows addresses. It does not know that a number is `map.far` of row 7, that all rows of an `each` may happen
at once, or how memory is packed. Those are the three things you want to look at and change when you tune. So: tune in our language in the middle, travel as WebAssembly.

**What the slow machine in Plexi tells.** It writes `run.report`: for each line how many steps, reads and writes, and how many of those came from the big cache or from memory. When the compiler compiled itself on 28 December, that
was 25,925,856 steps, 6,284 times the big cache and 3,700 times memory, and `host/vm.c` counted exactly the same. It has grown since then: 83 million steps now. It has one core, no GPU and no clock, so for time you still need `python/vm.py`.

## How the chain goes

    compile.plexi  --Python-->  A  --A compiles compile.plexi-->  B  --B compiles compile.plexi-->  C          B and C are the same

| Part | What it does | Lines of Plexi |
|---|---|---|
| `examples/lexer.plexi` | letters to words. It was there already, and did not have to change | 242 |
| `selfhost/in_files.plexi` | file layouts to ordinary words, before the next one sees them | about 870 |
| `selfhost/touching.plexi` | who touches whom: it writes the search in Plexi, for each memory that asks | about 410 |
| `selfhost/blames.plexi` | the backward pass of a network, `x.matters = d mistake / d x.is after think()`: it writes `blame_of_1()`. No function of ours calls itself, so what is inside something is a pile | about 2,630 |
| `selfhost/clock.plexi` | the steps, the turns and `ticks` that every game needs | about 170 |
| `selfhost/compile.plexi` | words to our language in the middle | about 6,190 |
| `selfhost/stories.plexi` | functions that take time: a row for each that runs, and a function that moves it on | about 700 |
| `selfhost/checks.plexi` | what is wrong and can only be seen when all was read | about 520 |
| `selfhost/keep.plexi` | saving and loading what is not bytes, and everything | about 400 |
| `selfhost/middle.plexi` | reads our language in the middle. It goes in front of the next three | about 300 |
| `selfhost/to_c.plexi` | our language in the middle to C, with eight rows of an `each` side by side when it can (`lane_` and `find_lanes`) | about 1,910 |
| `selfhost/kernels.plexi` | which `each` can go to a graphics card, for the two that need to know | about 320 |
| `selfhost/to_spirv.plexi` | our language in the middle to SPIR-V, the words that a graphics card gets from Vulkan | about 1,540 |
| `selfhost/to_wasm.plexi` | our language in the middle to WebAssembly, the bytes themselves | about 1,580 |
| `selfhost/run.plexi` | the slow machine | about 1,080 |
| `selfhost/runtime.h` | the only C that a person wrote: one small function for each step | 304 |
| `selfhost/big.h` | big memories, that the system gives when the program starts. The rest of it is `python/compiler/big.c`, the same C for both compilers | 29 |
| `selfhost/window.h` | for the two games without a package for their window: how `controls` and `boxes` get in and out | 50 |
| `selfhost/outside.c` | what `host/outside.h` promises the C of a package, for a program that is not a game | 6 |
| `selfhost/host.js` | the outside world for WebAssembly | 59 |
| `selfhost/seed/` | what Plexi made of itself: as C, as WebAssembly and in the middle. A new computer begins with this | |

## Is it any good?

- `./plexi test both` gives every program of the language tests, the tutorial and the lessons to both compilers: 274 that are right and 272 that are wrong. The 274 do the same with both, number for number. The slow machine of Python cannot save or load
  what is not bytes, so the programs that do that are only compiled there. Saving has a test of its own, and makes the same files. Of the 272 wrong ones it refuses 271. The words are often shorter and the line can be another one.
- **150 random programs** do exactly the same too. 25 of them also as C, as WebAssembly, and in the slow machine in Plexi. The contests keep their contracts.
- Eleven games were played side by side with both compilers for a few to a few dozen steps, and all memory was compared: the same. `examples/quake` and `examples/cellar` are the same after 200 and 5,000 frames. `examples/writer` compiles, but was too slow to compare.
- Its own source was damaged in 60 ways, and it always came to an end, with an answer or with a no.
- The C it makes is as fast as the C from Python, on one core: `one_read` sorts a million numbers in 2.44 ms with both, and the way to the beer takes 1.44 and 1.48. Measured on 29 December with `bench/own_compiler.py`.
- On 29 December it compiled its own 4,587 lines to C in about 12 ms, and the Python compiler needed about 220. That was not quite fair, because it checked less. It has about 9,500 lines now, and was not measured again.
- Since 30 December it uses all cores: each `each` is a function of its own that many can work on, and in `together` every file is. Who gets what is decided by `python/compiler/threads.c`, the same C for both compilers.
  All tests also run that way with a detector that looks for two threads at the same memory, and Quake gives the same picture and the same memory as on one core.

- **All examples** that are games can be built with it now, also `pong` and `crates`, and give the same numbers. The ten thousand crates were ten times slower than with the Python compiler: who touches whom was found one after the other.
  Now everybody looks around at the same moment and writes down the first twelve in its own row, and from then on nobody writes any more, so pushing can be shared too. A frame went from about 21 to 4.6 ms. With the Python compiler it is about 2.5.
- **`near by`** gets squares too now. 10,000 fireflies that each look for the nearest one of another color went from 3.1 to 0.27 ms, and with the Python compiler it is 0.22.
  All of this was measured roughly, while other programs were running. Six other games were about as fast with both, or a bit faster with this one.

- **Eight rows side by side** (31 December), like `in_lanes` of the Python compiler. When a row of an `each` works out a few numbers, adds up one count, and keeps what came out, the C writer
  makes two functions: one that does eight rows together, and the ordinary one for what is left over, and for eight rows that cannot (a `where` that says no, a place outside, dividing by 0).
  Then the ordinary one says what is wrong, at the same line. A place like `a + h * 5` only goes one way while `h` counts, so it is checked for the first and the last `h` before the count begins,
  and inside the count nothing is checked. `examples/writer` without its window (11 steps, all weights compared): the same bits as the Python compiler, and a step went from about 240 to 134 ms
  on all cores (Python: 112), and from 1,930 to 1,030 ms on one core (Python: 960). The Mac was not quiet. `./plexi test selfhost SelfHost.test_lanes`.
- **Eaches that do not wait for each other** (31 December, PLAN 21o), like `join_runs` of the Python compiler: `find_joins` in to_c.plexi knows from the middle what every
  `each` gets and puts, and in which row. Those right behind each other that do not need each other are written down with `each_row_later_`, and the cores wait once for all
  of them. Every `each` is two here (the new rows apart, then back in their own row), and those two always go in one pass. `examples/writer`: 226 waits a step became 90,
  and a step on all cores about 106 to 97 ms. `./plexi test selfhost SelfHost.test_joins`.
- The C writer now also reads what the Python compiler writes in the middle: `and` and `or` that work out both sides, names like `b_clear~2`, and `tell` and `broken` of a promise
  that is not kept. So the network of `examples/learn` with the way back by the compiler goes to C too. Saving does not yet: Python's middle says `outside` another way.
- As WebAssembly, in the jsc of this Mac, the same sorting takes 5.4 ms, and the way to the beer 4.1. So that is two to three times slower than C.
  It was four times slower at first. Two things did that: a question before each read was a call of a function, and so was every division. Dividing by 8 is a shift now, that rounds down just like Plexi.

- **Whole programs without Python** (31 December). `selfhost/build.sh FOLDER PROGRAM` finds the packages the way `python/compiler/__init__.py` does (the program's own
  `packages/` first), puts them in, and builds what `package.toml` says is their C (`[outside.NAME]`: `silent` when nobody looks, `mac` on a Mac, else `code` and `needs`).
  Our own compiler writes `program_outside.h` for that C: the layouts that go out whole and what each function looks like, as `outside_header` of Python does.
  A program with an `update` is a game and gets `host/game.c`, with our window (`host/sdl.c`) or the one of its package (`host/plain.c`); `PLEXI_SILENT=1` without window or sound.
  `examples/lab`, `odds`, `filters`, `raft`, `survey`, `motion`, `gates`, `curb`, `given`, `guesses`, `tictactoe` and `chip` (Core ML) say the same as with Python, and write the
  same files; `cellar` (raylib), `crates` and `pong` give the same checksum after 300 frames. All cores are there: an `each` that can be split goes to `python/compiler/threads.c` (lab: 5 cores busy).
  `./plexi test selfhost SelfHost.test_examples_alone`.

## What it cannot do yet

- Memory `on gpu` goes to the cores in a program of `build.sh`: the GPU is only there with SPIR-V and Vulkan (`build_game`), not Metal. So `examples/chip` is right but slower (9 ms against 1.6).
- `build.sh` is a shell script, and the package files it finds are read by `sed` and `awk`: a name with a space in it, or a `package.toml` with a list over more lines, it does not know.

- `named by` has a table only for memory of the same file, and only where memory may change: not inside `each`, not in a function that gives something back, and not for `remove`. There it still looks at everyone. `near by` has its squares only inside `each`, also for memory of the same file.
- `save everything` makes a file that both can read, but this one only loads a file of exactly the same program. Python also takes one where fields were added or are gone.
- No live editing, no tape and no reports: those are made of what Python writes.
- `in order ... nearest` inside `each`, and a wrong program where a file announces something outside its turn, which it does not notice.
- What is `outside` only works in C, and not in WebAssembly.

There is a rule: something new in the language is only done when both compilers know it.

## No recursion, and that was fine

Compilers usually walk a tree with functions that call themselves, and Plexi does not allow that. The plan was to keep the tree as a flat group. It turned out that no tree is needed: the compiler reads the words
three times from front to back, and what is not finished waits in a row of memory. There are three of those rows: values, signs that wait for their right side, and blocks that wait for their `}`.

What was missing in the language was one thing: `add "return " to out`, all letters of a text behind each other in a room for bytes. Now it is there for everybody.
What was annoying: a field and a variable cannot have the same name in a path, so `values.a.form` did not work with a field called `a`. And text cannot hold a quote, so that is `add quote to out`.

WebAssembly has no "go to line 7", only blocks and loops that fit in each other. Because Plexi has no `goto` either, everything the compiler makes can be put in blocks again, with one simple rule: if two overlap,
the one that begins last begins earlier.

## How stories and touching are made without anything new in the middle

Our language in the middle did not get one new word for all this. A story is a row in memory and a function that moves it on. It is cut in pieces that stand behind each other, each with a question in front: is it my turn? So no jump
goes into the middle of a loop, and WebAssembly can do it too. For `touching`, the compiler puts a small search behind the source, in Plexi. The clock of a game is Plexi text as well. So what is hard is written in the language itself, and
everything below it, C, WebAssembly and two slow machines, had it at once.

## Next

1. Many cores: `each` first, because the middle says already which rows can happen at once.
2. Use `named by` to find things.
3. The words of what is wrong, the same as in Python, with a ^^^ under it. Then the editor can use this one.
4. Only then can Python go.
