# What other languages teach us, and run while you edit

Written 2026-12-28. Research only. Nothing in Plexi was changed for this.

## In 1 minute

**Your idea is right, and most of it already works.**

You asked for: save a file, it compiles at once, run it right away, make it fast later. `python/live.py` does that now:

- You save. 2 builds start at the same time, on 2 cores.
- The quick one is not optimized. It takes over first.
- The fast one takes over when it is ready.
- The game keeps running. Its memory moves along.

**My advice: do not build an interpreter or a VM.** (An interpreter reads code and does it step by step. A VM is a pretend computer that runs
such code, like Java has.) Keep 1 compiler and 1 kind of output, C. Make the wait shorter.

**The surprise:** in our biggest games the slowest part is not the C compiler. It is our own compiler, because it is in Python.
In `keg` it takes about 0.3 s, and the quick C build takes 0.2 s.

**Next steps, small to big:**

1. **Make 1 function faster**: `find_all` in `python/compiler/checker.py`. I tried it on a copy. Our compiler became about 30% faster, and the C that
   came out was the same, byte for byte.
2. **Add 1 test**: play each game with the quick build, the fast build and the release build. All must give the same answer. I tried it on 6 games. They do.
3. **Catch typos**: `helth = 3` makes a new variable now, and nobody tells you.
4. **Add `ask`**: a way to type 1 question and get 1 answer. That is the scripting part. `python/tests/test_tutorial.py` can already do it inside.

**Do not build:** a VM, our own bytecode, our own machine code, a file format like a Java class.

**The main risk:** 2 engines that do not agree. Then a bug is there when you test and gone in the release, or the other way around.
An interpreter would be a second engine. Now we have 1 compiler with 2 speeds, so there is much less that can differ.

## 5 lessons that come back everywhere

1. **Waiting is a top complaint.** Rust, Julia and C++ users all put it near the top. Guard the time from save to play like you guard speed.
2. **Tools hurt more than the language.** OCaml, Go, Python and C++ users like the language, and get stuck on packages, building and docs.
3. **Hidden rules cost more than extra words.** PowerShell returns things you did not ask for. Lua makes a new variable from a typo. **Plexi does that too** (I tried it).
4. **Error messages are part of the language.** OCaml and Julia users name bad ones as a big problem. Elm made good ones its trademark.
5. **You can add later. You can hardly remove.** The makers of Lua say so, and C++ and C# show it.

## What takes the time now

**These are my own measurements**, on a copy in `/tmp`, on an Apple M4 Max with 16 cores. Another program was working on the same Mac, so read them as
"about". Middle value of 5 to 9 runs. 1000 ms is 1 second.

| Game | Lines of Plexi | Plexi to C | C, quick (`-O0`) | C, fast (`-O2`) |
|---|---|---|---|---|
| crates | 302 | 45 ms | 83 ms | 289 ms |
| meadow | 361 | 33 ms | 96 ms | 494 ms |
| pong | 608 | 73 ms | 97 ms | 430 ms |
| jam | 695 | 153 ms | 128 ms | 713 ms |
| orcs | 930 | 91 ms | 131 ms | 810 ms |
| village | 1513 | 208 ms | 155 ms | 1229 ms |
| keg | 2113 | 306 ms | 193 ms | 1437 ms |

The lines include packages that the game uses.

What you feel, from save to a running game, as `python/live.py` itself says it (add 20 to 40 ms, because it looks at a file twice before it believes it):

| Game | Playing again | At full speed |
|---|---|---|
| crates | 0.23 s | 0.44 s |
| village | 0.46 s | 1.52 s |
| keg | 0.62 s | 1.89 s |

So the README is right about 0.2 seconds for `crates`. For `keg` it is 3 times as long. It grows with the game.

**Where our own compiler spends it.** One helper, `find_all`, walks through the whole tree again and again. (The tree is how the compiler
keeps your program in memory.) In `keg` it was about 2 of every 3 seconds under a profiler. (A profiler measures which function takes the time.
It also slows things down, so this is only roughly true.) Reading and splitting the text is a small part: about 25 ms.

**The try-out.** I let `find_all` remember which fields each kind of node has, and use a list instead of calling itself:

| Game | Plexi to C before | After | Same C? |
|---|---|---|---|
| keg | 284 to 291 ms | 203 to 205 ms | yes, byte for byte |
| village | 193 to 199 ms | 134 to 137 ms | yes |
| all 7 games | | 24 to 31% less | yes |

From save to play in `keg` went from 0.62 to 0.52 s.

**What did not help:** building `host/game.c` once and keeping it. That saved 8 ms of 197.

## Your idea, piece by piece

| What you said | Is it there? | What to do |
|---|---|---|
| Compile on every save | Yes, `python/live.py` | Keep |
| Quick and not optimized first, fast later | Yes, `-O0` and then `-O2` | Keep |
| Use all our cores | A bit: 2 builds at once | Later, see below |
| Slow compiles must not stop testing | Yes for small games. `keg` is at 0.6 s | Step 1 |
| Files you did not change are ready already | No. All files become 1 C file each time | Not yet, see below |
| A kind of bin, like a Java class | Yes, in a way: a `.so`. That is real machine code that a running program can load | Keep |
| Run it in a VM or in WebAssembly | `python/web.py` makes WebAssembly for a browser | Only for the web, not for testing |
| Scripting | Almost: `ask` in the tutorial test | `ask`, in the plan |
| Release build makes it fast | Yes, `python/play.py GAME release` | Keep |

### Why no interpreter

- **It would be slow where we need speed.** The V8 team (the engine in Chrome) built an interpreter for WebAssembly. It was 20 times slower or more than
  compiled code, and they call it useful only for debugging [V8 2018]. `village` needs about 0.5 ms for a step at full speed (my measurement). 20 times
  that is 10 ms. A step may take 16.7 ms, and drawing has to fit too. That is a guess, not a measurement. Six thousand fireflies would be worse.
- **It would hardly save time.** An interpreter only takes away the 0.2 s of the quick C build. Our own 0.3 s stays.
- **It is a second engine.** `each`, `together`, `near by`, stories and messages would all exist twice, and must agree to the last bit.

### Why not 1 compiled file for each source file, yet

- In Plexi, files look into each other. If `orcs.plexi` packs its memory another way, the code of every file that reads orcs changes. So "only this file changed"
  is often not true.
- Reading the text of unchanged files again costs about 25 ms in `keg`. There is little to win there.
- The big number is the fast build, 1.4 s. It runs while you play already, so you do not wait for it.
- **When to do it after all:** if "at full speed" gets above 5 seconds, or the quick C build above 0.5 s. Then cut the C in parts and build those on all cores.
  Decide if a part is old by *what is in it*, not by its date. Go changed to that in version 1.10 [Go 2018].

### How to test that all builds agree

The danger is real:

- The OCaml manual says that its interpreter and its compiler can give slightly different numbers with a dot, because on some processors the compiled code does
  times and plus in 1 step [OCaml manual]. Plexi already forbids that, with `-ffp-contract=off`.
- A test tool that wrote random C programs found more than 325 bugs in C compilers [Csmith 2011].

What to do, from easy to thorough:

1. **Same game, all builds.** Play every game with `-O0`, `-O2`, and `-O3` without checks (that is a release). Compare the checksum. (A checksum is 1 number that
   changes if anything in memory is different.) I could not find this test in the project. `python/tests/test_game.py` compares packing, threads and file order. The README says that
   both builds give the same answers.
2. **With a player.** The robots in `bench/watch_*.c` play the game, so more code runs.
3. **Random programs.** `python/prove.py` was tested with 600 of them. The same idea works here: make 1, build it 2 ways, compare.
4. **When it differs:** stop at the first step that is not the same, and show that step.

**What I found** (my own test, on a copy):

- 6 games (pong, jam, keg, orcs, village, meadow), 3000 frames, `-O0`, `-O1`, `-O2`, `-O3`: **always the same checksum**.
- The same 6 games, 20,000 steps with the robots, `-O0`, `-O2`, and `-O3` without checks: **always the same**.
- The quick build is slower to run: `village` 3 times, `keg` 4 times. That is fine for the second before the fast one is there.

Not tested: a game that breaks a promise. There a release *must* differ, because it leaves the checks out.

## Pipes and select: what to take from PowerShell

In PowerShell you can write: take these things, keep some, show 2 fields. It is nice because things stay things. They do not become text.
The document that started PowerShell says it: pipe objects, not text [Monad 2002].

Plexi already has the good part, with other words:

    orcs.beers = 0 where number == 2                  change only some
    find orcs as one where beers > 3 { ... }          look for one
    total = sum(orcs.beers)                           from many to one

What is missing is only a quick way to *look*. An idea, **not real yet**:

    python3 ask.py examples/orcs "count(orcs)"
    python3 ask.py examples/orcs "show orcs.number, orcs.beers where beers > 3"

It reads, and changes nothing. So it is safe while a game runs. The first line could be made now, with what is in `python/tests/test_tutorial.py`.
The second line needs a new word, `show`.

**Do not take these 2 traps along:**

- **Everything leaks out.** In PowerShell every line that gives a value adds it to the answer of the function, also without `return` [PowerShell return]. In the example of
  Microsoft, a text "Please wait" ends up in the answer. In Plexi a function gives 1 thing, with `return`. Keep that.
- **A list falls apart.** If a function returns a list, PowerShell sends the items 1 by 1. To keep the list whole you write an odd comma: `return (, $array)`.
  In Plexi a group is always a group, also with 1 or 0 things in it. Keep that.

## All languages in 1 table

| Language | Take this | The complaint that keeps coming | For Plexi |
|---|---|---|---|
| PowerShell | Things go through the pipe, not text | Answers leak, lists fall apart | Add `ask`. Keep 1 clear `return` |
| Jai | Fast builds as a goal from day 1 | You cannot get it: closed beta | Let people try Plexi early |
| Haskell | A question changes nothing | Hard to learn, hard to know the cost, slow builds | You have it: `->`. Keep the words plain |
| OCaml | 2 ways to run 1 language | Docs, tools, error messages | Docs that are tested, like TUTORIAL |
| Elm | Errors that help | Few releases, doors closed | Keep `outside` as a door to C |
| F# | Steps from left to right | Follows C#, in its tools too | Do not depend on 1 editor |
| Clojure | Plain data for everything | Not confirmed | You have it: groups |
| C | Simple, runs everywhere | Memory mistakes | You have no pointers. Good |
| C++ | Pay only for what you use | Libraries, build times, too big | Say no often |
| Rust | Mistakes found before it runs | Slow builds, and hard | Guard the wait |
| Go | 1 tool, 1 style, build cache | "How should I write this?", missing features | Show 1 good way in examples |
| Zig | Own fast debug build | Old code breaks | Tell people what changed |
| Odin | Packing is a word in the language | No package tool, on purpose | You have packing. Keep `python/package.py` small |
| Python | You can start in 1 second | Many tools for packages | 1 way, for always |
| JavaScript | Change and see at once | No types, too much to remember, dates | Types stay. Few rules |
| TypeScript | Types that help the editor | The checker was slow | Same illness as ours, see below |
| Java | Start slow and safe, get faster | Slow start | Quick build first, as now |
| Kotlin | "Nothing" must be said out loud | Java can still give nothing | `find ... otherwise`. Keep it |
| C# | Change code while it runs | Too many features, some edits refused | Few features |
| Swift | Easy to read | Builds give up on 1 long line | No clever guessing of types |
| Lua | Tiny, and lives in many games | A typo makes a new variable | Same trap in Plexi. See below |
| Julia | Feels like a script, runs fast | The first run is slow | Measure the *first* run too |
| Erlang, Elixir | Change a running system | Few people and jobs, tools | You have messages and live change |

## The details

### PowerShell
- **Take:** things in the pipe. See above.
- **Complaint:** leaks and lists. I found no yearly survey. But Microsoft explains both traps in its own manual, with the way around them.

### Jai
Jai is not open to all. So this is split.
- **Public:** Jonathan Blow showed it in talks and streams since 2014. It is still a closed beta. Wikipedia says so for February 2026 (I saw that line in a search only).
- **Told by a user (1 person, 2024):** 44,000 lines build in about 1.3 seconds. More than 2/3 of that is the LLVM part. (LLVM is the big toolbox that makes fast machine code.) [McCarthy 2024]
- **Second-hand, not confirmed:** 168,000 lines in 2.5 seconds, and an own quick backend for testing with LLVM for release. (A backend is the part of a compiler that writes machine code.)
  I only found this in forum posts, not in a text by Blow.
- **How things work together:** a note by a fan says you can change how a group is packed with 1 word, and that code can run while compiling. That fan also says it is old and not official [JaiPrimer].
- **For Plexi:** quick build for testing and a slow one for release is the same plan as ours.

### Haskell, OCaml, Elm, F#, Clojure
- **Haskell.** In the survey of 2025, 553 people wrote what they want to change. Big themes: 2 kinds of text that do not fit, more examples, too complex, and "Make GHC 10x faster" (GHC is
  their compiler). Many also fear laziness. (Lazy means: only worked out when needed. So you do not know when it costs time.) [Haskell 2026]
  **For Plexi:** never hide *when* something happens.
- **OCaml.** Survey of 2023, 349 people. 87% are happy with the language. Only 23% find libraries well explained. 62% say the tools confuse new people. [OCaml 2023]
  **For Plexi:** a good language is not enough. The first hour counts.
- **Elm.** Its maker wrote in 2015 that a compiler should be an assistant [Elm 2015]. The complaint: version 0.19 closed the door to JavaScript for normal users, and the last version I could
  find, 0.19.1, is from October 2019 [Elm story, a blog]. **For Plexi:** `outside` is that door. Never close it.
- **F#.** Take `|>`, which sends a value to the next step. The only survey numbers I found are from about 2017, and I could not confirm the year. So I leave them out.
- **Clojure.** The report about the 2025 survey does not list complaints. **Not confirmed.**

### C and C++
- **C.** The makers of Chrome say about 70% of their serious security bugs are memory mistakes in C and C++. Half of those use memory that was given back already [Chromium].
  **For Plexi:** no pointers and no giving back. That whole group is gone, except in `outside`.
- **C++.** Survey of 2024: 45% say libraries are a *major* pain, and 43% say build times [C++ 2024]. In 2026 the summary of what people wrote names the same: packages first, then headers and modules,
  then build times. That summary was made by an AI, and says so [C++ 2026].

### Rust, Go, Zig, Odin
- **Rust.** Most admired language in 2025, 72% [Stack Overflow 2025]. But 55% wait more than 10 seconds for a rebuild. Of those who left Rust, about 45% gave slow builds as a reason
  [Rust builds 2025]. In the big survey of 2025, slow builds are again near the top [Rust 2025]. **For Plexi:** you can be loved and still lose people by waiting.
- **Go.** Survey of 2025: 91% are happy. The top 3 pains: "am I writing it the right way?" 33%, a feature that is missing 28%, finding packages to trust 26% [Go 2025].
  **For Plexi:** `python/package.py look` helps with number 3. Few people have that.
- **Zig.** They made their own debug backend. Building the Zig compiler went from 75 to 20 seconds in 2025 [Zig 2025]. In 2026 small changes to it take about 0.23 to 0.29 seconds, on 1 kind of
  computer (Linux, x86) [Zig 2026]. New versions can break old code. One user needed about 30 commits to move a library to 0.15.
- **Odin.** Packing by field is part of the language, like ours. Its FAQ says there will *never* be an official package manager [Odin FAQ].

### Python, JavaScript, TypeScript
- **Python.** In 2024 people named many tools for the same job: venv 62%, virtualenv 25%, Conda 19%, Poetry 18%, uv 11% [Python 2024]. That is my reading of it. The survey does not call it a complaint.
  A known trap: `def f(list=[])` makes that list only once, and all calls share it. It is in the official tutorial with a warning. **For Plexi:** values are copied, so this cannot happen.
- **JavaScript.** Survey of 2025. Top pains in the language: no types (1,195 answers), too much to keep in your head (412), dates and times (314) [JS 2025].
- **TypeScript.** Their compiler was written in TypeScript itself, and was slow. They wrote it again in Go. The code of VS Code went from 77.8 to 7.5 seconds [TypeScript 2025].
  **For Plexi:** this is our case. Our compiler is in Python. `SELFHOST.md` (Plexi in Plexi) is not only fun. It may be the biggest win for save and run. Not measured yet.

### Java, Kotlin, C#, Swift
- **Java.** Starts with an interpreter and has 2 compilers, 5 levels in all [Java levels]. It works, and it is huge. Their page counts 1.2 million lines for the VM [HotSpot]. They still work on slow starts:
  a small example went from 0.031 to 0.018 seconds in version 24 [Java 24].
- **Kotlin.** If something can be nothing (`null`), you must say so. But values from Java get around that [Kotlin]. **For Plexi:** check well what comes from `outside`.
- **C#.** Hot Reload changes code while it runs. Renaming, deleting and changing what goes into a function are on the list of what it does not do in Visual Studio [C# edits].
  **For Plexi:** we load the whole game again and move memory by name. That is simpler, and does more.
- **Swift.** A well known error: "unable to type-check this expression in reasonable time". The team says it can happen in correct code. Their way of guessing types can explode [Swift 2025].
  **For Plexi:** no guessing that can explode.

### Lua, Julia, Erlang and Elixir
- **Lua.** In many games. The makers wrote: "It is much easier to add features later than to remove them" [Lua 2007]. Their own book warns that a typo in a name can give a bug that is
  hard to find [Lua book]. Lua 5.5 now lets you declare names [Lua 5.5].
  **Plexi has the same trap. I tried it.** Memory has `health`. A function says `helth = 3`. The compiler says nothing. It makes a new variable, and `health` does not change.
  An error for "set, but never read" would catch this one. That is a small job, and a good one.
- **Julia.** The top technical complaint in 2025: slow builds, 50%. Second: you cannot make 1 file to give away, 46% [Julia 2025]. They improved a lot in version 1.9, by keeping machine code: the first use of
  one package went from 11.66 to 0.08 seconds. The price: preparing takes 10 to 50% longer, and files are bigger [Julia 1.9].
  **For Plexi:** `release` gives you 1 folder to give away. Be proud of that.
- **Erlang and Elixir.** 2 versions of a file can live at once, old and new. With a third one, whatever still runs the oldest is stopped [Erlang]. Survey of 2025 among Elixir users, where to improve: more users and jobs 20%,
  tools 18% [Elixir 2025].

I left out Ruby and PHP. I did no research on them.

## Run while you edit: what others did, and what it cost

| Who | What they do | What it cost them |
|---|---|---|
| Java | Interpreter first, then 2 compilers | A very large VM. Slow starts are still being worked on |
| .NET ReadyToRun | Machine code made before | Files 2 to 3 times bigger. Code less fast, so it is made again while running |
| .NET Hot Reload | Puts changes in a running program | A long list of what it cannot do |
| Zig | Own backend, and only builds what changed | Years of work. Not on every computer yet |
| Rust with Cranelift | Another backend for testing | In 1 big project only 5 to 12% faster. They say it has not delivered in full yet |
| Go | Remembers what it built | Little. This is the cheapest good idea here |
| Julia | Keeps machine code of packages | Longer preparing, bigger files |
| OCaml | Interpreter and compiler | Small differences, written down in the manual |
| Flutter (Dart) | Changes code while it runs, real machine code for release | `main()` and starting values do not run again. People get confused |
| Chrome (V8) | Quick compiler first, slow one behind it | 2 compilers. Quick code was 50 to 70% slower in their test |
| TCC | A tiny C compiler | Old numbers: 9 times faster than GCC on a Pentium 4. Not tried here |
| Erlang | 2 versions live at once | You must think about how old memory fits new code |
| Unity | Starts the game fresh in the editor | It takes time. If you turn it off, old values stay |
| Handmade Hero | The game is a library that is loaded again | Almost nothing. **This is what Plexi does** |
| WebAssembly | 1 kind of code for all browsers | A step extra. In Plexi it runs on 1 core |

**What I read in this:** the cheap ones are Go and Handmade Hero. The expensive ones have 2 engines. V8 and Plexi make the same choice: quick code now, good code right behind it.

The Flutter lesson is for us too. `start()` does not run again after a change. README says it: press R. A small note in the window, "start() changed, press R", would save someone an hour.

**TCC as a quick C compiler?** It could make the 0.2 s smaller. But it is another C compiler, so more can differ. And it does not touch our own 0.3 s. Try it only after step 1.

## Plan

| Step | What | How we know it is good |
|---|---|---|
| 1 | Faster `find_all`. Then look what is slowest next | Same C, byte for byte, for all games. `keg` plays within 0.5 s |
| 2 | Test: quick, fast and release agree | 6 games the same, with and without the robot |
| 3 | Error for a variable that is set and never read | `helth = 3` is refused. All games still build |
| 4 | `ask.py` for 1 question | All questions in TUTORIAL give the same answer |
| 5 | Print the time in 2 parts: "Plexi 0.2, C 0.2" | You see at once which one grows |
| 6 | Only if it gets slow: C in parts, on all cores | "Full speed" under 5 s |
| Later | Plexi in Plexi, see SELFHOST.md | B and C are the same |

## What I could not confirm

- Anything about how fast Jai is, or its own backend, from Blow himself.
- Recent surveys for PowerShell, C#, F#, Kotlin, Lua, Zig and Odin. I did not find them. What is said about their complaints comes from manuals, talks and forums.
- "C# has too many features". I saw it in talks with its lead designer and in articles, only as parts of text in a search. I did not read those in full.
- The complaint about Clojure.
- "Zig, about 30 commits" is 1 person on a forum, and I only saw it in a search.
- How fast an interpreter for Plexi would be. 10 ms is a guess from a number of V8.
- How fast Plexi in Plexi would be.
- If the builds agree on another processor. I only used this Mac.
- The numbers of the 2026 C++ survey for pains. That year did not ask the same way in the part that I saw. So I used 2024.

## Sources

Read by me, or searched for the exact words, unless it says otherwise.

**Surveys**
- [Rust 2025]: 2025 State of Rust, published March 2026. https://blog.rust-lang.org/2026/03/02/2025-State-Of-Rust-Survey-results
- [Rust builds 2025]: Rust compiler performance survey 2025, more than 3,700 answers. https://blog.rust-lang.org/2025/09/10/rust-compiler-performance-survey-2025-results
- [Go 2025]: published January 2026, 5,379 people. https://go.dev/blog/survey2025
- [C++ 2024]: 1,261 people answered that question. https://isocpp.org/files/papers/CppDevSurvey-2024-summary.pdf
- [C++ 2026]: 1,434 people. https://isocpp.org/files/papers/CppDevSurvey-2026-summary.pdf
- [Python 2024]: more than 30,000 people. https://lp.jetbrains.com/python-developers-survey-2024/
- [JS 2025]: State of JavaScript 2025. https://2025.stateofjs.com/en-US/features/
- [Julia 2025]: page 8. https://julialang.org/assets/2025-julia-user-developer-survey.pdf
- [OCaml 2023]: 349 people. https://ocaml-sf.org/docs/2023/survey-results.html
- [Haskell 2026]: about the survey of 2025, 553 written answers. https://blog.haskell.org/what-would-you-see-changed-in-haskell/
- [Elixir 2025]: 447 people answered that question. https://elixir-hub.com/surveys/2025
- Clojure 2025: https://clojure.org/news/2026/02/18/state-of-clojure-2025
- [Stack Overflow 2025]: seen in a search only. https://survey.stackoverflow.co/2025/technology/

**Makers and manuals**
- [Monad 2002]: The Monad Manifesto. Seen in a search only. https://devblogs.microsoft.com/powershell/monad-manifesto-the-origin-of-windows-powershell/
- [PowerShell return]: https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_return
- [OCaml manual]: https://ocaml.org/manual/5.3/native.html
- [V8 2018]: Liftoff. https://v8.dev/blog/liftoff
- [Go 2018]: Go 1.10. https://go.dev/doc/go1.10
- [Zig 2025]: https://ziglang.org/devlog/2025/
- [Zig 2026]: https://ziglang.org/devlog/2026/
- Zig 0.15, moving a library, a forum: https://ziggit.dev/t/writergate-migration-experience/12095
- Rust with Cranelift, 2026: https://goals.rust-lang.org/2026/improve-cg_clif-performance.html
- [Odin FAQ]: https://odin-lang.org/docs/faq/ and packing: https://odin-lang.org/docs/overview/
- [Julia 1.9]: https://julialang.org/blog/2023/04/julia-1.9-highlights/
- [TypeScript 2025]: https://devblogs.microsoft.com/typescript/typescript-native-port/
- [Java levels]: https://devblogs.microsoft.com/java/how-tiered-compilation-works-in-openjdk/
- [Java 24]: https://openjdk.org/jeps/483
- [HotSpot]: https://openjdk.org/groups/hotspot/
- [C# edits]: https://learn.microsoft.com/visualstudio/debugger/supported-code-changes-csharp
- C# getting complex, a talk with its designer in 2016, seen in a search only: https://www.theregister.co.uk/2016/05/19/mads_torgersen_and_dustin_campbell_on_the_future_of_c/?page=2
- .NET ReadyToRun: https://learn.microsoft.com/dotnet/core/deploying/ready-to-run
- [Kotlin]: https://kotlinlang.org/docs/java-interop.html
- [Swift 2025]: https://forums.swift.org/t/roadmap-for-improving-the-type-checker/82952
- [Lua 2007]: The Evolution of Lua, part 7. https://www.lua.org/doc/hopl.pdf
- [Lua book]: https://www.lua.org/pil/14.2.html
- [Lua 5.5]: https://www.lua.org/manual/5.5/readme.html
- [Erlang]: https://www.erlang.org/doc/system/code_loading.html
- Flutter: https://docs.flutter.dev/tools/hot-reload
- Unity: https://docs.unity.com/en-us/engine/6000.5/manual/scripting/compilation-and-code-reload/code-reloading-editor/domain-reloading
- TCC: https://bellard.org/tcc/
- [Chromium]: https://www.chromium.org/Home/chromium-security/memory-safety/
- [Elm 2015]: seen in a search only. https://elm-lang.org/news/compilers-as-assistants
- Python, the shared list: https://docs.python.org/3/tutorial/controlflow.html
- Handmade Hero, day 22: https://guide.handmadehero.org/code/day022/

**Research**
- [Csmith 2011]: Finding and Understanding Bugs in C Compilers. The number was seen in a search only. https://www-old.cs.utah.edu/~regehr/papers/pldi11-preprint.pdf

**People, not official**
- [McCarthy 2024]: Four Years of Jai. https://smarimccarthy.is/posts/2024-12-02-four-years-of-jai/
- Jai, 168,000 lines, a forum: https://news.ycombinator.com/item?id=33720330
- Jai, status: https://en.wikipedia.org/wiki/Jai_(programming_language)
- [JaiPrimer]: https://github.com/BSVino/JaiPrimer/blob/master/JaiPrimer.md
- [Elm story]: https://derw.substack.com/p/whatever-happened-to-elm-anyway and on the closed door: https://dev.to/kspeakman/elm-019-broke-us--khn

## SPSS, R and MATLAB: about all of it, and never about one

In SPSS you write `COMPUTE bmi = weight / (height * height).` and it happens for every person. There is no loop, and no number of the person. That is not a small thing: because
nobody said "first this one, then that one", it does not matter who does it. A GPU or an NPU has thousands of hands and wants to hear exactly that.

| | SPSS | R, MATLAB | Plexi now |
|---|---|---|---|
| something for each row | `COMPUTE b = a * 2.` | `b <- a * 2` | `each people as me { b = a * 2 }` |
| only some of them | `IF (age > 60) old = 1.` | `old[age > 60] <- 1` | `each people as me where age > 60 { old = true }` |
| one number about all | `DESCRIPTIVES a.` | `mean(a)` | `stats.mean(people.a)` |
| one number about each kind | `AGGREGATE /BREAK=town` | `tapply(a, town, mean)` | **half.** `in order towns as it at t { ... stats.mean(people.a where town == t) }`. That goes through everybody once for each town |
| only for now, leave some out | `SELECT IF`, `FILTER BY` | `people[people$age > 60, ]` | `stats.mean(people.a where age > 60)`, since 30 December. It copies those rows first |
| other rows of the same thing | `LAG(a)` | `a[-1]` | in `each` with a number, but nobody says it is about neighbours |
| tables times tables | `MATRIX` | `A %*% B` | only 4 by 4. `examples/learn` does it by hand |

What those three do worse: R and MATLAB make a copy for each step in between, and you do not see how much memory that takes. SPSS cannot do anything it was not made for. And in none of them
do you see where the numbers are.

**The same questions in all three.** 400 made-up people, how old they are, how many beers they drink and how they feel. In R:

```r
people <- read.csv("people.csv")
aggregate(cbind(age, beers, mood) ~ town, people, mean)
cor.test(people$beers, people$mood)
coef(lm(mood ~ beers, people))
with(subset(people, age > 60), cor(beers, mood))
summary(aov(beers ~ town, people))
t.test(beers ~ age < 30, people)
summary(lm(mood ~ age + beers, people))
```

In SPSS:

```
GET DATA /TYPE=TXT /FILE="people.csv" /DELIMITERS="," /QUALIFIER='"' /FIRSTCASE=2
  /VARIABLES=name A20 town A20 age F8 beers F8 mood F8.1.
MEANS TABLES=age beers mood BY town /CELLS=COUNT MEAN.
CORRELATIONS /VARIABLES=beers mood.
REGRESSION /DEPENDENT=mood /METHOD=ENTER beers.
TEMPORARY.
SELECT IF (age > 60).
CORRELATIONS /VARIABLES=beers mood.
AUTORECODE town /INTO town_number.
ONEWAY beers BY town_number.
T-TEST GROUPS=age(30) /VARIABLES=beers.
REGRESSION /DEPENDENT=mood /METHOD=ENTER age beers.
```

R and SPSS are not on this computer, so those two were written from what we know and never ran. The Plexi one is `examples/survey`, and it does run: its averages, correlations and slope were compared with Python's.
It is about 130 lines and R needs 8. Most of ours say where a number goes on the page, and what a person is. The counting itself is as short as in R:
`stats.goes_with(people.beers where age > 60, people.mood where age > 60)`. **So for a quick question about a table, R is still the better tool.** Plexi gets interesting when the same numbers
have to go into a program that keeps running, or when there are so many that it matters where they lie.

**What is worth taking, in this order.** All of it is about all rows at once, so it can go to a GPU:

1. **Done:** `stats.mean(people.age where town == 3)`: a group with a `where`, given to a function.
2. `each people by town as here { towns.here.average = mean(age) }`: one answer per kind.
3. Sums on the GPU. `each` goes there now, and `sum` over a whole group stays on one core.
4. Big tables, `a * b` for any size. That is what an NPU is made of.

