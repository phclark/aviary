# update

Finds a new release of the app, downloads and checks it in the background and installs it when the person quits.

```blood
let u = update.Updater.open(home)   // the first thing in main. home holds `assets` and ends with /
if u.step() { redraw() }            // every turn of the main loop, also while nothing else happens
u.words()                           // one line for the person, or nothing
u.news()                            // always one line, for the About card
u.look()                            // they want to know now. u.can_look() says whether it would ask
u.accept()                          // they chose to update, while u.state is .Offered
u.close(restart)                    // the window is gone, their work is saved
```

`u.state` is `Quiet`, `Offered`, `Loading`, `Ready` or `Failed`. Show nothing for `Quiet`. In `Ready`, offer **Restart now** and call `close(true)` after the window closed. An ordinary quit calls `close(false)`, which installs it too. Start `step` again soon while `Loading`, because it does a small part of the work each time.

After `Failed`, `accept` tries again. `forget()` gives up a version that is ready, so that `close` leaves the app as it is: call it when the person's work isn't saved or another window still runs from the same folder.

An app that needs more can say so:

- `open(home, notes, quiet)` keeps the time of the last check in `notes` instead of the usual folder. With `quiet` it never looks for a release by itself, for test runs.
- `close(restart, with)` starts the new version with the words in `with`, such as the song that was open.

`open` also puts back the old version when a swap was cut short, so call it before anything reads `assets`.

## What it promises

- By itself it asks at most once a day, only in a packaged app, and says nothing when there is no connection. The time of the last check is in `Aviary/<app>/update-check` in the person's application data folder.
- It asks GitHub for the public list of releases, as `aviary-updater`. It sends nothing about the person, their computer or their version.
- It only takes HTTPS addresses of GitHub and its file hosts. It checks each redirect before it follows it.
- It installs a file only when its SHA-256 is in `SHA256SUMS.txt`, no entry lands outside the app's folder, and the app, version and system inside are the expected ones. On a Mac the signature has to be whole too.
- Any failure leaves the old version working. It replaces only the parts that the new version brings, so other files in the folder stay.

The checksum comes from the same release as the file. It catches damage, not someone who controls the repository.

## How

Downloads run in the system's own `curl`, because Blood's TLS is not meant for production yet. A download lives in `.update` in the app's folder on Windows, and in `.<Name>-update` beside the app on a Mac. There the new version is unpacked and then swapped in by renaming. The next start clears it.

Starling keeps everything but its programs in `_internal`, because its first version, written in Python, accepts no other names in a download. When `home` ends in `_internal/`, the entries of that folder are replaced one by one, since Windows won't move a folder while a library in it is in use. A helper program that still runs is moved out of the way, and a later start deletes it.

Two cases need a new start of the app: after a crash in the middle of a swap, the first start puts the old version back and the second can update again. If the person has no right to change the folder, the app says so and names the page with the download.

A copy from the Windows installer has a list of its files in `Aviary/setup/<app>`. When that list names this copy, the updater starts the uninstaller beside it with `--refresh` after an update. That keeps the version in Windows Settings right and lets uninstalling remove new files. See [tools/setup](../../tools/setup/README.md).

## Try it

`AVIARY_UPDATE_URL` replaces the address of the release list. It has to be the full address. With it set, plain HTTP to this computer is allowed too and the once-a-day limit is off. The tests start a small server of their own: `./nest test update`.

To prove an update of a real package, build it under a higher version and run `blood run tools/release-proof -- dist/<Name>-<version>-<system>.zip`. It prints the setting to start the earlier version with.
