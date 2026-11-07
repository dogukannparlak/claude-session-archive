# Desktop app (optional)

The core viewer stays standard-library only. The desktop pieces are separate, optional layers:

| Layer | What it adds | Needs |
|---|---|---|
| `session_archive/service.py` | Start/stop the server in a background thread | nothing (stdlib) |
| `session_archive/desktop/` | `session-archive app`: the viewer in a native window | `pywebview` (extra `desktop`) |
| `packaging/macos/` | `Session Archive.app` and a `.dmg` | `pyinstaller` (extra `build`), macOS |

Remove `desktop/` and `packaging/` and the browser version is unchanged.

## 1. Native window

```bash
pip install ".[desktop]"
session-archive app            # same settings/.env as the browser version
session-archive app --width 1400 --height 900 --debug
```

The window starts the same loopback-only server on a random free port and closes it when you quit.
Without `pywebview`, the command prints an install hint and exits; nothing else is affected.

## 2. macOS `.app` and `.dmg`

```bash
make icon       # optional: render packaging/macos/icon.icns from favicon.svg
make app-build  # -> dist/Session Archive.app
make dmg        # -> also dist/Session-Archive-<version>.dmg
```

`build.sh` uses a throw-away virtualenv in `build/venv`. The static files are bundled with
`--add-data`, so the app needs no Python on the target Mac.

**Not signed or notarized.** On another Mac, Gatekeeper blocks the first launch: right-click the app,
choose *Open*. (On your own Mac, the locally built app opens normally.) Signing needs an Apple
Developer ID; add `--codesign-identity` to `build.sh` when you have one.

The app reads `~/.claude/projects` by default. A `.env` is only read from the current folder, which
for a double-clicked app is not useful; use real environment variables
(`SESSION_ARCHIVE_CLAUDE_FOLDERS=...`) or pass `--env-file` when running `session-archive app`.
