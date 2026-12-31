"""Song commands and gesture boundaries."""

import math
from copy import deepcopy
from pathlib import Path
from zipfile import BadZipFile

import wx

from hobby.controls import inside

from .dsp import EFFECTS, PACKS, MasterStudy, pack
from .editors import Editors
from .instruments import INSTRUMENTS, PADS, preset
from .project import Clip, Effect, Song, Track, curve, load, save, uid

COMMAND = "⌘" if wx.Platform == "__WXMAC__" else "Ctrl+"


class Editing(Editors):
    def change(self, obj, key, value):
        self.stop_listening()

        def set_value():
            if isinstance(obj, dict):
                obj[key] = value
            else:
                setattr(obj, key, value)

        # Update only the active parameter. Coalesce drags to the display rate.
        target = None
        if obj is self.song:
            target = ("", "", key)
        elif obj is self.song.cue:
            target = ("", "cue", key)
        else:
            for track in self.song.tracks:
                if obj is track:
                    target = (track.id, "", key)
                if obj is track.params:
                    target = (track.id, "params", key)
                for effect in track.effects:
                    if effect is obj:
                        target = (track.id, effect.id, key)
        if not target:
            return self.edit(set_value, True)
        self.doc.begin()
        set_value()
        self.audio.update_controls({target: value})
        self.devices.changes[target] = value
        self.refresh()

    def flip(self, obj, key):
        self.edit(lambda: setattr(obj, key, not getattr(obj, key)))

    def reset_track(self):
        def apply():
            self.track.gain = -6
            self.track.pan = self.track.send = 0

        self.edit(apply)

    def toggle_details(self):
        if self.inspector:
            self.hide_side()
        else:
            self.settings()

    def reveal(self):
        i = self.song.tracks.index(self.track)
        self.scroll = max(0, i - getattr(self, "rowcount", 8) + 1)
        self.refresh()

    def choose(self, key):
        self.stop_listening()
        if key == "split":
            return self.split()
        if key == "automation":
            return self.automate()
        if key in ("outputs", "devices"):
            return self.show_panel(key.title())
        self.open_editor("")
        self.tool = key
        self.automation = ""
        self.restore_details = False
        self.inspector = None
        self.refresh()

    def more(self):
        items = [
            (f"New song   {COMMAND}N", self.new),
            ("Example songs", lambda: self.show_panel("Example songs")),
            (f"Open or import…   {COMMAND}O", self.browse),
            (f"Save   {COMMAND}S", self.save),
            (f"Save as…   {COMMAND}Shift+S", lambda: self.save(True)),
            ("Recovery…", lambda: self.show_panel("Recover")),
        ]
        if self.track:
            items += [
                ("", None),
                (
                    "Exit computer keys   Esc"
                    if self.keyboard
                    else "Computer keys   K",
                    self.performance,
                ),
                ("MIDI Learn…", self.learn_menu),
                ("Clean view   H", self.clean),
            ]
        self.menu(
            items
            + [
                (f"Choose clip or note…   {COMMAND}G", self.browse_events),
                ("Keyboard shortcuts…", lambda: self.show_panel("Keyboard shortcuts")),
                ("", None),
                ("Silence all", self.audio.silence),
                ("", None),
                *self.update_items(),
            ]
        )

    def context(self, pt):
        """A menu only acts on the object under the pointer."""
        if self.panel or not self.track or self.view.HasCapture():
            return
        x, y = pt
        if self.tool == "mix":
            for key, box in self.bounds.items():
                if isinstance(key, tuple) and key[0] == "channel" and inside(pt, box):
                    track = self.song.track(key[1])
                    if track:
                        self.select(track, None)
                        return self.track_menu()
                    return (
                        self.room_settings()
                        if key[1] == "room"
                        else self.show_panel("Mastering")
                    )
            return
        if self.editor and inside(pt, self.bounds.get("drawer", (0, 0, 0, 0))):
            if (
                self.editor in ("Notes", "Steps")
                and self.clip
                and inside(pt, self.bounds["edit"])
            ):
                return self.note_menu(pt)
            return self.editor_menu()
        if not self.axis or not self.x <= x <= self.axis[2]:
            return
        start, top, _, bottom, rh, _ = self.axis
        if inside(pt, self.bounds["ruler"]):
            return self.sections_menu(self.at(x))
        if not top <= y < bottom:
            return
        i = int((y - top) / rh) + self.scroll
        if i >= min(len(self.song.tracks), self.scroll + self.rowcount):
            return self.menu([("Add track…", lambda: self.show_panel("Add track"))])
        track = self.song.tracks[i]
        if x < start:
            return self.track_options(track)
        if self.automation and track is self.track:
            return self.lane_menu(pt)
        beat = self.at(x)
        for j, clip in enumerate(track.clips):
            if clip.start <= beat < clip.end:
                self.select(track, j)
                return self.clip_menu()
        self.select(track, None)
        items = []
        if track.kind not in ("Audio", "Bus"):
            items.append(("New clip here", lambda: self.new_clip(beat)))
        elif track.kind == "Audio":
            items.append(("Import audio…", self.browse))
        items += [
            ("Move playhead here", lambda: self.seek(beat)),
            ("Add track…", lambda: self.show_panel("Add track")),
            ("Track details", self.settings),
        ]
        self.menu(items)

    def track_options(self, track):
        self.select(track, None)
        self.track_menu()

    def track_menu(self):
        t = self.track
        if not t:
            return
        items = [
            ("Track details   I", self.settings),
            ("Rename track…", self.rename),
            ("", None),
        ]
        if t.kind in INSTRUMENTS:
            items.append(("Instrument", lambda: self.open_editor("Instrument")))
        items += [
            ("Effects", lambda: self.open_editor("Chain")),
            ("Sound and presets…", self.sound_menu),
            (
                "Hide automation" if self.automation else "Show automation   A",
                self.automate,
            ),
            ("Output routing…", lambda: self.output_menu(t)),
        ]
        if t.kind != "Bus":
            items += [
                ("", None),
                ("Live", lambda: self.live(t), t.id in self.audio.live),
                ("Arm for recording", lambda: self.arm(t), t.id in self.audio.armed),
                ("Input devices…", lambda: self.show_panel("Devices")),
            ]
        items.append(("Save track preset…", self.save_preset))
        if t.kind not in ("Audio", "Bus"):
            items.append(("New clip at playhead", self.new_clip))
        if t.takes and self.clip:
            items.append(("Choose takes", lambda: self.open_editor("Takes")))
        items += [("", None), ("Remove track", self.remove)]
        self.menu(items)

    def clip_menu(self, drawer=False):
        c = self.clip
        if not c:
            return
        items = [] if drawer else [("Edit clip   Enter", self.clip_editor), ("", None)]
        if drawer and self.editor == "Notes":
            items += [
                ("Octave up", lambda: self.octave_by(1)),
                ("Octave down", lambda: self.octave_by(-1)),
                ("", None),
            ]
        items += [
            (f"Duplicate clip   {COMMAND}D", self.duplicate),
            ("Repeat clip…", self.repeat),
            ("Clip length in beats…", self.resize_clip),
        ]
        if c.start < self.audio.beat < c.end:
            items.append(("Split at playhead   X", self.split))
        items.append(("Mute clip", lambda: self.flip(c, "muted"), c.muted))
        if c.audio:
            items.append(("Play in a new sampler", self.to_sampler))
        if self.track.takes:
            items.append(("Choose takes", lambda: self.open_editor("Takes")))
        items += [("", None), ("Delete clip", self.delete_clip)]
        self.menu(items)

    def to_sampler(self):
        c = self.clip
        start = round(c.offset * self.song.spb)
        key = uid()
        self.bank[key] = self.bank[c.audio][
            start : start + round(c.length * self.song.spb)
        ].copy()
        t = Track("Sample", "Sampler", sample=key)
        preset(t, "One shot")
        self.edit(lambda: self.song.tracks.append(t))
        self.select(t)
        self.reveal()
        self.open_editor("Instrument")

    def rename(self):
        name = self.ask("Track", "Track name", self.track.name)
        if name:
            self.edit(lambda: setattr(self.track, "name", name))

    def remove(self):
        if self.audio.recording:
            return self.notify("Stop recording first")
        t = self.track
        self.audio.monitor(t.id, False)
        self.edit(lambda: self.song.remove(t))
        self.editor = self.automation = ""
        self.clip_index = None
        self.restore_details = False
        self.inspector = None
        self.selected = self.song.tracks[0].id if self.song.tracks else ""
        self.tool = "song"

    def output_menu(self, t):
        def route(bus):
            self.edit(lambda: setattr(t, "bus", bus))

        self.menu(
            [("Main", lambda: route(""), not t.bus)]
            + [
                (b.name, lambda k=b.id: route(k), t.bus == b.id)
                for b in self.song.tracks
                if b.kind == "Bus" and b != t
            ]
            + [("Add bus", lambda: self.add("Bus"))]
        )

    def sound_menu(self):
        t = self.track
        if not t:
            return
        items = (
            [("Instrument", lambda: self.open_editor("Instrument"))]
            if t.kind in INSTRUMENTS
            else []
        )
        items.extend(
            [
                ("Library…", self.grid),
                ("Effects", lambda: self.open_editor("Chain")),
                ("Add effect…", self.effect_menu),
                ("Insert effect pack…", self.pack_menu),
                ("Save track preset…", self.save_preset),
                ("MIDI Learn…", self.learn_menu),
            ]
        )
        if t.kind == "Plugin":
            items.extend(
                [
                    ("Connect instrument…", lambda: self.load_plugin(t, True)),
                    ("Open plug-in editor", lambda: self.plugin_ui(t)),
                ]
            )
        if t.kind == "External":
            items.append(("Hardware setup", lambda: self.show_panel("Devices")))
            items.append(("Arm an audio return", self.arm_return))
        if t.kind != "Bus":
            items.append(("Edit clip", self.clip_editor))
        self.menu(items)

    def arm_return(self):
        t = self.track
        if self.audio.recording:
            return self.notify("Stop recording first")
        if t.source not in self.devices.inputs:
            return self.show_panel("Devices")
        lane = Track(
            t.name + " return",
            "Audio",
            source=t.source,
            channel=t.return_channel,
            sound="Audio",
        )
        self.edit(lambda: self.song.tracks.append(lane))
        self.audio.armed.discard(t.id)
        self.select(lane)
        self.arm(lane)
        self.reveal()
        self.notify("Record the return then mute the external track before export")

    def grid(self):
        if not self.track:
            return self.show_panel("Add track")
        self.show_panel("Library")

    def save_preset(self):
        name = self.ask("Save preset", "Name", self.track.name)
        if (
            not name
            or Path(name).name != name
            or any(ch in name for ch in '/\\:*?"<>|')
        ):
            return
        t = deepcopy(self.track)
        t.clips = []
        t.takes = []
        t.mute = t.solo = False
        t.detector = t.bus = t.source = t.midi_out = t.midi_source = ""
        t.automation = {}
        path = self.root / "Presets" / (name + ".starling")
        if (
            path.exists()
            and wx.MessageBox("Replace this preset?", self.brand, wx.YES_NO, self)
            != wx.YES
        ):
            return
        try:
            save(path, Song(tracks=[t]), self.bank)
        except Exception as exc:  # noqa: BLE001 - A failed preset save must return to the editor.
            self.notify_error(exc)

    def use_preset(self, path):
        try:
            doc, bank = load(path)
            t = doc.tracks[0]
            t.id = uid()
            for effect in t.effects:
                effect.id = uid()
            self.bank.update(bank)
            self.dismiss()
            self.edit(lambda: self.song.tracks.append(t))
            self.select(t)
            self.reveal()
        except Exception as exc:  # noqa: BLE001 - Surface preset decoder failures at the file boundary.
            self.notify_error(exc)

    def try_preset(self, name):
        if self.preview is None:
            self.preview = deepcopy(self.track)
        preset(self.track, name)
        self.audio.publish(self.song)
        self.tap(36 if self.track.kind == "Kit" else 60)
        self.refresh()

    def cancel_preview(self):
        if self.audio.audition is not None:
            self.audio.audition = None
        self.study = None
        if self.preview:
            t = self.song.track(self.preview.id)
            if t:
                t.sound, t.params = self.preview.sound, self.preview.params
                self.audio.publish(self.song)
            self.preview = None
        self.comparing = False

    def analyze_mix(self):
        if self.audio.recording:
            return self.notify("Stop recording before analyzing the mix")
        try:
            with wx.BusyCursor():
                self.study = MasterStudy(self.song, self.bank, self.audio.graph)
            self.master_gain = self.study.gain
            self.set_master(self.study.suggested)
        except Exception as exc:  # noqa: BLE001 - The analysis can invoke third-party processors.
            self.notify_error(exc)

    def set_master(self, value):
        self.master_amount = round(value)
        self.compare(self.comparing)

    def set_master_gain(self, value):
        self.master_gain = value
        self.compare(self.comparing)

    def accept_master(self):
        def apply():
            self.song.finish, self.song.finish_gain = (
                self.master_amount,
                self.master_gain,
            )

        self.dismiss()
        self.edit(apply)

    def compare(self, held):
        self.stop_listening()
        self.comparing = held
        if self.panel == "Mastering":
            self.audio.audition = (
                self.study.compare(self.master_amount, held, self.master_gain)
                if self.study
                else (
                    0 if held else self.master_amount,
                    1,
                    0 if held else self.master_gain,
                )
            )
            self.refresh()
            return
        song = deepcopy(self.song)
        if held:
            if self.preview:
                song.track(self.preview.id).params = self.preview.params
            else:
                song.finish = 0
                song.finish_gain = 0
        self.audio.publish(song)
        self.refresh()

    def keep(self):
        if self.preview:
            name = self.track.sound
            self.cancel_preview()
            self.edit(lambda: preset(self.track, name))
        self.dismiss()

    def load_plugin(self, t, instrument, item=None):
        if t.id in self.audio.private or t.kind == "Bus":
            self.notify("Use a regular track with private input monitoring off")
            return False
        path = self.picker(
            "Choose a trusted plug-in", "Plug-in|*.vst3;*.component|All files|*.*"
        )
        if not path:
            with wx.DirDialog(
                self, "Choose a trusted VST3 or Audio Unit bundle"
            ) as dlg:
                if dlg.ShowModal() != wx.ID_OK:
                    return False
                path = Path(dlg.GetPath())
        if path.suffix.lower() not in (".vst3", ".component"):
            return False
        owner = t if instrument else item or Effect(path.stem)
        try:
            state = self.audio.graph.load(
                owner.id,
                str(path),
                owner.state if owner.plugin == str(path) else "",
                instrument,
            )
            if self.devices.process:
                self.devices.call("plugin", owner.id, str(path), state, instrument)
        except Exception as exc:  # noqa: BLE001 - A failed third-party load must leave the chain unchanged.
            self.notify_error(exc)
            return False

        def apply():
            owner.plugin, owner.state = str(path), state
            if instrument:
                t.sound = path.stem
            elif item is None:
                t.effects.append(owner)

        if t in self.song.tracks:
            self.edit(apply)
        else:
            apply()
        return True

    def plugin_ui(self, owner):
        import base64

        inst = self.audio.graph.plugins.get((owner.id, owner.plugin))
        if not inst:
            return self.load_plugin(self.track, owner == self.track, owner)
        try:
            inst.show_editor()
            self.edit(
                lambda: setattr(
                    owner, "state", base64.b64encode(inst.raw_state).decode()
                )
            )
            if self.devices.process:
                self.devices.call(
                    "plugin", owner.id, owner.plugin, owner.state, owner is self.track
                )
        except Exception as exc:  # noqa: BLE001 - The native plug-in editor owns this call.
            self.notify_error(exc)

    def effect_menu(self):
        t = self.track

        def add(name):
            self.edit(
                lambda: t.effects.append(
                    Effect(
                        name, 40, 25 if name in ("Reverb", "Delay", "Chorus") else 100
                    )
                )
            )
            self.open_editor("Chain")
            self.step = len(t.effects) - 1

        self.menu(
            [(k, lambda k=k: add(k)) for k in EFFECTS]
            + [("Plug-in…", lambda: self.load_plugin(t, False))]
        )

    def pack_menu(self):
        items = [(k, lambda k=k: self.insert_pack(k)) for k in PACKS]
        items += [
            (path.stem, lambda path=path: self.load_pack(path))
            for path in sorted((self.root / "Packs").glob("*.starling"))
        ]
        if self.track.effects:
            items += [("", None), ("Save chain as pack...", self.save_pack)]
        self.menu(items)

    def save_pack(self):
        name = self.ask("Save effect pack", "Pack name", self.track.name)
        if (
            not name
            or Path(name).name != name
            or any(ch in name for ch in '/\\:*?"<>|')
        ):
            return
        path = self.root / "Packs" / (name + ".starling")
        if (
            path.exists()
            and wx.MessageBox("Replace this pack?", self.brand, wx.YES_NO, self)
            != wx.YES
        ):
            return
        rack = Track(
            name, "Audio", effects=deepcopy(self.track.effects), blend=self.track.blend
        )
        try:
            save(path, Song(tracks=[rack]), {})
            self.notify("Saved " + name)
        except (ValueError, OSError) as exc:
            self.notify_error(exc)

    def load_pack(self, path):
        try:
            doc, _ = load(path)
            rack = doc.tracks[0]
            for fx in rack.effects:
                fx.id = uid()
            self.dismiss()

            def insert():
                if not any(f.branch for f in self.track.effects):
                    self.track.blend = rack.blend
                self.track.effects.extend(rack.effects)

            self.edit(insert)
            self.open_editor("Chain")
            self.step = max(0, len(self.track.effects) - 1)
        except (
            ValueError,
            OSError,
            IndexError,
            KeyError,
            TypeError,
            BadZipFile,
        ) as exc:
            self.notify_error(exc)

    def insert_pack(self, k):
        self.dismiss()
        self.edit(lambda: self.track.effects.extend(pack(k)))
        self.open_editor("Chain")
        self.step = len(self.track.effects) - 1

    def toggle_loop(self):
        if not self.audio.recording:
            self.flip(self.song, "loop")

    def set_tempo(self):
        def tempo(n):
            if not self.audio.recording:
                self.edit(lambda: self.song.tempo(int(n)))

        self.number("Beats per minute", self.song.bpm, 30, 300, tempo)

    def seek(self, beat):
        self.audio.seek(beat)
        if self.audio.playing and not self.audio.recording:
            self.play_from = self.audio.beat
        self.refresh()

    def go_to_bar(self):
        self.number(
            "Bar",
            int(self.audio.beat / 4) + 1,
            1,
            10000,
            lambda n: self.seek((n - 1) * 4),
        )

    def toggle_click(self):
        self.audio.click = not self.audio.click
        self.refresh()

    def tempo_menu(self):
        self.menu(
            [
                (f"Tempo · {self.song.bpm} BPM…", self.set_tempo),
                ("Go to bar…", self.go_to_bar),
                ("Click", self.toggle_click, self.audio.click),
                ("Recording options…", self.record_menu),
                ("Loop range…", self.loop_range),
            ]
        )

    def loop_range(self, punch=False):
        raw = self.ask(
            "Punch" if punch else "Loop",
            "First and last bar, inclusive",
            (
                f"{int(self.audio.punch[0] / 4 + 1)}-{int(self.audio.punch[1] / 4)}"
                if punch and self.audio.punch
                else f"{int(self.song.loop_in / 4 + 1)}-{int(self.song.loop_out / 4)}"
            ),
        )
        if not raw:
            return
        try:
            a, b = map(int, raw.split("-"))
            if not 1 <= a <= b <= 9999:
                raise ValueError()
        except ValueError:
            return self.notify("Enter bars such as 9-16")
        if punch:
            self.set_monitor("punch", ((a - 1) * 4, b * 4))
        else:
            self.set_loop((a - 1) * 4, b * 4)

    def set_loop(self, a, b):
        def change():
            self.song.loop_in, self.song.loop_out, self.song.loop = a, b, True

        if not self.audio.recording:
            self.edit(change)

    def sections_menu(self, at=None):
        def name():
            beat = int((self.audio.beat if at is None else at) // 4) * 4
            label = self.ask("Section", f"Name from bar {int(beat / 4) + 1}")
            if label:
                self.edit(
                    lambda: setattr(
                        self.song,
                        "sections",
                        sorted(
                            [pair for pair in self.song.sections if pair[0] != beat]
                            + [[beat, label]]
                        ),
                    )
                )

        items = []
        if at is not None and not self.audio.recording:
            sections = self.song.sections
            for i, (beat, label) in enumerate(sections):
                end = sections[i + 1][0] if i + 1 < len(sections) else self.bars() * 4
                if beat <= at < end:

                    def loop_section(beat=beat, end=end):
                        self.song.loop_in, self.song.loop_out, self.song.loop = (
                            beat,
                            end,
                            True,
                        )

                    items.append(("Loop " + label, lambda: self.edit(loop_section)))
                    break
        self.menu(
            items
            + [
                ("Name section here…", name),
                ("Loop bars…", self.loop_range),
                ("Fit song", self.fit_song),
                ("Zoom in", lambda: self.zoom_to(2)),
            ]
            + ([("", None)] if self.song.sections else [])
            + [
                ("Go to " + label, lambda b=b: self.seek(b))
                for b, label in self.song.sections
            ]
        )

    def fit_song(self):
        self.zoom = 1
        self.origin = 0
        self.refresh()

    def record_menu(self):
        a = self.audio

        def clear():
            if not a.recording:
                a.armed.clear()
            self.refresh()

        items = [
            ("No count-in", lambda: setattr(a, "count_bars", 0), a.count_bars == 0),
            ("Count one bar", lambda: setattr(a, "count_bars", 1), a.count_bars == 1),
            ("Count two bars", lambda: setattr(a, "count_bars", 2), a.count_bars == 2),
            ("Click", self.toggle_click, a.click),
            ("", None),
            ("Loop range…", self.loop_range, self.song.loop),
            ("Punch bars…", lambda: self.loop_range(True), bool(a.punch)),
        ]
        if a.punch:
            items.append(("Clear punch", lambda: self.set_monitor("punch", None)))
        items += [("", None), ("Input and MIDI…", lambda: self.show_panel("Devices"))]
        if self.track and self.track.takes:
            items.append(("Choose takes", lambda: self.open_editor("Takes")))
        if a.armed:
            items.append(("Disarm all", clear))
        self.menu(items)

    def learn_menu(self):
        if not self.track:
            return

        def begin(ctrl):
            self.show_panel("MIDI Learn")
            self.learn_target = ctrl
            self.audio.learn = True

        options = ["Play", "Stop", "Record", "Loop", "Level"] + list(self.track.params)
        self.menu(
            [(k, lambda k=k: begin(k)) for k in options]
            + [("Clear mappings", lambda: self.edit(self.song.mappings.clear))]
        )

    def assign_midi(self, route):
        conflict = next((m for m in self.song.mappings if m["source"] == route), None)
        prompt = f"{route[0]} · Channel {route[1] + 1} · {route[2]} {route[3]}\nAssign to {self.learn_target}?"
        if conflict:
            prompt += "\nReplaces " + conflict["control"]
        if wx.MessageBox(prompt, self.brand, wx.YES_NO, self) == wx.YES:

            def apply():
                if conflict:
                    self.song.mappings.remove(conflict)
                self.song.mappings.append(
                    {
                        "source": route,
                        "control": self.learn_target,
                        "target": self.selected,
                    }
                )

            self.edit(apply)
        self.dismiss()

    def control_menu(self, track, name):
        def show():
            self.select(track)
            self.set_lane(name)

        def manual():
            # Adopt the value at the playhead. One Undo restores the entire curve.
            def apply():
                value = curve(track.automation.pop(name), self.audio.beat, 0)
                attr = {"Level": "gain", "Pan": "pan", "Room": "send"}.get(name)
                if attr:
                    setattr(track, attr, value)
                else:
                    track.params[name] = value

            self.edit(apply)
            self.notify(name + " is manual · Undo restores automation")

        self.menu(
            [
                (f"Edit {name} automation", show),
                ("Switch to manual and clear curve", manual),
            ]
        )

    def automate(self):
        if self.track:
            self.set_lane("" if self.automation else self.last_lane)

    def set_lane(self, name):
        if name not in ("", "Level", "Pan", "Room", *self.track.params):
            name = "Level"
        self.open_editor("")
        self.tool = "song"
        self.automation = name
        if name:
            self.last_lane = name
            self.reveal()
        self.refresh()

    def lane_menu(self, pt=None):
        lane, t = self.automation, self.track
        items = []
        if pt is not None:
            points = t.automation.get(lane, [])
            for x, y, index in self.lane_points:
                if math.dist(pt, (x, y)) <= 8:
                    items = [
                        (
                            "Delete point",
                            lambda i=index: self.edit(lambda: points.pop(i)),
                        ),
                        ("", None),
                    ]
                    break
        items += [
            (k, lambda k=k: self.set_lane(k), k == lane)
            for k in ("Level", "Pan", "Room", *t.params)
        ]
        items += [
            ("", None),
            (
                "Write on touch",
                lambda: setattr(self, "write", not self.write),
                self.write,
            ),
            ("Hide lane", lambda: self.set_lane("")),
        ]
        if t.automation.get(lane):
            items.append(
                ("Clear lane", lambda: self.edit(lambda: t.automation.pop(lane, None)))
            )
        self.menu(items)

    def normal(self, value):
        if self.automation == "Level":
            return (value + 60) / 66
        if self.automation == "Pan":
            return (value + 100) / 200
        return value / 100

    def new_clip(self, beat=None):
        t = self.track
        if t.kind in ("Audio", "Bus"):
            return self.notify("Import audio or record a take here")
        at = self.audio.beat if beat is None else beat
        previous = max((c.end for c in t.clips if c.start <= at), default=0)
        if previous > at:
            return self.notify("Choose empty space for a new clip")
        start = math.floor(at / 4) * 4
        if previous > start:
            start = max(previous, math.floor(at))
        end = min((c.start for c in t.clips if c.start > at), default=math.inf)
        length = min(end - start, 4 if t.kind == "Kit" else 8)
        if length < 0.0625:
            return self.notify("Choose a longer gap for a new clip")
        self.edit(lambda: t.clips.append(Clip(start, length)))
        self.clip_index = len(t.clips) - 1
        self.implicit_clip = False
        self.clip_editor()

    clip_views = ("Notes", "Steps", "Audio", "Takes", "Clip")

    def clip_editor(self):
        if not self.track or self.track.kind == "Bus":
            return
        self.open_editor("Clip")

    def toggle_editor(self, name):
        if self.editor == name or name == "Clip" and self.editor in self.clip_views:
            self.open_editor("")
        elif name == "Clip":
            self.clip_editor()
        else:
            self.open_editor(name)

    def validate_views(self, changed=False):
        """Reconcile selection-dependent views after switching tracks or undo."""
        t = self.track
        if not t:
            self.restore_details = False
            self.editor = self.automation = ""
            self.inspector = None
            return
        if self.automation not in ("", "Level", "Pan", "Room", *t.params):
            self.automation = ""
        if self.editor == "Instrument" and t.kind not in INSTRUMENTS:
            self.editor = "Chain"
        if self.editor in self.clip_views:
            if not self.clip and t.clips:
                self.implicit_clip = True
                self.clip_index = next(
                    (
                        i
                        for i, c in enumerate(t.clips)
                        if c.start <= self.audio.beat < c.end
                    ),
                    0,
                )
            if t.kind == "Bus":
                self.editor = "Chain"
            elif not self.clip:
                self.editor = "Clip"
            elif self.editor == "Takes" and t.takes:
                pass
            elif self.clip.audio:
                self.editor = "Audio"
            elif self.editor == "Steps" and t.kind != "Kit":
                self.editor = "Notes"
            elif self.editor not in ("Notes", "Steps"):
                self.editor = "Steps" if t.kind == "Kit" else "Notes"
            if changed and self.editor == "Notes":
                notes = self.clip.notes
                self.pitch = max(0, min(116, min((n.pitch for n in notes), default=60)))
        if self.inspector:
            self.inspector = self.make_inspector()

    def open_editor(self, name):
        self.stop_listening()
        if not self.track:
            return
        self.quiet = False
        if self.implicit_clip and name not in self.clip_views:
            self.implicit_clip = False
            self.clip_index = None
        if name:
            if not self.editor:
                self.return_tool = self.tool
            self.tool = "song"
        elif self.editor:
            self.tool = self.return_tool or "song"
            self.return_tool = None
        self.editor = name
        self.automation = ""
        self.step = 0
        self.expanded = False
        self.selection_note = None
        self.selection = None
        self.pitch = 60
        self.validate_views(changed=True)
        self.sync_details()
        self.refresh()

    def sync_details(self):
        """Park the inspector while a drawer occupies the entire workspace."""
        full = self.editor and (getattr(self, "short", False) or self.expanded)
        if full and self.inspector:
            self.inspector = None
            self.restore_details = True
        elif not full and self.restore_details:
            self.restore_details = False
            if self.track and self.tool == "song":
                self.inspector = self.make_inspector()

    def events_for_selection(self, clips_only=False):
        if not clips_only and self.editor in ("Notes", "Steps") and self.clip:
            return sorted(
                (n for n in self.clip.notes if 0 <= n.start < self.clip.length),
                key=lambda n: (n.start, n.pitch),
            ), True
        if not self.track:
            return [], False
        return sorted(self.track.clips, key=lambda c: c.start), False

    def name_focus(self, name):
        self.view.SetName(name)
        # The standard Windows accessibility provider reads the native label.
        if wx.Platform == "__WXMSW__":
            self.view.SetLabel(name)
        elif hasattr(self.view, "SetAccessibleName"):
            self.view.SetAccessibleName(name)

    def focus_event(self, event, note):
        if note:
            self.selection_note = event
            self.step = int(event.start // 4)
            if self.editor == "Steps" and event.pitch not in PADS:
                self.editor = "Notes"
            if not self.pitch <= event.pitch < self.pitch + self.pitch_rows():
                self.pitch = max(0, min(128 - self.pitch_rows(), event.pitch - 5))
            name = f"{self.pitch_name(event.pitch)} · beat {event.start + 1:g}"
        else:
            self.select(
                self.track,
                next(i for i, c in enumerate(self.track.clips) if c is event),
            )
            self.origin = max(0, event.start - self.bars() / self.zoom)
            name = f"{self.track.name} · clip at beat {event.start + 1:g}"
        self.name_focus(name)
        self.notify(name)
        self.refresh()

    def browse_events(self, clips_only=False):
        events, note = self.events_for_selection(clips_only)
        if not events:
            return self.notify(
                "No notes in this clip" if note else "No clips on this track"
            )
        labels = [
            (f"{self.pitch_name(item.pitch)} · " if note else "")
            + f"Beat {item.start + 1:g} · {item.length:g} beats"
            for item in events
        ]
        with wx.SingleChoiceDialog(
            self, "Choose a note" if note else "Choose a clip", self.track.name, labels
        ) as dialog:
            selected = self.selection_note if note else self.clip
            dialog.SetSelection(
                next((i for i, item in enumerate(events) if item is selected), 0)
            )
            if dialog.ShowModal() == wx.ID_OK:
                self.view.focused = None
                self.focus_event(events[dialog.GetSelection()], note)

    def adjacent_event(self, step):
        events, note = self.events_for_selection()
        if not events:
            return
        selected = self.selection_note if note else self.clip
        index = next(
            (i for i, item in enumerate(events) if item is selected),
            -1 if step > 0 else len(events),
        )
        self.focus_event(events[max(0, min(len(events) - 1, index + step))], note)

    def split(self):
        beat = self.audio.beat
        if not self.track or not any(c.start < beat < c.end for c in self.track.clips):
            return self.notify("Move the playhead over a clip to split it")
        self.edit(lambda: self.track.split(beat))

    def duplicate(self, n=1):
        if not self.clip:
            return

        source = self.clip
        track = self.track
        position = source.end
        # Keep a repeated phrase together, skipping occupied intervals.
        for clip in sorted(track.clips, key=lambda c: c.start):
            if clip.start >= position + source.length * n - 1e-8:
                break
            position = max(position, clip.end)

        def add():
            for i in range(n):
                copy = deepcopy(source)
                copy.id = uid()
                copy.start = position + i * copy.length
                copy.anchor = copy.start
                track.clips.append(copy)

        self.edit(add)
        if self.track is track and n:
            self.select(track, len(track.clips) - 1)
            span = self.bars() * 4 / self.zoom
            if not self.origin <= self.clip.start < self.origin + span:
                self.origin = max(0, self.clip.start - span / 4)
            if position > source.end + 1e-8:
                self.notify("Placed after existing clips")

    def resize_clip(self):
        c = self.clip
        if c:
            limit = (
                len(self.bank[c.audio]) / self.song.spb - c.offset if c.audio else 4096
            )
            self.number(
                "Length in beats",
                round(c.length, 5),
                min(0.0625, limit),
                limit,
                lambda length: self.edit(lambda: setattr(c, "length", length)),
            )

    def repeat(self):
        self.number("Additional copies", 3, 1, 128, lambda n: self.duplicate(int(n)))

    def delete_selection(self):
        if self.tool != "song" or self.automation:
            return
        if self.editor in ("Notes", "Steps"):
            if self.selection_note is not None and self.clip:
                notes = self.clip.notes
                for i, note in enumerate(notes):
                    if note is self.selection_note:
                        self.edit(lambda i=i: notes.pop(i))
                        break
                self.selection_note = None
            return
        if not self.editor:
            self.delete_clip()

    def delete_clip(self):
        if not self.clip:
            return
        self.edit(lambda: self.track.clips.pop(self.clip_index))
        self.clip_index = None
        self.open_editor("")

    def zoom_to(self, factor):
        self.zoom = max(1, min(128, self.zoom * factor))
        self.origin = max(0, self.audio.beat - self.bars() * 2 / self.zoom)
        self.refresh()

    def trackpad(self, event):
        if event.GetWheelAxis() != wx.MOUSE_WHEEL_HORIZONTAL:
            event.Skip()  # Let the shared surface route vertical wheel events.
            return
        pt = tuple(self.view.ToDIP(event.Position))
        if self.panel or self.view.on_panel(pt):
            return
        amount = event.GetWheelRotation() / max(1, event.GetWheelDelta())
        if self.tool == "mix":
            self.wheel(pt, -amount, False)
        elif self.tool == "song":
            self.origin = max(0, self.origin + amount * 4)
            self.refresh()

    def wheel_steps(self, target, amount):
        # Trackpads can deliver a single wheel step as many small deltas.
        previous, rest = getattr(self, "_wheel_remainder", (None, 0))
        total = round(amount + (rest if previous == target else 0), 8)
        steps = int(total)
        self._wheel_remainder = (target, total - steps)
        return steps

    def wheel(self, pt, amount, shift):
        if self.panel:
            return
        if self.tool == "mix":
            self.mix_scroll = max(0, self.mix_scroll - self.wheel_steps("mix", amount))
        elif self.editor and "edit" in self.bounds and inside(pt, self.bounds["edit"]):
            self.pitch = max(
                0, min(116, self.pitch + self.wheel_steps("pitch", amount))
            )
        elif self.axis and pt[0] < self.axis[0]:
            self.scroll = max(0, self.scroll - self.wheel_steps("tracks", amount))
        elif shift:
            self.origin = max(0, self.origin + amount * 4)
        else:
            self.zoom_to(1.2**amount)
        self.refresh()

    def at(self, x):
        return max(0, self.origin + (x - self.axis[0]) / self.axis[-1])

    def dismiss_press(self, pt, double):
        if double and self.dismissed_by_press:
            self.dismissed_by_press = False
            return True
        self.dismissed_by_press = False
        if (
            self.panel
            and self.panel_box
            and not inside(pt, self.panel_box)
            and pt[1] >= self.top
        ):
            self.dismiss()
            self.dismissed_by_press = True
            return True
        return False

    def down(self, pt, double):
        if self.dismiss_press(pt, double) or self.panel or not self.track:
            return False
        x, y = pt
        for name, box in self.bounds.items():
            if not inside(pt, box):
                continue
            if isinstance(name, tuple) and name[0] == "fader":
                key = name[1]
                obj = self.song.track(key)
                self.gesture = (
                    "fader",
                    obj or self.song,
                    "gain" if obj else "master" if key == "main" else "room",
                    box,
                )
                self.motion(pt)
                return True
            if name == "overview":
                self.seek(self.bars() * 4 * (x - box[0]) / box[2])
                self.refresh()
                return False
            if name == "ruler":
                self.seek(self.at(x))
                self.gesture = ("loop", x)
                self.refresh()
                return True
            if name == "edit":
                return self.edit_down(pt, double)
        if (
            not self.axis
            or self.tool != "song"
            or self.editor
            and (self.short or self.expanded)
        ):
            return False
        x0, y0, end, bottom, rh, _scale = self.axis
        i = int((y - y0) // rh) + self.scroll
        if (
            not y0 <= y < bottom
            or i >= min(len(self.song.tracks), self.scroll + self.rowcount)
            or x > end
        ):
            return False
        t = self.song.tracks[i]
        beat = self.at(x)
        if x < x0:
            self.select(t, None)
            if double:
                self.settings()
            return False
        if self.automation:
            if t is not self.track:
                self.select(t, None)
                return False
            original = list(t.automation.get(self.automation, []))
            hits = [(math.dist(pt, (px, py)), idx) for px, py, idx in self.lane_points]
            distance, index = min(hits, default=(math.inf, None))
            existing = original.pop(index) if distance <= 8 else None
            self.gesture = (
                "point",
                y0 + (i - self.scroll) * rh,
                rh,
                original,
                existing,
                pt,
            )
            if existing is None:
                self.motion(pt)
            return True
        if self.track is t and self.clip and not double:
            c = self.clip
            left = (beat - c.start) * _scale
            right = (c.end - beat) * _scale
            if -3 <= min(left, right) <= min(8, c.length * _scale * 0.25):
                self.gesture = (
                    "resize",
                    x,
                    c,
                    "left" if left < right else "right",
                    deepcopy(c),
                    _scale,
                )
                return True
        for j, c in enumerate(t.clips):
            if c.start <= beat < c.end:
                self.select(t, j)
                if double:
                    self.clip_editor()
                    return False
                self.gesture = ("move", x, c, c.start, _scale)
                return True
        self.select(t, None)
        self.seek(beat)
        if double:
            self.new_clip()
        return False

    def motion(self, pt):
        if not self.gesture:
            return
        kind, *args = self.gesture
        x, y = pt
        if kind == "fader":
            obj, key, box = args
            self.change(
                obj, key, round(6 - 66 * max(0, min(1, (y - box[1]) / box[3])), 1)
            )
        elif kind == "loop":
            a, b = sorted([self.at(x), self.at(args[0])])
            if abs(x - args[0]) >= 6:
                unit = 0.25 if wx.GetKeyState(wx.WXK_ALT) else 4
                start = math.floor(a / unit) * unit
                end = max(start + unit, math.ceil(b / unit) * unit)

                def change():
                    self.song.loop_in, self.song.loop_out, self.song.loop = (
                        start,
                        end,
                        True,
                    )

                if not self.audio.recording:
                    self.edit(change, True)
        elif kind == "point":
            if not self.automation:
                return
            top, height, others, original, down = args
            if original is not None and pt == down and self.doc.pending is None:
                return
            v = max(0, min(1, 0.5 + (top + height / 2 - y) / (0.84 * height)))
            if self.automation == "Level":
                v = v * 66 - 60
            elif self.automation == "Pan":
                v = v * 200 - 100
            else:
                v *= 100

            def point():
                points = self.track.automation.setdefault(self.automation, [])
                beat = round(self.at(x) * 4) / 4
                if original is not None:
                    if x == down[0]:
                        beat = original[0]
                    if y == down[1]:
                        value = original[1]
                    else:
                        value = v
                else:
                    value = v
                points[:] = sorted(
                    [p for p in others if p[0] != beat] + [[beat, value]]
                )

            self.edit(point, True)
        elif kind in ("move", "resize"):
            start, c, *parts, scale = args
            if abs(x - start) < 4 and self.doc.pending is None:
                return
            delta = (x - start) / scale
            if not wx.GetKeyState(wx.WXK_ALT):
                delta = round(delta * 4) / 4

            def update():
                if kind == "resize":
                    edge, original = parts
                    c.resize(original, edge, delta, self.song.spb, self.bank)
                else:
                    c.start = max(0, parts[0] + delta)
                    c.anchor = c.start

            self.edit(update, True)
        else:
            self.edit_motion(pt)

    def up(self):
        if self.hold_key:
            self.note(*self.hold_key, False)
            self.hold_key = None
        if (
            self.gesture
            and self.gesture[0] == "slice"
            and self.selection
            and abs(self.selection[0] - self.selection[1]) < 0.001
        ):
            self.selection = None
        if (
            self.gesture
            and self.gesture[0] in ("move", "resize")
            and self.doc.pending is not None
        ):
            kind, _, clip, *parts, _scale = self.gesture
            moved = (
                clip.start != parts[0]
                if kind == "move"
                else (clip.start, clip.end) != (parts[1].start, parts[1].end)
            )
            if moved and any(
                c is not clip and min(clip.end, c.end) - max(clip.start, c.start) > 1e-8
                for c in self.track.clips
            ):
                self.notify("Overlaps another clip · Undo to restore")
        self.gesture = None
        self.finish()
