"""Isolate the PortAudio worker, MIDI and DSP from wx's interpreter and GIL.

Only trusted local process messages cross this pipe. User files are decoded separately
as JSON and PCM. Only new sample IDs cross on an edit, never the full audio pool.
"""

import time
from copy import deepcopy
from multiprocessing import get_context
from queue import SimpleQueue
from types import SimpleNamespace

from .project import Clip
from .recovery import Journal
from .transport import Pass, Transport

CONFIG = (
    "audition",
    "private",
    "custom",
    "head_level",
    "main_level",
    "muted",
    "private_only",
    "head_click",
    "main_click",
    "click_gain",
    "count_bars",
    "click",
    "punch",
    "clocks",
    "offset_ms",
    "learn",
    "armed",
)
STATE = (
    "position",
    "playing",
    "recording",
    "count",
    "elapsed",
    "live",
    "meters",
    "monitor_missing",
    "panic",
)


def drain(queue):
    result = []
    while not queue.empty():
        result.append(queue.get_nowait())
    return result


def serve(conn, path):
    from .devices import Studio
    from .devices import devices as catalog

    audio = Transport()
    devices = Studio(audio)
    journal = Journal(path.parent)
    journal.path = path
    audio.record_sink = journal.record
    try:
        while True:
            op, args, changes = conn.recv()
            if op == "close":
                break
            error = None
            result = None
            try:
                with audio.lock:
                    audio.validate(audio.song, changes.get("private", audio.private))
                    for name, value in changes.items():
                        setattr(audio, name, value)
                if op == "publish":
                    song, media = args
                    audio.bank.update(media)
                    audio.publish(song, owned=True)
                elif op == "controls":
                    audio.update_controls(args[0])
                elif op == "tracks":
                    tracks, media = args
                    audio.bank.update(media)
                    audio.replace_tracks(tracks)
                elif op == "plugin":
                    audio.graph.load(*args)
                elif op == "catalog":
                    result = catalog(*args)
                elif op in ("attach", "midi_input", "midi_output"):
                    getattr(devices, op)(*args)
                elif op == "resume":
                    if "Headphones" in devices.outputs:
                        audio.monitor_missing = False
                elif op == "poll" and not devices.inputs and not devices.outputs:
                    audio.read_midi()
                elif op == "process":
                    result = audio.process(*args)
                elif op == "timing":
                    seconds = args[0]
                    costs = []
                    until = time.perf_counter() + seconds
                    while time.perf_counter() < until:
                        start = time.perf_counter()
                        audio.process(512)
                        costs.append(time.perf_counter() - start)
                    result = (len(costs), sum(t > 0.01066 for t in costs), max(costs))
                elif op != "poll":
                    if (
                        op in ("stop", "play", "record")
                        and audio.recording
                        and devices.inputs
                    ):
                        audio.drain_input()
                    getattr(audio, op)(*args)
            except Exception as exc:  # noqa: BLE001 - Return processor failures to the host over IPC.
                error = str(exc)
            with audio.lock:
                state = {k: getattr(audio, k) for k in STATE}
                state["armed"] = audio.armed
                state["current"] = {
                    k: Pass(k, Clip(v.clip.start, v.clip.length))
                    for k, v in audio.current.items()
                }
                state["learned"], audio.learned = audio.learned, None
                passes = drain(audio.finished)
                graph = (
                    dict(audio.graph.meters),
                    audio.graph.main_peak,
                    dict(audio.graph.reduction),
                )
            finished = []
            if passes:
                journal.close(False)
                finished = journal.unsaved
                journal = Journal(path.parent)
                journal.path = path
                audio.record_sink = journal.record
            ports = [
                {
                    k: (p.name, p.index, p.channels, p.errors)
                    for k, p in list(table.items())
                }
                for table in (devices.inputs, devices.outputs)
            ]
            status = ports + [list(devices.midi_in), list(devices.midi_out)]
            alerts = drain(devices.alerts) + drain(journal.errors)
            conn.send(
                (
                    error,
                    result,
                    state,
                    graph,
                    passes,
                    finished,
                    drain(audio.commands),
                    status,
                    alerts,
                )
            )
    except (EOFError, BrokenPipeError):
        pass
    finally:
        devices.close()
        journal.close(False)
        conn.close()


class Connection:
    def __init__(self, audio, journal):
        self.audio = audio
        self.journal = journal
        self.outputs = {}
        self.inputs = {}
        self.midi_in = []
        self.midi_out = []
        self.alerts = SimpleQueue()
        self.process = None
        self.known = set()
        self.config = {}
        self.dead = False
        self.changes = {}

    def start(self):
        if self.process:
            return
        ctx = get_context("spawn")
        self.pipe, other = ctx.Pipe()
        self.process = ctx.Process(
            target=serve, args=(other, self.journal.path), daemon=True
        )
        self.process.start()
        other.close()
        self.dead = False
        self.changes = {}
        beat = self.audio.beat
        self.publish(self.audio.song)
        for (owner, path), inst in self.audio.graph.plugins.items():
            import base64

            self.call(
                "plugin",
                owner,
                path,
                base64.b64encode(inst.raw_state).decode(),
                inst.is_instrument,
            )
        self.call("seek", beat)

    def publish(self, song):
        if not self.process:
            return
        new = {k: self.audio.bank[k] for k in song.assets() - self.known}
        self.changes.clear()
        self.call("publish", song, new)
        self.known.update(new)

    def poll(self):
        if self.process:
            try:
                self.flush() if self.changes else self.call("poll")
            except Exception as exc:  # noqa: BLE001 - Report worker failure on the next UI refresh.
                self.alerts.put(str(exc))

    def flush(self):
        if self.changes and self.process:
            pending, self.changes = self.changes, {}
            self.call("controls", pending)

    def call(self, op, *args):
        a = self.audio
        changed = {
            k: deepcopy(getattr(a, k))
            for k in CONFIG
            if getattr(a, k) != self.config.get(k)
        }
        try:
            self.pipe.send((op, args, changed))
            if not self.pipe.poll(30):
                raise TimeoutError("Audio process timed out")
            error, result, state, graph, passes, tags, commands, status, alerts = (
                self.pipe.recv()
            )
        except (OSError, EOFError, TimeoutError) as exc:
            self.dead = True
            self.close()
            a.playing = a.recording = False
            a.live.clear()
            a.monitor_missing = True
            raise RuntimeError(
                "Audio worker stopped. Open Recovery for interrupted audio."
            ) from exc
        self.config.update(changed)
        for k, v in state.items():
            if k == "learned" and not v:
                continue
            setattr(a, k, v)
        a.graph.meters, a.graph.main_peak, a.graph.reduction = graph
        for data in passes:
            a.finished.put(data)
        self.journal.unsaved.extend(tags)
        for event in commands:
            a.commands.put(event)
        for message in alerts:
            self.alerts.put(message)
        inputs, outputs, self.midi_in, self.midi_out = status

        def ports(d):
            return {
                k: SimpleNamespace(name=v[0], index=v[1], channels=v[2], errors=v[3])
                for k, v in d.items()
            }

        self.inputs, self.outputs = ports(inputs), ports(outputs)
        if error:
            raise ValueError(error)
        return result

    def catalog(self, kind, refresh=False):
        reconnect = []
        if refresh:
            # PortAudio caches its device list. Never restart with an open audio stream.
            if self.inputs or self.outputs:
                raise ValueError(
                    "Disconnect audio inputs and outputs before refreshing."
                )
            if self.audio.recording or self.audio.playing or self.audio.live:
                raise ValueError("Stop playback, recording and Live before refreshing.")
            # MIDI assignments are session-only. Preserve them by exact name.
            reconnect.extend(("midi_input", name) for name in self.midi_in)
            reconnect.extend(("midi_output", name) for name in self.midi_out)
            self.close()
        self.start()
        for op, name in reconnect:
            try:
                self.call(op, name)
            except ValueError as exc:
                self.alerts.put(f"Could not reconnect {name}: {exc}")
        return self.call("catalog", kind)

    def attach(self, slot, choice):
        self.start()
        self.call("attach", slot, choice)

    def midi_input(self, name):
        self.start()
        self.call("midi_input", name)

    def midi_output(self, name):
        self.start()
        self.call("midi_output", name)

    def close(self):
        if not self.process:
            return
        if not self.dead:
            try:
                self.pipe.send(("close", (), {}))
            except (OSError, EOFError):
                pass
        self.pipe.close()
        self.process.join(3)
        if self.process.is_alive():
            self.process.terminate()
            self.process.join()
        self.process = None
        self.known.clear()
        self.config.clear()
        self.outputs.clear()
        self.inputs.clear()
        self.midi_in.clear()
        self.midi_out.clear()


class Controller(Transport):
    """UI-side transport mirror. No physical devices open until the first assignment."""

    def __init__(self, song, bank, journal):
        super().__init__(song, bank)
        self.connection = Connection(self, journal)

    def dispatch(self, op, *args):
        if self.connection.process:
            return self.connection.call(op, *args)
        return getattr(super(), op)(*args)

    def publish(self, song):
        self.connection.flush()
        if self.connection.process and not self.recording and not self.overlay:
            from dataclasses import fields

            if [t.id for t in song.tracks] == [t.id for t in self.song.tracks] and all(
                getattr(self.song, f.name) == getattr(song, f.name)
                for f in fields(song)
                if f.name != "tracks"
            ):
                changed = [
                    t for t, prev in zip(song.tracks, self.song.tracks) if t != prev
                ]
                if changed:
                    song.order()
                    self.validate(song, self.private)
                    media = {
                        k: self.bank[k] for k in song.assets() - self.connection.known
                    }
                    self.connection.call("tracks", changed, media)
                    self.connection.known.update(media)
                    self.replace_tracks(deepcopy(changed))
                    return
        super().publish(song)
        self.connection.publish(song)

    def record(self):
        return self.dispatch("record")

    def play(self):
        return self.dispatch("play")

    def stop(self, rewind=True):
        return self.dispatch("stop", rewind)

    def seek(self, beat):
        return self.dispatch("seek", beat)

    def monitor(self, key, on):
        return self.dispatch("monitor", key, on)

    def message(self, port, msg, target=None):
        return self.dispatch("message", port, msg, target)

    def silence(self):
        return self.dispatch("silence")
