"""python3 make.py     makes the coin and the horn. The others come from examples/orcs/sounds and examples/jam/sounds."""
import math
import struct
import wave
from pathlib import Path

RATE = 22050


def save(name, seconds, sample):
    count = int(RATE * seconds)
    numbers = [max(-1.0, min(1.0, sample(i / RATE) * min(1, i / 100, (count - i) / 800))) for i in range(count)]
    with wave.open(str(Path(__file__).parent / f"{name}.wav"), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(b"".join(struct.pack("<h", int(n * 32000)) for n in numbers))


def coin(t):
    return math.sin(2 * math.pi * (1175 if t < 0.06 else 1568) * t) * math.exp(-t * 12) * 0.7


def horn(t):
    """An old war horn: it starts low, finds its note, and shakes a little"""
    tone = 110 * (1 - 0.25 * math.exp(-t * 7)) * (1 + 0.006 * math.sin(t * 34))
    return sum(math.sin(2 * math.pi * tone * k * t) / k ** 1.3 for k in range(1, 12)) * 0.4 * min(1, t * 6)


save("coin", 0.3, coin)
save("horn", 1.3, horn)
