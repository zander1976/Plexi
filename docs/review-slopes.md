# Review: wrong slopes (forward and the way back)

Each one was checked against the answer worked out by hand or by finite differences, in both compilers (Python, and the seed of selfhost run in the VM). Both give the same wrong number every time. The test programs are in `build/review/` (t2, t4, t6 and m1 to m4 `.plexi`/`.py`; rt2.py for the way back). Skipped here: the way back through a `count` over layers, which someone else is on.

## 1. `as_float` of a float or a double cuts the slope (forward and back)

```plexi
def f(float x) -> float { return as_float(x) * x }        // d f(3) / d x: says 3, should be 6
def g(float x) -> float { return as_float(as_double(x) * as_double(x)) }   // says 0, should be 6
```
The way back does the same: `mistake = as_float(xs.0) * xs.0` gives 3 where it should give 6. `as_float` is in the list of cuts, but it only jumps when its input is an int.
Where: python/compiler/slopes.py:31 (`CUTS`), :354; python/compiler/blames.py:405 (and `FLOATS`, :31); selfhost/slopes.plexi:213 (`is_cut`); selfhost/blames.plexi:1553, 1603.

## 2. A comparison given to a call hides everything else in that call (forward only)

```plexi
def g(float a, bool b) -> float { out = a
    when b { out = a * 2.0 }
    return out }
def f(float x) -> float { return g(x, x > 1.0) }          // d f(2) / d x: says 0, should be 2
```
`moves()` returns "does not move" as soon as it meets `<`, `>`, `and` and the like anywhere in the ( ), so the `x` in front of it is lost too. The way back gets this right.
Where: python/compiler/slopes.py:344-347; selfhost/slopes.plexi:205 and where it is used.

## 3. A slope by one of many, `d f(ys) / d zs.j`, is 0 through `in order` and through `sum` (forward)

```plexi
def f5(many float zs) -> float { t = 0.0
    in order zs as z { t = t + z * z }
    return t }                                                // d f5(ys) / d zs.1 with ys = 1, 2, 3: says 0, should be 4
def f6(many float zs) -> float { return sum(zs) }           // says 0, should be 1
```
The item `z` is not a line of the form `x = ...`, so it never moves; `sum` is in `CUTS`. No error is given.
Where: python/compiler/slopes.py:31, :300-318 (`lines`); selfhost/slopes.plexi:215 and the `lines` part.

## 4. `d mistake / d ns after think()` with an int memory is taken, and gives 0

```plexi
memory { ns = 3 int
    bs = 3 float
    mistake = float }
def think() { mistake = as_float(ns.0 * ns.1) }
def go() { bs = d mistake / d ns after think() }           // no error; bs is all 0
```
The forward slope refuses an int. Here the message even says "many floats", but the kind is never checked.
Where: python/compiler/blames.py:853-856; selfhost/blames.plexi:2984.

## 5. packages/maths: wrong slopes at some points (both compilers, floats and doubles)

| Call | At | Says | Should be | Line in packages/maths/maths.plexi |
|---|---|---|---|---|
| `d sin(x) / d x`, cos, tan | \|x\| > 8192 (float), > 1e6 (double) | 0 | cos x ... | 87 `far_quarters`, 570-580 `far_double`: worked out with ints |
| `d erf(x) / d x` | x = 0 | 1 | 1.1284 | 474 `when x == 0 { out = x }` |
| `d pow(x, y) / d x` | x = 1 | 0 | y | 399 `when x == 1 { out = 1.0 }` |
| `d pow(x, y) / d y` | y = 0 | 0 | log x | 398 `when y == 0 { out = 1.0 }` |
| `d pow(x, y) / d x` | x = 0, y = 1 | 0 | 1 | 406 |
| `d atan2(y, x) / d y` | y = 0, x = 2 | 1 | 0.5 (1/x) | 206 `out = y`; doubles 715 |
| `d atan2(y, x) / d y` | y = 0, x = -1 | 0 | -1 | 207-208 |
| `d atan2(y, x) / d x` | x = 0, y = 2 | 0 | -0.5 | 209-210 |
| `d asin(x) / d x` (float only; double says NaN) | x = ±1 | 1.5708 | no slope (infinite), and no error | 236 |

Everything else I tried was right in both compilers. Forward: `when`, `repeat until`, a function called twice or inside itself, `d2` and `d2 ... / d x d y`, vec3 with a field set inside `when`, a swap of inputs, division by memory, `as_int`, doubles with a twin, `root`, Leibniz with `/` around it, a name that ends in 2 (`x2`), and exp, log, log2, log10, sinh, cosh, tanh, atan, acos away from the points above. The way back: division by memory and chains of `/`, the biggest of three, abs by `when`, functions with two inputs and `when` inside, `in order` with `at`, an `each` that reads other rows and neighbours (conv), two `each` layers, 2D `each`, `when ... and ...`, and variables set inside `when`.
