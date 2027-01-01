# Worth reading

Papers and projects whose ideas matter for Plexi, with a line on why. Read them for the idea, then ask how Plexi would say it more plainly, and what the language would have to know to do it by itself.

## Learning

| Paper or project | The idea | Why it matters here |
|---|---|---|
| Attention Is All You Need (2017) | The transformer: every word looks at the ones before it | 32k, the small GPT; Qwen in examples/talker |
| An Image is Worth 16x16 Words, ViT (2020) | A transformer on squares of a picture | 34h, the hybrid detector |
| DETR (2020) | A CNN under a transformer that gives the boxes straight away | 34h; RF-DETR in examples/detector comes from it |
| Swin (2021), ConvNeXt (2022), CoAtNet (2021) | Attention in windows; convolutions early and attention late | How to mix CNNs and transformers |
| DINOv2 (2023) | Learning to see without labels | The backbone of RF-DETR |
| FlashAttention (2022) | Attention in blocks that fit in fast memory | 32l; the compiler could choose the blocks |
| LoRA (2021) | Two thin tables learn, the big model stays | 31e, done |
| Chinchilla (2022) | How big a model should be for how much text | Sizing 32k |
| Mamba (2023) | A scan in place of the attention table | 32o, 34g; a running sum done in parallel |
| KAN (2024) | A learned curve on each edge | 32j, 34f |
| DeepSeek-R1 and GRPO (2025) | Reasoning taught by reward | 32q |
| JEPA (LeCun, 2022) | Learning what happens next, in a space of meaning | 32v |
| Muon (2024) and Shampoo (2018) | Steps shaped to a whole table | 32a, done |

## Learning by energy, without the way back

The full table is in docs/CLASSICS.md ("Learning and solving by energy"). To read first:

- Scellier and Bengio, "Equilibrium Propagation: Bridging the Gap between Energy-Based Models and Backpropagation", 2017
- LeCun and others, "A Tutorial on Energy-Based Learning", 2006
- Hinton, "The Forward-Forward Algorithm: Some Preliminary Investigations", 2022
- Whittington and Bogacz, "An Approximation of the Error Backpropagation Algorithm in a Predictive Coding Network with Local Hebbian Synaptic Plasticity", 2017
- Salimans and others, "Evolution Strategies as a Scalable Alternative to Reinforcement Learning", 2017
- Hopfield, "Neural networks and physical systems with emergent collective computational abilities", 1982

## Robots and control

| Paper or project | The idea | Why it matters here |
|---|---|---|
| Neural ODEs (2018) | A net as the right side of d x / dt | `each ... for step` already is one |
| Physics-informed neural networks (Raissi, 2019) | The equations in the loss | 32w; the compiler knows the equations |
| OptNet (2017), differentiable MPC (Amos, 2018) | Slopes through an optimizer | 34b; packages/qp |
| Control barrier functions (Ames and others) | Safety as a function that must not go below 0 | examples/mpc, and its proof |
| KalmanNet (2022) | A net inside a Kalman filter | 34a; packages/filters |
| DiffTaichi (2020), Brax, MuJoCo MJX | Learning through a simulator | w71, learning through the physics |
| DreamerV3 (2023) | Learning a world, then planning in it | 32v |
| Diffusion Policy (2023) | A robot's moves made the way pictures are made | 32h, 32w |

## Languages, kernels and parallel work

| Paper or project | The idea | Why it matters here |
|---|---|---|
| Halide (2013) | What to compute kept apart from how it runs | Plexi's `on gpu` says where, never what; Plexi's compiler picks the how from measured costs (29). Halide has autoschedulers too; what Plexi adds is a whole language with slopes, proofs and the same bits (35) |
| TVM, Triton (2019), JAX and XLA | Compilers for kernels and for ML | What Plexi does in one language |
| Taichi, Futhark | Languages for parallel simulation and arrays | Close cousins |
| Enzyme (2020) | Slopes of any program, at the compiler's level | The way back in Plexi |
| The roofline model | Is it the sums or the memory that is slow? | The costs behind 29 |
| Cilk, Legion | Splitting work and data over many cores and machines | 30f |

## Videos to watch

Videos by topic (control, MPC, WCET, floats, gates, energy, stats, quantum) are in docs/VIDEOS.md.

Search each title on YouTube. In order: 3Blue1Brown, then Karpathy's GPT, then Steve Brunton for control, then Russ Tedrake for robots.

| Topic | Video | Who |
|---|---|---|
| Start | Neural networks series, with "Attention in transformers, visually explained" | 3Blue1Brown |
| Start | Let's build GPT: from scratch, in code, spelled out; and Neural Networks: Zero to Hero | Andrej Karpathy |
| The transformer | Attention Is All You Need, paper explained | Yannic Kilcher |
| The transformer | CS25 Transformers United | Stanford |
| Vision | CS231n, CNNs for visual recognition | Stanford |
| Vision | ViT and DETR, papers explained | Yannic Kilcher |
| Efficiency | FlashAttention talks | Tri Dao |
| Efficiency | LoRA, paper explained or coded | Yannic Kilcher, Umar Jamil |
| New | Mamba: Linear-Time Sequence Modeling with Selective State Spaces | Yannic Kilcher |
| New | Understanding Mamba and State Space Models | Trelis Research |
| New | [GRPO Explained] DeepSeekMath; DeepSeek R1 Theory Tutorial | Yannic Kilcher; Deep Learning Explained |
| New | JEPA and world models | Yann LeCun |
| Robots | Underactuated Robotics (MIT 6.832) | Russ Tedrake |
| Robots | Diffusion Policy, LeRobot Research Presentation 2 | Cheng Chi |
| Robots | Deep Reinforcement Learning (CS285) | Sergey Levine |
| Control | Data-Driven Science and Engineering: Kalman, control, PINNs, neural ODEs | Steve Brunton |
| Control | Control barrier functions | Aaron Ames (search his name) |
| Control | Differentiable optimization | Brandon Amos (search his name) |
| Languages | Halide at CppCon 2020, and its PLDI 2013 talk | the Halide team |
| Parallel | Performance Engineering of Software Systems (MIT 6.172, OpenCourseWare) | Charles Leiserson and others |
| Parallel | The roofline model tutorial | Sam Williams, Berkeley Lab |
