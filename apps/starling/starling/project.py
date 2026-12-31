"""Editable musical data. Beats are quarter notes. Media is immutable, stereo, at RATE."""

import io
import json
import os
import tempfile
import uuid
import zipfile
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from pathlib import Path

import mido
import numpy as np
import soundfile as sf
from pedalboard.io import StreamResampler

RATE = 48000
EXPRESSION_TYPES = ("control_change", "pitchwheel", "aftertouch", "polytouch")


def uid():
    return uuid.uuid4().hex


def stereo(data, rate=RATE):
    data = np.asarray(data, dtype=np.float32)
    if data.ndim == 1:
        data = data[:, None]
    if not len(data) or not np.isfinite(data).all():
        raise ValueError("Empty or invalid audio.")
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    if data.shape[1] != 2:
        raise ValueError(
            "Choose a mono or stereo recording. Split multichannel files into pairs first."
        )
    if rate != RATE:
        converter = StreamResampler(rate, RATE, 2)
        size = max(1, round(len(data) * RATE / rate))
        data = np.concatenate(
            [converter.process(np.ascontiguousarray(data.T)), converter.process()],
            axis=1,
        ).T
        data = np.pad(data[:size], ((0, max(0, size - len(data))), (0, 0)))
    return np.ascontiguousarray(data[:, :2], dtype=np.float32)


def import_audio(path):
    data, rate = sf.read(path, dtype="float32", always_2d=True)
    return stereo(data, rate)


def add_audio(path, bank):
    raw = Path(path).read_bytes()
    key = uid()
    bank[key] = import_audio(io.BytesIO(raw))
    bank["original/" + key] = raw
    return key


@dataclass
class Note:
    start: float
    pitch: int
    length: float = 0.25
    velocity: int = 96


@dataclass
class Clip:
    start: float = 0
    length: float = 4
    notes: list[Note] = field(default_factory=list)
    audio: str = ""
    offset: float = 0
    gain: float = 0
    fade_in: float = 0
    fade_out: float = 0
    muted: bool = False
    # Controller values follow the phrase. Each point is [local beat, 0..100].
    expression: list = field(default_factory=list)
    anchor: float | None = None
    controls: dict = field(default_factory=dict)
    midi: list = field(default_factory=list)
    id: str = field(default_factory=uid)

    @property
    def end(self):
        return self.start + self.length

    def resize(self, original, edge, delta, spb, bank):
        # Retain hidden note data and source samples so both edges are reversible.
        shortest = min(original.length, 0.0625)
        if edge == "right":
            end = original.length + delta
            if self.audio:
                end = min(end, len(bank[self.audio]) / spb - original.offset)
            self.length = max(shortest, end)
            return
        delta = min(original.length - shortest, max(-original.start, delta))
        if self.audio:
            delta = max(-original.offset, delta)
            self.offset = original.offset + delta
            self.anchor = (
                original.anchor if original.anchor is not None else original.start
            )
        else:
            for n, prev in zip(self.notes, original.notes):
                n.start = prev.start - delta
            self.expression = [[at - delta, v] for at, v in original.expression]
            self.controls = {
                key: [[at - delta, v] for at, v in pts]
                for key, pts in original.controls.items()
            }
            self.midi = [[at - delta, data] for at, data in original.midi]
        self.start = original.start + delta
        self.length = original.length - delta

    def slice(self, left, right):
        a, b = max(self.start, left), min(self.end, right)
        if b <= a:
            return None
        c = deepcopy(self)
        c.id = uid()
        c.start = a
        c.length = b - a
        skip = a - self.start
        if c.audio:
            if c.anchor is None:
                c.anchor = self.start
            c.offset += skip
            if skip:
                c.fade_in = 0
            if b < self.end:
                c.fade_out = 0
        c.notes = []
        for n in self.notes:
            if not 0 <= n.start < self.length:
                continue
            t = max(n.start, skip)
            duration = min(n.start + n.length, skip + c.length) - t
            if duration > 0:
                c.notes.append(Note(t - skip, n.pitch, duration, n.velocity))
        c.expression = [
            [t - skip, v] for t, v in self.expression if skip <= t < skip + c.length
        ]
        if skip and self.expression and self.expression[0][0] < skip:
            c.expression.insert(0, [0, curve(self.expression, skip, 0)])
        for name, pts in self.controls.items():
            lane = [[at - skip, v] for at, v in pts if skip <= at < skip + c.length]
            if pts and pts[0][0] < skip:
                lane.insert(0, [0, curve(pts, skip, 0)])
            c.controls[name] = lane
        c.midi = [
            [at - skip, data] for at, data in self.midi if skip <= at < skip + c.length
        ]
        return c


def curve(points, beat, default):
    if not points:
        return default
    return float(np.interp(beat, *zip(*points)))


@dataclass
class Effect:
    name: str
    amount: int = 40
    wet: int = 100
    bypass: bool = False
    branch: str = ""
    plugin: str = ""
    state: str = ""
    id: str = field(default_factory=uid)


@dataclass
class Track:
    name: str
    kind: str = "Synth"
    id: str = field(default_factory=uid)
    clips: list[Clip] = field(default_factory=list)
    takes: list[Clip] = field(default_factory=list)
    gain: float = -6
    pan: int = 0
    send: int = 0
    mute: bool = False
    solo: bool = False
    sound: str = "Soft keys"
    params: dict = field(default_factory=dict)
    sample: str = ""
    effects: list[Effect] = field(default_factory=list)
    detector: str = ""
    blend: int = 50
    bus: str = ""
    automation: dict = field(default_factory=dict)
    # Device names must be explicitly enabled in this session.
    source: str = ""
    midi_source: str = ""
    channel: int = 0
    midi_out: str = ""
    return_channel: int = 0
    plugin: str = ""
    state: str = ""

    @property
    def audio_channel(self):
        return self.return_channel if self.kind == "External" else self.channel

    def paste_take(self, clip, left=None, right=None):
        a = clip.start if left is None else max(left, clip.start)
        b = clip.end if right is None else min(right, clip.end)
        part = clip.slice(a, b)
        if part is None:
            return
        new = []
        for c in self.clips:
            if c.end <= a or c.start >= b:
                new.append(c)
            else:
                for fragment in (c.slice(c.start, a), c.slice(b, c.end)):
                    if fragment:
                        new.append(fragment)
        self.clips = sorted(new + [part], key=lambda c: c.start)

    def split(self, beat):
        for i, c in enumerate(self.clips):
            if c.start < beat < c.end:
                first = c.slice(c.start, beat)
                first.id = c.id
                self.clips[i : i + 1] = [first, c.slice(beat, c.end)]
                return True
        return False

    def flatten(self):
        return [c for c in self.clips if not c.muted]


@dataclass
class Song:
    title: str = "Untitled"
    bpm: int = 96
    tracks: list[Track] = field(default_factory=list)
    loop: bool = False
    loop_in: float = 0
    loop_out: float = 16
    sections: list = field(default_factory=list)
    master: float = 0
    finish: int = 0
    finish_gain: float = 0
    room: float = -6
    mappings: list = field(default_factory=list)
    cue: dict = field(default_factory=dict)
    key: int = 0
    minor: bool = False

    @property
    def spb(self):
        return RATE * 60 / self.bpm

    @property
    def end(self):
        return max((c.end for t in self.tracks for c in t.clips), default=0)

    def track(self, key):
        return next((t for t in self.tracks if t.id == key), None)

    def tempo(self, bpm):
        ratio = bpm / self.bpm
        moved = []
        for t in self.tracks:
            # Contiguous edits, including swipes from different takes, share a time origin.
            anchor = None
            end = None
            last_end = None
            for c in sorted((c for c in t.clips if c.audio), key=lambda c: c.start):
                if end is None or abs(c.start - end) > 1e-8:
                    anchor = c.start if c.anchor is None else c.anchor
                start = anchor + (c.start - anchor) * ratio
                if last_end is not None and c.start >= end and start < last_end - 1e-8:
                    raise ValueError(
                        "This tempo would overlap recordings. Move the later clip first."
                    )
                moved.append((c, anchor, start))
                last_end = start + c.length * ratio
                end = c.end
            for take in t.takes:
                if not take.audio:
                    continue
                origin = next(
                    (
                        a
                        for c, a, _ in moved
                        if c.start <= take.start < c.end
                        and any(c is item for item in t.clips)
                    ),
                    take.start if take.anchor is None else take.anchor,
                )
                moved.append((take, origin, origin + (take.start - origin) * ratio))
        for c, a, v in moved:
            c.anchor, c.start = a, v
        for t in self.tracks:
            for c in t.clips + t.takes:
                if c.audio:
                    c.length *= ratio
                    c.offset *= ratio
        self.bpm = bpm

    def order(self):
        # Every source must run before its bus and every detector before its target.
        result = []
        pending = {t.id: t for t in self.tracks}
        if len(pending) != len(self.tracks):
            raise ValueError("Duplicate track")
        deps = {t.id: set() for t in self.tracks}
        for t in self.tracks:
            if t.detector:
                deps[t.id].add(t.detector)
            if t.bus:
                if t.bus not in pending or pending[t.bus].kind != "Bus":
                    raise ValueError("Choose an existing bus")
                deps[t.bus].add(t.id)
        while pending:
            ready = [k for k in pending if not deps[k]]
            if not ready:
                raise ValueError("This connection loops back or has a missing source.")
            for k in ready:
                result.append(pending.pop(k))
                for d in deps.values():
                    d.discard(k)
        return result

    def assets(self):
        keys = {t.sample for t in self.tracks}
        keys.update(c.audio for t in self.tracks for c in t.clips + t.takes)
        return keys - {""}

    def remove(self, t):
        self.tracks.remove(t)
        for other in self.tracks:
            if other.bus == t.id:
                other.bus = ""
            if other.detector == t.id:
                other.detector = ""
        self.cue.pop(t.id, None)
        self.mappings = [m for m in self.mappings if m["target"] != t.id]


def decoded(doc):
    if doc["version"] != 1:
        raise ValueError("Unknown Starling project version.")
    song = Song(**doc["song"])
    if (
        not 30 <= song.bpm <= 300
        or not 0 <= song.loop_in < song.loop_out
        or song.loop_out - song.loop_in < 0.01
    ):
        raise ValueError("Invalid tempo or loop")
    song.tracks = [Track(**t) for t in song.tracks]
    for t in song.tracks:
        t.effects = [Effect(**e) for e in t.effects]
        for clips in (t.clips, t.takes):
            for i, item in enumerate(clips):
                c = Clip(**item)
                if c.length <= 0 or min(c.start, c.offset) < 0:
                    raise ValueError("Invalid clip")
                c.notes = [Note(**n) for n in c.notes]
                if any(
                    mido.Message.from_bytes(data).type not in EXPRESSION_TYPES
                    for _, data in c.midi
                ):
                    raise ValueError("Unexpected MIDI event")
                if any(
                    not (
                        0 <= n.pitch <= 127 and 0 <= n.velocity <= 127 and n.length > 0
                    )
                    for n in c.notes
                ):
                    raise ValueError("Invalid note")
                clips[i] = c
    song.order()
    return song


@contextmanager
def atomic(path):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(
        dir=path.parent, suffix=path.suffix, delete=False
    ) as f:
        name = f.name
    try:
        yield name
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def save(path, song, bank):
    with atomic(path) as tmp, zipfile.ZipFile(tmp, "w", allowZip64=True) as z:
        z.writestr(
            "project.json",
            json.dumps(
                {"version": 1, "song": asdict(song)},
                ensure_ascii=False,
                allow_nan=False,
            ),
        )
        for key in sorted(song.assets()):
            buf = io.BytesIO()
            sf.write(buf, bank[key], RATE, format="WAV", subtype="FLOAT")
            z.writestr("audio/" + key + ".wav", buf.getvalue())
            if "original/" + key in bank:
                z.writestr("original/" + key, bank["original/" + key])


def load(path):
    with zipfile.ZipFile(path) as z:
        song = decoded(json.loads(z.read("project.json")))
        bank = {
            k: import_audio(io.BytesIO(z.read("audio/" + k + ".wav")))
            for k in song.assets()
        }
        for key in song.assets():
            name = "original/" + key
            if name in z.namelist():
                bank[name] = z.read(name)
        return song, bank


class History:
    """Keep snapshots independent of the PCM pool. One gesture produces one entry."""

    def __init__(self, song=None):
        self.song = song or Song()
        self.past = []
        self.future = []
        self.pending = None
        self.revision = 0

    def begin(self):
        if self.pending is None:
            self.pending = deepcopy(self.song)

    def commit(self):
        before, self.pending = self.pending, None
        if before is None or before == self.song:
            return False
        self.past = (self.past + [before])[-60:]
        self.future.clear()
        self.revision += 1
        return True

    def step(self, undo):
        self.commit()
        src, dst = (self.past, self.future) if undo else (self.future, self.past)
        if src:
            dst.append(self.song)
            self.song = src.pop()
            self.revision += 1
            return True


def midi_tracks(path):
    midi = mido.MidiFile(path)
    result = []
    for lane in midi.tracks:
        beat = 0
        pressed = {}
        by_channel = {}
        expression = {}
        for msg in lane:
            beat += msg.time / midi.ticks_per_beat
            if msg.type in EXPRESSION_TYPES:
                expression.setdefault(msg.channel, []).append([beat, msg.bytes()])
            if msg.type not in ("note_on", "note_off"):
                continue
            ch = msg.channel
            key = ch, msg.note
            if msg.type == "note_on" and msg.velocity:
                pressed[key] = beat, msg.velocity
            elif key in pressed:
                start, vel = pressed.pop(key)
                by_channel.setdefault(ch, []).append(
                    Note(start, msg.note, max(beat - start, 0.01), vel)
                )
        for ch, notes in by_channel.items():
            length = max(n.start + n.length for n in notes)
            t = Track(lane.name or f"Channel {ch + 1}", "Kit" if ch == 9 else "Synth")
            from .instruments import preset

            preset(t, "Studio kit" if ch == 9 else "Soft keys")
            t.clips.append(
                Clip(
                    0,
                    length,
                    sorted(notes, key=lambda n: n.start),
                    midi=expression.get(ch, []),
                )
            )
            result.append(t)
    if not result:
        raise ValueError("No notes in MIDI file.")
    return result


def export_midi(path, song):
    midi = mido.MidiFile(ticks_per_beat=480)
    midi.add_track().append(
        mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(song.bpm))
    )
    for t in song.tracks:
        events = []
        channel = 9 if t.kind == "Kit" else max(0, t.channel - 1)
        for c in t.flatten():
            for at, data in c.midi:
                if not 0 <= at < c.length:
                    continue
                events.append(
                    (round((c.start + at) * 480), 1, mido.Message.from_bytes(data))
                )
            for n in c.notes:
                if not 0 <= n.start < c.length:
                    continue
                start = round((c.start + n.start) * 480)
                stop = max(
                    start + 1, round(min(c.end, c.start + n.start + n.length) * 480)
                )
                events.extend(
                    [
                        (
                            start,
                            2,
                            mido.Message("note_on", note=n.pitch, velocity=n.velocity),
                        ),
                        (stop, 0, mido.Message("note_off", note=n.pitch, velocity=0)),
                    ]
                )
        if not events:
            continue
        lane = midi.add_track(t.name)
        now = 0
        for tick, _, msg in sorted(events, key=lambda v: v[:2]):
            lane.append(msg.copy(time=tick - now, channel=channel))
            now = tick
    with atomic(path) as tmp:
        midi.save(tmp)
