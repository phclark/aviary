# Timeline

Put clips in order and cut them.

## Sub-features

- `timeline-reorder` drags a clip to another place.
- `timeline-trim` drags the edge of a clip or sound.
- `timeline-split` cuts at the playhead. **Duplicate** and **Delete** act on the selected clip.
- `timeline-sound` moves a sound, each in its own row.
- `timeline-zoom` with the slider, `=`, `-`, `0` and the wheel.

## How to get to it (user POV)

- Drag the middle of a clip to move it, or an edge to trim it. A line shows where it will land.
- Press S to split. Press Delete to remove. **Clip Settings** has the same trim, with handles.

## Driving it with the command line

- **Split and move.** `--do "Try Sample;Seek 7;Split;Move Later;State" --shot $P/moved.png`. Five clips, and the second half of the hills comes after the desert.
- **Trim.** `--do "Try Sample;Seek 7;Set In=100;Set Out=300;State"`. That clip has `begin` 1 and `end` 3, and the movie is 4 seconds shorter.
- **By mouse.** `./nest test swift` covers every press, drag and the wheel. On Windows, `drive.ps1` with `down`, `move` and `up` drags in the real window. Send several `move` steps.

## Gotchas

- One drag is one undo step.
- The sound rows end with the last picture. A longer sound is cut there, also in the exported movie.
