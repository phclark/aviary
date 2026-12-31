"""Build and validate a detached candidate for one editor transaction."""

from copy import deepcopy

from starling.dsp import PACKS, pack
from starling.instruments import INSTRUMENTS, preset
from starling.project import Clip, Note, Track, uid

from .schema import (
    AddTrack,
    Automation,
    EditClip,
    Insert,
    Mix,
    Phrase,
    Recording,
    RemoveClip,
    RemoveTrack,
    Setup,
)


def ordered(items):
    beats = [item.beat for item in items]
    if beats != sorted(set(beats)):
        raise ValueError("Use distinct beats in ascending order.")


def notes(events, length):
    if any(n.beat >= length for n in events):
        raise ValueError("Note starts outside the clip.")
    return [Note(n.beat, n.pitch, n.length, n.velocity) for n in events]


def set_sound(track, sound):
    inst = INSTRUMENTS.get(track.kind)
    if not inst or sound not in inst.presets:
        raise ValueError("Choose a preset from the instrument catalog.")
    preset(track, sound)


def arrange(original, actions, media, bank):
    """Work on a detached song. No media buffers or live devices are edited."""
    if not 1 <= len(actions) <= 128:
        raise ValueError("Use one to 128 operations per edit.")
    song = deepcopy(original)
    tracks = {t.id: t for t in song.tracks}
    refs = {}
    warnings = set()

    def check_room(track, clip, allow):
        if any(
            c.id != clip.id and min(c.end, clip.end) - max(c.start, clip.start) > 1e-8
            for c in track.clips
        ):
            if not allow:
                raise ValueError(
                    "Clip overlaps another clip. Move it or explicitly set allow_overlap."
                )
            warnings.add(f"Overlapping clips will play together on {track.name}.")

    added = 0
    for op in actions:
        if isinstance(op, Setup):
            if op.title:
                song.title = op.title
            if op.bpm is not None and op.bpm != song.bpm:
                song.tempo(op.bpm)
            if op.sections is not None:
                ordered(op.sections)
                song.sections = [[s.beat, s.name] for s in op.sections]
            continue
        if isinstance(op, AddTrack):
            if op.ref == "main" or op.ref in tracks or len(song.tracks) >= 64:
                raise ValueError("Duplicate reference or track limit reached.")
            t = Track(op.name, op.kind, sound=op.kind)
            if op.sound or op.kind in INSTRUMENTS:
                set_sound(t, op.sound or next(iter(INSTRUMENTS[t.kind].presets)))
            if op.kind == "Sampler":
                if op.sample not in media:
                    raise ValueError("Choose a sample from the open song's media IDs.")
                t.sample = media[op.sample][0]
            elif op.sample:
                raise ValueError("Only a sampler accepts a sample.")
            song.tracks.append(t)
            tracks[op.ref] = t
            refs[op.ref] = t.id
            continue

        t = tracks.get(op.track)
        if not t:
            raise ValueError("Unknown track. Use its ID or a reference from this edit.")
        if isinstance(op, RemoveTrack):
            if op.track in refs:
                raise ValueError("Omit a new track instead of adding and removing it.")
            warnings.add(
                f"Remove {t.name} with {len(t.clips)} clips and {len(t.takes)} takes."
            )
            if t.id in song.cue:
                warnings.add(f"Remove the headphone mix setting for {t.name}.")
            if any(m["target"] == t.id for m in song.mappings):
                warnings.add(f"Remove MIDI Learn assignments for {t.name}.")
            for other in song.tracks:
                if other.bus == t.id:
                    warnings.add(f"Route {other.name} directly to main.")
                if other.detector == t.id:
                    warnings.add(f"Disconnect the detector on {other.name}.")
            song.remove(t)
            del tracks[op.track]
        elif isinstance(op, Mix):
            if (t.plugin or t.kind == "Plugin") and (op.sound or op.parameters):
                raise ValueError("Change this plug-in's sound in the desktop editor.")
            for lane, value in (
                ("Level", op.gain_db),
                ("Pan", op.pan),
                ("Room", op.send),
                *op.parameters.items(),
            ):
                if value is not None and t.automation.get(lane):
                    raise ValueError(
                        f"{lane} automation overrides this value. Edit or clear the lane first."
                    )
            if op.sound:
                if any(t.automation.get(name) for name in t.params):
                    warnings.add(
                        f"Existing automation overrides some preset controls on {t.name}."
                    )
                set_sound(t, op.sound)
            for key, value in op.parameters.items():
                if key not in t.params or not 0 <= value <= (
                    127 if key == "Root" else 100
                ):
                    raise ValueError("Invalid instrument parameter.")
                t.params[key] = value
            for attr, value in (
                ("gain", op.gain_db),
                ("pan", op.pan),
                ("mute", op.mute),
                ("name", op.name),
                ("solo", op.solo),
                ("send", op.send),
            ):
                if value is not None:
                    setattr(t, attr, value)
            if op.append_pack:
                if (
                    op.append_pack not in PACKS
                    or len(t.effects) + len(PACKS[op.append_pack]) > 16
                ):
                    raise ValueError("Unknown pack or too many inserts.")
                t.effects.extend(pack(op.append_pack))
            if op.bus:
                if op.bus != "main" and op.bus not in tracks:
                    raise ValueError("Unknown bus.")
                t.bus = "" if op.bus == "main" else tracks[op.bus].id
        elif isinstance(op, Insert):
            effect = next((e for e in t.effects if e.id == op.effect), None)
            if not effect or effect.plugin:
                raise ValueError("Choose a built-in insert by its effect ID.")
            for key in ("amount", "wet", "bypass"):
                if getattr(op, key) is not None:
                    setattr(effect, key, getattr(op, key))
        elif isinstance(op, Automation):
            ordered(op.points)
            limits = {"Level": (-60, 6), "Pan": (-100, 100), "Room": (0, 100)}
            if t.kind in INSTRUMENTS and not t.plugin:
                for name in INSTRUMENTS[t.kind].controls:
                    limits[name] = (0, 127 if name == "Root" else 100)
            if op.lane not in limits:
                raise ValueError("Choose a mixer lane or a control on this instrument.")
            lo, hi = limits[op.lane]
            if any(not lo <= p.value <= hi for p in op.points):
                raise ValueError("Automation value out of range.")
            if t.automation.get(op.lane):
                verb = "Replace" if op.points else "Clear"
                warnings.add(f"{verb} {op.lane} automation on {t.name}.")
            if op.points:
                t.automation[op.lane] = [[p.beat, p.value] for p in op.points]
            else:
                t.automation.pop(op.lane, None)
        elif isinstance(op, Phrase):
            if t.kind not in INSTRUMENTS:
                raise ValueError("Choose a built-in instrument for notes.")
            added += len(op.notes) * op.copies
            if added > 16384:
                raise ValueError("Too many notes in this edit.")
            for i in range(op.copies):
                clip = Clip(
                    op.start + op.length * i, op.length, notes(op.notes, op.length)
                )
                check_room(t, clip, op.allow_overlap)
                t.clips.append(clip)
        elif isinstance(op, Recording):
            if t.kind != "Audio" or op.media not in media:
                raise ValueError(
                    "Choose a recording from this song and an audio track."
                )
            key, frames = media[op.media]
            clip = Clip(op.start, frames / song.spb, audio=key)
            check_room(t, clip, op.allow_overlap)
            t.clips.append(clip)
        elif isinstance(op, (EditClip, RemoveClip)):
            clip = next((c for c in t.clips if c.id == op.clip), None)
            if not clip:
                raise ValueError("Unknown clip on that track.")
            if isinstance(op, RemoveClip):
                warnings.add(
                    f"Remove clip {clip.id} at beat {clip.start:g} on {t.name}."
                )
                t.clips.remove(clip)
                continue
            if op.duplicate:
                clip = deepcopy(clip)
                clip.id = uid()
                clip.start = clip.end
                clip.anchor = None
                t.clips.append(clip)
            if op.start is not None:
                clip.start, clip.anchor = op.start, None
            if op.length is not None:
                clip.resize(
                    deepcopy(clip), "right", op.length - clip.length, song.spb, bank
                )
                if abs(clip.length - op.length) > 1e-8:
                    raise ValueError(
                        "Length exceeds the recording or is below the minimum clip duration."
                    )
            if op.start is not None or op.duplicate or op.length is not None:
                check_room(t, clip, op.allow_overlap)
            if op.muted is not None:
                clip.muted = op.muted
            if op.replace_notes or op.transpose:
                if clip.audio or t.kind not in INSTRUMENTS:
                    raise ValueError("Note changes require an instrument clip.")
                if op.replace_notes:
                    if clip.midi or clip.expression or clip.controls:
                        if not op.expression:
                            raise ValueError(
                                "Choose keep or clear for existing expression, bends and controllers."
                            )
                        warnings.add(
                            f"{op.expression.title()} recorded expression on {t.name}."
                        )
                        if op.expression == "clear":
                            clip.midi, clip.expression, clip.controls = [], [], {}
                    warnings.add(f"Replace {len(clip.notes)} notes on {t.name}.")
                    clip.notes = notes(op.replace_notes, clip.length)
                for n in clip.notes:
                    n.pitch += op.transpose
                    if not 0 <= n.pitch <= 127:
                        raise ValueError("Pitch out of range.")
    song.order()
    if song.end > 16384 or sum(len(t.clips) for t in song.tracks) > 4096:
        raise ValueError("Agent edits support up to 16,384 beats and 4,096 clips.")
    if sum(len(c.notes) for t in song.tracks for c in t.clips) > 65536:
        raise ValueError("Agent edits support up to 65,536 notes.")
    return song, refs, sorted(warnings)
