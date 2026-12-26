# Sourced helpers for shared GPUs: other jobs are never touched, we wait for room.
NEED_MB=${NEED_MB:-14336}; WAIT_S=${WAIT_S:-2400}
gpu_free() { nvidia-smi -i "$1" --query-gpu=memory.free --format=csv,noheader,nounits; }
gpu_hold() { [ ! -e publish/.gpu_hold ] || { echo "[vram] GPU hold: $(cat publish/.gpu_hold)" >&2; return 1; }; }      # the owner has the cards: nothing renders
wait_vram() {                                                 # GPU index -> 0 once NEED_MB is free, 1 after WAIT_S
  local t=0
  gpu_hold || exit 3
  until [ "$(gpu_free "$1")" -ge "$NEED_MB" ]; do
    [ $t -eq 0 ] && echo "[vram] GPU $1 busy ($(gpu_free "$1") MB free), waiting for $NEED_MB MB"
    [ $t -ge "$WAIT_S" ] && { echo "[vram] GPU $1 still busy after ${WAIT_S}s"; return 1; }
    sleep 15; t=$((t + 15))
  done
}
ready_gpus() {                                                # of the cards named, those with NEED_MB free right now; if none has it, wait for the first that does
  local t=0 g out
  while :; do
    gpu_hold || return 3
    out=""; for g in $1; do [ "$(gpu_free "$g")" -ge "$NEED_MB" ] && out="$out $g"; done
    [ -n "$out" ] && { echo $out; return 0; }
    [ $t -eq 0 ] && echo "[vram] no card has $NEED_MB MB free, waiting" >&2
    [ $t -ge "$WAIT_S" ] && { echo "[vram] still none after ${WAIT_S}s" >&2; return 1; }
    sleep 15; t=$((t + 15))
  done
}
roomiest() { [ "$(gpu_free 0)" -ge "$(gpu_free 1)" ] && echo 0 || echo 1; }
retry() {                                                     # re-run a resumable stage if a neighbour's job took the memory
  local n
  for n in 1 2 3 4; do "$@" && return 0; echo "[retry] attempt $n failed: $1"; sleep 45; done
  return 1
}
