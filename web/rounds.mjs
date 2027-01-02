// The release snapshot ends with R20 proof frames. Both editions add the same
// scored stills from tracked round folders and keep the earlier cut available.
import { existsSync, readFileSync } from 'node:fs'
import sharp from 'sharp'
import { chapters, pad, shots } from './src/story.js'
import { isScored } from './src/roundAssets.js'
import { joinPanels } from './review-pairs.mjs'

// Adding the journal entry publishes the archived round in both media builds.
export const latestRound = chapters.at(-1).r
export const frames = [540, 744, 906, 1060, 1150, 1260, 78, 355, 420, 470]
const home = ['i01_living', 'i02_kitchenette', 'i03_hallway', 'i04_threshold']
const frameName = (f) => 'f' + String(f).padStart(4, '0')

// All series use 16 px margins and 10 px column gutters. The new plates
// put a caption above each row and move the reference to the right.
const spotlights = {
  22: {
    order: 'Reference, Round 21, Round 22',
    top: 112, gap: 10,
    plates: [
      ['taxi_front', 'Taxi nose', 720, [575]],
      ['shot02_boots', 'Boots and trousers', 720, [454]],
      ['shot03_neon', 'Neon lettering', 620, [312, 338]],
      ['i01_armchair', 'Armchair and wallpaper', 640, [520, 220]],
    ],
  },
  23: {
    order: 'Round 22, Round 23, Reference',
    top: 142, gap: 30,
    plates: [
      ['r23_hero_neon', 'Restaurant lettering and pawn emblem', 560, [282, 299, 300]],
      ['r23_taxi_cpillar_roof', 'Rear pillar, taxi paint and bonnet', 640, [264, 225, 305]],
      ['r23_shot02_canvas_gutter', 'Canvas, grate and gutter', 640, [274, 360, 240]],
      ['r23_i03_sconce_i01_chair', 'Wall lamp, door, table and chair', 530, [248, 457, 173, 501]],
    ],
  },
  24: {
    order: 'Round 23, Round 24, Reference',
    top: 142, gap: 30,
    plates: [
      ['r24_golden_dragon_neon', 'Golden Dragon, lettering and pawnshop · corner reference from Street Panorama', 560, [264, 317, 282, 287, 287]],
      ['r24_taxi_gutter_steam', 'Roof gutter, driver, wheel and food stall', 640, [183, 366, 240, 360]],
      ['r24_shot06_wet_forecourt', 'Forecourt, lamp, sill, trousers and drain', 640, [192, 320, 320, 231, 284]],
      ['r24_interior_sconce_chair_pot', 'Wall lamp, stand, chair, table lamp, pots and floor · no matching pot in the reference', 520, [244, 295, 335, 312, 289, 186]],
    ],
  },
  25: {
    order: 'Round 23, Round 24, Round 25, Reference',
    top: 142, gap: 30, columns: 4,
    plates: [
      ['r25_seafood_r22shadow_guardrail', 'Seafood lettering, pawnshop and rail · rail reference from Apartment Lookback', 484, [255, 264, 403, 387],
        'Round 22, Round 24, Round 25, Reference'],
      ['r25_taxi_cpillar_wingon', 'Silver pillar, dispensary shelves and roast meats', 484, [302, 194, 292, 225, 323]],
      ['r25_shot02_tactile_dsd_shot06_reveals', 'Yellow tiles, drain, reflections, brickwork and lamp', 484, [173, 167, 227, 403, 372, 387]],
      ['r25_i03_glass_i04_alley_i01_arms', 'Wired glass, alley, chair arms and dining nook', 484, [440, 359, 255, 255, 372]],
    ],
  },
  26: {
    order: 'Round 25, Round 26, Reference',
    top: 142, gap: 32,
    plates: [
      ['r26_i01_rain_teapot_chair', 'Window rain, teapot and armchair', 648, [628, 413, 384]],
      ['r26_taxi_roof_lamps_splash', 'Roof trim, tail lamps and front wheel spray', 648, [227, 256, 198, 332]],
      ['r26_shot03_coin_bat_signs', 'Pawn coin, bat and Wing On lettering', 648, [521, 518, 633]],
      ['r26_wet_footways_people', 'Wet paving, raincoats and the cook', 648, [200, 157, 359, 305, 392]],
    ],
  },
  27: {
    order: 'Round 26, Round 27, Reference',
    top: 144, gap: 32,
    plates: [
      ['r27_wet_ground', 'Road, doorway paving, gutter and footway', 648, [583, 154, 153, 260]],
      ['r27_shot03_bat_coin_trusses', 'Bat, coin, trusses and bank lamp', 648, [561, 477, 729]],
      ['r27_street_details', 'Pharmacy, awning, kerb, mirrors and wheel', 648, [310, 316, 202, 384, 446]],
      ['r27_apartment_408', 'Window, tabletop, screen, hall floor, door and glass', 648, [503, 238, 423, 413, 480, 427]],
    ],
  },
  28: {
    order: 'Round 27, Round 28, Reference',
    top: 144, gap: 32,
    plates: [
      ['r28_trail_boots', 'Trail boots and trouser cuffs', 648, [480, 576, 576]],
      ['r28_mirrors_seafood', 'Wing mirrors and restaurant lettering', 484, [233, 287, 228, 236],
        'Round 22, Round 27, Round 28, Reference', 4],
      ['r28_wet_ground', 'Road, footway and doorway paving', 648, [583, 260, 154, 162]],
      ['r28_apartment_408', 'Window signs, palm, hall radio and door', 648, [555, 627, 321, 480]],
    ],
  },
}

async function joinSpotlight(src, target, width, heights, series, count = series.columns ?? 3) {
  const columns = Array.from({ length: count }, (_, col) => [16 + col * (width + 10), width])
  let y = series.top
  const rows = heights.map((height) => {
    const top = y
    y += height + series.gap
    return [top, height]
  })
  return joinPanels(src, target, columns, rows)
}

async function cropSheet(src, tile, target) {
  const i = tile % 6
  const cols = tile < 6 ? 3 : 2
  await sharp(src)
    .extract({ left: (i % cols) * 960, top: Math.floor(i / cols) * 540, width: 960, height: 540 })
    .jpeg({ quality: 96 })
    .toFile(target)
}

export async function readRound(r, source, photo) {
  const stats = source('metrics.json')
  if (!stats) throw new Error('Missing metrics for R' + r)
  const { objects, materials, lights, pedestrians, vehicles } = JSON.parse(readFileSync(stats))
  const row = { r, stats: { objects, materials, lights, pedestrians, vehicles }, shots: [], extras: [] }
  for (const [i, f] of frames.entries()) {
    const frame = r < 3 ? ([385, 650, 860][i] ?? f) : f
    const name = (i < 6 ? frameName(frame) + '_dev' : home[i - 6]) + '.jpg'
    const native = source(name)
    const sheet = source(i < 6 ? 'contact_sheet.jpg' : 'interior_contact_sheet.jpg')
    if (i >= 6 && r < 3) break
    if (!native && !sheet) throw new Error('Missing R' + r + ' shot ' + i)
    const img = await photo(
      native || sheet,
      'r' + r + '-' + i + (native ? '' : '-tile'),
      native ? null : (target) => cropSheet(sheet, i, target),
    )
    row.shots.push({ ...img, frame, source: native ? 'Production still' : 'Contact sheet crop' })
  }
  for (const [name, title] of Object.entries({
    surface_crops_1to1: 'Surface details at 1:1',
    proof_seafood_rear: 'Seafood sign · rear casing',
    ab_optics_glare_grain: 'Optics · glare and grain',
    walk_stride_strip: 'Pedestrian stride study',
    opendrt_vs_agx_r10_ab: 'Colour test · OpenDRT vs AgX',
    contact_sheet: 'Street contact sheet',
    interior_contact_sheet: 'Apartment contact sheet',
  })) {
    const src = source(name + '.jpg')
    if (src) row.extras.push({ title, ...(await photo(src, 'r' + r + '-' + name)) })
  }
  const series = spotlights[r]
  if (series) {
    for (const [name, subject, width, heights, order = series.order, columns] of series.plates) {
      const src = source('spotlight_' + name + '.jpg')
      const title = subject + ' · ' + order + ' from left to right'
      const id = 'r' + r + '-' + name.replace(/^r\d+_/, '')
      const image = await photo(src, id, (target) => joinSpotlight(src, target, width, heights, series, columns), '.webp')
      row.extras.push({ title, ...image })
    }
  }
  return row
}

export function proofGallery(images) {
  return images.map((img, i) => ({
    ...img,
    title: 'R20 · 480p motion proof · ' + shots[i] + ' · 056b98e',
  }))
}

export function collectFigures(copy) {
  const card = chapters.filter(isScored).reverse().flatMap(({ r }) =>
    ['png', 'svg'].map((ext) => ['scorecard_r' + r + '-dark.' + ext, 'Per-shot scoring at Round ' + pad(r)]),
  ).find(([name]) => existsSync('docs/diagrams/' + name))
  if (!card) throw new Error('Missing archived scorecard')

  return [
    ['scores-dark.svg', 'Judge scores by round'],
    ['judge_loop-dark.svg', 'The review cycle'],
    card,
    ['pipeline-dark.svg', 'From script to frame'],
    ['rebuild_matrix-dark.svg', 'Which libraries change?'],
    ['round_time-dark.svg', 'Where the time went'],
  ].map(([name, title]) => {
    copy('docs/diagrams/' + name, name)
    return { title, full: name, thumb: name }
  })
}
