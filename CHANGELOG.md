# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.7.0] - 2026-11-07

First public release. The unsigned macOS app is attached to the GitHub release.

### Added
- ↻ refresh button for the open conversation and automatic refresh of it (`REFRESH_SECONDS`, default 5, `0` = off).
  Only the open conversation is refreshed, never the session list; scroll position and open cards are kept.
- macOS app menu item "Settings… (⌘,)" in the desktop window.
- `START_IN=app` (and `--browser` to override): the `session-archive` command opens the desktop window.
- Settings page (⚙): edit `.env` from the viewer; folders, icons and idle time apply live. Per-user settings
  file when there is no `./.env`.
- Optional desktop window: `session-archive app` (extra `desktop`, `pywebview`).
- macOS `.app` / `.dmg` build via PyInstaller (`make app-build`, `make dmg`).
- `service.py`: run the server in a background thread (shared by the window and tests).

## [0.1.0] - 2026-11-04

First version (internal; never published as its own release).

### Added
- Local, read-only web viewer for Claude Code transcripts (`~/.claude/projects/*/*.jsonl`).
- Chat-style rendering: Markdown, code blocks with copy buttons, collapsible tool-call cards
  paired with their results.
- Titles identical to `claude --resume` (`ai-title` / `custom-title` records), with a
  fallback to the first human message.
- Separation of what you typed from what the harness injected (skill bodies, IDE context,
  task notifications, sub-agent reports, compaction summaries): the latter is collapsed
  under a "not written by you" note.
- An icon per session source plus a source filter: Claude Code app, terminal, Obsidian terminal
  (heuristic: working directory inside a vault), VS Code, SDK. Claude, Obsidian and VS Code use
  their real logos as SVG files (see `NOTICE.md`).
- Full-text search across all sessions, folder filter, branch and file size per session.
- First/last message dates, total span and active time (gaps over 15 minutes are ignored).
- Resizable, collapsible sidebar (drag, double-click to reset, Ctrl/Cmd+B).
- English and Turkish UI (auto-detected, switchable); dates follow the UI language.
- Theme button (follow system / light / dark), remembered per browser, no flash on load.
- Favicon.
- JSON export of a single session and a copy button for the `claude --resume` command.
- Configuration in one plain `.env` file (`on`/`off`, numbers, folder paths): port, folders, work-time
  threshold, a switch per source icon, and `FOLDER_ICONS` to give a folder its own icon (built-in
  name or your own image). Friendly error messages; see `docs/CONFIGURATION.md`.
- `session-archive backup`: copy-only backup of desktop-app sessions (never deletes), so Claude
  Code's age-based cleanup cannot remove them; `--projects-dir` can be repeated to browse live
  and backed-up sessions together.
- `scripts/make_demo_data.py` and `make demo`: synthetic data for screenshots; `?lang=` and `?theme=`
  URL parameters override language and theme for one page load. README screenshots are 2x.
- Security: loopback-only server, Host-header check (DNS rebinding), strict CSP,
  whitelisted static files, validated session ids.
- Unit tests (standard library only), CI workflow, contributor and security documents.
