# Record

A person records audio from an input, and notes from a MIDI keyboard or the computer's keys.

## Sub-features

- `record-take` counts in, records and keeps the take as a clip.
- `record-two` records both inputs of one interface on two mono tracks at once.
- `record-midi` records keys, pads, strips and the pedal.
- `record-lost` keeps what was recorded when a device is unplugged.

## How to get to it (user POV)

- Open **Devices**, choose Main and an input, click **Arm** on a track, then the red button.

## Driving it

- **A take.** `$S --do "Example 1;Output Main s1;Track 8;Output Input m1;Wait 300;Arm 8;Record;Wait 4000;Shot $P/recording.png;Record;Wait 300;Stop;Open Takes" --shot $P/take.png`. The first picture counts, the second shows a take with a soft tone.
- **The rest.** `./nest test starling`. `take_tests.blood` checks where takes lie, punching, the pedal and lost devices. `desk_tests.blood` has an interface with two inputs at 44.1 to 192 kHz and a keyboard with two ports.

## Gotchas

- Nobody has to hear or say anything here. A real device needs a person: see the [skill](../SKILL.md#evidence).
- Nothing opens when Starling starts. An input or **Live** that comes back by itself is a bug.
