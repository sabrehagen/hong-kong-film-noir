// Assemble only archive material. The production directories and raw voice files stay private.
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  statSync,
  writeFileSync,
  rmSync,
} from 'node:fs'
import { spawnSync } from 'node:child_process'
import { basename, extname } from 'node:path'
import sharp from 'sharp'

const out = 'web/public/media/'
const stills = 'opus_build/stills'
const local = !process.env.ARCHIVE_DOCS_ONLY
const files = (dir) => (existsSync(dir) ? readdirSync(dir).sort() : [])
const present = (path) => existsSync(path) && (local || path.startsWith('docs/'))
const manifest = { rounds: [], refs: [], history: [], audio: [], movies: [] }
const used = new Set(['archive.json'])
mkdirSync(out, { recursive: true })
function needsUpdate(src, name) {
  used.add(name)
  return !existsSync(out + name) || statSync(src).mtimeMs > statSync(out + name).mtimeMs
}
function copy(src, name) {
  if (!present(src)) return
  if (needsUpdate(src, name) || statSync(src).size !== statSync(out + name).size)
    copyFileSync(src, out + name)
  return name
}
async function photo(src, id, tile) {
  const full = id + extname(src)
  const thumb = id + '-sm.webp'
  if (tile != null) {
    if (needsUpdate(src, full)) {
      const i = tile % 6,
        cols = tile < 6 ? 3 : 2
      await sharp(src)
        .extract({ left: (i % cols) * 960, top: Math.floor(i / cols) * 540, width: 960, height: 540 })
        .jpeg({ quality: 96 })
        .toFile(out + full)
    }
  } else if (src !== out + full) copy(src, full)
  else used.add(full)
  if (needsUpdate(out + full, thumb))
    await sharp(out + full)
      .resize(460)
      .webp({ quality: 83 })
      .toFile(out + thumb)
  return { full, thumb }
}
const frames = [540, 744, 906, 1060, 1150, 1260, 78, 355, 420, 470]
const home = ['i01_living', 'i02_kitchenette', 'i03_hallway', 'i04_threshold']
const frameName = (f) => 'f' + String(f).padStart(4, '0')
for (let r = 0; r <= 19; r++) {
  const docs = 'docs/rounds/opus-r' + r
  const source = (name) => [stills + '/r' + r + '/' + name, docs + '/' + name].find(present)
  const stats = source('metrics.json')
  if (!stats) continue
  const { objects, materials, lights, pedestrians, vehicles } = JSON.parse(readFileSync(stats))
  const row = { r, stats: { objects, materials, lights, pedestrians, vehicles }, shots: [], extras: [] }
  for (const [i, f] of frames.entries()) {
    const frame = r < 3 ? ([385, 650, 860][i] ?? f) : f
    const name = (i < 6 ? frameName(frame) + '_dev' : home[i - 6]) + '.jpg'
    const native = source(name)
    const sheet = source(i < 6 ? 'contact_sheet.jpg' : 'interior_contact_sheet.jpg')
    if (!native && !sheet) continue
    const img = await photo(
      native || sheet,
      'r' + r + '-' + i + (native ? '' : '-tile'),
      native ? null : i,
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
  const cpu = stills + '/r' + r + '/cpu_preview/'
  for (const name of files(cpu).filter((n) => /^f\d+.jpg$/.test(n) && local))
    row.extras.push({
      title: 'CPU preview · ' + name.slice(0, 5),
      ...(await photo(cpu + name, 'r' + r + '-cpu-' + name)),
    })
  manifest.rounds.push(row)
}
for (const r of [20, 4, 3, 2]) {
  const dir = stills + (r === 20 ? '/r20_gate_056b98e' : '/r' + r)
  for (const name of files(dir).filter((n) => n.endsWith('.mp4') && local)) {
    const title = name.includes('film')
      ? 'Full film'
      : name.includes('doorway')
        ? 'Doorway'
        : 'Looking down'
    manifest.movies.push({ r, title, file: copy(dir + '/' + name, 'r' + r + '-' + name) })
  }
}
// Round 20 has a verified 480p motion proof at 056b98e, but no developed stills.
const film = manifest.movies.find((m) => m.r === 20 && m.title === 'Full film')
if (film && spawnSync('ffmpeg', ['-version']).status === 0) {
  const shots = []
  for (const [i, frame] of frames.entries()) {
    const id = 'r20-proof-' + i
    if (needsUpdate(out + film.file, id + '.jpg')) {
      const result = spawnSync('ffmpeg', [
        '-v',
        'error',
        '-y',
        '-ss',
        String((frame - 1) / 30),
        '-i',
        out + film.file,
        '-frames:v',
        '1',
        '-q:v',
        '1',
        out + id + '.jpg',
      ])
      if (result.status) throw new Error(result.stderr.toString())
    }
    shots.push({ frame, source: '480p motion proof · 056b98e', ...(await photo(out + id + '.jpg', id)) })
  }
  manifest.rounds.push({ r: 20, shots, extras: [] })
}
for (const set of ['hk_v2', 'hk_interior_v1']) {
  const dir = 'docs/references/' + set
  for (const name of files(dir).filter((n) => n.endsWith('.png')))
    manifest.refs.push(await photo(dir + '/' + name, 'ref-' + manifest.refs.length))
}
for (const [dir, group] of [
  ['references/approved', 'Original concept'],
  ['rounds/initial-neon-pov', 'Initial POV'],
  ['references/hk_v1', 'Hong Kong concept'],
  ['rounds/hk-climb-v1', 'Hong Kong v1'],
  ['rounds/neon-v2', 'Neon v2'],
]) {
  for (const n of files('docs/' + dir)
    .filter((n) => n.endsWith('contact_sheet.jpg'))
    .sort((a, b) => a.localeCompare(b, 'en', { numeric: true }))) {
    const number = n.split('contact_sheet')[0].slice(1, -1).replace('_', '.').split('_')[0]
    manifest.history.push({
      title: group + (number ? ' · R' + number.replace('.astra', '') : ''),
      ...(await photo('docs/' + dir + '/' + n, 'early-' + manifest.history.length)),
    })
  }
}
manifest.figures = []
for (const [name, title] of Object.entries({
  'scores-dark': 'Scores through Round 19',
  'judge_loop-dark': 'The review cycle',
  'scorecard_r19-dark': 'Per-shot scoring at Round 19',
  'pipeline-dark': 'From script to frame',
  'rebuild_matrix-dark': 'Which libraries change?',
  'round_time-dark': 'Where the time went',
})) {
  const file = copy('docs/diagrams/' + name + '.svg', name + '.svg')
  if (file) manifest.figures.push({ full: file, thumb: file, title })
}
const approved = 'mix_noir_stern2_close_r17.wav'
for (const [dir, group] of [
  ['', 'Mixes'],
  ['auditions_elevenlabs/', 'ElevenLabs'],
  ['auditions_local/', 'Local takes'],
  ['cc0_library/', 'Field recordings'],
]) {
  const folder = 'audio/' + dir
  const paths = files(folder).flatMap((n) =>
    group === 'ElevenLabs' && !n.includes('.') && n !== 'raw'
      ? files(folder + n).map((child) => n + '/' + child)
      : [n],
  )
  for (const name of paths.filter(
    (n) => /\.(mp3|wav)$/.test(n) && local && (dir || n.startsWith('mix_noir_')),
  )) {
    const title = basename(name, extname(name))
      .replace(/^mix_noir_|_r17$|^local_/g, '')
      .replaceAll('_', ' ')
    manifest.audio.push({
      group,
      title,
      approved: name === approved,
      file: copy(folder + name, (dir + name).replaceAll('/', '-')),
    })
  }
}
if (present('audio/' + approved)) {
  const wav = readFileSync('audio/' + approved)
  const start = wav.indexOf('data') + 8
  // The mix is 24-bit stereo PCM. Sample peak levels across the minute.
  const block = Math.floor((wav.length - start) / 6 / 80)
  manifest.wave = Array.from({ length: 80 }, (_, i) => {
    let peak = 0
    for (let j = 0; j < block; j += 8)
      peak = Math.max(peak, Math.abs(wav.readIntLE(start + 6 * (i * block + j), 3)))
    return Math.round(2 + 32 * Math.sqrt(peak / 8388608))
  })
}
manifest.audio.sort((a, b) => Number(b.approved) - Number(a.approved))
for (const name of files(out)) if (!used.has(name)) rmSync(out + name)
writeFileSync(out + 'archive.json', JSON.stringify(manifest))
console.log(
  manifest.rounds.length,
  'rounds,',
  manifest.audio.length,
  'recordings,',
  manifest.movies.length,
  'clips',
)
