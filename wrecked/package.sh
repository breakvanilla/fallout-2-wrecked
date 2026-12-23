#!/bin/zsh
# Makes the player zips in dist/ from the release builds in build-universal and build-windows (./build.sh), all in the work folder WRECKED_WORK_DIR (default build/ in the repo).
set -e
REPO="${0:A:h:h}"
WORK="${${WRECKED_WORK_DIR:-$REPO/build}:A}"
DIST="$WORK/dist"
APP="$WORK/build-universal/Wrecked Fallout 2.app"
EXE="$WORK/build-windows/Wrecked Fallout 2.exe"
DEPS="$WORK/build-universal/_deps"
PL_MPEG="$WORK/engine/third_party/pl_mpeg/LICENSE"
DATA="$REPO/wrecked/wrecked-fallout-2"
DATA_FILES=(sprites.dat crater.dat explosion.dat bomb.frm bomb_armed.frm bomb_inventory.frm bomb_inventory_armed.frm wrecked.ini)
MINGW_COPYING="${MINGW_COPYING:-$(brew --prefix mingw-w64)/COPYING}"
VERSION="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$APP/Contents/Info.plist")"
for binary in "$APP/Contents/MacOS/Wrecked Fallout 2" "$EXE"; do
  if strings -a "$binary" | grep -q -E 'WRECKED_TEST|DESTRUCT_TEST'; then
    echo "test build, not packaged: $binary"
    exit 1
  fi
done
for file in "$DEPS/sdl2-src/LICENSE.txt" "$DEPS/zlib-src/LICENSE" "$DEPS/fpattern-src/LICENSE" "$PL_MPEG" "$MINGW_COPYING"; do
  [ -f "$file" ] || { echo "missing licence: $file"; exit 1; }
done
for file in $DATA_FILES; do
  [ -f "$DATA/$file" ] || { echo "missing game data: $DATA/$file"; exit 1; }
done
command rm -rf "$DIST"
for platform in mac windows; do
  STAGE="$DIST/stage-$platform"
  mkdir -p "$STAGE/wrecked-fallout-2/LICENSES"
  for file in $DATA_FILES; do
    cp "$DATA/$file" "$STAGE/wrecked-fallout-2/"
  done
  cp "$REPO/wrecked/package/README.txt" "$STAGE/"
  cp "$REPO/LICENSE.md" "$STAGE/LICENSE-fallout2-ce.md"
  # The libraries linked into the program.
  cp "$DEPS/sdl2-src/LICENSE.txt" "$STAGE/wrecked-fallout-2/LICENSES/SDL2.txt"
  cp "$DEPS/zlib-src/LICENSE" "$STAGE/wrecked-fallout-2/LICENSES/zlib.txt"
  cp "$DEPS/fpattern-src/LICENSE" "$STAGE/wrecked-fallout-2/LICENSES/fpattern.txt"
  cp "$PL_MPEG" "$STAGE/wrecked-fallout-2/LICENSES/pl_mpeg.txt"
done
cp "$MINGW_COPYING" "$DIST/stage-windows/wrecked-fallout-2/LICENSES/mingw-w64.txt"
ditto "$APP" "$DIST/stage-mac/Wrecked Fallout 2.app"
# Not signed by Apple; an ad-hoc signature at least keeps the bundle whole.
codesign --force --deep --sign - "$DIST/stage-mac/Wrecked Fallout 2.app"
x86_64-w64-mingw32-strip -o "$DIST/stage-windows/Wrecked Fallout 2.exe" "$EXE"
# Windows readers want CRLF line ends.
(cd "$DIST/stage-windows" && perl -pi -e 's/\r?\n/\r\n/' README.txt LICENSE-fallout2-ce.md wrecked-fallout-2/wrecked.ini wrecked-fallout-2/LICENSES/*.txt)
(cd "$DIST/stage-mac" && ditto -c -k --norsrc . "$DIST/wrecked-fallout-2-$VERSION-mac.zip")
(cd "$DIST/stage-windows" && zip -qr -X "$DIST/wrecked-fallout-2-$VERSION-windows.zip" .)
command rm -rf "$DIST/stage-mac" "$DIST/stage-windows"
ls -la "$DIST"
