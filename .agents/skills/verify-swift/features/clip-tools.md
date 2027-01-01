# Clip tools

Change how the selected clip runs and sounds, its title and its place in the frame. [Picture](picture.md) has the crop, the adjustments and the looks.

## Sub-features

- `tool-speed`, `tool-volume`, `tool-fade` with a slider. A photo has a duration instead of a speed.
- `tool-text` adds a title, with its color, size and height.
- `tool-resize` sets fit or fill, scale, place and the movie's shape. A button leads to the export window, which has the movie's size in pixels.
- `tool-reset` puts the clip back, or one slider with a double click.

## How to get to it (user POV)

- The rail on the left, the **Clip** menu, or I for Clip settings.

## Driving it with the command line

- **All at once.** `--do "Try Sample;Seek 7;Set Speed=150;Set Scale=150;Title Quiet Places;Portrait Movie;Clip Settings" --shot $P/tools.png`. The title stands below the hills, the panel reads 1.5× and the picture is tall.
- **Panels.** `--do "Try Sample;Text"`, then `Resize`, at both window sizes. Nothing may be cut off or overlap.
- **Undo.** Add `;Undo` once for each step. `State` must equal the first one.

## Gotchas

- Text belongs to the whole clip. Split first to show it for a shorter time.
- A sound has no text and no picture. Those rows are gray while it is selected.
- What the preview shows must be in the export too. Check one frame of each after a change to `picture.blood` or `type.blood`.
