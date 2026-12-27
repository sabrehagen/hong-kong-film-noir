#!/bin/bash
# Reproducible round.   usage: [BLENDER_BIN=...] render/final.sh r5 [--fast | --gate | --cpu]
#   --cpu             everything that needs no graphics card: inputs checked against their lock, artwork, simulations, libraries, master and
#                     the whole geometry, motion and shader audit. Leaves the round ready to render.
#   --fast (default)  artwork, libraries, master, ten 1080p stills, sign-rear proof, grade, report, timeline, full audit.
#   --gate            all of that plus every one of the 1800 frames, the clips cut from it and the motion proof.
# Any failing stage aborts with its exit code. Incremental: only stale libraries rebuild; an EXR is reused only when
# master, render code, samples and size all match its stamp; a grade change just re-grades.
# On the cards one job runs at a time, one worker a card: metering, stills, rear proof, bounce. The audit's geometry sweep is CPU work and overlaps them.
set -euo pipefail
cd "$(dirname "$0")/.."
R=${1:?round name}; MODE=${2:---fast}; case $MODE in --fast|--gate|--cpu) ;; *) echo "unknown mode $MODE"; exit 2;; esac
S=$PWD/stills/$R; X=$S/exr; MV=$S/motion; T0=$(date +%s)
export BLENDER_BIN=${BLENDER_BIN:-/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender}
export BPY=${BLENDER_PY:-$(ls "$(dirname "$BLENDER_BIN")"/*/python/bin/python3.* | head -1)}; HOST=${HOST_PY:-$HOME/media-env/bin/python}
export PYTHONDONTWRITEBYTECODE=1; unset OCIO                  # colours come from the config Blender ships, whatever the shell says
mkdir -p publish "$X" "$MV"
if [ "$MODE" = --cpu ]; then export CUDA_VISIBLE_DEVICES=""; elif [ -e publish/.gpu_hold ]; then echo "[final] GPU hold: $(cat publish/.gpu_hold). Only --cpu may run."; exit 3; fi
exec 9>"publish/.final.lock"; flock -n 9 || { echo "another final.sh is running"; exit 3; }
find "${X:?}" "${MV:?}" -name '.f*.tmp.exr' -type f -delete; find "${X:?}" "${MV:?}" -name '.claim.*' -type f -delete      # leftovers of an interrupted run (we hold the lock)
rm -f "${S:?}"/.ab_sheet.png "${S:?}"/*.jpg "${S:?}"/*.png "${S:?}"/*.npy "${S:?}"/*.json "${S:?}"/*.mp4 "${MV:?}"/*/*.jpg       # derived files never outlive a round
rm -f publish/.ready.* publish/.meter.*.tmp.exr; READY=publish/.ready.$$            # stale handshakes of killed runs go first (we hold the lock)
JOBS_=()
fell() { local c; for c in $(pgrep -P "$1"); do fell "$c"; done; kill "$1" 2>/dev/null; }      # a job and everything it started
finish() {                                                    # whatever happens: the first failing status is the script's status, no job and no handshake file survives
  local rc=$?; trap - EXIT; set +e
  if [ $rc -ne 0 ]; then touch "$READY.failed"; for j in "${JOBS_[@]}"; do fell "$j"; done; wait 2>/dev/null; fi
  rm -f publish/.ready.*; unclaim
  exit $rc
}
trap finish EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
. render/vram.sh
lap() { printf '[time] %-34s %4ds\n' "$1" $(($(date +%s) - T0)); }
stage() { "$BLENDER_BIN" -t "${BLENDER_THREADS:-24}" -b --factory-startup --python-exit-code 1 -P "$@"; }
gradeall() { find "$1" -maxdepth 1 -name 'f*.exr' -o -maxdepth 1 -name 'proof*.exr' | sort | xargs -P 8 -n "$2" sh -c '"$BPY" post/grade.py "$0" "$@"' "$3"; }
art() {                                                       # repaint only when a source or a painted file no longer matches the last painting's checksums
  local n=$1 sum="publish/.$1.sum"; shift
  if [ -s "$sum" ] && sha256sum --check --status "$sum" 2>/dev/null; then echo "[art] $n unchanged"; return; fi
  touch "publish/.$n.t0"; "$HOST" "core/$n.py"
  { sha256sum "$@"; find assets/tex -maxdepth 1 -type f -newer "publish/.$n.t0" ! -name '*.tmp' ! -name "$SKIP" -print0 | xargs -0 sha256sum; } > "$sum.tmp"; mv "$sum.tmp" "$sum"; rm -f "publish/.$n.t0"
}
"$HOST" core/fetch.py --check; lap "downloaded inputs"
(SKIP='home_*' art art core/art.py core/signs_data.py core/paths.py assets/fonts/*) & a1=$!; (SKIP='[!h]*' art art_home core/art_home.py core/art.py core/paths.py assets/cc0_r12/museum/* assets/fonts/*) & a2=$!; wait $a1; wait $a2; lap artwork
stage core/fluid.py | grep "\[fluid\]"; lap simulations
stage render/build.py -- all | grep "\[build\]"; lap libraries
stage render/assemble.py | grep "\[assemble\]"; lap master
stage core/texcache.py | grep "\[tx\]"; lap "texture cache"
if [ "$MODE" = --cpu ]; then
  stage checks/audit.py -- --out "$S/metrics.cpu.json" > "$S/.audit.log" 2>&1 && ok=0 || ok=$?
  grep -E "PASS|FAIL|METRICS|AUDIT" "$S/.audit.log" || cat "$S/.audit.log"; lap "audit (CPU part)"; exit $ok
fi
G=(); [ "$MODE" = --gate ] && G=(--gate)
( stage checks/audit.py -- --exr "$X" --out "$S/metrics.json" --ready "$READY" "${G[@]}" > "$S/.audit.log" 2>&1 ) & AUD=$!
proof() { local g; g=$(roomiest); wait_vram "$g" && CUDA_VISIBLE_DEVICES=$g stage render/proof_rear.py -- "$X/proof_seafood_rear.exr" | grep -E "\[(shot|skip)\]"; }
bounce() { local g; g=$(roomiest); wait_vram "$g" && CUDA_VISIBLE_DEVICES=$g stage render/bounce.py -- "$S/bounce.json" | grep -E "\[(bounce|skip)\]"; }      # light continuity over every set change
JOBS_=("$AUD")
sound() { kill -0 "$AUD" 2>/dev/null || { echo "[final] the audit stopped early: no more GPU time is spent"; cat "$S/.audit.log" | tail -n 30; exit 1; }; }
claim || exit 3                                               # one reservation from here to the last render, held through every retry
retry render/meter.sh > "$S/.meter.log" 2>&1 || { cat "$S/.meter.log"; exit 1; }; cat "$S/.meter.log"; sound; lap metering
retry render/shoot.sh "$X" 540,1150,744,1060,1260,906,470,420,355,78; sound; lap "ten stills"
retry proof > "$S/.proof.log" 2>&1 || { cat "$S/.proof.log"; exit 1; }; lap "sign rear"
retry bounce; lap "bounce proof"                             # alone on the GPUs: eight small frames of the full scene
gradeall "$X" 2 "$S"                                          # decodes every EXR via OpenImageIO, raises on corrupt/NaN
mv "$S/proof_seafood_rear_dev.jpg" "$S/proof_seafood_rear.jpg"
mv "$S/f0078_dev.jpg" "$S/i01_living.jpg"; mv "$S/f0355_dev.jpg" "$S/i02_kitchenette.jpg"; mv "$S/f0420_dev.jpg" "$S/i03_hallway.jpg"; mv "$S/f0470_dev.jpg" "$S/i04_threshold.jpg"; lap grade
optics() { local g; g=$(roomiest); wait_vram "$g" && CUDA_VISIBLE_DEVICES=$g stage checks/optics_ab.py -- "$X" "$S" 2>&1 | grep -E "\[ab\] (ext|dist|clos)"; }
retry optics; unclaim; lap "optics A/B"                        # the rest is processor work: the models may come back
"$BPY" checks/road.py "$S" "$X"
"$HOST" checks/report.py "$S"
"$HOST" core/timeline.py "$S/camera_timeline.json"; lap report
if [ "$MODE" = --gate ]; then                                # one pass over the film; the two clips and four bursts are cut from it
  mkdir -p "$MV/film"; retry render/shoot.sh "$MV/film" 1-1800 --res 854x480 --spp 48 > "$MV/film/clip.log" 2>&1; lap "1800 frames"
  gradeall "$MV/film" 40 "$MV/film" >/dev/null
  cutf() { ffmpeg -y -loglevel error -framerate 30 -start_number "$2" -i "$MV/film/f%04d_dev.jpg" -frames:v "$3" -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart "$S/$1_motion.mp4"; }
  cutf film 1 1800; cutf doorway 410 151; cutf lookdown 632 237
  "$HOST" checks/motion.py "$S/motion.json" "$MV/film=1-1800" "$MV/film=burst:906,1060,1150,1260"; lap "motion proof"
fi
"$HOST" checks/record.py "$S"
touch "$READY"                                               # the audit has finished its sweep by now or finishes it, then checks the pictures
wait $AUD && ok=0 || ok=$?
grep -E "PASS|FAIL|METRICS|AUDIT" "$S/.audit.log" || cat "$S/.audit.log"; lap audit
[ $ok -eq 0 ] || exit $ok
"$HOST" checks/record.py "$S" --audit; lap "total ($MODE)"
