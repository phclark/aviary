# Save and reopen

A song is one `.starling` file that holds its notes, sounds and recordings.

## Sub-features

- `save-as` writes the song under a new name and takes that name as its title.
- `save-reopen` opens the file with the same content.

## How to get to it (user POV)

- Choose **More → Save** or **More → Save as…**, or press Ctrl+S.
- Open the file with **Open project**, by dropping it on the window, or by starting Starling with it.

## Driving it with drive

Preconditions: a new window, and no file at `.work/verify/proof/song.starling`.

- **Open something.** `drive press "Open Apricot Sky"`.
- **Save.** `drive save .work/verify/proof/song.starling` prints `song  ·  Starling`, without `*`. The file exists.
- **Read it back.** Run the check from [the skill](../SKILL.md#drive). It prints `song 105` and the names of the tracks.
- **Reopen.** `drive close`, then `python -m starling.tests.drive launch .work/verify/profile .work/verify/proof/song.starling` prints `Ready: song  ·  Starling`.
- **Proof.** Pictures before saving and after reopening show the same tracks and clips.

## Gotchas

- The driver does not replace files. Remove an old proof file yourself first, or choose another name.
- The driver types into the system's own dialog. If it times out, take a picture and look for an open dialog.
