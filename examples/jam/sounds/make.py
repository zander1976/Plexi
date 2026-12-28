"""python3 make.py     makes the sounds next to it, from nothing but numbers"""
import math
import struct
import wave
from pathlib import Path

RATE = 22050


def save(name, seconds, sample):
    count = int(RATE * seconds)
    numbers = [max(-1.0, min(1.0, sample(i / RATE) * min(1, i / 200, (count - i) / 800))) for i in range(count)]
    with wave.open(str(Path(__file__).parent / f"{name}.wav"), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(b"".join(struct.pack("<h", int(n * 32000)) for n in numbers))


def horn(tone, t):
    """Two notes that nearly fit, with many overtones, like a real car"""
    return sum(math.sin(2 * math.pi * f * k * t) / k for f in (tone, tone * 1.26) for k in range(1, 8)) * 0.22


def tune(notes, each):
    return lambda t: horn(notes[min(int(t / each), len(notes) - 1)], t) * (0.15 if t % each > each * 0.85 else 1)


save("honk", 0.22, lambda t: horn(415, t))
save("nope", 0.25, lambda t: horn(140, t))
save("won", 0.9, tune([392, 494, 587, 784], 0.2))
save("lost", 0.9, tune([392, 330, 262, 196], 0.22))
