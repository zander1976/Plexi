# What was tried for sort, by improve.py

- **looks_first**: kept. any 2,608, nearly 3,953, back 5,909, few 2,135, small 1,965 microseconds. That is 1.19 times as fast as one_read. The idea: a turn in which everybody has the same digit only copies, so skip it
- **counts_runs**: kept. any 2,823, nearly 3,174, back 4,815, few 1,763, small 2,226 microseconds. That is 1.08 times as fast as looks_first. The idea: count runs of the same digit in a register, so nobody waits for the last write
