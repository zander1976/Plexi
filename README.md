# Plexi

*A language for people doing hard work that has to be fast: engineers, game developers, graphics designers and statisticians.*

It should be quick and convenient to use, and above all it should help you do the correct thing and learn what that really means: units that must cancel, slopes the compiler works out, promises it checks and proves, the same answer on every machine. And it should use modern hardware well, all the cores and the GPU, without you having to write how.

**For everything it does, Plexi asks: what does everybody take for granted here, does it have to be so, and can we do it better?** A test or a number decides. When the usual way wins, we use it and say so.
The open questions are in [docs/AGENDA.md](docs/AGENDA.md).

Plexi is about one idea: **say what happens, say where things are in memory, and keep those two apart.** Then you can change how memory is packed, how many cores help,
or whether the GPU does it, and the answer stays the same, to the last bit.

Plexi is a small C-like language. No pointers, no heap, no garbage: all memory has a name and is there when the program starts.
It has two compilers: one in Python, and one written in Plexi that builds itself with only a C compiler. They write C, Metal, SPIR-V and WebAssembly. No LLVM.

## Three things that are new

### 1. Same bits everywhere

One program gives the same answer, to the last bit, on one core, on all cores, on the GPU (Metal, and Vulkan through MoltenVK), on a slow reference machine, in WebAssembly, and from both compilers. Training a network too.
It comes from about ten small rules: rows of an `each` cannot see each other's writes, sums keep one order, no fused multiply-add, maths functions written in Plexi and not taken from libm, the same denormals on both sides, random numbers from a seed and a row, and a way back that needs no float atomics.

It has been measured on 13 programs: every way but fast maths gave the same answer.

### 2. Slopes written as on paper

You write a slope as Leibniz did. The compiler writes the way back (reverse mode) as ordinary Plexi. Both compilers do it.

```
d cost(3) / d damper                          the slope at 3
d2 cost(3) / d damper2                        the slope of the slope
d height(place) / d place                     a vec3: the way up
blame = d mistake / d w after think()         every weight of a network at once
```

### 3. `each` runs on the cores or the GPU, and Plexi chooses

`each` says every row can go at once. Add `on gpu` to a memory and the code stays the same. Plexi times the cores and the GPU while the program runs, and moves work to the quicker one.
That is only safe because the answer cannot change.
The NPU is a package (`packages/npu`, through Core ML). It has 16-bit numbers and is not the same bits, so Plexi never picks it by itself.

## What it looks like

The heart of a program that fits a line by its slopes. The whole file runs, and both compilers find 3.000 and 1.000 (the points lie on y = 3x + 1).

```
memory {
    points  = 1000 point, packed by field, on gpu      // where: change this line, and nothing else changes
    w       = 2 float                                   // y = w.0 * x + w.1
    blame   = 2 float
    mistake = float
}
def think() {
    total = 0.0
    in order points as p {
        gap = w.0 * p.x + w.1 - p.y
        total = total + gap * gap
    }
    mistake = total / 1000
}
count step below 500 {
    blame = d mistake / d w after think()           // the slope, from the compiler
    each w as v at i { v = v - blame.i * 0.5 }      // all rows at once
}
```

## Three demos, no downloads, no window

You need a C compiler and Python 3.11 or newer. A Mac needs nothing else.

```
./plexi run examples/light      a path tracer on the cores and the GPU. It says: "the same picture, to the last bit". About 8 s
./plexi run examples/gates      AND, OR and XOR learned with the compiler's slopes. Under 1 s
./plexi run examples/brake      a stopping distance found by Gauss-Newton from 40 stops, with error bars. About 2 s
```

More: `examples/control` (LQR and a Kalman filter), `examples/bayes`, `examples/chip` (one network on the cores, the GPU and the NPU).
Games with a window: `./plexi play examples/village`, `examples/fireworks`, `examples/galaxy`.
A 5-minute demo script is in [docs/DEMO.md](docs/DEMO.md).

## Status and limits

- It is young, and most of it was only tried on one computer: an Apple M4 Max.
- The GPU was only tried on Apple hardware. Vulkan went through MoltenVK, which turns it into Metal. On other cards we expect different bits for division and square root.
- The NPU is not the same bits: it agrees to 0.02.
- Not every pair is tested. No test runs our own compiler's output on Metal yet. The Metal and Vulkan checks use a 32-bit hash.
- Our own compiler knows the whole language and gives the same answers, but its C takes 1 to 5 times as long: it does not yet send work to the GPU everywhere.
- Same bits is not right bits. Ordered sums are as accurate as a plain loop, no better.
- There is no Windows version.

## Papers

Papers about Plexi are being written.

## Read

1. [Tutorial](docs/TUTORIAL.md): learn it, one step at a time
2. [Plexi in two pages](docs/PROFESSOR.md): the idea to be judged
3. [Thinking in memory, cores and messages](docs/THINKING.md)
4. [Reference](docs/REFERENCE.md): all rules and tools
5. [Vision](docs/VISION.md): all ideas, and which of them really work
6. [Plexi in Plexi](docs/SELFHOST.md): how far it is on its own feet
7. [Learned](docs/LEARNED.md): what went wrong, and what that taught us

## What is where

| | |
|---|---|
| `plexi` | the command for everything |
| `examples/` | games and programs |
| `packages/` | a window, network, statistics, physics, solvers, the NPU, and more |
| `selfhost/` | Plexi written in Plexi. `sh selfhost/build.sh` needs no Python |
| `python/` | the first compiler, and its tests |
| `host/` | the little bit of C and JavaScript between a program and a real computer |
| `docs/` | the words |

## Tests

`./plexi test` is quick. `./plexi test calm` is everything that does not look at the clock. `./plexi test all` takes a while, and wants the computer for itself.

## Licence

Copyright (C) 2026 Ben Woodhead. Plexi is free software: you may give it away and change it under the GNU General Public License, version 2 or (as you like) any later one.
There is no warranty. The whole text is in [LICENSE](LICENSE). **What you make with it is yours**, under any licence you like: see [EXCEPTION.md](EXCEPTION.md). The examples are GPL.
Version 2 or later fits with the sources of Doom, Quake and Doom 3, and we learn from all of them.
`examples/quake` is after the source of Quake, Copyright (C) 1996-1997 Id Software, Inc. Its levels and pictures come from LibreQuake. They are not in here, and have their own licences.
