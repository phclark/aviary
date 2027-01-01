# Export

Write the finished movie.

## Sub-features

- `export-size` 1080p or 720p, `export-quality` in four steps, with an estimate of the file's size.
- `export-stop` stops and leaves no file behind.
- `export-safe` never writes over a file the movie uses, and replaces an older movie only once the new one is complete.

## How to get to it (user POV)

- **Export video** at the top right, or **File → Export Video…**

## Driving it with the command line

- **Window.** `--do "Try Sample;Export Video…" --shot $P/export.png`.
- **File.** `--short 720 --do "Try Sample;Style Honey;Seek 1;Add Text;Words Hello" --export $P/movie.mp4`. It prints `exported` with the path and ends with code 0.
- **Look at the file.** Another program must read 1280 by 720, 30 frames per second, H.264, AAC at 48 kHz, and 24 seconds: 720 frames. Compare a frame with `Seek` to the same second and `--shot`.
- **Through the dialog, Windows.** `drive.ps1`, click Export video, then **Export…**, then `dialog C:\full\movie.mp4`. A question says that the movie is saved.

## Gotchas

- While it works, the file is called `.<name>-unfinished.mp4`. One that stays behind means the export was cut off.
- `--export` skips the question about replacing a file. The dialog asks it.
- Windows' own sound encoder makes the first hundredth of a second silent.
- The estimate comes from the chosen quality. A calm film ends up smaller.
