import numpy as np
import pytest
import soundfile as sf

from starling.dsp import Graph, events, prepare
from starling.project import (
    Clip,
    Effect,
    Note,
    Song,
    Track,
    add_audio,
    load,
    save,
    stereo,
)
from starling.recovery import Journal, restore
from starling.transport import Transport


def test_sample_clock():
    a = Track("Key", "Audio", clips=[Clip(0, 1, audio="a")])
    b = Track(
        "Bass",
        detector=a.id,
        clips=[Clip(0, 1, [Note(0, 52, 1)])],
        automation={"Level": [[0, 0], [0.1, -23]], "Pan": [[0, -30], [0.05, 42]]},
    )
    s = prepare(Song(tracks=[b, a]))
    signal = np.zeros((4096, 2), np.float32)
    signal[734] = 0.6

    def render(n):
        g = Graph()
        return np.concatenate(
            [
                g.render(s, {"a": signal}, i, min(n, 4096 - i))[0]
                for i in range(0, 4096, n)
            ]
        )

    for n in (511, 2048):
        np.testing.assert_allclose(render(n), render(128), atol=1e-6)


def test_original_and_tempo(tmp_path):
    raw = np.sin(np.arange(96000) * 2 * np.pi * 30000 / 96000)
    assert np.max(np.abs(stereo(raw, 96000)[100:-100])) < 0.002
    sf.write(tmp_path / "in.wav", raw, 96000)
    b = {}
    k = add_audio(tmp_path / "in.wav", b)
    a = Track("Audio", "Audio", clips=[Clip(0, 8, audio=k)])
    a.paste_take(Clip(3, 2, audio=k))
    s = Song(tracks=[a])
    for bpm in [120, 80, 96]:
        s.tempo(bpm)
        assert a.clips[0].end == pytest.approx(a.clips[1].start)
        assert a.clips[1].end == pytest.approx(a.clips[2].start)
    save(tmp_path / "copy.starling", s, b)
    _, media = load(tmp_path / "copy.starling")
    assert media["original/" + k] == (tmp_path / "in.wav").read_bytes()


def test_routing_guards():
    a = Track("A", "Audio", gain=0)
    b = Track("B", "Bus", gain=0)
    a.bus = b.id
    s = Song(tracks=[a, b], cue={a.id: -60})
    main, cue = Graph().render(
        s, {}, 0, 512, inputs={a.id: np.full((512, 2), 0.5)}, custom=True
    )
    assert not np.any(cue) and np.max(main) == 0.5
    a.effects = [Effect("one", plugin="same"), Effect("two", plugin="same")]
    assert a.effects[0].id != a.effects[1].id
    with pytest.raises(ValueError):
        Graph().render(s, {}, 0, 512, private={a.id})
    a.clips = [Clip(0, 1, [Note(1.5, 72)])]
    assert not events(a, 0, 60000, s.spb)


def test_journal(tmp_path):
    a = Track("A", "Audio", source="1")
    s = Song(tracks=[a])
    runner = Transport(s)
    journal = Journal(tmp_path)
    journal.snapshot(s, {})
    runner.record_sink = journal.record
    runner.armed.add(a.id)
    runner.count_bars = 0
    runner.record()
    runner.process(512, {"1": np.ones((512, 2), np.float32)})
    journal.close(False)
    recovered, b = restore(journal.path / "Session.starling")
    assert len(recovered.tracks) == 2 and len(b) == 1
