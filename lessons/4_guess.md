# 4. Can a processor guess wrong?

Make a list of everyone who is alive. About half of them are, in no order at all. The first asks a question. The second always writes, and only
sometimes takes a step.

```c setup
enum { ITEMS = 1 << 20 };
static int alive[ITEMS], list[ITEMS + 1];
static void prepare(void) { for (int i = 0; i < ITEMS; i++) alive[i] = dice(2); }
```

```c a
int count = 0;
for (int i = 0; i < ITEMS; i++) {
    if (alive[i]) { list[count] = i; count++; }
}
return count + list[count / 2];
```

```c b
int count = 0;
for (int i = 0; i < ITEMS; i++) {
    list[count] = i;
    count += alive[i];
}
return count + list[count / 2];
```

## Why

A processor works on many instructions at once, like a factory line. At an `if` it does not know which way to go, and it does not wait. It guesses, and
starts. If the guess is wrong, everything on the line is thrown away. When the answer is nearly always the same, it guesses nearly always right, and
an `if` is almost free. Here it is a coin, so half of the guesses are wrong.

The second does *more* work, and has nothing to guess.

Change `dice(2)` to `dice(100) > 0` and try again: then nearly everybody is alive, and the `if` costs almost nothing.

There is a second lesson hidden here. Why does it say `+ list[count / 2]` at the end? In our first version nobody ever looked in the list. Clang saw that, left
out all the writing, and both were equally fast. So measure something whose answer is used, or you measure nothing. We only found out because the
number was not what we expected.

**Take this to C:** an `if` costs what its surprise costs. Do not remove the ones that are always true. That only makes code hard to read.

## In tiny

`where` says who, and not how. With `packed by field` all lives are next to each other, and then clang asks the question for several orcs at once, without a
jump for each. Packed by item it does not, and the jump stays. `python3 machine.py GAME FILE:LINE` shows which one you got.

```tiny
layout orc {
    int health
    int life
}
memory { orcs = 1000 orc, packed by field }
def burn() { orcs.health = orcs.health - 1 where life > 0 }
```
