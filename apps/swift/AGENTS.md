# Swift

The video editor, in Blood. Run everything from the top folder through `./nest`.

| To | Run |
| --- | --- |
| Check types and rules | `./nest check swift` |
| Test | `./nest test swift` |
| Start | `./nest run swift -- clip.mp4` |
| Photograph the window | `./nest verify swift` |
| Try the system's movie services alone | `blood run tools/reel-proof` |
| Package | `./nest package swift` |

To prove a change in the window, use the [verify-swift](../../.agents/skills/verify-swift/SKILL.md) skill.

| File | Holds |
| --- | --- |
| `model.blood` | The movie: clips, sounds and every edit to them. Its names are the names in project files |
| `app.blood` | The state, and `App.act`, which every click, key and menu row goes through |
| `menus.blood` | The one list of menus. It feeds the Windows bar, the Mac's menu bar and every shortcut |
| `words.blood`, `texts.blood`, `fonts.blood` | The texts over the movie, writing and dragging them, and finding this computer's fonts |
| `timeline.blood`, `scroll.blood` | What a press and a drag do on the timeline, and everything that scrolls or zooms it |
| `joins.blood`, `joining.blood` | Transitions: which there are and where they lie in the movie, and adding and changing them |
| `plan.blood`, `panel.blood` | Where everything goes, for every window size, and what each tab of the sidebar holds |
| `draw.blood`, `sidebar.blood`, `lanes.blood`, `sheets.blood`, `film.blood` | Drawing only. `film.blood` paints the timeline as one picture |
| `start.blood` | The first screen: New project, Open project, and the recent ones |
| `drafts.blood` | Unsaved work: one draft for what is open, and older ones put aside |
| `crop.blood`, `retouch.blood` | The crop view, and what Auto, styles, copying and the resets do |
| `picture.blood`, `mix.blood`, `type.blood`, `sound.blood` | One movie frame, two of them in a transition, the texts, and the sound. Preview and export both use them |
| `load.blood`, `read.blood` | Looking inside files, and reading pictures from them |
| `play.blood`, `make.blood` | Playing the movie, and writing it |
| `paint.blood` | Makes the sample |
| `main.blood` | Command-line options, helpers and the main loop |

`packages/reel` asks Windows and macOS to read, write and play. No other file in the app may. `packages/darkroom` holds the math of light, color, detail, looks and crop. Kestrel uses it too.

## Keep in mind

- The preview and the exported movie must match. Change how a frame looks or sounds in `picture.blood`, `mix.blood`, `type.blood` or `sound.blood`, never in `play.blood` or `make.blood`.
- Pictures follow the sound that people have heard, not the sound that was handed over. With no speaker, a timer takes its place.
- Do not rename a field in `model.blood`. Saved projects would lose it.
- A project with an edit that version 2.0.0 does not know is written as `Sealed`, which that version refuses to open. A plain file would open there and lose the edit at the next save. When you add such an edit, add it to `Project.era`, with a number that the versions before it refuse.
- A text has its own time. It stays there when the clips beneath it move or go away. Titles of versions before 2.2 become texts when a file is read, in `Project.lift_titles`, and must look as they did.
- A transition is kept in the clip that it brings in. Ask `Project.joint` for it and `Project.dressed` for a clip as the movie shows it, never the fields themselves: they give way to short clips and to each other. `Project.mix` says which two clips are in the picture.
- What people see calls them styles. The code and the project files say `look`, and keep doing so.
- A change in `packages/darkroom` changes Kestrel too. A photo at its own size must match Kestrel's export byte for byte, which `edit_tests.blood` checks.
- Work on a picture's neighbors costs the most. While playing, `play.blood` leaves out denoise, clarity and sharpness when a picture takes longer than 27 ms, and the window says so. An export never does.
- `App.act` changes state only. Work on files, windows and helpers waits in `jobs` for `main.blood`.
- `on_input_masked`, `on_drag` and the `describe` calls attach to the node that closed last. Put them after the container, not inside it. Inside, nothing fails and nothing answers either.
- A new area that takes clicks needs a case in `pointer_tests.blood`.
- Windows versions disagree about files with a trimmed or late beginning. `packages/reel/edits.blood` says what is true. A picture one place off may show on some computers only, so keep its test files in `packages/reel/proof` when you change this.
- Every media call on the Mac runs in its own autorelease pool, and anything kept is retained.
- Make test media in the test. The small files in `packages/reel/proof` are generated too. Do not add downloaded films, photos or music.
- Report Windows and Mac results separately. Never claim one from the other.
