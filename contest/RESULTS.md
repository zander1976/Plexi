# Which way is best for what?

Made on 28 December 2026 by the first `python/contest.py`, that only looked at time. `./tiny contest table` makes a new one, with a winner for memory, work and one core too. Microseconds, on the computer that ran it. C++ is `std::sort` on one core, and only the sorting itself is timed.
The ways of tiny also copy the list in and out in that time.

| how many | kind | the best way found | tiny | C++ | GPU net | programs tried |
|---|---|---|---|---|---|---|
| 1,000 | any | one_read.tiny | 3.5 | 11.5 | too slow | 114 |
| 1,000 | nearly | runs, insertion below 64, 2 helpers with pieces | 3.0 | 5.2 | too slow | 75 |
| 1,000 | back | quick, insertion below 64, one core, looks first | 2.0 | 1.3 | too slow | 89 |
| 1,000 | few | digits of 5+10+7+10 bits, one core | 2.9 | 4.5 | too slow | 98 |
| 1,000 | small | one_read.tiny | 3.5 | 12.8 | too slow | 131 |
| 30,000 | any | one_read.tiny | 80.3 | 405.2 | 15,483 | 156 |
| 30,000 | nearly | digits of 10+10+12 bits, 4 helpers with ranges | 68.0 | 319.0 | 15,064 | 117 |
| 30,000 | back | quick, insertion below 64, 4 helpers with pieces | 61.7 | 38.9 | 14,375 | 108 |
| 30,000 | few | digits of 10+11+11 bits, one core, looks first | 70.8 | 103.6 | 16,171 | 117 |
| 30,000 | small | one_read.tiny | 78.1 | 405.2 | 15,615 | 140 |
| 1,000,000 | any | digits of 11+12+9 bits, 8 helpers with ranges | 1,908.9 | 16,106.4 | 32,387 | 170 |
| 1,000,000 | nearly | digits of 10+12+10 bits, 8 helpers with ranges, looks first | 1,240.5 | 12,611.6 | 35,275 | 168 |
| 1,000,000 | back | quick, insertion below 48, 8 helpers with ranges, looks first | 1,221.1 | 1,286.7 | 52,927 | 114 |
| 1,000,000 | few | quick, insertion below 24, 16 helpers with ranges, looks first | 1,747.6 | 3,823.3 | 51,945 | 101 |
| 1,000,000 | small | digits of 9+14+9 bits, 8 helpers with ranges, looks first | 1,808.7 | 34,488.3 | 32,096 | 203 |
