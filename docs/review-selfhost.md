# Review: where the two compilers disagree

1 January 2027. Every bug below was run through both compilers: `./plexi run` (Python) and `selfhost/build.sh` (ours).
The programs are in `build/review/` (`neg/`, `fl/`, `cm/`, and the top level).

**Fixed (1 January 2027):** all 13, and `${p, 2}` of big floats. The programs are `REVIEWED` in python/tests/test_selfhost.py, which wants Python's words at Python's line.

## Confirmed: Python refuses, ours takes it

| # | Bug | Smallest program | Python | Ours | Look at |
|---|---|---|---|---|---|
| 1 | A name of 4 fields | `things = room for 10 thing, named by a and b and c and d` | line 7: a name is one, two or three different fields | builds and runs. `first_named` only passes 3 names | checks.plexi:242 `check_group` (no length check); Python checker.py:577 |
| 2 | The same field twice in a name | `named by a and a` | same message | builds and runs | checks.plexi:242; checker.py:577 |
| 3 | A memory named after a byte word | `tab = room for 10 int` then `add tab to out` | the name 'tab' is already taken: it is a word of Plexi | builds. `add tab to out` adds byte 9, so the memory is hidden without a word. `vec3 = room for 10 int` builds too | compile.plexi:640 `is_taken_word` has no `tab newline quote carriage_return`, no type names; checker.py:107 `claim` |
| 4 | The same constant twice | `constant k = 1` and `constant k = 2` | line 2: the name 'k' is already taken | builds. `k` is 2, the last one wins | compile.plexi:6156 `read_constant` never asks `constant_in` |
| 5 | A layout with the same field twice | `layout other { int a` / `int a }` | field 'a' appears twice | builds | compile.plexi:6199 `read_layout` |
| 6 | A layout with no fields | `layout other { }` | layout 'other' has no fields | builds | compile.plexi:6199 `read_layout` |
| 7 | A result thrown away | `def start() { two(3) }` where `two` has `-> int` | this result is never used | builds | checker.py:1016; ours has no check in `statement` (compile.plexi:6076) |
| 8 | A constant, a memory or a layout with one name | `constant things = 3` next to `things = room for 10 thing`; `constant thing = 3` next to `layout thing`; `thing = room for 3 int` next to `layout thing` | the name is already taken | builds all three | compile.plexi:6603 `read_group`, 6156 `read_constant`, 6199 `read_layout` |
| 9 | Two declarations on one line | `layout a { int x } memory { out = room for 100 byte }` | expected the line to end but found 'memory' | builds | compile.plexi:7440 `go_through` never asks for a newline; parser.py:86 |
| 10 | A bare `file` line in a one-file program | `file other` then `def two() -> int { return 2 }`, and `other.two()` in main | expected constant, layout, memory, def or when but found 'file' | builds: the line made a second file. That line is what build.sh writes between files, so a person can write it too | compile.plexi:7476 |

## Confirmed: both refuse, but ours says the wrong thing or line

| # | Bug | Smallest program | Python | Ours | Look at |
|---|---|---|---|---|---|
| 11 | A layout twice | `layout thing { int a }` then `layout thing { int b`/`int c }`, `add thing(7) to things` | line 2: the name 'thing' is already taken, by a layout | line 7: this layout has another number of fields | compile.plexi:6199 `read_layout` |
| 12 | A constant hides a memory | `constant cells = 3`, `cells = room for 10 int`, `add 7 to cells` | line 3: the name 'cells' is already taken, by a constant | line 6: nobody knows this name, or it needs a row | compile.plexi:6603 `read_group` |
| 13 | A file layout with the same field twice | `file layout head { int long`/`int long }`, `add head(1, 12) as head to bytes` | line 3: field 'long' appears twice | C that does not compile: `redefinition of parameter v$in_file_it$long` | in_files.plexi (file layouts) |

## Both wrong the same way (not a disagreement, but a bug)

- `${p, 2}` of a big float is garbage in both: `1000000000000.0` gives `2.47`, and `-2147483648.0` with `, 0` gives `-2`. `${p}` of `1e12` says `2147483647`. Program: `build/review/fmt.plexi`.

## Likely, not confirmed

- `first_named` (compile.plexi:527) always passes 3 names. This is only right because Python stops 4; with bug 1 the table lookup may use the wrong names, though the one test gave the right row.
- The name-clash checks of ours look at one kind at a time (constants, or groups, or locals: compile.plexi:3018), so other pairs (a function and a constant of one name, `constfunc` in `neg/`) may also differ. Both took `constant two = 3` next to `def two()`, so this one agrees.

## What agreed

Float literals (round-to-even cases, the smallest and biggest float), big ints, `/` and `rest` below 0, `shifted`, `${}` of ints, runtime stops (row out of range, full room, divide by 0: same words, same line), a missing name in another file (same file and line), errors after a file layout, too few and too many names in `find`, cycles of layouts.
