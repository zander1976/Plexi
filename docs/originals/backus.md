# Backus 1978: "Can Programming Be Liberated from the von Neumann Style?"

Read 1 Jan 2027. PLAN 42.

**Source, honestly.** John Backus, Turing Award lecture 1977, *Communications of the ACM* 21(8), 1978, pp. 613–641. The copies online (Computer History Museum, CMU, Glasgow) are scans with no text in them, and this machine has no tool to read scans. So this page is from what is well known of the paper and its section plan, checked against secondary sources: the Wikipedia page "FP (programming language)", the Wikipedia page "Von Neumann programming languages", and Dijkstra's review, EWD 692. **Section numbers are as remembered. Check them against the scan before citing in a paper.**

## The gist

- A von Neumann computer moves one word at a time through one narrow tube between processor and memory: "the von Neumann bottleneck" (§ 3).
- Languages copy it. The assignment statement is the same bottleneck in the language. It "keeps us thinking in word-at-a-time terms" (§ 4; the phrase is widely quoted).
- Inner product, two ways. As a loop, with names and an index. As one line, `Def IP ≡ (/+)∘(α×)∘Trans`: turn, times each, add up (§ 5).
- Keep the framework small and the changeable parts big. A few fixed *combining forms* build all programs: composition, construction, condition, apply to all (α), insert (/) (§§ 6, 7, 11).
- Because the forms are fixed, programs obey laws, and you can prove two programs equal by algebra (§ 12). State changes only once per big step: "applicative state transition" systems (§ 14).

## 3 ideas rarely used today

| Idea | Where | Today | What Plexi could offer |
|---|---|---|---|
| **An algebra of programs.** Laws such as [f, g]∘h = [f∘h, g∘h], and α f ∘ α g = α (f∘g). Prove two versions equal by rewriting | § 12 | Haskell's rewrite rules and "fusion" do some of it, hidden inside the compiler. Nobody sees the proof | **a check**: `./plexi same A B` proves two functions give the same answer, by laws first and `prove.py` second. The paper shows "same bits everywhere"; this would show "same meaning" |
| **Few combining forms, on purpose.** FP cannot make new forms. That limit is *why* the laws hold | §§ 6, 11 | Languages add features; laws get lost | **a rule** for design: each new word must say which laws it keeps. Put it in the WORDS page next to each word |
| **One state change per big step (AST).** Between steps, everything is a function with no state. Then the state is replaced at once | § 14 | Rare as a whole design. Games and Elm-like apps do it by habit | Plexi *has* this already (see below). Offer **a word** in the report: "this turn changed: these fields", as one clear transition |

One more: **§ 15, machines.** He asked for new computers, not only new languages. Plexi's gates, GPU and NPU work asks the same.

## What Plexi already does (honestly)

| Backus | Plexi | How close |
|---|---|---|
| apply to all, α f | `each`, and a function of one item runs on many | yes, and in parallel by default |
| insert, /+ | `sum(...)`, `count(...)` over a group | only fixed ones |
| no word-at-a-time | no pointers; `each` over rows; `in order` must be asked for | yes |
| no hidden state | a function with `->` cannot change memory; `into` says what may change | yes, and stricter than most |
| AST: one state change per step | "the right side is worked out before memory changes"; in `each`, all see the others as they were before | yes: this is AST |
| combining forms as values | a function can be given by name (`def energy`), copied at compile time | half: no forms you can build and pass around at run time, on purpose |
| reasoning about programs | `promises`, `python/prove.py` | yes, but about values, not about two programs being equal |

## What Plexi does not do

- No algebra of programs. The compiler does not rewrite by laws, and does not show proofs that two versions are equal.
- No construction form [f, g, h] as a word: many functions on the same input, giving a row.
- No insert with any function (only `sum` and friends).
- Plexi keeps names and `=`. Backus wanted no variables at all. Plexi's view: names are fine when each one is written once per turn, and the compiler knows who writes it.

## What the critics said

Dijkstra (EWD 692) called it "a valid research effort", but said it "suffers badly from aggressive overselling of its significance". He also found the case against ordinary languages oversimplified, and noted that the functional style moves a lot of data. That last point matters for Plexi: whole-array style must not copy. Plexi's `where` copies rows once, on purpose, and `layout` shows it.

## Secondary used

- Wikipedia, "FP (programming language)": the list of forms.
- Wikipedia, "Von Neumann programming languages": the bottleneck quote.
- Dijkstra, EWD 692 (review of the lecture), cs.utexas.edu.
