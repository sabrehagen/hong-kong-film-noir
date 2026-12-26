"""Filesystem locations. Everything the build writes stays inside opus_build/."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARED = "/home/erika/.t3/projects/x-demo-recreation"          # read-only inputs
BLENDER = SHARED + "/tools/blender/blender"
PH = SHARED + "/assets/ph"
CC0_PH = SHARED + "/assets/cc0_polyhaven"
CC0_AC = SHARED + "/assets/cc0_ambientcg"
GRIME = SHARED + "/assets/cc0_grime_v2"
VDB = SHARED + "/assets/vdb_steam"
HDRI = SHARED + "/assets/hdri/shanghai_bund_4k.exr"
GOLD = SHARED + "/references/hk_v2"
FONTS = ROOT + "/assets/fonts"
TEX = ROOT + "/assets/tex"
PUBLISH = ROOT + "/publish"
STILLS = ROOT + "/stills"
