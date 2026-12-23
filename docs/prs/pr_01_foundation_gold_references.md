# Stage 01: Foundation, Backyard-POV Adaptation, HK v1 Climb (R1–R7) & Astra Gold References (`hk_v2`)

- **Historical Window:** `2026-12-23 11:58 +1100` → `2026-12-24 09:20 +1100`
- **Elapsed Duration:**
  - Initial Night-Apartment → Neon City POV (`v1→v2` refs + 13-module build + 1,800-frame render): **244.6 min** (`4h 05m`)
  - Authentic Downtown Hong Kong `hk_v1` Astra Refs + Hill-Climb `R1–R7`: **217.1 min** (`3h 37m`)
  - Busy Mong Kok `hk_v2` Gold References (`GPT-6.3-Astra medium`): **13.3 min**
- **Engine & Hardware:** Blender `5.2.6 LTS` (Cycles OptiX / OpenImageDenoise), Dual AMD EPYC 7B12 (256 threads) + Dual NVIDIA RTX 4090 (48 GiB each)
- **Reference Generator & Early Judge:** `GPT-6.3-Astra` (`light` / `medium` / `high`) + `Gemini Neon (High)` coordinator

---

## Summary of User Direction & Key Milestones

1. **Origin & Concept (`2026-12-23 12:03 +1100`):**
   - Adapted [`RezAIT00/agent-demos/prompts/backyard-pov`](https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov) into an unbroken **60-second (`1,800 frames`, `30 fps`, `1920×1080`)** nighttime first-person POV film leaving a warm ground-floor apartment (`#408`) out into a rain-damp neon-lit street and returning indoors.
   - Enforced strict **first-person continuity** and **zero hands/wrists/forearms/sleeves/door-handles in frame** across all 1,800 frames (authored in `CONTRACT.md`).
   - Early pipeline de-risking resolved a **NUMA Node 0 `--membind` OOM crash** in `parallel_render.py` (switching to `--preferred` with automatic worker/memory guard) and unlocked **dual RTX 4090 OptiX rendering** (~4× faster end-to-end than 256-thread CPU).
2. **Pivot to Authentic Downtown Hong Kong (`2026-12-23 16:26 +1100`):**
   - After reviewing the initial 1,800-frame neon city render (`neon-city-pov.mp4`), the user directed a major authenticity pivot: *"The street scene lacked authenticity... We want it to look like downtown Hong Kong. Way more overhead signs and detail and neon lights... authentic neon. Hill climb with Astra to produce high-rating street models."*
   - `GPT-6.3-Astra (high)` generated the 6-shot `hk_v1` reference suite and judged **7 iterative hill-climbing rounds (`hk_climb_r1` → `hk_climb_r7`)**, climbing from **`4.9 / 10` → `7.8 / 10`** (including the user's explicit *"The road needs to be more rough and dirty"* pass in R6–R7).
3. **Locked Busy Mong Kok Gold References (`hk_v2`, `2026-12-24 09:07–09:36 +1100`):**
   - User human-eye critique identified five authentic Mong Kok upgrades missing from `hk_v1`: weathered grey Hong Kong concrete **Eco-Pavers** instead of ornamental tiles, realistic dark utility trousers & waterproof trail boots, authentic **Toyota Crown Comfort YXS10** taxis (fender-mounted chrome mirrors, silver roof/pillars, red body), textured footpaths, and bustling **steaming street-food hawker stalls** with rain-poncho crowds.
   - `GPT-6.3-Astra (medium)` generated the locked **6-shot `hk_v2` Gold Reference Suite** (`1664×936` PNGs + `2400×900` contact sheet + `BLENDER_NOTES.md` + `PROMPTS.md`).
   - **User Easter Egg Locked:** Replace the overhead seafood sign subtitle with **`海鮮酒家 / JENEY LOBSTER SEAFOOD`** — plumb vertical, unclipped, single-sided on one side of the street only, with an opaque corroded dark-steel rear casing.

---

## Early Hill-Climb Scorecard (`hk_v1`, `GPT-6.3-Astra high`)

| Shot | R1 | R2 | R3 | R4 | R5 | **R7** | Δ (`R1→R7`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 01 — Doorway Reveal | 4.8 | 6.6 | 6.9 | 7.4 | 7.8 | **7.6** | `+2.8` |
| 02 — Pavement POV | 4.1 | 5.6 | 6.1 | 7.0 | 7.1 | **7.5** | `+3.4` |
| 03 — Neon Canopy | 6.2 | 7.0 | 7.3 | 7.8 | 7.8 | **7.8** | `+1.6` |
| 04 — Street Panorama | 4.3 | 6.8 | 7.1 | 7.6 | 8.1 | **8.1** | `+3.8` |
| 05 — Street Corridor | 4.7 | 5.8 | 7.2 | 7.4 | 7.7 | **7.9** | `+3.2` |
| 06 — Apartment 408 | 5.3 | 6.6 | 6.8 | 7.0 | 7.7 | **7.7** | `+2.4` |
| **Overall Mean** | **4.9** | **6.4** | **6.9** | **7.4** | **7.7** | **7.8** | **`+2.9`** |

---

## Recommendations Carried Into Stage 02 (`v2` Track)

- Rebuild the Blender street set against the locked **`hk_v2`** Mong Kok Gold Reference suite to a strict **`9.5 / 10`** reference-match bar.
- Implement authentic `200×100 mm` staggered Eco-Pavers, `渠務署 DSD` drain grates, Crown Comfort YXS10 taxis (`KF 3627` & `LD 7281`), steaming hawker stalls with wet-poncho queues, and the unclipped single-sided **`海鮮酒家 / JENEY LOBSTER SEAFOOD`** sign.
- Upgrade audio alongside visuals using cue markers synced to footsteps and doors.

---

## Visual Progression & Locked Gold References

### Initial Generic Neon City Render (`2026-12-23 16:06 +1100`)
![Initial Neon City Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/initial-neon-pov/contact_sheet.jpg)

### HK v1 Reference Sheet & Hill-Climb Progression (`R1 → R7`)
![HK v1 Astra Reference Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/references/hk_v1/contact_sheet.jpg)
![HK v1 Climb Round 1](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/hk-climb-v1/r1_contact_sheet.jpg)
![HK v1 Climb Round 7](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/rounds/hk-climb-v1/r7_contact_sheet.jpg)

### Locked Exterior Gold Reference Suite — Busy Mong Kok (`hk_v2`)
![Locked Exterior Gold Reference Contact Sheet](https://raw.githubusercontent.com/__OWNER__/hong-kong-film-noir/main/docs/references/hk_v2/contact_sheet.jpg)
