# 7. Can two cores be in each other's way without sharing anything?

Two threads. Each counts for itself, and never looks at the counter of the other. In the first the counters are neighbours. In the second there
is some empty space between them.

```c setup
#include <pthread.h>
enum { ITEMS = 10000000 };
static _Alignas(128) volatile long near[2];
static _Alignas(128) volatile long apart[64];
static void prepare(void) { }
static void *count_up(void *where)
{
    volatile long *counter = where;
    for (int i = 0; i < ITEMS; i++) *counter = *counter + 1;
    return NULL;
}
static long both(volatile long *one, volatile long *other)
{
    pthread_t helper;
    *one = *other = 0;
    pthread_create(&helper, NULL, count_up, (void *)other);
    count_up((void *)one);
    pthread_join(helper, NULL);
    return *one + *other;
}
```

```c a
return both(&near[0], &near[1]);
```

```c b
return both(&apart[0], &apart[32]);
```

## Why

Cores do not share numbers, they share *lines* (lesson 1). To write in a line, a core must have it for itself. So the line with both counters goes from one
core to the other and back, all the time. In the source nothing is shared, and still they fight.

**Take this to C:** give each core its own part of memory, and let the parts begin at their own line. More cores can be slower than one.

## In Plexi

Files own their memory, and it begins at its own line. `each` gives a core many items in a row. And with little to do, it does not use more cores at all.

```plexi
layout fly { vec3 place
    vec3 speed }
memory { flies = 6000 fly }
def fly_on() { each flies as me { place = me.place + me.speed } }
```
