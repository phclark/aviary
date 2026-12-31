"""Collect only the PortAudio build this system loads.

The wheels also carry the other systems' libraries and a Windows build that
contains Steinberg's ASIO code, which Starling never uses.
"""

import sys

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

name = "libportaudio.dylib" if sys.platform == "darwin" else "libportaudio64bit.dll"
binaries = collect_dynamic_libs("_sounddevice_data", search_patterns=[name])
datas = collect_data_files("_sounddevice_data", includes=["**/README.md"])
