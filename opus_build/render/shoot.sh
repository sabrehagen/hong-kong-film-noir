#!/bin/bash
# Render frames on both GPUs from one shared queue: whichever card is free takes the next frame.
# usage: shoot.sh OUTDIR "f1,f2,a-b:s" [extra shoot.py args]        GPUS="0 1" (render/vram.sh) JOBS=1 (workers per GPU)
# Reserves the cards first (render/vram.sh claim: language models are unloaded and come back afterwards). Refuses to start while publish/.gpu_hold exists.
# Exits non-zero if any worker fails or any requested frame is missing.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
_REPO=$(cd .. && pwd)
BL=${BLENDER_BIN:-}
if [ -z "$BL" ]; then
  for _b in "$_REPO/tools/blender/blender" "/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender" "$(command -v blender 2>/dev/null || true)"; do
    [ -n "$_b" ] && [ -x "$_b" ] && { BL=$_b; break; }
  done
  BL=${BL:-blender}
fi
OUT=$1; Q=$2; shift 2
RUN=$$.$(date +%s%N); 
. render/vram.sh
trap unclaim EXIT; claim || exit 3
mkdir -p "$OUT"; rm -f "${OUT:?}"/gpu*.log; P=(); rc=0             # logs of an earlier run never speak for this one
sweep() { rm -f "${OUT:?}"/.claim."$RUN".*; }
worker() { CUDA_VISIBLE_DEVICES=$1 "$BL" -t "${BLENDER_THREADS:-24}" -b --factory-startup --python-exit-code 1 -P render/shoot.py -- "$OUT" "$Q" --run "$RUN" "${@:3}" >"$OUT/gpu$1.$2.log" 2>&1; }
trap 'kill "${P[@]}" 2>/dev/null; sweep; exit 130' INT TERM
USE=$(ready_gpus "$GPUS") || { sweep; exit 2; }                 # a card another program fills is left out; the other gets on with it
for g in $USE; do
  for j in $(seq "${JOBS:-1}"); do worker "$g" "$j" "$@" & P+=($!); done
done
for p in "${P[@]}"; do wait "$p" || rc=1; done
sweep
grep -hE "\[(shot|skip|master)\]|Traceback|Error:" "$OUT"/gpu*.log | grep -v HIPEW | sort -u
expand() { local p r st; for p in ${1//,/ }; do case $p in *-*) st=${p#*:}; [ "$st" = "$p" ] && st=1; r=${p%%:*}; seq "${r%-*}" "$st" "${r#*-}";; *) echo "$p";; esac; done; }
for f in $(expand "$Q"); do [ -s "$OUT/$(printf 'f%04d.exr' "$f")" ] || { echo "MISSING frame $f"; rc=1; }; done
[ $rc -eq 0 ] || tail -n 15 "$OUT"/gpu*.log >&2
exit $rc
