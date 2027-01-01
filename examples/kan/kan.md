# A curve on every edge

A plain network (an MLP) gives each edge one number, a weight, and then bends the sum in each cell with a fixed curve, such as ReLU. A
Kolmogorov-Arnold network (a KAN, after the two who proved that any smooth function of many numbers is sums of functions of one) does it
the other way around. Each edge gets a curve of its own that learns, and the cell only adds them up.

The curve is a row of little hills, all the same shape, each a step further along. How high each hill is is what learns. Together they make
any smooth curve: that is a B-spline. `packages/kan` has the hill (`kan.hill`), where a number is among the hills (`kan.place`), and one
more number for each edge, a slant, so that an edge whose hills are all 0 is a plain weight. Outside the hills only the slant is left.

The compiler's slopes go through `kan.hill` as through any function of ours, so learning is the same line as for weights:

```
inner.matters = d mistake / d inner.is after think()
```

## Experiment A: can we read back the formula?

We pretend to measure three laws, each from two numbers, with a little noise (half a percent of the biggest answer):

- how long a pendulum swings, from its length and the mass at the end: `T = 2 pi sqrt(L / g)`. Mass does nothing.
- how much energy a ball of 1 kg has, from how high it is and how fast it goes: `g h + v^2 / 2`. A line plus a square.
- how far a thrown ball flies, from its speed and angle: `v^2 sin(2 angle) / g`. A product.

A KAN of 2 inputs, 1 cell and 1 answer (3 curves, 30 numbers) and an MLP of 2 inputs, 7 cells and 1 answer (29 numbers) learn from the
same 1,000 measurements, with Adam, 3,000 steps, and are asked 1,000 others. `./plexi run examples/kan`, on an M4 Max:

| law | KAN off by | MLP off by | the noise alone |
|---|---|---|---|
| pendulum (s) | 0.0084 | 0.0307 | 0.0082 |
| energy (J) | 0.435 | 0.498 | 0.428 |
| thrown (m) | 4.08 | 0.338 | 0.118 |

With 3 cells in the middle (`constant formulas.width = 3` and `constant formulas.hidden = 22` in main, 90 and 89 numbers) it is 0.0098
against 0.0258, 0.548 against 0.452, and 0.166 against 0.337: the product is learned too, better than by the MLP.

Then each curve is drawn at 41 places and `kan.name` tries `a + b f(x)` for a line, a square, a cube, a root, a sine, a sine of 2x, a log, e to
the x and one over x (with `packages/fit`), and keeps the one that explains most. A curve that moves less than a fiftieth of the biggest one
is called flat. What it found:

- **energy**, the edges themselves: height is *a line*, speed is *a square*, and the curve behind the cell is *a line*. So the KAN says
  `E = a + b (c h + d v^2)`, and with the numbers it found: 10.2 h + 0.52 v^2 (the law: 9.81 h + 0.5 v^2).
- **pendulum**: mass is *flat*: the KAN found that it does nothing. Length is close to a line (explains 0.993), and the curve behind the cell
  bends the rest of the way: the root is shared between two curves, so neither alone is a root.
- The whole KAN along one input, with the other in its middle: length is *a root*, 2.005 sqrt(L) (the law: 2 pi / sqrt(g) = 2.006), height
  *a line* 9.81 h, speed *a square* 0.499 v^2. But the MLP read in this way says nearly the same (*a root*, 1.994). That part is not the KAN's own.
- **thrown**, where one cell fails: speed comes out as *a log* (0.95) and angle as nothing in the list. A product wants `log` on the edges
  and `e to the x` behind, and it did not find that from these first numbers. With 3 cells it is right, but 9 curves are no longer
  one formula to read.

So: a KAN of a few curves is as close as the noise for a sum of simple things, and its curves say what the law is. For a product, one cell
is not enough, and with more the curves learn the answer, but no longer say it.

The pictures are `pendulum_0.svg` (the length), `_1` (the mass), `_2` (the curve behind the cell), and so for `energy` and `thrown`: the
curve it learned, and the named one over it.

## Experiment B: a KAN head on a conv net

`head.plexi` is the conv net of examples/assignment, the same until the last layer. In place of 256 to 10 with a weight on each edge, each
of the 2,560 edges gets a curve of 3 pieces from 0 to 4 (a slant and 6 heights). The heights begin at 0, so before the first step it is the
net of the assignment, with the same first weights. The same seed, the same pictures in the same order, moved and turned in the same way,
15 rounds at most. `./plexi run examples/kan digits`, one run each on an M4 Max:

| | right of the 10,000 nobody looked at | loss to check, best round | numbers that learn | in the head | a round |
|---|---|---|---|---|---|
| examples/assignment, dense head | 99.2 percent (round 14) | 0.0385 | 5,994 | 2,570 | 4.5 s |
| KAN head | 99.04 percent (round 13) | 0.0344 | 21,354 | 17,930 | 6.4 to 7.5 s |

So no better: 7 times the numbers in the head and 1.5 times as long for a round, for the same digits. It learns its own pictures better (a
loss of 0.041 against 0.050 in round 15), and it checks a little better, but it does not know more of the new ones. What pool2 gives is
already good for a straight line: 10 digits need no curve on top.

## What is awkward

- The layer cannot be a function of a package that takes your memory, because the way back does not follow a package that reads
  memory. So every file writes its own two `count`s around `kan.hill`, and `packages/kan` has only the parts that are the same.
- The hills are all added, also those that are 0 at that place: 9 where 4 would do. Choosing the 4 needs a place in the table
  from a float (`as_int`); not tried yet, and the way back may then not be turned around to go on all cores.
- The grids stay where they are. A KAN of the book moves them to where the numbers are; here what falls outside is only the slant.
