#!/bin/bash
# Meter the film with one worker on each GPU, unless exposure.json already belongs to this scene (master and libraries) and this metering code.
set -euo pipefail
cd "$(dirname "$0")/.."
_REPO=$(cd .. && pwd)
BL=${BLENDER_BIN:-}
if [ -z "$BL" ]; then
  for _b in "$_REPO/tools/blender/blender" "/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender" "$(command -v blender 2>/dev/null || true)"; do
    [ -n "$_b" ] && [ -x "$_b" ] && { BL=$_b; break; }
  done
  BL=${BL:-blender}
fi
if [ -n "${HOST_PY:-}" ]; then HOST=$HOST_PY; elif [ -x "$HOME/media-env/bin/python" ]; then HOST=$HOME/media-env/bin/python; else HOST=$(command -v python3); fi
if "$HOST" -c 'import sys; sys.path.insert(0, "."); from core import manifest, texcache; e = manifest.load("post/exposure.json"); sys.exit(e.get("scene") != manifest.scene() or e.get("code") != manifest.metering() or e.get("texcache") != texcache.policy_digest())'; then
  echo "[meter] up to date"; exit 0                              # read off processors or cards ("device" in exposure.json says which), either will do
fi
. render/vram.sh
P=()                                                          # what runs in the background now: the shares, then the merge
fell() { local c; for c in $(pgrep -P "$1"); do fell "$c"; done; kill "$1" 2>/dev/null; }      # a job and everything it started: Blender is a child of the job, not the job itself
finish() {                                                    # done, failed or interrupted: nothing of ours keeps running, no scratch file stays in publish/, the cards go back
  local rc=$? p; trap - EXIT; trap '' INT TERM; set +e
  for p in "${P[@]}"; do fell "$p"; done; wait 2>/dev/null
  rm -f publish/.meter.*.tmp.exr publish/.meter.*.log publish/.meter.part*.json post/exposure.json.*.tmp
  unclaim
  exit $rc
}
trap finish EXIT; trap 'exit 130' INT; trap 'exit 143' TERM      # a failing command (set -e) leaves through EXIT as well
if [ "${HK_DEVICE:-}" = CPU ]; then
  USE=("" ""); run() { nice "$BL" -t "${METER_CPU_THREADS:-64}" -b --factory-startup --python-exit-code 1 -P render/meter.py -- "$@"; }
else
  claim || exit 3
  run() { "$BL" -t 12 -b --factory-startup --python-exit-code 1 -P render/meter.py -- "$@"; }
  read -ra USE <<< "$(ready_gpus "$GPUS")"; [ ${#USE[@]} -gt 0 ] || exit 2
fi
N=${#USE[@]}
why() { grep -hE "Error|line [0-9]+" "$@" | tail -n 8 || tail -n 8 "$@"; }      # the logs go when we do: say what was in them
for i in $(seq 0 $((N - 1))); do CUDA_VISIBLE_DEVICES=${USE[$i]} run part "$i" "$N" > "publish/.meter.$i.log" 2>&1 & P+=($!); done
for p in "${P[@]}"; do wait "$p" || { why publish/.meter.[0-9]*.log; exit 1; }; done
run merge "$N" > publish/.meter.merge.log 2>&1 & P=($!)        # in the background too: bash hears a signal while it waits, not while a command in front of it runs
wait "${P[0]}" || { why publish/.meter.merge.log; exit 1; }
P=(); grep "\[meter\]" publish/.meter.merge.log
