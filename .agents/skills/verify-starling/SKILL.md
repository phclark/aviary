---
name: verify-starling
description: Drive the real Starling window (apps/starling, the music editor) the way a person does and capture proof. Use after a change to Starling's window, songs, export, agent connection, packaging or updater, or when asked to check, prove or screenshot Starling.
---

# Verify Starling

For the Blood version, which has no window yet, run `./nest verify starling` from the top folder. It exports an example, its loop, its MIDI file and a project made by the Python version into `.work/proof/starling`. Each line must show a peak between 0 and 1. Then open `night-relay.starling` with the steps below to see that the Python version still reads it. Everything below is about the Python version.

Starling is a desktop app for Windows and Apple Silicon Macs. Run every command from `apps/starling` with its Python environment active and Blood 0.0.26 on PATH. The [README](../../../apps/starling/README.md#build-and-verify) has the setup.

Pick what to prove from the [feature map](features/README.md). Tests alone are not proof of a change that people see.

## Launch

```sh
python -m starling.build
python -m starling.tests.drive launch .work/verify/profile
```

The second command prints `Ready: Untitled  ·  Starling (process …)` once the window has drawn. It works from an empty folder. Settings, recovery files and the agent connection stay in `.work/verify/profile`, so several runs with different folders can share one computer, and the person's own Starling stays untouched. Add a `.starling` file at the end to open a song.

The driver is for Windows. It works behind a locked screen. On a Mac use the self-test and the agent probe below, then check the window by hand.

## Doctor

```sh
python -m starling.tests.drive doctor .work/verify/profile
```

It prints the process, the window title and anything the app wrote as an error. Expect `Errors: none`. Run it first when something looks wrong. If it says that Starling is not running, launch again.

## Drive

```sh
python -m starling.tests.drive names .work/verify/profile
python -m starling.tests.drive press .work/verify/profile "Open Night Relay"
python -m starling.tests.drive menu .work/verify/profile More "Keyboard shortcuts"
python -m starling.tests.drive save .work/verify/profile .work/verify/proof/song.starling
```

`names` lists the controls that are visible and enabled now. `press` clicks one by its exact name. `menu` clicks a menu button and chooses the item that starts with the given words. `save` goes through **More → Save as** and the system's file dialog. The clicks are ordinary window messages, so they take the same path as a real mouse. Names that hold a long code belong to one track. List them again after each step, because the window changes.

Check the song itself, without the window:

```sh
python -c "from starling.project import load; s, _ = load('.work/verify/proof/song.starling'); print(s.title, s.bpm, [t.name for t in s.tracks])"
```

Other surfaces have their own checks, each with a new temporary profile:

```sh
python -m starling --self-test .work/verify/proof/views
python -m starling_mcp.probe
python -m starling.build --archive
python -m starling_mcp.windows dist/native/Starling
python -m starling.tests.release_check dist/native/Starling .work/verify/proof/update
```

They draw every view at four sizes, edit an open song through the agent connection, package the app, drive both packaged programs, and update the packaged app from a local server. The last two are for Windows.

Never press **Play**, **Record** or a **Live** button. They can open the person's speakers or microphone.

## Evidence

```sh
python -m starling.tests.drive shot .work/verify/profile .work/verify/proof/after.png
```

Keep proof in `.work/verify/proof`. Git ignores it.

- Take a picture before and after the action, and look at both. `shot` fails on a blank picture, but it cannot tell a wrong one from a right one.
- Check the side effect too: read the saved song, the exported file or the window title.
- Go through the control that a person would use. Calling the Python method behind it proves less.
- Say which system you ran on.

## Clean up

```sh
python -m starling.tests.drive close .work/verify/profile
```

It closes only the window it started. Save or undo first: a changed song brings up a question, and `close` then reports a timeout. Answer it with a real click, or end that one process by the number from `doctor`. Never end Starling by its name, because the person may have it open. Then remove `.work/verify/profile`. Leave `.work/verify/proof` where it is.
