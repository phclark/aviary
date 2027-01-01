# Numbers from the Python version

The tests compare the Blood engine with these files. The Python version made them, so they can't be made again once it is gone. Don't replace one to get a test to pass.

| File | Holds |
| --- | --- |
| `everything.starling` | A short project with every kind of track, every effect, curves, a split, a detector and a finish |
| `everything.mid` | Its MIDI export |
| `everything.main`, `everything.phones` | The main mix and the headphones of its first 470 blocks |
| `example1.main` to `example3.main` | 190 blocks of each example song, from the block that holds beat 32 |

The `.main` and `.phones` files hold every 97th sample, left then right, as 32-bit floats. Python rendered them in blocks of 256 samples, because that is how often the Blood engine reads a curve that isn't read for each sample.
