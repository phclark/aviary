# setup

The Windows installer and uninstaller of every app here. `./nest package <app>` makes `dist/<Name>-<version>-windows-x64-setup.exe` from it, next to the zip. On a Mac the same command makes a disk image instead, with `hdiutil`. `tools/nest/install.blood` does both.

It installs an app for one person in `%LOCALAPPDATA%\Programs\<Name>`, without an administrator. It adds an entry to the Start menu, a desktop shortcut if wanted, **Open with** for the app's file types and an entry in Windows Settings under Apps.

## Why not an MSI

Windows Installer keeps its own record of every file and can put back the version it knows. The apps here replace their own files when they update, so that record would be wrong after the first update, and a repair could bring old files back. A small program of our own can share the updater's careful swap, needs no other tools to build and looks like the apps.

## What a setup file is

One program, `setup.exe`, built with the app's icon and version. Three things and their lengths follow it in the same file: the fonts and pictures of the window, the zip that people can also download, and a note with the app's name, version, color and file types. `box.blood` reads and writes it. The uninstaller is the same file without the zip.

## Quiet runs

| Words | Do |
| --- | --- |
| `--quiet` | Install without a window |
| `--folder FOLDER` | Install there. An installed app stays where it is, so uninstall it first to move it |
| `--desktop` | Also put a shortcut on the desktop |
| `--uninstall --quiet` | Uninstall without a window. Only for `uninstall.exe` |

| Code | Means |
| --- | --- |
| 0 | Done |
| 1 | It failed, and the earlier version still works |
| 2 | An unknown word |
| 3 | The app is open or is updating itself |
| 4 | A newer version is installed |

## What it promises

- An open app is never ended. Setup asks the person to close it and goes on by itself when they have.
- The new version is unpacked in `.update` in the app's folder, and [packages/update](../../packages/update/README.md) swaps it in. An install that stops halfway leaves the old version working, or the next start of the app or of setup puts it back.
- An older version never replaces a newer one. To go back, uninstall first.
- A folder that holds other things is never used itself. The app gets a folder of its own inside it.
- Uninstalling removes the files that setup and updates put there, one by one from a list, then the folders that are empty after that. Everything else stays. It never follows a link out of the folder.
- It doesn't change which app opens a file. It only adds the app to **Open with**.

Settings stay after uninstalling:

| App | Where |
| --- | --- |
| All | `%LOCALAPPDATA%\Aviary\<app>`, the time of the last look for a new version |
| Swift | `%APPDATA%\Swift`, the draft |
| Starling | `%LOCALAPPDATA%\Starling`, settings, presets and recovery copies |

## The list of files

`%LOCALAPPDATA%\Aviary\setup\<app>` holds `uninstall.exe` and `record.json`, with the folder, the version and every file. It is not in the app's own folder, because Starling 0.1.0 refuses to update when it finds anything unknown there.

After an update the app starts `uninstall.exe --refresh`, which adds the new files to the list and corrects the version and size in Windows Settings. Starling 0.1.0 doesn't know about that, so after its own update Settings shows the earlier version until a later Starling starts. Uninstalling is right in both cases.

## Try it

`./nest test setup` installs, updates and uninstalls a made-up app in a temporary folder.

Set `AVIARY_SETUP_TEST` to a folder before you try a real setup file. Shortcuts then go into that folder, and everything for the registry goes below `HKEY_CURRENT_USER\Software\Aviary Setup Test`. Set `LOCALAPPDATA`, `APPDATA` and `TEMP` to folders of your own too.

`--show PAGE --shot FILE.png` saves a picture of a page without doing anything. The pages are `ready`, `update`, `again`, `working`, `waiting`, `done`, `failed`, `newer`, `ask` and `gone`. `--text 2` shows it at twice the text size. Otherwise the window follows the text size in Windows Settings.
