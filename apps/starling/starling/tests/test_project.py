import numpy as np
import pytest
import soundfile as sf

from starling.dsp import Graph, pack, peak, render_file
from starling.instruments import preset
from starling.project import (
    RATE,
    Clip,
    History,
    Note,
    Song,
    Track,
    export_midi,
    load,
    midi_tracks,
    save,
)


def test_render_roundtrip(tmp_path):
    song = Song(bpm=120)
    song.tracks = [
        Track("Keys", clips=[Clip(0, 2, [Note(0, 62, 1)])], effects=pack("Night Air")),
        Track("Test", "Audio", clips=[Clip(1, 1, audio="pcm")]),
    ]
    bank = {"pcm": np.ones((RATE // 2, 2), np.float32) * 0.1}
    save(tmp_path / "Test.starling", song, bank)
    new, media = load(tmp_path / "Test.starling")
    assert new == song
    assert np.array_equal(bank["pcm"], media["pcm"])
    p = tmp_path / "out.wav"
    assert 0 < render_file(p, new, media, tail=0.25) < 1
    data, sr = sf.read(p)
    assert sr == RATE and data.shape == (60000, 2) and peak(data[RATE:]) > 0
    export_midi(tmp_path / "test.mid", song)
    assert midi_tracks(tmp_path / "test.mid")[0].clips[0].notes[0].length == 1


def test_history_and_comp():
    t = Track("Take", "Audio", clips=[Clip(0, 8, audio="a")])
    hist = History(Song(tracks=[t]))
    hist.begin()
    t.paste_take(Clip(0, 8, audio="b"), 3, 5)
    assert [c.offset for c in t.clips] == [0, 3, 5]
    hist.commit()
    hist.step(True)
    assert len(hist.song.tracks[0].clips) == 1
    hist.step(False)
    assert hist.song.tracks[0].split(6)
    assert hist.song.tracks[0].clips[-1].offset == 6


def test_bus_and_cue():
    s = Song()
    g = Graph()
    a, b = Track("A", "Audio", gain=0), Track("B", "Bus", gain=0)
    s.tracks = [b, a]
    a.bus = b.id
    v = np.ones((512, 2), np.float32) * 0.1
    main, cue = g.render(s, {}, 0, 512, inputs={a.id: v})
    assert np.allclose(main, v) and np.allclose(main, cue)
    a.detector = b.id
    with pytest.raises(ValueError):
        s.order()
    a.bus = a.detector = ""
    s.cue[a.id] = -6
    a.send = 100
    a.effects = pack("Clean amp")
    main, cue = g.render(s, {}, 0, 512, inputs={a.id: v}, custom=True, private={a.id})
    assert peak(main) == 0 and peak(cue) > 0
    assert g.meters["room"] == 0


@pytest.mark.parametrize("kind", ["Synth", "Kit", "Sampler"])
def test_instrument(kind):
    t = Track("Instrument", kind, clips=[Clip(0, 2, [Note(0, 36)])], sample="x")
    if kind == "Synth":
        preset(t, "Soft keys")
    signal = Graph().render(
        Song(tracks=[t]), {"x": np.ones((10000, 2), np.float32)}, 0, 256
    )[0]
    assert 0 < peak(signal) < 1
