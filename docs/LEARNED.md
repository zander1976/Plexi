# What building games taught us about Plexi

## Assumptions that were wrong
- **Waiting busily is faster.** Idle cores looked around for work for 50 microseconds before they went to sleep.
  The report showed that this was two thirds of all work done. Without it the heap of crates is 15% faster and takes
  half the power.
- **Every file can save its own memory.** Then messages that still wait are lost. Only everything together is right.
- **macOS tells which line misses the cache.** It does not. Following every access through a model does.
- **The gnomes would need help.** They won 31 of 34 rounds. Half an hour of play takes a second and a half without
  a window, so tuning by playing thousands of rounds works better than guessing.

- **A grid is the fast way to find who is closest.** For 6,000 fireflies it is, 40 times faster than looking at all. For
  3,200 orcs and gnomes it is 13 times *slower*, because an orc looks for beer, and beer is rare: a grid looks everywhere
  before it knows that something is not there. Lists for what is rare and squares for what is common is good at both.
- **Evolution finds what nobody thinks of.** Not yet. Changing one thing at a time found nearly the same with a quarter of
  the tries, because our choices hardly depend on each other. Writing one better way gained more than any search.
- **The trial of a contract was good enough.** It never had kinds that are 64 apart, and one planted bug lived there. Planting
  bugs tests the test.

- **Files are what runs at the same time.** They are, but a game has ten files and thousands of things. Nearly all the
  speed came from splitting groups, not files.
- **1,000 messages are enough for a mailbox.** Not when a whole army sends at once. Now the compiler looks who can send.

- **Main is where a game begins.** Each game had the same thirty lines there, about time and turns. Now the language has them,
  and it turned out that main had very little left to say.
- **A tap is short.** One that began and ended within one step painted nothing in the editor of `keg`, because the camera was told a
  step before the hand. Only a robot taps that fast, and a phone that is slow.
- **We know how hard our own game is.** A robot played a million steps of `keg`. The second wave was a wall, and whoever got past it
  always won. No bug was found that way, but the game became better.

- **A matrix is a grid of numbers.** It is four things with a name: right, up, back and place. In all of `examples/village` nobody
  asks for a number in one. And with `m.place` there is no question if rows or columns come first.
- **Sine is sine.** Every computer has its own, and they differ in the last bit. Then a game in a browser is another game. So
  `packages/space` works it out itself.

- **A test only looks.** A random finger in `keg` pressed "save", and a map that ships with the game was changed. Try things on a copy.
- **An allocator is a place.** It is a time. "Until the level is over" is what you want to say, and where the bytes are follows from that.

- **Watching a game shows what is wrong.** Reading it showed more. In one evening of `python/read.py`: gnomes that stand idle after they built something, three
  wolves on exactly the same spot, and every bite happening twice. None of that is easy to see on a screen.
- **Generated code is as good as it looks in C.** `python/machine.py` showed 231 instructions for one plus. The code that shares work between cores was
  copied into every line. In one place it is just as fast, and the program became smaller.
- **A prover is right because it proves.** 600 random programs were compared with it. They found a mistake in the compiler, and planting a mistake in
  the prover showed that the first version of the test was blind for loops.
- **Health is a number.** Not if it is `not a number`. Then `health <= 0` is false too, and that thing can never die. The prover found this in four files
  of the village. `not (health > 0)` is safe.

- **We can explain why it is fast.** Two of the seven lessons were wrong at first. In one, clang had thrown away the work because nobody used the answer. In the
  other we said that `where` needs no jump, and it did. Now it does not: Plexi writes the old value back where nothing changes, which clang may not decide by
  itself. A line like `all.health = all.health - 1 where life > 0` became 3 to 10 times faster when packed by field.
- **A clock counts.** The usual one on a Mac only counts whole microseconds. Short measurements need the raw one.

- **A GPU can give the same bits.** Everybody says it cannot. It can on this Mac, for + - * / and root, if two sums are never fused into one and if the cores also
  leave out numbers below 1.2e-38. 3 million pairs of numbers and 12 random programs agree, and so do all weights of a network after 300 steps of learning.
- **The right answer hides that nothing happened.** Twice the GPU did not understand our code, the cores did the work, and every test said "same bits". Now the
  tests count how often the GPU really did something.
- **Know what is in your measurement.** The galaxy seemed ten times too slow. The window for tests sleeps 16 ms to be like a screen, and that was in it.

- **The first turns lie.** The race between cores and GPU chose wrong for a small network, because the first turns are slow (threads still sleep) and it believed them for
  too long. Now both warm up, and the best of a few tries counts.
- **Reading twice is what costs.** The genes found the best number of bits for sorting, but always counted before each move. An AI saw that all counts can be made in one read. The
  genes could not find that, because no gene was about it. A search only finds what somebody thought of putting in it.

- **The fastest alone is not the fastest together.** The fastest sort wants 16 cores and 132 MB. Next to two others it was slower than a sort with one core and 12 MB is alone.
- **A contest finds mistakes in the compiler.** It makes hundreds of programs nobody would write. A layout called `place` did not work on the GPU, and only the contest noticed.
- **Know who else is at home.** Half of the times we measured one evening were nonsense, because this Mac was building other things. Now a contest looks first.

## What worked better than expected
- The language model had its blame right the first time it ran: 9 kinds of weights, checked by moving single ones.
- No recipe out of all that the genes made ever broke the sorting contract. The first ones did not compile, all for the same reason.
- One rule, only the owner changes memory, was made to keep files apart. It turned out to be what makes `together` safe, and what makes a proof about one
  file a proof about the whole game.
- `examples/learn` had every slope right the first time, to six digits. The formulas say "for every cell", and so does `each`.
- The robot of `village` played a million and a half steps, and said why the game was too hard: gnomes went on chopping while an orc hit
  them. It also found one who was born in the water.
- `keg` was written in one go, and all checks of its robot held the first time it ran: nobody lost, no gold below zero, no two
  gadgets in one place. The compiler said no nine times before that. Four of those were about names.
- Orcs, gnomes, gadgets and beer never needed to know how the others work. A bang is announced once, and orcs,
  gnomes and the screen each do their own thing with it. The order of the files never mattered.
- `luck(who, when)` as a question. No dice to keep, so any core can ask, and a game can be played again exactly.
- Pictures and levels as drawings in text files.

- The slow machine was wrong about time three times, and each time that taught us how a real core works. It does not wait for a write. It loses a lot when it guesses a
  jump wrong. And waiting only costs something if the next step needs what is on its way. Counting cache misses, which is what we began with, says little about any of that.
- Comparing every game bit by bit with the C found a mistake in the slow machine that no small test had found: a name that is written at two places.

- A compiler does not need recursion, and not even a tree. Three rows of memory for what is not finished are enough. It compiled itself at the second try.
- A language with few doors can be recorded without asking the program. That was free: messages, `together` and `luck(who, when)` had made everything repeatable already.
- A player on a network heard itself, and thought it was the other one. Only a test with two different players could see that.
- The slow machine in Plexi counts exactly the same steps and cache misses as the one in C. Two that were written apart and agree say more than one with many tests.
- A machine that rounds down needs no more than a shift to divide by 8. One that rounds to 0, like C, needs two steps more.
- WebAssembly forgets what memory is called. That is fine to travel with, and bad to tune with.
- Writing the same compiler twice finds mistakes in the first one: the Python parser fell over a `{` without a `}`.
- When files run together, a function can run in three ways: alone, in its own turn, or asked by somebody else about how it was. The first compiler copies its tree for that. The one in Plexi has
  no tree, so it reads the same words again with one number changed. That was less work, and it was right the first time.
- Who has to be copied is only known after everything was read. So a program with `together` is compiled twice: once to find out, and once to keep. Simple, and it costs less than a second.
- A whole game is a better test than twenty small ones. The cellar found three things that no small program had asked for: an empty `hero` as a value, `bool(true)` in memory, and the names of types for C.
- An editor needs to know what every name means, and the compiler had always found that out and thrown it away. Writing it down was enough. A second parser for editors, which is how it is often done, is a second opinion.
- Let a name be text that also knows where it was written. Everything that only wants text did not notice, so no rule of the language had to change.
- To understand half a program: leave out the line that cannot be read, keep its `{` and `}`, and look again.
- A test that walks at random shows that nothing breaks. A bot that wants to get somewhere shows that it *works*. In one night it found seven things that made levels of Quake impossible to finish, and every other test was green.
- The one who explains a language makes the mistakes that show where it is wrong. I wrote `{ vec3 place   int health }` in the help, and the compiler said no.

## What hurts, from most to least
1. **Two files that know the same orc.** Solved with `named by`. Physics knows where he is, `orcs` knows how drunk he
   is, and bringing that together was the most repeated line in the game. It was only half of the reason why time grows
   faster than the armies: 3,200 beings went from 3.1 ms to 1.5 ms. The other half is number 2.
2. **The closest one of a kind.** Solved with `near by` and `each`. First we made a package for it, and that was the wrong
   place: the game had to copy everyone into it every step, and only one core could ask. How things are found belongs
   where memory is made. 3,200 orcs and gnomes take 0.5 ms a step now, and 4.2 ms without all this.
3. **Names get in each other's way.** Mostly solved. It cost the most time of all: the compiler said no four times to `village`, and
   every time it was about a name: `room`, `part`, `to` and `gnomes`. Now a word only means something where that makes sense, and a
   variable, a file and a function can share a name. What is left: `where number == number` cannot be said, but `named number` can.
4. **A long line can only go on inside `( )`.** Solved. A line that ends with `+` or `and` goes on. And counting has a word of its own:
   30 loops in the games became two lines shorter, and none of those can go on forever any more.
5. **And then.** Solved with `story`. `jam` is made of nine of them, and there is no state or timer by hand. The best part
   was not planned: because a running story is an item in memory, "is everything still?" is just counting.
6. **No sound, no mouse and no letters.** Solved with `outside raylib`. Two things turned out to matter: sound cannot
   happen while files run together, so the world only remembers that something was loud. And a package that has to be
   opened first breaks when the game changes while it runs, so this one does not.
