# Which way is best for what?

Made by `./plexi contest table`, on the computer that ran it. C++ is `std::sort` on one core, and only the sorting itself is timed.

| how many | kind | what counts | the best way found | time µs | work µs | memory MB | C++ µs |
|---|---|---|---|---|---|---|---|
| 1,000 | any | fastest | one_read.plexi | 3.2 | 3.4 | 0.03 | 15.4 |
| 1,000 | any | least memory | quick, insertion below 64, in the list itself, looks first, 1 core | 15.5 | 15.9 | 0.00 | 15.4 |
| 1,000 | any | least work | one_read.plexi | 3.2 | 3.4 | 0.03 | 15.4 |
| 1,000 | any | one core | one_read.plexi | 3.2 | 3.4 | 0.03 | 15.4 |
| 1,000 | nearly | fastest | runs, insertion below 64, 1 core | 2.3 | 2.6 | 0.01 | 5.4 |
| 1,000 | nearly | least memory | quick, insertion below 64, in the list itself, 1 core | 5.8 | 10.2 | 0.00 | 5.4 |
| 1,000 | nearly | least work | runs, insertion below 64, 1 core | 2.3 | 2.6 | 0.01 | 5.4 |
| 1,000 | nearly | one core | runs, insertion below 64, 1 core | 2.3 | 2.6 | 0.01 | 5.4 |
| 1,000 | back | fastest | quick, insertion below 64, in the list itself, looks first, 1 core | 1.8 | 1.9 | 0.00 | 1.6 |
| 1,000 | back | least memory | quick, insertion below 64, in the list itself, looks first, 1 core | 1.8 | 1.9 | 0.00 | 1.6 |
| 1,000 | back | least work | quick, insertion below 64, in the list itself, looks first, 1 core | 1.8 | 1.9 | 0.00 | 1.6 |
| 1,000 | back | one core | quick, insertion below 64, in the list itself, looks first, 1 core | 1.8 | 1.9 | 0.00 | 1.6 |
| 1,000 | few | fastest | looks_first.plexi | 2.5 | 2.7 | 0.03 | 5.0 |
| 1,000 | few | least memory | quick, insertion below 64, in the list itself, 1 core | 9.3 | 9.6 | 0.00 | 5.0 |
| 1,000 | few | least work | looks_first.plexi | 2.5 | 2.7 | 0.03 | 5.0 |
| 1,000 | few | one core | looks_first.plexi | 2.5 | 2.7 | 0.03 | 5.0 |
| 1,000 | small | fastest | looks_first.plexi | 2.7 | 2.9 | 0.03 | 14.8 |
| 1,000 | small | least memory | heap, in the list itself, looks first, 1 core | 14.7 | 15.6 | 0.00 | 14.8 |
| 1,000 | small | least work | looks_first.plexi | 2.7 | 2.9 | 0.03 | 14.8 |
| 1,000 | small | one core | looks_first.plexi | 2.7 | 2.9 | 0.03 | 14.8 |
| 30,000 | any | fastest | one_read.plexi | 73.1 | 76.5 | 0.38 | 352.6 |
| 30,000 | any | least memory | shell, in the list itself, looks first, 1 core | 1,593.1 | 1,601.2 | 0.12 | 352.6 |
| 30,000 | any | least work | looks_first.plexi | 73.2 | 76.3 | 0.38 | 352.6 |
| 30,000 | any | one core | one_read.plexi | 73.1 | 76.5 | 0.38 | 352.6 |
| 30,000 | nearly | fastest | counts_runs.plexi | 57.0 | 60.8 | 0.38 | 277.2 |
| 30,000 | nearly | least memory | shell, in the list itself, 1 core | 869.6 | 879.0 | 0.12 | 277.2 |
| 30,000 | nearly | least work | counts_runs.plexi | 57.0 | 60.8 | 0.38 | 277.2 |
| 30,000 | nearly | one core | counts_runs.plexi | 57.0 | 60.8 | 0.38 | 277.2 |
| 30,000 | back | fastest | counts_runs.plexi | 54.0 | 62.3 | 0.38 | 33.4 |
| 30,000 | back | least memory | quick, insertion below 64, in the list itself, 1 core | 84.2 | 85.2 | 0.12 | 33.4 |
| 30,000 | back | least work | counts_runs.plexi | 54.0 | 62.3 | 0.38 | 33.4 |
| 30,000 | back | one core | counts_runs.plexi | 54.0 | 62.3 | 0.38 | 33.4 |
| 30,000 | few | fastest | counts_runs.plexi | 46.2 | 47.9 | 0.38 | 91.2 |
| 30,000 | few | least memory | shell, in the list itself, 1 core | 483.5 | 493.1 | 0.12 | 91.2 |
| 30,000 | few | least work | counts_runs.plexi | 46.2 | 47.9 | 0.38 | 91.2 |
| 30,000 | few | one core | counts_runs.plexi | 46.2 | 47.9 | 0.38 | 91.2 |
| 30,000 | small | fastest | looks_first.plexi | 54.4 | 56.8 | 0.38 | 351.8 |
| 30,000 | small | least memory | shell, in the list itself, looks first, 1 core | 1,583.8 | 1,590.2 | 0.12 | 351.8 |
| 30,000 | small | least work | looks_first.plexi | 54.4 | 56.8 | 0.38 | 351.8 |
| 30,000 | small | one core | looks_first.plexi | 54.4 | 56.8 | 0.38 | 351.8 |
| 1,000,000 | any | fastest | digits of 8+11+13 bits, divided in ranges, 16 cores | 1,739.0 | 20,889.9 | 132.68 | 14,050.0 |
| 1,000,000 | any | least memory | quick, insertion below 64, in the list itself, 1 core | 38,118.9 | 38,498.6 | 4.00 | 14,050.0 |
| 1,000,000 | any | least work | one_read.plexi | 2,437.1 | 2,432.0 | 12.02 | 14,050.0 |
| 1,000,000 | any | one core | one_read.plexi | 2,437.1 | 2,432.0 | 12.02 | 14,050.0 |
| 1,000,000 | nearly | fastest | digits of 10+12+10 bits, divided in ranges, looks first, 16 cores | 1,120.9 | 13,039.8 | 132.40 | 10,744.0 |
| 1,000,000 | nearly | least memory | shell, in the list itself, looks first, 1 core | 50,837.7 | 50,963.9 | 4.00 | 10,744.0 |
| 1,000,000 | nearly | least work | counts_runs.plexi | 2,803.9 | 2,878.8 | 12.02 | 10,744.0 |
| 1,000,000 | nearly | one core | counts_runs.plexi | 2,803.9 | 2,878.8 | 12.02 | 10,744.0 |
| 1,000,000 | back | fastest | digits of 6+13+13 bits, divided in ranges, looks first, 16 cores | 1,213.6 | 13,906.3 | 133.06 | 1,109.7 |
| 1,000,000 | back | least memory | quick, insertion below 64, in the list itself, 1 core | 3,952.7 | 3,961.8 | 4.00 | 1,109.7 |
| 1,000,000 | back | least work | digits of 5+14+13 bits, looks first, 1 core | 3,385.7 | 3,408.5 | 12.10 | 1,109.7 |
| 1,000,000 | back | one core | digits of 5+14+13 bits, looks first, 1 core | 3,385.7 | 3,408.5 | 12.10 | 1,109.7 |
| 1,000,000 | few | fastest | quick, insertion below 48, divided in ranges, looks first, 16 cores | 1,442.4 | 16,466.0 | 132.01 | 3,035.5 |
| 1,000,000 | few | least memory | quick, insertion below 16, in the list itself, looks first, 1 core | 13,109.4 | 13,269.8 | 4.00 | 3,035.5 |
| 1,000,000 | few | least work | counts_runs.plexi | 1,648.2 | 1,647.8 | 12.02 | 3,035.5 |
| 1,000,000 | few | one core | counts_runs.plexi | 1,648.2 | 1,647.8 | 12.02 | 3,035.5 |
| 1,000,000 | small | fastest | digits of 14+8+10 bits, divided in ranges, 16 cores | 1,637.8 | 19,624.2 | 133.14 | 11,791.7 |
| 1,000,000 | small | least memory | quick, insertion below 64, in the list itself, looks first, 1 core | 37,318.0 | 37,468.2 | 4.00 | 11,791.7 |
| 1,000,000 | small | least work | looks_first.plexi | 1,833.7 | 1,830.6 | 12.02 | 11,791.7 |
| 1,000,000 | small | one core | looks_first.plexi | 1,833.7 | 1,830.6 | 12.02 | 11,791.7 |
