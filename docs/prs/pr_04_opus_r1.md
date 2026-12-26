# Stage 04: `Opus-R1` — Wet Bitumen/Film Shaders, Unclipped Pharmacy, Silver Hubcaps & Zero-Collision 1,800-Frame Sweep

- **Historical Window:** `2026-12-25 12:41 +1100` → `13:46 +1100`
- **Round Timing (Measured Wall-Clock):** **64.7 min total** (`54 min` build + `90.3 s` 6-shot Dual-RTX-4090 render + `11 min` Dual-Judge audit)
- **Builder:** `Claude Opus 5.6 (xhigh)`
- **Source Commits Preserved:** `bb5b8e0`, `a449275`

---

## Summary of Changes Made

1. **Wet Bitumen & Water-Film Shaders:** Rebuilt all wet road, Eco-Paver, tactile, curb, and step shaders — dropping Shot 02 `road_med` from `54 → 25` (Gold `28`) and boosting `road_adjP90` from `15 → 36` (Gold `28`), restoring vivid crimson/gold/emerald reflections across wet asphalt.
2. **Signage & Lighting Cleanup:** Unclipped `WING ON DISPENSARY` in Shot 01, deleted duplicate `燒味 燒味` & stray signs, calmed Shot 03 `p90` from `181 → 153`, restored Ming Wah crimson bounce onto `#408`'s mosaic wall in Shot 06, and cut post-sharpening.
3. **Open Hawker Stall & Real `#408` Hallway:** Opened the Shot 05 stall showing 3 bare Edison bulbs, golden fishballs/waffles, billowing steam, and vendor silhouette; added silver taxi hubcaps, cleaner matte boots, full-length trousers, and a real recessed `#408` hallway + iced fish crate in Shot 06.
4. **Zero-Collision 1,800-Frame Sweep & Portable Master:** Added full 1,800-frame vehicle/pedestrian/kerb/camera collision auditing (**`0` failing classes**, min vehicle-vehicle `0.059 m`, min ped-vehicle `0.014 m`, min camera clearance `0.126 m`), switched rendering & auditing to portable relative-path `publish/master.blend` (`24.48 MB` Zstd total, `1.29 s` assemble), closed manifest hashing gaps, and enforced atomic resumable EXR writes.

---

## Judge Panel & Scorecard (`Opus-R1` Overtakes 12-Round Neon on BOTH Axes)

| Build | Judge #1 (`Claude Opus 5.6 high`) Vis / Tech | Judge #2 (`Gemini Neon High`) Vis / Tech | **2-Judge Visual Mean** | **2-Judge Tech Mean** | Gate (`≥ 9.50`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Neon R12 (`96dab6d`, 12 rounds) | `6.83` / `8.80` | `7.80` / `9.55` | `7.32` | `9.18` | FAIL |
| Opus-R0 (`5948f80`) | `7.08` / `8.60` | `7.56` / `9.45` | `7.32` | `9.03` | FAIL |
| **`Opus-R1`** (`a449275`) | **`7.36`** (`+0.28`) / **`9.05`** (`+0.45`) | **`7.84`** (`+0.28`) / **`9.70` PASS** (`+0.25`) | **`7.60`** (**`+0.28`**) | **`9.38`** (**`+0.35`**) | **FAIL** *(Beats Neon R12 on both axes!)* |

- **Opus-R1 Per-Shot (Claude Opus 5.6 high):** `01: 7.25` (`+0.25`), `02: 6.75` (`+0.35`), `03: 7.45` (`+0.15`), `04: 7.20` (`+0.10`), `05: 7.80` (`+0.40`), `06: 7.70` (`+0.40`).

---

## Key Judge Recommendations Carried Into `Opus-R2`

- **Wet Road & Shot 05 Crop Fidelity:** De-crunch tangled wire-like reflections in Shot 02, restore Shot 06 wet pavement mirror reflections (`road ≥128%` fell to `2.1%` vs Gold `17.8%`), rotate Shot 05 corridor Eco-Pavers `90°` across the view, and cool global `R:B` (`2.16 → ≤ 1.98`).
- **Taxis, Ponchos & Vendor:** Upgrade Crown Comfort headlamps to glowing rectangular halogen housings, replace wool-like coats with glossy pleated translucent wet PVC ponchos, sharpen hand-painted menu & vendor face, and add multi-cell taxi tail lamps.
- **Architecture Hardening:** Upgrade collision sweep from bounding circles/boxes to true mesh footprints including umbrella canopies + stride-1 camera clearance, eliminate the final `14` coincident faces, hash stills/EXR provenance, lock temporally smooth exposure, and produce a rendered doorway motion proof clip.

---

## Screenshots

### `Opus-R1` 6-Shot Contact Sheet (`1440×810 @ 64 spp`)
![Opus-R1 Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r1/contact_sheet.jpg)

### Single-Sided Hero Seafood Rear Casing Proof (`Opus-R1`)
![Opus-R1 Rear Casing Proof](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/opus-r1/proof_seafood_rear.jpg)
