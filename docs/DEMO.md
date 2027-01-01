# A 5-minute demo

For showing Plexi to someone, live, in a terminal. No downloads and no windows.
Times are from one short run on an Apple M4 Max, 1 January 2027.

Before you start: run each command once, so the builds are ready. Make the terminal text big.

## 0:00 — The idea (30 s)

Show the top of README.md.

**Say:** "Plexi keeps two things apart: what happens, and where it is in memory. So the compiler may move work to all cores or the GPU, and the answer cannot change. Not even the last bit."

## 0:30 — Same bits on the cores and the GPU (90 s)

```
./plexi run examples/light
```

**They see**, after about 8 seconds:

```
640 by 400, 1500 balls in a tree of 512 leaves, 8 paths a dot
on the cores: 21476024 rays in 698.4 ms, 30.75 million a second
on the GPU: 21476024 rays in 413.3 ms, 51.97 million a second
the cores and the GPU: the same picture, to the last bit
256 paths a dot on the GPU: 687236577 rays in 5349.7 ms, 128.46 million a second
kept in light.png
```

Open `examples/light/light.png` to show the picture.

**Say:** "A path tracer: glass, mirrors, 1,500 balls. It runs on the cores and on the GPU, and compares every colour with `!=`. They are the same. Normally a GPU rounds differently. Here the language forbids what would change the order."

**Then show** the table in README.md (section 1).

**Say:** "13 programs, 7 ways. In the 12 we compared, every way gave the same answer, except fast maths. Fast maths changed 10 of the 12. The price of same bits on the cores: 0 to 37% for most programs."

## 2:00 — Slopes written as on paper (60 s)

```
./plexi run examples/gates
```

**They see**, in under a second:

```
a b    AND      OR     XOR
0 0   0.07    0.09    0.06
0 1   0.07    0.96    0.95
1 0   0.07    0.96    0.90
1 1   0.95    0.98    0.05
mistake before 0.2655, after 3,000 steps 0.004055
```

Then show the line in `examples/gates/main.plexi`:

```
to_cells.matters = d mistake / d to_cells.is after think()
```

**Say:** "That is the whole way back. You write the slope as Leibniz did. The compiler writes the reverse mode as plain Plexi. Both compilers do it, and they give the same bits."

## 3:00 — Science, not only nets (60 s)

```
./plexi run examples/brake
```

**They see**, in about 2 seconds: a table of reaction time, friction and air drag, found from 40 measured stops by Gauss-Newton, each with ± error bars, next to what the road really has. Then stopping distances from 20 to 200 km/h.

**Say:** "Gauss-Newton needs a Jacobian. Nobody wrote it: it comes from the same `d ... / d ...`. This is for engineers and statisticians, not only for machine learning."

## 4:00 — The NPU, and honest limits (60 s)

```
./plexi run examples/chip
```

**They see**, in about 3 seconds:

```
who                             ms    off by at most    steps on cores, GPU, NPU
Plexi                         2.41
Core ML, cores                2.21           0.00368          34       0       0
Core ML, GPU                  1.27           0.00037           0      34       0
Core ML, NPU                  0.37           0.00099           0       0      34
```

**Say:** "One network, 8 layers of 512. The NPU is fastest. But it uses 16-bit numbers, so it is *not* the same bits. That is why Plexi never picks it by itself."

**Then say the limits:**
- Only Apple hardware so far. Other GPUs may round division and square root differently.
- Our own compiler is slower, 1 to 5 times.
- Same bits is not right bits.

**End with:** "I would like to hear what is missing."

## If there is more time

| command | what it shows | time |
|---|---|---|
| `./plexi run examples/control` | a pole on a cart: LQR and a Kalman filter, the engineer's way | about 3 s |
| `./plexi run examples/bayes` | a coin, a test, naive Bayes, a line with how sure it is | about 2 s |
| `sh selfhost/build.sh` | Plexi builds itself with only a C compiler | longer |
| `./plexi play examples/galaxy` | a window: 20,000 stars on the GPU | a window |

## If something goes wrong

- Numbers in the "ms" columns change every run. That is fine: only the answers must stay the same.
- No Mac: there is no GPU and no NPU. Light then runs on the cores only.
