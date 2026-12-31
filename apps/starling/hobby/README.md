# Starling's desktop components

Starling is the only user of this folder. Kestrel and Swift use [packages/shell](../../../packages/shell) instead. Read [DESIGN.md](DESIGN.md) before you change how something looks.

| Part | What it does |
| --- | --- |
| [media](media) | Blood code that lays out the header, the tool rail and the stage. [starling/studio](../starling/studio/main.blood) adds Starling's own tools |
| [engine.py](engine.py) | Loads the built library and asks it for a layout |
| [focus.py](focus.py) | The window: drawing, clicks, drags, keyboard and hints |
| [glass.py](glass.py) | Smoked glass, sliders and the details panel |
| [controls.py](controls.py) | Fonts, icons, text and native inputs |
| [icon.py](icon.py) | Renders the launcher icon for packaging |

Fonts and icons come from the repository's [assets](../../../assets). The package gets its own copy of them.

During drawing, call `scene` with a preview before you draw on top of it. Register custom actions with `surface.hit` or `surface.range_control`. Call `refresh` after a change and `finish` at the end of a gesture, so that one gesture is one undo step. Keep widget and bitmap changes on the main thread.
