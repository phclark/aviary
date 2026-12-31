import mido
import numpy as np

from starling.dsp import peak
from starling.project import Song, Track
from starling.transport import Transport, apply_passes


def test_live_while_stopped_and_record_dry():
    t = Track("Mic", "Audio", source="interface", channel=1, send=50)
    s = Song(tracks=[t])
    a = Transport(s)
    raw = np.full((512, 2), 0.1, np.float32)
    a.monitor(t.id, True)
    a.private.add(t.id)
    main, cue = a.process(512, {"interface": raw})
    assert peak(main) == 0 < peak(cue)
    assert a.position == 0 and not a.current
    a.armed.add(t.id)
    a.count_bars = 0
    a.record()
    a.process(512, {"interface": raw})
    a.input_lost("interface")
    assert not a.recording and t.id not in a.live
    apply_passes(s, a.bank, a.finished.get_nowait())
    assert np.array_equal(a.bank[t.clips[0].audio], raw)


def test_loop_partial():
    t = Track("Guitar", "Audio", source="jack")
    s = Song(tracks=[t], loop=True, loop_in=4, loop_out=4.125)
    a = Transport(s)
    a.count_bars = 0
    a.armed.add(t.id)
    a.record()
    raw = np.arange(8000, dtype=np.float32)[:, None] * 0.0001
    a.process(8000, {"jack": raw})
    a.stop()
    apply_passes(s, a.bank, a.finished.get_nowait())
    assert len(t.takes) == 3
    assert len(t.clips) == 1 and t.clips[0].audio == t.takes[1].audio
    assert len(a.bank[t.takes[-1].audio]) == 500


def test_count_and_commands():
    t = Track("Keys")
    s = Song(
        tracks=[t],
        mappings=[
            {
                "target": t.id,
                "control": "Brightness",
                "source": ["p", 0, "control_change", 71],
            },
            {"target": t.id, "control": "Record", "source": ["p", 0, "note_on", 50]},
        ],
    )
    a = Transport(s)
    a.live.add(t.id)
    a.armed.add(t.id)
    a.record()
    a.process(119900)
    a.message("p", mido.Message("note_on", note=60))
    a.process(200)
    a.message("p", mido.Message("control_change", control=71, value=127))
    a.process(500)
    a.message("p", mido.Message("note_off", note=60))
    a.message("p", mido.Message("note_on", note=50))
    a.stop()
    apply_passes(s, a.bank, a.finished.get_nowait())
    c = t.clips[0]
    assert len(c.notes) == 1 and c.notes[0].start == 0 and c.notes[0].pitch == 60
    assert c.expression == [[100 / s.spb, 100]]
    assert a.commands.get_nowait() == ("Brightness", t.id, 100)
    assert a.commands.get_nowait() == ("Record", None, None)


def test_silent_armed_midi_and_private_click():
    t = Track("Bass")
    s = Song(tracks=[t])
    a = Transport(s)
    a.armed.add(t.id)
    a.record()
    main, cue = a.process(512)
    assert peak(main) == 0 < peak(cue)
    a.stop()
    assert a.finished.empty()
    a.count_bars = 0
    a.record()
    a.process(512)
    a.message("port", mido.Message("note_on", note=60))
    assert not peak(a.process(512))
    a.stop()
    apply_passes(s, a.bank, a.finished.get_nowait())
    assert len(t.clips[0].notes) == 1
