# Timeline

Put clips in order and cut them.

## Sub-features

- `timeline-reorder` drags a clip to another place.
- `timeline-trim` drags the edge of a clip, sound or text. A label shows the new length. A photo can also get longer.
- `timeline-text` has a row for each text, above the clips, with its words at the left end. New ones go on top. A text in a higher row lies over the others in the picture. Drag it up or down to change that.
- `timeline-split` cuts at the playhead. **Duplicate** and **Delete** act on the selected clip.
- `timeline-sound` moves a sound, each in its own row.
- `timeline-zoom` with the slider, `=`, `-`, `0`, and Ctrl or Command and the wheel, which keeps the moment under the pointer.
- `timeline-scroll` with the wheel, from any place on the timeline and while it plays. A drag on the ruler or on empty room, the middle button anywhere, and the slim bars do it too. A click on the ruler moves the playhead, and its white handle scrubs. Rest on the ruler to see all of this.

## How to get to it (user POV)

- Drag the middle of a clip to move it. A line shows where it will land. Point at an edge: a handle shows, and the pointer turns into arrows. Drag it to trim.
- The buttons at the end of each row add a text, media or a sound. Split, Duplicate and Delete are beside the time.
- Press S to split. Press Delete to remove. **Clip Settings** has the same trim, with handles.

## Driving it with the command line

- **Split and move.** `--do "Try Sample;Seek 7;Split;Move Later;State" --shot $P/moved.png`. Five clips, and the second half of the hills comes after the desert.
- **Trim.** `--do "Try Sample;Seek 7;Set In=100;Set Out=300;State"`. That clip has `begin` 1 and `end` 3, and the movie is 4 seconds shorter.
- **A photo's length.** `$X photo.jpg --do "Select Clip 0;Pull End=3" --shot $P/photo.png`. The label reads 8 s. With `;Let Go;State` the clip has `end` 8.
- **Texts.** `--do "Try Sample;Add Text;Seek 4;Add Text;State"`. Two bars in two rows.
- **Many texts.** `--size 810x565 --do "Try Sample;Add Text;Add Text;Add Text;Add Text;Add Text;Zoom In Timeline"`. A slim bar beside the texts and one below the sounds. The clips are still in view.
- **The ruler's note.** `--do "Try Sample;Tip Move the playhead"`.
- **By mouse.** `./nest test swift` covers every press, drag and the wheel. On Windows, `drive.ps1` with `down`, `move` and `up` drags in the real window, and with `mdown`, `mup`, `wheel` and `hwheel` it scrolls. Send several `move` steps.

## Gotchas

- One drag is one undo step.
- There is room to work after the last clip, so the timeline scrolls on until half of it is empty. **Fit Timeline** goes back.
- While it plays, the view stays where it was scrolled until the playhead comes by, or something else moves the playhead.
- The sound rows end with the last picture. A longer sound is cut there, also in the exported movie.
