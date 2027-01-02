# Where things live

| Path | Holds |
| --- | --- |
| `apps/<name>` | One app. Only its own tools, documents and drawing |
| `packages/shell` | The shared look: glass, text, buttons, sliders, menus, icons |
| `packages/darkroom` | Picture editing that Kestrel and Swift share: light, color, detail, looks, crop and size |
| `packages/desk` | What the apps ask of Windows and macOS. `desk.blood` is the front, one file per system does the work |
| `packages/drop` | Windows helper library for files dropped on a window |
| `packages/reel` | Reads, writes and plays movies and sound through Windows and macOS |
| `packages/agent` | Lets assistants work in an open window through the Model Context Protocol |
| `packages/jacks` | Sound devices and MIDI ports through Windows and macOS, and what keeps several of them in step |
| `packages/guests` | VST3 plug-ins, each in a process of its own |
| `packages/tone` | How instruments and effects describe their controls, and the [contract](../packages/tone/README.md) they keep |
| `packages/strings` | Guitars, basses, mandolin, banjo and violin as [physical models](../packages/strings/README.md), for Starling |
| `packages/winds` | Trumpet, trombone, horn, tuba and saxophones as [physical models](../packages/winds/README.md), for Starling |
| `packages/synth` | Starling's [synthesizer](../packages/synth/README.md): oscillators, filters, modulation, arpeggiator and its sounds |
| `packages/effects` | Starling's [effects](../packages/effects/README.md), their presets and chains |
| `packages/drummer` | A modeled drum kit for Starling, and a drummer who plays it by a few settings |
| `packages/update` | Finds, checks and installs new releases |
| `assets` | Fonts and icons every app ships |
| `tools/nest` | The task runner: checks, tests, builds and packages. Start it with `./nest` |
| `tools/setup` | The Windows installer and uninstaller of every app |
| `tools/hooks` | Git hooks |
| `tools/release-proof` | Offers a packaged app as a newer release on this computer, to prove an update before it is out |
| `tools/jack-proof`, `tools/reel-proof` | Small programs that show what sound devices and movie files do on this computer |
| `tools/synth-proof` | Renders the synthesizer to memory and files and measures it. It never plays |
| `tools/listen` | Writes what the effects and the drummer sound like into files, and times them. Plays nothing |
| `tools/guest-proof`, `tools/guest-file` | Runs plug-ins the way Starling does, and a plug-in that misbehaves when asked |
| `tools/strings-proof` | Renders the string instruments to sound files and measures their speed |
| `tools/winds-proof` | Renders the wind instruments to sound files and measures pitch, tone and speed |
| `docs` | This page and the [design](design.md) |
| `.agents` | Skills for coding agents. `./nest setup` links them into `.claude` |
| `.github/workflows` | Builds after every change on `main`, and releases |

Code used by two apps belongs in `packages`. Everything uses only Blood, its first-party packages and what the system provides.
