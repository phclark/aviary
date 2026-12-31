"""A local stand-in for GitHub's release list and downloads."""

import hashlib
import json
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from types import SimpleNamespace

from starling.update import PLATFORM, REPO


def entry(base, version, names, **fields):
    tag = f"starling-v{version}"
    return {
        "tag_name": tag,
        "draft": False,
        "prerelease": False,
        "assets": [
            {
                "name": name,
                "size": 0,
                "browser_download_url": f"{base}/{REPO}/releases/download/{tag}/{name}",
            }
            for name in names
        ],
        **fields,
    }


@contextmanager
def serve(archive=None, version="9.9.9", digest=None):
    """Publish one archive. Every request is kept for the caller to inspect."""
    name = f"Starling-{version}-{PLATFORM}.zip"
    data = archive.read_bytes() if archive else b""
    sums = f"{digest or hashlib.sha256(data).hexdigest()}  {name}\n".encode()
    state = SimpleNamespace(requests=[], name=name)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            state.requests.append((self.path, dict(self.headers)))
            if self.path == f"/repos/{REPO}/releases?per_page=30":
                body = json.dumps(state.releases).encode()
            elif self.path.endswith("/SHA256SUMS.txt"):
                body = sums
            elif self.path.endswith("/" + name):
                body = data
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    state.url = f"http://127.0.0.1:{server.server_port}"
    state.list = f"{state.url}/repos/{REPO}/releases?per_page=30"
    state.releases = [entry(state.url, version, [name, "SHA256SUMS.txt"])]
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield state
    finally:
        server.shutdown()
        server.server_close()
