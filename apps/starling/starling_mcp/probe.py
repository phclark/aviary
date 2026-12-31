"""Real wx window and external MCP client sharing one editable song and one history."""

import asyncio
import os
import sys
from concurrent.futures import Future, ThreadPoolExecutor
from multiprocessing.connection import Client as PipeClient
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

import mido
import numpy as np
import soundfile as sf
import wx
from mcp import Client, StdioServerParameters

from starling.agent.wire import start_request
from starling.app import Starling, setup
from starling.project import Song, load, save


def launch(folder, mode="auto"):
    helper = os.environ.get("STARLING_TEST_ADAPTER")
    return Client(
        StdioServerParameters(
            command=helper or sys.executable,
            args=[]
            if helper
            else ["-I", str(Path(__file__).resolve().with_name("launch.py"))],
            env={"STARLING_AGENT_DIR": str(folder / "Agent")},
            cwd=folder,
        ),
        mode=mode,
        read_timeout_seconds=60,
    )


def gui(fn):
    result = Future()

    def run():
        try:
            result.set_result(fn())
        except Exception as exc:  # noqa: BLE001 - re-raise in the test thread
            result.set_exception(exc)

    wx.CallAfter(run)
    return result.result(timeout=15)


def recovery(win):
    journal = gui(lambda: win.journal)
    journal.executor.submit(lambda: None).result(timeout=10)
    return load(journal.path / "Session.starling")


def screen_check(win, track_id, clip_id):
    assert win.IsShown() and win.can_undo()
    assert win.track.id == track_id and win.clip.id == clip_id
    assert win.editor == "Notes"
    assert win.clip.notes[0].pitch == 72
    assert win.audio.song.track(track_id).clips[6].notes[0].pitch == 72
    assert "*" in win.Title
    win.history(True)
    assert win.clip.notes[0].pitch == 60
    win.history(False)
    assert win.clip.notes[0].pitch == 72


async def call(client, tool, **args):
    result = await client.call_tool(tool, args)
    assert not result.is_error and result.structured_content, (tool, result.content)
    return result.structured_content


async def refused(client, tool, **args):
    assert (await client.call_tool(tool, args)).is_error, (tool, args)


async def check_concurrent_requests(client, win, state):
    endpoint, address = gui(lambda: (win.agent.endpoint, win.agent.address))
    malformed = endpoint.with_name("starling-malformed.json")
    malformed.write_text("[]", encoding="utf8")
    # A client that hasn't completed the handshake must not starve another.
    with PipeClient(address):
        assert (await call(client, "inspect_song"))["song_id"] == state["song_id"]
    malformed.unlink()
    started, release = Event(), Event()

    def render(output, command, snapshot, bank):
        started.set()
        assert release.wait(10)
        return {"title": snapshot.title}

    with patch("starling.agent.bridge.export_copy", render):
        request = start_request(
            endpoint,
            {
                "song_id": state["song_id"],
                "command": {"tool": "save_copy", "version": state["version"]},
            },
            12,
        )
        try:
            assert await asyncio.to_thread(started.wait, 4)
            assert (await call(client, "inspect_song"))["song_id"] == state["song_id"]
            await refused(client, "save_copy", version=state["version"])
            plan = await call(
                client,
                "plan_edit",
                version=state["version"],
                actions=[{"op": "song", "title": "Changed during export"}],
            )
            changed = await call(client, "apply_edit", proposal=plan["proposal"])
            assert gui(lambda: win.song.title) == "Changed during export"
        finally:
            release.set()
        assert request.result(timeout=5)["title"] == state["title"]
        await call(client, "history", version=changed["version"], undo=True)
    print(
        "Discovery during a stalled connection or render and duplicate export guard passed."
    )


def fixture():
    # Diagnostic pulses in four regions, no user files or device permissions.
    actions = [
        {
            "op": "song",
            "title": "Signal check",
            "bpm": 144,
            "sections": [
                {"beat": beat, "name": name}
                for beat, name in zip(
                    (0, 8, 24, 48), ("Intro", "Verse", "Chorus", "Outro"), strict=True
                )
            ],
        }
    ]
    for ref, kind, sound, pitch, copies in (
        ("keys", "Synth", "Pure", 60, 16),
        ("kit", "Kit", "Dry kit", 36, 12),
        ("bass", "Synth", "Velvet sub", 36, 10),
    ):
        actions += [
            {"op": "track", "ref": ref, "name": ref, "kind": kind, "sound": sound},
            {
                "op": "phrase",
                "track": ref,
                "start": 0 if ref == "keys" else 8,
                "length": 4,
                "copies": copies,
                "notes": [{"beat": 0, "pitch": pitch, "length": 0.125, "velocity": 68}],
            },
        ]
    return [
        *actions,
        {"op": "track", "name": "Input", "ref": "input", "kind": "Audio"},
        {"op": "recording", "track": "input", "media": "audio1", "start": 24},
        {
            "op": "track",
            "name": "Pad",
            "ref": "pad",
            "kind": "Sampler",
            "sample": "audio1",
        },
        {
            "op": "phrase",
            "track": "pad",
            "start": 48,
            "length": 4,
            "notes": [{"beat": 0, "pitch": 60, "length": 1.0}],
        },
        {"op": "track", "name": "Group", "ref": "group", "kind": "Bus"},
        {
            "op": "mix",
            "track": "keys",
            "gain_db": -10,
            "bus": "group",
            "append_pack": "Warm tape",
        },
        {
            "op": "automation",
            "track": "group",
            "lane": "Level",
            "points": [{"beat": 48, "value": -6}, {"beat": 64, "value": -60}],
        },
    ]


async def exercise(folder, win):
    tone = folder / "Pulse.wav"
    sf.write(tone, np.r_[np.ones(10) * 0.1, np.zeros(4790)], 48000)
    async with launch(folder) as client:
        await refused(client, "inspect_song")
        gui(win.ShowWithoutActivating)
        gui(lambda: win.ingest([tone]))
        gui(win.devices.start)
        before = await call(client, "inspect_song")
        assert before["unsaved"] and before["tracks"][0]["name"] == "Pulse"
        await check_concurrent_requests(client, win, before)
        before = await call(client, "inspect_song")
        assert {tool.name for tool in (await client.list_tools()).tools} == {
            "inspect_song",
            "catalog",
            "read_track",
            "plan_edit",
            "apply_edit",
            "history",
            "save_copy",
        }
        assert (
            "Studio kit"
            in (await call(client, "catalog"))["instruments"]["Kit"]["presets"]
        )
        actions = fixture()
        for action in actions:
            for field in ("media", "sample"):
                if field in action:
                    action[field] = before["media"][0]
        actions.append({"op": "remove_track", "track": before["tracks"][0]["id"]})
        first = await call(
            client, "plan_edit", version=before["version"], actions=actions
        )
        assert first["changes"]["song"]["bpm"]["after"] == 144
        assert first["changes"]["song"]["title"]["after"] == "Signal check"
        assert before == await call(client, "inspect_song")
        created = await call(client, "apply_edit", proposal=first["proposal"])
        assert len(created["tracks"]) == 6 and created["end_beat"] == 64
        assert created["unsaved"] and len(recovery(win)[0].tracks) == 6
        await refused(client, "apply_edit", proposal=first["proposal"])
        await refused(client, "plan_edit", version=before["version"], actions=fixture())
        keys = first["new_tracks"]["keys"]
        group = first["new_tracks"]["group"]
        mix = {"op": "mix", "track": keys, "gain_db": -8}
        overlap = {
            "op": "phrase",
            "track": keys,
            "start": 0,
            "length": 4,
            "notes": [{"beat": 0, "pitch": 60, "length": 0.25}],
        }
        lane = await call(client, "read_track", track_id=group, lane="Level")
        assert lane["points"] == [[48, -6], [64, -60]]
        for name, controls in (
            ("Room", {"send": 50}),
            ("Attack", {"parameters": {"Attack": 22}}),
        ):
            automation = {
                "op": "automation",
                "track": keys,
                "lane": name,
                "points": [{"beat": 4, "value": 32}],
            }
            await call(
                client, "plan_edit", version=created["version"], actions=[automation]
            )
            await refused(
                client,
                "plan_edit",
                version=created["version"],
                actions=[automation, {**mix, **controls}],
            )
        for bad in (
            overlap,
            {**mix, "track": group},
            {**mix, "track": "missing"},
            {**mix, "gain_db": 7},
            {**mix, "track": group, "bus": group},
            {**mix, "plugin": "untrusted"},
            {
                "op": "recording",
                "track": first["new_tracks"]["input"],
                "media": "unknown",
                "start": 0,
            },
        ):
            await refused(
                client, "plan_edit", version=created["version"], actions=[mix, bad]
            )
        assert created == await call(client, "inspect_song")
        test_plan = await call(
            client,
            "plan_edit",
            version=created["version"],
            actions=[
                {**overlap, "allow_overlap": True},
                {"op": "automation", "track": group, "lane": "Level", "points": []},
                {**mix, "track": group},
            ],
        )
        assert len(test_plan["warnings"]) == 2
        track = await call(client, "read_track", track_id=keys)
        clip = track["clips"][6]["id"]
        note_args = {"track_id": keys, "clip_id": clip}
        assert (await call(client, "read_track", **note_args))["notes"][0][
            "pitch"
        ] == 60

        def show_notes():
            win.select(win.song.track(keys), 6)
            win.open_editor("Notes")

        gui(show_notes)
        selected = await call(client, "inspect_song")
        assert selected["selected_clip"] == clip and selected["selected_track"] == keys
        second = await call(
            client,
            "plan_edit",
            version=created["version"],
            actions=[
                mix,
                {
                    "op": "insert",
                    "track": keys,
                    "effect": created["tracks"][0]["effects"][0]["id"],
                    "wet": 50,
                },
                {"op": "clip", "track": keys, "clip": clip, "transpose": 12},
                {"op": "mix", "track": group, "pan": 10},
            ],
        )
        changed = await call(client, "apply_edit", proposal=second["proposal"])
        assert changed["tracks"][0]["gain_db"] == -8
        assert changed["tracks"][0]["effects"][0]["wet"] == 50
        assert (await call(client, "read_track", **note_args))["notes"][0][
            "pitch"
        ] == 72
        undone = await call(client, "history", version=changed["version"], undo=True)
        assert undone["tracks"] == created["tracks"]
        assert recovery(win)[0].track(keys).gain == -10
        assert (await call(client, "read_track", **note_args))["notes"][0][
            "pitch"
        ] == 60
        redone = await call(client, "history", version=undone["version"], undo=False)
        assert redone["tracks"] == changed["tracks"]
        assert recovery(win)[0].track(keys).gain == -8
        exported = await call(
            client, "save_copy", version=redone["version"], wav=True, midi=True
        )
        project = Path(exported["project"])
        original = project.read_bytes()
        assert (await call(client, "inspect_song"))["unsaved"]
        gui(lambda: screen_check(win, keys, clip))
        assert gui(lambda: win.path) is None
        local = await call(client, "inspect_song")
        await refused(client, "history", version=local["version"], undo=True)
        stale = await call(
            client, "plan_edit", version=local["version"], actions=[{**mix, "pan": 25}]
        )
        gui(lambda: win.change(win.track, "gain", -4))
        await refused(client, "apply_edit", proposal=stale["proposal"])
        gui(win.finish)
        await refused(client, "apply_edit", proposal=stale["proposal"])
        manual = await call(client, "inspect_song")
        assert manual["tracks"][0]["gain_db"] == -4
        await refused(client, "history", version=manual["version"], undo=True)
        gui(lambda: win.history(True))
        local = await call(client, "inspect_song")
        swap = await call(
            client, "plan_edit", version=local["version"], actions=[{**mix, "pan": 11}]
        )
        gui(lambda: win.document(*load(project), project))
        await refused(client, "apply_edit", proposal=swap["proposal"])
        assert gui(lambda: win.track.pan) == 0
        assert 0 < exported["sample_peak"] < 1
        assert sf.info(exported["wav"]).subtype == "PCM_24"
        assert (
            sum(msg.type == "note_on" for msg in mido.MidiFile(exported["midi"])) == 39
        )
        print(
            "MCP creation, two edits, stale, replay and invalid requests, undo/redo, WAV and MIDI passed."
        )
    async with launch(folder, mode="legacy") as client:
        state = await call(client, "inspect_song")
        assert state["tracks"] == redone["tracks"]
        await refused(client, "plan_edit", version=redone["version"], actions=[mix])
        request = await call(
            client,
            "plan_edit",
            version=state["version"],
            actions=[{**mix, "gain_db": -14}],
        )
        edited = await call(client, "apply_edit", proposal=request["proposal"])
        saved = await call(client, "save_copy", version=edited["version"])
        song, bank = load(saved["project"])
        assert (
            song.track(keys).gain == -14
            and song.track(keys).clips[6].notes[0].pitch == 72
        )
        assert len(bank[song.track(first["new_tracks"]["pad"]).sample]) == 4800
        assert project.read_bytes() == original and Path(saved["project"]) != project
        print(
            "A separate session reopened and revised the saved song without replacing it."
        )
        audio_id = first["new_tracks"]["input"]
        recording = (await call(client, "read_track", track_id=audio_id))["clips"][0]
        trim = {"op": "clip", "track": audio_id, "clip": recording["id"]}
        for bad in (
            {**trim, "length": 100},
            {"op": "clip", "track": keys, "clip": clip, "length": 5},
            {"op": "remove_clip", "track": audio_id, "clip": clip},
        ):
            await refused(client, "plan_edit", version=edited["version"], actions=[bad])
        plan = await call(
            client,
            "plan_edit",
            version=edited["version"],
            actions=[
                {**trim, "length": 0.125},
                {"op": "remove_clip", "track": keys, "clip": clip},
                {"op": "remove_track", "track": first["new_tracks"]["bass"]},
                {
                    "op": "automation",
                    "track": group,
                    "lane": "Level",
                    "points": [{"beat": 48, "value": -6}, {"beat": 64, "value": -18}],
                },
            ],
        )
        changes = {t["id"]: t for t in plan["changes"]["tracks"]}
        assert plan["changes"]["removed_tracks"][0]["name"] == "bass"
        assert changes[keys]["removed_clips"][0]["id"] == clip
        assert changes[group]["changes"]["automation_points"]["Level"] == {
            "before": [[64, -60]],
            "after": [[64, -18]],
            "offset": 1,
            "more": False,
        }
        cut = await call(client, "apply_edit", proposal=plan["proposal"])
        reloaded, buffers = recovery(win)
        assert len(reloaded.tracks) == 5 and len(reloaded.track(keys).clips) == 15
        audio = reloaded.track(audio_id).clips[0]
        assert audio.length == 0.125 and len(buffers[audio.audio]) == 4800
        restored = await call(client, "history", version=cut["version"], undo=True)
        assert recovery(win)[0] == song
        reroute = await call(
            client,
            "plan_edit",
            version=restored["version"],
            actions=[{"op": "remove_track", "track": group}],
        )
        assert any("directly to main" in warning for warning in reroute["warnings"])
        print(
            "Clip trims, clip and track removal, automation diffs and full restoration passed."
        )

    # Test an imported performance with existing controller data. End this session
    # without an explicit save to exercise the rolling recovery copy.
    bend = mido.Message("pitchwheel", pitch=1024).bytes()
    song.track(keys).clips[6].midi = [[0.0, bend]]
    song.track(keys).plugin = "unavailable-test-plugin"
    song.cue[keys] = -12
    song.mappings.append(
        {"source": ["Test", 0, "CC", 1], "control": "Level", "target": keys}
    )
    source = folder / "With bend.starling"
    save(source, song, bank)
    gui(lambda: win.document(*load(source), source))
    async with launch(folder) as client:
        state = await call(client, "inspect_song")
        removal = await call(
            client,
            "plan_edit",
            version=state["version"],
            actions=[{"op": "remove_track", "track": keys}],
        )
        assert any("headphone mix" in w for w in removal["warnings"])
        assert any("MIDI Learn" in w for w in removal["warnings"])
        removed = await call(client, "apply_edit", proposal=removal["proposal"])
        state = await call(client, "history", version=removed["version"], undo=True)
        assert recovery(win)[0] == song
        await refused(
            client,
            "plan_edit",
            version=state["version"],
            actions=[{"op": "mix", "track": keys, "sound": "Velvet sub"}],
        )
        message = await call(client, "read_track", **note_args)
        assert message["midi"] == [[0, bend]]
        replace = {
            "op": "clip",
            "track": keys,
            "clip": clip,
            "replace_notes": message["notes"],
        }
        await refused(client, "plan_edit", version=state["version"], actions=[replace])
        plan = await call(
            client,
            "plan_edit",
            version=state["version"],
            actions=[{**replace, "expression": "clear"}],
        )
        assert any("Clear recorded" in w for w in plan["warnings"])
        result = await call(client, "apply_edit", proposal=plan["proposal"])
        assert result["unsaved"]
    assert not recovery(win)[0].track(keys).clips[6].midi
    assert load(source)[0].track(keys).clips[6].midi == [[0, bend]]
    print(
        "Controller protection, automation, overlap checks and recovery after exit passed."
    )

    async with launch(folder) as client:
        one = await call(client, "inspect_song")

        def extra_window():
            second = Starling(folder)
            second.document(Song("Second"), {})
            second.ShowWithoutActivating()
            return second

        second = gui(extra_window)
        try:
            gui(second.Hide)
            available = await call(client, "inspect_song")
            assert available["unavailable"] == 1 and len(available["songs"]) == 1
            await refused(client, "catalog")
            gui(second.ShowWithoutActivating)
            choices = await call(client, "inspect_song")
            assert len(choices["songs"]) == 2
            await refused(client, "read_track", **note_args)
            await call(client, "inspect_song", song_id=one["song_id"])
            gui(lambda: win.document(Song("New"), {}))
            await refused(client, "read_track", **note_args)
            await refused(client, "inspect_song", song_id=one["song_id"])
            other = next(s for s in choices["songs"] if s["title"] == "Second")
            blank = await call(client, "inspect_song", song_id=other["song_id"])
            proposal = await call(
                client,
                "plan_edit",
                version=blank["version"],
                actions=[
                    {"op": "track", "name": "Keys", "kind": "Synth", "ref": "piano"}
                ],
            )
            await call(client, "apply_edit", proposal=proposal["proposal"])
            assert gui(lambda: not win.song.tracks and second.track.name == "Keys")
        finally:
            gui(lambda: (second.dispose(), second.Destroy()))
        await refused(client, "catalog")
        assert (await call(client, "inspect_song"))["title"] == "New"
        print(
            "Two visible windows, automatic discovery, document replacement and close passed."
        )


def run(folder):
    app = setup("Starling agent checks")
    win = Starling(folder)
    win.SetClientSize(win.FromDIP((810, 565)))
    with ThreadPoolExecutor(1) as pool:
        task = pool.submit(asyncio.run, exercise(folder, win))
        task.add_done_callback(lambda _: wx.CallAfter(app.ExitMainLoop))
        try:
            app.MainLoop()
            task.result()
        finally:
            win.dispose()
            win.Destroy()


if __name__ == "__main__":
    with TemporaryDirectory() as root:
        run(Path(root))
