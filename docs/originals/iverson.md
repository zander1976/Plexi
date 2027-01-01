# Iverson 1979: "Notation as a Tool of Thought"

Read 1 Jan 2027. PLAN 42.

**Source.** Kenneth E. Iverson, Turing Award lecture 1979, *Communications of the ACM* 23(8), 1980, pp. 444–465. Read from the full text at jsoftware.com (`papers/tot1.htm`), the original, with the author's sections.

## The gist

- Notation shapes thought. Maths notation is good for thinking, but not universal or runnable. A programming language can be both (§ 0).
- Five things make a notation good: easy to say what the problem has, suggestive, hides detail, few words, easy to prove with (§§ 1.1–1.5).
- Work on whole arrays. Reduce (+/), scan (+\), outer product (∘.×), inner product (+.×) (§ 1.3).
- The inner product works with *any* pair of functions. ⌊.+ gives the shortest route; ∨.∧ says what can be reached (§ 1.3).
- Proofs are chains of identities, each one runnable, so a machine can check every step (§§ 1.5, 4). Write it clear first, make it fast later (§ 5.4).

## Quotes and places

| § | What |
|---|---|
| 1.1 | +/+\⍳5 is 35: the balls in a tetrahedron, said as it is seen |
| 1.3 | p⌊.+q gives "the minimum distance possible" over routes |
| 1.5 | proof by exhaustion: check De Morgan on every case with an outer product |
| 4.1 | duality: a f.g b equals a mirror of (m a) df.dg (m b). De Morgan and logs are one rule |
| 5.4 | against "premature emphasis on efficiency in computer execution" |

## 3 ideas rarely used today

| Idea | Where | Today | What Plexi could offer |
|---|---|---|---|
| **The inner product with any two functions.** min.+ is shortest paths, or.and is reachability, max.min is the widest road, max.+ is Viterbi, xor.and is logic over bits | § 1.3, § 4.7 | Called "semirings". Known in graph libraries (GraphBLAS), rare in languages | **a word**: NOTATION.md's `through` with a pair, say `a through b by min and +`. One GPU kernel for all of them. xor.and fits the bits research and gate nets |
| **Dualities as a rule the compiler can use.** ×/ = exp of +/ of log. And.or = not of or.and of nots | § 4.1 | Only by hand: log-sum-exp in ML, De Morgan in circuits | **a check and a choice**: the compiler may swap a product of many chances for a sum of logs (no underflow), and *shows* what it picked. One word turns it off |
| **Proof by exhaustion with an outer product.** For small sets, just try every case | § 1.5 | Rare. Property tests pick random cases instead | **a check**: `python/prove.py` tries 300,000 inputs. For bytes, bits and small ints it could try *all* of them, and then say "proved, by every case" |

Two more worth keeping:

- **Scan**, the running sum, +\ (§ 1.1). Mamba and RWKV need it (PLAN 32o). It can run in parallel because + does not care about grouping.
- **Identities as tests** (§ 4). A page of the tutorial could be lines like `sum(prices) == sum(prices where prices > 10) + sum(prices where prices <= 10)` that run.

## What Plexi already does (honestly)

| Iverson | Plexi | How close |
|---|---|---|
| work on whole arrays, not items | `each`, a function of one item runs on many | yes |
| reduction +/ | `sum`, `count`, `stats.mean` over a group | only fixed ones |
| select by a mask | `where` | yes |
| few symbols, one rule: right to left, no precedence (§ 1.4) | plain words, and the precedence from school | a different aim: words for readers, not symbols |
| clear first, fast later (§ 5.4) | "what, check, how"; the compiler picks and shows | yes, and further than APL |
| runnable proofs | `promises`, `python/prove.py` | yes, a real prover; APL only had identities |

## What Plexi does not do

- No inner product with any pair. Only `matrix.times` (+ and ×).
- No outer product: a table from two rows and a function.
- No scan word. `calculus.add_up` is one running sum (of measured steps), not a general scan.
- No general reduce with your own function (e.g. max of pairs, or a fold of rotations).
- No arrays of any rank: tables are rows with dots.
- No dualities used by the compiler.

## Secondary

None used.
