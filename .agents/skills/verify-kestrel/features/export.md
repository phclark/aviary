# Export

Save finished photos in another format, with a preview of the real result.

## Sub-features

- `export-one` asks for a name. `export-many` asks for a folder and never overwrites.
- `export-preview` shows the written file's look and size.
- `export-size` limits the longest side or the file's kilobytes.
- `export-kinds` offers only what this computer can write.

## How to get to it (user POV)

- Press Control-S, or Command-S on a Mac, choose **File → Export**, or use the button at the top right.

## Driving it with the command line

- **The window.** `$K apps/kestrel/proof/scene.png --do "Export…;Kind PNG" --shot $P/export.png` shows the preview, the size in KB and no quality slider.
- **The files.** Run `--export $P/result.EXT` for `jpg`, `png`, `webp`, `heic`, `tif`, `bmp`, `gif`, `pdf`, `tga`, `ico` and `qoi`. Open each with another program. The lossless ones match the PNG exactly.

## Gotchas

- HEIC depends on the system's codec. Where it is missing the format is not offered, and `--export` writes nothing.
- The name and folder dialogs belong to the system, and the command line can't answer them. Ask a person to check them after a change to `packages/desk`.
