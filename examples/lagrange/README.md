# The best x, when x must keep a rule: Lagrange's way

    ./plexi run examples/lagrange

You write what to make best, f, and the rules, g = 0. Then, as Lagrange did in 1788, one more number for each rule, a lambda, and one function:

```
def box_l(many double z) -> double { return volume(z) - z.3 * card(z) }
def box_slope(many double z, int i) -> double { return d box_l(z) / d z.i }
```

The best place is where every slope of L is 0. `kkt.newton(box_slope, ...)` walks there: the bend it needs is the compiler's slope of that slope, `d slope(z, i) / d z.j`. Nobody writes a derivative.

| Case | What lambda means | What comes out |
|---|---|---|
| the biggest box from a card of 24 | how much more volume one more unit of card gives | the cube of side 2, lambda 0.5 = side / 4 |
| least variance for a return of 10% | the price of return: the slope of the frontier | the same as Python's own solve; lambda = d variance / d return |
| a hanging chain of 8, 16, 32 links | minus the pull in each link | off cosh by 0.0053, 0.0013, 0.0003: 4 times less for twice the links. The sideways pull is the same in every link, and it is the `a` of cosh |
| no selling short, by an augmented Lagrangian | 0 when a limit does not press; else what it costs | the same as Newton with that one held at 0, to 8 digits |

Others write this as `fmincon` (MATLAB) or `scipy.optimize.minimize(..., constraints=...)`. Karush (1939), Kuhn and Tucker (1951) put the limits in; Hestenes and Powell (1969) made the augmented Lagrangian.
