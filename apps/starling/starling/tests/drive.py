"""Operate a running Starling window on Windows the way a person does.

It sends mouse messages to one window that it started, so it works behind a
locked screen and leaves the real pointer and other windows alone. The app runs
from source with one addition: after each redraw it notes where every visible
control is. That note is only read, to turn a name into a place to click.

  python -m starling.tests.drive launch PROFILE [SONG]
  python -m starling.tests.drive doctor PROFILE
  python -m starling.tests.drive names PROFILE
  python -m starling.tests.drive press PROFILE NAME
  python -m starling.tests.drive menu PROFILE NAME ITEM
  python -m starling.tests.drive save PROFILE FILE
  python -m starling.tests.drive shot PROFILE FILE.png
  python -m starling.tests.drive close PROFILE
"""

import contextlib
import ctypes as c
import json
import os
import subprocess
import sys
import time
from ctypes import wintypes as w
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ENTER, ESCAPE, DOWN = 0x0D, 0x1B, 0x28

user = c.WinDLL("user32", use_last_error=True)
gdi = c.WinDLL("gdi32")
kernel = c.WinDLL("kernel32", use_last_error=True)
LRESULT = c.c_ssize_t
VISIT = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
for lib, name, result, args in (
    (user, "EnumWindows", w.BOOL, [VISIT, w.LPARAM]),
    (user, "EnumChildWindows", w.BOOL, [w.HWND, VISIT, w.LPARAM]),
    (user, "GetWindowThreadProcessId", w.DWORD, [w.HWND, c.POINTER(w.DWORD)]),
    (user, "GetWindowTextW", c.c_int, [w.HWND, w.LPWSTR, c.c_int]),
    (user, "GetClassNameW", c.c_int, [w.HWND, w.LPWSTR, c.c_int]),
    (user, "GetDlgItem", w.HWND, [w.HWND, c.c_int]),
    (user, "IsWindowVisible", w.BOOL, [w.HWND]),
    (user, "GetWindowRect", w.BOOL, [w.HWND, c.POINTER(w.RECT)]),
    (user, "PostMessageW", w.BOOL, [w.HWND, w.UINT, w.WPARAM, w.LPARAM]),
    (user, "SendMessageW", LRESULT, [w.HWND, w.UINT, w.WPARAM, c.c_void_p]),
    (user, "GetMenuItemCount", c.c_int, [w.HMENU]),
    (
        user,
        "GetMenuStringW",
        c.c_int,
        [w.HMENU, w.UINT, w.LPWSTR, c.c_int, w.UINT],
    ),
    (user, "GetMenuState", w.UINT, [w.HMENU, w.UINT, w.UINT]),
    (user, "GetWindowDC", w.HDC, [w.HWND]),
    (user, "ReleaseDC", c.c_int, [w.HWND, w.HDC]),
    (user, "PrintWindow", w.BOOL, [w.HWND, w.HDC, w.UINT]),
    (gdi, "CreateCompatibleDC", w.HDC, [w.HDC]),
    (gdi, "CreateCompatibleBitmap", w.HBITMAP, [w.HDC, c.c_int, c.c_int]),
    (gdi, "SelectObject", w.HGDIOBJ, [w.HDC, w.HGDIOBJ]),
    (gdi, "DeleteObject", w.BOOL, [w.HGDIOBJ]),
    (gdi, "DeleteDC", w.BOOL, [w.HDC]),
    (
        gdi,
        "GetDIBits",
        c.c_int,
        [w.HDC, w.HBITMAP, w.UINT, w.UINT, c.c_void_p, c.c_void_p, w.UINT],
    ),
    (kernel, "OpenProcess", w.HANDLE, [w.DWORD, w.BOOL, w.DWORD]),
    (kernel, "GetExitCodeProcess", w.BOOL, [w.HANDLE, c.POINTER(w.DWORD)]),
    (kernel, "CloseHandle", w.BOOL, [w.HANDLE]),
    (
        kernel,
        "QueryFullProcessImageNameW",
        w.BOOL,
        [w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD)],
    ),
    (user, "GetClientRect", w.BOOL, [w.HWND, c.POINTER(w.RECT)]),
    (user, "GetDpiForWindow", w.UINT, [w.HWND]),
    (user, "SetProcessDpiAwarenessContext", w.BOOL, [w.HANDLE]),
):
    call = getattr(lib, name)
    call.restype, call.argtypes = result, args
user.SetProcessDpiAwarenessContext(-4)  # Use the same pixels as Starling.


def until(ready, seconds=20, what="Starling"):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        value = ready()
        if value:
            return value
        time.sleep(0.05)
    raise SystemExit(f"Timed out waiting for {what}.")


def text(read, handle):
    buffer = c.create_unicode_buffer(1024)
    read(handle, buffer, len(buffer))
    return buffer.value


def alive(pid):
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return False
    code = w.DWORD()
    kernel.GetExitCodeProcess(handle, c.byref(code))
    kernel.CloseHandle(handle)
    return code.value == 259  # STILL_ACTIVE


def windows(pid):
    """Return the visible top-level windows of one process with class and title."""
    found = []

    @VISIT
    def visit(handle, _):
        owner = w.DWORD()
        user.GetWindowThreadProcessId(handle, c.byref(owner))
        if owner.value == pid and user.IsWindowVisible(handle):
            found.append(
                (
                    handle,
                    text(user.GetClassNameW, handle),
                    text(user.GetWindowTextW, handle),
                )
            )
        return True

    user.EnumWindows(visit, 0)
    return found


def program(pid):
    handle = kernel.OpenProcess(0x1000, False, pid)
    path = c.create_unicode_buffer(1024)
    size = w.DWORD(len(path))
    kernel.QueryFullProcessImageNameW(handle, 0, path, c.byref(size))
    kernel.CloseHandle(handle)
    return path.value


def owners(executable):
    """Return the processes of one program file that show a Starling window."""
    found = set()

    @VISIT
    def visit(handle, _):
        if text(user.GetWindowTextW, handle).endswith("·  Starling"):
            owner = w.DWORD()
            user.GetWindowThreadProcessId(handle, c.byref(owner))
            if user.IsWindowVisible(handle):
                found.add(owner.value)
        return True

    user.EnumWindows(visit, 0)
    return [p for p in found if Path(program(p)) == Path(executable)]


class Window:
    def __init__(self, pid, profile):
        self.pid = pid
        self.profile = Path(profile)
        self.frame = until(self.find)

    def find(self):
        if not alive(self.pid):
            raise SystemExit("Starling is not running.")
        return next(
            (h for h, _, title in windows(self.pid) if title.endswith("·  Starling")),
            None,
        )

    @property
    def title(self):
        return text(user.GetWindowTextW, self.frame)

    @property
    def canvas(self):
        found = []

        @VISIT
        def visit(handle, _):
            found.append(handle)
            return True

        user.EnumChildWindows(self.frame, visit, 0)
        return found[0]

    def key(self, code, target):
        user.PostMessageW(target, 0x0100, code, 1)
        user.PostMessageW(target, 0x0101, code, 0xC0000001 - (1 << 32))
        time.sleep(0.03)

    def controls(self):
        """Return the note from the newest redraw."""
        user.SendMessageW(self.frame, 0, 0, None)  # Finish what came before.
        return json.loads((self.profile / "controls.json").read_text("utf8"))

    def names(self):
        return list(self.controls())

    def click(self, x, y):
        canvas, point = self.canvas, y << 16 | x
        for message, buttons in ((0x0200, 0), (0x0201, 1), (0x0202, 0)):
            user.PostMessageW(canvas, message, buttons, point)
        time.sleep(0.2)

    def press(self, name):
        found = self.controls()
        if name not in found:
            raise SystemExit(f"No control named {name}. Found: {list(found)}")
        self.click(*found[name])

    def menu(self, name, item):
        """Open a menu button and choose an item by the start of its label."""
        self.press(name)
        box = until(
            lambda: next((h for h, k, _ in windows(self.pid) if k == "#32768"), None),
            5,
            "the menu",
        )
        handle = user.SendMessageW(box, 0x01E1, 0, None)  # MN_GETHMENU
        labels = []
        for i in range(user.GetMenuItemCount(handle)):
            if not user.GetMenuState(handle, i, 0x400) & 0x800:  # Skip separators.
                buffer = c.create_unicode_buffer(256)
                user.GetMenuStringW(handle, i, buffer, 256, 0x400)
                labels.append(buffer.value)
        index = next((i for i, x in enumerate(labels) if x.startswith(item)), None)
        if index is None:
            self.key(ESCAPE, box)
            raise SystemExit(f"No menu item {item}. Found: {labels}")
        for _ in range(index + 1):
            self.key(DOWN, box)
        self.key(ENTER, box)
        time.sleep(0.2)
        return labels

    def save(self, path):
        """Use More, Save as and the system's file dialog."""
        self.menu("More", "Save as")
        dialog = until(
            lambda: next((h for h, k, _ in windows(self.pid) if k == "#32770"), None),
            15,
            "the file dialog",
        )

        def field():
            found = []

            @VISIT
            def visit(handle, _):
                if text(user.GetClassNameW, handle) == "Edit":
                    found.append(handle)
                return True

            user.EnumChildWindows(dialog, visit, 0)
            return found[0] if found else None

        edit = until(field, 10, "the file name")
        time.sleep(0.5)
        user.SendMessageW(edit, 0x000C, 0, c.c_wchar_p(str(path)))  # WM_SETTEXT
        user.PostMessageW(dialog, 0x0111, 1, user.GetDlgItem(dialog, 1))  # IDOK
        until(Path(path).is_file, 15, f"{path} to be written")

    def shot(self, path):
        """Copy the window's own picture, even behind other windows."""
        box = w.RECT()
        user.GetWindowRect(self.frame, c.byref(box))
        width, height = box.right - box.left, box.bottom - box.top
        screen = user.GetWindowDC(self.frame)
        memory = gdi.CreateCompatibleDC(screen)
        bitmap = gdi.CreateCompatibleBitmap(screen, width, height)
        old = gdi.SelectObject(memory, bitmap)
        user.PrintWindow(self.frame, memory, 2)
        header = (c.c_uint32 * 10)(40, width, -height & 0xFFFFFFFF, 1 | 32 << 16)
        pixels = c.create_string_buffer(width * height * 4)
        gdi.GetDIBits(memory, bitmap, 0, height, pixels, header, 0)
        gdi.SelectObject(memory, old)
        gdi.DeleteObject(bitmap)
        gdi.DeleteDC(memory)
        user.ReleaseDC(self.frame, screen)
        image = Image.frombuffer("RGB", (width, height), pixels, "raw", "BGRX", 0, 1)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        image.save(path)
        return len(image.resize((64, 64)).getcolors(4096))

    def close(self):
        user.PostMessageW(self.frame, 0x0010, 0, 0)
        until(lambda: not alive(self.pid), 20, "Starling to close")


def launch(profile, song=None):
    """Start one window with its own settings, recovery and agent folders."""
    profile = Path(profile).resolve()
    profile.mkdir(parents=True, exist_ok=True)
    note = profile / "controls.json"
    note.unlink(missing_ok=True)
    command = [sys.executable, "-m", "starling.tests.drive", "host", profile]
    subprocess.Popen(
        [*command, *([song] if song else [])],
        cwd=ROOT,
        env=dict(os.environ, STARLING_TEST_PROFILE=str(profile)),
        stdout=subprocess.DEVNULL,
        stderr=(profile / "errors.txt").open("w"),
    )
    until(note.exists, 40)
    return Window(int((profile / "process.txt").read_text()), profile)


def host(profile, *songs):
    """Run the unchanged app and note the visible controls after each redraw."""
    from hobby.focus import Surface
    from starling.app import main as run

    (profile / "process.txt").write_text(str(os.getpid()))
    draw = Surface.draw

    def noted(self, dc):
        draw(self, dc)
        places = {
            name: self.FromDIP((round(x + width / 2), round(y + height / 2)))
            for name, ((x, y, width, height), _) in self.hot.items()
        }
        draft = profile / "controls.new"
        draft.write_text(
            json.dumps({name: tuple(at) for name, at in places.items()}), "utf8"
        )
        with contextlib.suppress(PermissionError):  # The driver is reading it.
            draft.replace(profile / "controls.json")

    Surface.draw = noted
    sys.argv[1:] = songs
    run()


def main(action, profile, *args):
    if action == "launch":
        window = launch(profile, *args)
        print(f"Ready: {window.title} (process {window.pid})")
        return
    if action == "host":
        return host(Path(profile), *args)
    window = Window(int((Path(profile) / "process.txt").read_text()), profile)
    if action == "doctor":
        print(f"Process {window.pid} shows “{window.title}”.")
        print("Errors:", (Path(profile) / "errors.txt").read_text() or "none")
    elif action == "names":
        print("\n".join(window.names()))
    elif action == "press":
        window.press(*args)
        print(window.title)
    elif action == "menu":
        window.menu(*args)
        print(window.title)
    elif action == "save":
        window.save(Path(args[0]).resolve())
        print(window.title)
    elif action == "shot":
        if window.shot(args[0]) < 8:
            raise SystemExit("The picture is blank.")
        print(args[0])
    elif action == "close":
        window.close()
        print("Closed.")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    main(*sys.argv[1:])
