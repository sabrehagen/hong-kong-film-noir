"""Record a round's graded stills in the manifest: file hashes, the EXR stamps
they came from and the grade code that made them.   python3 checks/record.py stills/r2"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import manifest

d = os.path.abspath(sys.argv[1])
jpg = sorted(f for f in os.listdir(d) if f.endswith((".jpg", ".mp4")))
ex = sorted(f for f in os.listdir(d + "/exr") if f.endswith(".exr") and not f.startswith("."))
manifest.update("stills/" + os.path.basename(d), dict(files={f: manifest.sha(f"{d}/{f}") for f in jpg}, exr={f: manifest.frame_stamp(f"{d}/exr/{f}") for f in ex},
                                                     grade=manifest.code(manifest.GRADE_CODE), render=manifest.code(manifest.RENDER_CODE)))
print("[record]", len(jpg), "outputs,", len(ex), "EXR stamps")
