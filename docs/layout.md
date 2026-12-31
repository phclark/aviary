# Where things live

| Path | Holds |
| --- | --- |
| `apps/<name>` | One app. Only its own tools, documents and drawing |
| `packages/shell` | The shared look: glass, text, buttons, sliders, menus, icons |
| `packages/desk` | What the apps ask of Windows and macOS. `desk.blood` is the front, one file per system does the work |
| `packages/drop` | Windows helper library for files dropped on a window |
| `packages/update` | Finds, checks and installs new releases |
| `assets` | Fonts and icons every app ships |
| `tools` | The task runner, git hooks and packaging |
| `.agents` | Skills for coding agents, linked into `.claude` |

Code used by two apps belongs in `packages`. Kestrel and Swift use only Blood, its first-party packages and what the system provides. Starling still runs on Python until its Blood version matches it.
