# NIGHT APARTMENT TO NEON CITY POV — Team Contract

## The Film
One unbroken 60-second first-person shot (1920x1080, 30 fps, 1800 frames, Blender 5.2.6 LTS Cycles, spatialized stereo audio) that looks like real candid night footage through a person's own eyes.
He sits in his armchair inside a dimly lit, warm, lived-in ground-floor apartment at night, stands up, walks to the front door, opens it onto a rain-damp neon-lit city street, steps down the stoop onto the wet sidewalk, looks down at his shoes beside a neon-reflecting puddle, looks straight up into a towering glowing neon alley canyon, pans right across glowing shopfronts, vending machine, wet street, and back to his own apartment building with its warm glowing open doorway, then walks back inside, lets his eyes adapt, and closes with one slow blink.

## Hard Rules
1. **FIRST PERSON ONLY**: Every frame (1..1800) is seen strictly through the `EYE` camera (`core/camera.json`). Never third-person, cutaway, or outside camera in the film.
2. **NO HANDS IN FRAME**: Hands, wrists, forearms, and sleeves are NEVER visible in any of the 1800 frames (nor in glass reflections). Legs, knees, jeans, and sneakers ARE visible when seated and when looking down at the wet sidewalk. The door lever/handle is strictly out of frame whenever it turns.
3. **PHOTOREALISM BAR**: Real candid 35mm night photography — NOT clean archviz, NOT plastic cyberpunk clichés. Everything has wear, grime, damp streaks, realistic roughness variation, bevels, subtle misalignment, and physically grounded proportions. No real brand logos, readable real addresses, or real people's faces.
4. **LIGHT & MATERIALS**: Use realistic wet PBR roughness maps (0.04–0.18 in puddles, 0.35–0.65 on damp concrete/asphalt), believable neon tube geometry (actual bent glass tubes + metal mounting brackets + transformer boxes + faint wall glow, NOT flat emissive rectangles!), warm tungsten indoors (2700K) contrasting with vibrant cyan/magenta/amber/electric-blue neon outdoors.
5. **MEMORY & SPEED DISCIPLINE**: Target fast, crisp Cycles rendering with OIDN denoising and clean instancing. No heavy volumetric domains (use layered soft emissive/translucent atmospheric haze & wispy steam cards/billboards where needed). All datablocks prefixed with `<AREA>_`, relative texture paths `//../assets/...`, no stray cameras or unapproved SUN lights.

## Master Layout
Always import `core/layout.py`, `core/ground.py`, `core/wind.py`. Never hardcode coordinates.
Origin = apartment door threshold center, interior floor `z=0.0`, exterior wall face `y=0.0`. `+Y` out into the neon street, `-Y` into the apartment, `+X` right looking out.

## Modules & Ownership (`publish/<AREA>.blend`)
- `SHELL`: Apartment interior walls, worn hardwood floor, baseboards, ceiling, outlets, radiator, window frames, blinds/curtains, rear hallway.
- `DOOR`: Heavy apartment front door, frame, wired-glass upper pane, threshold, hinges, lever, baked opening animation (`core/door.json`).
- `LIVING`: Armchair, sofa, coffee table, worn rug, warm floor lamp, TV/credenza, lived-in living clutter.
- `KITCHEN`: Kitchenette cabinets, counter, sink, stove, humming fridge, small dining table & chairs, warm under-cabinet/pendant light.
- `PROPS`: Apartment lived-in grime & small props (mug, books, remote, headphones, entryway coat hooks, jacket, umbrella, shoes, mail, cables, framed CC0 art, indoor plants).
- `FACADE`: Character's own 4-story brick/concrete apartment building exterior, concrete stoop & steps, wrought-iron handrails, intercom, house number 408, upstairs lit windows, entry sconce, fire escape.
- `STREET`: Wet cracked sidewalks (near & far), curbs, storm drain grates, rain puddles, crowned wet asphalt street, crosswalk markings, manhole cover, alley paving.
- `NEON_SHOPS`: Opposite buildings (left warm ramen/noodle shop, right cool 24h laundromat/convenience store, flanking street blocks) AND the dense stacked neon canyon buildings lining the center cross-alley (`y=15.2..58.0`) with realistic bent neon glass tube signs, mounting brackets, lightboxes, awnings, AC units, fire escapes, and glowing interiors.
- `STREET_PROPS`: Humming glowing vending machine on near sidewalk, wet parked cars (left & right), wet scooter, streetlights, trash bin, bollards, overhead utility poles & sagging power cables, fallen damp leaves, street litter.
- `SKYLINE`: Distant neon city blocks, towering silhouetted skyscrapers with twinkling window grids, distant traffic light & tail-light bokeh, atmospheric night backdrop.
- `LIGHT`: World night sky with subtle urban light-pollution dome, indoor tungsten practical lights, outdoor streetlamp/neon bounce rig, and per-frame luminance/exposure measurements (`core/luminance.json`).
- `BODY`: Character lower body (jeans, sneakers, torso silhouette for shadow/reflections; NO hands in frame), baked to `core/camera.json` & `core/ground.py` with zero foot sliding.
- `LIFE`: Subtle living urban night motion: wispy rising steam plumes from manhole & ramen vent, tiny moths/dust motes circling streetlamps & floor lamp, occasional distant passing car headlight sweep, gently swaying noren curtains & overhead cable vibration.
- `CAMERA`: `core/camera.json`, `core/events.json`, `core/gaze.json` — human head motion, gait, gaze-leads-head, realistic blinks, focus distance.
- `VISION`: `post/eye.py`, `post/adapt.py`, `post/exrio.py`, `post/develop.py`, `post/encode.py` — CIE disability glare/neon halation, dark-adapted exposure transition, Naka-Rushton tone response preserving neon chroma, blinks, filmic low-light grain, H.264 BT.709 encoding.
- `SOUND`: Spatialized 60s stereo soundtrack (`audio/mix.wav`) synced to footsteps, door creak/latch, room tone, neon buzz, vending hum, damp city ambience, distant traffic/siren, leveled to -16 LUFS.
