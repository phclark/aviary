# Clip tools

The sidebar on the right has everything for the selected clip, sound or text. [Picture](picture.md) has the crop, the adjustments and the styles.

## Sub-features

- `tool-tabs` Clip, Picture, Adjust and Styles for a clip. A text or a sound has one page of its own.
- `tool-speed`, `tool-volume` with a slider. A photo has a duration instead of a speed.
- `tool-fade` has the seconds to fade in and to fade out, each by itself. At a cut with a [transition](transitions.md) there is none.
- `tool-text` adds any number of texts, with font, size, bold, italic, underline, strikethrough, color, alignment and fades. Drag one in the picture to place it. Lines show when it is in the middle. A double click starts typing.
- `tool-resize` sets fit or fill, scale, place and the movie's shape. A button leads to the export window, which has the movie's size in pixels.
- `tool-number` types the value beside a slider, In and Out too. Enter, Tab and a click elsewhere keep it, Escape doesn't.
- `tool-reset` puts the clip back, or one slider with a double click.

## How to get to it (user POV)

- Select something on the timeline. B or the button at the top right hides the sidebar. The **Clip** menu and T add a text.

## Driving it with the command line

- **All at once.** `--do "Try Sample;Seek 7;Set Speed=150;Set Scale=150;Portrait Movie" --shot $P/tools.png`. The sidebar reads 1.5× and the picture is tall.
- **Texts.** `--do "Try Sample;Seek 1;Add Text;Words Quiet Places;Font Georgia;Italic;Add Text;Words Second" --shot $P/texts.png`. Two texts, the second below the first, and two bars on the timeline.
- **Tabs.** Clip shows by itself. Then `Resize`, `Adjust` and `Styles`, at both window sizes. Nothing may be cut off or overlap.
- **A font that is missing.** Write a project with `"font":"Nowhere Sans"` and open it. The window says so, and so does the sidebar.
- **Undo.** Add `;Undo` once for each step. `State` must equal the first one.

## Gotchas

- A text keeps its own time when clips move. Nothing of it is exported after the last picture.
- Projects from before 2.2 have a title in each clip. It becomes a text when the project is opened.
- Bold or slanted letters are made from the plain ones when the font has none.
- What the preview shows must be in the export too. Check one frame of each after a change to `picture.blood` or `type.blood`.
