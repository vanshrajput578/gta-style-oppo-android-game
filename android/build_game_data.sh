#!/bin/bash
# Exports the Godot project and unpacks it into the Gradle assets folder. Usage: GODOT=/path/to/godot ./build_game_data.sh
set -euo pipefail
cd "$(dirname "$0")"
GODOT="${GODOT:-/home/user/tools/godot/godot}"; OUT="$PWD/app/src/main/assets"; TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
"$GODOT" --headless --path ../game --export-pack Android "$TMP/data.zip"
[ -s "$TMP/data.zip" ]
rm -rf "$OUT"; mkdir -p "$OUT"; (cd "$OUT" && unzip -q "$TMP/data.zip")
[ -f "$OUT/project.binary" ] || { echo "project.binary missing"; exit 1; }
if find "$OUT" -path '*tools*' | grep -q .; then echo "test tools leaked into the build"; exit 1; fi
if find "$OUT" -name '*.s3tc.*' -o -name '*.bptc.*' | grep -q .; then echo "desktop textures leaked into the build"; exit 1; fi
du -sh "$OUT"
