"""Settings from one simple file: ``.env`` (``NAME=value`` lines).

Order of precedence: command-line flag > real environment variable > ``.env`` file > default.

Values are written the easy way: ``on``/``off`` for switches, a number for numbers, a folder or file
path for paths (``~`` works; several paths are separated by commas). See ``.env.example``.

In the file you write short names (``PORT=8765``). Real environment variables use the same names with
a ``SESSION_ARCHIVE_`` prefix (``SESSION_ARCHIVE_PORT=8765``), so they never clash with other tools.
"""
import os
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .sources import BUILTIN_ICONS, ICON_FILE_TYPES, MAX_ICON_BYTES, SourceConfigError, default_rules, parse_sources

PREFIX = "SESSION_ARCHIVE_"
DEFAULT_PORT = 8765
DEFAULT_IDLE_MINUTES = 15
DEFAULT_REFRESH_SECONDS = 5  # auto-refresh of the open conversation; 0 = off
IDLE_SECONDS = DEFAULT_IDLE_MINUTES * 60  # the default, for callers that need the plain number

# Characters kept per tool input / tool result / message in the transcript API.
MAX_TOOL_INPUT = 3000
MAX_TOOL_RESULT = 4000
MAX_MESSAGE = 6000

# Switches that show or hide a built-in source icon. Off = no separate icon: the session falls
# through to the next matching source (e.g. Obsidian off -> Terminal).
SOURCE_SWITCHES = {
    "SHOW_APP": "desktop",
    "SHOW_OBSIDIAN": "obsidian",
    "SHOW_TERMINAL": "terminal",
    "SHOW_VSCODE": "vscode",
    "SHOW_SDK": "sdk",
}
NUMBERS = ("PORT", "IDLE_MINUTES", "REFRESH_SECONDS")
SWITCHES = ("OPEN_BROWSER",) + tuple(SOURCE_SWITCHES)
CHOICES = {"START_IN": ("browser", "app")}  # where the `session-archive` command shows the viewer
PATHS = ("CLAUDE_FOLDERS", "BACKUP_FOLDER", "APP_INDEX_FOLDER", "FOLDER_ICONS")
KNOWN = NUMBERS + SWITCHES + PATHS + tuple(CHOICES)

TRUE_WORDS = ("on", "yes", "true", "1")
FALSE_WORDS = ("off", "no", "false", "0")


class ConfigError(ValueError):
    """A setting has an invalid value. The message names the setting and says what to write."""


# -- reading the file ----------------------------------------------------------------------------
def parse_dotenv(text):
    """Parse ``NAME=value`` lines (comments with ``#``, optional quotes and ``export``). Returns a dict."""
    values = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        key, sep, value = line.partition("=")
        key = key.strip()
        if not sep or not key:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        else:
            value = value.split(" #", 1)[0].rstrip()  # a trailing "# comment"
        values[key] = value
    return values


def read_dotenv(path):
    """Values from a ``.env`` file; ``{}`` if it does not exist."""
    path = Path(path)
    if not path.is_file():
        return {}
    return parse_dotenv(path.read_text(encoding="utf-8", errors="replace"))


def _short(name):
    """``SESSION_ARCHIVE_PORT`` and ``PORT`` are the same setting."""
    name = name.strip().upper()
    return name[len(PREFIX):] if name.startswith(PREFIX) else name


# -- typed getters -------------------------------------------------------------------------------
def _number(values, name, default, minimum):
    raw = values.get(name)
    if raw in (None, ""):
        return default
    try:
        number = int(raw)
    except ValueError:
        raise ConfigError("%s: write a whole number, for example %s=%d (you wrote %r)" % (name, name, default, raw))
    if number < minimum:
        raise ConfigError("%s: must be at least %d (you wrote %d)" % (name, minimum, number))
    return number


def _switch(values, name, default=True):
    raw = values.get(name)
    if raw in (None, ""):
        return default
    word = raw.strip().lower()
    if word in TRUE_WORDS:
        return True
    if word in FALSE_WORDS:
        return False
    raise ConfigError("%s: write on or off (you wrote %r)" % (name, raw))


def _choice(values, name, default):
    raw = values.get(name)
    if raw in (None, ""):
        return default
    word = raw.strip().lower()
    if word not in CHOICES[name]:
        raise ConfigError("%s: write one of %s (you wrote %r)" % (name, ", ".join(CHOICES[name]), raw))
    return word


def _list(raw):
    return [item.strip() for item in raw.split(",") if item.strip()] if raw else []


def _paths(values, name, base):
    """Comma-separated paths -> absolute-ish ``Path`` list. ``~`` expands; relative = relative to ``base``."""
    out = []
    for item in _list(values.get(name)):
        path = Path(item).expanduser()
        out.append(path if path.is_absolute() or base is None else base / path)
    return out


def default_projects_dir(environ=None):
    """``<config dir>/projects`` where the config dir is ``$CLAUDE_CONFIG_DIR`` or ``~/.claude``."""
    environ = os.environ if environ is None else environ
    base = environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")
    return Path(base).expanduser() / "projects"


# -- FOLDER_ICONS ----------------------------------------------------------------------------------
def _folder_rules(raw, base):
    """``FOLDER_ICONS=~/work=server, ~/client-x=./x.svg`` -> source rules (checked before the defaults).

    Each item is ``folder=icon`` where icon is a built-in icon name or the path of your own image.
    """
    items, used = [], set()
    for entry in _list(raw):
        folder, sep, icon = entry.rpartition("=")
        folder, icon = folder.strip(), icon.strip()
        if not sep or not folder or not icon:
            raise ConfigError("FOLDER_ICONS: write folder=icon, for example ~/work=server (you wrote %r)" % entry)
        name = Path(folder).expanduser().name or "folder"
        slug = "folder-" + "".join(c if c.isalnum() else "-" for c in name.lower())
        key, n = slug, 2
        while key in used:  # two folders with the same name get -2, -3, ...
            key, n = "%s-%d" % (slug, n), n + 1
        used.add(key)
        item = {"key": key, "label": name, "match": {"cwd_prefix": [str(Path(folder).expanduser())]}}
        if icon in BUILTIN_ICONS:
            item["icon"] = icon
        else:
            path = Path(icon).expanduser()
            path = path if path.is_absolute() or base is None else base / path
            if path.suffix.lower() not in ICON_FILE_TYPES:
                raise ConfigError("FOLDER_ICONS: %r is not an icon name. Use one of: %s, or the path of an "
                                  ".svg/.png/.webp/.jpg file" % (icon, ", ".join(BUILTIN_ICONS)))
            if not path.is_file():
                raise ConfigError("FOLDER_ICONS: icon file not found: %s" % path)
            if path.stat().st_size > MAX_ICON_BYTES:
                raise ConfigError("FOLDER_ICONS: icon file is too large (max %d KB): %s" % (MAX_ICON_BYTES // 1024, path))
            item["icon_file"] = str(path)
        items.append(item)
    try:
        return parse_sources(items)[:-1]  # drop the automatic "other"; it is added once at the end
    except SourceConfigError as exc:
        raise ConfigError("FOLDER_ICONS: %s" % exc)


@dataclass
class Settings:
    port: int = DEFAULT_PORT
    projects_dirs: list = field(default_factory=list)  # empty = use default_projects
    open_browser: bool = True
    start_in: str = "browser"  # "app": the plain command opens the desktop window instead of the browser
    idle_seconds: int = IDLE_SECONDS
    refresh_seconds: int = DEFAULT_REFRESH_SECONDS
    backup_dir: Path = None
    app_indexes: list = field(default_factory=list)  # empty = the built-in default
    sources: list = field(default_factory=default_rules)  # SourceRule list, `other` last
    env_file: Path = None  # the .env that was read, if any
    settings_path: Path = None  # where the settings page saves (the .env in use, or the per-user file)
    warnings: list = field(default_factory=list)  # e.g. unknown names in the file
    default_projects: Path = None

    def roots(self):
        """Transcript folders to read."""
        return self.projects_dirs or [self.default_projects]


def user_config_file(environ=None):
    """Per-user settings file: used when there is no ``./.env`` (e.g. in the double-clicked desktop app).

    ``~/Library/Application Support/Session Archive/.env`` on macOS, ``$XDG_CONFIG_HOME/session-archive/.env``
    (default ``~/.config``) elsewhere. With an explicit ``environ`` (tests) only its ``HOME`` counts, and
    ``None`` is returned when it has none, so a test never sees the real file.
    """
    if environ is None:
        home = Path.home()
        environ = os.environ
    elif environ.get("HOME"):
        home = Path(environ["HOME"])
    else:
        return None
    if sys.platform == "darwin":
        return home / "Library" / "Application Support" / "Session Archive" / ".env"
    return Path(environ.get("XDG_CONFIG_HOME") or home / ".config") / "session-archive" / ".env"


def settings_from_values(values, base=None, environ=None, env_file=None, settings_path=None, warnings=()):
    """Typed :class:`Settings` from ``{SHORT_NAME: text}``. Raises :class:`ConfigError`."""
    environ = os.environ if environ is None else environ
    hidden = {key for name, key in SOURCE_SWITCHES.items() if not _switch(values, name)}
    sources = _folder_rules(values.get("FOLDER_ICONS"), base) + [r for r in default_rules() if r.key not in hidden]
    return Settings(
        port=_number(values, "PORT", DEFAULT_PORT, 0),
        projects_dirs=_paths(values, "CLAUDE_FOLDERS", base),
        open_browser=_switch(values, "OPEN_BROWSER"),
        start_in=_choice(values, "START_IN", "browser"),
        idle_seconds=_number(values, "IDLE_MINUTES", DEFAULT_IDLE_MINUTES, 1) * 60,
        refresh_seconds=_number(values, "REFRESH_SECONDS", DEFAULT_REFRESH_SECONDS, 0),
        backup_dir=(_paths(values, "BACKUP_FOLDER", base) or [None])[0],
        app_indexes=_paths(values, "APP_INDEX_FOLDER", base),
        sources=sources,
        env_file=env_file,
        settings_path=settings_path,
        warnings=list(warnings),
        default_projects=default_projects_dir(environ),
    )


def env_overrides(environ=None):
    """Settings given by real ``SESSION_ARCHIVE_*`` environment variables: ``{SHORT_NAME: value}``."""
    environ = os.environ if environ is None else environ
    return {_short(k): v for k, v in environ.items() if k.upper().startswith(PREFIX) and v != "" and _short(k) in KNOWN}


def load_settings(dotenv_path=None, environ=None):
    """Build :class:`Settings` from a ``.env`` file and the environment.

    The file is ``dotenv_path`` if given, else ``./.env`` if it exists, else the per-user file
    (:func:`user_config_file`) if it exists. Raises :class:`ConfigError` with a message that names the
    setting and says what to write.
    """
    explicit = dotenv_path is not None
    if explicit:
        path = Path(dotenv_path)
    elif Path(".env").is_file():
        path = Path(".env")
    else:
        user = user_config_file(environ)
        path = user if user is not None and user.is_file() else Path(".env")
    from_file = {_short(k): v for k, v in read_dotenv(path).items()}
    base = path.resolve().parent if path.is_file() else None

    warnings = ["%s: unknown setting %s (ignored)" % (path.name, k) for k in from_file if k not in KNOWN]
    values = dict(from_file)
    values.update(env_overrides(environ))  # only the prefixed names, so PORT etc. never clash

    if explicit or path.is_file():
        save_to = path
    else:
        save_to = user_config_file(environ) or path
    return settings_from_values(values, base, environ, path if path.is_file() else None, save_to, warnings)


# -- writing the file (used by the settings page) -------------------------------------------------
LINE_RE = re.compile(r"\s*(?:export\s+)?([A-Za-z_]+)\s*=")


def _dotenv_line(key, value):
    if "\n" in value or "\r" in value:
        raise ConfigError("%s: the value must be on one line" % key)
    needs_quotes = value != value.strip() or " #" in value or value[:1] in "\"'" or value[-1:] in "\"'"
    if not needs_quotes:
        return "%s=%s" % (key, value)
    if '"' not in value:
        return '%s="%s"' % (key, value)
    if "'" not in value:
        return "%s='%s'" % (key, value)
    raise ConfigError("%s: the value cannot contain both ' and \"" % key)


def write_settings(path, updates):
    """Change settings in the ``.env`` at ``path`` and keep everything else (comments, other lines).

    ``updates`` is ``{SHORT_NAME: text}``; an empty text removes the line (back to the default). The new
    values are checked first (:class:`ConfigError`, nothing written). An existing file is copied to
    ``<name>.bak`` before it is replaced.
    """
    path = Path(path)
    bad = [k for k in updates if k not in KNOWN]
    if bad:
        raise ConfigError("unknown setting: %s" % ", ".join(sorted(bad)))
    merged = {_short(k): v for k, v in read_dotenv(path).items()}
    for key, value in updates.items():
        value = str(value).strip()
        if value:
            merged[key] = value
        else:
            merged.pop(key, None)
    settings = settings_from_values(merged, path.resolve().parent)  # raises ConfigError
    for folder in settings.projects_dirs:
        if not folder.is_dir():
            raise ConfigError("CLAUDE_FOLDERS: folder not found: %s" % folder)

    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []
    pending = {k: str(v).strip() for k, v in updates.items()}
    done, out = set(), []
    for line in lines:
        m = LINE_RE.match(line)
        key = _short(m.group(1)) if m else None
        if key in pending:  # replace the first line of this setting, drop repeats
            if pending[key] and key not in done:
                out.append(_dotenv_line(key, pending[key]))
                done.add(key)
            continue
        out.append(line)
    out.extend(_dotenv_line(k, v) for k, v in pending.items() if v and k not in done)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        shutil.copy2(path, path.with_name(path.name + ".bak"))
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".env.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write("\n".join(out) + "\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def projects_dir(override=None):
    """Single transcript folder: ``override`` or the default. Kept for simple callers."""
    if override:
        return Path(override).expanduser()
    return default_projects_dir()
