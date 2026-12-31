import numpy as np
import pytest
import wx

from starling.app import Starling, setup
from starling.project import Clip, Note, Song, Track
from starling.recovery import Journal, interrupted


@pytest.fixture(scope="module")
def app():
    return wx.GetApp() or setup("Starling check")


@pytest.fixture
def editor(app, tmp_path):
    win = Starling(tmp_path)
    win.SetClientSize(win.FromDIP((1376, 862)))
    try:
        yield win
    finally:
        win.dispose()
        win.Destroy()
        app.ProcessPendingEvents()


def draw(win):
    win.Layout()
    dc = wx.MemoryDC(wx.Bitmap(*win.view.ClientSize))
    win.view.draw(dc)
    dc.SelectObject(wx.NullBitmap)


def press(editor, key):
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(key)
    editor.key(event)


@pytest.mark.parametrize("size", [(780, 500), (810, 565), (1024, 700), (1376, 862)])
def test_drawer_navigation(editor, size):
    editor.SetClientSize(editor.FromDIP(size))
    editor.open_example(0)

    def click(name):
        draw(editor)
        (x, y, width, height), action = editor.view.hot[name]
        assert 0 <= x < x + width <= size[0] and 0 <= y < y + height <= size[1]
        assert editor.view.find((x + width / 2, y + height / 2)) == name
        action()
        draw(editor)

    click("Track details")
    assert editor.inspector
    for button, view in (
        ("Edit clip", "Steps"),
        ("Instrument", "Instrument"),
        ("Chain", "Chain"),
    ):
        click(button)
        assert editor.editor == view
        assert bool(editor.inspector) == (size[1] >= 680)
        if editor.inspector:
            _, top, _, height = editor.inspector.bounds
            assert top + height < editor.bounds["drawer"][1]
        click(button)
        assert not editor.editor and editor.inspector
    click("Instrument")
    if not editor.short:
        click("Expand editor")
        assert not editor.inspector and editor.expanded
        press(editor, wx.WXK_ESCAPE)
        assert editor.inspector and editor.editor and not editor.expanded
    click("Pick track")
    audio = editor.song.tracks[-1]
    editor.choose_track(audio)
    assert editor.editor == "Chain" and editor.track is audio
    click("Close drawer")
    assert editor.inspector and not editor.editor
    press(editor, wx.WXK_ESCAPE)
    assert not editor.inspector
    assert not editor.doc.past


def test_clip_drawer_does_not_create_or_delete_music(editor):
    editor.document(Song(tracks=[Track("Synth")]), {})
    editor.clip_editor()
    draw(editor)
    assert not editor.track.clips and not editor.doc.past
    editor.view.hot["Create clip"][1]()
    assert editor.editor == "Notes"
    clip = editor.clip
    editor.edit(lambda: clip.notes.extend([Note(0, 60), Note(1, 62)]))
    editor.selection_note = clip.notes[1]
    press(editor, wx.WXK_DELETE)
    assert editor.clip is clip and [n.pitch for n in clip.notes] == [60]
    press(editor, wx.WXK_BACK)
    assert editor.clip is clip and editor.editor == "Notes"
    editor.history(True)
    assert [n.pitch for n in editor.clip.notes] == [60, 62]


def test_scoped_context_menus_and_empty_space(editor, monkeypatch):
    a = Track("One", clips=[Clip(0, 2), Clip(4, 2)])
    b = Track("Two", clips=[Clip(2, 2)])
    editor.document(Song(tracks=[a, b]), {})
    draw(editor)
    x, y, _, _, h, scale = editor.axis
    y += h / 2
    menu = {}

    def capture(items):
        menu.clear()
        menu.update((key, action) for key, action, *_ in items)

    monkeypatch.setattr(editor, "menu", capture)
    editor.context((x + 5 * scale, y))
    assert (
        editor.clip is a.clips[1]
        and "Delete clip" in menu
        and "Remove track" not in menu
    )
    editor.context((x, y - h / 2 - 4))
    assert "Fit song" in menu and "Delete clip" not in menu
    for position in ((x - 120, y), (x + 7 * scale, y)):
        editor.select(a, 1)
        editor.down(position, False)
        press(editor, wx.WXK_DELETE)
        assert not editor.clip and len(a.clips) == 2
        editor.context(position)
        assert "Delete clip" not in menu and not editor.clip
    editor.audio.seek(0)
    menu["New clip here"]()
    assert editor.clip.start == 7 and editor.editor == "Notes"
    editor.history(True)
    assert len(editor.track.clips) == 2
    editor.choose("mix")
    draw(editor)
    x, y, w, h = editor.bounds["channel", b.id]
    editor.context((x + w / 2, y + h / 2))
    assert (
        editor.track.id == b.id and "Remove track" in menu and "Delete clip" not in menu
    )


def test_automation_stays_on_its_own_track(editor, monkeypatch):
    editor.document(Song(tracks=[Track("One"), Track("Two")]), {})
    editor.automate()
    draw(editor)
    x, y, _, _, h, scale = editor.axis
    assert not editor.down((x + scale, y + 1.5 * h), False)
    assert editor.track.name == "Two" and not editor.automation
    assert not editor.track.automation and not editor.doc.past
    editor.automate()
    draw(editor)
    assert editor.down((x + scale, y + 1.5 * h), False)
    editor.up()
    assert list(editor.track.automation) == ["Level"]
    draw(editor)
    menu = {}
    monkeypatch.setattr(
        editor, "menu", lambda items: menu.update((k, f) for k, f, *_ in items)
    )
    editor.context(editor.lane_points[0][:2])
    menu["Delete point"]()
    assert not editor.track.automation["Level"]
    editor.history(True)
    assert editor.track.automation["Level"]


def test_outside_click_only_dismisses(editor):
    editor.open_example(0)
    editor.show_panel("Library")
    draw(editor)
    assert not editor.down((editor.x + 2, editor.top + 4), False)
    assert not editor.panel and editor.audio.beat == 0 and not editor.doc.past


def test_track_selection_never_targets_an_unpicked_clip(editor):
    editor.open_example(0)
    press(editor, wx.WXK_DELETE)
    assert editor.clip is None and not editor.doc.past
    editor.show_panel("Tracks")
    editor.choose_track(editor.song.tracks[1])
    press(editor, wx.WXK_DELETE)
    assert editor.clip is None and not editor.doc.past
    editor.choose("mix")
    draw(editor)
    track = editor.song.tracks[2]
    editor.view.hot["Select " + track.id][1]()
    editor.choose("song")
    press(editor, wx.WXK_DELETE)
    assert editor.track is track and editor.clip is None and not editor.doc.past
    editor.clip_editor()
    editor.select(editor.song.tracks[-1])
    assert editor.clip and editor.clip.audio and editor.editor == "Audio"
    press(editor, wx.WXK_ESCAPE)
    press(editor, wx.WXK_DELETE)
    assert editor.clip is None and not editor.doc.past


def test_dismiss_double_click_is_consumed(editor):
    editor.open_example(0)
    editor.SetClientSize(editor.FromDIP((1376, 862)))
    editor.show_panel("Devices")
    draw(editor)
    x, y, end, _, h, _ = editor.axis
    pt = (round(x + (end - x) * 0.55), round(y + h / 2))
    # Choose an empty part of the first track outside the centered dialog.
    editor.SetClientSize(editor.FromDIP((1376, 1050)))
    draw(editor)
    assert pt[1] < editor.panel_box[1]
    view = editor.view
    for kind in (
        wx.wxEVT_LEFT_DOWN,
        wx.wxEVT_LEFT_UP,
        wx.wxEVT_LEFT_DCLICK,
        wx.wxEVT_LEFT_UP,
    ):
        event = wx.MouseEvent(kind)
        event.SetPosition(view.FromDIP(wx.Point(*pt)))
        event.SetLeftDown(kind != wx.wxEVT_LEFT_UP)
        view.ProcessWindowEvent(event)
        draw(editor)
    assert not editor.panel and not editor.doc.past and not editor.editor
    assert editor.audio.beat == 0


@pytest.mark.parametrize("direct", [True, False])
@pytest.mark.parametrize("area", ["mix", "details"])
def test_outside_double_click_keeps_sliders(editor, direct, area):
    t = Track("Keys", pan=40, send=33, gain=-20)
    editor.document(Song(tracks=[t]), {})
    if area == "mix":
        editor.choose("mix")
        key = "Pan|" + t.id
    else:
        editor.settings()
        key = "Pan slider"
    draw(editor)
    view = editor.view
    (x, y, w, h), _ = view.hot[key]
    pt = view.FromDIP(wx.Point(round(x + w / 2), round(y + h / 2)))
    editor.show_panel("Outputs")
    draw(editor)
    assert (
        x + w / 2 < editor.panel_box[0] or x > editor.panel_box[0] + editor.panel_box[2]
    )
    for kind in (
        wx.wxEVT_LEFT_DOWN,
        wx.wxEVT_LEFT_UP,
        wx.wxEVT_LEFT_DCLICK,
        wx.wxEVT_LEFT_UP,
    ):
        event = wx.MouseEvent(kind)
        event.SetPosition(pt)
        event.SetLeftDown(kind != wx.wxEVT_LEFT_UP)
        (view.mouse if direct else view.ProcessWindowEvent)(event)
        draw(editor)
    assert not editor.panel and not editor.doc.past and t.pan == 40
    event = wx.MouseEvent(wx.wxEVT_LEFT_DCLICK)
    event.SetPosition(pt)
    (view.mouse if direct else view.ProcessWindowEvent)(event)
    assert t.pan == 0 and len(editor.doc.past) == 1


def test_external_device_controls_at_minimum_size(editor):
    editor.SetClientSize(editor.FromDIP((780, 500)))
    editor.add("External")
    draw(editor)
    hot = editor.view.hot
    (x, y, w, h), _ = hot["Configure Playing input"]
    for name in ("Outputs", "MIDI channel"):
        assert y + h <= hot[name][0][1]
    assert editor.view.find((x + w / 2, y + h / 2)) == "Configure Playing input"


def test_new_clip_fits_clicked_gap(editor):
    t = Track("Keys", clips=[Clip(0, 12), Clip(16, 4)])
    editor.document(Song(tracks=[t]), {})
    editor.new_clip(13.3)
    assert editor.clip.start == 12 and editor.clip.end == 16
    editor.history(True)
    assert len(editor.track.clips) == 2


@pytest.mark.parametrize("count", [10, 24])
def test_visible_track_hits_and_scroll(editor, count, monkeypatch):
    tracks = [Track(f"T{i}") for i in range(count)]
    editor.document(Song(tracks=tracks), {})
    draw(editor)
    x, y, _, bottom, height, _ = editor.axis
    assert editor.rowcount >= 10
    monkeypatch.setattr(editor, "track_menu", lambda: None)
    for i in range(min(editor.rowcount, count)):
        pt = (x - 120, y + height * (i + 0.5))
        editor.down(pt, False)
        assert editor.track is tracks[i]
        editor.select(tracks[-1])
        editor.context(pt)
        assert editor.track is tracks[i]
    editor.select(tracks[0])
    editor.down((x - 120, bottom - 1), False)
    assert editor.track is tracks[0 if count < editor.rowcount else editor.rowcount - 1]
    editor.wheel((x - 120, y + 10), -100, False)
    draw(editor)
    assert editor.scroll == max(0, count - editor.rowcount)


def test_drop_while_recording_is_not_deferred(editor):
    editor.audio.recording = True
    editor.ingest(["another.starling"])
    assert editor.message == "Stop recording first"
    assert not editor.pending_files
    editor.audio.recording = False


def test_gesture_threshold(editor, monkeypatch):
    c = Clip(2.4, 8, audio="input")
    t = Track("Input", "Audio", clips=[c])
    editor.document(Song(tracks=[t]), {"input": np.ones((240000, 2), np.float32)})
    draw(editor)
    x, y, _, _, h, scale = editor.axis
    x += (c.start + 4) * scale
    y += h / 2
    view = editor.view
    monkeypatch.setattr(view, "CaptureMouse", lambda: None)

    def gesture(amount):
        for kind, travel in (
            (wx.wxEVT_LEFT_DOWN, 0),
            (wx.wxEVT_MOTION, amount),
            (wx.wxEVT_LEFT_UP, amount),
        ):
            ev = wx.MouseEvent(kind)
            ev.SetPosition(view.FromDIP(wx.Point(round(x + travel), round(y))))
            ev.SetLeftDown(kind != wx.wxEVT_LEFT_UP)
            view.mouse(ev)

    for travel in (0, 2):
        gesture(travel)
        assert c.start == 2.4 and c.anchor is None and not editor.doc.past
    gesture(24)
    assert c.start > 2.4 and round((c.start - 2.4) * 4) == pytest.approx(
        (c.start - 2.4) * 4
    )
    assert len(editor.doc.past) == 1


def test_editor_history(editor):
    t = Track("Notes", clips=[Clip(i * 8, 8) for i in range(6)])
    editor.document(Song(tracks=[t]), {})
    editor.select(t, 5)
    editor.open_editor("Notes")
    editor.pitch = 48
    editor.step = 1
    editor.next_bar()
    editor.next_bar()
    assert editor.step == 3 and editor.clip.length == 16
    editor.edit(lambda: editor.clip.notes.append(Note(12, 48)))
    clip_id = editor.clip.id
    for undo in (True, False):
        editor.history(undo)
        draw(editor)
        assert editor.editor == "Notes" and editor.clip.id == clip_id
        assert (
            editor.pitch == 48 and editor.step == 3 and bool(editor.clip.notes) != undo
        )
    editor.open_editor("Chain")
    editor.insert_pack("Night Air")
    editor.history(True)
    draw(editor)
    assert editor.editor == "Chain"
    editor.history(False)
    draw(editor)
    assert len(editor.track.effects) == 3


def test_take_preview(editor, monkeypatch):
    t = Track(
        "Input",
        "Audio",
        clips=[Clip(0, 4, audio="low")],
        takes=[Clip(0, 4, audio="high")],
    )
    data = np.ones((120000, 2), np.float32)
    editor.document(Song(tracks=[t]), {"low": data * 0.1, "high": data * 0.4})
    editor.open_editor("Takes")
    editor.selection = (0.25, 0.5)
    draw(editor)
    assert "Use phrase" in editor.view.hot
    monkeypatch.setattr(editor, "ensure_output", lambda: True)
    editor.listen_take()
    assert editor.audio.process(1024).max() > 0.09
    assert editor.song.tracks[0].clips[0].audio == "low" and not editor.doc.past
    editor.stop_listening()
    assert not editor.audio.playing and editor.audio.beat == 0
    editor.use_take()
    assert len(editor.track.clips) == 3
    editor.history(True)
    draw(editor)
    assert editor.editor == "Takes" and editor.track.clips[0].audio == "low"


def test_recovery_retirement(app, tmp_path, monkeypatch):
    def close(win):
        win.dispose()
        win.Destroy()
        app.ProcessPendingEvents()

    root = tmp_path / "Recovery"
    win = Starling(tmp_path)
    win.edit(lambda: win.song.tracks.append(Track("Test")))
    win.journal.snapshot(win.song, win.bank)
    monkeypatch.setattr(wx, "MessageBox", lambda *args, **kw: wx.NO)
    assert win.confirm()
    close(win)
    assert not list(interrupted(root))
    for action in ("save", "discard"):
        j = Journal(root)
        j.snapshot(Song("Interrupted"), {})
        j.close(False)
        win = Starling(tmp_path)
        assert win.panel == "Recover"
        [path] = win.recoveries
        draw(win)
        if action == "save":
            win.recover(path)
            win.path = tmp_path / "new.starling"
            assert win.save()
        else:
            monkeypatch.setattr(wx, "MessageBox", lambda *args, **kw: wx.YES)
            win.discard_recovery(path)
        close(win)
        for _ in range(2):
            win = Starling(tmp_path)
            assert not win.recoveries and not win.panel
            close(win)


def test_duplicate_skips_occupied_space_then_advances(editor):
    t = Track("Loop", clips=[Clip(0, 4), Clip(5, 4)])
    editor.document(Song(tracks=[t]), {})
    editor.select(t, 0)
    for _ in range(3):
        editor.duplicate()
    assert [c.start for c in t.clips] == [0, 5, 9, 13, 17]
    assert editor.clip is t.clips[-1] and len({c.id for c in t.clips}) == 5
    editor.history(True)
    assert len(editor.track.clips) == 4


def test_seek_jitter_and_transport_anchor(editor, monkeypatch):
    editor.open_example(0)
    editor.song.loop = False
    monkeypatch.setattr(editor, "ensure_output", lambda: True)
    for zoom in (1, 4):
        editor.zoom = zoom
        draw(editor)
        x, y, _, _ = editor.bounds["ruler"]
        editor.down((x + 100, y + 32), False)
        editor.motion((x + 105, y + 32))
        editor.up()
        assert not editor.song.loop
    editor.audio.seek(16)
    editor.play()
    editor.audio.seek(24)
    editor.stop()
    assert editor.audio.beat == pytest.approx(16, abs=0.0001)
    editor.stop()
    assert editor.audio.beat == 0
    editor.down((x + 20, y + 32), False)
    editor.motion((x + 66, y + 32))
    editor.up()
    assert editor.song.loop and editor.song.loop_in % 4 == editor.song.loop_out % 4 == 0


def test_automation_drag_and_manual_undo(editor, monkeypatch):
    t = Track("Lead", automation={"Level": [[1, -6], [20, -8]]})
    editor.document(Song(tracks=[t]), {})
    editor.set_lane("Level")
    draw(editor)
    x, y, _ = editor.lane_points[0]
    editor.down((x, y), False)
    for i in range(1, 17):
        editor.motion((x + i * editor.axis[-1], y))
    editor.up()
    assert t.automation["Level"] == [[17, -6], [20, -8]]
    assert len(editor.doc.past) == 1
    editor.choose("mix")
    draw(editor)
    menu = []
    monkeypatch.setattr(editor, "menu", menu.extend)
    editor.view.hot["Mix automation Level|" + t.id][1]()
    menu[1][1]()
    assert not t.automation and t.gain == -6
    editor.history(True)
    assert editor.track.automation["Level"] == [[17, -6], [20, -8]]


def test_first_sound_reused_across_songs(editor, monkeypatch):
    from starling.devices import DeviceChoice

    outputs = {
        "MME": DeviceChoice(3, "USB", "MME", 0, 2),
        "WASAPI": DeviceChoice(1, "USB", "WASAPI", 0, 2, True),
    }

    def stub():
        d = editor.devices
        monkeypatch.setattr(d, "catalog", lambda *args: outputs)
        from types import SimpleNamespace

        def attach(slot, choice):
            d.outputs[slot] = SimpleNamespace(
                index=choice.index, name=choice.name, errors=0
            )

        monkeypatch.setattr(d, "attach", attach)
        monkeypatch.setattr(d, "midi_input", d.midi_in.append)

    stub()
    editor.add("Synth")
    menu = []
    monkeypatch.setattr(editor, "menu", menu.extend)
    editor.tap(60)
    assert [row[0] for row in menu][:2] == [
        "Play through USB · Default",
        "Advanced · All drivers…",
    ]
    menu[0][1]()
    assert editor.devices.outputs["Main"].index == 1
    assert not editor.audio.playing
    menu.clear()
    editor.device_menu("Main")
    assert menu[0][2] is True
    editor.audio.offset_ms = 51
    editor.audio.head_level = -25
    editor.audio.count_bars = 2
    editor.listening_settings.midi = ["Controller"]
    editor.document(Song(tracks=[Track("Next")]), {})
    stub()
    assert not editor.devices.outputs
    editor.play()
    assert editor.audio.playing and editor.devices.outputs["Main"].index == 1
    assert editor.devices.midi_in == ["Controller"] and not editor.devices.inputs
    assert (
        editor.audio.head_level,
        editor.audio.offset_ms,
        editor.audio.count_bars,
    ) == (-25, 51, 2)
    editor.stop()
    editor.document(Song(tracks=[Track("Third")]), {})
    stub()
    outputs.pop("WASAPI")
    editor.play()
    assert not editor.devices.outputs and not editor.audio.playing


def test_note_range_chords_and_navigation(editor):
    editor.add("Synth")
    editor.new_clip()
    editor.open_editor("Steps")
    draw(editor)
    assert editor.editor == "Notes" and "Steps" not in editor.view.hot
    editor.audio.seek(100)
    editor.compose()
    for i in (0, 1, 4, 0):
        editor.chord(i, True)
    assert editor.panel == "Compose"
    assert editor.clip.length == 16
    assert [n.start for n in editor.clip.notes[::3]] == [0, 4, 8, 12]
    assert all(n.length == 4 for n in editor.clip.notes)
    editor.dismiss()
    editor.clip.notes.append(Note(14, 98))
    draw(editor)
    assert "Octave up" in editor.view.hot
    press(editor, wx.WXK_LEFT)
    assert editor.selection_note.pitch == 98 and editor.step == 3
    assert editor.pitch <= 98 < editor.pitch + 12
    editor.expand()
    draw(editor)
    assert editor.pitch_rows() == 24
    assert (
        editor.note_at(0.51, (editor.pitch + 23 - 98 + 0.5) / 24)[2]
        is editor.selection_note
    )
    editor.open_editor("")
    press(editor, wx.WXK_RIGHT)
    assert editor.clip is editor.track.clips[0]


def test_record_picker_mix_return_and_actions(editor):
    editor.add("Audio", "Voice")
    assert editor.track.name == "Voice" and not editor.track.effects
    editor.show_panel("Record")
    draw(editor)
    assert (
        "Recording input" in editor.view.hot and "Arm and record" not in editor.view.hot
    )
    assert "Library" not in editor.view.hot
    editor.dismiss()
    editor.choose("mix")
    editor.open_editor("Chain")
    editor.escape()
    assert editor.tool == "mix" and not editor.editor
    editor.choose("song")
    editor.split()
    assert "playhead" in editor.message
    editor.add("Audio", "Guitar")
    assert editor.track.effects and editor.track.channel == 1


def test_peak_check_and_declined_overwrite(editor, tmp_path):
    from starling.dsp import render_file

    song = Song(tracks=[Track("Keys", clips=[Clip(0, 1, [Note(0, 60)])])])
    level = render_file(None, song, {}, tail=0)
    out = tmp_path / "protected.wav"
    out.write_bytes(b"original")
    with pytest.raises(InterruptedError):
        render_file(out, song, {}, tail=0, approve=lambda value: False)
    assert out.read_bytes() == b"original"
    assert render_file(out, song, {}, tail=0) == level > 0


def test_restored_silent_output_and_midi_first_play(editor, monkeypatch):
    from types import SimpleNamespace

    choices = []
    port = SimpleNamespace(name="USB", index=7, errors=0)
    editor.devices.midi_in.append("Keys")
    editor.add("Synth")
    assert editor.audio.live
    monkeypatch.setattr(editor.devices, "catalog", lambda kind: {"USB": port})
    monkeypatch.setattr(editor.devices, "attach", editor.devices.outputs.__setitem__)
    monkeypatch.setattr(editor, "menu", choices.extend)
    editor.play()
    choices[0][1]()
    assert editor.audio.playing
    editor.stop()
    editor.audio.muted.add("Main")
    editor.play()
    assert not editor.audio.playing and editor.panel == "Outputs"


def test_monitor_preferences_ignore_untrusted_project_data(editor):
    from starling.listening import Listening

    editor.audio.offset_ms = 20
    editor.audio.private_only = True
    editor.audio.muted.add("Main")
    editor.save_listening()
    settings = Listening(editor.root)
    assert (
        settings.private_only
        and settings.muted == {"Main"}
        and settings.levels["offset_ms"] == 20
    )
    settings.path.write_text(
        '{"offset_ms": 6000, "main_level": 25, "Input": ["Mic"], "midi": 15}'
    )
    settings = Listening(editor.root)
    assert not settings.levels and not settings.outputs and not settings.midi


@pytest.mark.parametrize("size", [(780, 500), (810, 565), (1024, 700), (1376, 862)])
def test_details_opens_from_mix_chain(editor, size):
    editor.SetClientSize(editor.FromDIP(size))
    editor.open_example(0)
    editor.choose("mix")
    draw(editor)
    editor.open_editor("Chain")
    draw(editor)
    if not editor.short:
        editor.expand()
        draw(editor)
    editor.toggle_details()
    draw(editor)
    assert editor.tool == "song" and "Level slider" in editor.view.hot


def test_chords_resume_and_undo_in_place(editor):
    editor.add("Synth")
    editor.new_clip()
    editor.compose()
    editor.chord(0, True)
    editor.chord(3, True)
    editor.dismiss()
    editor.compose()
    assert editor.chord_at == 8
    editor.history(True)
    assert editor.chord_at == 4 and editor.panel == "Compose"
    editor.history(False)
    assert editor.chord_at == 8
    editor.chord(4, True)
    assert [n.start for n in editor.clip.notes[::3]] == [0, 4, 8]


def test_retake_and_missed_punch(editor, monkeypatch):
    monkeypatch.setattr(editor, "ensure_output", lambda: True)
    editor.add("Synth")
    editor.audio.armed.add(editor.track.id)
    editor.audio.count_bars = 0
    editor.audio.seek(64)
    editor.record()
    assert editor.audio.recording
    editor.audio.process(512)
    editor.stop()
    assert editor.audio.beat == pytest.approx(64)
    editor.audio.punch = (40, 48)
    editor.record()
    assert not editor.audio.recording and "punch" in editor.message
    editor.audio.seek(30)
    editor.record()
    editor.stop()
    assert "Punch not reached" in editor.message


def test_driver_aliases_and_truncated_names():
    from starling.devices import DeviceChoice
    from starling.listening import device_choices

    full = "Speakers (Scarlett 2i2 USB Audio)"
    devices = {
        i: DeviceChoice(i, n, h, 0, 2, i == 2)
        for i, (n, h) in enumerate(
            [
                ("Microsoft Sound Mapper - Output", "MME"),
                ("Primary Sound Driver", "Windows DirectSound"),
                (full[:31], "MME"),
                (full, "Windows WASAPI"),
                (full, "Windows DirectSound"),
                ("Headphones", "Windows WASAPI"),
            ]
        )
    }
    choices = device_choices(devices)
    assert [d.index for _, d in choices] == [3, 5] and choices[0][
        0
    ] == full + " · Default"
    assert device_choices(devices, 2)[0][1].index == 2
    devices[6] = DeviceChoice(6, full + " 2", "Windows WASAPI", 0, 2)
    assert len(device_choices(devices)) == 4
    devices[7] = DeviceChoice(7, full, "Windows WASAPI", 0, 2)
    assert any("Advanced" in label for label, _ in device_choices(devices))


def test_native_keyboard_names(editor):
    editor.add("Synth")
    editor.new_clip()
    editor.clip.notes.append(Note(0, 60))
    editor.open_editor("Notes")
    draw(editor)
    press(editor, wx.WXK_RIGHT)
    assert editor.view.GetName().startswith("C4")
    if wx.Platform == "__WXMSW__":
        assert editor.view.GetLabel() == editor.view.GetName()
    press(editor, wx.WXK_TAB)
    assert editor.view.focused and editor.view.GetName()
    if wx.Platform == "__WXMSW__":
        assert editor.view.GetLabel() == editor.view.GetName()


def test_overlap_warning_requires_an_edit(editor):
    editor.document(Song(tracks=[Track("Lead", clips=[Clip(0, 4), Clip(3, 4)])]), {})
    c = editor.track.clips[0]
    editor.gesture = ("move", 0, c, c.start, 16)
    editor.up()
    assert "Overlaps" not in editor.message
    editor.gesture = ("move", 0, c, c.start, 16)
    editor.motion((4, 0))
    editor.up()
    assert "Overlaps" in editor.message
