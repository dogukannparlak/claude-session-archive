"""``session-archive app``: open the viewer in a native window instead of the browser.

The window is a thin shell: it starts the same local server as the browser version (random free
port, loopback only) and points a webview at it. When the window closes, the server stops.
"""
import argparse
import sys
from pathlib import Path

from .. import __version__, config
from ..service import start_background
from . import menu

TITLE = "Session Archive"
INSTALL_HINT = (
    "The desktop window needs the optional 'pywebview' package.\n"
    '  Install it with:  pip install "claude-session-archive[desktop]"\n'
    "  Or use the browser version: session-archive"
)


def available():
    """True if the optional ``pywebview`` package can be imported."""
    try:
        import webview  # noqa: F401
    except ImportError:
        return False
    return True


def _import_webview():
    """Import pywebview lazily so the rest of the package never depends on it."""
    try:
        import webview
    except ImportError:
        sys.exit(INSTALL_HINT)
    return webview


def build_parser():
    parser = argparse.ArgumentParser(prog="session-archive app", description="Session Archive in a native window.")
    parser.add_argument("--projects-dir", action="append", help="transcript folder; repeat for a backup folder (as for the viewer)")
    parser.add_argument("--env-file", metavar="PATH", help="settings file (default: ./.env if it exists)")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=840)
    parser.add_argument("--debug", action="store_true", help="enable the web inspector")
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    return parser


def run(settings, roots, width=1280, height=840, debug=False):
    """Start the server and show the window until it is closed."""
    webview = _import_webview()
    handle = start_background(roots, idle_seconds=settings.idle_seconds, sources=settings.sources,
                              settings_path=settings.settings_path, refresh_seconds=settings.refresh_seconds)
    try:
        window = webview.create_window(TITLE, handle.url, width=width, height=height, min_size=(720, 480))
        webview.start(menu.install, window, debug=debug)
    finally:
        handle.stop()


def main(argv=None):
    args = build_parser().parse_args(sys.argv[1:] if argv is None else list(argv))
    _import_webview()  # fail early with a hint, before reading anything

    try:
        settings = config.load_settings(args.env_file)
    except config.ConfigError as exc:
        sys.exit("Configuration error: %s" % exc)
    roots = [Path(p).expanduser() for p in args.projects_dir] if args.projects_dir else settings.roots()
    missing = [r for r in roots if not r.is_dir()]
    if missing:
        sys.exit("Transcripts directory not found: %s\nSet --projects-dir or CLAUDE_FOLDERS in .env." % missing[0])
    for warning in settings.warnings:
        print("Warning: %s" % warning, file=sys.stderr)
    run(settings, roots, args.width, args.height, args.debug)


if __name__ == "__main__":
    main()
