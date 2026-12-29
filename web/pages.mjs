// Rebuild the published edition without access to the production machine.
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import sharp from 'sharp'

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
    rmSync(output, { force: true, recursive: true })
    mkdirSync(output, { recursive: true })
    const publish = (name) => copyFileSync(join(stage, name), join(output, name))
    const images = [
      ...manifest.refs,
      ...manifest.history,
      ...manifest.figures,
      ...manifest.rounds.flatMap((r) => [...r.shots, ...r.extras]),
    ]
    for (const { full, thumb } of images) {
      publish(full)
      if (thumb !== full)
        await sharp(join(stage, full)).resize(460).webp({ quality: 83 }).toFile(join(output, thumb))
    }
    for (const { file } of [...manifest.movies, ...manifest.audio]) publish(file)
    publish('archive.json')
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
