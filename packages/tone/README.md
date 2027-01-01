# How instruments and effects fit into Starling

Each family of sounds is a package of its own that knows nothing about Starling, windows, files or devices. It can be tested by rendering to memory. `packages/tone` holds only what they all share.

## An instrument

```blood
pub fn controls() -> Vec<tone.Control>      // in the order of the panel; an index into it names a control
pub fn presets() -> Vec<tone.Preset>
pub fn Player.new(seed: u64) -> Player      // sets all memory aside
pub fn Player.set(mut p: Player, i: u64, v: f64)
pub fn Player.on(mut p: Player, pitch: i64, velocity: f64, at: u64)   // velocity 0 to 1, `at` is the sample in the next block
pub fn Player.off(mut p: Player, pitch: i64, at: u64)
pub fn Player.bend(mut p: Player, semitones: f64)
pub fn Player.wheel(mut p: Player, v: f64)   // 0 to 1
pub fn Player.run(mut p: Player, mut out: [f32])   // adds left and right in turn, at most tone.BLOCK samples of each
pub fn Player.still(p: Player) -> bool       // nothing sounds any more
pub fn Player.hush(mut p: Player)            // silence at once, as if new
```

A family with several instruments takes which one in `controls`, `presets` and `Player.new`.

## An effect

```blood
pub fn controls(effect: str) -> Vec<tone.Control>
pub fn presets(effect: str) -> Vec<tone.Preset>
pub fn Unit.new(effect: str) -> Unit
pub fn Unit.set(mut u: Unit, i: u64, v: f64)
pub fn Unit.run(mut u: Unit, mut pcm: [f32], key: [f32])   // in place; `key` is the sound to react to, or empty
pub fn Unit.tail(u: Unit) -> u64             // how many samples it may still sound after silence
pub fn Unit.hush(mut u: Unit)
```

The blend of dry and wet belongs to Starling.

## Rules for both

- Only `new` and the lists ask for memory. `set`, `on`, `off`, `run` and the rest never do, never wait and never print. Test this by counting allocations.
- The same calls give the same samples on Windows and on a Mac, and with any size of block. All chance comes from the seed.
- A control may be turned while sounding. It glides over about 10 ms, without a click.
- A finished sound settles to exact silence, and numbers never become so small that processors slow down.
- A full chord or loop stays below full scale at the usual settings, and no setting can give NaN, infinity or a runaway level.
- Aliasing stays below -60 dB of the note for the top octave that people play, unless the sound is meant to be rough.
- Controls, presets and groups have plain names. Presets have names of our own, never those of products, makers, bands or artists.
- Ids stay as they are once released. A new control gets a usual value that leaves old sounds unchanged.
- Nothing is copied from other programs, samples or presets. Use published methods, and name the method in a comment.
