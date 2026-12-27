# Writing tiny in tiny

Done when the compiler, compiled by itself, writes exactly the same C as the version that compiled it.
We keep C as the output: every machine has a C compiler, and it does the optimizing.

## The idea: no recursion

Compilers normally walk a tree with functions that call themselves, which tiny does not allow.
We may not need it. Store the tree as a flat group, with children always before their parent:

    a + b * 2      ->      0: a    1: b    2: 2    3: * (1, 2)    4: + (0, 3)

Then "visit children first" is just `in order nodes`. It is also how tiny wants games written: plain
groups, visited front to back. If the compiler is pleasant to write this way, that is good evidence
for the language. If it is not, we want to know early.

| Step    | In Python now              | In tiny                                                      |
|---------|----------------------------|--------------------------------------------------------------|
| lexer   | done                       | done, `examples/lexer.tiny`                                  |
| parser  | methods calling each other | `in order tokens`, with a stack of unfinished things         |
| checker | walks the tree             | `in order nodes`, each node writes its type into a group     |
| C out   | builds nested strings      | `in order nodes`, one C variable per node: `int t3 = t1 * t2;` |

The last row gives ugly C, but the C compiler should remove the extra variables. `measure.py` will
tell us if that is wrong.

Two places need care:
- `and` / `or` must not run the right side too early. The parser puts a marker node between the two sides.
- The Python checker visits a function when it is first called. In tiny: collect all signatures first,
  then repeat "does this touch memory?" until nothing changes. The C header already declares every
  function, so the order they are written in does not matter.

## What the language is missing

Needed, in this order:
1. Done: `repeat until question { }`, for closing several unfinished things on one token, searching for a name.
2. Adding text to bytes (`add "return " to out`), today only one byte at a time.
3. Done: `save out to path otherwise { }`, the partner of `load`.
4. Writing an int as digits, for line numbers and counts.
5. A `start` that receives the file name, so no C `main` is needed.

Done because games wanted them: `!=`, `-1` where a float is expected, `clear boxes`. Still missing: dividing ints.

Already enough: stacks (`stack.place = n` with a counter), names (`part(...) == part(...)`), enums (constants).
A name table can be a plain search at first. Make it fast when it is measured to be slow.

## Steps

1. Add the four that are left to the Python compiler, each with tests.
2. Parser in tiny. Check it like the lexer: same tree as Python on random programs, and planted bugs caught.
3. C out in tiny, reading the Python checker's result. The C text will differ from Python's, so
   compare what the programs do: `test_language.py` and `test_game.py` must pass.
4. Checker in tiny. Same error message and line on every case in `test_language.py`.
5. Join them: Python builds compiler A, A builds B, B builds C. B and C must be the same, byte for byte.
6. Keep B's C output in the repo, so a new machine needs only a C compiler. Then Python can go.

Until step 5, every language change is made twice. So settle the syntax we are unsure of first,
and let games decide it.
