# Media

Bring videos, photos and sounds into the movie.

## Sub-features

- `media-open` adds files or a whole folder at the end of the movie.
- `media-drop` does the same for files dropped on the window.
- `media-sound` puts a sound at the playhead, in its own row.
- `media-sample` paints six short films and a piece of music, and opens four of them.
- `media-board` shows everything opened so far and adds it again.

## How to get to it (user POV)

- Choose **File → Open Media…**, **Open Folder…**, **Add Audio…** or **Try Sample**, or drop files on the window.
- An empty project says how to add media. The plus sign at the end of the clips and the note under it open the same dialogs.
- **View → All Media**, or the button with four squares.

## Driving it with the command line

- **Files.** `$X one.mp4 two.jpg song.mp3 --do State --shot $P/files.png`. `State` lists two clips and one sound. The photo lasts 5 seconds.
- **Board.** `--do "Try Sample;All Media;Tile 5;Add Selected;State"`. The movie now has five clips. Tile 4 is the music, which becomes a second sound.
- **Dialog, Windows.** `drive.ps1` with the File menu, then `dialog C:\full\path.mp4`.

## Gotchas

- Which kinds open depends on the system. A Mac does not read MKV, WebM, AVI or OGG.
- A file that can't be read is named in a message. The others still open.
- A real drop needs a person. The tests cover what happens with the dropped paths.
