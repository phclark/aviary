"""Shared block renderer for playback, live inputs, cue mixes and file delivery."""

import base64
import math
from bisect import bisect_left

import mido
import numpy as np
import pedalboard as pb
import soundfile as sf

from .instruments import INSTRUMENTS, release, shot, shot_frames, voice
from .project import RATE, Effect, atomic, curve

PACKS = {
    "Clean amp": [("Drive", 12, 48), ("Tone", 66, 100)],
    "Night Air": [("Tone", 75, 100), ("Delay", 45, 26), ("Reverb", 66, 21)],
    "Small room": [("Reverb", 25, 23)],
    "Warm tape": [("Drive", 27, 32), ("Chorus", 31, 18)],
    "Punch": [("Compressor", 52, 100), ("Drive", 21, 15)],
}


def pack(name):
    return [Effect(*args) for args in PACKS[name]]


def processor(name, v):
    p = v / 100
    if name == "Drive":
        return pb.Distortion(drive_db=p * 28)
    if name == "Tone":
        return pb.LowpassFilter(cutoff_frequency_hz=175 * 100**p)
    if name == "Delay":
        return pb.Delay(delay_seconds=0.285, feedback=p * 0.8, mix=1.0)
    if name == "Chorus":
        return pb.Chorus(rate_hz=0.2 + p * 3, mix=1.0)
    if name == "Reverb":
        return pb.Reverb(room_size=p, dry_level=0, wet_level=0.55)
    if name == "Compressor":
        return pb.Compressor(threshold_db=-36 * p, ratio=4, attack_ms=5, release_ms=135)
    if name == "High pass":
        return pb.HighpassFilter(cutoff_frequency_hz=35 * 50**p)
    raise ValueError(f"Unknown effect {name}")


EFFECTS = ("Drive", "Tone", "Delay", "Reverb", "Chorus", "Compressor", "High pass")


def db(value):
    return 0 if value <= -60 else 10 ** (value / 20)


def peak(data):
    return float(np.max(np.abs(data), initial=0))


def fx(proc, buf):
    # Use channel-major buffers even for spans at the end of a loop.
    n = len(buf)
    if n < 3:
        buf = np.pad(buf, ((0, 3 - n), (0, 0)))
    out = proc(np.ascontiguousarray(buf.T), RATE, reset=False).T
    if len(out) < n:
        out = np.pad(out, ((0, n - len(out)), (0, 0)))
    return out[:n]


def prepare(song):
    """Index immutable playback snapshots before handing them to the device worker."""
    for t in song.tracks:
        for c in t.clips:
            if c.midi:
                c.midi.sort(key=lambda v: v[0])
                c._cc_times = [at for at, _ in c.midi]
            if not c.notes:
                c.__dict__.pop("_index", None)
                continue
            ordered = sorted(c.notes, key=lambda note: note.start)
            c._lowest = min(note.pitch for note in ordered)
            c._index = (
                [note.start for note in ordered],
                ordered,
                max(note.length for note in ordered),
            )
    return song


def notes_at(c, start, n, spb, tail=RATE):
    if not hasattr(c, "_index"):
        return c.notes
    starts, notes, longest = c._index
    left = bisect_left(starts, (start - tail - 2) / spb - c.start - longest)
    right = bisect_left(starts, (start + n + 2) / spb - c.start)
    return notes[left:right]


def events(t, start, n, spb):
    result = []
    for c in t.flatten():
        if round(c.start * spb) >= start + n or round(c.end * spb) < start:
            continue
        midi = c.midi
        if midi and hasattr(c, "_cc_times"):
            first = bisect_left(c._cc_times, (start - 1) / spb - c.start)
            last = bisect_left(c._cc_times, (start + n + 1) / spb - c.start)
            midi = midi[first:last]
        for at, data in midi:
            if not 0 <= at < c.length:
                continue
            where = round((c.start + at) * spb) - start
            if 0 <= where < n:
                result.append(
                    mido.Message.from_bytes(data).copy(
                        channel=max(0, t.channel - 1), time=where / RATE
                    )
                )
        for note in notes_at(c, start, n, spb):
            if not 0 <= note.start < c.length:
                continue
            for kind, at in (
                ("note_on", c.start + note.start),
                ("note_off", min(c.end, c.start + note.start + note.length)),
            ):
                where = round(at * spb) - start
                if 0 <= where < n:
                    result.append(
                        mido.Message(
                            kind,
                            note=note.pitch,
                            velocity=note.velocity,
                            channel=max(0, t.channel - 1),
                            time=where / RATE,
                        )
                    )
    return sorted(result, key=lambda m: m.time)


def source(t, bank, start, n, spb, params, only_kick=False):
    out = np.zeros((n, 2), np.float32)
    one_shot = shot(t)
    for c in t.clips:
        if c.muted:
            continue
        a, b = round(c.start * spb), round(c.end * spb)
        if start + n <= a:
            continue
        tail = shot_frames(t, getattr(c, "_lowest", 0), bank) if one_shot else RATE
        if start >= b + tail:
            continue
        if c.audio:
            if only_kick:
                continue
            data = bank[c.audio]
            left = max(start, a)
            ix = round(c.offset * spb) + left - a
            m = min(start + n - left, b - left, len(data) - ix)
            if m <= 0:
                continue
            seg = data[ix : ix + m] * db(c.gain)
            if c.fade_in or c.fade_out:
                pos = np.arange(left, left + m)
                for delta, duration in (
                    (pos - a, c.fade_in),
                    (b - 1 - pos, c.fade_out),
                ):
                    if duration > 0:
                        seg *= np.minimum(1, delta / (RATE * duration))[:, None]
            out[left - start : left - start + m] += seg
        elif t.kind in INSTRUMENTS:
            for note in notes_at(c, start, n, spb, tail):
                if not 0 <= note.start < c.length:
                    continue
                if only_kick and note.pitch != 36:
                    continue
                at = a + round(note.start * spb)
                hold = max(1, min(round(note.length * spb), b - at))
                left = max(start, at)
                stop = min(start + n, at + hold + release(t))
                if one_shot:
                    stop = min(start + n, at + shot_frames(t, note.pitch, bank))
                if left < stop:
                    local = dict(params)
                    for key, pts in c.controls.items():
                        if key in local:
                            local[key] = curve(pts, (left - a) / spb, local[key])
                    if c.expression or t.automation.get("Brightness"):
                        offset = a if c.expression else 0
                        local = {
                            **local,
                            "Brightness": np.interp(
                                (np.arange(left, stop) - offset) / spb,
                                *zip(*(c.expression or t.automation["Brightness"])),
                            ),
                        }
                    sound = voice(
                        t,
                        left - at,
                        stop - left,
                        note.pitch,
                        note.velocity,
                        hold,
                        bank,
                        local,
                    ) * db(c.gain)
                    out[left - start : stop - start] += sound
    return out


def solo_tracks(song):
    audible = {t.id for t in song.tracks if t.solo}
    if audible:
        for t in song.order():
            if t.id in audible and t.bus:
                audible.add(t.bus)
        for t in reversed(song.order()):
            if t.bus and song.track(t.bus).solo:
                audible.add(t.id)
    return audible


class Graph:
    """One stateful graph per stream. Plug-ins are only instantiated by explicit trusted loads."""

    def __init__(self):
        self.cache = {}
        self.plugins = {}
        self.envelopes = {}
        self.meters = {}
        self.reduction = {}
        self.missing = set()
        self.main_peak = 0

    def load(self, owner, path, state="", instrument=False):
        instance = pb.load_plugin(path)
        if instance.is_instrument != instrument:
            raise ValueError("Wrong plug-in type")
        if state:
            instance.raw_state = base64.b64decode(state)
        self.plugins[(owner, path)] = instance
        return base64.b64encode(instance.raw_state).decode()

    def trusted_copy(self, song):
        graph = Graph()
        for t in song.tracks:
            for i, item in enumerate([t] + t.effects):
                if not item.plugin or (i and item.bypass):
                    continue
                if (item.id, item.plugin) not in self.plugins:
                    raise ValueError(
                        f"Reconnect the plug-in on {t.name} before export."
                    )
                graph.load(item.id, item.plugin, item.state, i == 0)
        return graph

    def effect(self, t, buf, slot):
        # A run of routed inserts forks once. Serial inserts close the split.
        parallel = None
        for e in t.effects:
            if e.branch in ("A", "B"):
                if parallel is None:
                    parallel = {"A": buf, "B": buf}
                parallel[e.branch] = self.insert(t, e, parallel[e.branch], slot)
            else:
                if parallel is not None:
                    buf = self.combine(parallel, t.blend)
                    parallel = None
                buf = self.insert(t, e, buf, slot)
        return self.combine(parallel, t.blend) if parallel is not None else buf

    @staticmethod
    def combine(paths, blend):
        return paths["A"] * (1 - blend / 100) + paths["B"] * (blend / 100)

    def insert(self, t, e, buf, slot):
        if e.bypass:
            return buf
        key = (t.id, slot, e.id)
        if e.plugin:
            proc = self.plugins.get((e.id, e.plugin))
            if proc is None:
                self.missing.add(t.id)
                return buf
        else:
            spec = (e.name, e.amount)
            if key not in self.cache or self.cache[key][0] != spec:
                self.cache[key] = (spec, processor(*spec))
            proc = self.cache[key][1]
        wet = e.wet / 100
        result = fx(proc, buf)
        return (1 - wet) * buf + wet * result

    def room(self, data, slot):
        key = ("room", slot)
        if key not in self.cache:
            self.cache[key] = processor("Reverb", 68)
        return fx(self.cache[key], data)

    def render(
        self,
        song,
        bank,
        start,
        n,
        *,
        running=True,
        inputs=None,
        messages=None,
        private=(),
        custom=False,
        suppress=(),
        audition=None,
    ):
        # 'private' receives only the direct post-insert signal. Never feed shared sends or detector taps.
        inputs = inputs or {}
        messages = messages or {}
        spb = song.spb
        beat = start / spb
        zero = np.zeros((n, 2), np.float32)
        main = zero.copy()
        cue = zero.copy()
        room = zero.copy()
        buses = {}
        cue_buses = {}
        keys = {}
        self.missing.clear()
        audible = solo_tracks(song)
        detectors = {t.detector for t in song.tracks}
        for t in song.order():
            if t.id in private and (
                t.kind not in INSTRUMENTS
                and t.kind != "Audio"
                or any(e.plugin for e in t.effects)
            ):
                raise ValueError(
                    "Private input monitoring requires built-in instruments and effects."
                )
            if t.kind == "Bus" and any(e.plugin for e in t.effects):
                raise ValueError(
                    "Use plug-ins on individual tracks before the monitor split."
                )
            params = dict(t.params)
            for k, v in t.automation.items():
                if k in params:
                    params[k] = curve(v, beat, params[k])
            playing = running and t.id not in suppress
            dry = source(t, bank, start, n, spb, params) if playing else zero.copy()
            if t.kind == "Plugin":
                inst = self.plugins.get((t.id, t.plugin))
                if inst is None:
                    self.missing.add(t.id)
                else:
                    stream = messages.get(t.id, []) + (
                        events(t, start, n, spb) if playing else []
                    )
                    raw = inst(
                        sorted(stream, key=lambda m: m.time),
                        sample_rate=RATE,
                        duration=n / RATE,
                        num_channels=2,
                        reset=False,
                    ).T
                    dry[: min(n, len(raw))] += raw[:n]
            if t.id in buses:
                dry += buses[t.id]
            incoming = inputs.get(t.id)
            isolated = t.id in private
            if incoming is not None and not isolated:
                dry += incoming
            if t.id in detectors:
                key = (
                    source(t, bank, start, n, spb, params, True)
                    if t.kind == "Kit" and playing
                    else dry
                )
                keys[t.id] = np.max(np.abs(key), axis=1)

            def lane(name, default, t=t):
                pts = t.automation.get(name)
                return (
                    np.interp(np.arange(start, start + n) / spb, *zip(*pts)).astype(
                        "float32"
                    )
                    if pts
                    else default
                )

            pan = lane("Pan", t.pan) / 100
            level = lane("Level", t.gain)
            level = (
                np.where(level <= -60, 0.0, 10 ** (level / 20))
                if isinstance(level, np.ndarray)
                else db(level)
            )
            fader = np.stack(
                [np.minimum(1, 1 - pan) * level, np.minimum(1, 1 + pan) * level],
                axis=-1,
            ).astype("float32")
            buf = self.effect(t, dry, "main") * fader
            listen = buf
            if custom and t.kind == "Bus":
                listen = self.effect(t, cue_buses.get(t.id, zero), "cue") * fader
            if t.detector:
                # Causal peak follower, invariant to device and export block boundaries.
                scale = np.exp((np.arange(n) + 1) / (RATE * 0.18))
                env = (
                    np.maximum(
                        np.maximum.accumulate(keys[t.detector] * scale),
                        self.envelopes.get(t.id, 0),
                    )
                    / scale
                )
                self.envelopes[t.id] = float(env[-1])
                reduction = np.minimum(15, env * 32)
                self.reduction[t.id] = float(reduction[-1])
                gain = (10 ** (-reduction / 20))[:, None]
                if listen is not buf:
                    listen *= gain
                buf *= gain
            if t.mute or (audible and t.id not in audible):
                self.meters[t.id] = 0
                continue
            send = lane("Room", t.send)
            room += buf * (
                (send[:, None] if isinstance(send, np.ndarray) else send) / 100
            )
            trim = db(song.cue.get(t.id, 0)) if custom else 1
            monitor = buf
            if t.bus:
                if t.bus not in buses:
                    buses[t.bus] = zero.copy()
                buses[t.bus] += buf
                if custom:
                    if t.bus not in cue_buses:
                        cue_buses[t.bus] = zero.copy()
                    cue_buses[t.bus] += listen * trim
            else:
                main += buf
                cue += listen * trim
            if isolated:
                live = (
                    self.effect(
                        t, incoming if incoming is not None else zero, "private"
                    )
                    * fader
                )
                cue += live * trim
                monitor = monitor + live
            self.meters[t.id] = peak(monitor)
        room = self.room(room, "main") * db(song.room)
        main += room
        cue += room * (db(song.cue.get("room", 0)) if custom else 1)
        self.meters["room"] = peak(room)
        amount, trim, makeup = (
            audition if audition is not None else (song.finish, 1, song.finish_gain)
        )
        for audio in (main, cue):
            audio *= db(song.master) * db(makeup)
            if amount:
                audio[:] = saturate(audio, amount)
            audio *= trim
        self.main_peak = peak(main)
        return main, cue


def saturate(values, amount):
    if not amount:
        return values
    drive = amount * 0.02
    return np.tanh(values * drive) / drive


class MasterStudy:
    """Measure the mix once. A histogram gives a cheap RMS match for every amount."""

    def __init__(self, song, bank, graph):
        from copy import deepcopy

        mix = prepare(deepcopy(song))
        mix.finish = 0
        mix.finish_gain = 0
        renderer = export_graph(mix, graph)
        counts = np.zeros(65537, dtype=np.int64)
        self.peak = 0
        stop = round(mix.end * mix.spb)
        for start in range(0, stop, 8192):
            buf, _ = renderer.render(mix, bank, start, min(8192, stop - start))
            if not np.isfinite(buf).all():
                raise ValueError("Check the levels on the master bus.")
            self.peak = max(self.peak, peak(buf))
            if peak(buf) > 0.001:
                levels = np.rint(np.minimum(abs(buf), 4) * 16384).astype(int)
                counts += np.bincount(levels.ravel(), minlength=len(counts))
        if not counts.sum():
            raise ValueError("No audible signal on Main. Check mute and solo.")
        self.values = np.flatnonzero(counts) / 16384
        self.weights = counts[counts > 0] / counts.sum()
        self.before = self.rms(0)
        # Start with clean gain. Round down to avoid overshooting the requested headroom.
        self.gain = max(-12, min(9, math.floor(-18 - 20 * math.log10(self.before))))
        crest = self.peak * db(self.gain)
        self.suggested = next(i for i in range(101) if saturate(crest, i) <= db(-1))

    def rms(self, amount, gain=0):
        signal = saturate(self.values * db(gain), amount)
        return math.sqrt(float(np.sum(signal**2 * self.weights)))

    def compare(self, amount, original, gain=0):
        after = self.rms(amount, gain)
        target = min(self.before, after)
        return (
            (0, target / self.before, 0) if original else (amount, target / after, gain)
        )


def export_graph(song, graph):
    if not any(t.clips for t in song.tracks):
        raise ValueError("Add a clip before exporting.")
    if any(t.kind == "External" and t.clips and not t.mute for t in song.tracks):
        raise ValueError(
            "Capture the external return to audio and mute the hardware track before exporting."
        )
    return (graph or Graph()).trusted_copy(song)


def render_file(
    path, song, bank, graph=None, loop=False, tail=3, progress=None, approve=None
):
    """Measure without a destination, or approve the rendered file before replacement."""
    from contextlib import nullcontext

    graph = export_graph(song, graph)
    first = round(song.loop_in * song.spb) if loop else 0
    end = round((song.loop_out if loop else song.end) * song.spb)
    if loop:
        from copy import deepcopy

        song = deepcopy(song)
        for t in song.tracks:
            t.clips = [
                part for c in t.clips if (part := c.slice(song.loop_in, song.loop_out))
            ]
    stop = end + (0 if loop else round(tail * RATE))
    prepare(song)
    highest = 0
    with (
        atomic(path) if path is not None else nullcontext() as tmp,
        (
            sf.SoundFile(tmp, "w", RATE, 2, format="WAV", subtype="PCM_24")
            if tmp
            else nullcontext()
        ) as f,
    ):
        for start in range(first, stop, 2048):
            main, _ = graph.render(song, bank, start, min(2048, stop - start))
            if not np.isfinite(main).all():
                raise ValueError("Non-finite signal. Check track effects.")
            highest = max(highest, peak(main))
            if f is not None:
                f.write(main)
            if progress:
                progress((start - first) / (stop - first))
        if approve and not approve(highest):
            raise InterruptedError("Export canceled")
    return highest
