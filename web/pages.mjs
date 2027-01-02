// Rebuild the published edition without access to the production machine.
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { basename, extname, join } from 'node:path'
import sharp from 'sharp'
import { latestRound, readRound, proofGallery, collectFigures } from './rounds.mjs'
import { collectStudies, makeStudyCovers } from './studies.mjs'

const sources = JSON.parse(readFileSync(new URL('pages-sources.json', import.meta.url)))
const release = 'v0.12-production-archive'
const base = 'https://github.com/sabrehagen/hong-kong-film-noir/releases/download/'
const output = 'web/dist/media'
const raw = 'https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/'
// Supporting sheets repeat details from the scored stills. The stills, the
// references and the rear sign proof stay exact.
const sheet = /^r\d+-(contact_sheet|interior_contact_sheet|surface_crops_1to1|ab_optics_glare_grain|walk_stride_strip|opendrt_vs_agx_r10_ab)\.jpg$/
const cache = process.env.ARCHIVE_CACHE || mkdtempSync(join(tmpdir(), 'hk-pages-'))

function download(path, checksum) {
  const file = join(cache, path.split('/').at(-1))
  if (!existsSync(file)) {
    execFileSync('curl', ['-fsSL', '--retry', '4', '--retry-all-errors', '-o', file, base + path], {
      stdio: 'inherit',
    })
  }
  if (createHash('sha256').update(readFileSync(file)).digest('hex') !== checksum)
    throw new Error('Checksum mismatch for ' + path)
  return file
}

async function restore() {
  mkdirSync(cache, { recursive: true })
  const stage = mkdtempSync(join(tmpdir(), 'hk-archive-'))
  try {
    for (const [name, checksum] of Object.entries(sources.assets)) {
      const pack = download(release + '/' + name, checksum)
      execFileSync('tar', ['-xzf', pack, '-C', stage])
    }
    for (const [name, [path, checksum]] of Object.entries(sources.movies))
      copyFileSync(download(path, checksum), join(stage, name))
    for (const [name, source] of Object.entries(sources.docs)) copyFileSync(source, join(stage, name))

    // Only publish files explicitly referenced in this edition's index.
    const manifest = JSON.parse(readFileSync(join(stage, 'archive.json')))
    // Every lighter copy needs its untouched source in the repository. A join
    // points to the sheet it was cut from.
    const originals = new Map(Object.entries(sources.docs))
    const joins = new Set()
    const photo = async (src, id, render, extension = extname(src)) => {
      const full = id + extension
      if (render) await render(join(stage, full))
      else copyFileSync(src, join(stage, full))
      originals.set(full, src)
      if (render && (id.endsWith('-joined') || basename(src).startsWith('spotlight_'))) joins.add(full)
      return { full, thumb: id + '-sm.webp' }
    }
    const proof = manifest.rounds.find((row) => row.r === 20)
    manifest.rounds = manifest.rounds.filter((row) => row.r < 20)
    for (let r = 20; r <= latestRound; r++) {
      const source = (name) => {
        const file = 'docs/rounds/opus-r' + r + '/' + name
        return existsSync(file) ? file : undefined
      }
      const row = await readRound(r, source, photo)
      if (r === 20) row.extras.push(...proofGallery(proof.shots))
      manifest.rounds.push(row)
    }
    manifest.figures = collectFigures((source, name) => copyFileSync(source, join(stage, name)))
    manifest.studies = await collectStudies(photo, manifest)
    rmSync(output, { force: true, recursive: true })
    mkdirSync(output, { recursive: true })
    const publish = (name) => copyFileSync(join(stage, name), join(output, name))
    const images = [
      ...manifest.refs,
      ...manifest.history,
      ...manifest.figures,
      ...manifest.rounds.flatMap((r) => [...r.shots, ...r.extras]),
    ]
    // A study can reuse a frame or diagram already included in this build.
    const known = new Set(images.map((s) => s.full))
    for (const item of Object.values(manifest.studies).flat()) {
      if (!known.has(item.full)) images.push(item)
    }
    // Large working studies, supporting sheets and measured joins get a lighter
    // copy at native dimensions, with a link to the original. Thumbnails and
    // covers still use the staged sources.
    const revision = process.env.GITHUB_SHA || 'main'
    function lighten(full, source, data) {
      if (joins.has(full) && full.endsWith('.webp')) return sharp(data).webp({ quality: 90, effort: 5, smartSubsample: true })
      if (sheet.test(full)) return sharp(data).jpeg({ quality: 88, mozjpeg: true })
      if (!source.startsWith('web/studies/')) return
      if (data.length >= 120_000 && full.endsWith('.webp') && data.toString('ascii', 12, 16) === 'VP8L') {
        // Keep the previous setting on small details like the bat ribs and lace.
        return sharp(data).webp({ quality: data.length < 500_000 ? 77 : 70, effort: 5, smartSubsample: true })
      }
      if (data.length >= 250_000 && full.endsWith('.jpg')) return sharp(data).jpeg({ quality: 82, mozjpeg: true })
    }
    // WebP halves the colour resolution. Lettering in saturated neon can lose its
    // edges, so a join that drifts too far from its panels stays lossless.
    async function faithful(data, copy) {
      const [a, b] = await Promise.all([data, copy].map((file) => sharp(file).removeAlpha().raw().toBuffer()))
      let error = 0
      for (let i = 0; i < a.length; i++) error += (a[i] - b[i]) ** 2
      return 10 * Math.log10((255 ** 2 * a.length) / error) >= 33
    }
    const links = new Map()
    async function publishImage({ full, thumb }) {
      const source = originals.get(full)
      const data = source && readFileSync(join(stage, full))
      const copy = await (data && lighten(full, source, data)?.toBuffer())
      if (copy && copy.length < data.length && (!joins.has(full) || (await faithful(data, copy)))) {
        writeFileSync(join(output, full), copy)
        links.set(full, raw + revision + '/' + source)
      } else publish(full)
      if (thumb !== full) {
        // Match local thumbnails for every measured join, including round plates.
        await sharp(join(stage, full)).resize(460).webp({ quality: joins.has(full) ? 83 : 64 }).toFile(join(output, thumb))
      }
    }
    // Bound decoded image memory while keeping the encoders busy.
    for (let i = 0; i < images.length; i += 4) {
      await Promise.all(images.slice(i, i + 4).map(publishImage))
    }
    // A reused frame has one file and one link, wherever it appears.
    for (const image of [...images, ...Object.values(manifest.studies).flat()]) {
      if (links.has(image.full)) image.original = links.get(image.full)
    }
    for (const cover of await makeStudyCovers(stage, manifest.studies)) publish(cover)
    for (const { file } of [...manifest.movies, ...manifest.audio]) publish(file)
    writeFileSync(join(output, 'archive.json'), JSON.stringify(manifest))
    console.log(
      'Restored',
      images.length,
      'images,',
      manifest.audio.length,
      'recordings and',
      manifest.movies.length,
      'videos',
    )
  } finally {
    rmSync(stage, { recursive: true, force: true })
    if (!process.env.ARCHIVE_CACHE) rmSync(cache, { recursive: true, force: true })
  }
}
await restore()

// Check the actual publication, including the app bundle. CI builds the site
// without running Playwright, so enforce the budget here before the upload.
const bytes = readdirSync('web/dist', { recursive: true, withFileTypes: true })
  .filter((entry) => entry.isFile())
  .reduce((sum, entry) => sum + statSync(join(entry.parentPath, entry.name)).size, 0)
console.log('Pages site:', bytes, 'bytes')
if (bytes >= 940_000_000) throw new Error('Pages archive exceeds its 940 MB budget')
