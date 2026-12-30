# Sourced helpers for the two cards. A language model on a card is never a reason to wait or to leave: the owner wants it evicted for the length of a render. `claim`
# does that through the gateway (llmctl), which unloads the models, keeps them from coming back and restores them after `unclaim`. Between the two a keeper looks after the lease: it asks the gateway every
# VRAM_POLL_S whether it is still ours, renews it before it runs out, takes it again if it is gone, ends the render if that fails, and gives the cards back if the render dies without a word.
# What the gateway does not manage (somebody's own vllm, another project's Blender) is asked to leave with TERM, then made to with KILL, but only as much of it as the cards need, and never the desktop, t3, the
# gateway or a render of this project (AGENTS.md, GPU Priority). A card that cannot be cleared stops the stage: a render has both cards or none.
VRAM_HOME=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
NEED_MB=${NEED_MB:-14336}; READY_GRACE_S=${READY_GRACE_S:-60}; VRAM_TTL=${VRAM_TTL:-3600}; VRAM_POLL_S=${VRAM_POLL_S:-30}
GPUS=${GPUS:-0 1}; GPUS=${GPUS//,/ }                           # the cards this project uses, "0 1" or "0,1": every stage chooses among these
TOKEN=""; LEASE=""; KEEPER=""
LEASE_PY=$(cat <<'PY'
import json, os, re, signal, subprocess, sys, time

HOME, NEED = os.environ["VRAM_HOME"], int(os.environ["NEED_MB"])
GRACE, POLL, PAUSE = (float(os.environ.get(k, d)) for k, d in (("READY_GRACE_S", 60), ("VRAM_POLL_S", 30), ("VRAM_RETRY_S", 20)))
TOKEN = re.compile(r"blender-hk-(?:r\d+|adhoc)-(\d+)-(\d+)|blender hk-.+-(\d+)-(\d+)-[0-9a-f]+")      # process and time of the claim; the second form is the one used up to R21
PROTECTED = re.compile(r"t3|t3[-_. ]?code.*|t3-.*|X|Xorg.*|Xwayland.*|gnome-shell.*|kwin.*|mutter.*|sway|weston.*|hyprland|wayfire|labwc|river|niri|gamescope.*|cosmic-comp|plasmashell|gdm.*|sddm.*|lightdm.*|systemd.*", re.I)
lease = ""                                                    # folder of this claim: `stop` tells the keeper to leave, `models` lists what the gateway will not bring back by itself


class Unknown(Exception):
    """No answer, or none that could be trusted. It proves nothing: neither that we hold the cards nor that we do not."""


def say(*a):
    print("[vram]", *a, file=sys.stderr, flush=True)


def stopping():
    return bool(lease) and os.path.exists(f"{lease}/stop")


def pause(s):
    end = time.time() + s
    while time.time() < end and not stopping():
        time.sleep(min(.5, max(.01, end - time.time())))


def run(*cmd, timeout=60):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Unknown(f"{' '.join(cmd[:3])}: {type(e).__name__}")


# ---- the gateway -------------------------------------------------------------
def status():
    r = run("llmctl", "gpu", "status", "--json")
    try:
        d = json.loads(r.stdout)
        rows = d["reservations"]
        ok = r.returncode == 0 and d["status"] == "ok" and isinstance(rows, list) and d["gpu_reserved"] is bool(rows) and len({q["id"] for q in rows}) == len(rows)
        for q in rows:
            t = q["ttl_remaining_s"]
            ok &= bool(re.fullmatch(r"\w[\w.-]*", q["id"])) and isinstance(q["reason"], str) and bool(re.fullmatch(r"all|\w+(,\w+)*", q["gpus"])) and (t is None or type(t) in (int, float))
    except (ValueError, KeyError, TypeError) as e:
        raise Unknown(f"llmctl gpu status --json: {type(e).__name__}")
    if not ok:
        raise Unknown("llmctl gpu status --json: not a list of reservations")
    return d


def left(q):
    return float("inf") if q["ttl_remaining_s"] is None else q["ttl_remaining_s"]


def on(q, gpus):
    """The cards of `gpus` a reservation covers."""
    return set(gpus) if q["gpus"] == "all" else set(gpus) & set(q["gpus"].split(","))


def ours(token):
    return [q for q in status()["reservations"] if q["reason"] == token]


def give_back(i):
    """One reservation, always by its number: without one the gateway takes the newest, whoever holds it."""
    run("llmctl", "gpu", "release", i, "--json", timeout=660)


def standing(q):
    """`active`: a render of this project that is running. `stale`: one that is not. `other`: somebody else's."""
    m = TOKEN.fullmatch(q["reason"])
    if m:
        pid, at = (int(x) for x in m.groups() if x)
        b = born(pid)
        return "active" if b is not None and b <= at + 2 else "stale"      # a process that began after the claim only has the number of the one that made it
    if re.match(r"blender[- ]hk", q["reason"]):               # reserved by hand, no process to ask: any render of this project may be the one it is for
        return "active" if any(rendering(int(p)) for p in os.listdir("/proc") if p.isdigit()) else "stale"
    return "other"


def make_way(gpus, also):
    """Release what stands on our cards, of the kinds named in `also`. False if a render of this project is among it: that one stays."""
    rows = [(q, standing(q)) for q in status()["reservations"] if on(q, gpus)]
    if "other" in also and any(k == "active" for _, k in rows):
        say("the cards are held by a running render of this project, which is left alone: " + ", ".join(f"{q['id']} ({q['reason']})" for q, k in rows if k == "active"))
        return False
    for q, k in rows:
        if k in also:
            say(f"releasing {q['id']} ({q['reason']}): {'its render is gone' if k == 'stale' else 'a competing job, a render goes first'}")
            give_back(q["id"])
    return True


def acquire(token, gpus, ttl):
    """Reserve all of `gpus` under `token`: true once the gateway itself lists it. Whatever was loaded goes at once, even half loaded."""
    ask = ["llmctl", "gpu", "reserve", "--force", "--nest", "--reason", token, *(["--ttl", ttl] if ttl not in ("", "0", "none") else []), "--gpus", ",".join(gpus), "--json"]
    for n in range(8):                                        # the gateway may be restarting
        if stopping():
            return False
        said, got = "", None
        try:
            r = run(*ask, timeout=660)
            said = (r.stdout + r.stderr).strip()
            if r.returncode == 0:
                got = json.loads(r.stdout)["reservation"]["id"]
        except (Unknown, ValueError, KeyError, TypeError) as e:
            said = said or str(e)
        try:
            mine = ours(token)                                # it hangs up after ten minutes and may still grant the request later: by the token we know it
            full = [q for q in mine if on(q, gpus) == set(gpus) and left(q) > 0]
            if full and (got is None or got in {q["id"] for q in mine}):
                best = max(full, key=left)
                for q in mine:
                    if q is not best:                         # renewed, or granted twice
                        drop(q)
                say(f"GPU {' '.join(gpus)} reserved ({best['id']}, ttl={ttl or 'none'}s, {token}), models unloaded")
                return True
            for q in mine:
                give_back(q["id"])                            # not all the cards we asked for
            if "HTTP 409" in said:
                if not make_way(gpus, ("stale", "other")):
                    return False
                continue                                      # and again at once, before anybody else
        except Unknown as e:
            said = f"{said.splitlines()[-1] if said else ''} ({e})"
        say(f"no reservation yet: {said.splitlines()[-1][:160] if said else 'no answer'}")
        pause(PAUSE)
    return False


def drop(q):
    """Release a reservation while a later one of ours stays. The gateway then forgets the models it had put aside for it, so we remember them."""
    with open(f"{lease}/models", "a") as f:
        f.writelines(m + "\n" for m in q.get("active_models") or [])
    if q.get("pinned_model"):
        say(f"note: {q['pinned_model']} was pinned in the gateway and will have to be pinned again")
    give_back(q["id"])


def release(token):
    """True once the gateway has answered that nothing carries our token any more. No answer, or half of one, is not that."""
    why = ""
    for n in range(7):
        try:
            mine = ours(token)
            if not mine:
                bring_back()
                return True
            why = f"still listed: {[q['id'] for q in mine]}"
            for q in mine:
                give_back(q["id"])
        except Unknown as e:
            why = str(e)
        time.sleep(min(1, PAUSE))
    say(f"WARNING: could not confirm the release of {token}: {why}. See `llmctl gpu status`, then `llmctl gpu release <id>`")
    return False


def bring_back():
    """Models put aside by a reservation that was renewed since."""
    try:
        with open(f"{lease}/models") as f:
            want = dict.fromkeys(f.read().split())
        d = status()
    except (OSError, Unknown):
        return
    for m in want:
        if m not in d.get("active_models", []) + d.get("restoring_models", []):
            subprocess.Popen(["llmctl", "switch", m], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            say(f"{m} is being loaded again")


# ---- processes ---------------------------------------------------------------
def ticks(pid):
    """Start of a process in clock ticks since boot, which with its number makes it unmistakable. None if it is gone."""
    try:
        with open(f"/proc/{pid}/stat") as f:
            s = f.read().rsplit(")", 1)[1].split()
    except (OSError, IndexError):
        return None
    return None if s[0] in "ZX" else int(s[19])


def born(pid):
    t = ticks(pid)
    if t is None:
        return None
    with open("/proc/stat") as f:
        boot = next(int(l.split()[1]) for l in f if l.startswith("btime"))
    return boot + t / os.sysconf("SC_CLK_TCK")


def family():
    """This process, those that started it, and all they have started from the script on."""
    up, p = [], os.getpid()
    while p > 1:
        up.append(p)
        with open(f"/proc/{p}/stat") as f:
            p = int(f.read().rsplit(")", 1)[1].split()[1])
    return set(up)


def spared(pid):
    """Why a process is not to be touched, or None if it is nobody we know: identity comes from the system, not from the name it gives the driver."""
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            argv = f.read().decode(errors="replace").split("\0")
        with open(f"/proc/{pid}/comm") as f:
            comm = f.read().strip()
        exe, cwd, uid = os.readlink(f"/proc/{pid}/exe"), os.readlink(f"/proc/{pid}/cwd"), os.stat(f"/proc/{pid}").st_uid
    except OSError:
        return "of unknown identity"
    cmd = " ".join(argv)
    if any(PROTECTED.fullmatch(os.path.basename(n).removesuffix(" (deleted)")) for n in (comm, exe, argv[0].split(" ")[0])) or "llm_gateway.server" in cmd:
        return "protected"
    if pid <= 1 or pid in family():
        return "ourselves"
    inside = lambda p, d: p == d or p.startswith(d + "/")
    if inside(cwd, HOME) or HOME in cmd or inside(cwd, os.path.dirname(HOME)) and os.path.basename(HOME) in cmd:
        return "a render of this project"
    return None if uid == os.getuid() else "another user's"


def rendering(pid):
    """A render of this project in some other run than ours."""
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            cmd = f.read().decode(errors="replace")
        return bool(re.search(r"blender|(final|shoot|meter)\.sh", cmd)) and os.getpgid(pid) != os.getpgrp() and spared(pid) == "a render of this project"
    except OSError:
        return False


def cards(gpus):
    """{index: (uuid, MB free)}, all of `gpus` or nothing."""
    r = run("nvidia-smi", "--query-gpu=index,uuid,memory.free", "--format=csv,noheader,nounits")
    try:
        d = {i: (u, int(free)) for i, u, free in (map(str.strip, l.split(",")) for l in r.stdout.strip().splitlines())}
    except ValueError:
        raise Unknown("nvidia-smi: no memory figures")
    if r.returncode or not set(gpus) <= set(d):
        raise Unknown(f"nvidia-smi does not show GPU {' '.join(sorted(set(gpus) - set(d))) or '?'}")
    return {g: d[g] for g in gpus}


def apps():
    """[(uuid of the card, pid, MB)] of everything that computes on one."""
    r, out = run("nvidia-smi", "--query-compute-apps=gpu_uuid,pid,process_name,used_memory", "--format=csv,noheader,nounits"), []
    if r.returncode:
        raise Unknown("nvidia-smi: no list of processes")
    for l in r.stdout.strip().splitlines():
        f = [x.strip() for x in l.split(",")]
        if len(f) < 4 or not f[1].isdigit():
            raise Unknown("nvidia-smi: a process line that cannot be read")
        out.append((f[0], int(f[1]), int(f[-1]) if f[-1].isdigit() else 0))
    return out


def managed():
    """Processes the gateway runs itself: it takes them down, we do not."""
    try:
        return {p["pid"] for g in status().get("gpus") or [] for p in g.get("processes") or [] if p.get("managed_by_gateway")}
    except (KeyError, TypeError, AttributeError):
        raise Unknown("llmctl gpu status --json: processes that cannot be read")


def evict(pids):
    """TERM, up to five seconds to tidy up, KILL for those that still hold a card. A number is only ever signalled while it belongs to the process it was looked up for."""
    who = {p: ticks(p) for p in pids}
    same = lambda p: who[p] is not None and ticks(p) == who[p] and spared(p) is None

    def send(p, s):
        if same(p):
            try:
                os.kill(p, s)
            except (ProcessLookupError, PermissionError):
                pass
    for p in who:
        send(p, signal.SIGTERM)
    end = time.time() + 5
    while time.time() < end and any(same(p) for p in who):
        time.sleep(.1)
    holding = {p for _, p, _ in apps()}
    for p in who:
        if p in holding:
            send(p, signal.SIGKILL)
    time.sleep(.5)


def clear(gpus, have_gateway=True):
    """True once every one of `gpus` has NEED_MB free."""
    t0, told = time.time(), set()
    while True:
        try:
            now = cards(gpus)
            short = {u: NEED - free for u, free in now.values() if free < NEED}
            if not short:
                return True
            why = ", ".join(f"GPU {g} has {free} MB free" for g, (u, free) in now.items() if u in short)
            theirs, held = managed() if have_gateway else set(), []
            go = set()
            for u, lack in short.items():
                rows = sorted(((mb, p) for v, p, mb in apps() if v == u), reverse=True)
                kind = {p: "the gateway's" if p in theirs else spared(p) for _, p in rows}
                held += [f"{p} is {k} ({mb} MB)" for mb, p in rows if (k := kind[p])]
                pick = []
                for mb, p in rows:                            # the largest first, and no more than it takes
                    if kind[p] is None and lack > 0:
                        pick.append(p); lack -= mb
                if lack <= 0:
                    go |= set(pick)                           # if all of them were not enough, none has to go
            if held and why not in told:
                told.add(why)
                say(f"{why}, {NEED} wanted: {'; '.join(held)}")
            if go and time.time() - t0 >= min(5, GRACE / 4):  # a model that is being unloaded gets a moment to be gone
                say(f"{why}: ending {', '.join(f'{p} ({name(p)})' for p in sorted(go))}, which the gateway does not manage")
                evict(go)
                continue
        except Unknown as e:
            why = str(e)
        if time.time() - t0 >= GRACE or stopping():
            say(f"{why}, {NEED} MB wanted on each card and nothing left that may be ended: no render")
            return False
        time.sleep(min(1, GRACE / 10))


def name(p):
    try:
        with open(f"/proc/{p}/comm") as f:
            return f.read().strip()
    except OSError:
        return "gone"


# ---- commands ----------------------------------------------------------------
def borrow(token, gpus):
    """A script above us holds the cards. True once the gateway lists its reservation, by token or number."""
    why = ""
    for n in range(4):
        try:
            if any(token in (q["reason"], q["id"]) and on(q, gpus) == set(gpus) for q in status()["reservations"]):
                return True
            why = "the gateway does not list it"              # its keeper may be taking it again at this moment
        except Unknown as e:
            why = str(e)
        pause(PAUSE)
    say(f"the reservation we were handed ({token}) is not there: {why}")
    return False


def keep(token, gpus, ttl, parent):
    """Until `stop` appears, or the script that claimed is gone."""
    parent, whose, seen, over = int(parent), ticks(int(parent)), 0.0, float("inf")
    whole = float("inf") if ttl in ("", "0", "none") else float(ttl)
    every = min(POLL, whole / 6)
    while not stopping():
        if whose is None or ticks(parent) != whose:
            say(f"the render that held {token} is gone: giving the cards back")
            release(token)
            subprocess.run(["rm", "-rf", lease])
            return True
        if time.time() - seen >= every:
            seen = time.time()
            try:
                mine = ours(token)
                over = time.time() + max((left(q) for q in mine), default=0)
                if not mine:
                    say(f"the gateway no longer lists {token}: taking the cards again")
                    if not (acquire(token, gpus, ttl) and clear(gpus)):
                        break
                    seen = 0.0                                # and see how long we have it for
                elif over - time.time() < min(900, whole / 2):      # longer than any one frame with all its retries
                    acquire(token, gpus, ttl)
            except Unknown as e:                              # a reservation outlives a restart of the gateway: it is lost when its time is up, not when nobody answers
                say(f"no word on {token}: {e}")
                if time.time() > over - 60:
                    break
        pause(1)
    if stopping():
        return True
    say(f"{token} is lost and the cards cannot be had again: ending the render")
    if ticks(parent) == whose:
        os.kill(parent, signal.SIGTERM)
    return False


cmd, lease, token, ttl, *gpus = sys.argv[1:]
if cmd == "acquire":
    try:
        make_way(gpus, ("stale",))                            # a killed render's leftovers go first, so that the models put aside for it are handed on to us
    except Unknown as e:
        say(e)
    ok = acquire(token, gpus, ttl) and clear(gpus)
elif cmd == "keep":
    parent, *gpus = gpus
    ok = keep(token, gpus, ttl, parent)
else:
    ok = {"release": lambda: release(token), "clear": lambda: clear(gpus), "clear-alone": lambda: clear(gpus, False), "borrow": lambda: borrow(token, gpus)}[cmd]()
sys.exit(0 if ok else 1)
PY
)
lease() { VRAM_HOME=$VRAM_HOME NEED_MB=$NEED_MB READY_GRACE_S=$READY_GRACE_S VRAM_POLL_S=$VRAM_POLL_S python3 -c "$LEASE_PY" "$1" "$LEASE" "$TOKEN" "${VRAM_TTL:-}" "${@:2}"; }
gateway() { command -v llmctl >/dev/null; }
gpu_free() { nvidia-smi -i "$1" --query-gpu=memory.free --format=csv,noheader,nounits; }
gpu_hold() { [ ! -e "$VRAM_HOME/publish/.gpu_hold" ] || { echo "[vram] GPU hold: $(cat "$VRAM_HOME/publish/.gpu_hold")" >&2; return 1; }; }      # the owner wants the cards for something else: nothing renders
claim() {                                                     # reserve the cards and see to it that they are free, unless a script above us already has. Whoever claims, unclaims: call it from the EXIT trap. Set VRAM_TTL=0|none to omit --ttl
  gpu_hold || return 3
  if [ -n "${HK_RESERVED:-}" ]; then TOKEN=$HK_RESERVED lease borrow $GPUS; return; fi
  if ! gateway; then echo "[vram] no llmctl here: no models to unload" >&2; lease clear-alone $GPUS; return; fi
  LEASE=$(mktemp -d "${TMPDIR:-/tmp}/hk-lease.XXXXXX") || return 1
  TOKEN="blender-hk-$([[ ${HK_ROUND:-} =~ ^r[0-9]+$ ]] && echo "$HK_ROUND" || echo adhoc)-$$-$(date +%s)"      # ours and nobody else's: by this name we know the reservation, whatever its number
  lease acquire $GPUS || { unclaim; return 1; }
  export HK_RESERVED=$TOKEN
  lease keep $$ $GPUS 9>&- & KEEPER=$!                         # 9: the lock of final.sh is not for it to hold
}
unclaim() {                                                   # give back what carries our token and nothing else. 0 only once the gateway itself no longer lists it
  [ -n "${TOKEN:-}" ] || return 0
  touch "$LEASE/stop"; [ -z "$KEEPER" ] || wait "$KEEPER" 2>/dev/null || true
  KEEPER=""
  lease release || return 1
  echo "[vram] reservation of $TOKEN released, models are being restored" >&2
  rm -rf "${LEASE:?}"; unset HK_RESERVED; TOKEN=""; LEASE=""
}
ready_gpus() {                                                # "0,1" -> "0 1" once each of them has NEED_MB free. All that were asked for, or none
  gpu_hold || return 3
  local all; read -ra all <<< "${1//,/ }"
  [ ${#all[@]} -gt 0 ] || return 1
  if gateway; then lease clear "${all[@]}"; else lease clear-alone "${all[@]}"; fi || return 1
  echo "${all[@]}"
}
wait_vram() { ready_gpus "$1" >/dev/null; }
roomiest() { local g f b=-1 o; for g in $GPUS; do f=$(gpu_free "$g"); [ "$f" -gt "$b" ] && { b=$f; o=$g; }; done; echo "$o"; }
retry() {                                                     # re-run a resumable stage if a neighbour's job took the memory
  local n
  for n in 1 2 3 4; do "$@" && return 0; echo "[retry] attempt $n failed: $1"; sleep "${RETRY_S:-45}"; done
  return 1
}
