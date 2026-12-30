# An engine in Plexi, after id Software

*29 December 2026. This is a plan. Only what says "works" is built. The first piece is there: `examples/quake` walks through real levels.*

The question: **what did people have to do by hand to get past their language and their machine, and can that be the ordinary way in Plexi?** Then a beginner gets it without knowing the trick, and it uses all
cores and the GPU, which they did not have.

We read the sources of Doom (see [DOOM.md](DOOM.md)), Quake, Quake 3 and Doom 3, the versions that id Software gave away. We read parts, not all of it: Doom 3 alone is about 850,000 lines, with its tools.

## What we may use

| | May we? |
|---|---|
| Their ideas | Yes. We write our own code for them |
| Their code | Yes, since Plexi is GPL too, version 2 or later. We say whose it is. Doom is version 2, Quake 2 or later, Doom 3 is 3 or later: code from Doom and from Doom 3 should not go in one program |
| Their pictures, sounds and levels | **No.** The code was given away, the art was not. "All of the Quake data files remain copyrighted", says the readme of Quake |
| Freedoom and LibreQuake | Yes. Freedoom is BSD, and so are the pictures, models and sounds of LibreQuake. Its game code and one picture are GPL 2. `examples/quake/get.sh` fetches it, and it stays out of git |
| Diablo | Never given away. What is on the internet was worked out from the program. We can learn from talks and articles about it, and we do not use the code |

## What they did, and what it becomes here

| What they did by hand | Why | In Plexi |
|---|---|---|
| **One block of memory at the start** (Quake, `zone.h`), and they had to give names to pieces to know who used what | asking for memory in a game is slow, and it breaks into pieces | **works**: all memory has a name and a size before the start |
| **Everything twice, so two processors can work** (Quake 3, `SMP_FRAMES 2`): the game fills one, the drawing reads the other. The programmer has to write `[tr.smpFrame]` in every place, and never forget one | one half may not change what the other half reads | **works** for files: `together` copies what others look at, and nobody can forget it. To do: the same for drawing |
| **Write down what comes in, and play it again** (Quake 3, the journal) | a mistake that happens once a week can be seen again | **works**: the tape, for every game, also with files and time |
| **83 functions for doing many at once**, written again for each kind of processor (Doom 3, `idSIMDProcessor`: 34,294 lines) | the compiler could not do it | **works in part**: `each` and `packed by field`, and the C compiler does the rest. To do: measure where it does not |
| **The game in a language of its own, on a small machine inside** (Quake: QuakeC, Quake 3: the QVM) | change the game without stopping, and a mistake cannot break the computer | **works**: live editing, and no pointers to break anything with |
| **Give each thing to draw one number, and sort those** (Quake 3: picture, thing, fog and light in 32 bits) | changing the picture is slow for a graphics card, so do the same ones together | `put in order` is there. To do: the drawing |
| **Know before the game what you can see from where** (Quake, the PVS: one bit for each pair of places) | most of the level is behind a wall | to do, and we can work it out on all cores or on the GPU |
| **Keep a wall with its light already on it** (Quake, the surface cache) | light is expensive, and it is the same as in the last frame | to do. **This is the best idea for the language**, see below |
| **Send only what changed** (Quake 3: a list by hand of every field, and it remembers 32 old messages) | a modem was slow | to do, and the list can go: the compiler already knows all fields |
| **Guess what happens next, and correct it** (Quake 3, `cg_predict.c`. Doom 3 lets things think ahead from the last news of the server) | the network is always late | to do. See below |

## Two ideas that could be new in the language

**1. Go back in time.** Somebody else's button arrives late. The nicest answer is: go back to that moment, put the button in, and play the steps again. In C++ this is hard, because the world is spread over
thousands of pieces with pointers between them, and one that you forget makes the two computers different. In Plexi all memory is known, has no pointers, and the same buttons give the same answer. So it may be as small as this:

    keep all as past.(ticks)            // not built. These words are only a first idea
    go back to past.(late.tick)

Sending only what changed is the same idea: compare two moments, field by field.

**2. Work it out once, until something changes.** The surface cache, the PVS, a baked light: all three are an answer that is kept, and thrown away by hand when it is not true any more. Forgetting that is one of the most
ordinary mistakes there is. The compiler knows who changes what, so it can do the throwing away. A spreadsheet works like that too.

    always light = each wall ...        // not built

## What must not be taken along

- **Drawing each dot only once** (Quake sorted edges for that). It was the right thing for one slow processor. Now it makes everyone wait for each other.
- **Clever ways to divide and take a root** (the famous `0x5f3759df` in Quake 3). Processors have an instruction for it now. We should measure that once, as a lesson.
- **Following a tree with pointers.** Counting used to be slow and memory fast. Now it is the other way round. Measure it before we believe it, also here.

## Who does what

- **Cores**: the game itself. Everybody thinks at once, and answers come in the same order.
- **GPU**: what every dot sees, light, and sparks. On a Mac first, with Metal. `raylib` draws without pictures on walls in 3D now, so that is the first thing missing.
- **NPU**: last, and only as an experiment. You cannot program one the way you program a GPU: on a Mac you hand a ready-made network to Apple's own tools. It could be good for enemies that learned to play, or to make a small picture bigger.

## The steps

Each one is something you can play or see, and each one is a contest between two or more ways.

1. **A room that is really 3D.** Stairs, bridges, looking up and down. Contest: every dot asks for its wall, against triangles on the graphics card.
2. **Pictures on the walls, and light that was worked out before.** On all cores and on the GPU, with the same answer.
3. **Know what you can see.** A big level, and only a small part of it is drawn.
4. **Walk, jump, fall and bump.** The feeling of Quake is mostly this.
5. **Monsters and weapons**, with tables of states and messages. There is a bot, so it tests itself.
6. **Go back in time**, and two to eight players over a bad network that we make bad on purpose.
7. **Light that moves**, with real shadows, as in Doom 3.
8. **Doors, lifts and the rest of real levels.** Reading and drawing them works already.
9. **The NPU.**

Every step ends with what the language was missing, and that goes into both compilers.

## What came of it: `examples/quake`

Plexi opens `pak0.pak`, the one file that Quake itself reads, and makes groups of what is in there: cuts, walls, pictures, light. Then every dot of the screen asks a ray for its color.

- Quake walks through the tree of cuts with a function that calls itself. Here a ray begins at the top again for each piece that it comes through. That is more work, but it needs no memory of its own, so all dots can go at once.
- 640 by 400 dots, one frame, on an M4 Max: **10.7 ms on all cores, 0.55 ms on the GPU**, and exactly the same picture. The only difference in the program is `on gpu` behind the memory of the screen.
  Measured once, over 1,200 frames in five levels, while the computer did other things too. It is the time to work out the picture, not to show it.
- The player walked at random for 40,000 steps through all nine levels, and was never in a wall. The first try was, in one level. Quake has a small push for that, and we needed it too.
- **Doors, lifts, buttons, teleporters and the way out work.** A door looks where you are, and nobody tells it. If you are in between, it goes back. A test stands next to each door and lift in all nine levels.
- **Monsters**: soldiers, dogs, knights, ogres, zombies, fiends, wizards and shamblers, with the movements from the file. All of them think at once, each sees the others as they were, and they never step over an edge.
  In Quake they go one after another, and each one that moves changes the world for the next.
- Their corners stay in the file as they are: 3 bytes each, 400,000 of them. The GPU reads them there. Nothing is unpacked.
- **The whole game with monsters: 11 ms a frame on all cores, 0.75 ms with the GPU.** The same picture. Measured the same way as above.
- **Six guns, things to take, armor, keys and sound**, all from the same file. What you can take is a table in `items.plexi`, one line for each. A new gun is one line in `gun.plexi`.
  Nobody else knows that there is sound: `sounds.plexi` looks at what everybody just did. So every file can be read alone.
- Boxes of shells are small levels in the file, and explosions are flat pictures. Both become triangles when the game starts, so drawing knows only one kind of thing.
- **Water, slime and lava, 30 December.** `water.plexi` only asks: how deep are you in it, and what is it? Walking and seeing look at that. Quake made the screen red or blue by changing its 256 colors, because that is so much
  less than 64,000 dots. We do the same, with one `each`, and it is still the cheapest way there is.
- **Lights that flicker**: every wall knows which lamp shines on it, and a lamp is one number. So a whole room goes dark because one number changed. `lamps.plexi`.
- **Trains** are doors that take the next two places when they arrive. That was 15 lines.
- **Who calls whom** was not finished: monsters call too when they die, and they can go through a teleporter. Without that the last level had no end. A test plays it now: three waves of monsters, and then the door opens.
- **A bot that plays it, press B.** `bot.plexi`, about 680 lines. It does not know the level. From where it stands it tries every way to walk, jump, fall, swim or ride, and from there again, all at once with one `each`, until it
  knows every place it can get to: five to thirty-five thousand. Then it picks what it wants (the way out, or else a key, a button, something nobody used yet), gives every place the number of steps to there, and walks down.
  It has the same legs, gun and doors as you. **It finishes eight of the nine levels**, in half a minute to about an hour of the game. Level 8 is too hard for it: it does not step aside when somebody shoots.
- **What the bot found.** At least five of these levels could not be finished by anybody, and no test had noticed. Each time it got stuck, the game was missing something that Quake does:

  | where it got stuck | what was wrong |
  |---|---|
  | a key was gone | who died lost the keys, and they were not in the level any more |
  | a trap that never opens again | "call that one in 4 seconds" was not read from the file |
  | rubble in the way | something can also make others disappear, and a door can call somebody |
  | a crusher in the corridor | a trigger that rests for 5 seconds fired in every step, and a door that stays where it goes does not go back for you |
  | a lift that nobody can take | one that waits until it is called is an ordinary lift from then on |
  | water with an edge of 32 | Quake forgets to pull you down until your feet are dry, and its levels count on that |
  | the last boss | who stands on a floor that sinks goes down with it, and lava burns monsters too |

  So a bot that wants to get to the end is a better test than one that walks at random for 40,000 steps. That one only showed that you are never in a wall.
- **When you die the level begins again**, as in Quake. A bot may stay, because it learns from what went wrong, until it finds nothing to do any more.
- **Buttons that you have to shoot, and an axe** (7) for when nothing is left. The gun says what it hit, and a button looks if that was itself. First the gun told the button, and the compiler did not want that: nobody writes in somebody else's memory. It was right, because this way is shorter.
- **The bot drowned**, again and again in the same tunnel. Now a place without air counts as further away, and it takes the way where it can breathe.
- Not there yet: the lightning gun, fish, and monsters do not hit each other. LibreQuake has no pictures for two of the monsters, so others stand in for them.
  A death knight looks like a knight, and an enforcer like a soldier. Both compilers can build it, and it is the same game.

**Reading files, before and after.** The first version counted bytes by hand, as C does. Then the language got `file layout`, and the reader was written again:

| | before | after |
|---|---|---|
| lines that count bytes from the start of something | 48 | a handful, where a list has no fixed place |
| `level`, `pak` and `models` together | 538 lines | 491 lines |
| how the files look | nowhere | `formats.plexi`, 141 lines |
| a file that is cut off, or of another kind | stops at some byte that does not exist | says what is wrong, for example `pak_head: magic should be PACK` |
| the same checks in a version without checks | none | all |
| one level | 2.5 ms | 2.5 ms |

Both make the same world, to the last bit. So the clean way costs nothing, and that is what we hoped to find.

**What the language was missing:** how long a text is, comparing a whole group with a text, `bytes.(at + 1)` and giving a whole row a new value inside `each`. A layout that says how a *file* looks was missing too. That is built now.
It also found a mistake: a layout with the name `link` did not compile, because C has a function with that name. Nobody should have to know that, so it is repaired. Now every number of the file is asked for by its place.
