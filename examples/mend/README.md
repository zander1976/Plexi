# A filter, and a net that mends it

    ./plexi run examples/mend           the whole experiment, about 15 to 30 seconds on the cores
    ./plexi run examples/mend small     a short one, for the tests (./plexi test mend)

A car drives on a flat field. We know what the driver asks for (the pedals and the wheel, as a push in x and y), and ten times a second a GPS says
where the car is, give or take 2 m. What our model does not know: the road pulls back, harder the faster the car goes (`0.02 * speed * velocity`,
about 3 m/s² at 12 m/s: sand, a trailer, a headwind nobody wrote down). All of it is made up, from a seed, in `track.plexi`: 128 runs of 10 seconds
to learn from, and 800 others to check on.

## Three ways to follow the car

**The Kalman filter.** It guesses where the car goes next from what it knows (where it was, how fast, and the push), and then believes the GPS a bit:
more if it is unsure of its own guess, less if the GPS is. How unsure it is, it keeps as four numbers, and it works out how much to believe from those.
Its model knows no drag, so its guesses are always a bit too far ahead. It has one knob, q: how much luck it expects in the push. With the q of the
model (0.09) it trusts itself too much and is worse than the GPS alone. Tuned on the runs it may learn from, q is 23: now it blames the drag on luck,
and believes the GPS more. That works, but it throws away part of what the model knew.

**The net alone.** A small net (8 cells, 170 weights) sees the last 10 places the GPS said, and nothing else, and says where the car is. It has to
learn everything: that cars do not jump, how far off a GPS is, how to average. It knows no push.

**The mix.** The same filter, with the same tuned q, and a net of 8 cells (58 weights) that adds one more push to the guess. It sees the speed the
filter thinks, and the innovation: how far the GPS was from the guess, the tick before. So the net only learns what the filter gets wrong, and the
filter still does the rest: the push, the averaging, how much to believe the GPS. It learns through all 99 steps of the filter: the slope of a whole
run by each weight comes from the compiler (`track.follow'w(w, run, ..., j)`), one row of an `each` for every run and weight. Its net says nothing at
first, so it begins as the plain filter. (KalmanNet, Revach and others, 2022, learns the gain instead; this is the simpler cousin, a learned part of the model.)

There is a fourth: **the mix, q learned**, where q is one more weight that learns, from 0.09 on. And as a yardstick, a filter that **knows the drag**:
the best this filter can do.

## What came out

Metres off (the root of the mean square, in x and y), on 200 runs none of them saw, one run on an M4 Max with other work going on:

| learned from so many runs | 2 | 8 | 32 | 128 |
|---|---|---|---|---|
| the Kalman filter, q tuned | 0.92 | 0.92 | 0.92 | 0.92 |
| the net alone | 1.90 | 1.19 | 1.16 | 1.16 |
| the mix | 1.03 | 0.83 | 0.84 | 0.83 |
| the mix, q learned | 1.53 | 0.90 | 0.81 | 0.81 |

And learned from all 128, on runs that are not like the ones it learned from. The filters are not told that anything changed:

| | the same | GPS twice as far off | twice the drag | no drag | ns a step |
|---|---|---|---|---|---|
| the GPS alone | 1.98 | 3.99 | 2.01 | 1.99 | 0.8 |
| the Kalman filter, q of the model | 2.45 | 2.91 | 2.78 | 0.71 | 2 to 2.5 |
| the Kalman filter, q tuned | 0.92 | 1.74 | 0.94 | 0.85 | 1.5 to 2.4 |
| the net alone | 1.16 | 2.55 | 1.16 | 1.25 | 16 to 19 |
| **the mix** | **0.83** | **1.67** | **0.85** | 1.04 | 4 to 5 |
| the mix, q learned | 0.81 | 1.48 | 0.89 | 1.97 | 4 to 4.4 |
| the filter that knows the drag | 0.69 | 1.35 | 0.68 | 0.71 | 2.6 to 3 |

ns a step: one step of one run, with 200 runs at once on all cores, the best of 10, from two runs. They are rough, and small: all 200 runs of 99 steps
take 30 to 400 µs. The metres are the same in every run, to the last digit. Learning from 128 runs took about 0.1 s for the mix and 3 to 4 s for the net
alone (300 steps of Adam), because a slope by one weight is a whole run again (see below).

`mend.svg` is how far each one is off, step by step, in the first run to check. `path.svg` is that run, with what the GPS said and what the mix thinks.

## What it means

- **The mix needs little data.** From 2 runs it is already at 1.03 m, better than the net alone from 128 (1.16). From 8 runs on it is 10 percent
  better than the tuned filter, and it gets about 40 percent of the way from the tuned filter to the one that knows the drag. The net alone never
  reaches the filter: it has to learn what a filter is, from examples.
- **The mix stays sane when the world changes, as long as the filter stays in charge.** With a GPS twice as bad, or twice the drag, it is still the best
  of those that learned. With no drag at all it now adds a drag that is not there, and is worse than the tuned filter (1.04 against 0.85), but still
  better than the GPS and the net alone: the filter still believes the GPS enough to pull it back.
- **Learning q too is better inside, and fragile outside.** The mix that learned q chose 0.18: once the net knows the drag, the filter can trust its own
  guess and average more, so it is best of all on the same world and with a bad GPS (1.48). But without drag it trusts a model that is wrong, and is as
  bad as the GPS alone (1.97). A learned part is safest where the old part can still overrule it.
- **Learning from many drags helps a little.** From runs with drags from 0 to 0.04 (`constant varied = 1`) the mix is better without drag (0.94
  instead of 1.04, and 1.38 instead of 1.97 with q learned) and a bit worse with twice the drag (0.87 and 0.97). Still not as good as the tuned filter
  without drag: from one innovation a tick, the net cannot find out how hard this road pulls. It would need to remember, as KalmanNet does with a GRU.
- **Time.** The mix is 4 to 5 ns a step, about twice the plain filter: the 8 cells are most of it. The net alone costs more, because it reads 10
  places every step.

## How it is written

`track.plexi` is the world and the ways: `make` (the real car, in 10 small steps a tick), `follow` (the filter in all three kinds) and `guess` (the net
alone). `follow` and `guess` are functions with `->`: a whole run goes through them, so a row of an `each` can follow one run, and
`track.follow'w(w, run, track.steps, q, track.mended, 0, j)` is how much the mean square of that run changes when `w.j` does. `learn` in `main.plexi`
asks that for 16 runs and every weight at once, adds up the 16, and takes a step of Adam.

That is the slope forward: every weight is a run of its own. The way back (`mistake'w after think()`) would do all weights in one run, but it cannot
go back through the steps of the filter yet, because each step needs the one before (see docs/LESSONS.md). With 58 weights forward is fine; with
170 it is why the net alone learns 30 times slower.
