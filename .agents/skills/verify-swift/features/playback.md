# Playback

Watch the movie as it will be.

## Sub-features

- `play` runs picture and sound together. The sidebar stays, so that the picture doesn't jump.
- `play-step` moves one frame, or to the clip before or after.
- `play-mute` silences the preview only.
- `play-compare` shows the clip without adjustments until you choose it again.
- `play-detail` leaves out denoise, clarity and sharpness when the computer is too slow for them, and says so in the window.
- `play-hide` and `play-full` leave only the picture. Only H, its menu row and the full screen hide anything. A click on the picture brings hidden controls back.

## How to get to it (user POV)

- Space, the arrow keys, M, H and F11, the buttons under the picture, or the **View** menu.

## Driving it with the command line

- **Timing.** `--do "Try Sample;Play;Wait 4000;Report" --shot $P/play.png`. About 120 pictures in 4 seconds. The average is within a few milliseconds and the worst under one frame, 33 ms.
- **Compare.** `--do "Try Sample;Style Silver;Compare with Original" --shot $P/compare.png` shows color.
- **Other views.** `Hide Controls` and `Full Screen` in the same way.

## Gotchas

- A new clip or edit can make the first picture late. Run it again before you call that a fault.
- `Report` measures against the sound that is heard. With no speaker it measures against a timer, so it proves nothing about sound.
- Only a person can say whether it sounds right.
