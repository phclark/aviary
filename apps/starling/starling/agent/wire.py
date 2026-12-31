"""One local endpoint per running Starling window. JSON bytes only, never pickle."""

import json
import os
import sys
from concurrent.futures import Future
from multiprocessing.connection import Client
from pathlib import Path
from threading import Thread
from time import monotonic

LIMIT = 8 * 1024 * 1024


def directory():
    if "STARLING_AGENT_DIR" in os.environ:
        return Path(os.environ["STARLING_AGENT_DIR"])
    if sys.platform == "win32":
        base = Path(os.environ["LOCALAPPDATA"])
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
    else:
        base = Path.home() / ".local/share"
    return base / "Starling" / "Agent"


def encode(message):
    data = json.dumps(message, allow_nan=False, ensure_ascii=False).encode()
    if len(data) > LIMIT:
        raise ValueError("Request or result is too large. Work in smaller sections.")
    return data


class InvalidEndpoint(ValueError):
    """An incomplete discovery file cannot identify a window."""


def start_request(endpoint, data, timeout):
    deadline = monotonic() + timeout
    result = Future()

    def exchange():
        try:
            info = json.loads(endpoint.read_bytes())
            address = info["address"]
            key = bytes.fromhex(info["key"])
            prefix = "\\\\.\\pipe\\" if os.name == "nt" else "/tmp/"
            if address != prefix + endpoint.stem or len(key) != 32:
                raise InvalidEndpoint()
        except (ValueError, TypeError, KeyError) as exc:
            raise InvalidEndpoint() from exc

        with Client(address, authkey=key) as conn:
            if monotonic() >= deadline:
                raise TimeoutError("Connection timed out.")
            conn.send_bytes(encode(data))
            if not conn.poll(max(0, deadline - monotonic())):
                raise TimeoutError("Starling did not respond.")
            response = json.loads(conn.recv_bytes(LIMIT))
        if "error" in response:
            raise ValueError(response["error"])
        return response["result"]

    def run():
        try:
            result.set_result(exchange())
        except Exception as exc:  # noqa: BLE001 - forward failures to the MCP call
            result.set_exception(exc)

    # Client() can block before a Connection exists. Give the caller a deadline
    # for the entire exchange and never transmit a late edit after that deadline.
    Thread(target=run, daemon=True).start()
    return result


def request(endpoint, data, timeout=20):
    return start_request(endpoint, data, timeout).result(timeout=timeout)
