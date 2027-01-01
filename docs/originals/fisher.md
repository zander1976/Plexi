# Fisher 1922: "On the mathematical foundations of theoretical statistics"

Phil. Trans. Royal Society A 222, 309–368. Free scan at royalsocietypublishing.org.

How this was read: from the original, section titles as printed. Section numbers are from memory of the scan: check them before quoting.

## The gist

| # | Plain words | Where |
|---|---|---|
| 1 | Statistics is **reducing data**: many numbers in, a few numbers out, nothing important lost. | §2 "The purpose of statistical methods" |
| 2 | There are 3 problems: **specification** (pick the model), **estimation** (find its numbers), **distribution** (how much the answer wobbles). | §3 "The problems of statistics" |
| 3 | A good estimate is **consistent**, **efficient** and, best of all, **sufficient**. | §4 "Criteria of estimation" |
| 4 | **Likelihood** is not probability. It ranks values of a parameter; it does not add up to 1. | §6 "Formal solution of problems of estimation" |
| 5 | Pearson's method of moments can throw away most of the information. Maximum likelihood does not. | §8–§10, the efficiency of moments on Pearson curves |

## 3 ideas rarely used today

| Idea | Why it is forgotten | Why it matters |
|---|---|---|
| **Sufficiency as storage.** Keep only the sufficient statistics (count, sum, sum of squares) and throw the rows away. | Disks are cheap, so people keep everything. | Streaming, sensors, the car, the GPU: a running sum is exact and tiny. |
| **Efficiency as a percent.** Say "this estimate keeps 22% of the information" instead of just "it is biased". | Textbooks teach bias and variance, not information kept. | A clear, single number to compare two methods. |
| **Specification as its own step.** Name the model first, then estimate. | Software mixes them in one call. | A wrong model is the biggest error, and it is never reported. |

## What Plexi could offer

| Kind | Proposal |
|---|---|
| Word | `model x ~ normal(mu, sigma)` as a separate line from `estimate mu, sigma from x`: specification is visible. |
| Check | **Sufficiency check**: the compiler sees that a summary (sum, sum of squares) is sufficient for the model, and says "you can stream this; rows are not needed". It can prove it for the exponential family by the form of the likelihood (the factorization theorem, Fisher–Neyman). |
| Check | **Efficiency report**: next to any estimate, print "information kept: 100% / 64%" against the maximum likelihood one (Fisher information ratio). |
| Package | `stats.likelihood(model, data)` returns a curve over the parameter, not only a best value; `chart` draws it. |
| Package | `stats.information(model, at)`: Fisher information, from the compiler's own slopes (`d log p / d mu`). The error bar comes free. |
