#!/bin/bash
# Meter the film with one worker on each GPU, unless exposure.json already belongs to this scene (master and libraries) and this metering code.
set -euo pipefail
cd "$(dirname "$0")/.."
BL=${BLENDER_BIN:-/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender}; HOST=${HOST_PY:-$HOME/media-env/bin/python}; N=2
if "$HOST" -c 'import sys; sys.path.insert(0, "."); from core import manifest; e = manifest.load("post/exposure.json"); sys.exit(e.get("scene") != manifest.scene() or e.get("code") != manifest.metering())'; then
  echo "[meter] up to date"; exit 0
fi
. render/vram.sh
run() { "$BL" -t 12 -b --factory-startup --python-exit-code 1 -P render/meter.py -- "$@"; }
read -ra USE <<< "$(ready_gpus "0 1")"; [ ${#USE[@]} -gt 0 ] || exit 2; N=${#USE[@]}
P=(); trap 'kill "${P[@]}" 2>/dev/null' INT TERM
for i in $(seq 0 $((N - 1))); do g=${USE[$i]}; CUDA_VISIBLE_DEVICES=$g run part "$i" "$N" > "publish/.meter.$i.log" 2>&1 & P+=($!); done
for p in "${P[@]}"; do wait "$p" || { tail -n 4 publish/.meter.*.log; exit 1; }; done; rm -f publish/.meter.*.log
run merge "$N" | grep "\[meter\]"
