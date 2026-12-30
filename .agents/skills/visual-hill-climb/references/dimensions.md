# Industry-Standard Visual & Structural Comparison Dimensions

Evaluate every round in **two strictly separated layers**:
1. **Axis F — Form, Construction & Real-World Plausibility (`F1–F12`)** inside a **telemetry-free
   `Lens F` context** (starting from the candidate alone before seeing Gold or `assets.json`).
2. **Dimensions 1 → 12 (strict causal order)** + **Dimension 13 (Consistency)** across the shot set
   inside `Lens P` (photometry, surface, and causal diagnosis).

Never allow photometric metrics (`dE00`, `d_ev`, `micro_ratio`, `oklab_swd`) to substitute for or
certify geometric, structural, anatomical, or compositional fidelity.

> **Alignment-Tier Rule:** Always inspect `telemetry.json -> tier` before reading photometric metrics.
> - **Tier A (`< 1 px` shift):** Per-pixel metrics (`pixel_dE00`, NVIDIA ꟻLIP / HDR-FLIP, GMSD,
>   MS-SSIM) and pixel-aligned overlays are valid.
> - **Tier B (homography warpable):** Valid only after perspective warp, strictly inside the valid
>   overlap mask (always pair with an unwarped native-space shift check in `compare_rounds.py`).
> - **Tier C (equivalent scene, different composition):** Per-pixel SSIM/PSNR/ΔE actively mislead
>   (empirically anti-correlated with human fidelity). Use matched atlas regions, distributions,
>   4%-blurred layout ΔE2000, radial 2D FFT, flat-area micro RMS, shift-tolerant deep metrics
>   (DISTS, LPIPS), AND **camera-invariant structural checks** (internal landmark ratios, sectional
>   profiles, containment margins, joins, mechanical feasibility, flat-swatch pattern grammar).
>   **Tier C framing flexibility NEVER excuses wrong internal proportions, impossible construction,
>   broken joins, or unnatural poses.**

---

## Typed Reference Precedence (Look Reference ≠ Construction Reference)

Before judging or modelling any hero subject, classify every reference in `assets.json`:

| Precedence | Reference Kind | Authoritative For | Do NOT Use For |
|---:|---|---|---|
| **1** | `owner_reference` | Explicit owner-supplied photos, blueprints, scans, or markups | — (highest authority unless superseded) |
| **2** | `identity_reference` / `construction_reference` / `physical_reference` | Real-world silhouette, panel curvature, joins, mounting locations, mechanical clearances, product details, anatomical proportions *(require ≥2 real photos before building a named real-world object)* | Mood, dramatic lighting, film color grade |
| **3** | `creative_gold` | Composition, visual hierarchy, exposure, lighting mood, color palette, wet/atmospheric look | Mechanical specifics when Gold is stylized, dark, occluded, or AI-generated |
| **4** | `approved_baseline` | Previously approved attributes that must survive edits (`preserve[]` invariants) | Overriding newly targeted fixes |
| **5** | `negative_reference` | Known failure modes or styles to avoid | Positive target |

**Conflict Rule:** When `creative_gold` is ambiguous, obscured, or physically impossible on a named
real object (e.g., unclear hinge/mirror attachment, distorted anatomy, garbled signage), consult
`identity`/`construction`/`physical_reference` and document the resolution in `locks.json` /
`assets.json`. Never reproduce Gold artifacts; log them under `layer: "reference"`.

---

## Axis F — Form, Construction & Real-World Plausibility (`Lens F`, Telemetry-Free)

Inspect in three passes: **(1) Candidate-Only Cold Look** (before opening Gold or `assets.json`),
**(2) Reference & Part-Walk Attestation (`F1–F12`)** using matched-scale whole-object crops,
interface close-ups, and isolated clay/multi-angle asset sheets, and **(3) Weakest Three & Parity
Scan**. Every required part in `assets.json` receives an explicit verdict:
`ok | defect | not_visible | uncertain | n/a`. **Not seen is never `ok`.**

| Code | Check Class | Operational Inspection Protocol | Deterministic Aid |
|---|---|---|---|
| **F1** | **Silhouette & Ratios** | Compare complete hero contour at **matched visual scale** (never compare unscaled 936 px vs 1080 px!). Measure ≥3 dimensionless internal ratios against a named base length (e.g. overhang:wheelbase, heel:waist:ball widths) AND ≥1 cross-object ratio (e.g. footwear:trouser width). Check characteristic identity shapes (boxy vs rounded shells, sectional profiles — bounding boxes alone miss pill-shaped silhouettes!). | `structure_probe.py` (landmark ratios, width profiles); aligned silhouette IoU *only when poses match* |
| **F2** | **Surface Form & Curvature** | Inspect neutral **clay + raking-light** views (and specular highlight flow) for unintended dents, hollows, collapsed crowns, pinched bulges, concave panels where convex is expected, or missing character ridges. **Sibling sweep:** if a curved panel fails, immediately check every sibling panel built with the same formula/generator (e.g. hood → trunk/roof). | Neutral clay + raking-light asset sheet; mesh curvature/concavity probe (`domains.md`) |
| **F3** | **Joins, Seams & Terminations** | Trace every trim strip, moulding, bezel, gasket, cuff, hem, and panel seam **from start to finish**. Answer: Where does it start? Where does it stop? Does it sit flush, float, gap, or protrude? Does it taper/miter cleanly along sloped adjacent edges (pillars, frames, bevels)? Which surface sits **on top / proud** in vertical overlap order? | Targeted `interface_*.png` crops showing context on both sides of the join; mesh gap/penetration check |
| **F4** | **Mounting & Mechanical Function** | Ask like an engineer or tradesperson: *"How is this attached? Could it actually be manufactured, opened, turned, worn, or maintained?"* Verify mounts sit strictly on **fixed supporting panels** and NEVER straddle moving shut lines, hinges, glass seals, or gaps. Check load support (feet, tires, brackets, legs bearing weight cleanly). | Seam-clearance & mount-panel check; multi-angle / open-state views |
| **F5** | **Contact, Anatomy, Grip & Stance** | Verify visible anatomy (hands/feet/limbs never swallowed unintentionally), local **contact-tangent alignment** (wrists/knuckles/fingers aligned with the curved rim/handle axis rather than locked flat horizontal), bilateral stance width, left/right toe-out and tilt symmetry, seating height, joint limits, and garment drape (natural compression/tension folds, bagginess, cuff fit, closed pocket seams — never stiff smooth tubes). | `structure_probe.py` (bilateral axes, center spacing, signed angles); unoccluded close-up + delivery crop |
| **F6** | **Containment, Typography & Clearance** | Verify every glyph, label, icon, plaque, or nested element sits strictly **inside** its enclosing frame with believable padding; check **optical centering** (top/bottom & left/right margins inside rims/bezels); verify comfortable breathing room between adjacent fixtures (e.g. framed art above furniture/electronics). | `structure_probe.py` (per-side containment margins, overflow px, optical-center offset) |
| **F7** | **Staging, Balance & Newly Exposed Surfaces** | Evaluate **three distinct tests**: (1) physical clearance, (2) functional real-world placement (chairs relative to tables, doors clearing paths), AND (3) **whole-shot compositional balance** (negative space, visual mass, margin harmony). After ANY object moves, explicitly inspect **newly exposed surfaces and abrupt edge cutoffs** (revealed background walls, exposed rug edges, untextured backing). | Full-frame clean plate + `7_squint_hierarchy.png`; before/after diff outside moved object |
| **F8** | **Pattern Grammar & Intentional Periodicity** | First declare the intended pattern class (`periodic | staggered_periodic | quasi_periodic | stochastic | unique`). Separately inspect: **repeat period** (does repeating wallpaper/tile read as a repeating block rather than a single giant mural?), **motif size**, **stroke weight**, **motif connectivity** (connected branches vs floating sprigs), **clustering/density**, and **palette**. | `pattern_probe.py` on **flat source swatches** (not perspective-distorted lit walls!) |
| **F9** | **Population & Procedural Regularity** | Scan full-frame and off-hero views for computer-generated regularity in organic crowds, traffic, foliage, or clutter: identical clone rows, laser-straight linear alignment, equal spacing intervals, unbroken walls of figures, or synchronized poses/headings. *(Distinguish from intentional grids in UI, product arrays, or formal architecture.)* | `structure_probe.py` (nearest-neighbor spacing CV, collinearity, clone-count check) |
| **F10** | **Intra-Scene Realism Parity** | Scan every frame and ask: *"Which single object or surface looks noticeably more CG, lower-poly, smoother, or flatter than its immediate neighbors?"* Flag stark fidelity cliffs (e.g. clay-like clothing inside a hero vehicle, untextured timber behind detailed furniture, synthetic plastic sheen next to lived-in materials, or hyper-smooth "anti-realist" CG perfection). | Full-frame cold look + side-by-side neighbor crops |
| **F11** | **Physically Motivated Wear & Ageing** | Check whether dirt, grime, dampness, scuffs, rust, and edge wear accumulate where **physics, contact, gravity, water, and human use** place them (e.g., heaviest grime in architectural corners/wall-to-timber junctions tapering over 10–15 cm, splash grit along lower sills, edge wear on corners) rather than floating uniformly as procedural noise. | `structure_probe.py` (boundary-wear intensity profile vs distance from edge/seam) |
| **F12** | **View & Temporal Coverage** | Verify assets and beats NOT shown in hero stills: rear/side elevations, off-hero camera angles, transition/closing bookend frames, and mid-action motion states. Defects hidden behind hero framing (crowded rear-wall art, trailing clone queues, missing closing poses) are caught only via off-hero contact sheets and isolated sheets. | Off-hero contact sheet (8–12 draft frames/views) + isolated asset sheet |

---

## Scored Per-Shot Dimensions (Causal Order 1 → 12)

Work strictly top-down so upstream root causes (camera, geometry, exposure, tone curve) are never
misdiagnosed as downstream shader or detail bugs.

### 1. Camera & Lens *(Weight: 8 — Optics, Framing, DoF, Bloom, Grain)*

A wrong camera invalidates every downstream proportion, perspective, and luminance measurement.

- **Industry-Standard Quantitative Methods:**
  - Horizon elevation & roll angle (deg), 1-/2-/3-point vanishing-point convergence & inferred focal
    length / FoV.
  - Landmark reprojection error (% of frame width on matched structural anchors).
  - Optical PSF / Circle-of-Confusion (DoF blur diameter vs focal plane), specular halation/bloom
    radius & falloff slope, sensor/film grain power spectrum & spatial correlation scale.
  - Motion-blur envelope verification (shutter angle × subject/camera angular velocity; distinguish
    physically motivated camera/subject motion blur from accidental defocus or denoiser smear).
- **Starting Tolerances:** Landmarks within `<= 0.5%` frame width (`> 2.0%` on a hero object = P0);
  horizon roll within `<= 0.5°`.
- **Visual Diagnostics:**
  - Tier A/B: Registered Cyan (Gold) / Magenta (Render) / White (Overlap) Canny edge overlay.
  - Tier C: Side-by-side structural edge maps (`5_edges_side_by_side.png`) + vanishing-line check.
- **Lookdev Inspection Protocol:**
  1. Confirm eye/camera height relative to ground plane and horizon line.
  2. Trace parallel architectural/perspective lines — do they converge to matching vanishing points?
  3. Compare foreground-to-background scale ratio (separates focal length / lens distortion from
     intrinsic object dimensions).
  4. Identify the sharpest focus plane, bokeh falloff, highlight halation, grain character, and
     whether peripheral blur matches an approved motion-blur lock (still judge stationary on-axis
     surfaces at full strictness!).
- **Common Traps:** Wrong focal length masquerades as wrong object proportions. If near and far
  objects scale wrong by *different* ratios, suspect focal length / camera distance before rescaling
  geometry. Conversely, if a real object looks wrong even in orthographic/clay views, it is geometry.

---

### 2. Proportions & Layout *(Weight: 12 — Scale, Silhouette, Composition)*

> **No-Photometric-Vouching Rule:** Any score `> 8.0` MUST cite passing `form_attestation` entries
> (or `structure.json` ratios) — NEVER `dE00`, `d_ev`, or `micro_ratio`.

- **Industry-Standard Quantitative Methods:**
  - Internal dimensionless object ratios (`<= 3%` ideal, `> 8%` = Form P1) — invariant to camera zoom!
  - Cross-object relative ratios in projected image and 3D space (e.g. footwear:garment width,
    margin:gap balance).
  - Multi-section longitudinal width profiles (e.g. heel / arch / forefoot at defined fractions of
    length — catches pill-shaped silhouettes that pass total bounding-box checks).
  - Bilateral axis angles, left/right symmetry, and center-to-center spacing (`structure_probe.py`).
  - Object-aligned silhouette IoU (`>= 0.90`), Chamfer, and Hausdorff contour distance *(valid ONLY
    when camera pose/angle matches reference!)*.
- **Visual Diagnostics:** Matched-scale whole-object crops (`form/asset_*.png`), isolated multi-angle
  & clay sheets, full-frame clean plates, side-by-side edge contours (`5_edges*`).
- **Lookdev Inspection Protocol:**
  1. Verify ≥3 internal ratios per hero object + ≥1 cross-object ratio (never compare raw pixel
     sizes across mismatched resolutions).
  2. Inspect longitudinal contours and bilateral pairs (left vs right) independently.
  3. Verify physical contact points, mounting seams, and functional clearances (`F3–F5`).
  4. Audit margins, negative space, whole-frame visual balance, and newly exposed surfaces (`F6–F7`).
- **Common Traps:** A yaw/rotation difference mimics horizontal stretching; confirm orientation via a
  second angle or isolated asset sheet before changing mesh dimensions. Conversely, do NOT wave away
  true internal proportion errors under Tier C framing tolerance!

---

### 3. Luminance *(Weight: 10 — Linear Exposure & Tonal Placement)*

- **Industry-Standard Quantitative Methods:**
  - Linear BT.709 scene/display luminance `Y = 0.2126 R + 0.7152 G + 0.0722 B` (after sRGB EOTF
    decoding, or direct scene-referred linear EXR).
  - Per-region exposure error in photographic stops: `d_ev = log2((Y_render + eps) / (Y_gold + eps))`
    with flare floor `eps = 2^-9`.
  - Luminance percentile profile: `P1, P10, P25, P50, P75, P90, P99` in stops and IRE (`0–100`).
  - **Ansel Adams 1-Stop Zone System** mapping (`Zone V = 18% linear grey`, Zones `0..X`).
  - For HDR / wide-gamut linear pipelines: ITU-R BT.2100 **ICtCp** `I` intensity channel.
- **Starting Tolerances:** Matched atlas regions within `<= 0.25 EV`; `> 0.50 EV` = P1; `> 1.00 EV`
  on a hero region = P0. Require `|d_ev| >= max(2 * sigma_ev, 0.15)` to report.
- **Visual Diagnostics:** 1-stop Zone System false-color pair (`2_zones_1stop.png`), Luma Waveform
  monitor (`3_scopes.png`), signed EV difference map (`4_*`).
- **Lookdev Inspection Protocol:**
  1. Compare matched material regions in stops (not global mean, and never trust a mixed box that
     blends two materials — flag mixed boxes under `atlas_errors`!).
  2. Anchor three tonal landmarks: darkest readable shadow detail, neutral mid-tone reference, and
     brightest non-emissive surface.
  3. Verify emissive cores sit cleanly above diffuse reflectors without prematurely collapsing midtones.
- **Common Traps:** Global median luminance shifts whenever framing changes (Tier C). Auto-exposure
  post-processes offset ~50–60% of raw light edits — lock exposure during lighting passes!

---

### 4. Contrast *(Weight: 8 — Dynamic Range, Tone Curve, Local Fold/Crease Contrast)*

- **Industry-Standard Quantitative Methods:**
  - Global stop span `P90 − P10` (in EV) and contrast ratio `span_render / span_gold`.
  - **Quantile-matched Tone Transfer Curve** (`P1..P99` Render EV vs Gold EV) decomposing errors
    into **Toe** (`< P20`), **Midtone Slope / Gamma** (`P20–P80`), and **Shoulder** (`> P80`).
  - **Local Dynamic Range & Crease Contrast** (`P90 / P10` and `std_ratio` inside a single material
    such as crumpled fabric, foliage, or brickwork — catches "flat 3D-world" surfaces whose median EV
    matches Gold while lacking deep fold shadows!).
  - Crushed-shadow percentage (`Y_ire < 2`) and clipped-highlight percentage (`max(RGB) >= 0.996`).
- **Starting Tolerances:** Global stop-span ratio `0.92–1.08`; local `std_ratio` in hero regions
  `0.85–1.15`.
- **Visual Diagnostics:** Side-by-side Luma Waveforms (`3_scopes.png`) + Quantile Tone-Curve plot
  (`4_*`) with Toe/Mid/Shoulder bands and `y = x` identity line.
- **Lookdev Inspection Protocol:**
  1. Explicitly name WHICH curve region differs: lifted/crushed toe, flat/steep midtone gamma,
     hard/soft highlight shoulder, or collapsed local crease/fold contrast.
  2. Inspect black floor neutrality: neutral, cool/warm tinted, or milky?
  3. Check highlight roll-off: smooth filmic desaturation (AgX / ACES / Naka-Rushton) vs harsh
     digital channel clipping.
- **Common Traps:** Atmospheric haze grows with depth, whereas a lifted toe elevates foreground and
  background blacks equally. An OCIO / view-transform mismatch bends every material identically.

---

### 5. Lighting *(Weight: 12 — Sources, Direction, Key:Fill, Shadows, Distribution)*

- **Industry-Standard Quantitative Methods:**
  - **Key-to-Fill ratio** in stops between lit and shadow faces of matched forms.
  - Cast shadow vector angle (deg) and **penumbra softness**.
  - Inverse-square light-pool falloff rate across floors/walls.
  - **Highlight Spatial Distribution:** bright-pixel area (`%`), **`largest_blob_share`**, and
    **`cells_lit_of_64`**.
  - CGI Light-Group linear AOV isolation.
- **Starting Tolerances:** Key-to-fill within `<= 0.5 EV`; shadow direction within `<= 10°`;
  highlight spread matching Gold's distribution profile, not merely total bright-pixel count.
- **Visual Diagnostics:** Matched-region EV deltas, 1-stop Zone map, highlight spread metrics, and
  (for CGI) per-light-group solo contact sheets.
- **Lookdev Inspection Protocol:**
  1. Inventory every visible & implied light source: direction, apparent size, Kelvin/hue, and
     physical motivation (verify permanent world consistency — no hidden per-shot teleporting lamps!).
  2. Bidirectional lighting diff: *"What is lit in Gold but dark in Render? Vice versa?"*
  3. Check bounce/GI fill color and **contact shadows** anchoring shoes, tires, props, and furniture.
  4. For emissive sources, evaluate **stroke core, edge contrast, halo, backing, and spill** separately
     (verify hard photometric gates don't accidentally clamp below Gold's own range).
- **Common Traps:** Blaming shader albedo when lighting is at fault. Also watch for scalar
  bright-pixel gates passing while 68% of highlights clump in one blown-out patch.

---

### 6. Colour *(Weight: 10 — Perceptual Accuracy, White Balance, Chroma, Split-Tone)*

- **Industry-Standard Quantitative Methods:**
  - **CIEDE2000 ($\Delta E_{00}$, ISO/CIE 11664-6)** on matched atlas regions (`< 1.0` imperceptible;
    `1.0–3.0` JND; ISO 12647-7 `<= 2.5` avg / `<= 5.0` max).
  - **OKLab / Oklch decomposition** (`dL`, `dC`, `dh_deg`) — avoids CIELAB's blue-to-purple hue twist.
  - **Layout $\Delta E_{00}$ (4% Gaussian blur in linear light)** for Tier C macro color massing.
  - **Sliced Wasserstein Distance (SWD)** in OKLab (translation-invariant palette distance).
  - **Split-tone quartile chroma (`shadow_ab` `< P25` vs `high_ab` `> P75`)**.
  - **ITU-R BT.2124 ($\Delta E_{\text{ITP}}$)** in **ICtCp** for HDR / WCG linear EXRs.
  - **EBU Tech 3320** grayscale white-point tracking ($\Delta u'v' < 0.003$).
- **Starting Tolerances:** Matched-region `dE00 <= 3.0` passes; `> 6.0` = P1; `> 10.0` on a hero
  color = P0; hue angle `|dh_deg| <= 5°` (for chromatic patches `C > 0.02`).
- **Visual Diagnostics:** Broadcast **Vectorscope** (123° skin-tone I-line) + **RGB Parade**
  (`3_scopes.png`), Layout ΔE2000 heatmap (`4_*`), and Tier A/B pixel ΔE2000 map.
- **Lookdev Inspection Protocol:**
  1. Always decompose color error into **Lightness (`dL`)**, **Chroma (`dC`)**, and **Hue (`dh`)**.
  2. Check **neutrals first** (concrete, asphalt, white signage, greys) to isolate global cast.
  3. Check **memory colors** (skin along 123° line, foliage, sky, wood, brick) and dark neutrals
     (cool charcoal vs warm muddy brown).
  4. Check **emissive halos/spills** as well as white-hot cores.
- **Common Traps:** Uniform tint across all neutrals is white balance / post-grade, not 15 broken
  materials. Conversely, one wrong object under neutral light is material albedo.

---

### 7. Material Response *(Weight: 10 — BRDF, Roughness, Specular, Fresnel, Parity)*

Separates *how a surface interacts with light* (optics/BRDF) from *what pattern is on it* (Texture).

- **Industry-Standard Quantitative Methods:**
  - Specular highlight angular width (roughness proxy) and specular-to-diffuse peak ratio.
  - Grazing-angle **Fresnel reflectance rise** (dielectric IOR / wet clearcoat film vs dry diffuse).
  - Reflection spatial continuity / fragmentation across wet/glossy surfaces.
  - CGI AOV pass isolation: `Roughness`, `Normal`, `Glossy Direct/Indirect`, `Diffuse Color` vs
    `Glossy Color`.
- **Visual Diagnostics:** Matched-scale highlight crops, CGI Roughness/Normal/Glossy AOV contact sheets.
- **Lookdev Inspection Protocol:**
  For every hero material, answer six checks:
  1. **Conductor vs Dielectric:** tinted specular + near-black diffuse vs white/light specular + colored diffuse?
  2. **Roughness lobe:** tight mirror glint, satin sheen, or broad chalky diffuse?
  3. **Wetness physics & breakup realism:** genuine clearcoat/puddle layer with darkened wet albedo AND
     organic breakup — watch BOTH fake dry diffuse AND "anti-realist" overly smooth CG glassiness!
  4. **Micro-roughness & grazing-contour breakup:** realistic variation across scuffs, oil, folds,
     and seams vs uniform CG plastic?
  5. **Edge wear & bevel catch-lights:** physical bevels catching highlights vs razor-sharp CG edges?
  6. **Intra-scene parity (`F10`):** does every surface match the physical finish standard of adjacent
     hero assets (no smooth clay or untextured backing sitting beside detailed PBR surfaces)?
- **Common Traps:** A glossy/metallic material often looks dull solely because **nothing bright sits
  in its reflection hemisphere**. Check `Glossy Indirect` before lowering roughness.

---

### 8. Texture *(Weight: 8 — Micro-Detail, Spatial Frequency, Pattern Grammar, Motivated Wear)*

- **Industry-Standard Quantitative Methods:**
  - **Flat-Area Micro-Texture RMS Ratio (`micro_ratio`):** RMS of luminance detail finer than 5 px
    strictly away from strong edges (`Sobel < 5`, mid-luminance `14–236`) at native resolution.
    *Catches OIDN denoiser smear that fools PSNR and Laplacian variance.*
  - **Radial 2D FFT Power Spectrum Distance** (shared Nyquist, native unresampled pixels).
  - **DISTS (Deep Image Structure and Texture Similarity)** for shift-tolerant stochastic textures.
  - **Flat-Swatch Pattern Grammar (`pattern_probe.py`):** 2D autocorrelation repeat periods `(dx, dy)`,
    directional FFT peaks, motif size distribution, stroke thickness (distance transform), component
    connectivity, nearest-neighbor clustering, and coverage. **Run on flat source textures/swatches,
    never lit perspective walls!**
  - **Boundary-Ageing Profile (`structure_probe.py`):** wear/grime intensity as a function of
    distance from architectural seams/corners (`F11`).
- **Starting Tolerances:** `micro_ratio` in `0.88–1.15` *(exempt on motion-blurred peripheral regions
  when a motion-blur lock applies)*; radial high-frequency ratio within `±15%`.
- **Visual Diagnostics:** High-pass `×3` gain (`6_texture_energy.png`), matched-scale native tiles,
  flat source swatch comparisons (`pattern_*.png`).
- **Lookdev Inspection Protocol:**
  1. Declare **pattern periodicity intent** (`periodic | staggered_periodic | quasi_periodic |
     stochastic | unique`). An unintentional repeat on asphalt/brick is a tiling bug; a *missing*
     repeat on manufactured wallpaper/tiles is a pattern-scale bug!
  2. Check **real-world feature scale** (brick height, fabric weave, aggregate size, wallpaper drop width).
  3. Check **motif preservation** after density/color edits (motif size, stroke weight, connectivity,
     repeat period).
  4. Check **motivated boundary wear (`F11`)** (grime highest in corners/timber junctions tapering
     over ~10–15 cm, splash grit low on sills) vs random floating procedural dirt.
  5. Inspect flat mid-tone stationary surfaces at 1:1 for **OIDN watercolor smear** or UV stretch.
- **Common Traps:** Artificial post-sharpening and heavy grain inflate `micro_ratio` even when real
  surface texture is blurry. Conversely, physically accurate camera walking motion blur lowers
  `micro_ratio` on close passing walls without indicating a material defect.

---

### 9. Detail Replication *(Weight: 8 — Inventory, Typography/Containment, Fine 3D Craft)*

> **No-Photometric-Vouching Rule:** Any score `> 8.0` MUST cite passing `form_attestation` entries
> (or containment/inventory checks) — NEVER colour/EV telemetry alone.

- **Industry-Standard Quantitative Methods:**
  - **Fixed Gold + Asset Inventory Checklist:** Precision and Recall (penalize invented clutter as well
    as omissions).
  - **Typography, Containment & Optical Centering (`F6`):** Exact character/OCR accuracy, font weight,
    script authenticity, **zero bounding-box overflow**, per-side margin padding, and optical centering
    inside frames/rims (`structure_probe.py`).
  - **Join & Termination Craft (`F3`):** Real 3D tubes, brackets, trims, fasteners, flush seams, and
    clean terminations vs floating strips or flat decals.
- **Visual Diagnostics:** Matched-scale crops + `interface_*.png` macros for every checklist item.
- **Lookdev Inspection Protocol:**
  1. Audit strictly against the frozen inventory and `assets.json` part list.
  2. Check every sign, label, bezel, and frame for text overflow, clipping, or off-center placement.
  3. Verify fine geometry joins, attachments, and terminations end to end.
- **Common Traps:** Dumping generic extra clutter raises busyness while harming visual hierarchy.

---

### 10. Atmosphere & Depth *(Weight: 5 — Haze, Steam, Rain, Aerial Perspective)*

- **Industry-Standard Quantitative Methods:**
  - Depth-stratified black-level (`P10` EV) and chroma/hue shift across **Near / Mid / Far** bands.
  - Contrast attenuation vs distance (`local_rms(far) / local_rms(near)`).
  - Particulate streak length, angle, optical density, and backlight visibility.
- **Visual Diagnostics:** Near/Mid/Far depth checks; CGI `Mist` / `Depth` / `Volume` AOV passes.
- **Lookdev Inspection Protocol:**
  1. Does black level lift progressively with distance at the same rate and tint as Gold?
  2. Does steam/mist physically **occlude** background contrast and scatter backlight naturally
     (distinguishing intentional atmospheric veiling covered by locks from flat volume-box clipping
     or opaque whiteout artifacts)?
  3. Are rain streaks / airborne particles visible primarily where backlit against dark backgrounds?
- **Common Traps:** Volumetric density, bright world background, lens bloom, and lifted post toe all
  brighten distant shadows. Also never remove owner-approved atmospheric atmosphere (e.g. steam/fog)
  solely because a static Gold still happened to show an unobstructed background figure — resolve
  intent first!

---

### 11. Image Integrity *(Weight: 4 — Primarily a Hard Veto Gate)*

> **No-Photometric-Vouching Rule:** Any score `> 8.0` MUST cite passing `form_attestation` checks
> for `F2–F4` integrity — never pixel clip/crush percentages alone.

- **Industry-Standard Quantitative Methods:**
  - Firefly / hot-pixel count, NaN / Inf pixel check (EXR), alpha/void holes.
  - Broadcast legal/safe bounds (**EBU R103**: 8-bit `5–246`), channel clipping `%`, shadow crush `%`.
  - Banding / posterization detection (**CAMBI**).
  - Noisy vs denoised pass residual check (OIDN/OptiX hallucination or smeared fine geometry).
  - **Geometric & Assembly Integrity (`F2–F4`):** Concave dents on convex panels, floating/detached
    trim, seam-crossing impossible mounts, mesh interpenetration, shadow terminator faceting, UV
    seam rips, light leaks through solid walls, stair-step aliasing.
- **Visual Diagnostics:** Noisy vs denoised 1:1 split crops; clip/crush mask; clay + raking-light
  asset sheets; `interface_*.png` join macros.
- **Common Traps:** Never faithfully reproduce AI/compression artifacts present in Gold — log them
  under `layer: "reference"` and execute physical realism instead.

---

### 12. Stylistic Match *(Weight: 5 — Visual Hierarchy, Balance, Medium Authenticity)*

- **Industry-Standard Quantitative Methods:**
  - Weak holistic signals: **DISTS**, **CLIP / DINOv2** cosine similarity, saliency rank correlation.
  - Visual-mass balance & negative-space distribution (`7_squint_hierarchy.png`).
- **Visual Diagnostics:** Side-by-side **thumbnail (160 px)**, **desaturated greyscale**, and **4%
  blurred** pairs (`7_squint_hierarchy.png`) + unprimed clean candidate (`0b_render_clean.png`).
- **Lookdev Inspection Protocol:**
  1. **Squint / Thumbnail Hierarchy Test:** Where does the eye land 1st, 2nd, and 3rd? Does Render
     match Gold's focal priority order AND maintain whole-frame compositional balance (`F7`)?
  2. **Medium Authenticity:** Does it read as the exact target medium (35mm candid night film,
     architectural photo, crisp UI, stylized illustration) without synthetic hyper-cleanliness?
  3. **The "3 Concrete CG Tells" / Weakest Three Test:** Name up to three concrete, fixable physical
     or structural cues that betray synthetic origin (e.g. *"identical clone row"*, *"floating door
     trim"*, *"razor-sharp 90° curb edges"*, *"zero crevice grime along timber skirt"*).
- **Common Traps:** Never leave Stylistic Match as vague prose ("feels less cinematic"). Every finding
  MUST cite a concrete observable cue or root-cause layer.

---

### 13. Consistency *(Scored Per Set / Sequence — Cross-Shot, World Permanence & Temporal Gate)*

- **Industry-Standard Quantitative Methods:**
  - Same-asset cross-shot `dE00`, `d_ev`, AND geometric/identity parity across all shots & angles.
  - **Permanent World Consistency:** Verify zero hidden flown set pieces, per-shot teleporting lights,
    or geometry swaps between views unless explicitly authorized.
  - **Video / Temporal:** Optical-flow warped frame-to-frame error, **Netflix VMAF** + **CAMBI**,
    motion-blur shutter consistency, biomechanical cadence/acceleration/contact stability (zero foot
    sliding, natural inertia & follow-through), opening/closing bookend continuity, and **holdout +
    off-hero frame fidelity**.
- **Visual Diagnostics:** Single-asset cross-shot contact sheet (`cross_view_*.png`); off-hero frame
  strip; temporal frame-difference strip.
- **Lookdev Inspection Protocol:**
  1. Does every shared hero asset keep identical proportions, detailing, color, lettering, and wear
     across every angle and shot?
  2. Do lighting, architecture, and contact stay physically permanent across camera motion?
  3. Do off-hero and holdout frames avoid billboard cheats, clone trains, or missing bookend poses?
- **Common Traps:** Independently generated Gold stills frequently contradict each other across
  angles. Record **one canonical physical world decision** in `locks.json` so implementers never
  build flown hacks or oscillate between shots.

---

## Root-Cause Triage Table (Mandatory Before Blaming Any Layer)

Before assigning `root_cause.layer`, match the observed pattern against this table and record a
**rejected alternative** plus a **discriminating test**:

| Observed Pattern | Most Likely Root Cause | Confirming / Discriminating Test |
|---|---|---|
| Silhouette, dent, or proportion error appears in **BOTH neutral clay and beauty** | **Geometry / Topology** (`geometry`) | Inspect orthographic + clay + raking-light views (`asset_sheet`) before touching camera or shaders |
| Defect on one curved/parametric panel (e.g. hood) | **Shared Parametric Formula / Generator** (`geometry`) | Immediately **sweep sibling panels** (e.g. trunk, roof, opposite side) sharing the same function |
| Standalone 3D asset matches spec/photos, yet looks wrong in delivery frame | **Camera FoV, Pose, Stance, or Occlusion** (`camera` / `layout`) | Compare isolated orthographic view against delivery camera projection & occlusion rays |
| Individual parts have correct dimensions, yet sit misaligned, floating, or crossing seams | **Assembly Transform / Interface Join** (`geometry` / `layout`) | Inspect `interface_*.png` macro + local coordinate anchors & seam/mount bounds |
| Anatomy/prop exists in mesh audit, yet reads missing or broken in render | **Occlusion, Sleeve/Cloth Overlap, Grip Tangent, or Lighting** (`geometry` / `light`) | Inspect unoccluded close-up + verify wrist/hand local tangent frame (`u_tan`) & shadows |
| Micro-texture RMS (`micro_ratio`) matches Gold, yet surface feels wrong (mural vs repeat, broken motifs) | **Pattern Grammar / UV Scale / Topology** (`texture`) | Run `pattern_probe.py` on **flat source swatch** vs baseline (`period`, `motif_size`, `stroke`, `connectivity`) |
| Isolated object or move looks physically valid, yet full shot feels awkward/unbalanced | **Whole-Frame Staging / Newly Exposed Surface** (`layout`) | Compare full-frame `7_squint_hierarchy.png` before/after + inspect every newly revealed background area |
| Every region is off by nearly the same constant `d_ev` | **Exposure** (`post` / camera EV) | Scale linear EXR by `-d_ev` on CPU without re-rendering |
| Error varies strongly with brightness band (toe/mid/shoulder), independent of material | **Tone Curve / View Transform** (`post`) | Inspect `4_*` quantile curve; compare linear EXR |
| All neutral surfaces shift by the same OKLab `(da, db)` vector | **White Balance / Global Grade** (`post`) | Apply Bradford/CAT16 chromatic adaptation on CPU and re-check `dE00` |
| Multiple distinct materials under one lamp/area shift together | **Specific Light Source** (`light`) | Solo or toggle that light group (or linear light-group AOV) |
| One material is wrong under *multiple* lights/shots while neighbors match (or flat `p90/p10` fold contrast) | **Material Albedo / Roughness / Normal-AO Map** (`material`) | Inspect `DiffCol` / `Roughness` / `Normal` AOVs and confirm UV normal/AO maps are wired |
| Black level lift or color veil increases monotonically with distance | **Atmosphere / Haze / Sky** (`atmosphere`) | Compare Near / Mid / Far `P10` EV against `Mist` / `Depth` pass |
| Fine detail is present in raw/noisy render but vanishes in stationary final image | **Denoiser Over-Smoothing** (`post` / sampling) | Compare noisy vs denoised beauty at 1:1 (confirm camera velocity == 0 so walking blur isn't misdiagnosed!) |
| Fine detail vanishes **only** on close peripheral surfaces during camera travel | **Physical Cinema Motion Blur** (`camera` / lock check) | Check camera speed × shutter time + verify stationary optical-axis surfaces stay crisp; check motion-blur lock |
| Near and far objects have *different* size error ratios | **Camera Focal Length / Position** (`camera`) | Solve vanishing points / eye height before editing geometry |
| Glossy/metallic material looks dull despite low roughness | **Missing Reflection Environment** (`light` / `layout`) | Check `Glossy Indirect` pass / reflection dome before lowering roughness |
| Highlight pixel count matches Gold, yet scene looks flat or blown-out | **Highlight Spatial Clumping** (`lighting` / `material`) | Inspect `hot` stats (`largest_blob_share`, `cells_lit_of_64`) + Zone map |
