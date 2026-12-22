#!/usr/bin/env bash
# Renders the 3D intro frames of a project into <project>/intro3d/ (both halves at once).
# Usage: blender3d/render_intro.sh projects/<name> [scale] [samples]
# scale 0.6667 = 720x1280 upscaled to 1080x1920. Frames that already exist are kept: delete intro3d/ to redo.
set -euo pipefail
cd "$(dirname "$0")/.."
PROJ=${1:?usage: blender3d/render_intro.sh projects/<name> [scale] [samples]}
SCALE=${2:-0.6667}
SAMPLES=${3:-20}
AVATAR=${ROCKETBOX:-$HOME/microsoft-rocketbox}/Assets/Avatars/Adults/Male_Adult_17
PY=${BVENV:-/tmp/bvenv}/bin/python
OUT=$PROJ/intro3d
mkdir -p "$OUT"
for part in A B; do
  "$PY" -I blender3d/intro.py --part $part --avatar "$AVATAR" --out "$OUT" --scale "$SCALE" --samples "$SAMPLES" > "$OUT/$part.log" 2>&1 &
  eval "pid_$part=$!"
done
wait "$pid_A"; wait "$pid_B"
rm -rf "$OUT/tmp"
echo "frames: $(ls "$OUT"/*.jpg | wc -l)"
