#!/usr/bin/env bash
# Renders the 3D intro frames of a project into <project>/intro3d/ (three jobs at once).
# Usage: blender3d/render_intro.sh projects/<name> [scale] [samples]
# Full 1080x1920 takes about 2 h on 4 CPUs (scale 0.6667 = 720x1280 upscaled, about 1 h).
# Frames that already exist are kept, so a stopped run picks up where it left off: delete intro3d/ to redo.
set -euo pipefail
cd "$(dirname "$0")/.."
PROJ=${1:?usage: blender3d/render_intro.sh projects/<name> [scale] [samples]}
SCALE=${2:-1.0}
SAMPLES=${3:-20}
AVATAR=${ROCKETBOX:-$HOME/microsoft-rocketbox}/Assets/Avatars/Adults/Male_Adult_17
PY=${BVENV:-/tmp/bvenv}/bin/python
OUT=$PROJ/intro3d
mkdir -p "$OUT"
pids=()
for job in "A 0-64" "A 65-129" "B 130-275"; do
  read -r part range <<< "$job"
  "$PY" -I blender3d/intro.py --part "$part" --range "$range" --threads 2 --avatar "$AVATAR" --out "$OUT" \
    --scale "$SCALE" --samples "$SAMPLES" > "$OUT/$part-$range.log" 2>&1 &
  pids+=($!)
done
for p in "${pids[@]}"; do wait "$p"; done
rm -rf "$OUT/tmp"
echo "frames: $(ls "$OUT"/*.jpg | wc -l)"
