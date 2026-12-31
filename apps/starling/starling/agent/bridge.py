"""A window owns its local pipe. Only the wx thread can touch its document."""

import json
import os
import secrets
from concurrent.futures import Future
from multiprocessing import AuthenticationError
from multiprocessing.connection import (
    Client,
    Listener,
    answer_challenge,
    deliver_challenge,
)
from pathlib import Path
from threading import BoundedSemaphore, Event, Lock, Thread

import wx
from pydantic import TypeAdapter, ValidationError

from starling.project import atomic, uid

from .schema import Export, Request
from .session import Session, export_copy
from .wire import LIMIT, directory, encode

COMMAND = TypeAdapter(Request)


class Bridge:
    def __init__(self, win, root=None):
        self.win = win
        self.document_changed()
        self.closed = Event()
        root = root or directory()
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.output = win.root / "Agent exports"
        name = "starling-" + uid()
        self.endpoint = root / (name + ".json")
        self.address = ("\\\\.\\pipe\\" if os.name == "nt" else "/tmp/") + name
        self.key = secrets.token_bytes(32)
        self.listener = Listener(self.address, backlog=8)
        self.slots = BoundedSemaphore(8)
        self.exporting = Lock()
        try:
            # atomic() creates a private temporary file before publishing the name.
            with atomic(self.endpoint) as tmp:
                Path(tmp).write_bytes(
                    encode({"address": self.address, "key": self.key.hex()})
                )
            self.thread = Thread(target=self.serve, name="Starling agent", daemon=True)
            self.thread.start()
        except BaseException:
            self.listener.close()
            self.endpoint.unlink(missing_ok=True)
            raise

    def document_changed(self):
        self.session = Session(self.win)

    def dispatch(self, song_id, command):
        result = Future()

        def run():
            if not result.set_running_or_notify_cancel():
                return
            try:
                if self.closed.is_set() or self.win.closed or not self.win.IsShown():
                    raise ValueError("Window closed. Inspect the open song again.")
                if command is None:
                    reply = {
                        "song_id": self.session.session_id,
                        "title": self.win.song.title,
                    }
                else:
                    reply = self.session.handle(song_id, command)
                result.set_result(reply)
            except Exception as exc:  # noqa: BLE001 - propagate to the pipe, never show a modal dialog
                result.set_exception(exc)

        wx.CallAfter(run)
        try:
            return result.result(timeout=10)
        except TimeoutError as exc:
            result.cancel()
            raise ValueError(
                "Starling is busy. Inspect the song before retrying."
            ) from exc

    def reply(self, data):
        if data == b"null":
            return self.dispatch("", None)
        request = json.loads(data)
        command = COMMAND.validate_python(request["command"])
        if not isinstance(command, Export):
            return self.dispatch(request["song_id"], command)
        if not self.exporting.acquire(blocking=False):
            raise ValueError("An export is already running in this window.")
        try:
            snapshot = self.dispatch(request["song_id"], command)
            return export_copy(self.output, command, *snapshot)
        finally:
            self.exporting.release()

    def exchange(self, conn):
        # Same mutual authentication as Listener(authkey=...), on the request
        # thread so a stalled client or a long render cannot block discovery.
        try:
            with conn:
                deliver_challenge(conn, self.key)
                answer_challenge(conn, self.key)
                if self.closed.is_set() or not conn.poll(5):
                    return
                try:
                    response = encode({"result": self.reply(conn.recv_bytes(LIMIT))})
                except ValidationError as exc:
                    response = encode(
                        {"error": "Invalid edit: " + exc.errors()[0]["msg"]}
                    )
                except ValueError as exc:
                    response = encode({"error": str(exc)})
                except Exception:  # noqa: BLE001 - report failures only to this client
                    response = encode(
                        {
                            "error": "Command failed. Check Starling and inspect the song again."
                        }
                    )
                conn.send_bytes(response)
        except (EOFError, OSError, AuthenticationError):
            pass
        finally:
            self.slots.release()

    def serve(self):
        with self.listener:
            while not self.closed.is_set():
                try:
                    conn = self.listener.accept()
                except OSError:
                    continue
                if self.closed.is_set() or not self.slots.acquire(blocking=False):
                    conn.close()
                    continue
                Thread(target=self.exchange, args=(conn,), daemon=True).start()

    def close(self):
        self.closed.set()
        try:
            self.endpoint.unlink(missing_ok=True)
        except OSError:
            pass  # A stale endpoint has no live listener.

        # Unblock accept without waiting for a renderer or client on the GUI thread.
        def wake():
            try:
                Client(self.address).close()
            except OSError:
                pass

        Thread(target=wake, daemon=True).start()
