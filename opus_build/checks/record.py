"""Record a round in the manifest: hashes of stills, clips and proof JSON, the EXR stamps
they came from and the grade code that made them.

  python3 checks/record.py stills/r4            before the audit
  python3 checks/record.py stills/r4 --audit    after it: seals metrics.json (and the report on the owner locks) as well

Every kind of evidence has a key of its own (KINDS), a sha256 over the names and hashes of its own files and nothing else: a new optics comparison does not touch
the key of the stills, and a key that is still the same means that proof is still the same. The manifest is only ever replaced whole (core/manifest.py dump: a
temporary file, fsync, os.replace, under its lock), and nothing is sealed any more once a file no longer is what was recorded.
"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import manifest

KINDS = {"optics": ("ab_optics.json", "ab_optics_glare_grain.jpg", ".ab_sheet.png"), "timeline": ("camera_timeline.json",), "photometrics": ("photometrics.json", "presharp_micro.json", ".road.npy"), "motion": ("motion.json", ".mp4"),
         "stills": (".jpg", ".png")}                          # by name or by ending; a file belongs to the first kind that claims it
LATE = ("metrics.json", "lock_report.json")                  # verdicts on all that, written after it was recorded


def proof_keys(files, stamps):
    """{kind: {"sha256": its key, "files": {name: what is known of it}}} from {name: sha256} and {EXR name: sidecar}. Kinds without a file are left out."""
    got = {}
    for n, h in sorted(files.items()):
        k = next((k for k, w in KINDS.items() if n.endswith(w)), None)
        if k:
            got.setdefault(k, {})[n] = h
    if stamps:                                                # the frame key says what was asked for, the hash what came of it; frames from before there were keys have None
        got["exr"] = {n: dict(sha256=s.get("sha256"), frame_key_sha256=s.get("frame_key_sha256")) for n, s in sorted(stamps.items())}
    return {k: dict(sha256=hashlib.sha256(json.dumps(v, sort_keys=True, separators=(",", ":")).encode()).hexdigest(), files=v) for k, v in sorted(got.items())}


def evidence(d):
    """(pictures and clips, proof JSON, road masks, EXR stamps) of a round as they are on disk now."""
    names = sorted(os.listdir(d))
    out = {f: manifest.sha(f"{d}/{f}") for f in names if f.endswith((".jpg", ".png", ".mp4"))}
    proof = {f: manifest.sha(f"{d}/{f}") for f in names if f.endswith(".json") and f not in LATE}
    masks = {f: manifest.sha(f"{d}/{f}") for f in names if f.endswith(".road.npy")}      # what the road gates looked through
    ex = {f: manifest.frame_stamp(f"{d}/exr/{f}") for f in sorted(os.listdir(d + "/exr")) if f.endswith(".exr") and not f.startswith(".")}
    odd = [f for f, s in ex.items() if s.get("sha256") != manifest.sha(f"{d}/exr/{f}")]
    if odd:
        raise ValueError(f"not the pictures their stamps speak of: {odd}")
    return out, proof, masks, ex


def main(d, seal):
    key = "stills/" + os.path.basename(d)
    out, proof, masks, ex = evidence(d)
    keys = proof_keys({**out, **proof, **masks}, ex)
    if not seal:
        manifest.update(key, dict(files=out, proofs=proof, exr=ex, keys=keys, grade=manifest.code(manifest.GRADE_CODE), render=manifest.code(manifest.RENDER_CODE)))
        print("[record]", len(out), "outputs,", len(proof), "proofs,", len(ex), "EXR stamps;", ", ".join(f"{k} {v['sha256'][:12]}" for k, v in keys.items()))
        return
    with manifest.lock("manifest"):
        m = manifest.load()
        old = m[key].get("keys", {})
        moved = [k for k in sorted({*old, *keys}) if old.get(k) != keys.get(k)] if old else []      # rounds up to R21 were recorded without keys
        if moved:
            raise SystemExit(f"[record] changed since it was recorded, nothing sealed: {', '.join(moved)}")
        late = [n for n in LATE if n == LATE[0] or os.path.exists(f"{d}/{n}")]
        m[key]["proofs"].update({n: manifest.sha(f"{d}/{n}") for n in late})
        manifest.dump(manifest.PATH, m)
    print("[record]", ", ".join(late), "sealed")


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]), "--audit" in sys.argv)
