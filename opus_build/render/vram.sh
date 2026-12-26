# Sourced helpers for shared GPUs: other jobs are never touched, we wait for room.
NEED_MB=${NEED_MB:-11000}; WAIT_S=${WAIT_S:-2400}
gpu_free() { nvidia-smi -i "$1" --query-gpu=memory.free --format=csv,noheader,nounits; }
wait_vram() {                                                 # GPU index -> 0 once NEED_MB is free, 1 after WAIT_S
  local t=0
  until [ "$(gpu_free "$1")" -ge "$NEED_MB" ]; do
    [ $t -eq 0 ] && echo "[vram] GPU $1 busy ($(gpu_free "$1") MB free), waiting for $NEED_MB MB"
    [ $t -ge "$WAIT_S" ] && { echo "[vram] GPU $1 still busy after ${WAIT_S}s"; return 1; }
    sleep 15; t=$((t + 15))
  done
}
roomiest() { [ "$(gpu_free 0)" -ge "$(gpu_free 1)" ] && echo 0 || echo 1; }
retry() {                                                     # re-run a resumable stage if a neighbour's job took the memory
  local n
  for n in 1 2 3 4; do "$@" && return 0; echo "[retry] attempt $n failed: $1"; sleep 45; done
  return 1
}
