"""Filesystem locations. Everything the build writes stays inside opus_build/."""
import os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
_LEGACY = "/home/erika/.t3/projects/x-demo-recreation"
SHARED = os.environ.get("HK_SHARED_ROOT") or (
    REPO if os.path.isdir(REPO + "/assets/ph") else (_LEGACY if os.path.isdir(_LEGACY + "/assets/ph") else REPO)
)
BLENDER = os.environ.get("BLENDER_BIN") or next(
    (p for p in (REPO + "/tools/blender/blender", SHARED + "/tools/blender/blender", _LEGACY + "/tools/blender/blender", shutil.which("blender")) if p and os.path.isfile(p)),
    "blender",
)
PH = SHARED + "/assets/ph"
CC0_PH = SHARED + "/assets/cc0_polyhaven"
CC0_AC = SHARED + "/assets/cc0_ambientcg"
GRIME = SHARED + "/assets/cc0_grime_v2"
HDRI = SHARED + "/assets/hdri/shanghai_bund_4k.exr"
GOLD = REPO + "/docs/references/hk_v2" if os.path.isdir(REPO + "/docs/references/hk_v2") else SHARED + "/references/hk_v2"
FONTS = ROOT + "/assets/fonts"
TEX = ROOT + "/assets/tex"
PUBLISH = ROOT + "/publish"
STILLS = ROOT + "/stills"
