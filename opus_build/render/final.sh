#!/bin/bash
# Full reproducible round: artwork -> libraries -> master -> 6 stills -> proof -> audit -> report.
# usage: render/final.sh r0
set -euo pipefail
cd "$(dirname "$0")/.."
R=${1:?round name}; S=$PWD/stills/$R; X=$S/exr
ROOT=/home/erika/.t3/projects/x-demo-recreation/tools/blender
BL=$ROOT/blender; BPY=$ROOT/5.2/python/bin/python3.13; HOST=${HOST_PY:-$HOME/media-env/bin/python}
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$X"; rm -f "$X"/*.exr
"$HOST" core/art.py
"$BL" -b --factory-startup --python-exit-code 1 -P render/build.py -- all | grep "\[build\]"
"$BL" -b --factory-startup --python-exit-code 1 -P render/assemble.py | grep "\[assemble\]"
render/shoot.sh "$X" 385,1060,1260 1150,650,860 --spp 64 --pct 75 | grep -vE HIPEW
CUDA_VISIBLE_DEVICES=0 "$BL" -b --factory-startup --python-exit-code 1 -P checks/proof_rear.py -- "$X/proof_seafood_rear.exr" >/dev/null
"$BPY" post/grade.py "$S" "$X"/*.exr                       # decodes every EXR via OpenImageIO, raises on corrupt/NaN
mv "$S/proof_seafood_rear_dev.jpg" "$S/proof_seafood_rear.jpg"
"$HOST" checks/report.py "$S"
"$BL" -b --factory-startup --python-exit-code 1 -P checks/audit.py -- --out "$S/metrics.json" | grep -E "PASS|FAIL|METRICS|AUDIT"
