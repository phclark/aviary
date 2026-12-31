"""Native desktop controls, bitmap conversion and worker dispatch."""

from functools import lru_cache
from pathlib import Path

import wx
import wx.svg

ROOT = Path(__file__).resolve().parent
# The repository root holds the fonts and icons that every app ships. The build
# puts the same folder beside this package.
SHARED = next(p / "assets" for p in ROOT.parents if (p / "assets/fonts").is_dir())
BG, PANEL, CARD, TEXT, MUTED, GOLD = (
    "#13151a",
    "#1c1e24",
    "#303139",
    "#fafafa",
    "#b9bbc5",
    "#ffda62",
)


class App(wx.App):
    def MacOpenFiles(self, files):
        def forward():
            win = self.GetTopWindow()
            if win and hasattr(win, "ingest"):
                win.ingest(files)

        wx.CallAfter(forward)


def _mac_fonts(faces):
    """wxMac restricts AddPrivateFont to its own Fonts directory."""
    import ctypes as c
    import os

    cf = c.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    ct = c.CDLL("/System/Library/Frameworks/CoreText.framework/CoreText")
    make_url = cf.CFURLCreateFromFileSystemRepresentation
    make_url.argtypes = [c.c_void_p, c.c_char_p, c.c_long, c.c_bool]
    make_url.restype = c.c_void_p
    cf.CFRelease.argtypes = [c.c_void_p]
    cf.CFRelease.restype = None
    register = ct.CTFontManagerRegisterFontsForURL
    register.argtypes = [c.c_void_p, c.c_uint32, c.c_void_p]
    register.restype = c.c_bool
    for face in faces:
        path = os.fsencode(face)
        url = make_url(None, path, len(path), False)
        if url:
            try:
                register(url, 1, None)  # kCTFontManagerScopeProcess
            finally:
                cf.CFRelease(url)


def setup(name):
    app = App(False)
    app.SetAppName(name)
    app.SetExitOnFrameDelete(True)
    faces = (SHARED / "fonts").glob("*.ttf")
    if wx.Platform == "__WXMAC__":
        _mac_fonts(faces)
    else:
        for face in faces:
            wx.Font.AddPrivateFont(str(face))
    return app


def vector(path, size, color=TEXT):
    data = Path(path).read_bytes().replace(b"currentColor", color.encode())
    svg = wx.svg.SVGimage.CreateFromBytes(data)
    return svg.ConvertToScaledBitmap((size, size))


@lru_cache(maxsize=128)
def icon(key, size=20, color=TEXT):
    return vector(SHARED / "icons" / (key + ".svg"), size, color)


@lru_cache(maxsize=16)
def bird(size):
    return vector(ROOT.parent / "starling/assets/app.svg", size)


def app_icon(size):
    """Place the editor's bird on the same tile for windows and launchers."""
    tile = vector(ROOT / "assets/tile.svg", size)
    mark = round(size * 0.69)
    pad = (size - mark) / 2
    dc = wx.MemoryDC(tile)
    g = wx.GraphicsContext.Create(dc)
    g.DrawBitmap(bird(mark), pad, pad, mark, mark)
    del g
    dc.SelectObject(wx.NullBitmap)
    return tile


def bitmap(image):
    if image.mode == "RGBA":
        return wx.Bitmap.FromBufferRGBA(*image.size, image.tobytes())
    return wx.Bitmap.FromBuffer(*image.size, image.convert("RGB").tobytes())


@lru_cache(maxsize=48)
def font(size=14, bold=True):
    return wx.Font(
        wx.Size(0, int(size)),
        wx.FONTFAMILY_SWISS,
        wx.FONTSTYLE_NORMAL,
        wx.FONTWEIGHT_BOLD if bold else wx.FONTWEIGHT_NORMAL,
        faceName="Manrope",
    )


def rect(area):
    return tuple(area[k] for k in ("x", "y", "w", "h"))


def inside(pt, box):
    x, y, w, h = box
    return x <= pt[0] < x + w and y <= pt[1] < y + h


def fit(size, box, zoom=1):
    x, y, w, h = box
    f = min(w / size[0], h / size[1]) * zoom
    a, b = round(size[0] * f), round(size[1] * f)
    return (round(x + (w - a) / 2), round(y + (h - b) / 2), max(1, a), max(1, b))


class Paint:
    def __init__(self, win, dc):
        self.g = g = wx.GraphicsContext.Create(dc)
        self.scale = win.FromDIP(100) / 100
        g.Scale(self.scale, self.scale)
        g.SetInterpolationQuality(wx.INTERPOLATION_GOOD)

    def box(self, b, color, r=0, border=None):
        x, y, w, h = b
        if min(w, h) <= 0:
            return
        self.g.SetPen(wx.Pen(border) if border else wx.TRANSPARENT_PEN)
        self.g.SetBrush(wx.Brush(color) if color else wx.TRANSPARENT_BRUSH)
        if r:
            self.g.DrawRoundedRectangle(x, y, w, h, r)
        else:
            self.g.DrawRectangle(x, y, w, h)

    def line(self, x, y, x2, y2, color=TEXT, weight=1):
        self.g.SetPen(wx.Pen(color, weight))
        self.g.StrokeLine(x, y, x2, y2)

    def text(self, s, x, y, size=14, color=TEXT, center=True, bold=True, width=None):
        g = self.g
        g.SetFont(font(size, bold), color)
        s = str(s)
        if width and g.GetTextExtent(s)[0] > width:
            s = s[: max(2, int(width / size * 2))]
            while len(s) > 1 and g.GetTextExtent(s + "…")[0] > width:
                s = s[:-1]
            s += "…"
        tw, th = g.GetTextExtent(s)[:2]
        g.DrawText(s, round(x - tw / 2 if center else x), round(y - th / 2))

    def glyph(self, key, x, y, size=20, color=TEXT):
        if key:
            self.g.DrawBitmap(
                icon(key, round(size * self.scale * 2), color),
                x - size / 2,
                y - size / 2,
                size,
                size,
            )

    def wordmark(self, name, x, y, size=17, mark=24, gap=6):
        self.g.SetFont(font(size), TEXT)
        tw, th = self.g.GetTextExtent(name)[:2]
        left = round(x - (mark + gap + tw) / 2)
        self.g.DrawBitmap(
            bird(round(mark * self.scale * 2)), left, round(y - mark / 2), mark, mark
        )
        self.g.DrawText(name, left + mark + gap, round(y - th / 2))

    def shadow(self, w, y, h, reverse=False):
        a, b = wx.Colour(5, 9, 18, 202), wx.Colour(5, 9, 18, 0)
        if reverse:
            a, b = b, a
        self.g.SetPen(wx.TRANSPARENT_PEN)
        self.g.SetBrush(self.g.CreateLinearGradientBrush(0, y, 0, y + h, a, b))
        self.g.DrawRectangle(0, y, w, h)


class Button(wx.Control):
    def __init__(self, parent, label, fn, primary=False):
        super().__init__(parent, style=wx.BORDER_NONE | wx.WANTS_CHARS, name=label)
        self.SetLabel(label)
        self.fn = fn
        self.primary = primary
        self.SetMinSize(self.FromDIP((40, 30)))
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.Bind(wx.EVT_PAINT, self.paint)
        self.Bind(wx.EVT_LEFT_DOWN, lambda e: self.SetFocus())
        self.Bind(
            wx.EVT_LEFT_UP,
            lambda e: self.fn() if self.HasFocus() and self.IsEnabled() else None,
        )
        self.Bind(wx.EVT_KEY_DOWN, self.key)
        for event in (
            wx.EVT_ENTER_WINDOW,
            wx.EVT_LEAVE_WINDOW,
            wx.EVT_SET_FOCUS,
            wx.EVT_KILL_FOCUS,
        ):
            self.Bind(event, self.redraw)

    def redraw(self, e):
        self.Refresh()
        e.Skip()

    def key(self, e):
        if e.KeyCode in (wx.WXK_RETURN, wx.WXK_SPACE):
            self.fn()
        elif e.KeyCode == wx.WXK_TAB:
            self.Navigate(not e.ShiftDown())
        else:
            e.Skip()

    def paint(self, e):
        dc = wx.AutoBufferedPaintDC(self)
        dc.SetBackground(wx.Brush(self.Parent.BackgroundColour))
        dc.Clear()
        p = Paint(self, dc)
        w, h = self.ToDIP(self.ClientSize)
        bg = (
            TEXT
            if self.primary
            else (
                "#454750"
                if self.GetScreenRect().Contains(wx.GetMousePosition())
                else CARD
            )
        )
        p.box(
            (1, 1, w - 2, h - 2),
            bg if self.IsEnabled() else PANEL,
            9,
            GOLD if self.HasFocus() else None,
        )
        p.text(
            self.Label,
            w / 2,
            h / 2,
            13,
            (BG if self.primary else TEXT) if self.IsEnabled() else MUTED,
            width=w - 8,
        )


class Column(wx.ScrolledWindow):
    """Scrolling inspector shared by the editors and their export dialogs."""

    def __init__(self, parent, width=240):
        super().__init__(parent, style=wx.VSCROLL | wx.TAB_TRAVERSAL | wx.BORDER_NONE)
        self.SetBackgroundColour(PANEL)
        self.SetMinSize(self.FromDIP((width, 100)))
        self.SetScrollRate(0, self.FromDIP(12))
        self.layout = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(self.layout)
        self.layout.AddSpacer(self.FromDIP(10))

    def put(self, widget, bottom=6):
        self.layout.Add(widget, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, self.FromDIP(12))
        self.layout.AddSpacer(self.FromDIP(bottom))
        return widget

    def label(self, name, big=False):
        t = wx.StaticText(self, label=name.replace("&", "&&"))
        t.SetForegroundColour(TEXT if big else MUTED)
        t.SetFont(font(self.FromDIP(16 if big else 13), big))
        return self.put(t, 8 if big else 1)

    def button(self, name, fn, primary=False):
        return self.put(Button(self, name, fn, primary))

    def buttons(self, items):
        row = wx.BoxSizer(wx.HORIZONTAL)
        for name, fn in items:
            row.Add(Button(self, name, fn), 1, wx.RIGHT, self.FromDIP(3))
        self.put(row)

    def field(self, name, value, fn=None):
        if name:
            self.label(name)
        ctrl = self.put(wx.TextCtrl(self, value=str(value), name=name))
        if fn:
            ctrl.Bind(wx.EVT_TEXT, lambda e: fn(ctrl.Value))
        return ctrl

    def check(self, name, value, fn=None):
        ctrl = self.put(wx.CheckBox(self, label=name))
        ctrl.SetForegroundColour(TEXT)
        ctrl.SetValue(value)
        if fn:
            ctrl.Bind(wx.EVT_CHECKBOX, lambda e: fn(ctrl.Value))
        return ctrl

    def choice(self, name, choices, value, fn=None):
        if name:
            self.label(name)
        ctrl = self.put(wx.Choice(self, choices=list(choices), name=name))
        ctrl.SetStringSelection(value)
        if fn:
            ctrl.Bind(wx.EVT_CHOICE, lambda e: fn(ctrl.StringSelection))
        return ctrl

    def slider(self, name, value, low, high, fn, fmt=str, finish=None, reset=None):
        label = self.label(name + "   " + fmt(value))
        ctrl = wx.Slider(
            self, value=int(value), minValue=int(low), maxValue=int(high), name=name
        )

        def changed(evt):
            label.SetLabel(name + "   " + fmt(ctrl.Value))
            fn(ctrl.Value)

        ctrl.Bind(wx.EVT_SLIDER, changed)
        if finish:
            ctrl.Bind(wx.EVT_SCROLL_THUMBRELEASE, lambda e: wx.CallAfter(finish))
        if reset is not None:

            def restore(evt):
                ctrl.SetValue(reset)
                changed(evt)
                if finish:
                    finish()

            ctrl.Bind(wx.EVT_LEFT_DCLICK, restore)
        return self.put(ctrl, 4)

    def finish(self):
        self.Layout()
        self.FitInside()


class Drop(wx.FileDropTarget):
    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def OnDropFiles(self, x, y, paths):
        wx.CallAfter(self.fn, paths)
        return True
