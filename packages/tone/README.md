# How instruments and effects fit into Starling

Each family of sounds is a package of its own that knows nothing about Starling, windows, files or devices. It can be tested by rendering to memory. `packages/tone` holds only what they all share.

## An instrument

```blood
pub fn all() -> Vec<tone.About>             // its members, also when there is only one
pub fn controls() -> Vec<tone.Control>      // in the order of the panel; an index into it names a control
pub fn presets() -> Vec<tone.Preset>
pub fn Player.new(seed: u64) -> Player      // sets all memory aside
pub fn Player.set(mut p: Player, i: u64, v: f64)
pub fn Player.on(mut p: Player, pitch: i64, velocity: f64, level: f64, at: u64, touch: tone.Touch = tone.Touch {})
pub fn Player.off(mut p: Player, pitch: i64, at: u64)
pub fn Player.bend(mut p: Player, semitones: f64)
pub fn Player.wheel(mut p: Player, v: f64)   // 0 to 1
pub fn Player.place(mut p: Player, at: tone.Place)   // before each run
pub fn Player.run(mut p: Player, mut out: [f32])   // adds left and right in turn, at most tone.BLOCK samples of each
pub fn Player.still(p: Player) -> bool       // nothing sounds any more
pub fn Player.hush(mut p: Player)            // silence at once, as if new
```

A family with several instruments takes the id of one in `controls`, `presets` and `Player.new`.

- `velocity` goes from 0 to 1 and may change the tone. `level` is the loudness of the clip, from 0 to 4, and must not.
- `at` is a sample inside the next `run`.
- `touch` is how this one note is played. See below.
- `off` lets go of the oldest key of that pitch that is still down. A second `on` of a pitch that is down is allowed.
- An instrument is never late: it has no latency.
- The synth also gives `wave(values: [f64], oscillator: u64, phase: f64) -> f64` and `response(values: [f64], hz: f64) -> f64` in dB, for its pictures.

### How one note is played

`tone.Touch` says what the hand, the bow or the breath does to one note. An instrument that leaves it out is fine. `About.hears` names the parts that it follows.

| Part | Values | Meaning |
|---|---|---|
| `attack` | -100 to 100, usually 0 | A soft start, or a hard accent |
| `vibrato` | none, or 0 to 100 | None keeps the track's setting |
| `mute` | 0 to 100 | 0 rings, about 50 is damped, 100 is a dead note |
| `join` | none, `New`, `Same`, `Slide` | What happens when another note still sounds. None keeps the track's Overlapping notes |
| `bend` | up to 8 points: samples, semitones from -24 to 24 | On top of the track's bend |
| `swell` | up to 8 points: samples, dB from -48 to 12 | How hard the note is played as it goes on, relative to its own force |

- A plain touch gives exactly the samples that the note had without one.
- Points count from the note's start, and a slur or slide starts a note too. Lines are straight between points, and the ends are held: a bend from the written pitch begins with a point at 0 semitones.
- `swell` changes how hard the note is played, so the tone follows and not only the loudness. Strings that only ring don't follow it, except in a tremolo.
- Notes that sound together each have their own touch.
- A `Touch` has a fixed size and needs no memory. Call `keep` on it once in `on`: then every number is in its range.

## An effect

```blood
pub fn all() -> Vec<tone.About>
pub fn chains() -> Vec<tone.Chain>
pub fn controls(effect: str) -> Vec<tone.Control>
pub fn presets(effect: str) -> Vec<tone.Preset>
pub fn Unit.new(effect: str) -> Unit
pub fn Unit.set(mut u: Unit, i: u64, v: f64)
pub fn Unit.place(mut u: Unit, at: tone.Place)   // before each run
pub fn Unit.run(mut u: Unit, mut pcm: [f32], key: [f32])   // in place
pub fn Unit.late(u: Unit) -> u64             // how many samples later its sound comes
pub fn Unit.taken(u: Unit) -> f64            // dB that it turns down right now, or 0
pub fn response(effect: str, values: [f64], hz: f64) -> Option<f64>   // in dB, for filters and equalizers
pub fn Unit.tail(u: Unit) -> u64             // how many samples it may still sound after silence
pub fn Unit.hush(mut u: Unit)
```

The blend of dry and wet belongs to Starling.

- `key` is the sound to react to: left and right in turn, as long as `pcm`, or empty.
- A control with a `step` only stops at whole steps: on a knob, in automation and for assistants.
- `late` is fixed for each effect, whatever its controls say. Starling delays the dry sound and the other tracks to match.

## The drummer

It comes in two halves. The kit is an ordinary instrument. The player is a function such as `beat(settings, bars, seed) -> Vec<Stroke>` that turns a region's settings into plain notes: always the same for the same settings and seed. The timeline, playback, export and **Convert to notes** all use those notes. To follow another track, the settings hold a list of beats with strengths, which Starling works out.

## Rules for both

- `new` runs on a thread of its own and takes less than about 50 ms. Large memory goes in `Vec`s, so that moving a `Player` or `Unit` is cheap: Starling moves them on the sound thread when the song is edited.
- Only `new` and the lists ask for memory. The functions for pictures don't either. `set`, `on`, `off`, `run` and the rest never do, never wait and never print. Test this by counting allocations.
- The same calls give the same samples on Windows and on a Mac, and with any size of block. All chance comes from the seed.
- A control may be turned while sounding. It glides over about 10 ms, without a click. While nothing sounds, `set` takes effect at once.
- `hush` also puts LFOs, chance and everything else back to the start, and keeps the values of the controls. Starling relies on that to begin in the middle of a song.
- A finished sound settles to exact silence, and numbers never become so small that processors slow down.
- A full chord or loop stays below full scale at the usual settings, and no setting can give NaN, infinity or a runaway level.
- Aliasing stays below -60 dB of the note for the top octave that people play, unless the sound is meant to be rough.
- Controls, presets and groups have plain names. Presets have names of our own, never those of products, makers, bands or artists.
- An eight-note chord or one effect takes less than 0.25 ms for 256 samples on one core. Measure the worst case and write it in the package's README.
- Ids stay as they are once released. A new control gets a usual value that leaves old sounds unchanged.
- Nothing is copied from other programs, samples or presets. Use published methods, and name the method in a comment.
