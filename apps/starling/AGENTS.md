# Starling

This folder holds two versions. The Blood one is being built and will replace the Python one, which stays here as the reference until both match.

## The Blood version

Run everything from the top folder through `./nest`. It has the engine, the window and a command line. Playback, recording and MIDI go to simulated devices so far: nothing is heard, and no recording is kept.

| To | Run |
| --- | --- |
| Check types and rules | `./nest check starling` |
| Test | `./nest test starling` |
| Export the examples and a Python project, and photograph the window | `./nest verify starling` |
| Open the window with simulated devices | `./nest run starling --sim --home .work/home` |

| File | Holds |
| --- | --- |
| `model.blood` | The song, its edits and undo |
| `file.blood` | `.starling` projects, the same format as the Python version writes |
| `midi.blood`, `wave.blood` | MIDI files, uncompressed sound files, and other sample rates |
| `graph.blood` | The engine: tracks, buses, sends, detectors, both mixes and the finish |
| `instruments.blood`, `effects.blood`, `noise.blood` | What the tracks are made of |
| `render.blood` | Export and the mastering measurements |
| `examples.blood` | The three example songs |
| `app.blood` | Everything the window knows, and every action (`Msg`) |
| `plan.blood`, `places.blood` | Where everything is. Drawing and pointer handling both ask here |
| `views.blood`, `edit.blood`, `notes.blood`, `ports.blood`, `asks.blood` | What the actions do: views, songs, notes and keys, devices, questions |
| `hand.blood`, `dials.blood` | The pointer on the song, notes and faders, and every slider |
| `menus.blood`, `pops.blood` | The menu bar and the menus that buttons open |
| `draw.blood`, `mixer.blood`, `editor.blood`, `panels.blood` | The window's controls |
| `look.blood`, `paint.blood`, `window.blood` | Colors and icons, the painted song and recordings, and when they are made |
| `clerk.blood` | Files, imports, exports, recovery and mastering, on a thread of their own |
| `player.blood` | Plays the song at the right speed without a device, for the window to follow |
| `main.blood` | The program: command line, main loop, dialogs and the steps of checks |
| `proof` | [Numbers from the Python version](proof/README.md) that the tests compare with |

- `Graph.render` runs in the audio callback. It must not ask for memory, wait or touch a file. A test counts its allocations.
- The window never waits. Anything that reads, writes or renders goes to `clerk.blood`.
- One gesture is one step of undo: `begin` before it and `end` after it. Nothing between them changes the song without them.
- The song is painted in bands, one for each row. A band is made again only when its key changes, so the key must hold everything that the band shows.
- Every action has a row in the menu bar. A test fails when a name or a shortcut is used twice.
- `Score` never changes. An edit makes a new one on another thread.
- The engine works in blocks of 256 samples that start at the same places in the song, so a device's block size changes nothing.
- A change in sound must be meant. `sound_tests.blood` fails when the mix moves by more than 2e-6 from Python's.

### Different from Python on purpose

- Cutting a clip inside a curve keeps the rest of the line, so a cut changes nothing that is heard. Python made the line level from its last corner to the cut. Songs that Python already cut stay as they are.
- Curves of instrument controls are read every 256 samples. Python read them once per block, which depended on the device.
- Changing the amount of an effect keeps what is still sounding.
- The menus File, Edit, Track, Play and View replace **More**. On a Mac they are the system's menu bar. The transport moved to the right to make room, and **Library** and **Export song** show only their icons in windows narrower than Python's did.
- Questions and name fields are cards in the window instead of system dialogs.
- The transport stays bright and usable while a panel is open.
- Track names in MIDI files are UTF-8.
- Recordings at other sample rates go through our own conversion. Python moved them 0.34 samples early; ours stay in place.

### Recordings it can import

`wave.blood` reads WAV, RF64, W64, AIFF, AU and CAF without compression on both systems. The rest goes to the system through `packages/reel`.

| Format | Windows 11 | Mac |
| --- | --- | --- |
| MP3, FLAC | Yes | Expected, not checked yet |
| OGG, Opus | Yes, with the Web Media Extensions that come with Windows | Depends on the macOS version, not checked yet |
| M4A, AAC | Yes. Python couldn't | Expected, not checked yet |
| WMA | Yes. Python couldn't | No |

Python could also read a few old formats that its file window never offered, such as VOC, SVX and XI. Those no longer open.

## The Python version

`./nest` no longer runs its tests here, because `nest.json` describes the Blood version. Run every command below from this folder with Python 3.12, the packages in `starling/requirements*.txt` and Blood 0.0.26 on PATH. The [README](README.md#build-and-verify) has the setup.

| To | Run |
| --- | --- |
| Build the layout library, once and after a change to a `.blood` file | `python -m starling.build` |
| Start the app | `python -m starling` |
| Test | `python -m starling.build --test`, then `python -m pytest -q starling/tests` |
| Draw every view without audio devices | `python -m starling --self-test .work/views` |
| Lint | `python -m ruff check . && python -m ruff format --check .` |
| Package | `python -m starling.build --archive` |

To prove a change in the window, use the [verify-starling](../../.agents/skills/verify-starling/SKILL.md) skill.

### What differs from Kestrel and Swift

- The rule of Blood and the system only does not apply here. Pin each new package in `starling/requirements.txt`, and check its license: the package is GPLv3, so it must be compatible.
- The Blood code in `starling/studio` and `hobby/media` is not in the root workspace. `starling.build --test` checks, tests and lints it in a temporary one. Without `--test` it only builds.
- Starling draws with `hobby`, not `packages/shell`, and updates itself with `starling/update.py`, not `packages/update`. All three apps share the release names and tags.

### Keep in mind

- Read [hobby/DESIGN.md](hobby/DESIGN.md) before UI work.
- Tests never open a real audio device and never play a sound. Keep it that way.
- Set `STARLING_TEST_PROFILE` to a new folder when you start the app yourself. Otherwise it uses the person's own settings and recovery files.
- The version is in `VERSION` only.
- The Windows package holds exactly what `MEMBERS` in `starling/update.py` lists. The updater refuses a folder with anything else in it.
- Report Windows and Mac results separately. Never claim one from the other.
