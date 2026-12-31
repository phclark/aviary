"""Release choice, download checks and folder swaps, without the packaged app."""

import json
import os
import stat
import sys
import time
from zipfile import ZipFile, ZipInfo

import pytest

from starling import update
from starling.tests.fake_release import entry, serve

SYSTEM = update.PLATFORM
GITHUB = "https://github.com"
pytestmark = pytest.mark.skipif(not SYSTEM, reason="No package for this system")


@pytest.fixture
def app(tmp_path):
    return package(tmp_path / update.APP, update.VERSION)


def package(folder, version):
    program = update.launcher(folder)
    program.parent.mkdir(parents=True)
    program.write_text("program " + version)
    inside = "Contents/Resources" if sys.platform == "darwin" else "_internal"
    (folder / inside).mkdir(parents=True)
    (folder / inside / "VERSION").write_text(version + "\n")
    return folder


def pack(folder, path):
    with ZipFile(path, "w") as archive:
        for file in sorted(folder.rglob("*")):
            archive.write(file, file.relative_to(folder.parent))
    return path


@pytest.fixture
def published(tmp_path, monkeypatch):
    """Publish version 9.9.9 on a local server."""
    made = package(tmp_path / "made" / update.APP, "9.9.9")
    archive = pack(made, tmp_path / "made.zip")
    # The fixture has no real signature for codesign to check.
    monkeypatch.setattr(
        update.subprocess,
        "run",
        lambda *args, **kwargs: type("Result", (), {"returncode": 0}),
    )
    with serve(archive) as server:
        monkeypatch.setenv("AVIARY_UPDATE_URL", server.list)
        yield server


def names(version, system=SYSTEM):
    return [f"Starling-{version}-{system}.zip", "SHA256SUMS.txt"]


def test_newest_compares_numbers_and_skips_unusable_releases():
    releases = [
        entry(GITHUB, "0.9.0", names("0.9.0")),
        entry(GITHUB, "0.10.0", names("0.10.0")),
        entry(GITHUB, "0.11.0", names("0.11.0"), draft=True),
        entry(GITHUB, "0.12.0", names("0.12.0"), prerelease=True),
        entry(GITHUB, "0.13.0", names("0.13.0", "other-system")),
        entry(GITHUB, "0.14.0", names("0.14.0")[:1]),
        entry("https://example.com", "0.15.0", names("0.15.0")),
        entry(GITHUB, "0.16.0-beta", names("0.16.0-beta")),
        dict(entry(GITHUB, "9.0.0", names("9.0.0")), tag_name="kestrel-v9.0.0"),
    ]
    assert update.newest(releases, "0.2.0").version == "0.10.0"
    assert update.newest(releases, "0.10.0") is None
    assert update.newest([], "0.1.0") is None


def test_only_github_over_https(monkeypatch):
    monkeypatch.delenv("AVIARY_UPDATE_URL", raising=False)
    assert update.allowed("https://github.com/x")
    assert update.allowed("https://release-assets.githubusercontent.com/x")
    for url in (
        "http://github.com/x",
        "https://github.com.example.com/x",
        "https://example.com/github.com",
        "https://evilgithubusercontent.com/x",
        "file:///etc/passwd",
    ):
        assert not update.allowed(url)
        with pytest.raises(update.UpdateError):
            update.fetch(url)
    # The test address can only ever be this computer.
    monkeypatch.setenv("AVIARY_UPDATE_URL", "https://example.com")
    assert update.local_server() == "" and not update.allowed("https://example.com/x")


def test_source_and_test_runs_never_look(monkeypatch):
    monkeypatch.delenv("AVIARY_UPDATE_URL", raising=False)
    monkeypatch.delenv("STARLING_TEST_PROFILE", raising=False)
    assert not update.enabled()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert update.enabled()
    monkeypatch.setenv("STARLING_TEST_PROFILE", "x")
    assert not update.enabled()


def test_one_check_a_day_and_silent_failure(tmp_path, monkeypatch, published):
    assert update.check(tmp_path).version == "9.9.9"
    assert update.check(tmp_path) is None and len(published.requests) == 1
    _, headers = published.requests[0]
    assert headers["User-Agent"] == "aviary-updater"
    assert set(headers) <= {"User-Agent", "Host", "Connection", "Accept-Encoding"}

    state = tmp_path / "update.json"
    state.write_text(json.dumps({"checked": time.time() - update.DAY - 1}))
    monkeypatch.setenv("AVIARY_UPDATE_URL", "http://127.0.0.1:9")
    assert update.check(tmp_path) is None
    assert not update.due(tmp_path)
    for broken in ("", "[]", '{"checked": "x"}', '{"checked": 9e99}'):
        state.write_text(broken)
        assert update.due(tmp_path)


def test_download_and_swap(tmp_path, app, published):
    fresh = update.prepare(update.check(tmp_path), app)
    assert fresh.parent.parent == app.parent
    aside = update.swap(app, fresh)
    assert update.launcher(app).read_text() == "program 9.9.9"
    assert update.launcher(aside).read_text() == "program " + update.VERSION
    (fresh.parent / update.OPENED).touch()
    update.tidy(app)
    assert not aside.exists() and not list(tmp_path.glob(update.STAGING + "*"))


def test_wrong_checksum_leaves_nothing(tmp_path, app, monkeypatch):
    archive = pack(package(tmp_path / "made" / update.APP, "9.9.9"), tmp_path / "a.zip")
    with serve(archive, digest="0" * 64) as server:
        monkeypatch.setenv("AVIARY_UPDATE_URL", server.list)
        with pytest.raises(update.UpdateError, match="checksum"):
            update.prepare(update.check(tmp_path), app)
    assert update.launcher(app).read_text() == "program " + update.VERSION
    assert not list(tmp_path.glob(update.STAGING + "*"))
    with pytest.raises(update.UpdateError, match="no checksum"):
        update.expected_hash("0" * 64 + "  Kestrel-1.0.0.zip", "Starling.zip")


@pytest.mark.parametrize(
    "name",
    [
        "../out.txt",
        "{app}/../../out.txt",
        "/out.txt",
        "C:/out.txt",
        "{app}/a\\..\\..\\out.txt",
        "{app}/file:stream",
        "Elsewhere/file",
    ],
)
def test_unsafe_names_are_refused_before_writing(tmp_path, name):
    folder = tmp_path / "stage"
    folder.mkdir()
    path = tmp_path / "bad.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr(update.APP + "/good", "good")
        info = ZipInfo("placeholder")
        # ZipInfo cleans separators for this system. A hostile file would not.
        info.filename = name.format(app=update.APP)
        archive.writestr(info, "bad")
    with pytest.raises(update.UpdateError, match="unsafe"):
        update.unpack(path, folder)
    assert not list(folder.iterdir())


@pytest.mark.parametrize("target", ["../../outside", "/etc/passwd"])
def test_links_cannot_leave_the_app(tmp_path, target):
    path = tmp_path / "link.zip"
    with ZipFile(path, "w") as archive:
        info = ZipInfo(update.APP + "/link")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(info, target)
    with pytest.raises(update.UpdateError, match="unsafe link"):
        update.unpack(path, tmp_path)
    assert not os.path.lexists(tmp_path / update.APP / "link")


@pytest.mark.skipif(sys.platform != "darwin", reason="App bundles hold links")
def test_mac_links_and_permissions_survive(tmp_path):
    path = tmp_path / "app.zip"
    with ZipFile(path, "w") as archive:
        for name, mode, text in (
            ("Contents/MacOS/Starling", stat.S_IFREG | 0o755, "run"),
            ("Contents/Frameworks/data", stat.S_IFLNK | 0o777, "../Resources/data"),
            ("Contents/Resources/data", stat.S_IFREG | 0o644, "data"),
        ):
            info = ZipInfo(f"{update.APP}/{name}")
            info.create_system = 3
            info.external_attr = mode << 16
            archive.writestr(info, text)
    app = update.unpack(path, tmp_path)
    assert os.access(app / "Contents/MacOS/Starling", os.X_OK)
    assert (app / "Contents/Frameworks/data").is_symlink()
    assert (app / "Contents/Frameworks/data").read_text() == "data"


@pytest.mark.skipif(sys.platform == "darwin", reason="A Mac app is one sealed bundle")
def test_a_folder_with_other_files_is_never_touched(tmp_path, app, published):
    song = app / "My song.starling"
    song.write_text("song")
    with pytest.raises(update.UpdateError, match="Other files"):
        update.prepare(update.check(tmp_path), app)
    aside = update.renamed(app, update.PREVIOUS)
    app.rename(aside)
    update.tidy(app)
    assert (aside / song.name).read_text() == "song"


def test_failed_swap_restores_the_app(tmp_path, app):
    with pytest.raises(OSError):
        update.swap(app, tmp_path / "missing")
    assert update.launcher(app).read_text() == "program " + update.VERSION


@pytest.mark.skipif(sys.platform != "darwin", reason="Mac can unlink a running helper")
@pytest.mark.parametrize("opens", [True, False])
def test_cleanup_waits_for_helper(tmp_path, app, monkeypatch, opens):
    stage = tmp_path / (update.STAGING + "install")
    fresh = package(stage / update.APP, "9.9.9")
    (stage / update.HELPER).touch()
    previous = update.renamed(app, update.PREVIOUS)

    def start(copy, *args):
        if args[0] == "--updated":
            # Simulate fast startup cleanup both before the event loop and
            # between the first window event and the helper's next poll.
            update.tidy(copy)
            assert previous.exists() and stage.exists()
            if opens:
                marker = stage / update.OPENED
                marker.touch()
                update.tidy(copy)
                assert previous.exists() and marker.exists()
        return type("Process", (), {"poll": lambda self: 1})()

    monkeypatch.setattr(update, "start", start)
    assert update.finish(app, fresh, []) == opens
    version = "9.9.9" if opens else update.VERSION
    assert update.launcher(app).read_text() == "program " + version
    assert not previous.exists() and not stage.exists()


@pytest.mark.parametrize("opens", [True, False])
def test_new_version_must_open(tmp_path, app, monkeypatch, opens):
    stage = tmp_path / (update.STAGING + "x")
    fresh = package(stage / update.APP, "9.9.9")
    started = []

    def start(copy, *args):
        started.append((update.launcher(copy).read_text(), args))
        if args[0] == "--updated" and opens:
            (stage / update.OPENED).touch()
        return type("Process", (), {"poll": lambda self: 1})()

    monkeypatch.setattr(update, "start", start)
    assert update.finish(app, fresh, ["song.starling"]) == opens
    assert started[0][1][0] == "--updated" and started[0][1][2:] == ("song.starling",)
    if opens:
        assert update.launcher(app).read_text() == "program 9.9.9"
    else:
        old = "program " + update.VERSION
        assert started[1] == (old, ("--update-failed", "song.starling"))
        assert update.launcher(app).read_text() == old
