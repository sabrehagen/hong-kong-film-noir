import sharp from 'sharp'
import { basename } from 'node:path'

// Several earlier studies use dark dividers rather than the marked R21 strip.
// These are measured panels, not a colour test that could cut into the shadows.
const cushions = [[[16, 1160], [1192, 1160]], [[60, 680], [800, 680]]]
const layouts = {
  'seat-edge.jpg': cushions,
  'chair-pillows.jpg': cushions,
  'boot-measurements.png': [[[0, 760], [772, 760]], [[0, 542]]],
  'texture-study.webp': [[[0, 1260], [1280, 1050]], [[0, 770]]],
}

// Each axis lists [start, length] in the archived image. Pack the selected
// rectangles edge to edge at their decoded size, including measurement marks.
export async function joinPanels(src, target, columns, rows) {
  const parts = []
  let top = 0
  for (const [y, height] of rows) {
    let left = 0
    for (const [x, width] of columns) {
      const input = await sharp(src).extract({ left: x, top: y, width, height }).removeAlpha().raw().toBuffer()
      parts.push({ input, raw: { width, height, channels: 3 }, left, top })
      left += width
    }
    top += height
  }
  const width = columns.reduce((sum, [, w]) => sum + w, 0)
  const sheet = sharp({ create: { width, height: top, channels: 3, background: 'black' } }).composite(parts)
  return (target.endsWith('.png') ? sheet.png() : sheet.webp({ lossless: true })).toFile(target)
}

// The R21 blind reviews use an opaque #ff00ff gutter between equal panels.
// Match only that entire band. Keep neon, annotations and all panel pixels.
const gutter = 8
function hasGutter(data, across, along, step, stride) {
  const start = (across - gutter) / 2
  if (!Number.isInteger(start) || start < 1) return false
  function solid(line) {
    for (let i = 0; i < along; i++) {
      if (data.readUInt32BE(line * step + i * stride) !== 0xff00ffff) return false
    }
    return true
  }
  for (let i = start; i < start + gutter; i++) if (!solid(i)) return false
  return !solid(start - 1) && !solid(start + gutter)
}

export async function reviewPair(src) {
  const layout = layouts[basename(src)]
  if (layout) return (target) => joinPanels(src, target, ...layout)
  if (!/\.(png|webp)$/.test(src)) return
  const { data, info } = await sharp(src).ensureAlpha().raw().toBuffer({ resolveWithObject: true })
  const { width, height } = info
  const row = width * 4
  const sideBySide = hasGutter(data, width, height, 4, row)
  const stacked = hasGutter(data, height, width, row, 4)
  if (sideBySide === stacked) return

  // Join each scanline for a side-by-side pair, or the two blocks of rows
  // for a stacked pair. Only the generated site copy goes to disk.
  const stride = sideBySide ? row : data.length
  const gap = sideBySide ? gutter * 4 : gutter * row
  const half = (stride - gap) / 2
  const raw = {
    width: sideBySide ? width - gutter : width,
    height: stacked ? height - gutter : height,
    channels: 4,
  }
  const joined = Buffer.alloc(raw.width * raw.height * raw.channels)
  for (let from = 0, to = 0; from < data.length; from += stride, to += 2 * half) {
    data.copy(joined, to, from, from + half)
    data.copy(joined, to + half, from + half + gap, from + stride)
  }
  return (target) => {
    const image = sharp(joined, { raw })
    return (src.endsWith('.webp') ? image.webp({ lossless: true }) : image.png()).toFile(target)
  }
}
