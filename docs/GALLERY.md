# Gallery

Stills and comparisons from the latest round (Opus-R18), next to the reference images the scene is judged against. Back to the [README](../README.md).

## The same camera, round by round

Same camera framing across each hill-climbing round (`Opus-R0` → `Opus-R18`), generated via [`scripts/generate_progression_gif.py`](../scripts/generate_progression_gif.py):

<p align="center">
  <img src="diagrams/evolution_01_doorway_reveal.gif" alt="Shot 01 (Doorway Reveal) Evolution Opus-R0 to Opus-R18" width="880" />
</p>

| **Shot 03 (Overhead Neon Canopy)** (`Opus-R0` → `R18`) | **Shot 05 (Street Corridor & Hawker Stalls)** (`Opus-R0` → `R18`) |
| :---: | :---: |
| ![Shot 03 Overhead Neon Canopy Evolution](diagrams/evolution_03_overhead_canopy.gif) | ![Shot 05 Street Corridor Evolution](diagrams/evolution_05_street_corridor.gif) |

| **Shot 02 (Pavement & Boots Look-Down)** (`Opus-R0` → `R18`) | **i01 (Apartment #408 Living Room)** (`Opus-R4` → `R18`) |
| :---: | :---: |
| ![Shot 02 Pavement and Boots Evolution](diagrams/evolution_02_pavement_boots.gif) | ![i01 Apartment 408 Living Room Evolution](diagrams/evolution_i01_living_room.gif) |

---

## Reference images against the latest build

### Exterior Mong Kok Street (6 Hero Shots)
| Locked Exterior Gold Reference (`GPT-6.3-Astra medium`, `hk_v2`) | Latest Calibrated Build (`Opus-R18`, Blender 5.3.1, `1920×1080`, `4:4:4`) |
| :---: | :---: |
| ![Exterior Gold Reference](references/hk_v2/contact_sheet.jpg) | ![Opus-R18 Exterior Contact Sheet](rounds/opus-r18/contact_sheet.jpg) |

### Oriental Heritage `#408` Interior (4 Hero Shots)
| Locked Interior Gold Reference (`GPT-6.3-Astra medium`, `hk_interior_v1`) | Latest Calibrated Build (`Opus-R18`, Blender 5.3.1, `1920×1080`, `768 spp`, `4:4:4`) |
| :---: | :---: |
| ![Interior Gold Reference](references/hk_interior_v1/contact_sheet.jpg) | ![Opus-R18 Interior Contact Sheet](rounds/opus-r18/interior_contact_sheet.jpg) |

### `Opus-R18` Calibrated `1920×1080` Hero Stills (`769fccd` / `ee98ac6`, 3-Family Panel Means)
| **Shot 01 · Doorway Reveal** (`9.09`) | **Shot 03 · Overhead Neon Canopy** (`9.09`) |
| :---: | :---: |
| ![Opus-R18 Shot 01 Doorway Reveal](rounds/opus-r18/f0540_dev.jpg) | ![Opus-R18 Shot 03 Overhead Neon Canopy](rounds/opus-r18/f0906_dev.jpg) |

| **Shot 05 · Street Corridor & Hawker Stalls** (`9.04`) | **Shot 04 · Street Panorama** (`9.02`) |
| :---: | :---: |
| ![Opus-R18 Shot 05 Street Corridor](rounds/opus-r18/f1150_dev.jpg) | ![Opus-R18 Shot 04 Street Panorama](rounds/opus-r18/f1060_dev.jpg) |

| **Shot 02 · Pavement & Boots Look-Down** (`8.98`) | **Shot 06 · Apartment #408 Lookback** (`8.96`) |
| :---: | :---: |
| ![Opus-R18 Shot 02 Pavement and Boots](rounds/opus-r18/f0744_dev.jpg) | ![Opus-R18 Shot 06 Apartment 408 Lookback](rounds/opus-r18/f1260_dev.jpg) |

| **i02 · Apartment #408 Kitchenette** (`9.01`) | **i04 · Apartment #408 Doorway Threshold** (`9.00`) |
| :---: | :---: |
| ![Opus-R18 i02 Kitchenette](rounds/opus-r18/i02_kitchenette.jpg) | ![Opus-R18 i04 Doorway Threshold](rounds/opus-r18/i04_threshold.jpg) |

| **i01 · Apartment #408 Living Room** (`8.94`) | **i03 · Apartment #408 Hallway** (`8.86`) |
| :---: | :---: |
| ![Opus-R18 i01 Living Room](rounds/opus-r18/i01_living.jpg) | ![Opus-R18 i03 Hallway](rounds/opus-r18/i03_hallway.jpg) |

### 1:1 100%-Zoom Surface Realism Crops (`Gold` Left vs. `Opus-R18` Right)
![Opus-R18 1:1 Surface Realism Crops](rounds/opus-r18/surface_crops_1to1.jpg)

### Optics & Motion Benchmarks (`Opus-R18` Glare/Grain A/B & `Opus-R10` 6s Walking Stride + `OpenDRT` A/B)
| `Opus-R18` Optics A/B (`Thinned OIIO` vs. `Fog Glow` vs. `Film Grain`) | 6s Dual-RTX-4090 Walking Stride Strip (`Opus-R10`) |
| :---: | :---: |
| ![Opus-R18 Optics A/B](rounds/opus-r18/ab_optics_glare_grain.jpg) | ![6s Walking Stride Strip](rounds/opus-r10/walk_stride_strip.jpg) |

| `OpenDRT v1.0.0 Umbra` vs. `AgX Punchy` vs. `R10 Custom` | `Opus-R18` Rear Neon Corroded Steel Proof |
| :---: | :---: |
| ![OpenDRT vs AgX A/B](rounds/opus-r10/opendrt_vs_agx_r10_ab.jpg) | ![Opus-R18 Rear Neon Steel Proof](rounds/opus-r18/proof_seafood_rear.jpg) |
