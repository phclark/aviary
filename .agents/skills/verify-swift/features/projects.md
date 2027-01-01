# Projects and drafts

Keep a movie to work on later.

## Sub-features

- `project-save` writes a `.swiftproj`. **Save Project As…** makes a second one.
- `project-open` opens it again, and `.vela` files from Vela.
- `project-missing` asks for files that have moved.
- `project-draft` keeps unsaved work and offers it as **Resume draft**.
- `project-ask` asks before unsaved work is left.

## How to get to it (user POV)

- The **File** menu, and the first screen for **Resume draft**.

## Driving it with the command line

- **Draft.** `--do "Try Sample;Split;Wait 1500"` with `--shot`, then a second run with `--do "Resume Draft;State"`. Five clips are back.
- **Open.** `$X movie.swiftproj --do State`.
- **Older version.** Without new edits the draft is called `draft.json`, and 2.0.0 can open it. Add `Look Honey` and it is called `draft-3.json`. 2.0.0 says that it can't open a project like that. Add `Set Fade in=100` and it is called `draft-4.json`, which needs version 2.2.
- **Save, Windows.** `drive.ps1` with the File menu, then `dialog C:\full\path.swiftproj`. The title then shows the project's name. Open the file in a second run and compare `State`.
- **Missing file.** Rename a file the project uses and open the project. A dialog called "Locate <name>" opens. Pick the renamed file with `dialog`.

## Gotchas

- Project files hold full paths of the person's media. Never commit one.
- There is one draft for each home, so give two runs at once different homes.
