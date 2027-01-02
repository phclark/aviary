# Swift

A video editor for Windows 10 and later and Apple Silicon Macs. It is written in Blood and uses only Blood, its first-party packages and what the system provides.

- Start a **New project**, or go on with one of the recent ones. Drop videos, photos or a folder on the window, or use **File**. **Try sample** makes six short films and a piece of music to play with.
- Drag a clip to reorder it. Drag an edge to trim it, or to keep a photo on screen for longer or shorter. Press S to split it at the playhead.
- Change speed and volume, and choose how many seconds a clip takes to fade in and to fade out. Photos have a duration instead of a speed. Speech and music keep their pitch at any speed.
- Press the small + between two clips to add a transition. There are 16, such as dissolves, wipes, pushes and a spin, and each is shown with your own clips. Set its duration, direction and softness, or use it on every join. The movie stays as long as it was, and the sound of both clips crosses over.
- Crop, straighten, turn or flip any video or photo. **Resize** sets its size and place in the frame, and makes the movie wide, portrait or square.
- Adjust light, color and detail, start from a style, or press U for automatic light and color. They are the tools of [Kestrel](../kestrel), and the same values give the same picture. Copy the adjustments of one clip to another, or to all of them.
- Add any number of texts. Each has its own row on the timeline, where you move and resize it like a clip. Drag it to a higher row to put it in front. Drag a text in the picture to place it and double-click it to type. Choose its font, size, color, bold, italic, underline, strikethrough, alignment and fades.
- Lay several sounds under the picture. Each has its own row, position, trim, volume and fade.
- Export an MP4 at 720p or 1080p. The Export window shows the length and an estimated size first.

Space plays, H hides the controls and B the sidebar. Every action is in the menus with its key. Click a number in the sidebar to type it. Your original files are never changed.

On the timeline, the wheel scrolls, and with Ctrl or Command it zooms at the pointer. Drag the ruler to move the timeline, or drag anywhere with the middle button. Click the ruler to go there, and drag the white handle to scrub.

## Projects

**File → Save Project** writes a small `.swiftproj` file. It refers to your videos, photos and sounds and does not hold copies, so keep those. If one has moved, Swift asks where it is. Projects from Vela (`.vela`) open too.

The first screen lists the last twenty projects you saved or opened. The list stays on this computer.

Older projects look and sound as they did. The title of a clip becomes a text on the new layer, at the same place and time. A text stays at its own time when the clips under it move.

Older versions say so when they can't open a project, and leave it as it is. Swift 2.1.0 can't open one with texts, with transitions, or with a fade in that differs from the fade out. Swift 2.0.0 also can't open one where a clip is cropped, straightened, adjusted, given a style or made smaller than the frame.

Swift also keeps a draft of unsaved work on this computer and offers it on the first screen. It is gone once you save the work, discard it or delete the draft.

## What it can't do

- A transition shows a little more of both clips than their trimmed parts. Where a file has nothing left, its last or first picture stands still. Trim a little off both ends to avoid that.
- There is one row of pictures. No picture in picture and no captions made for you.
- A text is one paragraph that wraps by itself. The fonts come from your computer. If a project names one you don't have, Swift says so and uses Manrope.
- Export makes H.264 and AAC in an MP4 at 30 frames per second, and nothing else.
- Which files open depends on your system. Windows reads MP4, MOV, MKV, WebM and AVI. A Mac does not read MKV, WebM, AVI or OGG.
- On a slow computer, a clip with denoise, clarity or sharpness may play without them. The window says so. They show when you pause, and the exported movie always has them.
- Photos wider or taller than 4096 pixels are made smaller before they are cropped.
- HDR video is not converted, so its colors can look flat. Use standard video.
- On Windows, the system's sound encoder makes the first hundredth of a second of every movie silent.

## Install

Get the newest version under [Releases](https://github.com/phclark/aviary/releases). On Windows, open the `-setup.exe` file. It installs for your account, without an administrator, and you can remove it in Windows Settings under Apps. On a Mac, open the `.dmg` file and drag the app to Applications. To do without an installer, unpack the zip anywhere.

## Updates

A downloaded Swift asks GitHub for a newer release at most once a day. It checks the download against the published SHA-256, unpacks it beside the app and puts it in when you choose **Restart now** or next open Swift. If the new version doesn't open on your computer, the one you had comes back and says so. Nothing else is sent. A copy built from source never checks.

The apps are not signed by a registered developer, so Windows SmartScreen and macOS Gatekeeper warn the first time. On Windows, choose **More info**, then **Run anyway**. On a Mac, open **System Settings → Privacy & Security** and choose **Open Anyway**.

## Build

From the top folder, on Windows with Git and [LLVM](https://releases.llvm.org) 16 or newer, or on a Mac with Apple's command line tools:

```sh
./nest setup
./nest run swift
```

`./nest package swift` writes the installer and the zip to `dist`.
