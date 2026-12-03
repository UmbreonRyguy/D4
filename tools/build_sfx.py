import math
import struct
import wave
from pathlib import Path

RATE = 22050
SFX = Path(__file__).resolve().parent.parent / "sfx"


def sweep(
    start_hz: float, end_hz: float, seconds: float, shape: str = "sine"
) -> list[float]:
    """A tone gliding from start_hz to end_hz, fading out as it goes."""
    samples: list[float] = []
    phase = 0.0
    count = int(RATE * seconds)
    for i in range(count):
        progress = i / count
        phase += (start_hz + (end_hz - start_hz) * progress) / RATE
        if shape == "square":
            value = 1.0 if phase % 1.0 < 0.5 else -1.0
        else:
            value = math.sin(2.0 * math.pi * phase)
        fade_in = min(1.0, i / (RATE * 0.004))  # avoids a click on square waves
        samples.append(value * fade_in * (1.0 - progress) ** 2)
    return samples


def save(name: str, samples: list[float], volume: float = 0.5) -> None:
    """Write mono 16-bit PCM to sfx/<name>.wav."""
    SFX.mkdir(parents=True, exist_ok=True)
    data = b"".join(struct.pack("<h", int(sample * volume * 32767)) for sample in samples)
    with wave.open(str(SFX / f"{name}.wav"), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(data)
    print(f"wrote sfx/{name}.wav")


def main() -> None:

    save("start", sweep(523.25, 783.99, 0.16) + sweep(783.99, 1046.50, 0.22))

    save("eat", sweep(880, 1320, 0.08, "square") + sweep(1320, 1760, 0.07))

    save("death", sweep(392, 55, 0.7, "square"), volume=0.45)


if __name__ == "__main__":
    main()
