# The filter, the smoother, and EM that learns the noise

    ./plexi run examples/smoother          1000 ticks, 100 rounds of EM, about 5 seconds
    ./plexi run examples/smoother small    300 ticks, 20 rounds (./plexi test smoother)

A thing drifts on a field and a camera looks 10 times a second, 1 m off in x and 0.5 m in y. The wind pushes its place and speed a little (Q).

| | place off, m (1000 ticks) |
|---|---|
| the camera alone | 0.75 |
| Kalman filter, true Q and R | 0.37 |
| RTS smoother, true Q and R | 0.22 |
| filter, Q and R learned by EM | 0.37 |
| smoother, Q and R learned by EM | 0.22 |

EM starts at Q = 1 and R = 10. The log-likelihood goes up every round (printed, round by round), from -4600 to near the true -2364.
After 100 rounds: Q of the speed 0.044 (true 0.04), R 0.85 and 0.24 (true 1 and 0.25). Q of the place is slow to learn (0.024 and 0.015,
true 0.01): EM is known to crawl there, as the wind in the place and the camera look alike.

The information filter (Y = P^-1) starts knowing nothing at all, and from tick 1 on it is within 0.000003 m of a Kalman filter that starts very unsure.
