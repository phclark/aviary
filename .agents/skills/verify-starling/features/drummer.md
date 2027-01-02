# Let a drummer play

A drummer's track holds clips that keep settings instead of single notes. The pattern shows in the timeline.

## Sub-features

- `drummer-add` adds a track with a first clip that already plays.
- `drummer-style` changes style and player, and with them the kit, unless the person chose one.
- `drummer-pad` makes the beat simpler or busier, softer or louder, by dragging the dot.
- `drummer-clips` keeps settings for each clip.
- `drummer-notes` turns a clip into ordinary notes, as one step of undo.

## How to get to it (user POV)

- Choose **Add track**, then **Drummer**.
- Choose one of the drummer's clips, then **Clip** along the bottom. **Instrument** shows the kit itself, and so does **Kit · …** in the panel.

## Driving it

- **Add and change.** `$S --example 5 --do "Add Drummer;Shot $P/drummer.png;Beat jazz;Beat Player 2;Shot $P/jazz.png;Beat More" --shot $P/more.png`. The pattern in the timeline changes with each step. The song stays at 104 BPM, and the panel offers the tempo of the style.
- **Notes.** `$S --example 4 --do "Track 6;Open Clip;Beat Notes;Open Steps" --shot $P/notes.png` shows the beat as steps to edit, and the clip no longer names a style.
- Take the panel at 1376x862, 810x565 and 780x500.

`./nest test starling` drags the dot, switches pieces and checks that the same settings always give the same beat (`groove.blood`, `panel_tests.blood`). `./nest test drummer` proves every style and player.

## Gotchas

- Editing one note of a drummer's clip makes all its notes the person's own. The pad is gone from then on, and **Undo** brings it back.
- Changing the song's tempo asks the drummer again, because looseness and push are in milliseconds.
