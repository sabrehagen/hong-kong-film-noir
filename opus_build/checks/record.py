"""Record a round in the manifest: hashes of stills, clips and proof JSON, the EXR stamps
they came from and the grade code that made them.

  python3 checks/record.py stills/r4            before the audit
  python3 checks/record.py stills/r4 --audit    after it: seals metrics.json as well
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import manifest

d = os.path.abspath(sys.argv[1])
key = "stills/" + os.path.basename(d)
if "--audit" in sys.argv:
    e = manifest.load()[key]
    e["proofs"]["metrics.json"] = manifest.sha(f"{d}/metrics.json")
    manifest.update(key, e)
    print("[record] metrics.json sealed")
    sys.exit()
out = sorted(f for f in os.listdir(d) if f.endswith((".jpg", ".png", ".mp4")))
proof = sorted(f for f in os.listdir(d) if f.endswith(".json") and f != "metrics.json")
ex = sorted(f for f in os.listdir(d + "/exr") if f.endswith(".exr") and not f.startswith("."))
manifest.update(key, dict(files={f: manifest.sha(f"{d}/{f}") for f in out}, proofs={f: manifest.sha(f"{d}/{f}") for f in proof}, exr={f: manifest.frame_stamp(f"{d}/exr/{f}") for f in ex},
                          grade=manifest.code(manifest.GRADE_CODE), render=manifest.code(manifest.RENDER_CODE)))
print("[record]", len(out), "outputs,", len(proof), "proofs,", len(ex), "EXR stamps")
