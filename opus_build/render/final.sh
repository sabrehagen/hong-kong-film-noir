#!/bin/bash
# Reproducible round.   usage: [BLENDER_BIN=...] render/final.sh r5 [--fast | --gate | --cpu]
#   --cpu             everything that needs no graphics card: inputs checked against their lock, artwork, simulations, libraries, master and
#                     the whole geometry, motion and shader audit. Leaves the round ready to render.
#   --fast (default)  artwork, libraries, master, ten 1080p stills, sign-rear proof, grade, report, timeline, full audit.
#   --gate            all of that plus every one of the 1800 frames, the clips cut from it and the motion proof.
# Any failing stage aborts with its exit code. Incremental: only stale libraries rebuild; an EXR is reused only when
# master, render code, samples and size all match its stamp; a grade change just re-grades.
# On the cards one worker a card: metering, stills, and sign-rear proof alongside sharded bounce. The audit's geometry sweep is CPU work and overlaps them.
set -euo pipefail
cd "$(dirname "$0")/.."
R=${1:?round name}; MODE=${2:---fast}; case $MODE in --fast|--gate|--cpu) ;; *) echo "unknown mode $MODE"; exit 2;; esac
S=$PWD/stills/$R; X=$S/exr; MV=$S/motion; T0=$(date +%s)
_REPO=$(cd .. && pwd)
if [ -z "${BLENDER_BIN:-}" ]; then
  for _b in "$_REPO/tools/blender/blender" "/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender" "$(command -v blender 2>/dev/null || true)"; do
    [ -n "$_b" ] && [ -x "$_b" ] && { BLENDER_BIN=$_b; break; }
  done
fi
export BLENDER_BIN=${BLENDER_BIN:-blender}
_BL_DIR=$(dirname "$(readlink -f "$BLENDER_BIN" 2>/dev/null || echo "$BLENDER_BIN")")
export BPY=${BLENDER_PY:-$(ls "$_BL_DIR"/*/python/bin/python3.* 2>/dev/null | head -1)}
if [ -z "${HOST_PY:-}" ]; then
  if [ -x "$HOME/media-env/bin/python" ]; then HOST=$HOME/media-env/bin/python; else HOST=$(command -v python3); fi
else
  HOST=$HOST_PY
fi
export PYTHONDONTWRITEBYTECODE=1; unset OCIO                  # colours come from the config Blender ships, whatever the shell says
mkdir -p publish "$X" "$MV"
if [ "$MODE" = --cpu ]; then export CUDA_VISIBLE_DEVICES=""; elif [ -e publish/.gpu_hold ]; then echo "[final] GPU hold: $(cat publish/.gpu_hold). Only --cpu may run."; exit 3; fi
exec 9>"publish/.final.lock"; flock -n 9 || { echo "another final.sh is running"; exit 3; }
find "${X:?}" "${MV:?}" -name '.f*.tmp.exr' -type f -delete; find "${X:?}" "${MV:?}" -name '.claim.*' -type f -delete      # leftovers of an interrupted run (we hold the lock)
rm -f "${S:?}"/.ab_sheet.png "${S:?}"/*.jpg "${S:?}"/*.png "${S:?}"/*.npy "${S:?}"/*.json "${S:?}"/*.mp4 "${MV:?}"/*/*.jpg       # derived files never outlive a round
rm -f publish/.ready.* publish/.meter.*.tmp.exr publish/.meter.*.log publish/.meter.part*.json publish/.bounce.* publish/.proof.*.log; READY=publish/.ready.$$            # stale handshakes of killed runs go first (we hold the lock)
JOBS_=(); BG_=()
fell() { local c; for c in $(pgrep -P "$1"); do fell "$c"; done; kill "$1" 2>/dev/null; }      # a job and everything it started
finish() {                                                    # whatever happens: the first failing status is the script's status, no job and no handshake file survives
  local rc=$?; trap - EXIT; set +e
  if [ $rc -ne 0 ]; then touch "$READY.failed"; for j in "${JOBS_[@]}"; do fell "$j"; done; wait 2>/dev/null; fi
  rm -f publish/.ready.* publish/.bounce.* publish/.proof.*.log publish/.meter.*.tmp.exr publish/.meter.*.log publish/.meter.part*.json; rm -rf "${S:?}/.presharp"; unclaim
  exit $rc
}
trap finish EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
if [ "$MODE" = --gate ]; then VRAM_TTL=${VRAM_TTL:-21600}; else VRAM_TTL=${VRAM_TTL:-3600}; fi
. render/vram.sh
lap() { printf '[time] %-34s %4ds\n' "$1" $(($(date +%s) - T0)); }
stage() { "$BLENDER_BIN" -t "${BLENDER_THREADS:-24}" -b --factory-startup --python-exit-code 1 -P "$@"; }
gradeall() { find "$1" -maxdepth 1 -name 'f*.exr' -o -maxdepth 1 -name 'proof*.exr' | sort | xargs -P "${GRADE_WORKERS:-32}" -n "$2" sh -c '"$BPY" post/grade.py "$0" "$@"' "$3"; }
rooms() { mv "$1/f0078_dev.jpg" "$1/i01_living.jpg"; mv "$1/f0355_dev.jpg" "$1/i02_kitchenette.jpg"; mv "$1/f0420_dev.jpg" "$1/i03_hallway.jpg"; mv "$1/f0470_dev.jpg" "$1/i04_threshold.jpg"; }      # the four interiors go by name
presharp() {                                                  # the ten stills once more without the acutance the grade adds, measured and thrown away: the texture the render really has goes on record beside the texture of the finished picture
  local d=$S/.presharp rc=0
  rm -rf "${d:?}"; mkdir -p "$d"
  find "$X" -maxdepth 1 -name 'f*.exr' | sort | xargs -P 10 -n 1 sh -c '"$BPY" post/grade.py "$0" "$1" --no-sharpen' "$d" >/dev/null || rc=$?
  [ $rc -ne 0 ] || { rooms "$d" && "$HOST" checks/crops.py "$d" --presharp "$S/presharp_micro.json" --exr "$X"; } || rc=$?
  rm -rf "${d:?}"
  return $rc
}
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
proof_on() {                                                  # GPU index -> render sign-rear proof, record clean line in .proof.log
  local g=$1 log="publish/.proof.$$.log" rc=0
  CUDA_VISIBLE_DEVICES=$g stage render/proof_rear.py -- "$X/proof_seafood_rear.exr" > "$log" 2>&1 || rc=$?
  grep -E "\[(shot|skip)\]" "$log" > "$S/.proof.log" || true
  if [ $rc -ne 0 ]; then tail -n 20 "$log" >&2; fi
  rm -f "$log"
  return $rc
}
proof_and_bounce() {                                          # shard the 10 bounce endpoints across all ready GPUs while running sign-rear proof alongside
  local use=() p=() rc=0 run="$$.$(date +%s%N)" need_bounce=1 g i pid
  read -ra use <<< "$(ready_gpus "$GPUS")" || return $?
  [ ${#use[@]} -gt 0 ] || return 2
  rm -f publish/.bounce.*
  if "$HOST" render/bounce.py "$S/bounce.json" --check; then need_bounce=0; fi
  if [ "$need_bounce" -eq 0 ]; then
    proof_on "${use[0]}" || return $?
    cat "$S/.proof.log"
    return 0
  fi
  if [ ${#use[@]} -eq 1 ]; then
    proof_on "${use[0]}" || return $?
    cat "$S/.proof.log"
    CUDA_VISIBLE_DEVICES=${use[0]} stage render/bounce.py -- "$S/bounce.json" --run "$run" > "publish/.bounce.$run.g${use[0]}.log" 2>&1 || rc=$?
  else
    # First card (and any 3rd+ cards) start draining the 10-endpoint bounce queue immediately;
    # second card runs the sign-rear proof first, then joins the same bounce queue.
    for i in "${!use[@]}"; do
      g=${use[$i]}
      if [ "$i" -eq 1 ]; then
        ( proof_on "$g" && CUDA_VISIBLE_DEVICES=$g stage render/bounce.py -- "$S/bounce.json" --run "$run" > "publish/.bounce.$run.g$g.log" 2>&1 ) & p+=($!)
      else
        CUDA_VISIBLE_DEVICES=$g stage render/bounce.py -- "$S/bounce.json" --run "$run" > "publish/.bounce.$run.g$g.log" 2>&1 & p+=($!)
      fi
    done
    JOBS_=("${BG_[@]}" "${p[@]}")
    for pid in "${p[@]}"; do wait "$pid" || rc=1; done
    JOBS_=("${BG_[@]}")
    [ -s "$S/.proof.log" ] && cat "$S/.proof.log"
  fi
  if [ $rc -ne 0 ]; then
    tail -n 20 publish/.bounce."$run".g*.log >&2 2>/dev/null || true
    rm -f publish/.bounce."$run".*
    return 1
  fi
  "$HOST" render/bounce.py "$S/bounce.json" --merge "$run" || { rm -f publish/.bounce."$run".*; return 1; }
  rm -f publish/.bounce."$run".*
}
BG_=("$AUD"); JOBS_=("${BG_[@]}")
sound() { kill -0 "$AUD" 2>/dev/null || { echo "[final] the audit stopped early: no more GPU time is spent"; cat "$S/.audit.log" | tail -n 30; exit 1; }; }
METER_PID=""
if [ "${HK_METER_OVERLAP:-1}" = "1" ] && [ "${METER_DEVICE:-CPU}" = "CPU" ]; then
  ( HK_DEVICE=CPU CUDA_VISIBLE_DEVICES="" render/meter.sh > "$S/.meter.log" 2>&1 ) & METER_PID=$!
  BG_=("$AUD" "$METER_PID"); JOBS_=("${BG_[@]}")
fi
claim || exit 3                                               # one reservation from here to the last GPU stage (including --gate), held through every retry
if [ -z "$METER_PID" ]; then
  retry render/meter.sh > "$S/.meter.log" 2>&1 || { cat "$S/.meter.log"; exit 1; }; cat "$S/.meter.log"; sound; lap metering
fi
retry render/shoot.sh "$X" 470,420,355,78,1150,1260,540,1060,744,906; sound; lap "ten stills"      # longest-job-first: indoors first, quickest exterior shots at the tail
retry proof_and_bounce; lap "sign rear + bounce"              # sign-rear proof alongside sharded 20-frame bounce across all ready GPUs
if [ -n "$METER_PID" ]; then
  wait "$METER_PID" || { cat "$S/.meter.log"; exit 1; }
  cat "$S/.meter.log"; sound; lap "metering (overlapped CPU)"
  METER_PID=""; BG_=("$AUD"); JOBS_=("${BG_[@]}")
fi
gradeall "$X" 1 "$S"                                          # decodes every EXR via OpenImageIO, raises on corrupt/NaN
mv "$S/proof_seafood_rear_dev.jpg" "$S/proof_seafood_rear.jpg"
rooms "$S"; lap grade
optics() { local g; g=$(roomiest); wait_vram "$g" && CUDA_VISIBLE_DEVICES=$g stage checks/optics_ab.py -- "$X" "$S" 2>&1 | grep -E "\[ab\] (ext|dist|clos)"; }
retry optics; lap "optics A/B"
if [ "$MODE" = --gate ]; then                                # stay under the same GPU reservation for the 1800-frame pass (no unclaim/re-claim thrash)
  mkdir -p "$MV/film"; retry render/shoot.sh "$MV/film" 1-1800 --res 854x480 --spp 48 > "$MV/film/clip.log" 2>&1; lap "1800 frames"
fi
unclaim                                                       # all GPU work is done: models may come back while CPU report, film grade and motion proofs run
presharp; lap "texture before sharpening"
"$BPY" checks/road.py "$S" "$X"
"$HOST" checks/report.py "$S"
"$HOST" core/timeline.py "$S/camera_timeline.json"; lap report
if [ "$MODE" = --gate ]; then                                # CPU-only film grade, clip cuts and motion proof (cards already released)
  gradeall "$MV/film" 24 "$MV/film" >/dev/null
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
