# Update

The packaged app gets a newer release by itself and installs it on quit.

## Sub-features

- `update-quiet` downloads and checks in the background. A failure says nothing and changes nothing.
- `update-restart` offers **Restart now** and **Later**.
- `update-on-quit` installs after **Later** once the app closes.

## How to get to it (user POV)

- Start a downloaded Kestrel when a newer release exists. A note appears at the top once the new version is ready.

## Driving it with a local release

1. `./nest package kestrel`, and unpack the ZIP from `dist` into a new folder under `$P`.
2. `./nest version kestrel 9.9.9`, package again, and set the old number back the same way.
3. `blood run tools/release-proof -- dist/Kestrel-9.9.9-windows-x64.zip`, or the `macos-arm64` file on a Mac. It prints a setting and keeps running. With `--wrong-sum` or `--cut` the download has to be refused.
4. Start the unpacked copy with that setting. Within a few seconds the note appears.
5. Choose **Restart now**. The window closes and opens again, and `assets/release.json` in the unpacked copy holds the higher number. No other folder is left beside it.

The rules behind it are tested by `./nest test update`: wrong checksums, unsafe names, broken downloads and a swap cut off halfway.

## Gotchas

- Unsaved edits bring up a question first. Keeping them cancels the restart, and the update waits for the next quit.
- The run leaves a small note in `Aviary/kestrel` in the local application data folder. Remove it, or a real copy on this computer waits a day before it looks for updates.
- Only a Mac can prove the Mac's way of swapping an app.
