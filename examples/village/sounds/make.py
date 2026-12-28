"""python3 make.py     makes the axe. The others come from examples/keg/sounds."""
import math
import random
import struct
import wave
from pathlib import Path

RATE = 22050
luck = random.Random(3)
count = int(RATE * 0.16)
soft, numbers = 0.0, []
for i in range(count):
    t = i / RATE
    soft += (luck.uniform(-1, 1) - soft) * 0.35             # wood is not a sharp sound
    numbers.append((soft * 1.2 * math.exp(-t * 60) + math.sin(2 * math.pi * 190 * t) * 0.6 * math.exp(-t * 35)) * min(1, i / 20))
with wave.open(str(Path(__file__).parent / "chop.wav"), "wb") as file:
    file.setnchannels(1)
    file.setsampwidth(2)
    file.setframerate(RATE)
    file.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, n)) * 32000)) for n in numbers))
