# 2. Who are your neighbours?

A million orcs. We only want to know their health. In the first, everything about an orc is together. In the second, all healths are together.

```c setup
enum { ITEMS = 1 << 20 };
typedef struct { float place[3], speed[3]; int target, kind, health, more[7]; } orc;
static orc orcs[ITEMS];
static int health[ITEMS];
static void prepare(void) { for (int i = 0; i < ITEMS; i++) orcs[i].health = health[i] = dice(100); }
```

```c a
long sum = 0;
for (int i = 0; i < ITEMS; i++) sum += orcs[i].health;
return sum;
```

```c b
long sum = 0;
for (int i = 0; i < ITEMS; i++) sum += health[i];
return sum;
```

## Why

An orc is 64 bytes and his health is 4. The line that comes from memory is full of places and speeds that nobody asked for. If healths are neighbours,
every byte that travels is used, and the processor can also add several at once, because they lie in a row.

The first way is not wrong. If you need *everything* of *one* orc, that is one trip there, and many trips in the second way.

**Take this to C:** a struct is a decision about what is used together. Look at the loops first, then decide.

## In Plexi

It is one word, and the code does not change. So you can try both and measure.

```plexi
layout orc {
    vec3 place
    vec3 speed
    int  health
}
memory { orcs = 1000 orc, packed by field }
def total() -> int { return sum(orcs.health) }
```
