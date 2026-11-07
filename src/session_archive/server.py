"""Tiny HTTP layer: static files + a JSON API. Bound to localhost only.

Transcripts are read-only. The one thing that can be written is the settings file, and only when the
server was started with a ``settings_path`` (see ``settings_api.py``).
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import config as config_mod
from . import settings_api
from . import sources as sources_mod
from .parsing import iter_records
from .transcript import build_transcript

STATIC_DIR = Path(__file__).with_name("static")

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
}


def _static_routes():
    """Map URL path -> (file, content type) for every html/css/js/svg file under static/.

    Built once from a directory scan, so a request can only ever reach a file that
    exists in this table (no path traversal possible).
    """
    routes = {}
    for path in STATIC_DIR.rglob("*"):
        if path.suffix in CONTENT_TYPES and path.is_file():
            url = "/" + path.relative_to(STATIC_DIR).as_posix()
            routes[url] = (path, CONTENT_TYPES[path.suffix])
    routes["/"] = routes.pop("/index.html")
    return routes


STATIC_ROUTES = _static_routes()

ALLOWED_HOSTS = ("127.0.0.1", "localhost")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
        "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
}


MAX_BODY = 64 * 1024


def public_config(rules, settings=False, refresh=config_mod.DEFAULT_REFRESH_SECONDS):
    """What the frontend needs to draw sources: key, label and icon (never any paths)."""
    out = []
    for r in rules:
        icon = {"builtin": r.icon}
        if r.icon_file:
            icon = {"url": "/icons/user/%s%s" % (r.key, r.icon_file.suffix.lower())}
        out.append({"key": r.key, "label": r.label, "icon": icon})
    return {"sources": out, "settings": settings, "refresh": refresh}


def user_icon_routes(rules):
    """URL -> (file, content type) for the icon files named in the config (fixed at startup)."""
    return {
        "/icons/user/%s%s" % (r.key, r.icon_file.suffix.lower()): (r.icon_file, sources_mod.ICON_FILE_TYPES[r.icon_file.suffix.lower()])
        for r in rules if r.icon_file
    }


def make_handler(store, settings_path=None):
    def current_rules():  # read per request: the settings page can change the icons while running
        return store.sources or sources_mod.DEFAULT_RULES

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # keep the terminal quiet
            pass

        def _send(self, code, body, ctype="application/json; charset=utf-8"):
            data = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            for key, value in SECURITY_HEADERS.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(data)

        def _json(self, payload, code=200):
            self._send(code, json.dumps(payload, ensure_ascii=False))

        def _host_ok(self):
            # DNS-rebinding protection: only answer requests addressed to localhost.
            return (self.headers.get("Host") or "").split(":")[0] in ALLOWED_HOSTS

        def do_POST(self):
            if not self._host_ok():
                return self._send(403, "forbidden", "text/plain")
            if urlparse(self.path).path != "/api/settings" or not settings_path:
                return self._send(404, "not found", "text/plain")
            # CSRF: a web page on another origin cannot send JSON without a preflight (we answer none),
            # and we also refuse any request whose Origin is not this very server.
            origin = self.headers.get("Origin")
            if origin and urlparse(origin).netloc != self.headers.get("Host"):
                return self._send(403, "forbidden", "text/plain")
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                return self._json({"error": "expected application/json"}, 415)
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if not 0 < length <= MAX_BODY:
                return self._json({"error": "bad request size"}, 400)
            try:
                updates = json.loads(self.rfile.read(length))
                if not isinstance(updates, dict) or not all(isinstance(v, str) for v in updates.values()):
                    raise ValueError("expected an object of text values")
            except ValueError as exc:
                return self._json({"error": "bad request: %s" % exc}, 400)
            try:
                return self._json(settings_api.save(settings_path, store, updates))
            except config_mod.ConfigError as exc:
                return self._json({"error": str(exc)}, 422)
            except OSError as exc:
                return self._json({"error": "could not write %s: %s" % (settings_path, exc.strerror or exc)}, 500)

        def do_GET(self):
            if not self._host_ok():
                return self._send(403, "forbidden", "text/plain")

            url = urlparse(self.path)
            query = parse_qs(url.query)

            if url.path in STATIC_ROUTES:
                file, ctype = STATIC_ROUTES[url.path]
                return self._send(200, file.read_bytes(), ctype)
            user_icons = user_icon_routes(current_rules())
            if url.path in user_icons:
                file, ctype = user_icons[url.path]
                return self._send(200, file.read_bytes(), ctype)
            if url.path == "/api/config":
                return self._json(public_config(current_rules(), bool(settings_path), store.refresh_seconds))
            if url.path == "/api/settings" and settings_path:
                return self._json(settings_api.describe(settings_path))
            if url.path == "/api/sessions":
                return self._json(store.list_sessions())
            if url.path == "/api/search":
                return self._json(store.search(query.get("q", [""])[0]))
            if url.path.startswith("/api/session/"):
                path = store.find(url.path.rsplit("/", 1)[1])
                if not path:
                    return self._json({"error": "not found"}, 404)
                if query.get("raw"):
                    body = json.dumps(list(iter_records(path)), ensure_ascii=False, indent=1)
                    return self._send(200, body)
                info = store.summarize(path)
                return self._json({**info, "messages": build_transcript(path)})
            self._send(404, "not found", "text/plain")

    return Handler


def make_server(store, port, settings_path=None):
    """Create (but do not start) a server bound to 127.0.0.1 only.

    With ``settings_path`` (a ``.env`` file) the settings page is enabled and may write that one file.
    """
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(store, settings_path))
