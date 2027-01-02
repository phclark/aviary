# Starling

The music editor, in Blood. Run everything from the top folder through `./nest`. Use `--sim` for every run by an agent: without it the app plays out loud and can open a microphone.

| To | Run |
| --- | --- |
| Check types and rules | `./nest check starling` |
| Test | `./nest test starling` |
| Export the examples and a project of version 0.1.0, and photograph the window | `./nest verify starling` |
| Open the window with simulated devices | `./nest run starling --sim --home .work/home` |
| Time the engine at four block sizes | `Starling.exe --example 5 --pace`, the heaviest example, and `--heavy` for a song three times as full |
| Package | `./nest package starling` |

To prove a change in the window, use the [verify-starling](../../.agents/skills/verify-starling/SKILL.md) skill.

| File | Holds |
| --- | --- |
| `model.blood` | The song, its edits and undo |
| `file.blood` | `.starling` projects. Version 1 is the format of 0.1.0. A song with anything newer is version 2, which 0.1.0 refuses |
| `midi.blood`, `imported.blood`, `wave.blood` | MIDI files and the instruments they get, uncompressed sound files, and other sample rates |
| `graph.blood` | The engine: tracks, buses, sends, detectors, both mixes and the finish |
| `instruments.blood`, `effects.blood`, `noise.blood` | What the tracks are made of |
| `sounds.blood`, `standin.blood` | The instruments and effects that remember, by id. Only this file knows their packages. They keep to [`packages/tone`](../../packages/tone/README.md) |
| `course.blood` | Changes of tempo: where each beat falls in time. Everything that needs the sample of a beat, or the beat of a sample, asks a `Course`. A song with one tempo is worked out exactly as in 0.2.0 |
| `manner.blood` | How a single note is played: its touch in the song, ready-made bends and swells, and the hand-over to instruments |
| `singer.blood`, `band.blood` | Plays a track on such an instrument, and the four threads that do it ahead of time |
| `gears.blood` | The effects that remember: their curves, what they listen to, and what waits for slower tracks |
| `render.blood` | Export and the mastering measurements |
| `stems.blood` | An export with one file for each part: which files there are, and writing them next to each other. Added together they are the mix before Main, bit for bit |
| `examples.blood`, `showcase.blood` | The example songs: three of version 0.1.0, and three with the newer sounds |
| `app.blood` | Everything the window knows, and every action (`Msg`) |
| `plan.blood`, `places.blood` | Where everything is. Drawing and pointer handling both ask here |
| `views.blood`, `edit.blood`, `notes.blood`, `ports.blood`, `asks.blood` | What the actions do: views, songs, notes and keys, devices, questions |
| `hand.blood`, `dials.blood` | The pointer on the song, notes and faders, and every slider |
| `numbers.blood` | The value of a slider as a field: units, what a typed text means, and the order of Tab. A new slider also goes into `App.numbers`, or its test fails |
| `touching.blood` | Choosing several notes, and the panel that shapes how they are played: marks, sliders, curves, and the signs on the notes |
| `menus.blood`, `pops.blood` | The menu bar and the menus that buttons open |
| `draw.blood`, `mixer.blood`, `editor.blood`, `panels.blood` | The window's controls |
| `atlas.blood`, `finder.blood`, `choose.blood` | What the window knows of each instrument and effect, the browser for both, and what trying or using one does |
| `face.blood`, `knobs.blood`, `rack.blood` | The instrument's panel, its controls and modulation, and the row of effects |
| `groove.blood`, `beat.blood` | The drummer: how his clips get their notes, and his panel |
| `look.blood`, `paint.blood`, `window.blood` | Colors and icons, the painted song and recordings, and when they are made |
| `clerk.blood` | Files, imports, exports, recovery and mastering, on a thread of their own |
| `engine.blood`, `process.blood` | What makes the sound live: the song, outputs, inputs, keys and takes, on one thread |
| `booth.blood` | Works songs out for the engine and opens devices, on a thread of its own |
| `tape.blood` | Turns what the engine recorded into takes and writes the recovery copy, on a thread of its own |
| `wires.blood` | MIDI ports, on a thread of their own |
| `studio.blood` | What the window tells those helpers, and what it does with their answers |
| `hosts.blood` | Starts, minds and ends the processes of plug-ins, on a thread of its own. [`packages/guests`](../../packages/guests/README.md) does the rest |
| `plugs.blood` | Plug-ins as the window sees them: what the song uses, what is loaded, and when a changed state goes into the song |
| `listening.blood` | The outputs and levels that this computer keeps |
| `session.blood` | The open song as assistants see it, and the thread that holds the connection |
| `orders.blood`, `arrange.blood`, `assist.blood`, `describe.blood` | What assistants may ask for, the edits that come of it, and the answers |
| `curves.blood` | The curves of a clip: bends, the wheel, brightness and controls, as an assistant writes them and as MIDI |
| `tools`, `helper` | The tools' descriptions, and the program StarlingMCP that assistants start |
| `renewal.blood` | Newer versions, and what is left to do after the step from 0.1.0 |
| `pace.blood` | Times the engine |
| `main.blood` | The program: command line, main loop, dialogs and the steps of checks |
| `proof` | [Numbers from version 0.1.0](proof/README.md) that the tests compare with |

- `Engine.turn` and everything it calls must not ask for memory, wait or touch a file. Tests count its allocations. It hands everything it no longer needs to `booth.blood`, which clears it away.
- Channels to and from the engine hold 4096 messages at most. Larger ones ask for memory while in use.
- Each start and stop has a round number. The engine ignores older rounds, so a stop overtakes a start that is still being prepared.
- Two devices never have the same clock. [`packages/jacks`](../../packages/jacks/README.md) bends every device except the leading one to stay in step.
- The window never waits. Anything that reads, writes or renders goes to `clerk.blood`.
- One gesture is one step of undo: `begin` before it and `end` after it. Nothing between them changes the song without them.
- The song is painted in bands, one for each row. A band is made again only when its key changes, so the key must hold everything that the band shows.
- Every action has a row in the menu bar. A test fails when a name or a shortcut is used twice.
- `Score` never changes. An edit makes a new one on another thread.
- The engine works in blocks of 256 samples that start at the same places in the song, so a device's block size changes nothing.
- Instruments that remember play 43 ms ahead on threads of their own, in pieces that the engine only copies. An export calls the same functions in place, so both give the same samples. Live keys have a second instrument on the engine's thread, only for chosen, live and armed tracks.
- A jump starts such an instrument silently from where the notes that sound there began, at most 4 seconds back. Play waits 0.15 s for that at most, and a newer jump makes the band give up on an older one.
- A piece that comes too late is a dropout: it fades in 3 ms and comes back the same way.
- Some effects are late by a fixed number of samples. `Score.align` has faster tracks wait, so everything is heard together, and the playhead, the click, MIDI outputs, takes and exports make up for the rest (`Score.late`). A live track waits for nobody.
- Automation lanes of an effect are named `<effect id>/<control id>`, and `<effect id>/mix` for its blend.
- The old Synth, Kit, Sampler and effects stay as they are, for the songs that use them. New sounds get ids, and a song with an id or control that this Starling doesn't have is refused by name.
- A drummer's clip keeps its settings and its notes. `Song.drum` runs at the end of every edit and asks the drummer again only when something he plays by has changed. Notes that were edited by hand lose the settings and stay.
- The ids of effects are in the names of their lanes. Give a copied effect a new id together with its lanes.
- A change in sound must be meant. `sound_tests.blood` fails when the mix moves by more than 2e-6 from that of 0.1.0.
- A plug-in is loaded only after the person chose or reconnected it since the song was opened. Its process must be gone before the updater swaps files, so `hosts` ends before `Updater.close`. The program started with only `--plug-in` serves one plug-in and must not come near the updater or the window.
- The engine waits for plug-ins for half of a block at most, and then that track is silent for the block.
- Assistants change a song only while nobody plays, records or holds something, and only the version they have read. Each of their edits is one step of undo. `App.hands_on` decides. Add new gestures there.
- Nothing is downloaded before the person asks for it, because they may be recording.
- Tests never open a real device and never play a sound. `--home`, or `STARLING_TEST_PROFILE` for programs that start Starling, keeps a run away from the person's own settings and recovery copies.
- On Windows everything but the two programs is in `_internal`, and `_internal/VERSION` holds the version. Starling 0.1.0 accepts no other package as an update, so keep both until nobody has 0.1.0 any more.
- Report Windows and Mac results separately. Never claim one from the other.

## Different from 0.1.0 on purpose

Version 0.1.0 was written in Python. Its songs, presets, packs, recovery copies and `Listening.json` are read and written in the same form, so a person can go back to it.

Its source is under the tag [`starling-v0.1.0`](https://github.com/phclark/aviary/tree/starling-v0.1.0/apps/starling). What keeps its songs safe is tested here: [`proof`](proof/README.md) has songs that it saved and numbers that it rendered.

- Cutting a clip inside a curve keeps the rest of the line, so a cut changes nothing that is heard. 0.1.0 made the line level from its last corner to the cut. Songs it already cut stay as they are.
- Curves of instrument controls are read every 256 samples. 0.1.0 read them once per block, which depended on the device.
- Changing the amount of an effect keeps what is still sounding.
- The menus File, Edit, Track, Play and View replace **More**. On a Mac they are the system's menu bar. The transport moved to the right to make room, and **Library** and **Export song** show only their icons in wider windows than before.
- Questions and name fields are cards in the window instead of system dialogs.
- The transport stays bright and usable while a panel is open.
- Track names in MIDI files are UTF-8.
- Recordings at other sample rates go through our own conversion. 0.1.0 moved them 0.34 samples early. Here they stay in place.
- Windows devices go through WASAPI only, so **Advanced** has fewer entries. Outputs that 0.1.0 saved for another Windows system are found by their name.
- Two interfaces with the same name get a number that stays theirs, and both can be used.
- **Refresh devices** works while devices are in use.
- A new output or an edited song takes over without a gap, and echoes ring on after an edit or Stop.
- Notes are recorded when a key was struck, also those from the computer's keyboard.
- With nothing chosen, Main follows the system's output, and it stands in for a chosen one that is missing. `Deck.stand_by` holds every rule about when it may not. `usual_tests.blood` proves them.
- A song's MIDI outputs open when something is first to be heard.
- StarlingMCP is a small program without the MCP Python SDK. Its tools, schemas and answers are the same, apart from the wording of a few errors about wrong types. It doesn't offer `completion/complete` or subscriptions.
- An update is put in place by renaming, and the next start repairs one that was cut short. As in 0.1.0, the old version comes back when the new one doesn't open its window.
- Each plug-in runs in a process of its own. In 0.1.0 all of them shared the worker, and one that crashed took the engine along. Undo also gives back what was changed in a plug-in's window.
- 0.1.0 plays a silent test note when it loads an instrument, so a few start a little differently there.
- The song keeps `path#name` for a file that holds several plug-ins. 0.1.0 can't open such files.

## Recordings it can import

`wave.blood` reads WAV, RF64, W64, AIFF, AU and CAF without compression on both systems. The rest goes to the system through `packages/reel`.

| Format | Windows 11 | macOS 26 |
| --- | --- | --- |
| MP3, FLAC | Yes | Yes |
| OGG, Opus | Yes, with the Web Media Extensions that come with Windows | Yes. Earlier versions are not checked |
| M4A, AAC | Yes. 0.1.0 couldn't | Expected, not checked yet |
| WMA | Yes. 0.1.0 couldn't | No |

0.1.0 could also read a few old formats that its file window never offered, such as VOC, SVX and XI. Those no longer open.
