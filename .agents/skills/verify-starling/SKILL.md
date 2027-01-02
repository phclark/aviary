---
name: verify-starling
description: Drive the real Starling window (apps/starling, the music editor) and capture proof. Use after a change to Starling's window, songs, sound, export, agent connection, packaging or updates, or when asked to check, prove or screenshot Starling.
---

# Verify Starling

Starling is a desktop app for Windows and Apple Silicon Macs. Run every command from the top folder of the repository. Pick what to prove from the [feature map](features/README.md). Tests alone are not proof of a change that people see or hear.

## Launch

```sh
./nest build starling
```

The program is `out/starling/Starling/Starling.exe` on Windows and `out/starling/Starling.app/Contents/MacOS/Starling` on a Mac. Below it is `$S`.

Give every window these two, without exception:

- `--sim` uses devices that do not exist. Nothing is heard and no microphone opens.
- `--home .work/home` keeps presets, settings, recovery copies and the agent connection out of the person's own folder. Use one folder for each run that goes on at the same time.

Each drive below starts its own window, does its steps, saves its proof and quits by itself. It works behind a locked screen on Windows. On a Mac someone must be logged in. Started like this, Starling never looks for updates.

## Doctor

```sh
$S --sim --home .work/home --example 1 --shot .work/proof/starling/doctor.png
```

It must end within ten seconds with code 0 and write a picture of Night Relay with eight tracks. A window without icons means that `assets` is missing beside the program: build again.

## Drive

`--do` runs steps one after another, separated by semicolons. Each waits until the one before has been drawn. A step that isn't there ends the app with code 1 and no picture.

```sh
$S --sim --home .work/home --size 1024x700 --do "Example 1;Track 4;Open Notes;Octave up" --shot .work/proof/starling/notes.png
```

| Step | Does |
| --- | --- |
| Any row of the menus, such as `Split at Playhead` or `Export Song`, without its dots | The row's action |
| `Example 1`, `Track 2`, `Add Synth`, `Seek 32` | Opens an example, picks or adds a track, moves the playhead to a beat |
| `Open Notes`, also `Steps`, `Audio`, `Takes`, `Instrument`, `Chain`, `None` | Opens that editor, or closes it |
| `Panel Devices`, also `Outputs`, `Record`, `Recover`, `Mastering`, `Update`, `Export song` | Opens that panel. `Close` closes it |
| `Panel Sounds`, `Panel Add effect`, `Panel Add track` | Opens the browser for sounds or effects, or the kinds of tracks |
| `Shelf Strings`, `Look warm pad` | Chooses a shelf of the browser, or searches |
| `Try strings/violin\|First chair`, `Use fx\|compressor` | Tries a sound, or takes a sound or effect. `Use chain\|Lead voice` adds a chain |
| `Touch Stroke`, also `Bend`, `Swell`, `Clip` | Opens that page beside open notes. `Select All Notes` chooses them, `Mark Slur` and `Shape Scoop` press a button there, and `Point 1` goes to the next point of the curve |
| `Tab Modulation`, `Part 2` | Opens a tab of the instrument's panel, and the next part of a tab |
| `All 2` | Shows all controls of the track's second effect |
| `Add Drummer`, `Beat jazz`, `Beat Player 2`, `Beat More`, `Beat Take`, `Beat Notes`, `Beat Piece toms` | Adds a drummer, and presses what its panel has |
| `Bar 1` | Opens the second menu, so the picture shows it |
| `Output Main s1`, `Output Input m1`, `Arm 8`, `Live 8`, `Record` | Connects a pretended device and records a soft tone that is not there |
| `Play` | Plays through the pretended system output. Nothing asks for a device on the first play |
| `Restore 1` | Opens the first recovery copy |
| `Click 400 300`, `Menu 400 300` | Presses on the song, notes or mixer at that point, or opens its menu. `Menu` on a clip shows both Split rows |
| `Yes`, `No`, `Escape` | Answers a question |
| `Number Cutoff`, `Number Pan Bass`, `Number Tempo` | Opens the number of a slider on screen. `Type 1.2k` writes into it, `Enter` or `Next number` keeps it, and `Escape` leaves it |
| `Wait 500`, `Shot file.png` | Waits half a second, or takes a picture in between |
| `Check Now` | Presses the button of that name in About. Set `AVIARY_UPDATE_URL=http://127.0.0.1:9/list` to see it without an answer |
| `Tip Undo` | Shows the note beside the button with that name, as the pointer would, and keeps it open. Put it last |
| `Blocks`, `Time`, `Drag 450 342` | Prints how long the engine took, or how long 400 pictures took, the last one while it drags |

An unknown step says so and ends the program.

Without a window, `$S song.starling --export mix.wav`, `--midi notes.mid`, `--save copy.starling`, `--loop` and `--master` write files. `$S --example 5 --pace` times the engine with the heaviest example, and `--heavy` does it with a song three times as full. Only the processor's own work counts there. The pauses that the system made are printed apart. The line about instruments played ahead of time must end with 0 gaps.

`--do` skips the pointer. Presses, drags, the wheel and keys are proven by `./nest test starling`, whose `pointer_tests.blood` sends them through the drawn window. `heads_tests.blood` double-clicks every free spot of the track headers. Add a case there when you change what a press does.

`Open or Import…` and `Save As…` open the system's own dialogs and wait for a person. Leave the dialogs to them.

## Evidence

Keep proof in `.work/proof/starling`. Git ignores it.

- Take a picture before and after the action, and look at both.
- Take one at 1376x862 and one at 780x500, the smallest window.
- For sound, compare numbers. An export prints its length and peak, which must lie between 0 and 1. `./nest test starling` compares the mix with version 0.1.0.
- Most of the 400 pictures that `Time` takes must stay under 16 ms. After an idle moment the graphics card itself can take 0.1 to 0.45 s to wake. On Windows, `BLOOD_UI_FORCE_WARP=1` draws without the card and tells the two apart.
- Say which system you ran on.

## Plug-ins

Build the test plug-in with `blood build tools/guest-file --emit cdylib -o Trouble.vst3`, in a workspace with `packages/guests`. In `--do`, `PlugTrack <path>#Test Level` and `PlugIn <path>#Test Gain` load it, `Reconnect Plug-ins` loads those of the song, and `PlugWindow` opens the window of the chosen track's first one. An export loads a song's plug-ins only with `--plug-ins`. Don't load plug-ins that the person has installed without asking.

`./nest verify starling` exports, times the engine, records a simulated take and takes the standard pictures. Look at each.

Sound on real devices, a real microphone and real MIDI ports need a person. `blood run tools/jack-proof` lists what there is and opens nothing. Anything else it offers is for a person to start.

## Clean up

Nothing stays running after `--shot`, `--export` or `--pace`. If you started a window without them, end that one by its process number, never by name, because the person may have Starling open. Remove `.work/home`. Leave the proof where it is.
