# 6. What does it cost to ask for memory?

Make a hundred thousand sparks, and then all of them go out. First ask for memory for each one and give it back. Then use room that is there already.

```c setup
enum { ITEMS = 100000 };
typedef struct { float place[3], speed[3], left; int number; } spark;
static spark *pointers[ITEMS], room[ITEMS];
static void prepare(void) { }
```

```c a
long sum = 0;
for (int i = 0; i < ITEMS; i++) {
    pointers[i] = malloc(sizeof(spark));
    pointers[i]->number = i;
}
for (int i = 0; i < ITEMS; i++) {
    sum += pointers[i]->number;
    free(pointers[i]);
}
return sum;
```

```c b
long sum = 0;
int count = 0;
for (int i = 0; i < ITEMS; i++) room[count++].number = i;
for (int i = 0; i < count; i++) sum += room[i].number;
count = 0;
return sum;
```

## Why

`malloc` has to find a free piece of the right size and remember that it is taken. `free` has to find out what it was. That is a small program, twice for
every spark. In the second, taking room is `count + 1`, and giving back *everything* is `count = 0`.

It also changes what can go wrong. With the first you can forget to free, free twice, or keep a pointer to something that is gone. With the second there
is nothing to forget.

**Take this to C:** ask how long you need it, and how many there can be. If you know both, you do not need `malloc`.

## In Plexi

Those are the two things you have to say.

```plexi
layout spark {
    vec3  place
    float left
}
memory level { sparks = room for 1000 spark }
def bang(vec3 here) { count i below 10 { when count(sparks) < 1000 { add spark(here, 1) to sparks } } }
def next_level() { clear level }
```
