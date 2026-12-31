"""Native desktop host. The UI edits a document and publishes snapshots to the stream."""

import math
import os
import sys
import time
import traceback
from copy import deepcopy
from functools import wraps
from pathlib import Path

import mido
import wx

from hobby.controls import setup
from hobby.engine import Engine
from hobby.focus import Desktop

from . import update
from .art import VIOLET, image
from .dsp import pack, render_file
from .edit import Editing
from .examples import example
from .instruments import INSTRUMENTS, preset
from .listening import SLOTS, Listening, device_choices, identity
from .panels import Panels
from .project import (
    Clip,
    History,
    Song,
    Track,
    add_audio,
    export_midi,
    load,
    midi_tracks,
    save,
)
from .recovery import Journal, describe, interrupted, restore, retire
from .transport import apply_passes
from .updating import Updating
from .view import Workspace
from .worker import Controller


def document_action(fn):
    """A native dialog or plug-in can dispatch window events before returning."""

    @wraps(fn)
    def run(self, *args, **kwargs):
        if fn.__name__ in self.document_actions:
            return False
        self.document_actions.add(fn.__name__)
        try:
            return fn(self, *args, **kwargs)
        finally:
            self.document_actions.remove(fn.__name__)

    return run


class Starling(Workspace, Editing, Panels, Updating, Desktop):
    brand = "Starling"
    piano_keys = "AWSEDFTGYHUJK"
    accent = VIOLET
    engine = Engine("starling/starling")
    grid_label = "Library"
    save_label = "Export song"

    def __init__(self, root=None):
        super().__init__()
        mark = wx.Icon()
        mark.CopyFromBitmap(image("bird", 64, VIOLET))
        self.SetIcon(mark)
        self.root = (
            Path(root) if root else Path(wx.StandardPaths.Get().GetUserLocalDataDir())
        )
        self.root.mkdir(exist_ok=True, parents=True)
        self.scan_recovery()
        self.journal = None
        self.devices = None
        self.listening_settings = Listening(self.root)
        self.agent = None
        self.agent_dir = self.root / "Agent" if root else None
        self.document_actions = set()
        self.pending_menu_actions = 0
        self.pending_files = []
        self.release = None
        self.update_state = ""
        self.update_copy = None
        self.document(Song(), {})
        self.view.chrome = self.draw_chrome
        self.view.hover_at = self.hover_at
        # Route presses through Starling before the shared surface resolves
        # sliders, buttons or the canvas under a dismissible dialog.
        self.surface_mouse = self.view.mouse
        self.view.mouse = self.workspace_mouse
        for kind in (wx.EVT_LEFT_DOWN, wx.EVT_LEFT_DCLICK):
            self.view.Unbind(kind, handler=self.surface_mouse)
            self.view.Bind(kind, self.view.mouse)
        self.view.Bind(wx.EVT_MOUSEWHEEL, self.trackpad)
        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.tick, self.timer)
        # CHAR_HOOK bubbles to the frame. KEY_UP stays with the focused canvas.
        self.view.Bind(wx.EVT_KEY_UP, self.key_up)
        self.view.Bind(wx.EVT_KILL_FOCUS, self.focus_lost)
        self.Bind(wx.EVT_KEY_UP, self.key_up)
        self.Bind(wx.EVT_ACTIVATE, self.activate)
        self.Bind(wx.EVT_SHOW, self.on_show)
        self.timer.Start(33)
        if self.recoveries:
            self.panel = "Recover"

    def on_show(self, event):
        event.Skip()
        if event.IsShown() and not self.closed and self.agent is None:
            from .agent.bridge import Bridge

            try:
                self.agent = Bridge(self, self.agent_dir)
            except OSError as exc:
                self.notify(f"Agent connection unavailable · {exc}")

    def document(self, song, bank, path=None):
        self.input_request = None
        if self.devices:
            self.save_listening()
            self.devices.close()
        if self.journal:
            self.journal.close(True)
        self.journal = Journal(self.root / "Recovery")
        self.journal.claim()
        self.doc = History(song)
        if self.agent:
            self.agent.document_changed()
        self.bank = bank
        self.audio = Controller(song, bank, self.journal)
        self.audio.record_sink = self.journal.record
        self.devices = self.audio.connection
        self.listening_settings.apply(self.audio)
        self.restore_pending = True
        self.path = path
        self.example_session = False
        self.selected = song.tracks[0].id if song.tracks else ""
        self.clip_index = None
        self.implicit_clip = False
        self.dismissed_by_press = False
        self.tool = "song"
        self.return_tool = None
        self.play_from = None
        self.page = 0
        self.panel = None
        self.inspector = None
        self.editor = ""
        self.expanded = False
        self.pitch = 60
        self.octave = 4
        self.keyboard = False
        self.held = {}
        self.message = ""
        self.gesture = None
        self.axis = None
        self.bounds = {}
        self.loop_mode = False
        self.scroll = 0
        self.mix_scroll = 0
        self.zoom = 1
        self.origin = 0
        self.automation = ""
        self.last_lane = "Level"
        self.restore_details = False
        self.step = 0
        self.selection = None
        self.saved = deepcopy(song)
        self.autosave = 0
        self.peaks = {}
        self.preview = None
        self.listening = None
        self.recovered_from = None
        self.discarded = False
        self.study = None
        self.export_peak = None
        self.master_amount = 0
        self.master_gain = 0
        self.selection_note = None
        self.write = False
        self.last_change = 0
        self.editing_control = False
        self.port_errors = {}
        self.take_warning = ""
        self.port_notice = 0
        self.hold_key = None
        self.quiet = False
        self.refresh_title()
        self.refresh()

    @property
    def song(self):
        return self.doc.song

    @property
    def track(self):
        return self.song.track(self.selected)

    @property
    def clip(self):
        t = self.track
        if t and self.clip_index is not None and 0 <= self.clip_index < len(t.clips):
            return t.clips[self.clip_index]

    def ready(self):
        return True

    def notify_error(self, exc):
        traceback.print_exception(exc)
        if not self.closed:
            wx.MessageBox(
                str(exc) or type(exc).__name__,
                "Starling",
                wx.OK | wx.ICON_WARNING,
                self,
            )

    def refresh_title(self):
        self.SetTitle(
            f"{self.song.title}{' *' if self.song != self.saved else ''}  ·  Starling"
        )

    def edit(self, fn, continuous=False, *, raise_errors=False):
        self.stop_listening()
        self.doc.begin()
        try:
            fn()
            self.audio.publish(self.song)
        except Exception as exc:
            self.doc.song = self.doc.pending
            self.doc.pending = None
            self.audio.publish(self.song)
            if raise_errors:
                raise
            self.notify_error(exc)
            return
        if not continuous:
            self.finish()
        self.refresh()

    def finish(self):
        self.devices.flush()
        if self.doc.commit():
            self.autosave = time.monotonic() + 1
            self.peaks.clear()
            self.refresh_title()
            self.refresh()

    def can_undo(self):
        return bool(self.doc.past)

    def can_redo(self):
        return bool(self.doc.future)

    def can_restore_clip(self, undo):
        if self.panel != "Compose":
            return True
        source = self.doc.past if undo else self.doc.future
        track = source[-1].track(self.selected) if source else None
        return bool(
            track and self.clip and any(c.id == self.clip.id for c in track.clips)
        )

    def history(self, undo, *, raise_errors=False):
        if not self.can_restore_clip(undo):
            return
        if self.audio.recording:
            return self.notify("Stop recording before using history")
        self.cancel_preview()
        self.stop_listening()
        focus = self.clip.id if self.clip else None
        # A worker or monitoring route can reject a snapshot. Keep the current
        # document and both history stacks intact until the engine accepts it.
        self.doc.commit()
        source = self.doc.past if undo else self.doc.future
        if not source:
            return
        try:
            self.audio.publish(source[-1])
        except Exception as exc:
            self.audio.publish(self.song)
            if raise_errors:
                raise
            self.notify_error(exc)
            return
        if self.doc.step(undo):
            self.restore_selection(focus)
            if self.panel == "Compose":
                self.find_chord_bar()
            self.peaks.clear()
            self.refresh_title()
            self.autosave = time.monotonic() + 1
            self.refresh()

    def restore_selection(self, focus):
        if not self.track:
            self.selected = self.song.tracks[0].id if self.song.tracks else ""
            self.editor = ""
            self.inspector = None
            self.automation = ""
            if not self.song.tracks:
                self.tool = "song"
        clips = self.track.clips if self.track else []
        self.clip_index = next(
            (i for i, c in enumerate(clips) if c.id == focus),
            None,
        )
        self.selection_note = None
        self.selection = None
        self.validate_views()

    def select(self, t, idx=None):
        self.stop_listening()
        if t.id != self.selected:
            self.automation = ""
            if self.editor in self.clip_views:
                self.editor = "Clip"
        self.selection = None
        self.selected = t.id
        self.clip_index = idx if t.clips else None
        self.implicit_clip = False
        self.step = 0
        self.selection_note = None
        self.validate_views(changed=True)
        self.refresh()

    @document_action
    def browse_events(self, clips_only=False):
        return super().browse_events(clips_only)

    def browse_clips(self):
        self.browse_events(clips_only=True)

    @document_action
    def menu(self, items):
        menu = wx.Menu()
        for label, fn, *state in items:
            if fn is None:
                menu.AppendSeparator()
                continue
            title = label.replace("&", "&&")
            if state:
                item = menu.AppendCheckItem(wx.ID_ANY, title)
                item.Check(state[0])
            else:
                item = menu.Append(wx.ID_ANY, title)
            menu.Bind(
                wx.EVT_MENU, lambda e, call=fn: self.queue_menu_action(call), item
            )
        try:
            self.PopupMenu(menu)
        finally:
            menu.Destroy()

    def queue_menu_action(self, call):
        # The callback can still refer to tracks from the pre-menu snapshot.
        document = self.doc
        self.pending_menu_actions += 1

        def run():
            try:
                if not self.closed and self.doc is document:
                    call()
            finally:
                self.pending_menu_actions -= 1

        wx.CallAfter(run)

    def ask(self, title, prompt, default=""):
        dlg = wx.TextEntryDialog(self, prompt, title, str(default))
        try:
            return dlg.GetValue().strip() if dlg.ShowModal() == wx.ID_OK else ""
        finally:
            dlg.Destroy()

    def number(self, title, v, lo, hi, fn):
        prompt = f"{title}   ({lo} – {hi})"
        raw = self.ask("Starling", prompt, v)
        if raw:
            try:
                x = float(raw)
                if not lo <= x <= hi:
                    raise ValueError()
            except ValueError:
                return self.notify("Enter a number in the shown range")
            fn(x)

    def picker(self, title, types, writing=False, name=""):
        style = (
            wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT
            if writing
            else wx.FD_OPEN | wx.FD_FILE_MUST_EXIST
        )
        with wx.FileDialog(
            self, title, wildcard=types, defaultFile=name, style=style
        ) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                return Path(dlg.GetPath())

    @document_action
    def confirm(self):
        if self.audio.recording:
            self.audio.stop()
            self.collect()
        self.cancel_preview()
        self.finish()
        if self.saved == self.song:
            return True
        choice = wx.MessageBox(
            "Save changes to " + self.song.title + "?",
            self.brand,
            wx.YES_NO | wx.CANCEL | wx.ICON_QUESTION,
            self,
        )
        self.discarded = choice == wx.NO
        return self.discarded or (choice == wx.YES and self.save())

    def plugin_busy(self):
        if self.document_actions.intersection(("plugin_ui", "load_plugin")):
            self.notify("Close the plug-in window first")
            return True
        return False

    def new(self):
        if self.plugin_busy() or self.document_actions:
            return
        if self.confirm():
            self.document(Song(), {})

    def open_example(self, index):
        if self.closed or self.plugin_busy() or self.pending_files:
            return
        if self.audio.recording:
            return self.notify("Stop recording first")
        if self.busy():
            return
        # Prepare the copy before asking to discard edits. A cancelled Save or
        # an interrupted selection must leave the active document intact.
        document = self.doc
        song, bank = example(index)
        if self.confirm() and not self.closed and self.doc is document:
            self.document(song, bank)
            self.example_session = True
            self.view.focused = None
            self.view.hot.clear()

    @document_action
    def save(self, copy=False):
        if self.plugin_busy():
            return False
        if self.audio.recording:
            self.notify("Stop the take before saving")
            return False
        self.cancel_preview()
        current = self.doc
        path = self.path if not copy else None
        if not path:
            path = self.picker(
                "Save project",
                "Starling project|*.starling",
                True,
                self.song.title + ".starling",
            )
        if not path or self.closed or self.doc is not current or self.audio.recording:
            return False
        if path.suffix.lower() != ".starling":
            path = Path(str(path) + ".starling")
        try:
            snapshot = deepcopy(self.song)
            snapshot.title = path.stem
            save(path, snapshot, self.bank)
            if self.song.title != snapshot.title:
                self.song.title = snapshot.title
                self.doc.revision += 1
            self.path = path
            self.saved = snapshot
            if self.recovered_from and path.resolve() != self.recovered_from.resolve():
                retire(self.recovered_from)
                self.recovered_from = None
                self.scan_recovery()
            self.refresh_title()
            self.notify("Saved " + path.name)
            return True
        except Exception as exc:  # noqa: BLE001 - Keep the current document open after a save failure.
            self.notify_error(exc)
            return False

    def browse(self):
        path = self.picker(
            "Open or import",
            "Songs and recordings|*.starling;*.mid;*.midi;*.wav;*.flac;*.aif;*.aiff;*.ogg;*.mp3|All files|*.*",
        )
        if path:
            self.ingest([path])

    browse_folder = browse

    def busy(self):
        return (
            self.document_actions
            or self.pending_menu_actions
            or wx.ModalDialogHook.GetOpenCount()
            or not self.IsEnabled()
            or self.view.HasCapture()
            or self.audio.recording
            or self.input_request is not None
        )

    def ingest(self, paths):
        if self.closed:
            return
        if self.audio.recording:
            return self.notify("Stop recording first")
        if self.pending_files or self.busy():
            self.pending_files.extend(paths)
            return
        self.open_files(paths)

    @document_action
    def open_files(self, paths):
        if self.audio.recording:
            return self.notify("Stop recording first")
        self.dismiss()
        for name in paths:
            path = Path(name)
            try:
                suffix = path.suffix.lower()
                if suffix == ".starling":
                    song, bank = load(path)
                    if self.confirm():
                        self.document(song, bank, path)
                        if any(
                            t.plugin or any(e.plugin for e in t.effects)
                            for t in song.tracks
                        ):
                            self.notify(
                                "Reconnect plug-ins from the sound or effects menu"
                            )
                    continue
                if suffix in (".mid", ".midi"):
                    tracks = midi_tracks(path)
                else:
                    key = add_audio(path, self.bank)
                    t = Track(path.stem, "Audio", sound="Audio")
                    t.clips = [
                        Clip(
                            self.audio.beat,
                            len(self.bank[key]) / self.song.spb,
                            audio=key,
                        )
                    ]
                    tracks = [t]
                self.edit(lambda tracks=tracks: self.song.tracks.extend(tracks))
                self.select(tracks[0])
                self.reveal()
            except Exception as exc:  # noqa: BLE001 - Report decoder errors per dropped file.
                self.notify_error(exc)

    def scan_recovery(self):
        self.recoveries = list(interrupted(self.root / "Recovery"))
        self.recovery_names = {p: describe(p) for p in self.recoveries}

    def discard_recovery(self, path):
        if (
            wx.MessageBox(
                "Permanently discard this recovery and its unfinished takes?\n"
                + self.recovery_names[path],
                self.brand,
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
                self,
            )
            == wx.YES
        ):
            try:
                retire(path)
            except OSError as exc:
                self.notify_error(exc)
            self.scan_recovery()
            if not self.recoveries:
                self.dismiss()
            self.refresh()

    def recover(self, path):
        if self.plugin_busy() or self.document_actions:
            return
        try:
            song, bank = restore(path)
            if not self.confirm():
                return
            self.document(song, bank)
            self.recovered_from = path
            self.saved = None
            self.refresh_title()
            self.notify("Recovered copy · Save to choose a new file")
        except Exception as exc:  # noqa: BLE001 - Keep a failed recovery available to retry.
            self.notify_error(exc)

    def export(self):
        if self.plugin_busy():
            return
        if self.song.end <= 0:
            return self.notify("Add a clip before exporting")
        if self.audio.recording:
            return self.notify("Stop recording before exporting")
        self.export_peak = None
        self.export_loop = False
        self.tail = 3
        self.show_panel("Export song")

    @document_action
    def check_peak(self):
        try:
            self.export_peak = self.render_export(None)
            self.refresh()
        except InterruptedError:
            self.notify("Peak check canceled")
        except Exception as exc:  # noqa: BLE001 - plug-in and render errors.
            self.notify_error(exc)

    def render_export(self, path):
        def approve(peak):
            if peak <= 1:
                return True
            dialog.Update(1000)
            return (
                wx.MessageBox(
                    f"The mix peaks at +{20 * math.log10(peak):.1f} dBFS and will clip. Save anyway?",
                    self.brand,
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
                    self,
                )
                == wx.YES
            )

        dialog = wx.ProgressDialog(
            "Export song",
            f"Writing {path.name}" if path else "Checking the mix",
            maximum=1000,
            parent=self,
            style=wx.PD_APP_MODAL | wx.PD_CAN_ABORT | wx.PD_AUTO_HIDE,
        )
        last = 0

        def progress(fraction):
            nonlocal last
            if time.monotonic() - last > 0.05:
                last = time.monotonic()
                if not dialog.Update(min(999, round(fraction * 1000)))[0]:
                    raise InterruptedError("Export canceled")

        try:
            return render_file(
                path,
                deepcopy(self.song),
                self.bank,
                self.audio.graph,
                self.export_loop,
                self.tail,
                progress,
                approve if path else None,
            )
        finally:
            dialog.Destroy()

    @document_action
    def write_file(self, midi=False):
        if self.plugin_busy():
            return
        ext = "mid" if midi else "wav"
        path = self.picker(
            "Export song",
            "MIDI|*.mid" if midi else "Stereo WAV|*.wav",
            True,
            self.song.title + "." + ext,
        )
        if not path:
            return
        if path.suffix.lower() != "." + ext:
            wx.MessageBox(f"Choose a .{ext} filename.", self.brand, parent=self)
            return
        try:
            if midi:
                export_midi(path, self.song)
                self.notify("MIDI exported")
            else:
                self.render_export(path)
            self.exported_path = path
            self.show_panel("Exported")
        except InterruptedError:
            self.notify("Export canceled · No file changed")
        except Exception as exc:  # noqa: BLE001 - Surface renderer and codec failures to the user.
            self.notify_error(exc)

    def show_panel(self, name):
        self.stop_listening()
        self.cancel_preview()
        if name in ("Devices", "Outputs"):
            self.restore_listening()
        if name == "Compose" and self.clip:
            relative = self.audio.beat - self.clip.start
            self.chord_start = (
                4 * int(relative // 4)
                if 0 <= relative < self.clip.length
                else self.step * 4
            )
            self.find_chord_bar()
        if name == "Mastering":
            self.master_amount = self.song.finish
            self.master_gain = self.song.finish_gain
        if name == "Recover":
            self.scan_recovery()
        self.quiet = False
        self.panel = name
        self.panel_box = None
        self.page = 0
        self.refresh()

    def dismiss(self):
        self.cancel_preview()
        self.audio.learn = False
        self.panel = None
        self.refresh()

    def add(self, kind, source=None):
        if kind == "Audio" and not source:
            self.menu(
                [
                    (title, lambda name=name: self.add("Audio", name))
                    for name, title in [
                        ("Voice", "Voice · Clean mono"),
                        ("Guitar", "Guitar · Clean amp"),
                        ("Line", "Line · Clean stereo"),
                    ]
                ]
            )
            return
        self.dismiss()
        if kind == "File":
            return self.browse()
        if kind == "Synth" and set(INSTRUMENTS) - {"Synth", "Kit", "Sampler"}:
            self.menu(
                [
                    (k, lambda k=k: self.add("instrument/" + k))
                    for k in INSTRUMENTS
                    if k not in ("Kit", "Sampler")
                ]
            )
            return
        kind = kind.removeprefix("instrument/")
        t = Track(kind, kind)
        if kind == "Sampler":
            path = self.picker(
                "Choose sample", "Audio|*.wav;*.flac;*.mp3;*.aiff;*.aif;*.ogg"
            )
            if not path:
                return
            try:
                t.sample = add_audio(path, self.bank)
            except Exception as exc:  # noqa: BLE001 - Report a decoder failure without adding a track.
                return self.notify_error(exc)
            t.name = path.stem
            preset(t, "One shot")
        elif kind in INSTRUMENTS:
            preset(t, next(iter(INSTRUMENTS[kind].presets)))
        elif kind == "Audio":
            t.name = source
            t.channel = 0 if source == "Line" else 1
            t.sound = "Clean amp" if source == "Guitar" else "Clean input"
            if source == "Guitar":
                t.effects = pack("Clean amp")
        elif kind == "Bus":
            t.sound = "Bus"
        elif kind == "Plugin":
            if not self.load_plugin(t, True):
                return
        else:
            t.sound = "External MIDI"
        if any(x.name == t.name for x in self.song.tracks):
            t.name += f" {len(self.song.tracks) + 1}"
        self.edit(lambda: self.song.tracks.append(t))
        self.select(t)
        self.reveal()
        self.tool = "song"
        self.editor = ""
        if kind in ("Audio", "External"):
            self.settings()
            self.show_panel("Devices")
        elif kind == "Plugin":
            self.settings()
            self.sound_menu()
        elif kind != "Bus":
            if self.devices.midi_in and not self.audio.live:
                self.audio.monitor(t.id, True)
            self.open_editor("Instrument")

    @document_action
    def load_plugin(self, t, instrument, item=None):
        return super().load_plugin(t, instrument, item)

    @document_action
    def plugin_ui(self, owner):
        return super().plugin_ui(owner)

    def connect_input(self, name, index):
        if self.audio.recording:
            return self.notify("Stop the take before switching devices")
        track = self.track
        request = self.input_request = object()

        def finish(granted):
            if self.closed or request is not self.input_request:
                return
            self.input_request = None
            if not granted:
                wx.MessageBox(
                    "Microphone access is unavailable. In System Settings → Privacy "
                    "& Security → Microphone, allow Starling and select the input "
                    "again. If access is restricted, contact your administrator.",
                    self.brand,
                    wx.OK | wx.ICON_WARNING,
                    self,
                )
                return
            if track is not self.track or not track or self.audio.recording:
                return
            if track.id in self.audio.live:
                self.audio.monitor(track.id, False)
            if self.connect(name, index) and name in self.devices.inputs:
                self.edit(lambda: setattr(track, "source", name))

        if sys.platform != "darwin":
            return finish(True)
        from .mac_input import authorize

        try:
            authorize(finish)
        except Exception as exc:  # noqa: BLE001 - Never attach if the OS check failed.
            self.input_request = None
            self.notify_error(exc)

    def save_listening(self):
        try:
            self.listening_settings.save(self.audio)
        except OSError:
            self.notify("Could not save listening preferences")

    def restore_listening(self):
        # Loading a document stays silent. Only an explicit listening action
        # can reopen hardware, and never fall back to another device by index.
        if not self.restore_pending:
            return
        self.restore_pending = False
        try:
            missing = self.listening_settings.reconnect(self.devices)
            if missing:
                self.notify("Unavailable · " + ", ".join(missing) + " · Check Devices")
        except (ValueError, OSError, TimeoutError) as exc:
            self.notify("Could not restore devices · " + str(exc))

    def connect(self, slot, index):
        if slot not in ("Main", "Headphones"):
            self.input_request = None
        if self.audio.recording:
            return self.notify("Stop the take before switching devices")
        try:
            self.devices.attach(slot, index)
            if slot in SLOTS:
                if index is None:
                    self.listening_settings.outputs.pop(slot, None)
                elif hasattr(index, "host"):
                    self.listening_settings.outputs[slot] = identity(index)
                self.save_listening()
        except Exception as exc:  # noqa: BLE001 - Report device initialization errors in the native dialog.
            return self.notify_error(exc)
        self.refresh()
        return True

    def ensure_output(self):
        self.restore_listening()
        a = self.audio
        if self.devices.outputs and any(
            slot not in a.muted
            and not (a.private_only if slot == "Main" else a.monitor_missing)
            for slot in self.devices.outputs
        ):
            return True
        if self.devices.outputs or a.monitor_missing or a.private_only:
            self.show_panel("Outputs")
            self.notify("No active listening output · Check mute and headphones")
        return False

    def listen_through(self, resume):
        if self.ensure_output():
            return True
        if (
            not self.devices.outputs
            and not self.audio.monitor_missing
            and not self.audio.private_only
        ):
            self.choose_playback(resume)
        return False

    def choose_playback(self, resume, advanced=False):
        audio = self.audio
        panel = self.panel
        selected = self.selected
        try:
            outputs = self.devices.catalog("output")
        except Exception as exc:  # noqa: BLE001 - Report unavailable backends in the editor.
            return self.notify_error(exc)
        if not outputs:
            self.show_panel("Devices")
            return self.notify("No audio outputs found")

        def play_through(choice):
            # A native popup may dispatch events before its callback runs.
            if (
                self.closed
                or audio is not self.audio
                or self.pending_files
                or panel != self.panel
                or selected != self.selected
                or audio.playing
                or audio.recording
                or audio.monitor_missing
                or self.devices.outputs
            ):
                return
            if (
                any(
                    t.id in audio.live and t.kind in ("Audio", "External")
                    for t in self.song.tracks
                )
                and not self.warn_mic()
            ):
                return
            if (
                self.connect("Main", choice)
                and "Main" in self.devices.outputs
                and self.ensure_output()
            ):
                resume()

        choices = list(outputs.items()) if advanced else device_choices(outputs)
        items = [
            (f"Play through {name}", lambda c=choice: play_through(c))
            for name, choice in choices
        ]
        if not advanced and len(choices) < len(outputs):
            items.append(
                ("Advanced · All drivers…", lambda: self.choose_playback(resume, True))
            )
        self.menu(
            items + [("", None), ("Devices…", lambda: self.show_panel("Devices"))]
        )

    def play(self):
        if self.listening is not None:
            return self.stop_listening()
        if self.audio.playing or self.listen_through(self.play):
            if not self.audio.playing:
                self.play_from = (
                    self.song.loop_in
                    if self.song.loop and self.audio.beat >= self.song.loop_out
                    else self.audio.beat
                )
            self.audio.play()
            self.collect()
            self.refresh()

    def stop(self):
        if self.listening is not None:
            return self.stop_listening()
        anchor = self.play_from if self.audio.playing else None
        missed = self.audio.recording and self.audio.punch and not self.audio.elapsed
        self.play_from = None
        self.audio.stop(anchor is None)
        if anchor is not None:
            self.audio.seek(anchor)
        if missed:
            self.notify("Nothing recorded · Punch not reached")
        self.collect()
        self.refresh()

    def arm(self, t):
        a = self.audio
        if a.recording:
            return self.notify("Stop recording to change armed tracks")
        if t.kind == "Bus":
            return
        if t.id in a.armed:
            a.armed.remove(t.id)
        elif t.kind == "Audio" and t.source not in self.devices.inputs:
            self.select(t)
            self.show_panel("Devices")
            return
        else:
            a.armed.add(t.id)
        self.refresh()

    def live(self, t):
        a = self.audio
        if t.kind == "Bus":
            return
        on = t.id not in a.live
        if on:
            if not self.listen_through(lambda: self.live(t)):
                return
            if t.kind in ("Audio", "External"):
                if t.source not in self.devices.inputs:
                    self.select(t)
                    self.show_panel("Devices")
                    return
                if (
                    "Main" in self.devices.outputs
                    and not a.private_only
                    and t.id not in a.private
                    and not self.warn_mic()
                ):
                    return
            a.panic = False
        a.monitor(t.id, on)
        self.refresh()

    def warn_mic(self):
        return (
            wx.MessageBox(
                "Live input may feed back through speakers. Use headphones or lower your monitor level first. Continue?",
                self.brand,
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
                self,
            )
            == wx.YES
        )

    def record(self):
        self.stop_listening()
        a = self.audio
        if a.recording:
            missed = a.punch and not a.elapsed
            a.record()
            if missed:
                self.notify("Nothing recorded · Punch not reached")
            self.collect()
            self.refresh()
            return
        if a.punch and not self.song.loop and a.beat >= a.punch[1]:
            return self.notify("Move before the punch to record")
        if not self.track or self.track.kind == "Bus" and not a.armed:
            return self.notify("Select an instrument or audio track to record")
        if not self.listen_through(
            lambda: (
                self.show_panel("Record")
                if not a.armed
                else self.notify("Output ready · Press Record to start")
            )
        ):
            return
        if (
            a.punch
            and self.song.loop
            and not (self.song.loop_in <= a.punch[0] < a.punch[1] <= self.song.loop_out)
        ):
            return self.notify(
                "Punch is outside the loop · Adjust the bars or turn off Loop"
            )
        if not a.armed:
            if self.panel != "Record":
                self.show_panel("Record")
                return
            if (
                self.track.kind == "Audio"
                and self.track.source not in self.devices.inputs
            ):
                return self.device_menu("Input")
            self.arm(self.track)
            if not a.armed:
                return
        if any(
            t.kind == "Audio"
            and t.id in a.armed
            and t.source not in self.devices.inputs
            for t in self.song.tracks
        ):
            return self.show_panel("Devices")
        self.dismiss()
        self.journal.snapshot(self.song, self.bank)
        self.take_warning = ""
        self.port_errors = self.device_errors()
        a.record()
        self.play_from = a.beat
        self.collect()
        self.refresh()

    def device_errors(self):
        return {
            (direction, slot, port.index): port.errors
            for direction, ports in (
                ("Input", self.devices.inputs),
                ("Output", self.devices.outputs),
            )
            for slot, port in ports.items()
        }

    def check_errors(self):
        current = self.device_errors()
        capturing = self.audio.recording or not self.audio.finished.empty()
        for key, count in current.items():
            if count <= self.port_errors.get(key, 0):
                continue
            direction, slot, _ = key
            if (
                direction == "Input"
                and capturing
                and any(
                    t.id in self.audio.armed and t.source == slot
                    for t in self.song.tracks
                )
            ):
                self.take_warning = "Input dropout · Check this take"
            if time.monotonic() > self.port_notice:
                self.notify(
                    f"{direction} dropout · {slot.split('  ·  ')[0][:32]} · Check Devices"
                )
                self.port_notice = time.monotonic() + 5
        self.port_errors = current

    def collect(self):
        self.check_errors()
        while not self.audio.finished.empty():
            passes = self.audio.finished.get_nowait()
            self.edit(lambda passes=passes: apply_passes(self.song, self.bank, passes))
            self.journal.snapshot(self.song, self.bank, True)
            self.autosave = 0
            self.notify(
                self.take_warning
                or "Take kept · Undo restores the previous performance"
            )

    def tick(self, e):
        if self.closed:
            return
        if self.pending_files and not self.busy():
            paths, self.pending_files = self.pending_files, []
            self.open_files(paths)
            if self.closed:
                return
        self.devices.poll()
        if self.devices.dead:
            self.journal.close(False)
            self.journal = Journal(self.root / "Recovery")
            self.journal.claim()
            self.audio.record_sink = self.journal.record
            self.devices.journal = self.journal
            self.devices.dead = False
            self.show_panel("Recover")
        a = self.audio
        if a.recording and not self.song.loop and a.punch and a.beat >= a.punch[1]:
            a.record()
        self.collect()
        if self.autosave and time.monotonic() > self.autosave and not a.recording:
            self.autosave = 0
            self.journal.snapshot(self.song, self.bank)
        for errors in [self.journal.errors, self.devices.alerts]:
            if not errors.empty():
                self.notify(errors.get_nowait())
        if a.learned:
            value, a.learned = a.learned, None
            a.learn = False
            self.assign_midi(value)
        for _ in range(128):
            if a.commands.empty():
                break
            ctrl, key, value = a.commands.get_nowait()
            if not key:
                {
                    "Record": self.record,
                    "Play": self.play,
                    "Stop": self.stop,
                    "Loop": self.toggle_loop,
                }[ctrl]()
                continue
            t = self.song.track(key)
            if t:
                self.doc.begin()
                if ctrl == "Level":
                    t.gain = value * 0.6 - 54
                else:
                    t.params[ctrl] = value
                if a.playing and (
                    self.write or (ctrl == "Level" and a.recording and key in a.armed)
                ):
                    pts = t.automation.setdefault(ctrl, [])
                    pts.append([a.beat, t.gain if ctrl == "Level" else value])
                    pts.sort()
                self.last_change = time.monotonic()
        if self.last_change and time.monotonic() - self.last_change > 0.35:
            self.last_change = 0
            self.finish()
            a.publish(self.song)
        if (
            a.playing
            or a.live
            or self.devices.inputs
            or any(a.voices.values())
            or self.last_change
        ):
            self.refresh()

    def release_key(self, code):
        key = self.held.pop(code, None)
        if key and not self.closed:
            self.note(*key, False)
            self.refresh()
        return key is not None

    def key_up(self, e):
        if not self.release_key(e.KeyCode):
            e.Skip()

    def release_keys(self):
        for code in tuple(self.held):
            self.release_key(code)

    def focus_lost(self, e):
        self.release_keys()
        e.Skip()

    def activate(self, e):
        if not e.GetActive():
            self.release_keys()
        e.Skip()

    def key(self, e):
        code = e.KeyCode
        if sys.platform == "darwin" and e.CmdDown() and code in (ord("H"), ord("Q")):
            e.Skip()
            return
        if self.panel and code == wx.WXK_ESCAPE:
            return self.dismiss()
        if code == wx.WXK_ESCAPE and not self.IsFullScreen():
            return self.escape()
        if code == wx.WXK_TAB and self.view.hot:
            self.view.keyboard(e)
            if self.view.focused:
                name = self.view.focused
                self.name_focus(
                    getattr(self.view, "tips", {}).get(name, name).split("|")[0]
                )
            return
        if self.panel and e.CmdDown():
            if self.panel == "Compose" and code in (ord("Z"), ord("Y")):
                return self.history(code == ord("Z") and not e.ShiftDown())
            if code == ord("W"):
                self.Close()
            return
        if self.keyboard and not e.CmdDown() and code in map(ord, self.piano_keys):
            if e.IsAutoRepeat() or not self.track:
                return
            # A native menu can consume a key-up. A fresh press must still play.
            self.release_key(code)
            pitch = 12 * (self.octave + 1) + self.piano_keys.index(chr(code))
            pair = self.track.id, pitch
            if self.note(*pair, True):
                self.held[code] = pair
                self.refresh()
            return
        if self.panel:
            if not self.view.keyboard(e) and code == wx.WXK_SPACE:
                self.stop() if self.audio.playing else self.play()
            return
        if (
            self.editor == "Instrument"
            and not self.keyboard
            and not e.CmdDown()
            and code == ord("A")
            and not e.ShiftDown()
        ):
            self.notify("Press K to play keys · Shift+A for automation")
            return
        super().key(e)

    def note(self, key, pitch, down):
        if down and not self.listen_through(lambda: self.tap(pitch)):
            return False
        self.audio.message(
            "Computer",
            mido.Message("note_on" if down else "note_off", note=pitch, velocity=99),
            key,
        )
        return True

    def shortcut(self, key, e):
        common = {
            "s": lambda: self.save(e.ShiftDown()),
            "n": self.new,
            "d": self.duplicate,
            "g": self.browse_events,
            "t": lambda: self.show_panel("Add track"),
        }
        actions = {
            " ": self.stop if self.audio.playing else self.play,
            "r": self.record,
            "l": self.toggle_loop,
            "k": self.performance,
            "b": self.grid,
            "x": self.split,
            "a": self.automate,
            wx.WXK_LEFT: lambda: self.adjacent_event(-1),
            wx.WXK_RIGHT: lambda: self.adjacent_event(1),
            wx.WXK_DELETE: self.delete_selection,
            wx.WXK_BACK: self.delete_selection,
            wx.WXK_RETURN: self.clip_editor,
        }
        fn = (common if e.CmdDown() else actions).get(key)
        if fn:
            fn()
        return bool(fn)

    def performance(self):
        self.keyboard = not self.keyboard
        if not self.keyboard:
            self.release_keys()
        self.notify(
            "Play keys " + " ".join(self.piano_keys) + " · Esc exits"
            if self.keyboard
            else "Keyboard off"
        )

    def escape(self):
        if self.panel:
            self.dismiss()
        elif self.keyboard:
            self.performance()
        elif self.quiet:
            self.clean()
        elif self.editor and self.expanded:
            self.expand()
        elif self.editor:
            self.open_editor("")
        elif self.automation:
            self.set_lane("")
        elif self.inspector and not self.quiet:
            self.hide_side()
        elif self.tool != "song" and not self.quiet:
            self.choose("song")
        else:
            super().escape()

    def close(self, e):
        if e.CanVeto() and (self.plugin_busy() or self.document_actions):
            e.Veto()
            return
        super().close(e)

    def dispose(self):
        self.closed = True
        if self.agent:
            self.agent.close()
            self.agent = None
        self.input_request = None
        self.pending_files.clear()
        self.timer.Stop()
        self.save_listening()
        self.devices.close()
        self.collect()
        self.journal.close(self.discarded or self.saved == self.song)


def main():
    if update.enabled() and update.recover():
        return
    args = sys.argv[1:]
    marker = failed = None
    if args[:1] == ["--updated"]:
        marker, args = Path(args[1]), args[2:]
    elif args[:1] == ["--update-failed"]:
        failed, args = True, args[1:]
    app = setup("Starling")
    win = Starling(os.environ.get("STARLING_TEST_PROFILE"))
    app.SetTopWindow(win)
    if args:
        win.ingest(args)
    win.Show()
    if marker:
        # The replaced version waits for this before it gives up its copy.
        wx.CallAfter(marker.touch)
    if update.enabled():
        win.look_for_update(failed)
    app.MainLoop()
    if win.update_copy:
        if win.update_state == "restart":
            update.install(update.installed(), win.update_copy, win.path)
        else:
            update.discard(win.update_copy.parent)
