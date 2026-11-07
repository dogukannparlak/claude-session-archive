"""Run the viewer's HTTP server in a background thread.

Shared by every front end that is not the plain ``session-archive`` command (the desktop window,
tests). Standard library only, so the core stays dependency-free.
"""
import threading

from .server import make_server
from .store import SessionStore


class ServerHandle:
    """A started server: ``url`` to open, ``stop()`` to shut it down."""

    def __init__(self, server):
        self._server = server
        self.port = server.server_address[1]
        self.url = "http://127.0.0.1:%d/" % self.port
        self._thread = threading.Thread(target=server.serve_forever, name="session-archive-http", daemon=True)

    def start(self):
        self._thread.start()
        return self

    def stop(self):
        self._server.shutdown()
        self._server.server_close()


def start_background(roots, port=0, idle_seconds=None, sources=None, settings_path=None, refresh_seconds=None):
    """Start the server on ``port`` (0 = any free port) and return a running ``ServerHandle``."""
    kwargs = {}
    if idle_seconds is not None:
        kwargs["idle_seconds"] = idle_seconds
    if sources is not None:
        kwargs["sources"] = sources
    if refresh_seconds is not None:
        kwargs["refresh_seconds"] = refresh_seconds
    return ServerHandle(make_server(SessionStore(list(roots), **kwargs), port, settings_path)).start()
