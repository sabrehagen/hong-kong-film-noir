#!/usr/bin/env python3
"""Automated tests for the optional 35mm film camera snapshot overlay (`extras/camera_snapshot`).

Run with:
    python3 -m unittest -v extras/camera_snapshot/test_snapshot.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from extras.camera_snapshot import (  # noqa: E402
    BASE_FILM_FRAMES,
    DISSOLVE_FRAMES,
    FLASH_FRAMES,
    HOLD_FRAMES,
    INSERTED_FRAMES,
    SNAP_FRAME,
    TOTAL_FREEZE_FRAMES,
)
from extras.camera_snapshot import audio as snap_audio  # noqa: E402


class TestTimelineFreezeShift(unittest.TestCase):
    def setUp(self):
        tl_path = REPO / "docs" / "rounds" / "opus-r27" / "camera_timeline.json"
        self.assertTrue(tl_path.is_file(), f"Missing reference timeline: {tl_path}")
        self.tl = json.loads(tl_path.read_text())

    def test_constants_and_net_extension(self):
        self.assertEqual(SNAP_FRAME, 906)
        self.assertEqual(FLASH_FRAMES, 3)
        self.assertEqual(HOLD_FRAMES, 20)
        self.assertEqual(DISSOLVE_FRAMES, 22)
        self.assertEqual(INSERTED_FRAMES, 22)
        self.assertEqual(TOTAL_FREEZE_FRAMES, BASE_FILM_FRAMES + INSERTED_FRAMES)
        self.assertEqual(TOTAL_FREEZE_FRAMES, 1822)

    def test_shift_timeline_preserves_pre_snap_and_shifts_post_snap(self):
        shifted = snap_audio.shift_timeline_for_freeze(self.tl, snap_frame=SNAP_FRAME, inserted_frames=INSERTED_FRAMES)

        # Original timeline is never mutated
        self.assertEqual(self.tl["frames"], 1800)
        self.assertEqual(shifted["frames"], 1822)
        self.assertAlmostEqual(shifted["duration_s"], 1822 / 30.0, places=6)

        # Pre-snap beats untouched
        self.assertEqual(shifted["door"]["open_start_frame"], self.tl["door"]["open_start_frame"])
        self.assertEqual(shifted["lookdown"]["release_frame"], self.tl["lookdown"]["release_frame"])
        self.assertEqual(shifted["hero_frames"]["exterior_01"], self.tl["hero_frames"]["exterior_01"])
        self.assertEqual(shifted["hero_frames"]["exterior_02"], self.tl["hero_frames"]["exterior_02"])

        # VO Line 2 anchor (exterior_03) shifts to resume frame (906 + 22 = 928)
        self.assertEqual(shifted["hero_frames"]["exterior_03"], SNAP_FRAME + INSERTED_FRAMES)

        # Post-snap beats shifted by exactly +22
        self.assertEqual(shifted["hero_frames"]["exterior_04"], self.tl["hero_frames"]["exterior_04"] + INSERTED_FRAMES)
        self.assertEqual(shifted["hero_frames"]["exterior_05"], self.tl["hero_frames"]["exterior_05"] + INSERTED_FRAMES)
        self.assertEqual(shifted["hero_frames"]["exterior_06"], self.tl["hero_frames"]["exterior_06"] + INSERTED_FRAMES)
        self.assertEqual(shifted["door"]["close_end_frame"], self.tl["door"]["close_end_frame"] + INSERTED_FRAMES)

        # Every footstep accounted for with exact piecewise shift
        self.assertEqual(len(shifted["footsteps"]), len(self.tl["footsteps"]))
        for orig, post in zip(self.tl["footsteps"], shifted["footsteps"]):
            expected = orig["frame"] + INSERTED_FRAMES if orig["frame"] > SNAP_FRAME else orig["frame"]
            self.assertEqual(post["frame"], expected)

        # Vehicle pass-bys and seated cues shifted cleanly
        for orig, post in zip(self.tl["vehicle_passbys"], shifted["vehicle_passbys"]):
            for k in ("enter_frame", "peak_frame", "exit_frame", "splash_frame"):
                if k in orig:
                    exp = None if orig[k] is None else (orig[k] + INSERTED_FRAMES if orig[k] > SNAP_FRAME else orig[k])
                    self.assertEqual(post[k], exp)


class TestSfxManifest(unittest.TestCase):
    def test_manifest_entries_have_https_and_sha256_locks(self):
        manifest = snap_audio.load_sfx_manifest()
        files = {e["file"] for e in manifest}
        self.assertEqual(
            files,
            {
                "old_cam6_shutter_192k.wav",
                "nikon_d5500_shutter.wav",
                "canon_eos_3000n_flash_charge.wav",
            },
        )
        for entry in manifest:
            self.assertTrue(entry["url"].startswith("https://"))
            self.assertEqual(len(entry["remote_sha256"]), 64)
            self.assertEqual(len(entry["pcm48k_sha256"]), 64)
            self.assertGreater(entry["remote_bytes"], 0)
            self.assertGreater(entry["pcm48k_bytes"], 0)
            self.assertEqual(entry["sample_rate_hz"], 48000)
            self.assertEqual(entry["channels"], 1)


class TestZeroLossFrameMapping(unittest.TestCase):
    def test_visual_spec_via_blender_python(self):
        """Verify FreezeTriX1600Spec maps every source frame 1..1800 with zero drops and exact +22 freeze."""
        sys.path.insert(0, str(REPO / "opus_build"))
        from core import vendor

        bpy = vendor.python(vendor.blender())
        probe = (
            "import json, sys; sys.path.insert(0, sys.argv[1]); "
            "from extras.camera_snapshot.visual import FreezeTriX1600Spec; "
            "sp = FreezeTriX1600Spec(); "
            "rows = [sp.map_output_frame(f) for f in range(1, 1800 + sp.inserted_frames + 1)]; "
            "print(json.dumps({'ins': sp.inserted_frames, 'n': len(rows), "
            "'pre': sum(p=='live_pre' for p,_,_ in rows), "
            "'flash': sum(p=='flash' for p,_,_ in rows), "
            "'hold': sum(p=='hold' for p,_,_ in rows), "
            "'dissolve': sum(p=='dissolve' for p,_,_ in rows), "
            "'post': sum(p=='live_post' for p,_,_ in rows), "
            "'unique_src': len({s for _,s,_ in rows}), "
            "'min_src': min(s for _,s,_ in rows), "
            "'max_src': max(s for _,s,_ in rows), "
            "'f905': rows[904], 'f906': rows[905], 'f909': rows[908], "
            "'f928': rows[927], 'f929': rows[928], 'f950': rows[949], 'f951': rows[950], 'f1822': rows[1821]}))"
        )
        res = subprocess.run([bpy, "-c", probe, str(REPO)], capture_output=True, text=True, check=True)
        d = json.loads(res.stdout)
        self.assertEqual(d["ins"], 22)
        self.assertEqual(d["n"], 1822)
        self.assertEqual(d["pre"], 905)
        self.assertEqual(d["flash"], 3)
        self.assertEqual(d["hold"], 20)
        self.assertEqual(d["dissolve"], 22)
        self.assertEqual(d["post"], 872)
        # Every single source frame 1..1800 appears at least once (zero lost frames!)
        self.assertEqual(d["unique_src"], 1800)
        self.assertEqual(d["min_src"], 1)
        self.assertEqual(d["max_src"], 1800)
        self.assertEqual(d["f905"], ["live_pre", 905, 0])
        self.assertEqual(d["f906"], ["flash", 906, 0])
        self.assertEqual(d["f909"], ["hold", 906, 0])
        self.assertEqual(d["f928"], ["hold", 906, 19])
        self.assertEqual(d["f929"], ["dissolve", 907, 0])
        self.assertEqual(d["f950"], ["dissolve", 928, 21])
        self.assertEqual(d["f951"], ["live_post", 929, 0])
        self.assertEqual(d["f1822"], ["live_post", 1800, 0])


class TestCliSurface(unittest.TestCase):
    def test_help_succeeds_without_side_effects(self):
        res = subprocess.run(
            [sys.executable, str(REPO / "extras/camera_snapshot/apply_snapshot.py"), "--help"],
            capture_output=True,
            text=True,
            check=True,
        )
        for sub in ("fetch-sfx", "still", "visual", "audio", "cut"):
            self.assertIn(sub, res.stdout)


if __name__ == "__main__":
    unittest.main()
