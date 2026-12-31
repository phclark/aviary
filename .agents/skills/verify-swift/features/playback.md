# Playback

Watch the movie as it will be.

## Sub-features

- `play` runs picture and sound together. The tools hide while it plays.
- `play-step` moves one frame, or to the clip before or after.
- `play-mute` silences the preview only.
- `play-compare` shows the untouched picture while the button is held.
- `play-hide` and `play-full` leave only the picture.

## How to get to it (user POV)

- Space, the arrow keys, M, H and F11, the buttons under the picture, or the **View** menu.

## Driving it with the command line

- **Timing.** `--do "Try Sample;Play;Wait 4000;Report" --shot $P/play.png`. About 120 pictures in 4 seconds. The average is within a few milliseconds and the worst under one frame, 33 ms.
- **Compare.** `--do "Try Sample;Look Mono;Compare with Original" --shot $P/compare.png` shows color.
- **Other views.** `Hide Controls` and `Full Screen` in the same way.

## Gotchas

- `Report` measures against the sound that is heard. With no speaker it measures against a timer, so it proves nothing about sound.
- Only a person can say whether it sounds right.
