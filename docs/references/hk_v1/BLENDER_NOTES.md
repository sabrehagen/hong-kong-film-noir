# Kowloon after rain · Cycles street rebuild

Six generated concept photographs of a fictional Kowloon block around 2004. These are visual targets. The buildings, exact sign positions and traffic vary between frames. Use the existing EYE camera, door animation and dimensions in core/layout.py for the continuous take. All new dimensions, colors and roughness values below are suggested starting points for the scene.

## Shot decisions and lettering review

I checked the main signs at native size. The copy below gives the team a clean source for lettering. Distant signs, edge-on boards, posters, product labels and vehicle markings below reading size remain unverified. Typeset from the approved strings before making curves. Avoid projecting the generated pixels onto the set.

| View | What to carry into the render | Readable examples |
|---|---|---|
| 01 · threshold | Keep the dark door tight against frame right, warm coat wall left and both rails low. The narrow alley should appear between the two shops. | 金華茶餐廳 / KAM WAH CAFE, 永安藥房 / WING ON DISPENSARY, 押, 賓館, 燒味, 海鮮酒家 |
| 02 · feet | Keep the toes separated against brick. Let clipped white ripples and longer red streaks cross the gutter. The source has the grate on the paving side. Put the working road gully in the low gutter alongside the curb. | 渠務署 / DSD on the drain. The reflected signs break into color here. |
| 03 · up | Use the converging trusses and cropped nearest boards for scale. Keep the dark wedge of sky and high-rise silhouettes above the pawn emblem. This revision uses a wider 22 mm lens cue for density. | 大押, 押, 茶餐廳 / CAFE, 海鮮酒家 / SEAFOOD RESTAURANT, 藥房 / DISPENSARY, 賓館 / GUEST HOUSE, 鐘錶 / WATCHES, 冰室, 麻雀, 金行, 餅家, 眼鏡, 酒店 / HOTEL |
| 04 · across | Use this as the ground-floor plan. The red-awning café and roast counter share the left bay. Preserve the deep cut between the counter and the pharmacy. The silver roof separates the red taxi from the wet road. | 金華茶餐廳 / KAM WAH CAFE, 燒味 / ROAST MEAT, 永安藥房 / WING ON DISPENSARY, 的士 / TAXI, 賓館, 冰室 |
| 05 · along | Match the shrinking gaps between signs toward the bus. Give the near taxi a red stop-light reflection and keep a band of exposed asphalt between the reflections. | 海鮮酒家 / SEAFOOD RESTAURANT, 永安藥房 / WING ON DISPENSARY, 鐘錶 / WATCHES, 銀行, 珠寶, 髮廊, 百貨, 電器, 時裝, 粥麵, 士多, 理髮, 卡拉OK |
| 06 · home | Preserve the hinge at viewer left from outside, warm kitchen to the left and blinds to the right. Keep the sconce, numbers and letter boxes separate. Age the bottom course of tiles more heavily. | 408, 明華賓館 / MING WAH GUEST HOUSE, 冰室 / CAFE, 鐘錶, 押 |

### Resolve continuity once

The café has a neon face in 01 and a cream fascia in 04. Put the cream face directly above the red scalloped awning, with the ruby blade one storey above on a projecting frame. Split the left shop bay internally for the roast counter. Keep one green-on-white pharmacy fascia. Its perpendicular blade can carry red lettering. The pawn outlines vary. Use one bat, coin and 押 silhouette from 03 for all angles, simplifying the extra lettering if it becomes crowded. Give each board a real reverse face with lettering reading correctly from that side.

## Massing, parallax and shop depth

- Keep the origin on the inside floor level at the center of the threshold. Looking out, +Y goes across the road and +X goes right. In the current layout the near curb is at Y 4.60 m, the far curb at 12.80 m and the far wall at 15.20 m. The 4 m alley runs from X −1.20 to +2.80 m. Preserve its receding light and pavement line through the doorway. Follow the layout constants if they change.
- Use the existing low blocks for the inhabited foreground. Add 30–50-storey slabs behind their rooflines. Stagger their setbacks and switch on small, irregular clusters of windows. Fade contrast with depth using the project's haze cards. Keep the highest contrast on the underside of the near steel.
- Fit 40–60 mm cream and muted celadon mosaic tiles to mottled concrete. Break small groups away to reveal mortar and occasional brick. Run dirty PVC downpipes around window reveals, add straps, elbows and clamp shadows. Cluster sliding aluminum frames, welded cages, AC sleeves, drip trays, cable bundles and rust trails by apartment bay. Avoid identical stain patterns on adjacent floors.
- Recess the shop glazing behind the covered pavement. Layer a shutter drum, tracks, fluorescent batten, metal sill, steamed glass, interior counter and shelving. Leave dark door recesses beside the busy windows. Use hanging roast meats and a stainless drip tray for one concentrated warm spot. Place the domed orange bin and striped tubular rails outside the walk path, clear of both stoop rails.

## Sign construction

1. Block out the visible run with roughly 30–45 boards shared between both sides. Stagger lower shop blades at Z 4–7 m, wide restaurant and pawn boards at 7–13 m, and taller guesthouse or watch signs at 13–22 m where the supporting building reaches that height. Project 3–6 m into the main street. Shorten blades inside the 4 m alley and offset opposing trusses. Check vehicle and bus clearance in the actual scene.
2. Attach paired beams to plates at slab edges. Add triangular braces, bolts, stays and sagging insulated feeds. Give each case 0.18–0.40 m depth, folded corner seams, drain streaks, inspection lids and occasional lit battens underneath. Leave several backs and edge profiles visible from EYE. The extreme overlap in 05 comes from perspective. Preserve real space between assemblies.
3. Start with Traditional Chinese HK forms, for example Noto Sans CJK HK or Noto Serif CJK HK for a proof. Redraw the most visible brush strokes by hand. Route 10–15 mm glass tubes as curves on stand-offs 35–60 mm from the backplate. Break the light at dark returns and electrodes. Leave dark painted support between strokes. Put fine borders and the pawn silhouette on separate circuits.
4. For white lightboxes, use a diffusing acrylic front with printed opaque lettering, broad uneven bands from internal lamps, dark edges under the lip and extra dirt at fasteners. Reduce power on a few boxes and interrupt a few border segments. Keep major character strokes intact. Instance distant case and truss geometry while changing face graphics and dimensions.

## Light and surface tests

These sRGB swatches are art-direction targets for the displayed image. Tune actual emitter strength under the existing exposure and view transform.

| Role | Starting color | Application |
|---|---|---|
| Ruby | #E52B21 | Restaurant lettering, pawn outline, taxi highlights |
| Jade | #21B763 | Fine borders, pharmacy accents, isolated reflected slivers |
| Gold | #FFB438 | Watch lettering and second-tier tubes |
| Daylight white | #F0F2E9 | Acrylic boxes and fluorescent shops, roughly 5000–6200 K |
| Warm white | #FFD499 | 2700 K apartment lamps, shaded cafe counter |
| Sodium orange | #ED8936 | Pools under streetlamps and isolated wet highlights |
| Cobalt | #254891 | Occasional enamel ground or narrow tube detail |
| Weathered tile | #919E89 / #C7B99D | Cool and warm facade patches under neutral light |

- Keep the asphalt dark between highlights. Start damp concrete and asphalt at roughness 0.35–0.65. Use shallow, irregular water patches at 0.04–0.18 with water IOR 1.333. Retain stone aggregate on exposed peaks, smoother depressions, slight ripples and a few expanding rain rings. Use the existing hero puddle and curb drainage as separate wet regions.
- Lay red-brown and charcoal pavers in herringbone with recessed dark joints. Break yellow curb paint at high points. Use uneven dampness on the cast-iron ribs, black voids below them and a few curled leaves catching tiny white highlights.
- Start glazed tiles at roughness 0.25–0.45, grout at 0.65–0.85, painted cases at 0.35–0.60 and exposed rust at 0.65–0.90. Reserve metallic response for exposed metal. Keep painted surfaces dielectric. Put runoff beneath AC drains, bolts, seams and window sills.
- Light the pavement with shop openings first. Add tubes in groups and check their reflections before adding post glare. Protect the white shop lettering and dark gaps between neon strokes. Use the existing halation and grain pass once. Keep the pavement, shadows and sky neutral enough for the ruby, green and amber reflections to separate.

## Render checks

Compare the same six EYE poses after each pass. First inspect unlit silhouettes and occlusion in 03 and 05. Then inspect shop depth, readable lettering and taxi scale in 01 and 04. Finally check reflection breakup at 02 and the return to tungsten at 06. Scrub the turns in between for reversed sign backs, intersecting brackets, crawling thin tubes and light leaking through the apartment wall. Preserve the approved door and shoe animation throughout.
