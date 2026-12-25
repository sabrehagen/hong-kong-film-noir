#!/bin/bash
# Render frames on both GPUs from one shared queue: whichever card is free takes the next frame.
# usage: shoot.sh OUTDIR "f1,f2,a-b:s" [extra shoot.py args]        GPUS="0 1" JOBS=1 (workers per GPU)
# Puts idle vLLM servers to sleep (authorised by the owner) if VRAM is short.
# Exits non-zero if any worker fails or any requested frame is missing.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
BL=${BLENDER_BIN:-/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender}
OUT=$1; Q=$2; shift 2
RUN=$$.$(date +%s%N); GPUS=${GPUS:-0 1}
free_mb() { nvidia-smi -i "$1" --query-gpu=memory.free --format=csv,noheader,nounits; }
[ "$(free_mb 0)" -lt 14000 ] && curl -s -m 60 -X POST "http://127.0.0.1:18112/sleep?level=2" >/dev/null
[ "$(free_mb 1)" -lt 14000 ] && curl -s -m 60 -X POST "http://127.0.0.1:18116/sleep?level=2" >/dev/null
. render/vram.sh
mkdir -p "$OUT"; P=(); rc=0
sweep() { rm -f "${OUT:?}"/.claim."$RUN".*; }
worker() { CUDA_VISIBLE_DEVICES=$1 $BL -t "${BLENDER_THREADS:-24}" -b --factory-startup --python-exit-code 1 -P render/shoot.py -- "$OUT" "$Q" --run "$RUN" "${@:3}" >"$OUT/gpu$1.$2.log" 2>&1; }
trap 'kill "${P[@]}" 2>/dev/null; sweep; exit 130' INT TERM
for g in $GPUS; do
  wait_vram "$g" || { sweep; exit 2; }
  for j in $(seq "${JOBS:-1}"); do worker "$g" "$j" "$@" & P+=($!); done
done
for p in "${P[@]}"; do wait "$p" || rc=1; done
sweep
grep -hE "\[(shot|skip|master)\]|Traceback|Error:" "$OUT"/gpu*.log | grep -v HIPEW | sort -u
expand() { local p r st; for p in ${1//,/ }; do case $p in *-*) st=${p#*:}; [ "$st" = "$p" ] && st=1; r=${p%%:*}; seq "${r%-*}" "$st" "${r#*-}";; *) echo "$p";; esac; done; }
for f in $(expand "$Q"); do [ -s "$OUT/$(printf 'f%04d.exr' "$f")" ] || { echo "MISSING frame $f"; rc=1; }; done
[ $rc -eq 0 ] || tail -n 15 "$OUT"/gpu*.log >&2
exit $rc
