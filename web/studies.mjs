// Filenames beginning with @ reuse archive records. Sound studies identify
// the existing public recording by its title, independent of the playback codec.
import { basename, extname, join } from 'node:path'
import sharp from 'sharp'
import { reviewPair } from './review-pairs.mjs'
import { quests } from './src/story.js'

// Use the last study unless a different view tells the story better at card size.
// Revisit these choices when adding evidence. Keep gallery order independent.
const covers = {
  wallpaper: 'plum-repeat.jpg', // The final comparison only shows a narrow strip under the chair.
  driver: 'driver-new.jpg', // The lowered driver is hard to see in the lighting grid.
  road: 'road-revision.webp', // The wet road, before the sequence moves to the doorstep.
  motion: 'walk-plan.png', // Only the plan shows both routes.
  tests: 'tests-interior.jpg', // The last lighting sheet before the stride test.
  build: '@pipeline-dark.svg', // The steps in the build, before the timing charts.
}

// A centre crop of these sheets would advertise the previous round or a rejected test.
// Use the right-hand panel on the cards. The study strip still shows the entire sheet.
const coverPanels = {
  'r22-taxi_front.webp': [1440, 0, 720, 575],
  'r22-shot02_boots.webp': [1440, 0, 720, 454],
  'r22-shot03_neon.webp': [1240, 312, 620, 338],
  'study-armchair-chair-finish.webp': [1440, 0, 720, 600],
  'study-cloth-canvas-folds.webp': [1860, 630, 930, 630],
}

export async function makeStudyCovers(dir, studies) {
  const files = []
  for (const item of Object.values(studies).flat()) {
    if (!item.cover || !coverPanels[item.full]) continue
    const [left, top, width, height] = coverPanels[item.full]
    item.coverThumb = basename(item.full, '.webp') + '-cover.webp'
    await sharp(join(dir, item.full)).extract({ left, top, width, height })
      .resize(460).webp({ quality: 83 }).toFile(join(dir, item.coverThumb))
    files.push(item.coverThumb)
  }
  return files
}

export const selections = {
  bonnet: [
    ['bonnet-inspection.jpg', 'The dip above the grille',
      'A studio inspection of the first model. In the lower pair the paint and reflections are gone. The hollow is still there, so changing the lighting would never have fixed it.'],
    ['bonnet-reshaped.jpg', 'Taking out the hollow',
      'The first repair filled the dip. The bottom row shows the same part without its paint. With the line straightened out, the filmmaker could see how far the nose projected.'],
    ['long-profile.jpg', 'Counting squares along the wing',
      'The grid gives both side views the same ruler. Compare the space ahead of the front wheel, then the position of the mirror in relation to that wheel.'],
    ['nose-trim.jpg', 'Nineteen centimetres shorter',
      'The front axle stayed in place. The side view shows the shorter overhang. The smaller panels check the new join between the window trim and the sloping pillar.'],
    ['bonnet-and-mirrors.jpg', 'Where the bonnet opens',
      'The model and vehicle reference are at the top. Below them, the raised centre ends above the chrome. A strip of red wing now separates each mirror foot from the moving panel.'],
    ['grille-fit.webp', 'Restoring the length',
      'The painted taxi on the left and the same model without paint on the right. With the 19 cm restored, follow the bottom bar of the grille below the lamps. It sits in a recess in the bumper. The team thickened it again when the last gap looked wider than the others.'],
    ['mirror-taper.webp', 'Where the rubber ends',
      'Top row, from left to right, the reference, the thin stalk and the tapered stalk. The rubber ends at the foot. Below, the test grille and two FOR HIRE cards, reference then revision. Look at the margin beside the F.'],
    ['@r22-taxi_front.webp', 'Back in the rain',
      'Reference on the left, Round 21 in the middle and Round 22 on the right. Follow the red lip above the grille and the dull silver stem above the black rubber foot. The near mirror still catches a darker reflection than the reference.'],
  ],
  boots: [
    ['boot-measurements.png', 'Measuring against the paving',
      'The reference is on the left and Round 20 on the right. The reviewers used the paving as a scale, then marked the width of the boots in green and the trousers in yellow. These are estimates from the image.'],
    ['boot-trace-reference.webp', 'Tracing the reference',
      'The cyan line traces the visible leather. Follow the curve from each toe back to the point where the trouser leg hides the heel.'],
    ['boot-trace-render.webp', 'Tracing the first model',
      'The same outline check on the render shows how much of the boot disappears into the trouser cuff. The two views also reveal a different angle at the toes.'],
    ['boot-scan-options.webp', 'Four real soles',
      'The first outline is the old model. The other four come from scanned shoes. The measurements show where each one narrows behind the ball of the foot.'],
    ['boot-outline.png', 'The missing waist',
      'The old sole on the left narrows all the way to the heel. The proposed sole on the right draws in at the arch, then widens again at the heel.'],
    ['boot-ratio.jpg', 'Checking the fit under the cuffs',
      'The reference, the enlarged boots and a wider version. Look at the toe on each side of the trouser leg, then at the strip of paving between the feet.'],
    ['boot-remodel.jpg', 'A wider stance',
      'Read across from the reference to the first Round 22 version and the revised boots. Follow the gap between the feet, then the shape of the toe caps under the laces.'],
    ['@r22-shot02_boots.webp', 'At the kerb in Round 22',
      'Reference on the left, Round 21 in the middle and Round 22 on the right. Compare the space between the heels and the width of the toes. The filmmaker kept this stance. The softer canvas folds above the boots still need work.'],
  ],
  armchair: [
    ['@r21-6.jpg', 'Where the chair met the table',
      'In the Round 21 opening shot the wooden arm reaches the edge of the table. Follow the front of the seat towards the detective’s right knee. The cushion projects well past the table.'],
    ['armchair.jpg', 'Fitting the chair beside the table',
      'The lower row shows the reference, the old seat, the remodel and the plan. Follow the front edge of the chair. The strip of floor beside the table shows how much space the shallower frame gave back.'],
    ['chair-fabric.webp', 'A swatch under magnification',
      'The upholstery study isolates the small floral pattern. The print has to stay legible as it turns over the front edge of the seat.'],
    ['seat-edge.jpg', 'The cord was too thick',
      'The left pair shows the reference. The first attempt at piping on the right was more than twice as thick. The lower right is an inspection view with the knee out of the way, outside the film.'],
    ['chair-piping.webp', 'A finer cord on a fuller seat',
      'Reference on the left, the new seat on the right. The inspection camera looks past the detective’s knee. The filling now rounds into a finer cord and the deeper side panel shows more of the pattern.'],
    ['chair-pillows.jpg', 'The ribs on the orange pillow',
      'The reference on the left has fine vertical ribs. The test on the right changes the folds and the way the cloth catches light along each ridge. This is an intermediate fitting.'],
    ['pillow-centred.webp', 'Where the ribs bend',
      'Reference details on the left, inspection views on the right. The simulated cloth creases around the filling. A 4.8 mm cord traces the seam. At bottom right the pillow sits midway between the arms, directly under the lace.'],
    ['chair-finish.webp', 'Where a hand wears the lacquer',
      'From left to right, the reference, the chair before the colour change and the last lighting test. The seat turns golden. Below, look for small knocks breaking up the bright reflection along the darker arm.'],
  ],
  taxi: [
    ['taxi-early.webp', 'A cab before the street',
      'An early studio build isolates the taxi and its roof box. Look at the empty space around the wheels before the kerb, rain and traffic arrive.'],
    ['taxi-bumper-first.webp', 'The extra strip',
      'At the end of the black bumper, a second narrow piece sticks out towards the front wheel. This small join started a separate inspection of both ends of the car.'],
    ['taxi-bumper-short.webp', 'A clean end, still too short',
      'Removing the projecting strip left a smoother cap. The filmmaker noticed the cap still ended well before the curve of the wheel opening.'],
    ['taxi-bumper-wrap.webp', 'Following the front arch',
      'The bumper now continues to the arch. Its end curves down beside the tyre, leaving space for the wheel to turn.'],
    ['taxi-tail-wrap.webp', 'Repeating the curve at the rear',
      'Here the black band comes forward to meet the rear wheel opening. Check the narrow painted edge that follows the tyre.'],
    ['taxi-full.webp', 'Checking the whole silhouette',
      'The assembled model viewed from the rear. Both bumper ends now follow the wheel arches, with the silver roof and illuminated taxi box in place.'],
    ['taxi-trim.jpg', 'The boot lid and window trim',
      'The unpainted view shows the curve of the boot lid. In the window close-ups, follow the bright strip to the end of the glass. It stops before the rear pillar.'],
    ['@r22-3.jpg', 'The cab in profile',
      'The Round 22 panorama shows the full length of the car. Look from the bright strip below the side windows to the sloping pillar at the back, then down to the ends of the bumpers.'],
  ],
  driver: [
    ['driver-audit.webp', 'The driver behind rain on glass',
      'The first inspection used views from the street. The reflections made it hard to separate the shape of the driver from the light coming through the windscreen.'],
    ['driver-profile.webp', 'Looking through the side window',
      'Seen from the side, the tilt of the torso and the distance to the steering wheel are easier to read. Rain beads break up the outline.'],
    ['driver-first.jpg', 'Inside the first cab',
      'The earlier driver had a smooth jacket, flat hair and a pale collar. Seen close up, the clothes had very little weight.'],
    ['driver-loose-grip.jpg', 'A hand above the wheel',
      'The early grip seen from the driver’s side. Look at the gap beside the right hand and the straight fingers on the left.'],
    ['driver-sit-high.jpg', 'A first fitting',
      'The new jacket, skin and hair changed the silhouette. The review then moved to the space between the driver’s head and the roof.'],
    ['driver-new.jpg', 'Lower in the seat',
      'The revised driver sits lower. The cabin light picks out his cheek and shoulder while leaving the far side of the face in shadow.'],
    ['docs/rounds/opus-r21/driver_closeup_wheel_grip.jpg', 'Fingers around the rim',
      'A view from inside the taxi isolates the grip. Trace the bent fingers around the steering wheel and the folds at the wrist.'],
    ['docs/rounds/opus-r21/driver_lookdev_v2.jpg', 'From the cabin to the kerb',
      'The left column shows the earlier driver. The middle columns test the new driver under different cabin lights. The last column shows the reference. Check the hands on the wheel, then see how much of the face survives the wet windscreen.'],
  ],
  wallpaper: [
    ['wall-paintings.webp', 'Where pictures meet the pattern',
      'An earlier interior review compared three pieces of wall art in place. The strips of paper beside each frame show how much space the branches have to grow.'],
    ['wallpaper.png', 'Branches above the radio',
      'Two versions of the same patch of wall. Look between the scroll and the vase. Where the stems join matters as much as the number of flowers.'],
    ['wall-kitchen.webp', 'A quieter wall in the kitchen',
      'Compare the clusters just above the landscape painting. The more open print lets the shapes inside the frame stand apart.'],
    ['wall-frame.webp', 'Looking back down the hall',
      'Seen from the kitchen, the two strips on either side of the timber give a sense of the pattern at walking distance.'],
    ['wall-wear.webp', 'Where paper meets timber',
      'The edge beside the lamp shows how the paper darkens near wood. The weathering needs to follow the room even as the printed design repeats.'],
    ['plum-repeat.jpg', 'The half-drop repeat',
      'Round 22 print study. Follow a fork in a branch across to the next strip. It reappears half a repeat lower. The stains do not repeat with the flowers.'],
    ['@r22-i01_armchair.webp', 'The pattern behind the chair',
      'Reference, Round 21 and Round 22 from left to right. The top row shows the change in the armchair. Below it, compare the branches either side of the hanging scroll. The flowers now travel across the wall in shorter repeats.'],
  ],
  crowd: [
    ['crowd-early.webp', 'Laying out the traffic',
      'An early test isolates the cabs, the bus and the roadside signs. With the buildings hidden, the spacing between vehicles is easy to judge.'],
    ['crowd-threshold.webp', 'Umbrellas from the door',
      'A sliver of the alley seen past the scooter. A small change in one umbrella can open a view deep into the block.'],
    ['alley.png', 'A gap in the umbrellas',
      'Round 20 is on the left and Round 21 on the right. Look underneath the pawn sign. In the right view, a patch of wet pavement separates the people in front from those farther down the lane.'],
    ['crowd-alley.webp', 'The same gap from across the cab',
      'The roof cuts across the bottom of the view. Above it, the second arrangement leaves a clear opening under the pawn sign.'],
    ['poncho-folds.webp', 'A queue of different coats',
      'Look at the shoulders under the umbrellas. The folds of the wet capes help distinguish one person from the next in a crowd.'],
    ['crowd-kerb.webp', 'Leaving a path past the queue',
      'Compare the line of shoes with the open strip of paving. The gaps have to leave a plausible walk along the kerb.'],
    ['crowd-traffic.webp', 'Traffic beyond the puddles',
      'The street view puts walkers, passing cars and the bus back into the same space. The breaks in the traffic make the road look longer.'],
  ],
  blur: [
    ['kitchen-turn.jpg', 'The turn into the hall',
      'A motion proof shows the camera just past the kitchen. The cupboards move out of view much faster than the distant door.'],
    ['blur.jpg', 'A sharp door and soft walls',
      'Round 20 is on the left. Round 21 is on the right. Check the glass straight ahead, then the red paper on the near wall in the enlarged strips below. The side wall moves through the frame much faster.'],
    ['hall-sweep.webp', 'Passing the wall lamp',
      'Compare the edges of the sconce and the pattern it lights. Both pass close to the camera on the left of the hallway.'],
    ['glass-focus.webp', 'Looking straight ahead',
      'Here the centre of the door stays easy to read during the walk. The wire in the glass provides a useful check on sharpness.'],
    ['near-glass.webp', 'The same glass, now beside the lens',
      'The door swings open. Its nearest edge now travels quickly across the eye’s view, even as the figure outside stays in the distance.'],
    ['door-edge.webp', 'Crossing the threshold',
      'Watch the dark vertical edge at the side of the opening. The edge softens as the camera passes it, while the awning across the street remains legible.'],
  ],
  road: [
    ['wet-street.jpg', 'Before the shops arrived',
      'In the early street study the cyan and pink lights stretch in clean bands across the road. The empty pavement makes the smoothness especially visible.'],
    ['road-left.webp', 'Rain under the awning',
      'The reference shows a narrow wash of light below the coats. In the render the gold spreads across the wet asphalt.'],
    ['road-tread.webp', 'When the tyres touch down',
      'Compare the water under the front wheels. The tyres break up the red reflection and throw a low fan of spray.'],
    ['gutter.webp', 'Looking straight into the gutter',
      'This narrow strip comes from the downward view by the boots. The red and green specks reveal the uneven surface at the top of the kerb.'],
    ['puddle.jpg', 'Which puddle looks wet?',
      'The reference sits at the left, Round 20 in the middle and Round 19 on the right. Look at the little glints near the tyre and the broken edge of the yellow reflection.'],
    ['road-revision.webp', 'Breaking the reflection up again',
      'In these two later tests, follow the yellow reflection to the right. Small islands of dark road interrupt what had been a continuous sheet of light.'],
    ['door-pavers.webp', 'The view through the doorway',
      'The open door frames a much smaller patch of water. The edge of the railing provides a dark line against the reflected signs.'],
    ['forecourt.webp', 'The pool beside the step',
      'Two versions of the threshold. Look under the steps, where a change in brightness can make the joint between wet tiles and standing water disappear.'],
  ],
  sign: [
    ['@r0-proof_seafood_rear.jpg', 'The steel behind the glow',
      'Seen from behind, the restaurant sign starts as an opaque steel box. Trace the braces across the weathered back and look for the two small access panels.'],
    ['sign-test.webp', 'Testing the neon glow',
      'These close-ups try different balances between the hot centre of a tube and its red halo. Look at the gaps inside the Chinese characters.'],
    ['sign-lettering.webp', 'Getting the English line to read',
      'In the smaller letters, a wide glow can fill in the dark gaps. Follow the line beneath the Chinese name as the team tests the green lettering.'],
    ['pawn-before.webp', 'The pawnshop emblem',
      'The reference pairs the coin with a green gourd below. The size and shape of the opening determine where the red character can sit.'],
    ['pawn-letter.jpg', 'Centring the pawn character',
      'The outline tests move 押 inside the green border. Compare the gaps above and below the character as it moves up.'],
    ['@r22-proof_seafood_rear.jpg', 'Behind the letters in Round 22',
      'Follow the braces across the steel casing. The taller letters on the street side still leave the reverse opaque.'],
    ['@r22-2.jpg', 'Two signs overhead',
      'The Round 22 view from the pavement. Find 押 beneath the coin, then look across at 海鮮酒家. The English name still fits between the red characters and the lower green border.'],
  ],
  shadow: [
    ['neon-shadows.jpg', 'What makes the letters stand out?',
      'From left to right, the reference, an early Round 22 preview and a rejected lighting study. Look just beneath the red strokes. Dark metal behind the bright faces gives the letters depth against the panel.'],
    ['neon-offset.jpg', 'Where the shadow falls',
      'The enlarged reference at the top shows the dark shape on the sign behind the letters. The trial below darkened the metal edges. The filmmaker wanted more distance between each glowing stroke and its shadow.'],
    ['sign-order.webp', 'Testing two layers of shadow',
      'A prediction made before the second lighting test. The top row shows the reference, the middle predicts the rejected test, and the bottom predicts a red body followed by a darker shadow on the board.'],
    ['neon-key.webp', 'Switching on the light',
      'Left to right, the original board, the raised letters with the new light off, then with it on. Compare 酒家 above and 押 below. The opaque backs shield the board from the tubes. The angled light casts a separate shadow.'],
    ['neon-board.webp', 'How much red belongs on the board?',
      'Left to right, Round 21, the test the filmmaker found too red and the final lighting preview. Look at the spaces between the strokes of 酒家 and 海鮮, then at the pawnshop emblem below. A little red glow stays close to the letters.'],
    ['@r22-shot03_neon.webp', 'Water over the shadow',
      'Reference on the left, Round 21 in the middle and Round 22 on the right. Follow the lower strokes of 家 in the enlargement. Water catches light across the dark shadow. Drops hang from low bends in the letters. A still cannot tell us whether they bounce.'],
  ],
  home: [
    ['table.webp', 'The table from the chair',
      'Look at the book, teapot and the strip of rug on the right. These familiar objects help the viewer judge how far the table is from the seated detective.'],
    ['scrolls.webp', 'The view through the screen',
      'Two crops of the alcove. The timber fretwork makes a second frame around the landscape, which has to sit comfortably above the dining table.'],
    ['radio-and-scroll.jpg', 'A little more space above the radio',
      'Round 22 interior study before the chair remodel. Look between the bottom of the scroll and the radio, then follow the edge of the rug past the table.'],
    ['window.webp', 'A street outside the blinds',
      'Look past the lamp to the shop lights through the wet window. This small view connects the warm room to the street the detective will walk into.'],
    ['hall-pattern.webp', 'Tiles into the hallway',
      'The floor pattern narrows towards the door. Its repeated edges show how the kitchen and hall meet under the timber arch.'],
    ['front-step.webp', 'Where the interior ends',
      'The crates, handrail and steps need room on the pavement as well as clearance for the detective. The reference and the model show the same corner from the street.'],
    ['door-arch.webp', 'Looking back at number 408',
      'The return view tests the entrance from outside. Follow the handrail up to the green door and the lamp above it.'],
    ['@r22-6.jpg', 'Sitting down in 408',
      'Round 22, frame 78. Check the space above the radio, then follow the rug beneath the table. The nearer arm of the chair now clears the table without moving it.'],
  ],
  cloth: [
    ['boot-stitching.webp', 'Before the pavement',
      'An early footwear preview isolates the trousers and boot uppers. The highlights on the folds were easier to judge without the reflections from the road.'],
    ['paver-closeup.webp', 'The yellow studs',
      'The side-by-side crop shows wear on the raised studs and dirt in the joints. These details were among the first to disappear at contact-sheet size.'],
    ['@r4-surface_crops_1to1.jpg', 'The inspection that changed judging',
      'The Round 4 sheet put local details side by side at their original scale. A convincing street view could still contain smooth, unconvincing surfaces.'],
    ['worktop.webp', 'Inside the kitchen',
      'The light on a small section of the counter reveals the size of the aggregate and the roughness around the hob.'],
    ['brick-spall.webp', 'Behind the damaged plaster',
      'Look at the broken green finish by the entrance. The exposed brick needs a convincing edge and mortar joints where the outer surface has fallen away.'],
    ['denim-folds.webp', 'Where the cuffs break',
      'Look at the shadow inside each fold. The two versions of the lower legs show how the fabric sits on top of the boots.'],
    ['texture-study.webp', 'A closer look at the weave',
      'Reference on the left, intermediate trouser material on the right. The fine grain has to survive on the lit ridges without filling the deepest folds with noise.'],
    ['canvas-folds.webp', 'The grain in the canvas',
      'Reference on the left, the earlier trouser test in the middle and the charcoal canvas preview on the right. The enlargements show the left thigh, right shin and right pocket from top to bottom. The ridges have softened, but so have the worn edges and fine grain.'],
  ],
  motion: [
    ['walk-plan.png', 'Two ways through the street',
      'The red line follows the Round 20 camera. The blue line follows the Cut 7 test. Start at the doorway halfway down the plan and follow the paths towards the bottom. The red spike back towards the building is the detour. The numbers mark frames. This plot was rebuilt from the two camera tracks and the original plotting code over the later apartment layout.'],
    ['walk-first.jpg', 'A badly timed glance',
      'At frame 445 of the early timing proof the camera is looking down at the wall. The doorway should be taking the viewer’s attention by this point.'],
    ['walk-door.jpg', 'The next pass at frame 445',
      'A new timing pass lifts the gaze. The partly open door now reveals the first glimpse of the street.'],
    ['walk-kerb.jpg', 'Pausing at the kerb',
      'In Cut 5 the detective can look across at the shops without taking several little steps backwards to widen the view.'],
    ['walk-turn.jpg', 'Trying a tighter turn',
      'The second of three head-turn tests. Catching the side of the taxi at this point made the filmmaker ask to see its approaching headlight a little earlier.'],
    ['cut7-seated.jpg', 'A less formal pose',
      'Cut 7, frame 1. The detective sits with his knees apart. This simple lighting pass lets the team check posture and timing before the finished lighting goes in.'],
    ['cut7-turn.jpg', 'Turning towards the taxi',
      'Cut 7, frame 1324. The approaching taxi gives him a reason to turn his head. The team timed the glance to catch the front of the cab before it swept past.'],
    ['walk-return.jpg', 'Sitting down again',
      'Near the end of Cut 7, the detective lowers himself into the chair. The knees and footstool have to settle back into view before the final blink.'],
  ],
  tests: [
    ['@r10-opendrt_vs_agx_r10_ab.jpg', 'R10 · Colour test',
      'The same lighting seen through two colour transforms. Compare the brightness of the tube centres with the skin and timber tones indoors.'],
    ['tests-light.webp', 'Lighting the props in isolation',
      'A workbench view puts the vehicles and stalls against open space. It shows the size of the roof boxes and the clearance between the cab and the cart.'],
    ['tests-hawker.webp', 'A first light on the canopy',
      'Two small pools of light pick out the stall in an early street test. The pavement and the open sky are still almost black.'],
    ['tests-exterior.jpg', 'Six quick street previews',
      'These Round 12 CPU previews put the exterior angles together. The team could inspect the balance of the lamps, road and signage before committing to a longer render.'],
    ['tests-interior.jpg', 'Four quick interior previews',
      'The same pass through the apartment follows the change from the reading lamp to the cooler daylight colours coming through the door.'],
    ['@r10-walk_stride_strip.jpg', 'Following a pedestrian',
      'The stride strip puts successive moments next to one another so the viewer can check the moving foot against the pavement.'],
  ],
  optics: [
    ['@r12-ab_optics_glare_grain.jpg', 'The first optics sheet',
      'Round 12 compares the existing treatment with fog glow and film grain tests. Open the sheet at full size and trace the edge of a red stroke across the columns.'],
    ['@r14-ab_optics_glare_grain.jpg', 'A thinner border',
      'Round 14 narrowed the green outline. Look at how far the light travels beyond the physical tube and into the backing panel.'],
    ['@r16-ab_optics_glare_grain.jpg', 'Keeping the dark gaps',
      'In the Round 16 lighting test, compare the dark shapes between the strokes with the same shapes after the glow spreads. A small gap can disappear without any change to the lettering.'],
    ['@r17-ab_optics_glare_grain.jpg', 'Colour in small letters',
      'Round 17 introduced the emerald line of English text. The glow has less room to spread before the individual letters join.'],
    ['@r19-ab_optics_glare_grain.jpg', 'Light through the door glass',
      'The lower strip in Round 19 shows light seen through the new permanent entrance. The glass scatters the glow differently from a bare tube.'],
    ['@r21-ab_optics_glare_grain.jpg', 'The walk in motion',
      'The Round 21 lower strip shows how the moving doorway affects the lights beyond it. Look for the difference between a soft halo and a streak in the direction of travel.'],
    ['@r22-ab_optics_glare_grain.jpg', 'Glow on the raised lettering',
      'Round 22. Start at the reference on the left and follow the red characters across the second row. Compare the dark space below the strokes as the glow and grain change. The board and letter geometry stay fixed across the render treatments.'],
  ],
  review: [
    ['@judge_loop-dark.svg', 'Who gets a vote?',
      'The reviewers inspect the same set of frames independently. Their findings are checked against one another before another iteration begins.'],
    ['judging-boxes.webp', 'Marking the areas to inspect',
      'The boxes tie a comment about the sign, the wall or the pawnshop to a precise patch of the image. These are the Round 21 canopy views.'],
    ['judging-stops.webp', 'One stop at a time',
      'False colour groups areas by brightness. A patch that looks simply red in a street photograph can span several exposure levels.'],
    ['judging-scopes.webp', 'Checking the colour channels',
      'The traces separate the red, green and blue signals. They help distinguish a change in brightness from a change in the colour of the light.'],
    ['judging-edges.webp', 'Finding the edges',
      'Outline views remove colour and much of the lighting. They reveal missing strokes and differences in the number and placement of small details.'],
    ['judging-hierarchy.webp', 'What still draws the eye?',
      'The softened views hide most surface texture. Compare the bright shapes that remain and where they pull the eye across the composition.'],
    ['@scores-dark.svg', 'Looking back across the rounds',
      'The two score lines follow separate questions. Does it look like a photograph, and does the scene hold together technically?'],
    ['@scorecard', 'The latest panel',
      'The combined figures can hide a difficult view. Compare the rows for the street and the four rooms inside number 408.'],
  ],
  build: [
    ['build-blocks.jpg', 'Before the materials',
      'This early blockout tests the route through the rooms with plain walls and a few lights. It establishes the space before the detailed sets arrive.'],
    ['build-street.webp', 'A street built in parts',
      'The vehicle and stall study shows what one group of scene files contributes. Other files supply the buildings, pavement, people and rain.'],
    ['build-signage.webp', 'Printing the menu',
      'The food cart menu is a separate piece of artwork. The scene builder places it on a board that can catch the same light as the rest of the stall.'],
    ['@pipeline-dark.svg', 'From script to frame',
      'Follow a change in a model from Python through scene assembly, rendering and the final colour treatment.'],
    ['@rebuild_matrix-dark.svg', 'Which files need rebuilding?',
      'The matrix shows which parts of the scene depend on one another. A local change can leave much of the previous build intact.'],
    ['@round_time-dark.svg', 'Where the time goes',
      'The timing diagram separates the different stages of a production round. Rendering is only one part of the work.'],
  ],
  gold: [
    ['@early-0.jpg', 'An unnamed city',
      'The earliest reference sheet establishes the walk, from an apartment out into a neon street.'],
    ['@early-1.jpg', 'A first trip outside',
      'In the first Blender attempt, the pools of coloured light and the large empty walls make the distance from the references clear.'],
    ['@early-2.jpg', 'Moving to Hong Kong',
      'The next brief filled the view with stacked shopfronts, hanging signs and the traffic of Mong Kok.'],
    ['@early-3.jpg', 'Building the first block',
      'The first Hong Kong pass laid out the large shapes. Compare the width of the road and the space left for pedestrians.'],
    ['@early-5.jpg', 'Seven passes later',
      'More people and signs filled the street. A closer inspection of the paving prompted another change of brief.'],
    ['@early-6.jpg', 'A new street benchmark',
      'The first Neon build tried to match the busier references, down to the umbrellas and the projecting pawnshop sign.'],
    ['@early-9.jpg', 'Holding the sign upright',
      'By the eighth Neon pass the seafood sign was a landmark across multiple views of the street.'],
    ['@early-13.jpg', 'Before the fresh start',
      'The twelfth Neon pass became the benchmark for the next scene generator. The film team started a new sequence of rounds from zero.'],
  ],
  voice: [
    ['voice-designed.png', 'An optimistic start',
      'The first designed voice had the depth the filmmaker wanted. The delivery still sounded too hopeful for a detective at the end of a long night.', 'designed 1'],
    ['voice-plain.png', 'Matter of fact',
      'Take 2d brought the lines down to an everyday register. The next request was to keep that restraint and add a little more intensity.', '2d matter of fact'],
    ['voice-quiet.png', 'Quiet intensity',
      'The experiment was to make him sound determined without raising his voice. Listen to what happens at the ends of the phrases.', '2g quiet intensity'],
    ['voice-steely.png', 'A lower register',
      'The opening of 2j came close. On the later lines, changes in pitch drew attention to the process behind the voice.', '2j steely low'],
    ['voice-smoke.png', 'The local contender',
      'Take D had the smoky quality the filmmaker liked. The words came out too quickly, which left less room for the sounds of the street.', 'D smoke'],
    ['voice-measured.png', 'Making room for a pause',
      'The measured local take tried a different pace. Look at the pauses between groups of words and listen to the space they leave.', 'D2 measured'],
    ['voice-stern-one.png', 'The first finalist',
      'The team put the two Stern reads into the mix. Listen for the breaths and for any rough edges in the longer vowels.', 'stern 1'],
    ['voice-stern-two.png', 'The chosen read',
      'The filmmaker chose Stern 2 after hearing it with the rain and footsteps. Here the voice plays on its own. The screening room pairs the finished mix with the film.', 'stern 2'],
  ],
  field: [
    ['field-roof.png', 'Rain through a roof',
      'The sound team filtered this recording to suggest rain heard inside the flat. The high frequencies return when the door opens.', 'rain indoor roof'],
    ['field-latch.png', 'The latch gives way',
      'A short metallic sound marks the start of the door movement. It returns when the detective closes the door behind him.', 'door latch'],
    ['field-creak.png', 'A door and a chair',
      'The team used one part of this creak for the heavy door and a different section for the chair. Listen around three seconds and again around eight.', 'door creak'],
    ['field-steps.png', 'Stone underfoot',
      'Each sharp onset offered a separate footfall. The team cut individual steps from the recording to match the pace of the walk.', 'feet stone'],
    ['field-water.png', 'A wet footfall',
      'The softer splash gives the foot a different surface to land on. Compare the end of each step with the shorter sound on stone.', 'feet water'],
    ['field-street.png', 'Tai Kok Tsui',
      'This recording supplies a layer of the city behind the nearer effects. Listen for movement farther down the street between the louder sounds.', 'hk taikoktsui'],
    ['field-pass.png', 'A car passes',
      'The sound of the engine rises and fades as it crosses the listening position. The team used a section from around nine seconds for a passing car.', 'car passby 2'],
    ['field-splash.png', 'Water from the tyres',
      'Two short sections of the same recording give the passing traffic a wet edge. Listen for the first burst and another about two seconds in.', 'splash 1'],
  ],
}

export async function collectStudies(photo, archive) {
  const existing = [
    ...archive.history,
    ...archive.figures,
    ...archive.rounds.flatMap((r) => [...r.shots, ...r.extras]),
  ]
  const indexed = new Map(existing.map((image) => ['@' + image.full, image]))
  indexed.set('@scorecard', archive.figures[2])
  const studies = {}
  for (const [id, rows] of Object.entries(selections)) {
    if (!quests.some((q) => q.id === id)) throw new Error('Unknown side quest ' + id)
    const cover = covers[id] ?? rows.at(-1)?.[0]
    if (!rows.some(([file]) => file === cover)) throw new Error('Missing cover for ' + id)
    studies[id] = []
    for (const [file, title, caption, recording] of rows) {
      let image
      if (file.startsWith('@')) {
        image = indexed.get(file)
        if (!image) throw new Error('Missing archive image ' + file)
      } else {
        const src = file.startsWith('docs/') ? file : 'web/studies/' + file
        const pair = await reviewPair(src)
        const name = 'study-' + id + '-' + basename(src, extname(src))
        const lossless = pair && src.endsWith('.jpg') ? '.webp' : undefined
        image = await photo(src, pair ? name + '-joined' : name, pair, lossless)
      }
      const track = recording && archive.audio.find((t) => t.title === recording)
      if (recording && archive.audio.length && !track) throw new Error('Missing recording ' + recording)
      studies[id].push({ ...image, title, caption, recording, audio: track?.file, cover: file === cover })
    }
  }
  return studies
}
