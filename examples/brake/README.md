# How far does a car go before it stops?

    ./plexi run examples/brake

Physics gives the shape of the answer. Measurements give the numbers. This example puts the two together, the way Gauss did in 1809.

![the measurements, the book, and the curve fitted to the data](brake.svg)

## The physics

When the driver sees something, two things happen:

1. **The driver reacts.** For a moment the car goes on at full speed. A driving school says this takes 1.5 seconds.
2. **The brakes work.** The road slows the car by friction times g. The air slows it too, more at high speed.

Add those up and you know how far the car goes. There are three numbers we do not know well: the reaction time, the friction, and the air. The book has a guess for each.

The braking part is an integral. We don't solve it by hand: Gauss's points add it up (`calculus.gauss(8)`), exactly enough, and no air at all needs no special case.

## The measurements

40 made-up stops, at speeds from 30 to 130 km/h, on a road that is not the one in the book: the driver is a bit quicker and the road is wet. Each stop has some noise, more for longer stops. The noise comes from a seed, so every run gives the same numbers.

## What comes out

```
                      the book        the data alone   with the book's air   the road really has
reaction time, s       1.500         1.225 ± 0.101         1.207 ± 0.051           1.200
friction               0.800         0.560 ± 0.046         0.551 ± 0.014           0.550
air, per km            0.264         0.147 ± 0.564         0.264 ± 0.027           0.290
```

- `fit.curve_weighted(stopping, measured, weights, book)` finds the three numbers. It starts where the book is and takes steps by Gauss-Newton. The slopes it needs come from the compiler, so nobody writes a derivative.
- `±` is how far each number can easily be off.
- **The data alone cannot see the air.** At these speeds the air does very little, so the answer is 0.15 give or take 0.56: it could be anything. So we add what the car's papers say about the air, 0.264 give or take 0.03, as a belief: `fit.believe_unknown(2, book.2, 0.00003)`. That is one extra row, and now all three numbers are sure.

Then the model says how far the car goes at speeds that were never measured:

```
speed, km/h        the book, m      from the data, m      the road really has, m
        100                 90.2           103.6 ± 0.6                 103.4
        200                270.4           333.0 ± 4.0                 331.3
```

At 100 km/h the book says 90 m. The data says 104 m. On this road the book would be 13 m short. The further from the measured speeds, the bigger the `±`.

## Gauss's points

The last table adds up the car's speed over time while it brakes from 100 km/h. That gives the distance, and we know the exact answer.

```
asked        Gauss's points, m off      a straight line between numbers, m off
    3          -0.000000654318            1000              0.000000481965
    8           0.000000000000          100000              0.000000000048
```

Asking the speed at 3 of Gauss's points is as good as 1000 numbers with straight lines between them (`calculus.area_of_doubles`).

## What to take with you

- **Least squares** is the most likely answer when the noise is bell-shaped.
- A **weight** says how much to trust a row. 1 / noise² is the fair weight.
- A **belief** is what you knew before the data, as a bell. To least squares it is just one more row. That is Bayes.
- **Gauss-Newton**: near the answer a curve looks like a straight line, so each step is a line fit.
- **Gauss's points**: n questions are exact for polynomials up to degree 2n - 1.

This is the first step of PLAN 37: fit the physical numbers, so they keep their meaning. A small net for what is left comes next.
