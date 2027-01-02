# 35mm Film Camera Snapshot — Optional Post-Production Overlay

Standalone, opt-in post-production feature that adds a one-time detective **Pushed Tri-X 1600 B&W** 35mm camera snapshot beat right after looking down at his boots and tilting up to `海鮮酒家 / JENEY LOBSTER SEAFOOD` (`f0906`, `30.167 s`).

> **Strictly separate from the main film timeline:**
> - Never invoked by `opus_build/render/final.sh`, `opus_build/post/grade.py`, or `audio/build_noir_audio.py`.
> - Leaves the canonical 60.0 s (`1,800`-frame) film, all 10 hero stills, and all owner locks untouched.
> - Reads already-rendered linear Cycles EXRs (`f*.exr`) + `camera_timeline.json` strictly read-only and outputs an optional **60.733 s (`1,822`-frame) director's cut** into any output folder you choose (e.g., gitignored `renders/camera_snapshot/`).

---

## Zero-Loss Freeze-Frame Choreography (`30 fps`)

To preserve **100% of the downward tilt to the street** (`WING ON DISPENSARY`, `KAM WAH CAFE`, umbrellas, and red HK taxi) with zero ghosting and zero dropped frames, the overlay inserts **`+22` freeze frames (`+0.733 s`)** on source `f0906`:

| Beat | Source Frames | Output Frames | Duration | Visual & Audio |
| :--- | :--- | :--- | :--- | :--- |
| **Live approach & look up** | `f0001..f0905` | `f0001..f0905` | `30.17 s` | Exact `opus_build/post/grade.py` colour cinema grade. |
| **Xenon flash burst** | `f0906` (frozen) | `f0906..f0908` | `0.10 s` (`3 f`) | Depth-weighted `5600K` xenon strobe computed from Cycles `Depth.Z` + close-mic 35mm SLR shutter click (`30.167 s`). |
| **Frozen Tri-X 1600 hold** | `f0906` (frozen) | `f0909..f0928` | `0.67 s` (`20 f`) | Full-frame Pushed Tri-X 1600 B&W silver-gelatin print with locked H&D silver grain; Canon EOS 3000N flash capacitor recharge climbs (`30.27 s → 32.28 s`). |
| **Direct colour return** | `f0907..f0928` | `f0929..f0950` | `0.73 s` (`22 f`) | Time resumes on the same settled neon-canyon composition as living colour bleeds straight back into the frozen B&W still; VO Line 2 enters cleanly at `30.90 s`. |
| **Full live street return** | `f0929..f1800` | `f0951..f1822` | `29.07 s` (`872 f`) | 100% full-colour live footage — entire downward tilt to the street and closing return to Apartment 408 play intact, with every post-`f0906` audio event shifted `+22` frames. |

---

## Quick Start

### 1. Fetch & SHA-256 verify the 3 studio camera SFX WAVs (one-time)

Raw `.wav` recordings stay out of git (verified against [`sfx_manifest.json`](sfx_manifest.json) from the royalty-free Sonniss GDC bundles on Archive.org and resampled to 48 kHz / 24-bit mono):

```bash
python3 extras/camera_snapshot/apply_snapshot.py fetch-sfx
# Offline checksum verification:
python3 extras/camera_snapshot/apply_snapshot.py fetch-sfx --check
```

### 2. Inspect a single 1080p `f0906.exr` still study

```bash
python3 extras/camera_snapshot/apply_snapshot.py still \
  --exr opus_build/stills/r27/exr/f0906.exr \
  --out-dir renders/camera_snapshot/study_r27
```

### 3. Render an optional 60.733 s (`1,822`-frame) director's cut

**From a full 1,800-frame Cycles EXR directory (`--gate` or 1080p render):**

```bash
python3 extras/camera_snapshot/apply_snapshot.py cut \
  --exr-dir opus_build/stills/r20/motion/film \
  --timeline docs/rounds/opus-r27/camera_timeline.json \
  --out-dir renders/camera_snapshot/directors_cut \
  --fetch-sfx
```

**Fast splice onto an existing clean `1,800`-frame MP4 master** (only grades the `23` source EXRs `f0906..f0928` -> `45` snapshot/dissolve output frames and splices frame-accurately):

```bash
python3 extras/camera_snapshot/apply_snapshot.py cut \
  --exr-dir opus_build/stills/r20/motion/film \
  --splice-mp4 path/to/clean_60s_master.mp4 \
  --timeline docs/rounds/opus-r27/camera_timeline.json \
  --out-dir renders/camera_snapshot/directors_cut \
  --fetch-sfx
```

**Focused preview clip around the snapshot (`f0700..f1100` → `423` output frames / `14.10 s`):**

```bash
python3 extras/camera_snapshot/apply_snapshot.py cut \
  --exr-dir opus_build/stills/r20/motion/film \
  --timeline docs/rounds/opus-r27/camera_timeline.json \
  --src-start 700 --src-end 1100 \
  --out-dir renders/camera_snapshot/preview_clip \
  --fetch-sfx
```

**Isolated 48 kHz / 24-bit camera shutter + flash recharge SFX only (for DAW / NLE use):**

```bash
python3 extras/camera_snapshot/apply_snapshot.py audio \
  --sfx-only \
  --out renders/camera_snapshot/sfx_camera_shutter_flash_only.wav \
  --fetch-sfx
```

---

## Files

| File | Role |
| :--- | :--- |
| [`apply_snapshot.py`](apply_snapshot.py) | Unified CLI (`fetch-sfx`, `still`, `visual`, `audio`, `cut`); automatically resolves Blender's bundled Python via `opus_build/core/vendor.py` for OpenImageIO visual stages. |
| [`visual.py`](visual.py) | Linear HDR EXR depth-weighted xenon strobe, Pushed Tri-X 1600 B&W silver-gelatin emulsion & H&D grain, memory dissolve, and zero-loss freeze frame mapper (`FreezeTriX1600Spec`). |
| [`audio.py`](audio.py) | SHA-256 locked SFX fetcher, zero-loss timeline freeze shifter (`shift_timeline_for_freeze`), close-mic SLR shutter + Canon EOS 3000N flash capacitor recharge builder, and two-pass EBU R128 (`-16.0 LUFS / <= -1.5 dBTP`) master. |
| [`sfx_manifest.json`](sfx_manifest.json) | Provenance, Sonniss GDC royalty-free license metadata, Archive.org HTTPS URLs, and remote + 48 kHz SHA-256 locks for the 3 camera recordings. |
| [`test_snapshot.py`](test_snapshot.py) | Automated unit tests for zero-loss frame mapping, timeline shifting, manifest integrity, and CLI wiring (`python3 -m unittest extras/camera_snapshot/test_snapshot.py`). |
