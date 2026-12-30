# Doom, and what it asks of our language

We read the source of Doom that id Software gave away (`github.com/id-Software/DOOM`, 45,090 lines in the `.c` files, version 1.10). The question was: how would we make this, and what has to change in the language
before we can? Nothing was copied, and Doom does not run in our language yet.

## First: what may we do with it?

- **The code** is GPL version 2. Reading and learning is fine. Whoever translates it line by line makes something that falls under the GPL too. So: study it, write our own game, and keep any real port in a repository of its own, with the GPL.
- **The pictures, sounds and levels** were never given away. The README of Doom says you need the real data. For testing there is Freedoom, made by others to be free. Its licence has to be read before we use it.

## What Doom already does like us

It was written in 1993, and it is closer to us than most games of today.

| in Doom | here |
|---|---|
| `D_PostEvent`: all input goes in one row, and is handled once in a tic | `packages/input`. Ben remembered this one right |
| `ticcmd_t`: what a player does in a tic is a handful of numbers | the one number that `packages/duet` sends |
| a demo is only those numbers, and the game plays again | the tape. Ours also has files, time and everything else that comes in |
| network: everybody runs the whole game. `consistancy` compares where a player is, to see if it went wrong | `duet`. Our tape compares *all* memory, and says which part is different |
| asks for 6 MB at the start and then divides it itself | all memory is there at the start, and named |
| 967 states in a table say what a monster does next | data, not code. Good for us |
| `MAXVISSPRITES 128`, `MAXVISPLANES 128`: it says how much there can be | `room for 128 sprite`. We stop with a message instead of drawing something wrong |

## What we would do differently

**1. One thing with 30 fields becomes a few rows.** `mobj_t` has where it is, how it looks, how it thinks, and six pointers to others. Moving needs a few of those, and fetches all of them.
We would have places, looks and minds as groups of their own, or one group `packed by field`.

**2. Pointers become names.** `target` points at a monster, and when that one dies somebody has to know. Here it is a number with `named by`, and "is it still there?" is a question with an answer.

**3. The rule about who is first goes away.** `P_RunThinkers` goes through all things in a list, and each one changes the world at once. So who was born first shoots first. All dice come from one row of 256 numbers, that everyone
takes the next one of, in 79 places. That makes it impossible to use two cores. With `each`, messages and `luck(who, when)`, all monsters think at once. **The price:** the old demos of Doom would not play right any more. It would be a game *like* Doom.

**4. Recursion.** It has three functions that call themselves: drawing the tree of walls, looking if a monster sees you, and spreading sound. We made our own of two of those kinds without recursion:

- the tree: a row of what still waits, with the far side below the near side;
- sound: go through all doors until nothing changes any more. This is how *ants* would do it, and it can run on many cores.

On 200 random trees and 200 random maps they gave exactly the same as functions that call themselves. So for Doom, recursion is not needed.

**5. The tree of walls may go too.** Doom needs it to draw from near to far, once for each wall. A graphics card would turn it around: each of the 320 columns of the screen asks for itself which wall it sees. That is
`each columns as me`, and no column needs another.

## What is missing in the language

Tried on 29 December, with the compiler.

| what Doom needs | how often | now | what to do |
|---|---|---|---|
| **Bits**: `&`, `|`, `<<`, `>>` | shifts alone in 395 lines | **done, in both compilers**, as words: `flags has is_shootable`, `flags with is_solid`, `flags without is_solid` | `both_bits(a, b)`, `different_bits(a, b)` and `shifted(a, 3)` do the rest |
| **A table in the source** | 967 states, sine, and more | **done, in both compilers**: `table states of state { stand = 12, 10, look }` | the name of a row is a constant, like `S_POSS_STND` in Doom, and nobody has to keep two lists the same |
| **Numbers of 2 bytes** | everywhere in the levels | put together from two bytes | a layout that says how a *file* looks, with `short` in it, only for loading |
| **A picture from memory to the screen** | 64,000 bytes, each frame | **done**: `raylib.picture(dots, 320, colors, corner, 640)` | every byte says which color. `each dots as dot at i { }` fills it on all cores or on the GPU |
| **Bits after the dot, exact** (16.16) | `FixedMul`, everywhere | needs 64 bits in between, and we have 32 | floats. They are the same on every computer for us, and that was the reason for 16.16 |
| **A function in a table** | the states: `A_Chase`, `A_Pain`, 59 of them | no | `choose` with a number. It is longer, and you see all of them at once |
| **Take the last one off a row** | the row that waits | **done, in both compilers** | `take last of waiting as here { }`. We ran into this ourselves |

Not one of these asks for a new way of thinking. Bits, pictures and tables were the three that really stopped us. All three are there now.

## What came of it: `examples/cellar`

Built on 29 December. Orcs took the beer, and one or two gnomes carry it home. It is our own, and nothing in it comes from Doom except ideas.

- **Every column asks for its wall, then every dot for its color.** `each columns` and `each dots`. Doom could not do that, because it had one core and had to draw every dot only once. 64,000 dots with floor, ceiling,
  walls and things take about 0.16 ms a frame on all cores of this Mac (measured at a quiet moment, but not a real contest), and the GPU makes exactly the same picture.
- **What an orc does is a table of 8 rows**, with names instead of numbers.
- **Light, noise and smell are one idea**: a cell takes the strongest of its four neighbours, minus one, and all cells do that at once. So a throw is heard around the corner a bit later, and orcs follow where you *went*.
  Doom does noise with a function that calls itself.
- **All pictures are letters in the source.** The name of a picture is a constant that says where it begins.
- **A bot plays it, and wins.** It gives the same buttons as a player, so it can test the game, alone or two of them over the network. `./plexi test cellar`.

What went wrong was worth more than what went right. One keg was counted twice: the cellar asked "who stands here?" about the start of the step, and the gnome asked after it had walked. When things happen at once, both sides
have to ask **about the same moment**. That is true in every language with threads or a network.

What the language did not make easy: all constants shared one set of names, also with packages. That is repaired now: a constant belongs to its file. And a field and a variable with one name still bite each other.

## The plan

1. Bits, `picture`, tables, and "take the last one". Each is small, and other games want them too.
2. A room of our own: a level as a drawing in a text file, walls by asking each column. On the cores first, then `on gpu`, with the same answer.
3. Monsters: a table of states, all thinking at once, and sound that spreads.
4. Two players with `duet`, and a tape of every game.
5. Only then, and in a repository of its own: read real levels.

After that, Quake is the next one to read. It is GPL as well, and it asks for other things: a world that is really 3D, and games written in a language of their own that runs on a small machine inside. We have that machine.
