# Adjust and looks

Change a photo's light, color and detail, or start from a ready-made look.

## Sub-features

- `adjust-slider` changes one value and shows it at once.
- `type-number` turns the value beside a slider into a field.
- `look` applies Honey, Pine, Coast, Dusk or Silver at a chosen strength.
- `auto` sets the sliders from the photo.
- `undo` steps back. One drag is one step.
- `compare` shows the original while the button is held.

## How to get to it (user POV)

- Press I or choose **Photo → Adjust**. Drag a slider, or click its track and use the arrow keys, or click its number and type.
- Pick a picture in **Looks** at the bottom.
- Choose **Photo → Auto**, **Edit → Undo** or **View → Compare with Original**.

## Driving it with the command line

- **Slider and look.** `$K apps/kestrel/proof/scene.png --shot $P/before.png`, then the same with `--look Honey --set Contrast=18 --shot $P/after.png`. The second picture is warmer, Honey has a ring and Contrast reads +18.
- **Undo.** `--do "Look Silver;Undo" --shot $P/undone.png` looks like `before.png`, except that Redo is lit.
- **Typed number.** `--do "Number Contrast" --shot $P/number.png` shows the number selected in a field with a gold edge, in the place where the value was. By hand: type a number, then Tab. The next slider's number opens and Undo takes back the first. Letters typed there are no shortcuts.
- **Speed.** `--time` prints `each_us`. Around 14,000 on a desktop PC is normal. Twice your own earlier number is a fault.

## Gotchas

- The picture on screen is a smaller copy. Judge fine detail in an export.
- `--set` takes the values shown, except Exposure, where 220 means +1.00.
