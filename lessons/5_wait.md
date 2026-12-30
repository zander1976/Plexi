# 5. Is one long sum slower than four short ones?

The same numbers and the same number of additions, all from front to back. The second keeps four sums and adds those at the end.

```c setup
enum { ITEMS = 1 << 14 };
static float numbers[ITEMS];
static void prepare(void) { for (int i = 0; i < ITEMS; i++) numbers[i] = (float)dice(1000) / 7; }
```

```c a
float sum = 0;
for (int i = 0; i < ITEMS; i++) sum += numbers[i];
return sum;
```

```c b
float s0 = 0, s1 = 0, s2 = 0, s3 = 0;
for (int i = 0; i < ITEMS; i += 4) {
    s0 += numbers[i];
    s1 += numbers[i + 1];
    s2 += numbers[i + 2];
    s3 += numbers[i + 3];
}
return s0 + s1 + s2 + s3;
```

## Why

An addition of floats takes a few steps, but the processor can begin several new ones in every step. In the first, each addition needs the answer of the
one before. So they stand in a queue. In the second there are four queues, and
clang even puts the four sums in one register and adds them with one instruction.

Why does clang not do this by itself? Look at the two answers: they are not exactly the same. Floats round, so another order is another answer, and
clang is not allowed to change yours. With whole numbers it does.

**Take this to C:** the question is not only "how much work?" but also "what has to wait for what?"

## In Plexi

`sum` of floats goes from front to back, in one queue. So it is slow in exactly this way. We chose the same answer everywhere above speed here.
`each` has no queue at all, because nobody waits for somebody else.

```plexi
layout dot { float x
    float speed }
memory { dots = 1000 dot }
def total() -> float { return sum(dots.x) }
def move() { each dots as me { x = me.x + me.speed } }
```
