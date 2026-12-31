# Open an example song

Starling comes with three songs. Each opens as a fresh copy that a person can change without touching the original.

## Sub-features

- `example-start` opens a song from the empty workspace.
- `example-menu` opens a song from the menu while another song is open.
- `example-silent` opens a song without starting playback.

## How to get to it (user POV)

- Click **Night Relay**, **Apricot Sky** or **Low Tide** on the empty workspace.
- Choose **More → Example songs**, then a song.

## Driving it with drive

Preconditions: a new window with the title `Untitled  ·  Starling`.

- **From the start.** `drive press "Open Night Relay"` prints `Night Relay  ·  Starling`. `drive names` now lists `Mix`, `Patch` and `Edit clip`.
- **From the menu.** `drive menu More "Example songs"`, then `drive press "Open Low Tide"`, prints `Low Tide  ·  Starling`.
- **Silent.** `drive names` lists `Play`, not `Pause`.
- **Proof.** `drive shot .work/verify/proof/example.png` shows eight or fewer named tracks with clips and the tempo of that song: 132, 105 or 84 BPM.

## Gotchas

- With unsaved changes Starling asks about them first. The driver cannot answer that question, so undo the changes before you open a song.
- The title has no `*`. A `*` right after opening means that the copy counts as changed, which is a bug.
