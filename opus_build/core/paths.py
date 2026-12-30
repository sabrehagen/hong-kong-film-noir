"""Filesystem locations. Everything the build writes stays inside opus_build/."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
_LEGACY = "/home/erika/.t3/projects/x-demo-recreation"
SHARED = os.environ.get("HK_SHARED_ROOT") or (
    REPO if os.path.isdir(REPO + "/assets/ph") else (_LEGACY if os.path.isdir(_LEGACY + "/assets/ph") else REPO)
)
PH = SHARED + "/assets/ph"
CC0_PH = SHARED + "/assets/cc0_polyhaven"
CC0_AC = SHARED + "/assets/cc0_ambientcg"
GRIME = SHARED + "/assets/cc0_grime_v2"
HDRI = SHARED + "/assets/hdri/shanghai_bund_4k.exr"
GOLD = REPO + "/docs/references/hk_v2" if os.path.isdir(REPO + "/docs/references/hk_v2") else SHARED + "/references/hk_v2"
FONTS = ROOT + "/assets/fonts"
TEX = ROOT + "/assets/tex"
CANONICAL_PUBLISH = ROOT + "/publish"                         # the one the owner's .gpu_hold and the leftover scan are about, whichever generation is being worked on
PUBLISH = os.path.abspath(os.environ.get("HK_PUBLISH_DIR") or CANONICAL_PUBLISH)      # a run may build in a generation of its own beside it (render/final.sh HK_STAGE=1)
STILLS = ROOT + "/stills"
