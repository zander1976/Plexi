# Thinking in memory, cores and messages

This is not about the words of the language. It is about how to think, and most of it works in C, C++, Rust, Python or on a graphics card too. Each part has three pieces:
**what it is**, **what it is meant for**, and **take it with you**: what to do in the language that you use tomorrow.

The numbers are from one Mac (M4 Max). On yours they are different, and the differences between them are the same kind.

## 1. Begin with the memory, not with the code

**What it is.** You write down first what there is and how much of it at most: `orcs = room for 5000 orc`. It is all there when the program starts.

**What it is meant for.** A processor adds two numbers in a fraction of a nanosecond, and waits 110 for a number that is far away. What is behind each other costs about 2 for each line of the cache.
So where things are decides how fast it is, much more than how clever the code is.

**Take it with you.** Before you write a function, write a list: what is there, how many, who changes it, who reads it, and how often. In C that is arrays at the top of a file. In Python it is one numpy
array for each field, and not a list of objects. If you cannot say how many there can be, that is the first question, not a detail.

## 2. What you use together, lies together

**What it is.** `packed by field` puts all places behind each other, `packed by item` keeps each orc whole. It is one word, and the rest of the program does not know.

**What it is meant for.** A loop that only needs `place` should not drag names and beer along. A loop that needs all of one orc should not go to twenty places.

**Take it with you.** In C this choice is in every line that touches an orc: `orcs[i].x` or `orcs_x[i]`. So hide it behind two small functions from the first day, and you can still change your mind. C++, Rust and Java
have the same trouble, and a list of pointers to objects is the worst of all: every step can be a trip to far away.

## 3. One owner for each piece of memory

**What it is.** Only the file that has it can change it. Everybody can look.

**What it is meant for.** If something is wrong, there is one place to search. And if only one can write, nobody needs a lock.

**Take it with you.** Write above each struct who may change it, and keep to that. Most locks are there because nobody ever decided this. Rust asks who owns a *value*. Ask as well who owns a *subject*: the
gold, the places, the score.

## 4. Everybody sees how it was

**What it is.** In `together` and `each`, all see the world as it was when the step began. Then everything changes at once.

**What it is meant for.** Then the order does not matter. And if order does not matter, you can give it to sixteen cores, or to a thousand.

**Take it with you.** Two copies: read from the old one, write in the new one, and swap. This one habit makes more programs safe to run in parallel than any lock. Designers of chips have worked like this for
forty years: in Verilog, `<=` means "after the clock ticks".

## 5. Say what happens to each, not in which order

**What it is.** `each` is the normal loop, and `in order` is the special one that you have to ask for.

**What it is meant for.** The `for` of C promises an order that you nearly never need. The compiler has to keep the promise, because it cannot know that you did not mean it.

**Take it with you.** At every loop, ask: could I do this backwards? If yes, it can be done by many. If no, find out which number is carried from one round to the next. Often it is a sum, and a sum can be split.

## 6. Think like a graphics card

A shader is a small program for one dot or one thing, and it runs a million times at once. That is why it is so strict: it can read what everybody can read, and only write its own answer.

| | GLSL, HLSL, Metal | CUDA | here |
|---|---|---|---|
| what you write | the program for one | the program for one, and how they stand in blocks | the program for one, `each orcs as me` |
| who am I | `gl_FragCoord` | `blockIdx`, `threadIdx` | `at i` |
| can I write in another | no, or only in special memory | yes, and it is your problem | no. Send it a message |
| who moves the data | you | you | the compiler, and it stays there as long as it can |
| is the answer the same as on a processor | not promised | not promised | yes, to the last bit |

**What is good in them.** GLSL makes the wrong thing impossible. CUDA lets you say that a block of workers shares a small, quick memory, and that is where its speed comes from. We do not have that yet, and should think about it.

**What is not.** You write the program twice, once for each side, and the part in between (buffers, bindings, copies) is most of the work.

**Take it with you.**
- A graphics card is not quick. It is wide. One thing takes longer than on a processor, and a million take the same time as one.
- The trip costs. So do not send small work, and leave the data there between two steps.
- `if` is expensive when neighbours choose differently, because they walk in step. Sort them, so that the same go together.
- Everyone writing in one place is what it cannot do. Turn it around: let the place ask who has something for it.

## 7. Do not call. Say what happened

**What it is.** `announce spilled(here)`. Who cares, listens. `tell orcs ouch(7, 3)` is for one file, and it is done in its own turn.

**What it is meant for.** The beer does not have to know that there are orcs. And because a message is only data, it can be counted, saved, sent to another computer or read by a person.

**Take it with you.** Instead of calling eight functions when a door opens, put `door opened` in an array and let each part go through it. No design patterns are needed for that: an array and a loop.

## 8. What comes in has one door

**What it is.** Keys, mouse, network, files and the clock come in at one place. The compiler can keep them on a tape.

**What it is meant for.** A program that gets the same input and does the same again is a program that you can repair. Every bug is a file that you can send to somebody.

**Take it with you.** Never read the clock or the dice in the middle of your program. Read them once, at the edge, and pass them on. That alone makes a test possible for nearly everything.

## 9. Waiting is data

**What it is.** A story that waits is an item in memory. You can ask how many are waiting, and for what.

**What it is meant for.** Threads and `async` hide this. Then nobody can say why nothing happens.

**Take it with you.** Keep what is unfinished in a list with a name and a time, and not in a call that did not return.

## 10. Say what must be true

**What it is.** `promises result >= 0`. Tried with hundreds of thousands of inputs, and proven if that is possible.

**Take it with you.** Write the sentence, even if your language cannot check it. An `assert` is a good start. If you cannot write the sentence, you do not know yet what the function is for.


## When two things meet: what about Jai?

An orc walks into a keg. In a language with objects you now have to choose. Is it `orc.hits(keg)` or `keg.hitBy(orc)`? With ten kinds of things that is a hundred pairs, and no good place for any of them. That is the hole in object
thinking: **what is between two things belongs to neither of them.**

Jai is a language for games by Jonathan Blow. It is still not open to everybody, so what we know is from talks and from people who use it. What people like most in it:

| in Jai | here |
|---|---|
| any code can run while it is compiled, also a whole game | only the choices of `packed`, `many` and overloading. **We do not have this** |
| how a struct is packed is a word | the same, and nothing else changes |
| a `context` goes along with every call, with the memory to use and more | no need for memory, because nothing is asked for while it runs. **For other things we have nothing** |
| builds a big game in seconds | we build in a fraction of a second, but our games are small |
| no objects with methods, only data and functions | the same |

We could not find that Jai has something special for two things that meet. It lets you choose the function by the kinds of both. What we made goes further: the meeting itself is a thing in the language, with its own place.

    when orcs.all as orc meets kegs.all as keg within 1.5 { tell orcs ouch(orc.number, strength(keg)) }

It stands in a third file. Orcs know nothing of kegs. Take the file away and both still work.

**Take it with you.** Make a file for the rules between things, one function for each pair that matters, and call them from one loop over what is near each other. Never put it inside one of the two.


## Uncommon places

The best ideas were often somewhere else already. What we looked at, and what it could give us:

| where | what they know | here |
|---|---|---|
| **Chips** (Verilog) | everything happens at the tick of a clock, and sees the old values | this is `together`. It works |
| **Factory machines** (PLC) | read all inputs, think, write all outputs. Again and again, for thirty years without a crash | this is `listen`, the steps and `draw`. It works |
| **Smalltalk, Erlang** | things only talk with messages | works between files |
| **Shaders** | one program for a million things, and none of them can hurt another | `each`. It works |
| **SPSS, APL** | talk about all of it, never about number 7 | half. See the end of [other languages](LANGUAGES.md) |
| **Spreadsheets** | the most used programming language there is. A cell says what it *is*, not when to work it out | **not yet.** `always total = sum(kegs.beer)`, and it is only counted again if a keg changed |
| **Bookkeeping** | nothing appears and nothing disappears. What leaves one book arrives in another, since the year 1494 in print | **not yet.** `keeps gold`: the compiler checks that gold only moves, and is never made by a mistake |
| **Ants** | they do not talk. They leave a smell on the ground, and others read the ground | **done.** Many add to one place, at once: `spill 1 into ground.here`. No locks and no messages, because adding whole numbers gives the same in any order. A graphics card is good at this too, but ours only does it on the cores so far |
| **Inform**, for stories you read | rules with exceptions: "instead of eating the lamp, say no". The most exact rule wins | **maybe.** Rules for what meets what, where a special one goes before a common one |
| **A kitchen** | everything is cut and stands ready before the fire goes on | memory at the start. It works |
| **Sheet music** | many play at once and nobody gives orders. They share the time | stories, a little |

The three that say **not yet** would be new for us, and we think they fit: they say something about *all* of it, order does not matter, and the compiler can check them.
Which of them is really good we only know when a game needs it.
