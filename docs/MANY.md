# Many machines, the same bits

*A design, 1 January 2027. PLAN 49. No compiler changes yet. The prototype is `examples/many`, tested by `python/tests/test_many.py`.*

## In one line

Cut the work by the **data**, never by the **machines**. Then 1, 2, 3 or 100 machines add the same numbers in the same order, and get the same bits.

## What the prototype shows

`examples/many` learns a straight line through 512 points with 8 inputs. The points are cut into 8 chunks of 64.

- A worker is a real process. It reads the file `weights`, works out the slope of its own chunks, and writes one file per chunk (`slope_0` to `slope_7`).
- The workers run at the same time (`&` in `machines.sh`, `Popen` in the test).
- Then `step` reads the 8 files **in the order 0 to 7**, whoever wrote them, and takes one step.
- The file `weights` is the whole checkpoint.

20 rounds each. On an Apple M4 Max, all 8 tests take about 2 seconds.

| How it was trained | Same bits as one program alone? |
|---|---|
| 1 machine | yes |
| 2 machines | yes |
| 3 machines (3 does not divide 8) | yes |
| 8 machines | yes |
| 2 machines for 10 rounds, then the checkpoint moves to 1 | yes |
| 4 machines, then 8 | yes |
| the slow machine (host/vm.c), alone | yes |
| **wrong way**: each machine adds all its rows, then the machines are added | no: 1, 2 and 4 machines give 3 different answers |

The last row is the reason for this whole page. Same data, same model, same maths. Only the place where the sum is cut moved.

Try it:

    ./plexi run examples/many alone
    sh examples/many/machines.sh 2          # 2 machines
    sh examples/many/machines.sh 2 1        # 2, then move to 1
    ./plexi test many

## Why the order must be fixed

Floats round after every add. So `(a + b) + c` is not always `a + (b + c)`.

| Sum | In floats |
|---|---|
| (1e8 + 1) + (-1e8) | 0 |
| 1e8 + (1 + (-1e8)) | 0 |
| (1e8 + (-1e8)) + 1 | 1 |

A sum of slopes across machines is a long sum. Whoever decides its shape decides the last bits. In most systems that is:

- the number of machines,
- which algorithm the library picks today (ring or tree),
- who answers first (in a parameter server that does not wait).

None of these is in the program. So the answer changes when you add a machine, and nobody can say why.

In Plexi the shape of every sum is already in the source (paper, section 2.3). Many machines is one more rung of the same ladder: one core, all cores, the GPU, **many machines**.

### The rule, in three parts

1. **Chunks belong to the data.** The data is cut into C chunks (C fixed, say 64). C does not change when machines come or go.
2. **Inside a chunk**, rows are added first to last, as on one core.
3. **Between chunks**, a tree that is fixed once, from C alone. A machine may add a part of the tree early only if it has *all* of that part.

Who works out a chunk does not matter. That is the same rule as rows of an `each`: a row cannot see another row, so it does not matter which core takes it.

## Ring or tree

Both are ways to do an **all-reduce**: everyone has a slope, everyone needs the sum.

| | Ring | Tree | Fixed chunk tree (this page) |
|---|---|---|---|
| Bytes sent by each machine | 2 (N-1)/N × S | about 2 × S | 2 (N-1)/N × S |
| Waits in a row (latency) | 2 (N-1) | 2 log N | 2 (usually); 2 log N as a tree |
| Order of the adds | each piece of the slope starts at another machine | depends on N | depends on C only |
| Same bits when N changes | no | no | **yes** |
| Good for | big slopes, few machines | many machines, small slopes | both, if the pattern is "all to one owner" |

S = bytes of the slopes, N = machines.

How the fixed tree still sends as few bytes as a ring:

1. Each machine adds its own chunks in the tree's order, as far as whole parts of the tree go.
2. The slope is cut in N pieces by **weights** (not by data). Machine k owns piece k.
3. Everyone sends piece k of what they have to machine k. Machine k adds those in the tree's order. (This is a *reduce-scatter*.)
4. Everyone sends their finished piece to everyone. (An *all-gather*.)

That is 2 (N-1)/N × S per machine, the same as a ring. What is lost: the ring's trick of streaming around a circle, and arrival order. The owner waits for all its parts, but a sync ring waits for the slowest too.

When N is a power of two and divides C, each machine owns a whole subtree, and step 1 does most of the work. When it does not (3 machines of 8 chunks), the owner just gets more, smaller parts. The bits are the same either way.

### A way around order: sums that are exact

If the slopes are **whole numbers** (ints, or the `bits` and blocks of PLAN 31), adding is exact, and any order gives the same bits. Then a ring, a tree, or a network switch that adds (like NVIDIA SHARP) are all fine. Plexi already does this for `spill` and for dot products of blocks. For slopes this is research (docs: Bits research).

## Other ways to cut the work

| Way | What is cut | What moves over the network | Same bits? |
|---|---|---|---|
| **Data parallel** | the batch | slopes, once a step | yes, with the fixed chunk tree |
| **Sharded (ZeRO, FSDP)** | the weights, slopes and optimizer state too | weights before use, slopes after | yes: the optimizer works weight by weight, no sum |
| **Pipeline** (GPipe, 1F1B) | the layers, in stages | what one layer gives the next, and its blame back | yes, if micro-batches are added **by number**, not as they arrive. Not for async (PipeDream with old weights): that is other maths |
| **Tensor, by output** (column parallel) | the outputs of a layer | the inputs, and the outputs | yes: every dot product is on one machine, whole |
| **Tensor, by input** (row parallel) | the inside of a dot product | parts of every dot product | only if the inner side is cut in fixed chunks, like the data |
| **Parameter server, waits** | the batch | slopes to servers, weights back | yes, with the fixed chunk tree on the server |
| **Parameter server, does not wait** (async) | the batch | the same, whenever | no, never: who is first changes the weights |

For Plexi this is one rule: **cut along the rows of an `each`, never through a sum**, unless the sum is already in fixed chunks.

## Checkpoints that move between 1 and N machines

A checkpoint must hold everything that changes the next step, and nothing that depends on N.

| Keep | Why |
|---|---|
| weights, optimizer state (Adam's m and v) | the state |
| the step number | learning rate schedules |
| where in the data, as a number | which chunks come next |
| the seed | luck is `(seed, row, k)`, so there is no random state to keep (paper, 2.7) |
| **not**: who owned which chunk | it does not change the bits |

Because the tree depends on C only, a checkpoint from 8 machines goes on on 1, or on 3, and gets exactly the numbers it would have had. The prototype checks 2 to 1 and 4 to 8.

The file can be one file (`save everything`) or N pieces by weight (like FSDP's sharded state). Pieces are only a way to store; reading them back into any N is a copy, not a sum, so the bits do not change.

## Machines that fall over, and slow ones

In a run with the same bits, a lost machine costs time, never the answer.

| Trouble | What to do | Same bits? |
|---|---|---|
| A machine falls over | give its chunks to the others, do the step again | yes |
| A machine is slow | a **backup**: a second machine does the same chunks; take whichever is first | yes: both give the same bits |
| A machine is wrong (bad memory, a flipped bit) | do a chunk twice now and then, and compare | yes, and this **finds** the bad machine. Without same bits the two would always differ a little |
| Drop the slowest k and go on (as in "Revisiting distributed synchronous SGD") | | no: the sum is other data. Plexi would ask you to say so |
| Machines join and leave (elastic) | more or fewer workers for the same C chunks | yes |

The backup trick is from MapReduce. It is only safe to compare backups when they must agree to the last bit.

`packages/cluster` already simulates lost and late parcels, machines that fall over and a network cut in two, from a seed (examples/raft). The same code for many machines can be tried there first, with every failure played again from its seed.

## What it could look like in Plexi

A sketch, not built. Today the same program is written by hand in `examples/many`.

    use machines

    memory {
        pictures = room for 60000 picture, on machines      // rows are spread out; each machine keeps its own
        chunks   = room for 64 chunk                          // C = 64, fixed by the data
    }

    def learn() {
        each chunks as c at i on machines {                   // a row is a chunk; some machine runs it
            c.slope = d mistake(i) / d w                      // its own rows, first to last
        }
        w = w - rate * sum(chunks.slope)                      // in chunk order: the tree is fixed by 64, not by machines
    }

    def start() {
        machines.join("hosts.txt")                            // or one machine: then on machines is all cores
        load everything from "saved/round_50" otherwise { }   // from any number of machines
        count round from 1 to 100 { learn() }
    }

- `on machines` is to `each` what `on gpu` is: where it runs, not what it means. Take it away and the answer is the same.
- The rules that make cores safe make machines safe: a row changes only itself, sees the others as they were, and what leaves it arrives in row order.
- The compiler places rows where their data already is (PLAN 29), and moves as little as it can.
- `./plexi layout` would say: which machine has which chunks, how the sum is cut, and the bytes a step will send.
- **The best choice is the easiest.** The fixed tree is the default. A ring in arrival order is one word, and that word says what it costs: `sum(chunks.slope) in any order` means "I give up the same bits".

## When it pays: a cost model

One step on N machines takes about

    compute / N  +  2 (N-1)/N × S / B  +  2 × latency

- S = bytes of the slopes (4 × weights, for floats)
- B = bytes a second on the network
- compute = the time of one step on one machine

It pays when compute / N is much more than 2 S / B. Some numbers, for S = 40 MB (10 million float weights):

| Network | B | Time to add the slopes (2 S / B) |
|---|---|---|
| Wi-Fi | ~50 MB/s | ~1.6 s |
| 1 GbE | ~0.12 GB/s | ~0.7 s |
| 10 GbE | ~1.2 GB/s | ~65 ms |
| Thunderbolt 5 between Macs | ~5 GB/s in practice | ~16 ms |
| NVLink (inside one server) | ~400 GB/s | ~0.2 ms |

| Step on one machine | 4 Macs on 10 GbE | Speed-up |
|---|---|---|
| 50 ms | 12 + 49 = 61 ms | none (slower) |
| 200 ms | 50 + 49 = 99 ms | 2 × |
| 2 s | 500 + 49 = 549 ms | 3.6 × |

A rule of thumb for a dense net (6 flops for each weight and example, forward and back): compute is 6 × weights × examples / F, and sending is 8 × weights / B. So it pays when each machine has more than about **1.3 × F / B examples a step**, with F its flops a second. The number of weights drops out. An M4 Max GPU at ~10 TFLOP/s on 10 GbE: about 11,000 examples per machine per step.

Sending slopes while the way back is still busy with earlier layers (as DDP's buckets do) hides much of this. It does not change the order of the adds, so it keeps the same bits.

For the nets in this repository today (examples/five: 10,000 digits in 7 ms on one GPU), many machines do not pay. They pay for data that does not fit on one machine, and for big models.

## How others do it, honestly

| System | How slopes are added | Same bits when N changes? | What it does well |
|---|---|---|---|
| **PyTorch DDP** | buckets, all-reduce by NCCL (ring or tree, picked by NCCL) or Gloo | no. Often the same on the same machines and versions; `use_deterministic_algorithms` is for kernels on one GPU, not for the all-reduce | overlap with the way back; everywhere |
| **PyTorch FSDP** | reduce-scatter and all-gather, weights sharded | no, as DDP | big models that do not fit on one GPU |
| **Horovod** | ring all-reduce (from Baidu), tensors fused in buffers | no: depends on N and on fusion | simple, MPI style |
| **JAX pmap / pjit / shard_map** | XLA collectives (`psum`), sharding by annotation | no in general; XLA has flags for deterministic ops on one setup | the program says *what* is split, the compiler does the rest. Closest to this page |
| **DeepSpeed** | ZeRO 1 to 3, pipelines, offload | no | very big models, memory savings |
| **MPI** | `MPI_Allreduce`: the standard only *recommends* the same result for the same order | Intel MPI's CBWR gives the same bits for the **same** N | the base of HPC |
| **ReproBLAS** (Demmel and Nguyen) | binned sums: exact enough that order does not matter | **yes** | the honest earlier work: same bits whatever the order, for some cost |
| **Parameter servers** (Li et al. 2014) | servers add as slopes arrive | no, if async | very large sparse models |
| **Plexi (this page)** | fixed chunk tree, or exact whole-number sums | yes, by design, tested in a small prototype | the default, not a switch; checkpoints move between any N |

What is new, and what is not:

- Sums that do not depend on N are **not** new in HPC (ReproBLAS, exact accumulators).
- What would be new: a language where it is the **default** for training, on cores, GPU and machines alike, with the same words, and a checkpoint that moves between any N with the same bits. Plus using it to check backups and find a bad machine.

## What is not done

| Not yet | Note |
|---|---|
| A real network | the prototype talks through files on one Mac. `packages/net` sends parcels over UDP |
| A real model | a line with 8 inputs and slopes by hand. Next: examples/five or the assignment's conv net, with the compiler's slopes |
| The reduce-scatter owner pattern | the prototype has one who adds everything |
| `each ... on machines` in the compiler | only the sketch above |
| Machines that fall over, for real | simulated only, in packages/cluster |
| Cost measured | the cost model above is arithmetic, not measured |
| More than 9 machines in `examples/many` | a machine's number is one letter |

## Found on the way

- `python/vm.py` (the front end to host/vm.c) writes a file only for a room of bytes: `save w to ...` with floats gives no file there, and no `otherwise`. The test reads the weights from memory instead. Worth a look.
- A file saved from C begins with a few words (`made by plexi`, the kind, the count). Comparing files byte for byte between C and the slow machine needs that in mind.
- `when ... { } otherwise { }` is not allowed, and `return` must be the last line, so a choice that gives back a value is a variable first (`v = 1.0`, `when j < inputs { v = ... }`, `return v`).
