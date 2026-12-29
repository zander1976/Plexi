# tiny, in two pages

*A draft. Nothing here has been sent to anybody.*

## The question

A game is thousands of things that change at the same time, sixty times a second. In C that is fast, and hard to change safely. How much of what
makes C fast can a language keep, if it gives up pointers, a heap and recursion, and has **one rule: only the owner of memory changes it**?

A file is the owner of its memory. Others can look, and they can send a message. From that one rule four things follow, and that is the idea I would like
to have judged:

1. **Files can run at the same time and give one answer.** Each sees itself as it is and all others as they were.
2. **A group can be split over cores without thinking about it.** `each orcs as me { … }` changes only `me`.
3. **A promise about one file can be proven by looking at that file only**, and then holds for the whole program.
4. **The whole program is a story.** Everything between files is a message, so a run can be read as text, by a person or by a language model.

## What it looks like

    when wolves.all as wolf meets nearest sheep.all as sheep within 12 where wolf.is_hungry {
        tell wolves catches(wolf.number, sheep.number)
    }

    contract {
        shows all
        told bitten, scared, went_home
        announces is_home, lost
        uses main, vec3
        promises all.life > 0
    }

The first is a rule in a third file, so wolves and sheep do not know each other. The second is checked by the compiler, and its last line is proven.

How memory is laid out is said apart from what the program does, and never changes the answer:
`all = room for 200 orc, packed by field, named by number, near by place`.

## What there is

A compiler in Python that writes C, programs without a window, in a window, and in a browser, and eleven games and demos. One is a village in 3D that you defend. Another
trains a small neural network.

| | |
|---|---|
| Speed next to C written by hand, 10,000 things, one Mac | 0.95 to 1.03 times the time. One case 1.2 |
| Same answer with files in another order, and on many cores | 6 games, 20 orders each, always the same to the last bit |
| Promises about whole files that are proven | village 10 of 10 in a minute, meadow 7 of 7 |
| Random programs on which prover and program agree | 600, each run 3 times |

## What is not new

Layout apart from meaning is in Halide (for loops) and in databases. Messages and owners are in Smalltalk and Erlang. Steps in which everybody sees the state from
before are in Lustre and Esterel. Contracts are in Eiffel, and proving them in Dafny and Spec#. Choosing a function by all its arguments is in CLOS and
Julia. I think the combination is new, and I am not sure of that.

## What is weak

- The proofs about the language are by hand and not checked by a machine. The compiler is only tested.
- Nobody besides me and an AI has written a program in it. So I do not know if it is easy.
- No recursion, no text in variables, and names of constants are the same for all files.
- A message arrives a step later. That is easy to forget, and it gave us the same mistake twice.
- `python/prove.py` needs a minute for a file of 200 lines, and gives up on sums over a group.
- An AI wrote most of the compiler, from my ideas and with my decisions.

## My question

Is "only the owner changes it, and everybody else sees how it was" enough of an idea to build a language on? Or does it break down in a program that is not a game?
