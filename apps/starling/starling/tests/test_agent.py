"""Regressions for edits made against a musician's current document."""

import pytest
import wx

from starling.agent.schema import Mix, Setup
from starling.agent.session import Session
from starling.app import Starling, setup
from starling.project import Song, Track


@pytest.fixture
def window(tmp_path, monkeypatch):
    app = wx.GetApp() or setup("Starling test")
    win = Starling(tmp_path)
    win.document(Song("Mix", tracks=[Track("Bass")]), {})
    monkeypatch.setattr(win, "notify_error", pytest.fail)
    try:
        yield win
    finally:
        win.dispose()
        win.Destroy()
        app.ProcessPendingEvents()


def proposal(session):
    return session.plan(session.version(), [Setup(op="song", bpm=133)])["proposal"]


@pytest.mark.parametrize(
    "busy", ["drag", "preview", "record", "play", "live", "dialog", "note", "monitor"]
)
def test_cannot_replace_song_during_use(window, busy):
    session = Session(window)
    token = proposal(session)
    if busy == "drag":
        window.change(window.track, "gain", -9)
    elif busy == "preview":
        window.show_panel("Library")
    elif busy == "record":
        window.audio.recording = True
    elif busy == "play":
        window.audio.playing = True
    elif busy == "live":
        window.audio.live.add(window.selected)
    elif busy == "dialog":
        window.document_actions.add("menu")
    elif busy == "note":
        window.held[65] = window.selected, 60
    else:
        window.listening = 0
    with pytest.raises(ValueError, match="Finish"):
        session.apply(token)
    assert window.song.bpm == 96 and not window.doc.past


def test_stale_after_save_as_and_after_switch(window, tmp_path, monkeypatch):
    session = Session(window)
    token = proposal(session)
    path = tmp_path / "New name.starling"
    monkeypatch.setattr(window, "picker", lambda *args: path)
    assert window.save(True)
    with pytest.raises(ValueError, match="changed"):
        session.apply(token)
    assert window.song.title == path.stem and window.song == window.saved
    token = proposal(session)
    window.document(Song("Other"), {})
    with pytest.raises(ValueError, match="closed"):
        session.apply(token)
    assert window.song == Song("Other")


def test_pending_menu_callback_blocks_agent(window):
    session = Session(window)
    token = proposal(session)
    original = window.track
    window.queue_menu_action(lambda: window.flip(original, "mute"))
    with pytest.raises(ValueError, match="Finish"):
        session.apply(token)
    wx.GetApp().ProcessPendingEvents()
    assert window.track.mute and not window.pending_menu_actions
    with pytest.raises(ValueError, match="changed"):
        session.apply(token)


def test_failed_publish_leaves_editor_unchanged(window, monkeypatch):
    session = Session(window)
    token = proposal(session)
    original = window.audio.publish

    def publish(song):
        if song.bpm == 133:
            raise ValueError("Device unavailable")
        original(song)

    monkeypatch.setattr(window.audio, "publish", publish)
    with pytest.raises(ValueError, match="Device unavailable"):
        session.apply(token)
    assert window.song == window.saved == window.audio.song
    assert not window.doc.past and window.doc.pending is None
    assert session.pending is None


def test_history_stops_before_manual_changes(window):
    session = Session(window)
    window.edit(lambda: setattr(window.track, "pan", -24))
    plan = session.plan(
        session.version(), [Mix(op="mix", track=window.selected, pan=16)]
    )
    session.apply(plan["proposal"])
    assert window.track.pan == 16
    session.history(session.version(), True)
    assert window.track.pan == -24
    with pytest.raises(ValueError, match="manual"):
        session.history(session.version(), True)
    window.history(True)
    assert window.track.pan == 0
    with pytest.raises(ValueError, match="manual"):
        session.history(session.version(), False)


def test_rejected_undo_keeps_history_and_version(window, monkeypatch):
    session = Session(window)
    session.apply(proposal(session))
    version = session.version()
    publish = window.audio.publish

    def reject_previous(song):
        if song.bpm != 133:
            raise ValueError("Device unavailable")
        publish(song)

    monkeypatch.setattr(window.audio, "publish", reject_previous)
    with pytest.raises(ValueError, match="Device unavailable"):
        session.history(version, True)
    assert session.version() == version
    assert window.song.bpm == window.audio.song.bpm == 133
    assert window.can_undo() and not window.can_redo()
    monkeypatch.setattr(window.audio, "publish", publish)
    session.history(version, True)
    assert window.song == window.saved == window.audio.song
