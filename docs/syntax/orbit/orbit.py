import numpy as np
dt, n = 0.2, 60000
def pull(q): return -q / np.linalg.norm(q) ** 3
def energy(q, p): return p @ p / 2 - 1 / np.linalg.norm(q)
q, p = np.array([1.0, 0.0]), np.array([0.0, 1.2])
first = energy(q, p)
for k in range(n):
    p = p + pull(q) * dt / 2
    q = q + p * dt
    p = p + pull(q) * dt / 2
    if (k + 1) % 15000 == 0: print(f"after {(k + 1) // 75} turns: {energy(q, p) - first:.7f}")
