#!/bin/bash
# Reproducible round.   usage: [BLENDER_BIN=...] render/final.sh r5 [--fast | --gate | --cpu]
#   --cpu             everything that needs no graphics card: inputs checked against their lock, artwork, simulations, libraries, master and
#                     the whole geometry, motion and shader audit. Leaves the round ready to render.
#   --fast (default)  artwork, libraries, master, ten 1080p stills, sign-rear proof, grade, report, timeline, full audit.
#   --gate            all of that plus every one of the 1800 frames, the clips cut from it and the motion proof.
# Any failing stage aborts with its exit code. Incremental: only stale libraries rebuild; an EXR is reused only when
# master, render code, samples and size all match its stamp; a grade change just re-grades. 2: called wrongly. 3: the cards are not to be had. 4: they are not known to be back. 5: an owner lock is broken.
# On the cards one worker a card: the stills, then the sign-rear proof. Metering and the audit's geometry sweep are CPU work and overlap them: if either fails, the stills stop there and then. The cards go back as
# soon as the last picture is rendered; grade, optics comparison, report and the eight owner locks (checks/lock_verify.py) run without them.
#   HK_STAGE=1            build in a generation of its own beside publish/ and publish it whole at the end, only if everything has passed
#   HK_SIM_READONLY       1 (default of --fast and --gate): the simulations are the pinned ones (fidelity/simulation_baseline.json), nothing is baked, solved or pruned
#   HK_VERIFY_LOCKS       1 (default of --fast and --gate): a broken lock fails the round.   report: say so and go on.   0: do not look
set -euo pipefail
cd "$(dirname "$0")/.."
usage() { echo "usage: render/final.sh r<number> [--fast | --gate | --cpu]" >&2; exit 2; }
[ $# -eq 1 ] || [ $# -eq 2 ] || usage
R=$1; MODE=${2---fast}
[[ $R =~ ^r[0123456789]+$ ]] || { echo "[final] not a round: '$R'" >&2; usage; }      # it becomes part of paths that are emptied
case $MODE in --fast|--gate|--cpu) ;; *) echo "[final] unknown mode '$MODE'" >&2; usage;; esac
S=$PWD/stills/$R; X=$S/exr; MV=$S/motion; T0=$(date +%s); export HK_ROUND=$R
for p in publish publish/.tx .tx_store stills "$S" "$X" "$MV" "$MV/film" .final.lock; do [ ! -L "$p" ] || { echo "[final] $p is a symbolic link: nothing is written through it" >&2; exit 2; }; done
export PYTHONDONTWRITEBYTECODE=1; unset OCIO                  # colours come from the config Blender ships, whatever the shell says
_T=$(python3 -m core.vendor); { read -r BLENDER_BIN; read -r BPY; read -r HOST; } <<< "$_T"; export BLENDER_BIN BPY      # core/vendor.py knows which Blender is ours, and stops us if it is not there
PINS=$PWD/../fidelity/lock_pins.json
if [ "$MODE" != --cpu ] && [ -s ../fidelity/simulation_baseline.json ]; then export HK_SIM_READONLY=${HK_SIM_READONLY:-1}; fi
if [ "$MODE" = --gate ]; then VRAM_TTL=${VRAM_TTL:-21600}; else VRAM_TTL=${VRAM_TTL:-3600}; fi      # a lease that runs short is renewed (render/vram.sh)
. render/vram.sh
if [ "$MODE" = --cpu ]; then export CUDA_VISIBLE_DEVICES=""; elif ! gpu_hold; then echo "[final] only --cpu may run"; exit 3; fi
exec 9>.final.lock; flock -n 9 || { echo "another final.sh is running"; exit 3; }      # beside the folders it guards, not in one of them: they may be exchanged under it
PUB=$(realpath -m "${HK_PUBLISH_DIR:-publish}"); [ -z "${HK_PUBLISH_DIR:-}" ] || export HK_PUBLISH_DIR=$PUB
if [ "${HK_STAGE:-0}" = 1 ]; then
  find . -maxdepth 1 -type d -regextype posix-extended -regex '\./\.gen_r[0-9]+-[0-9]+' -exec rm -rf {} +      # generations that were never published (we hold the lock)
  PUB=$PWD/.gen_$R-$$; "$HOST" -m core.manifest stage "$PUB"; export HK_PUBLISH_DIR=$PUB
fi
mkdir -p "$PUB" "$X" "$MV"
find "${X:?}" "${MV:?}" \( -name '*.tmp.exr' -o -name '*.json.*.tmp' -o -name '.claim.*' \) -type f -delete      # leftovers of an interrupted run (we hold the lock)
[ "$MODE" = --cpu ] || rm -f "${S:?}"/.ab_sheet.png "${S:?}"/.ab.*.exr "${S:?}"/*.jpg "${S:?}"/*.png "${S:?}"/*.npy "${S:?}"/*.json "${S:?}"/*.mp4 "${MV:?}"/*/*.jpg       # derived files never outlive a round; --cpu makes none and leaves those of a finished one alone
rm -f "${PUB:?}"/.ready.* "${PUB:?}"/.meter.*.tmp.exr "${PUB:?}"/.meter.*.log "${PUB:?}"/.meter.part*.json "${PUB:?}"/.meter.*.rc "${PUB:?}"/.proof.*.log; READY=$PUB/.ready.$$; METER_RC=$PUB/.meter.$$.rc            # stale handshakes of killed runs go first (we hold the lock)
JOBS_=(); BG_=(); LOCKS=""
fell() { local c; for c in $(pgrep -P "$1"); do fell "$c"; done; kill "$1" 2>/dev/null; }      # a job and everything it started
finish() {                                                    # whatever happens: the first failing status is the script's status, no job and no handshake file survives, and a run that cannot say for certain that the cards are back has not succeeded
  local rc=$?; trap - EXIT; set +e
  if [ $rc -ne 0 ]; then touch "$READY.failed"; for j in "${JOBS_[@]}"; do fell "$j"; done; [ ${#JOBS_[@]} -eq 0 ] || wait "${JOBS_[@]}" 2>/dev/null; fi
  rm -f "${PUB:?}"/.ready.* "${PUB:?}"/.proof.*.log "${PUB:?}"/.meter.*.tmp.exr "${PUB:?}"/.meter.*.log "${PUB:?}"/.meter.part*.json "${PUB:?}"/.meter.*.rc; rm -rf "${S:?}/.presharp"; [ -z "$LOCKS" ] || rm -f "$LOCKS"
  unclaim || [ $rc -ne 0 ] || rc=4
  [ "${HK_STAGE:-0}" != 1 ] || [ ! -d "$PUB" ] || echo "[final] nothing was published: this run's build is in $PUB until the next one"
  exit $rc
}
trap finish EXIT; trap 'exit 130' INT; trap 'exit 143' TERM
published() { if [ "${HK_STAGE:-0}" = 1 ]; then "$HOST" -m core.manifest promote "$PUB"; lap published; fi; }
lap() { printf '[time] %-34s %4ds\n' "$1" $(($(date +%s) - T0)); }
stage() { "$BLENDER_BIN" -t "${BLENDER_THREADS:-24}" -b --factory-startup --python-exit-code 1 -P "$@"; }
gradeall() { find "$1" -maxdepth 1 \( -name 'f*.exr' -o -name 'proof*.exr' \) | sort | xargs -P "${GRADE_WORKERS:-32}" -n "$2" sh -c '"$BPY" post/grade.py "$0" "$@"' "$3"; }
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
  local n=$1 sum="$PUB/.$1.sum"; shift
  if [ -s "$sum" ] && sha256sum --check --status "$sum" 2>/dev/null; then echo "[art] $n unchanged"; return; fi
  touch "$PUB/.$n.t0"; "$HOST" "core/$n.py"
  { sha256sum "$@"; find assets/tex -maxdepth 1 -type f -newer "$PUB/.$n.t0" ! -name '*.tmp' ! -name "$SKIP" -print0 | xargs -0 sha256sum; } > "$sum.tmp"; mv "$sum.tmp" "$sum"; rm -f "$PUB/.$n.t0"
}
"$HOST" core/fetch.py --check; lap "downloaded inputs"
(SKIP='home_*' art art core/art.py core/signs_data.py core/paths.py assets/fonts/*) & a1=$!; (SKIP='[!h]*' art art_home core/art_home.py core/art.py core/paths.py assets/cc0_r12/museum/* assets/fonts/*) & a2=$!; JOBS_=("$a1" "$a2"); wait $a1; wait $a2; JOBS_=(); lap artwork
stage core/fluid.py | grep "\[fluid\]"; lap simulations
stage render/build.py -- all | grep "\[build\]"; lap libraries
stage render/assemble.py | grep "\[assemble\]"; lap master
stage core/texcache.py | grep "\[tx\]"; lap "texture cache"
if [ "$MODE" = --cpu ]; then
  stage checks/audit.py -- --out "$S/metrics.cpu.json" > "$S/.audit.log" 2>&1 && ok=0 || ok=$?
  grep -E "PASS|FAIL|METRICS|AUDIT" "$S/.audit.log" || cat "$S/.audit.log"; lap "audit (CPU part)"; [ $ok -eq 0 ] || exit $ok
  published; exit 0
fi
G=(); [ "$MODE" = --gate ] && G=(--gate)
( stage checks/audit.py -- --exr "$X" --out "$S/metrics.json" --ready "$READY" "${G[@]}" > "$S/.audit.log" 2>&1 ) & AUD=$!
proof_rear() {                                                # the back of the hero sign under work lights, on whichever card has the most room
  local g log="$PUB/.proof.$$.log" rc=0
  g=$(roomiest); wait_vram "$g" || return 1
  CUDA_VISIBLE_DEVICES=$g stage render/proof_rear.py -- "$X/proof_seafood_rear.exr" > "$log" 2>&1 || rc=$?
  grep -E "\[(shot|skip)\]" "$log" || true
  [ $rc -eq 0 ] || tail -n 20 "$log" >&2
  rm -f "$log"
  return $rc
}
BG_=("$AUD"); JOBS_=("${BG_[@]}"); METER_PID=""
sound() {                                                     # no more GPU time is spent once the audit, or the light meter running beside the stills, has failed
  local alive=1 rc
  kill -0 "$AUD" 2>/dev/null || { echo "[final] the audit stopped early: no more GPU time is spent"; tail -n 30 "$S/.audit.log"; exit 1; }
  [ -n "$METER_PID" ] || return 0
  kill -0 "$METER_PID" 2>/dev/null || alive=0                  # gone is not failed: it leaves its status in METER_RC before it goes, so look for the process first and for the note second
  rc=$(cat "$METER_RC" 2>/dev/null || true)
  case "$alive:$rc" in *:0|1:) return 0;; esac
  echo "[final] metering failed (${rc:-killed}): no more GPU time is spent"; tail -n 30 "$S/.meter.log"; exit 1
}
watched() {                                                   # a stage on the cards, with an ear to the CPU jobs beside it: when one of them fails, `finish` ends the stage in the middle of a frame
  local j rc=0
  "$@" & j=$!; JOBS_=("${BG_[@]}" "$j")
  while kill -0 "$j" 2>/dev/null; do sound; sleep 1; done
  wait "$j" || rc=$?
  JOBS_=("${BG_[@]}"); sound
  return $rc
}
if [ "${HK_METER_OVERLAP:-1}" = "1" ] && [ "${METER_DEVICE:-CPU}" = "CPU" ]; then
  ( rc=0; HK_DEVICE=CPU CUDA_VISIBLE_DEVICES="" render/meter.sh > "$S/.meter.log" 2>&1 || rc=$?; echo "$rc" > "$METER_RC"; exit "$rc" ) & METER_PID=$!
  BG_=("$AUD" "$METER_PID"); JOBS_=("${BG_[@]}")
fi
claim || exit 3                                               # one reservation from here to the last GPU stage (including --gate), held through every retry
if [ -z "$METER_PID" ]; then
  retry render/meter.sh > "$S/.meter.log" 2>&1 || { cat "$S/.meter.log"; exit 1; }; cat "$S/.meter.log"; sound; lap metering
fi
watched retry render/shoot.sh "$X" 470,420,355,78,1150,1260,540,1060,744,906; lap "ten stills"      # longest-job-first: indoors first, quickest exterior shots at the tail
watched retry proof_rear; lap "sign rear proof"
[ "$MODE" = --gate ] || unclaim || true                       # all GPU work of --fast is done: models may come back while the rest runs. If the gateway does not confirm it, we ask again before the round is sealed
if [ -n "$METER_PID" ]; then
  wait "$METER_PID" || { cat "$S/.meter.log"; exit 1; }
  cat "$S/.meter.log"; sound; lap "metering (overlapped CPU)"
  METER_PID=""; BG_=("$AUD"); JOBS_=("${BG_[@]}")
fi
gradeall "$X" 1 "$S"                                          # decodes every EXR via OpenImageIO, raises on corrupt/NaN
mv "$S/proof_seafood_rear_dev.jpg" "$S/proof_seafood_rear.jpg"
rooms "$S"; lap grade
if [ "$MODE" = --gate ]; then                                # stay under the same GPU reservation for the 1800-frame pass (no unclaim/re-claim thrash)
  mkdir -p "$MV/film"
  film() { retry render/shoot.sh "$MV/film" 1-1800 --res 854x480 --spp 48 > "$MV/film/clip.log" 2>&1; }
  watched film; lap "1800 frames"
  unclaim || true
fi
MESA=/usr/share/glvnd/egl_vendor.d/50_mesa.json               # the line that keeps a graphics context off the cards: hiding them from CUDA and asking GLX for Mesa does not (measured, Blender 5.3.1)
optics() {                                                    # on the processors, after the cards have gone back: it must neither disturb a model that is being loaded nor hold one up
  [ -r "$MESA" ] || { echo "[ab] no $MESA: without Mesa's EGL this would open a card"; return 1; }
  CUDA_VISIBLE_DEVICES="" __EGL_VENDOR_LIBRARY_FILENAMES=$MESA VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json __GLX_VENDOR_LIBRARY_NAME=mesa LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe \
    stage checks/optics_ab.py -- "$X" "$S" > "$S/.optics.log" 2>&1 || { tail -n 20 "$S/.optics.log"; return 1; }
  grep -E "\[ab\] (ext|dist|clos)" "$S/.optics.log"
}
optics & OPT=$!; BG_=("$AUD" "$OPT"); JOBS_=("${BG_[@]}")
presharp; lap "texture before sharpening"
"$BPY" checks/road.py "$S" "$X"
"$HOST" core/timeline.py "$S/camera_timeline.json"
wait $OPT; BG_=("$AUD"); JOBS_=("${BG_[@]}"); lap "optics A/B (CPU)"
"$HOST" checks/report.py "$S"; lap report
if [ "$MODE" = --gate ]; then                                # CPU-only film grade, clip cuts and motion proof (cards already released)
  gradeall "$MV/film" 24 "$MV/film" >/dev/null
  # Everything ffmpeg would choose for itself is written out, as it has chosen it so far (6.1, 480 lines): the same frames give the same file on any machine. swscale and not zscale, which rounds 3 % of the samples otherwise.
  cutf() {
    ffmpeg -y -loglevel error -framerate 30 -start_number "$2" -i "$MV/film/f%04d_dev.jpg" -frames:v "$3" -vf "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt601:flags=bicubic,format=yuv420p" \
      -c:v libx264 -threads 15 -preset medium -crf 17 -pix_fmt yuv420p -movflags +faststart "$S/$1_motion.mp4"
  }
  cutf film 1 1800; cutf doorway 410 151; cutf lookdown 632 237
  "$HOST" checks/motion.py "$S/motion.json" "$MV/film=1-1800" "$MV/film=burst:906,1060,1150,1260"; lap "motion proof"
fi
"$HOST" checks/record.py "$S"
touch "$READY"                                               # the audit has finished its sweep by now or finishes it, then checks the pictures
LCK=""
case ${HK_VERIFY_LOCKS:-1} in
  0) echo "[locks] not looked at (HK_VERIFY_LOCKS=0)";;
  *) if [ -s "$PINS" ]; then                                 # the eight owner locks, measured on this master and these stills against the pinned reference
       LOCKS=$(mktemp "${TMPDIR:-/tmp}/hk-locks.XXXXXX")      # not in stills/ yet: the audit is looking for leftovers there at this moment
       CUDA_VISIBLE_DEVICES="" "$BLENDER_BIN" -t "${BLENDER_THREADS:-24}" -b --factory-startup "$PUB/master.blend" --python-exit-code 3 -P checks/lock_verify.py -- --pins "$PINS" --stills "$S" --out "$LOCKS" > "$S/.locks.log" 2>&1 & LCK=$!
       JOBS_=("$AUD" "$LCK")
     else echo "[locks] no $PINS: nothing to hold the locks against"; fi;;
esac
wait $AUD && ok=0 || ok=$?
grep -E "PASS|FAIL|METRICS|AUDIT" "$S/.audit.log" || cat "$S/.audit.log"; lap audit
if [ -n "$LCK" ]; then
  wait $LCK && held=0 || held=$?
  JOBS_=(); [ ! -s "$LOCKS" ] || cp "$LOCKS" "$S/lock_report.json"
  sed -n '/^\[lock/,$p' "$S/.locks.log" | grep -v -E "^(Blender quit)?$" || tail -n 20 "$S/.locks.log"; lap "owner locks"
  if [ $held -ne 0 ]; then
    [ "${HK_VERIFY_LOCKS:-1}" = report ] && echo "[locks] a lock is broken or could not be certified ($held): reported only" || { [ $ok -ne 0 ] || ok=5; }
  fi
fi
[ $ok -eq 0 ] || exit $ok
unclaim || exit 4                                             # nothing is sealed while the gateway may still hold the cards in our name
"$HOST" checks/record.py "$S" --audit
published
lap "total ($MODE)"
