# How Plexi works

This goes from the first number to a game in 3D. You do not have to know how to program. Every example in here is really run by
`python/tests/test_tutorial.py`, and every answer behind `//` is checked. So if this text is wrong, a test fails.

Each part begins with what it is for. Many have a **To think about**: what we chose, what that costs, and what could still be different.
And each ends with **Take with you**: what is still true when you write C, Python, Rust or anything else tomorrow.

## 1. A question

*For everything that you want to know. Most of a program can be questions, and those are the easy part: you can try one without the rest.*

A recipe says what goes in and what comes out. So does this:

```plexi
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

A number can say how big it is and what it is, the way an engineer writes it: `100k` is 100000 and `4.7u` is 0.0000047, a letter straight on the number. A unit is a word of its own after a space:

```plexi
def braking(float speed m/s) -> float m { return speed * speed / (2 * 7 m/s2) }

def in_kmh(float speed m/s) -> float { return speed in km/h }
```

```ask
braking(100 km/h)       // 55.1146
in_kmh(10 m/s)          // 36
braking(100k m/h)       // 55.1146
```

The units are there to be checked: `braking(3 kg)` is a mistake before anything runs, and so is `speed + 2 m`. What runs is a plain number in metres and seconds, so `100 km/h` is 27.78. Where nobody wrote a unit, nothing is checked.
`m` and `T` are units too, so they are never glued to a number: `10 m` is ten metres, and `10m` is a mistake that says both ways it could be meant.

How much does an answer change, if what goes in changes a little? Ask it the way it is written on paper:

```plexi
def cost(float damper) -> float { return damper * damper + 1 / damper }
```

```ask
d cost(3) / d damper        // 5.88889
d2 cost(3) / d damper2      // 2.07407
```

`d cost(3) / d damper` is the slope of cost at 3, by its input called damper, and `d2` with a 2 behind the name is the slope of the slope. The compiler works it out from the function itself, exactly, not with a small step. How fast something changes in time is written the same way, `d place / dt = speed`, in an `each` that takes steps of time (REFERENCE.md, *How fast it changes*).

**Take with you.** Keep what you ask apart from what you change. A function that only answers can be tried, moved, kept and run on another core, in every language. Look at your own code: which functions could be like that, and are not?

## 2. When, and how often

*For answers that depend on something, and for work that is done more than once.*

```plexi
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

**Take with you.** If you know how often, say how often. A loop with a clear end cannot hang, and both the reader and the compiler know more.

## 3. Things

*For numbers that belong together. A place is three numbers, and nobody wants to give them away one by one.*

A layout says what a thing is made of. That is the same as a form with empty lines.

```plexi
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

**Take with you.** Copy small things. In most languages, two names for one thing is where the hard mistakes live. And a copy of 16 bytes is often quicker than going to look for the original.

## 4. Memory

*For what has to be there in the next moment. This is the only place where anything stays.*

Questions remember nothing. What stays is in memory, and you say what is there before anything runs:

```plexi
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
other. Its address is known before the program runs. `./plexi layout GAME` prints where every byte is.

**To think about.** You have to say how many there can be. That feels like a limit, but a computer has one too. Here you meet it as a
clear message, and not as a game that gets slower and then stops.

**Take with you.** Ask of every list: how many can there be, really? If you know, ask for all of it once, at the start. That is quicker, it can never run out halfway, and you find out on the first day and not on the last.

A board, a picture or a table of numbers has lines and places. Say both sizes, and give both numbers:

```plexi
memory {
    board = 3 by 3 int
}

def play(int line, int place, int who) { board.line.place = who }

def full_line(int who) -> bool {
    found = false
    count l below 3 { when board.l.0 == who and board.l.1 == who and board.l.2 == who { found = true } }
    return found
}

def right_of(int line, int place) -> int { return board.line.(place + 1) }
```

```do
play(1, 0, 2)
play(1, 1, 2)
play(1, 2, 2)
```

```ask
full_line(2)            // true
right_of(1, 0)          // 2
```

`board.line.(place + 1)`: maths after a dot goes in `( )`. `right_of(1, 2)` stops, and says that a line has no place 3. In memory the board is still one row of
9, line after line, so it costs nothing to have two numbers.

## 5. What it says, and how it is found

*For speed. First make it right, and then say how it is kept. Nothing else has to change.*

This is the main idea. The code says *what*. Memory says *how it is kept*, and changing that can never change an answer.

```plexi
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
fastest: it cannot break your game. `./plexi evolve GAME` does that.

**Take with you.** Memory is slow and the processor is not, so what lies next to what matters more than how clever the code is. In C, C++ or Rust, try one array for each field when a loop only looks at one of them. In Python, that is what numpy does.

## 6. All at once

*For worlds in which much happens at the same moment. And for all the cores of your computer, that mostly do nothing.*

A formula in mathematics has no order. "Every bee flies a little to the closest other bee" is true for all of them at the same time.

```plexi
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
ordinary case, and you only say so when the order matters? In Plexi those are `each` and `in order`.

Two lists can go along with each other. Number 1 of one comes with number 1 of the other:

```plexi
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

**Take with you.** Read the old world, write the new one. With two copies nobody needs a lock, in any language. It also takes away the kind of mistake that you only see on Tuesdays.

## 7. Files that talk

*For programs that are too big to keep in your head. You only have to know one file, and what it says to others.*

A file owns its memory. Everybody can read it, and only the owner changes it. If you want something from another file, you tell it.

```plexi
// main.plexi
def step() {
    together {
        bar.update()
        orcs.update()
    }
}

// bar.plexi
layout order { int beers }
layout empty { int sold }

memory { beers = int(5) }

when told order as it {
    beers = beers - it.beers
    when beers <= 0 { announce empty(5) }
}

def update() { }

// orcs.plexi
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

```plexi
// main.plexi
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
// orcs.plexi
layout orc { int number
    vec3 place
    int life }
layout ouch { int number
    int amount }
memory { all = room for 10 orc, named by number }
def start() { count i below 3 { add orc(i, vec3(as_float(i) * 10, 0, 0), 9) to all } }
when told ouch as it { all.life = all.life - it.amount named it.number }
def update() { }
// kegs.plexi
layout keg { vec3 place
    int beer }
memory { all = room for 10 keg }
def start() { add keg(vec3(11, 0, 0), 4) to all }
// rules.plexi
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

Orcs do not know that there are kegs. Take `rules.plexi` away and both still work. `meets nearest` only gives the closest one, and a group can meet itself:
then every pair comes once.

There are two functions called `strength` here. What you give says which one is meant. That is decided before the program runs, so it costs nothing.

**A trap.** A message arrives one step later. If a wolf bites because `rules` saw that he is hungry, `rules` sees it again in the next step, and he bites
twice. So let the one who owns the answer decide: tell the wolf that he *can* bite, and he tells the sheep. We made this mistake twice in one evening.

**Take with you.** Everything has one owner. If only one piece of code can change something, you know where to look when it is wrong. And if messages arrive at a fixed moment, it does not matter who was first.

### Lending memory for a moment

Sometimes the owner wants help: a package that fills a table, reads a file into it, or makes it begin again. The owner says so with `into`:

```plexi
// main.plexi
memory { weights = 4 float }
def start() { tools.fill(into weights, 0.5) }

// tools.plexi
def fill(many float table, float v) {
    each table as me at i { me = v * as_float(i) }
}
```

```do
start()
```

```ask
weights.3               // 1.5
```

Without `into`, `fill` could only look at it, and the compiler says what to add. The compiler makes a version of `fill` for `weights` alone,
so it still knows every line that can change `weights`: it is as if main wrote them itself. A package that says `use json` may also let `json`
change its own memory, the way `tensors` lets `json` read the list in front of the weights.

### Giving a function, a file or a layout

A function can be given another function, by its name, and use it as its own:

```plexi
// main.plexi
def half(float x) -> float { return x / 2 }
def square(float x) -> float { return x * x }
def start() { }

// tools.plexi
def twice(def f, float x) -> float { return f(f(x)) }
```

```ask
tools.twice(half, 12.0)      // 3
tools.twice(square, 3.0)     // 81
```

`def f` says that `twice` is given a function, and calls it `f`. Nothing points anywhere: for each function that a call gives, the compiler
writes a copy of `twice` with that name in the place of `f`, and the call goes to that copy. So the compiler still sees every line, and
whatever `half` may or may not do, it sees there too. The same works with `file world`, to say which file to look at (`world.seen`), and with
`layout thing`, for groups of any layout (`many thing all`). `packages/sorting` sorts by an order that you give, and `energy.leap` moves
anything that you only give the energy of.

## 8. Things that take time

*For everything that is a series of moments: opening a door, a fight between two orcs, a talk with an innkeeper.*

```plexi
// main.plexi
constant step = 0.5

def move() { orcs.update() }

// orcs.plexi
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

**Take with you.** If you have a variable called `state` and a big `switch`, you are writing a story by hand. Many languages have something for that: `async`, generators, coroutines. If yours can also save one halfway, use it.

## 9. How long memory lives

*For things that end: a level, a round, one step.*

```plexi
// main.plexi
def step() { level.update() }
def over() { level.over() }

// level.plexi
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

**Take with you.** Put together what ends together, and then throw it away in one go. In C that is called an arena, and it is most of what you need instead of `free`.

## 10. Promises

*For what has to be true, always. You write it once, where you can see it, and the computer watches.*

```plexi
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

A comment can lie. This cannot: while you play, every promise is checked, and `./plexi prove` looks for a proof that no number in the
world can break it.

A whole file can promise something too, in its contract:

```plexi
// main.plexi
def start() { bank.start() }
def turn(int amount) {
    tell bank pay(amount)
    bank.update()
}
// bank.plexi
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
old. `./plexi contract GAME` prints them for all files: a whole game on one page, also if nobody wrote a contract yet.

And the promise can be proven. Only `bank` can change the memory of `bank`, so nobody has to look at the rest of the game. Try it without
`it.amount > 0`: `python/prove.py` shows a number that breaks it.

**Take with you.** Write what you expect as an `assert`, at the top of the function. It costs a line, and it finds the mistake where it is made, and not an hour later somewhere else.

## 11. Moving in three dimensions

*For games in 3D, and for everything that hangs on something else: a hand on an arm, a moon around a planet.*

A `mat4` says where something is and how it stands. Its columns have names: `right`, `up`, `back` and `place`.

```plexi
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

`examples/village` is a whole game made like this, and `examples/learn` uses what is in parts 1 to 6 to build a network that learns, and one line of REFERENCE.md (how much each weight matters) to make it learn.

**Take with you.** Every engine does it with this same matrix. If something stands in the wrong place, look at the four columns: they are just three directions and a place.

## 12. Down to the machine

*For the day when it is too slow, or when you just want to know.*

Nothing here is far from what the processor does. A layout is bytes after each other. A group is an array, or one array for each field.
`each` is a loop, cut in pieces for the cores. You can look at every step:

    ./plexi layout examples/village        the bytes, and the C, in build/village.c
    ./plexi machine examples/village orcs:49     the instructions of one line, and what goes to the system
    ./plexi report examples/crates       which line takes how long, and which memory it waits for

And if something is still too slow, there is a door: `outside` calls C, and so also anything you tuned by hand.

Why is one line fast and another slow? `./plexi lessons` lets you guess first, and then measures it on your own computer. It is about C as much as about Plexi.

**Take with you.** Measure first. Everybody guesses wrong about what is slow, and we did too, many times: see [Learned](LEARNED.md).

## 13. Rules in a table

*For everything that is a list of facts: what an animation does next, what a weapon costs, which wall is where. Facts are easier to read, to change and to check than code.*

```plexi
constant can_open  = bit(0)
constant can_burn  = bit(1)

layout state {
    int wait                                    // this many steps
    int next                                    // and then this row
    int can
}

table states of state {
    asleep = 3, awake, 0
    awake  = 1, angry, can_open
    angry  = 2, asleep, can_open with can_burn
}

memory {
    now  = int
    left = int
}

def step() {
    at = now
    left = left - 1
    when left < 0 {
        row = states.at.next
        now = row
        left = states.row.wait
    }
}

def burns(int which) -> bool { return states.which.can has can_burn }
```

```ask
states.angry.wait       // 2
burns(awake)            // false
burns(angry)            // true
```

```do
step()
step()
step()
```

```ask
now                     // 2
now == angry            // true
```

A table is there before the program begins, and it never changes. The name of a row is its number, so one row can speak of another. `bit(1)` is one switch out
of 32 in a single int, `with` puts switches together, and `has` asks for them.

**To think about.** Doom keeps all its monsters like this: one long table of states, and a few lines of code that walk through it. The table is the game, and
the code is only the clock. When is a table better than code, and when does it become a bad language of its own?

**Take with you.** Before you write the fifth `if` that looks like the other four, make a table. It works in every language. In C it is a `static const` array.

## 14. What is in a file

*For everything that somebody else made: a level, a picture, a sound, a message. And for your own files, if others have to read them.*

A file is a row of bytes, and nothing in it says what they mean. So say it once:

```plexi
file layout head {
    4 byte magic = "SHOP"       // it has to be this, or it is another kind of file
    int version = 2
    int long                    // how many bytes of beer come next
}
file layout beer {
    ushort price                // 2 bytes, 0 to 65,535
    short  warm                 // 2 bytes, and it can be below 0
    skip   2                    // nobody knows what is in there
}

memory { bytes = room for 1000 byte }

def write_it() {
    add head(0, 2, 12) as head to bytes
    add beer(350, 4) as beer to bytes
    add beer(275, -2) as beer to bytes
}

def total() -> int {
    top = read head from bytes at 0
    sum_yet = 0
    in order beer from bytes at 12 for top.long as it { sum_yet = sum_yet + it.price }
    return sum_yet
}

def how_warm(int which) -> int {
    it = read beer number which from bytes at 12
    return it.warm
}
```

```do
write_it()
```

```ask
count(bytes)            // 24
total()                 // 625
how_warm(1)             // -2
```

What you read is an ordinary value. There is no counting of bytes anywhere, so nobody can count wrong. If the file ends too early, or begins with other letters, the program stops and says what is
wrong. Also when all other checks are off, because a file comes from outside, and you never know who made it.

A file that people read is made in one line, and the numbers go between `${ }`. `${price, 2}` has two digits behind the point:

```plexi
memory { out = room for 100 byte }

def tell(int beers, float price) { add "${beers} beers cost ${price * as_float(beers), 2}", newline to out }
```

```do
tell(3, 2.5)
```

```ask
count(out)              // 18
```

That is `3 beers cost 7.50` and a newline. The compiler writes it out as the adds that were there already, so it costs nothing new. `stop why` stops with what is in
`why`, made the same way.

**To think about.** Quake keeps its levels like this too, and so do pictures and sounds. The file looks like memory, so reading is only looking. What do you lose, against a file that people can read, like JSON? And who should
decide what happens if version 3 comes?

**Take with you.** Write down in one place how a file looks, and let one piece of code read it by that. In Python there is `struct`, in Rust `zerocopy`. In C a `struct` can lie on top of the bytes, but mind the gaps that the compiler
puts in, and always look first if the file is long enough.

Data to learn from is the same: `packages/data` reads only the part in front of MNIST or NumPy files, and says where the numbers begin. Then `load ... after data.after` puts them in memory as
they are. Which row comes when is a function, `data.batch_row(part, step, size, i)`, and not a list: see `examples/digits`.

## 15. Read a game

*For everyone who cannot see the screen: a test, a computer that plays, or a person who only reads.*

    ./plexi read examples/meadow 60

That plays 60 seconds without a window, and writes down what happens: "A wolf bites sheep 29." A layout can say how it is told:

```plexi
layout bitten { says "a wolf bites sheep {number}"
    int number }
def wound(bitten it) -> int { return it.number }
```

```ask
wound(bitten(3))        // 3
```

Moves are lines with a time, like `2 tell gnomes send(chops, 60, vec3(5, 0, 12))`. So a person, or an AI, can play by reading and writing.

**Take with you.** If a program can say in words what happened, you can test it, search in it, and ask somebody for help. A line in a log that says what it means is worth more than a hundred numbers.
