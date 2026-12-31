"""Update the packaged Windows app from a local server and break it on purpose.

  python -m starling.tests.release_check dist/native/Starling

It copies the package to temporary folders, so the build stays as it was.
"""

import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from ctypes import byref
from ctypes import wintypes as w
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile

from starling import update
from starling.project import Song, save
from starling.tests.drive import Window, alive, owners, until, user
from starling.tests.fake_release import serve

NEW = "9.9.9"


def version(app):
    return (app / "_internal/VERSION").read_text().strip()


def pack(source, path, program=None):
    """Archive the package as another version, with another program if given."""
    with ZipFile(path, "w", ZIP_STORED) as archive:
        for file in source.rglob("*"):
            name = Path("Starling") / file.relative_to(source)
            if file.name == "VERSION" and file.parent.name == "_internal":
                archive.writestr(name.as_posix(), NEW + "\n")
            elif file.name == "Starling.exe" and program:
                archive.write(program, name)
            elif file.is_file():
                archive.write(file, name)
    return path


def opened(app):
    """Find the window of the copy that runs from this folder."""
    return until(lambda: next(iter(owners(app / "Starling.exe")), None), 60, "a window")


class Check:
    def __init__(self, folder, source, server=None):
        self.folder = folder
        self.app = folder / "Starling"
        shutil.copytree(source, self.app)
        self.profile = folder / "profile"
        self.song = folder / "Kept song.starling"
        save(self.song, Song("Kept song"), {})
        self.env = dict(os.environ, STARLING_TEST_PROFILE=str(self.profile))
        self.env.pop("AVIARY_UPDATE_URL", None)
        if server:
            self.env["AVIARY_UPDATE_URL"] = server.list
        self.server = server

    def start(self, app=None):
        program = (app or self.app) / "Starling.exe"
        subprocess.Popen([program, self.song], cwd=self.folder, env=self.env)
        return Window(opened(self.app), self.profile)

    def staging(self):
        return list(self.folder.glob(update.STAGING + "*"))

    def click_main_button(self, window):
        """Click where the Update panel draws its main button."""
        area = w.RECT()
        user.GetClientRect(window.canvas, byref(area))
        scale = user.GetDpiForWindow(window.frame) / 96
        width, height = area.right / scale, area.bottom / scale
        x = (width - 460) / 2 + 460 - 23 - 75
        y = 48 + (height - 48 - 196) / 2 + 160
        window.click(round(x * scale), round(y * scale))

    def accept(self, window):
        until(lambda: self.server.requests, 20, "the update check")
        time.sleep(1.5)
        window.shot(self.folder.parent / f"{self.folder.name}-offer.png")
        self.click_main_button(window)

    def restart(self, window):
        until(
            lambda: any(
                (s / "Starling").exists() and not list(s.glob("*.zip"))
                for s in self.staging()
            ),
            60,
            "the download",
        )
        time.sleep(0.5)
        window.shot(self.folder.parent / f"{self.folder.name}-ready.png")
        self.click_main_button(window)
        until(lambda: not alive(window.pid), 20, "the old version to quit")


def success(folder, source, good, bad):
    with serve(good) as server:
        check = Check(folder, source, server)
        window = check.start()
        check.accept(window)
        check.restart(window)
        until(lambda: check.app.exists() and version(check.app) == NEW, 30, "the swap")
        window = Window(opened(check.app), check.profile)
        assert window.title == "Kept song  ·  Starling", window.title
        until(lambda: not check.staging(), 30, "the helper to be removed")
        assert not (folder / "Starling (previous)").exists()
        window.close()
        listed = [p for p, _ in server.requests if "/repos/" in p]
        assert len(listed) == 1, listed
        assert {h["User-Agent"] for _, h in server.requests} == {"aviary-updater"}
    return "Update, restart with the same song and clean-up passed."


def wrong_checksum(folder, source, good, bad):
    with serve(good, digest="0" * 64) as server:
        check = Check(folder, source, server)
        window = check.start()
        check.accept(window)
        until(lambda: any(server.name in path for path, _ in server.requests))
        until(lambda: not check.staging(), 30, "the bad download to be removed")
        time.sleep(0.5)
        window.shot(folder.parent / f"{folder.name}-refused.png")
        assert alive(window.pid) and version(check.app) == update.VERSION
        window.close()
    return "A wrong checksum was refused and the app kept running."


def broken_version(folder, source, good, bad):
    with serve(bad) as server:
        check = Check(folder, source, server)
        window = check.start()
        check.accept(window)
        check.restart(window)
        window = Window(opened(check.app), check.profile)
        assert version(check.app) == update.VERSION
        assert window.title == "Kept song  ·  Starling", window.title
        time.sleep(1)
        window.shot(folder.parent / f"{folder.name}-returned.png")
        window.close()
    return "A new version that cannot start gave way to the old one."


def interrupted_swap(folder, source, good, bad):
    check = Check(folder, source)
    fresh = folder / (update.STAGING + "x") / "Starling"
    shutil.copytree(source, fresh)
    # End the process between the two renames, as a power cut would.
    code = """
import os, sys
from pathlib import Path
from starling import update
rename = Path.rename
def once(self, target):
    rename(self, target)
    os._exit(7)
Path.rename = once
update.swap(Path(sys.argv[1]), Path(sys.argv[2]))
"""
    result = subprocess.run(
        [sys.executable, "-c", code, check.app, fresh], cwd=Path.cwd(), check=False
    )
    aside = folder / "Starling (previous)"
    assert result.returncode == 7 and aside.exists() and not check.app.exists()
    check.env["AVIARY_UPDATE_URL"] = "http://127.0.0.1:9"
    window = check.start(aside)
    assert not aside.exists() and version(check.app) == update.VERSION
    assert window.title == "Kept song  ·  Starling", window.title
    window.close()
    return "After an interrupted swap the old copy moved itself back and opened."


def quiet_in_tests(folder, source, good, bad):
    check = Check(folder, source)
    window = check.start()
    time.sleep(3)
    window.close()
    assert not (check.profile / "update.json").exists()
    return "A test run without the test server never looked for a release."


def main(source, pictures=None):
    source = Path(source).resolve()
    with TemporaryDirectory(prefix="starling-update-", ignore_cleanup_errors=True) as d:
        root = Path(d)
        idle = Path(os.environ["SYSTEMROOT"]) / "System32/whoami.exe"
        good = pack(source, root / "good.zip")
        bad = pack(source, root / "bad.zip", idle)
        checks = (
            success,
            wrong_checksum,
            broken_version,
            interrupted_swap,
            quiet_in_tests,
        )
        with ThreadPoolExecutor(3) as pool:
            jobs = {}
            for check in checks:
                (root / check.__name__).mkdir()
                jobs[check.__name__] = pool.submit(
                    check, root / check.__name__, source, good, bad
                )
        failed = False
        for name, job in jobs.items():
            error = job.exception()
            failed |= error is not None
            print(f"{name}: {f'FAILED {error!r}' if error else job.result()}")
        if pictures:
            Path(pictures).mkdir(parents=True, exist_ok=True)
            for file in root.glob("*.png"):
                shutil.copy(file, pictures)
        if failed:
            raise SystemExit(1)


if __name__ == "__main__":
    main(*sys.argv[1:])
