"""GUI-thread commands for the song that is already open in the desktop editor."""

from copy import deepcopy
from pathlib import Path
from tempfile import mkdtemp

from starling.dsp import PACKS, render_file
from starling.instruments import INSTRUMENTS, PADS
from starling.project import export_midi, save, uid

from . import schema
from .edits import arrange


def track_state(t):
    return {
        "id": t.id,
        "name": t.name,
        "kind": t.kind,
        "sound": t.sound,
        "parameters": dict(t.params),
        "clips": len(t.clips),
        "takes": len(t.takes),
        "gain_db": t.gain,
        "pan": t.pan,
        "mute": t.mute,
        "solo": t.solo,
        "send": t.send,
        "bus": t.bus,
        "detector": t.detector,
        "plugin": bool(t.plugin),
        "automation": {name: len(points) for name, points in t.automation.items()},
        "effects": [
            {
                "id": e.id,
                "name": e.name,
                "amount": e.amount,
                "wet": e.wet,
                "branch": e.branch,
                "bypass": e.bypass,
                "plugin": bool(e.plugin),
            }
            for e in t.effects
        ],
    }


def clip_state(c):
    return {
        "id": c.id,
        "start": c.start,
        "length": c.length,
        "muted": c.muted,
        "audio": bool(c.audio),
        "notes": len(c.notes),
        "gain_db": c.gain,
        "midi": len(c.midi),
        "expression": len(c.expression),
        "controls": {key: len(points) for key, points in c.controls.items()},
    }


def delta(before, after):
    return {
        key: {"before": before.get(key), "after": value}
        for key, value in after.items()
        if before.get(key) != value
    }


def lane_changes(before, after):
    """Show points at the first difference, even when the point count is unchanged."""
    changes = {}
    for key in sorted(before.keys() | after.keys()):
        left, right = before.get(key, []), after.get(key, [])
        if left == right:
            continue
        offset = 0
        while offset < min(len(left), len(right)) and left[offset] == right[offset]:
            offset += 1
        changes[key] = {
            "offset": offset,
            "before": left[offset : offset + 8],
            "after": right[offset : offset + 8],
            "more": max(len(left), len(right)) > offset + 8,
        }
    return changes


def describe(before, after):
    def header(song):
        return {
            "title": song.title,
            "bpm": song.bpm,
            "sections": deepcopy(song.sections),
        }

    tracks = []
    for t in after.tracks:
        old = before.track(t.id)
        if t == old:
            continue
        changes = delta(track_state(old) if old else {}, track_state(t))
        lanes = lane_changes(old.automation if old else {}, t.automation)
        if lanes:
            changes["automation_points"] = lanes
        previous = {c.id: c for c in old.clips} if old else {}
        removed = previous.keys() - {c.id for c in t.clips}
        changed = [c for c in t.clips if previous.get(c.id) != c]
        clips = []
        for c in changed[:8]:
            prior = previous.get(c.id)
            details = delta(clip_state(prior) if prior else {}, clip_state(c))
            if prior and c.notes != prior.notes:
                details["pitch_examples"] = {
                    "before": [n.pitch for n in prior.notes[:8]],
                    "after": [n.pitch for n in c.notes[:8]],
                }
            clips.append({"id": c.id, "changes": details})
        tracks.append(
            {
                "id": t.id,
                "name": t.name,
                "changes": changes,
                "clips_changed": len(changed),
                "removed_clips": [clip_state(previous[key]) for key in sorted(removed)],
                "examples": clips,
            }
        )
    return {
        "song": delta(header(before), header(after)),
        "tracks": tracks,
        "removed_tracks": [
            track_state(t) for t in before.tracks if not after.track(t.id)
        ],
    }


class Session:
    """A capability and proposal belong to just one open document."""

    def __init__(self, win):
        self.win = win
        self.document = win.doc
        self.session_id = uid()
        self.pending = None
        self.last_edit = None
        self.undos = self.redos = 0

    def version(self):
        if self.win.closed or self.win.doc is not self.document:
            raise ValueError("Song closed. Inspect the open song again.")
        return f"{self.session_id}.{self.document.revision}"

    def check(self, version):
        if version != self.version():
            raise ValueError("Song changed. Inspect it and plan again.")
        w = self.win
        if (
            w.busy()
            or w.pending_files
            or w.panel
            or w.doc.pending is not None
            or w.gesture
            or w.held
            or w.hold_key
            or w.last_change
            or w.comparing
            or w.preview
            or w.listening is not None
            or w.audio.playing
            or w.audio.live
            or not w.audio.finished.empty()
            or not w.audio.commands.empty()
        ):
            raise ValueError(
                "Finish the current edit, close dialogs and stop playback, recording or Live before editing."
            )

    def media(self):
        # Only expose recordings still used by this song, never the undo pool.
        return {k: (k, len(self.win.bank[k])) for k in self.win.song.assets()}

    def inspect(self):
        w = self.win
        s = w.song
        return {
            "song_id": self.session_id,
            "version": self.version(),
            "title": s.title,
            "bpm": s.bpm,
            "sections": deepcopy(s.sections),
            "end_beat": s.end,
            "playhead": w.audio.beat,
            "playing": w.audio.playing,
            "recording": w.audio.recording,
            "selected_track": w.track.id if w.track else None,
            "selected_clip": w.clip.id if w.clip else None,
            "tracks": [dict(track_state(t), sample=t.sample or None) for t in s.tracks],
            "media": sorted(self.media()),
            "unsaved": w.saved != s,
        }

    def track(self, track_id, clip_id, offset, lane):
        t = self.win.song.track(track_id)
        if not t or offset < 0:
            raise ValueError("Invalid track or offset.")
        data = {
            "version": self.version(),
            "parameters": dict(t.params),
            "automation_lanes": list(t.automation),
        }
        if lane:
            if clip_id or lane not in t.automation:
                raise ValueError("Choose one existing track automation lane.")
            data["points"] = deepcopy(t.automation[lane][offset : offset + 128])
            data["total"] = len(t.automation[lane])
        elif clip_id:
            c = next((c for c in t.clips if c.id == clip_id), None)
            if not c:
                raise ValueError("Invalid clip.")
            data["notes"] = [
                {
                    "beat": n.start,
                    "pitch": n.pitch,
                    "length": n.length,
                    "velocity": n.velocity,
                }
                for n in c.notes[offset : offset + 128]
            ]
            data["total"] = len(c.notes)
            data["midi"] = deepcopy(c.midi[offset : offset + 128])
            data["expression"] = deepcopy(c.expression[offset : offset + 128])
            data["controls"] = {
                key: deepcopy(points[offset : offset + 128])
                for key, points in c.controls.items()
            }
        else:
            data["clips"] = [
                dict(clip_state(c), media=c.audio or None)
                for c in t.clips[offset : offset + 128]
            ]
            data["total"] = len(t.clips)
        return data

    def plan(self, version, actions):
        self.check(version)
        self.pending = None
        candidate, refs, warnings = arrange(
            self.win.song, actions, self.media(), self.win.bank
        )
        if candidate == self.win.song:
            raise ValueError("Edit has no effect.")
        token = uid()
        self.pending = token, version, candidate
        return {
            "proposal": token,
            "version": version,
            "new_tracks": refs,
            "end_beat": candidate.end,
            "tracks": len(candidate.tracks),
            "clips": sum(len(t.clips) for t in candidate.tracks),
            "changes": describe(self.win.song, candidate),
            "warnings": warnings,
        }

    def changed(self, message):
        w = self.win
        self.last_edit = self.version()
        w.journal.snapshot(w.song, w.bank)
        w.autosave = 0
        w.notify(message)
        # Hit regions can still have callbacks closing over the old snapshot.
        w.view.hot.clear()
        w.view.ranges.clear()
        w.view.Update()
        return self.inspect()

    def apply(self, proposal):
        if not self.pending or self.pending[0] != proposal:
            raise ValueError("Proposal expired. Plan again.")
        _, version, candidate = self.pending
        self.check(version)
        self.pending = None
        w = self.win
        focus = w.clip.id if w.clip else None
        w.edit(lambda: setattr(w.doc, "song", candidate), raise_errors=True)
        w.restore_selection(focus)
        if version != self.last_edit:
            self.undos = 0
        self.undos += 1
        self.redos = 0
        return self.changed("Agent edited this song · Undo to revert")

    def history(self, version, undo):
        self.check(version)
        w = self.win
        if version != self.last_edit or not (self.undos if undo else self.redos):
            raise ValueError(
                "No matching agent edit. Use the editor's history for manual changes."
            )
        self.pending = None
        w.history(undo, raise_errors=True)
        if self.version() == version:
            raise ValueError("No more history in that direction.")
        self.undos += -1 if undo else 1
        self.redos += 1 if undo else -1
        return self.changed("Agent undid an edit" if undo else "Agent redid an edit")

    def handle(self, song_id, command):
        self.version()
        if song_id != self.session_id:
            raise ValueError("The open song changed. Inspect the song again.")
        if isinstance(command, schema.Catalog):
            return {
                "instruments": {
                    name: {"presets": list(i.presets), "controls": list(i.controls)}
                    for name, i in INSTRUMENTS.items()
                },
                "pads": {str(k): v for k, v in PADS.items()},
                "packs": list(PACKS),
            }
        if isinstance(command, schema.Inspect):
            return self.inspect()
        if isinstance(command, schema.ReadTrack):
            return self.track(
                command.track_id, command.clip_id, command.offset, command.lane
            )
        if isinstance(command, schema.Plan):
            return self.plan(command.version, command.actions)
        if isinstance(command, schema.Apply):
            return self.apply(command.proposal)
        if isinstance(command, schema.HistoryEdit):
            return self.history(command.version, command.undo)
        if isinstance(command, schema.Export):
            self.check(command.version)
            return deepcopy(self.win.song), dict(self.win.bank)
        raise ValueError("Unknown command.")


def export_copy(output, command, song, bank):
    """Export a snapshot off the GUI thread. Never change the editor's save target."""
    if command.wav and song.end * 60 / song.bpm > 900:
        raise ValueError("The agent renderer supports up to 15 minutes.")
    output.mkdir(parents=True, exist_ok=True)
    folder = Path(mkdtemp(prefix="Starling-", dir=output))
    save(folder / "Song.starling", song, bank)
    result = {"version": command.version, "project": str(folder / "Song.starling")}
    if command.midi:
        export_midi(folder / "Notes.mid", song)
        result["midi"] = str(folder / "Notes.mid")
    if command.wav:
        try:
            result["sample_peak"] = render_file(folder / "Mix.wav", song, bank)
            result["wav"] = str(folder / "Mix.wav")
        except ValueError as exc:
            result["render_error"] = str(exc)
    return result
