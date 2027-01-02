# Shape single notes

Each note can say how it is played, and the editor sets that for one note or many.

## Sub-features

- `touch-choose` takes several notes with Shift, and all with Ctrl+A.
- `touch-marks` sets Staccato, Accent, fz, Slur and fp for all of them as one step.
- `touch-curves` draws bends and swells by hand or from a ready-made shape.
- `touch-clip` draws the wheels of a clip.
- `touch-heard` offers only what the instrument follows.

## How to get to it (user POV)

- Open the notes of a clip and press **Touch** beside **Quantize**, or choose **Shape…** in a note's menu.
- Drag across the grid with Shift held to choose notes.

## Driving it

- **The panel.** `$S --size 780x500 --do "Example 4;Track 4;Open Notes;Touch Stroke;Select All Notes;Mark Slur;Mark fp;Shot $P/stroke.png;Touch Bend;Shape Scoop;Point 1;Shot $P/bend.png;Touch Swell;Shot $P/swell.png;Touch Wheels" --shot $P/clip.png`. Eleven notes are chosen. Lines join them, each has a darker end and a curve that climbs to its pitch, and the chosen point of the curve shows its beat and semitones.
- **What an instrument follows.** `$S --do "Example 5;Track 2;Open Clip;Open Notes;Touch Stroke;Select All Notes" --shot $P/plain.png`. The synth's panel says that it plays every note in the same way.
- **Pointer and keys.** `./nest test starling`. `touching_tests.blood` chooses, drags, draws and types at the largest and the smallest window, and `manner_tests.blood` proves files, cuts, MIDI and the sound.
- **Through an agent.** See `agent.md`: the same fields are on each note of `phrase`, `replace_notes` and `read_track`, and the operation `touch` changes many notes.

## Not covered here

Whether an accent or a slur sounds right needs ears. Export before and after, and listen.
