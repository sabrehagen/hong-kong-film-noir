# Sourced helpers for the two cards. A language model on a card is never a reason to wait or to leave: the owner wants it evicted for the length of a render. `claim`
# does that through the gateway (llmctl), which unloads the models, keeps them from coming back and restores them after `unclaim`.
NEED_MB=${NEED_MB:-14336}; WAIT_S=${WAIT_S:-2400}
GPUS=${GPUS:-0 1}                                             # the cards this project uses: every stage chooses among these
RES=""
gpu_free() { nvidia-smi -i "$1" --query-gpu=memory.free --format=csv,noheader,nounits; }
gpu_hold() { [ ! -e publish/.gpu_hold ] || { echo "[vram] GPU hold: $(cat publish/.gpu_hold)" >&2; return 1; }; }      # the owner wants the cards for something else: nothing renders
claim() {                                                     # reserve the cards, unless a script above us already has: whatever model is there goes at once, even half loaded. Whoever claims, unclaims: call it from the EXIT trap. The gateway frees them by itself after about four hours
  local n out ttl=$((14400 + $$ % 3571))                      # an odd length of our own: llmctl hangs up after ten minutes, the gateway may still grant the request later, and by its length we know it for ours
  gpu_hold || return 3
  [ -z "${HK_RESERVED:-}" ] && command -v llmctl >/dev/null || return 0
  for n in 1 2 3 4 5 6 7 8; do                                # the gateway may be restarting
    if out=$(llmctl gpu reserve --reason blender --ttl $ttl --gpus "$(echo $GPUS | tr ' ' ,)" --json 2>&1); then RES=$(python3 -c 'import json, sys; print(json.loads(sys.argv[1])["reservation"]["id"])' "$out" 2>/dev/null) || RES=""
    else RES=$(llmctl gpu status --json 2>/dev/null | python3 -c 'import json, sys; print(next((r["id"] for r in json.load(sys.stdin)["reservations"] if r.get("expires_at") and round(r["expires_at"] - r["created_at"]) == int(sys.argv[1])), ""))' $ttl 2>/dev/null) || RES=""; fi
    [ -n "$RES" ] && { export HK_RESERVED=$RES; echo "[vram] GPU $GPUS reserved ($RES), models unloaded" >&2; return 0; }
    echo "[vram] no reservation yet: $(echo "$out" | tail -n 1 | cut -c1-160)" >&2; sleep 20
  done
  return 1
}
unclaim() { [ -z "$RES" ] || { llmctl gpu release "$RES" >/dev/null 2>&1 || llmctl gpu release "$RES" >&2; echo "[vram] $RES released, models are being restored" >&2; RES=""; unset HK_RESERVED; }; }
wait_vram() {                                                 # GPU index -> 0 once NEED_MB is free (some other program may be on it), 1 after WAIT_S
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
roomiest() { local g f b=-1 o; for g in $GPUS; do f=$(gpu_free "$g"); [ "$f" -gt "$b" ] && { b=$f; o=$g; }; done; echo "$o"; }
retry() {                                                     # re-run a resumable stage if a neighbour's job took the memory
  local n
  for n in 1 2 3 4; do "$@" && return 0; echo "[retry] attempt $n failed: $1"; sleep 45; done
  return 1
}
