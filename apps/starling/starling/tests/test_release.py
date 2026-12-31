"""Regression checks for editor review, input/returns and final rendering."""

from copy import deepcopy

import mido
import numpy as np
import pytest

from starling.dsp import Graph, MasterStudy, events, source
from starling.instruments import preset
from starling.project import (
    RATE,
    Clip,
    Effect,
    Note,
    Song,
    Track,
    export_midi,
    load,
    midi_tracks,
    save,
)
from starling.recovery import Journal, describe, interrupted, restore, retire
from starling.transport import Transport, apply_passes


def test_audio_retrim_and_note_resize():
    bank = {"a": np.zeros((1000, 2))}
    c = Clip(1, 4, audio="a", offset=2)
    orig = deepcopy(c)
    c.resize(orig, "left", -20, 100, bank)
    assert c.start == 0 and c.offset == 1 and c.end == 5
    c.resize(deepcopy(c), "right", 200, 100, bank)
    assert c.length == 9
    c = Clip(12, 16, [Note(0, 60), Note(14, 65)])
    t = Track("test", clips=[c])
    c.resize(deepcopy(c), "right", -8, 100, bank)
    assert len(events(t, 0, 4000, 100)) == 2
    c.resize(deepcopy(c), "right", 8, 100, bank)
    assert len(events(t, 0, 4000, 100)) == 4
    c.resize(deepcopy(c), "left", 4, 100, bank)
    assert len(events(t, 0, 4000, 100)) == 2
    c.resize(deepcopy(c), "left", -4, 100, bank)
    assert len(events(t, 0, 4000, 100)) == 4


def test_external_channels_and_controllers(tmp_path):
    t = Track("Hardware", "External", source="pair", channel=12, return_channel=2)
    s = Song(tracks=[t])
    a = Transport(s)
    a.armed.add(t.id)
    a.live.add(t.id)
    a.count_bars = 0
    a.record()
    a.message("in", mido.Message("note_on", note=50, channel=11))
    a.message("in", mido.Message("pitchwheel", pitch=500, channel=11))
    a.message("in", mido.Message("control_change", control=11, value=116, channel=11))
    out = a.process(512, {"pair": np.tile([0.0, 0.1], (512, 1)).astype("float32")})
    assert np.min(out) > 0
    a.stop()
    apply_passes(s, {}, a.finished.get_nowait())
    msgs = events(t, 0, 2048, s.spb)
    assert sorted(m.type for m in msgs) == [
        "control_change",
        "note_off",
        "note_on",
        "pitchwheel",
    ]
    assert all(m.channel == 11 for m in msgs)
    path = tmp_path / "song.mid"
    export_midi(path, s)
    assert len(midi_tracks(path)[0].clips[0].midi) == 2


def test_parallel_pack(tmp_path):
    x = np.linspace(-0.2, 0.2, 2048, dtype=np.float32).reshape(1024, 2)
    t = Track(
        "Audio",
        "Audio",
        blend=35,
        effects=[
            Effect("Tone", branch="A"),
            Effect("Drive", branch="B"),
            Effect("High pass", branch="A"),
        ],
    )
    path = tmp_path / "parallel.starling"
    save(path, Song(tracks=[t]), {})
    t = load(path)[0].tracks[0]
    a, b = deepcopy(t), deepcopy(t)
    a.effects = [t.effects[0], t.effects[2]]
    b.effects = [t.effects[1]]
    a.blend, b.blend = 0, 100
    both = Graph().effect(t, x, "both")
    ref = 0.65 * Graph().effect(a, x, "a") + 0.35 * Graph().effect(b, x, "b")
    np.testing.assert_allclose(both, ref, atol=1e-6)


def test_one_shot_and_level_match():
    bank = {"tone": np.full((2 * RATE, 2), 0.1, np.float32)}
    t = Track("tone", "Sampler", sample="tone", clips=[Clip(0, 4, [Note(0, 60, 0.1)])])
    s = Song(tracks=[t])
    preset(t, "One shot")
    assert source(t, bank, RATE, 512, s.spb, t.params).min() > 0
    preset(t, "Gated")
    assert not source(t, bank, RATE, 512, s.spb, t.params).any()
    study = MasterStudy(s, bank, Graph())
    assert study.gain > 0 and study.suggested == 0
    rms = []
    for original in (True, False):
        main, _ = Graph().render(
            s, bank, 0, 16000, audition=study.compare(70, original, study.gain)
        )
        rms.append(np.sqrt(np.mean(main**2)))
    assert rms[0] == pytest.approx(rms[1], rel=0.001)
    assert s.finish == 0


def test_recovery_only_interrupted(tmp_path):
    j = Journal(tmp_path)
    j.claim()
    j.snapshot(Song("Keep"), {})
    j.executor.submit(lambda: None).result()
    assert not list(interrupted(tmp_path))
    j.close(False)
    [p] = list(interrupted(tmp_path))
    assert "Keep" in describe(p)
    song, bank = restore(p)
    save(tmp_path / "Saved.starling", song, bank)
    retire(p)
    assert not list(interrupted(tmp_path))
    assert load(tmp_path / "Saved.starling")[0].title == "Keep"


def test_cancel_preserves_prior_export(tmp_path):
    from starling.dsp import render_file

    path = tmp_path / "song.wav"
    path.write_bytes(b"original")
    song = Song(tracks=[Track("Synth", clips=[Clip(0, 4, [Note(0, 60)])])])

    def cancel(at):
        if at > 0:
            raise InterruptedError

    with pytest.raises(InterruptedError):
        render_file(path, song, {}, progress=cancel)
    assert path.read_bytes() == b"original" and list(tmp_path.iterdir()) == [path]
