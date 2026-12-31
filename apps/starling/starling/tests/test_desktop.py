"""Native document, layout and keyboard tests without opening physical devices."""

import sys
from types import SimpleNamespace

import pytest
import wx

from starling.app import Starling, setup
from starling.edit import Editing
from starling.project import Song, Track, load, save

mac_only = pytest.mark.skipif(sys.platform != "darwin", reason="Cocoa host")


@pytest.fixture
def window(tmp_path, monkeypatch):
    app = wx.GetApp() or setup("Starling check")
    win = Starling(tmp_path)
    app.SetTopWindow(win)
    win.document(Song("A", tracks=[Track("Mic", "Audio")]), {})
    monkeypatch.setattr(win, "notify_error", pytest.fail)
    try:
        yield win
    finally:
        if not win.closed:
            win.dispose()
            win.Destroy()
        app.ProcessPendingEvents()


@pytest.fixture
def capture(window, monkeypatch):
    state = SimpleNamespace(status=0, requests=[], attached=[], alerts=[])

    def request(media, callback):
        assert media == "audio"
        state.requests.append(callback)

    def attach(name, choice):
        state.attached.append((name, choice))
        window.devices.inputs[name] = SimpleNamespace(index=1, errors=0)

    fake = SimpleNamespace(
        AVMediaTypeAudio="audio",
        AVAuthorizationStatusNotDetermined=0,
        AVAuthorizationStatusAuthorized=3,
        AVCaptureDevice=SimpleNamespace(
            authorizationStatusForMediaType_=lambda media: state.status,
            requestAccessForMediaType_completionHandler_=request,
        ),
    )
    monkeypatch.setitem(sys.modules, "AVFoundation", fake)
    monkeypatch.setattr(window.devices, "attach", attach)
    monkeypatch.setattr(wx, "MessageBox", lambda msg, *args: state.alerts.append(msg))
    return state


@mac_only
@pytest.mark.parametrize(
    "status,grant", [(0, True), (0, False), (1, False), (2, False), (3, True)]
)
def test_input_permission(window, capture, status, grant):
    capture.status = status
    choice = object()
    window.connect_input("Interface", choice)
    if status == 0:
        assert not capture.attached and not window.track.source
        capture.requests.pop()(grant)
        assert not capture.attached
        wx.GetApp().ProcessPendingEvents()
    assert not capture.requests
    if grant:
        assert capture.attached == [("Interface", choice)]
        assert window.track.source == "Interface" and not capture.alerts
    else:
        assert not capture.attached and not window.track.source
        assert "System Settings" in capture.alerts[0]


@mac_only
def test_private_font_is_available(window):
    # A requested face name alone can still give us the system fallback.
    assert wx.FontEnumerator.IsValidFacename("Manrope")


@mac_only
@pytest.mark.parametrize("action", ["document", "quit", "another input"])
def test_late_grant(window, capture, action):
    window.connect_input("Old", 1)
    if action == "document":
        window.document(Song("B"), {})
    elif action == "quit":
        window.Close()
    else:
        window.connect_input("Other", 2)
    capture.requests[0](True)
    wx.GetApp().ProcessPendingEvents()
    assert not capture.attached


@pytest.mark.parametrize("action", ["save", "export", "plugin", "editor"])
def test_nested_open(window, tmp_path, monkeypatch, action):
    incoming = tmp_path / "B.starling"
    save(incoming, Song("B"), {})
    original = incoming.read_bytes()
    out = tmp_path / "Saved.starling"

    def nested(*args):
        if sys.platform == "darwin":
            wx.GetApp().MacOpenFiles([str(incoming)])
        else:
            wx.CallAfter(window.ingest, [str(incoming)])
        wx.GetApp().ProcessPendingEvents()
        window.tick(None)
        assert window.song.title == "A" and window.pending_files
        return out if action == "save" else None

    if action == "editor":
        monkeypatch.setattr(Editing, "plugin_ui", nested)
        window.plugin_ui(window.track)
    elif action == "plugin":
        monkeypatch.setattr(Editing, "load_plugin", nested)
        window.load_plugin(window.track, False)
    else:
        monkeypatch.setattr(window, "picker", nested)
        if action == "export":
            window.write_file()
        else:
            assert window.save()
            assert load(out)[0].tracks[0].name == "Mic"
    window.tick(None)
    assert window.song.title == "B" and window.path == incoming
    assert incoming.read_bytes() == original


def test_save_aborts_if_document_replaced(window, tmp_path, monkeypatch):
    path = tmp_path / "A.starling"

    def replace(*args):
        window.document(Song("B"), {})
        return path

    monkeypatch.setattr(window, "picker", replace)
    assert not window.save()
    assert not path.exists() and window.song.title == "B"


def test_plugin_editor_keeps_its_document(window, tmp_path, monkeypatch):
    owner = window.track
    owner.plugin = "Mock.component"
    window.path = tmp_path / "A.starling"
    messages = []
    monkeypatch.setattr(window, "notify", messages.append)
    monkeypatch.setattr(
        window, "picker", lambda *args: pytest.fail("Unexpected picker")
    )

    def show_editor():
        window.new()
        window.recover(tmp_path / "Session.starling")
        assert not window.Close()
        assert not window.save()
        window.export()
        window.write_file()
        assert messages == ["Close the plug-in window first"] * 6
        assert not window.closed and window.track is owner
        assert not window.path.exists()

    window.audio.graph.plugins[owner.id, owner.plugin] = SimpleNamespace(
        show_editor=show_editor, raw_state=b"updated"
    )
    window.plugin_ui(owner)
    assert window.track is owner and owner.state == "dXBkYXRlZA=="
    assert not window.document_actions and window.save()
    assert load(window.path)[0].tracks[0].state == owner.state


@mac_only
def test_keyboard_events_reach_canvas(window, monkeypatch):
    """Send AppKit events to just this hidden window, with no system input."""
    import AppKit
    import objc

    window.add("Synth")
    window.performance()
    monkeypatch.setattr(window, "ensure_output", lambda: True)
    messages = []
    monkeypatch.setattr(
        window.audio,
        "message",
        lambda port, msg, target: messages.append((msg.type, msg.note, target)),
    )
    view = objc.objc_object(c_void_p=window.view.GetHandle())
    native = view.window()
    assert native.makeFirstResponder_(view)

    def send(key, down=True, repeat=False):
        event = AppKit.NSEvent.keyEventWithType_location_modifierFlags_timestamp_windowNumber_context_characters_charactersIgnoringModifiers_isARepeat_keyCode_(
            AppKit.NSEventTypeKeyDown if down else AppKit.NSEventTypeKeyUp,
            (0, 0),
            0,
            AppKit.NSProcessInfo.processInfo().systemUptime(),
            native.windowNumber(),
            None,
            key,
            key,
            repeat,
            {"a": 0, "s": 1, "d": 2}[key],
        )
        native.sendEvent_(event)

    target = window.selected
    for _ in range(3):
        send("a")
        send("a", repeat=True)
        send("s")
        send("a", False)
        send("s", False)
        assert not window.held
    assert (
        messages
        == [
            ("note_on", 60, target),
            ("note_on", 62, target),
            ("note_off", 60, target),
            ("note_off", 62, target),
        ]
        * 3
    )
    send("d")
    window.octave_by(1)
    window.select(window.song.tracks[0])
    send("d", False)
    assert messages[-1] == ("note_off", 64, target)


def test_repeated_chords_release_on_canvas(window, monkeypatch):
    window.add("Synth")
    window.performance()
    monkeypatch.setattr(window, "ensure_output", lambda: True)
    played = []
    monkeypatch.setattr(
        window.audio,
        "message",
        lambda port, msg, target: played.append((msg.type, msg.note, target)),
    )

    def press(letter, down=True, repeat=False):
        key = wx.KeyEvent(wx.wxEVT_CHAR_HOOK if down else wx.wxEVT_KEY_UP)
        key.SetKeyCode(ord(letter))
        if repeat:
            key.IsAutoRepeat = lambda: True
        (window if down else window.view).ProcessWindowEvent(key)

    target = window.selected
    for _ in range(20):
        for letter in window.piano_keys:
            press(letter)
            press(letter, repeat=True)
            press(letter, False)
        for letter in "ADG":
            press(letter)
        for letter in "DGA":
            press(letter, False)
        assert not window.held
    assert len(played) == 640
    assert [n for op, n, t in played if op == "note_on"] == (
        [*range(60, 73), 60, 64, 67] * 20
    )
    assert [n for op, n, t in played if op == "note_off"] == (
        [*range(60, 73), 64, 67, 60] * 20
    )
    press("A")
    press("A")  # An intervening menu swallowed the first release.
    window.octave_by(1)
    window.select(window.song.tracks[0])
    press("A", False)
    assert played[-4:] == [("note_on", 60, target), ("note_off", 60, target)] * 2


def test_keyboard_cleanup(window, monkeypatch):
    window.add("Synth")
    window.performance()
    key = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    key.SetKeyCode(ord("A"))
    choices = []

    monkeypatch.setattr(
        window.devices,
        "catalog",
        lambda kind: {"Silent": SimpleNamespace(name="Silent", index=0)},
    )
    monkeypatch.setattr(window, "menu", choices.extend)
    window.key(key)
    assert choices[0][0] == "Play through Silent"
    assert not window.held  # No listening output was selected.
    window.dismiss()
    monkeypatch.setattr(window, "ensure_output", lambda: True)
    for exit_mode in ("focus", "deactivate", "escape"):
        window.key(key)
        window.audio.process(512)
        assert window.held
        if exit_mode == "focus":
            window.view.ProcessWindowEvent(wx.FocusEvent(wx.wxEVT_KILL_FOCUS))
        elif exit_mode == "deactivate":
            window.activate(wx.ActivateEvent(wx.wxEVT_ACTIVATE, False))
        else:
            window.escape()
        assert not window.held
        window.audio.process(24000)
        assert not any(window.audio.voices.values())


@pytest.mark.parametrize("size", [(1376, 862), (1030, 680), (810, 565), (780, 500)])
def test_canvas_type_and_keyboard_fit(window, monkeypatch, size):
    from starling.typography import CanvasGraphics, display_font, font_size

    sizes = {}
    set_font = CanvasGraphics.SetFont

    def font(self, face, color):
        self.points = font_size(display_font(font_size(face), face.GetWeight()))
        set_font(self, face, color)

    def text(self, label, x, y):
        sizes[label] = self.points
        self.context.DrawText(label, x, y)

    monkeypatch.setattr(CanvasGraphics, "SetFont", font)
    monkeypatch.setattr(CanvasGraphics, "DrawText", text, raising=False)
    window.SetClientSize(window.FromDIP(size))
    window.Layout()

    def draw():
        dc = wx.MemoryDC(wx.Bitmap(*window.view.ClientSize))
        window.view.draw(dc)
        dc.SelectObject(wx.NullBitmap)

    window.document(Song(), {})
    draw()
    assert sizes["Play an instrument"] >= 14
    assert sizes["Add track"] > sizes["Play an instrument"]
    window.add("Synth")
    window.performance()
    draw()
    assert sizes["Brightness"] >= 13
    assert set(window.piano_keys) <= sizes.keys()
    assert len(window.key_boxes) == 24
    x, y, w, h = window.bounds["edit"]
    assert w < size[0] and 60 <= h <= 112
    if size[0] == 1376:
        assert x > size[0] / 2 and w < size[0] / 2
    for (left, top, width, height), pitch in window.key_boxes:
        assert x <= left < left + width <= x + w
        assert y <= top < top + height <= y + h
    window.show_panel("Devices")
    draw()
    assert sizes["Headphones"] >= 14
    assert min(sizes.values()) >= 13
