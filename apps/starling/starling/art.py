"""Small vector symbols used by the host together with the family icon set."""

from functools import lru_cache
from pathlib import Path

import wx.svg

from hobby.controls import vector

VIOLET = "#bb90ff"
INK = "#0d101b"
TEXT = "#f6f6fc"
DIM = "#b4b7cb"
LINE = "#32374a"
ALERT = "#ff8390"
WELL = "#2c2445"
ICONS = {
    "song": "M3 4h11v4H3z M8 10h13v4H8z M3 16h14v4H3z",
    "mix": "M5 3v10m0 5v3M12 3v3m0 5v10M19 3v8m0 5v5 M3 13h4v5H3z M10 6h4v5h-4z M17 11h4v5h-4z",
    "patch": "M15 5a3 3 0 1 1-6 0a3 3 0 1 1 6 0 M8 18a3 3 0 1 1-6 0a3 3 0 1 1 6 0 M22 18a3 3 0 1 1-6 0a3 3 0 1 1 6 0 M10 8l-4 7 M14 8l4 7M8 18h8",
    "curve": "M5 18C11 18 8 6 15 6h2M5 18a2 2 0 1 1-4 0a2 2 0 1 1 4 0M21 6a2 2 0 1 1-4 0a2 2 0 1 1 4 0",
    "headphones": "M3 17v-5a9 9 0 0 1 18 0v5M3 14h4v7H5q-2 0-2-2z M21 14h-4v7h2q2 0 2-2z",
    "settings": "M9 4l1-2h4l1 2 3 2h2l2 4-2 2v2l1 2-2 4h-3l-2 2h-4l-2-2H5l-2-4 1-2v-2l-2-2 2-4h2z M16 12a4 4 0 1 1-8 0a4 4 0 1 1 8 0",
    "ear": "M5 10a7 7 0 1 1 12 5l-2 2c-1 1-1 5-5 5q-4 0-4-4M9 11a3 3 0 1 1 5 1l-2 2",
    "loop": "M18 3l3 3-3 3 M21 6H9a6 6 0 0 0-6 6M6 21l-3-3 3-3M3 18h12a6 6 0 0 0 6-6",
    "stop": "M5 5h14v14H5z",
    "Kit": "M3 9q9-5 18 0v9q-9 5-18 0zM3 9q9 5 18 0M6 1l6 7 7-7M8 12v7M16 12v7",
    "Synth": "M2 5h20v14H2zM6 5v9m4-9v9m5-9v9m4-9v9M8 14v5m9-5v5M12 5v14",
    "Audio": "M7 6a5 5 0 1 1 10 0v6a5 5 0 1 1-10 0zM3 11a9 9 0 0 0 18 0M12 20v3",
    "Sampler": "M2 12h2l2-5 3 11 3-16 3 20 3-14 2 4h2",
}
ICONS.update(External=ICONS["Synth"], Plugin=ICONS["Synth"], Bus=ICONS["mix"])


@lru_cache(maxsize=96)
def image(key, pixels, color):
    if key == "bird":
        return vector(Path(__file__).parent / "assets" / "app.svg", pixels)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24"><path d="{ICONS[key]}" stroke="{color}" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    return wx.svg.SVGimage.CreateFromBytes(svg.encode()).ConvertToScaledBitmap(
        (pixels, pixels)
    )


def icon(p, key, x, y, size=18, color=TEXT):
    if key not in ICONS and key != "bird":
        from .instruments import INSTRUMENTS

        if key in INSTRUMENTS:
            key = "Synth"
        else:
            return p.glyph(key, x, y, size, color)
    p.g.DrawBitmap(
        image(key, round(size * p.scale * 2), color),
        x - size / 2,
        y - size / 2,
        size,
        size,
    )


def button(
    s,
    name,
    x,
    y,
    w,
    action,
    label="",
    symbol="",
    on=False,
    h=28,
    outline=None,
    enabled=True,
    menu=False,
    tip=None,
    align_left=False,
    active_color=VIOLET,
):
    b = (x, y - h / 2, w, h)
    hot = s.hit(name, b, action, enabled)
    if label.endswith("⌄"):
        menu = True
        label = label[:-1].rstrip()
    if outline is None:
        outline = bool(label)
    if tip or not enabled:
        s.tips[name] = tip or name
    if not enabled and tip:
        s.disabled.append((b, tip))
    if hot or on or outline:
        s.p.box(
            b,
            WELL if on else "#36374a" if hot else "#191d2a",
            8,
            active_color if on else "#4a5064" if outline else None,
        )
    color = active_color if on else TEXT if enabled else "#717889"
    if menu:
        icon(s.p, "chevron-down", x + w - 12, y, 13, color)
        w -= 17
    if symbol:
        icon(s.p, symbol, x + (17 if label else w / 2), y, 16, color)
    if label:
        s.p.text(
            label,
            x + 10 if align_left else x + w / 2 + (10 if symbol else 0),
            y,
            13,
            color,
            center=not align_left,
            width=w - (30 if symbol else 20 if align_left else 5),
        )
    if enabled and s.focused == name:
        s.p.box(b, None, 8, TEXT)


def rail_button(s, item, action, active, enabled):
    x, y, width, height = (item["area"][k] for k in ("x", "y", "w", "h"))
    key = item["id"]
    label = {"split": "Split", "automation": "Automate"}.get(key, item["name"])
    name = item["name"]
    box = x, y + 2, width, height - 4
    hot = s.hit(name, box, action, enabled)
    focused = s.focused == name
    if hot or active or focused:
        s.p.box(
            box,
            WELL if active else "#303243",
            10,
            TEXT if focused else VIOLET if active else None,
        )
    color = VIOLET if active else TEXT if enabled else "#7f8499"
    cx, cy = x + width / 2, y + height / 2
    icon(s.p, "song" if key == "song" else item["icon"], cx, cy - 9, 18, color)
    s.p.text(label, cx, cy + 11, 12, color)
    if key == "split":
        s.p.line(x + 7, y - 6, x + width - 7, y - 6, LINE)


def meter(p, x, y, w, level):
    p.box((x, y - 4, w, 8), LINE, 2)
    span = min(1, level**0.45)
    if span:
        p.box((x, y - 4, w * span, 8), ALERT if level >= 1 else VIOLET, 2)
    for i in range(4, int(w), 5):
        p.line(x + i, y - 4, x + i, y + 4, INK)
