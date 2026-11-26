#!/usr/bin/env bash
# Renders, checks and packages every campus destination. Run from the project root (Giga model/):
#   bash campus-artifact/scene-source/render_campus.sh [destination ...]      (default: all six)
# Each journey is clearance-checked first; a journey that fails the check, or whose frames show a flash, stops the run.
set -euo pipefail
BLENDER="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"
SCENE=factory/Giga_Mines_Refining_Journey_v9.blend
SRC=campus-artifact/scene-source
OUT=factory/v9-journey
ASSETS=campus-artifact/public/assets
DESTS=("$@"); [ ${#DESTS[@]} -eq 0 ] && DESTS=(research quality people mechanical chemical warehouse)
win(){ (cd "$1" && pwd -W); }
mkdir -p "$OUT/stills" "$ASSETS"
first=1
for d in "${DESTS[@]}"; do
  echo "=== $d: clearance check"
  check=$("$BLENDER" -b "$SCENE" -P "$SRC/journey.py" -- --dest "$d" --check 2>&1 | grep -E "CROSS|NEAR|LOW|CHECK done")
  echo "$check"
  echo "$check" | grep -q "CHECK done issues 0" || { echo "STOP: $d fails the clearance check"; exit 1; }
  echo "=== $d: frames"
  "$BLENDER" -b "$SCENE" -P "$SRC/journey.py" -- --dest "$d" --render --width 1920 --samples 48 > "$OUT/$d/render.log" 2>&1
  [ "$(ls "$OUT/$d/frames" | wc -l)" -eq 192 ] || { echo "STOP: $d has $(ls "$OUT/$d/frames" | wc -l) frames"; exit 1; }
  scan=$("$BLENDER" -b --factory-startup -P "$SRC/scan_frames.py" -- "$(win "$OUT/$d/frames")" 2>&1 | grep SCAN)
  echo "$scan"
  echo "$scan" | grep -q "SCAN flags none" || { echo "STOP: $d frames show a flash or jump"; exit 1; }
  echo "=== $d: stills and video"
  if [ $first -eq 1 ]; then stillargs=(); first=0; else stillargs=(--interior-only); fi
  "$BLENDER" -b "$SCENE" -P "$SRC/journey.py" -- --dest "$d" --stills --width 2560 --samples 128 "${stillargs[@]}" 2>&1 | grep STILL
  "$BLENDER" -b --factory-startup -P "$SRC/encode.py" -- "$(win "$OUT/$d/frames")" "$(win "$ASSETS")" "$d" 2>&1 | grep ENCODED
  node campus-artifact/scripts/faststart.mjs "$ASSETS/$d-enter-1080.mp4" "$ASSETS/$d-enter-720.mp4" "$ASSETS/$d-exit-1080.mp4" "$ASSETS/$d-exit-720.mp4"
done
"$BLENDER" -b --factory-startup -P "$SRC/export_stills.py" -- "$(win "$OUT/stills")" "$(win "$ASSETS")" 2>&1 | grep -c STILL
node campus-artifact/scripts/make-scene.mjs
(cd campus-artifact && npm run build 2>&1 | tail -2)
echo "=== campus render complete"
