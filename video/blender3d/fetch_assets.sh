#!/usr/bin/env bash
# What blender3d/intro.py needs, fetched once per machine (nothing here is committed):
#  - the man: Microsoft Rocketbox "Male_Adult_17" (MIT licence, https://github.com/microsoft/microsoft-rocketbox)
#  - Blender as a Python module (bpy) in its own venv
# Usage: blender3d/fetch_assets.sh     (ROCKETBOX and BVENV override where things go)
set -euo pipefail
ROCKETBOX=${ROCKETBOX:-$HOME/microsoft-rocketbox}
BVENV=${BVENV:-/tmp/bvenv}
if [ ! -d "$ROCKETBOX/Assets/Avatars/Adults/Male_Adult_17" ]; then
  GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 --filter=blob:none --sparse https://github.com/microsoft/microsoft-rocketbox "$ROCKETBOX"
  git -C "$ROCKETBOX" sparse-checkout set --no-cone '/Assets/Avatars/Adults/Male_Adult_17/' '/LICENSE.md'
fi
if [ ! -x "$BVENV/bin/python" ]; then
  uv venv --python 3.11 "$BVENV"
  uv pip install --python "$BVENV/bin/python" bpy==4.5.18 numpy==1.26.4 pillow
fi
echo "ready: $ROCKETBOX, $BVENV"
