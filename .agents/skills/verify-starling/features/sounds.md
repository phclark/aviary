# Choose and shape a sound

Every instrument is in one browser. Its panel shows what matters most first, and everything else behind tabs.

## Sub-features

- `sounds-find` finds sounds by shelf, group and search, also by what they are like.
- `sounds-try` changes the chosen track while browsing, and **Cancel** gives back what was there.
- `sounds-keep` keeps a sound with one step of undo, and on a new track the effects that suit it.
- `sounds-panel` shows the controls, macros, waves, filter and envelopes.
- `sounds-type` takes a typed value with or without its unit, here and beside every other slider.
- `sounds-moves` moves a control by another source and says so in words.

## How to get to it (user POV)

- Press B, or choose **Track → Sound Library…**.
- Choose a track and **Instrument** along the bottom, or double-click the track's header.

## Driving it

- **Find.** `$S --example 5 --do "Track 2;Panel Sounds;Look warm pad" --shot $P/find.png` lists pads only. `Shelf Strings` shows the bowed instruments and synth strings.
- **Try and keep.** `$S --example 5 --do "Track 2;Panel Sounds;Try strings/violin|First chair;Shot $P/try.png;Use strings/violin|First chair;Open Instrument" --shot $P/violin.png`. The track is a violin, and **Undo** is lit.
- **Panel.** `$S --example 5 --do "Track 2;Open Instrument;Shot $P/main.png;Tab Oscillators;Shot $P/waves.png;Tab Modulation" --shot $P/moves.png`. Take all three at 1376x862, 810x565 and 780x500. No control may be cut off.
- **Type.** `$S --example 5 --do "Track 2;Open Instrument;Number Cutoff;Shot $P/field.png;Type 1.2k;Enter;Shot $P/typed.png;Mix;Number Pan Bass" --shot $P/pan.png`. The number is selected in its field, then Cutoff shows 1.2 kHz and **Undo** is lit. By hand, also type letters and a space: no shortcut, no note and no playback may start. On a Mac do this once with **Play keys** on.

`./nest test starling` clicks and types every number on every screen (`numbers_tests.blood`), presses, drags and turns the controls through the drawn window (`panel_tests.blood`), compares every instrument played live with an export (`band_tests.blood`), and plays all of them with many seeds (`sounds.blood`).

## Gotchas

- Nothing sounds while browsing until **Play keys** or **Play a phrase** is pressed.
- On an old track of Starling 0.1.0 the panel offers the new synth or kit. The song keeps its old sound until the person takes it.
- Whether an instrument sounds like the real one needs a person who listens.
