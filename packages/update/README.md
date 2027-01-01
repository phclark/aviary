# update

Finds a new release of the app, downloads and checks it in the background and puts it in place of the old one. If the new version never opens its window, the old one comes back.

```blood
if update.takes_over(home) { return }   // the first thing in main. home holds `assets` and ends with /
let u = update.Updater.open(home)
if u.step() { redraw() }            // every turn of the main loop, also while nothing else happens
u.opened()                          // every turn that has a window. This is how a new version shows that it works
u.words()                           // one line for the person, or nothing
u.news()                            // always one line, for the About card
u.look()                            // they want to know now. u.can_look() says whether it would ask
u.accept()                          // they chose to update, while u.state is .Offered
u.close(restart)                    // the window is gone, their work is saved
```

`u.state` is `Quiet`, `Offered`, `Loading`, `Ready`, `Failed` or `Back`. Show nothing for `Quiet`. In `Ready`, offer **Restart now** and call `close(true, with)` after the window closed, where `with` is the file that was open. After an ordinary quit, `close(false)`, the version goes in when the person next opens the app. `Back` comes once, after a version that did not open. Show `words()` then. Start `step` again soon while `Loading`, because it does a small part of the work each time.

After `Failed`, `accept` tries again. `forget()` gives up a version that is ready, so that `close` leaves the app as it is: call it when the person's work isn't saved or another window still runs from the same folder.

An app that needs more can say so:

- `open(home, notes, quiet)` keeps the time of the last check in `notes` instead of the usual folder. With `quiet` it never looks for a release by itself, for test runs.
- `takes_over(home, hold)` with `hold` leaves a version that `waits` for a later start, for instance while another window is open.

An app that uses this package needs `allow_ffi` for it, and provides `update.WinStart` and `update.MacStart`.

## What it promises

- By itself it asks at most once a day, only in a packaged app, and says nothing when there is no connection. The time of the last check is in `Aviary/<app>/update-check` in the person's application data folder.
- It asks GitHub for the public list of releases, as `aviary-updater`. It sends nothing about the person, their computer or their version.
- It only takes HTTPS addresses of GitHub and its file hosts. It checks each redirect before it follows it.
- It installs a file only when its SHA-256 is in `SHA256SUMS.txt`, no entry lands outside the app's folder, and the app, version and system inside are the expected ones. On a Mac the signature has to be whole too.
- The old version stays until the new one has drawn in its window. If the new one can't start, crashes before that, is ended or is refused by the system, the old one comes back, opens with the person's file and says so. That version is not offered again. A later one is.
- A slow first start is no failure. A new program has ten minutes to open its window. Nor is quitting at once.
- Any failure leaves the old version working. It replaces only the parts that the new version brings, so other files in the folder stay.

The checksum comes from the same release as the file. It catches damage, not someone who controls the repository.

## How

Downloads run in the system's own `curl`, because Blood's TLS is not meant for production yet. A download lives in `.update` in the app's folder on Windows, and in `.<Name>-update` beside the app on a Mac. There the new version is unpacked and then swapped in by renaming. The first start after one that worked clears it.

The old program does the swap, either before a restart or at the start after the person quit:

1. It runs the new program once with `--take-over try`. That ends at once, before anything else in `main`. A program that can't run on this computer never gets further.
2. It swaps the parts in. The program goes last.
3. The old program, now in the side folder, starts the new one and watches. The new one deletes the file `trial` once its window is open. If it ends before that, the parts go back and the old version starts.

On a Mac the start after a quit goes on as the new program in the same process, because Finder hands the document to open to that process. If the new version then fails, the old one opens without that document.

The files in the side folder say how far things are, so every later start can go on from there. They are listed in `trial.blood`. After a power cut during step 2 the parts go back. After one during step 3 the new version gets one more start, and if that fails too, the next one brings the old version back.

Starling keeps everything but its programs in `_internal`, because its first version, written in Python, accepts no other names in a download. When `home` ends in `_internal/`, the entries of that folder are replaced one by one, since Windows won't move a folder while a library in it is in use. A helper program that still runs is moved out of the way, and a later start deletes it.

On Windows, a second window of the old version can hold files that have to move. Then nothing is replaced, and the version is fetched again another day.

A copy whose folder can't be changed never looks for a release, because it could not put one in: an app that runs from its disk image or from the hidden copy macOS makes of a download, and one in a folder this account may not change. `news()` then says what helps, and `can_look()` is false. The check in `room.blood` asks the system for the right and writes nothing.

A copy from the Windows installer has a list of its files in `Aviary/setup/<app>`. When that list names this copy, the updater starts the uninstaller beside it with `--refresh` after an update. That keeps the version in Windows Settings right and lets uninstalling remove new files. See [tools/setup](../../tools/setup/README.md).

## Try it

`AVIARY_UPDATE_URL` replaces the address of the release list. It has to be the full address. With it set, plain HTTP to this computer is allowed too and the once-a-day limit is off. The tests start a small server of their own: `./nest test update`.

To prove an update of a real package, build it under a higher version and run `blood run tools/release-proof -- dist/<Name>-<version>-<system>.zip`. It prints the setting to start the earlier version with.

To prove the way back, offer a version whose program answers `--take-over try` with success and then fails. On a Mac that can be a shell script, signed again with `codesign --force --sign -`.
