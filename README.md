# Plexi

*A language for people doing hard work that has to be fast: engineers, game developers, graphics designers and statisticians.*

It should be quick and convenient to use, and above all it should help you do the correct thing and learn what that really means: units that must cancel, slopes the compiler works out, promises it checks and proves, the same answer on every machine. And it should use modern hardware well, all the cores and the GPU, without you having to write how.

Plexi is about one idea: **say what happens, say where things are in memory, and keep those two apart.** Then you can change how memory is packed, how many cores help,
or whether the GPU does it, and the answer stays the same, to the last bit.

```
layout orc {
    vec3  place
    float thirst
}

memory {
    orcs = room for 5000 orc, packed by field           // change this to `by item`, and nothing else has to change
}

when beer announces spilled as it {                     // files talk with messages, and never touch each other's memory
    each orcs as me where near(me.place, it.place) { thirst = thirst + 1 }
}
```

- No pointers, no hidden stack or heap, no garbage. All memory has a name, and is there when the program starts.
- Files run at the same time, and the order never matters. `each` does all rows at once, on one core, on many, or on the GPU.
- The same input gives the same game. So the compiler can **record any game on a tape** and play it again exactly, without the game knowing. It can also tell from which
  frame on, and in which memory, a changed program does something else.
- Change a game while you play it. Prove that a function keeps its promise. See what each line waits for.
- Plexi is written in Plexi: a compiler that builds a whole game, the machine that runs it slowly, and the one that writes WebAssembly. They make themselves.

## Try it

You need a C compiler and Python 3.11 or newer. A Mac needs nothing else. On Linux: raylib or SDL2.

```
./plexi play examples/keg            keep orcs away from the beer
./plexi play examples/village        a village in 3D, and orcs come
./plexi play examples/cellar         a dark cellar full of orcs, and seven kegs. Press B and it plays itself
sh examples/quake/get.sh             fetch the free levels of LibreQuake, and then:
./plexi play examples/quake          real Quake levels with doors and monsters, every dot worked out in Plexi
sh examples/talker/get.sh            a language model, Llama 3.2 with 1.2 billion numbers, and then:
./plexi run examples/talker          talk with it. Reading its file, words, thinking: all of it is Plexi, on the GPU
./plexi new mygame                   a game of your own
./plexi editor zed                   mistakes, colors and names while you type. For other editors, see editors/README.md
./plexi                              everything else
```

`./plexi prove` also needs a solver: `uv sync --project python` puts that in `python/.venv`, and nowhere else.

## What is where

| | |
|---|---|
| `plexi` | the command for everything |
| `examples/` | the games |
| `packages/` | what games can use: a window, network, statistics, physics, tables, charts, equations, and so on |
| `selfhost/` | Plexi written in Plexi: compiler, C writer, WebAssembly writer and the slow machine. `sh selfhost/build.sh` needs no Python |
| `python/` | the first compiler, and the tools around it. It knows all of the language, and has to become unnecessary |
| `host/` | the little bit of C and JavaScript between a game and a real computer |
| `editors/` | Plexi in Zed and other editors |
| `lessons/` | how a computer really works: guess, measure, and why |
| `contest/` | many ways to do one thing, under one contract, and which one wins |
| `bench/` | measuring |
| `docs/` | the words |

## Read

1. [Tutorial](docs/TUTORIAL.md): learn it, one step at a time
2. [Thinking in memory, cores and messages](docs/THINKING.md): what it is all for, and what to take with you to other languages
3. [Reference](docs/REFERENCE.md): all rules and tools
4. [Vision](docs/VISION.md): all ideas on one page, and which of them really work
5. [Plexi in Plexi](docs/SELFHOST.md): how far it is on its own feet
6. [Learned](docs/LEARNED.md): what went wrong, and what that taught us. [Proofs](docs/PROOFS.md) and [other languages](docs/LANGUAGES.md) are about just that. [Doom](docs/DOOM.md) is what we have to learn for that game

## What it cannot do yet

It is young. The compiler in Plexi knows the whole language and compiles every example, and what it makes does the same, to the last bit. It writes SPIR-V itself, so its programs can use a graphics card with Vulkan. It uses all cores too, but it has no live editing yet, so for making a game you still want the one in Python. `pong` and `crates` draw through an older window that it cannot build for yet. The GPU was only tried on a Mac, with Metal and with Vulkan. There is no Windows version.
Most of it was only tried on one computer.

## Tests

`./plexi test` is quick. `./plexi test calm` is everything that does not look at the clock. `./plexi test all` takes a while, and wants the computer for itself.

## Licence

Copyright (C) 2026 Ben Woodhead. Plexi is free software: you may give it away and change it under the GNU General Public License, version 2 or (as you like) any later one.
There is no warranty. The whole text is in [LICENSE](LICENSE). **What you make with it is yours**, under any licence you like: see [EXCEPTION.md](EXCEPTION.md). The examples are GPL.
Version 2 or later fits with the sources of Doom, Quake and Doom 3, and we learn from all of them.
`examples/quake` is after the source of Quake, Copyright (C) 1996-1997 Id Software, Inc. Its levels and pictures come from LibreQuake. They are not in here, and have their own licences.
