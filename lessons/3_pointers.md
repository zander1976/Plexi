# 3. What does a pointer cost?

The same million numbers again. First in a list, where each points to the next one. Then in an array.

```c setup
enum { ITEMS = 1 << 20 };
typedef struct node { struct node *next; long value; } node;
static node *first, *pieces[ITEMS];
static long numbers[ITEMS];
static void prepare(void)
{
    for (int i = 0; i < ITEMS; i++) { pieces[i] = malloc(sizeof(node)); pieces[i]->value = numbers[i] = dice(100); }
    for (int i = ITEMS - 1; i > 0; i--) { int k = dice(i + 1); node *t = pieces[i]; pieces[i] = pieces[k]; pieces[k] = t; }
    for (int i = 0; i < ITEMS; i++) pieces[i]->next = i + 1 < ITEMS ? pieces[i + 1] : NULL;
    first = pieces[0];
}
```

```c a
long sum = 0;
for (node *at = first; at; at = at->next) sum += at->value;
return sum;
```

```c b
long sum = 0;
for (int i = 0; i < ITEMS; i++) sum += numbers[i];
return sum;
```

## Why

This is worse than jumping around in lesson 1. There the processor knew all the addresses, so it could start many trips at the same time. Here the
next address is *inside* the thing it is still waiting for. So it makes one trip, waits, and only then knows where to go.

To be fair: this list is mixed, like after a long time of adding and removing. A list that was just made is often in order in memory, and then it is
much better.

**Take this to C:** a pointer is a trip, and a pointer to a pointer is two trips that cannot go together. A number in an array says the same as a pointer.

## In Plexi

There are no pointers. A thing has a number that never changes, and memory says that it can be found by that.

```plexi
layout gnome {
    int number
    int target                          // the number of another one
    int health
}
memory { gnomes = room for 100 gnome, named by number }
def health_of_target(gnome me) -> int {
    health = 0
    find gnomes as other named me.target { health = other.health }
    return health
}
```
