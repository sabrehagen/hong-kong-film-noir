# Structured Kickoff Interview Guide (4 Rounds)

Follow this 4-round funnel to capture a complete, unambiguous `kickoff_spec.json` without
overwhelming the user.

## Interview Rules

1. **Extract first, ask second.** Parse everything the user already told you (prompt, attached
   images, linked repos, prior preferences) and mark those fields filled. Never re-ask answered
   questions.
2. **One round per turn (max 3–5 focused questions per turn).** Use `ask_question` for crisp
   multiple-choice axes (domain, framing tier, camera grammar, audio tier, judge cadence) and brief
   plain-text prompts for open creative vision.
3. **Always offer concrete defaults.** Let the user accept production-tested defaults with a quick
   *"defaults are fine"* while focusing their energy on Rounds 2 and 3 (world authenticity, hero
   assets, exact text/Easter eggs, and shot list).
4. **Push back gently on vague aesthetics.** If the user says *"cyberpunk street"* or *"cozy house"*,
   nudge them toward a real-world place, decade, weather, and 2–3 concrete *"NEVER look like..."*
   guardrails—this single step prevents mid-project Gold Reference resets.

---

## Round 1 — Concept, Deliverable & Camera Grammar

*Goal: Lock `project`, `domain`, `framing`, `deliverable`, `camera`, and the high-level narrative arc.*

1. **Core premise & seed inspiration:**
   - What are we creating, in 2–4 sentences? Is there a reference repo, film, photo set, or existing
     project structure we should build on?
2. **Domain & alignment tier** *(multiple choice)*:
   - `blender` — Blender/Cycles 3D film or still scene (**Tier C** equivalent scene vs Gold concept/photo) *(Recommended for 3D scenes/films)*
   - `video` — Animated/VFX video sequence (**Tier C** or **Tier B**)
   - `ui` — UI / design system recreation (**Tier A** pixel-registered)
   - `photo-grade` — Color grading / lookdev parity on existing plates (**Tier A/B**)
3. **Deliverable format** *(multiple choice / quick override)*:
   - `60 s unbroken film (1920×1080, 30 fps, 1,800 frames, cinema shutter 0.36)` *(Recommended for POV films)*
   - `Short animated clip (e.g., 10–20 s, 30 fps)`
   - `Curated hero still set (1920×1080 or 4K, N fixed cameras)`
   - `Custom resolution / aspect / FPS`
4. **Camera & POV grammar** *(multiple choice)*:
   - `Strict first-person continuous POV` (`EYE` camera only, single prime lens ~26–28 mm, natural blinks, zero cutaways, optional visible legs/feet when seated or looking down) *(Recommended for immersive POV)*
   - `Multi-shot cinematography` (locked camera list with lens per shot)
   - `Fixed architectural / product / UI views`
5. **High-level beat arc (for films/sequences):**
   - What is the start-to-finish journey? (e.g., *seated indoors → stand → walk to door → open onto exterior → look down → look up → wide panorama → corridor → look back → return inside*).

---

## Round 2 — Visual World, Era, Atmosphere & Anti-Clichés

*Goal: Lock `aesthetic` (place, era, weather, film stock, color palette, negative list, surface cues, life/crowd).*

1. **Specific real-world place, era & weather:**
   - Where and when does this happen? Be geographically and temporally concrete (e.g., *"old Mong Kok, Kowloon circa 2002, late evening in fine rain"*, *"rural Shizuoka train platform, 1988 humid twilight"*, *"1970s brutalist London council estate, wet winter dusk"*).
2. **Photographic medium & color palette:**
   - What real photographic look should this match? (Default: *"unstaged candid 35mm documentary color negative, natural fine grain, deep neutral shadows, restrained local halation, lifelike dynamic range"*).
   - What are the dominant light temperatures and accent hues? (e.g., *"2550 K warm tungsten indoors vs daylight-white fluorescents, ruby red, jade green, sodium amber outdoors"*).
3. **Explicit *"NEVER look like..."* anti-cliché guardrails:**
   - List 4–6 visual traps to ban outright in both Gold generation and judging (default starter list: *no synthwave/vaporwave magenta-cyan wash, no clean archviz showroom polish, no video-game HDR bloom, no AI gibberish text, no watermarks/captions/collages, no plastic speculars*).
4. **Surface grime, scale & tactile realism cues:**
   - What ground materials, walls, wear patterns, and (if POV body is visible) wardrobe/footwear define authenticity here? (e.g., *weathered 200×100 mm grey concrete pavers with gum/grease stains, chipped kerb, wet rough aggregate asphalt, dark utility cargo pants + waterproof lug boots*).
5. **Population, life & atmospheric motion:**
   - Should the world feel empty, sparse, or bustling? Specify crowd count/attire (e.g., umbrellas/ponchos with naturally occluded faces/hands), moving traffic, steam/smoke/rain/foliage/wind.

---

## Round 3 — Shot Breakdown, Spatial Blueprint & Recurring Hero Assets

*Goal: Lock `shots`, `spatial`, `hero_assets`, `verbatim_text`, and `holdout_frames` so Step 2 Gold Reference prompts have 100% continuity.*

1. **Gold Reference shot list (typically 4–10 shots):**
   - Propose a concrete numbered shot table derived from Round 1's beat arc and ask the user to
     confirm/tweak it. For each shot, lock:
     - `id` (e.g. `shot01`..`shot06`, `i01`..`i04`) and `filename` (`01_<slug>.png`),
     - `group` (e.g. `exterior`, `interior`),
     - `frame` (timestamp/frame number in the sequence, or `null` for stills),
     - `camera_pose` (eye height, lens mm, yaw/pitch direction),
     - `continuity_sources` (which earlier Gold shot(s) must be passed as visual conditioning inputs during Step 2 so doors, windows, lighting, and hero props align across views!),
     - `starter_regions` (3–5 key semantic areas per shot that will become the `fidelity/pairs.json` Region Atlas, e.g. `hero_vehicle`, `wet_road`, `hero_sign`, `doorway_frame`).
2. **Spatial coordinate blueprint (`core/world.py`):**
   - Confirm world origin `(0, 0, 0)` and axes (default for architectural/street POV: `origin = main doorway threshold center`, interior floor `z = 0.0` or elevated `HALL_Z`, `+Y` outward into exterior, `-Y` into interior, `+X` right looking out, metres, `Z`-up).
   - Confirm key dimensions (interior room bounds, elevation drop/steps, sidewalk & road widths, far building line, minimum street/horizon draw distance so distant canyons never terminate in a void).
3. **Recurring Hero Assets (pasted verbatim across Gold prompts):**
   - List every signature object seen in >= 2 shots with unmistakable real-world specs (e.g., exact vehicle model/year/mirrors/livery, street-food cart & equipment, building facade tile/door hardware, signature tree/furniture).
4. **Exact Verbatim Text, Signage & Easter Eggs:**
   - List every piece of readable signage, menu text, house number, license plate, or personal **Easter egg** verbatim—along with its **single physical location** (preventing AI/builders from duplicating the same business on both sides of a street!) and whether it belongs in the Gold images OR is an intentional post-Gold Easter egg locked in `locks.json`.

---

## Round 4 — Hard Invariants, Locks, Audio/VO & Compute/Pipeline Policy

*Goal: Lock `hard_rules`, `locks`, `modules`, `audio`, `pipeline`, and `panel`.*

1. **Non-negotiable hard rules & Day-1 Locks (`fidelity/locks.{md,json}`):**
   Confirm which standard locks apply + add project-specific ones:
   - [ ] **No POV hands/arms/sleeves/handles** (`forbidden_limb_frames == 0`, `handle_frames == 0`, zero foot-sliding).
   - [ ] **Static physically consistent architecture** (zero flown set-piece swaps or per-shot proxy walls; one permanent world across all frames).
   - [ ] **Physical lights & shaders only** (no `ShaderNodeLightPath` cheats, no raytraced `ShaderNodeAmbientOcclusion`, no hidden per-shot animated lights, no script drivers, bounded material budget).
   - [ ] **Cinema motion blur lock** (if continuous moving camera: physically accurate shutter blur is intentional; never penalize motion blur on walking frames vs tripod-static Gold).
   - [ ] **Tier-C Gold framing lock** (Gold is a photorealism benchmark; zero deduction for minor framing differences where physical realism matches).
   - [ ] **Custom Easter eggs / locked props / locked atmosphere** (add exact `forbidden_keywords` so judges never propose undoing them).
2. **Audio & Voiceover** *(multiple choice — skip for stills/UI)*:
   - `None (silent visual)`
   - `Spatial CC0/Public-Domain ambience + synced foley` (`48 kHz`, `-16 LUFS`, real field recordings — never pure procedural synth rain!) *(Recommended baseline)*
   - `Spatial CC0 ambience + foley + voiceover narration` (capture style/persona, voice tone, key lines, and any tricky pronunciations/IPA upfront!)
3. **Engine, Module Ownership & Hardware/Render Policy:**
   - Target engine & version (default: `Blender 5.3+ Cycles + OIDN`, pure-`bmesh` procedural + CC0 4K PBR/model packs, `.tx` / Zstd hygiene).
   - Disjoint module ownership map (default starter modules for a POV architectural/street film: `world`, `home`/`interior`, `ground`, `buildings`, `signs`, `vehicles`, `props`, `people`, `atmos`, `body`, `lights`, `camera`, `post`, `audio`).
   - Iteration vs release render policy: default to **`--fast` hero stills** during hill-climbing and run full-sequence **`--gate` motion proof** only at release candidate (or explicit owner request), plus GPU reservation/eviction command if applicable.
4. **Step 2 Gold Generator & Step 3 Judge/Builder Panel:**
   - **Step 2 Gold Generator:** `GPT-6.3-Astra` (`medium` or `high`, built-in `image_gen`) — confirm we should launch Step 2 immediately after scaffolding and pause only when the Gold contact sheet is ready for approval.
   - **Step 3 (`visual-hill-climb`):** Dedicated builder (`Claude Opus 5.6 XHigh`) + blind effort-matched XHigh judges (`Gemini Neon XHigh`, `Claude Opus 5.6 XHigh`, `GPT-6.3-Astra XHigh`), gating on `worst_shot >= 9.0` (or target mean `>= 9.50` Visual & `>= 9.50` Technical, `0` P0s, blind order-swapped A/B acceptance).

---

## Domain Fast-Adaptations

- **UI / Design Parity (`domain: ui`, `framing: exact`):** Skip spatial coordinates, weather, audio, and Blender modules. In Round 2 capture design system tokens (typography, palette, spacing grid, elevation); in Round 3 capture exact viewport sizes (`1440×900`, `390×844`), states (hover/empty/dark), and component regions.
- **Photo / Color Grade Parity (`domain: photo-grade`, `framing: exact` or `warpable`):** Skip 3D layout/assets. Focus Round 2 on target film stock/LUT/tone-curve/split-tone/halation/grain specs and Round 3 on exact input plates vs Gold reference frames.
- **Single-Room / Product Still (`domain: blender`, `frames: 1`):** Collapse beat timeline and audio; focus Round 3 on 2–4 camera angles (hero, detail macro, alternate angle) sharing one `world.py` coordinate frame.
