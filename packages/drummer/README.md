# Drummer

Starling's drum kit, and a drummer who plays it. Two halves that only meet in plain notes:

- The **kit** is an ordinary instrument and keeps the [contract](../tone/README.md): `all`, `controls`, `presets`, `Player`.
- The **drummer** is the function `beat`. It turns a style and a few settings into notes that Starling can show, play and hand over to be edited.

The package knows nothing about songs, windows or devices.

## The drummer

```blood
pub fn styles() -> Vec<tone.About>
pub fn players(style: str) -> Vec<(str, str)>      // a name and a line about each, five in every style
pub fn dials() -> Vec<tone.Control>                // the settings, described like controls
pub fn usual(style: str) -> Vec<f64>               // the settings that suit a style, in the order of dials()
pub fn kit_for(style: str) -> str                  // the name of a preset of the kit
pub fn tempo_for(style: str) -> f64
pub fn Settings.new(style: str, player: u64) -> Settings
pub fn Settings.set(mut s: Settings, id: str, v: f64)
pub fn beat(set: Settings, bars: u64, seed: u64) -> Vec<Stroke>
```

`Settings` holds `style`, `player`, `values` (in the order of `dials()`), `bpm`, the meter as `top` and `bottom`, and `heard`, a list of `Accent { beat, strength }` from the track to follow. `Stroke` is `{ beat, key, velocity, length }`. Beats are quarter notes from the start of the region, in order of time. Velocity goes from 0 to 1.

- The same settings, bars and seed always give the same notes. Another seed is another take.
- `bpm` and `tempo` only matter for what is measured in ms: push, drag, looseness and flams.
- Each decision by chance has a number of its own. Loudness changes only velocities. Swing, push and looseness move notes and never add or take one. Cymbals stay when kick and snare change.
- Complexity moves between three written versions of each pattern, one note at a time, the strong ones first.
- Notes never leave the region, so a push cannot move the first beat before its start.
- No moment asks for more than two hands of the drummer and two of the percussion player. A crash takes the place of the cymbal that keeps time.
- `beat` asks for memory, so it must not run on the sound thread.
- Keep `player`, the order of `dials()` and the ids of styles as they are once released. Songs store them.

| Setting | Id | Does |
| --- | --- | --- |
| Complexity | `complexity` | From the barest beat to the busiest. One side of the pad. |
| Loudness | `loudness` | How hard the drummer plays. It never changes what is played. The other side of the pad. |
| Variety | `variety` | How much the small notes change from bar to bar. At zero every bar is the same. |
| Fills | `fills` | How many: first at the end of long phrases, then more often. |
| Fill size | `fill_size` | From a beat to a whole bar. |
| Swing | `swing` | Every second note comes later, up to long and short as in a shuffle. |
| Push or drag | `push` | Ahead of the beat to the left, behind it to the right. |
| Looseness | `looseness` | How far from a machine: small differences in time and force. |
| Time | `time` | Kick and snare at half or double speed, under the same cymbals. |
| Kick and snare | `pattern` | The player's own, or what another player of this style would do. |
| Cymbals | `cymbals` | What keeps the time. |
| Toms | `toms` | Where the toms play. |
| Percussion | `percussion` | What a second player adds. |
| Crashes | `crashes` | How often a crash marks a new part. |
| Phrase | `phrase` | How many bars belong together. Fills come at their end. |
| Start | `intro` | How the region begins. |
| End | `ending` | How the region ends. |
| Follow | `follow` | How closely the kick goes with another track. |

| Style | Id | Tempo | Kit | Players |
| --- | --- | --- | --- | --- |
| Rock | `rock` | 118 | Studio | Steady, Driving, Wide open, On the ride, Stomp |
| Pop | `pop` | 108 | Dry and close | Plain, Four to the floor, Sixteenths, Side stick, Clap along |
| Funk | `funk` | 102 | Snappy funk | On the one, Late backbeat, Linear, Open and shut, Greasy |
| Soul | `soul` | 96 | Velvet soul | Four snares, Sunday, Laid back, Rim and shaker, Revue |
| Country | `country` | 112 | Country brushes | Train, Two-step, Open road, Front porch, Honky-tonk |
| Metal | `metal` | 160 | Heavy | Gallop, Double kick, Thrash, Slow and heavy, Breakdown |
| Reggae | `reggae` | 76 | Island | One drop, Rockers, Steppers, Offbeat, Deep echo |
| Latin | `latin` | 124 | Jazz club | Bossa, Samba, Island pulse, Mambo bell, Songo |
| Afrobeat | `afro` | 108 | Snappy funk | Endless, Bell first, Highlife, Toms talk, Crossing |
| Jazz swing | `jazz` | 142 | Jazz club | Medium, Walking, Conversation, On the hats, Waltzing |
| Jazz brushes | `brushes` | 88 | Brushes at night | Ballad, Swinging, Stirring, Brush on the ride, Two feel |
| Blues shuffle | `blues` | 104 | Garage | Shuffle, Double shuffle, Slow twelve, Roadhouse, Half time |
| Hip-hop | `hiphop` | 88 | Dusty tape | Head nod, Old school, Lazy hands, Trap, Boom and clap |
| Disco | `disco` | 118 | Snappy funk | Mirror ball, Sixteen, Claps and bells, Strings on top, Conga floor |
| House | `house` | 124 | House party | Basement, Deep, Garage, Piano night, Jackin |
| Techno | `techno` | 132 | Warehouse | Straight, Rolling, Hypnotic, Broken, Peak |
| Drum and bass | `dnb` | 172 | Break | Two step, Old break, Roller, Half step, Ride out |

Fills take a beat, two beats or a bar. They come first at the end of every second phrase, then of each phrase, then in the middle, then in every bar.

### Meters

```blood
pub enum Fit { Written, Adapted, Poor }
pub fn fit(style: str, top: u64, bottom: u64) -> Fit
```

`fit` says whether a style makes sense in a meter: it has patterns written for it, one in four is made to fit, or it is better left alone. `beat` plays in any case.

| Meter | Written | Adapted | Poor |
| --- | --- | --- | --- |
| 4/4, 2/2 | all | | |
| 2/4 | Rock, Country, Latin | the others | Reggae, Hip-hop |
| 3/4 | Rock, Pop, Soul, Country, Jazz, Brushes, Blues | Funk, Metal, Latin, Afrobeat, Hip-hop | Reggae and the dance styles |
| 5/4, 7/4 | as in 3/4 | as in 3/4 | as in 3/4 |
| 6/8, 12/8 | Rock, Pop, Soul, Blues, Afrobeat, Latin | the other bands, Jazz, Brushes, Hip-hop, and Reggae in 12/8 | the dance styles, and Reggae in 6/8 |
| 7/8 | | the bands, Latin, Afrobeat, Hip-hop | the dance styles, Reggae, and styles in threes |
| anything else | | | all |

- A waltz has the first beat in the feet and the other two in the hands. 6/8 is two beats of three eighths with the backbeat on the second, and 12/8 is two of those. The player called Stomp plays a march in 2/4, Honky-tonk a polka.
- 5/4 is a bar of three and half a bar of four. 7/4 is a bar of four and a bar of three. 7/8 is 4/4 without its last eighth.
- In 2/4, whoever has no rows of their own plays a bar of four in two halves.
- Fills, the count-in and the short stop follow the meter. 6/8 is counted in with all six eighths. Swing does nothing in 6/8 and 12/8.
- The dance styles are Disco, House, Techno and Drum and bass.

## The feel for other tracks

```blood
pub fn feel(set: Settings, bars: u64, seed: u64) -> Feel
pub fn Feel.at(f: Feel, beat: f64, player: u64, amount: f64) -> Moved     // Moved { by, force }
```

`feel` takes what `beat` takes. `at` says what the drummer's feel does to a note written at this beat of the region: it starts `by` beats later (earlier when negative), and its force is multiplied by `force`, between about 0.85 and 1.1. `player` is a number of the track's own. `amount` goes from 0 to 100.

- The track's notes stay as they are. Ask when they are played or shown, and following can be switched off.
- All who follow share the swing, the push and where the drummer really was at that moment. The kick counts most, then the snare. Only 0.5 to 2.5 ms, more with more looseness, are each player's own.
- Whole places move, never single notes. So a chord stays a chord, notes keep their order and a grace note stays in front of its note.
- Swing leaves the places of a triplet alone. In styles that swing eighths, the middle one of six notes in a beat is also the second eighth, so it swings.
- A note stays inside the region. Outside it, with amount 0 and for `Feel {}`, the answer is `Moved {}`: no change.
- To keep the ends of notes together too, ask for the end as for a start.
- `feel` asks for memory and belongs where the notes are made. `at` asks for none and can run anywhere.

`Settings.tempo` is for a tempo that changes inside the region: a list of `Tempo { beat, bpm }`, each holding from that beat of the region on. Empty means `bpm` all through. Only milliseconds depend on it, so a tempo that glides needs no more than one entry for each beat. A region lies in one meter.

## The kit

Five kinds of drums: acoustic, the same with brushes, and three electronic ones (deep machine, club machine, synth drums). Six characters: natural, tight, warm, punchy, dusty, big. Fourteen pieces, each with tune, decay, tone, level and pan. `keys()` names every key.

| Keys | Sound |
| --- | --- |
| 35, 36 | Kick |
| 31, 37 | Sticks, side stick |
| 38, 40 | Snare, rim shot. With brushes, 40 is a circle on the head until the key is let go |
| 41 and 43, 45 and 47, 48 and 50 | Low, middle and high tom, each with an edge hit |
| 42, 44, 46 | Hi-hat closed, pedal, open. Each stops the one before |
| 51 and 59, 53 | Ride, its bell |
| 49, 57, 52, 55 | Crash, second crash, china, splash |
| 39, 54, 56, 70 and 82 | Clap, tambourine, cowbell, shaker short and long |
| 62, 63, 64 | Conga muted, high, low |

- The wheel opens the hi-hat. Pitch bend tunes the next hits.
- Tune, decay, tone, touch, kit and character are heard from the next hit on. Levels, pan, width and room glide.
- Velocity changes the tone: a soft stick wakes fewer high partials, and the wires of the snare stand out more.

Ready-made kits: Studio, Dry and close, Arena, Garage, Velvet soul, Snappy funk, Heavy, Jazz club, Brushes at night, Country brushes, Island, Old record, Dusty tape, Long boom, Short boom, Warehouse, House party, Break, Neon, Little arcade.

## How it is made

A hit is up to 128 partials that ring and fade, and up to four bursts of filtered noise. Heads use the partials of a round membrane, cymbals many partials close together. Everything is added up from sines below 19 kHz, so nothing folds back. The room is the one from `effects`.

| File | Holds |
| --- | --- |
| `drummer.blood` | The kit's controls and its player |
| `voice.blood` | One sounding hit |
| `acoustic.blood`, `machines.blood` | The recipe of each piece |
| `balance.blood`, `kits.blood` | Levels of the pieces, and ready-made kits |
| `beat.blood` | The drummer: settings, meter, form, hands and timing |
| `feel.blood` | What the drummer's timing does to other tracks |
| `meters.blood` | Patterns for meters other than four, and which styles they suit |
| `grooves.blood`, `grooves_more.blood`, `fills.blood` | What is played, as rows of digits and letters |
| `kit_tests.blood`, `beat_tests.blood`, `feel_tests.blood`, `meters_tests.blood` | Tests |
| `old_song_tests.blood` | What 0.2.0 played in 4/4, which songs rely on |

To read a pattern as a grid, run `listen notes <style> <player> <complexity> [<top> <bottom>]` from `tools/listen`. `listen pieces` measures each key, and `listen drummer <folder>` writes examples. `listen feel <folder>` writes a bass and a guitar with and without the feel, and each style in its other meters.

## Measured

With `listen kit` on one core of a Ryzen AI Max+ 395 under Windows, in stereo at 48 kHz, room included:

| What | Share of a core | Slowest 256 samples |
| --- | --- | --- |
| The busiest bar of each style, everything turned up | 1.3 to 2.0% | 0.11 to 0.18 ms, and up to 0.5 ms when the system interrupts |
| A bar nobody could play: nine pieces in sixteenths | 2.3 to 3.0% | 0.18 to 0.24 ms, likewise |

The tests check, among others:

| What | Result |
| --- | --- |
| A closed or pedal hat after an open one | at least 12 dB quieter than if it had rung on |
| Velocity 1 against 0.3 | 9 to 22 dB louder, and brighter |
| Tuning of kick and conga from -5 to 7 half steps | within 2% |
| Every style with its own kit and a fill | peaks below 0.95 |
| A track that follows, where the kick plays, in every style | within 9 ms of the kick, and two such tracks within 4 ms of each other |
| Backbeats, kicks on every beat, fills, crashes, hands, meters, swing | as written above, for every style |

Nobody has listened to this yet. Numbers show that pieces ring, stop, and sit at sensible levels, and that the patterns follow their rules. They don't show whether a cymbal sounds like metal or a groove feels good.
