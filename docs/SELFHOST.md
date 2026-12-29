# Tiny in tiny

**29 December 2026: it works, for a small part of tiny.** The compiler in `selfhost/` is written in tiny and compiles itself. What comes out is the same, byte for byte.

```
sh selfhost/build.sh                 needs only a C compiler. No Python
sh selfhost/build.sh a.tiny a        compiles a program
./tiny selfhost                  the same on the slow machine, vm.py
sh selfhost/from_wasm.sh             the full circle: WebAssembly runs the slow machine, that runs the compiler, that makes a real program
```

## The full circle

Since 29 December the slow machine is written in tiny too (`selfhost/run.tiny`), and so is a program that writes WebAssembly (`selfhost/to_wasm.tiny`). So this works:

    node or a browser or jsc
      runs   seed/run.wasm        the slow machine
        runs   seed/tiny.middle     the compiler
          reads  its own source, and makes itself again
        runs   seed/to_c.middle     the C writer
          makes  C, and a C compiler makes a real program of that
    the real program compiles the source once more: the same, byte for byte

It takes about a second on this Mac. Nothing in it was made for one kind of processor, except by the C compiler in the last step. What a new machine needs is something that runs WebAssembly with three
functions from outside (`selfhost/host.js`: read a file, write a file, say what is wrong) and a C compiler. It was only tried on this one Mac so far.

**Why our own language in the middle, and not WebAssembly for everything?** WebAssembly only knows addresses. It does not know that a number is `map.far` of row 7, that all rows of an `each` may happen
at once, or how memory is packed. Those are the three things you want to look at and change when you tune. So: tune in our language in the middle, travel as WebAssembly.

**What the slow machine in tiny tells.** It writes `run.report`: for each line how many steps, reads and writes, and how many of those came from the big cache or from memory. When the compiler compiles itself that
is 25,925,856 steps, 6,284 times the big cache and 3,700 times memory, and `host/vm.c` counts exactly the same. It has one core, no GPU and no clock, so for time you still need `python/vm.py`.

## How the chain goes

    compile.tiny  --Python-->  A  --A compiles compile.tiny-->  B  --B compiles compile.tiny-->  C          B and C are the same

| Part | What it does | Lines of tiny |
|---|---|---|
| `examples/lexer.tiny` | letters to words. It was there already, and did not have to change | 242 |
| `selfhost/compile.tiny` | words to our language in the middle | about 2,100 |
| `selfhost/middle.tiny` | reads our language in the middle. It goes in front of the next three | about 260 |
| `selfhost/to_c.tiny` | our language in the middle to C | about 600 |
| `selfhost/to_wasm.tiny` | our language in the middle to WebAssembly, the bytes themselves | about 1,430 |
| `selfhost/run.tiny` | the slow machine | about 1,040 |
| `selfhost/runtime.h` | the only C that a person wrote: one small function for each step | 164 |
| `selfhost/host.js` | the outside world for WebAssembly | 52 |
| `selfhost/seed/` | what tiny made of itself: as C, as WebAssembly and in the middle. A new computer begins with this | |

## Is it any good?

- **150 random programs** do exactly the same as when Python compiles them. 25 of them also as C, as WebAssembly, and in the slow machine in tiny. The contests keep their contracts. It says no to 26 wrong programs, all but one at the same line as Python.
- Its own source was damaged in 60 ways, and it always came to an end, with an answer or with a no.
- The C it makes is as fast as the C from Python: sorting a million numbers takes 2.56 ms and 2.54 ms, the way to the beer 0.96 and 1.13.
- It compiles its own 2,350 lines to C in about 8 ms. The Python compiler needs 120. That is not quite fair, because it checks less.

- As WebAssembly, in the jsc of this Mac, sorting a million numbers takes 5.0 ms and 3.8 as C, and the way to the beer 3.0 and 1.3. What clang makes for the same machine needs 2.3 for that last one.
  It was four times slower at first. Two things did that: a question before each read was a call of a function, and so was every division. Dividing by 8 is a shift now, that rounds down just like tiny.

## What it cannot do yet

It knows `constant`, `layout`, `table`, `memory`, `def`, `when`, `choose`, `repeat`, `count`, `in order`, `each`, `find`, `remove`, `sum`, a field of all rows at once, messages and news, `together`, `outside`, `vec4`, `mat4`, `expects` and `promises`, `add`, `clear`, `load`, `save`, `stop`, bits (`has`, `with`, `without`), and int, float, bool, byte and text, `vec3`, layouts in layouts, and more than one file. The files go in as one text, main first, with a line like `file orcs` before each other one.

Since 29 December there is a rule: something new in the language is only done when both compilers know it.

It does not know: stories, `says`, promises of a whole file, `inbox for`, `m.i` with a number that is only known later, `nearest to`, `touching`, `near by`, `named by`, two functions with one name, and
the GPU. It says so, with the line. **The first real game that it can compile is `examples/cellar`**: `./tiny selfhost play examples/cellar`. In 5,000 frames that game is the same as the one that Python makes, to the last bit. The other games still need Python. It also does not run `each` on many cores.

It checks less. It finds wrong types, wrong names, functions that call themselves, and who may change memory. There may be programs that Python refuses and this one takes. Its messages are shorter.

## No recursion, and that was fine

Compilers usually walk a tree with functions that call themselves, and tiny does not allow that. The plan was to keep the tree as a flat group. It turned out that no tree is needed: the compiler reads the words
three times from front to back, and what is not finished waits in a row of memory. There are three of those rows: values, signs that wait for their right side, and blocks that wait for their `}`.

What was missing in the language was one thing: `add "return " to out`, all letters of a text behind each other in a room for bytes. Now it is there for everybody.
What was annoying: a field and a variable cannot have the same name in a path, so `values.a.form` did not work with a field called `a`. And text cannot hold a quote, so that is `add quote to out`.

WebAssembly has no "go to line 7", only blocks and loops that fit in each other. Because tiny has no `goto` either, everything the compiler makes can be put in blocks again, with one simple rule: if two overlap,
the one that begins last begins earlier.

## Next

1. More of the language, for the next game: `inbox for`, `named by`, `near by`, stories. After each one: does it still make itself? And `outside` in WebAssembly, because now only the C knows it.
2. When it can compile `meadow`, the smallest game with all ideas, compare every bit like `python/tests/test_vm.py` does.
3. The rest of the checks, with the same words as Python. `python/tests/test_language.py` has them all.
4. Only then can Python go.
