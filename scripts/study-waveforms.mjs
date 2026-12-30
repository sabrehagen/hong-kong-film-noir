// Regenerate the illustrated audio cues from the approved Pages edition.
// Pass the media folder of a previous full build when adding a new cue.
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import sharp from 'sharp'
import { selections } from '../web/studies.mjs'

const dir = process.argv[2] ?? 'web/dist/media'
const { audio } = JSON.parse(readFileSync(join(dir, 'archive.json')))
for (const [id, rows] of Object.entries(selections)) {
  for (const [file, , , recording] of rows) {
    if (!recording) continue
    const track = audio.find((t) => t.title === recording)
    if (!track) throw new Error('Missing published recording ' + recording)
    const rate = 12000
    const pcm = execFileSync('ffmpeg', [
      '-v', 'error', '-i', join(dir, track.file), '-ac', '1', '-ar', String(rate), '-f', 's16le', '-',
    ], { maxBuffer: 64 * 1024 * 1024 })
    const samples = new Int16Array(pcm.buffer, pcm.byteOffset, pcm.byteLength / 2)
    const peaks = new Array(368).fill(0)
    for (let i = 0; i < samples.length; i++) {
      const bin = Math.floor(i * peaks.length / samples.length)
      peaks[bin] = Math.max(peaks[bin], Math.abs(samples[i]))
    }
    const max = Math.max(...peaks)
    if (!max) throw new Error('Empty recording ' + recording)
    const bars = peaks.map((p, i) => {
      const h = Math.max(1, Math.round(177 * p / max))
      return 'M' + (66 + 4 * i) + ' ' + (316 - h) + 'v' + h * 2
    }).join('')
    const labels = Array.from({ length: 5 }, (_, i) => {
      const x = 64 + 368 * i
      const time = (i * samples.length / rate / 4).toFixed(1)
      return `<path d="M${x} 119V515" stroke="#403a34"/>
        <text x="${x}" y="564" text-anchor="middle">${time}s</text>`
    }).join('')
    const voice = id === 'voice'
    const label = recording.replaceAll('&', '&amp;').replaceAll('<', '&lt;')
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="620">
      <rect width="100%" height="100%" fill="#181613"/>
      <g fill="#c8bfb3" font-family="monospace" font-size="24">
        <text x="64" y="76">${voice ? 'VOICE AUDITION' : 'FIELD RECORDING'} · ${label}</text>
        <text text-anchor="end" x="1536" y="76">RELATIVE PEAKS</text>
        ${labels}
      </g>
      <path d="${bars}" stroke="${voice ? '#fa664c' : '#7bd9c3'}" stroke-width="3"/>
    </svg>`
    await sharp(Buffer.from(svg)).png().toFile(join('web/studies', file))
  }
}
