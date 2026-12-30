# `kickoff_spec.json` Schema & Generated Artifact Reference

`scripts/init_project.py` takes one validated `kickoff_spec.json` and deterministically emits the
entire Step 1 project scaffold + Step 2 `docs/references/GOLD_BRIEF.md`.

Run `python3 <skill_dir>/scripts/init_project.py --example` at any time to print a complete,
validator-passing reference JSON.

---

## 1. `kickoff_spec.json` Schema

```json
{
  "project": {
    "slug": "my-project-slug",
    "title": "Human-Readable Project Title",
    "premise": "2-4 sentence summary of the film, scene, or visual recreation.",
    "domain": "blender",
    "framing": "equivalent",
    "seed_reference": "Optional URL or local path to an inspiration repo/demo (or null)."
  },
  "deliverable": {
    "width": 1920,
    "height": 1080,
    "aspect_label": "16:9 widescreen",
    "fps": 30,
    "frames": 1800,
    "shutter": 0.36,
    "engine": "Blender 5.3.1 Cycles (OptiX GPU + OIDN)",
    "color_pipeline": "Scene-linear Rec.709 half-float EXR -> optical post-grade -> H.264 High BT.709",
    "still_mode": false
  },
  "camera": {
    "grammar": "Strict first-person continuous POV (EYE camera only, single unbroken take, zero cutaways)",
    "focal_mm": 26.7,
    "sensor_mm": 36.0,
    "eye_height_seated_m": 1.25,
    "eye_height_standing_m": 1.55,
    "blinks": true,
    "visible_pov_body": "Lower legs, knees, trousers, and boots only when seated or looking down; ZERO hands, wrists, forearms, sleeves, or door levers ever in frame."
  },
  "aesthetic": {
    "location_era": "Specific real-world location and era (e.g., Old Mong Kok, Kowloon circa 2002)",
    "time_weather": "Late evening in fine rain, humid night mist",
    "medium_look": "Unstaged candid 35mm documentary color negative photography, natural fine grain, deep neutral shadows, restrained local halation",
    "palette": "Warm 2550 K tungsten indoors; daylight-white fluorescents, ruby red, jade green, warm amber, sodium streetlight outdoors; neutral darks",
    "never_list": [
      "No synthwave or vaporwave magenta/cyan color cast",
      "No clean archviz showroom polish or plastic speculars",
      "No HDR digital glow or video-game look",
      "No AI gibberish glyphs or invented symbols",
      "No visible POV hands, arms, wrists, camera, or reflections of them",
      "No captions, borders, watermarks, logos, or split-screen collages"
    ],
    "surface_cues": [
      "Weathered 200x100 mm charcoal-grey concrete pavers with sunken joints, chips, gum, and grease",
      "Rough cracked oil-stained black asphalt with shallow puddles and broken specular streaks"
    ],
    "life_and_atmosphere": "Busy urban night life (15-20+ umbrella/poncho pedestrians with faces and hands naturally occluded, moving local traffic, rising backlit steam, fine rain streaks)."
  },
  "spatial": {
    "units": "metres, Z-up",
    "origin_description": "Main doorway threshold center, interior floor z=0.40 m above pavement, +Y outward across street, -Y into interior, +X right looking out",
    "hall_z": 0.40,
    "road_z": -0.12,
    "key_dimensions": {
      "near_kerb_y": 4.30,
      "far_kerb_y": 10.60,
      "far_wall_y": 13.80,
      "street_x_min": -34.0,
      "street_x_max": 92.0,
      "draw_distance_m": 285.0
    },
    "static_architecture": true
  },
  "hero_assets": [
    {
      "id": "hero_vehicle",
      "name": "1990s Hong Kong Toyota Crown Comfort YXS10 Taxi",
      "prompt_block": "Boxy 1990s Hong Kong Toyota Crown Comfort YXS10 taxi. CRUCIAL chrome wing mirrors mounted far forward on front fenders on stalks, NO mirrors on doors. Metallic silver roof AND silver A/B/C pillars, crimson lower body, white '的士 TAXI' door lettering, green-and-white '5 SEATS' decal, illuminated white TAXI roof box, 15-inch dished silver hubcaps, wet road grime on lower rockers.",
      "shots": ["shot01", "shot04", "shot05", "shot06"]
    }
  ],
  "verbatim_text": [
    {
      "text": "海鮮酒家 / SEAFOOD RESTAURANT",
      "location": "Single physical location on far side of street above pharmacy (z ~ 5.0 m), strictly plumb vertical",
      "shots": ["shot01", "shot03", "shot04"],
      "easter_egg_override": "In Blender (post-Gold lock), replace 'SEAFOOD RESTAURANT' with 'JENEY LOBSTER SEAFOOD' — keep single-sided corroded steel rear."
    }
  ],
  "shots": [
    {
      "id": "shot01",
      "filename": "01_doorway_reveal.png",
      "group": "exterior",
      "frame": 540,
      "title": "Doorway Reveal",
      "camera_pose": "Eye level (1.55 m), 26.7 mm, standing just inside dim open threshold looking straight out across wet street",
      "description": "Narrow doorway framing on left/right revealing rainy street, passing hero vehicle at shallow front 3/4 angle, glowing shopfronts and cantilevered signage canopy.",
      "continuity_sources": [],
      "hero_asset_ids": ["hero_vehicle"],
      "starter_regions": [
        { "name": "hero_vehicle", "role": "hero" },
        { "name": "wet_road_foreground", "role": "hero" },
        { "name": "hero_signage", "role": "hero" },
        { "name": "doorway_frame", "role": "anchor" }
      ]
    }
  ],
  "holdout_frames": [612, 987, 1340],
  "modules": [
    { "name": "world", "owns": "Pure-Python coordinates, ground height field, timeline, shot frames (core/world.py)" },
    { "name": "home", "owns": "Static interior & exterior building shell, doors, windows, fixtures" },
    { "name": "ground", "owns": "Paving, kerbs, drains, asphalt, physical standing water & wet coats" },
    { "name": "buildings", "owns": "Opposite blocks, distant canyon skyline, facades, windows, ACs" },
    { "name": "signs", "owns": "3D bent-glass neon, lightboxes, steel trusses, cabling, verbatim signage" },
    { "name": "vehicles", "owns": "Hero vehicles, traffic animations, lamps, spray" },
    { "name": "props", "owns": "Street furniture, stalls, crates, interior furniture & small lived-in props" },
    { "name": "people", "owns": "Pedestrians, cloth-simulated garments, umbrellas, vendors" },
    { "name": "atmos", "owns": "Rain, volumetric steam/haze, wet droplets" },
    { "name": "body", "owns": "POV lower body (knees/trousers/boots), zero-slide planted gait" },
    { "name": "lights", "owns": "Physical practical/fixture lights, world sky, metering" },
    { "name": "post", "owns": "Linear EXR eye/film grade, halation, grain, H.264 BT.709 encode" }
  ],
  "locks": [
    {
      "id": "no_hands_no_handles",
      "title": "No POV Hands, Wrists, Sleeves, or Door Handles",
      "description": "Hands, wrists, forearms, sleeves, and door handles/levers never appear in any frame or reflection.",
      "forbidden_keywords": ["add pov hand", "show wrist", "add door handle", "add lever"],
      "protected_regions": [],
      "protected_files": []
    },
    {
      "id": "static_architecture",
      "title": "Physically Consistent Static Architecture",
      "description": "One permanent solid building and street layout across all frames with zero flown set pieces or per-shot proxy swaps.",
      "forbidden_keywords": ["add flown set piece", "add proxy board", "swap wall per shot"],
      "protected_regions": [],
      "protected_files": []
    },
    {
      "id": "physical_lighting_and_shaders",
      "title": "Physical Lights & Shaders Only",
      "description": "Zero ShaderNodeLightPath cheats, zero raytraced ShaderNodeAmbientOcclusion, zero script drivers, bounded material budget.",
      "forbidden_keywords": ["shadernodelightpath", "light path trick", "add driver", "shader ao"],
      "protected_regions": [],
      "protected_files": []
    }
  ],
  "audio": {
    "enabled": true,
    "style": "Spatialized 48 kHz stereo CC0/public-domain ambience + footstep/door/traffic foley leveled to -16 LUFS (-1.5 dBTP max)",
    "voiceover": "Optional Film Noir detective VO (gravelly low-register voice, concise moody beats) or null",
    "pronunciations": { "Jeney": "YEH-neh-ee (IPA: jˈɛnɛ iː)" }
  },
  "pipeline": {
    "gold_generator": {
      "provider": "codex",
      "model": "gpt-6.3-astra",
      "reasoning_effort": "medium",
      "target_resolution": "1664x936"
    },
    "builder": {
      "provider": "claudeAgent",
      "model": "claude-opus-5-6",
      "effort": "xhigh",
      "max_parallel": 4
    },
    "gate": {
      "visual_mean": 9.5,
      "worst_shot": 9.0,
      "technical_mean": 9.5,
      "open_p0": 0,
      "open_p1": 0,
      "consecutive_passes": 2
    },
    "render_policy": "Default to --fast hero stills for hill-climbing rounds; run full-sequence --gate motion proof only when Visual >= 9.50 AND Technical >= 9.50 (or on explicit owner request).",
    "gpu_policy": "Use all available GPUs for rendering; release GPU reservations immediately after GPU stages finish."
  }
}
```

---

## 2. Generated File Map

| Output File | Purpose & Downstream Consumer |
|---|---|
| `CONTRACT.md` | Authoritative human + agent team contract governing all builders, judges, and audits. |
| `core/world.py` | Pure-Python (`0 bpy`) single source of truth for resolution, FPS, shutter, lens, shot frames, holdouts, spatial bounds, and ground-height stub. |
| `fidelity/fidelity.yaml` | Direct config for **`visual-hill-climb`** (`domain`, `framing`, XHigh 3-family judge panel, gates, holdout frames). |
| `fidelity/locks.md` | Human/judge-readable list of locked creative & technical decisions (zero-deduction rules). |
| `fidelity/locks.json` | Machine-checked locks consumed by `visual-hill-climb/scripts/validate_findings.py`. |
| `fidelity/pairs.json` | Shot registry + starter semantic region names ready for `visual-hill-climb/scripts/fidelity_pack.py` once Gold PNGs and box coordinates are filled. |
| `fidelity/ledger.jsonl` | Empty append-only round telemetry ledger for oscillation & plateau tracking. |
| `fidelity/kickoff_spec.json` | Archived validated spec for provenance and re-scaffolding. |
| `docs/references/GOLD_BRIEF.md` | Self-contained Step 2 `GPT-6.3-Astra` delegation brief (shared preamble + hero-asset blocks + multi-view conditioning order + per-shot prompts + QA checklist). |
