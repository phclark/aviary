# Starling feature map

Each file says what a feature is, how a person reaches it, how to drive it and what proves it. Update the file when the feature changes.

## Before every recipe

- Launch with a new profile folder, as in [the skill](../SKILL.md#launch), and require `Errors: none` from `doctor`.
- In the recipes, `drive ACTION …` stands for `python -m starling.tests.drive ACTION .work/verify/profile …`.
- Work from `apps/starling`. Keep names exactly as written.
- Never press Play, Record or Live. They can open real audio devices.

## Reporting

- Name the feature, the way in and the system you ran on with every piece of proof.
- Report a path that you could not reach, with the command and the reason. Do not count it as checked through another path.

## Features

- [Open an example song](./example-songs.md) covers the start screen and the menu.
- [Edit and undo](./edit-and-undo.md) covers mute, a new track, undo and redo.
- [Save and reopen](./save-and-reopen.md) covers saving under a new name and opening the file again.
- [Edit through an agent](./agent.md) covers the local MCP connection to an open song.
- [Update](./update.md) covers the offer, the download, the restart and what happens when it goes wrong.
