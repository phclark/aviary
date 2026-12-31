# Update

The packaged app offers a newer release, downloads it when asked and restarts into it with the same song.

## Sub-features

- `update-offer` shows the new version once a day at most.
- `update-install` downloads, checks, swaps and restarts.
- `update-checksum` refuses a download that does not match.
- `update-return` goes back to the old version when the new one cannot start.
- `update-interrupted` repairs a change that stopped halfway.
- `update-quiet` never looks for releases from source or in tests.

## How to get to it (user POV)

- Start the packaged app when a newer release exists. The **Update** panel opens by itself, or a message points to **More**.
- Choose **More → Update to Starling …**.

## Driving it with release_check

Preconditions: Windows, and a fresh package from `python -m starling.build --archive`.

- **Everything.** `python -m starling.tests.release_check dist/native/Starling .work/verify/proof/update` takes about 25 seconds and prints one line for each of the five cases. None says `FAILED`.
- **Proof.** Look at `success-offer.png`, `wrong_checksum-refused.png` and `broken_version-returned.png` in `.work/verify/proof/update`. They show the offer, the refusal and the explanation.
- **The rules behind it.** `python -m pytest -q starling/tests/test_update.py`.

## Gotchas

- The check clicks where the panel draws its main button. If you move that button in `starling/updating.py`, change `click_main_button` too.
- `AVIARY_UPDATE_URL` only accepts an address on this computer. It cannot point a real copy at another server.
- A new version that shows an error box goes back to the old one only after someone closes the box.
- The Mac path uses `open`, `codesign` and links inside the app. Only a Mac can prove it.
