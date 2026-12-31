"""The example picker is part of the workspace, never a modal startup gate."""

from types import SimpleNamespace

import numpy as np
import pytest
import wx

from starling.app import Starling, setup
from starling.examples import EXAMPLES, example
from starling.project import Song, load, save


@pytest.fixture
def win(tmp_path):
    app = wx.GetApp() or setup("Starling test")
    window = Starling(tmp_path)
    try:
        yield window
    finally:
        window.dispose()
        window.Destroy()
        app.ProcessPendingEvents()


def draw(win):
    win.Layout()
    dc = wx.MemoryDC(wx.Bitmap(*win.view.ClientSize))
    win.view.draw(dc)
    dc.SelectObject(wx.NullBitmap)
    return win.view.hot


@pytest.mark.parametrize("index", range(len(EXAMPLES)))
def test_editable_copy(index, tmp_path):
    title, _, bpm, bars = EXAMPLES[index]
    song, bank = example(index)
    assert (song.title, song.bpm, song.end) == (title, bpm, bars * 4)
    assert {"Kit", "Synth", "Sampler"} <= {t.kind for t in song.tracks}
    path = tmp_path / (title + ".starling")
    save(path, song, bank)
    reopened, media = load(path)
    assert song == reopened and bank.keys() == media.keys()
    fresh, sounds = example(index)
    assert fresh.tracks[0].id != song.tracks[0].id
    for key, samples in bank.items():
        np.testing.assert_array_equal(samples, media[key])
        assert not np.shares_memory(samples, sounds[key])


@pytest.mark.parametrize("size", [(780, 500), (810, 565), (1376, 862)])
def test_chooser(win, monkeypatch, size):
    win.SetClientSize(win.FromDIP(size))
    hot = draw(win)
    assert {
        "Play an instrument",
        "Use audio input",
        "Use a file",
        "Open project",
    } <= hot.keys()
    assert not win.panel and not win.busy()
    menu = []
    monkeypatch.setattr(win, "menu", menu.extend)
    for i, (title, *_) in enumerate(EXAMPLES):
        if i:
            menu.clear()
            win.more()
            dict(menu)["Example songs"]()
            hot = draw(win)
        key = "Open " + title
        (x, y, w, h), _ = hot[key]
        assert 54 < x < x + w <= size[0] and 48 < y < y + h <= size[1]
        assert win.view.find((x + w / 2, y + h / 2)) == key
        win.view.focused = key
        event = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        event.SetKeyCode(wx.WXK_RETURN)
        assert win.view.keyboard(event)
        assert win.view.focused is None and not win.panel
        assert win.song.title == title and win.saved == win.song
        assert win.path is None and not win.can_undo()
        assert not win.audio.playing and win.devices.process is None
    win.new()
    assert not win.song.tracks and not win.example_session


def test_cancel_save_and_switch(win, tmp_path, monkeypatch):
    win.open_example(0)
    win.edit(lambda: setattr(win.song, "title", "My edit"))
    original = win.doc
    monkeypatch.setattr(wx, "MessageBox", lambda *args: wx.CANCEL)
    win.open_example(1)
    assert win.doc is original and win.song.title == "My edit"
    monkeypatch.setattr(wx, "MessageBox", lambda *args: wx.YES)
    monkeypatch.setattr(win, "picker", lambda *args: None)
    win.open_example(1)
    assert win.doc is original and win.path is None
    path = tmp_path / "Custom.starling"
    monkeypatch.setattr(win, "picker", lambda *args: path)
    win.open_example(1)
    assert load(path)[0] == original.song
    assert win.path is None and win.song.title == EXAMPLES[1][0]
    win.ingest([path])
    assert win.path == path and not win.example_session


def test_pending_open_and_recording_take_priority(win, tmp_path):
    path = tmp_path / "Incoming.starling"
    save(path, Song("Incoming"), {})
    win.pending_files.append(path)
    win.open_example(0)
    assert not win.song.tracks
    win.tick(None)
    assert win.path == path
    win.audio.recording = True
    try:
        win.open_example(0)
        assert win.audio.recording and win.path == path
    finally:
        win.audio.recording = False


def test_play_requires_explicit_output(win, monkeypatch):
    win.open_example(0)
    menu = []
    choice = SimpleNamespace(index=1, errors=0, name="Test", channels=2)
    monkeypatch.setattr(win, "menu", menu.extend)
    monkeypatch.setattr(win.devices, "catalog", lambda kind: {"Test": choice})
    monkeypatch.setattr(win.devices, "attach", win.devices.outputs.__setitem__)
    win.play()
    assert not win.audio.playing and not win.devices.outputs
    select = dict(menu)["Play through Test"]
    select()
    assert win.devices.outputs == {"Main": choice} and win.audio.playing
    win.stop()
    win.play()
    assert win.audio.playing and len(menu) == 3
    win.stop()
    win.new()
    select()
    assert win.devices.process is None and not win.audio.playing
