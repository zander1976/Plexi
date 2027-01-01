# Shannon 1948: "A mathematical theory of communication"

Bell System Technical Journal 27, 379–423 and 623–656. Free PDF from many university sites.

How this was read: from the original. Parts and section numbers as printed; numbers from memory, check before quoting.

## The gist

| # | Plain words | Where |
|---|---|---|
| 1 | Information is **surprise**, not meaning. Measure it in **bits**. | Introduction |
| 2 | Entropy H = −Σ p log p is the only measure that obeys 3 simple rules. | Part I §6 "Choice, uncertainty and entropy"; Theorem 2, Appendix 2 |
| 3 | You can compress a source down to H bits a symbol, and no further. | Part I §9, Theorem 9 (noiseless coding) |
| 4 | Every noisy channel has a **capacity** C. Below C you can send with as few errors as you like. Above C you cannot. | Part II §13–14, Theorem 11 |
| 5 | A wire with bandwidth W and noise N carries C = W log2(1 + P/N) bits a second. | Part IV §25, Theorem 17 |

## 3 ideas rarely used today

| Idea | Why it is forgotten | Why it matters |
|---|---|---|
| **The series of approximations to English** (random letters, then pairs, then triples, then words). A ladder to see how much structure a model has caught. | Today we only report one loss number. | A language model, or any model, can be shown as a rung on the ladder: "as good as a 3-gram". |
| **Rate for a fidelity criterion** (Part V): how many bits you need if a small error is allowed. This is rate–distortion. | Only coding people use it. | It tells how many bits a weight or a sensor really needs. Direct link to Plexi's `bits` research. |
| **Entropy power** (Part III): the power of white noise with the same entropy. | Seen as a curiosity. | A single number for "how random is this noise" in the same units as the signal. |

## What Plexi could offer

| Kind | Proposal |
|---|---|
| Word | **Units of information**: `bit`, `nat`, `byte` as real units, like metres. `log2` gives bits, `ln` gives nats, and adding bits to nats is a unit error. |
| Package | `stats.entropy(p)`, `stats.information(x, y)` (mutual information), `stats.kl(p, q)`: all with units in the answer. |
| Check | **Capacity check**: if a program says it sends N bits a second on a channel with given bandwidth and noise, the compiler says when that is above C. Also for quantized nets: "4 bits a weight, but the weights carry 2.1 bits". |
| Package | `texts.ladder(corpus, model)`: the Shannon ladder, a table of bits a letter for 0-gram to n-gram and the model. |
| Teach | A demo: type a sentence, see the surprise in bits of each letter as a bar. Video-first, fits the courses (PLAN 32). |
