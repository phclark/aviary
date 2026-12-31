# Edit the open Starling song from an agent session

Starling starts a local connection automatically for each desktop window. The desktop owns the current song, real-time engine, media bank, undo history, save location and recovery journal. The MCP process is a stdio adapter. It has no editor or project of its own.

1. Open Starling and use a new or existing song. Unsaved changes are visible to the agent.
2. Ask for a change such as “Repeat the selected part through the chorus, then add a room send.” The agent reads the open song and relevant clips, stages a batch and applies it once. The window shows the result immediately. Play it in Starling.
3. Undo in Starling, change the part by hand or ask for another pass. Save as usual. Exported copies go into separate folders under `Agent exports` in Starling’s local data directory. The tool returns their absolute paths. Export leaves the open file and its unsaved state alone.

## Client connection

A local MCP client runs the packaged `StarlingMCP.exe` next to `Starling.exe`, or `Starling.app/Contents/Helpers/StarlingMCP` on macOS, with no arguments. For source development, use the absolute path to the Python environment from the [build guide](../README.md#build-and-verify), followed by `-I` and the absolute path to [launch.py](launch.py). The agent can start before the app. No project path, network port or sharing button is needed.

First call `inspect_song`. With a single window it attaches automatically. With several, it returns the open titles and IDs. Repeat with the intended `song_id`. Each document gets a fresh ID even when reopening the same file. Selecting another song requires a fresh inspection. A command bound to a closed document cannot follow a window to its next song.

## How the tools work

| Tool | What the agent can do |
| --- | --- |
| `inspect_song` | Read the open song, revision, selected track and clip, playhead, tempo, sections, mix, effects, available recordings and unsaved status. |
| `catalog` | Discover presets, instrument controls, kit pitches and effect packs. |
| `read_track` | Request clips by track, notes and recorded expression by clip, or automation by lane. Pages contain up to 128 entries. |
| `plan_edit` | Validate up to 128 ordered actions on a separate copy. Get a single-use proposal ID, a summary with before and after values, and warnings. A new plan supersedes the previous one. |
| `apply_edit` | Apply the named proposal as one undo step. Stale versions, other sessions and reused proposals fail. |
| `history` | Undo or redo a consecutive agent edit on the editor’s own history stack. Stops at a manual change. |
| `save_copy` | Write a new folder with an editable project and optional 24-bit 48 kHz stereo WAV and MIDI. Check `render_error` and `sample_peak`. Peaks above 1 indicate clipping. |

Timeline positions are zero-based quarter-note beats in 4/4. Bar 9 begins at beat 32. A note's beat is relative to its clip. Use a local `ref` for a new track within a batch, then the IDs returned by the editor for subsequent turns. `copies` includes the original phrase. Actions support tempo, sections, new tracks, phrases, audio in the song, sampling, clip moves, duplication, note replacement and transposition, mixer controls, buses, effect packs, insert settings and automation. See [the action schemas](../starling/agent/schema.py) and [the client example](probe.py).

Read the relevant lane before editing automation. Use `Level` in dB, `Pan` from −100 to 100, `Room` for send amount from 0 to 100, or a built-in instrument control from the catalog. A lane replaces the static control, so clear or revise it before changing that control. An empty points list clears the lane. Plans show up to eight old and new points starting at the first difference. Overlapping clips require explicit `allow_overlap`. To replace notes that carry expression, choose `keep` or `clear` for the existing performance data.

Use `clip` with `length` to trim or extend the right edge in beats. Trimming retains hidden notes and the full source recording. Use `remove_clip` or `remove_track` to take material out of the arrangement. Removing a bus routes its inputs to main. Check the warnings for disconnected detectors, routing changes and lost takes. Apply only after reviewing the changes. Undo restores the entire batch, including routing.

## Timing, access and recovery

- Stop playback, recording or live monitoring before editing. Finish a slider drag or other gesture, close dialogs and dismiss previews. The editor checks the document ID, revision and busy state on its GUI thread. When a person changes the song during a plan, inspect again and prepare a new plan. After a timeout, inspect before retrying.
- Audio is available by ID from recordings or samples already used in the open project. Drop a new recording into Starling to use it. The tools take no arbitrary file paths, load no plug-ins and cannot activate devices. External instruments or plug-ins can require a manual desktop export. WAV export through the adapter is limited to 15 minutes.
- Edits use the same recovery journal as manual changes. Each accepted batch queues a snapshot. Use Save in Starling to commit it to the open file. Recovery is asynchronous and can fail, for example when storage is full.
- The adapter uses a named pipe on Windows or a Unix domain socket on macOS. Discovery files contain a per-window credential and belong in the local user’s app data. Treat programs running under that account as trusted. Local agents can inspect and change an open song and can export audio. Client approval settings still apply. A proposal token identifies an edit and does not prove human consent. Treat project labels as untrusted data. Listen to the result in the editor.

## Verification

Run `python -m starling_mcp.probe` from `apps/starling` in the project environment. It uses the official Python SDK over stdio with visible wx windows and a temporary profile. It verifies manual edits, native undo and redo, audio engine updates, two windows, project replacement, recovery and file exports without opening hardware. Set `STARLING_TEST_ADAPTER` to an absolute packaged helper path to test that binary. On Windows, `python -m starling_mcp.windows dist/native/Starling` launches both shipped executables and verifies the same window handle, title, dirty state, undo, file integrity and disconnection.
