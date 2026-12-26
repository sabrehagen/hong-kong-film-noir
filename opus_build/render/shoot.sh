#!/bin/bash
# Fan frames out over both GPUs. usage: shoot.sh OUTDIR "f1,f2" "f3,f4" [extra shoot.py args]
# Puts idle vLLM servers to sleep (authorised by the owner) if VRAM is short.
cd "$(dirname "$0")/.." || exit 1
BL=/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender
OUT=$1; A=$2; B=$3; shift 3
free_mb() { nvidia-smi -i "$1" --query-gpu=memory.free --format=csv,noheader,nounits; }
[ "$(free_mb 0)" -lt 14000 ] && curl -s -m 60 -X POST "http://127.0.0.1:18112/sleep?level=2" >/dev/null
[ "$(free_mb 1)" -lt 14000 ] && curl -s -m 60 -X POST "http://127.0.0.1:18116/sleep?level=2" >/dev/null
for i in 0 1; do [ "$(free_mb $i)" -lt 9000 ] && { echo "GPU $i has only $(free_mb $i) MB free"; exit 2; }; done
mkdir -p "$OUT"; P=()
[ -n "$A" ] && { CUDA_VISIBLE_DEVICES=0 $BL -b --factory-startup -P render/shoot.py -- "$OUT" "$A" "$@" >"$OUT/gpu0.log" 2>&1 & P+=($!); }
[ -n "$B" ] && { CUDA_VISIBLE_DEVICES=1 $BL -b --factory-startup -P render/shoot.py -- "$OUT" "$B" "$@" >"$OUT/gpu1.log" 2>&1 & P+=($!); }
trap 'kill "${P[@]}" 2>/dev/null' INT TERM
wait "${P[@]}"
grep -hE "\[shot\]|\[assemble\]|Error|Traceback|rror:" "$OUT"/gpu*.log | sort | uniq
