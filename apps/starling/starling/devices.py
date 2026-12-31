"""PortAudio and RtMidi adapters. Callbacks only exchange bounded blocks."""

import time
from collections import deque
from dataclasses import dataclass, field
from heapq import heappop, heappush
from itertools import count
from queue import SimpleQueue
from threading import Condition, Event, Thread

import mido
import numpy as np
import sounddevice as sd
from pedalboard.io import StreamResampler

from .project import RATE

BLOCK = 512


@dataclass(frozen=True)
class DeviceChoice:
    # PortAudio indexes are local to a particular enumeration.
    index: int = field(compare=False)
    name: str
    host: str
    inputs: int
    outputs: int
    default: bool = field(default=False, compare=False)

    def resolve(self, kind):
        matches = [d.index for d in devices(kind).values() if d == self]
        if not matches:
            raise ValueError(
                "Device changed or disconnected. Refresh devices and choose again."
            )
        if len(matches) != 1:
            raise ValueError(
                "Multiple devices match. Rename or disconnect one and refresh."
            )
        return matches[0]


def devices(kind):
    host = sd.query_hostapis()
    default = sd.default.device[0 if kind == "input" else 1]
    result = {}
    for i, d in enumerate(sd.query_devices()):
        if d["max_" + kind + "_channels"]:
            choice = DeviceChoice(
                i,
                d["name"].strip(),
                host[d["hostapi"]]["name"],
                d["max_input_channels"],
                d["max_output_channels"],
                i == default,
            )
            result[f"{choice.name}  ·  {choice.host}  [{i}]"] = choice
    return result


class Converter:
    """Carry fractional frames between native callbacks. Correct drift by a frame at a time."""

    def __init__(self, source, target, channels):
        self.resample = (
            StreamResampler(source, target, channels) if source != target else None
        )
        self.data = np.empty((0, channels), np.float32)

    def push(self, buf, correction=0):
        if self.resample:
            buf = self.resample.process(np.ascontiguousarray(buf.T)).T
        if correction and len(buf) > 2:
            ramp = np.linspace(0, 1, len(buf) - 1, dtype="float32")[:, None]
            middle = buf[1:] * ramp + buf[:-1] * (1 - ramp)
            buf = (
                middle
                if correction < 0
                else np.vstack(
                    [buf[0], buf[1:] * (1 - ramp) + buf[:-1] * ramp, buf[-1]]
                )
            )
        self.data = np.concatenate([self.data, buf])

    def pop(self, size):
        result = self.data[:size]
        self.data = self.data[size:]
        return (
            result
            if len(result) == size
            else np.pad(result, ((0, size - len(result)), (0, 0)))
        )


class Scheduler:
    def __init__(self, send):
        self.send = send
        self.cv = Condition()
        self.pending = []
        self.sequence = count()
        self.done = False
        self.thread = Thread(target=self.run, daemon=True)
        self.thread.start()

    def add(self, at, name, message):
        with self.cv:
            heappush(self.pending, (at, next(self.sequence), name, message))
            self.cv.notify()

    def run(self):
        while True:
            with self.cv:
                if self.done:
                    return
                if not self.pending:
                    self.cv.wait()
                    continue
                delay = self.pending[0][0] - time.perf_counter()
                if delay > 0:
                    self.cv.wait(delay)
                    continue
                _, _, name, msg = heappop(self.pending)
            self.send(name, msg)

    def close(self):
        with self.cv:
            self.done = True
            self.cv.notify()
        self.thread.join()


class Port:
    def __init__(self, index, input_port, event):
        info = sd.query_devices(index)
        direction = "input" if input_port else "output"
        channels = min(info["max_" + direction + "_channels"], 8 if input_port else 2)
        if not channels:
            raise ValueError("Unavailable audio channels")
        self.channels = channels
        self.blocks = deque(maxlen=5)
        self.event = event
        self.errors = 0
        self.capture_delay = None
        self.ready = False
        self.input = input_port
        self.last = time.perf_counter()
        self.index = index
        self.name = info["name"]
        cls = sd.InputStream if input_port else sd.OutputStream
        for rate in dict.fromkeys([RATE, int(info["default_samplerate"])]):
            self.frames = round(BLOCK * rate / RATE)
            self.rate = rate
            self.converter = (
                Converter(rate, RATE, channels)
                if input_port
                else Converter(RATE, rate, channels)
            )
            try:
                self.stream = cls(
                    device=index,
                    channels=channels,
                    dtype="float32",
                    samplerate=rate,
                    latency="low",
                    blocksize=self.frames,
                    callback=self.callback,
                )
                self.stream.start()
                return
            except sd.PortAudioError as err:
                if hasattr(self, "stream"):
                    self.stream.close()
                failure = err
        raise failure

    def callback(self, buf, frames, timing, status):
        self.last = time.perf_counter()
        if status:
            self.errors += 1
        if self.input:
            if len(self.blocks) == self.blocks.maxlen:
                self.errors += 1
            self.blocks.append(buf.copy())
        elif self.blocks:
            buf[:] = self.blocks.popleft()
            self.ready = True
        else:
            buf.fill(0)
            if self.ready:
                self.errors += 1
        self.event.set()

    def send(self, buf, primary=False):
        if self.channels == 1:
            buf = buf.mean(axis=1, keepdims=True)
        if len(self.blocks) == self.blocks.maxlen:
            self.errors += 1
        correction = -1 if len(self.blocks) > 2 else 1 if not self.blocks else 0
        self.converter.push(buf, 0 if primary else correction)
        while len(self.converter.data) >= self.frames:
            self.blocks.append(self.converter.pop(self.frames))

    def input_ready(self):
        """Carry partial converter output to the next callback, including at 44.1 kHz."""
        if len(self.converter.data) >= BLOCK:
            return True
        while len(self.blocks) > 2:
            self.blocks.popleft()
            self.errors += 1
            self.capture_delay = None
        while self.blocks and len(self.converter.data) < BLOCK:
            self.converter.push(self.blocks.popleft(), -1 if self.blocks else 0)
        return len(self.converter.data) >= BLOCK

    def receive(self):
        if not self.input_ready():
            raise RuntimeError("Input block is incomplete")
        return self.converter.pop(BLOCK)

    def gap(self):
        """A stalled port must never hold up other inputs or the playhead."""
        self.errors += 1
        self.capture_delay = None
        return np.zeros((BLOCK, self.channels), np.float32)

    def latency(self):
        """PortAudio reports device latency only. Include queued audio at each clock rate."""
        src, dest = (self.rate, RATE) if self.input else (RATE, self.rate)
        stages = self.converter
        conversion = stages.resample.input_latency / src if stages.resample else 0
        queued = len(self.blocks) * self.frames / self.rate + len(stages.data) / dest
        if self.input:
            queued = max(0, queued - BLOCK / RATE)
        return self.stream.latency + queued + conversion

    def recording_delay(self, output_wait, recording):
        # Queue lengths vary as callbacks arrive. Once a device is recording,
        # contiguous samples belong next to each other. The resampler already
        # handles clock drift. Re-anchor only when receive must discard blocks.
        if not recording or self.capture_delay is None or len(self.blocks) > 2:
            self.capture_delay = round((self.latency() + output_wait) * RATE)
        return self.capture_delay

    def close(self):
        self.stream.abort()
        self.stream.close()


class Studio:
    """Active devices are session-only. No default microphone or silent output fallback."""

    def __init__(self, transport):
        self.engine = transport
        self.outputs = {}
        self.inputs = {}
        self.midi_in = {}
        self.midi_out = {}
        self.alerts = SimpleQueue()
        self.wake = Event()
        self.halt = Event()
        self.thread = None
        self.scheduler = Scheduler(self.send_midi)
        self.epoch = 0
        self.engine.outgoing = self.schedule

    def schedule(self, name, msg):
        if msg.type in ("clock", "note_on", "note_off") and self.engine.playing:
            self.scheduler.add(self.epoch + msg.time, name, msg)
        else:
            if msg.type == "stop":
                with self.scheduler.cv:
                    self.scheduler.pending.clear()
            self.send_midi(name, msg)

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.halt.clear()
        self.thread = Thread(target=self.pump, name="Starling audio", daemon=True)
        self.thread.start()

    def pause_worker(self):
        self.halt.set()
        self.wake.set()
        if self.thread:
            self.thread.join()

    def attach(self, slot, choice):
        is_input = slot not in ("Main", "Headphones")
        table = self.inputs if is_input else self.outputs
        index = (
            None
            if choice is None
            else choice.resolve("input" if is_input else "output")
        )
        if slot in table and table[slot].index == index:
            return
        if index is not None and any(p.index == index for p in table.values()):
            raise ValueError("That device is already assigned.")
        port = None if index is None else Port(index, is_input, self.wake)
        self.pause_worker()
        try:
            old = table.pop(slot, None)
            if old:
                old.close()
            if port:
                table[slot] = port
            if slot == "Headphones" and not port:
                self.engine.monitor_missing = True
        finally:
            if self.outputs or self.inputs:
                if self.inputs:
                    for output in self.outputs.values():
                        # Leave time for the first two native callbacks to fill the converter.
                        while len(output.blocks) < 2:
                            output.blocks.append(
                                np.zeros((output.frames, output.channels), np.float32)
                            )
                self.start()

    def midi_input(self, name):
        if name in self.midi_in:
            self.midi_in.pop(name).close()
            self.engine.disconnect(name)
        else:
            self.midi_in[name] = mido.open_input(
                name,
                callback=lambda m: self.engine.midi.put(
                    (name, m, None, time.perf_counter())
                ),
            )

    def midi_output(self, name):
        if name not in self.midi_out:
            self.midi_out[name] = mido.open_output(name)

    def send_midi(self, name, msg):
        if name in self.midi_out:
            try:
                self.midi_out[name].send(msg)
            except Exception as exc:  # noqa: BLE001 - Detach a failed MIDI output without losing other devices.
                self.midi_out.pop(name, None)
                self.alerts.put(str(exc))

    def check_ports(self):
        for table in (self.outputs, self.inputs):
            for key, port in list(table.items()):
                if not port.stream.active or time.perf_counter() - port.last > 2:
                    table.pop(key, None)
                    if key == "Headphones":
                        self.engine.monitor_missing = True
                    if table is self.inputs:
                        self.engine.input_lost(key)
                    self.alerts.put(f"{key} disconnected. Check Devices.")
                    port.close()

    def pump(self):
        try:
            deadline = time.perf_counter() + 0.5
            while not self.halt.is_set():
                if time.perf_counter() > deadline:
                    self.check_ports()
                    deadline = time.perf_counter() + 0.5
                primary = self.outputs.get("Headphones") or self.outputs.get("Main")
                waiting = primary and len(primary.blocks) >= 2
                if waiting or (not self.inputs and not primary):
                    self.wake.wait(0.01)
                    self.wake.clear()
                    continue
                missing = {k for k, p in self.inputs.items() if not p.input_ready()}
                if missing:
                    # Allow the normal jitter of two native callbacks. A full output
                    # queue or another healthy input provides the clock after that.
                    now = time.perf_counter()
                    if (not primary and len(missing) == len(self.inputs)) or any(
                        now - self.inputs[k].last < 0.027 for k in missing
                    ):
                        self.wake.wait(0.002)
                        self.wake.clear()
                        continue
                wait = primary.latency() if primary else 0
                self.epoch = time.perf_counter() + wait
                self.engine.output_lag = wait
                self.engine.latency = {
                    k: p.recording_delay(wait, self.engine.recording)
                    for k, p in self.inputs.items()
                }
                inputs = {
                    name: port.gap() if name in missing else port.receive()
                    for name, port in self.inputs.items()
                }
                main, cue = self.engine.process(BLOCK, inputs)
                for name, port in list(self.outputs.items()):
                    port.send(cue if name == "Headphones" else main, port is primary)
        except Exception as exc:  # noqa: BLE001 - Finish active takes if a processor fails.
            self.engine.stop(False)
            self.alerts.put(f"Audio stopped · {exc}")

    def close(self):
        self.pause_worker()
        self.engine.stop(False)
        self.scheduler.close()
        for table in (self.midi_in, self.midi_out, self.outputs, self.inputs):
            for p in list(table.values()):
                try:
                    p.close()
                except Exception as exc:  # noqa: BLE001 - Continue closing all other ports.
                    self.alerts.put(str(exc))
            table.clear()
