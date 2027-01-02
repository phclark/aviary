---
name: verify-kestrel
description: Drive the real Kestrel window (apps/kestrel, the photo editor) and capture proof. Use after a change to Kestrel's window, menus, picture math, file formats, packaging or updates, or when asked to check, prove or screenshot Kestrel.
---

# Verify Kestrel

Kestrel is a desktop app for Windows and Apple Silicon Macs. Run every command from the top folder of the repository. Pick what to prove from the [feature map](features/README.md). Tests alone are not proof of a change that people see.

## Launch

```sh
./nest build kestrel
```

The program is `out/kestrel/Kestrel/Kestrel.exe` on Windows and `out/kestrel/Kestrel.app/Contents/MacOS/Kestrel` on a Mac. Below it is `$K`. It keeps no settings, so any number can run side by side and none touches the person's own Kestrel. Built this way, it never looks for updates.

Each drive below starts its own window, waits until the picture has settled, does its steps, saves its proof and quits by itself. It works behind a locked screen on Windows. On a Mac someone must be logged in.

## Doctor

```sh
$K apps/kestrel/proof/scene.png --shot .work/proof/kestrel/doctor.png
```

It must end within ten seconds with code 0 and write a picture of the open scene. A black window with the bird means the photo didn't open. A window without icons means that `assets` is missing beside the program: build again.

## Drive

`--do` runs actions one after another, separated by semicolons. Each is the exact label of a menu row and takes the same path as a click on it. A step that isn't there ends the app with code 1 and no picture.

```sh
$K apps/kestrel/proof/scene.png --do "Crop;Ratio Square;Apply" --shot .work/proof/kestrel/crop.png
```

| Word | Does |
| --- | --- |
| Any menu row, such as `Rotate Right` or `All Photos` | The row's action |
| `Menu File` | Opens that menu, so the picture shows it |
| `Look Honey`, `Ratio 4:5`, `Kind PNG`, `Tile 2` | Picks that look, crop shape, export format or photo on the board, counted from 0 |
| `Straighten 3.5` | Straightens the photo by that many degrees, clockwise |
| `Number Exposure` | Opens the value beside that slider as a field, as a click on it does. Also `Number Strength`, `Number Straighten` and `Number Quality`. The slider must be on screen |
| `Apply`, `Enter`, `Escape`, `Discard`, `Keep` | The button or key |
| `Check Now` | Presses the button of that name in About. Set `AVIARY_UPDATE_URL=http://127.0.0.1:9/list` to see it without an answer |
| `Tip Undo` | Shows the note beside the button with that name, as the pointer would, and keeps it open. Put it last |

An unknown step prints `No step called …`. Other options: `--size 780x500` for the window, `--set Contrast=18` for a slider, `--group 1` for the second group in Adjust, `--export result.png` to write the finished photo in the format of its ending, and `--time` to print the microseconds a slider change takes, or a step of straightening after `--do Rotate`. Give several photos to fill the board.

`--do` skips the pointer. Presses, drags, double clicks and the wheel are proven by `./nest test kestrel`, whose `pointer_tests.blood` sends them through the drawn window. Add a case there when you change what a press does.

`--do "Open Photos…"` opens the system's own dialog and waits for a person. Leave the dialogs to them.

## Evidence

Keep proof in `.work/proof/kestrel`. Git ignores it.

- Take a picture before and after the action, and look at both. A step that failed quietly still leaves a picture.
- Take one at 1376x862 and one at 780x500, the smallest window.
- For exports, open the written file with another program and compare size and look. A file that exists proves little.
- Say which system you ran on.

`./nest verify kestrel` takes the standard set of pictures. Look at each.

## Clean up

Nothing stays running after `--shot`, `--export` or `--time`. If you started a window without them, close that one by its process number, never by name, because the person may have Kestrel open. Leave the proof where it is.
