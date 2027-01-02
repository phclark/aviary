# strings

Guitars, basses, mandolin, banjo, violin, viola and cello, worked out while they play. There are no recordings in it: each string is a wave that runs back and forth, and each body is a set of resonances, both with the numbers of real instruments. It keeps the [contract](../tone/README.md) of Starling's instruments and adds one function:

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
| `viola` | Viola, bowed | 48 to 93 |
| `cello` | Cello, bowed | 36 to 81 |
| `pizzicato` | Violin, plucked | 55 to 93 |
| `pluckedviola` | Viola, plucked | 48 to 88 |
| `pluckedcello` | Cello, plucked | 36 to 76 |

## How it plays

- Every note goes to a string and a fret, and a chord is laid so that a hand can reach it. A new note on a string ends the last one there.
- **Overlapping notes** chooses what happens when a note begins before the last one ends: a new string, a hammer-on or a slide. Under the bow that is a new stroke, the same stroke or a slide.
- A chord is strummed: the first string sounds at the time of the note, the others follow within **Strum**. Down and up go by turns, and start over with a down stroke after half a second.
- **Tremolo** picks held notes again, freely or on the grid of the song.
- The wheel brings in vibrato, or tremolo on mandolin and banjo. Under the bow it makes a note louder and brighter.
- Keys outside the instrument still sound: its strings are then longer or shorter than they could be.

## One note and its touch

`Player.on` takes a `tone.Touch` last. Each string has the touch of its own note.

| Part | Bowed | Plucked |
| --- | --- | --- |
| `attack` | A quick pull, a push of up to 5 dB and some grain, over after a tenth of a second. Below 0 the bow comes to speed slowly | A harder pick that digs in and lets go sooner, or the flesh of the finger |
| `vibrato` | How far the finger sways. It still waits as long as **Vibrato delay** says | The same |
| `mute` | A finger lies on the string and takes a part of every turn. At 100 it is the scratch of the hair | The palm: at 50 a low string rings for about 0.3 s, at 100 it only knocks |
| `join` | A new stroke, the same stroke, or a slide. A note that begins within 30 ms of the end of the last one can still be joined to it | A new pluck, a hammer-on, or a slide |
| `bend` | The finger slides | The finger pulls the string |
| `swell` | The bow goes faster and weighs more, so the tone follows. What is beyond a bow is left to the loudness | Only the strokes of a tremolo follow, so basses and plucked violins ignore it |

**Force** sets how much brighter and rougher hard playing gets. At 0 every sound is as it was in version 0.2.0, sample for sample, and `same_tests.blood` checks that against stored sums. The presets have more of it. Under the bow a loud note gets a sharper corner, more weight and grain. On other strings the pick gets sharper, the string starts more out of tune, and from a hard stroke on it rattles on the frets.

**Even notes** makes up for what the body does to single notes. Our violin body answers one key 16 dB less than the keys beside it, and others 5 to 9 dB more. A player knows those notes and gives them less of the bow or the finger. Here the instrument works that out from its own resonances when it is made. It compares each note with the ones around it and changes only how loud the note is, so each keeps its colour and the slow rise and fall over the range stays. It follows the pluck place, the sustain, the brightness of the bow and the body size. With it on, the player also hears when the string slips twice in a turn, which makes soft high notes thin, and leans into the bow until the note speaks.

It is on for viola and cello, bowed and plucked. For violin, bowed bass and plucked violin the control starts at 0, which keeps the sound of 0.2.0, and the presets turn it on. This is the most that any semitone of the usual range differs from the average of the two on each side, at velocity 0.25, 0.55 and 0.95, open strings included. It counts the plain level and the A-weighted one, whichever is worse:

| Instrument | Without | Notes over 3 dB | With | Notes over 3 dB |
| --- | --- | --- | --- | --- |
| Violin | 16.7 dB | 16 | 1.8 dB | 0 |
| Viola | 10.3 dB | 13 | 2.5 dB | 0 |
| Cello | 7.0 dB | 9 | 3.1 dB | 1 |
| Bowed bass | 5.0 dB | 8 | 2.5 dB | 0 |
| Plucked violin | 9.8 dB | 17 | 2.6 dB | 0 |
| Plucked viola | 8.4 dB | 22 | 3.4 dB | 1 |
| Plucked cello | 6.2 dB | 19 | 3.1 dB | 1 |

`even_tests.blood` guards this with a limit of 3.6 dB. Extreme settings can still go a little over it, mostly a bow far over the fingerboard, where much of a soft note is the hair.

## Where things are

| File | Holds |
| --- | --- |
| `player.blood` | Keys, chords, controls and the clock |
| `hand.blood` | Which string a note goes to |
| `feel.blood` | What a touch means for the hands |
| `pluck.blood`, `line.blood` | Plucked strings |
| `arco.blood`, `bow.blood` | The bow and the string under it |
| `pickup.blood`, `body.blood` | What is heard of the strings |
| `even.blood` | Even notes: what the player knows of the body, and the ear for a string that slips twice |
| `makes.blood` | The strings, sizes and bodies of the instruments, with their sources |
| `knobs.blood`, `presets.blood` | Controls and ready-made sounds |

## What is measured and what is estimated

The sources stand beside the numbers in `makes.blood`, `bow.blood` and `arco.blood`. Where there was nothing to find, we chose a number by what it does to the sound, and it may change.

| | Measured by others | Our estimate |
| --- | --- | --- |
| Force | Violin: J. Meyer's five violins. 50 is near most of them | Viola, cello, bowed bass, all guitars and everything plucked. It is the violin's figure moved down with the string, or a pick that seems right |
| Strings | Violin, viola and cello: stiffness and fading. Banjo and nylon strings. Tensions from makers | How the double bass strings fade, which goes on from the cello's lowest. How much a fingertip takes from a stopped string |
| Cello body | The resonances at 97, 173, 200, 209 and 281 Hz, and the bridge at 1200 to 1500 Hz | The resonances at 334, 389 and 452 Hz, and how strong each one is |
| Viola body | The air at 230 Hz and the body at 350 and 440 Hz, by one maker for his own violas | The other five below 700 Hz, how strong each one is, and the bridge hill, which is the violin's moved down |
| All bodies | The lowest resonances and the average level above them | How narrow most resonances are. Above the lowest ones their places are drawn by chance |
| The bow | Friction and the limits of its weight, for a violin | How much weight, hair noise and time to speak a viola, a cello and a bass have |
| Even notes | That violins have loud and weak notes, as in C. Hutchins, 1962 | How uneven our bodies are, and how much of it a player evens out |

## Measured

`sound_tests.blood` compares what comes out with published measurements: pitch, decay, stiffness, how soon a bow makes a steady note, and how much brighter a hard stroke is. `touch_tests.blood` measures each part of a touch, and `play_tests.blood` covers the contract.

J. Meyer measured five violins from pp to ff. The middle of the spectrum rose by a little more than a whole tone for most, and by more than a fourth for one. In semitones, from velocity 0.2 to 1 over two octaves and a half:

| Force | Violin | Viola | Cello | Bowed bass |
| --- | --- | --- | --- | --- |
| 0 | 2.5 | 2.5 | 2.9 | 1.3 |
| 50 | 5.4 | 5.5 | 6.9 | 4.6 |
| 100 | 8.2 | 8.1 | 10.7 | 7.9 |

Making a player of a violin, viola, cello or bowed bass takes about 1.5 ms, and 3 to 5 ms for the plucked ones with **Even notes**. That is work for when a song opens.

Time for 256 samples of a chord over all strings, on one core of a desktop computer with Windows. 256 samples last 5.3 ms.

| Instrument | Usual settings | Worst settings |
| --- | --- | --- |
| Acoustic guitar | 0.04 ms | 0.10 ms, with twelve strings |
| Electric guitar | 0.04 ms | 0.09 ms |
| Violin, viola and cello, all four strings at once | 0.10 ms | 0.11 ms |
| The others | 0.03 to 0.06 ms | 0.03 to 0.08 ms |

`tools/strings-proof` measures this again with `speed`, and writes sound files with `render` and `demo`.
