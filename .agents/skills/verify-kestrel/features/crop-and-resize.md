# Crop, rotate and resize

Cut, turn, straighten, flip and scale a photo.

## Sub-features

- `crop-frame` moves and resizes with the mouse and keeps the chosen shape.
- `turn` and `flip` are in the Rotate tray and the **Photo** menu.
- `straighten` turns by up to 45 degrees either way and trims the empty corners. Back at 0, the whole crop is back.
- `straighten-line` does it from a line drawn along something level or upright.
- `tilted-crop`: the crop frame on a straightened photo stops at the photo's edge.
- `resize` keeps proportions while the sides are linked.
- `crop-cancel` leaves the photo as it was.

## How to get to it (user POV)

- Press C or use the first tool on the left. Drag a corner, the middle, or a new frame. Enter applies and Escape cancels.
- Use the second tool on the left. Move the slider, or draw a line on the photo. Everything acts at once, and **Done**, Enter or Escape closes the tray.
- Press R to turn. The other turns and flips are in **Photo**.
- Choose **Photo → Resize** and type a width, a height or a percentage.

## Driving it with the command line

- **Crop.** `$K apps/kestrel/proof/scene.png --do "Crop;Ratio Square" --shot $P/frame.png` shows a square frame with a dark surround. Add `;Apply` and the photo is square.
- **Real result.** Add `--export $P/square.png`. The file is square and as tall as the scene.
- **Turn.** `--do "Rotate Right" --export $P/turned.png` swaps width and height.
- **Straighten.** `--do "Rotate;Straighten 4" --shot $P/level.png --export $P/level.jpg` shows lines over the photo, and the file is a little smaller and has no empty corner. `--do "Rotate;Straighten -20;Crop"` shows the leaning photo with the frame inside it.
- **By mouse.** `./nest test kestrel` drags a corner and the middle, applies with Enter and undoes, and draws lines to straighten.

## Gotchas

- The tray sits over the bottom of the window. At 780x500 check that it doesn't cover the frame's corners.
