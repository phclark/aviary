"""Instrument definitions and sample-position based voices. No GUI dependencies."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .project import RATE


@dataclass(frozen=True)
class Instrument:
    controls: tuple
    presets: dict
    voice: object
    editor: str = "keys"
    # Optional native layout callback receives (host, surface, track, bounds).
    draw: object = None


def env(pos, hold, attack, release):
    return np.minimum(1, (pos + 1) / max(1, attack)) * np.clip(
        (hold + release - pos) / max(1, release), 0, 1
    )


def synth(t, pos, pitch, hold, bank, params):
    p = params
    hz = 440 * 2 ** ((pitch - 69) / 12)
    phase = (pos / RATE) * (2 * np.pi * hz)
    phase += p.get("Motion", 0) * 0.005 * np.sin(pos * (2 * np.pi * 4 / RATE))
    bright = p.get("Brightness", 45) / 100
    out = np.sin(phase)
    shape = p.get("Shape", 40) / 100
    for harmonic in range(2, 9):
        if hz * harmonic >= RATE * 0.46:
            break
        out += (
            (bright ** (harmonic * 0.55) / harmonic)
            * (1 if harmonic % 2 else shape)
            * np.sin(phase * harmonic)
        )
    out *= env(
        pos, hold, RATE * (0.002 + 0.006 * p.get("Attack", 2)), release(t)
    ) * np.exp(-pos / RATE * p.get("Decay", 15) * 0.07)
    return out[:, None] * 0.27


@lru_cache(maxsize=1)
def percussion():
    x = np.arange(RATE) / RATE
    noise = np.random.default_rng(315).uniform(-1, 1, RATE)
    return np.array(
        [
            np.sin(2 * np.pi * (47 * x + 2.6 * (1 - np.exp(-x * 65)))) * np.exp(-x * 8),
            (0.8 * noise + 0.4 * np.sin(2 * np.pi * 188 * x)) * np.exp(-x * 17),
            np.diff(noise, prepend=0) * np.exp(-x * 60) * 0.43,
            np.diff(noise, prepend=0) * np.exp(-x * 11) * 0.38,
            noise * np.exp(-x * 23) * (0.7 + 0.3 * np.sin(2 * np.pi * 44 * x)),
            np.sin(2 * np.pi * (112 * x + 1 - np.exp(-x * 20))) * np.exp(-x * 9),
        ],
        dtype=np.float32,
    )


PADS = {
    36: "Kick",
    38: "Snare",
    42: "Closed hat",
    46: "Open hat",
    39: "Clap",
    45: "Tom",
}


def kit(t, pos, pitch, hold, bank, p):
    idx = list(PADS).index(pitch) if pitch in PADS else pitch % 6
    rate = 2 ** ((p.get("Tune", 50) - 50) / 100)
    where = np.minimum((pos * rate).astype(int), RATE - 1)
    return (
        0.57
        * percussion()[idx, where]
        * np.exp(-pos / RATE * max(0, 70 - p.get("Decay", 55)) * 0.45)
    )[:, None]


def sampler(t, pos, pitch, hold, bank, p):
    data = bank.get(t.sample)
    if data is None:
        return np.zeros((len(pos), 2), np.float32)
    a = min(len(data) - 1, int(len(data) * p.get("Start", 0) / 100))
    b = max(a + 1, int(len(data) * p.get("End", 100) / 100))
    idx = pos * 2 ** ((pitch - p.get("Root", 60)) / 12)
    if p.get("Loop", 0) > 49:
        idx = idx % (b - a)
    k = np.minimum(idx.astype(int) + a, b - 1)
    frac = (idx % 1)[:, None]
    v = (1 - frac) * data[k] + frac * data[np.minimum(k + 1, b - 1)]
    if shot(t):
        hold = pos[-1] + 1
    return v * (env(pos, hold, 64, release(t)) * (idx < b - a))[:, None]


def shot(t):
    return (
        t.kind == "Sampler" and t.sound == "One shot" and t.params.get("Loop", 0) < 50
    )


def shot_frames(t, pitch, bank):
    p = t.params
    length = len(bank[t.sample])
    a = min(length - 1, int(length * p.get("Start", 0) / 100))
    b = max(a + 1, int(length * p.get("End", 100) / 100))
    return int(np.ceil((b - a) * 2 ** ((p.get("Root", 60) - pitch) / 12)))


def release(t):
    if t.kind == "Kit":
        return RATE
    return round(RATE * (0.015 + 0.007 * t.params.get("Release", 18)))


INSTRUMENTS = {
    "Synth": Instrument(
        ("Brightness", "Motion", "Shape", "Attack", "Decay", "Release"),
        {
            "Soft keys": [42, 4, 30, 1, 10, 23],
            "Velvet sub": [26, 0, 72, 1, 2, 10],
            "Northern air": [57, 48, 32, 44, 1, 89],
            "Brass": [89, 8, 100, 8, 6, 32],
            "Pure": [0, 0, 0, 0, 0, 14],
        },
        synth,
    ),
    "Kit": Instrument(
        ("Tune", "Decay"),
        {"Studio kit": [50, 58], "Dry kit": [60, 20], "Low kit": [35, 75]},
        kit,
        "pads",
    ),
    "Sampler": Instrument(
        ("Start", "End", "Root", "Loop", "Release"),
        {
            "One shot": [0, 100, 60, 0, 24],
            "Gated": [0, 100, 60, 0, 24],
            "Sustain": [0, 100, 60, 100, 45],
        },
        sampler,
        "wave",
    ),
}


def preset(track, name):
    inst = INSTRUMENTS[track.kind]
    track.params = dict(zip(inst.controls, inst.presets[name], strict=True))
    track.sound = name


def voice(t, age, n, pitch, velocity, hold, bank, params=None):
    pos = np.arange(age, age + n, dtype=np.float64)
    return INSTRUMENTS[t.kind].voice(t, pos, pitch, hold, bank, params or t.params) * (
        velocity / 127
    )
