# Edit and undo

Every change to a song is one step that a person can undo and redo.

## Sub-features

- `edit-track` adds an instrument track.
- `edit-undo` takes the change back and clears the mark in the title.
- `edit-redo` brings it back.

## How to get to it (user POV)

- Click **Add track** under the tracks, or **Play an instrument** on the empty workspace.
- Click the undo and redo arrows at the top right, or press Ctrl+Z and Ctrl+Shift+Z.

## Driving it with drive

Preconditions: a new window with the title `Untitled  ·  Starling`.

- **Add.** `drive press "Play an instrument"`, then `drive press "Add Synthesizer"`, prints `Untitled *  ·  Starling`. `drive names` lists `Undo`.
- **Undo.** `drive press Undo` prints `Untitled  ·  Starling`. `drive names` lists `Redo` and `Play an instrument` again.
- **Redo.** `drive press Redo` prints `Untitled *  ·  Starling`.
- **Proof.** Take a picture after each step. The track appears, goes and returns.
- **Leave it clean.** `drive press Undo` before `drive close`.

## Gotchas

- `Undo` and `Redo` are only in the list while they can do something.
- The keyboard ways in need an unlocked screen and a real key press. The driver does not cover them. `starling/tests/test_editor.py` covers the keys inside the app.
