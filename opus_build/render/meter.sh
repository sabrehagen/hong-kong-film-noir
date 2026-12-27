#!/bin/bash
# Meter the film with one worker on each GPU, unless exposure.json already belongs to this scene (master and libraries) and this metering code.
set -euo pipefail
cd "$(dirname "$0")/.."
BL=${BLENDER_BIN:-/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender}; HOST=${HOST_PY:-$HOME/media-env/bin/python}; N=2
if "$HOST" -c 'import sys; sys.path.insert(0, "."); from core import manifest; e = manifest.load("post/exposure.json"); sys.exit(e.get("scene") != manifest.scene() or e.get("code") != manifest.metering())'; then
  echo "[meter] up to date"; exit 0
fi
. render/vram.sh
[ "${HK_DEVICE:-}" = CPU ] || { trap unclaim EXIT; claim || exit 3; }
run() { "$BL" -t 12 -b --factory-startup --python-exit-code 1 -P render/meter.py -- "$@"; }
if [ "${HK_DEVICE:-}" = CPU ]; then USE=("" ""); run() { nice "$BL" -t 100 -b --factory-startup --python-exit-code 1 -P render/meter.py -- "$@"; }
else read -ra USE <<< "$(ready_gpus "$GPUS")"; [ ${#USE[@]} -gt 0 ] || exit 2; fi; N=${#USE[@]}
P=(); trap 'kill "${P[@]}" 2>/dev/null' INT TERM
for i in $(seq 0 $((N - 1))); do g=${USE[$i]}; CUDA_VISIBLE_DEVICES=$g run part "$i" "$N" > "publish/.meter.$i.log" 2>&1 & P+=($!); done
for p in "${P[@]}"; do wait "$p" || { kill "${P[@]}" 2>/dev/null; grep -hE "Error|line [0-9]+" publish/.meter.*.log | tail -n 8; exit 1; }; done; rm -f publish/.meter.*.log
run merge "$N" | grep "\[meter\]"
