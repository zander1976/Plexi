# What is certain, and why

Tests look at some cases. These are arguments about all cases. They are about the rules of Plexi, as `python/compiler/checker.py` enforces them. They
are written by hand and nobody else has checked them yet. At the end is what they do **not** cover.

## 1. `each` has one answer

*However the group is cut in pieces, whatever order those run in, and on however many cores, memory is the same afterwards.*

Take `each G as me at i { body }`, with memory `M` when it begins and `n` items in `G`.

1. The body can change only fields of `me`, variables of its own, and messages. The checker refuses everything else: other memory, `clear`, `remove`,
   `load`, functions without `->`, and everything outside.
2. A function with `->` cannot change memory or go outside. So what it answers depends only on what goes in and on memory.
3. While the body runs for all items, nobody changes `M`: new values wait in a copy if the body looks at `G` at all. If it does not, item `i` is
   only read by the body for `i`.
4. So the new item and the messages of item `i` are a function of `M` and `i`. Call them `item(M, i)` and `sent(M, i)`. No order appears in that.
5. New items go to place `i`. No two are the same place. Messages wait in a box for each piece, and the boxes are emptied in the order of the first
   item in them. In a box they are in the order of `i`. So what arrives is `sent(M, 0), sent(M, 1), … sent(M, n - 1)`, for every way to cut.

Nothing on the right side of 4 and 5 depends on pieces, order or cores. ∎

It also follows that there is no race: what is written is written by one core, and nobody reads it before all are done.

## 2. `together` has one answer

*The order of the lines in `together { }` does not matter, and neither does how many of them run at the same time.*

1. Only the owner changes memory. So the turns of files `A` and `B` never write in the same place.
2. A turn sees its own memory as it is, and all other memory as it was when the `together` began (`python/compiler/together.py` makes that copy).
3. A message goes in a box for each pair of sender and receiver. After all turns the boxes are emptied in an order that is known when compiling.
4. So what file `A` has afterwards is a function of its own memory and of how everything was at the start. ∎

A file named twice, and anything outside, are refused, because 1 and 2 would not be true for those.

## 3. A promise about a file only needs that file

*If every turn of a file keeps a promise about its own memory, and it is true at the start, it is true after every turn in the whole game.*

By 1 of part 2 nobody else can change what the promise is about. So follow the steps of the game one by one. The promise is true at the start. A turn of
another file does not touch that memory. A turn of this file keeps the promise, for *any* messages and *any* memory of others. ∎

That is why `python/prove.py` never looks at more than one file and the functions it calls. It takes unknown memory in which the promise is true, unknown
messages and unknown other memory, follows the code once, and asks z3 if the promise can be false at the end. A loop is followed once, from an unknown
state in which the promises are true, if every round keeps them. If one does not, that promise is not used in that loop. (This way of leaving out
what is not kept until the rest holds is known as Houdini.)

## 4. How deep calls go is known before the program runs

No function can end up in itself. So the calls make a graph without circles, and its longest path is as deep as it gets. With that the size of the
stack is a number too. (`plexi` does not print that number yet.)

## 5. `meets` is every pair that is near

`when A as a meets B as b within r where Q` is written out by the compiler as: for each `a` in the order of memory, for each `b` with distance at most
`r` where `Q` is true, the nearest first, and what is equally near in the order of memory. In one group, only pairs where `a` comes before `b`. So a
pair is there once, and the order is fixed. Together with part 2: what follows from a meeting does not depend on which file had its turn first.

## What this does not cover

- The compiler itself, the C in `python/compiler/*.c`, and clang. For those there are tests: other orders, other packings, one core and many, `near by` against
  looking at everything, a tool that looks for races, and random programs that `python/prove.py` and the real program must agree about.
- Another processor or another C library gives the same floats only because Plexi uses nothing but `+ - * /` and `root`, and forbids clang to put two of
  those in one. That is what the standard for floats says. We tried it on ARM and in a browser.
- That a `repeat` ends. What is proven is true *if* it ends.
- A game can stop: a full room, an index that is not there. Then nothing is wrong in memory, but the player is not happy.
- `load everything`, and C code that changes memory of main. Those can bring a state in which a promise is not true. It is checked after the next turn.
