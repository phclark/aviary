import mido
import numpy as np

from starling.dsp import peak
from starling.project import Song, Track
from starling.recovery import Journal
from starling.transport import Transport, apply_passes
from starling.worker import Controller


def test_worker_loopback(tmp_path):
    t = Track("Test", "Audio", source="mock")
    s = Song(tracks=[t])
    a = Controller(s, {}, Journal(tmp_path))
    c = a.connection
    c.start()
    try:
        a.armed.add(t.id)
        a.count_bars = 0
        a.offset_ms = 1000 * 512 / 48000
        a.record()
        raw = np.zeros((2048, 2), np.float32)
        raw[612] = 0.1
        c.call("process", len(raw), {"mock": raw})
        a.stop()
        apply_passes(s, a.bank, a.finished.get_nowait())
        assert np.argmax(a.bank[t.clips[0].audio][:, 0]) == 100
        a.publish(s)
        a.play()
        assert peak(c.call("process", 2048)) > 0
        assert a.position == 2048
    finally:
        c.close()


def test_drums():
    t = Track("Kit", "Kit")
    s = Song(loop=True, loop_out=0.125, tracks=[t])
    a = Transport(s)
    a.armed.add(t.id)
    a.count_bars = 0
    a.record()
    a.message("P", mido.Message("note_on", note=36))
    a.process(512)
    a.message("P", mido.Message("note_off", note=36))
    a.process(3750 - 512)
    assert peak(a.process(1024)) > 0
    a.stop()
    apply_passes(s, {}, a.finished.get_nowait())
    a.publish(s)
    assert len(a.song.tracks[0].clips) == 1
    a.silence()
    a.monitor(t.id, True)
    assert not a.panic
