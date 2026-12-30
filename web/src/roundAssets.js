import { chapters, pad, shots } from './story.js'

export const isScored = (chapter) =>
  Number.isFinite(chapter?.visual) && Number.isFinite(chapter?.technical)

// Keep the image, its caption and the comparison target together. A diagnostic
// round or a video proof can be newer than the last reviewed production still.
export function currentAssets(rounds, journal = chapters) {
  const reviewed = rounds.filter(({ r }) => isScored(journal[r])).sort((a, b) => b.r - a.r)
  const native = (row, i) => {
    const image = row.shots[i]
    return image?.source === 'Production still' && image.full && image.thumb
  }
  const frame = (row, i) => ({
    ...row.shots[i],
    r: row.r,
    title: 'Round ' + pad(row.r) + ' · ' + shots[i],
  })
  const stills = shots.map((name, i) => {
    const row = reviewed.find((row) => native(row, i))
    if (!row) throw new Error('Missing reviewed still for ' + name)
    return frame(row, i)
  })

  // The two sides of the sign must show the same revision.
  for (const row of reviewed) {
    const rear = row.extras?.find((image) => image.title === 'Seafood sign · rear casing')
    if (native(row, 2) && rear?.full) {
      return {
        stills,
        sign: {
          front: frame(row, 2),
          rear: { ...rear, title: 'Round ' + pad(row.r) + ' · ' + rear.title },
        },
      }
    }
  }
  return { stills }
}
