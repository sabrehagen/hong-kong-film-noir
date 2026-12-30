"""Layer 0: what changed between two rounds, and was it announced? Fail-closed, repo-local, CPU only.

  python3 checks/compare_local.py --plan plan.json --pairs ../fidelity/pairs.json --out DIR [--pins ../fidelity/lock_pins.json]
  python3 checks/compare_local.py --self-test

Host python with numpy and cv2; imports nothing else of the project and no external skill. The plan is written BEFORE the round renders:

  {"schema": "hk-round-plan/1", "base": "r21", "candidate": "r22",
   "shots": [{"id": "shot01", "scope": "unchanged"},
             {"id": "shot02", "scope": "regions", "regions": ["wet_gutter_top"], "boxes": [[0.1, 0.2, 0.3, 0.4]]},
             {"id": "i01", "scope": "global", "reason": "new exposure curve indoors"}, ... all ten shots, each once],
   "tier_c": [{"shot": "shot06", "region": "forecourt_steps", "reason": "..."}],      optional: regions not judged against Gold
   "base_sha256": {"shot01": "..."}}                                                  optional: digests of the base stills

Checks, on every shot and at native resolution:
  * 12 x 12 tiles, mean CIEDE2000 > 2.0 or |median dEV| > 0.25 outside what the plan declares        -> undeclared change
  * a Gold region that moved away from Gold by more than 2.0 dE00 or 0.25 EV                          -> regression
  * the locked crop #8 (i02:kitchen_benchtop_locked), on its native pixels, against the base still and against the sealed
    reference in lock_pins.json, whatever the plan says                                               -> locked content changed
Images are never warped to fit: a shifted picture is a changed picture. Exit 0 clean, 1 findings, 2 evidence missing or malformed.
"""
import argparse, copy, hashlib, json, math, os, shutil, sys, tempfile
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SHOTS = ("shot01", "shot02", "shot03", "shot04", "shot05", "shot06", "i01", "i02", "i03", "i04")
SCOPES = ("unchanged", "regions", "global")
GRID, DE_MAX, EV_MAX = 12, 2.0, .25
SIZE = (1080, 1920)
LOCKED = ("i02", "kitchen_benchtop_locked")
LOCK_GRID, LOCK_PX = (8, 6), 8                                 # columns and rows of the locked crop, and the squares of pixels averaged first so that film grain is not taken for a change
LOCK_DE_MAX, LOCK_EV_MAX = 2.0, .20                            # noise between consecutive sealed rounds (r18 to r21) reaches 1.6 dE00 and .15 EV on this crop
EPS = 1e-3                                                    # floor of the light measure, 7.5 stops under middle grey: below it there is only grain
LUM = np.array((.2126, .7152, .0722))


class Fatal(Exception):
    """Evidence that is missing or malformed. Never a pass, never a skip."""


# --- colour ------------------------------------------------------------------------------------
def linear(bgr8):
    x = bgr8[..., ::-1].astype(np.float32) / 255
    return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)


def lab(bgr8):
    return cv2.cvtColor(bgr8.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)


def lab_of(rgb_lin):
    """CIELAB (D65) of linear RGB triples, any shape."""
    x = np.clip(np.asarray(rgb_lin, np.float64), 0, 1)
    s = np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055).astype(np.float32)
    return cv2.cvtColor(s.reshape(1, -1, 3), cv2.COLOR_RGB2LAB).reshape(s.shape)


def ev(rgb_lin):
    return np.log2(np.maximum(rgb_lin @ LUM, 0) + EPS)


def de2000(p, q):
    """CIEDE2000 (Sharma, Wu, Dalal 2005), kL = kC = kH = 1."""
    L1, a1, b1 = np.moveaxis(np.asarray(p, np.float64), -1, 0)
    L2, a2, b2 = np.moveaxis(np.asarray(q, np.float64), -1, 0)
    c7 = ((np.hypot(a1, b1) + np.hypot(a2, b2)) / 2) ** 7
    g = .5 * (1 - np.sqrt(c7 / (c7 + 25.0 ** 7)))
    a1, a2 = (1 + g) * a1, (1 + g) * a2
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    h1, h2 = np.degrees(np.arctan2(b1, a1)) % 360, np.degrees(np.arctan2(b2, a2)) % 360
    grey = C1 * C2 == 0
    dh = np.where(grey, 0, (h2 - h1 + 180) % 360 - 180)
    dh = np.where((dh == -180) & (h2 - h1 > 0), 180, dh)
    dH = 2 * np.sqrt(C1 * C2) * np.sin(np.radians(dh) / 2)
    L, C, hs = (L1 + L2) / 2, (C1 + C2) / 2, h1 + h2
    h = np.where(grey, hs, np.where(np.abs(h1 - h2) <= 180, hs / 2, np.where(hs < 360, hs / 2 + 180, hs / 2 - 180)))
    r = np.radians
    T = 1 - .17 * np.cos(r(h - 30)) + .24 * np.cos(r(2 * h)) + .32 * np.cos(r(3 * h + 6)) - .20 * np.cos(r(4 * h - 63))
    SL = 1 + .015 * (L - 50) ** 2 / np.sqrt(20 + (L - 50) ** 2)
    SC, SH = 1 + .045 * C, 1 + .015 * C * T
    C7 = C ** 7
    RT = -np.sin(r(60 * np.exp(-((h - 275) / 25) ** 2))) * 2 * np.sqrt(C7 / (C7 + 25.0 ** 7))
    l, c, k = (L2 - L1) / SL, (C2 - C1) / SC, dH / SH
    return np.sqrt(np.maximum(l * l + c * c + k * k + RT * c * k, 0))


# --- files -------------------------------------------------------------------------------------
def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def load_json(path, what):
    def once(pairs):
        d = dict(pairs)
        if len(d) != len(pairs):
            raise Fatal(f"{what}: duplicate key in {path}")
        return d
    try:
        with open(path) as f:
            return json.load(f, object_pairs_hook=once, parse_constant=lambda c: (_ for _ in ()).throw(Fatal(f"{what}: {c} is not a number")))
    except (OSError, ValueError) as e:
        raise Fatal(f"{what} unreadable: {path}: {e}")


def picture(path, what, size=SIZE):
    if not path or not os.path.isfile(path):
        raise Fatal(f"{what} missing: {path}")
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None:
        raise Fatal(f"{what} does not decode: {path}")
    if size and im.shape != (*size, 3):
        raise Fatal(f"{what} is {im.shape[1]}x{im.shape[0]}, expected {size[1]}x{size[0]}: {path}")
    return im


def box_of(b, what):
    """A box as four finite numbers, 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1. Anything else is fatal."""
    if not isinstance(b, (list, tuple)) or len(b) != 4 or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in b):
        raise Fatal(f"{what}: malformed box {b!r}")
    x0, y0, x1, y1 = b
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        raise Fatal(f"{what}: box must be ordered and inside [0, 1]: {b!r}")
    return tuple(map(float, b))


def pixels(b, h=SIZE[0], w=SIZE[1]):
    x0, y0, x1, y1 = b
    return round(x0 * w), round(y0 * h), max(round(x1 * w), round(x0 * w) + 1), max(round(y1 * h), round(y0 * h) + 1)


def cut(im, b):
    x0, y0, x1, y1 = pixels(b, *im.shape[:2])
    return im[y0:y1, x0:x1]


# --- the plan and the pairs --------------------------------------------------------------------
def only(d, need, may, what):
    if not isinstance(d, dict):
        raise Fatal(f"{what}: must be an object")
    miss, odd = [k for k in need if k not in d], [k for k in d if k not in need and k not in may]
    if miss or odd:
        raise Fatal(f"{what}: " + "; ".join([f"missing {miss}"] * bool(miss) + [f"unknown {odd}"] * bool(odd)))


def text(v, what):
    if not isinstance(v, str) or not v.strip():
        raise Fatal(f"{what}: must be a non-empty text")
    return v.strip()


def read_pairs(path):
    d = load_json(path, "pairs")
    ps = d.get("pairs") if isinstance(d, dict) else None
    if not isinstance(ps, list) or not ps:
        raise Fatal("pairs: no pairs")
    out = {}
    for p in ps:
        i = p.get("id") if isinstance(p, dict) else None
        if i in out:
            raise Fatal(f"pairs: {i} appears twice")
        for k in ("gold", "render", "prev"):
            text(p.get(k) if isinstance(p, dict) else None, f"pairs {i}.{k}")
        names = [r.get("name") for r in p.get("regions", [])]
        if not names or len(set(names)) != len(names):
            raise Fatal(f"pairs {i}: regions missing or named twice")
        for r in p["regions"]:
            r["gold"], r["render"] = box_of(r.get("gold"), f"pairs {i}:{r['name']}.gold"), box_of(r.get("render"), f"pairs {i}:{r['name']}.render")
        out[i] = p
    if set(out) != set(SHOTS):
        raise Fatal(f"pairs: shots must be exactly {list(SHOTS)}; missing {sorted(set(SHOTS) - set(out))}, unknown {sorted(map(str, set(out) - set(SHOTS)))}")
    lk = [r for r in out[LOCKED[0]]["regions"] if r["name"] == LOCKED[1]]
    if len(lk) != 1 or lk[0].get("role") != "locked":
        raise Fatal(f"pairs: {':'.join(LOCKED)} must be there once, with role 'locked'")
    return out


def read_plan(path, pairs):
    """The announced scope of every shot, or Fatal. Returns {shot: {scope, boxes, reason}}, the plan and the regions kept out of the Gold comparison."""
    d = load_json(path, "plan")
    if not d:
        raise Fatal("plan: empty")
    only(d, ("schema", "base", "candidate", "shots"), ("tier_c", "base_sha256", "note"), "plan")
    if d["schema"] != "hk-round-plan/1":
        raise Fatal(f"plan: unknown schema {d['schema']!r}")
    text(d["base"], "plan.base"); text(d["candidate"], "plan.candidate")
    if not isinstance(d["shots"], list) or not d["shots"]:
        raise Fatal("plan: empty, no shots")
    out = {}
    for s in d["shots"]:
        only(s, ("id", "scope"), ("regions", "boxes", "reason"), "plan shot")
        i, scope = s["id"], s["scope"]
        if i not in SHOTS:
            raise Fatal(f"plan: unknown shot {i!r}")
        if i in out:
            raise Fatal(f"plan: {i} appears twice")
        if scope not in SCOPES:
            raise Fatal(f"plan {i}: scope must be one of {SCOPES}, not {scope!r}")
        regs, boxes = s.get("regions", []), s.get("boxes", [])
        if not isinstance(regs, list) or not isinstance(boxes, list):
            raise Fatal(f"plan {i}: regions and boxes must be lists")
        if scope != "regions" and (regs or boxes):
            raise Fatal(f"plan {i}: only scope 'regions' takes regions or boxes")
        if scope == "regions" and not (regs or boxes):
            raise Fatal(f"plan {i}: scope 'regions' names none")
        if scope == "global":
            text(s.get("reason"), f"plan {i}: a global change needs a reason")
        elif "reason" in s:
            text(s["reason"], f"plan {i}.reason")
        known = {r["name"]: r["render"] for r in pairs[i]["regions"]}
        odd = [r for r in regs if not isinstance(r, str) or r not in known]
        if odd or len(set(map(str, regs))) != len(regs):
            raise Fatal(f"plan {i}: unknown or repeated region {odd or regs}")
        if (i, LOCKED[1]) == LOCKED and LOCKED[1] in regs:
            raise Fatal(f"plan {i}: {LOCKED[1]} is locked and cannot be announced as changing")
        b = [known[r] for r in regs] + [box_of(q, f"plan {i}") for q in boxes]
        if len(tiles(b)) > .9 * GRID ** 2:
            raise Fatal(f"plan {i}: the regions cover the whole frame; say 'global' and give the reason")
        out[i] = dict(scope=scope, boxes=b, reason=s.get("reason"))
    miss = [i for i in SHOTS if i not in out]
    if miss:
        raise Fatal(f"plan: shots left out: {miss}")
    if d["base"] == d["candidate"] and any(q["scope"] != "unchanged" for q in out.values()):
        raise Fatal("plan: a round compared with itself can only be 'unchanged'")
    away = set()
    if not isinstance(d.get("tier_c", []), list):
        raise Fatal("plan.tier_c: must be a list")
    for q in d.get("tier_c", []):
        only(q, ("shot", "region", "reason"), (), "plan.tier_c")
        text(q["reason"], "plan.tier_c.reason")
        if q["shot"] not in SHOTS or q["region"] not in {r["name"] for r in pairs[q["shot"]]["regions"]} or (q["shot"], q["region"]) == LOCKED:
            raise Fatal(f"plan.tier_c: unknown or locked region {q['shot']}:{q['region']}")
        away.add((q["shot"], q["region"]))
    dig = d.get("base_sha256", {})
    if not isinstance(dig, dict) or set(dig) - set(SHOTS):
        raise Fatal("plan.base_sha256: must map shots to digests")
    return out, d, away


def tiles(boxes, n=GRID):
    """Tiles of the grid any of the boxes touches."""
    out = set()
    for x0, y0, x1, y1 in boxes:
        out |= {(r, c) for r in range(int(y0 * n), min(n, math.ceil(y1 * n))) for c in range(int(x0 * n), min(n, math.ceil(x1 * n)))}
    return out


# --- measurements ------------------------------------------------------------------------------
def tile_means(bgr8, cols, rows):
    """Mean linear RGB of each cell, row by row: what the sealed reference of a crop keeps."""
    x, (h, w) = linear(bgr8), bgr8.shape[:2]
    return [[[round(float(v), 6) for v in x[r * h // rows:(r + 1) * h // rows, c * w // cols:(c + 1) * w // cols].reshape(-1, 3).mean(0)] for c in range(cols)] for r in range(rows)]


def compare(a, b, cols, rows):
    """Per-cell mean dE00 and median dEV between two pictures of one size."""
    de = de2000(lab(a), lab(b))
    return *cells(de, ev(linear(b)) - ev(linear(a)), cols, rows), de


def cells(de, dv, cols, rows):
    (h, w) = de.shape
    D, E = np.empty((rows, cols)), np.empty((rows, cols))
    for r in range(rows):
        for c in range(cols):
            q = np.s_[r * h // rows:(r + 1) * h // rows, c * w // cols:(c + 1) * w // cols]
            D[r, c], E[r, c] = de[q].mean(), np.median(dv[q])
    if not (np.isfinite(D).all() and np.isfinite(E).all()):
        raise Fatal("a measurement is not finite")
    return D, E


def aligned(a, b):
    """Shift between two stills in pixels, on record only: nothing is ever moved to fit."""
    g = [cv2.cvtColor(i, cv2.COLOR_BGR2GRAY).astype(np.float32) for i in (a, b)]
    (x, y), resp = cv2.phaseCorrelate(*g, cv2.createHanningWindow(g[0].shape[::-1], cv2.CV_32F))
    if not all(map(math.isfinite, (x, y, resp))):
        raise Fatal("registration failed")
    return dict(dx_px=round(x, 3), dy_px=round(y, 3), response=round(resp, 4))


def region(gold, im, r):
    """Distance of one region from Gold: dE00 between the mean colours, and |EV| between the median lights."""
    g, o = linear(cut(gold, r["gold"])), linear(cut(im, r["render"]))
    return float(de2000(lab_of(g.reshape(-1, 3).mean(0)), lab_of(o.reshape(-1, 3).mean(0)))), abs(float(np.median(ev(o)) - np.median(ev(g))))


def coarse(bgr8, k=LOCK_PX):
    """Linear light averaged over squares of k native pixels."""
    h, w = bgr8.shape[0] // k, bgr8.shape[1] // k
    return linear(bgr8[:h * k, :w * k]).reshape(h, k, w, k, 3).mean((1, 3))


def locked_crop(base, cand, box, ref):
    """Crop #8 on its own pixels: candidate against base, and against the sealed tile means, so that small steps cannot add up over rounds."""
    a, b = cut(base, box), cut(cand, box)
    p, q = coarse(a), coarse(b)
    D, E = cells(de2000(lab_of(p), lab_of(q)), ev(q) - ev(p), *LOCK_GRID)
    out = dict(crop_px=pixels(box), identical=bool((a == b).all()), base_max_dE00=round(float(D.max()), 3), base_max_dEV=round(float(np.abs(E).max()), 4))
    bad = [f"against the base still: dE00 {D.max():.2f}, dEV {np.abs(E).max():.3f}"] if D.max() > LOCK_DE_MAX or np.abs(E).max() > LOCK_EV_MAX else []
    if ref is not None:
        s = sealed_crop(b, ref)
        out.update(s)
        if s["sealed_max_dE00"] > LOCK_DE_MAX or s["sealed_max_dEV"] > LOCK_EV_MAX:
            bad.append(f"against the sealed reference: dE00 {s['sealed_max_dE00']:.2f}, dEV {s['sealed_max_dEV']:.3f}")
    return out, bad


def sealed_crop(crop, ref):
    """Distance of a crop from the tile means pinned in lock_pins.json."""
    want = np.array(ref["tile_means_linear_rgb"], np.float64)
    if want.shape != (LOCK_GRID[1], LOCK_GRID[0], 3) or not np.isfinite(want).all():
        raise Fatal("lock_pins: the sealed crop reference is malformed")
    got = np.array(tile_means(crop, *LOCK_GRID))
    return dict(sealed_max_dE00=round(float(de2000(lab_of(want), lab_of(got)).max()), 3), sealed_max_dEV=round(float(np.abs(ev(got) - ev(want)).max()), 4))


def sealed_reference(path):
    """The pinned box and tile means of crop #8 from fidelity/lock_pins.json."""
    d = load_json(path, "lock_pins")
    try:
        ref = d["locks"]["crop8_kitchen_benchtop"]["crop_reference"]
        ref["box"], ref["tile_means_linear_rgb"]
    except (KeyError, TypeError):
        raise Fatal(f"lock_pins: no crop_reference for lock #2 in {path}")
    return ref


# --- one comparison ----------------------------------------------------------------------------
def run(plan_path, pairs_path, out_dir, pins_path, root=REPO, swap=None):
    """Compares the ten shots. `swap` replaces paths per shot (self-test only). Returns the report; raises Fatal when evidence is missing."""
    pairs = read_pairs(pairs_path)
    plan, raw, away = read_plan(plan_path, pairs)
    ref = sealed_reference(pins_path)
    lk = next(r for r in pairs[LOCKED[0]]["regions"] if r["name"] == LOCKED[1])
    if not np.allclose(lk["render"], ref["box"], atol=1e-9):
        raise Fatal(f"the locked crop was moved: {lk['render']} instead of {ref['box']}")
    at = lambda p: p if os.path.isabs(p) else os.path.join(root, p)
    rows = []
    for i in SHOTS:
        p = dict(pairs[i], **(swap or {}).get(i, {}))
        for k, want in (("prev", raw["base"]), ("render", raw["candidate"])):
            got = os.path.basename(os.path.dirname(p[k]))
            if got != want:
                raise Fatal(f"{i}: {k} comes from round {got!r}, the plan says {want!r}")
        A, B, G = picture(at(p["prev"]), f"{i} base still"), picture(at(p["render"]), f"{i} candidate still"), picture(at(p["gold"]), f"{i} Gold", None)
        dig = dict(base=sha(at(p["prev"])), candidate=sha(at(p["render"])), gold=sha(at(p["gold"])))
        want = raw.get("base_sha256", {}).get(i)
        if want is not None and want != dig["base"]:
            raise Fatal(f"{i}: the base still is not the one the plan was written for")
        D, E, de = compare(A, B, GRID, GRID)
        hot = [(r, c) for r in range(GRID) for c in range(GRID) if D[r, c] > DE_MAX or abs(E[r, c]) > EV_MAX]
        said = set(np.ndindex(GRID, GRID)) if plan[i]["scope"] == "global" else tiles(plan[i]["boxes"])
        rogue = [t for t in hot if t not in said]
        regs, worse = [], []
        for r in p["regions"]:
            (d0, e0), (d1, e1) = region(G, A, r), region(G, B, r)
            q = dict(region=r["name"], base_dE00=round(d0, 2), dE00=round(d1, 2), base_abs_EV=round(e0, 3), abs_EV=round(e1, 3))
            if (i, r["name"]) in away:
                q["tier_c"] = True
            elif d1 - d0 > DE_MAX or e1 - e0 > EV_MAX:
                q["regressed"] = True; worse.append(r["name"])
            regs.append(q)
        bad = []
        if rogue:
            bad.append(f"{len(rogue)} undeclared tiles changed")
        if worse:
            bad.append("further from Gold: " + ", ".join(worse))
        row = dict(id=i, scope=plan[i]["scope"], reason=plan[i]["reason"], declared_tiles=len(said), changed_tiles=len(hot), undeclared=[dict(tile=t, dE00=round(float(D[t]), 2), dEV=round(float(E[t]), 3)) for t in rogue],
                   max_tile_dE00=round(float(D.max()), 3), max_tile_dEV=round(float(np.abs(E).max()), 4), tile_dE00=D.round(2).tolist(), tile_dEV=E.round(3).tolist(), alignment=aligned(A, B), regions=regs, sha256=dig)
        if i == LOCKED[0]:
            row["locked_crop"], odd = locked_crop(A, B, lk["render"], ref)
            bad += [f"locked {LOCKED[1]} changed {q}" for q in odd]
        row["failures"], row["pass"] = bad, not bad
        rows.append(row)
        if out_dir:
            heat = cv2.applyColorMap(np.clip(cv2.resize(de.astype(np.float32), (960, 540), interpolation=cv2.INTER_AREA) / 12 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
            for r, c in rogue:
                cv2.rectangle(heat, (c * 80 + 1, r * 45 + 1), (c * 80 + 78, r * 45 + 43), (0, 0, 255), 2)
            cv2.imwrite(f"{out_dir}/blast_{i}.jpg", heat, [cv2.IMWRITE_JPEG_QUALITY, 88])
    if [r["id"] for r in rows] != list(SHOTS):
        raise Fatal("not every shot was compared")
    return dict(schema="hk-round-comparison/1", verdict="PASS" if all(r["pass"] for r in rows) else "FAIL", base=raw["base"], candidate=raw["candidate"], shots=rows,
                thresholds=dict(grid=GRID, tile_dE00=DE_MAX, tile_dEV=EV_MAX, locked_dE00=LOCK_DE_MAX, locked_dEV=LOCK_EV_MAX),
                inputs=dict(plan=sha(plan_path), pairs=sha(pairs_path), pins=sha(pins_path), comparator=sha(os.path.abspath(__file__))))


def write(out_dir, report):
    tmp = f"{out_dir}/.compare_local.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        json.dump(report, f, indent=1, allow_nan=False)
    os.replace(tmp, f"{out_dir}/compare_local.json")


def judged(plan, pairs, out, pins, **k):
    """run() with its verdict on disk and an exit code: 0 clean, 1 findings, 2 no verdict possible."""
    try:
        os.makedirs(out, exist_ok=True)
        if os.path.exists(f"{out}/compare_local.json"):
            os.remove(f"{out}/compare_local.json")            # an old verdict never stands in for a new one
        rep = run(plan, pairs, out, pins, **k)
    except Exception as e:
        rep = dict(schema="hk-round-comparison/1", verdict="ERROR", error=f"{type(e).__name__}: {e}", shots=[])
    try:
        write(out, rep)
    except (OSError, ValueError) as e:
        rep = dict(rep, verdict="ERROR", error=f"report not written: {e}")
    return dict(PASS=0, FAIL=1).get(rep["verdict"], 2), rep


# --- self-test ---------------------------------------------------------------------------------
def self_test(pairs_path, pins_path):
    """The sealed round against itself must pass; every damaged copy must fail, for the reason it was damaged."""
    ref = sealed_reference(pins_path)
    P = load_json(pairs_path, "pairs")
    sealed = os.path.basename(os.path.dirname(ref["still"]))
    td = tempfile.mkdtemp(prefix="hk_compare_")
    rows = []
    try:
        for p in P["pairs"]:                                  # the sealed round on both sides, whatever round pairs.json stands at today
            p["prev"] = p["render"] = os.path.join(REPO, os.path.dirname(ref["still"]), os.path.basename(p["render"]))
            p["gold"] = os.path.join(REPO, p["gold"])
        plan0 = dict(schema="hk-round-plan/1", base=sealed, candidate=sealed, shots=[dict(id=i, scope="unchanged") for i in SHOTS])
        by = {p["id"]: p for p in P["pairs"]}
        os.makedirs(f"{td}/cand")

        def still(i, fn):                                     # a damaged copy of one candidate still, lossless
            im = cv2.imread(by[i]["render"]); fn(im); q = f"{td}/cand/{i}.png"; cv2.imwrite(q, im); return {i: dict(render=q)}

        def case(name, code, word, plan=None, pairs=None, swap=None, pins=None):
            n = len(rows)
            pl, pr = f"{td}/plan{n}.json", f"{td}/pairs{n}.json"
            with open(pl, "w") as f:
                f.write(plan if isinstance(plan, str) else json.dumps(plan or plan0))
            with open(pr, "w") as f:
                json.dump(pairs or P, f)
            got, rep = judged(pl, pr, f"{td}/out{n}", pins or pins_path, swap=swap)
            said = rep.get("error") or "; ".join(f"{s['id']}: {q}" for s in rep["shots"] for q in s["failures"])
            ok = got == code and word in said and (code == 0) == (not said) and os.path.isfile(f"{td}/out{n}/compare_local.json")
            rows.append(ok)
            print(f"{'ok  ' if ok else 'BAD '} exit {got} (want {code})  {name}" + (f"  [{said[:150]}]" if said else ""), flush=True)

        def edit(fn, base=plan0):
            d = copy.deepcopy(base); fn(d); return d
        cand = edit(lambda d: d.update(candidate="cand"))
        rest = lambda sw: {i: sw.get(i) or still(i, lambda im: None) for i in SHOTS}      # the other nine as untouched copies
        copies = {}
        for i in SHOTS:
            copies.update(still(i, lambda im: None))

        def tile(im, r=2, c=9, k=1.35):
            q = im[r * 90:(r + 1) * 90, c * 160:(c + 1) * 160]; q[:] = np.clip(q * k + 6, 0, 255)

        def benchtop(im, k=1.12):
            x0, y0, x1, y1 = pixels(ref["box"]); q = im[y0 + 60:y0 + 160, x0 + 60:x0 + 220]; q[:] = np.clip(q * k + 3, 0, 255)

        case(f"{sealed} against itself", 0, "")
        case("lossless copies of all ten stills", 0, "", cand, swap=copies)
        shot = dict(copies, **still("shot01", tile))
        case("one tile shifted, not announced", 1, "shot01: 1 undeclared", cand, swap=shot)
        case("the same tile, announced", 0, "", edit(lambda d: d["shots"][0].update(scope="regions", boxes=[[.76, .17, .82, .24]]), cand), swap=shot)
        case("the same tile, another place announced", 1, "shot01: 1 undeclared", edit(lambda d: d["shots"][0].update(scope="regions", boxes=[[.01, .8, .05, .9]]), cand), swap=shot)
        copies.update(still("shot01", lambda im: None))
        crop = dict(copies, **still("i02", benchtop))
        case("crop #8 touched under a global scope", 1, "i02: locked", edit(lambda d: d["shots"][7].update(scope="global", reason="test"), cand), swap=crop)
        copies.update(still("i02", lambda im: None))
        roll = dict(copies, **still("shot04", lambda im: im.__setitem__(slice(None), np.roll(im, 12, 1))))
        case("a still shifted sideways by 12 px (never registered away)", 1, "shot04", cand, swap=roll)
        copies.update(still("shot04", lambda im: None))
        dull = dict(copies, **still("shot05", lambda im: im.__setitem__(slice(None), (im * .45).astype(np.uint8))))
        case("announced globally, but away from Gold", 1, "further from Gold", edit(lambda d: d["shots"][4].update(scope="global", reason="test"), cand), swap=dull)
        copies.update(still("shot05", lambda im: None))
        case("a shot left out of the plan", 2, "left out", edit(lambda d: d["shots"].pop()))
        case("a shot named twice", 2, "twice", edit(lambda d: d["shots"].__setitem__(9, dict(id="shot01", scope="unchanged"))))
        case("empty plan", 2, "empty", "{}")
        case("no shots in the plan", 2, "empty", edit(lambda d: d.update(shots=[])))
        case("not JSON", 2, "unreadable", "{")
        for b in ([.5, .1, .4, .2], [.1, .1, 1.2, .2], [.1, .1, .2], [.1, .1, "x", .2], [True, 0, 1, 1], [.1, .2, .3, .2]):
            case(f"malformed box {b}", 2, "box", edit(lambda d: d["shots"][0].update(scope="regions", boxes=[b]), cand))
        case("box with NaN", 2, "not a number", json.dumps(edit(lambda d: d["shots"][0].update(scope="regions", boxes=[[0, 0, float("nan"), 1]]), cand)))
        case("global without a reason", 2, "reason", edit(lambda d: d["shots"][0].update(scope="global", reason=" "), cand))
        case("whole frame passed off as a region", 2, "whole frame", edit(lambda d: d["shots"][0].update(scope="regions", boxes=[[0, 0, 1, 1]]), cand))
        case("unknown region", 2, "region", edit(lambda d: d["shots"][0].update(scope="regions", regions=["nowhere"]), cand))
        case("locked crop announced as changing", 2, "locked", edit(lambda d: d["shots"][7].update(scope="regions", regions=[LOCKED[1]]), cand))
        case("unknown scope", 2, "scope", edit(lambda d: d["shots"][0].update(scope="some")))
        case("base still missing", 2, "base still missing", swap=dict(shot02=dict(prev=f"{td}/{sealed}/none.jpg")))
        case("candidate from another round", 2, "comes from round", swap=copies)
        case("base digest of another still", 2, "not the one", edit(lambda d: d.update(base_sha256=dict(shot01="0" * 64))))
        case("a shot missing from pairs.json", 2, "missing ['i04']", pairs=edit(lambda d: d["pairs"].pop(), P))
        case("locked crop moved in pairs.json", 2, "moved", pairs=edit(lambda d: next(r for p in d["pairs"] for r in p["regions"] if r["name"] == LOCKED[1]).update(render=[.1, .1, .2, .2]), P))
        with open(f"{td}/half.png", "wb") as f:
            f.write(open(copies["i03"]["render"], "rb").read()[:2000])
        os.replace(f"{td}/half.png", copies["i03"]["render"])
        case("truncated candidate still", 2, "i03", cand, swap=copies)
        case("no sealed reference", 2, "lock_pins", pins=f"{td}/none.json")
    finally:
        shutil.rmtree(td, ignore_errors=True)
    print(f"[compare_local] self-test {'PASSED' if all(rows) else 'FAILED'}: {sum(rows)}/{len(rows)}")
    return 0 if rows and all(rows) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--plan"); ap.add_argument("--out"); ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--pairs", default=f"{REPO}/fidelity/pairs.json"); ap.add_argument("--pins", default=f"{REPO}/fidelity/lock_pins.json")
    o = ap.parse_args()
    if o.self_test:
        sys.exit(self_test(o.pairs, o.pins))
    if not o.plan or not o.out:
        ap.error("--plan and --out are required")              # exits 2
    code, rep = judged(o.plan, o.pairs, o.out, o.pins)
    for s in rep["shots"]:
        print(f"{'PASS' if s['pass'] else 'FAIL'} {s['id']:7s} {s['scope']:9s} changed {s['changed_tiles']:3d}/144, undeclared {len(s['undeclared']):3d}" + ("  " + "; ".join(s["failures"]) if s["failures"] else ""))
    print(f"[compare_local] {rep['verdict']}" + (f": {rep['error']}" if "error" in rep else "") + f"  ({o.out}/compare_local.json)")
    sys.exit(code)
