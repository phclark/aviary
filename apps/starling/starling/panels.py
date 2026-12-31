"""Task panels, device assignment, mixer and routing."""

import math

import mido
import wx

from hobby.glass import glass

from .art import ALERT, DIM, INK, LINE, TEXT, VIOLET, WELL, button, icon, meter
from .dsp import PACKS
from .editors import value_bar
from .instruments import INSTRUMENTS
from .launcher import example_list
from .listening import device_choices
from .project import curve


class Panels:
    def draw_panel(self, s):
        p = s.p
        w = min(s.w - 82, 660)
        name = self.panel
        h = min(
            s.h - self.top - 26, 472 if name not in ("Record", "MIDI Learn") else 232
        )
        if name in ("Exported", "Update"):
            w, h = 460, 196
        if name == "Example songs":
            w, h = min(w, 496), min(h, 340)
        if name == "Devices":
            w = 630 if self.track and self.track.kind == "External" else 548
            if not self.track or self.track.kind == "Bus":
                h = min(h, 303)
            elif self.track.kind != "External":
                h = min(h, 400)
        if name == "Add track":
            h = min(h, 394)
        x = (s.w - w) / 2
        y = self.top + (s.h - self.top - h) / 2
        self.panel_box = (x, y, w, h)
        glass(s, self.panel_box, 18)
        p.text("Chords" if name == "Compose" else name, x + 22, y + 25, 17, TEXT, False)
        button(s, "Dismiss", x + w - 49, y + 25, 36, self.dismiss, symbol="x")
        p.line(x + 17, y + 50, x + w - 17, y + 50, LINE)
        self.form = (x + 23, y + 56, w - 46, h - 72)
        left, top, width, height = self.form
        if name == "Example songs":
            example_list(s, left, top + 8, width, height - 12)
            return
        end = left + width
        bottom = top + height
        t = self.track
        a = self.audio
        if name == "Keyboard shortcuts":
            from .edit import COMMAND

            entries = [
                ("Play or stop", "Space"),
                ("Record", "R"),
                ("Loop", "L"),
                ("Add track", COMMAND + "T"),
                ("Edit clip", "Enter"),
                ("Split", "X"),
                ("Duplicate clip", COMMAND + "D"),
                ("Computer keys", "K"),
                ("Library", "B"),
                ("Automation", "A"),
                ("Track details", "I"),
                ("Hide controls", "H"),
                ("Close current view", "Esc"),
                ("Undo", COMMAND + "Z"),
                ("Redo", COMMAND + "Shift+Z"),
                ("Save", COMMAND + "S"),
                ("Save as", COMMAND + "Shift+S"),
                ("Export", COMMAND + "E"),
                ("Clip or note list", COMMAND + "G"),
                ("Select previous / next", "← / →"),
            ]
            for i, (label, shortcut) in enumerate(entries):
                px = left + (i // 10) * width / 2
                cy = top + (i % 10 + 0.5) * height / 10
                p.text(label, px + 6, cy, 13, TEXT, False)
                p.text(shortcut, px + width / 2 - 63, cy, 13, VIOLET)
            return
        if name == "Add track":
            choices = [
                ("Synth", "Synthesizer", "Play keys and shape a sound"),
                ("Kit", "Drum kit", "Tap pads or draw steps"),
                ("Sampler", "Sampler", "Play a recording across keys"),
                ("Audio", "Audio input", "Guitar, voice or line"),
                ("File", "Import", "Audio file or MIDI"),
                ("Plugin", "Plug-in", "Installed instrument"),
                ("External", "External MIDI", "Send notes and listen to a return"),
                ("Bus", "Bus", "Group tracks and effects"),
            ]
            for i, (kind, title, detail) in enumerate(choices):
                px = left + i % 2 * (width / 2 + 4)
                py = top + 10 + i // 2 * height / 4
                b = (px, py, width / 2 - 8, height / 4 - 12)
                hot = s.hit("Add " + title, b, lambda key=kind: self.add(key))
                p.box(b, WELL if hot else "#191d2a", 11, VIOLET if hot else LINE)
                icon(
                    p,
                    kind if kind != "File" else "folder-open",
                    px + 23,
                    py + b[3] / 2,
                    20,
                    VIOLET,
                )
                p.text(title, px + 46, py + b[3] / 2 - 10, 14, TEXT, False)
                p.text(detail, px + 46, py + b[3] / 2 + 11, 12, DIM, False)
        elif name == "Devices":
            self.devices_panel(s)
        elif name == "Outputs":
            self.outputs_panel(s)
        elif name in ("Live inputs", "Tracks"):
            rows = [
                r
                for r in self.song.tracks
                if name == "Tracks" or r == t or r.id in a.live
            ]
            for i, r in enumerate(self.pages(s, rows)):
                cy = top + 26 + i * 47
                icon(p, r.kind, left + 10, cy)
                button(
                    s,
                    "Choose " + r.id,
                    left + 31,
                    cy,
                    136,
                    lambda r=r: self.choose_track(r),
                    r.name,
                    align_left=True,
                    on=t == r,
                    tip="Select " + r.name,
                )
                if name == "Tracks":
                    self.ms(s, r, left + 189, cy, 122)
                else:
                    p.text(r.sound, left + 183, cy, 12, DIM, False, width=95)
                    meter(p, left + 286, cy, 46, a.graph.meters.get(r.id, 0))
                button(
                    s,
                    "Live " + r.id,
                    end - 270,
                    cy,
                    62,
                    lambda r=r: self.live(r),
                    "Live",
                    tip="Monitor " + r.name + " through effects",
                    on=r.id in a.live,
                    outline=True,
                    enabled=r.kind != "Bus",
                )
                if r.kind not in ("Bus", "External", "Plugin"):
                    p.text("Hear in", end - 195, cy, 12, DIM, False)
                    for j, route in enumerate(("Mix", "Phones")):
                        button(
                            s,
                            route + " " + r.id,
                            end - 133 + j * 60,
                            cy,
                            56 if not j else 73,
                            lambda r=r, phones=bool(j): self.route_live(r, phones),
                            route,
                            on=(r.id in a.private) == bool(j),
                            tip=r.name
                            + (" · Headphones only" if j else " · Follow the mix"),
                        )
            if name == "Live inputs":
                label = " + ".join(
                    k
                    for k in self.devices.outputs
                    if k not in a.muted
                    and not (k == "Main" and a.private_only)
                    and not (k == "Headphones" and a.monitor_missing)
                )
                p.text(
                    "Listening outputs   ·   " + (label or "None"),
                    left,
                    bottom - 76,
                    12,
                    DIM,
                    False,
                )
                p.text(
                    "Phones only uses track effects and skips shared sends.",
                    left,
                    bottom - 52,
                    12,
                    DIM,
                    False,
                )
                button(
                    s,
                    "Headphones only",
                    left,
                    bottom - 18,
                    150,
                    self.head_only,
                    "Headphones only",
                    on=a.private_only,
                    outline=True,
                )
                button(
                    s,
                    "All Live off",
                    end - 153,
                    bottom - 18,
                    153,
                    self.live_off,
                    "Turn all Live off",
                    outline=True,
                )
        elif name == "Record":
            p.text("Record " + t.name + "?", left, top + 23, 17, TEXT, False, width=370)
            meter(p, end - 173, top + 23, 164, a.meters.get(t.id, 0))
            source = (
                (t.source or "Choose input")
                if t.kind == "Audio"
                else t.midi_source or "Playing keys and MIDI"
            )
            missing = t.kind == "Audio" and t.source not in self.devices.inputs
            if t.kind == "Audio":
                button(
                    s,
                    "Recording input",
                    left,
                    top + 56,
                    width,
                    lambda: self.device_menu("Input"),
                    "Choose input" if missing else source,
                    menu=True,
                )
            else:
                p.text(source, left, top + 56, 13, DIM, False, width=width)
            desc = (
                "Add hits"
                if t.kind == "Kit"
                else "New take · "
                + ("Dry input" if t.kind == "Audio" else "Notes and expression")
            )
            p.text(
                desc + "   ·   Earlier takes kept", left, top + 86, 13, VIOLET, False
            )
            button(s, "Cancel", end - 244, bottom - 20, 89, self.dismiss, "Cancel")
            button(
                s,
                "Arm and record",
                end - 146,
                bottom - 20,
                146,
                self.record,
                "Arm & record",
                on=not missing,
                enabled=not missing,
                tip="Choose an input first" if missing else "Start recording",
            )
        elif name == "Library":
            inst = INSTRUMENTS.get(t.kind)
            rows = (
                [("Instrument", n, None) for n in (inst.presets if inst else [])]
                + [("Effect pack", n, None) for n in PACKS]
                + [
                    ("Track", path.stem, path)
                    for path in sorted((self.root / "Presets").glob("*.starling"))
                ]
            )
            previous = None
            for i, (kind, label, path) in enumerate(self.pages(s, rows)):
                cy = top + 25 + i * 47
                if kind != previous:
                    group = {
                        "Instrument": "Instruments",
                        "Effect pack": "Effect packs",
                        "Track": "My presets",
                    }[kind]
                    p.text(group, left, cy, 12, DIM, False)
                previous = kind
                fn = (
                    (lambda path=path: self.use_preset(path))
                    if path
                    else (lambda k=label: self.try_preset(k))
                    if kind == "Instrument"
                    else (lambda k=label: self.insert_pack(k))
                )
                button(
                    s,
                    kind + label,
                    left + 125,
                    cy,
                    width - 127,
                    fn,
                    label
                    + (
                        "   ·   " + ("Insert" if kind == "Effect pack" else "New track")
                        if kind != "Instrument"
                        else ""
                    ),
                    on=kind == "Instrument" and t.sound == label,
                    tip=("Preview " if kind == "Instrument" else "Add ") + label,
                    outline=True,
                )
            p.text(
                (
                    "Preview on " + t.name + "  ·  Keep to apply"
                    if inst
                    else "Insert a pack on " + t.name + " or add a saved track."
                ),
                left,
                bottom - 54,
                12,
                DIM,
                False,
                width=width - 90,
            )
            if not inst:
                return
            button(
                s,
                "Compare",
                end - 235,
                bottom - 18,
                108,
                None,
                "Compare",
                outline=True,
                enabled=self.preview is not None,
            )
            button(
                s,
                "Keep sound",
                end - 115,
                bottom - 18,
                115,
                self.keep,
                "Keep",
                on=True,
                enabled=self.preview is not None,
            )
        elif name == "MIDI Learn":
            p.text(
                "Waiting for a control   ·   " + self.learn_target,
                left,
                top + 32,
                15,
                VIOLET,
                False,
            )
            p.text(
                "Move a knob or press a key on an enabled controller.",
                left,
                top + 68,
                13,
                TEXT,
                False,
            )
            button(
                s,
                "Cancel learn",
                end - 102,
                bottom - 20,
                102,
                self.dismiss,
                "Cancel",
                outline=True,
            )
        elif name == "Update":
            self.update_panel(s, left, top, end, bottom)
        elif name == "Recover":
            if not self.recoveries:
                p.text("No interrupted projects found.", left, top + 39, 14, DIM, False)
            for i, path in enumerate(self.pages(s, self.recoveries)):
                button(
                    s,
                    "Recover " + str(i),
                    left,
                    top + 30 + 47 * i,
                    width - 113,
                    lambda p=path: self.recover(p),
                    self.recovery_names[path],
                    outline=True,
                )
                button(
                    s,
                    "Discard " + str(i),
                    end - 105,
                    top + 30 + 47 * i,
                    105,
                    lambda p=path: self.discard_recovery(p),
                    "Discard…",
                    outline=True,
                )
            button(
                s,
                "Open saved",
                end - 140,
                bottom - 18,
                140,
                self.browse,
                "Open saved",
                outline=True,
            )
        elif name == "Compose":
            p.text("Scale guide", left, top + 27, 13, DIM, False)
            button(
                s,
                "Key",
                left + 132,
                top + 27,
                96,
                self.scale_menu,
                self.pitch_name(self.song.key + 60)[:-1] + "  ⌄",
                outline=True,
            )
            button(
                s,
                "Major or minor",
                left + 235,
                top + 27,
                121,
                lambda: self.flip(self.song, "minor"),
                "Minor" if self.song.minor else "Major",
                outline=True,
            )
            p.text(
                "Each + adds a full bar and advances to the next.",
                left,
                top + 87,
                14,
                TEXT,
                False,
            )
            p.text(
                f"Add · bar {int((self.clip.start + self.chord_at) // 4 + 1)}",
                left,
                top + 173,
                13,
                DIM,
                False,
            )
            p.text("Preview", left, top + 135, 13, DIM, False)
            for j in range(7):
                label = (
                    ["i", "ii°", "III", "iv", "v", "VI", "VII"]
                    if self.song.minor
                    else ["I", "ii", "iii", "IV", "V", "vi", "vii°"]
                )[j]
                button(
                    s,
                    "Preview " + label,
                    left + 130 + j * (width - 130) / 7,
                    top + 135,
                    (width - 130) / 7 - 6,
                    lambda i=j: self.chord(i, False),
                    label,
                    outline=True,
                )
                button(
                    s,
                    "Place " + label,
                    left + 130 + j * (width - 130) / 7,
                    top + 173,
                    (width - 130) / 7 - 6,
                    lambda i=j: self.chord(i, True),
                    "+",
                    on=True,
                )
            p.text(
                "Add a third above the current clip on a new editable track.",
                left,
                bottom - 92,
                13,
                DIM,
                False,
            )
            button(
                s,
                "Harmonize",
                left,
                bottom - 44,
                180,
                self.harmonize,
                "Add harmony",
                on=True,
            )
        elif name == "Exported":
            p.text(
                self.exported_path.name, left, top + 24, 15, TEXT, False, width=width
            )
            button(
                s,
                "Show in folder",
                left,
                bottom - 22,
                170,
                lambda: wx.LaunchDefaultApplication(str(self.exported_path.parent)),
                "Show in folder",
            )
            button(s, "Done", end - 95, bottom - 22, 95, self.dismiss, "Done", on=True)
        elif name == "Export song":
            button(
                s,
                "Whole song",
                left,
                top + 27,
                154,
                lambda: self.option("export_loop", False),
                "Whole song",
                on=not self.export_loop,
            )
            button(
                s,
                "Loop export",
                left + 162,
                top + 27,
                151,
                lambda: self.option("export_loop", True),
                "Loop",
                on=self.export_loop,
            )
            secs = (
                (self.song.loop_out - self.song.loop_in) * 60 / self.song.bpm
                if self.export_loop
                else self.song.end * 60 / self.song.bpm + self.tail
            )
            p.text(
                f"{int(secs // 60)}:{int(secs % 60):02d}   ·   WAV   ·   Stereo   ·   24 bit   ·   48 kHz",
                left,
                top + 93,
                16,
                TEXT,
                False,
            )
            value_bar(
                s,
                "Tail · seconds",
                left,
                top + 147,
                width,
                self.tail,
                0,
                15,
                3,
                lambda v: self.option("tail", v),
            )
            states = [
                r.name + " " + ("solo" if r.solo else "muted")
                for r in self.song.tracks
                if r.solo or r.mute
            ]
            p.text(
                "Mastering   ·   "
                + ("On" if self.song.finish or self.song.finish_gain else "Off"),
                left,
                top + 205,
                13,
                VIOLET,
                False,
            )
            p.text(
                "   ·   ".join(states) or "Main mix · No click or live inputs",
                left,
                top + 239,
                12,
                DIM,
                False,
                width=width,
            )
            button(
                s,
                "Check peak",
                end - 119,
                top + 205,
                119,
                self.check_peak,
                "Check peak",
            )
            if self.export_peak is not None:
                peak = self.export_peak
                message = f"{20 * math.log10(peak):+.1f} dBFS" if peak else "Silent"
                p.text(
                    ("Clips · " if peak > 1 else "Peak · ") + message,
                    end - 220,
                    top + 205,
                    13,
                    ALERT if peak > 1 else TEXT,
                )
            button(
                s,
                "Export MIDI",
                left,
                bottom - 21,
                145,
                lambda: self.write_file(True),
                "Export MIDI…",
                outline=True,
            )
            button(
                s,
                "Write file",
                end - 160,
                bottom - 21,
                160,
                self.write_file,
                "Export song…",
                on=True,
            )
        elif name == "Mastering":
            p.text("Main    /    Soft saturation", left, top + 40, 16, TEXT, False)
            button(
                s,
                "Analyze mix",
                end - 152,
                top + 40,
                152,
                self.analyze_mix,
                "Analyze mix",
                outline=True,
            )
            meter(p, left, top + 98, width, self.audio.graph.main_peak)
            value_bar(
                s,
                "Gain",
                left,
                top + 170,
                width * 0.45,
                self.master_gain,
                -12,
                12,
                0,
                self.set_master_gain,
                f"{self.master_gain:+g} dB",
            )
            value_bar(
                s,
                "Saturation",
                left + width * 0.53,
                top + 170,
                width * 0.47,
                self.master_amount,
                0,
                100,
                0,
                self.set_master,
            )
            if self.study:
                study = self.study
                status = (
                    f"Suggested  {study.gain:+g} dB / {study.suggested}     ·     Peak  {20 * math.log10(study.peak):+.1f} dBFS"
                    f"     ·     RMS  {20 * math.log10(study.before):+.1f} dB     ·     Level matched"
                )
            else:
                status = (
                    "Analyze the song for a suggestion and a level-matched comparison."
                )
            p.text(status, left, top + 232, 13, DIM, False, width=width)
            button(
                s,
                "Compare",
                left,
                bottom - 28,
                160,
                None,
                "Hold for original",
                outline=True,
            )
            button(
                s,
                "Keep mastering",
                end - 161,
                bottom - 28,
                161,
                self.accept_master,
                "Keep mastering",
                on=True,
            )

    def option(self, key, value):
        if key in ("tail", "export_loop"):
            self.export_peak = None
        setattr(self, key, value)
        self.refresh()

    def pages(self, s, rows):
        x, y, w, h = self.form
        count = max(1, int((h - 101) / 47))
        self.page = min(self.page, max(0, (len(rows) - 1) // count))
        if len(rows) > count:
            for i, delta in enumerate((-1, 1)):
                button(
                    s,
                    "Page " + str(i),
                    x + w / 2 - 47 + 50 * i,
                    y + h - 18,
                    44,
                    lambda d=delta: self.option("page", max(0, self.page + d)),
                    symbol="chevron-left" if i == 0 else "chevron-right",
                    outline=True,
                )
        return rows[self.page * count : (self.page + 1) * count]

    def choose_track(self, t):
        self.dismiss()
        self.select(t)
        self.reveal()

    def scale_menu(self):
        self.menu(
            [
                (
                    self.pitch_name(i + 60)[:-1],
                    lambda j=i: self.edit(lambda: setattr(self.song, "key", j)),
                )
                for i in range(12)
            ]
        )

    def live_off(self):
        for k in list(self.audio.live):
            self.audio.monitor(k, False)
        self.refresh()

    def route_live(self, t, phones):
        if (t.id in self.audio.private) != phones:
            self.isolate(t)

    def isolate(self, t):
        a = self.audio
        if t.id in a.private:
            if t.id in a.live and not self.warn_mic():
                return
            a.private.remove(t.id)
        elif not self.available_phones():
            return
        else:
            try:
                a.validate(self.song, a.private | {t.id})
            except ValueError as exc:
                return self.notify(str(exc))
            a.private.add(t.id)
        self.refresh()

    def available_phones(self):
        if "Headphones" not in self.devices.outputs or self.audio.monitor_missing:
            self.notify("Connect and resume headphones first")
            return False
        return True

    def head_only(self):
        if self.audio.private_only:
            if self.audio.live and not self.warn_mic():
                return
        elif not self.available_phones():
            return
        self.audio.private_only = not self.audio.private_only
        self.refresh()

    def outputs_panel(self, s):
        x, y, w, h = self.form
        a = self.audio
        p = s.p
        button(
            s,
            "Headphones only",
            x + w - 229,
            y - 31,
            184,
            self.head_only,
            ("✓ " if a.private_only else "") + "Headphones only",
            on=a.private_only,
        )
        p.line(x + w / 2, y + 5, x + w / 2, y + h - 48, LINE)
        for i, key in enumerate(("Main", "Headphones")):
            left = x + i * (w / 2 + 15)
            width = w / 2 - 16
            port = self.devices.outputs.get(key)
            icon(p, "headphones" if i else "volume-2", left + 11, y + 21)
            p.text(
                "Headphones" if i else "Speakers", left + 32, y + 21, 15, TEXT, False
            )
            button(
                s,
                "Assign " + key,
                left,
                y + 57,
                width,
                lambda k=key: self.device_menu(k),
                (port.name if port else "Choose output") + "  ⌄",
                outline=True,
            )
            if i and a.monitor_missing:
                p.text("Listening paused", left, y + 106, 14, ALERT, False)
                p.text(
                    "Resume when the device is ready.", left, y + 141, 12, DIM, False
                )
                button(
                    s,
                    "Resume listening",
                    left,
                    y + 188,
                    184,
                    lambda: self.devices.call("resume"),
                    "Resume listening",
                    on=True,
                    enabled=bool(port),
                )
                if a.private_only:
                    button(
                        s,
                        "Unmute Speakers",
                        left,
                        y + 237,
                        184,
                        self.head_only,
                        "Unmute Speakers",
                        outline=True,
                    )
                continue
            level = "head_level" if i else "main_level"
            click = "head_click" if i else "main_click"
            value_bar(
                s,
                "Level|" + key,
                left,
                y + 110,
                width - 83,
                getattr(a, level),
                -60,
                0,
                -6,
                lambda v, k=level: self.set_monitor(k, v),
            )
            muted = key in a.muted or not i and a.private_only
            button(
                s,
                "Mute " + key,
                left + width - 74,
                y + 108,
                73,
                lambda k=key: self.mute_monitor(k),
                "Muted" if muted else "Mute",
                on=muted,
                outline=True,
                enabled=bool(i or not a.private_only),
            )
            button(
                s,
                "Click " + key,
                left,
                y + 155,
                115,
                lambda k=click: self.set_monitor(k, not getattr(a, k)),
                "Click",
                on=getattr(a, click),
                outline=True,
            )
            if i:
                for j, label in enumerate(("Main mix", "Custom mix")):
                    button(
                        s,
                        label,
                        left + j * (width / 2 + 2),
                        y + 198,
                        width / 2 - 2,
                        lambda value=bool(j): self.set_monitor("custom", value),
                        label,
                        on=a.custom == bool(j),
                    )
                if a.custom:
                    button(
                        s,
                        "Adjust track",
                        left,
                        y + 235,
                        width,
                        self.trim_menu,
                        "Track and return levels…",
                        outline=True,
                    )
                    if self.track:
                        value_bar(
                            s,
                            self.track.name + "|cue",
                            left,
                            y + 280,
                            width,
                            a.song.cue.get(self.selected, 0),
                            -60,
                            12,
                            0,
                            lambda v: self.change(self.song.cue, self.selected, v),
                        )
            else:
                p.text("Follows Main mix", left, y + 201, 13, DIM, False)
                value_bar(
                    s,
                    "Click level · dB",
                    left,
                    y + 260,
                    width,
                    a.click_gain,
                    -60,
                    0,
                    -15,
                    lambda v: self.set_monitor("click_gain", v),
                )
        p.text("Listening changes stay out of exports", x, y + h - 16, 12, DIM, False)

    def set_monitor(self, k, v):
        setattr(self.audio, k, v)
        self.refresh()

    def mute_monitor(self, key):
        muted = self.audio.muted
        if key in muted:
            if key == "Main" and self.audio.live and not self.warn_mic():
                return
            muted.remove(key)
        else:
            muted.add(key)
        self.refresh()

    def trim_menu(self):
        def adjust(label, key):
            self.number(
                label + " · Headphones dB",
                self.song.cue.get(key, 0),
                -60,
                12,
                lambda v: self.edit(lambda: self.song.cue.update({key: v})),
            )

        self.menu(
            [
                (
                    label + f"    {self.song.cue.get(key, 0):g} dB",
                    lambda n=label, k=key: adjust(n, k),
                )
                for label, key in [(t.name, t.id) for t in self.song.tracks]
                + [("Room", "room")]
            ]
        )

    def devices_panel(self, s):
        x, y, w, h = self.form
        p = s.p
        t = self.track
        d = self.devices
        a = self.audio

        def status(port, name):
            return (
                f"{port.errors} dropouts   ·   {name}" if port and port.errors else name
            )

        pitch = min(1, (h - 52) / 333) if t and t.kind == "External" else 1

        def row(cy, label, value, fn, menu=True):
            cy = y + (cy - y) * pitch
            p.text(label, x, cy, 13, TEXT, False)
            button(
                s,
                "Configure " + label,
                x + 160,
                cy,
                w - 160,
                fn,
                value,
                menu=menu,
                tip=label + " · " + value,
            )

        p.text("This computer", x, y + 11, 13, VIOLET, False)
        for i, k in enumerate(("Main", "Headphones")):
            port = d.outputs.get(k)
            row(
                y + 43 + i * 35,
                k,
                status(port, port.name) if port else "Choose output",
                lambda key=k: self.device_menu(key),
            )
        row(
            y + 113,
            "MIDI inputs",
            ", ".join(d.midi_in) or "Enable controller",
            self.midi_menu,
        )
        row(
            y + 148,
            "Record offset",
            f"{a.offset_ms:g} ms…",
            lambda: self.number(
                "Record offset · ms",
                a.offset_ms,
                -250,
                250,
                lambda v: self.set_monitor("offset_ms", v),
            ),
            menu=False,
        )

        p.line(x, y + 176 * pitch, x + w, y + 176 * pitch, LINE)
        if t and t.kind != "Bus":
            p.text(t.name + " · Input", x, y + 196 * pitch, 13, VIOLET, False, width=w)
            if t.kind in ("Audio", "External"):
                row(
                    y + 228,
                    "Audio input",
                    status(d.inputs.get(t.source), t.source or "Choose input"),
                    lambda: self.device_menu("Input"),
                )
                row(
                    y + 263,
                    "Audio channels",
                    f"Input {t.audio_channel} · Mono"
                    if t.audio_channel
                    else "Stereo 1–2",
                    self.channels,
                )
                if t.kind == "External":
                    row(
                        y + 298,
                        "MIDI output",
                        t.midi_out or "Choose hardware",
                        self.hardware_menu,
                    )
            if t.kind != "Audio":
                row(
                    y + (333 if t.kind == "External" else 228),
                    "Playing input",
                    t.midi_source or "All enabled",
                    lambda: self.menu(
                        [
                            (
                                k or "All enabled",
                                lambda v=k: self.edit(
                                    lambda: setattr(t, "midi_source", v)
                                ),
                                k == t.midi_source,
                            )
                            for k in [""] + list(d.midi_in)
                        ]
                    ),
                )
                if t.kind != "External":
                    row(
                        y + 263,
                        "MIDI channel",
                        str(t.channel) if t.channel else "All channels",
                        self.channels,
                    )
        bottom = y + h - 17
        button(
            s, "Outputs", x, bottom, 123, lambda: self.show_panel("Outputs"), "Outputs…"
        )
        if t and t.kind == "External":
            button(
                s,
                "MIDI channel",
                x + 325,
                bottom,
                136,
                lambda: self.channels(True),
                f"MIDI ch. {t.channel or 1}",
                menu=True,
            )
            button(
                s,
                "Send clock",
                x + 147,
                bottom,
                168,
                self.clock_toggle,
                "Send clock",
                on=t.midi_out in a.clocks,
                enabled=bool(t.midi_out),
            )

    def device_menu(self, slot, refresh=False, advanced=False):
        try:
            sources = self.devices.catalog(
                "input" if slot == "Input" else "output", refresh
            )
        except Exception as exc:  # noqa: BLE001 - Surface backend and worker failures.
            return self.notify_error(exc)

        def pick(name, idx):
            if slot == "Input":
                self.connect_input(name, idx)
            else:
                if self.audio.live and slot == "Main" and not self.warn_mic():
                    return
                self.connect(slot, idx)

        port = (
            self.devices.inputs.get(self.track.source)
            if slot == "Input"
            else self.devices.outputs.get(slot)
        )
        current = port.index if port else None
        original = {choice.index: name for name, choice in sources.items()}
        visible = (
            list(sources.items()) if advanced else device_choices(sources, current)
        )
        items = [
            (
                label,
                lambda c=choice: pick(original[c.index], c),
                choice.index == current,
            )
            for label, choice in visible
        ]
        if len(visible) < len(sources):
            items.append(
                (
                    "Advanced · All drivers…",
                    lambda: self.device_menu(slot, advanced=True),
                )
            )
        if slot != "Input":
            items.append(("Disconnect", lambda: self.connect(slot, None)))
        elif self.track.source:
            items.append(
                ("Disconnect input", lambda: self.connect(self.track.source, None))
            )
        if not sources:
            self.notify("No audio devices found")
        items.append(("Refresh devices", lambda: self.device_menu(slot, True)))
        self.menu(items)

    def channels(self, midi=False):
        t = self.track
        audio = not midi and t.kind in ("Audio", "External")
        attr = "return_channel" if audio and t.kind == "External" else "channel"
        port = self.devices.inputs.get(t.source)
        hi = port.channels if audio and port else 2 if audio else 16
        self.menu(
            [
                (
                    ("Stereo" if audio else "All") if not i else str(i),
                    lambda k=i: self.edit(lambda: setattr(t, attr, k)),
                    getattr(t, attr) == i,
                )
                for i in range(hi + 1)
            ]
        )

    def midi_menu(self):
        def connect(name):
            try:
                self.devices.midi_input(name)
                self.listening_settings.midi = list(self.devices.midi_in)
                self.save_listening()
            except Exception as exc:  # noqa: BLE001 - The MIDI backend supplies device exceptions.
                self.notify_error(exc)

        inputs = mido.get_input_names()
        if not inputs:
            return self.notify("No MIDI controller found")
        self.menu(
            [
                (
                    k,
                    lambda name=k: connect(name),
                    k in self.devices.midi_in,
                )
                for k in inputs
            ]
        )

    def hardware_menu(self):
        def select(name):
            try:
                self.devices.midi_output(name)
            except Exception as exc:  # noqa: BLE001 - The MIDI backend supplies device exceptions.
                return self.notify_error(exc)
            self.edit(lambda: setattr(self.track, "midi_out", name))

        names = mido.get_output_names()
        if names:
            self.menu(
                [
                    (n, lambda name=n: select(name), n == self.track.midi_out)
                    for n in names
                ]
            )
        else:
            self.notify("No MIDI output found")

    def clock_toggle(self):
        self.audio.clocks.symmetric_difference_update({self.track.midi_out})
        self.refresh()

    def room_settings(self):
        self.number(
            "Room reverb return · dB",
            self.song.room,
            -60,
            6,
            lambda value: self.edit(lambda: setattr(self.song, "room", value)),
        )

    def mix_view(self, s, top):
        p = s.p
        x = self.x
        end = self.right
        width = end - x
        tracks = self.song.tracks
        count = min(len(tracks), max(1, int(width / 106) - 2))
        self.mix_scroll = min(self.mix_scroll, len(tracks) - count)
        shown = tracks[self.mix_scroll : self.mix_scroll + count] + ["Room", "Main"]
        w = width / len(shown)
        p.text("Mix", x + 2, top + 14, 16, TEXT, False)
        if len(tracks) > count:
            p.text("Scroll for more tracks", x + 66, top + 14, 12, DIM, False)
        button(
            s,
            "Mastering",
            end - 163,
            top + 13,
            163,
            lambda: self.show_panel("Mastering"),
            "Mastering…",
            on=bool(self.song.finish or self.song.finish_gain),
            outline=True,
        )
        y = top + 40
        b = self.bottom - 10
        for i, t in enumerate(shown):
            px = x + i * w
            m = px + w / 2
            main = t == "Main"
            regular = not isinstance(t, str)
            label = t.name if regular else t
            key = t.id if regular else t.lower()
            self.bounds[("channel", key)] = (px + 2, y, w - 5, b - y)
            p.box(
                (px + 2, y, w - 5, b - y),
                (WELL if t == self.track else "#151826"),
                11,
                VIOLET if t == self.track else LINE,
            )
            button(
                s,
                "Select " + key,
                px + 4,
                y + 19,
                w - 10,
                (lambda t=t: self.select(t))
                if regular
                else (lambda: self.show_panel("Mastering"))
                if main
                else self.room_settings,
                label,
                tip=(
                    "Select " + label
                    if regular
                    else "Mastering"
                    if main
                    else "Room reverb return"
                ),
            )
            if regular:
                for name, attr, offset, low in (
                    ("Pan", "pan", 60, -100),
                    ("Room", "send", 99, 0),
                ):
                    if not self.automated_control(
                        s, t, name, px + 11, y + offset, w - 22, "Mix"
                    ):
                        value_bar(
                            s,
                            name + "|" + key,
                            px + 11,
                            y + offset,
                            w - 22,
                            getattr(t, attr),
                            low,
                            100,
                            0,
                            lambda v, t=t, attr=attr: self.change(t, attr, v),
                        )
                for j, k in enumerate(("mute", "solo")):
                    button(
                        s,
                        k + key,
                        m - 27 + j * 28,
                        y + 135,
                        25,
                        lambda t=t, k=k: self.flip(t, k),
                        k[0].upper(),
                        on=getattr(t, k),
                        active_color=ALERT if k == "mute" else "#7ce2d1",
                        outline=True,
                        tip=k.title() + " · " + t.name,
                        h=25,
                    )
            else:
                p.text("Peak" if main else "Reverb", m, y + 64, 12, DIM)
                if main:
                    value = self.audio.graph.main_peak
                    p.text(
                        "CLIP"
                        if value >= 1
                        else f"{20 * math.log10(value):.1f} dB"
                        if value
                        else "—",
                        m,
                        y + 100,
                        12,
                        ALERT if value >= 1 else TEXT,
                    )
            obj = t if regular else self.song
            param = "gain" if regular else key if not main else "master"
            val = getattr(obj, param)
            automated = regular and self.automated_control(
                s, t, "Level", px + 10, b - 30, w - 20, "Mix"
            )
            cy = b - 46
            level = (
                self.audio.graph.main_peak
                if main
                else self.audio.graph.meters.get(key, 0)
            )
            meter(p, px + 10, cy - 29, w - 20, level)
            if automated:
                val = curve(t.automation["Level"], self.audio.beat, val)
            else:
                value_bar(
                    s,
                    "dB|" + key,
                    px + 10,
                    cy + 16,
                    w - 20,
                    val,
                    -60,
                    6,
                    0,
                    lambda v, o=obj, k=param: self.change(o, k, v),
                )
            if cy - y > 246:
                h = cy - y - 200
                fader_box = (m - 19, y + 157, 38, h)
                if automated:
                    s.hit(
                        "Automated fader|" + key,
                        fader_box,
                        lambda t=t: self.control_menu(t, "Level"),
                    )
                else:
                    self.bounds[("fader", key)] = fader_box
                p.box((m - 3, y + 157, 6, h), INK, 3)
                p.box((m - 14, y + 157 + h * (6 - val) / 66, 28, 6), TEXT, 3)
                p.box((m + 21, y + 157, 6, h), LINE, 2)
                ratio = min(1, level**0.45)
                p.box((m + 21, y + 157 + h * (1 - ratio), 6, h * ratio), VIOLET, 2)

            if regular and self.quiet_track(t):
                p.box(
                    (px + 3, y + 152, w - 7, b - y - 153), wx.Colour(8, 10, 22, 112), 8
                )

    def patch_view(self, s, top):
        x = self.x
        end = self.right
        t = self.track
        p = s.p
        p.text("Patch", x, top + 16, 16, TEXT, False)
        button(
            s,
            "Patch selection",
            x + 76,
            top + 16,
            155,
            lambda: self.show_panel("Tracks"),
            t.name,
            menu=True,
            outline=True,
        )
        button(
            s,
            "Effects",
            end - 147,
            top + 16,
            145,
            lambda: self.open_editor("Chain"),
            "Effects",
            outline=True,
        )
        dest = self.song.track(t.bus)
        key = self.song.track(t.detector)
        send_lane = t.automation.get("Room")
        rows = [
            ("Input", t.source or t.sound, lambda: self.show_panel("Devices")),
            (
                "Effects",
                "  ›  ".join(e.name for e in t.effects) or "+ Add effect",
                lambda: self.open_editor("Chain"),
            ),
            (
                "Listen to",
                (key.name + (" / Kick" if key.kind == "Kit" else ""))
                if key
                else "Choose detector",
                self.detector_menu,
            ),
            (
                "Send",
                f"Room · Auto {curve(send_lane, self.audio.beat, 0):.0f}%"
                if send_lane
                else f"Room    {t.send:g}%",
                (lambda: self.control_menu(t, "Room"))
                if send_lane
                else lambda: self.number(
                    "Room send %",
                    t.send,
                    0,
                    100,
                    lambda v: self.edit(lambda: setattr(t, "send", v)),
                ),
            ),
            (
                "Track output",
                dest.name if dest else "Main  ·  Stereo",
                lambda: self.output_menu(t),
            ),
            (
                "Speakers / phones",
                " + ".join(self.devices.outputs) or "Choose output",
                lambda: self.show_panel("Outputs"),
            ),
        ]
        if not self.small:
            self.cables(s, top, rows)
            return
        gap = min(70, (self.bottom - top - 58) / 6)
        for i, (label, value, fn) in enumerate(rows):
            y = top + 49 + gap * (i + 0.5)
            if i:
                p.line(x + 19, y - gap, x + 19, y, LINE, 2)
            p.box((x + 14, y - 5, 10, 10), VIOLET if i == 2 else TEXT, 5)
            p.text(label, x + 45, y, 13, DIM, False)
            button(
                s,
                "Patch " + label,
                x + 191,
                y,
                end - x - 202,
                fn,
                value if i in (2, 4) or (i == 3 and send_lane) else value + "   ›",
                menu=i in (2, 4) or bool(i == 3 and send_lane),
                on=i == 2 and bool(key),
                outline=True,
                h=gap - 6,
            )
        if key and self.bottom - top > 540:
            p.text(
                f"{key.name} controls compression on {t.name}   ·   {self.audio.graph.reduction.get(t.id, 0):.1f} dB reduction",
                x + 48,
                self.bottom - 40,
                13,
                VIOLET,
                False,
            )

    def detector_menu(self):
        t = self.track
        self.menu(
            [
                (
                    k.name + (" / Kick" if k.kind == "Kit" else ""),
                    lambda k=k: self.edit(lambda: setattr(t, "detector", k.id)),
                )
                for k in self.song.tracks
                if k != t
            ]
            + [("Disconnect", lambda: self.edit(lambda: setattr(t, "detector", "")))]
        )

    def cables(self, s, top, rows):
        p = s.p
        span = self.right - self.x
        width = min(195, span * 0.205)
        gap = (span - 4 * width) / 3
        y = (top + self.bottom) / 2
        xx = [self.x + i * (width + gap) for i in range(4)]
        nodes = [(0, y), (1, y), (1, y - 130), (2, y + 126), (2, y), (3, y)]
        for i in (0, 1, 2):
            left = xx[i] + width
            p.line(left, y, xx[i + 1], y, DIM, 2)
            icon(p, "chevron-right", left + gap * 0.5, y, 16, DIM)
        for yy in range(int(y) - 90, int(y) - 40, 8):
            p.line(xx[1] + width / 2, yy, xx[1] + width / 2, yy + 3, VIOLET, 2)
        p.line(xx[1] + width * 0.8, y + 39, xx[1] + width * 0.8, y + 126, DIM, 2)
        p.line(xx[1] + width * 0.8, y + 126, xx[2], y + 126, DIM, 2)
        for i, ((col, cy), (label, value, fn)) in enumerate(zip(nodes, rows)):
            x = xx[col]
            b = (x, cy - 39, width, 78)
            hot = s.hit("Patch " + label, b, fn)
            active = hot or (i == 2 and self.track.detector)
            p.box(b, WELL if active else "#1b1d2c", 13, VIOLET if active else "#51566b")
            p.text(label, x + 15, cy - 17, 13, VIOLET if i == 2 else TEXT, False)
            p.text(value, x + 15, cy + 11, 12, DIM, False, width=width - 28)
            icon(
                p,
                "chevron-down"
                if i in (2, 4) or (i == 3 and self.track.automation.get("Room"))
                else "chevron-right",
                x + width - 21,
                cy - 17,
                15,
                DIM,
            )
        text = "Choose a source under Listen to for sidechain compression."
        if self.track.detector:
            text = f"Gain reduction   {self.audio.graph.reduction.get(self.track.id, 0):.1f} dB    ·    Detector signal only"
        p.text(text, self.x + 4, self.bottom - 26, 13, DIM, False)
