#!/bin/bash
# Full reproducible round: artwork -> libraries -> master -> 6 stills -> proof -> report -> audit.
# usage: render/final.sh r1        Any failing stage aborts with its exit code.
set -euo pipefail
cd "$(dirname "$0")/.."
R=${1:?round name}; S=$PWD/stills/$R; X=$S/exr
ROOT=/home/erika/.t3/projects/x-demo-recreation/tools/blender
BL=$ROOT/blender; BPY=$ROOT/5.2/python/bin/python3.13; HOST=${HOST_PY:-$HOME/media-env/bin/python}
export PYTHONDONTWRITEBYTECODE=1
exec 9>"publish/.final.lock"; flock -n 9 || { echo "another final.sh is running"; exit 3; }
mkdir -p "$X"
rm -f "$X"/*.exr "$X"/.*.tmp.exr "$S"/*.jpg "$S"/*.json                  # nothing stale can survive into a round
stage() { "$BL" -b --factory-startup --python-exit-code 1 -P "$@"; }
"$HOST" core/art.py
stage render/build.py -- all | grep "\[build\]"
stage render/assemble.py | grep "\[assemble\]"
render/shoot.sh "$X" 385,1060,1260 1150,650,860
CUDA_VISIBLE_DEVICES=0 stage checks/proof_rear.py -- "$X/proof_seafood_rear.exr" >"$X/proof.log" 2>&1 || { tail -20 "$X/proof.log"; exit 1; }
"$BPY" post/grade.py "$S" "$X"/f*.exr "$X/proof_seafood_rear.exr"        # decodes every EXR via OpenImageIO, raises on corrupt/NaN
mv "$S/proof_seafood_rear_dev.jpg" "$S/proof_seafood_rear.jpg"
"$HOST" checks/report.py "$S"
stage checks/audit.py -- --exr "$X" --out "$S/metrics.json" | grep -E "PASS|FAIL|METRICS|AUDIT"
