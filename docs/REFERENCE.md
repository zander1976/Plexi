# Reference

**All ideas on one page, and which of them work: [VISION.md](VISION.md).**

A first version of the language, to test one idea: code says *what*, the memory
declaration says *where*, and changing *where* cannot change the answer.

    ./plexi play examples/swarm.plexi    play a small game
    ./plexi play examples/orcs          orcs drink and go crazy, gnomes build things that explode
    ./plexi play examples/keg           keep orcs away from the beer, and paint your own maps
    ./plexi play examples/village       gnomes chop trees and build a village in real 3D, and orcs come
    ./plexi play examples/duel          start it twice: two gnomes, two players, one network
    ./plexi play examples/learn         a small network learns to paint a gnome, while you watch
    ./plexi run examples/gates          AND, OR and XOR, the smallest networks there are
    ./plexi run examples/tictactoe      perfect play found twice, and two learners that play themselves until nobody can beat them
    ./plexi play examples/jam           cars, and three of the same drive away
    ./plexi play examples/writer        a small language model learns to write plexi, and you look in its head
    ./plexi play examples/ride          a car on a bad road, and 120 dampers that try to be the best
    ./plexi play examples/pole          a pole on a cart, a controller that keeps it up, and a map of all the others
    ./plexi run examples/lqr            the same pole the engineer's way: a model from the compiler's slopes, LQR, and a Kalman filter through noisy sensors
    ./plexi run examples/lab            4096 poles on carts and 4096 cars on a road learn by playing, with the compiler's slopes
    ./plexi play examples/flag          a flag in the wind: 960 points that pull each other
    ./plexi play examples/galaxy        twenty thousand stars that all pull each other, on the GPU
    ./plexi play examples/fireflies     six thousand of them, all following each other
    ./plexi play examples/crates        ten thousand crates, a plough, and space to blast them
    ./plexi play examples/fireworks     a show that counts to midnight: shells, stars and smoke with real physics, and our dog. T: midnight in 90 s
    ./plexi play examples/pong          play pong, with crates and levels, in nine small files
    ./plexi run examples/chip           one network on the cores, the GPU and the NPU
    ./plexi run examples/five           one network in five ways: 32 bits, 16, 8, only -1/0/1, and only gates
    ./plexi run examples/tune           a network learns the digits, then only two thin tables (LoRA) learn them turned
    ./plexi run examples/search how do I fine-tune a model    the 5 paragraphs of docs/ that mean the most the same, by a model of sentences in Plexi
    ./plexi run examples/assignment     a conv net learns the digits as in a course: more pictures, early stopping, and a report with curves and a confusion matrix
    ./plexi run examples/mend           a Kalman filter, and a small net that learns only what it gets wrong
    ./plexi run examples/light          a picture made of rays: glass, mirrors and a sunflower of 1,500 balls, the same on the cores and the GPU
    ./plexi run examples/survey         not a game: read a table, count, and say what came out
    ./plexi run examples/pole           a game (it has listen, stepped or draw) is not run: it says to play it, ./plexi play examples/pole
    ./plexi run examples/bayes          what you thought and what you saw: a coin, a test, naive Bayes, and a line with how sure it is
    ./plexi run examples/brake          how far a car goes before it stops: physics with three unknowns, found from 40 made-up stops by Gauss-Newton, with error bars
    ./plexi layout examples/enemy.plexi    write C to build/ and print the memory layout
    ./plexi measure                     compare with handwritten C, 10,000 enemies
    ./plexi measure 1000000             the same with a million
    ./plexi test tutorial               is everything in TUTORIAL.md true?
    ./plexi test language               check the language rules
    ./plexi test lexer                  compare the lexer written in plexi with the Python one
    ./plexi prove examples/crates       do functions keep what they promise, whatever goes in?
    ./plexi lessons                     how a computer really works: guess, measure, and why
    ./plexi read examples/meadow 60     a game as a story, and play it by writing moves
    ./plexi contract examples/village   what is between the files, on one page
    ./plexi machine examples/village    what goes to the system, and the instructions for each line
    ./plexi test prove                  does the prover calculate like the real program?
    ./plexi report examples/crates      where does the time go, and why?
    ./plexi test report                 does the report count what really happens?
    ./plexi contest sort                programs that write themselves compete under one contract. Also: way, pull
    ./plexi contest team                three jobs at the same moment: which ways work well together?
    ./plexi test contest                does every one of them keep the contract?
    ./plexi test writer                 does the language model learn the right thing?
    python3 bench/gpu.py                   one core, all cores or the GPU: which is fastest for what?
    ./plexi test gpu                    does the GPU give the same bits as the cores?
    python3 bench/threads.py               see when running files at the same time helps
    python3 bench/crates.py                how fast a heap of crates moves, next to handwritten C
    ./plexi test live                   change a game while it runs, and break it on purpose
    ./plexi web examples/jam            make one web page of a game, for phones, friends and cars
    ./plexi test web                    the game on that page is the same, to the last bit
    ./plexi evolve packages/crowd/example   find what fits a game best
    ./plexi package                     add packages, and see if they do what they say
    ./plexi test evolve                 finding the best never changes the game
    ./plexi test package                wrong ways are found
    ./plexi test game                   the games play out the same in both packings

Needs Python 3 and gcc or clang, on Linux or macOS. Proofs need z3, see `python/prove.py`. The older games need SDL2. Village, keg, jam, orcs, fireflies and learn need nothing else on a Mac, and elsewhere raylib. `python/measure.py` also counts cache
misses if valgrind is installed. `SELFHOST.md` tells how far Plexi in Plexi is: compiler, slow machine
and WebAssembly writer are all in Plexi and make themselves. The C writer also makes whole games: `examples/cellar` and `examples/quake`.
`TUTORIAL.md` explains the language from the beginning, and `python/tests/test_tutorial.py` checks every example in it.
`LEARNED.md` is what building games taught us, and what hurts most.

## In your editor

`./plexi editor zed` makes the extension for Zed, and `./plexi server` works with every editor that can use a language server: see [editors/README.md](../editors/README.md).
It asks the compiler, so it knows the whole language and all files of your game. Point at a name to see what it is. For memory that is also how many bytes, who can change it and who reads it.
To give something another name, it changes all files, and then looks with the compiler if it is still a good program. If not, it does nothing and says why.

`./plexi check GAME` shows the same mistakes: all of them, with the place in the line.

    main.plexi, line 11: unknown name 'speeed'. Did you mean 'speed'?

            sped = speeed + 1
                   ^^^^^^

## What each part is

What it is, what it is meant for, and what you can take with you to any other language. The long version of the last column is in [Thinking](THINKING.md).

| part | what it is | meant for | take with you |
|---|---|---|---|
| More than one file | A file owns its memory and its functions | programs that are too big for one head | only one piece of code changes a thing. All others ask |
| Files run by themselves | The clock of a game, made for you | not writing the same loop in every game | equal steps of time. Then a slow computer gives the same game |
| Messages | A layout on its way to another file | changing what is not yours | let messages arrive at a fixed moment, and nobody has to be first |
| Keep everything on a tape | All that came in, written down | finding a mistake that happens once a week | if all input goes through one door, you can play any day again |
| With somebody else | The same game on two computers | two players | send what people press, and not where everything is. That needs the same answer everywhere |
| Stories | Code that waits, and is a row in memory while it does | everything that takes longer than one moment | do not build a machine of states by hand if your language has `async` |
| Each | All rows at once, and each only changes itself | worlds, and many cores | read the old, write the new, and you need no lock |
| Bits and tables (in Rules) | Facts and switches as data | animations, weapons, maps | a table is easier to check than ten `if`s |
| An agent with tools | A language model that thinks, asks a tool and goes on (ReAct) | answers that need sums or the docs | stop the model at the end of its Action, and never let it write the Observation |
| On the GPU | The same `each`, on thousands of small cores | a hundred thousand of something | the trip there and back costs more than small work |
| At the same time | `together`, for files | using all cores without thinking of them | copy what others look at, and then let everybody go |
| Touching | Who is close to whom, found quickly | bodies that bump | put things in a grid by place. Do not compare everybody with everybody |
| Names that last | A number for a thing, also when rows move | "the orc that hit me" | keep a name, not a pointer. A name can say that it is gone |
| Outside | The door to C | windows, sound, network, and code that you tuned | keep the door small, and all that comes in can be on a tape |
| Packages, and more than one way to do something | A folder somebody else can use, and which way is best for you | not making everything yourself | say what you want, and let the way be a choice |
| Contests, and more than one way to win | Many ways under one contract, measured | finding out what is really quick | there is no best. There is quickest, smallest, and least work |
| The slow machine | A processor that counts, and a cache you can look into | seeing why a line is slow | most of the time is waiting for memory |
| Promises | What has to be true, checked while you play, and proven if possible | mistakes that you cannot see | an `assert` at the place where it goes wrong saves an evening |
| When two things meet | A rule in a third file, about two others | wolves and sheep that do not know each other | what is about two things belongs to neither |
| The report | What each line costs, and which memory it waits for | the day it is too slow | measure before you change something |
| How things look in a file | Bytes that somebody else made, with names | levels, pictures, sounds, messages | say in one place how it looks, and never trust how long it is |
| How long memory lives | Memory for a level, a step, or for ever | everything that ends | what ends together lives together |

## Change a game while you play it

    ./plexi play examples/crates            play, and edit the files meanwhile
    ./plexi play examples/crates release    the fastest version, in build/release, to keep or give away

Save a file and the game goes on with it after about 0.2 seconds. That is a quick build. A good one takes
over a moment later. Nothing is interpreted, and both give exactly the same answers.

- All memory moves along by name. A new field is 0. A renamed one is a new one.
- `start()` is not done again, so what it sets stays as it was. Press R to start over.
- With a mistake in the code, the old version keeps running. The mistake is in the terminal and in the title.
- If the game stops or is stuck, change something. It goes on in a new window, from at most a second before.

`python/live.py` watches and builds. The window (`host/sdl.c`) only knows the game through `host/game.h`, so the game
can be replaced while the window stays open. `python/tests/test_live.py` tests all this without a window.

## Games

A game never calls the screen or keyboard. It owns `controls`, `boxes` and `score` in memory, and has
`start()` and `update(float dt)`. `host/sdl.c` fills `controls` before each update and draws `boxes`
after it. So a game can run without a window, and a test can replay it exactly.

Things tell each other what happened by leaving messages in memory. In `examples/pong`, physics moves every
body and writes `touches`: who I am, who I met, what it does to me. Then each rule goes through `touches`
and reacts to what it cares about. A new rule never means changing physics or another rule.

## How it works

text -> `lexer` -> tokens -> `parser` -> tree -> `checker` -> meaning -> `together` -> meaning -> `emit_c` -> C

Each step is one file. Only `emit_c.py` knows about packing. For memory `on gpu`, `emit_gpu.py` writes the same meaning once more for the GPU, and `host/gpu.m` runs it. `promises.c`, `files.c`, `everything.c`, `matrix.c`, `names.c`, `near.c`, `order.c`, `threads.c`, `each.c` and
`touching.c` are put in front of
programs that need them. `bench/` holds the handwritten C.

`python/compiler/middle.py` writes the same meaning as flat text, one small step on each line, and `python/vm.py` runs that. See [the slow machine](#the-slow-machine).

## More than one file

A program is one file, or a folder with a `main.plexi`. `examples/pong` shows how it is meant to be used.

- Memory, functions and constants belong to their file. From another file, write `physics.touches`. A file's own names come first:
  main can have a function `system_begin` next to `system.begin`, a package can have a function `number` while main has a layout `number`,
  and a function can have the name of memory of its file (`times()` next to `times`), because a call always has `(` behind it.
  A constant can have the name of a file: `numbers` is the constant, `numbers.between` the file.
- Everyone can read memory. Only the file it belongs to can change it, or a function it gives it to with `into` (see below).
- A function with `->` can be called from anywhere. One that changes memory can be called from its own file, from main,
  and from a file that says `use` for it: `tensors` says `use json`, and lets `json` read the list in front of the weights.
  While files run `together`, each turn still changes only its own memory, so there that is not allowed, and the compiler says so.
- A function that changes memory can give something back too, if it says so: `def take_bits(int n) changes -> int { ... }`. Its call is the whole right side of a line of its own:
  `n = take_bits(3)`, `row.x = take_bits(8)`. Everywhere else it is refused: in more maths, a `where`, an `each`, a promise, a slope, a sum, in another call, behind `return`, or alone.
  So a function with only `->` still never changes memory. Who may call it is the same as for any function that changes memory, and it may ask what is outside, like a clock.
  What it gives back goes through memory of its file, which `./plexi layout` shows as `take_bits_gives_`. Two of one name have to give back the same type. Both compilers.
- A file's own layout comes first, and `physics.spring` is the one of another file, also as a type: `bends = 20 physics.spring`, `def force(physics.spring it) -> physics.spring`,
  `physics.spring(2)`. If only one file has a `spring`, its bare name is enough everywhere. If two other files have one, a bare `spring` is refused, and the message says to write which.
  So main can have a layout, function or memory `spring` next to the layout of `packages/physics`. Not with a dot yet: `physics.spring` alone as one where all is 0, and two file layouts with one name.
  A layout that goes to C, in `outside`, keeps its name, so two files cannot both give a `spring` to C. Both compilers.
- A constant belongs to its file, like memory: `size` is the one of this file, or else the only one there is. If two other files have one, say which: `level.size`.
- A constant can also be a color or a point made of plain numbers: `constant sky = vec3(0.1, 0.1, 0.2)`, or `vec4`. `sky.z` is one of them.
- A constant can be worked out from numbers and the constants above it in its file, with `+ - * /` and `( )`: `constant step = 1.0 / 60`, `constant small_step = step / 4`,
  `constant dots = 1920 * 1080`. It is done exactly, so `1.0 / 3 * 3` is 1.0, and what comes out is written with 15 digits that count: the nearest float, and next to a double the
  first 15 digits and not its last bit. Between whole numbers `/` has to come out even: `1 / 60` is refused, and says to write `1.0 / 60`. Not yet: constants of other files, `bit(4) + 1` in one line (give the bit a name first), numbers with a
  unit or a size letter (`2.6 m`, `100k`), and `constant pictures.most_dots = ...` in main for one that is worked out. Both compilers.
- `leave`, alone on its line, goes out of the `count`, `repeat` or `in order` that it stands in: `when xs.i == 9 { leave }`. It is the last line before its `}`. A `when` or a `find` in between does not matter.
  Not in an `each` itself (all rows go at once), not in `in order touching`, and not yet in a story or in what a net learns from. Everywhere else `leave` is a name like any other. Both compilers.
- A constant can be a text: `constant dog = "dog"`, and `constant pet = dog` below it. It works wherever a text in quotes works: given to a function, compared, in a table, `add dog to out`,
  `add "a ", dog, "!" to out`, `save out to dog`, `load xs from dog`, `stop dog`, and from another file as `names.dog`. A `${ }` is for numbers, so `"${dog}"` is refused, and so is a `${ }` in the
  constant itself. When something in this file, or a field of any layout, is called `dog` too, a `dog` of another file needs its file in front. Both compilers.
- A constant can be `true` or `false`: `constant varied = false` is a switch at the top of a file, for `when varied { ... }`. Both compilers.

## Files run by themselves

Nobody has to write the loop of a game. If main has no `update(float dt)`, each file with an `update()` gets its turn, 60 times
a second, all together. A `start()` runs once. Main only says what is special about this game, and may leave out all of it:

    def listen() { }     before the steps of a frame: what does the player do?
    def stepped() { }    after each step
    def draw() { }       after the steps: show it

`main.ticks` counts the steps, and `constant step` is how many seconds one takes. If main has its own `update(float dt)`, or
something calls the `update()` of a file, then nothing happens by itself. See `python/compiler/clock.py`.

## Messages

Ask a question and you get the answer right away: read `physics.bodies`, or call a function with `->`.
To change something in another file, send a message. A message is just a layout.

    tell physics jump(is_ball, 0, middle)           one file, please do this
    announce goal(left_side, is_ball)               anyone who cares, this happened

    when told jump as it { ... }
    when points announces goal as it where kind == is_ball { ... }

- `update()` is the turn of a file. Its messages are handled first, one kind at a time in the order they
  are written in the file. Then the rest of `update` runs. Emptying mailboxes and old news is automatic.
- main must give every file that uses messages its turn in exactly one place.
- Telling a file something it does not understand is an error before the program runs.
- 1000 messages of one kind can wait. One more stops the program and says which mailbox is full.
- Told in one step, handled in the next, if the files run together.
- News that nobody has read yet disappears at the next turn of the one who announced it. So give everyone
  a turn every step. The compiler cannot check that, `python/tests/test_game.py` does for pong.
- `boxes = inbox for 3000 box` is a mailbox you read yourself. The host uses one to draw.

### What comes in is a message too

    use input
    def listen() { input.listen() }                                         // in main, once in a frame

    when input announces pressed as it where key == key_space { jump() }    // in any file that cares

Keys and clicks come in at one place, and become news. News that comes between two steps waits for the next one, so a key is never missed and never counts twice.
A file can only announce things in its own turn. There is one exception: main can let it do that before the step, if that file has its turn inside `together` (which is so when files run by themselves).

## Keep everything on a tape

    ./plexi play examples/keg record my.tape         play, and keep everything that comes in
    ./plexi play examples/keg watch my.tape          the same again
    ./plexi play examples/keg replay my.tape         the same without a window, as fast as it can

    a frame takes 63.46 microseconds, 64.58 on average, and 1 in 100 takes more than 119.92
    tape: 1201 frames, all the same

A game does not have to do anything for this. A program in Plexi has only a few doors: what is `outside`, files, the buttons and how long a frame took. The compiler knows all of them, so
it can write down every answer. Give the same answers again, and the same things happen, to the last bit, also with many cores and the GPU.

- Change the program, and play the tape again: `different from frame 812 on: orcs`. So you can make something faster and *know* that it still does the same, in a game that somebody really played.
- A game that stopped with an error stops again at the same place, as often as you like.
- The tape has the files in it that were read, and playing it never changes yours.
- A program that asks things in another order still understands the tape. What the tape does not know becomes 0, and it says how often.
- How memory is packed does not matter. A new or other field does: then that memory is different from the start.

## With somebody else

    use duet                                            // examples/duel has all of it, in three small files

`packages/net` sends small messages to one other computer. `packages/duet` makes a game for two of that: both run the whole game, and only tell each other which buttons they press. That works because
Plexi gives the same answer to the same question everywhere. The tape works with it too, so you can play a game for two again, alone.
It was tried with two programs on one Mac, over a line that lost one in three messages. Two different computers were not tried yet. Nothing is secret, and there is no way through a router.

## Stories

A story is a function that takes time:

```
story drink(int who) {
    orcs.mood = drinking named who
    wait 2                                          // seconds
    take 0.5 as far { orcs.tilt = far named who }   // every step for half a second, and far goes from 0 to 1
    wait until count(beers) > 0
    wait sing(who)                                  // until that story is over
}
...
drink(it.number)                                    // begins one, and does not wait for it
```

There is no thread and no hidden stack. A story that is running is one item in a group with its name. So `count(drink)`
says how many there are, `find drink as it where who == 7` finds one, `remove drink where who == 7` stops it, and
`save everything` saves it in the middle of a sentence. In `examples/jam`, "wait until all cars have stopped" is
`count(slide) == 0 and count(drop) == 0`.
In a `where`, a bare name is the field. If a variable has the same name, give the item a name and say which one:
`find drink as it where it.who == who`.

- Stories move once a step, in the turn of their file, after its messages. Only that file can begin them.
- What a story sets stays known in all of it. Each name has one type.
- A story cannot wait while it goes through a group. Give each of them a story of its own.
- If the source changes while you play, a story goes on at the same line. If that line is gone, it ends.
- `wait` and `take` are only special inside a story. To wait for seconds there must be a constant `step`.

## A world that looks 3D

`examples/keg` is a tower defence game. The world is flat with heights: a place is a column, a row and how high. One function,
`hand.seen_at`, says where that is on the screen. The rest is order: what is further to the front is drawn later.

    in order things as it nearest it.depth { draw_thing(it.kind, it.which) }

Everything is made of flat pieces in one group, and raylib gets that group with one call. A map is a drawing made of letters in
`examples/keg/maps`. The button "paint" in the game changes it with a mouse or a finger, and "save" writes that file.
The camera is one step at the end: `pieces.a = pieces.a * zoom + corner`, and the same for the other three corners. The rest of
the game draws the whole world and does not know that you only see a part. A map can be 64 by 64. Pull it with a finger or the
mouse, zoom with a wheel or two fingers, or tap the small map.

Orcs find their way without searching: each place knows how far it is from the beer, so an orc looks at the eight places
around him. That is worked out again only if something is built. `bench/watch_keg.c` is a robot that plays it with a finger.

## Real 3D

A `mat4` says where something is and how it stands. It has four columns, and each has a name for what it means:

    m.right    m.up    m.back       which way those sides point, and how big it is that way
    m.place                         where it is
    m.place.x                       a number, and m.3.0 is the same one: column first, then row
    m.i.j                           any of them, in a loop. Wrong numbers stop the program with the line

`a * b` puts one after the other, and the rightmost happens first. `m * v` moves a `vec3` along, as a place. For a way instead of
a place, use `vec3(m * vec4(v, 0))`. A `vec4` has x, y, z and w. The fourth row (`m.3.3`, or `m.place_w`) is only there for a lens.
So `m * v` with a `vec3` leaves that row out, and with a `vec4` you get everything.

`use space` has what makes them: `moved`, `turned`, `sized`, `facing`, `seen_from`, `lens` and `undone`, all written in Plexi. Turns are
whole turns, so 0.25 is a quarter. Its sine is its own, because the one of the computer is not the same everywhere.

    arm = body * space.moved(shoulder) * space.turned(sideways, swing)
    raylib.solids(camera.view, screen.sides)        // what is behind something else is hidden

In `examples/village` everything is a block with one `mat4`. If a gnome turns, his arms and hat come along, because they are made as
`gnome * something`. An orc or gnome himself needs no matrix, only a place and a way he looks. The matrix is made to draw him.

## On a web page

`./plexi web examples/jam` makes `build/web/jam.html`: one file with the game, its pictures and its sounds. It needs no
server. `serve` shows it to everything on your network. It is the same game to the last bit, only on one core. What it asks
from the page is in `host/web/web.c`, and that is six small functions. A package works there if it has a `web` file.

## Each

A loop over a group goes one by one, even if the order does not matter. `each` says that it does not:

```
memory { flies = room for 10000 fly, near by place and color }

each flies as me at i where tired < 1 {
    wanted = next_color(color)
    find flies as other where color == wanted nearest to place within 80 { goal = other.place }
    place = place + (goal - place) * 0.1
    when me.tired > 0.9 { announce yawn(place) }
}
```

All of them do this at once, on as many cores as help. Inside, a bare name is a field of the item itself.

- Everyone sees all others as they were before this began, so it never matters who is first.
- An item can only change its own fields. That is why no locks are needed.
- Your own fields are like variables: after `state = open`, `me.state` is `open` too. So ask how it was *before* you change it. Only the others stay how they were.
- What has no fields needs a name: `each dots as dot at i { dot = color_of(i) }`.
- All fields at once: `each pairs as p { p = pair(1, 2.5) }`, or `p = fresh`. That is field after field underneath, so it is the same packed by
  field and on the GPU. One field is still `a = 1`, not `p.a = 1`.
- It can send messages and `add` new items. They arrive in the order of the items, whatever the cores did.
- To reach another item of its own group, it can `tell` its own file. That arrives in the next turn. A crazy orc in
  `examples/keg` hits others that way.
- It can `spill 1 into ground.here`: so much more in one int of other memory. All can do that at once, also into the same place, because adding whole
  numbers gives the same in any order. So counting, heat maps and smells need no messages and no locks. Floats round, so they are not allowed: spill thousandths, or
  other small whole parts. Nobody can look at that memory in the same `each`, because half of it would be there. In C this is an *atomic add*, on a graphics card a *scatter*.
- It can only use functions with `->`. So everything that changes is visible right there.
- A `where` about another row inside it, like `in order notes as p where p.to == i and p.term == term`: once the `where` says `p.term`, a bare `term` is the own field of the row that `each` is busy with. Without `p.term` in it, a bare name is a field of `p`, as in every `where`.

`near by place` says where a thing is, so `nearest to` does not have to look at everyone. `near by place and kind` also finds
what is rare without looking everywhere. Both only change how long it takes (`-DPLEXI_NEAR=0` looks at all). In a frame with
6,000 fireflies that all look for each other, this took 45 ms for looking at all on one core, and takes 0.22 ms now.

## How fast it changes

Springs, rockets, planets, motors and hot soup have one thing in common. Nobody can say at once where they will be, but it is easy to say how fast they change *now*. So say that, and for how long:

```
each cars as it for 0.01 s {
    push = -stiffness * it.place - damping * it.speed
    d place / dt = it.speed
    d speed / dt = push / mass
}
```

`d place / dt` is how fast `place` changes, dx/dt in a book. `for 0.01 s` is how much time goes by in one step, and `dt` is that step. `place'` is short for
`d place / dt`, as engineers type the dot above the x: `place' = it.speed` is the same line. A `'` means nothing else.

- One simple step, `place = place + speed * 0.01`, is always a bit wrong, and with a stiff spring it flies away. So the body is asked four times: now, twice in the
  middle and at the end, and the step is the best mix of those. That is called *Runge-Kutta*. A spring that swings for 10 seconds in steps of 0.01 is right to 5 digits.
- In between, `it.place` is what is tried. The body does not have to know that.
- Everything has its own four tries at the same moment. One line can use another one: `d spot / dt = vec3(1, d place / dt, 0)`, or short `spot' = vec3(1, place', 0)`, if that is said above it.
- How fast the speed changes is a line of its own: `d2 place / dt2` is not allowed here. Plexi has no memory without a name, and a second change needs a speed somewhere:
  write `d place / dt = speed` and `d speed / dt = ...`.
- With units, `d place / dt` of a place in m is in m/s, and what it gets must be in m/s too. The step may say its unit, `for 0.01 s`, and then it must be a time.
- Only a `float`, `vec3` or `vec4` can change like this. What the body does not mention stays as it is. If it is in a `when` that is not true, it stands still.
- Because of the four tries, nothing else can change in there, and it cannot `add`, `tell`, `announce` or `spill`. Do that in an `each` behind it.
- It may look at others of its own group: `things.k.place`, also in a function it calls. Then everybody takes the four tries together: first all of them try, then all of them
  look at each other, four times. That is what a rope, a cloth or a net needs. Plexi sees by itself if it is needed. It takes some more memory: three numbers for every one that changes.
- It is an ordinary `each`, so it uses all cores, and the GPU if the memory says `on gpu`.
- If it is very stiff, or `for` is long, it can still fly away. Then take more and shorter steps: `count k below 4 { each cars as it for step / 4 { ... } }`.

`examples/ride` is a car on springs, with a tyre that can leave the road. For what is a straight line, `packages/system` does the same with powers of s.
`examples/flag` is a cloth in the wind: 960 points that pull each other, and one line for the wind.
`examples/pole` has a controller in it: a push that depends on how far a pole leans, and on how fast that changes. Its cart is `worlds.pole_step` of `packages/worlds`: a function for a
whole group can say how fast it changes too, for the group it was given (see [a lab](#a-lab-where-it-learns-by-playing)).

*What to take with you:* this is what `ode45` does in MATLAB and `solve_ivp` in Python. Any problem with a "how fast does it change" in it can be written like this, also with only first steps: how fast
the speed changes is one line, how fast the place changes is the next.

## Sizes and units

A letter straight on a number is its size, as an engineer writes it. A unit is a word of its own, after a space:

```
big   = 100k              100000            f p n u k M G: 1e-15 to 1e9
small = 4.7u              0.0000047
tiny  = 1e-5 + 6.674e-11  e is a power of ten, as in Python, C and MATLAB: 0.00001 and 0.00000000006674, a float. 1e3k is a mistake: e or a size
gap   = 30 cm + 2 m       2.3
speed = 100 km/h          27.7777777777778, in m/s
quick = 5 ms              0.005: five milliseconds
far   = 100k m            100000.0
wrong = 10m               a mistake: "10m: write 10 m for 10 metres, or 0.01 for 10 milli"
shown = mass in g         2500 for 2.5 kg, for who wants to show it
```

Units are there for checking that what goes together fits. What runs is a plain number in SI (m, kg, s, A, K, mol, cd), the same as if it had been written like that,
so the C is the same to the last letter. Where they are written, the compiler checks them:

```
layout cart { float place m
              float speed m/s }
memory { shove = float N }
constant fence = 2.6 m
def push(float force N, float t s) -> float m/s { return force * t / weight }
```

- A unit is one word without spaces: `km/h`, `kg*m/s2`, `N*s/rad`. A 2 or a 3 behind a unit is its power: `m2`, `s2`. With spaces, `/` and `*` are ordinary maths again.
- The words: `m g s A K mol cd N J W Pa Hz C V ohm F T L min h day rad deg`, and with f p n u m c k M G T in front: `km`, `cm`, `mm`, `ms`, `kg`, `kN`, `MPa`, `uF`. A word that is a
  unit as it is wins: `min`, `cd`, `Pa`, `mol`, `day`. `rad` is no unit at all, and `deg` is `rad` times pi / 180.
- `+`, `-`, comparing and `=` need the same unit on both sides. `*` and `/` make a new one, `root` halves it, and `d place(t) / dt` of something in m is in m/s.
- A variable has the unit of what it got first. What a function takes and gives back is checked where it is called.
- A number without a unit fits any unit (`place + 0.5`), and in `*` and `/` it is only a number. So code without units says nothing, and a little can be added at a time.
  `luck`, and functions and packages that say no units, are not checked.
- `100ms` is a mistake, and so is `5m/s`: a letter on a number is only its size. Write `100 ms` and `5 m/s`.
- `m` and `T` are units too (metre and tesla), so they are never glued to a number: `10m` could be ten metres or 0.01, and the compiler says both and takes
  neither. Write `10 m`, or `0.01`, or `10 mm`. The other letters stay glued: `4.7u`, `100k`, `100n`. SPICE has the same trap, where `1M` is milli.
- A number with a size and no unit that meets a unit is a mistake too: `place + 4.7u`, with place in m, says "4.7u has a size but no unit, and it meets m:
  write 4.7u m if that is what it is". In a variable of its own, `x = 4.7u`, it is a plain number again.
- `d x / dt`, and `x'`, are in the unit of x per second; `d cost(3) / d damper` is in the unit of cost over the unit of damper.
- Not yet: units on what `area` adds up.

Main can also say how big a constant of another file is, and so how big its memory: `constant pictures.most_dots = 1920 * 1080`. That is whole numbers with * + and -, 0 or more,
and only for a constant that is a plain whole number there. Then it is that number in its own file too, everywhere, as if it had been written there. Only main can, because main decides how much memory the
program takes. python/compiler/sizes.py (`settings_from_main`) and selfhost/compile.plexi (`set_from_main`), before anything else.

`examples/pole` has units, and they found one thing: the controller added `6 * (place - goal)`, metres, to newtons. It is `6 N/m` now, and the pole does exactly what it did.

*What to take with you:* a mistake in units is a mistake that a computer can find before anything runs, and it costs nothing when it runs.

## The slope of a function

How much does the answer change, if you change this a little? Write it as on paper, as Leibniz did: d, the function, and by which input:

```
def cost(float damper) -> float { return damper * damper + 1 / damper }

d cost(3) / d damper                    the slope at 3, by its input damper: 5.889
d2 cost(3) / d damper2                  the slope of the slope: d2 on top, and a 2 behind the name
d comfort(spring, 3) / d damper         by which one, if there are more that can change
d2 rosen(x, y) / d x d y                by y, and that by x
d height(place) / d place               with a vec3: a vec3 with all three slopes. That is the way up, and how steep it is
d place(3) / dt                         an input called t: dt, and d2 place(3) / dt2
```

The function can be as long as you like, with `when`, `count`, variables and other functions, also from other files. If you can work out where a car is after 500 small steps, then you
can also ask how that depends on its damper. And so a computer can look for the best one by itself: go to where the slope is 0.

```
best = 1.0
count k below 9 {                                          Newton did this in 1669
    slope = d wobble(best) / d damper
    bend = d2 wobble(best) / d damper2
    best = best - slope / bend
}
```

- `d` with a name straight behind it begins a slope. `d` alone is a name like any other (a steering `d`, a dot `d`), and so is `dt` outside a slope. After the
  top, the `/` and what follows are the bottom, never a division. Glued is only for one letter, `dt` and `dx`; a longer name has a space: `d weights`.
- A slope is one value, as tight as a call: `a * d f(x) / d x * b` is a times the slope times b. Put ( ) around it where that reads better.
- The top is a name or a call. `d (x * x) / d x` is not allowed: make it a function.
- A part of a vec3 slope is a part like any other: `(d height(place) / d place).y`. A dot at the bottom, `d f(v) / d v.y`, is only for one of many.
- The old way, `d cost(3) / d damper` and `d cost(...) / d damper`, is refused with the new way in the message. `./plexi tidy slopes FILE --write` rewrites a program, and leaves
  `place' = ...` as it is. It takes the name of the one input from the function.
- It is the real slope, not `(cost(3.01) - cost(3)) / 0.01`. Nothing is worked out twice with a small step in between, so no digits are lost.
- It is about what happens there. In `when x < 0 { x = 0 }` the slope is 0 as soon as x is 0. And exactly on a corner you get the slope of the side that it takes.
- It goes by a float, a double, a vec3 or a vec4. A small change of an int is not possible, and `as_int(x)` jumps, so it has no slope. Neither has `x > 3`.
- By one number of many floats or doubles: `d rates(y, t, i) / d y.j` is how fast `rates(y, t, i)` changes when `y.j` does: y is the name of the many that
  rates takes, and j says which one. Asked for every i and j, that is the Jacobian: `each jacobian as x at k { x = d rates(y, t, k / n) / d y.(rest(k, n)) }`. Inside, `y.k` moves
  by 1 where k is j, and by 0 everywhere else. It goes alone: not a second slope, and not with another one. `packages/ode` and `packages/lowest` use it.
- Memory stands still: a slope is about what you give to the function, and not about what it reads somewhere.
- Through `packages/maths` too: `d tanh(x) / d x` with `use maths` is `d maths.tanh(x) / d x`, and `sin`, `atan2`, `pow`, `erf` and the others go along. For a float and for a double: where a function has a version for
  doubles next to the one for floats, with the same names, both get a slope, and the call takes the one its numbers are. So `a * maths.exp(-b * t)` can be fitted in doubles.
- Not yet: through a `mat4`, and through functions of C. By many numbers at once, as in a network, see the next part.
- It is ordinary Plexi that is written next to your function (`./plexi layout` shows it), so it works on all cores and on the GPU.

*What to take with you:* others call this *automatic differentiation*. In MATLAB and Python it is a big library. But the rules are those from school, one for each + - * /, and a compiler can do them line by line.

## What it adds up to

The other way around: from a push to the speed, and from the speed to how far it went. The area under it, as in a book:

```
distance = area(speed(t) for t from 0 to 3)                     how far it went in 3 seconds
speed = area(push * t for t from 0 to time)                     any float with t in it, and numbers from around it
place = area(area(9.81 for u from 0 to s) for s from 0 to 3)    twice: from the push to the speed to the place. 44.145
d place(3) / dt  and  d2 place(3) / dt2                          and back, if place is a function of t: the speed, and the push
```

- It asks what is in front of `for` 160 times: in 32 pieces of the way, 5 times in each, at the places that Gauss found. That is exact for every polynomial up to t^9, and
  very close for anything smooth. `area(t * t for t from 0 to 3)` is 9, and `area(1 / (1 + t * t) for t from 0 to 1)` is pi / 4 to the 7 digits that a float has.
- It is ordinary Plexi that is written next to yours: a function of t, and one that adds up. So it works on all cores, on the GPU, and a slope goes through it.
- What it takes from around it, it gets as a float. A field must be put in a float first: `x = p.x`, then `area(x * t for t from 0 to 1)`.
- `area` is not a word of the language: without `for` it is your own function, if you have one.
- Both compilers know it: python/compiler/areas.py and selfhost/areas.plexi write the same words.

For numbers that were measured, one every so many seconds, there is `packages/calculus`:

```
each speeds as v at i { v = calculus.change_at(places, 0.01, i) }      how fast it changes there
each pushes as a at i { a = calculus.twice_at(places, 0.01, i) }       and how fast that changes
calculus.add_up(pushes, 0.01, 0)                                       and back: calculus.added is the speed after each step
calculus.area_of(speeds, 0.01)                                         all of it: how far it went
```

Between two numbers it takes a straight line, so it is close and not exact: half the step, a quarter of the mistake. And what moves through it all, from one time to
the next, is `each ... for` above.

*What to take with you:* this is calculus: the slope and the area are each other's way back. Others write it ∫ and d/dt, and in MATLAB it is `integral`, `cumtrapz` and
`gradient`. A compiler that knows what a function is can do both, because both are only + - * /, done many times.

## Plans with limits

`examples/mpc` is a car that follows a path, while three things are in its way. Every 0.1 seconds it plans the next 2 seconds again, and does only the first part of it.
Others call that model predictive control, MPC. Everything in it is something from this page:

- The car, as the plan sees it, is functions with `->` (`examples/mpc/car.plexi`). The plan needs to know how much the next place changes with a bit more steering,
  and the compiler says it: `d car.next_eth(ey, eth, v, d, kappa) / d d`. In other languages that is a Jacobian, written by hand.
- The wheels follow the steering late, as a transfer function of `packages/system`: 1 / (0.2 s + 1). The real car moves with `each cars as it for 0.01`.
- A circle around each thing has a barrier H: more than 0 outside, 0 on the edge. The plan asks that H of the next tick is at least 0.9 of H now. So it can come close,
  and never in (A. M. Ali, C. Shen and H. A. Hashim, "A linear MPC with control barrier functions for differential drive robots", 2024). Others call H a control barrier function.
- The best plan within those limits is a question for `packages/qp`: the least of a sum of squares, with every row of A z between a low and a high.
  `qp.solve(p, q, a, low, high)`, and then `qp.answer`.

In 252 ticks the car never comes in a circle: the least H is 0.27. Without the barriers it drives through all three. Where nothing is near, it is 2 cm off the
path on average. A plan with 43 numbers and 103 limits takes 0.5 to 0.6 ms on an M4 Max, the same on one core as on more, and qp is most of it: 77 rounds on average, and in 12 ticks of 252
it is not sure after 400 rounds. Then it takes what it has, and the barrier still held.

## A filter that a net mends

`examples/mend` follows a car with a GPS that is 2 m off, while the road pulls back in a way the model does not know. A Kalman filter does what the
model knows, and a net of 8 cells learns only what it gets wrong: one more push, from the speed the filter thinks and how far the GPS was from its guess
(in the spirit of KalmanNet, 2022). Everything in it is something from this page:

```
def follow(many float w, int run, int upto, float q, int kind, int what) -> float { ... 99 steps of the filter, with the net in each ... }

each slopes as s at i where i < runs * weights {
    s = d track.follow(w, first + i / weights, track.steps, q, track.mended, 0) / d w.(rest(i, weights))
}
```

- The filter along a whole run is one function with `->`, so a row of an `each` follows one run, and 200 runs go at once on all cores.
- The slope of a whole run by one weight is the compiler's, through all 99 steps and the net inside each: `d track.follow(w, ...) / d w.j`. A row for each run and
  weight, then Adam. It is forward, so a step costs as many runs as there are weights: with 58, about 0.1 s for 300 steps.
- On 200 new runs: the tuned filter is 0.92 m off, the net alone (the last 10 GPS places, 170 weights) 1.16 after 128 runs, and the mix 1.03 after 2 runs
  and 0.83 after 8. With a GPS twice as bad or twice the drag the mix is still the best of those that learned; with no drag it is worse than the filter
  (1.04 against 0.85), but better than the GPS. When q learns too, it is best inside what it learned, and as bad as the GPS without drag: see
  examples/mend/README.md.
- `./plexi test mend`: the three kinds of filter and the net alone against the same in Python, the mix learns, one core and all cores give the same bits.

## Tables, things that change, and the lowest place

What MATLAB is for, in doubles, as packages. A table is its lines one after the other: line r, column c of a table that is `wide` wide is `a.(r * wide + c)`.

```
use linear

linear.lu(a, 3)                     then linear.solve(b): x in linear.answer (A \ b), linear.determinant(), linear.invert() into linear.inverse
linear.qr(a, 5, 3)                  linear.orthogonal is Q, 5 by 3, and linear.triangle is R
linear.least(a, b, 5, 3)            the x for which A x is closest to b, and linear.left_over how far it still is
linear.cholesky(a, 3)               linear.lower, with L L' = A. Then linear.solve_cholesky(b)
linear.eigen(a, 3)                  for a table that is the same turned around: linear.values from small to big, linear.vectors in columns
linear.svd(a, 5, 3)                 linear.singular from big to small, linear.u_side and linear.v_side
linear.conjugate(times, b, start, n, 0.000000001, 1000)        A x = b, where times(x, i) says line i of A x. For tables too big to write down
```

- lu takes the line with the biggest number first (partial pivoting), and all lines under it at once, with `each`. `linear.is_one` says there is one answer,
  `linear.how_sure` how close it came to not: below 1e-15, most digits are gone. A Hilbert table of 10 still gives x to 4 digits, one of 14 is as good as the same lines.
- qr is mirrors (Householder), the values turn two lines at a time until all that is not on the slope is lost digits (Jacobi), and the SVD turns two columns
  until they stand square on each other (Hestenes). Up to 128 columns, 16,384 numbers in a table, and 65,536 for conjugate.
- `packages/matrix` has the same `determinant()` and `invert()` in floats, after its `solve()`.

```
use ode

def rates(many double y, double t, int i) -> double { ... }         how fast y.i changes now. The many must be called y

ode.begin(start, 0)                 y and t at the start
ode.rk4(rates, 0.01, 1000)          1000 steps of 0.01, four tries each
ode.rk45(rates, 20, 0.000001)       up to 20, with steps as long as they can be, each 0.000001 close (Dormand and Prince: ode45)
ode.stiff(rates, 3000, 0.00000001)  for what is stiff (ode15s): BDF2, Newton, and the Jacobian from d rates(y, t, i) / d y.j
ode.y, ode.t, ode.times, ode.seen, ode.steps, ode.rejected
```

- Stiff is something fast next to something slow. Van der Pol with 1000 jumps in a moment and then creeps for 800 seconds: rk45 needs 27,000 steps for the first
  30 seconds, stiff() 20,000 for 3000 seconds, and finds that one swing takes 1614.4 seconds, as the book says. Its steps are checked too: steps of the same length
  can be pulled onto a way that is not there, where it jumps.

```
use lowest

def cost(many double x) -> double { ... }                          the many must be called x

lowest.begin(start)
lowest.lbfgs(cost, 0.000001, 1000)  downhill, remembering the last 8 steps to know how it bends. The slopes are d cost(x) / d x.j, from the compiler
lowest.descent(cost, 0.000001, 100000)      only downhill
lowest.simplex(cost, 0.1, 0.0000000001, 10000)      without slopes: Nelder and Mead (fminsearch)
lowest.x, lowest.value, lowest.rounds, lowest.costs, lowest.is_done
```

From (-1.2, 1) to the lowest place of Rosenbrock's valley, (1, 1): L-BFGS needs 39 rounds, Nelder and Mead 142, and only downhill 15,000.

`examples/workshop` does all of it, and heat on a plate of 31 by 31 cells, each one an `each`: explicit, with short steps, and implicit, where each step
solves with conjugate gradients and can be 10 times longer. heat.svg shows the middle of the plate, both ways and the book. The same bits come out on one core, all cores,
both slow machines and WebAssembly.

*What to take with you:* this is `\`, `det`, `inv`, `qr`, `chol`, `eig`, `svd`, `pcg`, `ode45`, `ode15s`, `fminunc` and `fminsearch`. Each one is a page of
+ - * / and `root`, and the slopes that a stiff solver and L-BFGS need are the compiler's, not a formula written by hand.

## Least squares, as Gauss did it

The most likely answer, when the noise is bell-shaped, is the one where the misses squared add up to the least (Gauss, 1809). `packages/fit` does that for a line
through many columns, and now for any curve of yours. `examples/brake` uses all of it.

```
fit.weighted(answer, weight)                a row that counts weight times. 1 / noise^2 is the fair weight, when each row has its own noise
fit.believe(column, guess, spread)          before the data: this slope is about guess, give or take spread. A bell-shaped belief
fit.ridge(strength)                         every slope about 0: least squares plus strength times the slopes squared (Ridge, weight decay)
```

After `fit.solve()`, each `fit.columns.c` has `slope`, `unsure` (standard error), `t` and `chance` (Pr(>|t|)), and `fit.start_is` is the same for the
intercept: R's table of coefficients. One line through points is one answer, all of R's `summary(lm(y ~ x))`:

```
it = fit.line(cars.speed, cars.distance)    it.start, it.start_unsure, it.start_t, it.start_chance, the same of it.slope, it.explains (R²), it.off_by
                                            (residual standard error) and it.n. R's cars: -17.579 (6.758), 3.932 (0.416), R² 0.6511, 15.38
```

A belief is not something new for Gauss: it is one more row, with only that column, that says `guess`, with a weight of 1 / spread^2. So what comes out is what Bayes
says you should think after the data, and a ridge is a bell around 0 on every slope. The rows are still turned into a triangle one by one (Givens), so nothing is kept.
It was compared with fractions that minimize the sum of weight times miss squared, plus the beliefs.

```
def stopping(many double x, int i) -> double { ... }         what row i should be, if the unknowns were x. The many must be called x

fit.curve(stopping, measured, start)                        start: where to begin, one number for each unknown, up to 16
fit.curve_weighted(stopping, measured, weights, start)      and with a weight for each row
fit.believe_unknown(j, guess, spread)                       a belief about unknown j, for the next curve
fit.best.j, fit.unsure.j                                    unknown j, give or take (the standard error)
fit.curve_off_by, fit.rounds, fit.is_sure                   how far a row is from the curve most of the time, steps, and if it stopped because it was there
fit.unsure_at(stopping, i)                                  how far the curve itself can be off at row i, from all unknowns together
fit.covariance                                              how the unknowns are unsure together: i * unknowns + j
```

- Gauss-Newton with Levenberg and Marquardt's damping: near where it is, the curve is almost a line in the unknowns, so a step is a line fit. The Jacobian for that is
  `d stopping(x, i) / d x.j`, the compiler's slope, not one written by hand and not two guesses close together. Far from the answer each unknown gets a row that holds it back.
- Each step is `linear.least` by mirrors on the Jacobian itself, not on J'J, which would lose half the digits. How unsure comes from R of the last one: (J'J)^-1
  times the misses squared per row that is left. Michaelis and Menten's example of the books comes out at 0.362 and 0.556, Rosenbrock's valley at (1, 1).
- Rows times unknowns can be up to 16,384. Each row is an `each`, so the same bits come on one core and on all.

Gauss's points are for a function of yours in doubles, in `packages/calculus`:

```
calculus.area_by_gauss(speed, 0, 3, 8)      the area under speed(t) from 0 to 3, from 8 questions
calculus.gauss(8)                           or the places and weights themselves, from -1 to 1: calculus.nodes and calculus.weights
calculus.gauss_node(8, i), gauss_weight(8, i)
calculus.area_of_doubles(xs, step)          a straight line between numbers, as area_of, in doubles
```

n points are exact for every polynomial up to t^(2n - 1), because there are 2n numbers to choose and Gauss chose them so t^0 to t^(2n - 1) all come out right.
The places are where Legendre's P_n is 0, found by Newton; the weights are 2 / ((1 - x^2) P_n'(x)^2). From 1 to 64 points. `area(... for t from a to b)` of the language
does the same with 5 points in 32 pieces, in floats.

*What to take with you:* this is `lsqcurvefit` and `nlinfit` of MATLAB, `scipy.optimize.curve_fit` and `least_squares`, R's `nls`, and `integral` with Gauss-Legendre. Least squares is the
most likely answer with bells, a weight is how much you trust a row, a prior is a row too, and one step of a curve is one line. docs/CLASSICS.md has how far that goes: the Kalman filter and LQR are the same idea.

## What you thought, what you saw, and what you think now

Bayes says it in one line: what you think now is what you thought first, times how likely what you saw is if that were so, made to add up to 1 again.
Much of machine learning is this line: naive Bayes, a network with weight decay (a bell that was thought first), and every "how sure is it".
`packages/bayes` makes a curve of chance a value, like a `vec3`:

```
use bayes

coin = beta(1, 1)                          a share that could be anything: as if 1 yes and 1 no were seen
coin = coin.after(7, 3)                    7 heads and 3 tails later: beta(8, 4). One line, because a beta stays a beta
coin.mean()   coin.between(0.95)           0.667, and where it is 95 times in 100: 0.390 to 0.891
coin.below(0.5)   coin.at(0.975)   coin.height(0.6)   coin.log_height(0.6)   coin.variance()   coin.most()
x = coin.sample(who, k)                    luck by this curve: the same who and k give the same, on every core

normal(170, 10).after_measures(measured, 2)      a length, about 170 give or take 10, measured with a spread of 2 each time
gamma(1, 1).after_counts(per_day)                a rate: how often something happens. after(12, 3.0) is 12 times in 3 days
bayes.dirichlet_after(into counts, seen)         shares of many kinds at once: the beta of many
bayes.given(0.01, 0.95, 0.05)                    Bayes' rule: 1 in 100 are ill, the test finds 95 of 100 and says yes to 5 of 100 others. After a yes: 0.161
```

- The curves: `normal(mean, spread)`, `beta(yes, no)`, `gamma(shape, rate)`, `bernoulli(yes)`, `binomial(n, yes)` and `poisson(mean)`, with the names every book uses.
  Each has `mean`, `variance`, `spread`, `height`, `log_height`, `below` and `sample`, and those with a float also `at`, `between` and `most`. For the ones that count, `height(k)` takes an int.
  A group of weights is one of many kinds (`bayes.categorical_height(weights, k)`, `categorical_sample`), and a group of counts is many shares that are not sure (`dirichlet_mean`, `dirichlet_variance`,
  `dirichlet_log_height`, `dirichlet_sample(counts, who, time, k)`: share k of sample `time`).
- Each is a layout, so the checker knows them apart: a beta cannot go where a bell is wanted, and `coin.after(7, 3)` is a beta again. `after` is the same word for each curve, because what
  it is given says which one is meant. What takes a whole group says what it was (`after_throws`, `after_measures`, `after_counts`), because one word cannot be both.
- `sample` draws with `chance.stream` of who and time, so a Monte Carlo is an `each` on all cores, and the same seed gives the same bits everywhere. A gamma is Marsaglia and Tsang's, a beta two gammas.

Guessers that count and know nothing else (naive Bayes): every number counts by itself, as if the others were not there.

```
bayes.learn_gaussian(xs, 3, truth, 3)                rows of 3 numbers and the kind of each, of 3: each number of each kind is a bell (GaussianNB)
each guessed as g at i { g = bayes.guess_gaussian(tests, 3, i) }           on all cores. gaussian_chance(tests, 3, i, k): how likely kind k is
bayes.learn_words(counted, 1024, truth, 3, 1)        how often each word is in each text, in 1024 slots, and 1 more for each (MultinomialNB, Laplace)
c = bayes.words_in(letters, from, long, 1024, slot)  how many words of a text fall in a slot, by their hash: no list of words is needed
```

When there is no formula for the curve after, only its log is needed, up to a factor:

```
def log_height(many float x) -> float { ... }        how likely what was seen is, if x were so. The many must be called x
bayes.grid(log_one, 0, 1, 1001)                      one number: 1001 places. grid_mean(), grid_spread(), grid_most(), grid_between(0.95)
bayes.walk(log_height, begin_at, 0.1, 40000, 4000, seed)         a walk (Metropolis)
bayes.roll(log_height, begin_at, 0.05, 20, 4000, 1000, seed)     a ball that rolls over it (Hamiltonian Monte Carlo), 20 leaps a roll
bayes.pick(j)   bayes.column_mean()   column_spread()   column_between(0.95)   column_independent()
```

- The roll goes along `d log_height(x) / d x.j`: the slope that the compiler writes, not one written by hand, as [the slope of a function](#the-slope-of-a-function) says. That is what Stan and PyMC
  need a library of their own for.
- Both learn in the warm up how long a step should be, and how far each number goes by itself, so the step that is given is only where they begin. After the warm up nothing changes,
  so what is kept is exact. `bayes.taken` says how many steps were taken, and `column_independent()` how many of the places are worth as much as places that know nothing of each other (Geyer).
- Also in `packages/chance`: `beta_after`, `bell_after`, a grid that is given one thing seen at a time, and a walk of one number, all at once on all cores.

`examples/bayes` does five things. A coin that falls heads 7 times in 10, with a line for each throw and a table of what we think after 0 to 200 throws (belief.svg): after 200 it is 0.683,
from 0.618 to 0.745, and a grid of the log of the throws alone says the same. The test above, with 100,000 made-up people counted as `count(people where ill and yes)` of `count(people where yes)`: 0.164, where the rule says 0.161.
Naive Bayes on 72 made-up messages about the weather, the kitchen and sport (12 of 18 right, with so few words) and on 300 made-up fruits (0.88), each with its confusion matrix. And a line
through 30 points, with all three numbers unknown: the walk and the roll find the start, the slope and how sure they are, where the book says (1.544 give or take 0.171, 0.792
give or take 0.029). The walk takes 1 step in 6 and its 40,000 places are worth 1,562 alone. The roll takes 87 of 100 and its 4,000 are worth 863. With three numbers a walk is as good, for
the work; the roll wins where there are many.

What was tried for the language: `chance of A given B` as words of its own, and `y ~ normal(m, s)` as in Stan. Both were left out, because Plexi says them already:
`count(people where ill and yes)` over `count(people where yes)` is what given means, and `normal(m, s).log_height(y)` is the line of a model. A layout and a function for each kind is
a type that the checker understands, without a new kind of type. Two things did not fit: `draw` is the turn of a game that draws, so it is `sample`, and one name cannot be given once with a group and
once without, so `after` with a group has a name of its own.

*What to take with you:* others write P(A | B) = P(B | A) P(A) / P(B). A conjugate prior is a curve that stays the same kind after it sees data, so learning is adding counts.
Naive Bayes is that for every number by itself. And MCMC is a way to get many places where a curve is high, as often as it is high, when only its log is known: a walk needs only that, a roll also the slope.

## State space: a model, LQR and a Kalman filter

What a control course does with MATLAB's `ss`, `c2d`, `step`, `eig`, `ctrb`, `obsv`, `place`, `lqr` and `kalman`, as `packages/state`. The model is
x' = A x + B u and y = C x + D u: x the state (the few numbers that say everything about now), u what you do, y what the sensors say.
Up to 12 states, 4 inputs and 4 outputs, in doubles. A place is dots: `state.a.i.j` is line i, column j. docs/CONTROL.md says it all in plain words.

```
use state

state.begin(2, 1, 1)                2 states, 1 input, 1 output, all 0 and continuous. state.begin_discrete(2, 1, 1, 0.01) is ss(A, B, C, D, Ts)
state.put_a(0, 1, 1.0)              A.0.1 = 1. And put_b, put_c, put_d
state.model(A, B, C)                instead of both, from tables of your own: A = [0, 1; 0, 0], and the sides say how many
state.from_transfer(tops, lows)     tf2ss, the highest power first, in MATLAB's own form. to_transfer(0, 0) and back: state.over and state.under
state.to_discrete(0.01)             c2d with a zero-order hold, by e^(A T). state.dt is 0.01 from then on, and lqr and kalman are discrete too
state.step(0, 5)                    step: state.times, state.seen.k.i (output i), state.path.k.i (state i). answers_of(1) gives output 1 as floats for a chart
state.simulate(pushes, 0.01)        lsim, from state.x: one line of pushes for each step, each held for 0.01 s
state.find_poles()                  eig(A) into state.poles (x forward, y to the side), and state.is_stable (in the circle, if discrete)
state.controllability()             ctrb into state.ctrb, state.rank, state.is_controllable. observability() the same with obsv
state.wanted_pole(-2, 1)            -2 ± 1i. Then state.place(): K in state.gain, with u = -K x. state.place_observer(): L in state.observer
state.put_q(2, 2, 100.0)            the weights, and put_r. Then state.lqr(): K, and P in state.riccati
state.put_qn(i, i, 0.001)           the noise, and put_rn. Then state.kalman(): L, and for a discrete model also M in state.current
state.poles_with_gain()             eig(A - B K). poles_with_observer(): eig(A - L C). poles_with_both(): the 2n poles of LQG
state.closed_loop()                 the loop u = -K x + N r as the model: A - B K, B N, C - D K, D N, with N (state.reference) so that y ends at r. K is 0 then
it = state.step_info()              stepinfo of the last step: it.overshoot (%), it.rise (10 to 90 %), it.settling (2 %), it.peak, it.peak_time, it.final.
                                    state.step_info_of(trace, 0.001) for floats of yours, one every 0.001 s
```

Each tick of a discrete controller: `state.measured(i, y)` for each sensor, `state.correct()` (the look: x̂ = x̂⁻ + M (y - C x̂⁻ - D u)), `state.control()`
(u = -K x̂, in `state.u`), `state.predict()` (x̂⁻ = A x̂ + B u). `state.estimate` is x̂. `state.observe()` is one tick of an observer of place. `state.rates` is
how fast x changes, for `ode.rk45(state.rates, ...)`, and `system.take(state.over, state.under)` gives a model to `packages/system`.

- c2d: [A B; 0 0] T, halved until it is small, e to that by its sum, and squared back. So `step` and `simulate` are exact for a push that is held: no small steps.
- eig: balanced, made Hessenberg, then QR with two shifts at a time (Francis, as EISPACK's hqr). Against the roots of det(sI - A) in fractions, for random tables up to 12.
- place: Ackermann. With more inputs a small K0 first, so that no pole has two chains, and then Ackermann for one mix of the inputs: one K of many. MATLAB's
  `place` finds another one, with the same poles.
- lqr: continuous by the sign of the Hamiltonian [A -G; -Q -A'] (Z = (Z + Z^-1) / 2, scaled: 3 to 8 rounds up to 12 states), discrete by doubling (each round
  twice as far in time: 9 to 12 rounds). kalman is the same solver for the mirror (A', C'), with qn for Q and rn for R, and lqr of the mirror gives the same P to the last bit (duality).
  No eigenvectors and no Schur form. The Riccati equation then holds to about 1e-10 of P. And x'P x is a Lyapunov energy of the loop: it goes down by x'(Q + K'R K) x, the proof that it is stable.

Checked against the books (`./plexi test state`): the double integrator, K = [1, √3] to 13 digits; the inverted pendulum of the Michigan control tutorials,
poles 0, -0.1428, -5.6041 and 5.5651 and the gains -1.0000 -1.6567 18.6854 3.4594 and -70.7107 -37.8345 105.5298 20.9238 of their page; Ogata's Ackermann example,
K = [199 55 8]; the DC motor of the tutorials, 2 / (s^2 + 12 s + 20.02); a mass on a spring, whose step is the book's formula to 1e-13; a random walk, whose Kalman gain is
(q + √(q² + 4 q r)) / 2; and dlqr and kalman against the Riccati equation stepped by hand until it stands still.

`examples/lqr` keeps the pole of examples/pole up the engineer's way. Its model is the cart of packages/worlds, and A and B are the compiler's slopes of
those lines where the pole stands up (`d model.rate(top, 0.0, i) / d at.j`): nobody linearises by hand. One pole is 3.74, so it falls with e^(3.74 t). LQR at
100 ticks a second, and a Kalman filter that sees the place to 1 cm and the lean to 0.01 rad, finds the speeds that nobody measures, and does not know at first
that the pole leans 0.2 rad. On the real cart (`worlds.pole_step`, with sin, cos and a motor that stops at 25 N) it leans less after a shove of 15 N than the
controller of examples/pole that is told the true state (0.10 rad against 0.12), and it ends 2 cm from the 1 m it was told (examples/pole: 9 cm, still going). pole.svg, both.svg, cart.svg, push.svg.

*What to take with you:* this is a control course's toolbox: `ss`, `tf2ss`, `ss2tf`, `c2d`, `step`, `lsim`, `eig`, `ctrb`, `obsv`, `rank`, `place`, `acker`, `lqr`, `dlqr`,
`kalman`, `lqe` and `lqg`. Each one is a page of + - * / and `root`, and the Jacobian of the model comes from the compiler.

## How much each weight matters

A network has thousands of weights and one number that says how wrong it is. To learn, it needs to know for every weight: if this one was a little more, how much would
the mistake change? Write how it works out the mistake, forward, as always. Then ask:

```
def think() {
    answer()                            each layer: an each over its cells, that adds up what it sees, times weights
    measure()                           mistake = ... (one float in memory)
}

to_first.matters = d mistake / d to_first.is after think()
```

That runs think() once, and fills `to_first.matters` with the slope of `mistake` by each `to_first.is`, all of them. More lines like it right behind each other, with the
same mistake and the same `after`, share that one run. Without a field it is a whole memory of floats: `blames = d mistake / d xs after think()`.

- The compiler writes the way back, as ordinary Plexi: a function `blame_of_1` next to yours. think() is done once more, then every step backwards: for `a = b * c`, b gets the blame
  of a times c. What an `each` wrote gets a blame memory of its own (`back_first_out`, `./plexi layout` shows it), and what is cut off by `when total < 0 { total = 0 }` gets nothing.
- It follows `+ - * /`, `root`, `when`, `count` and `in order` that add up (`total = total + x`), an `each` that writes its own rows, and functions of ours that answer
  something: `bent(total)` goes through `d bent(total) / d x` (x is the name of its input), from the part above. Also those of a package: `maths.exp` and `maths.log` give cross entropy. Where a
  function is there for a float and for a double, as those two, the float one has the slope.
- Layers in a `count`, where the `each` of step l reads what step l - 1 wrote (`count l from 1 to layers - 1 { each says as x at i where ... { ... says.(... - wide) ... } }`),
  go back from the last step to the first, so every layer gets its slope. Each step should write rows of its own: the way back reads them as think() left them.
- The biggest of a few, as pooling wants it, is `m = a` and then `when b > m { m = b }` for each other one: the blame goes to the one that was biggest.
- think() may only write its `each` rows and the mistake. It may call functions of its file that say nothing back.
- Those functions may be given ints, floats and bools, and read the weights themselves, so a network is written as helpers: `count l below layers { block(l) }`,
  where `block(int l)` is `norm(2 * l)`, `attention(l)` and `mlp(l)`, and each one reads the weights of layer l. The compiler puts every call in its place, also in a
  `count`, a `when` or another helper (`l = l`, then the steps of the helper), so the blame goes through them as if they were written in think(). A helper
  cannot be given a memory yet, and what it is given cannot name one of its own inputs (`block(j, i)` of `def block(int i, int j)`): it says so. `examples/gpt` is built this way.
- It says what it cannot follow, and does not guess: a `choose`, a loop that does more than add up (like the biggest of a row), an `each` in an `each`, a vec3 in between,
  and a function with `->` that reads the weights itself (`value_of(board)` that looks at `to_cells`). Give it what it needs as a number, or make it a helper that says
  nothing back and writes its answer in a row of memory: those the blame goes through.
- Two rows may send blame to the same weight, so the way back of an `each` is first written one row after the other. Where the compiler can see that it is right, it
  turns that around (python/compiler/pulls.py): every row keeps what it sends, and every weight adds what its rows send, in the same order as row by row. So it runs on
  all cores or the GPU, with the same bits as on one core. Where it cannot see that, it stays one row after the other.
- A convolution is written plainly, with tables of more numbers in a row, sizes from constants, `at b, k, y, x` and `( )` in a row:

  ```plexi
  memory {
      pictures = batch by side by side float
      conv1    = batch by kinds by inner by inner float
      w1       = kinds by 3 by 3 weight
  }
  def think() {
      each conv1 as c at b, k, y, x {
          total = 0.0
          count dy below 3 {
              count dx below 3 { total = total + pictures.b.(y + dy).(x + dx) * w1.k.dy.dx.is }
          }
          c = total
      }
      ...
  }
  ```

  Its way back goes on all cores too: a weight `w1.k.dy.dx` finds its rows by its own numbers (k, dy and dx) and counts through b, y and x; the blame of a picture
  or of conv1 below another layer finds its rows through `y + dy`, which is one number of the place: it counts y, and dy is what is left. Each weight adds in the same
  order as row by row. A conv net of 32 pictures of 16 by 16, 8 filters of 5 by 5, 8 more of 8 by 5 by 5 and 512 to 10: 3.9 ms a batch row by row, 1.35 ms turned
  around, on the cores of an M4 Max (rough: other work ran too). On one core it is slower turned around: 8.4 against 5.2 ms.
- Not yet: a step of 2 (`y * 2 + dy`): those rows stay one after the other. And what is in `( )` cannot have another `( )` of memory inside.
- Lines with another mistake or another think() get a function of their own, and these share the blame memories (`back_first_out`): they run one after the other.
- Ask only for what learns. What is not asked for gets no blame, so a table that should stay as it is (LoRA, in the next parts) costs nothing on the way back.
- Both compilers know this: `selfhost/blames.plexi` writes the same function as `python/compiler/blames.py`.

*What to take with you:* others call this *reverse mode automatic differentiation*, or *backpropagation*. It is the forward slope turned around: forward asks once for every
weight, backward once for every mistake. A language that knows what a memory is can do it without a library of tensors: the rows of an `each` are the cells.

## Data to learn from

`packages/data` is what PyTorch has in `Dataset` and `DataLoader`, without objects. The rows are memory of your own, a row is a number, and the order is a function:

    data.look("mnist/train-images-idx3")                        data.rows, data.row_size, data.sizes, data.kind, and data.after: bytes in front
    load pictures from "mnist/train-images-idx3" after data.after otherwise { ... }

    learn = data.share(60000, 0, 55000, 7)                       55,000 of the rows, mixed with key 7
    check = data.share(60000, 55000, 5000, 7)                    the other 5,000. They never share a row
    each picked as r at i { r = data.batch_row(learn, step, 100, i) }        row i of batch `step`: every round another order
    each seen as x at i {
        k = i / 784
        x = data.moved(pictures, picked.k, rest(i, 784), 28, 28, 1, 1, 0, false)        one dot to the right, as it is read. 0 comes in at the edge
    }

- `look` knows MNIST (idx files of bytes), NumPy (`.npy` of uint8, int32 and float32, in rows) and pictures in PGM and PPM. It reads only the part in front, and the rest goes
  from disk to memory as it is: 55 MB of digits in 5 to 11 ms. Only main can look, because it changes memory there.
- `data.mixed(i, n, key)` is the place of i in a mixed order: every row once, another order for every key, and nothing in memory. It is four rounds of Feistel, and what
  falls outside goes round once more. So any core can ask, and the GPU too: the same rows as on the cores.
- `data.in_order(part, k)` is the k-th of a part, always the same, for asking at the end. `data.everything_of(rows)` is all rows in the order of the file. `data.steps`
  and `data.round_of` say how many batches make so many rounds, and which round a batch is in.
- `data.unit(b)` is a byte as 0 to 1. `data.jiggle(row, round, most, which)` is how far to move a picture this round, and `data.coin(row, round)` if it is turned. Moving
  happens while the first layer reads it, so there is no second copy of the pictures.
- `data.turned(pictures, row, k, 28, 28, 1, degrees, dx, dy)` turns a picture around its middle and then moves it, and `data.tilt(row, round, 10)` says by how much
  this round, from -10 to 10 degrees. Between the dots it takes the four nearest, by how near they are (bilinear), and outside is 0. Others say: RandomAffine.
  With 0 degrees it is what `moved` gives.
- `data.find_lines(text)` finds the lines of a file with one thing on each, like JSON lines: `data.lines` has where they begin and how long they are, for `json.open_part`.
- PNG and JPEG are read by `packages/pictures`, see [Files](#files).
- Data that is bigger than memory comes in parts, and the next part is read while the cores or the GPU learn from this one: `load ... meanwhile`, see *Files*.
- Not yet: idx files of other numbers than bytes, because their highest byte comes first.

`examples/digits` learns the digits with it: 784 dots, 64 cells, 10 answers, three rounds of 2 seconds on the cores, and 9,443 of 10,000 right at the end. Only how it answers
is written down: the compiler writes how it learns.

`examples/pieces` is the same net, with room for 1,000 of the 60,000 pictures (784 KB of a file of 47 MB). While it learns from these 1,000, the next 1,000 come in:

    load pictures from "../five/mnist/train-images-idx3" after data.after + (first + piece) * net.dots meanwhile {
        ... learn from pictures, the 1,000 that came before ...
    } otherwise { stop "the pictures cannot be read" }

One run on an M4 Max, with other programs busy too, three rounds:

| | a round | waited for the disk, a round | right of 10,000 | all weights added up |
|---|---|---|---|---|
| room for 1,000, the next one on its way | 0.52 s | 0.2 to 0.3 ms | 9,463 | 106.563962010 |
| room for 1,000, read when it is needed (`-DPLEXI_AHEAD=0`) | 0.52 s | 3.7 to 4.0 ms | 9,463 | 106.563962010 |
| all 60,000 at once (`piece = 60000`, room for 47,040,000 bytes) | 0.52 s | | 9,463 | 106.563962010 |

So the same weights, to the last digit, with room for 1/60 of the pictures: two halves of 784 KB (`./plexi layout` shows them). What reading costs here is small, because the file is in the cache of the system and learning takes 10 ms a part:
meanwhile hides 3.5 ms of a round, under 1 percent. It is worth more when the disk is slow, the file is not in the cache, or the GPU learns faster than the disk reads. The order of
a round is mixed inside every 1,000 pictures of the file, so it does not depend on how big a part is. `page.tick` and `page.tock` say how long the slowest part took (10 ms), and
how many took longer than the 60 ms that they may.

## Teaching it one more thing, small

To fine-tune a model, the big tables can stay as they are, and each one learns only a small change: two thin tables `a` and `b`, so that the table works as
`table + b * a`. Others call that *LoRA*. The best way is also the short way: send what is seen through `a` and then `b`, next to the table, and ask the compiler
only for the blame of `a` and `b`:

```
each low as x at i where i < thin_rows {       what each picture gives each thin row: the sum of seen times a
    ...
}
each first as me at i {
    total = ...                                 the table, as before
    count r below thin { total = total + low.(r * batch + k) * first_b.(c * most + r).is }
    ...
}

first_a.matters = d mistake / d first_a.is after think()          only a and b are asked for, so the table gets no blame
first_b.matters = d mistake / d first_b.is after think()
```

- The way back that the compiler writes then goes through `a` and `b` only. The table gets no blame memory and nothing is added to it, so it keeps every bit.
- `b` begins at 0, so before the first step it is the old network. With `thin = 0` there are no thin rows: the same file is the plain network, and learns as one.
- `examples/tune` does it: 784 dots, 64 cells, 10 answers learn the digits (2 rounds, all weights), then the digits come turned a quarter round, and only thin tables
  of 4 rows learn, 10 rounds of 5,000 pictures. In one run on the cores of an M4 Max:

| | right of 10,000 upright | turned | numbers that learn | a step |
|---|---|---|---|---|
| learned upright | 9,410 | 1,575 | | |
| thin tables learned turned | 2,671 | 8,817 | 3,688 (7 percent) | 2.7 to 2.9 ms |
| the same without the change | 9,410 | 1,575 | | |
| all weights learned turned | 2,953 | 9,331 | 50,890 | 3.4 to 3.7 ms |

  Not one number of the network changed. The loss and the right answers of each round are drawn in `examples/tune/tuned.svg`.
- A step is not much quicker yet, because the way back works out each row of the table again (PLAN 31e).

`examples/writer` does it the older way, with Y (and J keeps the change, H takes the old brain with the change on top): the change is put into the table before each
step, all of the table gets its blame, and from that come `a` and `b`. So a step takes as long as when all weights learn.

```
brain.thin_begin(4)                 4 rows: a table of 128 by 128 learns through 128 * 4 + 4 * 128 numbers, a sixteenth
brain.thin_learn(step, speed)       answer, the way back, and then only a and b get better
```

- Only the change is kept: `thin.safetensors` is 198 KB, the brain 2.1 MB. The old brain with it on top gives the same answers as the one that learned.
- In the writer (one run, GPU, 200 steps on the tutorial from the same brain), how surprised it is by the tutorial, from 2.599: all weights 2.304, thin tables of 8 rows 2.355,
  of 4 rows 2.389.

A file can also be changed while it loads into the way a program reads it, and kept so:

```
tensors.turn("ask")                 this table the other way round: what the sum goes through comes in order
tensors.take("model.safetensors")   as open. Changed once, kept as model.safetensors.ours, and the next time only copied from the disk
```

- `tensors.chose` says what it did: `as_it_is`, `made_ours` or `from_ours`. A changed file, or other wishes, make it again.
- Without anything to turn, `take` reads the file as it is: F16 and BF16 are quicker to read than twice as many bytes of F32. Measured on 12 million BF16 numbers: open and read
  them 7 ms; make the copy once 0.9 s; the copy again 11 ms. Turned on the fly while reading, 7 ms too, so on this Mac a copy pays only when the change is dear.

## Networks of gates

A network does not have to be weights and sums. `packages/gates` is made of logic gates: every cell takes two bits and says one, as and, or, xor or one of the
13 others. Which two bits is luck; which gate it is, is learned (Petersen and others, 2022).

```plexi
use gates

def sense(int row, int c) -> bool { ... }           bit c of your row
def kind_of(int row) -> int { ... }                  what it should say: 0 .. kinds - 1
def wanted(int x, int answer) -> bool { ... }        for check_all: is this answer right for input x?

gates.make(1568, 4, 8000, 10, 5)                     inputs, layers (up to 8), gates in a layer, kinds, seed
count s below steps { gates.learn(sense, kind_of, rows, s, 0.05) }      a batch of 100 of your rows, the compiler's slopes and Adam
gates.sharpen(4.0)                                   in the second half, step by step up to 8: each gate nearly one gate, so snapping loses little
gates.snap()                                         each gate becomes the one it likes most. From here on it is bits only
gates.ask(sense, 0, 10000)                           10,000 rows at once, 32 in one int: gates.answer_of(d), gates.votes(d, k), gates.right(kind_of, 0)
gates.run_one(sense, row)                            one row, gate after gate: gates.one_answer. gates.run_number(x): the bits of x are the input
gates.check_all(wanted, 12)                          all 4,096 inputs of 12 bits: gates.failed, gates.first_failed
gates.keep("net")                                    net.shape, net.kinds, net.left, net.right; gates.take("net") reads them back
gates.tally()                                        gates.chosen.k: how many are gate k (gates.name_of(k) puts its name in gates.named)
```

- While it learns, a gate is all 16 at once, each as much as the softmax of its 16 numbers, and a bit is a number from 0 to 1: and is `a * b`, or `a + b - a * b`,
  xor `a + b - 2 a b`. Those are sums of 1, a, b and a b, so the mix is four numbers per gate, and the compiler writes the way back.
- A gate is numbered by what it says: bit j of k is its answer when j = 2 a + b. And is 8, or 14, xor 6, nand 7, "a" 12.
- The answer is a vote: the last layer is cut into `kinds` groups, and the group with the most gates that are on wins.
- After `snap` a gate is at most three ands and three xors (`!=` of two bools). Bits are the same everywhere, so there is nothing to round: one core, all cores and
  floats of 0 and 1 give the same votes (`./plexi test gates`).
- `check_all` is why this is more than fast: a controller of up to 24 bits can be asked *every* input it will ever get, and what it gets wrong is known, not sampled.
  `packages/gates/example` learns "is a bigger than b" for two numbers of 6 bits and checks all 4,096.
- Memory is as big as `most_gates` (32,000), `most_inputs` (2,048) and `lanes` (10,016 asked at once), unless main says so: `constant gates.most_gates = 4000`.
- `examples/gatenet`: the digits with 32,000 gates, 9,657 of 10,000 right as bits, 116 KB, 6.8 ms for 10,000 on all cores; a float net of 128 cells 9,764 in 23 ms;
  and a Tsetlin machine (no slopes at all) 9,302 in 3.3 ms. Its README has the table and what the gates chose.
- Not yet: 64 in an int (an `int64` has no bits), votes counted as fast as the gates (it reads 800 single bits per picture), the GPU, and learning it on the GPU.

## A lab where it learns by playing

A game is a state and a step `for dt`. So the same lines are the game, a simulation, and a place where something learns: give the step a whole group, and play thousands
at once. `packages/worlds` has two such worlds, each a layout and a step for a group of them:

    use worlds
    memory { all = 4096 pole_cart, packed by field }
    each all as it at i { wanted = ... }                    what each cart is told, in newton
    worlds.pole_step(into all, shove, 0.02)                 0.02 s for all 4096, with Runge-Kutta, on all cores. The memory is yours, and goes in with into

`examples/pole` is the game with one cart on the screen and 1,440 behind it. `examples/lab` is the lab, with the same `pole_step`, where 4096 carts learn to keep the pole up.
A world for a learner is three things in memory and a step: `seen` (4 numbers for each copy), `rewards` (what the last step gave each one) and `step(told)`, where told is
a push for each copy. `examples/lab/world.plexi` is the pole, `road.plexi` a car on a road that bends (`worlds.car_step`), and both look the same to a learner:

    world.begin(round)                                      every copy a little different, with luck of its own: chance.stream(round, i)
    count t below policy.ticks {
        policy.act(world.seen, t, true)                     the network says how sure it is of right, for all 4096, and each one tries by its own luck
        world.step(policy.now.push)
        policy.after(world.rewards, t)
    }
    policy.learn()                                          policy gradient: the slope by the compiler, d mistake / d to_cells.is after think()

- The policy only gets what the copies see and what they were given, as groups (`many float seen`). So the car learns with the same lines: `policy.act(road.seen, t, true)`.
- What a step was worth is what came after it, of that copy only, the near future counting more. Better than the other copies at the same moment is good, worse is bad. That
  is REINFORCE with a baseline. The mistake is `weight * (action - p) * z`, with `p` as it was when the step was done, so no log is needed and the network that learns is the one that acted.
- All copies play at once, as an `each`. think() goes over all 1,024,000 steps of a round (4096 copies, 5 seconds) as an `each` on all cores. The way back that the compiler
  writes still goes one row after the other, on one core (see [how much each weight matters](#how-much-each-weight-matters)).
- A function that was given a group can say how fast it changes, as in `pole_step`: `each carts as it where it.up for dt { lean' = it.going ... }`. Its rows may not pull each
  other yet (a rope): do that in the file that has the memory.
- A file that gives its own memory to a package with `into` cannot run `together` with others. `examples/pole` calls it from `stepped()` in main.
- The same seed gives the same run to the last digit, on all cores and on one. `on gpu` for the carts gives the same too, and no quicker: a step of 4096 carts is too little work for a trip.

`./plexi run examples/lab` on an M4 Max, the Mac busy with other work: all 4096 poles stay up for 20 seconds after 14 rounds of 5 seconds (11 to 17 with other first weights), in 0.9 s
of learning (all of it, with the tests after each round, 8 s). The cars stay in their lane after 7 rounds (2 to 9), in 0.5 s. 4096 tries without slopes (cross-entropy) keep
the poles up after 2 rounds: four numbers are enough here. Then the network plays one cart for 20 seconds, drawn with letters, and is shoved twice. `learned.svg` has the
seconds that the copies stayed up after each round.

*What to take with you:* a world with a step for a whole group is a gym of a thousand environments, without a second copy of the game written for learning. Whoever learns only
sees numbers in and a push out, so one learner fits many worlds.

## The pieces of every network

`packages/nets` has what `torch.optim` and `nn.functional` have, so a program only says what its network is. The weights are your own layout, with the fields
`is` (the weight), `matters` (its slope), and `m` and `v` for the steps that keep a memory. The layout is given by its name, and the memory with `into`:

```
w1.matters = d loss / d w1.is after think()
nets.sgd(weight, into w1, 0.1)                           is = is - 0.1 matters
nets.momentum(weight, into w1, 0.1, 0.9)                 m = 0.9 m + matters, is = is - 0.1 m (as PyTorch)
nets.adam(weight, into w1, t, 0.001)                     Adam (Kingma and Ba 2015), t = 1, 2, 3 ..., with the bias correction
nets.adamw(weight, into w1, t, 0.001, 0.01)              AdamW: the weight also shrinks by rate * 0.01 of itself, not through the slope

loss = nets.bce(z, y)                                    cross entropy from the logit z, the stable way (BCEWithLogitsLoss). A slope goes through it
nets.sigmoid(z)                                          also for z = 1000. nets.bce_slope(z, y) = sigmoid(z) - y
nets.squared(guess, truth)                               and nets.mean_squared(guesses, truths, from, n)
nets.softmax_loss(scores, from, kinds, truth)            cross entropy of one row of logits, log-sum-exp with the biggest taken out first
nets.softmax_slope(scores, from, kinds, truth, k)        softmax - 1 where k is the truth

nets.right(guesses, truths, from, n, 0.5)                accuracy over the rows from .. from + n - 1: yes is a guess above 0.5
nets.right_kind(scores, kinds, truths, from, n)          for many kinds: the biggest score is the guess
nets.counts(guesses, truths, from, n, 0.5)               nets.yes_right, yes_wrong, no_right, no_wrong (the confusion of two kinds)
```

- Each step is one `each` over your memory, so it uses all cores, and the GPU when that memory says `on gpu`: the same bits on one core, all cores and the GPU.
- Adam was checked against three steps worked out by hand in Python, and the losses against logits of plus and minus 1000: nothing is infinite or not a number.
- A train and test split with a key is `data.share(rows, from, many, key)`, a cosine schedule `teach.warm_then_cosine`, and more about how good it is `packages/judge`.
- `./plexi run examples/optimisers`: the four steps down Rosenbrock's valley, side by side. Adam gets to the bottom in 3000 steps, SGD with a rate that does not jump out is still far.
- `docs/review-jan1/programs/net` uses it: 97 lines became 75, with the same loss and the same 94.5 % on the test set.

## A value without a slope

`without slope x` is the value of x, and the way back stops there. Others call it stop-gradient, or `detach()`:

```
def think() {
    ...
    count b below n {
        count k below dims { far = far + nets.squared(guess.(b * dims + k), without slope target.(b * dims + k)) }
    }
    mistake = far / as_float(n * dims)
}
enc.matters = d mistake / d enc.is after think()           target is a number to reach: no blame goes into it, or into what made it
```

- It binds like a minus in front: `without slope a * b` is `(without slope a) * b`. For more, `without slope (a * b)`.
- Forward it changes nothing, so outside a `d ... after` it is just x. `x without bit(3)` and `flags without slope` (a mask) stay as they were: there `without` comes behind a value.
- The slope only goes to what is asked for. A target made by weights that are not asked for (`slow`) gets no blame anyway: `without slope` says so, and the
  way back needs no blame memory for it. It is needed when the same weights are on both sides: `examples/jepa` without it falls to one point by step 120.
- Refused: `without slope` with nothing behind it, as a line of its own, and in a function whose slope is asked for (`d g(3) / d x` where g has it): write it where g is called.
- Both compilers: `python/compiler/blames.py` and `still.py`, `selfhost/blames.plexi` and `slopes.plexi` (`add_stills`).

## Learning without answers: JEPA

JEPA (LeCun 2022; I-JEPA, Assran and others 2023; V-JEPA 2024) hides a part, and guesses the *summary* (embedding) of it from what is seen, not its pixels. The
summary of the hidden part comes from a slow copy of the encoder. What `packages/teach` has for it:

```
teach.follow(weight, into slow, enc, 0.99)       slow = 0.99 slow + 0.01 enc, the field is: the slow copy (EMA, the target encoder). One each: the same bits everywhere
teach.vicreg(z, n, d)                            n summaries of d numbers, row after row: the mean over d of max(0, 1 - sd), plus C squared off the diagonal over d
teach.vicreg_slope(z, n, d, into pull)           its slope by every number of z. mistake = ... + the sum of z times pull has the same slope
teach.spread(z, n, d)                            the mean of the d standard deviations. Near 0: collapsed
teach.watch(z, n, d, step, 0.05)                 says on the page, once, with the step, when the spread is under 0.05; teach.collapsed
```

- VICReg is Bardes, Ponce and LeCun 2022 (variance, invariance, covariance). The invariance is your own guess against the target, so it is not in here.
- z, pull and the memory of `follow` are read with one number, so give them memories of one number in a row (`guess = 2048 float`, `enc = 1040 weight`).
- `vicreg_slope` is checked against a difference of `vicreg` (`python/tests/test_jepa.py`).

`./plexi run examples/jepa`: a soft dot moves on 8 by 8 dots over four frames. An encoder of 64 dots to 16 (tanh), the same for frames 1 to 3, a predictor of 48 to 32
to 16, and the slow copy for frame 4. Adam, 1200 steps of 128 rows, VICReg on the guesses with 0.1:

| | guessing frame 4 | spread of the targets | probe: x | y | speed x | speed y |
|---|---|---|---|---|---|---|
| step 1 | 0.0802 | 0.174 | | | | |
| step 1200 | 0.0030 | 0.346 | 0.963 | 0.985 | 0.729 | 0.861 |
| the encoder it began with | | | 0.883 | 0.885 | 0.435 | 0.403 |
| same weights on both sides, no `without slope`, no VICReg | 0.0000 | 0.005 | 0.264 | 0.354 | 0.028 | 0.029 |

The probe is a straight line (`fit`, least squares) from the summaries of frames 2 and 3 to where the dot is in frame 3 and how far it moves a frame, fitted on 512
rows and checked on 512 others: R squared of those. The last line says `step 120: the embeddings collapse` on the page. The same bits on one core and all cores,
and from both compilers. `./plexi test jepa`.

## A small GPT

`examples/gpt` is a GPT trained from scratch on the letters of this page: a tokenizer, two blocks of causal self-attention with 4 heads and an MLP, RMS norms and
residuals, as in nanoGPT, and Adam. Only the way forward is written, one helper for each part, and the compiler writes the way back through all of them:

```
def block(int l) {
    norm(2 * l)                 RMS norm of slot 2 l of the stream
    attention(l)                q, k and v, e^(q k / root 8) where a letter looks back, divided by their sum, times v, and the way out, added to the stream
    mlp(l)                      norm, 32 to 128, cut below 0, 128 to 32, added to the stream
}
def think() {
    embed()                     the letter and its place
    count l below layers { block(l) }
    norm(slots - 1)
    ...                         the scores of the 128 letters, and cross entropy
}
def blames() {
    emb.matters = d mistake / d emb.is after think()
    wqkv.matters = d mistake / d wqkv.is after think()
    ...                         seven memories of weights, one run of the way back
}
```

- The tokenizer gives every byte a letter in the order the text first has it (127 here). 33,792 weights: 32 numbers a letter, 32 letters back, 16 pieces of text a step.
- `./plexi run examples/gpt`: 6000 steps, about a minute and a half on the cores of an M4 Max with other work running (rough). The loss on the tenth of the text it never
  learned from goes from 5.20 (about ln 128) to 1.70 nats a letter, and it writes things like *times the but of a line `p`, alred.sprorts at in `->` as it the core*.
- `./plexi test gpt`: the loss falls by more than 1.5 in 40 steps; one core, all cores and our own compiler give the same weights and the same text, to the last bit;
  and the blame of weights of q, k, v, the way out of the attention, the MLP and a letter is what moving each by 0.01 does.
- What was awkward to write is in docs/LESSONS.md: every size and every place is worked out by hand, and that is what named axes (PLAN 92) should take away.

## A course assignment

What a student hands in after the first weeks of a course on learning from pictures, in `examples/assignment`: a small conv net learns the digits, and a report
says how well. In PyTorch it would be `nn.Conv2d`, `nn.MaxPool2d`, `nn.Linear`, `CrossEntropyLoss`, `Adam`, a `DataLoader` with `RandomAffine`, a scheduler, a loop for
early stopping, and then sklearn and matplotlib. Here:

| | PyTorch | Plexi |
|---|---|---|
| the network | `nn.Module`, layers, `forward` | `net.plexi`: one `each` for each layer, and `think()`. Only forward |
| the way back | `loss.backward()` | `w1.matters = d mistake / d w1.is after think()`, written by the compiler |
| the data | `Dataset`, `random_split`, `DataLoader` | `data.share(60000, 0, 55000, 7)`, `data.batch_row`, `data.look` |
| more pictures | `RandomAffine(10, translate=(0.07, 0.07))` | `data.tilt` and `data.jiggle` choose, `data.turned` reads the picture so |
| how fast | `OneCycleLR`, `CosineAnnealingLR`, `StepLR` | `teach.warm_then_cosine(step, all, 200, 0.002)`, `teach.step_down` |
| when to stop | a loop of your own | `teach.after_round(...)`, then `teach.is_best` and `teach.is_tired` |
| the report | `classification_report`, `ConfusionMatrixDisplay`, `plt.plot` | `judge.report()`, `chart.squares`, `chart.columns`, `teach.draw` |

`packages/teach` is the part that knows nothing of the network: numbers in, numbers out.

```
teach.begin(3)                                                    stop after 3 rounds that did not get better on the part to check
speed = teach.warm_then_cosine(step, all_steps, 200, 0.002)       up in 200 steps, then down as half a cosine
teach.after_round(loss, right, loss_to_check, right_to_check)
when teach.is_best { net.keep() }                                 later: net.take_back()
teach.show(seconds, speed)                                        a line on the page
teach.draw("loss.svg", "right.svg")                               both parts, round after round
```

The network is 8 filters of 5 by 5, pooling 2 by 2 that takes the biggest, 16 filters of 5 by 5 by 8, pooling again, and 256 to 10: 5,994 weights. It learns
with cross entropy and Adam, 100 pictures in a batch, from 55,000 pictures that are turned by up to 10 degrees and moved by up to 2 dots, another way in every round.
5,000 others say how it goes. In one run on the cores of an M4 Max:

| | |
|---|---|
| right of the 10,000 that nobody looked at | 9,915 (99.15 percent), with the weights of round 14 of 15 |
| loss to check, after round 1 and round 15 | 0.096 and 0.039 |
| a round of 550 batches | 14.7 s (27 ms a batch: the way back 26 of it, forward 1) |

- `./plexi run examples/assignment quick` is a short run of 3 rounds of 40 batches, in about 5 seconds. Python's compiler and our own give the same numbers, to the last digit.
- The SVGs are made again each time, and git does not keep them.
- A round is slow because the way back through a convolution goes one row after the other, on one core: two rows send blame to the same weight, and to the same
  dot of the layer before. The forward part takes 1 ms of the 27, on all cores. With the layers `on gpu` it is the same.
- The places are worked out by hand, `((k * wide1 + c) * half1 + y + dy) * half1 + x + dx`, because the way back cannot read `pool1.k.c.(y + dy).(x + dx)` of a table
  of 100 by 8 by 12 by 12 yet (PLAN 21m).

## A curve on every edge

A plain net has a weight on each edge and a fixed bend (ReLU) in each cell. A KAN (Kolmogorov-Arnold network) has a curve that learns on
each edge, and the cell only adds up. `packages/kan` has the parts; the layer is two `count`s in your think(), as any layer:

```
use kan
each outs as me at r {
    total = 0.0
    count j below inputs {
        x = seen.(r * inputs + j)
        at = j * 10                                             an edge is kan.edge_size(6) = 10 numbers: a slant, then 9 heights
        total = total + edge.at.is * x
        u = kan.place(x, -1, 1, 6)                              where x is, counted in pieces from -1 to 1
        count m below 9 { total = total + edge.(at + 1 + m).is * kan.hill(u - as_float(m) + 1) }
    }
    out = total
}

edge.matters = d mistake / d edge.is after think()                  the compiler's slopes go through kan.hill
```

- `kan.hill(u)` is the cubic B-spline of one step: 2/3 at 0, nothing from 2 away. Between low and high all hills add up to 1. The slope
  of it is the compiler's, as for any function of ours, and on the way back too.
- `kan.curve(all, first, low, high, pieces, x)` is one edge from plain floats, to draw it. `kan.draw(...)` draws it at 41 places, in the units
  of the reader, and `kan.name(biggest)` says what it looks like: `a + b f(x)` for a line, a square, a cube, a root, a sine, a sine of 2x, a log,
  e to the x or one over x, with packages/fit, and flat for one that moves less than a fiftieth of `biggest`. `kan.say(kan.named)` puts the name
  on the page; `kan.named_a`, `named_b`, `named_explains` and `kan.fitted` are the rest. `kan.clear_points` and `kan.put(x, y)` name points of your own.
- The layer itself cannot be a function of the package, because the way back does not follow a package that reads your memory.

`examples/kan` (see `examples/kan/kan.md`) has two experiments:

- **Laws of physics, read back.** Made-up measurements of a pendulum, the energy of a ball and how far it is thrown. A KAN of 2, 1 and 1
  (30 numbers) against an MLP of 2, 7 and 1 (29), 3,000 steps of Adam: off by 0.0084 s against 0.0307 (the noise alone is 0.0082), 0.435 J
  against 0.498 (noise 0.428), and 4.08 m against 0.338 for the thrown ball, a product that one cell cannot learn (with 3 cells: 0.166 against 0.337).
  Its curves say the law: for the energy the edges are *a line* (height) and *a square* (speed), behind them *a line*; for the pendulum
  the mass is *flat*. Along the length the whole KAN is *a root*, 2.005 sqrt(L), the law says 2.006; but the MLP read that way says 1.994.
- **A KAN head on the conv net of the assignment**, with the same seed: 99.04 percent of the 10,000 against 99.2, with 17,930 numbers in
  the head against 2,570, and 6.4 to 7.5 s a round against 4.5. No better here.

## An agent with tools

`examples/talker` can also be an agent: the model thinks out loud, asks a tool, reads what the tool said, and goes on until it knows (ReAct). All in Plexi, the model too.

    sh examples/talker/get.sh qwen                  Qwen3 4B, 2.3 GB
    ./plexi run examples/talker agent               the questions of examples/talker/questions.txt, one on each line. Every step goes to agent_log.txt

    Thought: I need to find how fast it got.        the model
    Action: search: packages/crowd/example frame    the model, and here it is stopped
    Observation: REFERENCE.md 1005: ... from 45 ms to 1.1 ms ...       the tool, as a turn of the user
    Action: calculate: 45 / 1.1
    Observation: 40.909091
    Final Answer: from 45 ms to 1.1 ms, about 40.9 times faster

- **Turns in the memory of the model.** A system prompt says what the tools are and how a step looks, in the chat template the model learned (`<|im_start|>system`...).
  Every turn stays in `words.ids`, and what the model made of it in its own memory (the KV cache: `brain.all_has` and `all_gives`), so a turn only reads its own words. That
  memory has a size that is known before it runs: `brain.kept` words, 2,034 for Qwen3 4B. The system prompt is read once; each question begins behind it (`keep_mark`, `back_to_mark`).
- **Tools** (`tools.plexi`): `calculate` (`+ - * / ^ ( )`, `sqrt( )`, `17.5% of 2340`, in doubles), `search` (the lines of the docs with most of the words, a rare word counting more,
  as tf-idf does), and `read` (a doc from a line on). Only the files of `docs` can be read. Each answer is cut to some 1,200 letters, so a few fit in the memory of the model.
- **Reading what it says** (`agent.plexi`): it is stopped at the end of the line with `Action:`, or when it begins an `Observation:` of its own, which it never gets to keep.
  `Action: search: x`, `search[x]` and `search(x)` all work, and quotes around x go. No Action and no `Final Answer:` gets a reminder as the Observation. After 6 steps,
  or when the memory of the model is nearly full, it stops without an answer. These functions only look, so `python/tests/test_agent.py` gives them anything.
- **Without a model.** `test_agent.py` builds examples/talker as it is, with a brain of a few lines whose words are bytes and that says what a script says. So the loop, the
  tools and the memory are tested anywhere, also that the system prompt is read once. With Qwen3 4B on the computer it asks the real one too.
- Only main may tell other files to change something, so the turns and the loop are in `main.plexi`, and `agent.plexi` only reads.
- Measured on this Mac, with other work beside it: 4 questions of `questions.txt`, all 4 right, in 10 steps and 90 seconds. The model read 2,043 words at 30 a second and said 633 at 29 (34 ms a word; 21c has 16 ms without other work).

## On the GPU

```
memory { all = 20000 star, packed by field, on gpu }
```

That is all. `each`, and a change of a whole group like `all.place = all.place + all.speed * step`, already say that every item can go at once, and
that is what a GPU does. The code stays the same, and so does the answer, to the last bit. So Plexi can try the cores and the GPU while the
game runs, and let the fastest do it. It looks again now and then.

- A trip to the GPU takes about 0.1 ms, however small the work is. So few things, or simple things, stay on the cores.
- Changes that come right behind each other go in one trip, also in a `count`. If one of them goes wrong, those before it have happened, and the cores go on from there.
- In a trip a change waits for the ones before it only if it needs them. Those that the cores would join side by side (see *Many cores in one file*) can run
  at the same time. If one of those goes wrong, the cores do all of them again, so they only go along if nothing in them can go wrong, or none looks at what was there.
- `./plexi layout` tells which lines may go, and why others stay: sending, adding, putting in order, text, and what touches what are for the cores.
- If something is wrong (an item that is not there, a broken promise), the GPU changes nothing. The cores do it again and tell you.
- **A journey.** What comes behind each other goes to the GPU together, also through `count`, `when` and functions that only change memory `on gpu`. It goes on until somebody asks for something that was
  changed on the way. A word of `examples/talker` is some 370 changes in one trip. As 65 trips it took more than twice as long.
- **Only some rows.** `each all as x at i where i >= from and i < from + many` visits only those, on the cores and on the GPU. The limits have to be plain sums of variables, numbers and single things in memory.
- **One long sum is slow there.** A thread of a GPU is slow, and there are thousands. So cut a long row in pieces with one `each`, and add the pieces in the next. See `pieces` in `examples/talker/brain.plexi`.
- **A table times many rows.** When many rows go through the same table, like the words of a question, let one row of an `each` take four rows of the table and four of those rows, and give back a layout of four `vec4`s: each number of the table is then read once for four, and each number of a row once for four rows of the table. Put the four rows side by side in a `vec4` memory first, so that rows of the `each` next to each other read memory next to each other. See `four_times` in `examples/talker/brain.plexi`: 548 words of a question to Qwen3 4B took 12.1 s one by one and take 2.1 s 64 at a time, with the same words in the answer. Four by eight was slower.
- **Work of another size gets trips of its own.** While Plexi finds out who is quicker, it keeps the quickest turn of each trip. If a trip is sometimes small (a `when` in it was not true) and sometimes big, the small turn counts for the big one too. So `read_some` in `examples/talker` goes two ways, one for one word and one for many, and the trips of many words end after each layer, where the cores look at one number.
- `-DPLEXI_GPU_TIMES=1` tells at the end how long the GPU worked for each `each`. Then each is a trip of its own, so all together it is slower.
- Numbers closer to 0 than 1.2e-38 are 0 in a program with memory `on gpu`, on the cores too, because a GPU has none of those. In a web page they are still there.
- `-DPLEXI_GPU=0` never uses it, `-DPLEXI_GPU=1` always. It needs a Mac. Everywhere else the cores do it.
- `python/report.py`, `python/machine.py` and `python/evolve.py` only look at the cores for now.

One step on an M4 Max, in milliseconds (`bench/gpu.py`, and `examples/galaxy`):

| | one core | all cores | GPU |
|---|---|---|---|
| move 1,000,000 things | 0.48 | 0.10 | 0.24 |
| 200 sums for each of 1,000,000 | 64 | 5.9 | 0.34 |
| 100,000 look for the nearest | 47 | 4.1 | 1.8 |
| 16,000 all pull each other | 188 | 16 | 4.8 |

## Light

`examples/light` makes a picture the way light goes, backwards: from the eye into a room, and on until it finds the light (a path tracer). Every dot is a row of an `each`,
so every ray is one too:

    memory { seen = room for 256000 dot, packed by field, on gpu }
    count pass below 256 {
        each seen as d at i {
            s = trace.path(i, wide, high, pass, seed)        // one path of up to 7 rays, with its own luck
            light = light + s.light
            rays = rays + s.rays
        }
    }
    pictures.keep("light.png", colors, wide, high)

- **What there is**: planes, balls and a square light in the ceiling. Matte (it asks the light directly at each bounce, with a ray to a place on the light that luck chooses, and then goes on more often
  straight up than flat), mirror, and glass (in or back, as often as Fresnel says, in Schlick's way). All in `trace.plexi`, only functions with `->`.
- **Luck with a seed**: `chance.stream(chance.stream(seed, pass), dot)`, and every choice of a path has its own number for `luck`. So it does not matter who works out a dot, or when:
  one core, all cores and the GPU give the same picture, to the last bit, and so does the C of our own compiler. Floats allow it here: nothing is fused, and the GPU rounds as the cores do.
- **A tree of boxes**, built into memory of known size (`scene.plexi`): the balls are put in order along a curve that keeps what is near near (Morton, with `in order ... nearest`), 4 go in a
  leaf, and the leaves are the last level of a whole binary tree in one row, as a heap. Then each level is an `each`, from the leaves up. 4,096 balls need 2,047 nodes, and that is all.
  A ray walks it without a stack: into a box that it meets nearer than what it saw so far, or else to the sibling of the first parent that is a left child. Back at the root it is done.
- The program first makes 8 paths a dot on the cores and 8 on the GPU, compares them, and says how many rays went in a second. Then the GPU goes on to 256, and that is `light.png`.

On an M4 Max, 640 by 400, 1,500 balls: all cores 44 to 45 million rays a second; the GPU 85 to 107 for the first 8 paths (that includes its first trip) and 137 to 138 over all 256
(687 million rays in 5 s). Without a GPU, `on gpu` is the cores, and it says the same.

## On the NPU

The NPU of a chip can do only one thing, big tables of numbers times each other, but that very well and with little power. Nobody can write steps for it, as for a GPU. You
hand over a whole network, and its size can never change. So this is not a word of the language but a package, `packages/npu`:

```
npu.begin(512, 256)                 // 512 numbers for each question, 256 questions at once
npu.layer(weights, 512)             // of each cell all its weights, then the one that is always added
npu.bend("softsign")                // or "relu", "sigmoid", "tanh"
npu.finish(npu.on_npu)              // or on_gpu, on_cores
when npu.state == npu.is_fine { npu.think(questions) }
x = npu.part(0)                     // the first number of the first answer
```

- It has numbers with 16 bits, so about 3 digits. The answer is *not* the same as your own, and that is why Plexi never picks it by itself.
- On a Mac this goes to Core ML, and that decides who does the work. `npu.runs_on(npu.on_npu)` says how many steps are really there. A small network stays on the cores.
- Everywhere else `npu.state` is `is_not_there`. Then do it yourself.
- `examples/chip` does the same network on everything there is. On an M4 Max, 8 layers of 512 for 256 questions: Plexi itself 3.5 ms, Core ML on the cores 1.8, on the GPU 1.0, on the NPU 0.33.

*What to take with you:* the model is written byte by byte in `npu.plexi`, 300 lines without any library. What others call *protocol buffers* is only: which field, how long, and then what is in it.

## A tick that ends in time

    page.tick(16667)            // a tick begins, and it may take this many microseconds: 60 a second
    page.look()                 // page.tick_left: how many it has now. Below 0 it is late already
    page.tock()                 // it ends: page.tick_took, page.tick_left, page.ticks, page.ticks_late, page.tick_worst

- `page.microseconds()` is the clock. It goes round after 35 minutes, but a difference of two that are close is always right, because ints go round too.
- `page.in_time()` after `look` or `tock`: it had time left. `examples/pieces` gives every part of 1,000 pictures 60 ms, and says how many took longer.
- A function with `->` cannot ask the clock, because its answer would be different every time. So `look` writes it down, and the others read that.
- Not yet: a tick that is proven to end in time. That needs to know how long every step takes on this machine, see `./plexi vm`.

## At the same time

    together {
        paddles.update()
        ball.update()
        physics.update()
    }

- Every file sees its own memory as it is now, and all others as they were when the block began.
- Messages arrive when the block is done. News can be read from the next block on.
- So the order inside does not matter, and the answer is the same with or without threads. The program
  times itself and only uses threads if they can save more than 50 microseconds.
- What you know about others is one step old. Say what must change (`push`), not what it must become.
  Setting the speed of a ball to what it was a step ago would undo a bounce.
- Memory that is read by one file while its owner changes it is copied first. `./plexi layout` lists what.

## Many cores in one file

There is nothing to write for this. `bodies.position = moved(bodies.position, bodies.velocity)` says what
happens to every body, and no body has to wait for another. So the program cuts the group in pieces and
gives them to whoever is free, if it was slow enough last time to be worth it.

`in order`, and `sum` of a whole group, still happen one after another. Adding floats in another order gives
another answer.

At the end of an `each` the cores wait for each other, so that the next one sees all of it. Not when it does not need to: the compiler knows
what every `each` reads and writes, and joins those right behind each other, so the cores wait once for all of them.

- **Side by side.** None of them reads or writes what another one of them writes. Their rows go behind each other in one job, and a core
  that is done with the last rows of one takes rows of the next. `asks`, `has` and `gives` in `examples/writer` are three, and all of `weigh` is one.
- **In one pass.** One reads what the one before it writes, but only in its own row (`each cs as c at i { b = a * 3 }` behind one that wrote `a`),
  and both have the same rows. Then a piece of rows goes through both. Only the first of them may stop with a message, or another message could come first.
- What reads another row of what came before (`xs.(i + 1)`, a `sum`, a function that reads it), sends, adds, spills or finds with notes is not joined.
- Every row does the same as before, in the same order, so the answer is the same to the last bit. `./plexi see` says which ones are joined.
  `-DPLEXI_JOIN=0` makes every `each` wait for itself again, to compare.
- On the GPU the same ones need not wait for each other either (`-DPLEXI_GPU_ALONG=0` makes them). See *On the GPU*.

## Touching

Say once, where the memory is made, which fields hold the middle and how far it is to the edges:

    bodies = room for 10000 body, packed by field, touching by position and half

Then ask. For each body, over all others that touch it:

    bodies.shoved = sum(shove(bodies, touching bodies))
    bodies.friends = count(touching bodies)

Or go through the pairs, one after another. Each pair comes once, the one earlier in memory first:

    in order touching bodies as a at i and b at j { ... }

- `shove(me, other)` says what the other does to me. The other works out its own side. So every body only
  changes itself, and cores never get in each other's way. The price is that each pair is worked out twice.
- The answer is exactly what comparing all with all in order would give. How it is found is not your problem.
- Things that only just meet at the edge do not touch. Flat things (size 0 along z) touch if they have the
  same z, so other values of z are other layers.
- Only the file that owns a group can ask what touches in it.
- One huge thing among many small ones is fine, like a wall. Many different sizes work, but slower.

On an M4 Max, one step of 10,000 crates in a heap takes 1.4 ms on one core and about 0.7 to 1.1 ms on all.
Handwritten C on one core takes 0.6 ms, because it works out each pair once. With 100,000 crates Plexi takes
4.4 ms and that C 6.6 ms.

## Names that last

Physics knows where an orc is, `orcs` knows how drunk he is. Where he sits in memory can change, his number never does.
So memory says what the name of a thing is, and everyone can ask for it:

```
memory {
    bodies = room for 600 body, packed by field, named by kind and number
}
...
find physics.bodies as him named is_orc, it.number { ... } otherwise { ... }
bodies.wanted = it.wanted named it.kind, it.number
remove bodies named it.kind, it.number
```

A name is one, two or three ints. After `named` comes your own value, never a field of what you look for. A `where` can
still follow. If two things have the same name, `find` takes the first one, and the other two take all.

It gives exactly what looking at all of them in order gives (`-DPLEXI_NAMES=0` does that, and the tests compare), only
sooner. `python3 bench/many_orcs.py` shows how much that and `near by` help, see below.

## Outside

`plexi` cannot do everything, and C can. Say what is there, and what it is called:

```
outside raylib {
    def circle(vec3 middle, float size, vec3 color)
    def mouse() -> vec3
}
```

A game that says `use raylib` gets the package in `packages/raylib`, and then `raylib.circle(here, 20, red)` draws one.
The function in C is `raylib_circle`. The compiler writes `outside_raylib.h` from what the source says, so if the two
disagree, it does not build. `package.toml` says which C files belong to it and what has to be installed.

- C can do anything, so nothing that we promise holds there. That is why a function with `->` cannot go outside, and
  nothing that runs `together` can. Remember what has to happen, and do it when the world stands still. See
  `examples/orcs/sounds.plexi`.
  The clock (`page.microseconds()`) is outside too, so a function that reads it gives nothing back: write what it found to memory, and read that
  on the next line. Why, and what could come instead: docs/LESSONS.md.
- Outside understands int, float, bool, vec3, vec4, mat4 and text. Text can be a `part` of memory, and C gets a copy.
- `def quads(many quad all)` gives C a whole group with one call: `raylib.quads(screen.pieces)`. In C that is a pointer and a
  count, and nothing is copied. The group must be packed by item.
- A game without `boxes` finds its own way to the screen. `python/play.py` calls `start()` and then `update(dt)`, until `over`
  in the memory of main is not 0. If `again` is not 0 while you edit, it starts over.
- The package raylib has no opening or loading: say what you want to see and hear each frame. So it also works when
  the game changes while you play.
- On a Mac, `packages/raylib/mac.m` does the same work with Metal, and nothing has to be installed. No game knows the difference, and
  a rehearsal has the same checksum. `PLEXI_RAYLIB=1 ./plexi play ...` still uses raylib. A package can have more ways like that:
  `code`, `mac`, `silent` and `web` in its `package.toml`.
- `PLEXI_SILENT=1 ./plexi play ...` uses the silent version of a package, without a window. Tests do that too.

## A function for a whole group

    def mean(many float all) -> float { return sum(all) / as_float(count(all)) }

    mean(prices)            a group of floats
    mean(orcs.mood)         one field of a group
    mean(orcs.place.x)      or a part of a field

The compiler makes a version of the function for each group that you give it, so nothing is copied, and it works however that group is packed. The function can only look at it,
unless the call says `into`:

    def fill(many weight table, int t) {
        each table as me at i { is = tensors.value(t, i) }
    }
    fill(into letters, t)       this version of fill may change letters, and nothing else
    fill(into order, t)

Only who may change that memory can say `into`: its own file, or a function that got it with `into` itself. A version is made for
each memory, so the compiler still knows every place that changes it, as if the lines were written there. Nothing is a pointer.
If the function changes what it was given and the call has no `into`, the error says to add it.
A field can have the same name as a variable in the function: that is sorted out.

Only some of the rows? Say which:

    average = stats.mean(people.age where town == 3 and age > 18)
    link    = stats.goes_with(people.age where town == 3, people.mood where town == 3)
    many    = count(people where town == 3)
    high    = sum(prices where prices > 10)             a group of plain numbers is about the numbers themselves

The rows are copied to memory of their own first, right before that line, and you can see that memory in `./plexi layout`. So this is for a line that is done once: not for the question of a `repeat until`,
and not in an `each`. A function that gives something back cannot do it either, because it never changes memory.

With this, `packages/stats` can say what R and SPSS say: `mean`, `middle`, `spread`, `at_part`, `goes_with` (correlation), `slope`, `different_by_chance` (t test), `kinds_by_chance` (anova).
It was compared with Python for groups of 3 to 5,000.

A t test gives a whole answer, as R's `t.test` does: a layout `t_test` with `t`, `df`, `p`, `difference` (of the means), and `low` and `high`, where the real
difference is 95 times in 100.

    it = stats.welch(trial.bp where group == 0, trial.bp where group == 1)     t.test(a, b): Welch, df by Welch-Satterthwaite
    stats.student(a, b)                                                         t.test(a, b, var.equal = TRUE): one pooled spread
    stats.paired(before, after)                                                 t.test(a, b, paired = TRUE)
    stats.welch_sure(a, b, 0.99)                                                and student_sure, paired_sure: another level than 95 of 100

Checked against what R prints for its own `sleep` data (Student, 1908): Welch t = -1.8608, df = 17.776, p = 0.07939, -3.3655 to 0.2055.
It also counts how many fall in each piece (`stats.count_in(ages, 0, 100, 10)`, into `stats.counted`: a histogram), and knows four kinds of chance, each with how high the curve is, how much is below, and luck by it
that is the same for the same question: a bell (`bell_height`, `bell_below`, `bell_luck`: normal), all as likely (`even_...`: uniform), so many yes in n throws (`tries_exactly`, `tries_up_to`, `tries_luck`: binomial) and
so many times something happens (`times_...`: Poisson). Compared with scipy.

`packages/judge` says how good a guesser is, as scikit-learn does: `judge.confusion(truth, guess, kinds)` fills `judge.table` (the confusion matrix), and then `judge.right()`, `precision(k)`, `recall(k)`, `f1(k)` and `f1_of_all()`.
`judge.many(k)` is how many were k, `f1_by_many()` the f1 where each kind counts as often as it was there (weighted), and `judge.report()` writes all of it in `judge.words`,
a line for each kind and the averages, as `classification_report` does: `page.piece(judge.words, 0, count(judge.words))`.
With a score for each, `judge.curves(truth, score)` walks from the surest down: `judge.false_alarms` against `judge.found` is the ROC curve, `judge.area` the area under it, and `judge.found` against `judge.exact`
the precision-recall curve, with `judge.exact_area` (average precision). It needs no sorting of its own: `in order score as s at i nearest 0 - s` visits the highest first. See `examples/guesses`, where 15 of 100 are yes.
`packages/random` is luck from 128 bits instead of 32: Philox4x32-10 (Salmon, Moraes, Dror and Shaw, 2011), in Plexi, the same bits on the cores, on Metal and in WebAssembly. It is a function of the seed, the row and k, without a state:

    random.even(seed, row, k)        from 0 up to 1, and random.even_double with 53 bits        random.pick(seed, row, k, n)     from 0 up to n
    random.bell(seed, row, k)        0 on average, spread 1, and random.bell_double             random.bits(seed, row, k)        all 32 bits
    random.even_in(seed, part, row, k)        one number more, for a round or a picture. Also bell_in, pick_in, bits_in, even_double_in, bell_double_in

Two seeds, parts, rows or k never ask the same question, and neither do `even` and `bell` with the same k. With `chance.stream` they can: a seed and a row become one int, so two seeds that are not
neighbours may have rows in common (of 100 seeds at random with 1,000,000 rows each, about 2 pairs do), and `numbers.bell(who, k)` uses `luck(who, 2 * k)` and the one after it. `luck` has 24 bits, so its
bell ends at 5.8 from 0, and that of `random` at 6.8, or 8.6 in doubles. `luck` is a much shorter sum, and fine for games, first weights and small trials. Doubles stay on the cores. `bench/luck.py` has the tests of both.
`packages/chance` is for how sure an answer is. Luck with a seed: `who = chance.stream(seed, i)` gives row i a who of its own, and `luck(who, 0)`, `luck(who, 1)` ... are its numbers.
So a Monte Carlo is an `each`, every row on its own, on all cores, and the same seed gives the same answer, to the last bit, also on one core and in the slow machines:

    each hits as h at i { h = darts(seed, i) }                  in darts: who = chance.stream(seed, row), and luck(who, k) for each throw
    sure = chance.share_between(sum_of_hits, tries, 0.95)       where the real share is, 95 times in 100: sure.low and sure.high (Wilson)

`chance.mean_between(heights, 0.95)` is the same for a mean, with t, so few numbers are fine too. `chance.bootstrap(heights, 5000, seed)` draws them again 5000 times, as many each time and some twice,
all rounds at once: `chance.again` has the means, and `chance.again_between(0.95)` the middle 95 of 100 of them. No curve is needed for that. `chance.bell_at(0.975)` is 1.96 (z) and `chance.t_at(0.975, 4)` is 2.78.
Bayes: what you thought first and what you saw give what you think now. For a share that is a beta, `chance.beta_after(chance_beta(1, 1), 7, 3)`, with `beta_mean`, `beta_most`, `beta_spread`, `beta_height`,
`beta_below` and `beta_between(b, 0.95)`. For a number that is measured with a known spread it is a bell: `chance.bell_after(chance_bell(1200, 50), measured, 2)` and `bell_between`. Any other curve goes on a grid:
`chance.grid(0, 1, 1001)`, then `chance.grid_times(likely, seen)` for each thing seen, where `likely(place, seen)` is a function of yours, and `grid_mean`, `grid_most`, `grid_between`.
A walk (Metropolis) needs only the log of a curve, up to a factor: `chance.walk(log_height, start, step, 100000, 1000, seed)` keeps 100,000 places after 1,000 to warm up in `chance.walked`
(`walked_between(0.95)`, and `chance.taken` says how many steps were taken), and `chance.walks(log_height, start, step, 4096, 300, seed)` sends 4096 walkers at once, each with its own luck, to `chance.ends`.
It was compared with the tables of z and t, with Wilson's formula, and with the area under a beta. Curves of chance as values, naive Bayes and a roll are in [`packages/bayes`](#what-you-thought-what-you-saw-and-what-you-think-now). See `examples/odds`: pi with 16.7 million darts, a coin in four ways that agree, a bootstrap of twelve waiting times
next to t, and a table that is measured five times.
`packages/fit` is for one number that follows from up to 40 others (linear regression): slopes, how unsure they are, and how much it all explains. It was compared with exact fractions.
With weights, beliefs and ridge, and for curves of your own by Gauss-Newton, see [least squares](#least-squares-as-gauss-did-it).

`packages/matrix` is for tables of numbers, as in MATLAB. A table is a row of numbers, line after line. `A * B` is a question for each number of the answer, so all cores share it:

    each c as x at i { x = matrix.times(a, 3, b, 4, i) }      a has 3 on a line, b has 4

Up to 300 equations at once (`A \ b`) go in with `matrix.put` and `matrix.wants`. After `matrix.solve()` they are in `matrix.answer`, and `matrix.is_one` says if there is exactly one answer. It was compared with exact fractions.

`packages/system` is for what moves when you push it: springs, motors, heaters. It is `tf` and `step` of MATLAB, up to s^8:

    system.begin()
    system.over(1800)            (1800 s + 20000) / (300 s^2 + 1800 s + 20000): the highest power first
    system.over(20000)
    system.under(300)
    system.under(1800)
    system.under(20000)
    system.pushed(10, 4)         push 10, and look for 4 seconds
    chart.line("the car", system.times, system.answers)

`system.highest`, `system.ends_at` and `system.settled` say how far it went, where it ends and after how long it is quiet. `system.go(push, seconds)` is one small step, for a push that changes. See
`examples/curb`, a car that drives up a curb. It was compared with the exact answer. What is not a straight line, like a wheel that leaves the road, cannot be said this way.

`system.take(state.over, state.under)` takes one from a state-space model of `packages/state` (see [state space](#state-space-a-model-lqr-and-a-kalman-filter)).

`system.find_poles()` says what makes it go: `system.poles` and `system.zeros` (where the bottom and the top are 0, as arrows: x forward, y to the side), `system.is_steady`, and the fraction in pieces,
`over / under = system.direct + parts.0 / (s - poles.0) + ...`. Others call that the Laplace transform and its partial fractions, `tf2zpk` and `residue` in MATLAB and scipy. Then `system.knocked(3)` is the answer to one short hard knock
(`impulse`), and `system.exactly(10, 4)` the same as `pushed(10, 4)`, but as a sum of e^(p t), without small steps. Inside, the roots are found with doubles, all at once (Durand and Kerner). Two poles at the same place are not there yet.

`system.shaken(0.1, 100)` asks something else: if you shake it, slowly first (0.1 times in a second) and then quicker and quicker (100 times), how much of that comes out? `system.follows` is how many times as much, for each of
`system.shakes`, and `system.behind` is how late, in degrees. `system.rings_at` is where it answers most: there a glass sings and a bridge swings. Others call that a *Bode plot*, and `bode` in MATLAB.

    system.shaken(0.1, 100)
    chart.begin("How much of the road does the driver feel?", "bumps in a second", "times as much")
    chart.by_tens(true, true)                                 1, 10, 100 and 1000 are equally far from each other
    chart.line("the car", system.shakes, system.follows)

`packages/waves` says which waves a sound is made of: the Fourier transform, `fft` of MATLAB and numpy. `waves.take(sound)`, maybe `waves.hann()`, then `waves.split()`, and `waves.out.k` is the wave that goes round k times in the
row, `waves.power.k` how loud it is. `waves.loudest(44100)` is the main frequency, also between two k, `waves.loudest_ones(44100, 3)` the three loudest, and `waves.back()` makes the sound again. A row is 2 to 65,536 long,
a power of 2, and `waves.slow()` does any length, one question for each frequency. Every round of the trick is an `each` (Stockham's way: each number of the next round looks at two of the one before), so it is
ordinary Plexi on all cores. A row without a side is done as one half as long, with a side. 65,536 numbers take 0.9 ms on one core, numpy takes 0.26. See `examples/filters`: three notes in noise, found to 0.04 times a second.
Filters, for sound that comes in pieces: `waves.low_pass(44100, 1000, 0.7071)`, `waves.high_pass(...)` or `waves.band_pass(44100, 659, 8)` (the rate, where, and how sharp: 0.7071 is as flat as it goes,
more rings at the edge), then `waves.filter(piece)`, and `waves.filtered` has it. The next piece goes on where this one stopped, so pieces of 1024 give exactly what all at once gives; `waves.quiet()` begins again.
`waves.gain(440, 44100)` says how much of a wave of 440 comes through. They are the biquads of the Audio EQ Cookbook, one number after the other, and compared with it in doubles: with a bend
far below the rate, like 60 of 44100, a float has too few digits and it is 1 in 1000 off. See `examples/filters`: a low, a high and a band pass each keep one of the three notes.

**Hamilton's way** needs nothing new: write how much energy something has, and the slopes say how it moves. `d q / dt = d energy(it.q, it.p) / d p` and `d p / dt = -d energy(it.q, it.p) / d q` in an `each ... for dt`, or a step by leaps
(half a push, a whole move, half a push), which keeps the energy over a long time. `examples/orbits` has a spring, a pendulum and a planet, three lines each. After 1,000 rounds of the planet, steps of 0.1 by tries
have lost 74 percent of its energy, and by leaps 0.04.

`packages/chart` makes a picture of numbers, as an SVG file. A browser shows it, and it has a set of colors for a dark screen:

    chart.begin("People who drink more feel better", "beers in a week", "mood")
    chart.dots("people", people.beers, people.mood)
    chart.straight("the line that fits", start, slope)        only as far as there are numbers
    chart.keep("mood.svg")

`chart.line` goes from one place to the next, and `chart.bar("Bern", 12.5)` makes bars, which always begin at 0. Between dots, more than three colors are hard to tell apart.
`chart.columns("recall", recall)` makes bars that stand, one at 0, 1, 2 and so on for each number, and a second or third group stands beside them. `chart.squares(judge.table, 10)`
draws a table of 10 by 10 whole numbers as squares, line after line, with the number in it: the more of its line, the darker. That is how a confusion matrix looks.

`packages/trace` is a line on the screen, for while it happens: `trace.put(0, mistake)` in every step, and `trace.draw(corner, wide, high, trace.by_tens)` in every frame. It has 512 places for each line, and if they are full, every two
become one. So all of it is there, from the first step on, also after a week. See `examples/learn`.

**A program that is not a game** has a `start()` and no `update`. `./plexi run` makes it, runs it once in its own folder, and that is all. Two packages help:

    use table
    use page
    use stats
    memory { ages = room for 10000 float }
    def start() {
        table.open("people.csv")                        the first line says what the columns are
        age = table.column("age")                       it stops if there is no such column
        count r from 1 to table.rows() { add table.number(r, age) to ages }
        page.words("average age")
        page.number(stats.mean(ages), 1, 40)            1 digit behind the dot, and it ends at letter 40
        page.next()
        page.show()                                     or page.keep("answers.txt")
    }

An empty cell gives 0, and `table.is_number(r, age)` says if there really was a number, so look at that when people may leave something out. `table.find_kinds(town)` gives every word that comes back a number.
A table can be 64 million letters and 4 million cells. A comma inside a number is not read. `examples/survey` has all of it.

**Tables to ask things of**, as pandas and Polars ask them. Memory `packed by field` is already how those keep a table: a column for each field. So the rows are a layout of yours:

    layout sale { int day, int store, int product, float amount }
    layout sold { int town, float amount }
    memory {
        sales  = room for 2000000 sale, packed by field
        stores = room for 100 store, packed by field
        both   = room for 2000000 sold, packed by field
        order  = room for 2000000 int
    }

    table.read("sales.csv", sale, into sales)                       pd.read_csv("sales.csv")
    big = count(sales where day > 334 and amount > 50)              len(sales[(sales.day > 334) & (sales.amount > 50)])
    sorting.down(sales.amount, into order)                          sales.sort_values("amount", ascending=False)
    table.group_by("store", sales.store, sales.amount)              sales.groupby("store").amount.agg(["count", "sum", "mean", "min", "max"])
    table.write_groups("by_store.csv")                              .to_csv("by_store.csv")
    table.join(sales.store, stores.store)                           sales.merge(stores, on="store")
    in order table.pairs as p { add sold(stores.(p.right).town, sales.(p.left).amount) to both }
    table.write("both.csv", sold, both)                             both.to_csv("both.csv")

- `table.read` gives each field the column with its name, in any order; columns that no field wants are left out. A field is an `int`, `float`, `double` or `int64`.
  A column with words, like a town, goes in an `int`: the same word is the same number in every file that is read, so two tables can be joined on it, and `table.word(n)` says where its letters are
  (`page.piece(table.spoken, w.from, w.long)`). When a column has numbers above and a word below, it stops and says which row.
- A word is asked for by its word: `trial where group == "drug"` is `group == table.code("drug")`, in both compilers, so it does not matter which word came first in the file.
  A word that no table had stops. `table.label("band", "child")` makes a word of your own for a recode, and band is written as words.
- An empty cell, `NA`, `NaN`, `.` and the codes of `table.missing("age", "99")` are missing: `nan` in a float or double, `table.missing_whole` in an int. Never 0. `table.is_missing(x)`,
  `table.describe(x)` (n, missing, mean, sd, min, max of the rest), `table.count_missing(x)`, and groups have `valid` and `sd`. `table.worked_out("bmi")`: a field that is not in the file.
  `table.join_left` keeps a left row without partner (right -1), and `table.cross(name, a, name, b)` counts each pair, with the chi-square. All of it beside SPSS and R: [DATA.md](DATA.md).
- `table.group_by(name, keys, values)` makes `table.groups`: `key`, `rows`, `total`, `mean`, `min` and `max` for each key, ordered by key, and words by their letters. `table.group_of.r` is the group of row r.
  Each group adds its own rows in the order they came, in an `each`, so all cores give the same bits as one. With `where` it takes only some rows: `table.group_by("store", sales.store where day < 100, sales.amount where day < 100)`.
- `table.join(left, right)` puts the right keys in a table of known size (a hash join) and gives `table.pairs`: `left` and `right`, every row of the left with every row of the right that has its key,
  in the order of the left, and for one left row in the order of the right. Rows without a partner are left out, as in an inner join.
- `table.write(file, layout, rows)` writes the names of the fields first. An `int` field with the name of a column that was read as words is written as the words again. A float has as few digits as it needs
  to be the same float again, a double has at most 15 that count, so 0.1 stays 0.1, and very big or small ones look like 3.4e38. `table.write_groups(file)` writes the groups, with the name of the key first.
- `sorting.up(xs, into order)` and `sorting.down(xs, into order)` give the rows by one column, smallest or biggest first, and two that are the same keep their order. It is `in order ... nearest` of the language, eight bits at a time.
- They are ordinary Plexi in `packages/table`, so the answers are the same in C, on all cores, in WebAssembly and in both slow machines, and whichever compiler made them. `examples/bakery`: a million made up sales of 40 bakeries,
  group by in 3 ms (about 340 million rows a second, 48 million with 100,000 groups) and the join in 2 ms, on an M4 Max.

`packages/numbers` has powers, logarithms and angles, and `packages/physics` balls and springs.

## Text

Text in memory is bytes, and most letters are more than one: "é" is two, a Chinese letter three, a smiley four (UTF-8). `packages/texts` thinks in whole letters, and it hands
back views, where something begins and how many bytes it has, as `part` does. So nothing is copied.

    use texts
    memory { book = room for 1000000 byte }
    def start() {
        load book from "book.txt" otherwise { stop "no book" }
        n = count(book)
        at = texts.first_at(book, 0, n, "dragon")                 the first byte of it. -1: it is not there
        letters = texts.letters_in(book, 0, n)                    letters, not bytes
        texts.split_lines(book, 0, n)                             texts.cuts: where each line is, without its end
        texts.clear_made()
        texts.add_upper(book, 0, 100)                             texts.made is new text: big letters, numbers, pieces
        texts.add_number(2.5, 2)
        texts.pattern("[a-z]+@[a-z]+\.(com|org)")
        hit = texts.found_in(book, 0, n)
    }

- **Letters.** `letter_at` gives the number of a letter (Unicode) and `letter_size` its bytes. `after_letter`, `before_letter` and `letter_start` step by letters, so a cut never goes
  through one. Bytes that are no letter (cut off, written too long, or only half of a pair) count as one letter each, and `first_bad` says where the first one is. `add_letter(233)` writes one.
- **Kinds.** `kind_of`, `is_letter`, `is_decimal`, `is_white`, `is_upper`, `is_lower`, `upper_of` and `lower_of` know all 1,114,112 numbers of Unicode 16, from tables that
  a program wrote from Python's `unicodedata`. A letter that becomes two others when it is big, like ß, stays as it is.
- **Without accents.** `plain_size(c)` and `plain_of(c, n)` give a letter without its accents, as NFD without the marks (Mn) does it: é is e, a mark alone is nothing, a Korean
  syllable its two or three parts. `add_plain(book, from, long)` writes a whole text so into `texts.made`. For all of Unicode 16, from a table that Python wrote too.
- **Finding and cutting.** `first_at`, `last_at`, `times_in`, `starts_with`, `ends_with`, `trimmed_from` and `trimmed_long`. `split` cuts at a text as Python's `split(",")` does,
  `split_white` as `split()` does, and `split_lines` at the ends of lines. The pieces are in `texts.cuts`. `add_replaced` and `add_cuts` make new text in `texts.made`.
- **Numbers.** `add_int` and `add_number(x, digits)` write them exactly as Python's `f"{x:.2f}"` does, also for the biggest and smallest floats. `is_int`, `int_of`,
  `is_number` and `number_of_text` read them back, `-1.5e-3` too.
- **Patterns.** `pattern(...)` makes a machine of it once, and then `found_in`, `whole_match`, `match_long` and `match_at` read every byte only once, whatever the pattern is.
  So `(a|a)*b` cannot take years, as it can elsewhere. It is a `->` function, so all cores can ask it at once: `each lines as it { hit = texts.found_in(book, from, long) }`.
  It knows letters, `.`, `[a-z]`, `[^ ]`, `\d \w \s`, `* + ?`, `{2,5}`, `|`, `( )`, `^` and `$` (for the whole pattern), and `\u{e9}` for a letter by its number.
  `[ ]` takes any letters, also as ranges: `[à-ÿ]`, `[α-ωΑ-Ω]`, `[^а-я ]`, `[\u{4e00}-\u{9fff}]`. `\d \w \s` are only the ones of ASCII, as Python's `re.ASCII`. Not yet: where the groups were.
- **Letters in the source.** A text in quotes can have any letter: `add "Ωμέγα, ça va? 😀" to out`. It is its bytes in UTF-8, so `"é"` is 2 bytes, and only a text of one
  byte, like `"a"`, can be a `byte`. A tab or a newline in quotes is still no good.

### Text made of values

    memory {
        out   = room for 1000 byte
        why   = room for 100 byte
        given = room for 200 byte
    }
    def start() {
        load given from arguments otherwise { stop "too many words" }      ./plexi run prog.plexi a b: "a", a newline, "b", a newline
        add "row ${r} has ${n} values, the mean is ${mean, 2}", newline to out
        add "${x}, ${y}: ", part(name, 0, count(name)), "!" to out
        when n == 0 {
            add "row ${r} is empty" to why
            stop why
        }
    }

- **Values in a text.** In `add "..." to out`, what stands between `${ }` is a number: `${n}` is the whole number (a float is cut, as `as_int` does it), `${mean, 2}`
  has 2 digits behind the point, rounded, from 0 to 9. A comma outside the quotes adds the next piece as it is: a text, a `part(...)`, a byte or `newline`. A `{` or `}`
  alone is a letter as always, so CSS and JSON need nothing new. The compiler makes plain adds of it, and a few lines that write the digits, so it works everywhere, also in the slow machines, and needs no
  memory of its own. The whole part of a number has to be smaller than 2,147,483,648.
- **`stop why`** says what is in a memory of bytes, instead of a text in quotes, with the line in front of it as always.
- **`load given from arguments`** has the words the program was started with, each with a newline behind it: `./plexi run prog.plexi a b`, `./prog a b` for the C of
  `selfhost/build.sh`, or behind the folder for WebAssembly. None is fine too, and then `given` is empty. If they do not fit, `otherwise` runs. They can only be read.

## A matrix in one line

Memory with rows and columns can be filled as it is written on paper, rows by `;` and numbers by `,`:

    memory { A = 2 by 2 double }
    def start() { A = [0, 1; -k / m, -c / m] }

Each place has maths in it, and a line may break inside the `[ ]`. Every number is worked out before the first one is written, so `A = [A.1.0, A.1.1; A.0.0, A.0.1]` swaps the rows. The sides
have to be those of `A`, and the numbers fit by the same rules as `A.0.0 = ...`: a plain `0` is fine in a double, a float in a variable is not, and a unit inside is not checked. Only for `double`,
`float` and `int`, memory with two sides, and a file fills only its own. Anywhere else a `[` is still not Plexi: it is `a.i`, not `a[i]`.

## Something given to a function

A function, a file, a layout or a table can be given by its name. The function says what it wants with `def`, `file`, `layout` or `table`:

    def leap(def energy, float q, float p, float dt) -> vec3 { ... d energy(q, p) / d q ... energy(there, pushed) }
    def score(file world) -> float { return sum(world.scores) }
    def strongest(layout thing, many thing all) -> int { ... }

    energy.leap(bob, q, p, 0.01)               a function of main, or other.name of another file. Without ( )
    coach.score(world)                          a file of the program, or main
    lab.strongest(enemy, enemies)

For every different gift the compiler writes a copy of the function, with the name in the place of the word (`leap_with_main_bob`), and the
call goes to that copy. That happens before anything else, so the copy is ordinary Plexi: slopes like `d energy(q, p) / d q` work, `into` can be passed
on, and every check sees who reads and writes what, as if the lines were written there. Nothing is a pointer, and nothing is decided while
it runs. A function that is given something and that nobody calls is not there at all, so it is not checked either, and an editor only knows its words where a program calls it.

- **A table that knows its sides.** `table double p` (also `float` and `int`) is memory with rows and columns, like `a = 3 by 4 double`, of this file or another one:

      def dot(table double p, table double s, int row, int col) -> double {
          return sum(p.row.j * s.j.col for j)
      }
      x = dot(a, b, 1, 2)                     instead of dot(a, 4, b, 3, 1, 2, 4)

  In the function `p.i.j` is one number, `lines(p)` and `columns(p)` are its two sides as whole numbers, and `p` can be given on, also to a `many`. The sides are those memory was made with, so a
  function for a smaller part takes how much of it counts as an `int`. It is only looked at, unless the call says `into`; memory with one or three sides or of
  another type is refused. A slope goes through it, `d cost(w, x) / d x`, but blame (`after think()`) does not go into a function that reads the weight itself, as always. `many` stays one long row. A call in `${ }` is not
  seen: put it in a variable first. `table kinds of ball { }` in a file is something else, and stays what it was.
- **A function that fills a table.** The call says it, as for a `many`, and only the file that has the memory can (or a function that got it with `into` itself):

      def times(table double p, table double s, table double made) {
          count i below lines(made) { count j below columns(made) { made.i.j = sum(p.i.k * s.k.j for k) } }
      }
      lab.times(a, b, into c)

  It changes it with `made.i.j = ...`, `made = [1, 0; 0, 1]` or `each made as x at i, j { x = ... }`, or gives it on with `into`. Do not give `c` also as `a` here: then it reads what it just wrote.
- `packages/sorting`: `sorting.sort(cheaper, prices, into order)` and `sorting.sort_rows(enemy, weaker, enemies, into order)`. A heap, in order
  itself: n log n, nothing more is needed, and two that are as good as each other keep the order they had. By one column it is easier: `sorting.up(prices, into order)`, `sorting.down(...)`.
- **Each field of a layout.** In a function that is given a layout, or anywhere, `each field of thing as f at k { }` is written out once for every field before anything else, in its own `{ }`.
  There `f` is the field, `f.name` its name as a text (`count(f.name)` is how many letters it has), `f.kind` its type and `k` its place. With `int(x)`, `float(x)`, `double(x)`, `int64(x)` and `byte(x)`, which are `as_int(x)` and the others,
  one line fills any row: `each field of thing as f at k { one.f = f.kind(values.k) }`. That is how `table.read` and `table.write` work for every layout, without anything that is decided while it runs.
- `energy.leap(energy, q, p, dt)`: one step of a thing that you only give the energy of (Hamilton). The motion comes from the compiler's
  slopes, and the energy does not run away over many steps. The energy needs a q and a p, by those names.
- `examples/given` shows all three.
- A copy may give its own words further (`sink(earlier, xs, into order, ...)`), and gets its own copy. One that gives itself something new
  each time is stopped after 20 rounds.

## Packages, and more than one way to do something

    ./plexi packages                                 what comes with plexi
    ./plexi get mygame                               bring back exactly what is in packages/lock.toml
    ./plexi update mygame                            the newest of what came from git

    ./plexi package add examples/mygame https://somewhere/dice.git v1.2
    ./plexi package look packages/crowd
    ./plexi package try packages/crowd

A package is a folder with one `.plexi` file. It comes from a folder or from git, at one exact commit, and
`packages/lock.toml` in the game remembers which. There is no website that knows them all. Because `plexi` has no other way
out than `load`, `save` and `outside`, `look` can say what a package can reach before you use it: "reads files", "runs C
code", or nothing at all. C code can do anything, so only add that from people you trust.

A package can be a contract. `crowd.plexi` finds the closest one of a kind by looking at everyone, so anyone can see it is
right. The files in `ways` do the same, smarter. `trial.plexi` gives them all a hard time, and every answer must be the
same to the last bit. So any way can be used in any game, and it does not matter who wrote it, a person or an LLM.

`./plexi evolve GAME` then finds what fits a game: the way of each package, how memory is packed, how many cores, and
more. You say what counts: `fast`, `smooth`, `battery` or `memory`. The result goes in `chosen.toml`, and never changes
what happens in the game. In `packages/crowd/example`, a frame with
6,000 fireflies goes from 45 ms to 1.1 ms on an M4 Max, not counting the drawing itself.

## Contests, and more than one way to win

A contract in `contest/` says what goes in and what has to come out, and nothing about how. There are three: `sort` (the same list, in order), `way` (how many
steps to the closest beer, for each place of a map) and `pull` (everyone pulls everyone). `./plexi contest sort` makes programs from genes, all of them
ordinary Plexi. The contract throws out what is wrong, and the good ones have children.

There is not one winner, because "the best" depends on what you have little of: `fastest`, `least memory`, `least work` (of all cores added up, that is what
empties a battery), `one core`, and `balanced`. For each child we first pick what counts, so good ones of every sort stay alive. Their source is in `build/contest/`.

`./plexi contest team` runs all three jobs at the same moment, and looks for who fits with whom. What counts is when the last one is done. You can say what
there is: `team cores 6 memory 24`, or that work counts: `team battery`. What came out is in [contest/TEAM.md](../contest/TEAM.md).

- Put a file with the right `def` in `contest/ways/NAME/`, and it competes too. It does not matter who wrote it.
- Times mean nothing when a computer is busy, so a contest waits until it is quiet, at most 20 minutes (`CONTEST_WAITS=60` for longer), and tells you if it gave up.
- In a team they are programs of their own that begin at the same moment, not yet files of one program. And how much of the GPU or of the way to memory they use is not
  counted apart. It only shows in the time.

## The slow machine

A clock says how long something takes. It does not say why. `python/vm.py` runs a program one small step at a time on a machine that we made ourselves, and shows what
every line waits for. An AI can read it too, with `--json`.

```
./plexi vm examples/meadow "start()" "one_step()"            what takes the time in the last one, and because of what
./plexi vm examples/meadow "start()" --text                  the program in our language in the middle. Change it, and run the .middle file
./plexi vm contest/way.plexi "fill(0, 1)" "is_right()" --stop main:57       stop at a line, and show all names
        --fetches 20        what came from far away, one by one
        --pack map by field try another packing. The answer cannot change, only the fetches
        --cores 6   --gpu   pretend
        --beside PROGRAM "f()"      two programs at once: who throws whose memory out of the cache?
```

    def visit "visit" (i steps) -> () in main
      @66
        check map i                     stops if there is no row i
        %1 = get map.ground i           a fetch. Memory has a name, a row and a field here, and no address
        %2 = ne %1 1
        unless %2 go L2                 a jump, so a core has to guess

It pretends to have the caches of a fast core of an M4 Max (128 KB of its own, 16 MB for six cores), a guesser for jumps, and a clock that knows which step
needs what. What it is good for: the flood in `python/contest.py way` seemed to wait for memory. The machine said no, it is one `when` that goes either way, and the
core guesses wrong 380,000 times. `contest/ways/way/no_guess.plexi` leaves nothing to guess, and takes 1.2 ms instead of 2.7.

- **The answer is exact.** Ten games give the same bits as the C, and the same words when something is wrong. Programs from genes keep their contract (`python/tests/test_vm.py`).
- **Its clock is a guess.** For 118 programs on one core that were not used to set it: half were within 1.3 times the real time, nine of ten within 1.8, and the worst was 2.8 times off.
  It put them in nearly the right order (0.93, where 1 is perfect). Of two programs that are close it can name the wrong one, and it did. So it says where to look, and `python/contest.py` decides.
- With more cores, its time was never compared with a real clock. The time of a GPU it does not know at all, only the number of trips.
- C does several rows at once in simple loops. The machine does not, so those look too slow. Where a program finds things with notes (`near by`, `named by`, touching) it looks
  at all of them. The report says at which lines.
- It does not write files, `load everything` does not work, and everything outside answers 0. The sizes and speeds are of one Mac: `bench/waiting.c` measures them.

### See inside

`./plexi see` runs on the same machine, and is written for a model that looks (an AI, or `evolve`), and for you. One JSON with `--json`, or a short text:

```
./plexi see examples/learn "start()" "net.learn()"           where a step of learning goes, and what to rethink
        --live 5000000      a line of JSON every 5 million steps while it runs. A line `stop` on stdin stops it
        --from 1000000      the steps it writes down one by one begin there      --order 400   that many
        --cores 6 (if not said)   --gpu   --pack map by field   --no-try
```

- `functions`, `lines`: time and steps, and why: work, memory, the big cache, wrong guesses, a number that was still being written.
- `loops`: the loops that ran most, the innermost first. How much of it ran on one core, what kind of steps, what it read and wrote.
- `order`: the steps as they ran, as runs of one line on one core, with the rows of the `each`.
- `eaches`: how often, how many rows, how long the cores waited at its end, what it reads and writes, if it needs the `each` before it, and if the C compiler
  joined it with the ones before it (`joined`: side by side, or in one pass, see *Many cores in one file*). The slow machine itself still waits at the end of every one.
- `walks`: how a line goes through memory: in order or jumping, by how many bytes from one row to the next.
- `rethink`: what to change, the most first, with the reason. A change of packing needs no new compile, so it tries it and says what it did, and if the answer stayed the same.

What it found in `examples/learn`: the way back that the compiler writes (`d mistake / d to_first.is after think()`) does 62% of all steps in loops on one core,
because they add into the weights from all rows, and the other five cores have nothing to do. The `each` of the way there uses all six. In real C on 1 core that
version takes 2.3 ms a step, and 1.8 with all cores; the way back by hand, with an `each` for every layer, takes 4.3 and 1.8. So the machine was right that the way
back is on one core, but it made the gain look 4 times as big: C does those simple loops 4 to 8 at once and the machine does not. It says that now, next to the loop.

## Somebody who keeps trying

`python/improve.py` is for a person or an AI that sits with a contest for a while. `./plexi improve sort brief` prints the contract, the best way so far, what it waits for, and what was tried before.
`./plexi improve sort judge FILE "the idea"` says if a new way is right and faster. If so it is kept in `contest/ways/`, and either way it goes in the diary next to it.
`./plexi improve sort ask COMMAND 10` does that ten times with whatever command you give it. It sends nothing anywhere by itself.

- What comes back is not trusted. It runs on the slow machine first, so it cannot hang the computer, touch files or ask anything outside. And it may not change the question: a sorter that
  makes all numbers 0, and also what the contract remembers, is thrown out.
- What counts is all kinds of lists together, where twice as fast on one is worth as much as on any other. Less than 2 percent is not kept, because that can be luck.

## Promises

    def between(float x, float low, float high) -> float {
        expects low <= high
        promises result >= low and result <= high
        ...
    }

`expects` is what must be true of what goes in, and `promises` is what is then true of what comes out. They come
first in a function. In a promise, `result` is what is returned, a param is what came in, even if the function
changed it, and `before(count(bodies))` is how something was when the function began.

They are used three times:
1. While you play. The program stops at the first one that is broken, and shows the values. If a function gets
   what it does not expect, that is the mistake of the line that called it, so that line is named.
   A release leaves these checks out. Then nothing is checked, so play first.
2. `python/prove.py` tries 300,000 inputs, and makes what breaks a promise as simple as it can.
3. `python/prove.py` then looks for a proof that no input can break it, also for everything it calls. The proof is about
   the real program: floats that round and ints that wrap around.

What a proof does not say: that you promised the right thing, or that floats that are infinite or not a number
are fine when they go in. It cannot follow memory, loops or text yet, and it can run out of time. Then it says so.

A file can promise something about its memory in a `contract`, also about every item, like `all.health > 0`. `python/prove.py` then looks if every turn of that
file keeps it, whatever others say. That is enough for the whole game, see [PROOFS.md](PROOFS.md). All ten promises of `examples/village` are proven.

## To write better C, too

`lessons/` has seven short pages. Each has two ways in C to get the same answer. You guess which one is faster, your own computer measures it, and then the page
says why, what to take along to C, and how Plexi makes you think about it. For example: following pointers through a mixed list was more than 100 times
slower here than walking through an array.

`python/machine.py GAME FILE:LINE` shows one line three times: in Plexi, in C, and as instructions with what they mean.

## When two things meet

    when wolves.all as wolf meets nearest sheep.all as sheep within 12 where wolf.is_hungry {
        tell wolves catches(wolf.number, sheep.number)
    }

This is in a third file, so wolves and sheep do not have to know each other. `examples/meadow` is a small game that is made like this, with a contract
in every file. Two functions can have one name if they are for different kinds of things: `fear_of(dog it)` and `fear_of(wolf it)`.

## The report

    ./plexi report examples/crates

It is for people, and for an LLM that wants to make a game faster. It says how long a frame takes, which lines
take that time, which memory each line really uses, and whether packing something the other way is faster.

- Time for each line is measured by the processor, through the tools of Xcode.
- Cache misses for each line are not something macOS gives away. So clang tells about every access that is left
  after optimizing, and `host/memory.c` follows those through a model of the cache. That gives the same numbers
  every time. The accesses are real, the cache is a model.
- An idea is safe to try: packing can never change the answer, and for other changes there are the tests,
  the checksum of a game without a window, and the promises.

## A model of PyTorch and others

Most programs that learn can give a model away as ONNX: PyTorch, TensorFlow, Roboflow. Plexi makes a program of it:

    ./plexi from onnx rf-detr-nano.onnx examples/detector --as model     model.plexi, a file of your program
    ./plexi from onnx model.onnx folder                                  folder/main.plexi, a program by itself: input.f32 in, .out files out

- Every table is a memory and every step a function with an `each`, so it is a program like all others, and you can read it. What only depends on sizes is worked out before.
- The weights stay in the file of the model: `begin()` takes them from there with `load ... after`. So `model.onnx` has to be next to the program.
- With `--as`, the file has `begin()`, `take_input(picture)` (one for each input, by its name) and `think()`, and the memories of what comes out have their names: `model.labels.7`.
- `--time` runs it 5 times and says how long, `--gpu` puts all memory on the GPU, and `--dump` saves every step, to compare with somebody else.
- The sizes have to be known in the model. Most steps of ONNX are there, not all of them: it says which one is missing.
- `packages/onnx` reads the same file in Plexi: `onnx.open("model.onnx")`, then `onnx.nodes`, `onnx.weights`, and `onnx.float_of(t, i)`. `./plexi from onnx model.onnx --steps` says what is in one.
- `./plexi from onnx` is itself a program in Plexi, `examples/from_onnx`: it is built, and runs in a folder of its own where `model.onnx` is the model and `wishes.txt`
  says the rest. It writes the same program as `python/from_onnx.py`, to the letter, and that one stays to compare with: `./plexi from onnx ... --python`.
  `examples/from_onnx/shortest.plexi` writes a float as Python's `repr` does, with the fewest digits, exactly, with whole numbers of 300 digits.

## Search by what it means

The part of RAG that finds: every paragraph becomes 384 numbers, a question too, and the paragraphs whose numbers point most the same way come out.
The model is all-MiniLM-L6-v2 of sentence-transformers, and all of it is in Plexi: its words, its 6 layers and the mean at the end.

    sh examples/search/get.sh                                 the model, 91 MB, or a link to the one Hugging Face has on this computer
    ./plexi run examples/search how do I fine-tune a model    the 5 best paragraphs of docs/*.md, with their file, line and heading
    ./plexi run examples/search                               without words it asks, until an empty line
    ./plexi run examples/search embed "a text" "another"      only the pieces of each and its 384 numbers, to compare
    ./plexi run examples/search pieces                        only the pieces of every paragraph

- **Words** (`words.plexi`): cut at spaces, every sign and every Chinese letter alone, accents off (`texts.add_plain`, `plain_size`, `plain_of`: NFD
  without the marks, for all of Unicode), small letters, and then the longest pieces of `vocab.txt` from the front, `##` for those that go on a word. As the
  tokenizers of Hugging Face do it: the same pieces for all 809 paragraphs of docs/ and 300 made of all kinds of letters (also what only says how to show text,
  letters of your own, words of more than 100 letters, texts cut at 256).
- **The model** (`minilm.plexi`): the 22.7 million floats go from `model.safetensors` straight into memory (`load ... after`), and every step is an `each`, so it runs
  on all cores: three tables at once for what a piece asks, has and gives, 12 heads that look only at their own text, GELU with `erf` as a sum in doubles,
  LayerNorm, the mean, made 1 long. Many paragraphs go through at once, up to 4,096 pieces, one behind the other. A sum of a row is four sums side by side:
  twice as quick as one, and eight were slower.
- **The same numbers.** Against sentence-transformers on the same file: at most 0.00000021 apart, also for texts of 256 pieces. `python/tests/minilm.py` is the same maths
  in plain Python, in doubles (`./plexi test search`, skipped without the model). The compiler in Plexi makes a program that gives the same pieces and numbers, to the last digit.
- **Kept.** The vectors are kept in `vectors.kept`, with how many paragraphs, a sum of all their letters and the list of the model in `vectors.of`. When one of them changes,
  they are made again. Which files are read is in `books.txt`.
- One run on an M4 Max, with other programs busy too: 809 paragraphs, 69,831 pieces, in 18.6 to 19.9 s on all cores (23 to 25 ms a paragraph, 0.27 to 0.29 ms a piece). A
  question then takes 6 ms, and the whole run from the kept vectors 1.5 s, most of it to build. Not on the GPU yet: `erf` has doubles, and Apple's GPU has none.

## Files

    load drawing from "levels/", number, ".txt" otherwise { ... }
    save bodies to "saved/bodies" otherwise { ... }
    save everything to "saved/quick" otherwise { ... }

- Works for a group, one single thing, or `everything`. Bytes stay as they are, so those can be text.
- `add "hello" to out` puts all letters behind each other in a `room for` bytes. That is how a program makes text, and `save` writes it.
- A file name is text and ints behind each other. A game runs in its own folder, so start from there.
- `load given from arguments` is what the program was started with, see [Text made of values](#text-made-of-values).
- If anything is wrong, `otherwise` runs and memory has not changed. The file can be missing, too big, damaged,
  or made for other fields. Those last two are also reported.
- What is in a file does not depend on packing. Change the packing and old files still work. Change the fields
  and they do not, except in a file with `everything`: there all memory and all fields are found by name.
- `everything` is all memory of all files, also messages that still wait. Go back to it and the same
  things happen again, exactly. Only main can do this.
- Nothing can be saved inside `together`, because another file could be loading it. Loading is fine.
- A file only gets its name when it is complete. So a crash while saving leaves the old one.

A file that somebody else made does not have to fit in memory of its own first:

    load numbers from "model.safetensors" after 41169 otherwise { ... }

- The first 41169 bytes are skipped. What is behind them goes straight into memory as it is, without a copy: as many as there are, or as fit.
- An `int64` after `after` can be a place behind 2 GB. Only that part of the file is read, also by the slow machine.
- Only for bytes, ints and floats. A room gets as many items as came. Other memory keeps what was in the rest.
- `after 0` takes the first part of a file that is too big. That is how `examples/talker` reads the list in front of a language model of 0.7 GB, and then the model in 0.06 seconds.

The next part of a file can come in while the program works on this one:

    load pictures from "train" after next meanwhile {
        learn()                     // pictures is still the part that came before
    } otherwise { stop "the pictures cannot be read" }
    // and here it is the new part

- The name and `after` are worked out first, and then the file begins to come in, on a thread of its own. Behind the `}` it is there, or `otherwise` runs and the memory has
  not changed, as for any `load`.
- In `meanwhile` the memory is as it was. So the compiler gives it two halves of the same size: the program sees one, the file comes into the other, and at the `}` they swap.
  Nothing is copied. A GPU that looks at it is told where the half is that it sees now. `./plexi layout` says which memory has two.
- That only works if nobody else touches the other half. The compiler knows who reads and changes every memory, also through what is called, and says no to:
  a change of that memory in `meanwhile` (`'pictures' is being read into, so nothing in meanwhile can change it`), saving anything (it could be that file), a `meanwhile` in a
  `meanwhile`, and a story that waits in there. Reading it is fine, and so is loading other memory.
- Only for a `room for` bytes, ints or floats, with `after`. `count(pictures)` is how many came last time, until the `}`.
- Every machine gives the same: the slow machines, WebAssembly and `-DPLEXI_AHEAD=0` read the file at the `}`, which is the same, because nothing in between could change it.
  A tape does that too, so it keeps the file.

Pictures that somebody else made, PNG or JPEG, with `packages/pictures`:

    use pictures
    pictures.open("photo.jpg")                    // main only. The first bytes say if it is a PNG or a JPEG
    pictures.wide, pictures.high
    pictures.dots.k                               // wide * high * 3 bytes: rows from the top, each dot red, green, blue
    pictures.resize(384, 384)                     // pictures.sized, sized_wide, sized_high: like OpenCV's INTER_LINEAR

    pictures.keep("seen.png", colors, 640, 400)   // a group of vec3, red, green and blue from 0 to 1, rows from the top
    pictures.keep_ppm("seen.ppm", colors, 640, 400)

- A JPEG gives the same bytes as Pillow and OpenCV: the same integer steps as libjpeg. See-through in a PNG is left out, as `convert("RGB")` does.
  Apple's own reader (`sips`, Preview) rounds in other places: of a photo of 1920 by 1080, 94 of 100 numbers are at most 1 away from it, 99 at most 2.
- Its memory is as big as the biggest picture: 4,096 by 3,072 dots, 428 MB, and 80 MB for files of 40 million bytes. Main says how many dots it takes:
  `constant pictures.most_dots = 1920 * 1080` makes it 34 bytes for a dot, 71 MB, and `constant pictures.most_bytes = 2000000` the longest file.
  A bigger picture stops the program and says how many it can take. Up to 50 million dots.
- On 16 cores of an M4 Max: a JPEG (4:2:0) of 1920 by 1080 in 12 ms, 170 million dots a second, and of 4032 by 3024 187 (one core: 22). OpenCV: 770.
  A PNG of those sizes: 55 to 60 million a second (one core: 38), OpenCV 120 to 130. Unpacking a PNG goes one byte after the other.
- Not yet: progressive JPEGs, JPEGs in more than one scan, 12 bits and CMYK, and PNGs in 7 passes.

Seeing without learning, with `packages/seeing`: what OpenCV does to a picture before anything learns from it. Each dot is a row of an `each`:

    use seeing
    constant seeing.most_dots = 1920 * 1080             // 40 bytes a dot. Without it: 2048 by 2048
    seeing.take(pictures.dots, pictures.wide, pictures.high)     // to gray, as cvtColor(RGB2GRAY): seeing.gray. take_gray() for a byte a dot
    seeing.blur()                                       // Gaussian 5 by 5: seeing.blurred
    seeing.edges()                                      // Sobel 3 by 3: seeing.dx, seeing.dy (CV_16S), seeing.edge = |dx| + |dy|, at most 255
    seeing.resize(960, 540)                             // INTER_LINEAR: seeing.sized, sized_wide, sized_high
    seeing.count_levels()                               // how many of each of the 256 grays: seeing.levels (spill, so all at once)
    seeing.keep()                                       // this is the picture before. take() the next one, and
    seeing.flow(2)                                      // Lucas and Kanade in a window of 5 by 5: seeing.went.i.x and .y, in dots. 0 where it cannot say

- Gray, blur and Sobel are the same as OpenCV 4.13 to the last byte, resize at most 1 off, with BORDER_REFLECT_101 at the edges. The sums of the flow are whole numbers,
  so the flow is the same bits on one core, all cores, the GPU, WebAssembly and the slow machines. One window, no pyramid: it finds moves of up to about one dot.
- 1920 by 1080 on an M4 Max, in ms, on all cores and on the GPU: blur 1.2 and 0.24, Sobel 1.7 and 0.29, half as big 0.46 and 0.15, the histogram 0.12 and 0.24, the flow 7.6 and 0.72.
  See `examples/seeing`, which finds 0.584 and -0.379 for a picture that moved 0.6 to the right and 0.4 up.

- `keep` rounds each color to a byte, and what is below 0 or above 1 stops at the edge. The PNG is not made smaller: DEFLATE's stored blocks, so only the CRCs and the Adler sum are worked
  out. zlib reads it, and so does `pictures.open`.
- Not yet: progressive JPEGs, JPEGs in more than one scan, 12 bits and CMYK, and PNGs in 7 passes. Up to 4,096 by 3,072 dots.

The levels of pong are drawings in `examples/pong/levels`. For a new one, add a file with the next number.

## How things look in a file

    file layout cut_in_file {
        4 byte magic = "CUTS"       // has to be this
        int    plane
        short  front                // -32,768 to 32,767
        skip   12
        ushort first                // 0 to 65,535
        16 byte name                // more than one: `name` is an int, and says where they begin
    }

    here = read cut_in_file from bytes at 100
    here = read cut_in_file number 7 from bytes at 100          // the eighth, if they stand behind each other
    n    = read ushort from bytes at 20                         // also byte, short, int, int64, float and vec3
    in order cut_in_file from bytes at 100 for size as it at i { }
    add it as cut_in_file to out

- It is a layout too, without what says `skip`. A `byte`, `short` and `ushort` are an int once they are read. So `cut_in_file(...)` makes one, and memory can hold it.
- The lowest byte goes first, and there are no gaps that you did not write down. That is how nearly all files of today are.
- `for size` is in bytes, and has to be a whole number of them. Where it begins and how many there are is decided once, before the first.
- **The bytes are always checked**, also with `PLEXI_CHECKS=0`: is there a whole one here, and is it what `=` says? If not, the program stops with a message.
- `add ... as ... to` writes what `=` says itself, and zeros for `skip`. A number that does not fit stops the program. A row like `16 byte name` you add yourself.
- `read` cannot run on the GPU, because it can stop. Read first, and let the GPU use what you made of it.
- `examples/quake/formats.plexi` has all of a level of Quake. Both compilers know this. It is ordinary Plexi before anything else sees it: `python/compiler/in_files.py`, and `selfhost/in_files.plexi`.

## Many machines

    use cluster                                         // examples/raft has all of it

A program can be five machines and a network between them. The machines are the rows of an `each`: a row can only change itself and sees the others as they were,
which is how real machines are. What one knows about another came in a parcel. `packages/cluster` is the network, and it is not kind:

    cluster.begin(seed, 5)
    cluster.faults(0.15, 0.05, 8, 0.003, 0.004)        lost, twice, at most 8 steps late, falls over, cut in two: chances in one step
    cluster.deliver()                                   what arrived is in cluster.arrived. For a machine that is down it is lost
    each servers as me at i {
        when cluster.is_up(i) {
            in order cluster.arrived as p where p.to == i { ... }
            add parcel(vote, i, p.from, term, 1, 0, 0, 0, 0, 0) to cluster.outbox
        }
    }
    cluster.send()                                      and the next step begins
    cluster.calm()                                      no new trouble: everybody comes back, and the cut heals

- All the trouble comes from the seed. Plexi gives the same answer to the same question everywhere, so the same seed is the same run, to the last parcel: in C on one core
  or on all, in WebAssembly, in both slow machines, and whichever compiler made it. `cluster.trail` is one number made of all that happened, and `cluster.seen` keeps the
  last 64 things, to show what came just before a mistake.
- So check what must always be true after every step, try a few hundred seeds, and when one goes wrong, play that seed again and look. `examples/raft` does this for Raft:
  200 seeds with lost, doubled and late parcels, machines that fall over and a network cut in two, then two mistakes put in on purpose. Both are found and played again.
- `./plexi vm examples/raft "run(4, 1)" "trail_now()"` and `./plexi see` work on one seed too.
- Between real machines, `packages/net` sends the same small parcels over UDP. Then a run can no longer be made again from a seed: keep a tape instead.

## How long memory lives

There is no stack and no heap to think about. All memory that you name is there from the start, with a place you can look up, and so are the
tables that `named by`, `near by` and `touching by` use. `./plexi layout` prints the total. Files, sorting more than 32 things, what touches what, and
messages from many cores do use the heap of C, because nobody knows how much that will be. Most of that is kept and
used again. What can end is a
time: a level, a menu, a step. So memory can say for how long it is.

    memory { best = int }                           // as long as the program runs
    memory level {                                  // until you say: clear level
        orcs  = room for 500 orc
        lives = int(3)
    }
    memory step { seen = room for 100 int }         // empty again each time update() begins

`clear level` empties all rooms in it and makes the rest what it was in the beginning, so `lives` is 3 again. Nothing has to be given
back, nothing can be forgotten, and nothing can be used after it is gone, because there are no pointers to it.

### Big memories

Say the most there can be, and do not worry. A memory of 6 GB costs what is touched of it, a few MB if little is in it:

    memory { rows = room for 800000000 row }        // 6.4 GB on paper

- **More than 16 MB is big.** The program asks the system for it when it starts (`mmap`), and the system gives a page when somebody touches it. It never moves. What is small is
  in the program itself, as before. Why 16 MB: all small ones together have to fit in 2 GB, and now 128 always do. And what is bigger does not fit in the cache near a core, so
  looking up where it begins should be nothing next to reading it. That last part was not measured yet.
- You write nothing for it, and the answers are the same. Both compilers, one core and all of them.
- If the system says no, the program stops when it starts: `there is no room for rows: it wants 5.96 GB, and the system does not give that`. But a system can promise more than it has. Then it gets
  slow when all of it is used, and Linux may end the program.
- A number that it begins with, `big = 50000000 int(7)`, has to be put everywhere, so that touches all of it at the start. So does `each` over a memory that is not a room.
- `clear` empties a room, and its pages stay with the program.
- A count is an int, so one memory has at most 2,147,483,647 rows.
- `save everything` works up to 2 GB on paper, and above that the compiler says no: `everything together is more than 2 GB, and that is too big to save at once`. So it does for
  `./plexi live`, that keeps everything when the program changes. Save the memories one by one: only what is in them goes in the file.
- A tape looks at what is in a room. A memory of 2 GB or more that is not a room is always full, and then the compiler says no when you ask for a tape.
- `on gpu`: a Mac sees all of it where it is, up to the most for one buffer there. Is it more, the program says so and stops. Compiled by Plexi's own compiler for Vulkan, an `each` that looks at
  a memory of more than 2 GB is for the cores.
- With Plexi's own compiler all big memories that the program takes texts from (`part`) can be 2 GB together, because there a text knows where it begins in 32 bits. More, and it says so at the start.
  And of a memory of more than 2 GB it can save what is in it up to 1.5 GB.
- WebAssembly and the slow machines keep all memory in one row, as before. For `./plexi web` the C compiler says `array is too large`. Plexi's own compiler for WebAssembly says it when that is more than 2 GB, and so does `selfhost/run.plexi` when it has no room.
- On Windows there is no `mmap`, and it takes `calloc`. Nobody has tried that.

## A dot before a function

`here.length()` is `length(here)`, and `v.scaled(2).scaled(3).x` works too. The function is looked for in this file, in the file where
that layout was made, in a file with its name, and in the packages that this file or main uses. It is only another way to write it: a layout has no
functions of its own, and what is called is known before the program runs.

## Rules

- A name is a value. There are no pointers.
- A function written for one item runs on each item when given many.
- A function with `->` returns a value and cannot change memory.
- A function of one line says `=` instead of `{ return ... }`: `def square(float x) -> float = x * x`. It gives something, so `=` means "is". The line ends it.
- A function without `->` may change memory. If it does, only its own file and main can call it.
- The right side is worked out before memory changes.
- `e = entity` makes an empty one: everything in it is 0. Then `e.pos = vec3(1, 2, 3)`, or `e.pos.y = 2` for only one part.
- `count i from 1 to 4 { }` gives 1, 2, 3 and 4. `count i below 4 { }` gives 0, 1, 2 and 3, like places in memory. How far it goes is
  decided once, before the first round, so it always ends. A story can `wait` in it.
- A line that ends with something like `+`, `,`, `=`, `and` or `not` is not finished, and goes on in the next one. So does all in `( )`.
- Any word can be a name, also `room`, `to` or `part`, except these: `and or not where when otherwise return layout memory def
  constant choose`, the types, and `true` and `false`. A variable can also have the name of a function, a layout or a file.
- The fields of a layout stand below each other, or behind each other with a comma: `layout orc { vec3 place, int health }`.
- `health = 3` makes a new variable if there was none. If nothing ever looks at it, `./plexi check` asks if you meant something else. When the memory of the file has `health`, it is that memory, also in a function: where that cannot change (in `->`, in `each`) or is another type, the error says it is the memory, and that a variable needs another name.
- A dot goes inside. After an array: a number, a variable, a field, or one int in memory of this file: `weapons.holds`. Or maths in `( )`:
  `edges.(k + 1)`, `picked.(i / 784).x`, `xs.(xs.(1) + 1)`. That is only for a row of memory; for a part of a vector say `v.k`.
- **Tables with more numbers in a row.** `cells = 20 by 30 cell` is 600 cells, and `cells.y.x` is the one in line y and place x. So is
  `cells.(y + 1).x`. It is one long row in memory, line after line, so `cells.y.x` is row `y * 30 + x`, and `count(cells)` is 600. Each number is
  checked by itself: in `grid = 3 by 4 int`, `grid.0.4` stops with "a grid.i has no part 4, the last one is 3" and is not `grid.1.0`.
  `each cells as c at y, x { }` gives all of them for each cell, also in `where`; `at i` alone is the row. On the GPU and in `count` loops it costs
  nothing more than working out the row yourself, because what is surely there is asked once before the loop.

  ```plexi
  memory {
      a = 4 by 3 float
      b = 3 by 5 float
      c = 4 by 5 float
  }

  def times() {
      each c as x at r, k {
          total = 0.0
          count m below 3 { total = total + a.r.m * b.m.k }
          x = total
      }
  }
  ```

  `room for` grows, so it has only one count. A function that takes `many float` gets the long row.
- **Sums as physics writes them** (index notation, Einstein 1916). The same product as above, without the loop:

  ```
  def times() {
      c.i.k = sum(a.i.j * b.j.k for j)           every i and k: an each of c
      y.i = sum(a.i.j * x.j for j)               line i of a times x
      total = sum(p.(row * pw + j) * s.(j * sw + col) for j below inner)
  }
  ```

  - `sum(what for j below n)` adds up `what` for j = 0, 1 ... n - 1, in that order, and `for j from 1 to n` is said as in a count. It is a count
    just before its line (`./plexi layout` shows it), so it is the same bits as the loop by hand, on every core and on the GPU, and a slope goes
    through it: `d energy(w) / d q.k` of `def energy(many double q) -> double = sum(q.j * q.j for j below 3)`.
  - `for j` alone: j goes as far as the tables where it is a place. In `a.i.j` with `a = 4 by 3 float` that is 3, and all of them must agree.
  - `y.i = ...` with an i that is not there yet is about every i: an `each` of y at i. With an i that is there, it is one place, as before.
  - It adds up an int, a float or a double. A sum is worked out before its line, so not behind `and`/`or`, in a `repeat until` or a `where`, or in a
    `when` of a `choose`: there it says to put it in a variable first.
  - Both compilers. Ours takes `for j` alone only with a table of its own file, and `y.i = ...` for every i only for tables of numbers.
- **A count can come from constants:** `cells = most * games cell`, `grid = most by games + 1 float`, `kept = room for longest - 2 float`, and from another
  file: `pics = room for model.size float`. Whole numbers and int constants with `*`, `+` and `-`, and `*` goes first. A name is the file's own constant,
  or else the only one there is. It is worked out while compiling, so what runs is the same as `cells = 36 int`.
- If a field and a variable share a name, it is an error.

- `room for 100 token` starts empty. `add token(...) to tokens` fills it. If it is full, the program stops.
- `in order source as letter at place { }` visits items one after another. That group cannot
  grow or shrink meanwhile.
- `in order bodies as it where kind == is_ball { }` visits only some. After `where`, fields need no `it.`
- `in order things as it nearest it.depth { }` visits the one with the smallest number first, and `nearest to here within 5` the
  closest one. Who comes, and in which order, is decided before the first one. With the same number, memory decides.
- **Tables.** What is known before the program runs and never changes stands in the source, outside of functions:

  ```
  table states of state {              // the fields of a layout, with a , between them
      stand = 12, 10, look             // stand is a constant now: the number of this row, 0
      look  = 13, 10, stand
  }
  table level of byte { "#..#"         // all letters behind each other
                        "####" }
  ```

  You read it like memory: `states.s.wait`, `states.stand.next`, `count(level)`, `in order states as one`. A `table` can say `packed by field` too. Nobody can change it, so
  every core can read it at once without waiting, and a function with `->` that looks at nothing else still works on many at once.
- **Bits.** `constant is_solid = bit(0)` is a number with only one bit on, and an int has `bit(0)` to `bit(31)`. `traits has is_solid` asks if it is
  on, `traits with is_solid` is the same number with that bit on, and `traits without is_solid` with it off. They only look, so write
  `traits = traits with is_solid` to keep it. Asked about more bits at once, `has` wants all of them. A byte works too, with 8 bits.
  In C these are `(a & b) == b`, `a | b` and `a & ~b`. For the rest there are functions: `both_bits(a, b)` is `a & b`, `different_bits(a, b)` is `a ^ b`,
  and `shifted(n, 3)` moves all bits 3 up, `shifted(n, -3)` 3 down. Zeros come in, and after 32 places nothing is left.
  `has` goes with `<` and `==`, `with` and `without` go with `+`. A line that ends with one of these three does not go on, because they can be names.
- **Numbers of a few bits, with a point in them.** `weights = 784 bits 8/2` are numbers of 8 bits, and 2 of those stand before the point. So they go from -2 to 1.984, in steps of 1/64. It is written like the mask of an address on a
  network: that says how many bits are the street, and how many are the house. You use them like a float, and they *are* floats, only rounded to the closest one when you write them down. Too big or too small stops at the end.

  ```plexi
  memory {
      weights = 784 bits 8/2
      seen    = 784 bits 8/1
      loud    = room for 100 bits 16/4                // more than 8 bits take 4 bytes, and 24 is the most
  }

  def go() -> float {
      total = 0.0
      count j below 784 { total = total + weights.j * seen.j }
      return total * 0.3
  }
  ```

  The point is known when the program is built, so nobody has to carry it along. And Plexi knows more: 784 of these times each other always fit in 24 bits, so a float never has to round here. Then whole numbers give the same answer, to the
  last bit, and those can go 16 at once. So `total` is a whole number until `total * 0.3`. With 1,100 of them that is not sure any more, and then it adds floats. The answer is right in both, only the time is not the same. `sum(weights)`, or all of
  them to a function, is not possible yet: ask for one at a time.
- **Numbers in blocks, each block with its own point.** `weights = 200704 bits 4 by 32` are numbers of 4 bits, and every 32 of them share one point: a power of two for how big that block is,
  as the MX formats do. So a block of small weights and a block of big ones both keep their digits, and nobody has to say where the point is. 2, 4 and 8 bits; 4 and 2 are packed in a byte.
  `bits 8/2` says where the point is, `bits 4 by 32` says how many share it: so `/` and `by` are not the same thing, and both read as they are said.

  ```plexi
  memory {
      weights = 200704 bits 4 by 32, on gpu         // 98 KB and 6 KB for the points, against 784 KB of floats
  }

  def begin() {
      each weights as w at i { w = net.one.(i / 784 * 785 + rest(i, 784)).is }     // the float table has one more for each cell
  }
  ```

  A block chooses its point when it is filled: its biggest number just fits. So a table with blocks is filled all at once, with an `each` of one line that does not read the table itself, and
  `weights.i = x` alone is a mistake. Reading `weights.i` gives the float, as with `bits 8/2`. `count(weights)` is 200704. A block that was never filled is zeros. Each number is rounded to the
  closest step of its block, and too big stops at the end.

  A sum of a table with blocks times another one is whole numbers inside a block, and only the total of a block is multiplied by the two points:

  ```plexi
  memory {
      first = 200704 bits 4 by 16
      seen  = 7840000 bits 8 by 32
  }

  def cell(int from, int w) -> float {
      total = 0.0
      count j below 784 { total = total + seen.(from + j) * first.(w + j) }      // 49 sums of whole numbers, and 49 multiplies by the points
      return total
  }
  ```

  The compiler sees a `count` of one line that adds one product, with `j` or `(something + j)` behind each table. Where the blocks of the two do not begin at the same place,
  it goes from one edge to the next. Codes of 8 bits times each other fit in an int, and in a block of up to 1,024 also in a float, so the sum of a block is exact. Only adding it to
  `total` rounds, once a block. Times floats, it adds floats times the codes of a block, and multiplies by its point once. A byte is read once for all its numbers. The answer
  is the same on all cores, the GPU, the slow machines and WebAssembly, but it is not the same as adding floats one by one: there the rounding is after every number.
  Not yet: saving a table with blocks, filling a part of one.
- **Numbers with twice the digits.** A `double` is a float with 53 bits behind the point instead of 24: about 16 digits instead of 7. It is called that because C, Java, C#
  and WebAssembly (`f64`) call it that too, and the other types are the names of the machine as well. It is for sums that have to stay right for a long time: money, an
  orbit, a clock that runs for a year. `0.1` that stands next to a double is `0.1` with all its digits, but a `float` or an `int` in a variable is never turned into a double
  without your word, because then it would look more exact than it is:

  ```plexi
  memory { orbit = 1000 double }

  def turn(float speed) { orbit.0 = orbit.0 + as_double(speed) * 0.25 }

  def go() -> float {
      d = as_double(0)
      count i below 10 { d = d + 0.1 }               // 0.9999999999999999, as a float it would be 1.0000001
      return as_float(root(d) / 3)
  }
  ```

  Numbers written together are done in doubles where a double is wanted: `x = 1.0 / 3` into a double, `x * (1.0 / 3)`, `turn(1.0 / 3)` to a function that takes one, `as_double(1.0 / 3)`, and
  `A = [0, 1; -2.0 / 4, half]` with a constant `half`. That is for `+ - * /` and a `-` in front, when all of it is written numbers and constants. `1 / 3` between whole numbers is refused there,
  because it would be 0: write `1.0 / 3`. And `t = 1.0 / 3` by itself is a float, so after that `x * t` is refused.

  `as_double(x)` makes one of an int or a float, and `as_float(d)`, `as_int(d)` and `root(d)` take one. `+ - * /` and `< <= == != > >=` work between two doubles.
  `d + x` with a float `x` is an error, and so is `sum` of doubles. A `vec3` stays three floats. `page.precise(d, 15, 40)` writes one with up to 15 digits behind the
  dot. A number written down has at most 15 or 16 digits, so that every compiler finds the same closest double, and a double in memory begins at 0. Tables of doubles work
  (`t = 3 by 3 double`, `t.1.2`). Not yet: doubles on a GPU: the GPU of Apple has none, so an `each` over them stays on the cores. In the middle a double is
  two registers, `low` and `high`, so the slow machine can do it. `selfhost/run.plexi`, the one for a web page, cannot do it yet and says so when it comes to one,
  so a program that has doubles somewhere but does not use them there still runs.
- **Whole numbers of 64 bits.** An `int64` goes up to 9,223,372,036,854,775,807, where an `int` stops at 2,147,483,647. It is for places in a file of more than
  2 GB, and for sums of whole numbers that get very big. The name says how many bits, as `vec3` says how many numbers. (`long` is used as a name in many programs here.)

  ```plexi
  table sizes of int64 { 1500000000, 2430000000, -7 }
  memory { places = 10 int64
           numbers = room for 1000 int }

  def start() {
      far = 3000000000                        // too big for an int, so it is an int64 by itself
      places.0 = far * 4 + 1                  // 1 next to an int64 is one too
      half = places.0 / 2                     // rounds down, as for an int: 6000000000
      n = as_int(rest(half, 1000))            // 0
      load numbers from "model.safetensors" after far otherwise { }
  }
  ```

  `as_int64(x)` makes one of an int, a float or a double: a float or a double is cut toward 0, the nearest there is if it is too big, and 0 if it is not a number.
  `as_int(x)` and `as_double(x)` take one: `as_int` gives the nearest int there is, `as_double` the nearest double. `+ - * /`, `rest` and `< <= == != > >=` work
  between two of them. What does not fit goes around, as for an int, and `/` and `rest` round down. A whole number that is written next to an int64 is one too,
  but an `int` in a variable is never turned into one without `as_int64`. It can be in a layout, a table, a file layout (`read int64 from bytes at 8`, 8 bytes,
  the lowest first) and after `load ... after`. A constant too big for an int is one by itself, also below 0: `constant far = 3000000000`. Not yet: `sum`, bits (`shifted`, `both_bits`), all digits in a text (`${n}` gives the nearest int for now),
  and a GPU: an `each` over them stays on the cores. In memory it begins at 0. In the middle it is two registers, `low` and `high`, as a double. `selfhost/run.plexi` can do all of it, but not when it
  goes to or from a double.
- **Memory of bits.** `on = 8000 bit` means the same as `on = 8000 bool`, but it takes 1,000 bytes instead of 8,000: 32 of them are in one int. You write what happens to one,
  and Plexi does 32 at once:

  ```plexi
  constant lanes = 320

  memory {
      on    = 32000 bit                           // 100 gates, with 320 questions next to each other
      left  = 100 int                             // each gate looks at two others
      right = 100 int
  }

  def go() {
      each on as x at i {
          g = i / lanes
          e = rest(i, lanes)
          a = left.g * lanes + e
          b = right.g * lanes + e
          x = on.a and not on.b
      }
  }
  ```

  That works if 32 bits next to each other look at 32 that are next to each other too, or all at the same one. So put next to each other what goes through the same steps, and
  make a row 32, 64, 96... long. A `count` with only `when on.i { n = n + 1 }` in it counts 32 at once too. `and`, `or`, `not`, `==`, `<`, `when` and functions that give a bool
  are fine. Everything else still works, but one after the other, and `./plexi check` says which lines those are and why. Bits are always there, so there is no room and no `add`.
- `find bodies as it at i where kind == is_beer nearest apart(me, it.position) { } otherwise { }` finds one: the
  one for which that number is smallest, or the first one without `nearest`.
- **Sine and the others.** With `use maths` there are `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2(y, x)`, `exp`, `log`, `log2`, `log10`, `pow(x, y)`, `sinh`,
  `cosh` and `tanh`, in radians, for a float and for a double, and `erf` for a float (GELU is `x / 2 * (1 + erf(x / root(2)))`), within 1.6 steps of its last bit. A double gives a double. `maths.sin(x)` is the same, and a function `sin` of your own comes first:

  ```plexi
  use maths

  def swing(float t) -> float { return 0.3 * sin(2 * t) * exp(-t / 4) + atan2(1.0, t) }
  def orbit(double t) -> double { return cos(t) * pow(t, as_double(1) / 3) }
  ```

  They are written in Plexi itself (`packages/maths`), with `+ - * /`, `root` and the bits of a float, as fdlibm and Cephes do it: take whole turns or whole powers of 2
  away, and for the small rest a short sum. Nothing comes from the C library or from Metal, because those have their own and do not agree to the last bit. So the answer
  has the same bits everywhere: one core, all cores, the GPU, both slow machines and WebAssembly. A float is never more than 1.6 steps of its last bit (ulp) from the
  right answer, a double never more than 1.5, most of them below 1 (measured against mpmath, a million floats and 20,000 doubles of each). Far away sines are right too:
  `sin(1e30)` takes x times 2/pi bit by bit (Payne and Hanek). 0 and -0, infinity and what is not a number come out as in C. For numbers near 0 they take 1 to 5 times as long as
  the C library on the Mac (`pow` and the logs of doubles up to 10), far away sines of doubles about 20 times. `maths.sin(2)` does not know if 2 is a float or a double: write `2.0`.
- **abs, min, max, clamp and sign.** With `use maths` there are `abs(x)`, `min(a, b)`, `max(a, b)`, `clamp(x, low, high)` and `sign(x)`, for an int, a float and
  a double, and they give what they were given: `apart = max(apart, abs(traces.k.j - his))`. One home, so no program needs a `size_of` or `between` of its own.
  `abs(-0)` is +0, as C's `fabs`. `min(a, b)` is b only when `b < a`, and `max(a, b)` only when `b > a`: of -0 and 0 the first one, and of a number that is
  not a number (NaN) the first one too, as Python's `min` and `max` (C's `fmin` would drop the NaN). `clamp(x, low, high)` is low below low, high above high, and NaN
  stays NaN. `sign(x)` is -1, 0 or 1, and of -0 and NaN it is x. `numbers.least`, `most`, `between` and `without_sign` are the old names of the same.
- **Minus.** `-x` is minus x: `push = -stiffness * it.place`, `maths.exp(-b * t)`, `-d energy(q, p) / d q`. `0.0 - x` is the same number but for x = 0: then
  `0.0 - x` is +0 and `-x` is -0, which shows only in `1 / x`, `atan2` and the bits. Write `0.0 - x` where that matters.
- **Numbers with a side.** With `use complex` there is a layout `complex` of two floats, `x` forward and `y` to the side (others say: the real and the imaginary
  part), for waves and the FFT:

  ```plexi
  use complex

  def wave(many float sound, int k) -> complex {
      total = complex(0, 0)
      count i below count(sound) { total = total.plus(complex.turned(-6.2831855 * as_float(k * i) / as_float(count(sound))).scaled(sound.i)) }
      return total
  }
  ```

  `plus`, `minus`, `times`, `over` and `scaled(a, 2.5)` make a new one, `a.mirrored()` is x - y i (the conjugate), `a.size()` how long the arrow is (abs),
  `a.size2()` that squared, `a.angle()` which way it points, and `complex.turned(t)` is cos t + i sin t. It is ordinary Plexi (`packages/complex`), so the
  bits are the same everywhere. Not yet: `+` and `*` between them, and one of doubles. `packages/waves` has the quick way, the FFT, with a layout of its own.
- `luck(who, when)` is a number from 0 up to 1. The same question has the same answer, always. So use numbers that
  are different each time you want new luck. `root(x)`, `as_float(n)` and `as_int(x)` exist too.
- `as_int(letter)` is the number of a byte, and `as_byte(n)` makes one, or the nearest there is. `as_int(true)` is 1 and `as_int(false)` is 0.
- In a function, `int(x)` is `as_int(x)`, and the same for `float`, `double`, `int64` and `byte`. `as_double` of a double is itself, as `as_int` of an int is.
- `as_bits(x)` gives the 32 bits of a float as an int, and `from_bits(n)` makes a float of them again.
- A file name can come from memory: `load level from part(path, 0, count(path))`.
- `true` and `false` are bools. A bool can be a field or in memory, like `is_open = bool(true)`.
- `7 / 2` is 3. Dividing ints rounds down, also below 0, so `-1 / 8` is -1. `rest(7, 2)` is what is left, 1. Dividing by 0
  stops the program with the line, and `python/prove.py` can show that it never happens.
- `choose` runs the first `when` that is true. An `otherwise` at the end runs when none is; without one, nothing happens then. A single `when` can stand alone.
- `repeat until question { }` asks before every round. Nothing stops it if the answer is never yes. To count, use `count`.
- `take last of waiting as here { } otherwise { }` takes the last one off a room: in the `{ }` it has a name, and there is one less. If it was empty, the
  `otherwise` runs, if there is one. With `repeat until count(waiting) == 0` this does what other languages do with a function that calls itself: what still has to
  be done waits in memory, where you can see it.
- `count(name)` of a `text` that came into a function is how many letters it has.
- `clear touches` empties a group.
- `part(source, start, length)` looks at bytes without copying. It can only be compared, or given
  to a function that returns a value, so it can never outlive what it looks at.
- A variable first set inside `{ }` is gone after the `}`.

In a `where`, anything that is the same for every item is worked out once, before the loop,
including index checks.

## Not built yet

Many cores and the GPU for the compiler in `selfhost/`. Printing, recursion with a limit, and scratch memory.
In 3D: pictures on things, shapes from a file, smooth light and real shadows. Everything has one flat color.
Int overflow wraps around silently.
