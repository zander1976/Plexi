# Review of REFERENCE.md

The samples were put in small programs in `build/refcheck/` and run with `./plexi run`. Some also went through our own compiler (`sh selfhost/build.sh`). Both gave the same numbers.

## What was tested, and held

| line | claim | Python | selfhost |
|---|---|---|---|
| 440-445 | `d cost(3) / d damper` is 5.889, `d2 ... / d damper2`, `d2 rosen / d x d y`, `d place(3) / dt`, `dt2` | yes | yes |
| 462 | `a * d f(x) / d x * b` is a times the slope times b | yes | yes |
| 463 | `d (x * x) / d x` is refused | yes (poor message: "expected the line to end") | yes (poor message: "no function with this name") |
| 465 | `cost'(3)` and `cost'damper(...)` are refused, and the message gives the new way | yes | yes |
| 352-366 | `each ... for 0.01 s`, `d place / dt`, `speed'`, `spot' = place'`; `d2 place / dt2` refused | yes | yes |
| 389-396 | 100k, 4.7u, 30 cm + 2 m, 100 km/h, 5 ms; `10m` refused | yes | yes (10m) |
| 417, 420 | `100ms`, `5m/s` refused; `place + 4.7u` refused with that message | yes | not run |
| 413 | `+` needs the same unit (m + m/s refused) | yes | not run |
| 470 | `d rates(y, t, i) / d y.j` | yes | yes |
| 486-493 | area: 9, 44.145, t*t from 0 to 3 is 9, pi / 4 | yes | yes |
| 795 | `d mistake / d w.is after think()` | yes | not run |
| LESSONS | a constant cannot be text or a bool | yes | not run |
| 2136 | `d + x` with a float, and `sum` of doubles, are errors | yes | not run |
| 2033 | a field and a variable with the same name is an error (in an `each`) | yes | not run |

## What was fixed

| line | was | now |
|---|---|---|
| 541 | `track.follow'w(w, ..., rest(i, weights))` | `d track.follow(w, ...) / d w.(rest(i, weights))`, as examples/mend does |
| 546 | `follow'w(w, ..., j)` | `d track.follow(w, ...) / d w.j` |
| 641 | `stopping'x(x, i, j)` | `d stopping(x, i) / d x.j` |
| 710 | `log_height'x(x, j)` | `d log_height(x) / d x.j` |
| 772 | `model.rate'at(top, 0.0, i, j)` | `d model.rate(top, 0.0, i) / d at.j` (tested with a file of its own: right numbers) |
| 1091 | `edge.matters = mistake'edge.is after think()` | `d mistake / d edge.is after think()` |
| 1600 | slopes like `energy'q` | `d energy(q, p) / d q` |
| 868 | "Not yet: data that is bigger than memory, and idx files ...", which the next two lines say again, and the first part wrongly | the "Not yet" cut; line 870 says how big data comes in parts, and 871 keeps the idx part |
| 2137 | "Not yet: tables of doubles" | they work (`t = 3 by 3 double`, `t.1.2`, both compilers); doubles on a GPU are still not there |

## What I could not decide

- **360 and 465: the old `'` is not always refused.** `model.rate'at(top, 0.0, i, j)`, a slope by name of a function in *another file*, is still taken by both compilers and gives the right number (build/refcheck/q1). examples/control/main.plexi line 92 still uses it. The reference says "A `'` means nothing else", and that is what the language wants. So this is a compiler gap, not a mistake in the text.
- **710: the form in packages/bayes.** The package writes `d log_height(tried, j) / d x`, one number more than the function takes. It works, and gives the same as `d log_height(x) / d x.j` (build/refcheck/m2), but the reference does not describe it. Is it meant to stay?
- **799-801 against 474-475.** The way back says "the float one has the slope" where a function has a float and a double version. The forward slope says both have one now. Not tested; maybe still true only for the way back.
- **463:** the claim is right, but both messages do not say "make it a function". Maybe the compilers should.
- Comments that still use ticks, outside the reference: packages/kan/kan.plexi line 15, packages/energy/energy.plexi line 7, examples/kan/kan.md line 14. Not changed: not my file.
