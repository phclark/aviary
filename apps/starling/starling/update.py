"""Find, check and install a newer Starling release.

The public GitHub release list is the only thing this reads. It sends nothing
about the person or the song. Everything here works without a window, and every
failure leaves the installed version in place.
"""

import hashlib
import json
import os
import platform
import re
import shutil
import ssl
import stat
import subprocess
import sys
import tempfile
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text(encoding="ascii").strip()
PLATFORM = {
    ("win32", "AMD64"): "windows-x64",
    ("darwin", "arm64"): "macos-arm64",
}.get((sys.platform, platform.machine()), "")
APP = "Starling.app" if sys.platform == "darwin" else "Starling"
# Everything a Windows package holds. The updater never moves or deletes a
# folder with anything else in it, such as a song saved next to the app.
MEMBERS = {"Starling.exe", "StarlingMCP.exe", "_internal"}
SHELL_FILES = {"desktop.ini", "thumbs.db"}

REPO = "phclark/aviary"
API = "https://api.github.com"
PAGE = f"https://github.com/{REPO}/releases"
DAY = 24 * 60 * 60
STAGING = ".starling-update-"
PREVIOUS = " (previous)"
HELPER = "helper.exe" if os.name == "nt" else "helper"
OPENED = "opened"
LIMIT = 2 * 1024**3


class UpdateError(Exception):
    """A failure whose text is fit to show in the window."""


@dataclass(frozen=True)
class Release:
    version: str
    name: str
    url: str
    sums: str
    size: int

    @property
    def page(self):
        return f"{PAGE}/tag/starling-v{self.version}"


def local_list():
    """A local address for the list of releases from AVIARY_UPDATE_URL, for tests only."""
    url = os.environ.get("AVIARY_UPDATE_URL", "")
    return url if urlsplit(url).hostname in ("127.0.0.1", "localhost") else ""


def local_server():
    """The server that holds the local list, without a path."""
    at = urlsplit(local_list())
    return f"{at.scheme}://{at.netloc}" if at.netloc else ""


def enabled():
    """Only the packaged app looks for releases, and never during its own tests."""
    testing = "STARLING_TEST_PROFILE" in os.environ
    frozen = getattr(sys, "frozen", False)
    return bool(frozen and PLATFORM and (local_server() or not testing))


def due(root):
    """Allow one check a day. The attempt counts even when it fails."""
    path = Path(root) / "update.json"
    now = time.time()
    try:
        if 0 <= now - float(json.loads(path.read_bytes())["checked"]) < DAY:
            return False
    except (OSError, ValueError, KeyError, TypeError):
        pass
    path.write_text(json.dumps({"checked": now}), encoding="utf8")
    return True


def allowed(url):
    """GitHub serves the list and redirects each asset to its own file host."""
    server = local_server()
    if server:
        return url.startswith(server + "/")
    parts = urlsplit(url)
    host = parts.hostname or ""
    return parts.scheme == "https" and (
        host in ("api.github.com", "github.com")
        or host.endswith(".githubusercontent.com")
    )


class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise UpdateError("The download led to an unexpected address.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    if not allowed(url):
        raise UpdateError("The download has an unexpected address.")
    # The Python inside the Mac app has no certificates of its own.
    system = Path("/etc/ssl/cert.pem")
    context = ssl.create_default_context(
        cafile=system if sys.platform == "darwin" and system.exists() else None
    )
    opener = urllib.request.build_opener(
        Redirect, urllib.request.HTTPSHandler(context=context)
    )
    request = urllib.request.Request(url, headers={"User-Agent": "aviary-updater"})
    return opener.open(request, timeout=20)


def read(url, limit):
    with fetch(url) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise UpdateError("The release information is too large.")
    return data


def number(version):
    return tuple(map(int, version.split(".")))


def newest(releases, current=VERSION, system=PLATFORM):
    """Choose the highest published version that this computer can run."""
    best = None
    home = (local_server() or "https://github.com") + f"/{REPO}/releases/download/"
    for item in releases:
        match = re.fullmatch(r"starling-v(\d+\.\d+\.\d+)", item.get("tag_name", ""))
        if not match or item.get("draft") or item.get("prerelease"):
            continue
        version = match[1]
        name = f"Starling-{version}-{system}.zip"
        assets = {
            a["name"]: a
            for a in item.get("assets", ())
            if a["browser_download_url"] == f"{home}{item['tag_name']}/{a['name']}"
        }
        if name not in assets or "SHA256SUMS.txt" not in assets:
            continue
        if best is None or number(version) > number(best.version):
            best = Release(
                version,
                name,
                assets[name]["browser_download_url"],
                assets["SHA256SUMS.txt"]["browser_download_url"],
                int(assets[name].get("size", 0)),
            )
    return best if best and number(best.version) > number(current) else None


def check(root):
    """Return a newer release or None. Stay silent about every failure."""
    try:
        if not due(root):
            return None
        url = local_list() or f"{API}/repos/{REPO}/releases?per_page=30"
        return newest(json.loads(read(url, 8 * 1024**2)))
    except Exception:  # noqa: BLE001 - an update check never interrupts music
        return None


def installed():
    exe = Path(sys.executable).resolve()
    return exe.parents[2] if sys.platform == "darwin" else exe.parent


def launcher(app):
    """The program inside an installed copy."""
    return app / (
        "Contents/MacOS/Starling" if sys.platform == "darwin" else "Starling.exe"
    )


def ours(app):
    """True when a folder holds Starling and nothing that belongs to the person."""
    if sys.platform == "darwin":
        return app.suffix == ".app" and app.is_dir()
    if not app.is_dir() or app.is_symlink():
        return False
    names = {p.name for p in app.iterdir() if p.name.lower() not in SHELL_FILES}
    return bool(names) and names <= MEMBERS


def expected_hash(text, name):
    for line in text.splitlines():
        match = re.fullmatch(r"([0-9a-fA-F]{64})[ \t]+\*?(\S+)", line.strip())
        if match and match[2] == name:
            return match[1].lower()
    raise UpdateError("The release has no checksum for this download.")


def download(release, folder, progress=lambda fraction: None):
    """Save the archive and refuse it unless it matches the published SHA-256."""
    expected = expected_hash(
        read(release.sums, 64 * 1024).decode("utf8", "replace"), release.name
    )
    path = folder / release.name
    digest = hashlib.sha256()
    done = 0
    with fetch(release.url) as response, path.open("wb") as out:
        while block := response.read(256 * 1024):
            done += len(block)
            if done > LIMIT:
                raise UpdateError("The download is larger than expected.")
            digest.update(block)
            out.write(block)
            progress(min(1, done / release.size) if release.size else 0)
    if digest.hexdigest() != expected:
        path.unlink()
        raise UpdateError("The download does not match its checksum.")
    return path


def member(name):
    """Return safe path parts for one archive entry."""
    parts = PurePosixPath(name).parts
    if (
        not parts
        or name.startswith("/")
        or any(p == ".." or re.search(r'[\\:\x00-\x1f<>"|?*]', p) for p in parts)
        or parts[0] != APP
    ):
        raise UpdateError("The download contains an unsafe file name.")
    return parts


def unpack(archive, folder):
    """Extract one app. zipfile alone would drop Mac links and permissions."""
    links = []
    with ZipFile(archive) as source:
        entries = source.infolist()
        if sum(entry.file_size for entry in entries) > LIMIT:
            raise UpdateError("The download is larger than expected.")
        # Read every name before writing the first file.
        targets = [folder.joinpath(*member(entry.filename)) for entry in entries]
        for entry, target in zip(entries, targets, strict=True):
            mode = entry.external_attr >> 16
            if stat.S_ISLNK(mode):
                links.append((target, source.read(entry).decode("utf8")))
            elif entry.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with source.open(entry) as data, target.open("xb") as out:
                    shutil.copyfileobj(data, out, 1024 * 1024)
                if mode & 0o111 and os.name != "nt":
                    target.chmod(0o755)
    root = os.path.abspath(folder / APP)
    # Links come last so that no file can be written through one.
    for target, link in links:
        end = os.path.normpath(target.parent / link)
        if (
            sys.platform != "darwin"
            or os.path.isabs(link)
            or os.path.commonpath([root, end]) != root
        ):
            raise UpdateError("The download contains an unsafe link.")
        target.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(link, target)
    return folder / APP


def verify(app, version):
    """Check that an unpacked app is complete and is the promised version."""
    inside = app / ("Contents/Resources" if sys.platform == "darwin" else "_internal")
    try:
        same = (inside / "VERSION").read_text(encoding="ascii").strip() == version
    except (OSError, ValueError):
        same = False
    if not same or not launcher(app).is_file() or not ours(app):
        raise UpdateError("The download is not a complete Starling package.")
    if sys.platform == "darwin":
        result = subprocess.run(
            ["/usr/bin/codesign", "--verify", "--deep", "--strict", app],
            capture_output=True,
            check=False,
        )
        if result.returncode:
            raise UpdateError("The downloaded app has a damaged signature.")


def prepare(release, app, progress=lambda fraction: None):
    """Download and unpack beside the installed app. Return the new copy."""
    if "/AppTranslocation/" in str(app):
        raise UpdateError("Move Starling to Applications, reopen it and try again.")
    if not ours(app):
        raise UpdateError("Other files share Starling's folder. Move them out first.")
    try:
        folder = Path(tempfile.mkdtemp(prefix=STAGING, dir=app.parent))
    except OSError as exc:
        raise UpdateError("Starling may not change the folder it is in.") from exc
    try:
        archive = download(release, folder, progress)
        fresh = unpack(archive, folder)
        verify(fresh, release.version)
        archive.unlink()
        return fresh
    except UpdateError:
        discard(folder)
        raise
    except Exception as exc:
        discard(folder)
        raise UpdateError("The download failed. Check your connection.") from exc


def discard(folder):
    if folder.name.startswith(STAGING):
        shutil.rmtree(folder, ignore_errors=True)


def renamed(app, note):
    return app.with_name(
        app.name.removesuffix(".app") + note + (".app" if app.suffix == ".app" else "")
    )


def swap(app, fresh):
    """Put the new copy in the app's place and return where the old one went."""
    aside = renamed(app, PREVIOUS)
    if aside.exists():
        if not ours(aside):
            raise UpdateError(f"Move “{aside.name}” to another place first.")
        # An agent can still be running the old helper, which cannot be deleted yet.
        old = Path(tempfile.mkdtemp(prefix=STAGING, dir=app.parent))
        aside.rename(old / aside.name)
        discard(old)
    app.rename(aside)
    try:
        fresh.rename(app)
    except OSError:
        aside.rename(app)
        raise
    return aside


def child(command, cwd, **options):
    """Start another copy of a packaged program without this one's settings."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("_PYI", "_MEI"))}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return subprocess.Popen(command, cwd=cwd, env=env, **options)


def start(app, *args):
    """Open a copy. The returned process ends when that copy ends."""
    command = [launcher(app), *args]
    if sys.platform == "darwin":
        command = ["/usr/bin/open", "-n", "-W", app, "--args", *args]
    return child(command, app.parent)


def helper(app):
    return app / (
        "Contents/Helpers/StarlingMCP"
        if sys.platform == "darwin"
        else "StarlingMCP.exe"
    )


def hand_over(app, staging, *args):
    """Let a copy of the helper continue after this process ends.

    Windows will not rename a folder while the app inside it runs. The helper
    is one file and runs from the staging folder. It reads its input until this
    process ends, which closes the pipe.
    """
    tool = staging / HELPER
    shutil.copy2(helper(app), tool)
    return child(
        [tool, *map(str, args)],
        app.parent,
        stdin=subprocess.PIPE,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def install(app, fresh, song=None):
    args = [song] if song else []
    return hand_over(app, fresh.parent, "--install-update", app, fresh, *args)


def recover():
    """Repair an interrupted swap when someone opens the copy that was set aside."""
    app = installed()
    name = app.name.removesuffix(".app")
    if not name.endswith(PREVIOUS) or not ours(app):
        return None
    if app.with_name(app.name.replace(PREVIOUS, "")).exists():
        return None
    try:
        staging = Path(tempfile.mkdtemp(prefix=STAGING, dir=app.parent))
        return hand_over(app, staging, "--restore-update", app, *sys.argv[1:])
    except OSError:
        return None


def patiently(action):
    """Retry while Windows or a virus scanner still holds a file."""
    for _ in range(30):
        try:
            return action()
        except OSError:
            time.sleep(0.5)
    return action()


def helper_main(args):
    """Entry point of the copied helper. It has no window and prints nothing."""
    sys.stdin.buffer.read()
    app = Path(args[1])
    if args[0] == "--restore-update":
        home = app.with_name(app.name.replace(PREVIOUS, ""))
        try:
            patiently(lambda: app.rename(home))
        except OSError:
            home = app
        start(home, *args[2:])
    else:
        finish(app, Path(args[2]), args[3:])


def finish(app, fresh, songs):
    """Swap, start the new version and go back if it cannot open its window."""
    staging = fresh.parent
    marker = staging / OPENED
    try:
        aside = patiently(lambda: swap(app, fresh))
    except (OSError, UpdateError):
        discard(staging)
        start(app, "--update-failed", *songs)
        return False
    process = start(app, "--updated", str(marker), *songs)
    # A program that cannot start may show an error box first. Wait for either
    # sign, however long that takes.
    while not marker.exists():
        if process.poll() is not None and not marker.exists():
            break
        time.sleep(0.1)
    else:
        if sys.platform == "darwin":
            # macOS lets a running helper remove its own file. Only this
            # process knows that the window's acknowledgement was received.
            discard(staging)
            tidy(app)
        return True
    try:
        patiently(lambda: app.rename(staging / "failed"))
        patiently(lambda: aside.rename(app))
    except OSError:
        app = aside
    discard(staging)
    start(app, "--update-failed", *songs)
    return False


def tidy(app):
    """Remove the replaced version, used helpers and abandoned downloads."""
    if sys.platform == "darwin":
        # A new window starts its cleanup thread before its first event loop
        # turn. Keep the rollback copy and the marker until the helper sees
        # OPENED. A helper left by a crash expires like other stale downloads.
        for folder in app.parent.glob(STAGING + "*"):
            try:
                if (
                    folder / HELPER
                ).is_file() and time.time() - folder.stat().st_mtime < DAY:
                    return
            except FileNotFoundError:
                continue
    aside = renamed(app, PREVIOUS)
    if app != aside and ours(aside):
        shutil.rmtree(aside, ignore_errors=True)
    for folder in app.parent.glob(STAGING + "*"):
        # A helper needs a moment to end after this version opens.
        for _ in range(10):
            try:
                used = {p.name for p in folder.iterdir()} <= {HELPER, OPENED}
                if not used and time.time() - folder.stat().st_mtime < DAY:
                    break
                discard(folder)
            except OSError:
                break
            if not folder.exists():
                break
            time.sleep(1)
