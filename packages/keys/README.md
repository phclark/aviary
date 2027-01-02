# keys

A grand and an upright piano, worked out while they play. There are no recordings in it: a hammer of felt hits strings of steel and copper, and they move a soundboard. It keeps the [contract](../tone/README.md) of Starling's instruments and adds one function:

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
| `grand` | Concert grand | 21 to 108 |
| `uprightpiano` | Upright of about 1.2 m | 21 to 108 |

Keys beyond the ends of the keyboard are silent.

## The pedals

Two ordinary controls are the pedals, and both act within 3 ms instead of gliding like the others:

- `pedal`, the sustain pedal, is MIDI controller 64. The dampers begin to lift at 30 and are off the strings at 70. Between that they only touch them, which is the half pedal.
- `soft` is controller 67. The hammers of the grand move aside, hit two strings of three, and with softer felt. Those of the upright start from nearer and are slower. It counts for notes that begin after it moves.

**The order of the calls matters.** `set` counts from the start of the next block, and `off` from a sample inside it.

1. Call `set` for a pedal before `run` for the block that it begins in.
2. End a block where a pedal moves. Otherwise a key that goes up in the same block before the pedal goes down is not damped, because for the player the pedal was there first.
3. Pass every `off` on at once. The dampers know what to do: a key that goes up with the pedal down rings on, and one that went up before keeps only what still rings.

A host that holds back `off` while its pedal is down, and leaves `pedal` at 0, also gets the right notes. What it misses are the strings that ring along, the half pedal, and a quick change that damps the lowest strings only partly.

## How it plays

- Every key has its own strings, so no note takes the sound of another. A key that is hit again adds to what it has.
- A hard blow is shorter and so much brighter: the felt gets harder the more it is pressed.
- Two or three strings share each note. They fade quickly while they swing together, and slowly once they swing against each other. **Detuning** moves the one against the other.
- Open strings ring along with what the others do to the bridge: those of held keys, all with the pedal down, and always the 19 or 20 highest keys, which have no dampers. **Ringing along** is real at 50.
- Octaves are a little wide, as a tuner makes them. **Stretched tuning** at 0 is for songs where the piano has to meet an exactly tuned instrument in the bass or far up.
- Detuning, ring time, dampers and tuning change one key after the other, all within 60 ms. A key that is played before its turn has the new strings at once.

Of a `tone.Touch` it follows two parts and says so in `hears`:

| Part | What it does |
| --- | --- |
| `attack` | The key is hit faster or slower than it is loud, with harder or softer felt |
| `mute` | A hand lies on the strings inside: dull and short |

The rest can't be done on a piano. Once the hammer has left, nothing changes a note but the damper: no vibrato, no bend, no swell, no slur. `bend` and `wheel` do nothing either.

## Level from key to key

A soundboard answers some notes much more than others. A piano maker spends weeks on the felt of each hammer to make up for it, and `Player.new` does the same: it works out from the blow, the strings and the board how loud each key is at five speeds of the hammer, without and with the soft pedal, and sets every key to the average of those around it. This is how far keys are from the average of the four around them on each side, and the worst of them, at two forces:

| | Velocity 0.45 | Velocity 0.8 |
| --- | --- | --- |
| Grand | 0.8 dB, worst 2.0 dB | 0.6 dB, worst 2.7 dB |
| Upright | 0.9 dB, worst 4.3 dB | 0.6 dB, worst 2.8 dB |

This leaves out C8, which has no neighbours above it and is up to 7 dB softer than B7. Over the whole keyboard the level stays within about 4 dB up to C6. Then it falls, by 7 dB at C7 and about 15 dB at B7, as it does on real pianos: those notes are gone before they get loud, and as loud as the others they would be all crack. `sound_tests.blood` guards this.

## Where things are

| File | Holds |
| --- | --- |
| `player.blood` | Keys, controls and the clock |
| `piano.blood` | The keys with their dampers, ringing along, the noises, and the level of each key |
| `hammer.blood` | The blow |
| `strings.blood` | The partials of all strings, and how the strings of a key share them |
| `board.blood` | The soundboard |
| `makes.blood` | The strings, hammers and boards of the instruments, with their sources, and the stretched tuning |
| `knobs.blood`, `presets.blood` | Controls and ready-made sounds |

## What is measured and what is estimated

The sources stand beside the numbers.

| | Measured by others | Our estimate |
| --- | --- | --- |
| Grand: strings and hammers | Length, steel, copper, hammer and felt of five keys from D♯1 to C♯5 and G6, by Chabassier, Chaigne and Joly, 2013 | The lowest and the highest key. At G6 our felt is 3.5 times as hard and the hammer 0.5 g lighter than in their table: with their numbers soft notes up there lost their fundamental |
| Upright | | All of it. We found no published table |
| Velocity | The hammer's speed for each velocity, by Goebl and Bresin, 2003, and the fastest that pianists reach, by Askenfelt and Jansson, KTH 1990 | |
| Felt | It gets harder with force, from the same table | How much it lags behind |
| Two strings and more | How they share a note, by Weinreich, KTH 1990 | How far apart they are tuned, how unevenly the hammer hits them, and how hard the bridge is to move at each key. That is set by how long notes last |
| Soundboard | How many resonances there are and how much they lose, by Boutillon and Ege, 2013, on an upright | Where each one lies is chance. How loud they are in each range |
| Sound along the string | Where it lies and that it is about 20 dB below its neighbours in a loud E1, by Conklin, KTH 1990 | The same strength for all keys |
| Stretched tuning | Octaves whose partials meet, by the law of Fletcher, 1964. The result looks like Railsback's curve as Jaatinen and others show it, 2019 | Which partials meet in the bass |
| Dampers, noises, half pedal, soft felt | | All of it |

We opened all of these. "KTH 1990" is [Five lectures on the acoustics of the piano](https://www.speech.kth.se/music/5_lectures/). Boutillon and Ege is [arXiv 1305.3057](https://arxiv.org/abs/1305.3057). We could not get Railsback's own paper, so we name the one that shows his curve.

## Measured

| | Real pianos | Grand | Upright |
| --- | --- | --- | --- |
| First partial of D♯4, at first | 8 dB a second, with one of its three strings sounding (Weinreich) | 6.4 | 7.5 |
| The same later | less than 2 dB a second | 1.8 | 0.9 |
| Time until C3 is 20 dB softer | 3.8 s, a small upright (Wogram, KTH 1990) | 2.8 s | 3.9 s |
| D3 | 3.4 s | 6.7 s | 3.2 s |
| C4 | 1.7 s | 3.6 s | 5.0 s |
| D4 | 3.3 s | 3.9 s | 4.1 s |
| F♯4 | 3.5 s | 2.0 s | 3.5 s |
| G4 | 0.7 s | 1.9 s | 1.8 s |
| A4 | 2.3 s | 4.2 s | 1.4 s |
| First partial of all keys from G♯2 to E5, at first and later | | 6.1 and 2.3 dB a second | 7.8 and 2.4 |
| Hammer on the strings, lowest key to highest | 4 ms to less than 1 ms (Askenfelt and Jansson) | 4.4 to 0.5 ms | |

Real pianos differ this much from key to key too. Between the fast and the slow part a note may dip and come back, by 2 to 3 dB on average and by 9 dB at most, because the strings then swing against each other.

Time for 256 samples on one core of a desktop computer with Windows. 256 samples last 5.3 ms.

| | Half of the blocks | 99 of 100 |
| --- | --- | --- |
| A chord of ten keys | 0.07 ms | 0.09 ms |
| 64 keys that ring with the pedal down, and the other 24 ringing along | 0.22 to 0.28 ms | 0.3 to 0.35 ms |
| The block in which ten hammers hit at once | 0.28 ms | |

Partials that are too soft to hear stop by themselves, so no voice has to be let go. Making a grand takes about 25 ms and an upright 13 ms, most of it for the level of each key. That is work for when a song opens.

`tools/keys-proof` measures this again with `speed`, and writes sound files with `render` and `demo`.

## Limits

- All pianos have small irregularities that make them a little alive: ours has those of its board and its strings, but each hammer is as good as the next.
- A hammer that hits a string which still swings does not feel that it moves.
- Strings swing in one direction only, except the single ones in the bass.
- There is no sostenuto pedal, and a key can't be pressed down silently.
