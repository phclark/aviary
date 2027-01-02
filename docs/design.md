# Design

This is the shared design of the Blood apps. Each app has its own bird, accent color and tools. Someone who knows one app should find the library, undo, compare, export and the detailed controls in the next one at once.

The parts live in `packages/shell`: glass, text, buttons, sliders, menus and icons. Use them before you draw something new.

## The window

- Show the work in its true proportions and keep the middle free. Fill unused space with a dim, blurred copy of the same picture. What the window shows around the work never reaches an exported file.
- Upper left: the bird, the name and the menu. Upper right: the library, such as **All photos**, then compare (in Starling a row of the Play menu), undo, redo and an outlined export button that names what it exports, such as **Export photo**. They sit on a short dark fade. On a Mac the empty part of this header is the title bar: a double click does what System Settings says, and a drag moves the window. While the controls are hidden, the top 28 points still do. A drag on a button never moves the window.
- Left: a narrow rail with one line icon for each tool. Each has a hint and can be reached with the keyboard. The chosen tool sits on a patch of the accent color. A tool that acts at once, such as Auto, does not open a panel too. A thin line separates groups of tools, such as shape from light and color.
- Swift has no rail and no quick slider. The button for the sidebar is beside the library, and compare is in the View menu. Everything for the selected clip, sound or text is in one **sidebar** on the right, with tabs (`shell.tabs`) when there is more than one page. Use this form when people choose things in the work itself, such as on a timeline. Show only what applies to the selection. The sidebar stays open during play, and the picture is fitted beside it. While nothing is open there is none.
- Right, in an app with a rail: one panel with details. Opening it does not move the work. What can scroll, such as a song, scrolls past its end by the panel's width while it is open, so that everything can be brought out from beneath it. Its top holds an icon, a title, a reset for this panel and a close button. Put the most used controls first. In a long panel, one group is open at a time.
- Bottom: a tray for things that need width, such as a timeline or a row of styles. It takes its space before the panel does. The quick slider hides when the panel already has that control.
- Text fields, exact crop edges and long export settings may take space of their own.

## Sizes

In points, before the display's scale. The smallest window is 780 × 500.

| Part | Normal | Compact |
| --- | --- | --- |
| Header | 62 high | 52 high |
| Tool rail | 56 wide, 18 from the left | 48 wide, 10 from the left |
| Space from tool to tool | 48 | 44, less when it is short |
| Panel | 244 wide, 22 from the right | 224 wide, 12 from the right |
| Swift's sidebar | 244 wide, 18 from the right | 224 wide, 12 from the right |
| Panel title | 46 high | 46 high |
| Group title, slider row | 42 each | 34 and 35 |
| Quick slider | 304 × 54 | 254 × 54 |

Compact starts below 930 wide or 520 high. Rows are shorter when the panel has less than 605 to end in. Let a panel scroll. Do not shrink the whole interface to fit.

## Glass and type

- Glass is a blurred, smaller copy of the work, never of the interface, under 74% graphite `#101316`. It has a thin light edge, a faint reflection at the top, a soft shadow and corners of 18 to 19. Work that is mostly dark and thin, such as a song, runs on beneath every pane, and its clips shine through as soft light. Make a pane again only when what lies behind it has changed.
- Type is Manrope: 19 for the app's name, 16 for panel titles, 14 for groups, 13 for names and values, 11 to 12 for small readings. Values line up on the right.
- Icons are Lucide, 24 in the rail, where their lines fall on whole pixels, and 16 to 18 elsewhere. Place them on whole points. Half a point makes them fuzzy on an ordinary screen.
- One accent color marks what is chosen, active slider tracks, values and selection edges. Slider handles are white. Show what is active by shape too, not by color alone.
- Labels stay readable over a bright sky and over a night scene.

## Behavior

- One drag is one undo step. A slider also takes a double-click to reset and arrow keys, and shows its value as it moves.
- The value beside a slider can be typed as well (`shell.number`). It looks like plain text until it is pointed at. A click opens it as a field with the number selected. Enter, Tab and a click anywhere else keep what was typed as one undo step, and Escape leaves the value alone. Units are optional, and a number past a limit becomes the limit.
- A double click counts within the time set in the system and 6 points. Ask `shell.Taps`, not the toolkit's own count, which is too quick for most hands.
- Something wide that scrolls, such as a timeline, scrolls from every place on it. The wheel goes along it, and zooms at the pointer with Ctrl or Command. A drag on its ruler or with the middle button moves it, a click on the ruler goes there, and a slim bar shows when there is more. It keeps scrolling while it plays. A place with this much to say has a note of several lines (`shell.guide_at`).
- A choice between ways to look, such as a style or a transition, is a small picture of each, made from the person's own work. If it moves, only the one under the pointer does.
- Closing a panel keeps the changes. A change to one setting leaves the others alone.
- I shows or hides details, Escape closes, H shows the work alone and Tab moves between controls. A click on the work brings hidden controls back. It never hides them.
- Pointing at, focusing and disabling a control each look different.
- Resting the pointer on a button shows its name and its shortcut, written as the system writes it. The shortcut comes from the menu row that does the same, so it is never written twice. A button that already says what it does and has no shortcut needs no note. Notes are for buttons that are switched off as well. Use `shell.hint`, and draw `shell.tip` last.
- **About** is a row in the File menu, and on a Mac also in the menu with the app's name. Draw it with `shell.about`. It shows the version, the system it was made for, updates with a way to check now, the page on GitHub and the licenses. The version comes from the packaged app, so never write it in a second place. While the card is open, nothing behind it takes a click or a key.
- The person's original file is never changed. Export makes a new file from the full-size original.

## Look at it

Check the real window, with real work open, at 1376 × 862, 810 × 565 and 780 × 500, with a bright, a dark and a tall picture. The panel must clear the tray, hidden rows must not take clicks, and the work must stay still when a panel opens. Try undo, redo and one real export. Do this on each system.
