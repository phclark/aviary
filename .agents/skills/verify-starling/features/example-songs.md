# Open an example song

Starling comes with six songs. Three show the newer instruments, effects and the drummer, and three are those of version 0.1.0. Each opens as a fresh copy that a person can change without touching the original.

## Sub-features

- `example-start` opens a song from the empty workspace.
- `example-menu` opens a song while another one is open.
- `example-silent` opens a song without starting playback.

## How to get to it (user POV)

- Click one of the songs on the empty workspace.
- Choose **File → Example Songs…**, then a song.

## Driving it

- **From the start.** `$S --do "Shot $P/empty.png;Example 1" --shot $P/night.png`. The first picture shows the six songs, Porch Light first. The second shows eight tracks with clips and 132 BPM.
- **From the menu.** `$S --do "Example 1;Example Songs;Shot $P/choose.png;Close;Example 3" --shot $P/tide.png` ends with Low Tide at 84 BPM. The steps `Example 1` to `Example 3` are the old songs, and `Example 4` to `Example 6` are Porch Light, Paper Satellites and Last Train Home.
- **Silent.** The play button in both pictures shows a triangle, not a square.

## Gotchas

- With unsaved changes Starling asks about them first. Answer with the step `No`.
- The title has no `*`. A `*` right after opening means that the copy counts as changed, which is a bug.
