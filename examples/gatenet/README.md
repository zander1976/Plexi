# Networks made of what a computer does by itself

    sh examples/five/get.sh              the digits (MNIST), once
    ./plexi run examples/gatenet         all three, about 6 minutes on an M4 Max
    ./plexi run examples/gatenet gates   one of them: gates, tsetlin or floats
    ./plexi run examples/gatenet take    the gates kept in digits_net.* after a run, asked again

An ordinary network is built from the maths people like: numbers with a point, multiplied and added. A computer does not think in those. What it does in one step,
on 32 or 64 things at once, is bits: and, or, xor, not. So here are two networks made of nothing else, found by learning and not designed by anybody, and an
ordinary one to hold them against. All three see the same thing: every dot of a digit as two bits, "is there some ink" (more than 40 of 255) and "is there much"
(more than 160). That is 1,568 bits a picture.

## 1. Gates that learn (`packages/gates`)

Petersen, Borgelt, Kuehne and Deussen, *Deep Differentiable Logic Gate Networks*, NeurIPS 2022.

- **What it is.** 4 layers of 8,000 gates. Each gate looks at two bits of the layer before it; which two is luck, and never changes. What it *does* with them is learned:
  there are 16 gates with two bits in and one out (and, or, xor, nand, "a", "not b", ...), and while it learns every gate is all 16 at once, each as much as its chance,
  the softmax of 16 numbers. The last layer is cut into 10 groups of 800, and the group with the most gates that are on is the digit.
- **Why there is a slope.** While learning, a bit is a number from 0 to 1, and every gate has a smooth form that is right at 0 and 1: and is `a * b`, or is `a + b - a * b`,
  xor is `a + b - 2 a b`. All 16 are sums of 1, a, b and a b, so their mix is too: four numbers per gate (the chance that it says 1 to 00, 01, 10 and 11). The compiler
  writes the way back (`w.matters = mistake'w.is after think()`), and Adam moves the 16 numbers.
- **Then snap.** Each gate becomes the one of its 16 it likes most. In the second half of learning the softmax is made sharper, step by step (`gates.sharpen`, up to 8 times),
  so every gate is already nearly one gate when it is snapped: without that it lost 15 percent of the digits when snapped, with it 0.1 percent.
- **Why it needs no multiply.** After snapping a gate is `t0 xor (a and t0^t2) xor (b and t0^t1) xor (a and b and t0^t1^t2^t3)`, where t is what it says to 00, 01, 10 and
  11: at most three ands and three xors, whichever gate it is. A wire is one bit for every picture, and `bit` memory keeps 32 pictures in one int, so one instruction is
  one gate for 32 pictures.

## 2. A Tsetlin machine (`tsetlin.plexi`)

Granmo, *The Tsetlin Machine*, 2018. No slopes at all, not even while learning.

- 100 clauses for each digit: a clause is an AND of some of 3,136 literals (each bit, and its not). Half of the clauses vote for their digit, half against.
- Every literal of every clause has a counter from 1 to 200; above 100 it is in the clause. It learns one picture at a time: the clauses of the right digit and of one
  other get feedback, each with a chance that is smaller the surer the votes already are (target 15). *Type I*: a clause that should be true gets the true literals in and
  forgets others with a chance of 1 in 8. *Type II*: a clause that is true where it should not be takes in a literal that is false, so next time it is not.
- After learning only "which literals are in" is left, and a clause is an AND of a few bits, 32 pictures at once.

## 3. The float net to compare with (`floats.plexi`)

The same 1,568 bits as 0 and 1, then 128 cells that add up what they see times a weight and bend (ReLU), then 10 answers. Slopes by the compiler, Adam, 10 rounds.

## How they did

One run on an M4 Max (16 cores), the 10,000 test digits, nothing tuned on them. Pictures a second is for the finished network on all cores, asking all 10,000 at once
(average of 10), without turning the bytes into bits. Other programs were running too, so the times are rough.

| | right of 10,000 | bytes | pictures a second, all cores | learned in |
|---|---|---|---|---|
| floats, 1568-128-10 | 9,764 | 808,512 | 432,000 (23.2 ms) | 15 s, 10 rounds |
| gates while learning (soft) | 9,667 | | | 173 s, 15 rounds |
| gates snapped, as bits | 9,657 | 116,000 (16,024 if the wires come from the seed) | 1,470,000 (6.8 ms) | |
| gates snapped, as floats of 0 and 1 | 9,657, the same 100,000 votes | | | |
| Tsetlin machine, as bits | 9,302 | 39,200 (which literal is in, a bit each) | 2,990,000 (3.3 ms) | 145 s, 10 rounds |

- The gates alone take 3.2 ms for 32,000 gates and 10,000 pictures: 100 billion gates a second. **Counting the votes takes as long again** (3.5 ms), because
  "how many of these 800 wires are on, for each picture" reads one bit at a time (see below). On one core: 28.6 ms for the gates and 35 ms for the votes.
- The floats are 0.1 percent better. The gates are 7 times smaller, 3.4 times faster, and the answer is the same on every machine by construction: there is nothing to round.
- The Tsetlin machine is the fastest and smallest, and the weakest. 100 clauses a digit is small; Granmo used 2,000 for 98.2 percent.
- `examples/five` had the same gates with four numbers per gate instead of 16 and its own way back by hand: 9,677 after 40 rounds.

**What the gates chose**, of 32,000:

| a | xor | b | a is b | nor | or | not b | a and not b | b and not a | a or not b | and | not a | b or not a | false | nand | true |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 16,013 | 3,661 | 2,240 | 2,018 | 1,796 | 1,420 | 1,282 | 1,027 | 849 | 480 | 461 | 300 | 186 | 108 | 96 | 63 |

Half are wires ("a", "b"): the network is shallower than it looks, and learned it itself (it begins with most gates as "a"). Then xor and "a is b" (xnor), which a
person would rarely pick and which cannot be made from one weighted sum. And is rare. 171 gates say always the same (true, false): they do nothing.

## What the language made awkward

- **The way back through a `count` of layers was wrong.** `count l below layers { each says ... where i >= from and i < to { ... reads layer l - 1 ... } }` compiles,
  but the compiler's way back goes through the layers first to last, so every layer but the last got a slope of 0 (and learned only by luck: 8,400 right).
  `gates.check_slope` found it against moving one weight. Fixed in `blames.py` and `selfhost/blames.plexi`: a `count` whose body has an `each` (or `in order`)
  now goes from its last step to its first in the way back, and the package has its layers in a `count` again.
- **Two files that learn could not be in one program.** The turned around way back makes layouts named `b_kept_101` after its blame function, and `blame_of_1`
  was counted in each file, so two files made the same layout. `python/compiler/blames.py` now counts over all files, as `selfhost/blames.plexi` already did.
- **Counting bits across wires is one bit at a time.** `bit` does 32 lanes at once when the lanes are next to each other, but a sum over 800 wires for each lane is 800
  single bits per lane. A popcount over a row, or adders in bits, would make the votes as fast as the gates.
- 32 lanes in an int, not 64: an `int64` has no bits yet, and `bit` packs into ints.
- A function that changes memory cannot give back a value, and no function gives back text: so `gates.name_of(k)` fills `gates.named`, and asking is `gates.ask(...)`
  and then `gates.answer_of(d)`.
- A gift (`gates.ask(digits.test_sense, ...)`) inside `${ }` of a text is not seen: call it on a line of its own first.
- Memory cannot have the name of a field of a layout of the same file (`v` of Adam, and memory `v`), and a layout's name is for the whole program, so a package's layout needs a long name (`gate_weight`).
