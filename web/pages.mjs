// Rebuild the published edition without access to the production machine.
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, extname } from 'node:path'
import sharp from 'sharp'
import { latestRound, readRound, proofGallery, collectFigures } from './rounds.mjs'
import { collectStudies, makeStudyCovers } from './studies.mjs'

const sources = JSON.parse(readFileSync(new URL('pages-sources.json', import.meta.url)))
const release = 'v0.12-production-archive'
const base = 'https://github.com/sabrehagen/hong-kong-film-noir/releases/download/'
const output = 'web/dist/media'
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
    const originals = new Map()
    const photo = async (src, id, render, extension = extname(src)) => {
      const full = id + extension
      if (render) await render(join(stage, full))
      else {
        copyFileSync(src, join(stage, full))
        if (src.startsWith('web/studies/') && extension === '.webp') originals.set(full, src)
      }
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
    // Keep the Pages site below 1 GB. Only large, lossless working studies
    // get a lighter copy at native dimensions. Stills, proof plates and
    // measured joins stay exact. Thumbnails still use the lossless sources.
    const revision = process.env.GITHUB_SHA || 'main'
    async function publishImage(image) {
      const { full, thumb } = image
      const source = originals.get(full)
      const data = source && readFileSync(source)
      if (data?.length >= 400_000 && data.toString('ascii', 12, 16) === 'VP8L') {
        await sharp(data).webp({ quality: 95, effort: 3, smartSubsample: true }).toFile(join(output, full))
        image.original = 'https://github.com/sabrehagen/hong-kong-film-noir/blob/' + revision + '/' + source
      } else publish(full)
      if (thumb !== full)
        await sharp(join(stage, full)).resize(460).webp({ quality: 83 }).toFile(join(output, thumb))
    }
    // Bound decoded image memory while keeping the encoders busy.
    for (let i = 0; i < images.length; i += 4) {
      await Promise.all(images.slice(i, i + 4).map(publishImage))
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
