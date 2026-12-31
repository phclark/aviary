# Crop and resize

Cut, turn, flip and scale a photo.

## Sub-features

- `crop-frame` moves and resizes with the mouse and keeps the chosen shape.
- `turn` and `flip` work with or without the crop frame.
- `resize` keeps proportions while the sides are linked.
- `crop-cancel` leaves the photo as it was.

## How to get to it (user POV)

- Press C or use the first tool on the left. Drag a corner, the middle, or a new frame. Enter applies and Escape cancels.
- Press R to turn. The other turns and flips are in **Photo**.
- Choose **Photo → Resize** and type a width, a height or a percentage.

## Driving it with the command line

- **Crop.** `$K apps/kestrel/proof/scene.png --do "Crop;Ratio Square" --shot $P/frame.png` shows a square frame with a dark surround. Add `;Apply` and the photo is square.
- **Real result.** Add `--export $P/square.png`. The file is square and as tall as the scene.
- **Turn.** `--do "Rotate Right" --export $P/turned.png` swaps width and height.
- **By mouse.** `./nest test kestrel` drags a corner and the middle, applies with Enter and undoes.

## Gotchas

- The tray sits over the bottom of the window. At 780x500 check that it doesn't cover the frame's corners.
