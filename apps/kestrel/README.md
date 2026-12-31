# Hobby Apps in Blood

The replacement for the Python apps. The rule: Blood, its own packages, and what Windows or macOS already provides. No Python and no third-party libraries. The Python apps keep shipping until each replacement matches them.

| Folder | What it is |
| --- | --- |
| `shell` | Glass, icons, text, buttons and sliders shared by every app |
| `desk` | File dialogs, dropped files and the program folder. `desk.blood` is the shared front, `win.blood` and `mac.blood` do the work |
| `drop` | Windows helper library for files dropped on the window |
| `kestrel` | The photo editor |

## Build on Windows (Blood 0.0.26)

```sh
blood check
blood test kestrel shell desk
blood build kestrel -o out/kestrel/kestrel.exe
blood build drop --emit cdylib -o out/kestrel/hobby_drop.dll
```

Beside the program, `assets/icons` holds `hobby/assets/icons` plus `assets/app.svg` renamed `bird.svg`, and `assets/fonts` holds `hobby/assets/fonts`.

## Build on Apple Silicon (Blood 0.0.26)

Use the Apple command line tools and native arm64 Blood. From `native`, run the following commands. The last command takes the folder containing `icons` and `fonts`, followed by a new output directory.

```sh
blood pkg fetch
blood check
blood test kestrel shell desk
sh mac.sh ../hobby/assets out/kestrel-mac
```

Open `out/kestrel-mac/Kestrel.app`. The app and its ZIP are locally ad hoc signed and have no Apple notarization. The executable uses the bundle’s Resources folder for assets. A standalone executable looks beside itself. The script makes the app icon from `bird.svg` using Blood's SVG and image packages and Apple's icon tools.

On macOS use Command-O to open a photo, or drag an image from Finder onto the window. Command-E exports a JPEG. Command-Z undoes an edit and Shift-Command-Z redoes it. Press I for Adjust and Escape to dismiss it.

## Check by eye

`kestrel photo.jpg --size 780x500 --look Honey --set Contrast=18 --group 1 --shot out.png` photographs the window and quits. `--export out.jpg` saves the finished photo and quits. `--time` prints the cost of one slider change. `--snap path/s` makes F9 save numbered photographs.

## Not here yet

Crop, resize, turn and flip; zoom; albums and batch export; the More menu; other export formats; HEIC and raw files.
