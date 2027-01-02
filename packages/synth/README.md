# The synthesizer

An instrument that keeps the [contract](../tone/README.md): three oscillators with a sub and noise, two filters, three envelopes, three LFOs, steps, a modulation matrix with 16 rows, four macros and an arpeggiator, with 187 sounds in 14 groups. It knows nothing about Starling, files or devices. Chorus, delay and reverb belong to other packages.

## What it gives

Everything in the contract, and for the panel:

| Call | Gives |
| --- | --- |
| `GROUPS`, `presets()` | The groups of sounds in order, and the sounds |
| `macros(preset)` | What the four macros of a sound do. Show these instead of "Macro 1" |
| `chain(preset)` | Effects that suit a sound, with their blend, as plain data |
| `wave(values, oscillator, phase)` | The wave of an oscillator, from -1 to 1. Oscillator 3 is the sub |
| `response(values, hz)`, `filter_response(values, which, hz)` | Both filters together, or one, in dB |
| `envelope(values, which, ms, held)` | An envelope `ms` after the key went down, when it is held for `held` ms |
| `lfo(values, which, x)`, `steps(values, x)` | An LFO after `x` rounds, and the steps at step `x` |
| `aims()`, `reach(values, aims, control)` | How far the matrix can move a control down and up, in parts of its travel |
| `Player.moved(aim)` | How far the matrix moves a target right now, in the newest note |

`values` holds one number for each control, in the order of `controls()`. None of the functions for pictures asks for memory; get `aims()` once and keep it.

- `place` brings the tempo and the place in the song. The arpeggiator, the steps and the LFOs that follow the song use it. While the song stands still, they run on at its tempo.
- `hush` also lets go of the wheel and the bend, as in a new `Player`.
- Octaves, semitones, `voices`, unison, `steps_count` and `arp_octaves` only know whole numbers. A knob should only stop at those.
- A change of wave, filter type or another choice while notes sound ducks the sound for 10 ms, so that it doesn't click.
- Each `Player` has its own tables. Two threads may make one each at the same time, and a third may play them.

## How one note is played

`on` follows these parts of `tone.Touch`:

| Part | Here |
| --- | --- |
| `attack` | Up to 100: a faster rise, and for about 50 ms louder (4 dB) and brighter. Down to -100: the rise takes at least 120 ms |
| `vibrato` | 100 is half a key up and down, 5.4 times a second. It begins after 0.12 s and is whole after 0.45 s. It takes the place of an LFO that moves the pitch by a key or less, so 0 is a still note |
| `join` | `Same` and `Slide` take over a voice that sounds, or whose key went up within the last 30 ms, without a new start. In a chord each note takes the nearest voice. `Slide` uses the glide of the track, or 80 ms when it has none. `New` starts anew, also in a smooth line |
| `bend` | On top of the bend of the track. The filters follow as they follow the keys |
| `swell` | Loudness, and with it the filters and whatever listens to velocity |

- `mute` does nothing, and `About.hears` says so.
- The arpeggiator gives the touch of a key to each note that it makes from it.
- Without a touch, each sound gives exactly the samples of Starling 0.2.0. `same_tests.blood` compares them, and `synth-proof mark` prints the sums.

## The controls

There are 242. `front` marks those that a small panel should show.

| Group | Controls |
| --- | --- |
| Macros | Four |
| Voices | Count, way of playing, glide and when it glides, drift, tune, octave |
| Oscillator A, B and C | Wave, level, shape, octave, semitones, fine, pan, unison with detune, blend and width, warp (Sync or Bend) and how much, FM and from where, ring, start, loose start, route, keys |
| Sub and noise | Wave, octave, level and route of the sub; kind, level, color, width and route of the noise |
| Filter 1 and 2 | Type, cutoff, resonance, drive, follow keys, envelope, velocity, color, spread, mix; the order and the balance of the two |
| Amp, Filter and Free envelope | Delay, attack, hold, decay, sustain, release, and the curves of rise and fall |
| LFO 1 to 3 | Shape, rate, time of the song, start, fade in, each note or all, depth |
| Steps | Length, count, smoothness, mode and 16 heights |
| Arpeggiator | On, direction, length, octaves, gate, swing |
| Matrix | 16 rows with source, target, amount and a second source that scales it |
| Output | Velocity, pan, width, push, level |

The filters are low, high, band and notch with one or two stages (named after their slope in dB for each octave), a ladder that saturates and whistles by itself from about 92% resonance, two combs and a vowel.

In the matrix, 100% moves a pitch by 24 semitones, finer near the middle, and a cutoff by 96. Times and rates change by up to 64 times. An LFO that follows the song moves in doublings, so that it stays on the grid. The rate of an LFO that all notes share only listens to the wheel, the bend, the macros and "Always", because the other sources belong to single notes.

## The sounds

They are written in the words of `script.blood` in the three `library_*.blood` files. After changing one, measure its level again:

```sh
blood build tools/synth-proof -o .work/synth-proof.exe --release
.work/synth-proof.exe trims packages/synth/trims.blood
.work/synth-proof.exe macros        # marks a macro that is hard to hear
.work/synth-proof.exe probe         # aliasing and tuning
.work/synth-proof.exe speed
.work/synth-proof.exe listen <folder outside the repository>
```

A level is set for a phrase typical of the group, by the loudness of ITU-R BS.1770: -18 LUFS for basses, -21 for pads, strings, atmospheres and hits, -20 for the rest. All reach it, and every phrase stays 1 dB below full scale.

## How it works

- Voices run at 96 kHz and come down through a pair of allpass chains without delay. Envelopes, LFOs and the matrix are worked out every 16 samples, counted from the start and not from the block, and glide between. That is why any size of block gives the same samples.
- Waves are tables that `new` makes from lists of overtones, in a tier for each octave. Sync is mended where the wave jumps and where it bends. FM is held back at high notes as far as its sidebands would fold.
- Filters solve their feedback within each sample (Zavalishin, 2012), so a fast cutoff can't make them unstable. Drive takes the mean of its curve between samples (Parker, Zavalishin and Le Bivic, 2016), which folds over far less.
- There are 32 places for 16 notes: a note that is taken away fades for 4 ms in its old place.

## What was measured

On Windows on one computer, with other work running. A Mac has not been tried.

| What | Result |
| --- | --- |
| `new` | 10 to 17 ms |
| 256 samples with 8 keys down, all sounds | 0.11 to 0.13 ms on average, 2 to 2.5% of a core |
| The slowest sounds | Warp Gate, Swarm and Far Choir: 0.26 to 0.38 ms, up to 7% |
| One saw, 8 keys | 0.08 ms; with a vowel filter 0.22 |
| The hardest setting found: 16 keys, 3 oscillators with 16 copies each, two driven vowel filters | 1.8 ms, 33%. With one plain filter 15 to 22% |
| Strongest tone that isn't an overtone, below 20 kHz, keys 33 to 108, against the strongest overtone | Saw -72 dB, pulse -66, sync -67, tables -73, feedback -68; FM of a saw by a saw -57 at key 84, other FM -78 |
| The same with a heavily driven ladder | -54 dB at key 108 |
| Pitch | Within 0.1 cents; a whistling ladder 0.2 |
| Filters against the drawn curve | Within 0.4 dB |
| A sound between left and right | Within 2 dB for the phrase |

- What folds over between 20 and 24 kHz isn't suppressed.
- Eight hits or other sharp sounds at once reach the soft limit at the end. It keeps every sample below full scale.
- A player uses about 9 MB.
- Nobody has judged these sounds by ear yet. Levels, spectra and times say nothing about taste.
