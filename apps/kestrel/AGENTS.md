# Kestrel

The photo editor, in Blood. Run everything from the top folder through `./nest`.

| To | Run |
| --- | --- |
| Check types and rules | `./nest check kestrel` |
| Test | `./nest test kestrel` |
| Start | `./nest run kestrel -- photo.jpg` |
| Photograph the window | `./nest verify kestrel` |
| Package | `./nest package kestrel` |

To prove a change in the window, use the [verify-kestrel](../../.agents/skills/verify-kestrel/SKILL.md) skill.

| File | Holds |
| --- | --- |
| `app.blood` | The state, and `App.act`, which every click, key and menu row goes through |
| `menus.blood` | The one list of menus. It feeds the Windows bar, the Mac's menu bar and every shortcut |
| `plan.blood` | Where everything goes, for every window size |
| `draw.blood`, `sheets.blood` | Drawing only. Sheets are the photo board, the Export window and questions |
| `render.blood` | Turns the edits into the pictures on screen. The math is in `packages/darkroom` |
| `files.blood`, `save.blood` | Reading and writing photos |
| `work.blood` | The helpers that do slow work off the window's thread |
| `main.blood` | Command-line options and the main loop |

## Keep in mind

- `on_input_masked`, `on_drag` and the `describe` calls attach to the node that closed last. Put them after the container, not inside it.
- A handler must be there before the pointer arrives. One that appears together with an open menu misses the first move.
- Text drawn over a button hides pointer moves from it. Draw the text first.
- Never block the main loop. Slow work goes through `hand_out` to a helper, and its result comes back through `hear`.
- Add an action to `menus.blood` first. A control without a menu row can't be found, and `--do` can't reach it.
- A change in `packages/darkroom` changes Swift too. Exports must stay byte for byte the same unless the change is meant to be seen.
- New drawing goes in `packages/shell` as soon as a second app needs it.
- Report Windows and Mac results separately. Never claim one from the other.
