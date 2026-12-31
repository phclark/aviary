"""Synchronous, in-process calls to a stateless Blood library."""

import ctypes as c
import json
import sys
from functools import cache, lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def library_name(app):
    suffix = {"win32": ".dll", "darwin": ".dylib"}.get(sys.platform, ".so")
    return f"{app}_engine{suffix}"


class Engine:
    """Each call owns its buffers, including calls from thumbnail/preview workers."""

    def __init__(self, app):
        self.app = app

    @cache
    def _load(self):
        path = ROOT / library_name(self.app)
        try:
            lib = c.CDLL(str(path))
        except OSError as exc:
            raise RuntimeError(
                f"Cannot load {path.name}. Reinstall the app or run "
                f"python -m starling.build in the source checkout."
            ) from exc
        lib.blood_thread_enter.restype = c.c_int32
        lib.blood_thread_leave.restype = None
        lib.blood_last_trap_code.restype = c.c_int32
        lib.blood_last_trap_msg.restype = c.c_char_p
        return lib

    @lru_cache(maxsize=32)
    def layout(self, width, height, quiet=False):
        lib = self._load()
        fn = lib.hobby_layout
        fn.argtypes = [c.c_uint64, c.c_uint64, c.c_uint64, c.c_char_p, c.c_size_t]
        fn.restype = c.c_uint64
        buf = c.create_string_buffer(4096)
        if lib.blood_thread_enter():
            raise RuntimeError("Could not initialize the controls.")
        try:
            n = fn(width, height, int(quiet), buf, len(buf))
            if not 0 < n <= len(buf) or lib.blood_last_trap_code():
                raise RuntimeError("Cannot lay out the controls.")
            return json.loads(buf[:n])
        finally:
            lib.blood_thread_leave()
