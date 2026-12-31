"""No devices. Stress the isolated renderer while this interpreter is busy painting."""

import tempfile
import time
from pathlib import Path
from threading import Thread

from .dsp import pack
from .project import Clip, Note, Song, Track
from .recovery import Journal
from .worker import Controller


def run():
    with tempfile.TemporaryDirectory() as folder:
        tracks = [
            Track(
                str(i),
                clips=[Clip(0, 128, [Note(0, 50 + j, 128) for j in range(4)])],
                effects=pack("Night Air") if i < 3 else [],
            )
            for i in range(8)
        ]
        engine = Controller(Song(tracks=tracks), {}, Journal(Path(folder)))
        conn = engine.connection
        conn.start()
        try:
            engine.play()
            results = []
            test = Thread(target=lambda: results.append(conn.call("timing", 4)))
            test.start()
            while test.is_alive():
                end = time.perf_counter() + 0.02
                while time.perf_counter() < end:
                    pass
                time.sleep(0.013)
            test.join()
            print("Blocks in 4 s, over 10.67 ms, slowest (s):", results)
        finally:
            conn.close()


if __name__ == "__main__":
    run()
