# Gallery

Stills and comparisons from the latest round (**Opus-R26**, sealed commit `c0b805d`, **Combined Visual `9.39`** and **Axis B Technical `9.71`**, both new highs, `10/10` shots improved and `≥ 9.30`, **Shot 03 `9.527`** all-time high shot and the first panel mean above `9.50`, `24–5–1` (win–loss–tie) blind A/B against R25, `101/101` checks, `8/8` executable owner locks, `2,413` static architecture objects / `0` flown rigs, `--fast` owner-directed; last 1,800-frame motion proof `@ R20 056b98e`), next to the reference images the scene is judged against and previous milestone rounds. Back to the [README](../README.md).

## The same camera, round by round

Same camera framing across each hill-climbing round (`Opus-R0` → `Opus-R26`), generated via [`scripts/generate_progression_gif.py`](../scripts/generate_progression_gif.py):

<p align="center">
  <img src="diagrams/evolution_01_doorway_reveal.gif" alt="Shot 01 (Doorway Reveal) Evolution Opus-R0 to Opus-R26" width="880" />
</p>

| **Shot 03 (Overhead Neon Canopy)** (`Opus-R0` → `R26`) | **Shot 05 (Street Corridor & Hawker Stalls)** (`Opus-R0` → `R26`) |
| :---: | :---: |
| ![Shot 03 Overhead Neon Canopy Evolution](diagrams/evolution_03_overhead_canopy.gif) | ![Shot 05 Street Corridor Evolution](diagrams/evolution_05_street_corridor.gif) |

| **Shot 02 (Pavement & Boots Look-Down)** (`Opus-R0` → `R26`) | **i01 (Apartment #408 Living Room)** (`Opus-R4` → `R26`) |
| :---: | :---: |
| ![Shot 02 Pavement and Boots Evolution](diagrams/evolution_02_pavement_boots.gif) | ![i01 Apartment 408 Living Room Evolution](diagrams/evolution_i01_living_room.gif) |

---

## Reference images against the latest build

### Exterior Mong Kok Street (6 Hero Shots — New All-Time `9.42` High, `6/6` Improved)
| Locked Exterior Gold Reference (`GPT-6.3-Astra medium`, `hk_v2`) | Latest Calibrated Build (`Opus-R26`, Blender 5.3.1, `1920×1080`, `4:4:4`, Ext `9.42`↑) |
| :---: | :---: |
| ![Exterior Gold Reference](references/hk_v2/contact_sheet.jpg) | ![Opus-R26 Exterior Contact Sheet](rounds/opus-r26/contact_sheet.jpg) |

### Oriental Heritage `#408` Interior (4 Hero Shots — New All-Time `9.33` High, `4/4` Improved)
| Locked Interior Gold Reference (`GPT-6.3-Astra medium`, `hk_interior_v1`) | Latest Calibrated Build (`Opus-R26`, Blender 5.3.1, `1920×1080`, `768 spp`, `4:4:4`, Int `9.33`↑) |
| :---: | :---: |
| ![Interior Gold Reference](references/hk_interior_v1/contact_sheet.jpg) | ![Opus-R26 Interior Contact Sheet](rounds/opus-r26/interior_contact_sheet.jpg) |

### `Opus-R26` Spotlights (R25 · R26 · Gold)

Each plate crops the same part of the sealed R25 still (`4699b7b`), the sealed R26 still (`c0b805d`) and the reference.

**Shots 01, 04, 05 and 06 · Wet footways and people.** R25 had black rectangles in the wet bricks outside 408. They came from the way the water shader trapped light, and they are gone. The pale flesh-coloured hood linings are dark now, and necks and hair have more shape. The bricks are close to Gold in brightness, but the left side of Shot 06 still looks dry.

![Opus-R26 wet footways, customers and cook spotlight, R25 against R26 and Gold](rounds/opus-r26/spotlight_r26_wet_footways_people.jpg)

**Shots 04, 05 and 01 · Taxi roof, tail lamps and wheel.** The owner said the trim round the taxi roof looked overcooked. The raised rail is now a low pressed channel over the doors. The tail lamps have ribbed lenses, and the front wheel throws up a little water.

![Opus-R26 taxi roof, tail lamp and front wheel spotlight, R25 against R26 and Gold](rounds/opus-r26/spotlight_r26_taxi_roof_lamps_splash.jpg)

**Shot 03 · Pawn coin, bat and `永安藥房`.** The coin has a beaten gold surface and a bevelled square hole. The ribs in the bat's wings are thicker. `永` at the top of the pharmacy sign sits lower, so its first stroke is out of the soot.

![Opus-R26 pawn coin, bat and pharmacy sign spotlight, R25 against R26 and Gold](rounds/opus-r26/spotlight_r26_shot03_coin_bat_signs.jpg)

**i01 · Window rain, teapot and chair.** Every drop on the window is now a small lens, so the red flecks have gone. The teapot has a smooth round handle. The dents that lost R25 the blind vote became satin arms with rubbed edges, and R26 won this view `2–1`.

![Opus-R26 window rain, teapot and armchair spotlight, R25 against R26 and Gold](rounds/opus-r26/spotlight_r26_i01_rain_teapot_chair.jpg)

### `Opus-R26` Calibrated `1920×1080` Hero Stills (`c0b805d`, 3-Family XHigh Panel Means — `10/10` Up)
| **Shot 03 · Overhead Neon Canopy** (`9.527`, `+0.030`, **All-Time High Shot**) | **Shot 04 · Street Panorama** (`9.440`, `+0.037`, Low Roof Trim & Reshaped Customers) |
| :---: | :---: |
| ![Opus-R26 Shot 03 Overhead Neon Canopy](rounds/opus-r26/f0906_dev.jpg) | ![Opus-R26 Shot 04 Street Panorama](rounds/opus-r26/f1060_dev.jpg) |

| **Shot 01 · Doorway Reveal** (`9.417`, `+0.034`, Lighter Footway & Wheel Splash) | **Shot 05 · Street Corridor & Hawker Stalls** (`9.410`, `+0.080`, **Joint Largest Gain**, Wet Brick & Tail Lamps) |
| :---: | :---: |
| ![Opus-R26 Shot 01 Doorway Reveal](rounds/opus-r26/f0540_dev.jpg) | ![Opus-R26 Shot 05 Street Corridor](rounds/opus-r26/f1150_dev.jpg) |

| **Shot 06 · Apartment #408 Lookback** (`9.383`, `+0.080`, **Joint Largest Gain**, Clear Forecourt) | **i01 · Apartment #408 Living Room** (`9.383`, `+0.046`, Lens Raindrops & Satin Chair Arms) |
| :---: | :---: |
| ![Opus-R26 Shot 06 Apartment 408 Lookback](rounds/opus-r26/f1260_dev.jpg) | ![Opus-R26 i01 Living Room](rounds/opus-r26/i01_living.jpg) |

| **Shot 02 · Pavement & Boots Look-Down** (`9.370`, `+0.037`, Rain Rings in the Gutter) | **i02 · Apartment #408 Kitchenette** (`9.323`, `+0.023`, Brighter Hall Floor) |
| :---: | :---: |
| ![Opus-R26 Shot 02 Pavement and Boots](rounds/opus-r26/f0744_dev.jpg) | ![Opus-R26 i02 Kitchenette](rounds/opus-r26/i02_kitchenette.jpg) |

| **i04 · Apartment #408 Doorway Threshold** (`9.320`, `+0.033`, Lighter Paving & Near Glass) | **i03 · Apartment #408 Hallway** (`9.300`, `+0.013`, Less Striped Door Wear) |
| :---: | :---: |
| ![Opus-R26 i04 Doorway Threshold](rounds/opus-r26/i04_threshold.jpg) | ![Opus-R26 i03 Hallway](rounds/opus-r26/i03_hallway.jpg) |

### 1:1 100%-Zoom Surface Realism Crops (`Gold` Left vs. `Opus-R26` Right)
![Opus-R26 1:1 Surface Realism Crops](rounds/opus-r26/surface_crops_1to1.jpg)

---

## Previous milestone snapshots

### `Opus-R25` Spotlights (Earlier Rounds · R25 · Gold)
| Shots 03 and 01 · Sign Shadow & Kerb Rail | Shots 04 and 05 · Taxi Pillar & Shops |
| :---: | :---: |
| ![Opus-R25 sign shadow, pawn sign and kerb rail spotlight, R22 and R24 against R25 and Gold](rounds/opus-r25/spotlight_r25_seafood_r22shadow_guardrail.jpg) | ![Opus-R25 taxi pillar, pharmacy shelves and roast-meat window spotlight, R23 and R24 against R25 and Gold](rounds/opus-r25/spotlight_r25_taxi_cpillar_wingon.jpg) |

| Shots 02 and 06 · Tiles, Lettering & Brick | i03, i04 and i01 · Glass, Alley & Chair |
| :---: | :---: |
| ![Opus-R25 tactile tiles, drain lettering, gutter and broken mosaic spotlight, R23 and R24 against R25 and Gold](rounds/opus-r25/spotlight_r25_shot02_tactile_dsd_shot06_reveals.jpg) | ![Opus-R25 door glass, alley, chair arms and dining nook spotlight, R23 and R24 against R25 and Gold](rounds/opus-r25/spotlight_r25_i03_glass_i04_alley_i01_arms.jpg) |

| `Opus-R25` (`9.35` / `9.68` — `26–4–0` Win–Loss–Tie A/B) | `Opus-R25` Interior `#408` (`9.30`) |
| :---: | :---: |
| ![Opus-R25 Exterior Contact Sheet](rounds/opus-r25/contact_sheet.jpg) | ![Opus-R25 Interior Contact Sheet](rounds/opus-r25/interior_contact_sheet.jpg) |

### `Opus-R24` Spotlights (R23 · R24 · Gold)
| Shots 05 and 03 · Corner Fretwork, Pawn Glow & Coin | Shots 04 and 05 · Roof Gutter & Steam |
| :---: | :---: |
| ![Opus-R24 neon sign, pawn sign and coin spotlight, R23 against R24 and Gold](rounds/opus-r24/spotlight_r24_golden_dragon_neon.jpg) | ![Opus-R24 taxi roof, driver, wheel and steam spotlight, R23 against R24 and Gold](rounds/opus-r24/spotlight_r24_taxi_gutter_steam.jpg) |

| Shots 06 and 02 · Wet Forecourt & Grate | i03, i01 and i02 · Sconce, Chair & Pots |
| :---: | :---: |
| ![Opus-R24 forecourt, porch lamp, sill, trousers and grate spotlight, R23 against R24 and Gold](rounds/opus-r24/spotlight_r24_shot06_wet_forecourt.jpg) | ![Opus-R24 sconce, umbrella stand, chair, lamp, pots and floor spotlight, R23 against R24 and Gold](rounds/opus-r24/spotlight_r24_interior_sconce_chair_pot.jpg) |

| `Opus-R24` (`9.30` / `9.62` — `24–6–0` Win–Loss–Tie A/B) | `Opus-R24` Interior `#408` (`9.26`) |
| :---: | :---: |
| ![Opus-R24 Exterior Contact Sheet](rounds/opus-r24/contact_sheet.jpg) | ![Opus-R24 Interior Contact Sheet](rounds/opus-r24/interior_contact_sheet.jpg) |

### `Opus-R23` Spotlights (R22 · R23 · Gold)
| Shot 03 · Bent-Glass Lettering & Pawn Bat | Shots 04 and 01 · Taxi C-Pillar & Roof |
| :---: | :---: |
| ![Opus-R23 hero sign spotlight, R22 against R23 and Gold](rounds/opus-r23/spotlight_r23_hero_neon.jpg) | ![Opus-R23 taxi pillar and roof spotlight, R22 against R23 and Gold](rounds/opus-r23/spotlight_r23_taxi_cpillar_roof.jpg) |

| Shot 02 · Canvas, Grate & Gutter | i03 and i01 · Sconce, Door & Living Room |
| :---: | :---: |
| ![Opus-R23 trousers, grate and gutter spotlight, R22 against R23 and Gold](rounds/opus-r23/spotlight_r23_shot02_canvas_gutter.jpg) | ![Opus-R23 sconce, door and living room spotlight, R22 against R23 and Gold](rounds/opus-r23/spotlight_r23_i03_sconce_i01_chair.jpg) |

| `Opus-R23` (`9.24` / `9.66` — `28–2–0` Win–Loss–Tie A/B) | `Opus-R23` Interior `#408` (`9.19`) |
| :---: | :---: |
| ![Opus-R23 Exterior Contact Sheet](rounds/opus-r23/contact_sheet.jpg) | ![Opus-R23 Interior Contact Sheet](rounds/opus-r23/interior_contact_sheet.jpg) |

### `Opus-R22` Owner-Note Spotlights (Gold · R21 · R22)
| Shot 01 · Crown Comfort Front End | i01 · 1960s Bentwood Armchair |
| :---: | :---: |
| ![Opus-R22 taxi front spotlight, Gold against R21 and R22](rounds/opus-r22/spotlight_taxi_front.jpg) | ![Opus-R22 living room armchair spotlight, Gold against R21 and R22](rounds/opus-r22/spotlight_i01_armchair.jpg) |

| Shot 02 · Trail Boots & Stance | Shot 03 · `海鮮酒家` Channel Letters |
| :---: | :---: |
| ![Opus-R22 trail boots spotlight, Gold against R21 and R22](rounds/opus-r22/spotlight_shot02_boots.jpg) | ![Opus-R22 neon sign spotlight, Gold against R21 and R22](rounds/opus-r22/spotlight_shot03_neon.jpg) |

| `Opus-R22` (`9.16` / `9.66` — First `3/3` Technical `≥ 9.50`, `29–0–1` Win–Tie–Loss A/B) | `Opus-R22` Interior `#408` (`9.12`) |
| :---: | :---: |
| ![Opus-R22 Exterior Contact Sheet](rounds/opus-r22/contact_sheet.jpg) | ![Opus-R22 Interior Contact Sheet](rounds/opus-r22/interior_contact_sheet.jpg) |

### Hero Taxi Driver Lookdev Pass 2 (`Opus-R21` Fold-In — Unanimous `3/3` Sign-Off, `9.43 / 10` Mean)
| Front-3/4 Cabin Close-Up (`0.8 W` Fill, Rooted Hair Curves) | Ten-and-Two Steering Wheel Grip (`driver_hands_on_wheel = 2`) |
| :---: | :---: |
| ![Opus-R21 Hero Taxi Driver Front 3/4](rounds/opus-r21/driver_closeup_front34.jpg) | ![Opus-R21 Hero Taxi Driver Wheel Grip](rounds/opus-r21/driver_closeup_wheel_grip.jpg) |

![Opus-R21 Hero Taxi Driver Lookdev Pass 2 Sheet](rounds/opus-r21/driver_lookdev_v2.jpg)

| `Opus-R21` (`9.10` / `9.59` — Hero Driver, Cut 7, Exterior `9.15`) | `Opus-R21` Interior `#408` (`9.02`) |
| :---: | :---: |
| ![Opus-R21 Exterior Contact Sheet](rounds/opus-r21/contact_sheet.jpg) | ![Opus-R21 Interior Contact Sheet](rounds/opus-r21/interior_contact_sheet.jpg) |

| `Opus-R20` (`9.10` / `9.60` — First `10/10 ≥ 9.00`, 1,800f Motion Proof) | `Opus-R19` (`9.04` / `9.57` — Static `#408`, `0 HALL_*`, `75%` A/B) |
| :---: | :---: |
| ![Opus-R20 Exterior Contact Sheet](rounds/opus-r20/contact_sheet.jpg) | ![Opus-R19 Exterior Contact Sheet](rounds/opus-r19/contact_sheet.jpg) |
| ![Opus-R20 Interior Contact Sheet](rounds/opus-r20/interior_contact_sheet.jpg) | ![Opus-R19 Interior Contact Sheet](rounds/opus-r19/interior_contact_sheet.jpg) |

| `Opus-R18` (`9.00` / `9.47` — First `9.00` Visual, `0` Confirmed P0s) | `Opus-R17` (`8.94` / `9.55` — First Calibrated Tech `> 9.50`, `4:4:4`) |
| :---: | :---: |
| ![Opus-R18 Exterior Contact Sheet](rounds/opus-r18/contact_sheet.jpg) | ![Opus-R17 Exterior Contact Sheet](rounds/opus-r17/contact_sheet.jpg) |

---

## Optics & motion benchmarks (`Opus-R26` Glare/Grain A/B & `Opus-R10` 6s Walking Stride + `OpenDRT` A/B)
| `Opus-R26` Optics A/B (`Thinned OIIO` vs. `Fog Glow` vs. `Film Grain`, CPU only) | 6s Dual-RTX-4090 Walking Stride Strip (`Opus-R10`) |
| :---: | :---: |
| ![Opus-R26 Optics A/B](rounds/opus-r26/ab_optics_glare_grain.jpg) | ![6s Walking Stride Strip](rounds/opus-r10/walk_stride_strip.jpg) |

| `OpenDRT v1.0.0 Umbra` vs. `AgX Punchy` vs. `R10 Custom` | `Opus-R26` Rear Neon Corroded Steel Proof |
| :---: | :---: |
| ![OpenDRT vs AgX A/B](rounds/opus-r10/opendrt_vs_agx_r10_ab.jpg) | ![Opus-R26 Rear Neon Steel Proof](rounds/opus-r26/proof_seafood_rear.jpg) |
