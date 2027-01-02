# Kestrel

A photo editor for Windows 10 and later and Apple Silicon Macs. It is written in Blood and uses only Blood, its first-party packages and what the system provides. The download is about 2.5 MB.

- Open JPEG, PNG, WebP, HEIC, TIFF, camera raw and more. Drop photos or a folder on the window, or use **File**.
- Adjust light, color and detail with sliders, or click a number and type it. Or start from a style: Honey, Pine, Coast, Dusk or Silver.
- Crop, turn, flip and resize. Straighten a crooked photo with a slider, or draw a line along an edge that should be straight. Scroll to zoom, drag to move, double-click to jump between fit and close up.
- Press G to see every open photo at once, and edit or export several together.
- Export as JPEG, PNG, WebP, HEIC, TIFF, BMP, GIF, PDF, TGA, ICO or QOI. The Export window shows the real result and its size first.

Every action is in the menus with its key. Your original files are never changed.

## What it can't do

- Which camera raw files open depends on the codecs your system has. AVIF, JPEG 2000 and JPEG XL files open only where the system reads them, and Kestrel can't write them.
- JPEGs are never progressive, and WebP is always lossless.

## Install

Get the newest version under [Releases](https://github.com/phclark/aviary/releases). On Windows, open the `-setup.exe` file. It installs for your account, without an administrator, and you can remove it in Windows Settings under Apps. On a Mac, open the `.dmg` file and drag the app to Applications. To do without an installer, unpack the zip anywhere.

## Updates

A downloaded Kestrel asks GitHub for a newer release at most once a day. It checks the download against the published SHA-256, unpacks it beside the app and puts it in when you choose **Restart now** or next open Kestrel. If the new version doesn't open on your computer, the one you had comes back and says so. Nothing else is sent. A copy built from source never checks.

The apps are not signed by a registered developer, so Windows SmartScreen and macOS Gatekeeper warn the first time. On Windows, choose **More info**, then **Run anyway**. On a Mac, open **System Settings → Privacy & Security** and choose **Open Anyway**.

## Build

From the top folder, on Windows with Git and [LLVM](https://releases.llvm.org) 16 or newer, or on a Mac with Apple's command line tools:

```sh
./nest setup
./nest run kestrel
```

`./nest package kestrel` writes the installer and the zip to `dist`.
