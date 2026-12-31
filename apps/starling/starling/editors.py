"""Docked editors and mixer surfaces."""

import math
from copy import deepcopy

import numpy as np
import wx

from hobby.glass import glass
from hobby.glass import track as slider

from .art import DIM, INK, LINE, TEXT, VIOLET, button
from .instruments import INSTRUMENTS, PADS
from .project import Note


def value_bar(s, name, x, y, w, val, lo, hi, default, fn, caption=None):
    s.p.text(name.split("|")[0], x, y - 10, 12, TEXT, False, width=w - 42)
    s.p.text(
        caption if caption is not None else f"{val:g}", x + w - 19, y - 10, 11, VIOLET
    )
    hot = s.range_control(
        name, (x, y - 1, w, 18), val, lo, hi, default, fn, (x - 3, y - 21, w + 6, 40)
    )
    slider(s, x, y + 8, w, val, lo, hi, hot)


class Editors:
    def tap(self, pitch):
        if not self.devices.outputs and (self.editor != "Instrument" or self.panel):
            self.restore_listening()
            if not self.devices.outputs:
                self.notify("Press Play to choose an output and hear notes")
                return
        a = self.audio
        key = self.selected
        if not self.note(key, pitch, True):
            return
        wx.CallLater(
            300,
            lambda: (
                self.note(key, pitch, False)
                if not self.closed and self.audio is a
                else None
            ),
        )

    def dock_height(self):
        if self.editor == "Instrument":
            height = 214 if self.side_by_side() else 296
            return height + 30 if self.track.kind == "Sampler" else height
        # Reserve enough height for all twelve note names without clipping the note labels.
        return 362 if self.editor == "Notes" else 300

    def side_by_side(self):
        return self.right - self.x >= 1080 and self.track.kind in (
            "Synth",
            "Kit",
            "Sampler",
        )

    def draw_editor(self, s, y, bottom):
        p = s.p
        t = self.track
        x = self.x
        end = self.right
        self.bounds["drawer"] = (x, y, end - x, bottom - y - 6)
        glass(s, self.bounds["drawer"], 14)
        title = (
            "Clip"
            if self.editor in self.clip_views
            else "Effects"
            if self.editor == "Chain"
            else "Instrument"
        )
        cy = y + 22
        compact = end - x <= 840
        p.text(t.name, x + 15, cy, 13, VIOLET, False, width=82 if compact else 112)
        p.text(title, x + (104 if compact else 140), cy, 13, TEXT, False)
        if self.editor in ("Notes", "Steps", "Audio", "Takes"):
            tabs = ["Audio"] if self.clip.audio else ["Notes"]
            if t.kind == "Kit":
                tabs.append("Steps")
            if t.takes:
                tabs.append("Takes")
            left = x + (143 if compact else 186)
            for i, tab in enumerate(tabs):
                button(
                    s,
                    tab,
                    left + i * 63,
                    cy,
                    60,
                    lambda k=tab: self.open_editor(k),
                    f"Takes {len(t.takes)}" if tab == "Takes" else tab,
                    on=tab == self.editor,
                )
            if self.editor == "Notes" and t.kind != "Kit":
                button(
                    s, "Compose", left + len(tabs) * 63, cy, 73, self.compose, "Chords…"
                )
        options = end - (141 if self.short else 182)
        meter_width = min(106, options - x - 414)
        self.ms(s, t, options - meter_width - 7, cy, meter_width, "drawer")
        button(
            s, "Editor options", options, cy, 91, self.editor_menu, "Options", menu=True
        )
        if not self.short:
            button(
                s,
                "Expand editor",
                end - 86,
                cy,
                36,
                self.expand,
                symbol="shrink" if self.expanded else "expand",
                outline=True,
                tip="Restore drawer" if self.expanded else "Expand drawer",
            )
        button(
            s,
            "Close drawer",
            end - 45,
            cy,
            34,
            lambda: self.open_editor(""),
            symbol="x",
            outline=True,
            tip="Close " + title + " · Esc",
        )
        p.line(x + 10, y + 43, end - 10, y + 43, LINE)
        left = x + 17
        top = y + 54
        b = bottom - 19
        r = end - 18
        w = r - left
        if self.editor == "Instrument":
            inst = INSTRUMENTS.get(t.kind)
            if not inst:
                return
            button(
                s,
                "Browse sounds",
                left,
                top + 16,
                166,
                self.grid,
                t.sound + "…",
                tip="Library · Browse presets for " + t.name,
                outline=True,
            )
            button(
                s,
                "Keyboard performance",
                left + 178,
                top + 16,
                138,
                self.performance,
                "Keys on · Esc" if self.keyboard else "Play keys · K",
                on=self.keyboard,
                tip="Play with A W S E D F T G Y H U J K",
            )
            button(
                s,
                "MIDI Learn",
                left + 330,
                top + 16,
                107,
                self.learn_menu,
                "MIDI Learn",
            )
            button(
                s,
                "Save preset",
                r - 118,
                top + 16,
                118,
                self.save_preset,
                "Save preset",
            )
            if inst.draw:
                inst.draw(self, s, t, (left, top + 40, w, b - top - 40))
                return
            split = self.side_by_side()
            cols = 2 if inst.editor == "pads" else 3
            controls = w / 2 if split else w
            for i, k in enumerate(inst.controls):
                if self.automated_control(
                    s,
                    t,
                    k,
                    left + 6 + i % cols * controls / cols,
                    top + 63 + 44 * (i // cols),
                    controls / cols - 24,
                    "Instrument",
                ):
                    continue
                value_bar(
                    s,
                    k,
                    left + 6 + i % cols * controls / cols,
                    top + 63 + 44 * (i // cols),
                    controls / cols - 24,
                    t.params.get(k, 0),
                    0,
                    127 if k == "Root" else 100,
                    inst.presets[t.sound][i],
                    lambda v, k=k: self.change(t.params, k, v),
                )
            wave_x = left
            wave_w = controls - 20 if split else w
            keytop = top + (164 if inst.editor == "wave" else 135)
            if split:
                left += controls
                w -= controls
                keytop = top + 44
                b = min(b, keytop + 112)
            else:
                b = min(b, keytop + 110)
            self.bounds["edit"] = (left, keytop, w, b - keytop)
            if inst.editor == "pads":
                for i, (pitch, name) in enumerate(PADS.items()):
                    button(
                        s,
                        name,
                        left + i * w / 6 + 2,
                        (b + keytop) / 2,
                        w / 6 - 4,
                        lambda n=pitch: self.tap(n),
                        name,
                        outline=True,
                        h=b - keytop,
                    )
            else:
                if inst.editor == "wave" and t.sample:
                    data = self.bank[t.sample]
                    if t.sample not in self.peaks:
                        from .view import thin

                        self.peaks[t.sample] = thin(np.max(abs(data), axis=1), 1024)
                    self.draw_wave(
                        p, self.peaks[t.sample], wave_x, top + 142, wave_w, 15
                    )
                    for k in ("Start", "End"):
                        pos = wave_x + wave_w * t.params[k] / 100
                        p.line(pos, top + 127, pos, top + 157, TEXT, 2)
                self.key_boxes = []
                held = set(self.held.values())
                for black in (False, True):
                    count = 0
                    for i in range(24):
                        sharp = i % 12 in (1, 3, 6, 8, 10)
                        px = left + count * w / 14
                        if not sharp:
                            count += 1
                        if sharp != black:
                            continue
                        box = (
                            (px - w / 48, keytop, w / 24, (b - keytop) * 0.60)
                            if sharp
                            else (px + 1, keytop, w / 14 - 2, b - keytop)
                        )
                        pitch = (self.octave + 1) * 12 + i
                        self.key_boxes.append((box, pitch))
                        active = (t.id, pitch) in held
                        color = "#202231" if sharp else "#e2e1ea"
                        p.box(
                            box, VIOLET if active else color, 4, INK if sharp else None
                        )
                        if self.keyboard and i < len(self.piano_keys):
                            p.text(
                                self.piano_keys[i],
                                box[0] + box[2] / 2,
                                box[1] + box[3] - 12,
                                12,
                                TEXT if sharp and not active else INK,
                            )
                        elif i % 12 == 0:
                            p.text(
                                f"C{self.octave + i // 12}",
                                px + w / 28,
                                b - 12,
                                11,
                                LINE,
                            )
            return
        if self.editor == "Chain":
            effects = t.effects
            button(
                s,
                "Add effect",
                left,
                top + 16,
                124,
                self.effect_menu,
                "+ Effect",
                outline=True,
            )
            button(
                s,
                "Effect packs",
                left + 133,
                top + 16,
                127,
                self.pack_menu,
                "Packs   ⌄",
                outline=True,
            )
            button(
                s,
                "Open Patch",
                r - 143,
                top + 16,
                143,
                lambda: self.choose("patch"),
                "Open in Patch",
            )
            if effects:
                self.step = min(self.step, len(effects) - 1)
                e = effects[self.step]
                button(
                    s,
                    "Insert routing",
                    left + 265,
                    top + 16,
                    128,
                    lambda: self.route_fx(e),
                    ("Path " + e.branch if e.branch else "Serial") + "  \u2304",
                    outline=True,
                )
                if any(f.branch for f in effects):
                    button(
                        s,
                        "Parallel blend",
                        left + 400,
                        top + 16,
                        min(142, w - 545),
                        lambda: self.blend_fx(t),
                        f"B {t.blend:g}%",
                    )
            if not effects:
                p.text(
                    "Choose an effect or a pack to shape this track.",
                    left + w / 2,
                    (top + b) / 2,
                    14,
                    DIM,
                )
                return
            self.step = min(self.step, len(effects) - 1)
            page = max(1, int(w // 134))
            start = (self.step // page) * page
            for i, e in enumerate(effects[start : start + page]):
                button(
                    s,
                    "Select effect " + str(start + i + 1),
                    left + i * w / page,
                    top + 65,
                    w / page - 10,
                    lambda j=start + i: self.set_step(j),
                    ("○ " if e.bypass else "")
                    + (e.branch + " " if e.branch else "")
                    + e.name,
                    on=start + i == self.step,
                    outline=True,
                    h=39,
                )
            e = effects[self.step]
            if e.plugin:
                button(
                    s,
                    "Plug-in editor",
                    left,
                    top + 117,
                    175,
                    lambda: self.plugin_ui(e),
                    "Plug-in editor",
                    outline=True,
                )
            else:
                value_bar(
                    s,
                    "Amount",
                    left + 5,
                    top + 117,
                    w * 0.4,
                    e.amount,
                    0,
                    100,
                    40,
                    lambda v: self.change(e, "amount", v),
                )
            value_bar(
                s,
                "Wet mix  ·  parallel",
                left + w * 0.48,
                top + 117,
                w * 0.48,
                e.wet,
                0,
                100,
                100,
                lambda v: self.change(e, "wet", v),
            )
            for i, (label, fn) in enumerate(
                [
                    ("Bypass", lambda: self.flip(e, "bypass")),
                    ("Move left", lambda: self.move_fx(-1)),
                    ("Move right", lambda: self.move_fx(1)),
                    ("Remove", lambda: self.edit(lambda: effects.remove(e))),
                    (
                        "Select…",
                        lambda: self.menu(
                            [
                                (f"{j + 1}. {fx.name}", lambda j=j: self.set_step(j))
                                for j, fx in enumerate(effects)
                            ]
                        ),
                    ),
                ]
            ):
                button(
                    s,
                    label,
                    left + i * w / 5,
                    b - 19,
                    w / 5 - 7,
                    fn,
                    label,
                    on=i == 0 and e.bypass,
                    outline=True,
                )
            return
        c = self.clip
        if not c:
            audio = t.kind == "Audio"
            p.text(
                "No clip selected" if t.clips else "No clip yet",
                left + w / 2,
                (top + b) / 2 - 39,
                16,
                TEXT,
            )
            p.text(
                "Arm and record a take, or import an audio file."
                if audio
                else "Create a clip at the playhead to start composing.",
                left + w / 2,
                (top + b) / 2 - 8,
                13,
                DIM,
            )
            if t.clips:
                button(
                    s,
                    "Open existing clip",
                    left + w / 2 - 171,
                    (top + b) / 2 + 34,
                    160,
                    self.clip_editor,
                    "Open existing clip",
                )
            button(
                s,
                "Import audio" if audio else "Create clip",
                left + w / 2 + (11 if t.clips else -80),
                (top + b) / 2 + 34,
                160,
                self.browse if audio else self.new_clip,
                "Import audio…" if audio else "New clip",
                outline=True,
            )
            return
        if self.editor == "Takes":
            takes = t.takes
            if not takes:
                p.text(
                    "Loop record to collect takes.",
                    left + w / 2,
                    (top + b) / 2,
                    14,
                    DIM,
                )
                return
            self.step = min(self.step, len(takes) - 1)
            button(
                s,
                "Take selection",
                left,
                top + 17,
                138,
                lambda: self.menu(
                    [
                        (f"Take {j + 1}", lambda j=j: self.set_step(j))
                        for j in range(len(takes))
                    ]
                ),
                f"Take {self.step + 1} of {len(takes)} ⌄",
                outline=True,
            )
            button(
                s,
                "Listen",
                left + 152,
                top + 17,
                104,
                self.listen_take,
                "Stop" if self.listening is not None else "Listen",
                on=self.listening is not None,
                outline=True,
            )
            p.text(
                "Drag to select a phrase",
                left + 274,
                top + 17,
                12,
                DIM,
                False,
                width=w - 428,
            )
            use = "Use phrase" if self.selection else "Use full take"
            button(
                s,
                use,
                r - 142,
                top + 17,
                140,
                self.use_take,
                use,
                on=True,
            )
            c = takes[self.step]
            self.bounds["edit"] = (left, top + 50, w, b - top - 54)
            self.wave_editor(s, c)
            return
        if self.editor == "Audio":
            button(
                s,
                "Trim to selection",
                left,
                top + 16,
                128,
                self.trim,
                "Trim selection",
                outline=True,
            )
            button(
                s,
                "Convert to sampler",
                left + 138,
                top + 16,
                131,
                self.to_sampler,
                "To sampler",
            )
            for i, (label, key, low, high) in enumerate(
                [
                    ("Gain", "gain", -48, 12),
                    ("Fade in · ms", "fade_in", 0, 2000),
                    ("Fade out · ms", "fade_out", 0, 2000),
                ]
            ):
                k = 1000 if i else 1
                value_bar(
                    s,
                    label,
                    left + 8 + i * w / 3,
                    b - 20,
                    w / 3 - 28,
                    getattr(c, key) * k,
                    low,
                    high,
                    0,
                    lambda v, k=k, key=key: self.change(c, key, v / k),
                )
            self.bounds["edit"] = (left, top + 44, w, b - top - 94)
            self.wave_editor(s, c)
            return
        gutter = 98 if self.editor == "Steps" else 85
        left += gutter
        w = r - left
        self.step = min(self.step, max(0, math.ceil(c.length / 4) - 1))
        button(
            s,
            "Previous bar",
            left - 86,
            top + 12,
            28,
            lambda: self.set_step(max(0, self.step - 1)),
            symbol="chevron-left",
        )
        p.text(str(int(c.start // 4 + self.step + 1)), left - 43, top + 12, 12)
        extend = (self.step + 1) * 4 >= c.length
        button(
            s,
            "Add bar" if extend else "Next bar",
            left - 30,
            top + 12,
            28,
            self.next_bar,
            symbol="plus" if extend else "chevron-right",
        )
        rows = self.pitch_rows()
        if self.editor == "Notes":
            self.pitch = min(self.pitch, 128 - rows)
            pitches = [n.pitch for n in c.notes if 0 <= n.start < c.length]
            below = any(pitch < self.pitch for pitch in pitches)
            above = any(pitch >= self.pitch + rows for pitch in pitches)
            for offset, step, active, label in [
                (228, -1, below, "below"),
                (114, 1, above, "above"),
            ]:
                button(
                    s,
                    "Octave " + ("up" if step == 1 else "down"),
                    r - offset,
                    top + 12,
                    110,
                    lambda step=step: self.octave_by(step),
                    ("Notes " + label)
                    if active
                    else ("Octave +" if step == 1 else "Octave −"),
                    on=active,
                    h=25,
                    enabled=self.pitch < 128 - rows if step == 1 else self.pitch > 0,
                )
            button(
                s,
                "Browse notes",
                left + 7,
                top + 12,
                101,
                self.browse_events,
                "Notes list",
                h=25,
                enabled=bool(pitches),
                tip="Choose a note with the arrow keys",
            )
            if not pitches:
                p.text(
                    "Click to add a note",
                    left + 117,
                    top + 12,
                    12,
                    DIM,
                    False,
                    width=w - 351,
                )
        else:
            for i in range(4):
                p.text(i + 1, left + i * w / 4 + 10, top + 12, 11, DIM)
        y = top + (41 if self.editor == "Notes" else 31)
        h = (b - y - 43) / rows
        self.bounds["edit"] = (left, y, w, h * rows)
        for i in range(rows):
            pitch = self.row_pitch(i)
            label = (
                PADS.get(pitch, "")
                if self.editor == "Steps"
                else self.pitch_name(pitch)
            )
            yy = y + h * i
            if h >= 20:
                button(
                    s,
                    "Play " + label,
                    left - gutter,
                    yy + h / 2,
                    gutter - 7,
                    lambda k=pitch: self.tap(k),
                    label,
                    h=h,
                    outline=False,
                )
            else:
                p.text(label, left - 51, yy + h / 2, 11, DIM)
            if self.editor == "Steps":
                for j in range(16):
                    p.box(
                        (left + j * w / 16 + 1, yy + 1, w / 16 - 4, h - 3),
                        "#27293b" if j % 4 else "#37324b",
                        4,
                        "#595870",
                    )
            else:
                if self.scale_note(pitch):
                    p.box((left, yy, w, h), "#1e1e30")
                p.line(left, yy, r, yy, LINE)
        if self.editor == "Notes":
            for j in range(4):
                p.text(str(j + 1), left + j * w / 4 + 6, y - 8, 10, DIM, False)
            for j in range(17):
                p.line(
                    left + j * w / 16,
                    y,
                    left + j * w / 16,
                    b - 43,
                    "#48495d" if j % 4 == 0 else "#272a3a",
                )
        for note in c.notes:
            if not 0 <= note.start < c.length:
                continue
            row = (
                self.pitch + rows - 1 - note.pitch
                if self.editor == "Notes"
                else list(PADS).index(note.pitch)
                if note.pitch in PADS
                else -1
            )
            when = note.start - self.step * 4
            if row < 0 or row >= rows or when >= 4 or when + note.length <= 0:
                continue
            a = max(0, when)
            px = left + w * a / 4
            width = max(4, (min(4, when + note.length) - a) * w / 4 - 2)
            p.box(
                (px + 1, y + row * h + 1, width, max(3, h - 3)),
                VIOLET,
                3,
                TEXT if self.selection_note is note else None,
            )
        pos = self.audio.beat - c.start - self.step * 4
        if 0 <= pos <= 4:
            p.line(left + w * pos / 4, y, left + w * pos / 4, b - 43, TEXT)
        if self.selection_note:
            n = self.selection_note
            value_bar(
                s,
                "Velocity",
                left,
                b - 17,
                w * 0.32,
                n.velocity,
                1,
                127,
                96,
                lambda v: self.change(n, "velocity", v),
            )
            value_bar(
                s,
                "Length · 16ths",
                left + w * 0.4,
                b - 17,
                w * 0.3,
                round(n.length * 4),
                1,
                64,
                1,
                lambda v: self.change(n, "length", v * 0.25),
            )
        button(
            s, "Quantize", r - 117, b - 20, 112, self.quantize, "Quantize", outline=True
        )

    def expand(self):
        self.expanded = not self.expanded
        self.sync_details()
        self.refresh()

    def next_bar(self):
        c = self.clip
        if (self.step + 1) * 4 >= c.length:
            self.edit(lambda: setattr(c, "length", (self.step + 2) * 4))
        self.set_step(self.step + 1)

    def set_step(self, i):
        self.stop_listening()
        self.selection_note = None
        self.step = i
        self.selection = None
        self.refresh()

    def route_fx(self, effect):
        self.menu(
            [
                (label, lambda k=key: self.edit(lambda: setattr(effect, "branch", k)))
                for label, key in [
                    ("Serial", ""),
                    ("Parallel A", "A"),
                    ("Parallel B", "B"),
                ]
            ]
        )

    def blend_fx(self, track):
        self.number(
            "Parallel balance (% B)",
            track.blend,
            0,
            100,
            lambda v: self.edit(lambda: setattr(track, "blend", v)),
        )

    def move_fx(self, step):
        effects = self.track.effects
        j = self.step + step
        if 0 <= j < len(effects):
            self.edit(lambda: effects.insert(j, effects.pop(self.step)))
            self.set_step(j)

    def editor_menu(self):
        t = self.track
        if self.editor == "Chain":
            return self.menu(
                [
                    ("Add effect…", self.effect_menu),
                    ("Effect packs…", self.pack_menu),
                    ("Open in Patch", lambda: self.choose("patch")),
                ]
            )
        items = []
        if self.editor == "Instrument":
            items += [
                ("Library…", self.grid),
                ("Save preset…", self.save_preset),
                ("MIDI Learn…", self.learn_menu),
            ]
            items += [
                ("Octave up", lambda: self.octave_by(1)),
                ("Octave down", lambda: self.octave_by(-1)),
            ]
        if self.editor in self.clip_views:
            if self.clip:
                return self.clip_menu(drawer=True)
            if t.kind == "Audio":
                items.append(("Import audio…", self.browse))
            else:
                items.append(("New clip at playhead", self.new_clip))
        self.menu(items)

    def note_at(self, u, v):
        pitch = self.row_pitch(min(self.pitch_rows() - 1, int(v * self.pitch_rows())))
        at = self.step * 4 + u * 4
        existing = next(
            (
                n
                for n in self.clip.notes
                if n.pitch == pitch
                and 0 <= n.start <= at < min(self.clip.length, n.start + n.length)
            ),
            None,
        )
        return pitch, at, existing

    def note_menu(self, pt):
        x, y, w, h = self.bounds["edit"]
        _, _, self.selection_note = self.note_at((pt[0] - x) / w, (pt[1] - y) / h)
        self.refresh()
        items = (
            [("Delete note   Del", self.delete_selection)]
            if self.selection_note
            else []
        )
        self.menu(items + [("Quantize clip…", self.quantize)])

    def octave_by(self, n):
        self.octave = max(0, min(7, self.octave + n))
        self.pitch = max(0, min(128 - self.pitch_rows(), self.pitch + n * 12))
        self.refresh()

    def pitch_rows(self):
        if self.editor == "Steps":
            return len(PADS)
        return 24 if self.expanded and not self.short else 12

    def row_pitch(self, i):
        return (
            list(PADS)[i]
            if self.editor == "Steps"
            else self.pitch + self.pitch_rows() - 1 - i
        )

    def pitch_name(self, pitch):
        return ("C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B")[
            pitch % 12
        ] + str(pitch // 12 - 1)

    def scale_note(self, p):
        return (p - self.song.key) % 12 in (
            (0, 2, 3, 5, 7, 8, 10) if self.song.minor else (0, 2, 4, 5, 7, 9, 11)
        )

    def compose(self):
        if not self.clip or self.clip.audio:
            return self.notify("Select a note clip first")
        self.show_panel("Compose")

    def find_chord_bar(self):
        # Start at the chosen bar, skipping music already placed there.
        at = self.chord_start
        for n in sorted(self.clip.notes, key=lambda n: n.start):
            if not 0 <= n.start < self.clip.length or n.start + n.length <= at:
                continue
            if n.start >= at + 4:
                break
            at = 4 * math.ceil(min(self.clip.length, n.start + n.length) / 4)
        self.chord_at = at

    def chord(self, degree, keep):
        notes = [p for p in range(60 + self.song.key, 96) if self.scale_note(p)]
        pitches = notes[degree : degree + 5 : 2]
        for n in pitches:
            self.tap(n)
        if keep:
            c = self.clip
            at = self.chord_at
            if at + 4 > c.length and any(
                c.end <= other.start < c.start + at + 4
                for other in self.track.clips
                if other is not c
            ):
                return self.notify("Move the next clip to make space for another bar")

            def place():
                c.length = max(c.length, at + 4)
                c.notes.extend(Note(at, k, 4) for k in pitches)

            self.edit(place)
            self.step = int(at // 4)
            self.find_chord_bar()
            self.pitch = min(pitches[0], 128 - self.pitch_rows())
            self.refresh()

    def harmonize(self):
        src = self.clip

        def add():
            t = type(self.track)("Harmony")
            c = type(src)(src.start, src.length)
            for note in src.notes:
                if not 0 <= note.start < src.length:
                    continue
                options = [p for p in range(note.pitch + 1, 128) if self.scale_note(p)]
                if len(options) >= 2:
                    c.notes.append(
                        Note(note.start, options[1], note.length, note.velocity)
                    )
            t.clips.append(c)
            self.song.tracks.append(t)

        self.edit(add)
        self.dismiss()

    def quantize(self):
        def apply(v):
            def change():
                for n in self.clip.notes:
                    if not 0 <= n.start < self.clip.length:
                        continue
                    n.start = max(
                        0,
                        min(
                            self.clip.length - 0.01,
                            n.start + (round(n.start * 4) / 4 - n.start) * v / 100,
                        ),
                    )

            self.edit(change)

        self.number("Strength % · 1/16 grid", 50, 0, 100, apply)

    def wave_editor(self, s, c):
        x, y, w, h = self.bounds["edit"]
        if c.audio:
            self.draw_wave(s.p, self.audio_peaks(c, w), x, y + h / 2, w, h * 0.48)
        else:
            for n in c.notes:
                s.p.box(
                    (
                        x + w * n.start / c.length,
                        y + h * 0.5 + (60 - n.pitch),
                        w * n.length / c.length,
                        4,
                    ),
                    VIOLET,
                    1,
                )
        if self.selection:
            a, b = sorted(self.selection)
            s.p.box(
                (x + a * w, y, (b - a) * w, h), wx.Colour(185, 131, 255, 60), 4, TEXT
            )

        playhead = (self.audio.beat - c.start) / c.length
        if 0 <= playhead <= 1:
            s.p.line(x + playhead * w, y, x + playhead * w, y + h, TEXT, 2)

    def listen_take(self):
        if self.listening is not None:
            return self.stop_listening()
        if self.audio.recording:
            return self.notify("Finish recording first")
        if not self.listen_through(self.listen_take):
            return
        song = deepcopy(self.song)
        track = song.track(self.selected)
        c = track.takes[self.step]
        a, b = sorted(self.selection or [0, 1])
        if (b - a) * c.length < 0.01:
            return self.notify("Choose a longer phrase")
        song.loop_in, song.loop_out = c.start + a * c.length, c.start + b * c.length
        song.loop = True
        track.paste_take(c, song.loop_in, song.loop_out)
        self.listening = self.audio.beat
        self.audio.stop(False)
        self.audio.publish(song)
        self.audio.seek(song.loop_in)
        self.audio.play()
        self.refresh()

    def stop_listening(self):
        if self.listening is None:
            return
        beat, self.listening = self.listening, None
        self.audio.stop(False)
        self.audio.publish(self.song)
        self.audio.seek(beat)
        self.refresh()

    def trim(self):
        if not self.selection:
            return self.notify("Drag across the waveform first")
        c = self.clip
        a, b = sorted(self.selection)
        part = c.slice(c.start + a * c.length, c.start + b * c.length)
        if part:
            part.id = c.id
            self.edit(
                lambda: self.track.clips.__setitem__(self.track.clips.index(c), part)
            )
        self.selection = None

    def use_take(self):
        c = self.track.takes[self.step]
        a, b = sorted(self.selection or [0, 1])
        self.edit(
            lambda: self.track.paste_take(
                c, c.start + a * c.length, c.start + b * c.length
            )
        )
        self.selection = None

    def edit_down(self, pt, double):
        x, y, w, h = self.bounds["edit"]
        u, v = (pt[0] - x) / w, (pt[1] - y) / h
        if self.editor == "Instrument":
            if self.track.kind == "Kit" or INSTRUMENTS[self.track.kind].draw:
                return False
            from hobby.controls import inside

            pitch = next(
                (n for b, n in reversed(self.key_boxes) if inside(pt, b)), None
            )
            if pitch is None:
                return False
            if self.note(self.selected, pitch, True):
                self.hold_key = (self.selected, pitch)
                return True
            return False
        if self.editor in ("Takes", "Audio"):
            self.stop_listening()
            self.gesture = ("slice", u)
            self.selection = (u, u)
            return True
        c = self.clip
        pitch, at, existing = self.note_at(u, v)
        if existing:
            if double or self.editor == "Steps":
                self.edit(lambda: c.notes.remove(existing))
                self.selection_note = None
                return False
            self.selection_note = existing
            self.gesture = ("note", existing, u, v, existing.start, pitch)
        else:
            n = Note(math.floor(at * 4) / 4, pitch)
            if n.start >= c.length:
                return False
            self.edit(lambda: c.notes.append(n), True)
            self.selection_note = n
            self.gesture = ("length", n)
        self.tap(pitch)
        self.refresh()
        return True

    def edit_motion(self, pt):
        x, y, w, h = self.bounds["edit"]
        u = max(0, min(1, (pt[0] - x) / w))
        kind, *args = self.gesture
        if kind == "slice":
            self.selection = (args[0], u)
            self.refresh()
        elif kind == "length":
            n = args[0]
            self.change(
                n, "length", max(0.25, self.step * 4 + round(u * 16) / 4 - n.start)
            )
        elif kind == "note":
            n, u0, v0, start, pitch = args

            def move():
                n.start = max(
                    0, min(self.clip.length - 0.01, start + round((u - u0) * 16) / 4)
                )
                n.pitch = max(
                    0,
                    min(127, pitch - round(((pt[1] - y) / h - v0) * self.pitch_rows())),
                )

            self.edit(move, True)
