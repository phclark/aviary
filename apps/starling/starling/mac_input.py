"""Request microphone access only for an explicitly chosen input, on the UI side."""

import wx


def authorize(done):
    import AVFoundation as av

    device = av.AVCaptureDevice
    audio = av.AVMediaTypeAudio
    status = device.authorizationStatusForMediaType_(audio)
    if status == av.AVAuthorizationStatusNotDetermined:
        # AVFoundation completes on an arbitrary queue. wx owns all editor state.
        def complete(granted):
            if wx.GetApp():
                wx.CallAfter(done, bool(granted))

        device.requestAccessForMediaType_completionHandler_(audio, complete)
    else:
        done(status == av.AVAuthorizationStatusAuthorized)
