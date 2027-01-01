# Student (Gosset) 1908: "The probable error of a mean"

Biometrika 6(1), 1–25. Free text on Wikisource and many course sites.

How this was read: from the original. Section numbers as in the paper, from memory: check before quoting.

## The gist

| # | Plain words | Where |
|---|---|---|
| 1 | With few samples, you do not know the spread. Using the sample spread as if it were true makes you **too sure**. | Introduction |
| 2 | He works out the curve of s² and shows the mean and s are **not correlated** (for normal data). | §I–§III |
| 3 | He derives the curve of z = (mean − μ)/s. Today we write t = z·√(n−1). It has **fatter tails** than the normal. | §IV |
| 4 | He **checks the maths by simulation**: 3,000 heights and finger lengths of criminals on cards, shuffled into 750 samples of 4. | §V, the sampling test |
| 5 | He gives tables and uses them on real small samples: sleep gained on two drugs (Cushny and Peebles), and barley. | last sections, the illustrations |

## 3 ideas rarely used today

| Idea | Why it is forgotten | Why it matters |
|---|---|---|
| **Check the theory by simulation, every time.** He did it by hand with cards. | People trust the formula. | A computer can rerun any test on fake data in a second and show if it keeps its promise. |
| **Pair the rows.** The sleep data use the difference per patient, not two groups. | Users often pick the two-group test by default. | Pairing removes the person-to-person spread; far more power. |
| **Small samples as the normal case.** He worked in a brewery with 4 or 10 numbers, not millions. | Big data makes n feel large. | Engineers and lab tests often have n < 20. |

## What Plexi could offer

| Kind | Proposal |
|---|---|
| Check | **Small-n check**: if a normal (z) interval is used on n < 30 with the spread estimated, warn and switch to t, and say why in one line. |
| Check | **Pairing check**: if two columns have the same rows (same patient, same car), suggest the paired test and show the gain. |
| Word | `test ... checked by 10000 fakes`: rerun the test on simulated data from the fitted model and print the real error rate next to the promised one. Gosset's cards, in one word. Cheap on all cores / Metal. |
| Package | `stats.t(x)` and `stats.t(x, y, paired)`, with the old "probable error" (0.6745 σ) as an optional output, for reading old papers. |
| Teach | The card experiment as a demo: draw 750 samples of 4 live, watch the z histogram grow fat tails next to the normal. |
