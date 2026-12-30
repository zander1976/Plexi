# 1. Is all memory equally fast?

Both add the same sixteen million numbers. Both do exactly the same number of additions. One goes from front to back, the other jumps around.

```c setup
enum { ITEMS = 1 << 24 };
static int data[ITEMS], in_order[ITEMS], mixed[ITEMS];
static void prepare(void)
{
    for (int i = 0; i < ITEMS; i++) { data[i] = i & 7; in_order[i] = mixed[i] = i; }
    for (int i = ITEMS - 1; i > 0; i--) { int k = dice(i + 1), t = mixed[i]; mixed[i] = mixed[k]; mixed[k] = t; }
}
```

```c a
long sum = 0;
for (int i = 0; i < ITEMS; i++) sum += data[in_order[i]];
return sum;
```

```c b
long sum = 0;
for (int i = 0; i < ITEMS; i++) sum += data[mixed[i]];
return sum;
```

## Why

The processor is fast and memory is far away. So it keeps small, close copies: the cache. It never fetches one number. It fetches a whole line, 128 bytes
on this kind of Mac and 64 on most PCs. That is 32 or 16 ints for one trip. Go from front to back and the rest of the line is free, and the processor
even fetches the next line before you ask. Jump around, and nearly every number is a trip.

**Take this to C:** before you count how many steps your code takes, count how many trips.

## In Plexi

A loop over a group goes from front to back, because that is the only way to say "all of them".

```plexi
memory { data = 1000 int }
def total() -> int { return sum(data) }
```
