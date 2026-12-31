# Photo board

See every open photo and edit or export the selected ones together.

## Sub-features

- `board-select` with a click, a Shift click, the arrow keys and Space, or Select all.
- `board-edit` gives an adjustment or look to every selected photo as one undo step.
- `board-match` copies the open photo's edits to the selection.
- `board-open` opens one photo with a double click.

## How to get to it (user POV)

- Press G, choose **View → All Photos**, or open several photos at once.

## Driving it with the command line

Preconditions: two or more photos. Copy the scene under other names into `$P` for more.

- **Select and edit.** `$K one.png two.png three.png --do "Select None;Tile 0;Tile 2;Look Silver" --shot $P/board.png`. The first and third are gray and ringed, and the button reads **Export 2**.
- **Many photos.** Give 30 and check that the scroll bar shows and that no tile stays on `Loading…`.
- **By mouse.** `./nest test kestrel` covers clicks, Shift, double clicks and the wheel.

## Gotchas

- A photo that can't be read keeps its tile and says so. It must not stop the others.
