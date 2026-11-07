#!/bin/sh
# Build "Session Archive.app" with PyInstaller.
#   packaging/macos/build.sh          -> dist/Session Archive.app
#   packaging/macos/build.sh dmg      -> also dist/Session-Archive-<version>.dmg
#   packaging/macos/build.sh install  -> replace /Applications/Session Archive.app (quits it first)
# With "dmg" or "install" the loose dist/Session Archive.app is removed at the end: a second copy of the
# app anywhere on disk shows up as a duplicate icon in Launchpad.
# Uses a throw-away virtualenv (build/venv); nothing is installed into your system Python.
set -eu
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
cd "$ROOT"
PY=${PYTHON:-python3}
VENV=build/venv
VERSION=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' src/session_archive/__init__.py)

# Keep build output out of Spotlight and Launchpad, so the app only shows up once (in /Applications).
mkdir -p dist build
touch dist/.metadata_never_index build/.metadata_never_index
LSREGISTER=/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister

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
"$LSREGISTER" -u "$APP" 2>/dev/null || true
echo "Built: $ROOT/$APP"

WANT_DMG=0; WANT_INSTALL=0
for arg in "$@"; do
  [ "$arg" = dmg ] && WANT_DMG=1
  [ "$arg" = install ] && WANT_INSTALL=1
done

if [ "$WANT_DMG" = 1 ]; then
  DMG="dist/Session-Archive-$VERSION.dmg"
  STAGE=$(mktemp -d)
  trap 'rm -rf "$STAGE"' EXIT
  cp -R "$APP" "$STAGE/"
  ln -s /Applications "$STAGE/Applications"
  rm -f "$DMG"
  hdiutil create -quiet -volname "Session Archive" -srcfolder "$STAGE" -format UDZO "$DMG"
  "$LSREGISTER" -u "/Volumes/Session Archive" 2>/dev/null || true
  echo "Built: $ROOT/$DMG"
fi

if [ "$WANT_INSTALL" = 1 ]; then
  pkill -f "/Session Archive.app/Contents/MacOS" 2>/dev/null || true
  sleep 1
  rm -rf "/Applications/Session Archive.app"
  cp -R "$APP" /Applications/
  echo "Installed: /Applications/Session Archive.app"
fi

if [ "$WANT_DMG" = 1 ] || [ "$WANT_INSTALL" = 1 ]; then
  rm -rf "$APP" "dist/Session Archive"
  "$LSREGISTER" -u "$ROOT/$APP" 2>/dev/null || true
fi
