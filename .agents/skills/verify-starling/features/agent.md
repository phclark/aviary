# Edit through an agent

A coding agent can read and change the song in an open window through a local connection. The window shows the change at once, and it is one undo step.

## Sub-features

- `agent-attach` finds the open window without setup.
- `agent-edit` plans a change, then applies it once.
- `agent-sounds` finds the instruments, effects and the drummer, and plays them.
- `agent-expression` writes bends, the wheel and other curves of a phrase, and reads them back.
- `agent-stale` refuses a plan after the person changed the song.
- `agent-busy` refuses changes while the person plays, records or holds something.
- `agent-export` saves a copy without touching the open file, with a WAV, stems and MIDI if asked. A name lets the next copy replace it.

## How to get to it (user POV)

- Point an MCP client at `StarlingMCP.exe` next to `Starling.exe`, or at `Starling.app/Contents/Helpers/StarlingMCP` on a Mac. It takes no arguments.

## Driving it

The helper speaks one JSON message a line, so a shell is enough. Below `$M` is the helper of the same build. It is beside `$S` on Windows.

1. Start a window in the background: `$S --do "Example 1;Wait 60000"`. Its connection is in `.work/home/Agent`.
2. Start `$M` with `STARLING_AGENT_DIR=.work/home/Agent`, and send these lines:

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"proof","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"inspect_song","arguments":{}}}
```

The third answer lists seven tools. The fourth names Night Relay, its tracks and a `version`. Use that version with `plan_edit`, and what it returns with `apply_edit`. The window's title gets a `*`, and `history` takes the edit back.

For the new sounds, call `catalog` first without arguments, then with `{"item":"strings/violin"}`, `{"item":"compressor"}` or `{"item":"drummer"}`. Each answer lists the controls with their range. A `plan_edit` with a track of kind `Instrument` (`"instrument":"strings/violin"`), an `effect` and a track of kind `Drummer` with a `drummer` action makes a playable part. After `apply_edit` the window shows the new tracks, the effect's card and the drummer's pattern.

For expression, send a `phrase` with `"bend":[[0,-1],[0.5,0]]` and `"wheel":[[0,0],[4,90]]` for that violin. `read_track` with the clip's ID gives both back unchanged, and the saved project says `"version":3`.

For single notes, send `{"op":"touch","track":…,"clip":…,"notes":[0,[2,4]],"attack":50,"swell":"fp"}`. `read_track` shows `attack` and the points of `swell` on notes 0, 2, 3 and 4, and the plan warns when the track's instrument doesn't follow one of them.

For changes of tempo, send `{"op":"tempo","points":[{"beat":0,"bpm":152},{"beat":16,"bpm":129,"ramp":true},{"beat":32,"bpm":152}]}`. `inspect_song` gives them back with `end_seconds`. In the window, `--do "Seek 24"` shows 140.5 BPM in the header. `save_copy` with `"wav":true,"midi":true` writes a WAV as long as `end_seconds` and its tail, and a MIDI file with a tempo for each sixteenth note of the ramp. `course_tests.blood` proves the times, held notes, recordings and the engine.

`./nest test starling starlingmcp starlingtools agent` proves the rules, the schemas, the limits and who may connect.

For stems, call `save_copy` with `"wav":true,"stems":true,"name":"Draft"`. All files under `stems` are equally long, and their sum is the mix before Main. Call it again with the name alone: `Song.starling` and `Copy.json` are all that is left. A file that another program has open stays until a later copy. Open `Song.starling` of that copy in a window and call `save_copy` with the name again: the answer names `Draft 2`, and the opened copy is unchanged.

## Gotchas

- Without `STARLING_AGENT_DIR` the helper connects to the person's own open window. Never leave it out here.
- Close the helper's input to end it.
