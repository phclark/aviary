"""Keep text measurement and drawing in sync on the Starling canvas."""

from functools import lru_cache

import wx


@lru_cache(maxsize=32)
def display_font(size, weight):
    if wx.Platform == "__WXMAC__":
        # wxMac fits the entire Manrope line into a pixel height. Restore its em.
        size = max(13, round(size * 1.4) + 1)
    else:
        # The shared graphics context already scales logical pixels for DPI.
        size = max(13, size + 1)
    if size <= 14 and weight == wx.FONTWEIGHT_BOLD:
        weight = wx.FONTWEIGHT_SEMIBOLD
    return wx.Font(
        size if wx.Platform == "__WXMAC__" else wx.Size(0, size),
        wx.FONTFAMILY_SWISS,
        wx.FONTSTYLE_NORMAL,
        weight,
        faceName="Manrope",
    )


def font_size(face):
    return (
        face.GetPointSize()
        if wx.Platform == "__WXMAC__"
        else face.GetPixelSize().height
    )


class CanvasGraphics:
    """Measure, truncate, align and draw with the same font for this frame."""

    def __init__(self, context):
        self.context = context

    def __getattr__(self, name):
        return getattr(self.context, name)

    def SetFont(self, font, color):
        self.context.SetFont(display_font(font_size(font), font.GetWeight()), color)
