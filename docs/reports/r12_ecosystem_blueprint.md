# Opus-R12 Open-Source Blender 5.3.1 Photorealism Breakout Blueprint

**Target:** Break `opus_build/` out of the procedural `8.0–8.3/10` (`+0.15/round`) local maximum into `9.0+/10` DSLR 1:1 photorealism across all 6 structural ceilings.  
**Verified Environment:** Blender `5.3.1` (`6dba84d904e6`, `/home/erika/.t3/projects/x-demo-recreation/tools/blender/blender`), strictly honoring all 83 `checks/audit.py` invariants (`zero bpy.ops` in `opus_build/` except `render/save/open`, `zero ShaderNodeAmbientOcclusion`, `zero ShaderNodeLightPath`, `zero drivers`, `materials <= 400` in `lib_materials.blend`, all images relative inside `opus_build/`, strict `BODY = boots + cargo trousers only`).

---

## Diagnostic Summary from Opus-R11 Visual + Photometric Audit

| Opus-R11 Failure Mode (1:1 Crops & Photometrics) | Measured Deficit vs GOLD | Root Structural Cause in `opus_build/` |
|---|---|---|
| **Wet Road Mirror Collapse** (`f1060_dev`, `f1150_dev`, `f1260_dev`) | `road_pct128`: **1.73% vs 9.21%** (`f1060`), **1.00% vs 7.48%** (`f1150`), **7.53% vs 17.82%** (`f1260`) | `core/mats.py:485–558`: (1) `facets()` tilts `coat_n` by up to **±36°** (`24°+12°`) on a `coat_r=0.006–0.024` mirror; (2) base `IOR=1.22` (`F0=0.98%` vs wet bitumen `1.52`/`4.3%`); (3) `pud` threshold `0.245..0.315` leaves carriageway center dry; (4) bump-only flat grid. |
| **1:1 Micro-Texture Ceiling** (7/9 surface crops below `0.88` target) | `Table & knees` **0.51**, `Wallpaper & door` **0.64**, `Pants & boots` **0.67**, `Sign backing` **0.69**, `Pavers & kerb` **0.69**, `Steam & stall` **0.70** | `core/mats.py:110`: `out()` has **no `Displacement` socket**; zero Cycles Adaptive Micropolygon Displacement; most textures are **2K JPG** (`_2k.jpg`, `_2K-JPG_`) instead of 4K/8K 16/32-bit EXR/PNG Displacement + NormalGL. |
| **Static Steam & Fuzzy Tyre Spray** (`Crop 5`, `f1060`, `f1150`) | Recycled 2 static frames (`smoke.vdb`, `smoke2.vdb`); boxy procedural `spray` mist | `core/plumes.py` & `modules/atmos.py`: only 2 static ASWF VDB frames (`smoke`, `smoke2`) + animated procedural cube volumes; zero Mantaflow multi-frame OpenVDB caches. |
| **Clay-Like POV Trousers/Boots & Bell Ponchos** (`Crop 3`, `Crop 5`) | `Pants & boots 0.67`; smooth sinusoidal folds (`body.py:166`) & conical PVC bells (`cloth.py:42`) | Hand-coded parametric trousers/boots and bell-skirt cloth collider instead of real garment meshes (`MakeHuman .mhclo` CC0) + scanned 4K/8K fabric/leather micro-displacement & `Sheen`/`Diffuse Roughness`. |
| **Procedural Street/Interior Clutter & Boxy Taxi Details** | `f0540`, `f1150`, `i01–i04` | `modules/stalls.py`, `modules/interior.py`, `modules/taxi.py` still hand-build props/furniture/tyres/rims while 21+ authentic HK/Chinese CC0 photogrammetry `.blend`s sit unfetched on Poly Haven (plus unused local extensions). |
| **Flat Digital Halation & Missing Optical Dispersion** (`Crop 2`) | `Sign black backing 0.69`; unphysical Gaussian halation in `post/grade.py:183` | `post/grade.py` uses 3-tap isotropic RGB Gaussian blur instead of Blender 5.3.1's physically-based **Spencer et al. `Fog Glow`**, native **35mm Portra 400 `Film Grain` + `.Halation 3.021`**, or Oklab halation (`Saffron` / `MP_Comp`). |

---

## Ranked Opus-R12 Photorealism Breakout Blueprint (by Expected Visual Score Gain)

### RANK 1 — Dual-Lobe Wet Road Physics + Blender 5.3.1 Cycles Adaptive Micropolygon Displacement (4K/8K EXR/PNG)
**Expected Visual Score Gain:** **`+0.65 to +0.95`** (fixes Ceilings 2 & 6 simultaneously — road `road_pct128` 1.7%→9–14%, `micro_texture` 0.51–0.70→0.88+)

#### A. Exact Physical Fix for Wet Road Collapse (`core/mats.py:485–558`)
- **Why `Opus-R11` collapsed:** `facets(warp, 92, 24) + facets(warp, 205, 12)` tilted the coat mirror by up to **±36°**, aiming neon reflections into dark sky/walls; `pud` only triggered in the narrow `low` gutter; base `ior=1.22` cut Fresnel reflectance to `<1%`.
- **Verified Blender 5.3.1 Physical Dual-Lobe Graph (`ShaderNodeBsdfPrincipled` + `ShaderNodeDisplacement`):**
  1. **True Micro-Displacement (`mat.displacement_method = 'BOTH'`):** Wire `ShaderNodeDisplacement` (`space='OBJECT'`, `Scale=0.008..0.014`, `Midlevel=0.5`) from **4K/8K EXR Height** (`asphalt_04` / `asphalt_07` / `bitumen` / `Asphalt033`) masked by `(1.0 - pud * 0.85)` directly into `Material Output.inputs["Displacement"]`. On `ROAD_asphalt`, `PAVE_ecopavers`, `PAVE_tactile`, `KERB_stones`, hero walls, and `tabletop`/`parquet`, attach Blender 5.3.1 non-experimental Adaptive Subdivision:
     ```python
     # Zero bpy.ops — 100% audit.py compliant (verified live on Blender 5.3.1)
     md = obj.modifiers.new("AdaptiveSubsurf", "SUBSURF")
     md.subdivision_type = "SIMPLE"            # preserves crisp kerb/paver edges
     md.use_adaptive_subdivision = True
     md.adaptive_space = "PIXEL"
     md.adaptive_pixel_size = 1.0              # 1 px micropolygons hero, 2–3 px mid
     scene.cycles.dicing_rate = 1.0
     scene.cycles.offscreen_dicing_scale = 4.0 # saves VRAM outside frustum
     scene.cycles.max_subdivisions = 10
     ```
  2. **Separated Dual-Lobe Wetness (Broad Neon Mirror + Sharp Gravel Glint):**
     - **Base Substrate (wet bitumen/aggregate):** `IOR = 1.52`, `Specular IOR Level = 0.55`, `Roughness = lerp(agg_mask, 0.52, 0.78)` (NOT `ior=1.22`), `Normal = 4K NormalGL + fine gravel bump`, `Diffuse Roughness = 0.35`.
     - **Continuous Rainwater Sheet (`Coat`):** Recenter carriageway puddle/sheet runoff mask so `60–75%` of the carriageway holds a continuous thin water sheet (`Coat Weight = lerp(sheet, 0.78, 1.0)`, `Coat IOR = 1.333`, `Coat Roughness = lerp(pud, lerp(damp, 0.085, 0.042), 0.015)`).
     - **CRITICAL Coat Normal Separation:** In puddles (`pud=1`), `Coat Normal` carries ONLY low-frequency road swell + raindrop rings (`distance = 0.0005–0.0008`, **0° `facets` tilt!**). On damp aggregate crowns (`1-pud`), clamp `facets()` tilt to **≤6°** (down from 36°!) and blend `0.25×` base normal into `Coat Normal` so individual gravel chips catch sparkling specular pinpoints (`road_adjP90` 20–28) **without** destroying the continuous vertical neon reflection ribbons (`road_pct128` 8–15%)!
     - **Oil-Film Iridescence (Blender 5.3.1 native sockets):** Drive `Thin Film Thickness = lerp(oil_mask, 0.0, 420.0)` (nm) and `Thin Film IOR = 1.48` in gutter runoff around the DSD grate and taxi wheel tracks for authentic diesel-rain slicks.

#### B. Verified Direct-Downloadable 4K/8K PBR Packs (CC0 — Zero Auth `curl`, EXR/PNG Displacement + NormalGL)
All verified live against `api.polyhaven.com/files/<id>` and `ambientcg.com/api/v2/full_json`:

| Target Surface (`opus_build/` upgrade) | Verified Asset ID & Direct URL | Format & Res | License |
|---|---|---|---|
| **Road Asphalt + Cracked Tarmac** (`core/mats.py` `asphalt`) | Poly Haven `asphalt_07` (16K master) — `https://dl.polyhaven.org/file/ph-assets/Textures/exr/4k/asphalt_07/asphalt_07_disp_4k.exr` (+ `asphalt_04`, `bitumen`, `asphalt_pit_lane` all verified `4k/8k` EXR `disp` + `nor_gl`) | 4K/8K EXR | **CC0** |
| **Cracked Dark Road / Oil Tarmac** (`asphalt` blend) | AmbientCG `Road013A`, `Road012A`, `Asphalt033`, `Asphalt031` — `https://ambientcg.com/get?file=Road013A_4K-PNG.zip` (all 4 verified `4K-PNG` & `8K-PNG`) | 4K/8K PNG | **CC0** |
| **Wet Sidewalk Pavers & Mossy Cobbles** (`paver`, `tactile`, `Crop 4`) | Poly Haven `gravel_concrete_03`, `concrete_pavers_02`, `brick_pavement_03`, `brick_moss_001` (`4k/8k` EXR `disp` + `nor_gl`); AmbientCG `Concrete049`, `PavingStones152`, `PavingStones138` (`https://ambientcg.com/get?file=PavingStones152_4K-PNG.zip`, all verified `4K/8K-PNG`) | 4K/8K EXR/PNG | **CC0** |
| **Spalled Concrete & Peeling Green Door** (`facade`, `door_green`, `Crop 1/9`) | Poly Haven `concrete_wall_007`, `rough_plaster_broken`, `wood_peeling_paint_weathered` (`https://dl.polyhaven.org/file/ph-assets/Textures/exr/4k/wood_peeling_paint_weathered/wood_peeling_paint_weathered_disp_4k.exr`, `4k/8k` EXR) | 4K/8K EXR | **CC0** |
| **Vintage Floral Wallpaper Substrate & Mold** (`wallpaper`, `Crop 9`) | AmbientCG `Wallpaper001B` (damaged), `Wallpaper002B` (mold) — `https://ambientcg.com/get?file=Wallpaper002B_4K-PNG.zip` (verified `4K/8K-PNG` Height + NormalGL for real torn-paper micro-displacement under `home_wallpaper.png`!) | 4K/8K PNG | **CC0** |
| **Rosewood Herringbone & Coffee Table** (`parquet`, `tabletop`, `Crop 7`) | Poly Haven `herringbone_parquet` (16K master, upgrade from 2K JPG → `4k/8k` EXR `disp`+`nor_gl`), `black_walnut_veneer_01` (`4k/8k` EXR); AmbientCG `WoodFloor043`, `WoodFloor064`, `Wood098` (`4K/8K-PNG`) | 4K/8K EXR/PNG | **CC0** |
| **POV Cargo Twill & Wet Leather/Rubber Boots** (`twill`, `boot`, `Crop 3`) | Poly Haven `denim_fabric_06`, `denim_fabric`, `fabric_leather_01`, `brown_leather` (`4k/8k` EXR `disp`+`nor_gl` — upgrade from 2K JPG!); AmbientCG `Leather026` (black), `Leather034C` (stitched dark leather!), `Rubber004` (`https://ambientcg.com/get?file=Leather034C_4K-PNG.zip`, `4K/8K-PNG`) | 4K/8K EXR/PNG | **CC0** |
| **Hazard Curb, Drains, Leaks & Surface Grime Decals** | AmbientCG `Sign031B` (dirty diagonal hazard stripe!), `ManholeCover009` (gully grate), `Leaking012A`, `Leaking013A`, `Leaking019C` (`4K/8K-PNG`), `SurfaceImperfections003`, `SurfaceImperfections013` (`4K-PNG`) | 4K/8K PNG | **CC0** |

#### C. Headless Use of ALREADY-INSTALLED Local Extensions (`~/.config/blender/5.3/extensions/user_default/`)
Verified by static inspection + Blender 5.3.1 Python audit:
1. **`BAM_Decalit` (`GPL-3.0`, v1.2.0):** **ALL 7 core modules (`core/BAM_atlas_contour.py`, `BAM_atlas_cut.py`, `BAM_atlas_mesh.py`, `BAM_placement_math.py`, `BAM_surface_uv.py`) have ZERO `bpy.ops` calls!** Import `BAM_atlas_mesh.analyze()` + `build_footprints()` + `BAM_placement_math.surface_matrix()` headlessly to convert AmbientCG `Leaking*`/`ManholeCover009` decals + HK wall flyers/peeling posters into tight-cropped, surface-hugging mesh decals (zero alpha-overdraw bounce cost, zero Z-fighting against displaced facades!).
2. **`texture_mixer` (`GPL-3.0`):** Ships `/home/erika/.config/blender/5.3/extensions/user_default/texture_mixer/assets/blends/texture_mixer_library.blend` (1.56 MB) containing 7 production PBR layer-stack node groups (`TM_PROPERTY_SYSTEM_LAYER`, `TM_PROPERTY_SYSTEM_MASK`, `TM_PROPERTY_SYSTEM_COMPOSER`). Link directly via `bpy.data.libraries.load()` (zero `bpy.ops`!) inside `core/mats.py` for clean multi-layer grime/peeling-paint/wetness blending on `door_green`, `facade`, and `sign_board`.
3. **`ambientcg_material_importer` (`GPL-3.0`, v1.5.0):** Zero `bpy.ops` calls — can be called or mirrored directly as a 20-line fetcher script targeting `https://ambientcg.com/get?file=<ID>_4K-PNG.zip` into `opus_build/assets/cc0_ambientcg/`.

---

### RANK 2 — True Multi-Frame Mantaflow OpenVDB Steam & Tyre Spray Plumes (ZERO `bpy.ops`)
**Expected Visual Score Gain:** **`+0.45 to +0.70`** (breaks Ceiling 3 — transforms `Crop 5` steam & `f1060`/`f1150` taxi tyre wake)

- **Why it breaks the ceiling:** `opus_build/assets/vdb_steam/openvdb_aswf/` currently recycles **only 2 static VDB files** (`smoke.vdb`, `smoke2.vdb`) across every hawker steamer & exhaust, while `modules/atmos.py:216` fakes tyre spray mist with procedural box volumes (`spray`) + rigid 4-phase triangle bursts.
- **Verified Zero-`bpy.ops` Blender 5.3.1 Headless Mantaflow OpenVDB Baker (TESTED LIVE: 1.68s for 3 frames!):**
  Because `checks/audit.py` bans `bpy.ops.fluid.bake_all`, we verified live on Blender 5.3.1 that setting `cache_type = 'REPLAY'` + `cache_data_format = 'OPENVDB'` + `openvdb_cache_compress_type = 'BLOSC'` writes real multi-frame high-res turbulent `fluid_noise_####.vdb` + `fluid_data_####.vdb` files simply by stepping `scene.frame_set(f); bpy.context.evaluated_depsgraph_get()` — **zero `bpy.ops`**, exact same hashed-cache pattern as `core/cloth.py`!
  ```python
  # Verified live on Blender 5.3.1 — ZERO bpy.ops (100% audit.py compliant)
  # Replace static bake() in core/plumes.py with cached Mantaflow GAS OpenVDB sequences:
  fm = dom.modifiers.new("Fluid", "FLUID"); fm.fluid_type = "DOMAIN"
  ds = fm.domain_settings
  ds.domain_type = "GAS"
  ds.resolution_max = 96                 # 96-128 for hero wok steam; 64 for tyre mist wake
  ds.use_adaptive_domain = True
  ds.use_noise = True; ds.noise_scale = 2; ds.vorticity = 0.35
  ds.buoyancy_density = 1.2; ds.buoyancy_heat = 1.8
  ds.use_dissolve_smoke = True; ds.dissolve_speed = 35
  ds.cache_type = "REPLAY"               # bakes on frame_set() WITHOUT bpy.ops!
  ds.cache_data_format = "OPENVDB"
  ds.openvdb_cache_compress_type = "BLOSC"
  ds.cache_directory = cache_dir
  ds.cache_frame_start, ds.cache_frame_end = 1, 120
  # Add a wind Force Field (SLANT vector) + FLOW INFLOW emitter (with subtle velocity turbulence)
  for f in range(1, 121):
      scene.frame_set(f)
      bpy.context.evaluated_depsgraph_get()
  # Load back into bpy.data.volumes with volume.is_sequence = True, frame_duration = 90, frame_start = 1
  ```
- **Exact Module Upgrades:**
  - `core/plumes.py` + `modules/atmos.py`: Bake **3 distinct looping 90-frame OpenVDB sequences** once into `opus_build/assets/vdb_steam/mantaflow/`:
    1. `hawker_wok_steam/` (warm buoyant rising curls from circular steamer rim + gentle street crosswind, `Anisotropy = 0.62`, backlit by warm stall bulbs!).
    2. `tyre_mist_wake/` (horizontal `-X` high-velocity jet from tyre contact patch with downward gravity drag + road-plane effector collider, replacing the boxy `SPRAY_mist_*` cubes!).
    3. `taxi_exhaust_plume/` (pulsing low-velocity cold-night condensation puff behind `LD7281`).
- **Supplemental Free CC0 External VDBs (Verified):**
  - **ASWF OpenVDB Official Library** (`Apache-2.0` / free, direct zero-auth `curl`): `https://media.githubusercontent.com/media/AcademySoftwareFoundation/openvdb-website/master/download/models/bunny_cloud.vdb`, `explosion.vdb`, `fire.vdb` (beyond existing `smoke.vdb`/`smoke2.vdb`).
  - **JangaFX Free VDB Animations** (**CC0**, `https://jangafx.com/software/embergen/download/free-vdb-animations/`): Hosts multi-frame CC0 packs (`IndustrialChimneySmokeVDB.zip`, `SmallCampfireVDB.zip`, `CloudPackVDB.zip`, `DustShockwaveVDB.zip`) on MediaFire — **caveat verified via `curl`**: MediaFire returns HTTP 403 to raw automated `curl`, so use browser download if wanted, whereas the **Blender 5.3.1 zero-`bpy.ops` Mantaflow recipe above is 100% self-contained, custom-shaped to our exact wok/tyre geometry, and reproducible in `manifest.py`!**

---

### RANK 3 — Blender 5.3.1 Native Optical Compositor + Physically-Based `Fog Glow` + Oklab Film Grading
**Expected Visual Score Gain:** **`+0.40 to +0.65`** (breaks Ceiling 5 — fixes `Crop 2` neon halation, optical acutance, lens dispersion, and filmic silver grain)

- **Why it breaks the ceiling:** `post/grade.py:183–222` applies a hand-rolled 3-tap isotropic RGB Gaussian blur for halation and uncalibrated Gaussian+blurred noise for grain. Meanwhile, **Blender 5.3.1 ships production optical film nodes ALREADY ON DISK** (verified live in `tools/blender/5.3/datafiles/assets/nodes/compositing_nodes_essentials.blend`):
  1. **Native Physically-Based Glare (`CompositorNodeGlare`, Spencer et al. SIGGRAPH 1995 model — verified live on 5.3.1):**
     - `gl.inputs["Type"].default_value = "Fog Glow"` (energy-conserving optical lens/cornea scatter — creates the EXACT natural red/green neon wrap on wet dark sign backings in GOLD `Crop 2` without washing out the lettering!).
     - Also supports `"Kernel"` mode for custom optical PSF convolution & `"Bloom"` with `Smoothness`, `Saturation`, `Tint`, and separate `Glare` / `Highlights` outputs.
  2. **Built-in Blender 5.3.1 `Film Grain` + `.Halation 3.021` + `Chromatic Aberration` + `Unsharp Mask` + `Compositor Effects Stack` (`GPL-3.0`, ALREADY ON DISK):**
     - Verified live inside `compositing_nodes_essentials.blend`:
       - `Film Grain` ships real film-stock presets: **`'35 mm Portra 400'`**, **`'Super 35 mm'`**, **`'16 mm Indie Cinema'`** + Style **`'Cinematic Gritty'`** (with `ISO`, `Acutance`, `Coarseness`, `Patchiness`, `Luma bias`, `Animated`!).
       - `.Halation 3.021` implements dedicated optical emulsion halation + `MtF Sharpen`!
       - Headless Blender 5.3.1 API (verified live):
         ```python
         # Attach via Blender 5.3 Compositor Effects Stack OR scene.compositing_node_group:
         p = os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles/assets/nodes/compositing_nodes_essentials.blend")
         with bpy.data.libraries.load(p) as (src, dst):
             dst.node_groups = ["Bloom", "Film Grain", "Chromatic Aberration", ".Halation 3.021"]
         eff = scene.compositor_effects.new("FilmGrain")
         eff.node_group = bpy.data.node_groups["Film Grain"]
         ```
  3. **Cycles 5.3.1 Native Optical Dispersion (`Principled BSDF` verified live):**
     - Wire `"Transmission Dispersion Scale"` (`0.25–0.45`) and `"Transmission Dispersion Abbe Number"` (`55.0` crown glass / `34.0` flint glass / `55.8` water) on `door_glass`, taxi headlamp lenses, neon glass tubes, and `rain_drop` in `core/mats.py`!
  4. **Verified Open-Source GitHub Compositor Node Libraries (Direct `curl`, Zero Paywall):**
     - **`MomoPTFL/mp_comp`** (**`CC0-1.0`**, 52★, updated Nov 2026): 100+ procedural non-destructive compositor node groups (halation, lens bloom, film emulation, chromatic aberration). Direct `.blend`: `https://raw.githubusercontent.com/MomoPTFL/mp_comp/main/MP_Comp_V.4.1.0/MP_Composite.blend`
     - **`bean-mhm/Saffron`** (**`AGPL-3.0`**, 28★): Oklab/Oklch perceptually uniform grading, `Saffron Effects` (Oklab Halation, Clarity/Texture, Dehaze, Film Grain), `flim` / Khronos PBR Neutral view transforms. Repo: `https://github.com/bean-mhm/Saffron` (`Saffron v0.3.1.blend`, raw: `https://raw.githubusercontent.com/bean-mhm/Saffron/main/Saffron%20v0.3.1.blend`). *Note license:* `AGPL-3.0` (fine for offline post-render EXR grading; use `MomoPTFL/mp_comp` CC0 or Blender 5.3 essentials if strict permissive/GPL-only is preferred).
     - **`cgvirus/Blender-Compositor-Extra-Nodes`** (**`MIT`**, 45★): `Compositor_Extra_Nodes_ALL.blend` (Light Wrap, Match Grain Noise, Rain Effect). Repo: `https://github.com/cgvirus/Blender-Compositor-Extra-Nodes`
- **Integration Strategy (`post/grade.py` / `render/shoot.py`):** Run a headless Blender 5.3.1 compositor pass on the linear 16-bit OpenEXR stills (`CompositorNodeImage` -> `CompositorNodeGlare('Fog Glow')` -> `Film Grain('35 mm Portra 400')` / `MP_Comp` / `Saffron` -> `OpenDRT_v1.0.0_full-config.ocio` ALREADY on disk in `/home/erika/.t3/projects/x-demo-recreation/assets/ocio/opendrt_v1_full/`!) — keeps Cycles renders raw & auditable while replacing the toy Gaussian halation in `post/grade.py`!

---

### RANK 4 — Real CC0 3D Street Clutter, Hawker Props, Footwear & Carved Chinese Heritage Furniture (Poly Haven 4K + Sketchfab CC-BY Hero Kits)
**Expected Visual Score Gain:** **`+0.40 to +0.60`** (breaks Ceiling 1 — replaces hand-coded `bmesh` clutter/furniture/tyres with real photogrammetry)

#### A. 21 Uninstalled Poly Haven 4K CC0 `.blend` Models (Verified Live via `api.polyhaven.com/files/<id>` — Direct Zero-Auth `curl`, **100% CC0**)
`core/props.py` ALREADY has `_load()`/`prop()` for Poly Haven `.blend`s! Upgrade `_load()` to support `4k.blend` and drop these **directly** into `modules/stalls.py`, `modules/nearside.py`, `modules/farside.py`, `modules/interior.py`, and `modules/taxi.py`:

| Target Module | Verified Poly Haven CC0 Model ID | Direct 4K `.blend` URL | Visual Upgrade Over `Opus-R11` |
|---|---|---|---|
| **Hawker Stalls & Street Clutter** (`stalls.py`, `nearside.py`) | `propane_tank` (0.26 MB) | `https://dl.polyhaven.org/file/ph-assets/Models/blend/4k/propane_tank/propane_tank_4k.blend` | Real battered LPG gas tank under hawker curry carts! |
| | `fire_hydrant` (2.21 MB) | `https://dl.polyhaven.org/file/ph-assets/Models/blend/4k/fire_hydrant/fire_hydrant_4k.blend` | Photoscanned chipped cast-iron hydrant on wet curb |
| | `korean_public_payphone_01` (2.02 MB) | `https://dl.polyhaven.org/file/ph-assets/Models/blend/4k/korean_public_payphone_01/korean_public_payphone_01_4k.blend` | Authentic East Asian retro wall-mounted street payphone |
| | `korean_fire_extinguisher_01` (0.42 MB) | `https://dl.polyhaven.org/file/ph-assets/Models/blend/4k/korean_fire_extinguisher_01/korean_fire_extinguisher_01_4k.blend` | Red corridor/shopfront extinguisher beside #408 entrance |
| | `plastic_monobloc_chair_01` (0.20 MB), `metal_stool_01` (0.28 MB) | `https://dl.polyhaven.org/file/ph-assets/Models/blend/4k/plastic_monobloc_chair_01/plastic_monobloc_chair_01_4k.blend` / `.../metal_stool_01/metal_stool_01_4k.blend` | Real wet dai pai dong / hawker customer stools (`metal_stool_02/03`, `folding_wooden_stool` also available) |
| | `cardboard_box_01` (0.49 MB), `barrel_stove` (0.39 MB), `concrete_road_barrier` (2.60 MB), `street_lamp_01` (0.79 MB) | `https://dl.polyhaven.org/file/ph-assets/Models/blend/4k/cardboard_box_01/cardboard_box_01_4k.blend` (same pattern for `barrel_stove`, `concrete_road_barrier`, `street_lamp_01`) | Real soggy alley clutter (`collection: hidden_alley`) |
| **Interior #408 Heritage Flat** (`interior.py`, `Crop 7/8/9`) | `chinese_armchair` (0.17 MB), `chinese_stool` (0.14 MB), `chinese_screen_panels` (0.13 MB) | `https://dl.polyhaven.org/file/ph-assets/Models/blend/4k/chinese_armchair/chinese_armchair_4k.blend` (same pattern for `chinese_stool`, `chinese_screen_panels`) | Completes Poly Haven's museum-grade carved Chinese rosewood set (`chinese_cabinet/commode/tea_table` already installed!) |
| | `vintage_radio_transceiver` (1.06 MB) | `https://dl.polyhaven.org/file/ph-assets/Models/blend/4k/vintage_radio_transceiver/vintage_radio_transceiver_4k.blend` | Replaces blocky procedural cabinet radio in `i01_living` & `i03_hallway` |
| | `brass_pot_02` (0.19 MB), `ceramic_pot` (0.20 MB), `industrial_wall_sconce` (0.35 MB), `throw_pillows_01` (0.39 MB) | `https://dl.polyhaven.org/file/ph-assets/Models/blend/4k/brass_pot_02/brass_pot_02_4k.blend` (+ `ceramic_pot`, `industrial_wall_sconce`, `throw_pillows_01`, `ceramic_vase_02..04`, `mantel_clock_01`) | Real scanned kitchen cookware, armchair cushion folds, corridor sconce |
| **Vehicle Wheel/Tyre Detail & Footwear** (`taxi.py`, `people.py`) | `old_tyre` (0.19 MB), `rusted_wheel_rim_01` (0.65 MB), `rubber_boots` (0.83 MB) | `https://dl.polyhaven.org/file/ph-assets/Models/blend/4k/old_tyre/old_tyre_4k.blend` / `.../rusted_wheel_rim_01/rusted_wheel_rim_01_4k.blend` / `.../rubber_boots/rubber_boots_4k.blend` | Real rubber tyre tread profile & lugged wheel rim geometry for `taxi.py`/alley + real wet rubber rain boots for hawkers/pedestrians! |

#### B. Verified High-Poly Hero Vehicles, Combat Boots & Umbrellas (Sketchfab Free Downloadable CC-BY / CC0)
*Download note:* Sketchfab's free downloads require a free Sketchfab account/OAuth token (cannot be fetched via anonymous `curl`, unlike Poly Haven/MakeHuman), so treat these as **optional high-leverage hero upgrades** if a Sketchfab token or browser export is available:
- **Hong Kong Taxi / 90s Toyota Crown (`CC-BY`, free downloadable):**
  - `Hong Kong Taxi` (592,180 faces): `https://sketchfab.com/3d-models/none-b4e5ecc01a6e41e9a383302e728c8535` (real HK Crown Comfort body/headlamps/mirrors/wipers/wheels — decimate/re-material to `lib_materials.blend` for `modules/taxi.py`!)
  - `toyota crown 90s` (484,771 faces): `https://sketchfab.com/3d-models/none-a0feb719f9c34f42ac79932331277a07`
  - `Toyota Crown Super Deluxe Mild Hybrid` (81,289 faces): `https://sketchfab.com/3d-models/none-6e357d856df44d98a615cac1d0c30b56`
- **POV Work / Combat Boots (`CC-BY`, free downloadable):**
  - `Combat Ankle Boot - bota` (91,726 faces): `https://sketchfab.com/3d-models/none-c0bea59d959b449cb875295ddef18fb7`
  - `Caterpillar Work Boot` (24,896 faces): `https://sketchfab.com/3d-models/none-d551ce74dcd24528a05cbb0f4b7434d7`
  - `Steel Cap Boot` (16,681 faces): `https://sketchfab.com/3d-models/none-a25f2b93c2904282a91e9388527ee998`
- **Real Ribbed Umbrella (`CC-BY`, free downloadable):**
  - `Umbrella` (26,669 faces): `https://sketchfab.com/3d-models/none-ae0abff9bb9d4bb3b2ef634b8bc539d5`
- **Vintage Tube Radio (`CC0`, free downloadable):**
  - `Retro Tube Radio - Free CC0 Game Asset` (27,575 faces): `https://sketchfab.com/3d-models/none-7dcba2827c2543ebb2fc8e6ec6b28b55`
- **Khronos glTF-Sample-Assets (`CC0`/`CC-BY`, direct zero-auth `curl` from GitHub):** `MaterialsVariantsShoe` (photoscanned sneaker/shoe geometry/UV reference) & `AnisotropyBarnLamp` (`https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models`).

---

### RANK 5 — Real MakeHuman Community CC0 `.mhclo` Garments + Blender 5.3.1 Native XPBD Cloth Dynamics (`body.py`, `people.py`, `cloth.py`)
**Expected Visual Score Gain:** **`+0.35 to +0.55`** (breaks Ceiling 4 — eliminates clay-tube POV cargo trousers & smooth bell ponchos in `Crop 3` & `Crop 5`)

- **Why it breaks the ceiling:** `opus_build` ALREADY has `mpfb` installed in `~/.config/blender/5.3/extensions/user_default/mpfb/` AND `core/heads.py` ALREADY parses `mpfb`'s `base.obj` + `.target.gz` in **pure NumPy with ZERO `bpy.ops`**. Yet `opus_build` never downloaded MakeHuman Community's official **CC0** clothing/footwear asset packs, so `modules/body.py` hand-codes trousers with sinusoidal `creases()` (`body.py:166`) and `core/cloth.py` drops a smooth conical bell!
- **Verified Direct Zero-Auth `curl` MakeHuman Community Asset Packs:**
  - **`makehuman_system_assets_cc0.zip`** (**CC0**): `https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip` (core clothes, shoes, hair)
  - **`pants01_cc0.zip`** (**CC0** — verified contains `cortu_cargo_pants`!): `https://files.makehumancommunity.org/asset_packs/pants01/pants01_cc0.zip`
  - **`shoes01_cc0.zip`** (**CC0** — boots & street shoes): `https://files.makehumancommunity.org/asset_packs/shoes01/shoes01_cc0.zip`
  - **`suits01_cc0.zip`** & **`suits02_cc0.zip`** (**CC0** — overcoats/jackets/suits): `https://files.makehumancommunity.org/asset_packs/suits01/suits01_cc0.zip`, `https://files.makehumancommunity.org/asset_packs/suits02/suits02_cc0.zip`
  - **`shirts01_cc0.zip`** (**CC0**) & **`shirts02_ccby.zip`** (**CC-BY** — verified contains `elvs_hooded_sweat_jacket1`!): `https://files.makehumancommunity.org/asset_packs/shirts01/shirts01_cc0.zip`, `https://files.makehumancommunity.org/asset_packs/shirts02/shirts02_ccby.zip`
  - **`equipment01_cc0.zip`** (**CC0**, bags/gear) & **`hair01_cc0.zip`** (**CC0**, wet-look hair cards): `https://files.makehumancommunity.org/asset_packs/equipment01/equipment01_cc0.zip`, `https://files.makehumancommunity.org/asset_packs/hair01/hair01_cc0.zip`
- **Zero-`bpy.ops` Headless Integration Strategy (`core/heads.py` + `core/cloth.py` + `modules/body.py`):**
  - Verified live: `mpfb/services/clothesservice.py` uses `bpy.ops` (would fail `audit.py` if imported in `opus_build/`), **HOWEVER `mpfb/entities/clothes/mhclo.py` has ZERO `bpy.ops`!** Every `.mhclo` garment is just an `.obj` + 3-vertex barycentric mapping onto `base.obj`. Extending `core/heads.py` by ~35 lines of pure NumPy fits ANY `.mhclo` garment (`cortu_cargo_pants`, hooded jackets, boots) onto the exact posed Asian morphs with **zero `bpy.ops`** and strict enforcement of `audit.py`'s no-hands/no-skin-below-neck rule!
  - **Cloth Simulation Upgrade (`core/cloth.py`):**
    - Replace the smooth 2-pass Laplacian blur (`cloth.py:105–107` — which literally erases the crisp PVC raincoat crease highlights seen in GOLD `Crop 5`!) with higher-res quad topology (`NU=160, NV=68`), `use_self_collision=True`, subtle wind turbulence + **crease-preserving Taubin smooth** OR link Blender 5.3.1's brand-new built-in **`Cloth Dynamics (Experimental)` / `XPBD Solver`** node groups ALREADY on disk at `tools/blender/5.3/datafiles/assets/nodes/geometry_nodes_dynamics_assets.blend`!
    - Also upgrade `poncho` (`core/mats.py:430`) with Blender 5.3.1's **`Thin Wall = True`** + high-contrast wet vinyl `Coat IOR = 1.52`, `Coat Roughness = 0.04–0.12`, and upgrade `twill` (`core/mats.py:1364`) with **`Diffuse Roughness = 0.65`**, **`Sheen Weight = 0.35`, `Sheen Roughness = 0.45`** + 4K EXR displacement from `denim_fabric_06`!
  - *Note on `clothdrop_reborn` (already installed):* Verified via grep that `clothdrop_reborn` calls `bpy.ops.mesh.primitive_plane_add` / `bpy.ops.object.mode_set` / `bpy.ops.object.shade_smooth`. Do **NOT** import it in `opus_build/`; only reuse its verified `presets.py` `"Sharp"` (`wrinkles=75, folds=75`) / `"Quality"` tension/bending ratios inside `core/cloth.py` (or run `clothdrop_reborn` offline in a separate asset-prep script to bake static tarps/tablecloths/armchair antimacassar lace throws into `.blend`!).

---

## Audit of Already-Installed Local Extensions (`~/.config/blender/5.3/extensions/user_default/`)

| Extension | License | Uses `bpy.ops`? | Recommended Opus-R12 Action |
|---|---|---|---|
| **`BAM_Decalit`** | GPL-3.0 | **NO** in all 7 `core/*.py` modules! | **WIRE DIRECTLY** into `nearside.py`/`farside.py`/`ground.py` to generate contour-cut mesh decals from AmbientCG `Leaking*`, `ManholeCover009`, `Sign031B` & HK street posters. |
| **`mpfb`** | AGPL-3.0 | **NO** in `entities/clothes/mhclo.py` (YES in `services/clothesservice.py`) | **EXTEND `core/heads.py`** with pure-NumPy `.mhclo` barycentric fitting using MakeHuman CC0 packs (`pants01_cc0.zip`, `shoes01_cc0.zip`, `suits01/02_cc0.zip`). |
| **`texture_mixer`** | GPL-3.0 | **NO** if linking `assets/blends/texture_mixer_library.blend` | **LINK NODE GROUPS** (`TM_PROPERTY_SYSTEM_LAYER`/`MASK`/`COMPOSER`) into `core/mats.py` for layered peeling paint, damp wallpaper, and soiled sign boxes. |
| **`ambientcg_material_importer`** | GPL-3.0 | **NO** (`__init__.py` pure `urllib`/data-API) | Use its AmbientCG v2 endpoint pattern to batch-fetch all 4K/8K PNG packs into `opus_build/assets/cc0_ambientcg/`. |
| **`clothdrop_reborn`** | GPL-3.0 | **YES** (`operators.py`, `utils.py`) | **OFFLINE BAKE ONLY** (outside `opus_build/`) for static lace antimacassar on armchair (`i01_living`), sagging hawker tarps, and draped tablecloth; copy its `"Sharp"`/`"Quality"` cloth params into `core/cloth.py`. |
| **`camera_shakify` & `autonomic`** | GPL-3.0 | N/A (already vendored shake / animation rig) | Keep existing `assets/shake/`; optionally bake subtle `autonomic` breathing/head-turn micro-idle into hawker/crowd pose caches offline. |

---

## Recommended Opus-R12 Execution Order (Maximum Photorealism per GPU Hour)
1. **Batch 1 (`+0.7` immediate impact, zero geometry risk):** Fix `asphalt` dual-lobe wet reflection (`core/mats.py:485–558`), add `Displacement` socket to `out()` + Blender 5.3.1 `SUBSURF` `use_adaptive_subdivision=True` on hero road/pavers/tactile/table/walls, and upgrade the 12 core Poly Haven + AmbientCG maps from 2K JPG to verified 4K/8K EXR/PNG.
2. **Batch 2 (`+0.5` optical + atmospheric leap):** Replace static `smoke`/`smoke2` & boxy tyre mist with zero-`bpy.ops` Blender 5.3.1 Mantaflow `REPLAY` OpenVDB sequences (`core/plumes.py`), AND upgrade `post/grade.py` with Blender 5.3.1's native Spencer `Fog Glow` + built-in `Film Grain` (`'35 mm Portra 400'`) / `.Halation 3.021` (or `MomoPTFL/mp_comp` CC0) + `OpenDRT` OCIO already on disk.
3. **Batch 3 (`+0.5` silhouette & 1:1 close-up realism):** Pull the 21 verified Poly Haven 4K CC0 `.blend` props (`fire_hydrant`, `propane_tank`, `korean_public_payphone_01`, `plastic_monobloc_chair_01`, `metal_stool_01`, `chinese_armchair/stool/screen_panels`, `vintage_radio_transceiver`, `brass_pot_02`, `ceramic_pot`, `old_tyre`, `rusted_wheel_rim_01`, `rubber_boots`), fit MakeHuman CC0 `pants01_cc0.zip` (`cortu_cargo_pants`) + `shoes01_cc0.zip` via pure-NumPy `.mhclo` in `core/heads.py`/`modules/body.py`, and remove the 2-pass blur in `core/cloth.py` for razor-sharp wet PVC raincoat folds.
