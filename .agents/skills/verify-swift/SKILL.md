---
name: verify-swift
description: Drive the real Swift window (apps/swift, the video editor) and capture proof. Use after a change to Swift's window, menus, timeline, playback, picture or sound math, project files, export, packaging or updates, or to packages/reel, or when asked to check, prove or screenshot Swift.
---

# Verify Swift

Swift is a desktop app for Windows and Apple Silicon Macs. Run every command from the top folder of the repository. Pick what to prove from the [feature map](features/README.md). Tests alone are not proof of a change that people see.

## Launch

```sh
./nest build swift
```

The program is `out/swift/Swift/Swift.exe` on Windows and `out/swift/Swift.app/Contents/MacOS/Swift` on a Mac. Below it is `$X`, and `$P` is the full path of `.work/proof/swift`.

**Always pass `--home $P/home`.** Swift keeps its drafts, its list of recent projects and its sample there. Without it, a check would change the person's own. Drives with different homes can run side by side. Built this way, Swift never looks for updates.

Each drive below starts its own window, waits until the pictures have settled, does its steps, saves its proof and quits by itself. It works behind a locked screen on Windows. On a Mac someone must be logged in.

## Doctor

```sh
$X --home $P/home --do "Try Sample;Seek 7" --shot $P/doctor.png
```

The first run in a home paints the sample's films, which takes about ten seconds. Later runs take about two. It must end with code 0 and write a picture of green hills with four clips and a waveform below. A window without icons means that `assets` is missing beside the program: build again. A black picture means the system's movie reader failed: run `blood run tools/reel-proof` to see where.

## Drive

`--do` runs actions one after another, separated by semicolons. Each is the exact label of a menu row and takes the same path as a click on it. A step that isn't there ends the app with code 1 and no picture.

```sh
$X --home $P/home --do "Try Sample;Seek 7;Split;Set Speed=150;Style Honey;Adjust Contrast=18" --shot $P/edit.png
```

| Word | Does |
| --- | --- |
| Any menu row, such as `Split`, `Rotate Right` or `Portrait Movie` | The row's action. A row with a check mark, such as `Clip Settings` or `Sidebar`, hides what already shows. `Play` is called `Pause` while the movie plays |
| `Menu Clip` | Opens that menu, so the picture shows it |
| `Seek 3.2` | Moves the playhead to that second and selects the clip there |
| `Set Speed=150` | Moves a slider. In, Out, Start, Duration, Fade in and Fade out are in hundredths of a second. The others, in the numbers shown: Speed, Volume, Text size, Scale, Horizontal, Vertical, Hue, Strength, Brightness |
| `Number Speed` | Opens the value beside that slider as a field, as a click on it does. The names are those of `Set`, and `Straighten` |
| `Adjust Contrast=18` | Moves a slider in Adjust, by its name there. Exposure is in hundredths of a stop |
| `Style Honey`, `Style Strength=50` | Chooses a style for the selected clip, and its strength |
| `Straighten=3.5`, `Ratio Square`, `Full Picture`, `Apply` | In the crop view, which `Crop` opens. Only `Apply` or `Enter` keeps the crop |
| `Add Text`, `Words Some words` | Adds a text at the playhead, and changes the words of the selected one |
| `Font Georgia`, `Fonts`, `Align left`, `Color #73EEF7` | Changes the selected text. `Fonts` opens the list |
| `Select Clip 1`, `Select Sound 0`, `Select Text 0` | Presses that item on the timeline, counted from 0 |
| `Pull End=-1.5`, `Pull Start=1`, `Pull Middle=6`, `Let Go` | Drags an edge or the middle of the selected item by that many seconds and holds it there, until `Let Go` |
| `Fold Light`, `Fold Color`, `Fold Detail` | Opens or closes that group in Adjust |
| `Recent 0`, `Remove First` | On the first screen: opens that row, and presses the x of the first one |
| `Scroll` | Scrolls the sidebar or the first screen's list down |
| `Kind Wipe`, `Way left`, `Over Spin` | The selected transition: its kind, its direction, and the pointer resting on a kind |
| `Tile 2`, `Add Selected` | On the All media board, counted from 0 |
| `Enter`, `Escape`, `Save`, `Discard` | The key, or the answer to a question |
| `Check Now` | Presses the button of that name in About. Set `AVIARY_UPDATE_URL=http://127.0.0.1:9/list` to see it without an answer |
| `Tip Undo` | Shows the note beside the button with that name, as the pointer would, and keeps it open. Put it last |
| `Wait 1000` | Lets that many milliseconds pass |
| `Shot name.png` | A picture in the middle of the steps |
| `State`, `Report` | Prints the project as JSON, or how late pictures came while playing and how many came without detail |

An unknown step prints `No step called …` and ends the run. Other options: files to open, `--size 780x500` for the window, `--export movie.mp4` to write the movie, with `--short 720` for the smaller size, and `--time` to print how long each picture of a paused clip took to make, and each painting of the timeline.

`--do` skips the pointer. Presses, drags and the wheel are proven by `./nest test swift`, whose `pointer_tests.blood` sends them through the drawn window. Add a case there when you change what a press does.

### Dialogs and real keys, on Windows

`Add Media…`, `Save Project As…` and the Export button open the system's own dialogs. [drive.ps1](drive.ps1) starts Swift, sends it mouse and key messages and answers those dialogs.

```sh
powershell -NoProfile -ExecutionPolicy Bypass -File .agents/skills/verify-swift/drive.ps1 -Exe "$X" -AppArgs "--home $P/home --snap $P/snap \"$P/home/sample/Morning Lake.mp4\"" -Steps "wait 2000;key 73;wait 500;key 120;close"
```

| Step | Does |
| --- | --- |
| `down x y`, `move x y`, `up x y` | The mouse, in pixels of the window's inside. The window is 1376 by 862 points: multiply by the display's scale |
| `click x y` | A single click, far enough from the next one in time |
| `mdown x y`, `mup x y` | The middle button, with `move` between |
| `wheel x y -120`, `hwheel x y 120` | One click of the wheel down, or to the right, at that place |
| `key 32` | A key by its Windows code: 32 Space, 13 Enter, 27 Escape, 46 Delete, 120 F9 |
| `type some words` | Text, sent as characters. Click the field first |
| `dialog C:\full\path.mp4`, `dialog cancel` | Waits for a system dialog and answers it |
| `wait 500`, `title`, `alive`, `close` | Waits, prints the window's title, prints whether it runs, asks it to close. With unsaved work, `close` brings up the question. If nobody answers it, the script ends the window it started |

Give it files to open, not `--do`, because Swift quits after the last of those steps. F9 writes a picture to the `--snap` path plus a number. Messages can't hold Ctrl down. Use the File menu with the mouse for those rows. On a Mac, leave the dialogs to a person.

## Evidence

Keep proof in `.work/proof/swift`. Git ignores it.

- Take a picture before and after the action, and look at both. A step that failed quietly still leaves a picture.
- Take one at 1376x862 and one at 780x500, the smallest window.
- For an edit, also print `State` and check the numbers.
- For an export, open the file with another program. Compare its length, size and a frame with the preview, and listen to it. A file that exists proves little.
- Say which system you ran on, and whether it had a speaker. Without one a timer replaces the sound clock, so nothing is proven about sound.

`./nest verify swift` takes the standard set of pictures and one export. Look at each.

## Clean up

Nothing stays running after `--shot` or `--export`, or after `drive.ps1`, which ends only the window it started. If you started a window without them, close that one by its process number, never by name, because the person may have Swift open. Remove `$P/home`. Leave the pictures and movies where they are.
