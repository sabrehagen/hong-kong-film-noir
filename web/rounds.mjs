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

// The archived R22 plates share a 112 px header, 16 px margins and 10 px gutters.
// Keep each original panel at full resolution. Both editions reuse these views.
const spotlights = [
  ['taxi_front', 'Taxi nose', 720, [575]],
  ['shot02_boots', 'Boots and trousers', 720, [454]],
  ['shot03_neon', 'Neon lettering', 620, [312, 338]],
  ['i01_armchair', 'Armchair and wallpaper', 640, [520, 220]],
]

async function joinSpotlight(src, target, width, heights) {
  const columns = [0, 1, 2].map((col) => [16 + col * (width + 10), width])
  let y = 112
  const rows = heights.map((height) => {
    const top = y
    y += height + 10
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
  if (r === 22) {
    for (const [name, subject, width, heights] of spotlights) {
      const src = source('spotlight_' + name + '.jpg')
      const title = subject + ' · Reference, Round 21, Round 22 from left to right'
      const image = await photo(src, 'r22-' + name, (target) => joinSpotlight(src, target, width, heights), '.webp')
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
