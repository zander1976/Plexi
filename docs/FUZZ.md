# Fuzzing: the same bits every way

PLAN 82. `python/fuzz.py` makes random small programs that are right, runs each one every way Plexi can run it, and compares what
they saved, bit for bit. When two ways differ, it makes the program small on its own, and keeps it in `python/tests/fuzz_found/`.

## How to run it

```
./plexi fuzz 300                  300 programs from seed 1, 3 at a time (with nice)
./plexi fuzz 500 7 --helpers 2    500 from seed 7, 2 at a time
./plexi fuzz show 123             the program of seed 123, and what each way saved
./plexi fuzz file F.plexi         a program of your own, every way
./plexi test fuzz                 the quick test: 5 fixed seeds on 7 ways, and one difference made small
```

The first time it builds our compiler as programs of C in `build/fuzz` (the seed compiles today's source, as `selfhost/build.sh`
does), and again when a file of `selfhost/` is newer. After that one program takes about a second on each helper. Every story
goes to `build/fuzz/log_SEED.jsonl`. It stops with 1 when it found a difference or a program only one compiler takes.

## What it checks

| Way | What runs |
|---|---|
| py-vm | Python's compiler, its middle in the slow machine (python/vm.py) |
| py-c1 | Python's C, one core (`-DPLEXI_THREADS=0 -DPLEXI_GPU=0`) |
| py-cores | Python's C, all cores (`-DPLEXI_THREADS=1`) |
| py-metal | Python's C with memory `on gpu` on Metal; it must have gone to the GPU at least once |
| own-vm | our compiler (Plexi in Plexi), its middle in the slow machine |
| own-c1 | our C, one core, with `-fsanitize=address,undefined` |
| own-cores | our C, all cores |
| wasm | our WebAssembly, in node or the jsc of the Mac |
| run.plexi | the slow machine written in Plexi, as WebAssembly, running our middle: every 4th program, which has no doubles |
| own-vulkan | our SPIR-V through MoltenVK, only where `selfhost.vulkan()` finds it (not on this Mac yet) |

The programs: a layout with rows (`pt`: two floats and an int), four tables of 16, 100 or 1000 rows (often `on gpu`), and 0 to 2
functions `f(float x) -> float`. Then 3 to 10 statements: new variables and changes of them (int, float, double, bool), `when`,
`count`, `each` over a table or the rows (with `where`, reading other tables and other rows), `sum`, `d f(e) / d x`, and writes
to rows. Expressions: `+ - * /`, `maths.sin`, `exp`, `log`, `root`, `as_int`, `as_float`, `as_double`, `as_bits`, `rest`,
comparisons, `and`, `or`, `not`, numbers such as `6.674e-11` and `2147483647`. At the end every variable and all of memory is
written to `out` as raw bits, a double as two floats, and one line of text (`"${v, 6}"`). Each way must save the same bytes, or
stop the same way. Not a number is one pattern, and a float closer to 0 than 1.2e-38 is written as 0 (see below).

What is refused by both compilers is counted and put aside. What one compiler takes and the other does not (or breaks on) is a
finding, as in `test_both`.

Making it small: statements go (from the end), a block becomes what is inside it, functions go, an expression becomes a constant
or one of its parts of the same type, `on gpu` and `use maths` go, for as long as the same two ways still differ. At most 250 tries.

## What it found (1 January 2027)

About 1,660 programs ran (242 of an earlier grammar, 1,183, then 240 of which 60 also ran on run.plexi); 76 were refused by both.

- **No difference in bits between the two compilers, the cores, Metal, the VM and WebAssembly**, except a known one:
- *Known:* with memory `on gpu` numbers closer to 0 than 1.2e-38 are 0 everywhere but in WebAssembly (REFERENCE.md says so). Found
  as `fuzz_found/differs_2269.plexi`: the slope of `root(ps.825.a * maths.exp(x))` at -98 is 0 in the other ways, not in wasm.
  So `wf` writes such numbers as 0, and the fuzzer names the case "known" when only wasm and run.plexi differ in a program with `on gpu`.
- *Python's compiler breaks* on `"${as_float(d / as_double(1.0e30)), 2}"`: `ValueError: invalid literal for int() with base 10: '10e30'`
  in `exact_double` (checker.py). Ours takes it. `fuzz_found/python_breaks_on_1e30_in_text.plexi`.
- *Refusals that look wrong:* both compilers refuse `as_double(1.0e15)`, `1.0e20`, `1.0e30` and `1000000000000000.0` next to a double:
  "has more digits than a double can hold exactly: at most 15 or 16". They are doubles exactly, with one digit that matters.
  `fuzz_found/refused_1e15_next_to_a_double.plexi`. (The generator no longer writes 1.0e20 next to a double.)
- *The same everywhere, but wrong:* `"${y, 2}"` of `y = 2.5e25` writes `2305843010287435776.47` (about 2^61). `fuzz_found/text_of_a_big_float.plexi`.

Not yet: int64, vec3, `find`, `in order`, tables of two dimensions, texts, functions with more than one line, Vulkan, and the
games. Each is a few lines in `Maker`.
