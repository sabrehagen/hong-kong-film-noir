# Domain Specialization Packs

The core dual-lens workflow (`Lens F` telemetry-free Form & Plausibility + `Lens P` Photometry),
alignment tiers, typed reference precedence, preservation contracts, JSON schemas, and fail-closed
acceptance gate apply across every visual domain. Apply the pack below to adapt asset sheets,
deterministic probes, and dimension weights.

---

## 1. Blender / CGI Scene Reproduction (`domain: blender`)

Typically **Tier C** vs Gold concept art/photography, and **Tier A/B** between consecutive rounds
(`rN` vs `rN+1`).

### Isolated Hero-Asset Sheet Recipe (Phase 0.5 / Phase 4.5)
Dark, rainy, neon-streaked, or motion-blurred delivery shots camouflage geometric and assembly bugs.
For any new, modified, or high-risk hero asset, generate a compact **Isolated Asset Sheet** (separate
from the delivery scene, cached by `geometry_digest`):
1. **Six-view shaded turntable:** Front 3/4, Side profile, Rear 3/4, Front ortho, Top/Three-quarter
   overhead, and Back/Underside (catching sibling panels like trunk lids as well as hoods!).
2. **Neutral Clay + Raking-Light Panel:** Override materials with calibrated 18% matte grey
   (`(0.18, 0.18, 0.18)`, roughness `0.80`) illuminated by a sharp low-angle grazing key light —
   instantly exposes concave dents, collapsed crowns, pinched vertices, and missing character ridges!
3. **Targeted Join & Mount Macros (`interface_*.png`):** Tight views of every declared seam, trim
   termination, mount plinth, hinge/shut-line clearance, and typography frame alongside the
   authoritative **real-world / owner reference photo** in the matching angle.
4. **Off-Hero Contact Strip:** 8–12 fast draft frames covering camera angles, rear walls, trailing
   queues, and closing/transition states absent from hero stills.

### Recommended Renderer-Side Geometry Probes (`form_probe` Adapter Checks)
Run deterministic headless mesh checks in your Blender audit script before spending judge tokens:
- **Panel Convexity / Curvature Sign:** Verify vertices along surfaces declared `convex` (hoods,
  roofs, fenders, trunk lids) never dip concave past tolerance (`<= 0.5 mm`).
- **Seam-Crossing Mount Check:** Verify hardware mounts (`mirrors`, `handles`, `brackets`) sit
  strictly inside their declared fixed support panel bounds with `>= 10–15 mm` clearance from
  movable panel shut lines.
- **Join Flushness & Trim Terminations:** Measure signed gap/penetration at declared seam pairs and
  verify trim start/end coordinates terminate cleanly at declared pillar/window slopes (no poking
  dividers or floating strips).
- **Anatomical Grip & Contact Tangent Alignment:** Verify hand/palm grip frames align to the local
  curve tangent (`u_tan`) of curved wheels/handles (not hardcoded world horizontal!), fingers curl
  concentrically within snug radius of the tube, and footwear/tires touch the ground plane (`<= 2 mm`
  gap/penetration).
- **Frame Containment & Clone Regularity:** Check sign/label text bounds strictly inside their frame
  box (`min_margin >= 5%`), and flag rigid equal-interval clone rows (`CV(spacing) < 0.08`, identical
  headings across `>= 4` organic/traffic instances).

### High-Leverage Lookdev Shortcuts (10× Faster Convergence)
1. **Linear AOV Beauty Rebuild:**
   `Beauty = (DiffDir + DiffInd) * DiffCol + (GlossDir + GlossInd) * GlossCol + (TransDir + TransInd) * TransCol + Emission + Environment + Volume`
   - Wrong `DiffCol` with good `DiffDir+DiffInd` → **Material Albedo** bug.
   - Good `DiffCol` with wrong `DiffDir` → **Direct Light** intensity/angle bug.
   - Wrong `DiffInd` → **GI Bounce / Roughness / Environment** bug.
   - Wrong `GlossDir`/`GlossInd` → **Roughness / IOR / Missing Reflection Environment** bug.
2. **CPU Light-Group Relighting:** Assign practicals, streetlamps, neon groups, sky dome, and fills
   to Blender Light Groups; solve optimal linear weights `sum_k w_k * L_k ≈ Y_gold` on CPU in seconds.
3. **Lock Auto-Exposure During Lighting Passes:** Disable adaptive exposure while matching light/albedo.
4. **Cryptomatte Region Masks:** Export `CryptomatteObject`/`CryptomatteMaterial` for exact silhouettes.
5. **OCIO / View Transform Discipline:** Match view transform (`AgX`, `Filmic`, `ACES`) before tuning
   tone curves; keep dielectric albedos physically plausible (`0.02–0.85` linear).
6. **Denoiser Smear Guard (OIDN / OptiX):** Compare noisy vs denoised beauty at 1:1 on **stationary**
   flat surfaces alongside `micro_ratio` (`0.88–1.15`).
7. **Permanent World Hygiene:** Enforce zero hidden flown set pieces, proxy boards, or per-shot
   animated light cheats; reconcile contradictory Gold angles cleanly via typed `locks.json`.

---

## 2. Character, Anatomy & Garment Lookdev (`domain: character`)

Triggers dedicated **Phase 0.5 / 4.5 unoccluded close-up + delivery-crop inspection** whenever a
human figure, limbs, footwear, or hero garments appear prominently:
- **Anatomy & Pose (`F5`):** Visible hands/wrists/neck without accidental sleeve/collar swallowing;
  anatomical wrist roll aligned with held objects; natural seating height, head gaze, and shoulder
  slope; bilateral stance width, left/right toe-out angles, and weight distribution measured
  numerically (never `"Outward"` without degrees!).
- **Garment Construction & Drape (`F5`, `F10`):** Proper subdivision (`levels >= 2` on hero cloth),
  wired UV normal + baked AO maps (never smooth un-creased procedural tubes!), double-thickness
  seated collars (zero floating ribbons), closed pocket seams, realistic cuff width/bagginess, and
  deep crumpled fold contrast (`P90/P10`).
- **Hair & Skin Realism:** Dry matte vs wet hair roughness matching context, natural hairline
  transition, calibrated `RANDOM_WALK_SKIN` SSS & pore scale, wet corneal catchlights.
- **Asset Sheet Equivalent:** Full pose front/side/3-4, bilateral foot/hand close-ups, unoccluded
  close-up clear of rain/glass glare, AND final delivery-camera crop.

---

## 3. Video & Animated Sequences (`domain: video`)

Extends per-shot judging with temporal stability, biomechanical plausibility, and **F12 off-hero
coverage** under **Dimension 13 (Consistency)**:
- **Quantitative Metrics:** Optical-flow warped frame error (denoiser boiling, GI flicker, moiré),
  **Netflix VMAF** + **CAMBI** banding, temporal exposure/WB drift curve, and biomechanical bounds
  (foot-slide `0.000 mm`, realistic acceleration/inertia, natural stride cadence, VOR horizon calm).
- **Mandatory Off-Hero & Event-Based Sampling:** Beyond hero keyframes, inspect an **8–12 frame
  off-hero contact sheet** covering mid-stride, doorways/transitions, trailing traffic/crowds, and
  **opening/closing bookend poses** (catches missing closing knees, clone trains, or broken room
  walls visible only during camera pans!).
- **Motion Blur vs Static-Gold Hygiene:** Distinguish physically accurate cinema shutter motion blur
  (180° / 12 ms shutter on close passing surfaces) from denoiser smear or accidental defocus. Codify
  approved walking/panning blur as a `physics_tradeoff` lock so judges suppress peripheral blur
  penalties while continuing to judge stationary on-axis surfaces at full strictness.

---

## 4. UI & Design System Recreation (`domain: ui`)

Typically **Tier A** (exact viewport width/height, DPR matched) or **Tier B** (minor scroll offset).

- **Weight Adjustments:** Drop `Atmosphere & Depth (0)` and `Lighting (0, unless 3D/glassmorphism)`;
  reallocate to `Proportions & Layout (24)`, `Detail Replication / Typography & Containment (20)`,
  `Colour (16)`, `Contrast (12)`, `Image Integrity / Crispness & Anti-Aliasing (10)`,
  `Material Response / Elevation & Shadows (8)`, `Stylistic Match (5)`, `Camera / Viewport (5)`.
- **Asset Sheet Equivalent (`Lens F`):** Component rendered across **all states** (default, hover,
  focus, disabled, error), **long & short copy stress tests**, and **narrow/wide responsive
  breakpoints**.
- **Domain-Specific Checks:**
  - Strict **Tier A** registration (`pixel_dE00`, NVIDIA ꟻLIP, MS-SSIM, Cyan/Magenta edge overlay).
  - **Containment & Typography (`F6`):** Zero text overflow/clipping, optical icon/label centering,
    baseline alignment, font family/weight/tracking, WCAG contrast ratios, 4/8 px spacing grid.
  - Intentional grid repetition (`F9` exempt for structured UI grids; flag broken spacing rhythm!).

---

## 5. VFX & Compositing (`domain: vfx`)

- **Asset Sheet Equivalent:** Original clean plate, isolated CG layer, alpha/matte boundary at 1:1,
  shadow/reflection catcher pass, and integrated final composite.
- **Mandatory Checks:** Matte edge haloing/fringing, depth/black-level matching to plate shadows,
  light direction & shadow hardness parity, real-world physical scale against live-action anchors,
  matched lens distortion/chromatic aberration/grain/motion-blur shutter angle, and interactive
  reflections/splashes/contact shadows.

---

## 6. Photography, Color Grading & Stylized Art (`domain: photo-grade` / `stylized`)

- **Photo / Color Grading (`Tier A/B`):** Emphasize `Luminance (18)`, `Contrast / Tone Curve (18)`,
  `Colour (24)`, `Stylistic Match / Halation & Grain (14)`, `Texture / Acutance (12)`, `Image
  Integrity / Clipping & Banding (10)`, `Atmosphere (4)`. Asset-sheet equivalent: retouch/grade
  masks at 100% native zoom checking skin/sky transitions and edge halos. Enforce quantile curve
  `<= 0.15 EV`, CIEDE2000 `<= 2.0`, ITU-R BT.2124 `ΔE_ITP <= 1.5`, EBU Tech 3320 neutral tracking
  (`Δu'v' < 0.003`), 123° skin line, EBU R103 safe limits (`5–246`), and CAMBI anti-banding.
- **Stylized / Illustration Work:** Evaluate internal design grammar, silhouette readability,
  line-weight consistency, perspective rules, and intentional motif scale against the declared style
  guide — **never impose photorealistic texture/BRDF rules on intentionally stylized art**.
