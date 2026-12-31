"""Offer a newer version in the window and restart into it on request."""

import os
import subprocess
import sys
from threading import Thread

import wx

from hobby.controls import ROOT

from . import update
from .agent.wire import directory, start_request
from .art import DIM, TEXT, VIOLET, button

NOTICES = ROOT.parent / "licenses"


class Updating:
    def look_for_update(self, failed=False):
        def run():
            release = update.check(self.root)
            if release:
                wx.CallAfter(self.offer_update, release)
            update.tidy(update.installed())

        if failed:
            self.update_state = (
                "The update did not install. This is still the earlier version."
            )
            self.show_panel("Update")
        Thread(target=run, name="Starling update", daemon=True).start()

    def offer_update(self, release):
        if self.closed:
            return
        self.release = release
        if self.panel or self.busy() or self.audio.playing or self.keyboard:
            self.notify(f"Starling {release.version} is available · See More")
        else:
            self.show_panel("Update")

    def update_items(self):
        items = [
            (f"About Starling {update.VERSION} and its licenses", self.show_licenses)
        ]
        if self.release:
            items.insert(
                0,
                (
                    f"Update to Starling {self.release.version}…",
                    lambda: self.show_panel("Update"),
                ),
            )
        return items

    def show_licenses(self):
        path = NOTICES / "README.txt"
        if sys.platform == "win32":
            os.startfile(path)
        else:
            subprocess.Popen(["/usr/bin/open", path])

    def download_update(self):
        if self.update_state.startswith("Downloading"):
            return
        self.update_state = "Downloading…"
        self.refresh()
        shown = 0

        def progress(fraction):
            nonlocal shown
            percent = int(fraction * 100)
            if percent > shown:
                shown = percent
                wx.CallAfter(self.update_progress, f"Downloading…  {percent}%")

        def run():
            try:
                fresh = update.prepare(self.release, update.installed(), progress)
            except update.UpdateError as exc:
                wx.CallAfter(self.update_progress, str(exc))
            else:
                wx.CallAfter(self.update_ready, fresh)

        Thread(target=run, name="Starling download", daemon=True).start()

    def update_progress(self, text):
        if not self.closed:
            self.update_state = text
            self.refresh()

    def update_ready(self, fresh):
        self.update_copy = fresh
        self.update_progress("Ready to install.")

    def other_windows(self):
        """Another window runs from the folder that the update replaces."""
        own = self.agent.endpoint if self.agent else None
        for path in (self.agent_dir or directory()).glob("starling-*.json"):
            if path == own:
                continue
            try:
                start_request(path, None, 1).result(timeout=1)
                return True
            except (FileNotFoundError, ConnectionRefusedError):
                continue
            except Exception:  # noqa: BLE001 - busy, so it is still running
                return True
        return False

    def restart_update(self):
        if self.audio.recording:
            return self.notify("Stop recording first")
        if self.song != self.saved:
            return self.notify("Save your song first")
        if self.plugin_busy() or self.busy():
            return
        if self.other_windows():
            return self.notify("Close the other Starling windows first")
        self.update_state = "restart"
        self.Close()
        if not self.closed:
            self.update_progress("Ready to install.")

    def update_panel(self, s, left, top, end, bottom):
        text = f"This is Starling {update.VERSION}."
        if self.release:
            text = f"Starling {self.release.version} is available. " + text
        s.p.text(text, left, top + 22, 15, TEXT, False, width=end - left)
        status = self.update_state or "Your songs and settings stay as they are."
        s.p.text(status, left, top + 52, 13, DIM, False, False, width=end - left)
        y = bottom - 20
        if not self.release:
            button(
                s,
                "Open download page",
                end - 180,
                y,
                180,
                lambda: wx.LaunchDefaultBrowser(update.PAGE),
                "Open download page",
                outline=True,
            )
            return
        button(
            s,
            "What is new",
            left,
            y,
            120,
            lambda: wx.LaunchDefaultBrowser(self.release.page),
            "What is new",
            outline=True,
        )
        button(s, "Later", end - 238, y, 80, self.dismiss, "Later", outline=True)
        ready = self.update_copy is not None
        name = "Restart to update" if ready else "Download update"
        button(
            s,
            name,
            end - 150,
            y,
            150,
            self.restart_update if ready else self.download_update,
            name,
            on=True,
            enabled=not self.update_state.startswith("Downloading"),
            active_color=VIOLET,
        )
