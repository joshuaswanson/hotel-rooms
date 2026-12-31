# /// script
# dependencies = ["numpy", "scipy"]
# ///
"""The organ in the Count's hall, pipe by pipe: the opening of Bach's Toccata in D minor, and a close to bring it home."""

import subprocess
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

RATE = 44100
OUT = Path(__file__).resolve().parent.parent / "public" / "castle"
NAMES = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "Bb": 10, "B": 11}
rng = np.random.default_rng(1931)
RANKS = ((0.5, 0.34, 1.0), (1, 1.0, 0.7), (2, 0.62, 0.55), (3, 0.24, 0.5), (4, 0.36, 0.45), (6, 0.12, 0.4), (8, 0.15, 0.35))


def pitch(name):
    return 440 * 2 ** ((NAMES[name[:-1]] - 9) / 12 + int(name[-1]) - 4)


def pipe(name, long, loud=1.0, pedal=False):
    """A key held down: every rank speaks a little late, chiffs, and wavers on its own."""
    f, n = pitch(name), int((long + 0.09) * RATE)
    t, out = np.arange(n) / RATE, np.zeros(n)
    for rank, level, bright in RANKS + (((0.25, 0.5, 1.0),) if pedal else ()):
        base = f * rank * 2 ** (rng.normal(0, 1.6) / 1200)
        if base > 7000:
            continue
        partials = [k for k in range(1, 9) if base * k < 11000]
        drift = 1 + 0.0006 * np.sin(2 * np.pi * rng.uniform(0.3, 0.9) * t + rng.uniform(0, 6))
        turn = 2 * np.pi * base * np.cumsum(drift) / RATE
        voice = sum(bright ** (k - 1) / k ** 0.6 * np.sin(k * turn + rng.uniform(0, 6)) for k in partials)
        late, rise = rng.uniform(0, 0.012), 0.018 + 0.05 * min(60 / base, 1)
        speak = np.clip((t - late) / rise, 0, 1) ** 1.4 * np.clip((long + 0.07 - t) / 0.07, 0, 1)
        out += level * voice * speak
        out += level * 0.10 * rng.normal(size=n) * np.exp(-t / 0.018) * speak
    return loud * out


def score():
    """(start, length, keys, pedal keys)"""
    at, events = 0.4, []
    def run(keys, each, last=None, octaves=(0,)):
        nonlocal at
        for k, key in enumerate(keys):
            long = last if last and k == len(keys) - 1 else each
            events.append((at, long * 0.97, [f"{key[:-1]}{int(key[-1]) + o}" for o in octaves], []))
            at += long
    def chord(keys, long, feet=(), gap=0.0):
        nonlocal at
        events.append((at, long, list(keys), list(feet)))
        at += long + gap
    run(["A5", "G5", "A5"], 0.085, 1.25, (0, -1)); at += 0.42
    run(["G5", "F5", "E5", "D5"], 0.115, None, (0, -1)); run(["C#5", "D5"], 0.40, 1.15, (0, -1)); at += 0.55
    run(["A4", "G4", "A4"], 0.085, 1.15, (0, -1)); at += 0.38
    run(["E4", "F4", "C#4", "D4"], 0.30, 1.05, (0, -1)); at += 0.55
    run(["A3", "G3", "A3"], 0.085, 1.25, (0, -1)); at += 0.38
    run(["G3", "F3", "E3", "D3"], 0.115, None, (0, -1)); run(["C#3", "D3"], 0.42, 1.2, (0, -1)); at += 0.5
    foot = at
    stack = ["C#3", "E3", "G3", "Bb3", "C#4", "E4"]
    for k, key in enumerate(stack):
        events.append((foot + 0.85 + 0.30 * k, 4.3 - 0.30 * k, [key], []))
    events.append((foot, 9.0, [], ["D2"]))
    at = foot + 5.2
    chord(["D3", "G3", "A3", "D4", "G4"], 0.75), chord(["D3", "F#3", "A3", "D4", "F#4"], 2.9); at += 0.5
    for start, feet in ((["C#5", "D5", "E5"], None), (["E5", "F5", "G5"], None), (["G5", "A5", "Bb5"], None)):
        for _ in range(3):
            run(start, 0.095, None, (0, -1))
    run(["A5", "G5", "F5", "E5", "D5", "C#5", "Bb4", "A4", "G4", "F4", "E4", "D4"], 0.095, None, (0, -1))
    run(["C#4", "E4", "G4", "Bb4", "C#5", "E5", "G5", "Bb5"], 0.105, 0.9, (0,)); at += 0.25
    for keys, feet, long in ((["D4", "F4", "A4", "D5"], ["D2"], 1.5), (["Bb3", "D4", "F4", "Bb4", "D5"], ["Bb1"], 1.5), (["Bb3", "D4", "G4", "Bb4", "D5"], ["G2"], 1.5), (["A3", "D4", "F4", "A4", "D5"], ["A1"], 1.3), (["A3", "C#4", "E4", "G4", "C#5"], ["A1"], 1.7), (["A3", "D4", "F4", "A4", "D5", "F5"], ["D2"], 4.2)):
        chord(keys, long * 0.985, feet)
    return events, at


events, ends = score()
dry = np.zeros(int((ends + 6.5) * RATE))
for start, long, keys, feet in events:
    for key, pedal in [(k, False) for k in keys] + [(k, True) for k in feet]:
        note = pipe(key, long, 0.9 if pedal else 0.62 / max(len(keys), 2) ** 0.35, pedal)
        k = int(start * RATE)
        dry[k : k + len(note)] += note
hall = np.zeros((2, int(5.5 * RATE)))
t = np.arange(hall.shape[1]) / RATE
for side in range(2):
    noise = rng.normal(size=len(t))
    low, high = sosfilt(butter(2, 900, "low", fs=RATE, output="sos"), noise), sosfilt(butter(2, [900, 5200], "band", fs=RATE, output="sos"), noise)
    hall[side] = (1.5 * low * np.exp(-t / 1.05) + high * np.exp(-t / 0.62)) * np.clip(t / 0.03, 0, 1)
    hall[side] /= np.sqrt((hall[side] ** 2).sum())
wet = np.stack([fftconvolve(dry, hall[side])[: len(dry)] for side in range(2)])
mix = 0.55 * dry + 0.60 * wet
mix = np.tanh(mix / np.abs(mix).max() * 1.25)
mix[:, -int(1.5 * RATE) :] *= np.linspace(1, 0, int(1.5 * RATE))
OUT.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-", "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "44100", "-b:a", "160k", str(OUT / "toccata.mp3")], input=(mix.T * 0.9).astype(np.float32).tobytes(), check=True)
print(f"{len(dry) / RATE:.1f} s")
