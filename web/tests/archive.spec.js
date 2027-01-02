import { chapters, quests, shots, pad } from '../src/story.js'
import { currentAssets } from '../src/roundAssets.js'
import { test, expect } from '@playwright/test'
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import sharp from 'sharp'
import { glossary } from '../src/terms.js'
import { glossaryMessages } from '../src/glossaryMessages.js'
import { entries } from '../src/glossaryIndex.js'
import { pathsFor, relatedTerms, subjects } from '../src/taxonomy.js'
import { connections } from '../src/taxonomyData.js'
import { reviewPair } from '../review-pairs.mjs'

const latest = chapters.findLast((c) => c.visual != null && c.technical != null)
const roundLabel = 'Round ' + pad(latest.r)
const button = (page, name) => page.getByRole('button', { name, exact: true })
const choose = (page, name) => button(page, name).click()
const pages = process.env.ARCHIVE_PAGES === '1'
const originalLabel = (image) => (image.original.endsWith('.jpg') ? 'Original JPEG' : 'Lossless original')
// Pages publishes lighter joins. WebP halves the colour resolution, which shows
// up in saturated neon, so compare the luminance that carries the detail. Other
// editions keep every pixel.
function expectPanel(seen, panel, id, channels = 3) {
  if (!pages) return expect(seen.equals(panel), id).toBe(true)
  expect(seen.length, id).toBe(panel.length)
  let error = 0
  for (let i = 0; i < panel.length; i += channels)
    error += (0.299 * (seen[i] - panel[i]) + 0.587 * (seen[i + 1] - panel[i + 1]) + 0.114 * (seen[i + 2] - panel[i + 2])) ** 2
  expect(10 * Math.log10((255 ** 2 * panel.length) / channels / error), id + ' luminance PSNR').toBeGreaterThan(32)
}

test('ten references open on the correct shot and first available round', async ({ page }) => {
  await page.goto('/')
  await expect(page.locator('.strip button')).toHaveCount(10)
  await choose(page, 'View full image')
  await page.keyboard.press('ArrowRight')
  await expect(page.locator('dialog img')).toHaveAttribute('src', /ref-1.png/)
  await page.keyboard.press('Escape')
  await choose(page, 'Explore evolution')
  await expect(page.getByLabel('Version A')).toHaveValue('-1')
  await expect(page.getByLabel('Version B')).toHaveValue('0')
  await page.goBack()
  await choose(page, 'Living Room')
  await choose(page, 'Explore evolution')
  await expect(page.getByLabel('Select shot')).toHaveValue('6')
  await expect(page.getByLabel('Version B')).toHaveValue('3')
  await expect(button(page, 'Previous round B')).toBeDisabled()
  await expect(page.locator('.side0.layer img')).toHaveAttribute('src', /ref-6.png/)
})
test('compare two rounds, drag, zoom, pan, change modes, step and replay', async ({ page }) => {
  await page.goto('/')
  await choose(page, 'Compare')
  await expect(page.getByLabel('Version A')).toHaveValue('4')
  await expect(page.getByLabel('Version B')).toHaveValue('10')
  const { x, y, width, height } = await page.locator('.board').boundingBox()
  await page.mouse.move(x + width / 2, y + height / 2)
  await page.mouse.down()
  await page.mouse.move(x + width / 4, y + height / 2)
  await page.mouse.up()
  expect(+(await page.locator('input').inputValue())).toBeCloseTo(25, 0)
  await choose(page, 'Zoom in')
  await page.mouse.move(x + width * 0.65, y + height / 2)
  await page.mouse.down()
  await page.mouse.move(x + width * 0.75, y + height / 2)
  await page.mouse.up()
  const transforms = await page
    .locator('.layer img')
    .evaluateAll((imgs) => imgs.map((i) => i.style.transform))
  expect(transforms[0]).toEqual(transforms[1])
  expect(transforms[0]).not.toContain('translate(0%')
  await choose(page, 'Fullscreen')
  await page.keyboard.press('Escape')
  await choose(page, 'Split')
  await expect(page.locator('.Split .layer')).toHaveCount(2)
  await page.keyboard.press('Shift+ArrowRight')
  await page.keyboard.press('ArrowLeft')
  await expect(page.getByLabel('Version A')).toHaveValue('5')
  await expect(page.getByLabel('Version B')).toHaveValue('9')
  await choose(page, 'Single')
  await expect(page.locator('.layer')).toHaveCount(1)
  await choose(page, 'Play rounds')
  await expect(page.getByLabel('Version B')).toHaveValue('10')
  await choose(page, 'Pause')
  await page.reload()
  await expect(page.locator('.Single')).toBeVisible()
  await expect(page.getByLabel('Version B')).toHaveValue('10')
})
test('journal, side quests and production studies', async ({ page }) => {
  expect(chapters[9].technical).toBe(8.97)
  expect(chapters[10].technical).toBe(9.18)
  await page.goto('/')
  await choose(page, 'Rounds')
  await expect(page.locator('.chapter')).toHaveCount(chapters.length)
  await page.locator('.chapter').last().click()
  await expect(button(page, 'Next')).toBeDisabled()
  await choose(page, 'All rounds')
  await page.locator('.chapter').nth(10).click()
  await expect(page.locator('h1')).toHaveText('Neon on wet asphalt')
  await choose(page, 'Next')
  await expect(page.locator('h1')).toHaveText('Dinner for one')
  await page.goBack()
  await expect(page.locator('h1')).toHaveText('Neon on wet asphalt')
  await page.getByText('Compare this shot').click()
  await expect(page.getByLabel('Version A')).toHaveValue('9')
  await choose(page, 'Side Quests')
  await page.locator('.tests').click()
  await choose(page, 'Enlarge R10 · Colour test')
  await expect(page.locator('dialog img')).toHaveJSProperty('complete', true)
  await page.keyboard.press('Escape')
  await expect(page.locator('dialog')).toHaveCount(0)
})
test('Side Quests preserve old links, omit round navigation and show distinct study galleries', async ({
  page,
}) => {
  test.setTimeout(90000)
  await page.setViewportSize({ width: 360, height: 810 })
  await page.goto('/?page=Side+quests&quest=driver')
  await expect(page.locator('h1')).toHaveText('The man behind the wheel')
  await expect(button(page, 'Side Quests')).toHaveAttribute('aria-current', 'page')
  await expect(button(page, 'Hero Shots')).toBeVisible()
  await choose(page, 'All Side Quests')
  await expect(page.locator('h1')).toHaveText('Side Quests')
  for (const { id, title, study } of quests) {
    await page.locator('.quest-card.' + id).click()
    await expect(page.locator('h1')).toHaveText(title)
    await expect(page.locator('article')).not.toContainText(/Round by round|Earlier renders|Compare Round \d+ with the reference|R\d+ notes/)
    if (study) await expect(page.getByRole('heading', { name: 'Round ' + pad(study.round) + ' study' })).toBeVisible()
    const strip = page.locator('.study-strip button')
    await expect(strip.first()).toBeVisible()
    const total = await strip.count()
    expect(total, id).toBeLessThanOrEqual(8)
    if (id === 'boots' || id === 'bonnet') expect(total).toBe(8)
    const first = await page.locator('.study-image img').getAttribute('src')
    await choose(page, 'Previous study')
    await expect(strip.last()).toHaveAttribute('aria-pressed', 'true')
    await expect(page.locator('.study-image img')).not.toHaveAttribute('src', first)
    await choose(page, 'Next study')
    await expect(page.locator('.study-image img')).toHaveAttribute('src', first)
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360)
    await choose(page, 'All Side Quests')
  }
  await choose(page, 'Rounds')
  await page.locator('.origin').click()
  await expect(page.locator('h1')).toHaveText('Before the first round')
})
test('Side Quest cards show the selected cover without changing the gallery order', async ({ page, request }) => {
  const { studies } = await (await request.get('/media/archive.json')).json()
  await page.goto('/?page=Side+Quests&quest=steam')
  await expect(page.locator('h1')).toHaveText('Side Quests')
  await expect(page).not.toHaveURL(/quest=steam/)
  await expect(page.locator('.quest-card')).toHaveCount(quests.length)
  await expect(page.locator('.quest-card.steam')).toHaveCount(0)
  for (const [id, items] of Object.entries(studies)) {
    const covers = items.filter((item) => item.cover)
    expect(covers, id).toHaveLength(1)
    const card = page.locator('.quest-card.' + id + ' img')
    await expect(card).toHaveAttribute('src', './media/' + (covers[0].coverThumb ?? covers[0].thumb))
    await card.evaluate((image) => image.decode())
  }
  for (const id of ['boots', 'bonnet', 'voice']) expect(studies[id].at(-1).cover).toBe(true)
  expect(studies.motion.find((item) => item.cover).full).toMatch(/walk-plan\.png$/)
  expect(studies.wallpaper.find((item) => item.cover).full).toMatch(/plum-repeat.jpg$/)
  for (const id of ['boots', 'bonnet', 'armchair', 'shadow', 'cloth'])
    expect(studies[id].at(-1).coverThumb).toMatch(/-cover.webp$/)
  await page.locator('.quest-card.boots').click()
  await expect(page.locator('.study-image img')).toHaveAttribute('src', './media/' + studies.boots[0].full)
})
test('the route, shoe overlays and review decisions can be inspected at full size', async ({ page }) => {
  await page.goto('/?page=Side+quests&quest=motion')
  await expect(page.locator('.study-image img')).toHaveAttribute('src', /walk-plan.png$/)
  await expect(page.locator('figcaption')).toContainText('blue line')
  await choose(page, 'Enlarge Two ways through the street')
  await choose(page, 'Toggle original size')
  await expect(page.locator('dialog .native img')).toHaveJSProperty('naturalHeight', 1800)
  await page.keyboard.press('ArrowRight')
  await expect(page.locator('dialog img')).toHaveAttribute('src', /walk-first.jpg$/)
  await page.keyboard.press('Escape')
  await expect(page.locator('.study-strip button').nth(1)).toHaveAttribute('aria-pressed', 'true')
  await choose(page, 'Turning towards the taxi')
  await expect(page.locator('figcaption a')).toHaveAttribute('href', /cut7-turn.jpg$/)
  await page.setViewportSize({ width: 320, height: 700 })
  await page.goto('/?page=Side+quests&quest=boots')
  await expect(page.locator('.study-image img')).toHaveAttribute('src', /boot-measurements-joined.png$/)
  await choose(page, 'The missing waist')
  await expect(page.locator('.study-image img')).toHaveAttribute('src', /boot-outline.png$/)
  await choose(page, 'A wider stance')
  await choose(page, 'Enlarge A wider stance')
  await expect(page.locator('dialog img')).toHaveAttribute('src', /boot-remodel.jpg$/)
  await page.keyboard.press('Escape')
  await page.goto('/?page=Side+quests&quest=blur')
  await expect(page.locator('article > p').first()).toContainText('reconsider the same frames')
  await expect(page.locator('.study-image')).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320)
})
test('review pairs keep every pixel on both sides of the join', async ({}, testInfo) => {
  for (const [id, source, stacked] of [['crowd', 'alley.png', false], ['road', 'forecourt.webp', true]]) {
    const original = 'web/studies/' + source
    const name = 'web/dist/media/study-' + id + '-' + source.split('.')[0] + '-joined'
    const full = name + '.' + source.split('.')[1]
    const { width, height } = await sharp(original).metadata()
    const w = stacked ? width : (width - 8) / 2
    const h = stacked ? (height - 8) / 2 : height
    expect(await sharp(full).metadata()).toMatchObject({ width: stacked ? w : 2 * w, height: stacked ? 2 * h : h })
    for (const side of [0, 1]) {
      const panel = (file, gap) => sharp(file).extract({
        width: w, height: h,
        left: stacked ? 0 : side * (w + gap), top: stacked ? side * (h + gap) : 0,
      }).ensureAlpha().raw().toBuffer()
      expectPanel(await panel(full, 0), await panel(original, 8), id, 4)
    }
    // Thumbnails come from the exact join in every edition.
    const exact = await (await reviewPair(original))(testInfo.outputPath(source)).then(() => testInfo.outputPath(source))
    const thumb = await sharp(exact).resize(460).webp({ quality: 83 }).toBuffer()
    expect(thumb.equals(readFileSync(name + '-sm.webp'))).toBe(true)
  }
})
test('all archive links resolve to files and the ten shots stay aligned', async ({ request }) => {
  const data = await (await request.get('/media/archive.json')).json()
  expect(data.refs).toHaveLength(10)
  const ids = data.rounds.map((r) => r.r)
  expect(ids).toEqual([...new Set(ids)].sort((a, b) => a - b))
  for (const r of [20, 21, 22, 23, 24, 25, 26, 27, 28]) {
    const row = data.rounds.find((row) => row.r === r)
    expect(row.shots.every((s) => s.source === 'Production still')).toBeTruthy()
    expect(row.shots.map((s) => s.frame)).toEqual([540, 744, 906, 1060, 1150, 1260, 78, 355, 420, 470])
    if (r === 20 && process.env.ARCHIVE_PAGES === '1')
      expect(row.extras.filter((e) => e.title.includes('056b98e'))).toHaveLength(10)
  }
  expect(Object.keys(data.studies).sort()).toEqual(quests.map(q => q.id).sort())
  expect(data.audio.some((track) => track.file.includes('mix_noir_v2_hifi'))).toBe(false)
  if (data.audio.length) {
    expect(data.audio.filter((track) => track.approved).map((track) => track.title)).toEqual(['stern2 close'])
  }
  if (pages) {
    const bytes = readdirSync('web/dist', { recursive: true })
      .reduce((size, file) => {
        const info = statSync('web/dist/' + file)
        return size + (info.isFile() ? info.size : 0)
      }, 0)
    expect(bytes, 'GitHub Pages published site size').toBeLessThan(940_000_000)
  }
  // Every lighter copy keeps its dimensions and links to its tracked source.
  const images = [...data.rounds.flatMap((r) => [...r.shots, ...r.extras]), ...Object.values(data.studies).flat()]
  const links = new Map(images.filter((i) => i.original).map((i) => [i.full, i.original]))
  expect(links.size > 0).toBe(pages)
  for (const [full, original] of links) {
    const path = original.match(/^https:\/\/raw\.githubusercontent\.com\/sabrehagen\/hong-kong-film-noir\/[^/]+\/((?:docs\/rounds|web\/studies)\/.+)$/)?.[1]
    expect(existsSync(path), original).toBe(true)
    expect(full).not.toMatch(/^(r\d+-\d+(-tile)?\.jpg|ref-|scorecard|.*proof_seafood_rear)/)
    const lighter = 'web/dist/media/' + full
    const published = await sharp(lighter).metadata()
    expect(published.format, full).toBe(full.endsWith('.jpg') ? 'jpeg' : 'webp')
    // A join omits margins and gutters, so compare its panels in the join tests.
    if (!full.includes('-joined.') && !path.includes('/spotlight_')) {
      const source = await sharp(path).metadata()
      expect([published.width, published.height], full).toEqual([source.width, source.height])
      expect(statSync(lighter).size, full).toBeLessThan(statSync(path).size)
    }
  }
  for (const item of images) expect(item.original, item.full).toBe(links.get(item.full))
  const seen = new Set()
  for (const [id, items] of Object.entries(data.studies)) {
    expect(items.length, id).toBeGreaterThan(0)
    expect(items.length, id).toBeLessThanOrEqual(8)
    for (const item of items) {
      expect(item.title && item.caption, id).toBeTruthy()
      expect(seen.has(item.full), item.full).toBe(false)
      seen.add(item.full)
      if (item.recording && data.audio.length)
        expect(data.audio.some(t => t.file === item.audio && t.title === item.recording)).toBeTruthy()
    }
  }
  expect(new Set(quests.map((q) => q.id)).size).toBe(quests.length)
  for (const { id, rounds, shot, study } of quests) {
    expect(shots[shot], id).toBeTruthy()
    expect(rounds, id).toEqual([...new Set(rounds)].sort((a, b) => a - b))
    for (const r of rounds) expect(chapters[r]?.r, id).toBe(r)
    if (study) expect(study.round, id).toBeGreaterThan(rounds.at(-1))
  }
  for (const { r, shots } of data.rounds) expect(shots).toHaveLength(r < 3 ? 6 : 10)
  for (const name of JSON.stringify(data).matchAll(/"(?:file|thumb|full)":"([^"]+)"/g))
    expect(existsSync('web/dist/media/' + name[1]), name[1]).toBe(true)
})
test('sound studies load the corresponding public take and stop when switching', async ({ page, request }) => {
  const data = await (await request.get('/media/archive.json')).json()
  for (const id of ['voice', 'field']) {
    await page.goto('/?page=Side+Quests&quest=' + id)
    const player = page.locator('.study-viewer audio')
    if (data.audio.length) {
      await expect(player).toHaveAttribute('src', './media/' + data.studies[id][0].audio)
      await player.evaluate((a) => a.play())
      await choose(page, 'Next study')
      await expect(player).toHaveAttribute('src', './media/' + data.studies[id][1].audio)
      await expect(player).toHaveJSProperty('paused', true)
    } else {
      await expect(page.locator('.audio-note')).toBeVisible()
      await expect(player).toHaveCount(0)
    }
  }
})
test('watch with sound, switch clips, audition takes and field recordings', async ({
  page,
  request,
}) => {
  const data = await (await request.get('/media/archive.json')).json()
  test.skip(!data.movies.length || !data.audio.length, 'Production media absent')
  await page.goto('/')
  await choose(page, 'Watch film')
  await page.waitForFunction(
    () =>
      document.querySelector('video')?.currentTime > 0.3 &&
      document.querySelector('audio')?.currentTime > 0.1,
  )
  await page.locator('video').evaluate((v) => (v.currentTime = 22))
  await page.waitForFunction(() => document.querySelector('audio').currentTime > 21)
  await choose(page, 'R04 · Doorway')
  await expect(page.locator('audio')).toHaveCount(0)
  await choose(page, 'Close')
  await choose(page, 'Audio')
  await page.locator('audio').evaluate((a) => {
    a.currentTime = 12
  })
  await page.locator('.tracks button').nth(1).click()
  await page.waitForFunction(() => document.querySelector('audio')?.currentTime > 12.1)
  await choose(page, 'Local takes')
  await page.locator('.tracks button').first().click()
  await page.waitForFunction(
    () =>
      document.querySelector('audio')?.currentTime > 0 &&
      document.querySelector('audio').currentTime < 4,
  )
  await choose(page, 'Field recordings')
  await page.locator('.tracks button').first().click()
  await expect(page.locator('audio')).toHaveAttribute('src', /cc0_library/)
})
test('mobile layouts keep navigation, active shots and rounds visible', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto('/')
  await choose(page, 'Doorway Threshold')
  await expect(button(page, 'Doorway Threshold')).toBeInViewport()
  await choose(page, 'Explore evolution')
  await page.getByLabel('Version B').selectOption(String(latest.r))
  await expect(button(page, 'Show ' + roundLabel)).toBeInViewport()
  for (const name of ['Compare', 'Hero Shots', 'Rounds', 'Side Quests', 'Audio', 'Glossary', 'Taxonomy', 'AI Process']) {
    await choose(page, name)
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375)
  }
})

test('current assets follow each shot and keep sign evidence from a single round', () => {
  const scored = { visual: 9.1, technical: 9.6 }
  const row = (r) => ({
    r,
    shots: shots.map((_, i) => ({ source: 'Production still', full: r + '-' + i, thumb: 'thumb' })),
    extras: [{ title: 'Seafood sign · rear casing', full: 'rear-' + r }],
  })
  const next = row(3)
  next.shots[1].source = 'Contact sheet crop'
  next.shots[6].source = '480p motion proof'
  next.extras = []
  const { stills, sign } = currentAssets([next, row(2), row(4)], { 2: scored, 3: scored, 4: {} })
  expect(stills[1].r).toBe(2)
  expect(stills[6]).toMatchObject({ full: '2-6', title: 'Round 02 · Living Room' })
  expect(stills[7]).toMatchObject({ full: '3-7', title: 'Round 03 · Kitchenette' })
  expect(stills[2].r).toBe(3)
  expect(sign.front.full).toBe('2-2')
  expect(sign.rear.full).toBe('rear-2')
})

test('current illustrations, scores and links agree with the published round', async ({ page, request }) => {
  const { rounds, figures } = await (await request.get('/media/archive.json')).json()
  const archived = readdirSync('docs/rounds')
    .filter((dir) => /^opus-r\d+$/.test(dir) && existsSync('docs/rounds/' + dir + '/metrics.json'))
    .map((dir) => Number(dir.slice(6)))
  expect(Math.max(...archived), 'Add every archived round to the journal').toBeLessThanOrEqual(chapters.at(-1).r)
  const row = rounds.find(({ r }) => r === latest.r)
  expect(row.shots).toHaveLength(shots.length)
  expect(figures[2].full).toMatch(new RegExp('^scorecard_r' + latest.r + '-dark[.](png|svg)$'))
  expect(figures[2].title).toContain(roundLabel)

  await page.goto('/?page=Glossary')
  const headings = page.locator('.term-heading')
  await expect(headings).toHaveCount(glossary.length)
  for (const [i, { shot }] of glossary.entries()) {
    const header = headings.nth(i)
    await expect(header.locator('img')).toHaveAttribute('src', './media/' + row.shots[shot].full)
    await expect(header.locator('button')).toHaveText(roundLabel + ' · ' + shots[shot])
  }
  await headings.first().locator('button').click()
  const viewer = page.locator('dialog img')
  for (let n = 0; n < shots.length; n++) {
    const i = (glossary[0].shot + n) % shots.length
    await expect(viewer).toHaveAttribute('alt', roundLabel + ' · ' + shots[i])
    await expect(viewer).toHaveAttribute('src', './media/' + row.shots[i].full)
    await choose(page, 'Next image')
  }
  await choose(page, 'Close')
  await choose(page, 'Explore Antimacassar in Taxonomy')
  await expect(page.locator('.tax-image img')).toHaveAttribute('src', './media/' + row.shots[6].full)
  await choose(page, 'Enlarge ' + roundLabel + ' · Living Room')
  await expect(viewer).toHaveAttribute('src', './media/' + row.shots[6].full)
  await choose(page, 'Next image')
  await expect(viewer).toHaveAttribute('alt', roundLabel + ' · Kitchenette')
  await expect(viewer).toHaveAttribute('src', './media/' + row.shots[7].full)
  await choose(page, 'Close')

  await page.goto('/?hero=7')
  const card = page.locator('.chapter').filter({ hasText: 'Revise and repeat' })
  await expect(card.locator('img')).toHaveAttribute('src', './media/' + row.shots[6].thumb)
  await expect(card).toContainText('visual realism ' + latest.visual.toFixed(2))
  await expect(card).toContainText('technical quality ' + latest.technical.toFixed(2))
  await card.click()
  await expect(page.getByLabel('Version B')).toHaveValue(String(latest.r))

  await choose(page, 'AI Process')
  const sign = page.getByRole('region', { name: 'One restaurant, one sign' })
  await choose(sign, 'Front')
  await expect(sign.locator('img')).toHaveAttribute('src', './media/' + row.shots[2].full)
  await choose(sign, 'Reverse')
  const rear = row.extras.find((e) => e.title === 'Seafood sign · rear casing')
  await expect(sign.locator('img')).toHaveAttribute('src', './media/' + rear.full)
})

test('glossary searches terms, alternate names and descriptions across sections', async ({ page }) => {
  await page.goto('/')
  await choose(page, 'Glossary')
  await expect(page).toHaveURL(/page=Glossary/)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Glossary')
  await expect(page.locator('h2')).toHaveText(glossary.map((s) => s.title))
  const terms = glossary.flatMap((s) => s.terms.map(([term]) => term))
  await expect(page.locator('dt')).toHaveText(terms)
  expect(new Set(terms).size).toBe(terms.length)
  const search = page.getByRole('searchbox')
  const first = page.locator('dt').first()
  for (const [query, term] of [
    ['TWILL', 'Twill'],
    ['fillets', 'Fillet'],
    ['22 mm C1 tangent fillet', 'Fillet'],
    ['cement/silt fillets', 'Cement fillet'],
    ['rounded fillet edge with a corded seam running along the edge', 'Cushion edge'],
    ['corded seam', 'Welt piping'],
    ['drop shadow', 'Drop shadow'],
    ['needlecord', 'Needlecord'],
    ['vertical corduroy', 'Corduroy'],
    ['knife edge cushion', 'Knife-edge cushion'],
    ['wales', 'Wale'],
    ['puckered seams', 'Seam puckering'],
    ['cotton duck', 'Canvas'],
    ['plain weave', 'Plain weave'],
    ['weft yarn', 'Weft'],
    ['trail shoes', 'Trail boot'],
    ['lacing throat', 'Throat'],
    ['rubber rand', 'Rand'],
    ['grille foot bar', 'Grille foot bar'],
    ['black rubber surround', 'Rubber boot'],
    ['tapering wing mirror stem', 'Mirror stalk'],
    ['cast shadow', 'Cast shadow'],
    ['rear shielding', 'Letter back'],
    ['AABB', 'Axis-aligned bounding box'],
    ['high pass filter', 'High-pass filter'],
    ['stance width', 'Stance width'],
    ['eyestay', 'Eyestay'],
    ['running bond', 'Stretcher bond'],
    ['渠務署', 'Drainage Services Department 渠務署'],
    ['room tone', 'Room tone'],
    ['WSOLA', 'WSOLA'],
    ['diagonal weave', 'Twill'],
    ['draped', 'Drape'],
    ['cuffs', 'Cuff'],
    ['true indigo denim & draped cuffs', 'Denim'],
    ['belt line', 'Beltline'],
    ['plum branch', 'Bough'],
    ['bergere', 'Bergère'],
    ['1960s HK bentwood show-wood club chair', 'Club chair'],
    ['1960s Hong Kong bentwood show wood club armchair', 'Club chair'],
    ['1960s HK', '1960s Hong Kong interiors'],
    ['club armchair', 'Club chair'],
    ['bentwood', 'Bentwood'],
    ['show-wood', 'Show wood'],
    ['box-edge damask cushions with welt piping', 'Box-edge cushion'],
    ['crest rail', 'Backrest crest'],
    ['washed cotton', 'Washed cotton'],
    ['seat-deck', 'Seat deck'],
    ['damask', 'Damask'],
    ['welt piping', 'Welt piping'],
    ['chrome grille header', 'Grille header'],
    ['power-dome', 'Power dome'],
    ['proud', 'Proud'],
    ['stamped lip', 'Stamped lip'],
    ['mirror base seal', 'Gasket'],
    ['woven stripe shirting', 'Shirting'],
    ['interlocking pavers', 'Interlocking paving'],
    ['lime mortar', 'Lime mortar'],
    ['咖喱魚蛋', 'Curry fish balls 咖喱魚蛋'],
    ['close-mic baritone', 'Baritone'],
    ['chroma subsampling', 'Chroma subsampling'],
    ['raked mortar', 'Raked joint'],
    ['wall light brass', 'Sconce'],
    ['half-drop', 'Half-drop'],
  ]) {
    await search.fill(query)
    await expect(first).toHaveText(term)
  }
  await choose(page, 'Wallpaper & pattern')
  await expect(page.locator('h2')).toHaveText('Wallpaper & pattern')
  await page.reload()
  await expect(search).toHaveValue('half-drop')
  await expect(button(page, 'Wallpaper & pattern')).toHaveAttribute('aria-pressed', 'true')
  await choose(page, 'Enlarge ' + roundLabel + ' · Hallway')
  await expect(page.locator('dialog img')).toHaveAttribute('alt', roundLabel + ' · Hallway')
  await page.keyboard.press('Escape')
  await choose(page, 'Rounds')
  await page.goBack()
  await expect(search).toHaveValue('half-drop')
  await expect(first).toHaveText('Half-drop')
  await search.fill('twill')
  await expect(page.getByText('No matching terms')).toBeVisible()
  await choose(page, 'Show all terms')
  await expect(search).toHaveValue('')
  await expect(page.getByRole('heading', { name: 'Textiles & tailoring' })).toBeAttached()
})

test('glossary has one reviewed message excerpt for every term', () => {
  const positions = new Set()
  const sourced = []
  for (const { source, position, role, date, excerpts } of glossaryMessages) {
    const id = (source ?? 'Production conversation') + '#' + position
    expect(Number.isInteger(position) && position >= 0 && !positions.has(id), id).toBe(true)
    positions.add(id)
    if (source) expect(source).toMatch(/^[\p{L} &’-]+$/u)
    expect(['user', 'assistant', 'brief', 'measurement']).toContain(role)
    expect(new Date(date).toISOString().slice(0, 10)).toBe(date)
    expect(excerpts.length).toBeGreaterThan(0)
    for (const { text, terms } of excerpts) {
      expect(text).not.toMatch(/(?:https?:|t3-(?:thread|context):|file:|\/home\/|\/tmp\/|github_token)/i)
      expect(Object.keys(terms).length).toBeGreaterThan(0)
      for (const [term, phrase] of Object.entries(terms)) {
        if (phrase !== null) expect(phrase.length > 0 && text.includes(phrase), term).toBe(true)
        sourced.push(term)
      }
    }
  }
  expect(sourced.sort()).toEqual(glossary.flatMap((s) => s.terms.map(([term]) => term)).sort())
})

test('glossary distinguishes sources and meanings of fillet across the project', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 720 })
  await page.goto('/?page=Glossary&q=fillet')
  await expect(page.locator('dt').first()).toHaveText('Fillet')
  const dialog = page.getByRole('dialog')
  for (const [term, source, role, phrase] of [
    ['Fillet', 'Taxi bumper study', 'Assistant', 'fillet'],
    ['Cement fillet', 'Entrance masonry', 'Design brief', 'cement/silt fillets'],
    ['Cushion edge', 'Production conversation', 'User', 'rounded fillet edge'],
  ]) {
    await choose(page, 'View message for ' + term)
    await expect(dialog.locator('small')).toHaveText(source)
    await expect(dialog.locator('.message-byline')).toContainText(role)
    await expect(dialog.locator('mark')).toHaveText(phrase)
    expect(await dialog.evaluate((d) => d.scrollWidth <= d.clientWidth)).toBe(true)
    await choose(page, 'Close')
  }
  await choose(page, 'Explore Fillet in Taxonomy')
  await expect(page.locator('#tax-name')).toHaveText('Fillet')
  await expect(page.locator('.tax-entry > p')).toContainText('22 mm')
  await page.getByRole('link', { name: /^Cement fillet / }).click()
  await choose(page, 'View message')
  await page.reload()
  await expect(dialog.locator('small')).toHaveText('Entrance masonry')
  await expect(dialog.locator('mark')).toHaveText('cement/silt fillets')
})

test('glossary opens a useful passage, links to it and preserves the filters', async ({ page }) => {
  await page.goto('/?page=Glossary&q=grille&group=Taxi+bodywork')
  const trigger = button(page, 'View message for Grille')
  await trigger.click()
  const dialog = page.getByRole('dialog', { name: 'Message for Grille' })
  await expect(dialog.locator('blockquote')).toContainText('crisp chrome grille slats')
  await expect(dialog.locator('mark')).toHaveText('grille')
  await expect(dialog).toContainText('Message #4184')
  await dialog.locator('summary').click()
  await expect(dialog.locator('details[open]')).toContainText('crochet antimacassar')
  await expect(dialog.getByRole('button', { name: 'Copy link' })).toHaveCount(0)
  await expect(dialog).not.toContainText('Formatting simplified')
  const url = page.url()
  expect(new URL(url).searchParams.get('example')).toBe('Grille')
  await page.keyboard.press('Escape')
  await expect(dialog).toHaveCount(0)
  await expect(page).not.toHaveURL(/example=/)
  await expect(trigger).toBeFocused()
  await page.goto(url)
  await page.reload()
  await expect(dialog.locator('mark')).toHaveText('grille')
  await choose(page, 'Close')
  await expect(page.getByRole('searchbox')).toHaveValue('grille')
  await expect(button(page, 'Taxi bodywork')).toHaveAttribute('aria-pressed', 'true')
})

test('glossary distinguishes related context and keeps quoted variants on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 680 })
  await page.goto('/?page=Glossary&q=club+chair&example=Club+chair')
  const dialog = page.getByRole('dialog')
  await expect(dialog.locator('mark')).toHaveText('club armchair')
  await expect(dialog.locator('blockquote')).toContainText('1960s HK bentwood show-wood')
  await expect(dialog).toContainText('Message #9079')
  expect(await dialog.evaluate((d) => d.scrollWidth <= d.clientWidth)).toBe(true)
  await choose(page, 'Close')
  await page.getByRole('searchbox').fill('vignette')
  await choose(page, 'View message for Vignette')
  await expect(dialog).toContainText('without naming it directly')
  await expect(dialog.locator('mark')).toHaveCount(0)
  await expect(dialog.getByRole('link')).toHaveAttribute('href', /grade\.py#L243/)
  await choose(page, 'Close')
  await page.getByRole('searchbox').fill('魚蛋')
  await choose(page, 'View message for Curry fish balls 咖喱魚蛋')
  await expect(dialog.locator('mark')).toHaveText('咖喱魚蛋')
  expect(await dialog.evaluate((d) => d.scrollWidth <= d.clientWidth)).toBe(true)
  await page.goto('/?page=Glossary&example=missing')
  await expect(page.locator('h1')).toHaveText('Glossary')
  await expect(dialog).toHaveCount(0)
})

test('mobile glossary keeps the navigation reachable and filters by section', async ({ page }) => {
  await page.goto('/?page=Glossary')
  const sections = page.getByLabel('Glossary section', { exact: true })
  for (const width of [320, 375, 768]) {
    await page.setViewportSize({ width, height: 812 })
    await expect(button(page, 'Glossary')).toBeInViewport({ ratio: 1 })
    await expect(sections).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
  }
  await sections.selectOption('Timber & joinery')
  await expect(page.locator('h2')).toHaveText('Timber & joinery')
  await expect(page.locator('dt', { hasText: 'Wainscoting' })).toBeAttached()
  await page.getByRole('searchbox').fill('arris')
  await expect(page.locator('dt').first()).toHaveText('Arris')
  await page.setViewportSize({ width: 320, height: 812 })
  await sections.selectOption('Seating & upholstery')
  await page.getByRole('searchbox').fill('1960s HK bentwood show-wood club chair')
  await page.reload()
  await expect(page.locator('dt').first()).toHaveText('Club chair')
  await expect(sections).toHaveValue('Seating & upholstery')
  await choose(page, 'Enlarge ' + roundLabel + ' · Living Room')
  await expect(page.locator('dialog img')).toHaveAttribute('alt', roundLabel + ' · Living Room')
  await page.keyboard.press('Escape')
  await sections.selectOption('Hong Kong street life')
  await page.getByRole('searchbox').fill('egg waffle')
  await expect(page.locator('dt').first()).toHaveText('Egg waffle 雞蛋仔')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320)
})

test('taxonomy covers every entry and only links to real, distinct terms', () => {
  const labels = new Set()
  expect(subjects.map((s) => s.subject).sort()).toEqual(glossary.map((s) => s.title).sort())
  for (const { branches } of subjects) {
    for (const { label, terms } of branches) {
      expect(labels.has(label), label).toBe(false)
      labels.add(label)
      expect(terms.length).toBeGreaterThan(0)
      expect(new Set(terms).size).toBe(terms.length)
      expect(terms.every((name) => entries.has(name))).toBe(true)
    }
  }
  for (const [term, entry] of entries) {
    const primary = pathsFor(term)[0]
    expect(primary?.subject, term).toBe(entry.section)
    const related = relatedTerms(term, primary)
    expect(related.length, term).toBeGreaterThan(0)
    expect(related.every((r) => r.term !== term && r.branch.terms.includes(r.term)), term).toBe(true)
  }
  for (const [term, ...links] of connections) {
    expect(links.every((name) => relatedTerms(name, pathsFor(name)[0]).some((r) => r.term === term)), term).toBe(true)
  }
})

test('taxonomy follows the denim example from the glossary, including its message and history', async ({ page }) => {
  await page.goto('/?page=Glossary&q=denim')
  await choose(page, 'Explore Denim in Taxonomy')
  const title = page.locator('#tax-name')
  await expect(title).toHaveText('Denim')
  await expect(page.locator('.tax-path')).toContainText('Fabrics')
  await expect(page.locator('.tax-entry > p')).toHaveText(entries.get('Denim').definition)
  for (const name of ['Cotton', 'Twill', 'Indigo', 'Drape', 'Cuff']) {
    await expect(page.getByRole('link', { name: new RegExp('^' + name + ' ') })).toBeVisible()
  }
  await choose(page, 'View message')
  await expect(page.locator('dialog blockquote')).toHaveText('true indigo denim & draped cuffs')
  await page.reload()
  await expect(page.locator('dialog mark')).toHaveText('denim')
  await expect(page.getByRole('dialog')).not.toContainText('Formatting simplified')
  await choose(page, 'Close')
  await page.getByRole('link', { name: /^Drape / }).click()
  await expect(title).toHaveText('Drape')
  await expect(page.locator('.tax-path')).toContainText('Fabric behaviour')
  await choose(page, 'View message')
  await expect(page.locator('dialog mark')).toHaveText('draped')
  await page.keyboard.press('Escape')
  await page.goBack()
  await expect(title).toHaveText('Denim')
  await page.goForward()
  await expect(title).toHaveText('Drape')
  await choose(page, 'Open in Glossary')
  await expect(page.getByRole('searchbox')).toHaveValue('Drape')
  await expect(page.locator('dt').first()).toHaveText('Drape')
})

test('taxonomy expands, collapses and switches paths for one shared headword', async ({ page }) => {
  await page.goto('/?page=Taxonomy')
  const tree = page.locator('.tax-tree')
  await expect(page.locator('#tax-name')).toHaveText('Antimacassar')
  await expect(page.locator('.tax-path')).toContainText('Decorative textiles')
  await expect(tree.locator('[aria-current]')).toHaveText('Antimacassar')
  await choose(page, 'Collapse all')
  await expect(tree.locator('.tax-leaf')).toHaveCount(0)
  await choose(tree, 'Textiles & tailoring')
  await choose(tree, 'Weave structures')
  await choose(tree, 'Herringbone')
  await expect(page.locator('#tax-name')).toHaveText('Herringbone')
  await expect(page.locator('.tax-path')).toContainText('Weave structures')
  await page.locator('.tax-also button').filter({ hasText: 'Flooring' }).click()
  await expect(page.locator('.tax-path')).toContainText('Timber & joinery')
  await page.locator('.tax-also button').filter({ hasText: 'Paving patterns' }).click()
  await page.reload()
  await expect(page.locator('.tax-path')).toContainText('Paving & drainage')
  await expect(tree.locator('[aria-current]')).toHaveText('Herringbone')
  await choose(page, 'Enlarge ' + roundLabel + ' · Pavement & Boots')
  await expect(page.locator('dialog img')).toHaveAttribute('alt', roundLabel + ' · Pavement & Boots')
  await choose(page, 'Close')
  await choose(page, 'Expand all')
  await expect(tree.locator('.tax-branch[aria-expanded=false]')).toHaveCount(0)
  await expect(tree.locator('[aria-current]')).toHaveCount(1)
})

test('mobile taxonomy filters by group and alias and handles empty searches', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 756 })
  await page.goto('/')
  await choose(page, 'Taxonomy')
  const search = page.getByRole('searchbox')
  const tree = page.locator('.tax-tree')
  await search.fill('Weave structures')
  await expect(button(tree, 'Herringbone')).toBeVisible()
  await search.fill('cuffs')
  await expect(page.locator('#tax-name')).toHaveText('Cuff')
  await search.fill('draped')
  await expect(page.locator('#tax-name')).toHaveText('Drape')
  await search.fill('no such garment')
  await expect(page.getByText('No matching terms')).toBeVisible()
  await choose(page, 'Browse all subjects')
  await expect(page.locator('#tax-name')).toHaveText('Antimacassar')
  await search.fill('魚蛋')
  await choose(tree, 'Curry fish balls 咖喱魚蛋')
  await expect(page.locator('#tax-name')).toBeInViewport()
  await expect(page.locator('.tax-tree [aria-current]')).toHaveCount(1)
  await choose(page, 'Back to the tree')
  await expect(search).toBeInViewport()
  await page.reload()
  await expect(search).toHaveValue('魚蛋')
  await expect(page.locator('#tax-name')).toHaveText('Curry fish balls 咖喱魚蛋')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320)
})

test('AI Process connects the opening prompts, reference sheets and review rounds', async ({ page }) => {
  await page.goto('/')
  await choose(page, 'Read the original prompts')
  await expect(page).toHaveURL(/page=AI\+Process/)
  await expect(page.locator('h1')).toHaveText('AI Process')
  await expect(page.locator('.exchange blockquote')).toHaveCount(17)
  await page.getByText('The opening prompt', { exact: true }).click()
  await expect(page.locator('details[open]')).toContainText('until the input reference images are a 9/10')
  await page.locator('summary').last().click()
  await expect(page.locator('details').last()).toContainText('looking back at the character')
  await choose(page, 'First film')
  await expect(page.locator('figure').first().getByRole('img')).toHaveAttribute('alt', 'Initial POV')
  const sheet = page.getByRole('region', { name: 'The night the references became Gold' })
  await choose(sheet, 'Enlarge Gold reference · Pavement & Boots')
  await expect(page.locator('dialog img')).toHaveAttribute('src', /ref-1.png/)
  await page.keyboard.press('ArrowRight')
  await expect(page.locator('dialog img')).toHaveAttribute('src', /ref-2.png/)
  await page.keyboard.press('Escape')
  await choose(page, 'Open Round 02')
  await expect(page.locator('h1')).toHaveText('Sound enters the street')
  await page.goBack()
  await expect(page.locator('h1')).toHaveText('AI Process')
  await choose(page, 'See what the scores missed')
  await expect(page.locator('h1')).toHaveText('What the scores missed')
})

test('AI Process works on a phone, including every image and the reusable brief', async ({
  page,
  context,
}) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.setViewportSize({ width: 320, height: 812 })
  await page.goto('/')
  await expect(button(page, 'AI Process')).toBeInViewport({ ratio: 1 })
  await choose(page, 'AI Process')
  await page.reload()
  await expect(page.locator('.exchange figure')).toHaveCount(17)
  for (const figure of await page.locator('.exchange figure').all()) {
    for (const view of await figure.locator('.process-views button').all()) {
      await view.click()
      await expect(view).toHaveAttribute('aria-pressed', 'true')
      for (const img of await figure.getByRole('img').all()) {
        await img.scrollIntoViewIfNeeded()
        await img.evaluate((element) => element.decode())
      }
    }
  }
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320)
  await choose(page, 'Jump to the reusable brief')
  const heading = page.getByRole('heading', { name: 'A brief you can reuse' })
  await expect(heading).toBeFocused()
  await expect(heading).toBeInViewport({ ratio: 1 })
  await choose(page, 'Copy brief')
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain('wait for approval')
})

for (const [roundNumber, plates, topOffset, rowGap, defaultColumns = 3] of [
  [22, [
    ['taxi_front', 720, [575]], ['shot02_boots', 720, [454]],
    ['shot03_neon', 620, [312, 338]], ['i01_armchair', 640, [520, 220]],
  ], 112, 10],
  [23, [
    ['hero_neon', 560, [282, 299, 300]], ['taxi_cpillar_roof', 640, [264, 225, 305]],
    ['shot02_canvas_gutter', 640, [274, 360, 240]], ['i03_sconce_i01_chair', 530, [248, 457, 173, 501]],
  ], 142, 30],
  [24, [
    ['golden_dragon_neon', 560, [264, 317, 282, 287, 287]], ['taxi_gutter_steam', 640, [183, 366, 240, 360]],
    ['shot06_wet_forecourt', 640, [192, 320, 320, 231, 284]],
    ['interior_sconce_chair_pot', 520, [244, 295, 335, 312, 289, 186]],
  ], 142, 30],
  [25, [
    ['seafood_r22shadow_guardrail', 484, [255, 264, 403, 387]],
    ['taxi_cpillar_wingon', 484, [302, 194, 292, 225, 323]],
    ['shot02_tactile_dsd_shot06_reveals', 484, [173, 167, 227, 403, 372, 387]],
    ['i03_glass_i04_alley_i01_arms', 484, [440, 359, 255, 255, 372]],
  ], 142, 30, 4],
  [26, [
    ['i01_rain_teapot_chair', 648, [628, 413, 384]],
    ['taxi_roof_lamps_splash', 648, [227, 256, 198, 332]],
    ['shot03_coin_bat_signs', 648, [521, 518, 633]],
    ['wet_footways_people', 648, [200, 157, 359, 305, 392]],
  ], 142, 32],
  [27, [
    ['wet_ground', 648, [583, 154, 153, 260]],
    ['shot03_bat_coin_trusses', 648, [561, 477, 729]],
    ['street_details', 648, [310, 316, 202, 384, 446]],
    ['apartment_408', 648, [503, 238, 423, 413, 480, 427]],
  ], 144, 32],
  [28, [
    ['trail_boots', 648, [480, 576, 576]],
    ['mirrors_seafood', 484, [233, 287, 228, 236], 4],
    ['wet_ground', 648, [583, 260, 154, 162]],
    ['apartment_408', 648, [555, 627, 321, 480]],
  ], 144, 32],
]) {
  test('Round ' + roundNumber + ' joins the original comparison panels without gutters or lost pixels', async () => {
    const prefix = roundNumber >= 23 ? 'r' + roundNumber + '_' : ''
    for (const [id, width, heights, columns = defaultColumns] of plates) {
      const original = 'docs/rounds/opus-r' + roundNumber + '/spotlight_' + prefix + id + '.jpg'
      const joined = 'web/dist/media/r' + roundNumber + '-' + id + '.webp'
      const { data, info } = await sharp(joined).removeAlpha().raw().toBuffer({ resolveWithObject: true })
      expect(info.width).toBe(columns * width)
      let top = 0
      for (const [row, height] of heights.entries()) {
        for (let col = 0; col < columns; col++) {
          const panel = await sharp(original).extract({
            left: 16 + col * (width + 10), top: topOffset + top + row * rowGap, width, height,
          }).raw().toBuffer()
          const seen = await sharp(data, { raw: info })
            .extract({ left: col * width, top, width, height }).raw().toBuffer()
          expectPanel(seen, panel, id)
        }
        top += height
      }
      expect(info.height).toBe(top)
    }
  })

  test('Round ' + roundNumber + ' opens the sealed comparisons and preserves the earlier motion proof', async ({ page, request }) => {
    const data = await (await request.get('/media/archive.json')).json()
    const round = data.rounds.find((row) => row.r === roundNumber)
    expect(chapters[28]).toMatchObject({ visual: 9.47, technical: 9.72, date: '2027-01-02', shot: 1 })
    expect(chapters[27]).toMatchObject({ visual: 9.42, technical: 9.68, date: '2027-01-02', shot: 4 })
    expect(chapters[26]).toMatchObject({ visual: 9.39, technical: 9.71, date: '2027-01-01', shot: 6 })
    expect(chapters[25]).toMatchObject({ visual: 9.35, technical: 9.68, date: '2027-01-01', shot: 2 })
    expect(chapters[24]).toMatchObject({ visual: 9.30, technical: 9.62, date: '2027-01-01', shot: 4 })
    expect(chapters[23]).toMatchObject({ visual: 9.24, technical: 9.66, date: '2026-12-31', shot: 2 })
    expect(chapters[22]).toMatchObject({ visual: 9.16, technical: 9.66, day: 31, shot: 2 })
    const names = [
      'f0540_dev', 'f0744_dev', 'f0906_dev', 'f1060_dev', 'f1150_dev', 'f1260_dev',
      'i01_living', 'i02_kitchenette', 'i03_hallway', 'i04_threshold',
    ]
    const archived = (file) => readFileSync('docs/rounds/opus-r' + roundNumber + '/' + file)
    const staged = (file) => readFileSync('web/dist/media/' + file)
    for (const [i, shot] of round.shots.entries()) {
      expect(staged(shot.full).equals(archived(names[i] + '.jpg')), names[i]).toBe(true)
    }
    const rear = round.extras.find((item) => item.title === 'Seafood sign · rear casing')
    expect(staged(rear.full).equals(archived('proof_seafood_rear.jpg'))).toBe(true)
    if (latest.r === roundNumber) {
      const scorecard = data.figures[2].full
      expect(staged(scorecard).equals(readFileSync('docs/diagrams/scorecard_r' + roundNumber + '-dark.png'))).toBe(true)
      expect(data.studies.review.at(-1).full).toBe(scorecard)
      expect(data.movies.some((movie) => movie.r === roundNumber)).toBe(false)
    }
    await page.goto('/?page=Rounds&round=' + roundNumber)
    await expect(page.locator('h1')).toHaveText(chapters[roundNumber].title)
    await expect(page.locator('article > h2')).toHaveText([
      'From the cutting room',
      'Camera views',
      'Related Side Quests',
    ])
    const facts = {
      22: ['9.16', '9.66', '1bca7ce', '29–0–1 (wins, ties, losses)', '102/102', '8/8'],
      23: ['9.24', '9.66', 'ce02037', '28–2–0 (wins, losses, ties)', '101/101', '8/8', '24/24', '33/33', '164 verdicts'],
      24: ['9.30', '9.62', 'f8e6f61', '23336be', '24–6–0 (wins, losses, ties)', '101/101', '8/8', '24/24', '33/33', '152 verdicts', '22 further observations'],
      25: ['9.35', '9.68', '4699b7b', '26–4–0 (wins, losses, ties)', '101/101', '8/8', '24/24', '33/33', '118 verdicts', '24 further observations'],
      26: ['9.39', '9.71', 'c0b805d', '24–5–1 (wins, losses, ties)', '101/101', '8/8', '24/24', '33/33', '116 verdicts', '28 further observations', '10/10 passed with every area allowed to change', '2/10 passed the stricter regional check'],
      27: ['9.42', '9.68', '5ff5ee8', '27–1–2 (wins, losses, ties)', '101/101', '8/8', '24/24', '33/33',
        '9.425 (+0.038)', '9.683 (−0.030)', '130 verdicts', '27 further observations', 'unwaived', 'edited after the render'],
      28: ['9.47', '9.72', 'bf3eab4', '19–8–3 (wins, losses, ties)', '101/101', '8/8', '24/24', '33/33',
        '9.469 (+0.044)', '9.506', '9.415', '9.717 (+0.034)', 'all 30 calibrated marks rose', '8.733',
        '107 verdicts', '27 further observations', '0.917 to 0.755', 'No waiver', 'zero undeclared tiles',
        'effort 25', 'Round 29 branch', 'taxi badge', 'stall height', '1,970 seconds'],
    }[roundNumber]
    for (const phrase of facts)
      await expect(page.locator('.feature')).toContainText(phrase)
    const comparisons = round.extras.filter((item) => item.title.includes('from left to right'))
    expect(comparisons).toHaveLength(4)
    if (roundNumber === 28) {
      expect(comparisons.map((p) => p.full)).toEqual(plates.map(([id]) => 'r28-' + id + '.webp'))
      for (const [i, plate] of comparisons.entries())
        expect(plate.title).toContain(i === 1 ? 'Round 22, Round 27, Round 28, Reference' : 'Round 27, Round 28, Reference')
    }
    if (roundNumber === 27) {
      for (const plate of comparisons) expect(plate.title).toContain('Round 26, Round 27, Reference')
    }
    if (roundNumber === 26) {
      for (const plate of comparisons) expect(plate.title).toContain('Round 25, Round 26, Reference')
    }
    if (roundNumber === 25) {
      expect(comparisons[0].title).toContain('Round 22, Round 24, Round 25, Reference')
      for (const plate of comparisons.slice(1))
        expect(plate.title).toContain('Round 23, Round 24, Round 25, Reference')
    }
    for (const item of comparisons) {
      await choose(page, item.title)
      await expect(page.locator('dialog img')).toHaveAttribute('src', './media/' + item.full)
      const link = page.locator('dialog').getByRole('link', { name: 'Original JPEG' })
      if (item.original) await expect(link).toHaveAttribute('href', item.original)
      else await expect(link).toHaveCount(0)
      await page.locator('dialog img').evaluate((image) => image.decode())
      await choose(page, 'Close')
    }
    await choose(page, 'Neon Canopy')
    await expect(page.getByLabel('Version A')).toHaveValue(String(roundNumber - 1))
    await expect(page.getByLabel('Version B')).toHaveValue(String(roundNumber))
    await expect(page.locator('.side1.layer img')).toHaveAttribute('src', './media/r' + roundNumber + '-2.jpg')
    const related = { 22: 'shadow', 23: 'english', 24: 'pawn', 25: 'throw', 26: 'coin', 27: 'ruby', 28: 'lettering' }[roundNumber]
    await page.locator('.quick .quest-card.' + related).click()
    await expect(page.locator('h1')).toHaveText(quests.find((q) => q.id === related).title)
  })
}

test('Round 22 study sequences preserve the decisions, captions, links and full-size originals', async ({ page, request }) => {
  test.setTimeout(90000)
  const { studies } = await (await request.get('/media/archive.json')).json()
  for (const [id, phrase] of Object.entries({
    bonnet: 'length back', armchair: 'centred the pillow', boots: 'approved the boots',
    wallpaper: 'half a block', taxi: 'boot lid', sign: '押', shadow: 'oxblood enamel',
    home: 'raised the scroll', cloth: 'Round 23', review: 'paving between the legs', optics: 'dark gaps',
  })) {
    const quest = quests.find((q) => q.id === id)
    expect(quest.rounds).toContain(22)
    expect(quest.study?.round).not.toBe(22)
    await page.goto('/?page=Side+quests&quest=' + id)
    if (id === 'armchair') {
      await page.setViewportSize({ width: 360, height: 740 })
      await page.reload()
    }
    await expect(page.locator('article > p').first()).toContainText(phrase)
    for (const study of studies[id]) {
      await choose(page.locator('.study-strip'), study.title)
      await expect(page.locator('figcaption p').first()).toHaveText(study.caption)
      await expect(page.getByRole('link', { name: 'Open full size' })).toHaveAttribute('href', './media/' + study.full)
      await page.locator('.study-image img').evaluate((img) => img.decode())
    }
    const last = studies[id].at(-1)
    await choose(page, 'Enlarge ' + last.title)
    await choose(page, 'Toggle original size')
    await expect(page.locator('dialog img')).toHaveAttribute('src', './media/' + last.full)
    await choose(page, 'Close')
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  }
})

test('Round 22 glossary and taxonomy distinguish a rib, a seam and a shadow', async ({ page }) => {
  await page.goto('/?page=Glossary&q=corduroy')
  await choose(page, 'View message for Corduroy')
  await page.reload()
  await expect(page.locator('dialog small')).toHaveText('Armchair fitting')
  await expect(page.locator('.message-byline')).toHaveText('User · 30 Dec 2026 · Message #210')
  await expect(page.locator('dialog mark')).toHaveText('corduroy')
  await choose(page, 'Close')
  await choose(page, 'Explore Corduroy in Taxonomy')
  await expect(page.locator('.tax-path')).toContainText('Fabrics')
  await page.locator('.tax-also button').filter({ hasText: 'Cushions & coverings' }).click()
  await expect(page.locator('.tax-entry > p')).toHaveText(entries.get('Corduroy').definition)
  await choose(page, 'View message')
  await expect(page.locator('dialog mark')).toHaveText('corduroy')
  await choose(page, 'Close')
  await page.getByRole('link', { name: /^Knife-edge cushion / }).click()
  await expect(page.locator('#tax-name')).toHaveText('Knife-edge cushion')
  await choose(page, 'View message')
  await expect(page.locator('dialog mark')).toHaveText('knife-edge cushion')
  await page.goto('/?page=Taxonomy&term=Letter+back')
  await page.getByRole('link', { name: /^Cast shadow / }).click()
  await choose(page, 'View message')
  await expect(page.locator('dialog small')).toHaveText('Neon shadow review')
  await expect(page.locator('dialog mark')).toHaveText('cast shadows')
  await expect(page.locator('dialog blockquote')).toContainText('water beads')
})

test('the neon review links the light test to the finished frame and Side Quest', async ({ page }) => {
  await page.goto('/?page=AI+Process')
  const entry = page.getByRole('region', { name: 'Where the red belongs' })
  await expect(entry.locator('blockquote')).toContainText('i liked the darker sign from before')
  await choose(entry, 'Light test')
  await expect(entry.locator('img')).toHaveAttribute('src', /neon-key.webp$/)
  await choose(entry, 'Round 22')
  await expect(entry.locator('img')).toHaveAttribute('src', /r22-2.jpg$/)
  await choose(entry, 'Inspect the shadow tests')
  await expect(page).toHaveURL(/quest=shadow/)
})

test('Round 23 studies preserve the working tests, original links and cover details', async ({ page, request }) => {
  test.setTimeout(90000)
  const { studies } = await (await request.get('/media/archive.json')).json()
  for (const id of ['english', 'pillar', 'lamp', 'beads', 'roof', 'canvas', 'glow', 'rigging', 'door', 'table', 'queue', 'gutter']) {
    const quest = quests.find((q) => q.id === id)
    expect(quest.rounds).toContain(23)
    await page.goto('/?page=Side+Quests&quest=' + id)
    if (id === 'roof') await page.setViewportSize({ width: 320, height: 720 })
    await page.reload()
    await expect(page.locator('h1')).toHaveText(quest.title)
    for (const study of studies[id]) {
      await choose(page.locator('.study-strip'), study.title)
      await expect(page.locator('figcaption p').first()).toHaveText(study.caption)
      await expect(page.getByRole('link', { name: 'Open full size' })).toHaveAttribute('href', './media/' + study.full)
      await page.locator('.study-image img').evaluate((img) => img.decode())
    }
    const last = studies[id].at(-1)
    await choose(page, 'Enlarge ' + last.title)
    await choose(page, 'Toggle original size')
    await expect(page.locator('dialog img')).toHaveAttribute('src', './media/' + last.full)
    await choose(page, 'Close')
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  }
  expect(studies.english.find((s) => s.cover).coverThumb).toMatch(/glass-macro-cover.webp$/)
  expect(studies.pillar.find((s) => s.cover).coverThumb).toMatch(/pillar-check-cover.webp$/)
  await page.goto('/?page=AI+Process')
  const entry = page.getByRole('region', { name: 'Reading the green line' })
  await expect(entry.locator('blockquote')).toContainText('1 bulb or 2 bulb')
  await expect(entry.locator('img')).toHaveAttribute('src', /glass-choice.webp$/)
  await choose(entry, 'Round 23')
  await expect(entry.locator('img')).toHaveAttribute('src', /r23-2.jpg$/)
  await choose(entry, 'Follow the glass tests')
  await expect(page).toHaveURL(/quest=english/)
})

test('Round 23 glossary and taxonomy follow the craft vocabulary to the original passages', async ({ page }) => {
  await page.goto('/?page=Glossary')
  const search = page.getByRole('searchbox')
  for (const [query, term] of [
    ['one tube per stroke', 'Single-stroke lettering'], ['outer seam', 'Outseam'],
    ['roof skin', 'Roof skin'], ['bell shade', 'Bell shade'], ['door lock', 'Mortise lock'],
    ['stereo width', 'Mid/side processing'], ['zebra stripes', 'Zebra analysis'],
  ]) {
    await search.fill(query)
    await expect(button(page, 'View message for ' + term)).toBeVisible()
  }
  await choose(page, 'View message for Zebra analysis')
  await page.reload()
  await expect(page.locator('dialog mark')).toHaveText('zebra stripes')
  await expect(page.locator('.message-byline')).toHaveText('Design brief · 31 Dec 2026 · Message #222')
  await choose(page, 'Close')
  await expect(search).toHaveValue('zebra stripes')
  await choose(page, 'Explore Zebra analysis in Taxonomy')
  await expect(page.locator('.tax-path')).toContainText('Surface refinement')
  await page.locator('.tax-also button').filter({ hasText: 'Reflected light' }).click()
  await expect(page.locator('.tax-entry > p')).toHaveText(entries.get('Zebra analysis').definition)
  await page.getByRole('link', { name: /^Class A surfacing / }).click()
  await choose(page, 'View message')
  await expect(page.locator('.message-byline')).toHaveText('User · 31 Dec 2026 · Message #9786')
  await expect(page.locator('dialog blockquote')).toContainText('halfway down')
  await expect(page.locator('dialog a')).toHaveAttribute('href', /ce02037.*taxi.py#L559/)
  await page.setViewportSize({ width: 320, height: 720 })
  await page.goto('/?page=Glossary&q=fluted+bell&example=Bell+shade')
  await page.reload()
  await expect(page.locator('dialog mark')).toHaveText('fluted bell')
  await choose(page, 'Close')
  await expect(search).toHaveValue('fluted bell')
  await expect(page.locator('dt').first()).toHaveText('Bell shade')
})

test('Round 23 Timeline opens the same neon still in the gallery and Compare', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto('/?page=Timeline&round=23')
  const entry = page.locator('.round-log li[aria-current="step"]')
  await expect(entry.locator('h2')).toHaveText(chapters[23].title)
  await expect(entry.locator('time')).toHaveAttribute('datetime', '2026-12-31')
  await expect(entry.locator('p')).toContainText('28 pieces of green glass')
  await expect(entry.locator('.round-marks b')).toHaveText(['9.24', '9.66'])
  await entry.locator('.round-still').click()
  await expect(page.locator('dialog img')).toHaveAttribute('src', './media/r23-2.jpg')
  await page.keyboard.press('Escape')
  await entry.getByText('Round notes').click()
  await expect(page.locator('h1')).toHaveText(chapters[23].title)
  await page.goBack()
  await expect(entry.locator('h2')).toBeInViewport()
  await entry.getByText('Compare shot').click()
  await expect(page.getByLabel('Version A')).toHaveValue('22')
  await expect(page.getByLabel('Version B')).toHaveValue('23')
  await expect(page.locator('.side1.layer img')).toHaveAttribute('src', './media/r23-2.jpg')
})

test('Round 24 studies show the trials, full-size originals and outstanding decisions', async ({ page, request }) => {
  test.setTimeout(90000)
  const { studies } = await (await request.get('/media/archive.json')).json()
  const subjects = {
    dragon: '4 mm', pawn: 'crimson', breaks: '56%', bootrain: '1,000', reflection: 'Black blades',
    capes: 'hoods', pots: '96 segments', brass: 'polish', wear: 'too smooth', forecourt: 'white flecks',
    shadow: 'Round 25', pillar: 'Round 25', road: 'yellow and black', door: 'streaks',
  }
  for (const [id, phrase] of Object.entries(subjects)) {
    const quest = quests.find((q) => q.id === id)
    expect(quest.rounds).toContain(24)
    if (id === 'capes') await page.setViewportSize({ width: 320, height: 740 })
    await page.goto('/?page=Side+Quests&quest=' + id)
    await page.reload()
    await expect(page.locator('h1')).toHaveText(quest.title)
    await expect(page.locator('article > p').first()).toContainText(phrase)
    for (const study of studies[id]) {
      await choose(page.locator('.study-strip'), study.title)
      await expect(page.locator('figcaption p').first()).toHaveText(study.caption)
      await expect(page.getByRole('link', { name: 'Open full size' })).toHaveAttribute('href', './media/' + study.full)
      if (study.original)
        await expect(page.getByRole('link', { name: originalLabel(study) })).toHaveAttribute('href', study.original)
      await page.locator('.study-image img').evaluate((image) => image.decode())
    }
    const last = studies[id].at(-1)
    await choose(page, 'Enlarge ' + last.title)
    await choose(page, 'Toggle original size')
    await expect(page.locator('dialog img')).toHaveAttribute('src', './media/' + last.full)
    await choose(page, 'Close')
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  }
})

test('the two Round 24 sign decisions open their own evidence', async ({ page }) => {
  for (const [name, quote, shot, action, id] of [
    ['A vote on four corners', 'unanimously', 4, 'Inspect the four corners', 'dragon'],
    ['When the filmmaker disagreed', 'R22 was better', 2, 'Compare the three shadows', 'shadow'],
  ]) {
    await page.goto('/?page=AI+Process')
    const entry = page.getByRole('region', { name })
    await expect(entry.locator('blockquote')).toContainText(quote)
    await choose(entry, 'Round 24')
    await expect(entry.locator('img')).toHaveAttribute('src', './media/r24-' + shot + '.jpg')
    await choose(entry, action)
    await expect(page).toHaveURL(new RegExp('quest=' + id + '$'))
  }
})

test('Round 24 glossary and taxonomy keep the speaker, craft and project detail together', async ({ page }) => {
  await page.goto('/?page=Glossary')
  const search = page.getByRole('searchbox')
  for (const [query, term] of [
    ['flat plane heavy cotton', 'Canvas'], ['yellow black handrail', 'Guardrail'],
    ['welded seams', 'Welded seam'], ['brake dust', 'Brake dust'], ['louvred lamp', 'Louvres'],
    ['knop turned brass', 'Knop'], ['constant power', 'Equal-power crossfade'],
    ['IDR', 'IDR frame'], ['mux', 'Multiplexing'], ['glazing putty', 'Glazing putty'],
    ['回紋', 'Huiwen 回紋'], ['huiwen', 'Huiwen 回紋'],
  ]) {
    await search.fill(query)
    await expect(page.locator('dt').first()).toHaveText(term)
    await expect(button(page, 'View message for ' + term)).toBeVisible()
  }
  await choose(page, 'View message for Huiwen 回紋')
  await page.reload()
  await expect(page.locator('dialog small')).toHaveText('Golden Dragon border')
  await expect(page.locator('.message-byline')).toHaveText('Design brief · 31 Dec 2026 · Message #0')
  await expect(page.locator('dialog mark')).toHaveText('Huiwen key-pattern')
  await choose(page, 'Close')
  await expect(search).toHaveValue('huiwen')
  await choose(page, 'Explore Huiwen 回紋 in Taxonomy')
  await expect(page.locator('.tax-path')).toContainText('Decorative motifs')
  await page.locator('.tax-also button').filter({ hasText: 'Symbols & emblems' }).click()
  await expect(page.locator('.tax-entry > p')).toHaveText(entries.get('Huiwen 回紋').definition)
  await page.getByRole('link', { name: /^Double tube / }).click()
  await expect(page.locator('#tax-name')).toHaveText('Double tube')
  await page.setViewportSize({ width: 320, height: 720 })
  await page.goto('/?page=Glossary&q=clay+pot&example=Clay+pot')
  await expect(page.locator('dialog blockquote')).toContainText('black teapot')
  await expect(page.locator('.message-byline')).toHaveText('User · 31 Dec 2026 · Message #10035')
  await expect(page.locator('dialog mark')).toHaveCount(0)
  await expect(page.locator('dialog a')).toHaveAttribute('href', /f8e6f61.*interior.py#L392/)
  await choose(page, 'Close')
  await expect(page.locator('dt').first()).toHaveText('Clay pot')
})

test('Round 25 keeps the blind vote, open notes and separate film studies with their pictures', async ({ page, request }) => {
  test.setTimeout(120000)
  const { studies, movies } = await (await request.get('/media/archive.json')).json()
  const subjects = {
    throw: 'wet enamel', silver: 'uniform', guardrail: 'No reply', wear: 'all three voters',
    drain: 'yellow tiles', water: 'straight sides', bricks: 'whole tiles', scooter: 'between two coats',
    stock: 'window cards', roast: 'wood grain', pane: 'too dark', nook: '11 mm', collar: 'towel',
    roof: 'still open', mist: 'asked to take it out', snapshot: 'two thirds',
  }
  for (const [id, phrase] of Object.entries(subjects)) {
    const quest = quests.find((q) => q.id === id)
    const separate = id === 'mist' || id === 'snapshot'
    expect(quest.rounds.includes(25), id).toBe(!separate)
    await page.setViewportSize({ width: ['guardrail', 'scooter', 'collar', 'snapshot'].includes(id) ? 320 : 1280, height: 800 })
    await page.goto('/?page=Side+Quests&quest=' + id)
    await page.reload()
    await expect(page.locator('h1')).toHaveText(quest.title)
    await expect(page.locator('article > p').first()).toContainText(phrase)
    for (const study of studies[id]) {
      await choose(page.locator('.study-strip'), study.title)
      await expect(page.locator('figcaption p').first()).toHaveText(study.caption)
      await expect(page.getByRole('link', { name: 'Open full size' })).toHaveAttribute('href', './media/' + study.full)
      await page.locator('.study-image img').evaluate((image) => image.decode())
    }
    const last = studies[id].at(-1)
    await choose(page, 'Enlarge ' + last.title)
    await choose(page, 'Toggle original size')
    await expect(page.locator('dialog img')).toHaveAttribute('src', './media/' + last.full)
    await choose(page, 'Close')
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  }
  if (process.env.ARCHIVE_PAGES === '1') {
    const print = studies.snapshot.find((s) => s.full.endsWith('snap-print.webp'))
    await choose(page.locator('.study-strip'), print.title)
    const source = print.original
    expect(source).toMatch(/^https:\/\/raw\.githubusercontent\.com\/sabrehagen\/hong-kong-film-noir\/(?:main|[a-f0-9]{40})\/web\/studies\/snap-print\.webp$/)
    await expect(page.getByRole('link', { name: 'Lossless original' })).toHaveAttribute('href', source)
  }
  expect(movies.every((m) => !/snapshot|haze/.test(m.file))).toBe(true)
  expect(studies.wear.find((s) => s.cover).full).toContain('varnish-done')
  expect(studies.throw.find((s) => s.cover).full).toContain('throw-pick')
})

test('the Round 25 process follows the filmmaker’s correction and the vote', async ({ page }) => {
  for (const [name, quote, shot, action, id] of [
    ['When smoother went too far', 'too smooth', 6, 'Inspect both arms', 'wear'],
    ['How far should a fix go?', 'I see they made improvements', 3, 'Follow the silver paint tests', 'silver'],
  ]) {
    await page.goto('/?page=AI+Process')
    const entry = page.getByRole('region', { name })
    await expect(entry.locator('blockquote')).toContainText(quote)
    await choose(entry, 'Round 25')
    await expect(entry.locator('img')).toHaveAttribute('src', './media/r25-' + shot + '.jpg')
    await choose(entry, action)
    await expect(page).toHaveURL(new RegExp('quest=' + id + '$'))
  }
})

test('Round 25 glossary searches distinguish the studies from the scored scene', async ({ page }) => {
  await page.goto('/?page=Glossary')
  const search = page.getByRole('searchbox')
  for (const [query, term] of [
    ['silver paint noise', 'C-pillar'], ['handrail gauge', 'Guardrail'], ['gondolas', 'Gondola shelving'],
    ['daypacks', 'Daypack'], ['wire frame', 'Wireframe'], ['bracket strips', 'Bracketing'],
    ['pinchweld', 'Pinch weld'], ['UDIM', 'UDIM'], ['hanging birds', 'Siu mei 燒味'],
    ['lap dissolve', 'Dissolve'], ['35mm SLR', 'Single-lens reflex camera'], ['C41', 'C-41'],
    ['flash recharging', 'Flash recycling time'], ['dream haze', 'Haze'], ['tee fitting', 'Pipe tee'],
  ]) {
    await search.fill(query)
    await expect(page.locator('dt').first()).toHaveText(term)
    await expect(button(page, 'View message for ' + term)).toBeVisible()
  }
  await choose(page, 'View message for Pipe tee')
  await page.reload()
  await expect(page.locator('dialog small')).toHaveText('Entrance masonry and pipes')
  await expect(page.locator('.message-byline')).toHaveText('Design brief · 31 Dec 2026 · Message #0')
  await expect(page.locator('dialog mark')).toHaveText('cast tee socket collars')
  await expect(page.locator('dialog a')).toHaveAttribute('href', /4699b7b\/opus_build\/modules\/home.py#L352-L364/)
  await choose(page, 'Close')
  await expect(search).toHaveValue('tee fitting')
  await choose(page, 'Explore Pipe tee in Taxonomy')
  await expect(page.locator('.tax-path')).toContainText('Street fittings')
  await page.getByRole('link', { name: /^Pipe clamp / }).click()
  await expect(page.locator('#tax-name')).toHaveText('Pipe clamp')
  await page.setViewportSize({ width: 350, height: 760 })
  await page.goto('/?page=Glossary&q=flash+recharging')
  await choose(page, 'View message for Flash recycling time')
  await expect(page.locator('dialog small')).toHaveText('Detective snapshot')
  await expect(page.locator('.message-byline')).toHaveText('User · 31 Dec 2026 · Message #0')
  await expect(page.locator('dialog mark')).toHaveText('flash recharging')
  await choose(page, 'Close')
  await expect(search).toHaveValue('flash recharging')
})

test('Round 26 studies retain the alternatives, the chosen covers and the scored results', async ({ page, request }) => {
  test.setTimeout(120000)
  const { studies } = await (await request.get('/media/archive.json')).json()
  const cases = {
    window: [6, 'drops-final', '40% fewer'], teapot: [5, 'ear-done', 'scanned pot'],
    pools: [8, 'tile-step', 'underside'], coin: [8, 'shot03_bat_coin_trusses', 'two ribs'],
    lamps: [5, 'lamp-last', 'reversing lamps'], spray: [8, 'spray-done', 'nine centimetres'],
    faces: [8, 'face-olive', 'hairline'], umbrella: [5, 'folds-finish', 'scooter mirror'],
    rings: [5, 'ring-wet', 'crumbly'], hall: [7, 'edge-hall', '1–2'],
    ribbons: [8, 'lane-night', 'brush marks'], roof: [8, 'flange-done', 'still open'],
    capes: [8, 'folds-stall', 'olive hood'], rigging: [8, 'steel-bolts', 'two loose rods'],
    bricks: [8, 'wall-done', 'mortar lines'], wear: [8, 'varnish-done', '2–1'],
    pane: [8, 'pane-light', 'sharper wire'],
  }
  for (const [id, [count, cover, phrase]] of Object.entries(cases)) {
    const quest = quests.find((q) => q.id === id)
    expect(quest.rounds, id).toContain(26)
    expect(studies[id]).toHaveLength(count)
    expect(studies[id].find((s) => s.cover)?.coverThumb).toContain(cover + '-cover.webp')
    await page.setViewportSize({ width: ['window', 'umbrella', 'rings', 'rigging'].includes(id) ? 320 : 1280, height: 800 })
    await page.goto('/?page=Side+Quests&quest=' + id)
    await page.reload()
    await expect(page.locator('h1')).toHaveText(quest.title)
    await expect(page.locator('article > p').first()).toContainText(phrase)
    for (const study of studies[id]) {
      await choose(page.locator('.study-strip'), study.title)
      await expect(page.locator('figcaption p').first()).toHaveText(study.caption)
      await expect(page.getByRole('link', { name: 'Open full size' })).toHaveAttribute('href', './media/' + study.full)
      if (study.original)
        await expect(page.getByRole('link', { name: originalLabel(study) })).toHaveAttribute('href', study.original)
      await page.locator('.study-image img').evaluate((img) => img.decode())
    }
    const last = studies[id].at(-1)
    await choose(page, 'Enlarge ' + last.title)
    await choose(page, 'Toggle original size')
    await expect(page.locator('dialog img')).toHaveAttribute('src', './media/' + last.full)
    await choose(page, 'Close')
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  }
  // These four galleries rotate their final slot. The Round 26 studies are still available.
  for (const [id, file] of Object.entries({ pools: 'pool-final', coin: 'cash-check', hall: 'floor-near', ribbons: 'lane-done' }))
    expect(studies[id].some((s) => s.full.endsWith(file + '.webp'))).toBe(true)
  expect(studies.sign.slice(-2).map(s => s.full)).toEqual(['r28-proof_seafood_rear.jpg', 'r28-2.jpg'])
  expect(studies.taxi.at(-1).full).toBe('r28-3.jpg')
  expect(studies.home.at(-1).full).toBe('r28-6.jpg')
  expect(studies.optics.at(-1).full).toBe('r28-ab_optics_glare_grain.jpg')
  expect(studies.optics.at(-2).full).toBe('r27-ab_optics_glare_grain.jpg')
  expect(studies.optics.at(-3).full).toBe('r26-ab_optics_glare_grain.jpg')
})

test('Round 26 adds the two workshop choices to the filmmaker’s earlier comments', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 })
  await page.goto('/?page=AI+Process')
  for (const [name, label, study, shot] of [
    ['When smoother went too far', 'Two finishes', 'wear-varnish-trial', 6],
    ['How far should a fix go?', 'Roof trials', 'roof-flange-paint', 3],
  ]) {
    const entry = page.getByRole('region', { name })
    await choose(entry, label)
    await expect(entry.locator('img')).toHaveAttribute('src', './media/study-' + study + '.webp')
    await choose(entry, 'Round 26')
    await expect(entry.locator('img')).toHaveAttribute('src', './media/r26-' + shot + '.jpg')
  }
  await choose(page, 'Compare the roof edges')
  await expect(page).toHaveURL(/quest=roof$/)
})

test('Round 26 glossary connects the optics, shapes and surfaces to their earliest useful examples', async ({ page }) => {
  await page.goto('/?page=Glossary')
  const search = page.getByRole('searchbox')
  for (const [query, term] of [
    ['umbrella pole', 'Umbrella shaft'], ['reverse light', 'Reversing lamp'], ['cash coin', 'Cash coin'],
    ['ear shaped handle', 'Ear handle'], ['kickrail', 'Kick rail'], ['drag lines', 'Tension fold'],
    ['front bangs', 'Fringe'], ['clumped hair', 'Hair clumping'], ['coat lining', 'Lining'],
    ['sessile droplets', 'Sessile drop'], ['back face', 'Back face'], ['TIR', 'Total internal reflection'],
  ]) {
    await search.fill(query)
    await expect(page.locator('dt').first()).toHaveText(term)
  }
  await choose(page, 'View message for Total internal reflection')
  await page.reload()
  await expect(page.locator('dialog small')).toHaveText('Scene reconstruction')
  await expect(page.locator('dialog mark')).toHaveText('total internal reflection')
  await expect(page.locator('dialog a')).toHaveAttribute('href', /c0b805d\/opus_build\/core\/mats.py#L861-L868/)
  await choose(page, 'Close')
  await expect(search).toHaveValue('TIR')
  await choose(page, 'Explore Total internal reflection in Taxonomy')
  await expect(page.locator('.tax-path')).toContainText('Lens & film effects')
  await page.getByRole('link', { name: /^Critical angle / }).click()
  await expect(page.locator('#tax-name')).toHaveText('Critical angle')
  await page.setViewportSize({ width: 350, height: 760 })
  await page.goto('/?page=Glossary&q=hair+whorl')
  await choose(page, 'View message for Hair whorl')
  await expect(page.locator('dialog small')).toHaveText('Rainwear and hair fitting')
  await expect(page.locator('dialog mark')).toHaveText('whorl')
  await expect(page.locator('.message-byline')).toContainText('1 Jan 2027 · Message #201')
})

test('Round 27 glossary connects a shop sign, the car, textiles and studio measurements', async ({ page }) => {
  await page.goto('/?page=Glossary')
  const search = page.getByRole('searchbox')
  for (const [query, term] of [
    ['truncated domes', 'Warning dome'], ['convex glass', 'Convex mirror'], ['ridgepole', 'Ridge pole'],
    ['hanging folds', 'Swag'], ['shelf facings', 'Shelf facing'], ['camera matrix', 'Camera projection'],
    ['book matched', 'Bookmatching'], ['chain stitch', 'Chain stitch'], ['smile lines', 'Nasolabial fold'],
    ['french polish', 'French polishing'],
  ]) {
    await search.fill(query)
    await expect(page.locator('dt').first()).toHaveText(term)
  }
  await choose(page, 'View message for French polishing')
  await page.reload()
  await expect(page.locator('dialog small')).toHaveText('Road and room finishes')
  await expect(page.locator('dialog mark')).toHaveText('French-polished')
  await expect(page.locator('.message-byline')).toHaveText('Design brief · 1 Jan 2027 · Message #0')
  await expect(page.locator('dialog a')).toHaveAttribute('href', /5ff5ee8\/opus_build\/core\/mats.py#L2499-L2505/)
  await choose(page, 'Close')
  await expect(search).toHaveValue('french polish')
  await choose(page, 'Explore French polishing in Taxonomy')
  await expect(page.locator('.tax-path')).toContainText('Grain & finishes')
  await page.getByRole('link', { name: /^Wood pore / }).click()
  await expect(page.locator('#tax-name')).toHaveText('Wood pore')
  await page.setViewportSize({ width: 350, height: 740 })
  await page.goto('/?page=Glossary&q=smile+lines')
  await choose(page, 'View message for Nasolabial fold')
  await expect(page.locator('dialog')).toContainText('context for the term')
  await expect(page.locator('dialog mark')).toHaveCount(0)
  await expect(page.locator('dialog small')).toHaveText('Stall and rain studies')
  await expect(page.locator('.message-byline')).toHaveText('Assistant · 1 Jan 2027 · Message #214')
})

for (const width of [375, 1440]) {
  test('Round 27 keeps each workshop choice and its full-size study at ' + width + ' px', async ({ page, request }) => {
    test.setTimeout(180000)
    const { studies } = await (await request.get('/media/archive.json')).json()
    await page.setViewportSize({ width, height: 850 })
    // Later galleries keep the Round 27 choices even when the card advances.
    for (const [id, file] of Object.entries({ mirrors: 'mirror-wing', awning: 'awning-menu',
      varnish: 'polish-book', hall: 'aisle-finish', faces: 'faces-jaw', balance: 'r27-wet_ground' }))
      expect(studies[id].some((s) => s.full.endsWith(file + '.webp')), id).toBe(true)
    const cases = {
      balance: [8, 'wet_ground'], domes: [6, 'dome-final'], chips: [5, 'chip-final'],
      mirrors: [8, 'stem-pair'], minibus: [5, 'bus-pane'], ruby: [4, 'ruby-glass'],
      span: [4, 'span-over'], bank: [2, 'bank-sign'], awning: [6, 'awning-side'],
      packs: [7, 'pack-dark'], shirt: [4, 'shirt-done'], dashes: [3, 'dash-finish'],
      fan: [3, 'fan-road'], cartons: [5, 'street_details'], lace: [8, 'lace-finish'],
      screen: [7, 'screen-finish'], varnish: [6, 'glow-table'], moulding: [4, 'rail-result'],
      edgeglass: [3, 'glass-pits'], ribbons: [8, 'lane-night'], coin: [8, 'shot03_bat_coin_trusses'],
      pools: [8, 'tile-step'], hall: [7, 'edge-hall'],
    }
    for (const [id, [count, cover]] of Object.entries(cases)) {
      const quest = quests.find((q) => q.id === id)
      expect(quest.rounds, id).toContain(27)
      expect(studies[id], id).toHaveLength(count)
      expect(studies[id].find((s) => s.cover).coverThumb).toContain(cover + '-cover.webp')
      await page.goto('/?page=Side+Quests&quest=' + id)
      if (id === 'lace') await page.reload()
      await expect(page.locator('h1')).toHaveText(quest.title)
      for (const s of studies[id]) {
        await choose(page.locator('.study-strip'), s.title)
        await expect(page.locator('figcaption p').first()).toHaveText(s.caption)
        await expect(page.getByRole('link', { name: 'Open full size' })).toHaveAttribute('href', './media/' + s.full)
        if (s.original)
          await expect(page.getByRole('link', { name: originalLabel(s) })).toHaveAttribute('href', s.original)
        await page.locator('.study-image img').evaluate((image) => image.decode())
        expect(await page.evaluate(() => document.documentElement.scrollWidth), s.full).toBe(width)
      }
      const last = studies[id].at(-1)
      await choose(page, 'Enlarge ' + last.title)
      await choose(page, 'Toggle original size')
      await expect(page.locator('dialog img')).toHaveAttribute('src', './media/' + last.full)
      await choose(page, 'Close')
    }
  })
}

test('Round 27 process follows the street comparison and the mirror fitting into their galleries', async ({ page }) => {
  for (const [title, study, file, action, id] of [
    ['The judges take the test', 'Hide a layer', 'study-ribbons-lane-clear.webp', 'Inspect the wet ground', 'balance'],
    ['How far should a fix go?', 'Mirror trials', 'study-mirrors-mirror-rims.webp', 'Look along the mirror rim', 'mirrors'],
  ]) {
    await page.goto('/?page=AI+Process')
    const section = page.getByRole('region', { name: title })
    await choose(section, study)
    await expect(section.locator('img')).toHaveAttribute('src', './media/' + file)
    await choose(section, action)
    await expect(page).toHaveURL(new RegExp('quest=' + id))
  }
})

for (const width of [375, 1440]) {
  test('Round 28 journal and working studies at ' + width + ' px', async ({ page, request }) => {
    test.setTimeout(180000)
    await page.setViewportSize({ width, height: 850 })
    const { studies } = await (await request.get('/media/archive.json')).json()
    const sequence = {
      trail: ['last-grid', 'last-crease', 'last-clay', 'last-rubber', 'last-six', 'last-drape', 'r28-trail_boots'],
      lettering: ['height-before', 'height-trial', 'height-return', 'r28-mirrors_seafood'],
      turn: ['glide-early', 'glide-late', 'glide-curve', 'glide-bench', 'r28-7'],
      panes: ['view-glow', 'view-second', 'view-goal', 'view-shop', 'r28-apartment_408'],
      radio: ['dial-first', 'dial-arc', 'dial-frame', 'dial-grille', 'dial-goal', 'dial-room'],
      kentia: ['leaf-mild', 'leaf-close', 'leaf-delta', 'leaf-fan', 'leaf-tip'],
      cages: ['cage-wire', 'cage-depth', 'cage-low'],
      sideglass: ['glass-density', 'glass-order', 'glass-driver'],
      pulls: ['pull-bar', 'pull-height', 'pull-amber', 'pull-front', 'pull-tail', 'pull-rain', 'pull-side'],
      course: ['band-tests', 'band-end', 'band-wide', 'r28-5'],
      stance: ['stance-messenger', 'stance-pack', 'stance-head', 'stance-crush', 'stance-warm', 'stance-spots', 'stance-door', 'stance-stall'],
      frost: ['coat-strap', 'coat-fall', 'coat-dry', 'coat-wet', 'r28-4'],
      waffles: ['waffle-iron', 'waffle-first', 'waffle-rack'],
      balance: ['street-strip', 'street-walk', 'r28-wet_ground'],
      mirrors: ['stem-start', 'stem-six', 'stem-pair'],
      awning: ['awning-door', 'awning-side'],
      faces: ['face-olive'], collar: ['face-cook', 'face-heat'], crowd: ['queue-clear', 'queue-row'],
      snapshot: ['snap-holes', 'snap-unframed', 'snap-return'],
      hall: ['edge-hall'], door: ['frame-paint'], varnish: ['glow-table'], gutter: ['line-pool'],
    }
    const covers = {
      radio: 'dial-grille', sideglass: 'glass-order', pulls: 'pull-height',
      stance: 'stance-door', frost: 'coat-wet', snapshot: 'snap-unframed',
    }
    await page.goto('/?page=Rounds&round=28')
    await expect(page.locator('h1')).toHaveText('Longer boots, lower hems')
    await expect(page.locator('.quick .quest-card')).toHaveCount(quests.filter(q => q.rounds.includes(28)).length)
    await expect(page.locator('.quick .snapshot')).toHaveCount(0)
    await expect(page.locator('.quick .mist')).toHaveCount(0)
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
    await page.locator('.quick .trail').click()
    await expect(page).toHaveURL(/quest=trail/)
    await page.reload()
    for (const [id, names] of Object.entries(sequence)) {
      const q = quests.find((q) => q.id === id)
      expect(q.rounds.includes(28), id).toBe(id !== 'snapshot')
      const items = studies[id].slice(-names.length)
      const stem = (s) => s.full.replace('study-' + id + '-', '').split('.')[0]
      expect(items.map(stem), id).toEqual(names)
      expect(stem(studies[id].find((s) => s.cover)), id).toBe(covers[id] ?? names.at(-1))
      if (id !== 'trail') await page.goto('/?page=Side+Quests&quest=' + id)
      await expect(page.locator('h1')).toHaveText(q.title)
      for (const s of items) {
        await choose(page.locator('.study-strip'), s.title)
        await expect(page.locator('figcaption p').first()).toHaveText(s.caption)
        await expect(page.getByRole('link', { name: 'Open full size' })).toHaveAttribute('href', './media/' + s.full)
        if (s.original)
          await expect(page.getByRole('link', { name: originalLabel(s) })).toHaveAttribute('href', s.original)
        await page.locator('.study-image img').evaluate((image) => image.decode())
        expect(await page.evaluate(() => document.documentElement.scrollWidth), s.full).toBe(width)
      }
      const last = items.at(-1)
      await choose(page, 'Enlarge ' + last.title)
      await choose(page, 'Toggle original size')
      await expect(page.locator('dialog img')).toHaveAttribute('src', './media/' + last.full)
      if (last.original)
        await expect(page.locator('dialog').getByRole('link', { name: originalLabel(last) })).toHaveAttribute('href', last.original)
      await choose(page, 'Close')
    }
  })
}

test('Round 28 process separates the fitting, mirror result and kitchen movement test', async ({ page }) => {
  for (const [name, view, file, link, id] of [
    ['What makes a boot look small?', 'Six fittings', 'study-trail-last-six.webp', 'Compare the fittings', 'trail'],
    ['One note, two different results', 'Four versions', 'r28-mirrors_seafood.webp', 'Check the letter height', 'lettering'],
    ['One note, two different results', 'Doorway', 'r28-9.jpg', 'Compare the finishes', 'mirrors'],
    ['A pause in the middle of a step', 'Speed', 'study-turn-glide-curve.webp', 'Follow the turn', 'turn'],
  ]) {
    await page.goto('/?page=AI+Process')
    const section = page.getByRole('region', { name })
    await choose(section, view)
    await expect(section.locator('img')).toHaveAttribute('src', './media/' + file)
    await choose(section, link)
    await expect(page).toHaveURL(new RegExp('quest=' + id))
  }
})

test('Round 28 glossary and taxonomy trace the hem, camera turn and earlier studies', async ({ page }) => {
  await page.goto('/?page=Glossary')
  const search = page.getByRole('searchbox')
  for (const [query, term] of [
    ['parlor palm', 'Parlour palm'], ['quarter light', 'Quarter window'], ['split ac', 'Split air conditioner'],
    ['staggered honeycomb', 'Egg waffle 雞蛋仔'], ['scissor irons', 'Strut'], ['door pulls', 'Door pull'],
    ['wing mirror backs', 'Mirror housing'], ['metallic parameter', 'Metalness'], ['sprocket holes', 'Film perforation'],
    ['pitch interval', 'Semitone'], ['peak limiter', 'Limiter'], ['scm', 'Sternocleidomastoid'],
    ['pchip', 'PCHIP'], ['shoe welt', 'Shoe welt'], ['arch of the shoe', 'Arch of the foot'],
  ]) {
    await search.fill(query)
    await expect(page.locator('dt').first()).toHaveText(term)
  }
  await choose(page, 'View message for Arch of the foot')
  await page.reload()
  await expect(page.locator('dialog small')).toHaveText('Trail boot fitting')
  await expect(page.locator('dialog mark')).toHaveText('arch of the shoe')
  await expect(page.locator('.message-byline')).toHaveText('User · 2 Jan 2027 · Message #134')
  await expect(page.locator('dialog a')).toHaveAttribute('href', /bf3eab4\/opus_build\/modules\/body.py#L60-L70/)
  await choose(page, 'Close')
  await expect(search).toHaveValue('arch of the shoe')
  await choose(page, 'Explore Arch of the foot in Taxonomy')
  await expect(page.locator('.tax-path')).toContainText('Foot anatomy & fit')
  await page.getByRole('link', { name: /^Trouser break / }).click()
  await expect(page.locator('#tax-name')).toHaveText('Trouser break')
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto('/?page=Glossary&q=angular+jerk&example=Jerk')
  await expect(page.locator('dialog small')).toHaveText('Kitchenette turn')
  await expect(page.locator('dialog mark')).toHaveText('angular jerk')
  await expect(page.locator('.message-byline')).toHaveText('Assistant · 2 Jan 2027 · Message #174')
  await choose(page, 'Close')
  await expect(search).toHaveValue('angular jerk')
  await search.fill('header course')
  await choose(page, 'View message for Paving band')
  await expect(page.locator('dialog')).toContainText('without naming it directly')
  await expect(page.locator('dialog blockquote')).toContainText('two brick bonds')
})
