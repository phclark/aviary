# Effects

Starling's 27 effects, with presets and ready-made chains. It keeps the [contract for effects](../tone/README.md) and knows nothing about songs, windows or devices.

## Beyond the contract

| Function | Gives |
| --- | --- |
| `hears_key(effect)` | True for filter, compressor, gate and de-esser. Only these look at `key`. |
| `heir(old)` | The effect to offer in place of one of the first seven, by its old name. The old code stays for old songs. |
| `values_of(effect, named)` | The value of every control, in order, for a preset or a step of a chain. |
| `chance(n)` | The package's noise from -1 to 1. The `listen` tool uses it. |

| Old name | Today |
| --- | --- |
| Drive | Saturation |
| Tone | Filter |
| High pass | Equalizer |
| Compressor | Compressor |
| Delay | Delay |
| Reverb | Hall |
| Chorus | Chorus |

- Room, hall, plate, spring and delay give only the wet sound. All others are whole by themselves, so their usual blend is 100%.
- `response` works for equalizer, filter and tilt. For a filter it shows the place without envelope and sweep.
- `taken` is the most that compressor, limiter, gate or de-esser took during the last `run`.
- `tail` is the time until an echo is 100 dB down. It changes with the controls and the tempo, and is at most two minutes.
- Most choices change while the sound is down for about 18 ms. The names of those that don't need that are in `SMOOTH` in `effects.blood`.
- Times that are heard as a length, such as Size, Pre-delay and the time of a delay, glide for 40 to 150 ms instead of 10. That bends the pitch of what is still sounding, as a tape does.

## Controls

Names in bold are shown at once, the rest behind More.

| Effect | Controls |
| --- | --- |
| Equalizer (`equalizer`) | **Low cut**, Low slope, **Low**, Low from, **Low mid**, Low mid at, Low mid focus, **Mid**, Mid at, Mid focus, **High mid**, High mid at, High mid focus, **High**, High from, **High cut**, High slope, Output |
| Filter (`filter`) | **Type**, **Cutoff**, **Resonance**, **Follow**, Sensitivity, Attack, Release, **Sweep**, Rate, Time, Wave, Width |
| Tilt (`tilt`) | **Tilt**, **Around**, Output |
| Compressor (`compressor`) | **Threshold**, **Ratio**, **Attack**, **Release**, **Makeup**, Knee, Listens to, Ignore lows, Mix |
| Limiter (`limiter`) | **Gain**, **Ceiling**, **Release**, Watches |
| Gate (`gate`) | **Threshold**, **Range**, Attack, **Hold**, **Release**, Steadiness, Ignore lows, Ignore highs |
| De-esser (`deesser`) | **Frequency**, **Threshold**, **Range**, Takes, Attack, Release, Listen |
| Transient shaper (`transients`) | **Attack**, **Sustain**, Attack length, **Output**, Soft top |
| Saturation (`saturation`) | **Drive**, **Character**, **Warmth**, **Tone**, Keep lows, Output |
| Overdrive (`overdrive`) | **Drive**, **Tone**, **Level**, Body, Mids, Uneven |
| Fuzz (`fuzz`) | **Fuzz**, **Tone**, **Octave**, **Level**, Starve, Scoop, Low cut |
| Crusher (`crusher`) | **Bits**, **Sample rate**, **Smooth**, Shake, Output |
| Amplifier (`amplifier`) | **Amplifier**, **Gain**, **Bass**, **Middle**, **Treble**, Presence, Power, Sag, **Cabinet**, Microphone, **Level** |
| Room (`room`) | **Size**, **Decay**, **Damping**, **Pre-delay**, Width, Modulation, Low cut, High cut, Near |
| Hall (`hall`) | **Size**, **Decay**, **Damping**, **Pre-delay**, Width, Modulation, Low cut, High cut, Near |
| Plate (`plate`) | **Size**, **Decay**, **Damping**, **Pre-delay**, Width, Modulation, Low cut, High cut, Density |
| Spring (`spring`) | **Length**, **Decay**, **Damping**, **Pre-delay**, Width, Modulation, Low cut, High cut, **Twang** |
| Delay (`delay`) | **Time**, **Milliseconds**, **Repeats**, **Path**, Right side, Low cut, High cut, Warmth, Wobble, Wobble rate, Duck, Width |
| Chorus (`chorus`) | **Rate**, **Depth**, **Amount**, Voices, Delay, Width, Low cut, High cut |
| Flanger (`flanger`) | **Rate**, **Depth**, **Feedback**, **Amount**, Delay, Time, Wave, Width |
| Phaser (`phaser`) | **Rate**, **Depth**, **Feedback**, **Stages**, Center, Amount, Time, Wave, Width |
| Tremolo (`tremolo`) | **Rate**, **Depth**, **Time**, **Wave**, Smooth, Split |
| Auto-pan (`autopan`) | **Rate**, **Depth**, **Time**, Wave, Smooth, Center |
| Vibrato (`vibrato`) | **Rate**, **Depth**, Time, Wave, Drift, Width |
| Rotating speaker (`rotary`) | **Speed**, **Drive**, **Horn and drum**, **Depth**, Width, Slow speed, Fast speed, Weight, Output |
| Pitch shift (`pitch`) | **Semitones**, **Cents**, **Second voice**, **Its semitones**, Its cents, Spread, High cut |
| Widener (`widener`) | **Width**, **Spread**, **Mono below**, Turn, Output |

## Latency

| Effect | Samples |
| --- | --- |
| Limiter | 199 |
| Saturation, overdrive, fuzz, crusher, amplifier | 39 |
| Pitch shift | 1440. The real delay wanders around it by up to 15 ms while it shifts |
| Rotating speaker | 79 |
| All others | 0 |

## Files

| File | Holds |
| --- | --- |
| `effects.blood` | The list of effects, and the unit that runs one: gliding controls, steps, silence |
| `parts.blood` | Filters, delay lines, slow waves and the helpers that describe controls |
| `filters.blood`, `dynamics.blood`, `drive.blood`, `amplifier.blood`, `space.blood`, `movement.blood`, `stereo.blood` | The effects |
| `presets.blood`, `chains.blood` | Ready-made settings |
| `engine_tests.blood` | Tests of threads, `hush`, lateness and tails |
| `effects_tests.blood`, `sound_tests.blood`, `space_tests.blood` | All other tests |

Everything moves in steps of 16 samples that are counted from `new` or `hush`, and glides in straight lines between. That is why the size of a block changes nothing. A unit holds everything it needs and shares nothing, so it can be made on one thread and run on another.

## Measured

`blood run tools/listen --release -- pace` on one core of a Ryzen AI Max+ 395, for stereo at 48 kHz:

```
effect       % core  worst preset         % core  slowest block   new    level dB  peak dB  (in -24.3, -6.0)
equalizer    0.10    Telephone            0.17    0.012 ms       0.05   -24.3     -6.0
filter       0.11    Random steps         0.11    0.011 ms       0.02   -24.3     -5.4
tilt         0.03    Brighter             0.03    0.007 ms       0.00   -24.3     -6.0
compressor   0.08    Close and intimate   0.12    0.010 ms       0.01   -28.0     -6.3
limiter      0.14    Flat out             0.16    0.014 ms       0.01   -24.3     -6.0
gate         0.07    Tight snare          0.08    0.011 ms       0.00   -24.3     -6.3
deesser      0.07    Strong               0.07    0.009 ms       0.00   -24.3     -6.0
transients   0.04    Tight bass           0.05    0.007 ms       0.01   -24.3     -6.0
saturation   0.37    Tube voice           0.40    0.026 ms       0.06   -23.2     -8.7
overdrive    0.40    Dirty bass           0.40    0.031 ms       0.01   -21.4     -11.2
fuzz         0.40    Wasp                 0.57    0.037 ms       0.07   -13.4     -6.1
crusher      0.36    Dust                 0.42    0.028 ms       0.01   -24.3     -6.1
amplifier    1.05    Scooped and heavy    1.10    0.078 ms       0.09   -23.1     -8.1
room         0.93    Tiled room           1.01    0.412 ms       0.19   -28.3     -10.6
hall         0.93    Voice in front       0.94    0.080 ms       0.37   -25.0     -12.4
plate        0.72    Snare plate          0.71    0.063 ms       0.20   -23.6     -10.7
spring       1.04    Dub                  1.06    0.076 ms       0.16   -21.9     -3.8
delay        0.13    Dub echo             0.18    0.018 ms       0.63   -26.4     -5.8
chorus       0.18    String machine       0.26    0.021 ms       0.12   -24.9     -7.8
flanger      0.11    Soft sweep           0.12    0.011 ms       0.05   -26.6     -9.2
phaser       0.16    Deep space           0.25    0.016 ms       0.00   -24.7     -6.4
tremolo      0.04    Slow swell           0.05    0.008 ms       0.00   -26.5     -6.0
autopan      0.04    Every beat           0.05    0.007 ms       0.01   -24.0     -6.0
vibrato      0.09    Fast shimmer         0.09    0.010 ms       0.09   -24.3     -6.1
rotary       0.50    Slow church          0.51    0.050 ms       0.01   -25.6     -5.6
pitch        0.09    Octave above         0.19    0.038 ms       0.09   -24.3     -6.0
widener      0.05    Mono to stereo       0.06    0.007 ms       0.01   -24.2     -6.0
```

The amplifier is the slowest at 1.1% of a core. A single slow block now and then, such as the one in the room, is most likely the system doing something else: a second run puts it elsewhere.

The tests measure, among others:

| What | Result |
| --- | --- |
| Equalizer, filter and tilt against their picture, 50 Hz to 15 kHz | within 0.1 dB |
| Compression 10 and 20 dB over the threshold | within 0.3 and 0.4 dB |
| Attack of 20 ms, release of 100 ms | within 1 ms, and 120 ms with a tolerance of 12. The release begins after the attack |
| Limiter at -3 dB with 18 dB of gain | never over. Peaks between samples within 0.15 dB |
| False notes of drive at 1172 and 3516 Hz | below -60 dB. Lead amplifier and fuzz only at 1172 Hz, the top of a guitar |
| Decay of room, hall and plate at 500 Hz | within 15%, spring within 30% |
| Echo density | 75% of noise after 60 ms in the room, 80 ms in the plate, 150 ms in the hall |
| Echo times | within one sample |
| Pitch shift from -12 to 12 | the right note within 0.7 dB of the level that went in |

Nobody has listened to these results yet. Numbers show that the methods do what they should, not that a preset is pleasant.
