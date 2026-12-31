"""The native surface draws and dispatches Blood's shared control definitions."""

import wx

from .controls import (
    BG,
    MUTED,
    PANEL,
    TEXT,
    Column,
    Drop,
    Paint,
    app_icon,
    font,
    inside,
    rect,
)
from .glass import AMBER, glass


class Surface(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent, style=wx.BORDER_NONE | wx.WANTS_CHARS)
        self.a = parent
        self.hot = {}
        self.clip = self.backdrop = self.media_bounds = None
        self.ranges = {}
        self.drag_range = None
        self.hover = self.focused = self.drag = None
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.SetDropTarget(Drop(parent.ingest))
        self.Bind(wx.EVT_PAINT, self.paint)
        self.Bind(wx.EVT_SIZE, lambda e: self.Refresh())
        self.Bind(wx.EVT_MOUSE_CAPTURE_LOST, lambda e: self.release())
        self.Bind(wx.EVT_LEAVE_WINDOW, lambda e: self.hover_at((-1, -1)))
        for kind in [
            wx.EVT_MOTION,
            wx.EVT_LEFT_DOWN,
            wx.EVT_LEFT_UP,
            wx.EVT_LEFT_DCLICK,
            wx.EVT_MOUSEWHEEL,
            wx.EVT_RIGHT_DOWN,
        ]:
            self.Bind(kind, self.mouse)

    def hit(self, name, b, action, enabled=True):
        if self.clip:
            x, y, w, h = b
            top = max(y, self.clip[1])
            bottom = min(y + h, self.clip[1] + self.clip[3])
            if bottom <= top:
                return False
            b = (x, top, w, bottom - top)
        if enabled:
            self.hot[name] = (b, action)
        if enabled and self.focused == name:
            self.p.box(b, None, 8, self.a.accent)
        return enabled and self.hover == name

    def action(self, name, b, fn, label="", icon="", primary=False, enabled=True):
        x, y, w, h = b
        active = self.hit(name, b, fn, enabled)
        if primary or active:
            self.p.box(b, TEXT if primary else wx.Colour(100, 100, 110, 145), h / 2)
        color = BG if primary else TEXT if enabled else "#83858e"
        if icon:
            self.p.g.SetFont(font(14), color)
            self.p.glyph(
                icon,
                (
                    x + max(15, (w - self.p.g.GetTextExtent(label)[0]) / 2 - 10)
                    if label
                    else x + w / 2
                ),
                y + h / 2,
                18,
                color,
            )
        if label:
            self.p.text(label, x + w / 2 + (10 if icon else 0), y + h / 2, 14, color)

    def paint(self, e):
        dc = wx.AutoBufferedPaintDC(self)
        self.draw(dc)

    def draw(self, dc):
        dc.SetBackground(wx.Brush(BG))
        dc.Clear()
        self.w, self.h = self.ToDIP(self.ClientSize)
        w, h = self.w, self.h
        if not w or not h:
            return
        a = self.a
        self.hot = {}
        self.ranges = {}
        self.media_bounds = None
        self.p = p = Paint(self, dc)
        self.layout = L = a.engine.layout(w, h, a.quiet)
        self.stage = L["stage"]
        try:
            if not a.ready():
                self.welcome()
            else:
                a.picture(self)
                if not a.quiet and a.side is None and not a.playing:
                    self.chrome()
                if not a.quiet:
                    a.footer(self)
            if a.message:
                p.box((w / 2 - 210, 72, 420, 34), PANEL, 14)
                p.text(a.message, w / 2, 89, 14, width=398)
        finally:
            self.p = None
            del p

    def welcome(self):
        a = self.a
        p = self.p
        x, y = self.w / 2, self.h / 2 - 30
        p.wordmark(a.brand, x, y - 78, size=30, mark=44, gap=9)
        p.text(a.invite, x, y - 17, 22)
        p.text(a.detail, x, y + 13, 15, MUTED, bold=False)
        self.action(
            "Open files",
            (x - 90, y + 45, 180, 42),
            a.browse,
            a.open_label,
            "folder-open",
            True,
        )
        self.action(
            "Open folder",
            (x - 89, y + 96, 178, 36),
            a.browse_folder,
            "Open folder",
            "folder",
        )
        a.welcome(self, x, y + 150)

    def chrome(self):
        a, p, L, w = self.a, self.p, self.layout, self.w
        y = L["header"] / 2
        p.shadow(w, 0, 108)
        p.wordmark(a.brand, 75 if w >= 930 else 64, y, size=19, mark=29, gap=7)
        x = 151 if w >= 930 else 126
        self.action(a.grid_label, (x, y - 17, 34, 34), a.grid, icon="layout-grid")
        if not any(t["id"] == "settings" for t in L["tools"]):
            self.action(
                "Settings",
                (x + 36, y - 17, 34, 34),
                a.hide_side if a.inspector else a.settings,
                icon="sliders-horizontal",
            )
            x += 36
        self.action("More", (x + 36, y - 17, 34, 34), a.more, icon="ellipsis")
        if a.navigable():
            for i, (d, name) in enumerate(((-1, "left"), (1, "right"))):
                self.action(
                    name,
                    (x + 80 + i * 32, y - 16, 32, 32),
                    lambda d=d: a.jump(d),
                    icon="chevron-" + name,
                )
        export = (w - 132, y - 16, 114, 32)
        glass(self, export, 10)
        self.action("Export", export, a.export, a.save_label)
        for i, (label, icon, fn, enabled) in enumerate(
            [
                ("Redo", "redo-2", lambda: a.history(False), a.can_redo()),
                ("Undo", "undo-2", lambda: a.history(True), a.can_undo()),
                ("Compare", "columns-2", a.compare, True),
            ]
        ):
            self.action(
                label,
                (w - 180 - i * 40, y - 18, 36, 36),
                fn,
                icon=icon,
                enabled=enabled,
            )
        if a.comparing:
            return
        if L["tools"]:
            glass(self, rect(L["dock"]), 19)
        for tool in L["tools"]:
            key = tool["id"]
            title, enabled = a.tool_state(key, tool["name"])
            b = rect(tool["area"])
            x, t, bw, bh = b
            hot = self.hit(title, b, lambda k=key: a.choose(k), enabled)
            selected = enabled and key == a.tool
            if selected or hot:
                inset = 3
                c = wx.Colour(a.accent)
                p.box(
                    (x + inset, t + 2, bw - 2 * inset, bh - 4),
                    wx.Colour(c.Red(), c.Green(), c.Blue(), 41 if selected else 19),
                    11,
                    wx.Colour(c.Red(), c.Green(), c.Blue(), 75) if selected else None,
                )
            p.glyph(
                tool["icon"],
                x + bw / 2,
                t + bh / 2,
                min(21, bh - 10),
                a.accent if selected else TEXT if enabled else "#8c9092",
            )
        spec = a.ruler()
        if spec and not a.inspector:
            label, value, low, high, default, display = spec
            x, y, bw, bh = b = rect(L["ruler"])
            glass(self, b, 17)
            self.range_control(
                "Adjust " + label,
                (x + 15, y, bw - 30, bh),
                value,
                low,
                high,
                default,
                a.slide,
            )
            p.text(label, x + bw / 2 - 24, y + 15, 13)
            p.text(display, x + bw / 2 + 43, y + 15, 13, a.accent)
            for i in range(61):
                r = 7 if i % 10 == 0 else 5 if i % 5 == 0 else 3
                xx = x + 15 + (bw - 30) * i / 60
                p.line(
                    xx,
                    y + 36 - r,
                    xx,
                    y + 36 + r,
                    "#dedfe4" if i % 5 == 0 else "#999ba6",
                )
            xx = x + 15 + (bw - 30) * (value - low) / max(1, high - low)
            p.box((xx - 2, y + 26, 4, 20), a.accent, 2)
        a.overlay(self)

    def range_control(self, name, box, value, low, high, default, change, hit_box=None):
        """Register a continuous control with the same mouse and keyboard behavior as the ruler."""
        self.ranges[name] = (box, value, low, high, default, change)
        return (
            self.hit(name, hit_box or box, lambda: self.reset_range(name))
            or self.drag == name
        )

    def reset_range(self, name):
        _, _, _, _, default, change = self.ranges[name]
        change(default)
        self.a.finish()

    def on_panel(self, pt):
        panel = self.a.inspector
        return not self.a.quiet and panel and panel.bounds and inside(pt, panel.bounds)

    def find(self, pt):
        return next((k for k in reversed(self.hot) if inside(pt, self.hot[k][0])), None)

    def hover_at(self, pt):
        name = self.find(pt)
        if name != self.hover:
            self.hover = name
            self.SetCursor(wx.Cursor(wx.CURSOR_HAND if name else wx.CURSOR_ARROW))
            self.SetToolTip(name or "")
            self.Refresh()

    def release(self):
        drag, self.drag = self.drag, None
        if self.HasCapture():
            self.ReleaseMouse()
        if drag == "Compare":
            self.a.compare(False)
        elif self.drag_range:
            self.drag_range = None
            self.a.finish()
        elif drag == "canvas":
            self.a.up()

    def mouse(self, e):
        pt = tuple(self.ToDIP(e.Position))
        if e.LeftUp():
            self.release()
            return
        if e.GetWheelRotation():
            if self.on_panel(pt):
                self.a.inspector.scroll(
                    -round(42 * e.GetWheelRotation() / max(1, e.GetWheelDelta()))
                )
                self.Refresh()
                return
            self.a.wheel(
                pt, e.GetWheelRotation() / max(1, e.GetWheelDelta()), e.ShiftDown()
            )
            return
        if e.Moving():
            self.hover_at(pt)
            return
        if e.RightDown():
            if not self.on_panel(pt):
                self.a.context(pt)
            return
        name = self.find(pt)
        if e.LeftDown() or e.LeftDClick():
            self.SetFocus()
            self.focused = None
            if name == "Compare":
                self.a.compare(True)
                self.drag = name
            elif name in self.ranges:
                if e.LeftDClick():
                    self.reset_range(name)
                    return
                self.drag = name
                self.drag_range = self.ranges[name]
            elif name:
                if not e.LeftDClick():
                    self.hot[name][1]()
                return
            elif self.on_panel(pt):
                return
            elif self.a.ready() and self.a.down(pt, e.LeftDClick()):
                self.drag = "canvas"
            if self.drag and not self.HasCapture():
                self.CaptureMouse()
        if self.drag == "canvas" and e.Dragging():
            self.a.motion(pt)
        if self.drag_range and (e.LeftDown() or e.Dragging()):
            (x, _, w, _), _, low, high, _, change = self.drag_range
            change(round(low + max(0, min(1, (pt[0] - x) / w)) * (high - low)))

    def keyboard(self, e):
        keys = list(self.hot)
        if e.KeyCode == wx.WXK_TAB and keys:
            i = keys.index(self.focused) if self.focused in keys else -1
            self.focused = keys[(i + (-1 if e.ShiftDown() else 1)) % len(keys)]
            self.Refresh()
            return True
        if self.focused in keys:
            if e.KeyCode in (wx.WXK_RETURN, wx.WXK_SPACE):
                if self.focused == "Compare":
                    self.a.compare(not self.a.comparing)
                else:
                    self.hot[self.focused][1]()
                return True
            if self.focused in self.ranges and e.KeyCode in (
                wx.WXK_LEFT,
                wx.WXK_RIGHT,
            ):
                _, v, lo, hi, _, change = self.ranges[self.focused]
                change(max(lo, min(hi, v + (1 if e.KeyCode == wx.WXK_RIGHT else -1))))
                self.a.finish()
                return True
        return False


class Desktop(wx.Frame):
    """Shared shell. Hosts supply content and document-specific commands."""

    quiet = playing = comparing = closed = False
    message = ""
    side = None
    inspector = None
    accent = AMBER
    tool = None

    def __init__(self):
        super().__init__(None, title=self.brand)
        self.SetBackgroundColour(BG)
        mark = wx.Icon()
        mark.CopyFromBitmap(app_icon(64))
        self.SetIcon(mark)
        self.SetMinClientSize(self.FromDIP((780, 500)))
        screen = self.ToDIP(wx.GetClientDisplayRect().Size)
        self.SetClientSize(
            self.FromDIP((min(1376, screen.width - 50), min(862, screen.height - 90)))
        )
        self.Center()
        self.row = wx.BoxSizer(wx.HORIZONTAL)
        self.view = Surface(self)
        self.row.Add(self.view, 1, wx.EXPAND)
        self.SetSizer(self.row)
        self.Bind(wx.EVT_CHAR_HOOK, self.key)
        self.Bind(wx.EVT_CLOSE, self.close)
        self.timeout = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, lambda e: self.notify(""), self.timeout)
        self.SetDropTarget(Drop(self.ingest))
        self.Layout()

    def show_side(self, title):
        self.hide_side()
        self.quiet = False
        side = self.side = Column(self)
        self.row.Add(side, 0, wx.EXPAND)
        side.label(title, True)
        self.Layout()
        return side

    def hide_side(self):
        self.inspector = None
        self.finish()
        if self.side:
            old, self.side = self.side, None
            self.row.Detach(old)
            old.Hide()
            old.Destroy()
            self.Layout()
        self.view.SetFocus()
        self.refresh()

    def refresh(self):
        self.view.Refresh(False)

    def notify(self, msg):
        self.message = msg
        if msg:
            self.timeout.StartOnce(3000)
        self.refresh()

    def compare(self, held):
        self.comparing = held
        self.refresh()

    def clean(self):
        if self.side:
            self.hide_side()
        self.quiet = not self.quiet
        self.refresh()

    def key(self, e):
        code = e.KeyCode
        if code == wx.WXK_ESCAPE:
            if self.IsFullScreen():
                self.ShowFullScreen(False)
            elif self.side or (self.inspector and not self.quiet):
                self.hide_side()
            else:
                self.escape()
            return
        if (
            self.side
            and code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
            and hasattr(self.side, "apply")
        ):
            self.side.apply()
            return
        if self.side and self.side.IsDescendant(wx.Window.FindFocus() or self.view):
            e.Skip()
            return
        if (
            self.inspector
            and not self.quiet
            and code in (wx.WXK_PAGEUP, wx.WXK_PAGEDOWN)
        ):
            self.inspector.scroll(120 if code == wx.WXK_PAGEDOWN else -120)
            self.refresh()
            return
        if not self.quiet and self.view.keyboard(e):
            return
        key = chr(code).lower() if 32 <= code < 127 else code
        if e.CmdDown():
            fn = {
                "o": self.browse_folder if e.ShiftDown() else self.browse,
                "z": lambda: self.history(not e.ShiftDown()),
                "y": lambda: self.history(False),
                "e": self.export,
                "w": self.close_item,
            }.get(key)
            if fn:
                fn()
                return
        if key == "i" and self.ready():
            if self.inspector and not self.quiet:
                self.hide_side()
            else:
                self.settings()
            return
        if key == "h":
            self.clean()
            return
        if code == wx.WXK_F11:
            self.ShowFullScreen(not self.IsFullScreen())
            return
        if not self.shortcut(key, e):
            e.Skip()

    def close_item(self):
        self.Close()

    def escape(self):
        self.comparing = self.quiet = False
        self.refresh()

    def close(self, e):
        if e.CanVeto() and not self.confirm():
            e.Veto()
            return
        self.closed = True
        self.dispose()
        self.Destroy()

    def ruler(self):
        return None

    def navigable(self):
        return False

    def tool_state(self, key, title):
        return title, True

    def overlay(self, s):
        pass

    def footer(self, s):
        pass

    def welcome(self, s, x, y):
        pass

    def context(self, pt):
        self.more()

    def dispose(self):
        pass
