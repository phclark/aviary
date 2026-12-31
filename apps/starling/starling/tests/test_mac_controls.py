"""Cross-platform regressions for device enumeration and high-resolution scrolling."""

from types import SimpleNamespace

import pytest
import wx

from starling import devices
from starling.edit import Editing
from starling.transport import Transport
from starling.worker import Connection


def test_device_choice_survives_reorder_and_refuses_ambiguous_or_changed(monkeypatch):
    api = [{"name": "Core Audio"}, {"name": "Other"}]
    interface = {
        "name": "Interface",
        "hostapi": 0,
        "max_input_channels": 1,
        "max_output_channels": 2,
    }
    ports = [interface, dict(interface, name="AirPods"), dict(interface, hostapi=1)]
    monkeypatch.setattr(devices.sd, "query_hostapis", lambda: api)
    monkeypatch.setattr(devices.sd, "query_devices", lambda: ports)
    choice = next(iter(devices.devices("output").values()))
    ports.reverse()
    assert choice.resolve("output") == 2
    ports.append(dict(interface))
    with pytest.raises(ValueError, match="Multiple"):
        choice.resolve("output")
    ports.pop()
    ports[2] = dict(interface, max_input_channels=2)
    with pytest.raises(ValueError, match="disconnected"):
        choice.resolve("output")
    ports.pop()
    with pytest.raises(ValueError, match="disconnected"):
        choice.resolve("input")


def test_refresh_only_restarts_idle_audio_worker(monkeypatch):
    c = Connection(Transport(), None)
    calls = []
    monkeypatch.setattr(c, "close", lambda: calls.append("close"))
    monkeypatch.setattr(c, "start", lambda: calls.append("start"))
    monkeypatch.setattr(c, "call", lambda op, kind: calls.append((op, kind)))
    c.outputs["Main"] = object()
    with pytest.raises(ValueError, match="Disconnect"):
        c.catalog("output", True)
    c.outputs.clear()
    c.audio.recording = True
    with pytest.raises(ValueError, match="Stop"):
        c.catalog("output", True)
    assert not calls
    c.audio.recording = False
    c.catalog("output", True)
    assert calls == ["close", "start", ("catalog", "output")]


def test_refresh_reconnects_midi_by_name_and_reports_missing_ports(monkeypatch):
    c = Connection(Transport(), None)
    c.midi_in = ["Keys"]
    c.midi_out = ["Missing", "Drum rack"]
    calls = []

    def close():
        c.midi_in.clear()
        c.midi_out.clear()

    def call(op, name):
        calls.append((op, name))
        if name == "Missing":
            raise ValueError("Unavailable")
        if op == "catalog":
            return ["New interface"]

    monkeypatch.setattr(c, "close", close)
    monkeypatch.setattr(c, "start", lambda: None)
    monkeypatch.setattr(c, "call", call)
    assert c.catalog("input", True) == ["New interface"]
    assert calls == [
        ("midi_input", "Keys"),
        ("midi_output", "Missing"),
        ("midi_output", "Drum rack"),
        ("catalog", "input"),
    ]
    assert "Missing" in c.alerts.get_nowait()


def test_fractional_scroll_and_horizontal_pan():
    editor = Editing()
    editor.panel = editor.editor = None
    editor.tool = "song"
    editor.axis = (100,)
    editor.scroll = editor.mix_scroll = editor.origin = 0
    editor.pitch = 60
    editor.refresh = lambda: None
    for _ in range(20):
        editor.wheel((50, 10), -0.1, False)
    assert editor.scroll == 2
    editor.editor = "Notes"
    editor.bounds = {"edit": (0, 0, 90, 90)}
    for _ in range(10):
        editor.wheel((50, 10), 0.1, False)
    assert editor.pitch == 61
    editor.view = SimpleNamespace(ToDIP=lambda p: p, on_panel=lambda p: False)
    event = SimpleNamespace(
        Position=(200, 50),
        GetWheelAxis=lambda: wx.MOUSE_WHEEL_HORIZONTAL,
        GetWheelRotation=lambda: 12,
        GetWheelDelta=lambda: 120,
    )
    editor.trackpad(event)
    assert editor.origin == pytest.approx(0.4)
    editor.tool = "mix"
    for _ in range(10):
        editor.trackpad(event)
    assert editor.mix_scroll == 1
    event.GetWheelAxis = lambda: wx.MOUSE_WHEEL_VERTICAL
    delegated = []
    event.Skip = lambda: delegated.append(True)
    editor.trackpad(event)
    assert delegated == [True]
