# Gallery

Stills and comparisons from the latest round (Opus-R17), next to the reference images the scene is judged against. Back to the [README](../README.md).

## The same camera, round by round

Same camera framing across each hill-climbing round (`Opus-R0` → `Opus-R17`), generated via [`scripts/generate_progression_gif.py`](../scripts/generate_progression_gif.py):

<p align="center">
  <img src="diagrams/evolution_01_doorway_reveal.gif" alt="Shot 01 (Doorway Reveal) Evolution Opus-R0 to Opus-R17" width="880" />
</p>

| **Shot 03 (Overhead Neon Canopy)** (`Opus-R0` → `R17`) | **Shot 05 (Street Corridor & Hawker Stalls)** (`Opus-R0` → `R17`) |
| :---: | :---: |
| ![Shot 03 Overhead Neon Canopy Evolution](diagrams/evolution_03_overhead_canopy.gif) | ![Shot 05 Street Corridor Evolution](diagrams/evolution_05_street_corridor.gif) |

| **Shot 02 (Pavement & Boots Look-Down)** (`Opus-R0` → `R17`) | **i01 (Apartment #408 Living Room)** (`Opus-R4` → `R17`) |
| :---: | :---: |
| ![Shot 02 Pavement and Boots Evolution](diagrams/evolution_02_pavement_boots.gif) | ![i01 Apartment 408 Living Room Evolution](diagrams/evolution_i01_living_room.gif) |

---

## Reference images against the latest build

### Exterior Mong Kok Street (6 Hero Shots)
| Locked Exterior Gold Reference (`GPT-6.3-Astra medium`, `hk_v2`) | Latest Calibrated Build (`Opus-R17`, Blender 5.3.1, `1920×1080`, `4:4:4`) |
| :---: | :---: |
| ![Exterior Gold Reference](references/hk_v2/contact_sheet.jpg) | ![Opus-R17 Exterior Contact Sheet](rounds/opus-r17/contact_sheet.jpg) |

### Oriental Heritage `#408` Interior (4 Hero Shots)
| Locked Interior Gold Reference (`GPT-6.3-Astra medium`, `hk_interior_v1`) | Latest Calibrated Build (`Opus-R17`, Blender 5.3.1, `1920×1080`, `4:4:4`) |
| :---: | :---: |
| ![Interior Gold Reference](references/hk_interior_v1/contact_sheet.jpg) | ![Opus-R17 Interior Contact Sheet](rounds/opus-r17/interior_contact_sheet.jpg) |

### `Opus-R17` Calibrated `1920×1080` Hero Stills (`672df29`, 3-Family Panel Means)
| **Shot 01 · Doorway Reveal** (`9.05`) | **Shot 05 · Street Corridor & Hawker Stalls** (`9.05`) |
| :---: | :---: |
| ![Opus-R17 Shot 01 Doorway Reveal](rounds/opus-r17/f0540_dev.jpg) | ![Opus-R17 Shot 05 Street Corridor](rounds/opus-r17/f1150_dev.jpg) |

| **Shot 03 · Overhead Neon Canopy** (`9.01`) | **Shot 02 · Pavement & Boots Look-Down** (`8.97`) |
| :---: | :---: |
| ![Opus-R17 Shot 03 Overhead Neon Canopy](rounds/opus-r17/f0906_dev.jpg) | ![Opus-R17 Shot 02 Pavement and Boots](rounds/opus-r17/f0744_dev.jpg) |

| **Shot 04 · Street Panorama** (`8.91`) | **Shot 06 · Apartment #408 Lookback** (`8.77`) |
| :---: | :---: |
| ![Opus-R17 Shot 04 Street Panorama](rounds/opus-r17/f1060_dev.jpg) | ![Opus-R17 Shot 06 Apartment 408 Lookback](rounds/opus-r17/f1260_dev.jpg) |

| **i04 · Apartment #408 Doorway Threshold** (`8.95`) | **i02 · Apartment #408 Kitchenette** (`8.94`) |
| :---: | :---: |
| ![Opus-R17 i04 Doorway Threshold](rounds/opus-r17/i04_threshold.jpg) | ![Opus-R17 i02 Kitchenette](rounds/opus-r17/i02_kitchenette.jpg) |

| **i01 · Apartment #408 Living Room** (`8.93`) | **i03 · Apartment #408 Hallway** (`8.84`) |
| :---: | :---: |
| ![Opus-R17 i01 Living Room](rounds/opus-r17/i01_living.jpg) | ![Opus-R17 i03 Hallway](rounds/opus-r17/i03_hallway.jpg) |

### 1:1 100%-Zoom Surface Realism Crops (`Gold` Left vs. `Opus-R17` Right)
![Opus-R17 1:1 Surface Realism Crops](rounds/opus-r17/surface_crops_1to1.jpg)

### Optics & Motion Benchmarks (`Opus-R17` Glare/Grain A/B & `Opus-R10` 6s Walking Stride + `OpenDRT` A/B)
| `Opus-R17` Optics A/B (`Thinned OIIO` vs. `Fog Glow` vs. `Film Grain`) | 6s Dual-RTX-4090 Walking Stride Strip (`Opus-R10`) |
| :---: | :---: |
| ![Opus-R17 Optics A/B](rounds/opus-r17/ab_optics_glare_grain.jpg) | ![6s Walking Stride Strip](rounds/opus-r10/walk_stride_strip.jpg) |

| `OpenDRT v1.0.0 Umbra` vs. `AgX Punchy` vs. `R10 Custom` | `Opus-R17` Rear Neon Corroded Steel Proof |
| :---: | :---: |
| ![OpenDRT vs AgX A/B](rounds/opus-r10/opendrt_vs_agx_r10_ab.jpg) | ![Opus-R17 Rear Neon Steel Proof](rounds/opus-r17/proof_seafood_rear.jpg) |
