# Gallery

Stills and comparisons from the latest round (**Opus-R20**, sealed commit `b662b6d`, **all 10/10 shots ≥ 9.00**, `2,406` static architecture objects / `0` flown rigs, 1,800-frame motion proof `@ 056b98e`), next to the reference images the scene is judged against and previous milestone rounds. Back to the [README](../README.md).

## The same camera, round by round

Same camera framing across each hill-climbing round (`Opus-R0` → `Opus-R20`), generated via [`scripts/generate_progression_gif.py`](../scripts/generate_progression_gif.py):

<p align="center">
  <img src="diagrams/evolution_01_doorway_reveal.gif" alt="Shot 01 (Doorway Reveal) Evolution Opus-R0 to Opus-R20" width="880" />
</p>

| **Shot 03 (Overhead Neon Canopy)** (`Opus-R0` → `R20`) | **Shot 05 (Street Corridor & Hawker Stalls)** (`Opus-R0` → `R20`) |
| :---: | :---: |
| ![Shot 03 Overhead Neon Canopy Evolution](diagrams/evolution_03_overhead_canopy.gif) | ![Shot 05 Street Corridor Evolution](diagrams/evolution_05_street_corridor.gif) |

| **Shot 02 (Pavement & Boots Look-Down)** (`Opus-R0` → `R20`) | **i01 (Apartment #408 Living Room)** (`Opus-R4` → `R20`) |
| :---: | :---: |
| ![Shot 02 Pavement and Boots Evolution](diagrams/evolution_02_pavement_boots.gif) | ![i01 Apartment 408 Living Room Evolution](diagrams/evolution_i01_living_room.gif) |

---

## Reference images against the latest build

### Exterior Mong Kok Street (6 Hero Shots)
| Locked Exterior Gold Reference (`GPT-6.3-Astra medium`, `hk_v2`) | Latest Calibrated Build (`Opus-R20`, Blender 5.3.1, `1920×1080`, `4:4:4`, `10/10 ≥ 9.00`) |
| :---: | :---: |
| ![Exterior Gold Reference](references/hk_v2/contact_sheet.jpg) | ![Opus-R20 Exterior Contact Sheet](rounds/opus-r20/contact_sheet.jpg) |

### Oriental Heritage `#408` Interior (4 Hero Shots — Real-Street Refraction, `0` Flown Rigs)
| Locked Interior Gold Reference (`GPT-6.3-Astra medium`, `hk_interior_v1`) | Latest Calibrated Build (`Opus-R20`, Blender 5.3.1, `1920×1080`, `768 spp`, `4:4:4`, `2,406` Static Obs) |
| :---: | :---: |
| ![Interior Gold Reference](references/hk_interior_v1/contact_sheet.jpg) | ![Opus-R20 Interior Contact Sheet](rounds/opus-r20/interior_contact_sheet.jpg) |

### `Opus-R20` Calibrated `1920×1080` Hero Stills (`b662b6d`, 3-Family Panel Means — All 10/10 ≥ 9.00)
| **Shot 01 · Doorway Reveal** (`9.16`, `+0.03`, Wrap-Around Bumpers) | **Shot 03 · Overhead Neon Canopy** (`9.24`, `+0.06`, `3–0` A/B sweep, Top Shot) |
| :---: | :---: |
| ![Opus-R20 Shot 01 Doorway Reveal](rounds/opus-r20/f0540_dev.jpg) | ![Opus-R20 Shot 03 Overhead Neon Canopy](rounds/opus-r20/f0906_dev.jpg) |

| **Shot 05 · Street Corridor & Hawker Stalls** (`9.15`, `+0.05`, `2–1` A/B win) | **Shot 04 · Street Panorama** (`9.11`, `+0.10`, `2–1` A/B win) |
| :---: | :---: |
| ![Opus-R20 Shot 05 Street Corridor](rounds/opus-r20/f1150_dev.jpg) | ![Opus-R20 Shot 04 Street Panorama](rounds/opus-r20/f1060_dev.jpg) |

| **Shot 02 · Pavement & Boots Look-Down** (`9.06`, `+0.06`, `3–0` A/B sweep) | **Shot 06 · Apartment #408 Lookback** (`9.04`, `+0.05`, `2–1` A/B win) |
| :---: | :---: |
| ![Opus-R20 Shot 02 Pavement and Boots](rounds/opus-r20/f0744_dev.jpg) | ![Opus-R20 Shot 06 Apartment 408 Lookback](rounds/opus-r20/f1260_dev.jpg) |

| **i02 · Apartment #408 Kitchenette** (`9.11`, `−0.01`, Real-Street Glass) | **i04 · Apartment #408 Doorway Threshold** (`9.08`, `+0.12`, `3–0` A/B sweep) |
| :---: | :---: |
| ![Opus-R20 i02 Kitchenette](rounds/opus-r20/i02_kitchenette.jpg) | ![Opus-R20 i04 Doorway Threshold](rounds/opus-r20/i04_threshold.jpg) |

| **i01 · Apartment #408 Living Room** (`9.01`, `+0.04`, Unshadowed Nook) | **i03 · Apartment #408 Hallway** (`9.00`, `+0.07`, `2–1` A/B win, Smoothed Door) |
| :---: | :---: |
| ![Opus-R20 i01 Living Room](rounds/opus-r20/i01_living.jpg) | ![Opus-R20 i03 Hallway](rounds/opus-r20/i03_hallway.jpg) |

### 1:1 100%-Zoom Surface Realism Crops (`Gold` Left vs. `Opus-R20` Right)
![Opus-R20 1:1 Surface Realism Crops](rounds/opus-r20/surface_crops_1to1.jpg)

---

## Previous milestone snapshots

| `Opus-R19` (`9.04` / `9.57` — Static `#408`, `0 HALL_*`, `75%` A/B) | `Opus-R18` (`9.00` / `9.47` — First `9.00` Visual, `0` Confirmed P0s) |
| :---: | :---: |
| ![Opus-R19 Exterior Contact Sheet](rounds/opus-r19/contact_sheet.jpg) | ![Opus-R18 Exterior Contact Sheet](rounds/opus-r18/contact_sheet.jpg) |
| ![Opus-R19 Interior Contact Sheet](rounds/opus-r19/interior_contact_sheet.jpg) | ![Opus-R18 Interior Contact Sheet](rounds/opus-r18/interior_contact_sheet.jpg) |

| `Opus-R17` (`8.94` / `9.55` — First Calibrated Tech `> 9.50`, `4:4:4`) | `Opus-R16` (`8.83` / `9.49` — Cherry Taxi, Struck Coin, Gutter Mirrors) |
| :---: | :---: |
| ![Opus-R17 Exterior Contact Sheet](rounds/opus-r17/contact_sheet.jpg) | ![Opus-R16 Exterior Contact Sheet](rounds/opus-r16/contact_sheet.jpg) |

---

## Optics & motion benchmarks (`Opus-R20` Glare/Grain A/B & `Opus-R10` 6s Walking Stride + `OpenDRT` A/B)
| `Opus-R20` Optics A/B (`Thinned OIIO` vs. `Fog Glow` vs. `Film Grain`) | 6s Dual-RTX-4090 Walking Stride Strip (`Opus-R10`) |
| :---: | :---: |
| ![Opus-R20 Optics A/B](rounds/opus-r20/ab_optics_glare_grain.jpg) | ![6s Walking Stride Strip](rounds/opus-r10/walk_stride_strip.jpg) |

| `OpenDRT v1.0.0 Umbra` vs. `AgX Punchy` vs. `R10 Custom` | `Opus-R20` Rear Neon Corroded Steel Proof |
| :---: | :---: |
| ![OpenDRT vs AgX A/B](rounds/opus-r10/opendrt_vs_agx_r10_ab.jpg) | ![Opus-R20 Rear Neon Steel Proof](rounds/opus-r20/proof_seafood_rear.jpg) |
