# Tiny in tiny

**29 December 2026: it works, for a small part of tiny.** The compiler in `selfhost/` is written in tiny and compiles itself. What comes out is the same, byte for byte.

```
sh selfhost/build.sh                 needs only a C compiler. No Python
sh selfhost/build.sh a.tiny a        compiles a program
python3 selfhost.py                  the same on the slow machine, vm.py
```

## How the chain goes

    compile.tiny  --Python-->  A  --A compiles compile.tiny-->  B  --B compiles compile.tiny-->  C          B and C are the same

| Part | What it does | Lines of tiny |
|---|---|---|
| `examples/lexer.tiny` | letters to words. It was there already, and did not have to change | 242 |
| `selfhost/compile.tiny` | words to our language in the middle | about 2,100 |
| `selfhost/to_c.tiny` | our language in the middle to C | about 800 |
| `selfhost/runtime.h` | the only C that a person wrote: one small function for each step | 164 |
| `selfhost/seed/` | the C that tiny made of itself. A new computer begins with this | |

## Is it any good?

- **150 random programs** do exactly the same as when Python compiles them. 25 of them also as C. The contests keep their contracts. It says no to 26 wrong programs, all but one at the same line as Python.
- Its own source was damaged in 60 ways, and it always came to an end, with an answer or with a no.
- The C it makes is as fast as the C from Python: sorting a million numbers takes 2.56 ms and 2.54 ms, the way to the beer 0.96 and 1.13.
- It compiles its own 2,350 lines to C in about 8 ms. The Python compiler needs 120. That is not quite fair, because it checks less.

## What it cannot do yet

It knows `constant`, `layout`, `memory`, `def`, `when`, `choose`, `repeat`, `count`, `in order`, `each`, `add`, `clear`, `load`, `save`, `stop`, and int, float, bool, byte and text. All in one file.

It does not know: more than one file, messages, `together`, stories, promises, `vec3` and `mat4`, layouts in layouts, `find`, `remove`, `sum`, `touching`, `near by`, `named by`, two functions with one name, and
the GPU. It says so, with the line. So **none of the games can be compiled by it**, and Python is still the real compiler. It also does not run `each` on many cores.

It checks less. It finds wrong types, wrong names, functions that call themselves, and who may change memory. There may be programs that Python refuses and this one takes. Its messages are shorter.

## No recursion, and that was fine

Compilers usually walk a tree with functions that call themselves, and tiny does not allow that. The plan was to keep the tree as a flat group. It turned out that no tree is needed: the compiler reads the words
three times from front to back, and what is not finished waits in a row of memory. There are three of those rows: values, signs that wait for their right side, and blocks that wait for their `}`.

What was missing in the language was one thing: `add "return " to out`, all letters of a text behind each other in a room for bytes. Now it is there for everybody.
What was annoying: a field and a variable cannot have the same name in a path, so `values.a.form` did not work with a field called `a`. And text cannot hold a quote, so that is `add quote to out`.

## Next

1. More of the language, in the order in which it pays: more than one file, then `vec3`, `find` and `remove`, then messages and `together`. After each one: does it still make itself?
2. When it can compile `meadow`, the smallest game with all ideas, compare every bit like `test_vm.py` does.
3. The rest of the checks, with the same words as Python. `test_language.py` has them all.
4. Only then can Python go.
