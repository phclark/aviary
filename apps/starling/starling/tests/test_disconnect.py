"""Run the actual pump against synchronized virtual USB ports and a virtual clock."""

from types import SimpleNamespace

import numpy as np

from starling import devices
from starling.devices import BLOCK, RATE, Port, Studio
from starling.project import Song, Track
from starling.transport import Transport


def test_stalled_input_leaves_good_take_intact(monkeypatch):
    tracks = [Track(k, "Audio", source=k) for k in ("A", "B")]
    engine = Transport(Song(tracks=tracks))
    engine.armed.update(t.id for t in tracks)
    engine.count_bars = 0
    studio = Studio(engine)
    frames = BLOCK * 660
    ramp = np.arange(1, frames + 1, dtype=np.float32) / (2**20)
    progress = []

    class VirtualClock:
        now = 0.0
        block = 0

        def perf_counter(self):
            return self.now

        def set(self):
            pass

        def clear(self):
            pass

        def wait(self, timeout):
            when = (self.block + 1) * BLOCK / RATE
            self.now = min(self.now + timeout, when)
            if self.now < when:
                return
            if self.block == 660:
                studio.halt.set()
                return
            pos = self.block * BLOCK
            data = np.repeat(ramp[pos : pos + BLOCK, None], 2, axis=1)
            if self.block < 280:
                studio.inputs["A"].callback(data, BLOCK, None, False)
            studio.inputs["B"].callback(data, BLOCK, None, False)
            studio.outputs["Main"].callback(np.empty_like(data), BLOCK, None, False)
            self.block += 1

    clock = VirtualClock()
    studio.wake = clock
    monkeypatch.setattr(devices, "time", clock)

    def stream(**kw):
        return SimpleNamespace(
            start=lambda: None,
            abort=lambda: None,
            close=lambda: None,
            active=True,
            latency=0,
        )

    monkeypatch.setattr(
        devices.sd,
        "query_devices",
        lambda i: {
            "name": "Mock",
            "max_input_channels": 2,
            "max_output_channels": 2,
            "default_samplerate": RATE,
        },
    )
    monkeypatch.setattr(devices.sd, "InputStream", stream)
    monkeypatch.setattr(devices.sd, "OutputStream", stream)
    studio.inputs = {"A": Port(0, True, clock), "B": Port(1, True, clock)}
    studio.outputs = {"Main": Port(2, False, clock)}
    original = engine.process

    def process(n, inputs):
        progress.append(clock.now)
        return original(n, inputs)

    monkeypatch.setattr(engine, "process", process)
    try:
        engine.record()
        studio.pump()
        engine.stop()
        assert "A" not in studio.inputs and "B" in studio.inputs
        assert max(np.diff(progress)) < 0.05
        takes = engine.finished.get_nowait()
        take = next(v for v in takes if v.track_id == tracks[1].id)
        result = np.concatenate(take.chunks)[:, 0]
        np.testing.assert_array_equal(result, ramp)
        assert not studio.inputs["B"].errors
    finally:
        studio.close()
