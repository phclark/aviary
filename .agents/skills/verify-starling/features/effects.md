# Use effects

The track's effects are a row of cards, in the order in which the sound goes through them.

## Sub-features

- `effects-row` shows each effect with its switch, main controls and meter.
- `effects-order` carries a card to another place.
- `effects-all` shows every control of one effect, its presets and what it follows.
- `effects-add` adds one of 27 effects or a ready-made chain, found by group or search.

## How to get to it (user POV)

- Choose a track, then **Effects** along the bottom. **Add effect** is at the end of the row.
- Playback and **Undo** work while the row is open.

## Driving it

- **Row.** `$S --example 5 --do "Output Main s1;Track 2;Open Chain;Seek 64;Play;Wait 800;Shot $P/row.png;All 2" --shot $P/all.png`. While it plays, the compressor's meter shows by how much it turns the bass down for the kick, and its full view says that it follows Drummer.
- **Add.** `$S --example 5 --do "Track 5;Open Chain;Panel Add effect;Shot $P/add.png;Use chain|Clean sparkle" --shot $P/added.png`. The row ends with the effects of that chain.
- Take the row at 1376x862, 810x565 and 780x500.

`./nest test starling` drags cards, turns controls and rolls the row through the drawn window, and checks that effects that are late stay in time with the other tracks.

## Gotchas

- Songs of version 0.1.0 show their own effects with one or two controls. That is meant.
- A card shows at most four controls, and fewer in a small window. The rest is one double click on its name away.
