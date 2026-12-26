#!/bin/bash
# Meter the film with four workers on two GPUs, unless exposure.json already belongs to this master and this metering code.
set -euo pipefail
cd "$(dirname "$0")/.."
BL=${BLENDER_BIN:-/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender}; HOST=${HOST_PY:-$HOME/media-env/bin/python}; N=4
if "$HOST" -c 'import sys; sys.path.insert(0, "."); from core import manifest, paths; e = manifest.load("post/exposure.json"); sys.exit(e.get("master") != manifest.sha(paths.PUBLISH + "/master.blend") or e.get("code") != manifest.metering())'; then
  echo "[meter] up to date"; exit 0
fi
. render/vram.sh
run() { "$BL" -t 12 -b --factory-startup --python-exit-code 1 -P render/meter.py -- "$@"; }
P=(); trap 'kill "${P[@]}" 2>/dev/null' INT TERM
for i in $(seq 0 $((N - 1))); do g=$((i % 2)); wait_vram "$g"; CUDA_VISIBLE_DEVICES=$g run part "$i" "$N" > "publish/.meter.$i.log" 2>&1 & P+=($!); done
for p in "${P[@]}"; do wait "$p" || { tail -n 4 publish/.meter.*.log; exit 1; }; done; rm -f publish/.meter.*.log
run merge "$N" | grep "\[meter\]"
