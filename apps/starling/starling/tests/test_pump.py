"""Exercise the spawned audio process with real-time, in-memory PortAudio stand-ins."""

import tempfile
import time
from pathlib import Path
from threading import Event, Thread

import numpy as np
import pytest

from starling import worker
from starling.devices import BLOCK, RATE, Port, sd
from starling.project import Clip, Note, Song, Track
from starling.recovery import Journal
from starling.transport import Transport


@pytest.mark.parametrize("native_rate", [44100, 48000, 96000])
def test_rate_conversion_never_pads_a_live_block(monkeypatch, native_rate):
    from types import SimpleNamespace

    def open_stream(**kwargs):
        if kwargs["samplerate"] != native_rate:
            raise sd.PortAudioError("Test interface requires its native rate")
        return SimpleNamespace(start=lambda: None, latency=0)

    monkeypatch.setattr(
        sd,
        "query_devices",
        lambda i: {
            "name": "Virtual",
            "max_input_channels": 2,
            "default_samplerate": native_rate,
        },
    )
    monkeypatch.setattr(sd, "InputStream", open_stream)
    port = Port(0, True, Event())
    raw = np.full((port.frames, 2), 0.5, np.float32)
    blocks = []
    for _ in range(1200):
        port.callback(raw, len(raw), None, False)
        while port.input_ready():
            blocks.append(port.receive())
    samples = np.concatenate(blocks)
    assert len(samples) > 1195 * BLOCK
    assert not port.errors
    np.testing.assert_allclose(samples[512:], 0.5, atol=0.0001)


def test_continuous_recording_during_output_queue_changes(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(
        sd,
        "query_devices",
        lambda i: {
            "name": "Virtual",
            "max_input_channels": 2,
            "default_samplerate": RATE,
        },
    )
    monkeypatch.setattr(
        sd, "InputStream", lambda **kw: SimpleNamespace(start=lambda: None, latency=0)
    )
    port = Port(0, True, Event())
    t = Track("Ramp", "Audio", source="input")
    engine = Transport(Song(tracks=[t]))
    engine.count_bars = 0
    engine.armed.add(t.id)
    engine.record()
    data = np.arange(BLOCK * 120, dtype=np.float32) + 1
    for i, block in enumerate(data.reshape(-1, BLOCK)):
        port.callback(np.column_stack((block, block)), BLOCK, None, False)
        wait = (i % 30 + (BLOCK if i % 3 == 1 else 0)) / RATE
        engine.latency = {"input": port.recording_delay(wait, True)}
        engine.process(BLOCK, {"input": port.receive()})
    engine.stop()
    take = engine.finished.get_nowait()[0]
    np.testing.assert_array_equal(np.concatenate(take.chunks)[:, 0], data)


@pytest.mark.parametrize("backlog", [1, 3, 5])
def test_input_timing_after_backlog(monkeypatch, backlog):
    """The next real block after a callback backlog retains its capture position."""
    from types import SimpleNamespace

    monkeypatch.setattr(
        sd,
        "query_devices",
        lambda i: {
            "name": "Virtual",
            "max_input_channels": 2,
            "default_samplerate": RATE,
        },
    )
    monkeypatch.setattr(
        sd,
        "InputStream",
        lambda **kw: SimpleNamespace(start=lambda: None, latency=BLOCK / RATE),
    )
    port = Port(0, True, Event())
    t = Track("Input", "Audio", source="input")
    engine = Transport(Song(tracks=[t]))
    engine.armed.add(t.id)
    engine.count_bars = 0
    engine.record()
    for i in range(20):
        # Model a one-block interface delay and a burst of queued callbacks.
        for j in range(backlog if i == 8 else 1):
            buf = np.zeros((BLOCK, 2), np.float32)
            if i in (3, 14):
                buf[110, :] = 1
            port.callback(buf, BLOCK, None, False)
        assert port.input_ready()
        engine.latency = {"input": port.recording_delay(0, engine.recording)}
        engine.process(BLOCK, {"input": port.receive()})
    engine.stop()
    data = np.concatenate(engine.finished.get_nowait()[0].chunks)[:, 0]
    for block in (2, 13):
        assert (
            abs(np.argmax(data[block * BLOCK : (block + 1) * BLOCK]) - 110)
            < RATE / 1000
        )


def test_late_punch_boundary():
    t = Track("A", "Audio", source="in")
    engine = Transport(Song(tracks=[t]))
    engine.latency = {"in": 1920}
    engine.punch = (0.5, 1)
    engine.armed.add(t.id)
    engine.count_bars = 0
    engine.record()
    for _ in range(70):
        engine.process(512, {"in": np.ones((512, 2), np.float32)})
    engine.stop()
    take = engine.finished.get_nowait()[0]
    data = np.concatenate(take.chunks)
    assert len(data) == 15000 and np.min(data) == 1


def simulated(conn, path):
    from starling.devices import sd

    class Stream:
        active = True
        latency = 0

        def __init__(self, callback, **kwargs):
            self.stop = Event()
            self.cb = callback

        def start(self):
            def run():
                now = time.perf_counter()
                while not self.stop.is_set():
                    self.cb(np.zeros((512, 2), np.float32), 512, None, False)
                    now += 512 / 48000
                    self.stop.wait(max(0, now - time.perf_counter()))

            self.thread = Thread(target=run, daemon=True)
            self.thread.start()

        def abort(self):
            self.stop.set()

        def close(self):
            self.thread.join()

    sd.OutputStream = Stream
    device = {
        "name": "Silent port",
        "hostapi": 0,
        "max_input_channels": 0,
        "max_output_channels": 2,
        "default_samplerate": 48000,
    }
    sd.query_hostapis = lambda: [{"name": "Virtual"}]
    sd.query_devices = lambda i=None: [device] if i is None else device
    worker.serve(conn, path)


def drag_load(seconds=5):
    tracks = [
        Track(str(i), clips=[Clip(0, 1001, [Note(j, 60, 0.5) for j in range(1000)])])
        for i in range(8)
    ]
    with tempfile.TemporaryDirectory() as tmp:
        controller = worker.Controller(Song(tracks=tracks), {}, Journal(Path(tmp)))
        c = controller.connection
        orig = worker.serve
        worker.serve = simulated
        try:
            c.start()
        finally:
            worker.serve = orig
        try:
            c.attach("Main", next(iter(c.catalog("output").values())))
            controller.play()
            costs = []
            start = time.perf_counter()
            while time.perf_counter() - start < seconds:
                now = time.perf_counter()
                c.changes[tracks[0].id, "", "gain"] = -3 - len(costs) % 10
                c.poll()
                costs.append(time.perf_counter() - now)
                time.sleep(max(0, 1 / 30 - costs[-1]))
            print(
                "8000 notes, slider updates, device errors, median / p99 / max milliseconds",
                len(costs),
                c.outputs["Main"].errors,
                np.percentile(costs, [50, 99, 100]) * 1000,
            )
        finally:
            c.close()


if __name__ == "__main__":
    drag_load()
