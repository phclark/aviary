"""Shared smoked glass for the native editors. All geometry is in window DIPs."""

import wx
from PIL import Image, ImageDraw, ImageFilter

from .controls import TEXT, bitmap, font

AMBER = "#ffc052"
CYAN = "#70edf5"
RULE = wx.Colour(255, 255, 255, 38)
TRACK = wx.Colour(255, 255, 255, 75)


class Backdrop:
    """Keep a small blurred copy of the current preview, never of the desktop."""

    def __init__(self, image):
        self.source = image
        self.tiles = {}
        w, h = image.size
        k = min(1, 216 / max(w, h))
        small = image.resize(
            (max(1, round(w * k)), max(1, round(h * k))), Image.Resampling.NEAREST
        )
        self.small = small.convert("RGB").filter(ImageFilter.GaussianBlur(2.8))
        self.wash = bitmap(
            Image.blend(self.small, Image.new("RGB", self.small.size, "#101316"), 0.52)
        )

    def tile(self, box, radius, bounds):
        key = box, radius, bounds
        if key in self.tiles:
            return self.tiles[key]
        x, y, w, h = box
        left, top, width, height = bounds

        # Extend the nearest row under the timeline and the sides of portrait shots.
        def interval(start, span, limit):
            a = min(limit - 1, max(0, round(start * limit)))
            b = min(limit, max(a + 1, round((start + span) * limit)))
            return a, b

        x1, x2 = interval((x - left) / width, w / width, self.small.width)
        y1, y2 = interval((y - top) / height, h / height, self.small.height)
        size = max(1, round(w)), max(1, round(h))
        patch = self.small.crop((x1, y1, x2, y2)).resize(
            size, Image.Resampling.BILINEAR
        )
        patch = Image.blend(patch, Image.new("RGB", size, "#101316"), 0.74)
        mask = Image.new("L", size)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, size[0] - 1, size[1] - 1), radius, fill=255
        )
        patch.putalpha(mask)
        if len(self.tiles) >= 12:
            self.tiles.clear()
        self.tiles[key] = bitmap(patch)
        return self.tiles[key]


def scene(s, image, bounds):
    """Use the exact framed picture for the edit and a dim wash outside its bounds."""
    if s.a.quiet or s.a.comparing:
        return
    if s.backdrop is None or s.backdrop.source is not image:
        s.backdrop = Backdrop(image)
    s.media_bounds = bounds
    s.p.g.DrawBitmap(s.backdrop.wash, 0, 0, s.w, s.h)


def glass(s, box, radius=18):
    p = s.p
    x, y, w, h = box
    for spread, alpha in ((7, 9), (4, 13), (2, 22)):
        p.box(
            (x - spread, y - spread + 3, w + spread * 2, h + spread * 2),
            wx.Colour(0, 0, 0, alpha),
            radius + spread,
        )
    if s.media_bounds:
        p.g.DrawBitmap(s.backdrop.tile(box, radius, s.media_bounds), *box)
    else:
        p.box(box, wx.Colour(21, 24, 28, 221), radius)
    g = p.g
    g.SetBrush(
        g.CreateLinearGradientBrush(
            x,
            y,
            x + w * 0.32,
            y + h,
            wx.Colour(255, 255, 255, 17),
            wx.Colour(0, 0, 0, 22),
        )
    )
    g.SetPen(wx.Pen(wx.Colour(255, 255, 255, 58)))
    g.DrawRoundedRectangle(x, y, w, h, radius)


def right(p, text, x, y, color, size=13):
    p.g.SetFont(font(size), color)
    p.text(text, x - p.g.GetTextExtent(text)[0], y, size, color, False)


def track(s, x, y, width, value, low, high, hot=False):
    p = s.p
    span = max(1, high - low)
    mid = x + width * max(0, min(1, -low / span))
    pos = x + width * max(0, min(1, (value - low) / span))
    p.box((x, y - 1.5, width, 3), TRACK, 1.5)
    p.box((min(mid, pos), y - 1.5, abs(pos - mid), 3), s.a.accent, 1.5)
    radius = 6 if hot else 5
    p.box(
        (pos - radius - 1, y - radius, radius * 2 + 2, radius * 2 + 2),
        wx.Colour(0, 0, 0, 74),
        radius + 1,
    )
    p.box((pos - radius, y - radius, radius * 2, radius * 2), TEXT, radius)


class Inspector:
    """A compact inset panel. Content is drawn from the live editor model each paint."""

    def __init__(self, title, icon, groups, content, reset, exclusive=False):
        self.content, self.reset = content, reset
        self.title, self.icon = title, icon
        self.exclusive = exclusive
        self.open = set(groups[:1] if exclusive else groups)
        self.offset = 0
        self.limit = 0
        self.bounds = None

    def scroll(self, amount):
        self.offset = max(0, min(self.limit, self.offset + amount))

    def draw(self, s, bottom):
        self.s = s
        self.rows = []
        self.short = bottom < 605
        self.content(self)
        p = s.p
        top = min(max(64, round(s.h * 0.116)), max(60, bottom - 550))
        w = 224 if s.w < 930 else 244
        left = s.w - w - (12 if s.w < 930 else 22)
        total = sum(height for height, _ in self.rows) + 8
        header = 46
        h = min(total + header, bottom - top)
        self.bounds = (left, top, w, h)
        glass(s, self.bounds, 18)
        self.x, self.width = left + 17, w - 34
        x = self.x
        y = top + header / 2
        p.glyph(self.icon, x + 8, y, 17, s.a.accent)
        p.text(self.title, x + 26, y, 16, TEXT, False)
        s.action(
            "Reset " + self.title,
            (left + w - 72, y - 16, 32, 32),
            self.reset,
            icon="rotate-ccw",
        )
        s.action(
            "Close panel", (left + w - 38, y - 16, 32, 32), s.a.hide_side, icon="x"
        )
        p.line(left, top + header, left + w, top + header, RULE)
        viewport = (left, top + header, w, h - header)
        self.limit = max(0, total - viewport[3])
        self.viewport = viewport
        self.scroll(0)
        y = viewport[1] - self.offset
        p.g.PushState()
        p.g.Clip(*viewport)
        s.clip = viewport
        for height, draw in self.rows:
            if y + height > viewport[1] and y < top + h:
                draw(y, height)
            y += height
        s.clip = None
        p.g.PopState()
        if self.limit:
            size = viewport[3] ** 2 / total
            p.box(
                (
                    left + w - 6,
                    viewport[1] + self.offset * viewport[3] / total,
                    3,
                    size,
                ),
                TRACK,
                1.5,
            )
        self.rows.clear()

    def custom(self, height, draw):
        self.rows.append((height, draw))

    def group(self, name, icon):
        def toggle():
            if name in self.open:
                self.open.remove(name)
            else:
                if self.exclusive:
                    self.open.clear()
                self.open.add(name)
            self.offset = 0
            self.s.Refresh()

        def draw(y, h):
            s, x, w = self.s, self.x, self.width
            b = (x - 6, y, w + 12, h)
            if s.hit(name + " controls", b, toggle):
                s.p.box(b, wx.Colour(255, 255, 255, 15), 8)
            s.p.line(x, y, x + w, y, RULE)
            active = name in self.open
            s.p.glyph(icon, x + 8, y + h / 2, 17, s.a.accent if active else TEXT)
            s.p.text(name, x + 27, y + h / 2, 14, TEXT, False)
            s.p.glyph(
                "chevron-down" if active else "chevron-right", x + w - 6, y + h / 2, 14
            )

        self.rows.append((34 if self.short else 42, draw))
        return name in self.open

    def slider(self, name, value, low, high, default, change, display, ticks=None):
        def draw(y, h):
            s, x, w = self.s, self.x, self.width
            s.p.text(name, x, y + 10, 13, TEXT, False, False)
            right(s.p, display, x + w, y + 10, s.a.accent)
            ty = y + (25 if self.short else 29)
            hot = s.range_control(
                name + " slider", (x, ty - 11, w, 22), value, low, high, default, change
            )
            track(s, x, ty, w, value, low, high, hot)
            if ticks and not self.short:
                for i in range(25):
                    u = x + w * i / 24
                    s.p.line(u, ty + 10, u, ty + 14, TRACK)
                s.p.text(ticks[0], x, ty + 25, 11, TEXT, False, False)
                right(s.p, ticks[1], x + w, ty + 25, TEXT, 11)

        self.rows.append((35 if self.short else 67 if ticks else 42, draw))
