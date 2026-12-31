"""Original factory songs. Each call builds fresh tracks, clips and embedded audio."""

import numpy as np

from .instruments import preset
from .project import RATE, Clip, Effect, Note, Song, Track

# Startup and Library can show this metadata without rendering any sound.
EXAMPLES = (
    ("Night Relay", "Techno", 132, 48),
    ("Apricot Sky", "Synth-pop", 105, 32),
    ("Low Tide", "Downtempo", 84, 24),
)


def _sample(name):
    """Short stereo sampler sources, all voiced at middle C."""
    x = (np.arange(2 * RATE) / RATE)[:, None]
    p = 2 * np.pi * 261.625565 * x * np.array([0.999, 1.001])
    if name == "Alloy":
        strike = np.sin(p + 3.6 * np.exp(-15 * x) * np.sin(p * 2.73))
        tone = strike + 0.35 * np.sin(p * 4.03) * np.exp(-7 * x)
        wave = tone * np.exp(-5.8 * x)
    elif name == "Nylon":
        wave = sum(np.sin(p * i) * np.exp(-(3 + i) * x) / i for i in (1, 2, 3, 5, 6))
        wave += 0.3 * np.sin(8.02 * p) * np.exp(-70 * x)
    else:
        # A mellow vibrating tine with a much shorter, brighter hammer attack.
        phase = p + 0.045 * np.sin(2 * np.pi * x * 4.7)
        wave = np.sin(phase + 1.7 * np.exp(-9 * x) * np.sin(phase * 3.01)) * np.exp(
            -1.9 * x
        )
        wave += 0.24 * np.sin(phase * 2) * np.exp(-3.7 * x)
    return (wave * 0.35 * np.minimum(1, (2 - x) * 12)).astype("float32")


def _air(frames, rising):
    """A short stereo noise recording for editable rises or soft surf."""
    rng = np.random.default_rng(723)
    noise = rng.standard_normal((frames, 2))
    x = (np.arange(frames) / frames)[:, None]

    def smooth(width):
        s = np.cumsum(np.pad(noise, ((width, 0), (0, 0))), axis=0)
        return (s[width:] - s[:-width]) / np.sqrt(width)

    if rising:
        signal = (smooth(20) * (1 - x) + noise * x) * x**2.8
        signal *= np.minimum(1, (1 - x) * 100)
    else:
        signal = (smooth(65) + smooth(8) * 0.45) * np.sin(np.pi * x) ** 2
    return (signal * 0.15).astype("float32")


def _track(song, name, kind, sound, gain, pan=0, room=0, fx=(), **params):
    t = Track(name, kind, gain=gain, pan=pan, send=room, sound=sound)
    if kind != "Audio":
        preset(t, sound)
    t.params.update(params)
    t.effects = [Effect(*slot) for slot in fx]
    song.tracks.append(t)
    return t


def _bar(track, bar, notes):
    """Write sixteenth-grid events into editable two-bar phrases, leaving rests empty."""
    notes = sorted(notes)
    if not notes:
        return
    if bar % 2 and track.clips and track.clips[-1].end == bar * 4:
        clip = track.clips[-1]
        clip.length += 4
    else:
        clip = Clip(bar * 4, 4)
        track.clips.append(clip)
    for step, pitch, velocity, duration in notes:
        clip.notes.append(
            Note(bar * 4 - clip.start + step / 4, pitch, duration / 4, velocity)
        )


def _hits(pitch, steps, velocity):
    return [(step, pitch, velocity, 0.45) for step in steps]


def _chord(pitches, at, velocity, duration, spread=0):
    return [
        (at + i * spread, p, velocity - 3 * i, duration - i * spread)
        for i, p in enumerate(pitches)
    ]


def _relay(s, bank):
    s.key, s.minor, s.master, s.finish = 6, True, 2, 56
    s.sections = [
        [0, "Ignition"],
        [32, "Drive"],
        [64, "Signal"],
        [96, "Break"],
        [128, "Return"],
        [176, "Out"],
    ]
    s.loop_in, s.loop_out = 128, 160
    kick = _track(
        s, "Kick", "Kit", "Studio kit", -3, fx=[("Drive", 16, 25)], Tune=48, Decay=68
    )
    top = _track(
        s,
        "Hats + clap",
        "Kit",
        "Dry kit",
        -5,
        9,
        12,
        [("High pass", 42, 100)],
        Tune=53,
        Decay=57,
    )
    bass = _track(
        s,
        "Rolling sub",
        "Synth",
        "Velvet sub",
        -4.5,
        fx=[("Drive", 25, 43), ("Tone", 40, 95)],
        Attack=0,
        Release=5,
        Brightness=61,
    )
    line = _track(
        s,
        "Acid pulse",
        "Synth",
        "Brass",
        -8,
        -17,
        14,
        [("Drive", 28, 38)],
        Attack=0,
        Decay=70,
        Release=6,
    )
    stab = _track(
        s,
        "Dub chords",
        "Synth",
        "Soft keys",
        -7.5,
        16,
        28,
        [("High pass", 39, 100), ("Reverb", 52, 17)],
        Brightness=84,
        Attack=1,
        Decay=68,
        Release=11,
    )
    bell = _track(s, "Alloy", "Sampler", "One shot", -8, 8, 31)
    bell.sample = "alloy"
    bank[bell.sample] = _sample("Alloy")
    halo = _track(
        s,
        "Night pad",
        "Synth",
        "Northern air",
        -11,
        -4,
        32,
        [("Chorus", 20, 34), ("Reverb", 75, 23)],
        Attack=28,
        Release=58,
    )
    air = _track(s, "Updraft", "Audio", "Sweep", -13, room=26)
    bank["rise"] = _air(round(8 * s.spb), True)
    for bar in (6, 14, 22, 30, 38):
        air.clips.append(Clip(bar * 4, 8, audio="rise", gain=0 if bar == 30 else -6))
    bass.detector = halo.detector = kick.id
    line.automation["Brightness"] = [
        [0, 32],
        [32, 65],
        [60, 91],
        [64, 48],
        [95, 94],
        [96, 24],
        [126, 100],
        [128, 69],
        [158, 98],
        [176, 60],
        [191, 18],
    ]
    bell.automation["Pan"] = [
        [0, -24],
        [32, 28],
        [64, -32],
        [96, 30],
        [128, -26],
        [160, 26],
        [192, 0],
    ]
    # F# minor pedal. Later phrases answer the bass on B and E.
    chords = ((57, 61, 64, 68), (57, 61, 64, 66), (54, 57, 61, 62), (56, 59, 62, 66))
    for b in range(48):
        phrase = b % 8
        harmony = (0, 0, 1, 1, 2, 2, 3, 3)[phrase]
        root = (30, 30, 35, 28)[harmony] if b >= 16 else 30
        gap = 24 <= b < 32
        if not gap:
            steps = [0, 4, 8, 12]
            if b in (7, 15, 23, 39, 46):
                steps = [0, 4, 8, 11, 14] if b != 23 else [0, 4]
            if b == 47:
                steps = [0]
            _bar(
                kick,
                b,
                [
                    (i, 36, 119 if i == 0 else 108 if i % 4 == 0 else 86, 0.8)
                    for i in steps
                ],
            )
        hits = []
        if b < 47 and (not gap or b >= 28):
            for i in (2, 6, 10, 14):
                hits.append(
                    (
                        i,
                        46 if b >= 4 and i in (6, 14) else 42,
                        84 if i % 8 == 2 else 71,
                        1,
                    )
                )
            if b >= 4:
                hits += _hits(39, [4.06, 12.06], 104)
            if 8 <= b < 44:
                hits += [
                    (i + 0.12, 42, v, 0.4)
                    for i, v in ((1, 39), (7, 51), (9, 37), (11, 46), (15, 56))
                ]
            if phrase == 7:
                hits += _hits(45, [10, 13, 15], 81)
        if 30 <= b <= 31:
            hits = [
                (i, 38, 48 + (b - 30) * 27 + i * 3, 0.5)
                for i in range(0, 14, 2 if b == 30 else 1)
            ]
        _bar(top, b, hits)
        if not gap and b < 47:
            pattern = [
                (1, root, 82, 0.76),
                (2, root, 113, 1.45),
                (5, root, 75, 0.82),
                (6, root + 12, 87, 1.25),
                (9, root, 93, 0.85),
                (10, root, 108, 1.5),
                (13, root + 7, 78, 0.75),
                (14, root, 111, 1.35),
            ]
            if b < 4 or b >= 44:
                pattern = pattern[1::2]
            if phrase in (3, 7):
                pattern[-1:] = [(14, root + 12, 95, 0.72), (15, 30, 75, 0.63)]
            _bar(bass, b, pattern)
        if b < 46 and (not gap or b >= 28):
            # A three-step figure that turns around early on alternating bars.
            pitches = (
                (42, 54, 49, 45, 52, 49) if b % 2 == 0 else (42, 49, 52, 57, 56, 49)
            )
            if 32 <= b < 44 and b % 4 == 3:
                pitches = (54, 61, 57, 64, 68, 66)
            start = 0 if b % 2 == 0 else 1
            _bar(
                line,
                b,
                [
                    (
                        i,
                        pitches[j],
                        (104, 61, 86, 97, 68, 83)[j],
                        1.6 if j == 0 else 0.83,
                    )
                    for j, i in enumerate(range(start, 16, 3))
                ],
            )
        if (4 <= b < 24 or 32 <= b < 44) and b % 2 == 0:
            _bar(
                stab,
                b,
                _chord(chords[harmony], 2, 91, 1.2)
                + _chord(chords[harmony], 5, 42, 0.9)
                + _chord(chords[harmony], 11, 69, 0.8)
                + _chord(chords[harmony], 14, 34, 0.8),
            )
        if (12 <= b < 28 or 32 <= b < 44 or b == 47) and b % 2:
            pitches = (73, 76, 68, 66) if b % 4 == 1 else (69, 68, 64, 61)
            _bar(
                bell,
                b,
                [
                    (i, p, 92 - j * 7, 1)
                    for j, (i, p) in enumerate(zip((0, 3, 7, 12), pitches))
                ],
            )
        if 16 <= b < 40 or b == 47:
            _bar(
                halo,
                b,
                _chord(chords[harmony if b < 47 else 0], 0, 82, 13 if b != 47 else 7),
            )


def _apricot(s, bank):
    s.key, s.master, s.finish = 2, 2.5, 54
    s.sections = [
        [0, "Intro"],
        [16, "Verse"],
        [48, "Lift"],
        [64, "Chorus"],
        [96, "Bridge"],
        [112, "Reprise"],
    ]
    s.loop_in, s.loop_out = 64, 96
    drums = _track(s, "Backbeat", "Kit", "Studio kit", -4, room=10, Tune=55, Decay=57)
    hats = _track(
        s,
        "Tambour",
        "Kit",
        "Dry kit",
        -7,
        26,
        22,
        [("High pass", 65, 100)],
        Tune=71,
        Decay=35,
    )
    bass = _track(
        s,
        "Octave bass",
        "Synth",
        "Velvet sub",
        -3,
        fx=[("Drive", 17, 28)],
        Brightness=64,
        Attack=0,
        Release=9,
        Decay=14,
    )
    keys = _track(
        s,
        "Sun keys",
        "Synth",
        "Soft keys",
        -10,
        -22,
        18,
        [("Chorus", 14, 26)],
        Shape=68,
        Decay=32,
        Release=25,
    )
    harp = _track(s, "Nylon", "Sampler", "One shot", -7, 35, 17, [("Delay", 33, 24)])
    harp.sample = "nylon"
    bank["nylon"] = _sample("Nylon")
    hook = _track(
        s,
        "Top line",
        "Synth",
        "Brass",
        -6,
        0,
        12,
        [("Chorus", 21, 20), ("Delay", 25, 16)],
        Attack=3,
        Motion=22,
        Brightness=68,
        Decay=12,
        Release=17,
    )
    answer = _track(s, "Harmony", "Synth", "Pure", -10, -32, 35, Attack=5, Release=19)
    silk = _track(
        s,
        "Silk",
        "Synth",
        "Northern air",
        -15,
        8,
        20,
        [("Chorus", 12, 25)],
        Attack=29,
        Release=40,
    )
    silk.detector = drums.id
    keys.automation["Brightness"] = [
        [0, 34],
        [16, 55],
        [45, 42],
        [64, 84],
        [95, 76],
        [96, 31],
        [112, 79],
        [128, 38],
    ]
    # Inversions leave a common A ringing between adjacent changes.
    changes = (
        (43, (54, 57, 59, 62)),
        (35, (54, 57, 62, 66)),
        (37, (52, 57, 61, 64)),
        (38, (54, 57, 59, 64)),
        (40, (55, 59, 62, 66)),
        (42, (57, 61, 64, 69)),
        (33, (52, 55, 59, 61)),
        (38, (54, 57, 62, 66)),
    )
    verse = (0, 0, 1, 1, 2, 2, 3, 3)
    lift = (4, 5, 0, 6)
    chorus = (0, 2, 1, 3, 0, 4, 6, 7)
    bridge = (1, 5, 0, 6)
    form = chorus[:4] + verse + lift + chorus + bridge + chorus[4:]
    # Pairs of phrases share a pickup but resolve to different chord tones.
    lead = (
        [(0, 71, 5), (6, 69, 1.5), (8, 66, 2.5), (11, 69, 3.5)],
        [(1, 73, 3), (5, 71, 1.5), (7, 69, 6)],
        [(0, 66, 2), (3, 69, 1.5), (5, 71, 4.5), (11, 74, 2), (14, 73, 1)],
        [(0, 69, 5), (7, 66, 2.5), (11, 64, 3)],
        [(0, 71, 3), (4, 74, 2), (7, 76, 3.5), (12, 74, 2.75)],
        [(1, 71, 4), (6, 67, 1.5), (8, 66, 2), (11, 64, 3.75)],
        [(0, 64, 2.5), (3, 67, 2), (6, 69, 4), (11, 73, 4.25)],
        [(0, 74, 8), (10, 69, 2), (13, 66, 2)],
    )
    for b, index in enumerate(form):
        root, voicing = changes[index]
        big = 16 <= b < 24 or b >= 28
        sparse = b < 2 or 24 <= b < 26
        last = b == 31
        if not sparse:
            kicks = (0, 6, 8, 11) if b % 2 == 0 else (0, 3, 8, 10, 14)
            if big:
                kicks = (0, 4, 8, 12, 15) if b % 4 == 2 else (0, 4, 8, 12)
            beat = _hits(36, [0] if last else kicks, 112)
            if not last:
                beat += _hits(38, [4.08, 12.08], 102)
                if big or b >= 12:
                    beat += _hits(39, [4, 12], 79)
                if b in (3, 11, 15, 23, 27):
                    beat += [
                        (10, 45, 71, 1),
                        (13, 38, 68, 1),
                        (14, 45, 86, 1),
                        (15, 38, 96, 1),
                    ]
            _bar(drums, b, beat)
        if not last and b not in (0, 24):
            ticks = [
                (i + 0.08, 46 if i == 14 else 42, 78 if i % 4 else 47, 0.55)
                for i in range(0, 16, 2)
            ]
            if b % 2:
                ticks += _hits(42, [3.14, 11.12], 42)
            _bar(hats, b, ticks)
        if not sparse:
            groove = [(0, root, 112, 4.7), (6, root + 12, 81, 1.5), (9, root, 104, 3.3)]
            if big:
                groove = [
                    (i, root + octave, vel, length)
                    for i, octave, vel, length in (
                        (0, 0, 112, 2.6),
                        (3, 12, 81, 0.8),
                        (6, 0, 98, 1.6),
                        (8, 0, 108, 2.5),
                        (11, 12, 90, 0.9),
                        (13, 0, 96, 1.5),
                    )
                ]
            if last:
                groove = [(0, root, 105, 10)]
            elif b % 2:
                groove.append((15, changes[form[b + 1]][0], 77, 0.78))
            _bar(bass, b, groove)
        strum = _chord(voicing, 0, 87, 10 if last else 8.5 if sparse else 5.5, 0.095)
        if not last:
            strum += _chord(voicing, 10 if big else 9, 74, 3.6, 0.06)
        _bar(keys, b, strum)
        if b < 4 or b % 2 or big or sparse:
            steps = (0, 3, 6, 8, 11, 14) if not last else (0, 2, 4, 6)
            picks = (0, 2, 1, 3, 1, 2) if b % 2 == 0 else (1, 3, 2, 0, 3, 1)
            _bar(
                harp,
                b,
                [
                    (
                        i,
                        voicing[picks[j]] + (12 if j in (1, 4) else 0),
                        (87, 65, 72, 89, 60, 72)[j],
                        1.2,
                    )
                    for j, i in enumerate(steps)
                ],
            )
        if 4 <= b < 12 or big:
            phrase = lead[(b - 4) % 8 if b < 12 else b % 8]
            if last:
                phrase = [(0, 74, 10)]
            _bar(
                hook,
                b,
                [
                    (i, p if big else p - 12, 98 if j == 0 else 84, hold)
                    for j, (i, p, hold) in enumerate(phrase)
                ],
            )
            if big and b % 2:
                _bar(
                    answer,
                    b,
                    [
                        (i, max(n for n in voicing if n < p - 2), 74, hold)
                        for i, p, hold in phrase
                    ],
                )
        elif b in (3, 15, 27):
            _bar(hook, b, [(10, 64, 73, 1.5), (12, 66, 84, 1.5), (14, 69, 96, 1.8)])
        if 12 <= b < 25 or b >= 26:
            _bar(
                silk,
                b,
                _chord(
                    [voicing[0], voicing[2], voicing[3] + 12], 0, 86, 10 if last else 15
                ),
            )


def _tide(s, bank):
    s.key, s.minor, s.master, s.finish = 0, True, 3, 52
    s.sections = [
        [0, "Foam"],
        [16, "Drift"],
        [48, "Still"],
        [64, "Swell"],
        [88, "Shore"],
    ]
    s.loop_in, s.loop_out = 16, 48
    beat = _track(
        s,
        "Loose kit",
        "Kit",
        "Low kit",
        -6,
        room=17,
        fx=[("Tone", 75, 95)],
        Tune=44,
        Decay=58,
    )
    brush = _track(
        s,
        "Brushes",
        "Kit",
        "Dry kit",
        -7,
        -30,
        24,
        [("Tone", 94, 65)],
        Tune=41,
        Decay=46,
    )
    bass = _track(
        s,
        "Round bass",
        "Synth",
        "Velvet sub",
        -4,
        fx=[("Drive", 14, 29)],
        Attack=3,
        Release=12,
        Decay=5,
        Brightness=46,
    )
    keys = _track(
        s, "Tines", "Sampler", "Gated", -7, -14, 23, [("Chorus", 13, 19)], Release=34
    )
    keys.sample = "tines"
    bank["tines"] = _sample("Tines")
    reed = _track(
        s,
        "Reed",
        "Synth",
        "Soft keys",
        -6,
        18,
        36,
        [("Delay", 39, 19), ("Reverb", 54, 19)],
        Brightness=56,
        Shape=12,
        Motion=36,
        Attack=6,
        Release=34,
        Decay=11,
    )
    cloud = _track(
        s,
        "Mist",
        "Synth",
        "Northern air",
        -15,
        8,
        32,
        [("Chorus", 16, 26)],
        Attack=54,
        Release=77,
        Brightness=38,
    )
    surf = _track(s, "Shoreline", "Audio", "Surf", -14, room=20)
    bank["surf"] = _air(round(8 * s.spb), False)
    for b in (0, 3, 9, 12, 14, 20, 22):
        surf.clips.append(
            Clip(4 * b, 8, audio="surf", gain=-6 if b in (3, 9, 20) else -2)
        )
    cloud.automation["Pan"] = [[0, -31], [28, 34], [56, -36], [82, 30], [96, 0]]
    reed.automation["Brightness"] = [[0, 34], [26, 65], [48, 40], [78, 71], [93, 30]]
    chords = (
        (36, (51, 55, 58, 62)),
        (32, (48, 55, 58, 63)),
        (31, (50, 55, 58, 65)),
        (34, (50, 55, 60, 65)),
        (41, (51, 55, 56, 60)),
        (39, (50, 55, 58, 62)),
        (31, (50, 53, 58, 60)),
        (36, (51, 55, 60, 62)),
    )
    form = (0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 1, 6, 1, 5, 4, 6, 0, 1, 2, 3, 4, 6, 7, 7)
    solo = (
        [(2, 67, 3.7), (6.3, 70, 1.45), (8.15, 72, 5.1)],
        [(0, 75, 2.1), (3.25, 72, 3.2), (8, 67, 4.7)],
        [(5.18, 65, 1.3), (7.18, 67, 1.6), (9.18, 70, 3.5), (13.18, 74, 2.4)],
        [(0.12, 72, 7.5), (11.18, 65, 2.2)],
        [(0, 68, 3.7), (5.22, 67, 2), (8.11, 63, 4.6), (14, 60, 1.3)],
        [(1.19, 62, 2), (4, 67, 6.6), (12, 70, 3)],
        [(3.23, 72, 3.2), (7.2, 70, 1.3), (9.2, 67, 4.8)],
        [(0, 65, 6.2), (10, 62, 1.5), (13.2, 58, 1.8)],
    )
    for b, index in enumerate(form):
        root, chord = chords[index]
        full = 4 <= b < 12 or 16 <= b < 22
        if full:
            kicks = (0, 6.1, 10) if b % 2 == 0 else (0, 3.2, 10, 14)
            hits = _hits(36, kicks, 107) + _hits(38, [4.15, 12.19], 89)
            if b % 4 == 3:
                hits += [
                    (7.2, 38, 41, 0.4),
                    (13.25, 45, 62, 0.8),
                    (15.22, 45, 52, 0.65),
                ]
            _bar(beat, b, hits)
        if full or b in (2, 3, 14, 15):
            steps = [
                (i + 0.04, 42, 69 if i % 4 == 2 else 41, 0.4) for i in range(0, 16, 2)
            ]
            steps += _hits(42, [3.24, 9.24, 11.24, 15.24], 36)
            if b % 2:
                steps += _hits(46, [6.12], 51)
            _bar(brush, b, steps)
        if b not in (0, 1, 12, 13, 23):
            rests = [
                (0.06, root, 108, 6.95),
                (8.08, root + 12, 71, 1.6),
                (10.11, root, 89, 3.28),
            ]
            if b % 2:
                rests.append((14.12, root + 7, 69, 1.5))
            _bar(bass, b, rests if b != 22 else [(0, 36, 92, 11)])
        if b != 23:
            comp = _chord(chord, 0.1 if b % 2 else 0, 81, 6.7, 0.11)
            if b != 22:
                comp += _chord(chord[1:], 9.2 if b % 2 else 7.23, 65, 4.4, 0.085)
            _bar(keys, b, comp)
        if full:
            phrase = solo[b - 4 if b < 12 else b - 16]
            _bar(
                reed,
                b,
                [(i, p, 87 - 5 * j, hold) for j, (i, p, hold) in enumerate(phrase)],
            )
        elif b in (1, 3, 13, 15):
            _bar(
                reed,
                b,
                [(10.1, chord[-1] + 12, 63, 2.5), (13.2, chord[-2] + 12, 55, 2.2)],
            )
        elif b == 22:
            _bar(reed, b, [(0, 63, 79, 3.7), (4.2, 60, 74, 8)])
        if b < 4 or 8 <= b < 23:
            _bar(cloud, b, _chord((chord[1], chord[2] + 12), 0, 75, 14))


def example(index):
    """Build the selected example. Neither history nor PCM is shared between opens."""
    title, _, bpm, bars = EXAMPLES[index]
    song, bank = Song(title, bpm), {}
    (_relay, _apricot, _tide)[index](song, bank)
    assert song.end == 4 * bars
    return song, bank
