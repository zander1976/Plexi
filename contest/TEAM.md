# Who works well together?

28 December 2026, on an M4 Max with 16 cores. Three programs begin at the same moment: sort 1,000,000 numbers, find the way to the beer on a map of 512 by 512,
and 6,000 things that all pull each other. `./plexi contest team` makes this again.

| | all done after | cores wanted | work of all cores | memory |
|---|---|---|---|---|
| everyone takes what is fastest **alone** | 2.99 ms | 18 | 26.1 ms | 136 MB |
| the best **team** | 2.85 ms | 3 | 5.6 ms | 16 MB |

The team: sorting by digits on one core (`one_read.plexi`), a flood from the beer on one core, and the pulling on the GPU.

The fastest sort takes 1.8 ms when it is alone, with 16 cores and 132 MB. Next to the others it takes 2.9. The one with a single core takes 2.5 alone, and 2.7 next to the others.

- We looked three times: for time, for work (`battery`), and with at most 6 cores and 24 MB. It was the same team every time, only with the pulling packed the other way.
- The first time was in a quiet moment. The other two were not, because this Mac was busy with other projects. In the last one the first row became 6.5 ms and the second 3.0 ms. That is one
  measurement, but it is what you would expect: who needs 18 cores suffers when somebody else needs some too.
- The difference in time in the table, 5 percent, is small and could be noise. The difference in cores, work and memory is not.
- Finding the way is what everybody waits for here. A faster sort would not help this team at all. (The next day it was not any more, see below.)

## 29 December: a better way to the beer, and the team is not faster

The slow machine (`python/vm.py`) showed that the flood waits for wrong guesses of the processor, not for memory. `ways/way/no_guess.plexi` leaves nothing to guess. It won against everything the genes have, also on
many cores and the GPU: 1.14 ms instead of 2.63, on one core. Only for least memory something else won.

In the team it is done after 1.2 ms. But the last one is done after 2.90 ms, so the team is as slow as before. Now everybody waits for the pulling on the GPU: it takes 1.2 ms alone, and 2.9 next to the
others. We do not know why yet, and the slow machine cannot tell, because it does not know how long a GPU takes. This was measured once, on a Mac that was busy with other projects too. That may
also be why the best team wanted 10 cores this time, and not 3.
