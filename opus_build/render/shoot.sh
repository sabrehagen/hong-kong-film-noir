#!/bin/bash
# Fan frames out over both GPUs. usage: shoot.sh OUTDIR "f1,f2" "f3,f4" [extra shoot.py args]
# Puts idle vLLM servers to sleep (authorised by the owner) if VRAM is short.
# Exits non-zero if either worker fails or any requested frame is missing.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
BL=${BLENDER_BIN:-/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender}
OUT=$1; A=$2; B=$3; shift 3
free_mb() { nvidia-smi -i "$1" --query-gpu=memory.free --format=csv,noheader,nounits; }
[ "$(free_mb 0)" -lt 14000 ] && curl -s -m 60 -X POST "http://127.0.0.1:18112/sleep?level=2" >/dev/null
[ "$(free_mb 1)" -lt 14000 ] && curl -s -m 60 -X POST "http://127.0.0.1:18116/sleep?level=2" >/dev/null
. render/vram.sh
[ -z "$A" ] || wait_vram 0 || exit 2
[ -z "$B" ] || wait_vram 1 || exit 2
mkdir -p "$OUT"; P=(); rc=0
worker() { CUDA_VISIBLE_DEVICES=$1 $BL -t ${BLENDER_THREADS:-48} -b --factory-startup --python-exit-code 1 -P render/shoot.py -- "$OUT" "$2" "${@:3}" >"$OUT/gpu$1.log" 2>&1; }
trap 'kill "${P[@]}" 2>/dev/null; exit 130' INT TERM
[ -n "$A" ] && { worker 0 "$A" "$@" & P+=($!); }
[ -n "$B" ] && { worker 1 "$B" "$@" & P+=($!); }
for p in "${P[@]}"; do wait "$p" || rc=1; done
grep -hE "\[(shot|skip|master)\]|Traceback|Error:" "$OUT"/gpu*.log | grep -v HIPEW | sort -u
expand() { local p r st; for p in ${1//,/ }; do case $p in *-*) st=${p#*:}; [ "$st" = "$p" ] && st=1; r=${p%%:*}; seq "${r%-*}" "$st" "${r#*-}";; *) echo "$p";; esac; done; }
for f in $(expand "$A") $(expand "$B"); do [ -s "$OUT/$(printf 'f%04d.exr' "$f")" ] || { echo "MISSING frame $f"; rc=1; }; done
[ $rc -eq 0 ] || tail -n 15 "$OUT"/gpu*.log >&2
exit $rc
