# Projects and drafts

Keep a movie to work on later.

## Sub-features

- `project-start` is the first screen: New project, Open project, and the recent ones with their folder and how long ago. A missing one says so, and the x takes a row off the list.
- `project-new` opens the empty editor, which says how to add media. **Close Project** goes back to the first screen.
- `project-save` writes a `.swiftproj`. **Save Project As…** makes a second one.
- `project-open` opens it again, and `.vela` files from Vela.
- `project-missing` asks for files that have moved.
- `project-draft` keeps unsaved work and offers it on the first screen. Other work never writes over it. Saving or discarding removes it.
- `project-ask` asks before unsaved work is left.

## How to get to it (user POV)

- The **File** menu and the first screen.

## Driving it with the command line

- **First screen.** `--do Escape --shot $P/start.png`. Write a `recent.json` in the home to fill the list: `{"files":[{"path":"C:/films/Lake.swiftproj","when":1767225600}]}`, with seconds since 1970. Look at it with no project, with many and with a missing one.
- **Draft.** `--do "Try Sample;Split;Wait 1500"` with `--shot`, then a second run with `--do "Resume Draft;State"`. Five clips are back.
- **Open.** `$X movie.swiftproj --do State`.
- **Older version.** Without new edits the draft is called `draft.json`, and 2.0.0 can open it. Add `Style Honey` and it is called `draft-3.json`. 2.0.0 says that it can't open a project like that. Add `Set Fade in=100`, a text or a transition and it is called `draft-4.json`, which needs version 2.2.
- **Save, Windows.** `drive.ps1` with the File menu, then `dialog C:\full\path.swiftproj`. The title then shows the project's name. The first time that a project needs 2.2, the note says so and why. Open the file in a second run and compare `State`.
- **Missing file.** Rename a file the project uses and open the project. A dialog called "Locate <name>" opens. Pick the renamed file with `dialog`.

## Gotchas

- Project files hold full paths of the person's media. Never commit one.
- The draft of the open work is in the home, and those put aside are in its `drafts` folder. Give two runs at once different homes.
