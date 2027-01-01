# Control in plain words

What `packages/state` and `examples/control` are about, for someone who had it in class long ago, or never.

## State space

A pole on a cart. To know everything about it *now*, five numbers are enough: where the cart is, how fast it goes, how far the pole leans, how fast that
changes, and what the motor gives. Those five are the **state**, x. Nothing from the past is needed beyond them: they are the memory of the system.

What you do is u (the push), what you see is y (the sensors). Near one point (the pole straight up) everything is a straight line, and then

    x' = A x + B u          how the state changes: by itself (A), and by what you do (B)
    y  = C x + D u          what the sensors see of it

A transfer function (packages/system) says the same from the outside: push in, answer out. State space also says what goes on inside, and it works just
as well with four pushes and four sensors. `state.from_transfer` and `state.to_transfer` go from one to the other.

Where do A and B come from? From the equations of the book, made straight at the top. In `examples/control` nobody does that by hand: the compiler
takes the slopes of the physics (`model.rate'at`), which is what "linearising" means.

## Poles

The poles are the eigenvalues of A. Each one is a way the state can move by itself, like e^(p t). Below 0 it dies away, above 0 it grows, and with a side
it swings. The cart-pole has one at +3.74: leave it alone and the lean grows 3.74 times faster each second than it already is. It falls.

In a discrete model (looked at every T seconds, `state.to_discrete`) a pole is e^(p T): inside the circle of 1 it dies away.

## Controllable and observable

**Controllable**: can pushes bring the state anywhere you like? Only if `[B, A B, A^2 B, ...]` (ctrb) has n columns that point different ways (rank n).
The cart-pole is: one push, through the cart, reaches the lean too. Two carts with a push on only one of them are not.

**Observable**: can the sensors tell every state apart, if you watch long enough? Only if `[C; C A; C A^2; ...]` (obsv) has rank n. A sensor on the place and one on
the lean are enough for all five: the speeds follow from how those change.

If it is both, you can put the poles of the loop anywhere (`state.place`), and the poles of an observer too.

## LQR: why not just pick poles?

Fast poles need big pushes, and the motor stops at 25 N. LQR asks a better question: *what is the push that keeps the sum of x'Q x + u'R u over all time
the least?* Q says how bad each error is (a metre off, a radian of lean), R how dear a push is. The answer is always u = -K x, and K comes from one
equation, the Riccati equation, in P. You tune with words that mean something (lean matters 10 times more than place) instead of with poles.

P is more than a step on the way: x'P x is the cost still to come from here, and along the loop it only goes down, by x'(Q + K'R K) x. An energy that only
goes down is Lyapunov's proof that the loop is stable. LQR gives that proof with the answer.

## Kalman: seeing through noise

The sensors are off by a centimetre, nobody measures the speeds, and the model is not quite right. The Kalman filter keeps a guess x̂, and every tick:

    predict   x̂⁻ = A x̂ + B u              where the model says it will be
    correct   x̂ = x̂⁻ + M (y - C x̂⁻)      and then a bit toward what the sensors say

M says how much to believe the sensors against the model. qn is how wrong the model may be, rn how noisy the sensors are: much noise on the sensors, small M.
M comes from a Riccati equation too, the same one as LQR for the mirror (A', C'). That is not a coincidence: estimating and controlling are the same problem
turned around (duality), and `packages/state` solves both with the same lines.

## LQG

LQR on the guess of the Kalman filter: u = -K x̂. The two can be designed apart (separation): the loop has the poles of LQR and the poles of the filter, 2n
of them. `state.poles_with_both()` shows them. In `examples/control` the pole on the real cart, with sin, cos, a motor that is late and stops at 25 N, and noisy
sensors, stays up, and after a shove it leans less than the controller of `examples/pole` that is told the true state.

## The same idea three times

Least squares (the best line through points), the Kalman filter (the best guess of the state) and LQR (the best push) all make a sum of squares as small
as it can be. With noise that is Gaussian, the smallest sum of squares is also the most likely answer (Gauss, 1809). That is why the same P, the same
Riccati equation and the same matrices come back in `packages/fit`, `packages/state` and learning a network.
