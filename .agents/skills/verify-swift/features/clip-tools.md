# Clip tools

Change how the selected clip runs, sounds and looks.

## Sub-features

- `tool-speed`, `tool-volume`, `tool-fade` with a slider. A photo has a duration instead of a speed.
- `tool-text` adds a title, with its color, size and height.
- `tool-frame` sets the movie's shape, fit or fill, scale and place. It also turns and flips.
- `tool-look` picks a color look and its strength.
- `tool-reset` puts the clip back, or one slider with a double click.

## How to get to it (user POV)

- The rail on the left, the **Clip** menu, or I for Clip settings.

## Driving it with the command line

- **All at once.** `--do "Try Sample;Seek 7;Set Speed=150;Look Warm;Title Quiet Places;Portrait Movie" --shot $P/tools.png`. The hills are warmer, the title stands below them, the panel reads 1.5× and the picture is tall.
- **Panels.** `--do "Try Sample;Text"`, then `Frame` and `Look`, at both window sizes. Nothing may be cut off or overlap.
- **Undo.** Add `;Undo` once for each step. `State` must equal the first one.

## Gotchas

- Text belongs to the whole clip. Split first to show it for a shorter time.
- A sound has no text, frame or look. Those rows are gray while it is selected.
- What the preview shows must be in the export too. Check one frame of each after a change to `picture.blood` or `type.blood`.
