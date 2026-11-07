"""What the settings page reads and saves: the form fields, the file, and applying changes live.

Standard library only. The HTTP part lives in ``server.py``; this module knows nothing about HTTP.
"""
from . import backup, config

# (key, kind, group). The browser builds the form from this list, so a new setting needs one line here
# plus its two texts (``set.<KEY>``, ``set.<KEY>.h``) in ``static/js/i18n.js``.
FIELDS = (
    ("CLAUDE_FOLDERS", "paths", "folders"),
    ("BACKUP_FOLDER", "path", "folders"),
    ("APP_INDEX_FOLDER", "path", "folders"),
    ("SHOW_APP", "switch", "icons"),
    ("SHOW_OBSIDIAN", "switch", "icons"),
    ("SHOW_TERMINAL", "switch", "icons"),
    ("SHOW_VSCODE", "switch", "icons"),
    ("SHOW_SDK", "switch", "icons"),
    ("FOLDER_ICONS", "text", "icons"),
    ("IDLE_MINUTES", "number", "time"),
    ("REFRESH_SECONDS", "number", "time"),
    ("START_IN", "choice", "browser"),
    ("PORT", "number", "browser"),
    ("OPEN_BROWSER", "switch", "browser"),
)
RESTART_KEYS = ("PORT", "OPEN_BROWSER", "START_IN")  # only read when the program starts
assert {f[0] for f in FIELDS} == set(config.KNOWN)


def _defaults(environ=None):
    return {
        "CLAUDE_FOLDERS": str(config.default_projects_dir(environ)),
        "BACKUP_FOLDER": str(backup.default_backup_dir()),
        "APP_INDEX_FOLDER": str(backup.default_app_index()),
        "IDLE_MINUTES": str(config.DEFAULT_IDLE_MINUTES),
        "REFRESH_SECONDS": str(config.DEFAULT_REFRESH_SECONDS),
        "PORT": str(config.DEFAULT_PORT),
        "FOLDER_ICONS": "",
        "START_IN": "browser",
        **{k: "on" for k, kind, _ in FIELDS if kind == "switch"},
    }


def describe(path, environ=None):
    """The form: where the file is, and each field's current value, default and whether the environment overrides it."""
    values = {config._short(k): v for k, v in config.read_dotenv(path).items()}
    forced = config.env_overrides(environ)
    defaults = _defaults(environ)
    return {
        "path": str(path),
        "exists": path.is_file(),
        "fields": [
            {"key": k, "kind": kind, "group": group, "value": values.get(k, ""), "default": defaults[k], "env": k in forced,
             **({"options": list(config.CHOICES[k])} if kind == "choice" else {})}
            for k, kind, group in FIELDS
        ],
    }


def save(path, store, updates, environ=None):
    """Write ``updates`` to the file, then apply them to the running ``store``.

    Returns ``{"restart": bool, "form": describe(...)}``; raises :class:`config.ConfigError` and writes
    nothing if a value is invalid.
    """
    config.write_settings(path, updates)
    settings = config.load_settings(path, environ=environ)
    apply_to(store, settings)
    return {"restart": any(k in updates for k in RESTART_KEYS), "form": describe(path, environ)}


def apply_to(store, settings):
    """Switch a running ``SessionStore`` to new folders, icons and idle time (no restart needed)."""
    store.roots = list(settings.roots())
    store.idle_seconds = settings.idle_seconds
    store.refresh_seconds = settings.refresh_seconds
    store.sources = settings.sources
    store.clear_cache()
