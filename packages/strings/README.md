# strings

Guitars, basses, mandolin, banjo and violin, worked out while they play. There are no recordings in it: each string is a wave that runs back and forth, and each body is a set of resonances, both with the numbers of real instruments. It keeps the [contract](../tone/README.md) of Starling's instruments and adds one function:

```blood
pub fn all() -> Vec<tone.About>
pub fn controls(id: str) -> Vec<tone.Control>
pub fn presets(id: str) -> Vec<tone.Preset>
pub fn suggests(id: str, preset: str) -> Vec<tone.Step>   // effects that suit a preset, or none
pub fn Player.new(id: str, seed: u64) -> Player           // and the rest of the contract
```

The steps of `suggests` name effects and controls of the effects package. This package doesn't need it, so leave out a step that you don't know.

| Id | Instrument | Keys |
| --- | --- | --- |
| `acoustic` | Acoustic guitar: steel, nylon or twelve strings | 40 to 83 |
| `electric` | Electric guitar, clean, with its pickups | 40 to 86 |
| `bass` | Electric bass: finger, pick or slap | 28 to 64 |
| `upright` | Upright bass, plucked | 28 to 67 |
| `arcobass` | Upright bass, bowed | 28 to 67 |
| `mandolin` | Mandolin with four pairs of strings, and tremolo | 55 to 93 |
| `banjo` | Five-string banjo in open G | 50 to 86 |
| `violin` | Violin, bowed | 55 to 100 |
| `pizzicato` | Violin, plucked | 55 to 93 |

## How it plays

- Every note goes to a string and a fret, and a chord is laid so that a hand can reach it. A new note on a string ends the last one there.
- **Overlapping notes** chooses what happens when a note begins before the last one ends: a new string, a hammer-on or a slide. Under the bow that is a new stroke, the same stroke or a slide.
- A chord is strummed: the first string sounds at the time of the note, the others follow within **Strum**. Down and up go by turns, and start over with a down stroke after half a second.
- **Tremolo** picks held notes again, freely or on the grid of the song.
- The wheel brings in vibrato, or tremolo on mandolin and banjo. Under the bow it makes a note louder and brighter.
- Keys outside the instrument still sound: its strings are then longer or shorter than they could be.

## Where things are

| File | Holds |
| --- | --- |
| `player.blood` | Keys, chords, controls and the clock |
| `hand.blood` | Which string a note goes to |
| `pluck.blood`, `line.blood` | Plucked strings |
| `arco.blood`, `bow.blood` | The bow and the string under it |
| `pickup.blood`, `body.blood` | What is heard of the strings |
| `makes.blood` | The strings, sizes and bodies of the instruments, with their sources |
| `knobs.blood`, `presets.blood` | Controls and ready-made sounds |

## Measured

`sound_tests.blood` compares what comes out with published measurements: pitch, decay, stiffness, and how soon a bow makes a steady note. `play_tests.blood` covers the contract.

Time for 256 samples of a chord over all strings, on one core of a desktop computer with Windows. 256 samples last 5.3 ms.

| Instrument | Usual settings | Worst settings |
| --- | --- | --- |
| Acoustic guitar | 0.04 ms | 0.10 ms, with twelve strings |
| Electric guitar | 0.04 ms | 0.09 ms |
| Violin, all four strings at once | 0.09 ms | 0.10 ms |
| The others | 0.03 to 0.06 ms | 0.03 to 0.08 ms |

`tools/strings-proof` measures this again with `speed`, and writes sound files with `render` and `demo`.
