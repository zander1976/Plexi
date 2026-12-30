# An engine in Plexi, after id Software

*29 December 2026. This is a plan. Only what says "works" is built.*

The question: **what did people have to do by hand to get past their language and their machine, and can that be the ordinary way in Plexi?** Then a beginner gets it without knowing the trick, and it uses all
cores and the GPU, which they did not have.

We read the sources of Doom (see [DOOM.md](DOOM.md)), Quake, Quake 3 and Doom 3, the versions that id Software gave away. We read parts, not all of it: Doom 3 alone is about 850,000 lines, with its tools.

## What we may use

| | May we? |
|---|---|
| Their ideas | Yes. We write our own code for them |
| Their code | GPL. Whoever copies it, or translates it line by line, makes something that is GPL too. So we do not do that in this repository |
| Their pictures, sounds and levels | **No.** The code was given away, the art was not. "All of the Quake data files remain copyrighted", says the readme of Quake |
| Freedoom and LibreQuake | Art made by others to be free. Read their licences before anything of it comes in here |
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
8. **Real levels**, in a repository of its own, so the rules of their files and ours stay apart. LibreQuake first, if its licence says yes.
9. **The NPU.**

Every step ends with what the language was missing, and that goes into both compilers.
