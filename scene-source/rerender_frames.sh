#!/usr/bin/env bash
# Re-renders chosen frames of chosen journeys after a scene fix, then re-checks, re-encodes and repackages them.
# Run from the project root (Giga model/):
#   bash campus-artifact/scene-source/rerender_frames.sh research=0-110+overview quality=55-119,160-191+still warehouse=all+still
# Each argument is <destination>=<first-last>[,<first-last>...] (or =all), with +still to re-render that journey's
# still too and +overview to re-render its still and the shared overview still.
# Only frames and stills older than the scene file are replaced, so the same command can be rerun after a stop.
# Replaced frames are moved to <destination>/frames-replaced; any other missing frames are rendered as well.
set -euo pipefail
BLENDER="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"
SCENE=factory/Giga_Mines_Refining_Journey_v9.blend
SRC=campus-artifact/scene-source
OUT=factory/v9-journey
ASSETS=campus-artifact/public/assets
win(){ (cd "$1" && pwd -W); }
for arg in "$@"; do
  d=${arg%%=*}; spec=${arg#*=}; still=0; overview=0
  while [[ $spec == *+* ]]; do
    case ${spec##*+} in still) still=1;; overview) still=1; overview=1;; *) echo "STOP: unknown option in $arg"; exit 1;; esac
    spec=${spec%+*}
  done
  [ "$spec" = all ] && spec=0-191
  echo "=== $d: clearance check"
  check=$("$BLENDER" -b "$SCENE" -P "$SRC/journey.py" -- --dest "$d" --check 2>&1 | grep -E "CROSS|NEAR|LOW|CHECK done")
  echo "$check"
  echo "$check" | grep -q "CHECK done issues 0" || { echo "STOP: $d fails the clearance check"; exit 1; }
  mkdir -p "$OUT/$d/frames-replaced"
  n=0
  for r in ${spec//,/ }; do
    for ((f=${r%-*}; f<=${r#*-}; f++)); do
      p=$(printf "%s/%s/frames/%04d.png" "$OUT" "$d" "$f")
      if [ -f "$p" ] && [ "$p" -ot "$SCENE" ]; then mv -f "$p" "$OUT/$d/frames-replaced/"; n=$((n+1)); fi
    done
  done
  echo "=== $d: re-rendering $n frames ($spec), $(ls "$OUT/$d/frames" | wc -l) kept"
  "$BLENDER" -b "$SCENE" -P "$SRC/journey.py" -- --dest "$d" --render --width 1920 --samples 48 > "$OUT/$d/render.log" 2>&1
  [ "$(ls "$OUT/$d/frames" | wc -l)" -eq 192 ] || { echo "STOP: $d has $(ls "$OUT/$d/frames" | wc -l) frames"; exit 1; }
  scan=$("$BLENDER" -b --factory-startup -P "$SRC/scan_frames.py" -- "$(win "$OUT/$d/frames")" 2>&1 | grep SCAN)
  echo "$scan"
  echo "$scan" | grep -q "SCAN flags none" || { echo "STOP: $d frames show a flash or jump"; exit 1; }
  if [ $overview -eq 1 ] && [ "$OUT/stills/overview.png" -ot "$SCENE" ]; then
    "$BLENDER" -b "$SCENE" -P "$SRC/journey.py" -- --dest "$d" --stills --width 2560 --samples 128 2>&1 | grep STILL
  elif [ $still -eq 1 ] && [ "$OUT/stills/$d.png" -ot "$SCENE" ]; then
    "$BLENDER" -b "$SCENE" -P "$SRC/journey.py" -- --dest "$d" --stills --width 2560 --samples 128 --interior-only 2>&1 | grep STILL
  fi
  "$BLENDER" -b --factory-startup -P "$SRC/encode.py" -- "$(win "$OUT/$d/frames")" "$(win "$ASSETS")" "$d" 2>&1 | grep ENCODED
  node campus-artifact/scripts/faststart.mjs "$ASSETS/$d-enter-1080.mp4" "$ASSETS/$d-enter-720.mp4" "$ASSETS/$d-exit-1080.mp4" "$ASSETS/$d-exit-720.mp4"
done
"$BLENDER" -b --factory-startup -P "$SRC/export_stills.py" -- "$(win "$OUT/stills")" "$(win "$ASSETS")" 2>&1 | grep -c STILL
node campus-artifact/scripts/make-scene.mjs
(cd campus-artifact && npm run build 2>&1 | tail -2)
echo "=== re-render complete"
