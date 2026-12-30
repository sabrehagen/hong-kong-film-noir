// Check the featured galleries in a built edition. Optionally inspect a folder
// of working files before selection. Near matches need a human comparison.
import { createHash } from 'node:crypto'
import { readFileSync, readdirSync } from 'node:fs'
import { join, relative } from 'node:path'
import sharp from 'sharp'

const dir = process.argv[2] || 'web/dist/media'
const candidates = process.argv.includes('--candidates')
const files = candidates
  ? readdirSync(dir, { recursive: true }).filter((f) => /\.(png|jpe?g|webp|svg)$/i.test(f))
  : Object.values(JSON.parse(readFileSync(join(dir, 'archive.json'))).studies).flat().map((s) => s.full)
const seen = new Map()
const previews = []
const digest = (data) => createHash('sha256').update(data).digest('hex')
let repeats = 0, similar = 0

for (const file of files) {
  const src = join(dir, file)
  const image = sharp(src).rotate().toColourspace('srgb').ensureAlpha()
  const { data, info } = await image.clone().raw().toBuffer({ resolveWithObject: true })
  const key = info.width + 'x' + info.height + '/' + digest(data)
  if (seen.has(key)) {
    console.error('Same pixels:', seen.get(key), file)
    repeats++
    continue
  }
  seen.set(key, file)
  const small = await image.resize(48, 48, { fit: 'fill' }).removeAlpha().raw().toBuffer()
  for (const other of previews) {
    let delta = 0
    for (let i = 0; i < small.length; i++) delta += Math.abs(small[i] - other.small[i])
    // Match resizes and re-encodes, but keep small real changes for visual review.
    if (delta / small.length < 5) {
      console.log('Compare visually:', other.file, file)
      similar++
    }
  }
  previews.push({ file, small })
}
console.log(relative('.', dir), '·', files.length, 'images ·', repeats, 'repeats ·', similar, 'pairs to inspect')
if (repeats && !candidates) process.exitCode = 1
