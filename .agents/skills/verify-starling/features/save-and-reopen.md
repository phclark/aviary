# Save and reopen

A song is one `.starling` file that holds its notes, sounds and recordings.

## Sub-features

- `save-reopen` opens the file with the same content.
- `save-recovery` keeps a copy while a song has unsaved changes.
- `save-old` reads and writes the same form as version 0.1.0.

## How to get to it (user POV)

- Choose **File → Save** or **Save As…**, or press Ctrl+S.
- Open the file with **Open or Import…**, by dropping it on the window, or by starting Starling with it.
- After an interruption choose **File → Recovery…**.

## Driving it

- **Save.** `$S --example 2 --save $P/song.starling`, then `$S $P/song.starling --save $P/again.starling`. Both hold the same `project.json`.
- **Reopen.** `$S $P/song.starling --shot $P/reopened.png` shows Apricot Sky's tracks and clips, and the title `song  ·  Starling`.
- **Recovery.** Start `$S --do "Example 1;Add Synth;Wait 600000"`, wait five seconds, and end that process by its number. `$S --do "Panel Recover;Shot $P/recover.png;Restore 1" --shot $P/restored.png` lists the copy, then shows it with nine tracks and a `*`.
- **Old songs.** `./nest test starling` opens `proof/everything.starling` from 0.1.0, saves it and compares.

## Gotchas

- The dialogs belong to the system. A person has to check **Save As…** once on each system.
- A copy whose Starling still runs is not listed.
