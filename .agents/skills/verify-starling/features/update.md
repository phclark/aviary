# Update

The packaged app offers a newer release, downloads it when asked and restarts into it with the same song.

## Sub-features

- `update-offer` shows the new version, and never downloads by itself.
- `update-install` downloads, checks, swaps and restarts.
- `update-refused` keeps this version when a download is damaged or cut short.
- `update-next-start` installs after quitting, when Starling is opened again without options and no other window is open.
- `update-back` brings this version back with the same song when the new one fails, says so in the panel once, and never offers that one again.
- `update-waits` needs a saved song, no recording and no other window.
- `update-first` is the step from version 0.1.0, which has an updater of its own.

## How to get to it (user POV)

- Start a downloaded Starling when a newer release exists. The **Update** panel opens, or a message points to **View** if the person is busy.

## Driving it with a local release

1. `./nest package starling`, and unpack the ZIP from `dist` into a new folder under `$P`.
2. `./nest version starling 9.9.9`, package again, and set the old number back the same way.
3. `blood run tools/release-proof -- dist/Starling-9.9.9-windows-x64.zip`, or the `macos-arm64` file on a Mac. It prints a setting and keeps running.
4. Start the unpacked copy with that setting, `STARLING_TEST_PROFILE` set to a new folder, and a saved song as its argument. The panel appears.
5. Press **Download update**, then **Restart to update**. The steps `Download` and `Restart` of `--do` do the same: `--sim --do "Wait 4000;Download;Wait 8000;Restart"`.
6. The window closes and opens again with the same song, and `assets/release.json` holds the higher number. After the next start no `.update` folder is left.

Repeat it with `--wrong-sum` and with `--cut` in step 3. The panel says why, and this version stays.

To prove the way back, replace `Starling.exe` in the 9.9.9 ZIP by a program that ends at once, such as `whoami.exe`, before step 3. After **Restart to update** this version opens again with the same song, and the panel says that 9.9.9 did not open on this computer.

For the step from 0.1.0, take its ZIP from the releases page instead of step 1. It must also clear away `Starling (previous)` and `.starling-update-…` within a minute.

The rules behind it are tested by `./nest test update starling`.

## Gotchas

- A covered window may show an old picture on Windows. Take the picture with the step `Shot`.
- Close the helper's clients on a Mac before you look for leftovers. On Windows a helper that still runs is moved aside, and the next start deletes it.
- Only a Mac can prove the Mac's way of swapping an app.
