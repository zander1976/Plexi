"""python3 make.py     makes the four sounds next to it, from nothing but numbers. Change them, it is fun."""
import math
import random
import struct
import wave
from pathlib import Path

RATE = 22050


def save(name, seconds, sample):
    """sample(time, how far from 0 to 1) gives one number from -1 to 1."""
    count = int(RATE * seconds)
    numbers = [max(-1.0, min(1.0, sample(i / RATE, i / count))) for i in range(count)]
    with wave.open(str(Path(__file__).parent / f"{name}.wav"), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(b"".join(struct.pack("<h", int(n * 32000)) for n in numbers))


class Throat:
    """Air that comes in puffs, through a mouth that opens and closes: two resonators after a row of clicks."""

    def __init__(self, seed):
        self.luck, self.phase, self.states = random.Random(seed), 0.0, [[0.0, 0.0], [0.0, 0.0]]

    def __call__(self, pitch, mouths, rough):
        self.phase += pitch * (1 + rough * self.luck.uniform(-1, 1)) / RATE
        puff = 0.0
        if self.phase >= 1:
            self.phase -= 1
            puff = self.luck.uniform(0.6, 1)
        puff += self.luck.uniform(-1, 1) * 0.02
        out = 0.0
        for state, (tone, sharp) in zip(self.states, mouths):
            r = math.exp(-math.pi * sharp / RATE)
            now = puff + 2 * r * math.cos(2 * math.pi * tone / RATE) * state[0] - r * r * state[1]
            state[1], state[0] = state[0], now
            out += now * 0.25
        return out


def fade(far, start=0.05, end=0.3):
    return min(1, far / start, (1 - far) / end)


def main():
    throat = Throat(1)
    save("burp", 0.55, lambda t, far: throat(75 - 25 * far + 8 * math.sin(t * 40), [(330 + 260 * math.sin(far * 3.1), 90), (900 + 300 * far, 160)], 0.6)
         * fade(far) * 0.65)
    big = Throat(2)
    save("roar", 0.9, lambda t, far: math.tanh(3 * big(95 + 70 * math.sin(far * 3.1), [(520 + 200 * math.sin(far * 3.1), 120), (1250, 200)], 0.35))
         * fade(far, 0.1, 0.4) * 0.8)
    luck, low = random.Random(3), [0.0]

    def boom(t, far):
        low[0] += (luck.uniform(-1, 1) - low[0]) * (0.35 * math.exp(-t * 5) + 0.02)
        return math.tanh(4 * low[0] * math.exp(-t * 3.5) + math.sin(2 * math.pi * 60 * t * math.exp(-t)) * math.exp(-t * 6)) * fade(far, 0.002, 0.3)

    save("boom", 1.1, boom)
    save("shot", 0.12, lambda t, far: math.sin(2 * math.pi * (1500 - 9000 * t) * t) * (1 - far) ** 2 * 0.7)


main()
