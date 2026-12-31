"""Render Starling's vector mark at native launcher resolutions."""

import sys
from pathlib import Path

import wx
from PIL import Image

from .controls import app_icon


def bundle_icon(out):
    _app = wx.App(False)  # Keep wx alive through icon conversion.
    app_icon(1024).SaveFile(str(out / "app.png"), wx.BITMAP_TYPE_PNG)
    with Image.open(out / "app.png") as icon:
        icon.save(
            out / "app.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)]
        )
        icon.save(out / "app.icns")


if __name__ == "__main__":
    bundle_icon(Path(sys.argv[1]))
