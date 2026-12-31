"""Independent disk journal. Never write into the musician's saved project."""

import json
import os
import zipfile
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from queue import SimpleQueue

import soundfile as sf

from .project import RATE, Clip, Track, import_audio, load, save, uid


def lock(folder):
    """The OS releases this lock after a crash. Other live windows stay private."""
    stream = (folder / "active").open("a+b")
    try:
        stream.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        stream.close()
        raise
    return stream


def interrupted(root):
    for file in sorted(root.glob("*/Session.starling"), reverse=True):
        try:
            lock(file.parent).close()
        except OSError:
            continue
        yield file


def describe(path):
    try:
        with zipfile.ZipFile(path) as archive:
            data = json.loads(archive.read("project.json"))["song"]
        end = max(
            (c["start"] + c["length"] for t in data["tracks"] for c in t["clips"]),
            default=0,
        )
        duration = round(end * 60 / data["bpm"])
        stamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%b %d, %H:%M")
        raw = sum(1 for _ in path.parent.glob("*.wav"))
        extra = f"  +  {raw} unfinished" if raw else ""
        return f"{data['title'][:24]}   ·   {stamp}   ·   {duration // 60}:{duration % 60:02d}{extra}"
    except (
        OSError,
        KeyError,
        ValueError,
        zipfile.BadZipFile,
        TypeError,
        ZeroDivisionError,
    ):
        return path.parent.name


def retire(path):
    """Only remove files owned by this specific journal."""
    folder = path.parent
    if not folder.exists():
        return
    with lock(folder):
        for item in folder.glob("*.json"):
            if len(item.stem) == 32 and all(c in "0123456789abcdef" for c in item.stem):
                item.with_suffix(".wav").unlink(missing_ok=True)
                item.unlink()
        path.unlink(missing_ok=True)
    (folder / "active").unlink(missing_ok=True)
    if not any(folder.iterdir()):
        folder.rmdir()


class Journal:
    def __init__(self, root):
        self.path = Path(root) / (
            datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uid()[:8]
        )
        self.executor = ThreadPoolExecutor(1, thread_name_prefix="recovery")
        self.errors = SimpleQueue()
        self.files = {}
        self.active = {}
        self.unsaved = []
        self.lease = None

    def claim(self):
        self.path.mkdir(parents=True, exist_ok=True)
        self.lease = lock(self.path)

    def submit(self, func, *args):
        def wrapped():
            try:
                func(*args)
            except Exception as exc:  # noqa: BLE001 - Transfer disk failures back to the main thread.
                self.errors.put(str(exc))

        self.executor.submit(wrapped)

    def record(self, current):
        for take in current.values():
            if not take.chunks:
                continue
            token = id(take)
            if token not in self.active:
                tag = uid()
                self.active[token] = tag
                self.unsaved.append(tag)
                self.submit(self.open, tag, take.track_id, take.clip.start)
            self.submit(self.write, self.active[token], take.chunks[-1])

    def open(self, tag, key, start):
        self.path.mkdir(exist_ok=True, parents=True)
        (self.path / (tag + ".json")).write_text(
            json.dumps([key, start]), encoding="utf8"
        )
        self.files[tag] = sf.SoundFile(
            self.path / (tag + ".wav"), "w", RATE, 2, subtype="FLOAT"
        )

    def write(self, tag, block):
        if tag in self.files:
            f = self.files[tag]
            f.write(block)
            f.flush()

    def snapshot(self, song, bank, after_take=False):
        done = []
        if after_take:
            done = self.unsaved
            self.unsaved = []
            self.active.clear()
        self.submit(self.store, deepcopy(song), dict(bank), done)

    def store(self, song, bank, done):
        for tag in done:
            if tag in self.files:
                self.files.pop(tag).close()
        save(self.path / "Session.starling", song, bank)
        for tag in done:
            for ext in (".wav", ".json"):
                (self.path / (tag + ext)).unlink(missing_ok=True)

    def close(self, clean):
        self.executor.shutdown(wait=True)
        for f in self.files.values():
            f.close()
        if self.lease:
            self.lease.close()
            (self.path / "active").unlink(missing_ok=True)
            self.lease = None
        if clean and self.path.exists() and not list(self.path.glob("*.wav")):
            (self.path / "Session.starling").unlink(missing_ok=True)
            if not list(self.path.iterdir()):
                self.path.rmdir()


def restore(path):
    song, bank = load(path)
    for p in Path(path).parent.glob("*.wav"):
        meta = p.with_suffix(".json")
        if not meta.exists():
            continue
        _, start = json.loads(meta.read_text(encoding="utf8"))
        try:
            data = import_audio(p)
        except (ValueError, RuntimeError) as exc:
            raise ValueError(
                f"Keep the recovery folder. Unable to read {p.name}."
            ) from exc
        key = uid()
        bank[key] = data
        song.tracks.append(
            Track(
                "Recovered input",
                "Audio",
                clips=[Clip(start, len(data) / song.spb, audio=key)],
            )
        )
    return song, bank
