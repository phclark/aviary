# Songs and numbers from version 0.1.0

The tests compare Starling with these files. Version 0.1.0 made them, which was written in Python, so they can't be made again here. Its source is under the tag `starling-v0.1.0`. Don't replace a file to get a test to pass.

| File | Holds |
| --- | --- |
| `everything.starling` | A short project with every kind of track, every effect, curves, a split, a detector and a finish |
| `plugins.starling` | A project with four VST3 plug-ins and the states that 0.1.0 got from them. They are examples from Steinberg's VST3 SDK, and none of them is included |
| `everything.mid` | Its MIDI export |
| `everything.main`, `everything.phones` | The main mix and the headphones of its first 470 blocks |
| `example1.main` to `example3.main` | 190 blocks of each example song, from the block that holds beat 32 |

The `.main` and `.phones` files hold every 97th sample, left then right, as 32-bit floats. They were rendered in blocks of 256 samples, because that is how often the Blood engine reads a curve that isn't read for each sample.
