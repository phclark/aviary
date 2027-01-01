# Picture

Crop and adjust the picture of the selected clip, video or photo.

## Sub-features

- `picture-crop` shows the whole picture with a frame to drag, ratios, a ruler to straighten, turns and flips. Nothing is kept until **Apply**, and then it is one undo step.
- `picture-adjust` has Kestrel's fifteen sliders in Light, Color and Detail. A reset puts back one group, a double click one slider.
- `picture-styles` has Kestrel's styles as small pictures of this clip, with a strength.
- `picture-auto` chooses the sliders from the picture.
- `picture-copy` copies the adjustments and the style to another clip, or to all. Crop and place stay as they were.
- `picture-compare` shows the clip without adjustments and styles, and keeps its crop and place.

## How to get to it (user POV)

- The tabs **Picture**, **Adjust** and **Styles** in the sidebar, or the **Picture** menu. Compare is in the **View** menu. Copy, paste and reset are in the **Edit** menu.

## Driving it with the command line

- **Crop.** `--do "Try Sample;Seek 7;Crop;Straighten=3;Ratio Square" --shot $P/crop.png` shows the frame, its handles and the tray. Add `;Apply`: the picture is square, and `State` has `tilt`, `x`, `y`, `w` and `h`.
- **Adjust.** `--do "Try Sample;Seek 7;Adjust;Adjust Exposure=80;Adjust Clarity=40;Fold Detail" --shot $P/adjust.png`. The hills are brighter.
- **Styles.** `--do "Try Sample;Seek 7;Styles;Style Honey;Style Strength=50" --shot $P/styles.png`.
- **Copy.** `--do "Try Sample;Seek 7;Style Pine;Copy Adjustments;Seek 1;Paste Adjustments;State"`. Both clips have Pine.
- **Speed.** Add `--time` to print how long each paused picture took. Under 16 ms, a slider follows the hand. Then `Mute Preview;Play;Wait 4000;Report`.
- **Tabs.** Each of them at 1376x862 and at 780x500.

## Gotchas

- While the crop view is open, other edits wait. A `--shot` there shows the whole picture, not the movie.
- The looks of version 2.0.0 (Warm, Cool, Soft and Mono) stay in old projects. They have no step and no button. Choosing a new look replaces them.
- After a change to `picture.blood` or `packages/darkroom`, compare a photo of 1920 by 1080 with Kestrel's export of the same values. Kestrel's own `--look` option uses a strength of 75, so use `--do "Look Honey"` there.
