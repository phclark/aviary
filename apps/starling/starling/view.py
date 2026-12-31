"""Draw the native Starling workspace entirely from the editable project."""

import math

import numpy as np
import wx
from PIL import Image

from hobby.controls import inside, rect
from hobby.glass import Inspector, glass, scene

from .art import (
    ALERT,
    DIM,
    INK,
    LINE,
    TEXT,
    VIOLET,
    WELL,
    button,
    icon,
    meter,
    rail_button,
)
from .dsp import solo_tracks
from .edit import COMMAND
from .instruments import INSTRUMENTS
from .launcher import start
from .project import RATE, curve
from .typography import CanvasGraphics


def bar(beat):
    pulse = int(beat * 4)
    return f"{pulse // 16 + 1}.{pulse // 4 % 4 + 1}.{pulse % 4 + 1}"


def thin(data, width):
    if len(data) < 1:
        return np.zeros(1)
    w = min(max(1, int(width)), len(data))
    return np.maximum.reduceat(np.abs(data), np.arange(w) * len(data) // w)


class Workspace:
    def workspace_mouse(self, event):
        if event.LeftDown() or event.LeftDClick():
            pt = tuple(self.view.ToDIP(event.Position))
            if self.dismiss_press(pt, event.LeftDClick()):
                return
        self.surface_mouse(event)

    def hover_at(self, pt):
        s = self.view
        name = s.find(pt)
        tip = (
            getattr(s, "tips", {}).get(name, name)
            if name
            else next(
                (tip for box, tip in getattr(s, "disabled", ()) if inside(pt, box)), ""
            )
        )
        if name and "|" in tip:
            title, key = tip.split("|", 1)
            track = self.song.track(key)
            tip = title + " · " + (track.name if track else key)
        if s.hover != name or getattr(s, "last_tip", None) != tip:
            s.hover, s.last_tip = name, tip
            s.SetCursor(wx.Cursor(wx.CURSOR_HAND if name else wx.CURSOR_ARROW))
            s.SetToolTip(tip)
            s.Refresh()

    def picture(self, s):
        p = s.p
        p.g = CanvasGraphics(p.g)
        self.axis = None
        self.bounds = {}
        self.lane_points = []
        self.solo_ids = solo_tracks(self.song)
        s.disabled = []
        s.tips = {
            "Play": "Play  ·  Space",
            "Stop": "Return to playback start · Stop again to rewind",
            "Pause": "Pause playback",
            "Record": "Start or finish recording  ·  R",
            "Loop": "Loop the selected bars  ·  L",
            "Library": "Sound library  ·  B",
            "More": "Project, keyboard shortcuts and more",
            "Undo": f"Undo  ·  {COMMAND}Z",
            "Redo": f"Redo  ·  {COMMAND}Shift+Z",
            "Song": "Arrange tracks and clips",
            "Mix": "Balance tracks and master the song",
            "Patch": "Route inputs, effects and outputs",
            "Split at playhead": "Split the track at the playhead  ·  X",
            "Automation": "Show or hide automation  ·  A",
            "Outputs": "Speaker and headphone mixes",
            "Devices": "Connect audio and MIDI devices",
            "Add track": f"Add a track  ·  {COMMAND}T",
            "Track details": "Show or hide track details  ·  I",
            "Dismiss": "Close  ·  Esc",
            "Close panel": "Close details  ·  Esc",
        }
        self.small = s.w < 1030 or s.h < 620
        self.short = s.h < 680
        self.sync_details()
        self.x = rect(s.layout["dock"])[0] + s.layout["dock"]["w"] + 12
        self.right = s.w - (12 if self.small else 22)
        self.top = s.layout["header"]
        self.bottom = s.h - 56
        if not hasattr(self, "wash"):
            self.wash = Image.new("RGB", (100, 100), INK)
        scene(s, self.wash, (0, 0, s.w, s.h))
        p.box((0, 0, s.w, s.h), INK)
        g = p.g
        g.SetBrush(
            g.CreateRadialGradientBrush(
                s.w / 2,
                s.h / 2,
                s.w / 2,
                s.h * 0.42,
                s.w * 0.58,
                wx.Colour(37, 34, 66, 160),
                wx.Colour(10, 13, 24, 0),
            )
        )
        g.SetPen(wx.TRANSPARENT_PEN)
        g.DrawRectangle(0, 0, s.w, s.h)
        if not self.song.tracks:
            return
        if self.quiet:
            self.x = 14
            self.top = 50
            self.transport(s, (s.w - 322) / 2, 25)
            if self.audio.recording:
                p.text("Recording", s.w / 2 + 224, 25, 13, ALERT)
        focus = self.editor and (self.short or self.expanded)
        top = self.top
        if not focus:
            top = self.overview(s)
        if self.tool == "mix":
            self.mix_view(s, top)
        elif self.tool == "patch":
            self.patch_view(s, top)
        else:
            if self.editor:
                y, bottom = top, self.bottom
                if not focus:
                    y = bottom - self.dock_height()
                    self.timeline(s, top, y - 8)
                elif self.editor == "Instrument":
                    # Centre a focused instrument without stretching the keys.
                    margin = max(0, (bottom - y - self.dock_height() - 24) // 2)
                    y, bottom = y + margin, bottom - margin
                self.draw_editor(s, y, bottom)
            else:
                self.timeline(s, top, self.bottom)

    def draw_chrome(self):
        s = self.view
        p = s.p
        y = self.top / 2
        p.line(0, self.top, s.w, self.top, LINE)
        icon(p, "bird", 25, y, 26)
        p.text("Starling", 44, y, 17, TEXT, False)
        wide = s.w >= 1100
        compact = s.w < 1000
        button(
            s,
            "Library",
            119,
            y,
            92 if wide else 62,
            self.grid,
            "Library" if self.track else "Add",
            "layout-grid" if wide else "",
            tip="Sound library  ·  B" if self.track else "Add a track",
        )
        button(
            s,
            "More",
            216 if wide else 185,
            y,
            65 if wide else 40,
            self.more,
            "More" if wide else "",
            "" if wide else "ellipsis",
            outline=True,
            menu=wide,
        )
        w = 322 if compact else 476
        x = min((s.w - w) / 2, s.w - (160 if compact else 284) - w)
        height = 34
        glass(s, (x, y - height / 2, w, height), 11)
        self.transport(s, x, y, compact)
        if not compact:
            button(
                s,
                "Tempo",
                x + 321,
                y,
                85,
                self.set_tempo,
                str(self.song.bpm) + " BPM",
                tip="Change tempo",
                outline=False,
            )
            button(
                s,
                "Click",
                x + 407,
                y,
                65,
                self.toggle_click,
                "Click",
                on=self.audio.click,
                tip="Turn the metronome on or off",
                outline=False,
            )
        end = s.w - (48 if compact else 148)
        button(
            s,
            "Export song",
            end,
            y,
            35 if compact else 132,
            self.export,
            "" if compact else "Export song",
            "arrow-up-from-line",
            outline=True,
            enabled=bool(self.song.end),
        )
        for i, (name, key, fn, en) in enumerate(
            [
                (
                    "Redo",
                    "redo-2",
                    lambda: self.history(False),
                    self.can_redo() and self.can_restore_clip(False),
                ),
                (
                    "Undo",
                    "undo-2",
                    lambda: self.history(True),
                    self.can_undo() and self.can_restore_clip(True),
                ),
                (
                    "Compare",
                    "columns-2",
                    None,
                    bool(self.preview or self.song.finish or self.song.finish_gain),
                ),
            ]
        ):
            button(
                s,
                name,
                end - (i + 1) * (34 if compact else 43),
                y,
                32,
                fn,
                symbol=key,
                enabled=en,
            )
        self.blocked_header = [
            box
            for name, (box, _) in s.hot.items()
            if box[1] < self.top
            and name not in ("Stop", "Play", "Pause", "Record", "Compare")
        ]
        if self.panel == "Compose":
            for i, name in enumerate(("Redo", "Undo")):
                if name in s.hot:
                    self.blocked_header.remove(s.hot[name][0])
        for i, name in enumerate(("Redo", "Undo", "Compare")):
            if name not in s.hot:
                self.blocked_header.append(
                    (end - (i + 1) * (34 if compact else 43), y - 14, 32, 28)
                )
        if "Export song" not in s.hot:
            self.blocked_header.append((end, y - 14, 35 if compact else 132, 28))
        glass(s, rect(s.layout["dock"]), 14)
        for item in s.layout["tools"]:
            key = item["id"]
            active = (
                key == self.tool
                or key == "automation"
                and bool(self.automation)
                or key == "outputs"
                and self.audio.private_only
            )
            rail_button(
                s,
                item,
                lambda k=key: self.choose(k),
                active,
                bool(self.song.tracks) or key in ("song", "devices", "outputs"),
            )
        if self.inspector and self.track and self.tool == "song":
            self.inspector.draw(s, self.bounds.get("drawer", (0, self.bottom))[1] - 8)

    def transport(self, s, x, y, compact=True):
        p = s.p
        a = self.audio
        enabled = bool(self.song.tracks)
        button(s, "Stop", x + 4, y, 34, self.stop, symbol="stop")
        button(
            s,
            "Pause" if a.playing else "Play",
            x + 39,
            y,
            34,
            self.play,
            symbol="pause" if a.playing else "play",
            enabled=enabled,
        )
        button(s, "Record", x + 74, y, 34, self.record, on=a.recording, enabled=enabled)
        p.box((x + 84, y - 7, 14, 14), ALERT if enabled else LINE, 7)
        if a.armed:
            p.box((x + 81, y - 10, 20, 20), None, 10, TEXT if a.recording else ALERT)
        button(
            s,
            "Live inputs",
            x + 112,
            y,
            83,
            lambda: self.show_panel("Live inputs"),
            "Live " + str(len(a.live)) if a.live else "Live",
            menu=True,
            outline=False,
            tip="Manage live inputs and monitoring",
            on=bool(a.live),
        )
        if a.monitor_missing:
            p.box((x + 111, y - 14, 8, 8), ALERT, 4)
        button(
            s,
            "Position and tempo",
            x + 196,
            y,
            80,
            self.tempo_menu if compact else self.go_to_bar,
            bar(a.beat),
            menu=compact,
            outline=False,
            tip="Position, tempo and click" if compact else "Go to bar",
        )
        button(
            s,
            "Loop",
            x + 280,
            y,
            36,
            self.toggle_loop,
            symbol="loop",
            on=self.song.loop,
        )

    def footer(self, s):
        if not self.song.tracks and not self.panel:
            start(s)
        elif self.song.tracks:
            self.performance_strip(s)
        if self.panel:
            if self.quiet:
                self.blocked_header = []
            s.disabled.clear()
            s.hot = {
                k: v
                for k, v in s.hot.items()
                if k in ("Stop", "Play", "Pause", "Record", "Compare")
                or (self.panel == "Compose" and k in ("Undo", "Redo"))
            }
            s.ranges.clear()
            s.p.box((0, self.top, s.w, s.h - self.top), wx.Colour(3, 4, 12, 188))
            # Modal windows leave the transport available for auditioning.
            for box in self.blocked_header:
                s.p.box(box, wx.Colour(9, 12, 24, 150), 8)
            self.draw_panel(s)

    def performance_strip(self, s):
        t = self.track
        if not t:
            return
        p = s.p
        a = self.audio
        x = self.x
        y = (self.bottom + s.h) / 2 - 2
        end = self.right
        glass(s, (x, self.bottom + 3, end - x, s.h - self.bottom - 10), 15)
        compact = end - x < 950
        gap = 4 if compact else 7
        cursor = x + 7

        def control(name, width, action, label, **style):
            nonlocal cursor
            button(s, name, cursor, y, width, action, label, **style)
            cursor += width + gap

        control(
            "Pick track",
            96 if compact else 145,
            lambda: self.show_panel("Tracks"),
            t.name,
            menu=True,
            symbol="" if compact else t.kind,
            tip="Select a track · " + t.name,
        )
        control(
            "Monitor " + t.name,
            46 if compact else 62,
            lambda: self.live(t),
            "Live",
            on=t.id in a.live,
            enabled=t.kind != "Bus",
            tip="Hear this input through its effects",
        )
        control(
            "Arm " + t.name,
            46 if compact else 64,
            lambda: self.arm(t),
            "Arm",
            on=t.id in a.armed,
            enabled=t.kind != "Bus",
            tip="Include this track when recording",
        )
        if t.id in a.armed:
            p.box((cursor - gap - 10, y - 10, 7, 7), ALERT, 4)
        cursor += gap
        p.line(cursor - gap, y - 11, cursor - gap, y + 11, LINE)
        control(
            "Edit clip",
            48 if compact else 68,
            lambda: self.toggle_editor("Clip"),
            "Clip",
            on=self.editor in self.clip_views,
            enabled=t.kind != "Bus",
            tip="Buses have no clips"
            if t.kind == "Bus"
            else "Edit notes, steps or audio · Enter",
        )
        control(
            "Instrument",
            92 if compact else 110,
            lambda: self.toggle_editor("Instrument"),
            "Instrument",
            on=self.editor == "Instrument",
            enabled=t.kind in INSTRUMENTS,
            tip=("Play and shape " + t.sound)
            if t.kind in INSTRUMENTS
            else "Use a synth, kit or sampler track to open Instrument",
        )
        control(
            "Chain",
            65 if compact else 87,
            lambda: self.toggle_editor("Chain"),
            "Effects",
            on=self.editor == "Chain",
            tip="Edit the effects chain · " + str(len(t.effects)) + " effects",
        )
        start = cursor + gap
        details = 68 if compact else 105
        button(
            s,
            "Track details",
            end - details - 7,
            y,
            details,
            self.toggle_details,
            "Details",
            symbol="" if compact else "sliders-horizontal",
            on=bool(self.inspector),
        )
        targets = [r for r in self.song.tracks if r.id in a.armed]
        names = (
            targets[0].name
            + (" + " + str(len(targets) - 1) if len(targets) > 1 else "")
            if targets
            else ""
        )
        punch = f"Punch {a.punch[0] // 4 + 1:g}–{a.punch[1] / 4:g}" if a.punch else ""
        clock = f"{int(a.elapsed // RATE // 60)}:{int(a.elapsed // RATE % 60):02d}"
        if a.count:
            label = f"Count-in {math.ceil(a.count / self.song.spb)}"
        elif a.recording:
            label = clock if compact else f"Recording  {clock}"
        elif targets:
            label = (
                "Armed"
                if compact
                else "Add hits"
                if targets[0].kind == "Kit"
                else "New take"
            )
        else:
            label = "Record setup"
        warning = (
            "No monitor"
            if a.monitor_missing
            else "Dropout"
            if self.take_warning and a.recording
            else ""
        )
        if a.recording and a.punch and not a.count and not a.current:
            label = "Waiting" if a.beat < a.punch[0] or self.song.loop else "Punch done"
        stacked = compact and bool((punch and targets) or (a.recording and warning))
        top_line = label
        if punch:
            label = f"{label} · {punch}" if a.recording else punch
        elif targets and not compact and not a.recording:
            label += "   ·   " + (
                f"{self.song.loop_in / 4 + 1:g}–{self.song.loop_out / 4:g}"
                if self.song.loop
                else bar(a.beat)
            )
        width = end - details - 7 - gap * 2 - start
        # Reserve the timing readout. Track names may truncate, time must not.
        if targets and (not compact or (not punch and not a.count)):
            label += " · " + names
        if warning:
            label = (
                warning + " · " + clock + " · " + names if a.recording else "No monitor"
            )
        button(
            s,
            "Recording options",
            start,
            y,
            width,
            self.record_menu,
            "" if stacked else label,
            outline=True,
            h=36 if stacked else 28,
            menu=True,
            tip=label + " · " + names + " · Count-in, click, loop and punch",
            align_left=a.recording,
        )
        if stacked:
            p.text(
                top_line + " · " + names,
                start + 12,
                y - 8,
                11,
                TEXT,
                False,
                width=width - 32,
            )
            p.text(
                warning or punch, start + 12, y + 7, 11, ALERT, False, width=width - 32
            )
        if a.recording:
            p.box((start + 2, y - 6, 6, 12), ALERT, 3)

    def bars(self):
        return max(
            8,
            math.ceil(
                max(
                    self.song.end,
                    self.song.loop_out,
                    self.audio.beat + 1,
                    self.audio.punch[1] if self.audio.punch else 0,
                )
                / 16
            )
            * 4,
        )

    def overview(self, s):
        p = s.p
        w = self.right - self.x
        if self.inspector and not self.quiet and self.tool == "song":
            w -= 238 if s.w < 930 else 264
        if self.tool == "song" and not self.quiet:
            w -= 120
            cx = self.x + w + 8
            cy = self.top + (20 if self.small else 46)
            button(
                s,
                "Zoom out",
                cx,
                cy,
                30,
                lambda: self.zoom_to(0.5),
                "−",
                enabled=self.zoom > 1,
            )
            button(s, "Fit song", cx + 34, cy, 42, self.fit_song, "Fit")
            button(
                s,
                "Zoom in",
                cx + 80,
                cy,
                30,
                lambda: self.zoom_to(2),
                "+",
                enabled=self.zoom < 128,
            )
        if self.small:
            y, h = self.top + 20, 14
        else:
            h = 20 if self.song.end else 7
            y = self.top + 30 + h
            p.text(
                self.song.title,
                self.x + 5,
                self.top + 15,
                17,
                TEXT,
                False,
                width=305,
            )
        span = self.bars() * 4
        key = ("overview", self.doc.revision, span, int(w))
        if key not in self.peaks:
            vals = np.zeros(int(w) + 1)
            for t in self.song.tracks:
                for c in t.clips:
                    a = int(c.start * w / span)
                    b = min(int(c.end * w / span) + 1, len(vals))
                    if c.audio:
                        raw = self.audio_peaks(c, b - a)
                        vals[a : a + len(raw)] += raw
                    else:
                        for n in c.notes:
                            if not 0 <= n.start < c.length:
                                continue
                            i = int((c.start + n.start) * w / span)
                            vals[i : min(b, i + max(2, int(n.length * w / span)))] += (
                                n.velocity / 640
                            )
            self.peaks[key] = vals / max(0.25, max(vals))
        self.draw_wave(p, self.peaks[key], self.x, y, w, h - (1 if self.small else 3))
        xx = self.x + w * self.audio.beat / span
        p.line(xx, y - h, xx, y + h, TEXT)
        p.box((xx - 3, y - h, 6, 7), TEXT, 2)
        self.bounds["overview"] = (self.x, y - h, w, 2 * h)
        return y + h + 7

    def audio_peaks(self, c, w):
        w = max(1, int(w))
        key = (c.audio, c.offset, c.length, w, self.song.bpm)
        if key not in self.peaks:
            a = round(c.offset * self.song.spb)
            data = self.bank[c.audio][a : a + round(c.length * self.song.spb)]
            self.peaks[key] = thin(np.max(np.abs(data), axis=1), w)
        return self.peaks[key]

    def draw_wave(self, p, data, x, y, w, h, color=VIOLET):
        g = p.g
        g.SetPen(wx.Pen(color, 1))
        path = g.CreatePath()
        for i, value in enumerate(data):
            xx = x + i * w / len(data)
            a = max(0.4, min(float(value), 1) * h)
            path.MoveToPoint(xx, y - a)
            path.AddLineToPoint(xx, y + a)
        g.StrokePath(path)

    def quiet_track(self, t):
        return t.mute or (bool(self.solo_ids) and t.id not in self.solo_ids)

    def automated_control(self, s, t, name, x, y, w, scope):
        points = t.automation.get(name)
        if not points:
            return False
        value = curve(points, self.audio.beat, 0)
        if w < 165:
            # Narrow mixer channels still name both the lane and the override.
            s.p.text(name, x, y - 14, 11, DIM, False)
            y += 6
            label = f"Auto {value:.0f}"
        else:
            label = f"{name} · Auto {value:.0f}"
        button(
            s,
            f"{scope} automation {name}|{t.id}",
            x,
            y,
            w,
            lambda: self.control_menu(t, name),
            label,
            h=22 if w < 165 else 28,
            symbol="curve" if w >= 210 else "",
            menu=True,
            on=True,
            tip=f"{t.name} · {name} follows automation · Edit or switch to manual",
        )
        return True

    def ms(self, s, t, x, y, w, scope="track"):
        for i, (label, attr) in enumerate([("M", "mute"), ("S", "solo")]):
            button(
                s,
                f"{scope} {attr} {t.id}",
                x + i * 27,
                y,
                24,
                lambda k=attr: self.flip(t, k),
                label,
                on=getattr(t, attr),
                active_color=ALERT if attr == "mute" else "#7ce2d1",
                outline=True,
                h=24,
                tip=attr.title() + " · " + t.name,
            )
        meter(s.p, x + 56, y, w - 56, self.audio.graph.meters.get(t.id, 0))

    def timeline(self, s, top, bottom):
        p = s.p
        start = self.x + (211 if self.small else 242)
        end = self.right
        if self.inspector and not self.quiet:
            end -= 264 if s.w >= 930 else 238
        span = self.bars() * 4 / self.zoom
        self.origin = max(0, min(self.origin, self.bars() * 4 - span))
        scale = (end - start) / span
        xx = lambda b: start + (b - self.origin) * scale
        y = top + 47
        available = bottom - y
        fit = max(1, int(available / 38))
        rows = min(fit, max(8, math.ceil(available / 50)))
        rh = available / rows
        self.scroll = max(0, min(self.scroll, len(self.song.tracks) - rows))
        self.axis = (start, y, end, bottom, rh, scale)
        add_width = 59 if self.small else 89
        button(
            s,
            "Add track",
            self.x,
            top + 19,
            add_width,
            lambda: self.show_panel("Add track"),
            "+ Track" if self.small else "+ Add track",
        )
        button(
            s,
            "Browse clips",
            self.x + add_width + 4,
            top + 19,
            48,
            self.browse_clips,
            "Clips",
            enabled=bool(self.track.clips),
            tip="Choose a clip · Left and right arrows move between clips",
        )
        button(
            s,
            "Song sections",
            self.x + add_width + 56,
            top + 19,
            90,
            self.sections_menu,
            "Sections",
            menu=True,
        )
        p.g.PushState()
        p.g.Clip(start - 3, top, end - start + 8, bottom - top)
        if self.song.loop:
            x1, x2 = xx(self.song.loop_in), xx(self.song.loop_out)
            p.box((x1, top, x2 - x1, bottom - top), wx.Colour(166, 117, 255, 22), 5)
            p.box((x1, top, x2 - x1, 22), WELL, 6, VIOLET)
        if self.audio.punch:
            p1, p2 = map(xx, self.audio.punch)
            p.box(
                (p1, top + 23, p2 - p1, bottom - top - 23),
                wx.Colour(255, 85, 117, 28),
                2,
            )
            p.line(p1, top + 24, p2, top + 24, ALERT, 3)
            for edge in (p1, p2):
                p.line(edge, top + 24, edge, bottom, ALERT)
        for i, (beat, name) in enumerate(self.song.sections):
            next_at = (
                self.song.sections[i + 1][0]
                if i + 1 < len(self.song.sections)
                else self.bars() * 4
            )
            width = xx(next_at) - xx(beat)
            p.text(
                name, xx(beat) + width / 2, top + 11, 12, TEXT, width=max(4, width - 6)
            )
        if not self.song.sections and self.song.loop:
            p.text(
                "Loop", xx((self.song.loop_in + self.song.loop_out) / 2), top + 11, 12
            )
        div = next(
            (
                d
                for d in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024)
                if scale * 4 * d >= 44
            ),
            2048,
        )
        for n in range(0, self.bars(), div):
            x = xx(n * 4)
            if start - 1 <= x < end:
                p.text(n + 1, x + 6, y - 12, 11, DIM)
                p.line(x, y, x, bottom, "#282938")
        self.bounds["ruler"] = (start, top, end - start, y - top)
        self.rowcount = rows
        for i, t in enumerate(self.song.tracks[self.scroll : self.scroll + rows]):
            cy = y + (i + 0.5) * rh
            for j, c in enumerate(t.clips):
                x = xx(c.start)
                width = c.length * scale
                if x + width < start or x > end:
                    continue
                selected = self.selected == t.id and j == self.clip_index
                color = "#717487" if c.muted or self.quiet_track(t) else VIOLET
                if not selected and self.zoom == 1:
                    p.box(
                        (x + 0.5, cy - rh * 0.38, max(1, width - 1), rh * 0.76),
                        wx.Colour(165, 128, 235, 17),
                        3,
                        LINE,
                    )
                else:
                    p.box(
                        (x, cy - rh * 0.38, width, rh * 0.76),
                        wx.Colour(165, 128, 235, 31),
                        5,
                        TEXT if selected else LINE,
                    )
                if selected and width >= 16:
                    for edge in (x + 2, x + width - 2):
                        p.line(edge, cy - 7, edge, cy + 7, TEXT, 3)
                if c.audio:
                    self.draw_wave(
                        p,
                        self.audio_peaks(c, min(3000, width)),
                        x,
                        cy,
                        width,
                        rh * 0.41,
                        color,
                    )
                else:
                    for note in c.notes:
                        px = x + note.start * scale
                        if px > end or px < x or px >= x + width:
                            continue
                        level = cy + rh * 0.27 * np.clip((60 - note.pitch) / 18, -1, 1)
                        if t.kind == "Kit":
                            p.line(px, cy - 6, px, cy + 6, color)
                        else:
                            p.line(
                                px,
                                level,
                                min(x + width, px + max(1, note.length * scale)),
                                level,
                                color,
                                2,
                            )
            if t.id in self.audio.current:
                c = self.audio.current[t.id].clip
                p.box(
                    (xx(c.start), cy - rh * 0.39, c.length * scale, rh * 0.78),
                    wx.Colour(228, 59, 91, 90),
                    5,
                    ALERT,
                )
            if self.automation and t == self.track:
                pts = t.automation.get(self.automation, [])
                p.box((start, cy - rh / 2, end - start, rh), wx.Colour(21, 19, 38, 194))
                if not pts:
                    current = {"Level": t.gain, "Pan": t.pan, "Room": t.send}.get(
                        self.automation, t.params.get(self.automation, 0)
                    )
                    line_y = cy + rh * (0.42 - 0.84 * self.normal(current))
                    p.line(start, line_y, end, line_y, VIOLET, 2)
                    p.box((start + 7, cy - 11, 144, 22), INK, 6)
                    p.text("Click to add a point", start + 79, cy, 12, TEXT)
                prev = None
                for index, (tm, v) in enumerate(pts):
                    a = (xx(tm), cy + rh * (0.42 - 0.84 * self.normal(v)))
                    self.lane_points.append((*a, index))
                    if prev:
                        p.line(*prev, *a, TEXT, 2)
                    p.box((a[0] - 4, a[1] - 4, 8, 8), VIOLET, 4, TEXT)
                    prev = a
        px = xx(self.audio.beat)
        p.line(px, y, px, bottom, ALERT if self.audio.recording else TEXT, 2)
        p.g.PopState()
        for i, t in enumerate(self.song.tracks[self.scroll : self.scroll + rows]):
            cy = y + (i + 0.5) * rh
            p.line(self.x, cy - rh / 2, end, cy - rh / 2, LINE)
            if t == self.track:
                p.box(
                    (self.x, cy - rh / 2 + 2, start - self.x - 4, rh - 4),
                    WELL,
                    8,
                    "#885fb9",
                )
            options = f"Track options {i}"
            button(
                s,
                options,
                self.x + 1,
                cy,
                25,
                lambda track=t: self.track_options(track),
                symbol="ellipsis" if t == self.track or s.hover == options else t.kind,
                tip=t.name + " · Track options",
                h=30,
                outline=t == self.track,
            )
            mx = start - (97 if self.small else 109)
            lane = self.automation and t == self.track
            reserved = (
                66
                if t.id in self.audio.live
                else 50
                if t.id in self.audio.armed
                else 32
            )
            p.text(
                t.name,
                self.x + 31,
                cy - 10 if lane else cy,
                12,
                DIM if self.quiet_track(t) else TEXT,
                False,
                width=mx - self.x - reserved - 3,
            )
            if lane:
                button(
                    s,
                    "Automation parameter",
                    self.x + 29,
                    cy + 9,
                    mx - self.x - 32,
                    self.lane_menu,
                    self.automation,
                    menu=True,
                    h=18,
                    on=True,
                )
            if t.id in self.audio.live:
                button(
                    s,
                    f"Stop monitoring {i}",
                    mx - 38,
                    cy - 9 if lane else cy,
                    19,
                    lambda track=t: self.live(track),
                    symbol="ear",
                    h=18,
                    tip="Turn off Live · " + t.name,
                )
            if t.id in self.audio.armed:
                ly = cy - 9 if lane else cy
                button(
                    s,
                    f"Disarm {i}",
                    mx - 19,
                    ly,
                    18,
                    lambda track=t: self.arm(track),
                    h=18,
                    tip="Disarm · " + t.name,
                )
                p.box((mx - 15, ly - 5, 10, 10), None, 5, ALERT)
            self.ms(s, t, mx, cy, start - mx - 5)
        if len(self.song.tracks) > rows:
            step = rows * rh / len(self.song.tracks)
            p.box((start - 4, y + self.scroll * step, 3, rows * step), DIM, 1)

    def settings(self):
        if not self.track:
            return
        self.quiet = False
        if self.editor and (getattr(self, "short", False) or self.expanded):
            self.open_editor("")
        self.return_tool = None
        self.tool = "song"
        self.restore_details = False
        self.inspector = self.make_inspector()
        self.refresh()

    def make_inspector(self):
        return Inspector(
            "Details",
            "sliders-horizontal",
            [],
            self.controls,
            self.reset_track,
        )

    def controls(self, panel):
        t = self.track
        if not t:
            return

        def line(title, fn, menu=True):
            panel.custom(
                40,
                lambda y, h: button(
                    panel.s,
                    title,
                    panel.x,
                    y + h / 2,
                    panel.width,
                    fn,
                    title,
                    menu=menu,
                    outline=True,
                ),
            )

        if t.kind in ("Audio", "External"):
            line(
                (t.source.split("  ·  ")[0] if t.source else "Choose input") + "…",
                lambda: self.show_panel("Devices"),
                False,
            )
            panel.custom(
                24,
                lambda y, h: meter(
                    panel.s.p,
                    panel.x,
                    y + h / 2,
                    panel.width,
                    self.audio.meters.get(t.id, 0),
                ),
            )
        for name, key, lo, hi, default, suffix in [
            ("Level", "gain", -60, 6, -6, " dB"),
            ("Pan", "pan", -100, 100, 0, ""),
            ("Room", "send", 0, 100, 0, "%"),
        ]:
            if t.automation.get(name):
                panel.custom(
                    40,
                    lambda y, h, n=name: self.automated_control(
                        panel.s, t, n, panel.x, y + h / 2, panel.width, "Details"
                    ),
                )
                continue
            value = getattr(t, key)
            panel.slider(
                name,
                value,
                lo,
                hi,
                default,
                lambda v, k=key: self.change(t, k, v),
                f"{value:g}" + suffix,
            )
        dest = self.song.track(t.bus)
        line(
            "Output  ·  " + (dest.name if dest else "Main"), lambda: self.output_menu(t)
        )
        line("Sound and presets", self.sound_menu)
        line("Track options", self.track_menu)
