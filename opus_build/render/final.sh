#!/bin/bash
# Reproducible round: artwork -> libraries -> master -> metering -> 6 stills -> proof -> motion clip -> report -> audit.
# usage: [BLENDER_BIN=...] render/final.sh r2       Any failing stage aborts with its exit code.
# Incremental: only stale libraries rebuild; EXRs are reused only when master, render code, samples and
# size all match their stamp; a grade change just re-grades.
set -euo pipefail
cd "$(dirname "$0")/.."
R=${1:?round name}; S=$PWD/stills/$R; X=$S/exr; MV=$S/motion
export BLENDER_BIN=${BLENDER_BIN:-/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender}
BPY=${BLENDER_PY:-$(ls "$(dirname "$BLENDER_BIN")"/*/python/bin/python3.* | head -1)}; HOST=${HOST_PY:-$HOME/media-env/bin/python}
export PYTHONDONTWRITEBYTECODE=1
mkdir -p publish "$X" "$MV"
exec 9>"publish/.final.lock"; flock -n 9 || { echo "another final.sh is running"; exit 3; }
rm -f "${S:?}"/*.jpg "${S:?}"/*.json "${S:?}"/*.mp4 "${MV:?}"/*.jpg       # derived files never outlive a round
. render/vram.sh
stage() { "$BLENDER_BIN" -t "${BLENDER_THREADS:-48}" -b --factory-startup --python-exit-code 1 -P "$@"; }
"$HOST" core/art.py
stage render/build.py -- all | grep "\[build\]"
stage render/assemble.py | grep "\[assemble\]"
if "$HOST" -c 'import sys; sys.path.insert(0, "."); from core import manifest, paths; sys.exit(manifest.load("post/exposure.json").get("master") != manifest.sha(paths.PUBLISH + "/master.blend"))'; then
  echo "[meter] up to date"
else
  meter() { local g; g=$(roomiest); wait_vram "$g" && CUDA_VISIBLE_DEVICES=$g stage render/meter.py | grep "\[meter\]"; }
  retry meter
fi
retry render/shoot.sh "$X" 385,1060,1260 1150,650,860
proof() { local g; g=$(roomiest); wait_vram "$g" && CUDA_VISIBLE_DEVICES=$g stage render/proof_rear.py -- "$X/proof_seafood_rear.exr" | grep -E "\[(shot|skip)\]"; }
retry proof
"$BPY" post/grade.py "$S" "$X"/f*.exr "$X/proof_seafood_rear.exr"        # decodes every EXR via OpenImageIO, raises on corrupt/NaN
mv "$S/proof_seafood_rear_dev.jpg" "$S/proof_seafood_rear.jpg"
"$HOST" checks/report.py "$S"
clip() { render/shoot.sh "$MV" 280-460:2 281-459:2 --res 854x480 --spp 16 >"$MV/clip.log" 2>&1; }
retry clip
"$BPY" post/grade.py "$MV" "$MV"/f*.exr >/dev/null
ffmpeg -y -loglevel error -framerate 30 -start_number 280 -i "$MV/f%04d_dev.jpg" -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart "$S/doorway_motion_280_460.mp4"
"$HOST" checks/motion.py "$MV" "$S/motion.json"
"$HOST" checks/record.py "$S"
stage checks/audit.py -- --exr "$X" --out "$S/metrics.json" | grep -E "PASS|FAIL|METRICS|AUDIT"
