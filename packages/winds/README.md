# winds

Trumpet, trombone, French horn, tuba and four saxophones, worked out while they play. There are no recordings in it: lips or a reed let air into a tube, the wave runs to the bell and back, and what gets out is heard. The package keeps the [contract](../tone/README.md) of Starling's instruments and adds one function:

```blood
pub fn all() -> Vec<tone.About>
pub fn controls(id: str) -> Vec<tone.Control>
pub fn presets(id: str) -> Vec<tone.Preset>
pub fn suggests(id: str, preset: str) -> Vec<tone.Step>   // effects that suit a preset, or none
pub fn Player.new(id: str, seed: u64) -> Player           // and the rest of the contract
```

| Id | Instrument | Keys |
| --- | --- | --- |
| `trumpet` | Trumpet in B flat | 52 to 86 |
| `trombone` | Tenor trombone, with a real slide | 34 to 74 |
| `horn` | Double horn in F and B flat | 35 to 77 |
| `tuba` | Tuba | 24 to 65 |
| `soprano`, `alto`, `tenor`, `baritone` | Saxophones | 56 to 90, 49 to 85, 44 to 80, 36 to 73 |

Keys outside of these still sound, on an instrument that couldn't be built.

## How it plays

- **One player plays one note.** `overlap` says what happens when a note begins before the last one ends: a slur in the same breath, a new tongue, a slide, or another player, which is how chords are played. A key that is still down sounds again when the one above it goes up.
- **A section** has one to four `players` on each note. Each has a pitch, a time, a size and a vibrato of their own. The first one is on time and the others are up to 20 ms late, by `loose`. At most 8 people play at once. When a chord needs more, the oldest note ends.
- **Velocity is force.** It changes the tone much more than the loudness. `range` only says how much of the difference in loudness remains.
- **Steps and slides.** A trombone goes anywhere. On valves and keys a small bend is done by the lips, and a long fall runs down the half steps.
- The wheel adds vibrato. The bend moves all players.

Everything that [can be said about a note](../tone/README.md) is followed:

| Part of `tone.Touch` | Here |
| --- | --- |
| `attack` | From breath alone to a hard tongue |
| `vibrato` | In place of the track's, after the same delay |
| `mute` | A ghost note: covered, short of highs and softer |
| `join` | A slur, a new tongue, or a slide of `slide` milliseconds |
| `bend` | Scoop, fall, doit or a slow bend |
| `swell` | The force from moment to moment, so a loud start that drops and grows changes its tone too |

A fall sounds best as a `bend` of 7 to 12 half steps down together with a `swell` down to -14 dB. The track's own `ending` does the same after each key goes up.

## Where things are

| File | Holds |
| --- | --- |
| `player.blood` | Keys, the people who play them, and the way out |
| `person.blood` | One player: breath, tongue, lips, fingers |
| `tube.blood` | The air: lips or reed, mouthpiece, tube and bell, 96000 times a second |
| `halver.blood` | From 96000 to 48000 samples |
| `mute.blood` | Straight, cup, harmon, and the hand in a horn |
| `makes.blood` | The instruments in numbers, with their sources |
| `knobs.blood`, `presets.blood` | Controls and ready-made sounds |

## How it works

- **Brass.** Lips open and close at the pitch that the player wants, and the flow between them follows from the pressure on both sides. So a note is in tune from its first cycle. The length of the tube is set for each note, in such a way that the tone it is on, and most overtones, resonate.
- **Blare.** High pressure travels faster than low. In a loud note the front of each wave becomes a wall on its way to the bell, and that is the brassy edge. `blare` at 50 is the measured amount.
- **Saxophones.** The reed swings freely and closes against the mouthpiece. What it plays depends on the tube and on the force, so the player listens, and corrects the pitch in the first 50 ms. At the start throat and lips lead the reed a little, as saxophonists do for high notes.
- Flow and pressure are solved together in each sample, so no setting can make them run away.

## Measured

`sound_tests.blood` checks pitch and tone, and `play_tests.blood` checks the contract.

| What | Here | Real ones |
| --- | --- | --- |
| Pitch of held notes, soft to loud, over the whole range | Within 0.4 cents, besides the sway of a player of 2.5 cents | |
| Pitch from 40 to 100 ms after the start, which is all that a stab has | Brass within 3 cents, saxophones within 7. The lowest note of the baritone is 34 sharp when very soft | |
| Time to 80% after a tongue | Brass 15 to 60 ms, saxophones 10 to 70 ms. Very soft lowest notes of tenor and baritone 140 and 290 ms | |
| A loud trumpet from 3 to 6 kHz | Falls by 8 to 12 dB each octave, and by about 20 above that | About 10 (Fletcher and Tarnopolsky, 1999) |
| A soft one | 33 to 45 dB | About 30 |
| Overtones of a low loud trumpet note | Strongest near 1000 Hz, next to the fundamental | Rise to about 1000 Hz |
| A crescendo on a trombone's B flat 2 | Fundamental 10 dB, 10th overtone 30, 14th 49 | 8 dB, and 45 from the 9th on (University of New South Wales) |
| Strongest tone between the overtones of high notes | At force 0.6 -50 dB or less. At full force saxophones -60, and brass -39 as its roughness | |

One core of a desktop computer with Windows took this long for 256 samples, which last 5.3 ms:

| | Time |
| --- | --- |
| One player | 0.02 to 0.04 ms |
| A section of four | 0.08 to 0.12 ms |
| Worst: 8 players who bend, growl and flutter all the time | 0.25 to 0.36 ms |
| `Player.new` | 0.12 to 0.18 ms |

## Where it isn't the real thing

- A player does small things on purpose in every phrase. Here the same note is nearly the same each time, so give phrases different forces, attacks and bends.
- The fundamental of low brass notes is stronger than in measured spectra. Soft trumpets lose their highest overtones too quickly.
- The lowest notes of tenor and baritone start slowly and sharp when they are very soft.
- Saxophones have less above 3 kHz than real ones at medium force. Each has one cone for all notes, without the unevenness of keys, and without the change of register at the octave key.
- The air in a saxophone's mouthpiece is one small room, and a fixed filter stands for its ring above 2 kHz.
- Mutes are filters made from what is written about them. No measured curves were at hand, so their depth is an estimate.
- There is no room and no microphone. Dry horns sound close and hard, which is why each preset suggests a room.

`tools/winds-proof` measured the numbers above, and writes sound files with `demo FOLDER`.
