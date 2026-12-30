#!/usr/bin/env python3
"""Deterministic Step 1 project scaffolder & Step 2 Gold Reference brief generator.

Reads a validated `kickoff_spec.json` (produced from the 4-round visual-project-kickoff
interview) and emits:
  - CONTRACT.md
  - core/world.py (for blender/video/spatial projects, AST syntax-checked)
  - fidelity/fidelity.yaml   (visual-hill-climb config)
  - fidelity/locks.md        (human & judge lock rules)
  - fidelity/locks.json      (machine-checked by visual-hill-climb/scripts/validate_findings.py)
  - fidelity/pairs.json      (shot registry for visual-hill-climb/scripts/fidelity_pack.py)
  - fidelity/ledger.jsonl    (empty append-only round telemetry ledger)
  - fidelity/kickoff_spec.json (archived source spec)
  - docs/references/GOLD_BRIEF.md (self-contained Step 2 GPT-6.3-Astra delegation prompt)

Zero third-party dependencies (Python 3 stdlib only).

Usage:
  init_project.py --example
  init_project.py --validate kickoff_spec.json
  init_project.py kickoff_spec.json --out /path/to/project [--force]
"""
import argparse
import ast
import json
import math
import os
import re
import sys
from collections import deque
from pathlib import Path

VALID_DOMAINS = {"blender", "video", "ui", "photo-grade"}
VALID_FRAMINGS = {"exact", "warpable", "equivalent"}
VALID_ROLES = {"hero", "secondary", "anchor", "background"}


def example_spec():
    return {
        "project": {
            "slug": "shizuoka-rain-platform",
            "title": "Shizuoka Night Train Platform POV",
            "premise": (
                "One unbroken 60-second first-person walk from a dim 1980s wooden station waiting room "
                "out onto a rain-soaked rural Japanese commuter platform as a local train arrives and departs."
            ),
            "domain": "blender",
            "framing": "equivalent",
            "seed_reference": None,
        },
        "deliverable": {
            "width": 1920,
            "height": 1080,
            "aspect_label": "16:9 widescreen",
            "fps": 30,
            "frames": 1800,
            "shutter": 0.36,
            "engine": "Blender 5.3.1 Cycles (OptiX GPU + OIDN)",
            "color_pipeline": "Scene-linear Rec.709 half-float EXR -> optical eye/film post-grade -> H.264 High BT.709",
            "still_mode": False,
        },
        "camera": {
            "grammar": "Strict first-person continuous POV (EYE camera only, single unbroken take, zero cutaways)",
            "focal_mm": 28.0,
            "sensor_mm": 36.0,
            "eye_height_seated_m": 1.22,
            "eye_height_standing_m": 1.58,
            "blinks": True,
            "visible_pov_body": (
                "Lower legs, knees, dark wool trousers, and wet leather boots only when seated or looking down; "
                "ZERO hands, wrists, forearms, sleeves, or door handles ever in frame."
            ),
        },
        "aesthetic": {
            "location_era": "Rural Shizuoka Prefecture commuter rail station, Japan, circa 1988",
            "time_weather": "Humid late autumn evening in steady fine rain",
            "medium_look": (
                "Unstaged candid 35mm documentary color negative photography, natural fine grain, "
                "deep neutral shadows, restrained local halation around fluorescent and incandescent bulbs"
            ),
            "palette": (
                "Warm 2700 K waiting-room tungsten and worn hinoki timber indoors; cool-greenish station "
                "fluorescent tubes, warm incandescent platform globes, damp slate concrete, muted teal steel, "
                "and crimson tail-lamp reflections outdoors; neutral darks"
            ),
            "never_list": [
                "No anime/cel-shaded styling or neon cyberpunk magenta/cyan color cast",
                "No clean archviz polish, pristine paint, or plastic speculars",
                "No blown digital HDR bloom or video-game look",
                "No AI gibberish Japanese characters or invented kanji",
                "No visible POV hands, arms, wrists, camera, or reflections of them",
                "No captions, borders, watermarks, logos, or split-screen collages",
            ],
            "surface_cues": [
                "Rough wet brushed concrete platform slabs with chipped expansion joints, moss staining, and worn yellow Braille tactile strip",
                "Rain-darkened ballast gravel, creosote wooden sleepers, and oil-sheened steel rails",
                "Weathered painted cedar siding, rust-streaked corrugated iron canopy roof, and fogged aluminum sliding doors",
            ],
            "life_and_atmosphere": (
                "Quiet late-evening mood: 3-4 distant commuters in dark coats under clear vinyl umbrellas "
                "(faces and hands naturally occluded), steady diagonal backlit rain streaks, fine mist over hillside pines."
            ),
        },
        "spatial": {
            "units": "metres, Z-up",
            "origin_description": (
                "Waiting-room sliding door threshold center, waiting-room floor z=0.05 m above platform, "
                "+Y outward toward the tracks, -Y into waiting room, +X right along platform"
            ),
            "hall_z": 0.05,
            "road_z": -1.10,
            "key_dimensions": {
                "platform_edge_y": 3.60,
                "track_center_y": 5.15,
                "far_platform_y": 8.40,
                "platform_x_min": -28.0,
                "platform_x_max": 64.0,
                "draw_distance_m": 240.0,
            },
            "static_architecture": True,
        },
        "hero_assets": [
            {
                "id": "commuter_train",
                "name": "1980s JNR 113-Series Shonan-Livery Commuter Train",
                "prompt_block": (
                    "Weathered late-1980s boxy Japanese 113-series commuter railcar in classic dark forest-green "
                    "and muted pumpkin-orange Shonan livery, recessed twin sealed-beam headlamps, brushed steel "
                    "sliding passenger doors, warm fluorescent cabin interior seen through rain-streaked glass, "
                    "heavy bogie grime and brake dust along the lower skirt."
                ),
                "shots": ["shot01", "shot04", "shot05"],
            },
            {
                "id": "vending_kiosk",
                "name": "Weathered 1980s Hot-Canned-Coffee Vending Machine",
                "prompt_block": (
                    "Aged cream-and-rust steel 1980s Japanese beverage vending machine tucked under the platform "
                    "canopy eaves, softly glowing warm-white upper display window with rows of small muted tins "
                    "(no real brand logos), scuffed steel kickplate, damp condensation on glass."
                ),
                "shots": ["shot01", "shot04", "shot06"],
            },
        ],
        "verbatim_text": [
            {
                "text": "静岡方面 / SHIZUOKA",
                "location": "Single hanging white-and-navy enamel platform signboard centered above Track 1 at x=+2.5 m, z=3.1 m",
                "shots": ["shot01", "shot03", "shot04"],
                "easter_egg_override": None,
            },
            {
                "text": "1番線",
                "location": "Small weathered metal track-number plaque bolted to canopy column at x=-1.2 m, z=2.4 m",
                "shots": ["shot01", "shot06"],
                "easter_egg_override": None,
            },
        ],
        "shots": [
            {
                "id": "i01",
                "filename": "01_waiting_room_seated.png",
                "group": "interior",
                "frame": 75,
                "title": "Waiting Room Seated",
                "camera_pose": "Seated eye height (1.22 m), 28 mm, looking across worn wooden bench toward rain-beaded sliding door",
                "description": (
                    "Dimly lit 1980s wooden station waiting room at night: warm overhead bare bulb in enamel shade, "
                    "scuffed timber bench, aged timetable board on plaster wall, rain-streaked aluminum-framed glass "
                    "sliding door ahead diffusing cool platform fluorescent light."
                ),
                "continuity_sources": [],
                "hero_asset_ids": [],
                "starter_regions": [
                    {"name": "sliding_door_glass", "role": "hero"},
                    {"name": "wooden_bench_floor", "role": "hero"},
                    {"name": "wall_timetable", "role": "secondary"},
                ],
            },
            {
                "id": "shot01",
                "filename": "02_threshold_reveal.png",
                "group": "exterior",
                "frame": 480,
                "title": "Platform Threshold Reveal",
                "camera_pose": "Standing eye height (1.58 m), 28 mm, stepping through open aluminum sliding door onto wet concrete platform",
                "description": (
                    "Narrow wooden door jamb framing left and right; wet concrete platform stretching toward tracks, "
                    "hanging enamel signboard '静岡方面 / SHIZUOKA' and column plaque '1番線', glowing 1980s vending "
                    "machine tucked on right, approaching 113-series train headlights cutting through rain on left."
                ),
                "continuity_sources": ["i01"],
                "hero_asset_ids": ["commuter_train", "vending_kiosk"],
                "starter_regions": [
                    {"name": "wet_platform_concrete", "role": "hero"},
                    {"name": "platform_signboard", "role": "hero"},
                    {"name": "train_front_approach", "role": "hero"},
                    {"name": "door_jamb_frame", "role": "anchor"},
                ],
            },
            {
                "id": "shot02",
                "filename": "03_platform_feet_lookdown.png",
                "group": "exterior",
                "frame": 720,
                "title": "Platform Tactile & Boots Look-Down",
                "camera_pose": "Standing eye height (1.58 m), 28 mm, looking straight down at boots beside yellow tactile strip",
                "description": (
                    "Two dark wool trouser cuffs and wet scuffed dark leather boots planted at bottom center on rough "
                    "wet brushed concrete platform slabs right behind a weathered yellow Braille tactile block strip; "
                    "top third shows wet white safety line, raindrop rings, and dark gravel ballast below platform lip."
                ),
                "continuity_sources": ["shot01"],
                "hero_asset_ids": [],
                "starter_regions": [
                    {"name": "trousers_and_boots", "role": "hero"},
                    {"name": "yellow_tactile_strip", "role": "hero"},
                    {"name": "wet_concrete_edge", "role": "hero"},
                ],
            },
            {
                "id": "shot03",
                "filename": "04_canopy_rain_lookup.png",
                "group": "exterior",
                "frame": 900,
                "title": "Canopy Eaves & Rain Look-Up",
                "camera_pose": "Standing eye height (1.58 m), 28 mm, pitched steeply upward (+65 deg) under corrugated platform roof edge",
                "description": (
                    "Rust-streaked corrugated iron canopy roof, damp steel roof trusses, bare fluorescent fixture tubes "
                    "catching rain streaks, enamel '静岡方面 / SHIZUOKA' sign edge, overhead catenary wires silhouetted "
                    "against misty dark cedar hillside and night sky."
                ),
                "continuity_sources": ["shot01"],
                "hero_asset_ids": [],
                "starter_regions": [
                    {"name": "corrugated_canopy_truss", "role": "hero"},
                    {"name": "fluorescent_fixture_rain", "role": "hero"},
                    {"name": "misty_night_sky", "role": "anchor"},
                ],
            },
            {
                "id": "shot04",
                "filename": "05_platform_panorama_train.png",
                "group": "exterior",
                "frame": 1080,
                "title": "Platform Panorama & Stopping Train",
                "camera_pose": "Standing eye height (1.58 m), 28 mm, looking across platform and tracks",
                "description": (
                    "Side-profile 113-series commuter railcar paused at Track 1 across wet concrete and yellow tactile "
                    "line, warm lit carriage windows reflecting in puddles, 2 distant umbrella commuters boarding, "
                    "hanging '静岡方面 / SHIZUOKA' sign above, mist-veiled hillside pines beyond far platform."
                ),
                "continuity_sources": ["shot01"],
                "hero_asset_ids": ["commuter_train", "vending_kiosk"],
                "starter_regions": [
                    {"name": "train_side_profile", "role": "hero"},
                    {"name": "platform_puddle_reflection", "role": "hero"},
                    {"name": "far_hillside_mist", "role": "secondary"},
                ],
            },
            {
                "id": "shot05",
                "filename": "06_track_corridor_departure.png",
                "group": "exterior",
                "frame": 1200,
                "title": "Track Corridor Departure",
                "camera_pose": "Standing eye height (1.58 m), 28 mm, looking straight down the length of the platform and twin tracks",
                "description": (
                    "Deep receding vanishing point along wet concrete platform, glowing red rear tail lamps of the "
                    "departing 113-series train casting twin crimson streaks down wet steel rails and puddles, "
                    "overhead catenary gantries fading into rainy mist."
                ),
                "continuity_sources": ["shot04"],
                "hero_asset_ids": ["commuter_train"],
                "starter_regions": [
                    {"name": "departing_train_taillamps", "role": "hero"},
                    {"name": "wet_rails_ballast", "role": "hero"},
                    {"name": "receding_canopy_corridor", "role": "secondary"},
                ],
            },
            {
                "id": "shot06",
                "filename": "07_waiting_room_lookback.png",
                "group": "exterior",
                "frame": 1350,
                "title": "Waiting Room Look-Back",
                "camera_pose": "Standing eye height (1.58 m), 28 mm, turning back obliquely toward open waiting-room entrance",
                "description": (
                    "Weathered cedar-sided station building facade, open aluminum glass sliding door revealing warm "
                    "2700 K tungsten waiting-room interior from shot 01, column plaque '1番線', glowing 1980s vending "
                    "machine tucked beside entrance, rain dripping from canopy eaves onto rough wet concrete."
                ),
                "continuity_sources": ["i01", "shot01"],
                "hero_asset_ids": ["vending_kiosk"],
                "starter_regions": [
                    {"name": "station_facade_doorway", "role": "hero"},
                    {"name": "vending_kiosk_glow", "role": "hero"},
                    {"name": "foreground_wet_concrete", "role": "anchor"},
                ],
            },
        ],
        "holdout_frames": [610, 995, 1490],
        "modules": [
            {"name": "world", "owns": "Pure-Python coordinates, height fields, timeline, shot beats (core/world.py)"},
            {"name": "station", "owns": "Static waiting-room interior & exterior shell, sliding door, canopy, eaves"},
            {"name": "platform", "owns": "Wet brushed concrete slabs, yellow Braille tactile strip, kerbs, ballast, steel rails"},
            {"name": "train", "owns": "Hero 113-series railcar, interior seats/lighting, headlamps, tail lamps, motion curve"},
            {"name": "props", "owns": "Vending machine, timber benches, timetable, signage, enamel plaques, catenary gantries"},
            {"name": "people", "owns": "Distant umbrella commuters with cloth coats (faces/hands occluded)"},
            {"name": "atmos", "owns": "Physical backlit rain streaks, hillside mist, wet surface droplets"},
            {"name": "body", "owns": "POV lower body (knees/trousers/boots), zero-slide planted gait"},
            {"name": "lights", "owns": "Physical practical station lights, world night sky, metering"},
            {"name": "post", "owns": "Linear EXR optical eye/film grade, halation, grain, H.264 BT.709 encode"},
        ],
        "locks": [
            {
                "id": "no_hands_no_handles",
                "title": "Zero POV Hands, Wrists, Sleeves, or Door Handles",
                "description": "Hands, wrists, forearms, sleeves, and moving door handles never enter frame or glass reflections.",
                "forbidden_keywords": ["add pov hand", "show wrist", "add hand on door", "add door handle"],
                "protected_regions": [],
                "protected_files": [],
            },
            {
                "id": "static_station_architecture",
                "title": "Physically Consistent Static Architecture",
                "description": "One permanent solid waiting room, sliding door, canopy, and platform across all frames with zero flown set pieces or per-shot swaps.",
                "forbidden_keywords": ["add flown set piece", "add proxy wall", "swap wall per shot"],
                "protected_regions": [],
                "protected_files": [],
            },
            {
                "id": "physical_lighting_and_shaders",
                "title": "Physical Lights & Shaders Only",
                "description": "Zero ShaderNodeLightPath cheats, zero raytraced ShaderNodeAmbientOcclusion, zero script drivers, bounded material budget.",
                "forbidden_keywords": ["shadernodelightpath", "light path trick", "add driver", "shader ao"],
                "protected_regions": [],
                "protected_files": [],
            },
            {
                "id": "cinema_walking_motion_blur",
                "title": "Physically Accurate Cinema Walking Motion Blur",
                "description": "Continuous camera kinematics with SHUTTER=0.36 naturally introduce peripheral motion blur on walking frames vs static Gold references; never penalize or disable shutter blur.",
                "forbidden_keywords": ["disable motion blur", "reduce shutter", "add pause while walking"],
                "protected_regions": [],
                "protected_files": [],
            },
        ],
        "audio": {
            "enabled": True,
            "style": "Spatialized 48 kHz 24-bit stereo CC0/public-domain ambience (real rain on corrugated metal, rail hum, commuter train approach/brake/departure, footsteps, sliding door) leveled to -16 LUFS (-1.5 dBTP max)",
            "voiceover": None,
            "pronunciations": {},
        },
        "pipeline": {
            "gold_generator": {
                "provider": "codex",
                "model": "gpt-6.3-astra",
                "reasoning_effort": "medium",
                "target_resolution": "1664x936",
            },
            "builder": {
                "provider": "claudeAgent",
                "model": "claude-opus-5-6",
                "effort": "xhigh",
                "max_parallel": 4,
            },
            "gate": {
                "visual_mean": 9.5,
                "worst_shot": 9.0,
                "technical_mean": 9.5,
                "open_p0": 0,
                "open_p1": 0,
                "consecutive_passes": 2,
            },
            "render_policy": (
                "Default to --fast hero stills for hill-climbing rounds; run full-sequence --gate "
                "motion proof only when Visual >= 9.50 AND Technical >= 9.50 (or on explicit owner request)."
            ),
            "gpu_policy": "Reserve and utilize all available GPUs for rendering; release GPU reservations immediately after GPU stages finish.",
        },
    }


def topo_sort_shots(shots):
    """Return shots in topological generation order based on continuity_sources."""
    by_id = {s["id"]: s for s in shots}
    indeg = {s["id"]: 0 for s in shots}
    children = {s["id"]: [] for s in shots}
    for s in shots:
        for src in s.get("continuity_sources") or []:
            if src in by_id:
                indeg[s["id"]] += 1
                children[src].append(s["id"])
    # Preserve input order among ready nodes
    order_idx = {s["id"]: i for i, s in enumerate(shots)}
    ready = deque(sorted([sid for sid, d in indeg.items() if d == 0], key=lambda x: order_idx[x]))
    ordered = []
    while ready:
        cur = ready.popleft()
        ordered.append(by_id[cur])
        newly_ready = []
        for ch in children[cur]:
            indeg[ch] -= 1
            if indeg[ch] == 0:
                newly_ready.append(ch)
        for ch in sorted(newly_ready, key=lambda x: order_idx[x]):
            ready.append(ch)
    if len(ordered) != len(shots):
        return None  # cycle
    return ordered


def validate_spec(spec):
    errors = []
    warnings = []

    if not isinstance(spec, dict):
        return ["Top-level kickoff_spec must be a JSON object."], warnings

    for section in ("project", "deliverable", "camera", "aesthetic", "shots"):
        if section not in spec:
            errors.append(f"Missing required top-level section: '{section}'")
    if errors:
        return errors, warnings

    proj = spec["project"]
    for k in ("slug", "title", "premise", "domain", "framing"):
        if not proj.get(k):
            errors.append(f"project.{k} is required and must be non-empty.")
    if proj.get("slug") and not re.match(r"^[a-z0-9][a-z0-9_-]*$", str(proj["slug"])):
        errors.append(f"project.slug '{proj['slug']}' must be lowercase alphanumeric with hyphens/underscores.")
    if proj.get("domain") and proj["domain"] not in VALID_DOMAINS:
        errors.append(f"project.domain '{proj['domain']}' must be one of {sorted(VALID_DOMAINS)}.")
    if proj.get("framing") and proj["framing"] not in VALID_FRAMINGS:
        errors.append(f"project.framing '{proj['framing']}' must be one of {sorted(VALID_FRAMINGS)}.")

    deliv = spec["deliverable"]
    for k in ("width", "height"):
        if not isinstance(deliv.get(k), int) or deliv[k] <= 0:
            errors.append(f"deliverable.{k} must be a positive integer.")
    if not deliv.get("still_mode", False):
        if not isinstance(deliv.get("fps"), (int, float)) or deliv["fps"] <= 0:
            errors.append("deliverable.fps must be positive when still_mode is false.")
        if not isinstance(deliv.get("frames"), int) or deliv["frames"] <= 0:
            errors.append("deliverable.frames must be a positive integer when still_mode is false.")

    aes = spec["aesthetic"]
    for k in ("location_era", "medium_look", "palette"):
        if not aes.get(k):
            errors.append(f"aesthetic.{k} is required.")
    never_list = aes.get("never_list") or []
    if len(never_list) < 3:
        warnings.append("aesthetic.never_list has < 3 entries; add explicit anti-cliche guardrails to prevent AI style drift.")

    hero_ids = set()
    for ha in spec.get("hero_assets") or []:
        hid = ha.get("id")
        if not hid:
            errors.append("Every entry in hero_assets requires an 'id'.")
        elif hid in hero_ids:
            errors.append(f"Duplicate hero_assets id: '{hid}'.")
        else:
            hero_ids.add(hid)
        if not ha.get("prompt_block"):
            errors.append(f"hero_assets['{hid}'] requires a non-empty 'prompt_block'.")

    shots = spec.get("shots") or []
    if not isinstance(shots, list) or len(shots) == 0:
        errors.append("shots must be a non-empty list.")
    shot_ids = set()
    shot_files = set()
    shot_frames = set()
    for i, s in enumerate(shots):
        sid = s.get("id")
        if not sid:
            errors.append(f"shots[{i}] is missing 'id'.")
            continue
        if sid in shot_ids:
            errors.append(f"Duplicate shot id: '{sid}'.")
        shot_ids.add(sid)

        fn = s.get("filename")
        if not fn:
            errors.append(f"Shot '{sid}' is missing 'filename'.")
        elif fn in shot_files:
            errors.append(f"Duplicate shot filename: '{fn}'.")
        else:
            shot_files.add(fn)

        if not s.get("description"):
            errors.append(f"Shot '{sid}' is missing 'description'.")
        if not s.get("camera_pose"):
            warnings.append(f"Shot '{sid}' has no camera_pose; add lens/height/angle for consistent Gold generation.")

        fr = s.get("frame")
        if fr is not None:
            if not isinstance(fr, int) or fr < 1:
                errors.append(f"Shot '{sid}' frame must be a positive integer or null.")
            else:
                if deliv.get("frames") and fr > deliv["frames"]:
                    errors.append(f"Shot '{sid}' frame {fr} exceeds deliverable.frames ({deliv['frames']}).")
                shot_frames.add(fr)

        for reg in s.get("starter_regions") or []:
            if not reg.get("name"):
                errors.append(f"Shot '{sid}' has a starter_region missing 'name'.")
            role = reg.get("role", "hero")
            if role not in VALID_ROLES:
                errors.append(f"Shot '{sid}' region '{reg.get('name')}' has invalid role '{role}'.")

    # Cross-reference checks
    for s in shots:
        sid = s.get("id", "<unknown>")
        for src in s.get("continuity_sources") or []:
            if src not in shot_ids:
                errors.append(f"Shot '{sid}' continuity_source '{src}' does not exist in shots.")
            if src == sid:
                errors.append(f"Shot '{sid}' cannot list itself in continuity_sources.")
        for hid in s.get("hero_asset_ids") or []:
            if hid not in hero_ids:
                errors.append(f"Shot '{sid}' references unknown hero_asset_id '{hid}'.")

    if not errors and topo_sort_shots(shots) is None:
        errors.append("Circular dependency detected in shots[].continuity_sources.")

    for hf in spec.get("holdout_frames") or []:
        if hf in shot_frames:
            warnings.append(f"Holdout frame {hf} matches a hero shot frame; pick unseen frames for true holdouts.")

    lock_ids = set()
    for lk in spec.get("locks") or []:
        lid = lk.get("id")
        if not lid:
            errors.append("Every entry in locks requires an 'id'.")
        elif lid in lock_ids:
            errors.append(f"Duplicate lock id: '{lid}'.")
        else:
            lock_ids.add(lid)
        if not lk.get("description"):
            errors.append(f"Lock '{lid}' requires a non-empty 'description'.")

    return errors, warnings


def contact_grid(n):
    if n <= 1:
        return 1, 1
    if n <= 2:
        return 2, 1
    if n <= 4:
        return 2, 2
    if n <= 6:
        return 3, 2
    if n <= 8:
        return 4, 2
    if n <= 9:
        return 3, 3
    cols = 4
    rows = math.ceil(n / cols)
    return cols, rows


def render_contract(spec):
    proj = spec["project"]
    deliv = spec["deliverable"]
    cam = spec["camera"]
    aes = spec["aesthetic"]
    spatial = spec.get("spatial") or {}
    shots = spec["shots"]
    modules = spec.get("modules") or []
    locks = spec.get("locks") or []
    audio = spec.get("audio") or {}
    pipe = spec.get("pipeline") or {}
    gate = pipe.get("gate") or {}

    if deliv.get("still_mode"):
        fmt_line = (
            f"{len(shots)} hero stills (`{deliv['width']}×{deliv['height']}`, "
            f"{deliv.get('aspect_label', '16:9')}), {deliv.get('engine', 'Blender Cycles')}."
        )
    else:
        dur = deliv["frames"] / float(deliv["fps"])
        fmt_line = (
            f"{dur:.1f}-second sequence (`{deliv['width']}×{deliv['height']}`, "
            f"`{deliv['fps']} fps`, `{deliv['frames']}` frames, shutter `{deliv.get('shutter', 0.36)}`), "
            f"{deliv.get('engine', 'Blender Cycles')}."
        )

    lines = [
        f"# {proj['title']} — Team Contract",
        "",
        "## 1. Deliverable & Premise",
        f"- **Project Slug:** `{proj['slug']}` (`domain: {proj['domain']}`, `framing: {proj['framing']}`)",
        f"- **Format:** {fmt_line}",
        f"- **Color Pipeline:** {deliv.get('color_pipeline', 'Scene-linear Rec.709 EXR -> optical post-grade -> BT.709')}",
    ]
    if proj.get("seed_reference"):
        lines.append(f"- **Seed Inspiration:** `{proj['seed_reference']}`")
    lines += [
        "",
        proj["premise"],
        "",
        "## 2. Aesthetic Bar & Anti-Cliché Guardrails",
        f"- **Location & Era:** {aes['location_era']}",
    ]
    if aes.get("time_weather"):
        lines.append(f"- **Time & Weather:** {aes['time_weather']}")
    lines += [
        f"- **Photographic Medium:** {aes['medium_look']}",
        f"- **Color & Light Palette:** {aes['palette']}",
    ]
    if aes.get("life_and_atmosphere"):
        lines.append(f"- **Life & Atmosphere:** {aes['life_and_atmosphere']}")
    if aes.get("surface_cues"):
        lines.append("- **Surface & Wear Cues:**")
        for cue in aes["surface_cues"]:
            lines.append(f"  - {cue}")
    if aes.get("never_list"):
        lines.append("- **Hard Anti-Cliché Rules (NEVER):**")
        for item in aes["never_list"]:
            lines.append(f"  - {item}")

    lines += [
        "",
        "## 3. Camera Grammar & Hard Invariants",
        f"- **Camera Grammar:** {cam.get('grammar', 'Locked camera list')}",
        f"- **Optics:** `{cam.get('focal_mm', 28.0)} mm` lens on `{cam.get('sensor_mm', 36.0)} mm` sensor",
    ]
    if cam.get("eye_height_standing_m") is not None:
        lines.append(
            f"- **Eye Heights:** seated `{cam.get('eye_height_seated_m', 1.25)} m`, "
            f"standing `{cam['eye_height_standing_m']} m`, physiological blinks=`{bool(cam.get('blinks', False))}`"
        )
    if cam.get("visible_pov_body"):
        lines.append(f"- **POV Body Rule:** {cam['visible_pov_body']}")
    if locks:
        lines.append("")
        lines.append("### Locked Project Invariants (Mirrored in `fidelity/locks.md` & `fidelity/locks.json`)")
        for i, lk in enumerate(locks, 1):
            lines.append(f"{i}. **{lk.get('title', lk['id'])} (`{lk['id']}`):** {lk['description']}")

    if spatial:
        lines += [
            "",
            "## 4. Single Source of Truth Spatial System (`core/world.py`)",
            f"- **Units:** {spatial.get('units', 'metres, Z-up')}",
            f"- **Origin & Axes:** {spatial.get('origin_description', 'World origin (0,0,0)')}",
            f"- **Static Architecture Rule:** `{'ENFORCED (zero flown set-piece swaps across all frames)' if spatial.get('static_architecture', True) else 'Flexible'}`",
            "- Always import `core/world.py` — **never hardcode coordinates, shot frames, or lens numbers in modules.**",
        ]
        if spatial.get("key_dimensions"):
            lines.append("- **Key Dimensions:** " + ", ".join(f"`{k}={v}`" for k, v in spatial["key_dimensions"].items()))

    lines += [
        "",
        "## 5. Hero Shots & Continuity Map",
        "",
        "| Shot ID | File (`docs/references/gold/`) | Group | Frame | Camera Pose | Continuity Inputs |",
        "| :--- | :--- | :--- | :---: | :--- | :--- |",
    ]
    for s in shots:
        fr = str(s["frame"]) if s.get("frame") is not None else "still"
        cont = ", ".join(f"`{c}`" for c in (s.get("continuity_sources") or [])) or "*(anchor)*"
        lines.append(
            f"| `{s['id']}` | `{s['filename']}` | {s.get('group', 'main')} | {fr} | "
            f"{s.get('camera_pose', 'TBD')} | {cont} |"
        )
    if spec.get("holdout_frames"):
        lines.append("")
        lines.append(f"- **Holdout Frames (anti-overfitting, hidden from Phase 4 implementers):** `{spec['holdout_frames']}`")

    if spec.get("verbatim_text"):
        lines += [
            "",
            "## 6. Verbatim Text, Signage & Easter Eggs",
            "",
            "| Text | Single Physical Location | Visible Shots | Post-Gold Easter Egg Lock |",
            "| :--- | :--- | :--- | :--- |",
        ]
        for vt in spec["verbatim_text"]:
            s_list = ", ".join(f"`{x}`" for x in (vt.get("shots") or []))
            ee = vt.get("easter_egg_override") or "—"
            lines.append(f"| `{vt['text']}` | {vt.get('location', 'TBD')} | {s_list} | {ee} |")

    if modules:
        lines += [
            "",
            "## 7. Disjoint Module Ownership",
            "",
            "| Module | Owns |",
            "| :--- | :--- |",
        ]
        for m in modules:
            lines.append(f"| `{m['name']}` | {m['owns']} |")

    lines += [
        "",
        "## 8. Audio & Voiceover",
    ]
    if audio.get("enabled"):
        lines.append(f"- **Soundscape:** {audio.get('style', '48 kHz stereo CC0/public-domain ambience + foley leveled to -16 LUFS')}")
        if audio.get("voiceover"):
            lines.append(f"- **Voiceover:** {audio['voiceover']}")
        if audio.get("pronunciations"):
            lines.append("- **Locked Pronunciations:** " + ", ".join(f"`{k}` → {v}" for k, v in audio["pronunciations"].items()))
    else:
        lines.append("- Silent visual deliverable (no audio track).")

    lines += [
        "",
        "## 9. De-Risking, Quality Gate & Render Policy",
        "1. **Early De-Risking First:** Verify engine binary, GPU/OptiX/OIDN, linear EXR I/O, and a fast greybox render across all hero shot frames *before* heavy modeling or long sequence renders.",
        "2. **Gold Reference First:** Lock `docs/references/gold/` via `docs/references/GOLD_BRIEF.md` before starting Round 0.",
        f"3. **Release Gate (`visual-hill-climb`):** Visual mean `>= {gate.get('visual_mean', 9.5)}`, Worst shot `>= {gate.get('worst_shot', 9.0)}`, Technical Architecture `>= {gate.get('technical_mean', 9.5)}`, `0` open P0s, `0` open P1s, `{gate.get('consecutive_passes', 2)}` consecutive passes + blind order-swapped A/B acceptance.",
        f"4. **Render Policy:** {pipe.get('render_policy', 'Use --fast hero stills for iteration; full --gate sequence only at release candidate.')}",
        f"5. **GPU Policy:** {pipe.get('gpu_policy', 'Release GPU reservations immediately after GPU stages finish.')}",
        "",
    ]
    return "\n".join(lines)


def render_world_py(spec):
    proj = spec["project"]
    deliv = spec["deliverable"]
    cam = spec["camera"]
    spatial = spec.get("spatial") or {}
    shots = spec["shots"]

    hero_frames = tuple(s["frame"] for s in shots if s.get("frame") is not None)
    shot_map = {s["id"]: s.get("frame") for s in shots}
    holdouts = tuple(spec.get("holdout_frames") or ())
    key_dims = spatial.get("key_dimensions") or {}

    lines = [
        f'"""Single source of truth for {proj["title"]} (pure Python, zero bpy).',
        "",
        f"Units: {spatial.get('units', 'metres, Z-up')}.",
        f"Origin: {spatial.get('origin_description', 'World origin (0, 0, 0)')}.",
        '"""',
        "import math",
        "",
        f"PROJECT_SLUG = {proj['slug']!r}",
        f"RES = ({deliv['width']}, {deliv['height']})",
        f"FPS = {deliv.get('fps', 30)}",
        f"FRAMES = {deliv.get('frames', 1)}",
        f"SHUTTER = {deliv.get('shutter', 0.36)!r}",
        f"FOCAL = {cam.get('focal_mm', 28.0)!r}",
        f"SENSOR = {cam.get('sensor_mm', 36.0)!r}",
        "FPX = FOCAL / SENSOR",
        "",
        f"EYE_Z_SEATED = {cam.get('eye_height_seated_m', 1.25)!r}",
        f"EYE_Z_STANDING = {cam.get('eye_height_standing_m', 1.55)!r}",
        f"HALL_Z = {spatial.get('hall_z', 0.0)!r}",
        f"ROAD_Z = {spatial.get('road_z', 0.0)!r}",
        "",
        f"SHOT_FRAMES = {shot_map!r}",
        f"HERO_FRAMES = {hero_frames!r}",
        f"HOLDOUT_FRAMES = {holdouts!r}",
        "",
        f"KEY_DIMENSIONS = {key_dims!r}",
        "",
        "",
        "def ground_z(x: float, y: float) -> float:",
        '    """Shared ground elevation function z(x, y) in metres. Refine before placing grounded assets."""',
        "    if y <= 0.0:",
        "        return HALL_Z",
        "    return 0.0",
        "",
        "",
        "def surface_kind(x: float, y: float) -> str:",
        '    """Surface category at (x, y) for foley audio and foot/prop contact."""',
        "    if y <= 0.0:",
        '        return "interior"',
        '    return "exterior"',
        "",
    ]
    code = "\n".join(lines)
    ast.parse(code)  # verify valid Python syntax
    return code


def render_fidelity_yaml(spec):
    proj = spec["project"]
    pipe = spec.get("pipeline") or {}
    gate = pipe.get("gate") or {}
    builder = pipe.get("builder") or {}
    holdouts = spec.get("holdout_frames") or []

    lines = [
        f"# visual-hill-climb configuration for {proj['title']}",
        f"project: {proj['slug']}",
        f"domain: {proj['domain']}                  # blender | video | ui | photo-grade",
        f"framing: {proj['framing']}              # exact (Tier A) | warpable (Tier B) | equivalent (Tier C)",
        "",
        "pairs: fidelity/pairs.json       # Gold/Render pairs + shared verified region atlas",
        "locks: fidelity/locks.json       # Machine-checked invariants & canonical conflict rulings",
        "ledger: fidelity/ledger.jsonl    # Append-only round history for oscillation & plateau detection",
        "",
        "gate:",
        f"  visual_mean: {gate.get('visual_mean', 9.5)}",
        f"  worst_shot: {gate.get('worst_shot', 9.0)}                # Primary acceptance gate (never gate on mean alone)",
        f"  technical_mean: {gate.get('technical_mean', 9.5)}",
        f"  open_p0: {gate.get('open_p0', 0)}",
        f"  open_p1: {gate.get('open_p1', 0)}",
        f"  consecutive_passes: {gate.get('consecutive_passes', 2)}",
        "",
        "roles:",
        "  # Routine Phase 1-2 loop (lean 2-family, effort-matched XHigh)",
        "  judges:",
        "    - { provider: antigravity, model: gemini-4-neon, options: { thought_level: xhigh } }",
        "    - { provider: claudeAgent, model: claude-opus-5-6, options: { effort: xhigh } }",
        "  cross_reviewers:",
        "    - { provider: claudeAgent, model: claude-opus-5-6, options: { effort: xhigh } }",
        "    - { provider: antigravity, model: gemini-4-neon, options: { thought_level: xhigh } }",
        "  # Phase 5b Blind Order-Swapped A/B & Milestone / Gate Rounds (odd-numbered 3-family panel, all XHigh)",
        "  ab_comparators:",
        "    - { provider: antigravity, model: gemini-4-neon, options: { thought_level: xhigh } }",
        "    - { provider: claudeAgent, model: claude-opus-5-6, options: { effort: xhigh } }",
        "    - { provider: codex, model: gpt-6.3-astra, options: { reasoningEffort: xhigh } }",
        "  milestone_signoff:",
        "    - { provider: codex, model: gpt-6.3-astra, options: { reasoningEffort: xhigh } }",
        "    - { provider: claudeAgent, model: claude-opus-5-6, options: { effort: xhigh } }",
        "    - { provider: antigravity, model: gemini-4-neon, options: { thought_level: xhigh } }",
        "  implementers:",
        f"    provider: {builder.get('provider', 'claudeAgent')}",
        f"    model: {builder.get('model', 'claude-opus-5-6')}",
        f"    options: {{ effort: {builder.get('effort', 'xhigh')} }}",
        f"    max_parallel: {builder.get('max_parallel', 4)}",
        "",
        "sharding:",
        "  shots_per_judge: 2",
        "  max_p2_per_shot: 5             # Soft budget for P2 polish noise only; P0 & P1 are NEVER capped",
        "  stream_cross_review: true      # Start reviewing each shard as soon as its judge finishes",
        "",
        f"holdout_frames: {json.dumps(holdouts)}     # Never shown to implementers during Phase 4",
        "",
    ]
    return "\n".join(lines)


def render_locks_md_and_json(spec):
    proj = spec["project"]
    locks = spec.get("locks") or []
    # Also ensure Tier C framing lock exists if framing == equivalent and not already declared
    existing_ids = {lk["id"] for lk in locks}
    final_locks = list(locks)
    if proj["framing"] == "equivalent" and "gold_benchmark_tier_c" not in existing_ids:
        final_locks.append(
            {
                "id": "gold_benchmark_tier_c",
                "title": "Gold References as Photorealism Benchmarks (Tier C)",
                "description": (
                    "Zero deduction for minor framing/composition/angle differences vs Gold where "
                    "physical realism, exposure, material response, and detail match Gold."
                ),
                "forbidden_keywords": ["deduct for minor framing offset", "pixel-exact warp required"],
                "protected_regions": [],
                "protected_files": [],
            }
        )

    md_lines = [
        f"# {proj['title']} — Mandatory User Locks",
        "",
        f"Judges MUST NOT deduct points for, nor propose modifying, any of the following {len(final_locks)} locked project decisions:",
        "",
    ]
    json_locks = []
    for i, lk in enumerate(final_locks, 1):
        title = lk.get("title", lk["id"])
        md_lines.append(f"{i}. **{title} (`{lk['id']}`):** {lk['description']}")
        entry = {
            "id": lk["id"],
            "description": lk["description"],
            "forbidden_keywords": list(lk.get("forbidden_keywords") or []),
        }
        if lk.get("protected_regions"):
            entry["protected_regions"] = list(lk["protected_regions"])
        if lk.get("protected_files"):
            entry["protected_files"] = list(lk["protected_files"])
        json_locks.append(entry)
    md_lines.append("")

    return "\n".join(md_lines), {"locks": json_locks}


def render_pairs_json(spec):
    proj = spec["project"]
    pairs = []
    for s in spec["shots"]:
        frame_num = s.get("frame")
        render_placeholder = f"stills/r00/f{frame_num:04d}.jpg" if frame_num is not None else f"stills/r00/{s['id']}.jpg"
        pair = {
            "id": s["id"],
            "frame": frame_num,
            "gold": f"docs/references/gold/{s['filename']}",
            "render": render_placeholder,
            "prev": None,
            "regions": [],
            "planned_regions": s.get("starter_regions") or [],
        }
        pairs.append(pair)
    return {
        "project": proj["slug"],
        "framing": proj["framing"],
        "pairs": pairs,
    }


def render_gold_brief(spec, out_dir):
    proj = spec["project"]
    deliv = spec["deliverable"]
    cam = spec["camera"]
    aes = spec["aesthetic"]
    pipe = spec.get("pipeline") or {}
    gg = pipe.get("gold_generator") or {}
    shots_ordered = topo_sort_shots(spec["shots"])
    by_id = {s["id"]: s for s in spec["shots"]}
    hero_by_id = {h["id"]: h for h in (spec.get("hero_assets") or [])}
    vtexts = spec.get("verbatim_text") or []

    target_res = gg.get("target_resolution", "1664x936")
    cols, rows = contact_grid(len(shots_ordered))
    gold_dir = str((Path(out_dir) / "docs" / "references" / "gold").resolve())

    never_sentence = ". ".join(x.rstrip(".") for x in (aes.get("never_list") or [])) + ("." if aes.get("never_list") else "")
    preamble = (
        f"Single borderless {deliv.get('aspect_label', '16:9 widescreen')} photograph, "
        f"{cam.get('grammar', 'eye-level view')}, {aes['location_era']}"
        + (f", {aes['time_weather']}" if aes.get("time_weather") else "")
        + f". {aes['medium_look'].rstrip('.')}. "
        + f"Color & lighting: {aes['palette'].rstrip('.')}. "
        + (f"{never_sentence}" if never_sentence else "")
    ).strip()

    lines = [
        f"# Step 2 Gold Reference Generation Brief — {proj['title']}",
        "",
        f"Generate a cohesive, locked **Gold Reference Suite ({len(shots_ordered)} full-resolution borderless PNGs + "
        f"{cols}×{rows} contact sheet + `PROMPTS.md` + `BLENDER_NOTES.md`)** using your built-in `image_gen` tool "
        f"and save all deliverables into:",
        f"- `{gold_dir}/`",
        "",
        "---",
        "",
        "## 1. Mandatory Shared Photographic & Anti-AI Preamble",
        "Prepend this exact direction verbatim to **every single `image_gen` call** so exposure, lens character, "
        "grain, shadow depth, color neutrality, and negative rules remain uniform across all frames:",
        "",
        f"> {preamble}",
        "",
        "### Surface, Wear & Atmosphere Cues (Preserve Across All Applicable Shots)",
    ]
    for cue in aes.get("surface_cues") or []:
        lines.append(f"- {cue}")
    if aes.get("life_and_atmosphere"):
        lines.append(f"- **Life & Atmosphere:** {aes['life_and_atmosphere']}")
    if cam.get("visible_pov_body"):
        lines.append(f"- **POV Body / No-Hands Rule:** {cam['visible_pov_body']}")

    if hero_by_id:
        lines += [
            "",
            "---",
            "",
            "## 2. Shared Hero-Asset Continuity Blocks (Paste Verbatim Whenever Asset Appears)",
            "",
        ]
        for hid, ha in hero_by_id.items():
            used_in = ", ".join(f"`{x}`" for x in (ha.get("shots") or [])) or "see shot list"
            lines += [
                f"### `{hid}` — {ha.get('name', hid)} *(used in: {used_in})*",
                f"> {ha['prompt_block']}",
                "",
            ]

    if vtexts:
        lines += [
            "---",
            "",
            "## 3. Verbatim Text & Single-Location Signage Rules",
            "Every sign/label below MUST be cleanly legible (ZERO AI gibberish glyphs!) and appear **ONLY** at its "
            "assigned single physical location (never duplicate the same business/sign on opposite sides of a street):",
            "",
        ]
        for vt in vtexts:
            s_list = ", ".join(f"`{x}`" for x in (vt.get("shots") or []))
            lines.append(f"- **`{vt['text']}`** — {vt.get('location', '')} *(shots: {s_list})*")
            if vt.get("easter_egg_override"):
                lines.append(f"  - *Note:* {vt['easter_egg_override']}")
        lines.append("")

    lines += [
        "---",
        "",
        "## 4. Topological Generation Order & Per-Shot Specifications",
        f"Generate in the exact order below (anchors first, then dependent views conditioned directly on their "
        f"listed `Continuity Inputs` PNGs). Target uniform resolution: **`{target_res}`** PNGs, zero borders, zero text overlays.",
        "",
    ]
    for idx, s in enumerate(shots_ordered, 1):
        cont = s.get("continuity_sources") or []
        cont_files = [f"`{gold_dir}/{by_id[c]['filename']}` (`{c}`)" for c in cont]
        ha_ids = s.get("hero_asset_ids") or []
        shot_vts = [vt["text"] for vt in vtexts if s["id"] in (vt.get("shots") or [])]

        lines.append(f"### Step {idx}: `{s['filename']}` — {s.get('title', s['id'])} (`{s['id']}`)")
        if cont_files:
            lines.append(f"- **Continuity Input Image(s) (pass into `image_gen`):** " + ", ".join(cont_files))
        else:
            lines.append("- **Continuity Input Image(s):** None *(anchor establishing frame)*")
        lines.append(f"- **Camera Pose:** {s.get('camera_pose', 'Eye-level, matching lens')}")
        lines.append(f"- **Shot Direction:** {s['description']}")
        if ha_ids:
            lines.append("- **Include Shared Hero-Asset Block(s):** " + ", ".join(f"`{h}`" for h in ha_ids))
        if shot_vts:
            lines.append("- **Verbatim Text Visible in Frame:** " + ", ".join(f"`{t}`" for t in shot_vts))
        lines.append("")

    lines += [
        "---",
        "",
        "## 5. Self-Inspection, Localized Edit Passes & Deliverables",
        "1. **Visually inspect EVERY generated PNG** before finishing. Check for: flipped room layouts or wrong step "
        "directions across views, garbled text, stray hands/arms/handles violating hard rules, duplicate signage, "
        "era-wrong assets, or artificial cyberpunk/HDR color casts.",
        "2. **Use localized photo-edit passes** (feeding the strong PNG back into `image_gen` to fix ONLY the specific "
        "defect while preserving composition and lighting) rather than discarding good frames.",
        f"3. **Save all {len(shots_ordered)} uniform `{target_res}` borderless PNGs** in `{gold_dir}/` using the exact filenames above.",
        f"4. **Stitch a clean, borderless, caption-free `{cols}×{rows}` contact sheet** at `{gold_dir}/contact_sheet.jpg` "
        "(numbered order, zero text overlays or margins).",
        f"5. **Write `{gold_dir}/PROMPTS.md`** recording the exact verbatim `image_gen` prompt used for each shot plus any localized edit passes.",
        f"6. **Write `{gold_dir}/BLENDER_NOTES.md`** summarizing real-world dimensions, material/roughness cues, lighting color temperatures, "
        "hero-asset construction details, and cross-shot spatial reconciliation notes for the 3D build team.",
        "7. Do NOT modify any code, `CONTRACT.md`, `core/`, or `fidelity/` files during this reference generation task.",
        "",
    ]
    return "\n".join(lines)


def write_text(path: Path, content: str, force: bool):
    if path.exists() and not force:
        raise FileExistsError(f"Refusing to overwrite existing file without --force: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def scaffold(spec, out_dir: Path, force: bool):
    out_dir.mkdir(parents=True, exist_ok=True)

    # Create standard directory tree
    dirs = [
        out_dir / "docs" / "references" / "gold",
        out_dir / "fidelity" / "rounds",
        out_dir / "assets",
    ]
    if spec["project"]["domain"] in ("blender", "video"):
        dirs += [
            out_dir / "core",
            out_dir / "modules",
            out_dir / "post",
            out_dir / "render",
            out_dir / "checks",
        ]
    if (spec.get("audio") or {}).get("enabled"):
        dirs.append(out_dir / "audio")
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)

    written = []

    contract_path = out_dir / "CONTRACT.md"
    write_text(contract_path, render_contract(spec), force)
    written.append(contract_path)

    if spec["project"]["domain"] in ("blender", "video") or spec.get("spatial"):
        world_path = out_dir / "core" / "world.py"
        write_text(world_path, render_world_py(spec), force)
        written.append(world_path)

    fid_yaml_path = out_dir / "fidelity" / "fidelity.yaml"
    write_text(fid_yaml_path, render_fidelity_yaml(spec), force)
    written.append(fid_yaml_path)

    locks_md, locks_json = render_locks_md_and_json(spec)
    locks_md_path = out_dir / "fidelity" / "locks.md"
    locks_json_path = out_dir / "fidelity" / "locks.json"
    write_text(locks_md_path, locks_md, force)
    write_text(locks_json_path, json.dumps(locks_json, indent=2, ensure_ascii=False) + "\n", force)
    written += [locks_md_path, locks_json_path]

    pairs_path = out_dir / "fidelity" / "pairs.json"
    write_text(pairs_path, json.dumps(render_pairs_json(spec), indent=2, ensure_ascii=False) + "\n", force)
    written.append(pairs_path)

    ledger_path = out_dir / "fidelity" / "ledger.jsonl"
    if not ledger_path.exists() or force:
        ledger_path.write_text("", encoding="utf-8")
        written.append(ledger_path)

    spec_archive_path = out_dir / "fidelity" / "kickoff_spec.json"
    write_text(spec_archive_path, json.dumps(spec, indent=2, ensure_ascii=False) + "\n", force)
    written.append(spec_archive_path)

    gold_brief_path = out_dir / "docs" / "references" / "GOLD_BRIEF.md"
    write_text(gold_brief_path, render_gold_brief(spec, out_dir), force)
    written.append(gold_brief_path)

    return written


def main():
    ap = argparse.ArgumentParser(description="Scaffold a visual project from kickoff_spec.json.")
    ap.add_argument("spec", nargs="?", help="Path to kickoff_spec.json")
    ap.add_argument("--out", help="Target project root directory")
    ap.add_argument("--force", action="store_true", help="Overwrite existing scaffold files")
    ap.add_argument("--validate", action="store_true", help="Validate spec JSON only without writing files")
    ap.add_argument("--example", action="store_true", help="Print a complete example kickoff_spec.json and exit")
    args = ap.parse_args()

    if args.example:
        print(json.dumps(example_spec(), indent=2, ensure_ascii=False))
        return 0

    if not args.spec:
        ap.error("Provide path to kickoff_spec.json (or pass --example).")

    spec_path = Path(args.spec)
    if not spec_path.is_file():
        print(f"ERROR: spec file not found: {spec_path}", file=sys.stderr)
        return 1

    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERROR: invalid JSON in {spec_path}: {exc}", file=sys.stderr)
        return 1

    errors, warnings = validate_spec(spec)
    for w in warnings:
        print(f"WARN:  {w}")
    for e in errors:
        print(f"ERROR: {e}")

    if errors:
        print(f"VALIDATION FAILED: {len(errors)} error(s), {len(warnings)} warning(s)", file=sys.stderr)
        return 1

    if args.validate:
        print(f"VALIDATION PASSED: 0 errors, {len(warnings)} warning(s)")
        return 0

    if not args.out:
        ap.error("Provide --out <project_dir> to scaffold files (or --validate to check only).")

    out_dir = Path(args.out).resolve()
    try:
        written = scaffold(spec, out_dir, force=args.force)
    except FileExistsError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"SCAFFOLD COMPLETE: {len(written)} file(s) written under {out_dir}")
    for p in written:
        print(f"  - {p}")
    print("\nNEXT STEP (Step 2 — Gold Reference Generation):")
    print(f"  Delegate {out_dir / 'docs' / 'references' / 'GOLD_BRIEF.md'} to GPT-6.3-Astra (codex, role='design').")
    return 0


if __name__ == "__main__":
    sys.exit(main())
