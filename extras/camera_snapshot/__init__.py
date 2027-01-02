"""Optional 35mm film camera snapshot post-production overlay (Zero-Loss Freeze-Frame Tri-X 1600 B&W).

Kept strictly separate from the canonical 60.0 s (1,800-frame) main film timeline and
`opus_build/render/final.sh`. Apply on demand to rendered Cycles EXRs + `camera_timeline.json`
to produce an optional 60.733 s (1,822-frame) director's cut without losing a single frame of
the subsequent look-down to the street.
"""

SNAP_FRAME = 906          # 30.167 s: peak upward settle on JENEY LOBSTER SEAFOOD
FLASH_FRAMES = 3          # out f0906..f0908 (0.10 s): full-frame depth-weighted xenon flash burst
HOLD_FRAMES = 20          # out f0909..f0928 (0.67 s): frozen Pushed Tri-X 1600 B&W hold
DISSOLVE_FRAMES = 22      # out f0929..f0950 (0.73 s): direct memory dissolve on src f0907..f0928
INSERTED_FRAMES = (FLASH_FRAMES + HOLD_FRAMES) - 1  # +22 freeze frames (+0.7333 s @ 30 fps)
BASE_FILM_FRAMES = 1800
TOTAL_FREEZE_FRAMES = BASE_FILM_FRAMES + INSERTED_FRAMES  # 1,822 frames (60.7333 s @ 30 fps)
