# Edit and undo

Every change to a song is one step that a person can undo and redo.

## Sub-features

- `edit-track` adds an instrument track.
- `edit-undo` takes the change back and clears the mark in the title.
- `edit-redo` brings it back.
- `edit-gesture` makes one step of a whole drag.

## How to get to it (user POV)

- Click **Add track**, or **Play an instrument** on the empty workspace.
- Click the undo and redo arrows, choose them in **Edit**, or press Ctrl+Z and Ctrl+Shift+Z.

## Driving it

- **All three.** `$S --do "Example 1;Add Synth;Shot $P/added.png;Undo;Shot $P/undone.png;Redo" --shot $P/redone.png`. The ninth track appears, goes and returns, and the title has its `*` only while it is there.
- **Gestures.** `./nest test starling`. `pointer_tests.blood` drags clips, notes, curves and faders and counts the steps.
