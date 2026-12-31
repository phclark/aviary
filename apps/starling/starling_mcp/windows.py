"""Exercise both shipped Windows executables, using a disposable project and endpoint."""

import asyncio
import ctypes as c
import os
import sys
from ctypes import wintypes as w
from pathlib import Path
from tempfile import TemporaryDirectory

from starling.project import Song, save

from .probe import call, launch, refused


def window(pid):
    ui = c.WinDLL("user32")
    ui.GetWindowThreadProcessId.argtypes = [w.HWND, c.POINTER(w.DWORD)]
    ui.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, c.c_int]
    found = []

    @c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def visit(handle, _):
        owner = w.DWORD()
        ui.GetWindowThreadProcessId(handle, c.byref(owner))
        if owner.value == pid:
            title = c.create_unicode_buffer(512)
            ui.GetWindowTextW(handle, title, len(title))
            if title.value.endswith("·  Starling"):
                found.append((handle, title.value))
        return True

    ui.EnumWindows(visit, 0)
    return found[0] if found else (None, "")


async def check(folder, package):
    source = folder / "Window test.starling"
    save(source, Song("Window test"), {})
    original = source.read_bytes()
    os.environ["STARLING_TEST_ADAPTER"] = str(package / "StarlingMCP.exe")
    env = dict(os.environ, STARLING_TEST_PROFILE=str(folder))
    async with launch(folder) as client:
        await refused(client, "inspect_song")
        app = await asyncio.create_subprocess_exec(
            str(package / "Starling.exe"), str(source), cwd=folder, env=env
        )
        try:
            async with asyncio.timeout(30):
                while not list((folder / "Agent").glob("starling-*.json")):
                    assert app.returncode is None
                    await asyncio.sleep(0.05)
            start = await call(client, "inspect_song")
            assert start["title"] == "Window test" and not start["unsaved"]
            handle, title = window(app.pid)
            assert handle and title.startswith("Window test  "), (handle, title)
            plan = await call(
                client,
                "plan_edit",
                version=start["version"],
                actions=[
                    {"op": "song", "title": "Visible edit", "bpm": 108},
                    {"op": "track", "name": "Drums", "kind": "Kit", "ref": "drums"},
                ],
            )
            assert window(app.pid) == (handle, title)
            changed = await call(client, "apply_edit", proposal=plan["proposal"])
            assert changed["unsaved"] and changed["tracks"][0]["name"] == "Drums"
            current, edited = window(app.pid)
            assert current == handle and edited.startswith("Visible edit *")
            copy = await call(client, "save_copy", version=changed["version"])
            assert Path(copy["project"]).is_relative_to(folder / "Agent exports")
            assert window(app.pid) == (handle, edited)
            restored = await call(
                client, "history", version=changed["version"], undo=True
            )
            assert not restored["unsaved"] and window(app.pid) == (handle, title)
            assert source.read_bytes() == original
            print(f"Same packaged window: {title} -> {edited} -> {title}.", flush=True)
            ui = c.WinDLL("user32")
            ui.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
            assert ui.PostMessageW(
                handle, 0x0010, 0, 0
            )  # WM_CLOSE, our test window only
            assert await asyncio.wait_for(app.wait(), timeout=15) == 0
            assert not list((folder / "Agent").glob("starling-*.json"))
            await refused(client, "catalog")
            await refused(client, "inspect_song")
            print(
                "Automatic attach, dirty flag, undo, unchanged file and disconnect passed."
            )
        finally:
            if app.returncode is None:
                app.terminate()
                await asyncio.wait_for(app.wait(), timeout=10)


if __name__ == "__main__":
    with TemporaryDirectory() as root:
        asyncio.run(check(Path(root), Path(sys.argv[1]).resolve()))
