# How tiny works

This goes from the first number to a game in 3D. You do not have to know how to program. Every example in here is really run by
`test_tutorial.py`, and every answer behind `//` is checked. So if this text is wrong, a test fails.

Each part ends with **To think about**: what we chose, what that costs, and what could still be different.

## 1. A question

A recipe says what goes in and what comes out. So does this:

```tiny
def double_of(int n) -> int { return n * 2 }

def shared(int apples, int people) -> int { return apples / people }

def left_over(int apples, int people) -> int { return rest(apples, people) }
```

```ask
double_of(4)            // 8
shared(7, 2)            // 3
left_over(7, 2)         // 1
double_of(double_of(5)) // 20
```

`int` is a whole number. `float` can have a part behind the dot. A function with an arrow, `->`, is a question: it gives an answer, and
nothing in the world changes. The same question with the same world always has the same answer.

**To think about.** 7 apples for 2 people is 3 each and 1 left, like children learn it. Many languages do that too, but below zero
they do something odd: there -1 / 8 is 0. Here it is -1, so a map does not have a double street at zero.

## 2. When, and how often

```tiny
def bigger(int a, int b) -> int {
    out = a
    when b > a { out = b }
    return out
}

def size_word(int apples) -> int {
    word = 0
    choose {
        when apples == 0 { word = 1 }           // the first one that is true, and no other
        when apples < 10 { word = 2 }
        otherwise { word = 3 }
    }
    return word
}

def all_until(int last) -> int {
    total = 0
    count i from 1 to last { total = total + i }
    return total
}
```

```ask
bigger(3, 9)            // 9
size_word(0)            // 1
size_word(5)            // 2
size_word(50)           // 3
all_until(4)            // 10
```

`count i from 1 to 4` gives 1, 2, 3 and 4. `count i below 4` gives 0, 1, 2 and 3. A variable begins to exist when you set it, and it
is gone after the `}`.

**To think about.** `count` decides how far it goes before it begins, so it always ends. `repeat until question { }` can go on forever.
Should a language make you say which of the two you want? Here you do, just by the word you pick.

## 3. Things

A layout says what a thing is made of. That is the same as a form with empty lines.

```tiny
layout gnome {
    vec3 place                                  // three numbers: x, y and z
    int  beers
}

def drunk(gnome who) -> bool { return who.beers > 3 }

def after_party(int beers) -> gnome {
    who = gnome                                 // an empty one: everything is 0
    who.beers = beers
    who.place.y = 1.5
    return who
}

def far(vec3 v) -> float { return root(v.x * v.x + v.y * v.y + v.z * v.z) }
```

```ask
drunk(after_party(5))   // true
after_party(5).place.y  // 1.5
after_party(2).drunk()  // false
far(vec3(3, 4, 0))      // 5
(vec3(1, 2, 3) * 2 + vec3(1, 1, 1)).z       // 7
```

A thing is a value, like a number. If you give it away, the other one has a copy. There are no pointers, so nobody can change your
thing behind your back. `who.drunk()` is only another way to write `drunk(who)`.

**To think about.** Classes put what a thing is and what it can do in one box, and then you need rules for who may open it. Here a file
is the box. It has the layouts, the memory and the functions about one subject, and that is all there is.

## 4. Memory

Questions remember nothing. What stays is in memory, and you say what is there before anything runs:

```tiny
layout orc {
    int  number
    vec3 place
    int  beers
}

memory {
    score = int
    lives = int(3)
    orcs  = room for 100 orc
}

def come(int number) { add orc(number, vec3(0, 0, 0), 0) to orcs }

def party() {
    count i from 1 to 3 { come(i) }
    orcs.beers = orcs.beers + orcs.number       // for all of them
    orcs.beers = 0 where number == 2            // only for some
    score = sum(orcs.beers)
}

def how_many() -> int { return count(orcs) }
def points() -> int { return score * lives }
```

```do
party()
```

```ask
how_many()              // 3
points()                // 12
```

A function without an arrow can change memory. So you see from the outside which ones do.

There is no stack and no heap to think about, and nothing to give back. (Only files, sorting many things, and lists that
nobody knows the length of use the heap of C.) `room for 100 orc` is a row of 100 places, one after the
other. Its address is known before the program runs. `python3 tiny.py GAME` prints where every byte is.

**To think about.** You have to say how many there can be. That feels like a limit, but a computer has one too. Here you meet it as a
clear message, and not as a game that gets slower and then stops.

## 5. What it says, and how it is found

This is the main idea. The code says *what*. Memory says *how it is kept*, and changing that can never change an answer.

```tiny
layout bee {
    int   number
    vec3  place
    float honey
}

memory {
    bees = room for 1000 bee, packed by field, named by number, near by place
}

def fill() { count i below 10 { add bee(i, vec3(as_float(i * i), 0, 0), as_float(i)) to bees } }

def closest_to(float x) -> int {
    number = -1
    find bees as one nearest to vec3(x, 0, 0) { number = one.number }
    return number
}

def honey_of(int who) -> float {
    honey = 0.0
    find bees as one named who { honey = one.honey } otherwise { honey = -1 }
    return honey
}
```

```do
fill()
```

```ask
closest_to(17)          // 4
honey_of(7)             // 7
honey_of(77)            // -1
```

- `packed by field` keeps all places together and all honey together. The processor likes that if you mostly need one of them.
- `named by number` makes a register, so nobody has to look at all bees to find number 7.
- `near by place` makes a map, so the closest one is found without looking at all.

Take all three away, and the answers are the same. It only takes longer. That is also why a computer, or an LLM, may try what is
fastest: it cannot break your game. `python3 evolve.py GAME` does that.

## 6. All at once

A formula in mathematics has no order. "Every bee flies a little to the closest other bee" is true for all of them at the same time.

```tiny
layout bee {
    int   number
    float place
    float before
}

memory { bees = room for 1000 bee }

def fill() { count i below 4 { add bee(i, as_float(i), 0) to bees } }

def fly() {
    each bees as me {
        before = me.place
        find bees as other where number == rest(me.number + 1, 4) { place = other.place }
    }
}

def place_of(int i) -> float { return bees.i.place }
```

```do
fill()
fly()
```

```ask
place_of(0)             // 1
place_of(2)             // 3
place_of(3)             // 0
```

Number 3 looks at number 0, and gets 0, although number 0 has moved already. In `each`, everybody sees the world as it was before. And
everybody can only change himself. So it does not matter who is first, and it runs on all cores without a single word about that.

**To think about.** Most languages begin with one thing after another, and add the rest later, with locks. What if "all at once" is the
ordinary case, and you only say so when the order matters? In tiny those are `each` and `in order`.

Two lists can go along with each other. Number 1 of one comes with number 1 of the other:

```tiny
memory {
    prices  = 3 int
    amounts = 3 int
    total   = int
}
def shop() {
    count i below 3 {
        prices.i = i + 1
        amounts.i = 10
    }
    total = 0
    in order prices as price, amounts as amount { total = total + price * amount }
}
```

```do
shop()
```

```ask
total                   // 60
```

What if one is longer? Stopping at the end of the shortest would be easy, and it would hide a mistake. So the program stops, and says which list has how many.

## 7. Files that talk

A file owns its memory. Everybody can read it, and only the owner changes it. If you want something from another file, you tell it.

```tiny
// main.tiny
def step() {
    together {
        bar.update()
        orcs.update()
    }
}

// bar.tiny
layout order { int beers }
layout empty { int sold }

memory { beers = int(5) }

when told order as it {
    beers = beers - it.beers
    when beers <= 0 { announce empty(5) }
}

def update() { }

// orcs.tiny
memory { angry = bool }

when bar announces empty as it { angry = true }

def update() { when not angry { tell bar order(2) } }
```

```do
step()
step()
```

```ask
bar.beers               // 3
orcs.angry              // false
```

```do
step()
step()
step()
```

```ask
orcs.angry              // true
```

`tell` is for one file: please do this. `announce` is for whoever cares: this happened. A message comes in the next step, so it does not
matter which file is first.

**To think about.** This is what people build by hand with events, signals and observers. It is also how a small operating system works:
programs that own something, and messages between them. So maybe a game and an operating system are the same kind of thing.

### When two things meet

An orc walks into a keg. Is that about orcs or about kegs? It is about both, so it goes in a third file:

```tiny
// main.tiny
def start() {
    orcs.start()
    kegs.start()
}
def turn() {
    together {
        orcs.update()
        rules.update()
    }
}
// orcs.tiny
layout orc { int number
    vec3 place
    int life }
layout ouch { int number
    int amount }
memory { all = room for 10 orc, named by number }
def start() { count i below 3 { add orc(i, vec3(as_float(i) * 10, 0, 0), 9) to all } }
when told ouch as it { all.life = all.life - it.amount named it.number }
def update() { }
// kegs.tiny
layout keg { vec3 place
    int beer }
memory { all = room for 10 keg }
def start() { add keg(vec3(11, 0, 0), 4) to all }
// rules.tiny
when orcs.all as orc meets kegs.all as keg within 1.5 {
    tell orcs ouch(orc.number, strength(keg))
}
def strength(keg it) -> int { return it.beer }
def strength(orc it) -> int { return it.life / 3 }
def update() { }
```

```do
start()
turn()
turn()
```

```ask
orcs.all.0.life         // 9
orcs.all.1.life         // 5
```

Orcs do not know that there are kegs. Take `rules.tiny` away and both still work. `meets nearest` only gives the closest one, and a group can meet itself:
then every pair comes once.

There are two functions called `strength` here. What you give says which one is meant. That is decided before the program runs, so it costs nothing.

**A trap.** A message arrives one step later. If a wolf bites because `rules` saw that he is hungry, `rules` sees it again in the next step, and he bites
twice. So let the one who owns the answer decide: tell the wolf that he *can* bite, and he tells the sheep. We made this mistake twice in one evening.

## 8. Things that take time

```tiny
// main.tiny
constant step = 0.5

def move() { orcs.update() }

// orcs.tiny
memory { mood = int }

story drink(int beers) {
    count i from 1 to beers {
        mood = mood + 1
        wait 0.5                                // seconds
    }
    mood = -1
}

def begin() { mood = 0 }

def update() { when mood == 0 and count(drink) == 0 { drink(2) } }
```

```do
move()
```

```ask
orcs.mood               // 0
count(orcs.drink)       // 1
```

```do
move()
move()
```

```ask
orcs.mood               // 2
```

A story is written like a recipe: do this, wait, do that. While it waits, everything else goes on. A story that runs is one item in
memory. So you can count them, find one, stop one, and save the game in the middle of a sentence.

## 9. How long memory lives

```tiny
// main.tiny
def step() { level.update() }
def over() { level.over() }

// level.tiny
memory { best = int }

memory level {
    orcs  = room for 50 int
    lives = int(3)
}

memory step { seen = room for 10 int }

def update() {
    add 7 to orcs
    add 1 to seen
    lives = lives - 1
    best = best + 1
}

def over() { clear level }
```

```do
step()
step()
```

```ask
level.lives             // 1
count(level.orcs)       // 2
count(level.seen)       // 1
```

```do
over()
```

```ask
level.lives             // 3
count(level.orcs)       // 0
level.best              // 2
```

In C you pick an allocator: one for a level, one for the next few moments. That answers the question "where does this come from?" The
better question may be "how long do I need it?" You say that, and the rest follows. `clear level` is one jump back, not a walk past
every single thing.

**To think about.** A menu and a level are never there together, so they could use the same bytes. The compiler could see that by
itself, or you could say so. That is not built yet.

## 10. Promises

```tiny
def between(float x, float low, float high) -> float {
    expects low <= high
    promises result >= low and result <= high
    when x < low { x = low }
    when x > high { x = high }
    return x
}
```

```ask
between(5, 0, 1)        // 1
between(-5, 0, 1)       // 0
```

A comment can lie. This cannot: while you play, every promise is checked, and `python3 prove.py` looks for a proof that no number in the
world can break it.

A whole file can promise something too, in its contract:

```tiny
// main.tiny
def start() { bank.start() }
def turn(int amount) {
    tell bank pay(amount)
    bank.update()
}
// bank.tiny
contract {
    shows gold
    told pay
    promises gold >= 0 and gold <= 1000
}
layout pay { int amount }
memory { gold = int(5) }
when told pay as it { when it.amount > 0 and it.amount < 100 and gold < 900 { gold = gold + it.amount } }
def start() { }
def update() { }
```

```do
start()
turn(20)
turn(-20)
```

```ask
bank.gold               // 25
```

Others can use only what it `shows`. It understands only what it says after `told`. If the code does something else, it does not compile, so a contract is never
old. `python3 contract.py GAME` prints them for all files: a whole game on one page, also if nobody wrote a contract yet.

And the promise can be proven. Only `bank` can change the memory of `bank`, so nobody has to look at the rest of the game. Try it without
`it.amount > 0`: `prove.py` shows a number that breaks it.

## 11. Moving in three dimensions

A `mat4` says where something is and how it stands. Its columns have names: `right`, `up`, `back` and `place`.

```tiny
use space

def hand_of(vec3 body, float turns) -> vec3 {
    gnome = space.moved(body) * space.turned(vec3(0, 1, 0), turns)
    arm = gnome * space.moved(vec3(1, 0, 0))    // one to his right
    return arm.place
}

def same_number(mat4 m) -> bool { return m.3.0 == m.place.x }
```

```ask
hand_of(vec3(5, 0, 0), 0).x         // 6
hand_of(vec3(5, 0, 0), 0.5).x       // 4
same_number(space.moved(vec3(8, 0, 0)))     // true
```

A turn is a whole turn: 0.5 is half around. The hand comes along with the gnome, because it is made as `gnome * something`.

`examples/village` is a whole game made like this, and `examples/learn` uses only what is in parts 1 to 6 to build a network that learns.

## 12. Down to the machine

Nothing here is far from what the processor does. A layout is bytes after each other. A group is an array, or one array for each field.
`each` is a loop, cut in pieces for the cores. You can look at every step:

    python3 tiny.py examples/village        the bytes, and the C, in build/village.c
    python3 machine.py examples/village orcs:49     the instructions of one line, and what goes to the system
    python3 report.py examples/crates       which line takes how long, and which memory it waits for

And if something is still too slow, there is a door: `outside` calls C, and so also anything you tuned by hand.

Why is one line fast and another slow? `python3 lessons.py` lets you guess first, and then measures it on your own computer. It is about C as much as about tiny.

## 13. Read a game

    python3 read.py examples/meadow 60

That plays 60 seconds without a window, and writes down what happens: "A wolf bites sheep 29." A layout can say how it is told:

```tiny
layout bitten { says "a wolf bites sheep {number}"
    int number }
def wound(bitten it) -> int { return it.number }
```

```ask
wound(bitten(3))        // 3
```

Moves are lines with a time, like `2 tell gnomes send(chops, 60, vec3(5, 0, 12))`. So a person, or an AI, can play by reading and writing.
