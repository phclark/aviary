"""The empty workspace and the reusable example song picker."""

import wx

from hobby.glass import glass

from .art import DIM, LINE, TEXT, VIOLET, WELL, button, icon
from .examples import EXAMPLES

# Normalized RMS in 48 slices of two bars from each mix (bars 34, 17 and 6).
# Painting the picker never constructs a project or starts the audio engine.
PREVIEWS = (
    ("#bf9aff", "#49316d", "e99886e87675d87996d86884fa7997d87873d99886e75895"),
    ("#ffba86", "#62373d", "faa877a32997d98879b78832ca9878a34987c98878a78766"),
    ("#75d6dd", "#1b4759", "deecceaa9972789f99985a75fbcba9989a87888da9985222"),
)


def waveform(p, index, x, y, w, h):
    ink, wash, levels = PREVIEWS[index]
    g = p.g
    g.SetPen(wx.TRANSPARENT_PEN)
    g.SetBrush(
        g.CreateLinearGradientBrush(
            x, y - h / 2, x + w, y + h / 2, wx.Colour(wash), wx.Colour("#101422")
        )
    )
    g.DrawRoundedRectangle(x, y - h / 2, w, h, 7)
    step = (w - 16) / len(levels)
    for i, level in enumerate(levels):
        half = max(1, round((h - 12) * (int(level, 16) / 15) ** 2 / 2))
        cx = x + 8 + (i + 0.5) * step
        p.line(cx, y - half, cx, y + half, ink)


def example_list(s, x, y, w, h):
    p = s.p
    gap = 9
    row = (h - gap * (len(EXAMPLES) - 1)) / len(EXAMPLES)
    thumb = 112 if w < 420 else 136
    for i, (title, genre, bpm, bars) in enumerate(EXAMPLES):
        name = "Open " + title
        bounds = (x, y + i * (row + gap), w, row)
        cy = bounds[1] + row / 2
        hot = s.hit(name, bounds, lambda index=i: s.a.open_example(index))
        active = hot or s.focused == name
        bg = "#36334c" if active else WELL if i == 0 else "#191d2a"
        edge = VIOLET if active else "#8866bf" if i == 0 else LINE
        p.box(bounds, bg, 11, edge)
        waveform(p, i, x + 10, cy, thumb, row - 20)
        left = x + thumb + 24
        room = x + w - left - 30
        minutes, seconds = divmod(round(bars * 240 / bpm), 60)
        detail = f"{genre}  ·  {bpm} BPM  ·  {minutes}:{seconds:02d}"
        p.text(title, left, cy - 11, 16, TEXT, False, width=room)
        p.text(detail, left, cy + 12, 13, DIM, False, False, width=room)
        icon(p, "chevron-right", x + w - 18, cy, 16, VIOLET if active else DIM)


def start(s):
    a = s.a
    p = s.p
    compact = s.w < 900 or s.h < 600
    w = min(782, s.w - a.x - 24)
    h = 316 if compact else 344
    x = round((s.w + a.x - w - 12) / 2)
    y = round(a.top + (s.h - a.top - h) / 2)
    pad = 18 if compact else 24
    left = x + pad
    width = 220 if compact else 244
    split = left + width + pad
    right = split + pad
    top = y + (57 if compact else 66)
    bottom = y + h - pad
    glass(s, (x, y, w, h))
    p.line(split, y + pad, split, bottom, LINE)
    p.text("Add track", left, y + pad + 10, 18, TEXT, False)
    p.text("Example songs", right, y + pad + 10, 18, TEXT, False)
    size = 40 if compact else 44
    for i, (name, key, action) in enumerate(
        [
            ("Play an instrument", "Synth", lambda: a.show_panel("Add track")),
            ("Use audio input", "Audio", lambda: a.add("Audio")),
            ("Use a file", "music-2", a.browse),
        ]
    ):
        cy = top + size / 2 + i * (size + 9)
        button(s, name, left, cy, width, action, name, key, outline=True, h=size)
    p.text("Drop audio or MIDI here", left + width / 2, bottom - size - 29, 13, DIM)
    button(
        s,
        "Open project",
        left,
        bottom - size / 2,
        width,
        a.browse,
        "Open project",
        "folder-open",
        outline=True,
        h=size,
    )
    example_list(s, right, top, x + w - pad - right, bottom - top)
