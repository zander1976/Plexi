# tiny

A first version of the language, to test one idea: code says *what*, the memory
declaration says *where*, and changing *where* cannot change the answer.

    python3 play.py examples/swarm.tiny    play a small game
    python3 play.py examples/pong          play pong, with crates and levels, in nine small files
    python3 play.py examples/pong.tiny     an earlier pong, all in one file
    python3 tiny.py examples/enemy.tiny    write C to build/ and print the memory layout
    python3 measure.py                     compare with handwritten C, 10,000 enemies
    python3 measure.py 1000000             the same with a million
    python3 test_language.py               check the language rules
    python3 test_lexer.py                  compare the lexer written in tiny with the Python one
    python3 bench/threads.py               see when running files at the same time helps
    python3 test_game.py                   the games play out the same in both packings

Needs Python 3 and gcc or clang, on Linux or macOS. Games need SDL2. `measure.py` also counts cache
misses if valgrind is installed. `SELFHOST.md` is the plan for writing tiny in tiny.

## Games

A game never calls the screen or keyboard. It owns `controls`, `boxes` and `score` in memory, and has
`start()` and `update(float dt)`. `host/sdl.c` fills `controls` before each update and draws `boxes`
after it. So a game can run without a window, and a test can replay it exactly.

Things tell each other what happened by leaving messages in memory. In `pong.tiny`, physics moves every
body and writes `touches`: who I am, who I met, what it does to me. Then each rule goes through `touches`
and reacts to what it cares about. A new rule never means changing physics or another rule.

## How it works

text -> `lexer` -> tokens -> `parser` -> tree -> `checker` -> meaning -> `together` -> meaning -> `emit_c` -> C

Each step is one file. Only `emit_c.py` knows about packing. `bench/` holds the handwritten C.

## More than one file

A program is one file, or a folder with a `main.tiny`. `examples/pong` shows how it is meant to be used.

- Memory and functions belong to their file. From another file, write `physics.touches`.
- Everyone can read memory. Only the file it belongs to can change it.
- A function with `->` can be called from anywhere. One that changes memory can only be called from its
  own file, or from main.
- Layouts and constants are shared by all files.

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
  a turn every step. The compiler cannot check that, `test_game.py` does for pong.
- `boxes = inbox for 3000 box` is a mailbox you read yourself. The host uses one to draw.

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
- Memory that is read by one file while its owner changes it is copied first. `tiny.py` lists what.

One file is still one thread. A single big physics file does not get faster this way.

## Rules

- A name is a value. There are no pointers.
- A function written for one item runs on each item when given many.
- A function with `->` returns a value and cannot change memory.
- A function without `->` may change memory.
- The right side is worked out before memory changes.
- A dot goes inside. After an array: a number, a variable or a field.
- If a field and a variable share a name, it is an error.

- `room for 100 token` starts empty. `add token(...) to tokens` fills it. If it is full, the program stops.
- `in order source as letter at place { }` visits items one after another. That group cannot
  grow or shrink meanwhile.
- `in order bodies as it where kind == is_ball { }` visits only some. After `where`, fields need no `it.`
- `choose` runs the first `when` that is true, and needs an `otherwise`. A single `when` can stand alone.
- `repeat until question { }` asks before every round. Nothing stops it if the answer is never yes.
- `clear touches` empties a group.
- `load source from path otherwise { }` must say what happens if the file is missing or too big.
- `part(source, start, length)` looks at bytes without copying. It can only be compared, or given
  to a function that returns a value, so it can never outlive what it looks at.
- A variable first set inside `{ }` is gone after the `}`.

In a `where`, anything that is the same for every item is worked out once, before the loop,
including index checks.

## Not built yet

The parser, checker and C writer in tiny. Writing files, printing, a name table, loading binary
layouts, recursion with a limit, `many`, scratch memory, going through pairs,
lasting IDs, dividing ints, one file on more than one core. Int overflow wraps around silently.
