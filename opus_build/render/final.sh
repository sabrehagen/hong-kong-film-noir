#!/bin/bash
# Reproducible round: artwork -> libraries -> master -> metering -> 10 stills -> proof -> report -> clips -> whole-film pass -> motion -> audit.
# usage: [BLENDER_BIN=...] render/final.sh r4       Any failing stage aborts with its exit code.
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
find "${X:?}" "${MV:?}" -name '.f*.tmp.exr' -type f -delete                   # half-written frames of an interrupted run (we hold the lock)
rm -f "${S:?}"/*.jpg "${S:?}"/*.json "${S:?}"/*.mp4 "${MV:?}"/*/*.jpg       # derived files never outlive a round
. render/vram.sh
stage() { "$BLENDER_BIN" -t "${BLENDER_THREADS:-48}" -b --factory-startup --python-exit-code 1 -P "$@"; }
"$HOST" core/art.py; "$HOST" core/art_home.py
stage render/build.py -- all | grep "\[build\]"
stage render/assemble.py | grep "\[assemble\]"
if "$HOST" -c 'import sys; sys.path.insert(0, "."); from core import manifest, paths; sys.exit(manifest.load("post/exposure.json").get("master") != manifest.sha(paths.PUBLISH + "/master.blend"))'; then
  echo "[meter] up to date"
else
  meter() { local g; g=$(roomiest); wait_vram "$g" && CUDA_VISIBLE_DEVICES=$g stage render/meter.py | grep "\[meter\]"; }
  retry meter
fi
retry render/shoot.sh "$X" 540,1060,1260,78,355 744,906,1150,420,470
proof() { local g; g=$(roomiest); wait_vram "$g" && CUDA_VISIBLE_DEVICES=$g stage render/proof_rear.py -- "$X/proof_seafood_rear.exr" | grep -E "\[(shot|skip)\]"; }
retry proof
"$BPY" post/grade.py "$S" "$X"/f*.exr "$X/proof_seafood_rear.exr"        # decodes every EXR via OpenImageIO, raises on corrupt/NaN
mv "$S/proof_seafood_rear_dev.jpg" "$S/proof_seafood_rear.jpg"
mv "$S/f0078_dev.jpg" "$S/i01_living.jpg"; mv "$S/f0355_dev.jpg" "$S/i02_kitchenette.jpg"; mv "$S/f0420_dev.jpg" "$S/i03_hallway.jpg"; mv "$S/f0470_dev.jpg" "$S/i04_threshold.jpg"
"$HOST" checks/report.py "$S"
"$HOST" core/timeline.py "$S/camera_timeline.json"
clip() {                                                     # name, frames gpu0, frames gpu1
  local n=$1 a=$2 b=$3; shift 3; mkdir -p "$MV/$n"; [ $# -gt 0 ] || set -- --res 854x480 --spp 16
  render/shoot.sh "$MV/$n" "$a" "$b" "$@" >"$MV/$n/clip.log" 2>&1
}
film() { ffmpeg -y -loglevel error -framerate 30 -start_number "$2" -i "$MV/$1/f%04d_dev.jpg" -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart "$S/$1_motion.mp4"; }
retry clip doorway 410-560:2 411-559:2
retry clip lookdown 632-868:2 633-867:2
retry clip beats 902-910,1056-1064 1146-1154,1256-1264
retry clip film 1-1800:2 2-1800:2 --res 640x360 --spp 64             # the whole minute, every frame
export BPY MV
for c in doorway lookdown beats film; do
  find "$MV/$c" -name 'f*.exr' | sort | xargs -P 8 -n 60 sh -c '"$BPY" post/grade.py "$0" "$@" >/dev/null' "$MV/$c"
done
film doorway 410; film lookdown 632; film film 1
"$HOST" checks/motion.py "$S/motion.json" "$MV/doorway=410-560" "$MV/lookdown=632-868" "$MV/beats=burst:906,1060,1150,1260" "$MV/film=1-1800"
"$HOST" checks/record.py "$S"
stage checks/audit.py -- --exr "$X" --out "$S/metrics.json" | grep -E "PASS|FAIL|METRICS|AUDIT"
"$HOST" checks/record.py "$S" --audit
