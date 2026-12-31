# Smoked glass

This is the design contract that Starling's window follows. The family of apps grew from it. Each host supplies its bird, an accent, the work being edited and a small set of tools. People should be able to switch apps and immediately find the library, undo, comparison, export and the detailed controls.

## Composition

- Show the work at its true aspect ratio. Keep the center free. Use a dim, defocused extension of the same preview in unused space. Fit and actual size must never alter the exported frame.
- Put the small bird and wordmark at the upper left with library and overflow actions. Put comparison, undo, redo and the outlined export action at the upper right. Use the media noun in the export label. Keep this header over a short dark fade.
- Float a narrow tool rail on the left. The selected tool gets a translucent accent well. Use one recognizable line icon per action with a tooltip and a keyboard target. A direct action such as Split should never also open a panel.
- Float one inspector on the right. Leave the canvas geometry unchanged when it opens. In its header put the section icon and title, a scoped reset, and close. Keep its top edge stable when a group opens. Show the most useful controls first. Use exclusive groups for long lists and independent groups for short ones.
- A bottom tray is for content that benefits from horizontal space, such as a timeline or visual presets. Reserve its space before laying out the inspector. Keep the quick ruler hidden when the inspector supplies that control.
- Forms with text input, native pickers or a precise crop boundary may take their own space. Keep full-resolution export previews and long settings in a separate dialog. Glass is for in-context editing.

## Measurements

All numbers are device-independent pixels at normal desktop scale. The minimum supported client area is 780 × 500. Use the platform scale factor for raster assets and hit testing.

| Element | Regular | Compact |
| --- | --- | --- |
| Header | 62 high | 52 high |
| Tool rail | 56 wide, 18 from left | 48 wide, 10 from left |
| Tool pitch | 48 | 44, reduced to fit short stages |
| Inspector | 244 wide, 22 from right | 224 wide, 12 from right below 930 wide |
| Inspector title | 46 high | 46 high |
| Group header and slider row | 42 each | 34 and 35 |
| Quick ruler | 304 × 54 | 254 × 54 |

The rail switches at 930 wide or 520 high in the stage. The inspector uses shorter rows when the available bottom edge is below 605. Allow scrolling when needed. Do not shrink the whole UI to fit a small window.

## Materials and type

Use Manrope from the shared assets. Use 19 for the wordmark, 16 for inspector titles, 14 for group headings, 13 for slider names and values, and 11–12 for minor readouts. Align numeric values on the right. Use the bundled Lucide icons at 17–21. Keep the active state identifiable through shape as well as color.

The glass samples a blurred, downscaled copy of the current media only. The base tint is 74% graphite `#101316` over the sampled colors. Use a fine translucent white edge, a faint upper reflection, a soft dark shadow and an 18–19 radius. Keep white text crisp and darken the background behind it. Use one accent for selected controls, active slider tracks, numeric values and selection borders. Use neutral white handles. Keep labels, outlines and hit targets clear over bright skies and dark scenes. Do not include the interface, blurred margins or display-only shading in exported pixels.

## Interaction and review

The same slider supports drag, double-click reset and focused arrow keys. A drag records one undo step. Keep the value visible as it changes. Closing the panel retains changes. Use I to toggle details, Escape to dismiss, H to see the work alone and Tab to move among visible controls. Wheel and Page Up/Down scroll the active inspector. Hover, focus and disabled states must be distinguishable.

Review an actual populated native window at 1376 × 862, 810 × 565 and 780 × 500. Inspect a bright scene, a dark scene and a portrait asset. Verify the inspector clears the bottom tray, its invisible rows cannot intercept input, the canvas stays still on opening, and the controls can be hidden. Test undo, redo and a real export after editing. Check each platform separately.

See [the component guide](README.md) for the implementation.
