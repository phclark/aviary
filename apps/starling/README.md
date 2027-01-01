# Starling

Starling is a native multitrack editor for recorded audio, MIDI performances and drawn notes. Drop a song, audio file or MIDI file on the window to open it.

- On Apple Silicon, open the `.dmg` file and drag Starling to Applications, or unpack the zip. Then open `Starling.app` or double-click a `.starling` project in Finder. The app is ad hoc signed and has no Apple notarization.
- On Windows, open the `-setup.exe` file to install Starling for your account, or unpack the zip and run `Starling.exe`. Keep `StarlingMCP.exe` and the `_internal` folder next to it, and save your songs somewhere else.

In **Computer keys**, the piano labels the mapped keys and highlights held notes. Press Escape or switch away from the app to release them.

## Try an example

Choose **Night Relay** (techno), **Apricot Sky** (synth-pop) or **Low Tide** (downtempo) on the empty workspace or in **More → Example songs**. Each opens a fresh editable copy. Choosing a song leaves it silent. Press Space or click Play to use the last available output. On first use choose **Play through** followed by your output. The same chooser appears when you play your first instrument. **Advanced** lists alternate drivers when several share a device name. You can also set up Main and Headphones in Devices.

Change the notes, mixer or effects, then press ⌘S on Mac or Ctrl+S on Windows to save your own project. **New song** returns to an empty workspace.

## Find your way around

- Select a track in **Song** or use its name at the bottom left to switch tracks with a drawer open. Use **Mix** for levels and **Patch** for routing. **Devices** connects hardware and **Outputs** controls what you hear.
- Select **Clip**, **Instrument** or **Effects** along the bottom. Click the same button again, click × or press Escape to close the drawer. **Details** opens the track sidebar. When space is tight, the drawer temporarily replaces the sidebar.
- Click the **…** on a selected track for its menu. Right-click a clip, an empty lane, a note or a mixer channel for actions on that item. A down arrow opens a menu. Hover for a hint or see **More → Keyboard shortcuts**.
- Use **Automate** to show a lane. Choose a parameter under the track name, then click the line to add a point. Drag an existing point to move it. Controls marked **Auto** show the current value. Open their menu to edit the curve or clear it and keep the value at the playhead. Undo restores the curve. Right-click a point to delete it. Click **Automate** again to hide the lane.

## Work with an agent

Open a song or start with an empty window. Ask your agent to inspect the open Starling song and edit it. For example, select a clip and ask “Repeat this clip twice and raise the last copy one octave.” The timeline, piano roll and mixer reflect the changes. Use Undo to revert a whole agent edit and Save to keep it in your project.

Starling connects automatically while open. A local MCP client launches the included `StarlingMCP.exe` on Windows or `Starling.app/Contents/Helpers/StarlingMCP` on macOS, with no arguments. The helper connects to the running app. It never launches another editor. If there are multiple windows, the agent can select the intended song by ID.

Stop playback, recording or Live and finish any active gesture or preview before applying edits. If you change the song while the agent is preparing a change, it must read the new version and plan again. Changing or closing the project invalidates its pending edits.

Local programs running under your account can access open songs through this connection. An agent can see unsaved material and export a copy. Use trusted clients and check what they send to their model provider. No model is bundled with Starling.

## Your first recording

1. **Choose what to play.** Start with **Play an instrument** for a synth, kit or sampler. Choose **Use audio input** for clean mono Voice, Guitar through an amp, or clean stereo Line. Open **Devices** at the bottom of the rail. Choose Main or Headphones and assign any inputs you’ll use. No microphone opens on startup.
2. **Hear the result.** Click a key or pad, or press **K** and play the computer keyboard with **A W S E D F T G Y H U J K**. Press Escape to leave keyboard mode. In Instrument, A shows the piano shortcut when keyboard mode is off. Shift+A opens automation there. Enable **Live** on a track to hear an attached instrument through its effects while stopped or playing. Open the Live count beside Record to see which inputs are on. Select headphones before enabling a microphone.
3. **Record.** Click **Arm** on each track to keep, then the red Record button. Arm and Live are independent. The recording options in the bottom strip set the count-in, click, loop and punch range. The red range shows punch recording and must fit inside an active loop. Choose a missing input directly in Record. Record again to finish while playback continues, or Stop to finish and rewind. Audio recordings retain the dry take so you can change the sound later.
4. **Edit.** Double-click an empty space on an instrument track to make a clip. Double-click a clip to edit it. Draw notes or kit steps. Use the octave buttons to reach notes above or below the grid. Expand Notes to see two octaves. The plus at the last bar extends the clip. In Chords, each + adds a full bar and advances to the next. Duplicate selects the copy and skips occupied space. Drag the ruler to loop complete bars, or hold Alt for sixteenths. Drag a selected clip edge to trim or extend, or use the clip menu to enter its length. Alt bypasses movement snapping. To combine takes, open **Takes**, choose a pass, drag a phrase, **Listen**, then **Use phrase**. The original takes remain available.
5. **Shape the sound.** Use **Instrument** to adjust a sound or **Library** to try presets. Open **Effects → Packs** to add or save a chain. Change a serial insert to parallel A or B. Consecutive routed inserts share a split, and a serial insert rejoins the paths. The track sets the blend for its splits. In **Patch**, choose a detector for sidechain compression, a room send and a bus or Main output. Circular connections are rejected.
6. **Finish.** Use Mix to set levels and pan. In **Mastering**, analyze the mix, adjust the suggested gain and saturation, hold Compare to check the untreated signal at matched RMS and choose **Keep mastering**. Escape cancels the preview. Save a self-contained `.starling` project with Ctrl+S. Export stereo 24-bit, 48 kHz WAV or a MIDI file. Use **Check peak** to measure the selected export, including mastering. You can cancel a clipping WAV before the destination is replaced. **Show in folder** opens the export location. The headphone balance, monitor trims, click and unrecorded inputs stay out of the WAV.

## Monitoring and hardware

- On macOS, choosing an audio input for the first time asks for microphone access. This includes guitars connected through an audio interface. If access was denied, enable Starling in **System Settings → Privacy & Security → Microphone**, then select the input again.
- If you plug in a new interface during a session, stop playback, recording and Live. Disconnect audio inputs and outputs in Devices, then choose **Refresh devices** in an input or output menu. Starling reconnects MIDI ports by name and reports any missing ones. If two audio interfaces have identical names and channel counts on the same host, rename one or disconnect it before refreshing.
- **Headphones only** in Outputs silences the entire speaker mix. **Phones** on an individual Live row routes just that live source through its built-in track effects to headphones. It bypasses shared sends, buses and detector feeds. The recorded part still plays through the mix. Plug-ins and external instruments require the normal monitoring route.
- Enable each controller in Devices. Choose a playing input and MIDI channel, then use **MIDI Learn** to assign a key, pad or knob to a transport command, track level or instrument parameter. The project stores these mappings. Playback of raw MIDI expression depends on the receiving instrument.
- On an external MIDI track, choose the MIDI output and channel, then the interface input and audio channel for its return. Enable **Live** to listen to the return. **Send clock** is optional. From the sound menu, **Arm an audio return** creates a separate audio track. Record the return and mute the external track before WAV export.
- Use trusted VST3 instruments or effects only. Reconnect them explicitly when reopening a song. A saved project does not include plug-in binaries. Starling remembers output identities, enabled MIDI inputs, monitor levels, count-in and recording offset on this computer. Listening or opening Devices or Outputs reconnects matched devices. No audio input or Live monitoring is restored automatically. Check the output assignments and monitoring level before a performance.
- After an interruption, open a recovery as a copy and save to a new location. The Recovery panel also offers an explicit discard action. Starling keeps projects local.

## Shortcuts

On macOS, use Command (⌘) for Ctrl and Option for Alt. Press H to hide the controls and ⌘H to hide Starling. Swipe horizontally over the song to pan along the timeline.

| Action | Key |
| --- | --- |
| Play or return to playback start | Space |
| Previous or next clip / note | Left or Right |
| Choose from the clip or note list | Ctrl+G |
| Record | R |
| Loop | L |
| Split at playhead | X |
| Edit clip | Enter |
| New track, duplicate clip | Ctrl+T, Ctrl+D |
| Library, automation | B, A (Shift+A in Instrument) |
| Details, hide controls | I, H |
| Undo, redo | Ctrl+Z, Ctrl+Shift+Z |
| Save as, export | Ctrl+Shift+S, Ctrl+E |

## Updates

The packaged app looks for a newer release on GitHub at most once a day. It sends nothing about you or your songs. When there is one, Starling offers it in the window, and **More → Update** keeps it at hand. Download it, then choose **Restart to update** once your song is saved and nothing is recording.

Starling checks the download against its published checksum before it unpacks anything. The version you had stays in place until the new one has opened its window, and comes back if the new one cannot start. If the power fails in the middle of the change, open the folder named “Starling (previous)” and Starling puts itself back. Close other Starling windows first. On Windows, Starling does not update while its folder also holds files of yours.

## License

The packaged Starling is covered by the GNU General Public License, version 3, because it contains the pedalboard library, while Starling's own source is under the [MIT License](../../LICENSE).

The package carries the license of every component. Choose **More → About Starling** to read them. [licenses/README.txt](licenses/README.txt) lists the main ones and where to get their source.

## Build and verify

Run everything from this folder with Python 3.12 and Blood 0.0.26 on PATH. The version comes from [VERSION](VERSION). Blood builds the small library that lays out the window, in a temporary workspace of its own.

### Windows

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r starling/requirements.txt -r starling/requirements-agent.txt -r starling/requirements-dev.txt
python -m starling.build --test
python -m starling
python -m pytest -q starling/tests
python -m starling --self-test .work/views
python -m starling_mcp.probe
python -m starling.bench
```

Package the app and check what people will download:

```powershell
python -m starling.build --archive
python -m starling_mcp.windows dist/native/Starling
python -m starling.tests.release_check dist/native/Starling
```

### Apple Silicon

Use native arm64 Python with the macOS framework build and the Xcode command line tools.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r starling/requirements.txt -r starling/requirements-agent.txt -r starling/requirements-dev.txt
python -m starling.build --archive
python -m pytest -q starling/tests
python -m starling_mcp.probe
check=$(mktemp -d)
ditto -x -k ../../dist/Starling-*-macos-arm64.zip "$check"
codesign --verify --deep --strict "$check/Starling.app"
"$check/Starling.app/Contents/MacOS/Starling" --self-test "$check/views"
```

`--archive` packages the app in `dist/native` and writes the release zip to the repository's `dist` folder.

The self-test exercises the editor, a saved project, the file renderer and the audio worker without opening a physical input or output. `release_check` updates copies of the packaged app from a local server, including a wrong checksum, a new version that cannot start and an interruption halfway. The benchmark measures a synthetic processing load. None of them measures physical latency.

## Extending an instrument

Register a stable kind in `starling/instruments.py` in both processes by adding an entry to `INSTRUMENTS`. Supply a tuple of control names, matching preset values, a vectorized voice function and an editor. The first preset initializes the track. A voice receives the track, sample positions, pitch, note duration, immutable audio bank and parameters. Return mono or stereo samples with frames in the first dimension. The engine applies velocity, inserts and mix settings. The existing synth, kit and sampler show different controls and performance surfaces. For custom layouts supply `draw(host, surface, track, bounds)`. Use the native surface for hits and ranges and the host's change and finish methods for one undo entry per gesture. Rebuild after adding a type so the worker and desktop load the same definitions.

## Current limits

This first build uses a fixed 4/4 grid, one song tempo, a 48 kHz engine, a main mix and one headphone mix. The routing editor provides serial and parallel inserts, bus assignments, a shared room and detector routing. Arbitrary patch networks, advanced tempo mapping, time stretching, per-note MPE editing, plug-in latency compensation, stem export and a modeled string instrument are outside this build. Mastering uses peak and RMS analysis, gain and soft saturation. It reports sample peaks. It does not measure intersample peaks or LUFS. Test your audio and MIDI devices, plug-ins, latency, drift and disconnect handling before relying on the app for a session. The automated tests use simulated devices and permission responses.
