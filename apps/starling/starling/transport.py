"""Block transport. The device worker owns rendering. GUI edits publish snapshots."""

import time
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, field
from math import ceil as math_ceil
from queue import SimpleQueue
from threading import RLock

import mido
import numpy as np

from .dsp import Graph, db, events, peak, prepare
from .instruments import INSTRUMENTS, release, shot, shot_frames, voice
from .project import RATE, Clip, Note, Song, uid


@dataclass
class Pass:
    track_id: str
    clip: Clip
    chunks: list = field(default_factory=list)
    full: bool = False
    origin: int = 0
    frames: int = 0


@dataclass
class Voice:
    note: int
    velocity: int
    age: int = 0
    held: int | None = None


def apply_passes(song, bank, passes):
    """Keep every pass. A partial last lap never replaces a complete take."""
    completed = set()
    for take in passes:
        t = song.track(take.track_id)
        if not t or take.clip.length <= 0:
            continue
        c = take.clip
        if take.chunks:
            c.audio = uid()
            bank[c.audio] = np.concatenate(take.chunks)
        elif not (c.notes or c.expression or c.controls or c.midi):
            continue
        if t.kind == "Kit":
            t.clips.append(c)
            continue
        if not t.takes:
            t.takes = deepcopy(t.clips)
        t.takes.append(c)
        if t.id not in completed or take.full:
            t.paste_take(c)
        if take.full:
            completed.add(t.id)


class Transport:
    def __init__(self, song=None, bank=None):
        self.song = prepare(deepcopy(song or Song()))
        self.bank = {} if bank is None else bank
        self.lock = RLock()
        self.graph = Graph()
        self.audition = None
        self.live = set()
        self.armed = set()
        self.private = set()
        self.inputs = {}
        self.meters = {}
        self.voices = defaultdict(dict)
        self.sustain = set()
        self.deferred = defaultdict(set)
        self.pressed = {}
        self.playing = False
        self.position = 0
        self.recording = False
        self.count = 0
        self.elapsed = 0
        self.passes = []
        self.current = {}
        self.finished = SimpleQueue()
        self.commands = SimpleQueue()
        self.midi = SimpleQueue()
        self.learn = False
        self.learned = None
        self.active_controls = {}
        self.click = False
        self.count_bars = 1
        self.head_click = True
        self.main_click = False
        self.click_gain = -15
        self.private_only = False
        self.custom = False
        self.head_level = -6
        self.main_level = -6
        self.muted = set()
        self.panic = False
        self.monitor_missing = False
        self.outgoing = None
        self.clocks = set()
        self.plugin_messages = defaultdict(list)
        self.record_sink = None
        self.punch = None
        self.latency = {}
        self.clock = 0
        self.tails = []
        self.finishing = False
        self.offset_ms = 0
        self.overlay = []
        self.last = np.zeros((2, 2), np.float32)
        self.transition = False
        self.output_lag = 0
        self.event_lag = 0

    @property
    def beat(self):
        return self.position / self.song.spb

    def publish(self, song, owned=False):
        snapshot = prepare(song if owned else deepcopy(song))
        snapshot.order()
        self.validate(snapshot, self.private)
        with self.lock:
            if self.recording and song.bpm != self.song.bpm:
                raise ValueError("Stop recording before changing tempo.")
            self.position = round(self.beat * snapshot.spb)
            self.song = snapshot
            if not self.recording:
                self.overlay = []
            for key, c in self.overlay:
                if snapshot.track(key):
                    snapshot.track(key).clips.append(c)
            keys = {t.id for t in song.tracks}
            self.live.intersection_update(keys)
            self.armed.intersection_update(keys)
            self.private.intersection_update(keys)
            for key in list(self.voices):
                if key not in keys:
                    self.voices.pop(key, None)

    @staticmethod
    def validate(song, private):
        for t in song.tracks:
            if t.id in private and (
                t.kind not in (*INSTRUMENTS, "Audio")
                or any(e.plugin for e in t.effects)
            ):
                raise ValueError(
                    "Private monitoring supports built-in effects and sounds only."
                )
            if t.kind == "Bus" and any(e.plugin for e in t.effects):
                raise ValueError("Put plug-ins on the track before the bus.")

    def seek(self, beat):
        with self.lock:
            if self.recording:
                return
            self.silence_external()
            self.position = max(0, round(beat * self.song.spb))

    def monitor(self, key, on):
        with self.lock:
            if on:
                self.panic = False
                self.live.add(key)
            else:
                self.live.discard(key)
                self.voices.pop(key, None)
                self.plugin_messages[key].append(
                    mido.Message("control_change", control=123, value=0)
                )
                self.silence_external()

    def silence_external(self):
        if self.outgoing:
            for t in self.song.tracks:
                if t.midi_out:
                    self.outgoing(
                        t.midi_out,
                        mido.Message(
                            "control_change",
                            control=123,
                            value=0,
                            channel=max(0, t.channel - 1),
                        ),
                    )
        for t in self.song.tracks:
            if t.kind == "Plugin":
                self.plugin_messages[t.id].append(
                    mido.Message(
                        "control_change",
                        control=123,
                        value=0,
                        channel=max(0, t.channel - 1),
                    )
                )

    def play(self):
        with self.lock:
            if self.playing:
                self.stop(rewind=False)
                return
            if self.song.loop and self.beat >= self.song.loop_out:
                self.seek(self.song.loop_in)
            self.playing = True
            self.panic = False
            if self.outgoing:
                for dest in self.clocks:
                    self.outgoing(dest, mido.Message("start"))

    def _new_pass(self):
        self.current = {
            key: Pass(key, Clip(self.beat, 0), origin=self.clock) for key in self.armed
        }
        self.pressed.clear()
        for key, voices in self.voices.items():
            if key in self.current:
                for token, v in voices.items():
                    if v.held is None:
                        self._press(key, token, v.note, v.velocity)

    def disconnect(self, port):
        with self.lock:
            for k, voices in self.voices.items():
                for token in list(voices):
                    if token[0] == port:
                        self._off(k, token)
            for k, token in list(self.pressed):
                if token[0] == port:
                    self._off(k, token)
            self.sustain = {p for p in self.sustain if p[1] != port}
            self.silence_external()

    def input_lost(self, source):
        with self.lock:
            for track in self.song.tracks:
                if track.kind not in ("Audio", "External") or track.source != source:
                    continue
                key = track.id
                take = self.current.pop(key, None)
                if take and take.chunks:
                    self.passes.append(take)
                self.live.discard(key)
                self.armed.discard(key)
                self.meters[key] = 0
            if not self.armed:
                self.end_capture()

    def _finish_pass(self, full):
        for pair in list(self.pressed):
            self._release(pair)
        for take in self.current.values():
            if take.clip.length > 0:
                take.full = full
                if self.song.track(
                    take.track_id
                ).kind == "Audio" and take.frames < round(
                    take.clip.length * self.song.spb
                ):
                    self.tails.append(take)
                self.passes.append(take)
                if self.song.track(take.track_id).kind == "Kit" and take.clip.notes:
                    self.overlay.append((take.track_id, take.clip))
                    self.song.track(take.track_id).clips.append(take.clip)
        self.current = {}

    def record(self):
        with self.lock:
            if self.recording:
                self.end_capture()
                return
            if not self.armed:
                raise ValueError("Arm a track first.")
            if not self.playing:
                if self.song.loop:
                    self.seek(self.song.loop_in)
                self.count = round(self.count_bars * 4 * self.song.spb)
                self.play()
            self.recording = True
            self.elapsed = 0
            self.passes = []
            if not self.count and self.inside_punch():
                self._new_pass()

    def inside_punch(self):
        return self.punch is None or round(
            self.punch[0] * self.song.spb
        ) <= self.position < round(self.punch[1] * self.song.spb)

    def end_capture(self):
        if self.recording:
            self._finish_pass(False)
            for take in self.passes:
                if take.chunks:
                    take.clip.length = take.frames / self.song.spb
            self.tails.clear()
            self.finishing = False
            if self.passes:
                self.finished.put(self.passes)
            self.recording = False
            self.passes = []
            self.count = 0

    def drain_input(self, timeout=0.6):
        # The pump keeps servicing live inputs until the last monitored sample arrives.
        with self.lock:
            self.finishing = True
            self._finish_pass(False)
        end = time.perf_counter() + timeout
        while self.tails and time.perf_counter() < end:
            time.sleep(0.002)

    def capture(self, t, raw):
        # The monotonic stream clock continues across loops and punch boundaries.
        lag = round(self.latency.get(t.source, 0) + self.offset_ms * RATE / 1000)
        block_start = self.clock - lag
        pending = [v for v in self.tails if v.track_id == t.id]
        current = self.current.get(t.id)
        if current:
            pending.append(current)
        for take in pending:
            expected = take.origin + take.frames
            size = (
                round(take.clip.length * self.song.spb)
                if take is not current
                else self.clock + len(raw) - take.origin
            )
            skip = max(0, expected - block_start)
            if skip >= len(raw):
                continue
            missing = max(0, min(size - take.frames, block_start - expected))
            chunk = raw[skip : skip + max(0, size - take.frames - missing)]
            if missing:
                chunk = np.pad(chunk, ((missing, 0), (0, 0)))
            if len(chunk):
                take.chunks.append(chunk.copy())
                take.frames += len(chunk)
                if self.record_sink:
                    self.record_sink({t.id: take})
            if take is not current and take.frames >= size:
                self.tails = [part for part in self.tails if part is not take]

    def replace_tracks(self, tracks):
        prepare(Song(tracks=tracks))
        changes = {t.id: t for t in tracks}
        with self.lock:
            self.song.tracks = [changes.get(t.id, t) for t in self.song.tracks]
            if not self.recording:
                self.overlay.clear()

    def update_controls(self, changes):
        with self.lock:
            for (owner, slot, key), value in changes.items():
                obj = self.song.track(owner) if owner else self.song
                if obj is None:
                    continue
                if slot in ("cue", "params"):
                    getattr(obj, slot)[key] = value
                elif slot:
                    effect = next((e for e in obj.effects if e.id == slot), None)
                    if effect:
                        setattr(effect, key, value)
                else:
                    setattr(obj, key, value)

    def stop(self, rewind=True):
        with self.lock:
            self.transition = True
            self.end_capture()
            self.playing = False
            if rewind:
                self.position = (
                    round(self.song.loop_in * self.song.spb) if self.song.loop else 0
                )
            self.silence_external()
            if self.outgoing:
                for dest in self.clocks:
                    self.outgoing(dest, mido.Message("stop"))

    def silence(self):
        with self.lock:
            self.stop(False)
            self.live.clear()
            self.voices.clear()
            self.sustain.clear()
            self.deferred.clear()
            self.panic = True
            self.graph.cache.clear()
            for plugin in self.graph.plugins.values():
                plugin.reset()

    def _press(self, key, token, pitch, vel):
        if key in self.current:
            self.pressed[key, token] = Note(
                max(0, self.current[key].clip.length - self.event_lag), pitch, 0.01, vel
            )

    def _release(self, pair):
        n = self.pressed.pop(pair, None)
        if n:
            c = self.current[pair[0]].clip
            n.length = max(0.01, c.length - self.event_lag - n.start)
            c.notes.append(n)

    def _off(self, key, token):
        self._release((key, token))
        v = self.voices[key].get(token)
        if v and v.held is None:
            v.held = v.age

    def message(self, port, msg, target=None, received=None):
        """A named target is a direct audition from an on-screen key or pad."""
        if msg.type not in (
            "note_on",
            "note_off",
            "control_change",
            "pitchwheel",
            "aftertouch",
            "polytouch",
        ):
            return
        with self.lock:
            self.event_lag = (
                (time.perf_counter() - received + self.output_lag) * self.song.bpm / 60
                if received
                else 0
            )
            kind = msg.type
            num = getattr(msg, "control", getattr(msg, "note", -1))
            value = getattr(msg, "value", getattr(msg, "velocity", 0))
            if kind == "note_on" and not value:
                kind = "note_off"
            route = [port, msg.channel, kind, num]
            if target is None and self.learn:
                if kind in ("note_on", "control_change") and self.learned is None:
                    self.learned = route
                return
            if target is None:
                for mapping in self.song.mappings:
                    if mapping["source"] != route:
                        continue
                    key = mapping["target"]
                    control = mapping["control"]
                    if control in ("Record", "Play", "Stop", "Loop"):
                        if value > 0 and (
                            kind == "note_on"
                            or not self.active_controls.get(tuple(route))
                        ):
                            self.commands.put((control, None, None))
                        self.active_controls[tuple(route)] = value
                    else:
                        val = value if control == "Root" else round(value * 100 / 127)
                        t = self.song.track(key)
                        if t:
                            if key in self.current:
                                clip = self.current[key].clip
                                at = max(0, clip.length - self.event_lag)
                                if control == "Brightness":
                                    clip.expression.append([at, val])
                                elif control != "Level":
                                    clip.controls.setdefault(control, []).append(
                                        [at, val]
                                    )
                                if kind == "control_change":
                                    clip.midi.append([at, msg.bytes()])
                            if control == "Level":
                                t.gain = val * 0.6 - 54
                            else:
                                t.params[control] = val
                            self.commands.put((control, key, val))
                    return
            token = port, msg.channel, num
            for t in self.song.tracks:
                k = t.id
                if t.kind in ("Audio", "Bus"):
                    continue
                if target:
                    if target != k:
                        continue
                elif (t.midi_source and port != t.midi_source) or (
                    t.channel and t.channel != msg.channel + 1
                ):
                    if kind == "note_off":
                        self._off(k, token)
                    continue
                monitor = k in self.live or bool(target)
                if k in self.current and kind not in ("note_on", "note_off"):
                    clip = self.current[k].clip
                    clip.midi.append(
                        [max(0, clip.length - self.event_lag), msg.bytes()]
                    )
                if kind == "note_on":
                    self._off(k, token)
                    self.deferred[k].discard(token)
                    if monitor:
                        self.panic = False
                        if len(self.voices[k]) >= 64:
                            self.voices[k].pop(next(iter(self.voices[k])))
                        self.voices[k][token] = Voice(num, value)
                    self._press(k, token, num, value)
                elif kind == "note_off":
                    if (k, port, msg.channel) in self.sustain:
                        self.deferred[k].add(token)
                    else:
                        self._off(k, token)
                elif kind == "control_change" and num == 64:
                    if value >= 64:
                        self.sustain.add((k, port, msg.channel))
                    else:
                        self.sustain.discard((k, port, msg.channel))
                        for note in list(self.deferred[k]):
                            if note[:2] == (port, msg.channel):
                                self._off(k, note)
                                self.deferred[k].remove(note)
                if monitor and t.kind == "Plugin":
                    self.plugin_messages[k].append(msg.copy(time=0))
                if monitor and t.kind == "External" and self.outgoing:
                    self.outgoing(t.midi_out, msg.copy(channel=max(0, t.channel - 1)))

    def _live_input(self, t, n, data):
        k = t.id
        if t.kind in ("Audio", "External"):
            raw = data.get(t.source)
            if raw is None:
                return None
            if t.audio_channel:
                idx = t.audio_channel - 1
                if idx >= raw.shape[1]:
                    return None
                raw = raw[:, [idx, idx]]
            else:
                raw = raw[:, :2] if raw.shape[1] > 1 else np.repeat(raw, 2, axis=1)
            self.meters[k] = peak(raw)
            if t.kind == "Audio" and (k in self.current or self.tails):
                self.capture(t, raw)
            if k in self.live:
                return raw
        if t.kind in INSTRUMENTS and self.voices[k]:
            buf = np.zeros((n, 2), np.float32)
            for token, v in list(self.voices[k].items()):
                buf += voice(
                    t,
                    v.age,
                    n,
                    v.note,
                    v.velocity,
                    v.held if v.held is not None else v.age + n,
                    self.bank,
                )
                v.age += n
                if shot(t):
                    if v.age >= shot_frames(t, v.note, self.bank):
                        del self.voices[k][token]
                elif (v.held is not None and v.age >= v.held + release(t)) or (
                    t.kind == "Kit" and v.age >= RATE
                ):
                    del self.voices[k][token]
            return buf

    def _block(self, n, data):
        song = self.song
        run = self.playing and not self.count
        streams = {}
        if self.recording and run and not self.finishing:
            if self.inside_punch() and not self.current:
                self._new_pass()
            if not self.inside_punch() and self.current:
                self._finish_pass(True)
        for t in song.tracks:
            buf = self._live_input(t, n, data)
            if buf is not None:
                streams[t.id] = buf
            if run and self.outgoing and t.kind == "External" and not t.mute:
                for ev in events(t, self.position, n, song.spb):
                    self.outgoing(t.midi_out, ev)
        if run and self.outgoing and self.clocks:
            interval = song.spb / 24
            for index in range(
                math_ceil(self.position / interval),
                math_ceil((self.position + n) / interval),
            ):
                for dest in self.clocks:
                    self.outgoing(
                        dest,
                        mido.Message(
                            "clock", time=(index * interval - self.position) / RATE
                        ),
                    )
        if self.current:
            for take in self.current.values():
                take.clip.length += n / song.spb
            self.elapsed += n
        self.clock += n
        suppressed = {
            k for k in self.current if k in self.live and song.track(k).kind != "Kit"
        }
        main, cue = self.graph.render(
            song,
            self.bank,
            self.position,
            n,
            running=run,
            inputs=streams,
            private=self.private,
            custom=self.custom,
            messages=self.plugin_messages,
            suppress=suppressed,
            audition=self.audition,
        )
        self.plugin_messages.clear()
        if self.count or (run and self.click):
            pos = (-self.count if self.count else self.position) + np.arange(n)
            tick = pos % song.spb
            note = np.where(pos % (4 * song.spb) < song.spb, 1400, 900)
            click = (
                db(self.click_gain)
                * np.sin(tick * (2 * np.pi / RATE) * note)
                * np.exp(-tick / 230)
            )[:, None]
            if self.main_click:
                main += click
            if self.head_click:
                cue += click
        if self.count:
            self.count -= n
        elif run:
            self.position += n
        if self.private_only or "Main" in self.muted:
            main.fill(0)
        if self.monitor_missing or "Headphones" in self.muted:
            cue.fill(0)
        return main * db(self.main_level), cue * db(self.head_level)

    def read_midi(self):
        with self.lock:
            while not self.midi.empty():
                self.message(*self.midi.get_nowait())
            self.event_lag = 0

    def process(self, n, data=None):
        with self.lock:
            self.read_midi()
            out = np.zeros((2, n, 2), np.float32)
            if self.panic:
                return out
            at = 0
            while at < n:
                size = n - at
                looping = self.playing and self.song.loop
                end = round(self.song.loop_out * self.song.spb)
                if self.count:
                    size = min(size, self.count)
                elif looping:
                    if self.position >= end:
                        self.position = round(self.song.loop_in * self.song.spb)
                    size = min(size, end - self.position)
                if self.punch and self.recording:
                    for boundary in self.punch:
                        left = round(boundary * self.song.spb) - self.position
                        if left > 0:
                            size = min(size, left)
                if size <= 0:
                    raise ValueError("Invalid loop bounds")
                inputs = {k: v[at : at + size] for k, v in (data or {}).items()}
                main, cue = self._block(size, inputs)
                out[0, at : at + size] = main
                out[1, at : at + size] = cue
                if self.transition:
                    length = min(size, 240)
                    blend = np.linspace(0, 1, length)[None, :, None]
                    out[:, at : at + length] = (
                        self.last[:, None, :] * (1 - blend)
                        + out[:, at : at + length] * blend
                    )
                    self.transition = False
                self.last = out[:, at + size - 1].copy()
                at += size
                if looping and self.position >= end:
                    if self.recording and not self.finishing:
                        self._finish_pass(True)
                    self.position = round(self.song.loop_in * self.song.spb)
                    self.silence_external()
                    self.transition = True
            return np.clip(np.nan_to_num(out), -1, 1)
