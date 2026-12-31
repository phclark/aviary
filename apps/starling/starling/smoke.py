"""Native, device-free UI exercise covering examples, clips and calibration tones."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import wx

from .app import Starling, setup
from .dsp import pack, render_file
from .examples import EXAMPLES
from .instruments import preset
from .project import RATE, Clip, Note, Song, Track, load
from .update import Release


def fixture():
    s = Song(
        "Porch Light",
        loop=True,
        loop_in=32,
        loop_out=64,
        sections=[[0, "Intro"], [32, "Verse"], [64, "Chorus"], [96, "Outro"]],
    )
    pos = np.arange(2 * RATE) / RATE
    tone = (
        0.33
        * np.sin(pos * 2 * np.pi * 220)
        * (0.55 + 0.45 * np.sin(pos * 19))
        * np.exp(-pos * 0.6)
    )
    bank = {"test": np.column_stack([tone, tone]).astype("float32")}
    for i, (name, kind) in enumerate(
        zip(
            ("Kit", "Bass", "Guitar", "Sample", "Strings", "Keys", "Vocal", "Harmony"),
            ("Kit", "Synth", "Audio", "Sampler", "Synth", "Synth", "Audio", "Audio"),
        )
    ):
        t = Track(name, kind)
        s.tracks.append(t)
        if kind == "Audio":
            t.sound = "Clean amp"
            t.effects = pack("Clean amp")
            t.clips = [Clip(n, 3.2, audio="test") for n in range(i * 2, 128, 4)]
            t.takes = [Clip(32, 3.2, audio="test")]
        else:
            if kind == "Sampler":
                t.sample = "test"
            preset(
                t,
                {"Kit": "Studio kit", "Synth": "Soft keys", "Sampler": "One shot"}[
                    kind
                ],
            )
            t.clips = [
                Clip(
                    n,
                    8,
                    [
                        Note(k, 36 if not i else 48 + k % 4, 0.25 if i == 0 else 0.8)
                        for k in range(8)
                    ],
                )
                for n in range(0, 128, 8)
            ]
    return s, bank


def computer_key(win, letter, down):
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK if down else wx.wxEVT_KEY_UP)
    event.SetKeyCode(ord(letter))
    (win if down else win.view).ProcessWindowEvent(event)


def check_keyboard(win):
    """Send short test pulses into the real worker without opening an audio port."""
    win.document(Song(), {})
    win.add("Synth")
    win.performance()
    win.devices.start()
    render = lambda frames: win.devices.call("process", frames)
    for _ in range(20):
        for keys in [*win.piano_keys, "AWK"]:
            for letter in keys:
                computer_key(win, letter, True)
            assert len(win.held) == len(keys)
            assert all(np.any(block) for block in render(512))
            for letter in keys:
                computer_key(win, letter, False)
            assert not win.held
    render(RATE)
    assert not np.any(render(512))
    win.audio.armed.add(win.selected)
    win.audio.count_bars = 0
    win.audio.record()
    for _ in range(16):
        computer_key(win, "A", True)
        render(1024)
        computer_key(win, "A", False)
        render(512)
    win.audio.stop()
    notes = win.audio.finished.get_nowait()[0].clip.notes
    assert len(notes) == 16 and len({note.start for note in notes}) == 16


def run(dest=None):
    app = setup("Starling")
    if sys.platform == "darwin":
        import AVFoundation as av

        # Verify the frozen bridge without prompting or opening an input.
        status = av.AVCaptureDevice.authorizationStatusForMediaType_(
            av.AVMediaTypeAudio
        )
        assert status in (
            av.AVAuthorizationStatusNotDetermined,
            av.AVAuthorizationStatusRestricted,
            av.AVAuthorizationStatusDenied,
            av.AVAuthorizationStatusAuthorized,
        )
        print("AVFoundation microphone status check passed.")
    with TemporaryDirectory() as tmp:
        win = Starling(tmp)
        # Only the standalone self-test uses memory buffers for both outputs.
        win.ensure_output = lambda: True

        def draw(name):
            win.message = ""
            win.Layout()
            bmp = wx.Bitmap(*win.view.ClientSize)
            dc = wx.MemoryDC(bmp)
            win.view.draw(dc)
            dc.SelectObject(wx.NullBitmap)
            if dest:
                dest.mkdir(exist_ok=True, parents=True)
                bmp.SaveFile(str(dest / f"{name}-{width}.png"), wx.BITMAP_TYPE_PNG)

        try:
            for width, height in ((1376, 862), (1024, 700), (810, 565), (780, 500)):
                win.SetClientSize(win.FromDIP((width, height)))
                win.new() if not win.song.tracks else win.document(Song(), {})
                draw("start")
                for index, (title, _, bpm, bars) in enumerate(EXAMPLES):
                    if index:
                        win.show_panel("Example songs")
                        draw("examples")
                    win.view.hot["Open " + title][1]()
                    assert (win.song.title, win.song.bpm, win.song.end) == (
                        title,
                        bpm,
                        4 * bars,
                    )
                    assert win.path is None and win.song == win.saved
                    assert not win.audio.playing and win.devices.process is None
                    draw(title)
                    if not index:
                        win.view.hot["Track details"][1]()
                        draw("details")
                        win.view.hot["Instrument"][1]()
                        draw("details-instrument")
                        win.view.hot["Close drawer"][1]()
                        draw("details-restored")
                        assert win.inspector
                        win.view.hot["Track details"][1]()
                        win.automate()
                        draw("automation")
                        win.automate()
                        win.select(win.song.tracks[3])
                        win.open_editor("Instrument")
                        draw("automated-instrument")
                        win.open_editor("")
                        win.choose("mix")
                        win.mix_scroll = 3
                        draw("automated-mix")
                        win.choose("song")
                        win.select(win.song.tracks[0])
                        win.show_panel("Keyboard shortcuts")
                        draw("shortcuts")
                        win.dismiss()
                        win.clip_editor()
                        win.select(win.song.tracks[-1])
                        draw("clip-switch")
                        win.open_editor("")
                win.new()
                draw("start")
                win.view.hot["Play an instrument"][1]()
                draw("add")
                win.view.hot["Add Synthesizer"][1]()
                draw("synth")
                win.performance()
                computer_key(win, "A", True)
                computer_key(win, "W", True)
                draw("computer-keys")
                win.performance()
                assert not win.held
                win.new_clip()
                draw("empty-notes")
                x, y, _w, _h = win.bounds["edit"]
                win.down((x + 3, y + 10), False)
                win.up()
                assert win.clip.notes
                win.history(True)
                assert not win.clip.notes
                win.history(False)
                assert win.clip.notes
                win.edit(lambda: win.clip.notes.append(Note(1, 82)))
                draw("notes-above")
                win.octave_by(1)
                draw("notes-below")
                win.octave_by(-1)
                win.new_clip(win.clip.end)
                win.compose()
                for degree in (0, 3, 4, 0):
                    win.chord(degree, True)
                draw("chords")
                win.dismiss()
                assert win.clip.length == 16
                if not win.short:
                    win.expand()
                    draw("expanded-notes")
                win.document(*fixture())
                win.select(win.song.tracks[2])
                win.settings()
                win.audio.live.update(t.id for t in win.song.tracks[1:3])
                win.audio.armed.add(win.selected)
                win.audio.seek(32)
                if width < 1000:
                    win.hide_side()
                draw("song")
                win.audio.record()
                win.audio.process(120512)
                draw("take")
                win.audio.punch = (36, 44)
                draw("punch")
                win.audio.punch = None
                win.audio.stop()
                win.audio.finished.get_nowait()
                for name in (
                    "Library",
                    "Devices",
                    "Outputs",
                    "Live inputs",
                    "Record",
                    "Tracks",
                ):
                    win.show_panel(name)
                    draw(name)
                    win.dismiss()
                win.offer_update(Release("9.9.9", "", "", "", 1))
                draw("update")
                win.dismiss()
                win.export()
                draw("export")
                win.dismiss()
                for key in ("mix", "patch"):
                    win.choose(key)
                    draw(key)
                for i, name in enumerate(
                    ["Steps", "Notes", "Audio", "Instrument", "Chain", "Takes"]
                ):
                    win.select(win.song.tracks[[0, 1, 2, 3, 2, 2][i]])
                    win.open_editor(name)
                    draw(name)
                win.document(Song(), {})
                win.add("External")
                draw("external-devices")
            win.document(
                Song(tracks=[Track("Keys", clips=[Clip(0, 4, [Note(0, 60)])])]), {}
            )
            win.select(win.track, 0)
            win.duplicate()
            win.path = Path(tmp) / "test.starling"
            assert win.save()
            doc, bank = load(win.path)
            assert render_file(Path(tmp) / "out.wav", doc, bank) > 0
            win.show_panel("Mastering")
            win.analyze_mix()
            draw("mastering")
            win.compare(True)
            assert win.audio.audition[0] == 0
            win.compare(False)
            win.set_master(50)
            win.dismiss()
            assert win.audio.audition is None and win.song.finish == 0
            win.show_panel("Mastering")
            win.set_master(20)
            win.accept_master()
            assert win.song.finish == 20
            win.history(True)
            assert win.song.finish == 0
            win.devices.start()
            win.audio.play()
            main, phones = win.devices.call("process", 512)
            assert np.any(main) and np.any(phones)
            win.audio.stop()
            check_keyboard(win)
            print("Starling native views and project round trip passed.")
        finally:
            win.dispose()
            win.Destroy()
            app.ProcessPendingEvents()


if __name__ == "__main__":
    run(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
