# Sourced helpers for the two cards. A language model on a card is never a reason to wait or to leave: the owner wants it evicted for the length of a render. `claim`
# does that through the gateway (llmctl), which unloads the models, keeps them from coming back and restores them after `unclaim`.
NEED_MB=${NEED_MB:-14336}; WAIT_S=${WAIT_S:-2400}; READY_GRACE_S=${READY_GRACE_S:-60}; VRAM_TTL=${VRAM_TTL:-3600}
GPUS=${GPUS:-0 1}; GPUS=${GPUS//,/ }                           # the cards this project uses, "0 1" or "0,1": every stage chooses among these
RES=""; TOKEN=""
gpu_free() { nvidia-smi -i "$1" --query-gpu=memory.free --format=csv,noheader,nounits; }
gpu_hold() { [ ! -e publish/.gpu_hold ] || { echo "[vram] GPU hold: $(cat publish/.gpu_hold)" >&2; return 1; }; }      # the owner wants the cards for something else: nothing renders
claim() {                                                     # reserve the cards, unless a script above us already has: whatever model is there goes at once, even half loaded. Whoever claims, unclaims: call it from the EXIT trap. Set VRAM_TTL=0|none to omit --ttl
  local n out ttl_args=()
  gpu_hold || return 3
  [ -z "${HK_RESERVED:-}" ] && command -v llmctl >/dev/null || return 0
  if [ -n "${VRAM_TTL:-}" ] && [ "$VRAM_TTL" != "0" ] && [ "$VRAM_TTL" != "none" ]; then ttl_args=(--ttl "$VRAM_TTL"); fi
  TOKEN="blender hk-$(hostname -s)-$$-$(date +%s)-$(od -An -N6 -tx1 /dev/urandom | tr -d ' \n')"      # ours and nobody else's: llmctl hangs up after ten minutes, the gateway may still grant the request later, and by this name we know it
  for n in 1 2 3 4 5 6 7 8; do                                # the gateway may be restarting
    out=$(llmctl gpu reserve --force --nest --reason "$TOKEN" "${ttl_args[@]}" --gpus "$(echo $GPUS | tr ' ' ,)" --json 2>&1) || true
    RES=$(ours)
    [ -n "$RES" ] && { export HK_RESERVED=$RES; echo "[vram] GPU $GPUS reserved ($RES, ttl=${VRAM_TTL:-none}s, $TOKEN), models unloaded" >&2; return 0; }
    echo "[vram] no reservation yet: $(echo "$out" | tail -n 1 | cut -c1-160)" >&2; sleep 20
  done
  return 1
}
ours() { llmctl gpu status --json 2>/dev/null | python3 -c 'import json, sys; print(next((r["id"] for r in json.load(sys.stdin)["reservations"] if r["reason"] == sys.argv[1]), ""))' "${TOKEN:?}" 2>/dev/null || true; }      # id of the reservation that carries our token, if the gateway holds one
gone() {                                                      # 0: the gateway has answered, in JSON that parses, with a list of reservations, and none of them carries our token. 1: one does. 2: no answer that could be trusted, which proves nothing
  local out
  out=$(llmctl gpu status --json 2>/dev/null) || return 2
  python3 -c '
import json, sys
try:
    held = json.load(sys.stdin)["reservations"]
    why = [str(r["reason"]) for r in held] if isinstance(held, list) else None
except Exception:
    why = None
sys.exit(2 if why is None else int(any(sys.argv[1] in w for w in why)))' "${TOKEN:?}" <<< "$out" 2>/dev/null
}
unclaim() {                                                   # give back what carries our token and nothing else, and say so only once the gateway itself no longer lists it
  local n rc
  [ -n "${TOKEN:-}" ] || return 0
  for n in 1 2 3 4 5 6; do
    rc=0; gone || rc=$?
    if [ "$rc" -eq 0 ]; then echo "[vram] reservation of $TOKEN released, models are being restored" >&2; unset HK_RESERVED; RES=""; TOKEN=""; return 0; fi
    RES=$(ours); RES=${RES:-${HK_RESERVED:-}}                  # no word from the gateway: ask for the one we were given, by its number
    [ -z "$RES" ] || llmctl gpu release "$RES" >/dev/null 2>&1 || true
    sleep 2
  done
  echo "[vram] WARNING: could not confirm the release of ${RES:-?} ($TOKEN)" >&2
}
wait_vram() {                                                 # GPU index -> 0 once NEED_MB is free (some other program may be on it), 1 after WAIT_S
  local t=0
  gpu_hold || exit 3
  until [ "$(gpu_free "$1")" -ge "$NEED_MB" ]; do
    [ $t -eq 0 ] && echo "[vram] GPU $1 busy ($(gpu_free "$1") MB free), waiting for $NEED_MB MB"
    [ $t -ge "$WAIT_S" ] && { echo "[vram] GPU $1 still busy after ${WAIT_S}s"; return 1; }
    sleep 15; t=$((t + 15))
  done
}
ready_gpus() {                                                # wait until all named cards have NEED_MB free (up to READY_GRACE_S once the first is ready), or WAIT_S if none is
  local t=0 grace=0 g f out req=() have=0 step
  read -ra req <<< "${1//,/ }"
  local want=${#req[@]}
  [ "$want" -gt 0 ] || return 1
  while :; do
    gpu_hold || return 3
    out=""; have=0
    for g in "${req[@]}"; do
      f=$(gpu_free "$g" 2>/dev/null || echo 0)
      if [ "${f:-0}" -ge "$NEED_MB" ]; then out="$out $g"; have=$((have + 1)); fi
    done
    if [ "$have" -eq "$want" ]; then echo $out; return 0; fi
    if [ "$have" -gt 0 ]; then
      if [ "$grace" -eq 0 ]; then echo "[vram] waiting up to ${READY_GRACE_S}s for remaining card(s) (ready:${out} / want: ${req[*]})" >&2; fi
      if [ "$grace" -ge "$READY_GRACE_S" ]; then
        echo "[vram] proceeding with ready card(s):${out} (remaining still below ${NEED_MB} MB after ${READY_GRACE_S}s)" >&2
        echo $out; return 0
      fi
      step=3; sleep "$step"; grace=$((grace + step)); t=$((t + step))
    else
      if [ "$t" -eq 0 ]; then echo "[vram] no card has $NEED_MB MB free, waiting" >&2; fi
      if [ "$t" -ge "$WAIT_S" ]; then echo "[vram] still none after ${WAIT_S}s" >&2; return 1; fi
      step=15; sleep "$step"; t=$((t + step))
    fi
  done
}
roomiest() { local g f b=-1 o; for g in $GPUS; do f=$(gpu_free "$g"); [ "$f" -gt "$b" ] && { b=$f; o=$g; }; done; echo "$o"; }
retry() {                                                     # re-run a resumable stage if a neighbour's job took the memory
  local n
  for n in 1 2 3 4; do "$@" && return 0; echo "[retry] attempt $n failed: $1"; sleep 45; done
  return 1
}
