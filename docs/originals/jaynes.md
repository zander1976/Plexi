# Jaynes 1957: "Information theory and statistical mechanics"

Physical Review 106, 620–630 (Part I) and 108, 171–190 (Part II). Free copies at bayes.wustl.edu (the Jaynes archive).

How this was read: Part I from the original; Part II from summaries (secondary). Section numbers from memory: check before quoting.

## The gist

| # | Plain words | Where |
|---|---|---|
| 1 | When you know only a few averages, pick the distribution with the **most entropy** that fits them. It assumes nothing else. | Part I §2 "Maximum-entropy estimates" |
| 2 | The answer is always p ∝ exp(−λ1 f1 − λ2 f2 …). The λ's are **Lagrange multipliers**. | Part I §2 |
| 3 | The normalizer Z(λ), the **partition function**, holds everything: its slopes give the means and the spreads. | Part I §2–3 |
| 4 | Statistical mechanics is then **not physics but inference**: the Boltzmann distribution is just the fairest guess. | Part I §3 onward |
| 5 | If a max-entropy prediction fails, you have **found a missing constraint**: new physics, or a new fact. | Part I, discussion; Part II extends to time and quantum (secondary) |

## 3 ideas rarely used today

| Idea | Why it is forgotten | Why it matters |
|---|---|---|
| **A failed prediction is a discovery.** Max entropy says "this is all I know"; a miss says "there is more". | People tune the model until it fits instead. | A clean way to find what a model lacks, for the car, for data, for SPSS users. |
| **Error bars from Z.** The variance of any average is a second slope of log Z. | People sample instead. | Plexi has slopes: exact spreads, no sampling. |
| **Priors from constraints.** Write what you know ("mean 3, always positive"); get the prior, not a guess. | Most users pick a normal by habit. | Honest priors for packages/bayes, with a reason you can print. |

## What Plexi could offer

| Kind | Proposal |
|---|---|
| Package | `chance.maxent(on, knowing)`: give the range and the known averages, get the distribution, its λ's and log Z. Solved by Newton on the compiler's slopes. |
| Word | `knowing mean x = 3, x >= 0` in a Bayes prior: the compiler builds the exponential prior and says "I picked exponential because you gave a mean and a lower bound". Matches "best choice is the easiest, show what it picked". |
| Check | **Assumption check**: compare a user's chosen prior with the max-entropy one for the same facts, and say how many bits of extra assumption it adds (a KL divergence in bits, see shannon.md). |
| Check | **Surprise check**: after a fit, if data are many standard errors from the max-entropy prediction, say "a constraint is missing" rather than "bad fit". |
| Link | The same exp(−λ f) form is the softmax, the Gibbs sampler and energy-based nets: one page that connects them (see "One theory" in CLASSICS). |
