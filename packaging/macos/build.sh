#!/bin/sh
# Build "Session Archive.app" (and optionally a .dmg) with PyInstaller.
#   packaging/macos/build.sh          -> dist/Session Archive.app
#   packaging/macos/build.sh dmg      -> also dist/Session-Archive-<version>.dmg
# Uses a throw-away virtualenv (build/venv); nothing is installed into your system Python.
set -eu
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
cd "$ROOT"
PY=${PYTHON:-python3}
VENV=build/venv
VERSION=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' src/session_archive/__init__.py)

[ -d "$VENV" ] || "$PY" -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet ".[build]"

ICON_ARGS=""
[ -f packaging/macos/icon.icns ] && ICON_ARGS="--icon $ROOT/packaging/macos/icon.icns"

# shellcheck disable=SC2086
"$VENV/bin/pyinstaller" --noconfirm --clean --windowed --specpath build \
  --name "Session Archive" \
  --osx-bundle-identifier io.github.session-archive \
  $ICON_ARGS \
  --paths "$ROOT/src" \
  --add-data "$ROOT/src/session_archive/static:session_archive/static" \
  packaging/macos/entry.py

APP="dist/Session Archive.app"
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString $VERSION" "$APP/Contents/Info.plist" 2>/dev/null \
  || /usr/libexec/PlistBuddy -c "Add :CFBundleShortVersionString string $VERSION" "$APP/Contents/Info.plist"
echo "Built: $ROOT/$APP"

if [ "${1:-}" = "dmg" ]; then
  DMG="dist/Session-Archive-$VERSION.dmg"
  STAGE=$(mktemp -d)
  trap 'rm -rf "$STAGE"' EXIT
  cp -R "$APP" "$STAGE/"
  ln -s /Applications "$STAGE/Applications"
  rm -f "$DMG"
  hdiutil create -quiet -volname "Session Archive" -srcfolder "$STAGE" -format UDZO "$DMG"
  echo "Built: $ROOT/$DMG"
fi
