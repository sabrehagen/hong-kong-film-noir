// Public selections only. The first image opens the story. Retain the original
// resolution for inspection and use the archive's normal thumbnail pipeline.
import { basename, extname } from 'node:path'
import { quests } from './src/story.js'

const selections = {
  motion: [
    ['walk-plan.png', 'Two ways through the street',
      'The red line follows the Round 20 camera. The blue line follows the Cut 7 test. Start at the doorway halfway down the plan and follow the paths towards the bottom. The red spike back towards the building is the detour. The numbers mark frames. This plot was rebuilt from the two camera tracks and the original plotting code over the later apartment layout.'],
    ['cut7-seated.jpg', 'A less formal pose',
      'Cut 7, frame 1. The detective sits with his knees apart. This simple lighting pass lets the team check posture and timing before the finished lighting goes in.'],
    ['cut7-turn.jpg', 'Turning towards the taxi',
      'Cut 7, frame 1324. The approaching taxi gives him a reason to turn his head. The team timed the glance to catch the front of the cab before it swept past.'],
  ],
  boots: [
    ['boot-measurements.png', 'Measuring against the paving',
      'The reference is on the left and Round 20 on the right. The reviewers used the paving as a scale, then marked the width of the boots in green and the trousers in yellow. These are estimates from the image.'],
    ['boot-outline.png', 'The missing waist',
      'The old sole on the left narrows all the way to the heel. The proposed sole on the right draws in at the arch, then widens again at the heel.'],
    ['boot-remodel.jpg', 'A wider stance',
      'Read across from the reference to the first Round 22 version and the revised boots. Follow the gap between the feet, then the shape of the toe caps under the laces.'],
  ],
  armchair: [
    ['armchair.jpg', 'Fitting the chair beside the table',
      'The lower row shows the reference, the old seat, the remodel and the plan. Follow the front edge of the chair. The strip of floor beside the table shows how much space the shallower frame gave back.'],
    ['seat-edge.jpg', 'The cord was too thick',
      'The left pair shows the reference. The first attempt at piping on the right was more than twice as thick. The lower right is an inspection view with the knee out of the way, outside the film.'],
  ],
  bonnet: [
    ['bonnet-inspection.jpg', 'The dip above the grille',
      'A studio inspection of the first model. In the lower pair the paint and reflections are gone. The hollow is still there, so changing the lighting would never have fixed it.'],
    ['bonnet-and-mirrors.jpg', 'Where the bonnet opens',
      'The model and vehicle reference are at the top. Below them, the raised centre ends above the chrome. A strip of red wing now separates each mirror foot from the moving panel.'],
  ],
  wallpaper: [
    ['wallpaper.png', 'Branches above the radio',
      'Two versions of the same patch of wall. Look between the scroll and the vase. Where the stems join matters as much as the number of flowers.'],
    ['plum-repeat.jpg', 'The half-drop repeat',
      'Round 22 print study. Follow a fork in a branch across to the next strip. It reappears half a repeat lower. The stains do not repeat with the flowers.'],
  ],
  driver: [
    ['docs/rounds/opus-r21/driver_lookdev_v2.jpg', 'From the cabin to the kerb',
      'The left column shows the earlier driver. The middle columns test the new driver under different cabin lights. The last column shows the reference. Check the hands on the wheel, then see how much of the face survives the wet windscreen.'],
    ['docs/rounds/opus-r21/driver_closeup_wheel_grip.jpg', 'Fingers around the rim',
      'A view from inside the taxi isolates the grip. Trace the bent fingers around the steering wheel and the folds at the wrist.'],
  ],
  steam: [
    ['steam.png', 'Behind the food cart',
      'Two street crops from the Round 21 review. Follow the vapour across the apron and the bright trays. The cook is partly hidden in both frames.'],
  ],
  blur: [
    ['blur.jpg', 'A sharp door and soft walls',
      'Round 20 is on the left. Round 21 is on the right. Check the glass straight ahead, then the red paper on the near wall in the enlarged strips below. The side wall moves through the frame much faster.'],
  ],
  crowd: [
    ['alley.png', 'A gap in the umbrellas',
      'Round 20 is on the left and Round 21 on the right. Look underneath the pawn sign. In the right view, a patch of wet pavement separates the people in front from those farther down the lane.'],
  ],
  taxi: [
    ['taxi-trim.jpg', 'The boot lid and window trim',
      'The unpainted view shows the curve of the boot lid. In the window close-ups, follow the bright strip to the end of the glass. It stops before the rear pillar.'],
  ],
  road: [
    ['puddle.jpg', 'Which puddle looks wet?',
      'The reference sits at the left, Round 20 in the middle and Round 19 on the right. Look at the little glints near the tyre and the broken edge of the yellow reflection.'],
  ],
  sign: [
    ['neon-shadows.jpg', 'What makes the letters stand out?',
      'From left to right, the reference, the original Round 22 frame and a rejected lighting study. Look just beneath the red strokes. Dark metal behind the bright faces gives the letters depth against the panel.'],
    ['neon-offset.jpg', 'Where the shadow falls',
      'The enlarged reference at the top shows the dark shape on the sign behind the letters. The trial below darkened the metal edges. The filmmaker wanted more distance between each glowing stroke and its shadow.'],
    ['pawn-letter.jpg', 'Centring the pawn character',
      'The outline tests move 押 inside the green border. Compare the gaps above and below the character as it moves up.'],
  ],
  home: [
    ['radio-and-scroll.jpg', 'A little more space above the radio',
      'Round 22 interior study before the chair remodel. Look between the bottom of the scroll and the radio, then follow the edge of the rug past the table.'],
  ],
}

export async function collectStudies(photo) {
  const studies = {}
  for (const [id, rows] of Object.entries(selections)) {
    if (!quests.some((q) => q.id === id)) throw new Error('Unknown side quest ' + id)
    studies[id] = []
    for (const [file, title, caption] of rows) {
      const src = file.startsWith('docs/') ? file : 'web/studies/' + file
      const image = await photo(src, 'study-' + id + '-' + basename(src, extname(src)))
      studies[id].push({ ...image, title, caption })
    }
  }
  return studies
}
