import { test, expect } from '@playwright/test'
import { existsSync } from 'node:fs'
import { glossary } from '../src/terms.js'
import { glossaryMessages } from '../src/glossaryMessages.js'

const button = (page, name) => page.getByRole('button', { name, exact: true })
const choose = (page, name) => button(page, name).click()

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
  await page.goto('/')
  await choose(page, 'Rounds')
  await expect(page.locator('.chapter')).toHaveCount(21)
  await page.locator('.chapter').nth(10).click()
  await expect(page.locator('h1')).toHaveText('Neon on wet asphalt')
  await choose(page, 'Next')
  await expect(page.locator('h1')).toHaveText('Dinner for one')
  await page.goBack()
  await expect(page.locator('h1')).toHaveText('Neon on wet asphalt')
  await page.getByText('Compare this shot').click()
  await expect(page.getByLabel('Version A')).toHaveValue('9')
  await choose(page, 'Side quests')
  await page.locator('.tests').click()
  await page.getByText('R10 · Colour test', { exact: false }).click()
  await expect(page.locator('dialog img')).toHaveJSProperty('complete', true)
  await page.keyboard.press('Escape')
  await expect(page.locator('dialog')).toHaveCount(0)
})
test('all archive links resolve to files and the ten shots stay aligned', async ({ request }) => {
  const data = await (await request.get('/media/archive.json')).json()
  expect(data.refs).toHaveLength(10)
  for (const { r, shots } of data.rounds) expect(shots).toHaveLength(r < 3 ? 6 : 10)
  for (const name of JSON.stringify(data).matchAll(/"(?:file|thumb|full)":"([^"]+)"/g))
    expect(existsSync('web/public/media/' + name[1]), name[1]).toBe(true)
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
  await page.getByLabel('Version B').selectOption('19')
  await expect(button(page, 'Show Round 19')).toBeInViewport()
  for (const name of ['Compare', 'Hero shots', 'Rounds', 'Side quests', 'Audio']) {
    await choose(page, name)
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375)
  }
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
    ['diagonal weave', 'Twill'],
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
  await choose(page, 'Enlarge Round 19 · Hallway')
  await expect(page.locator('dialog img')).toHaveAttribute('alt', 'Round 19 · Hallway')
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
  for (const { position, role, date, excerpts } of glossaryMessages) {
    expect(Number.isInteger(position) && position >= 0 && !positions.has(position)).toBe(true)
    positions.add(position)
    expect(['user', 'assistant']).toContain(role)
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

test('glossary opens a useful passage, links to it and preserves the filters', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.goto('/?page=Glossary&q=grille&group=Taxi+bodywork')
  const trigger = button(page, 'View message for Grille')
  await trigger.click()
  const dialog = page.getByRole('dialog', { name: 'Message for Grille' })
  await expect(dialog.locator('blockquote')).toContainText('crisp chrome grille slats')
  await expect(dialog.locator('mark')).toHaveText('grille')
  await expect(dialog).toContainText('Message #4184')
  await dialog.locator('summary').click()
  await expect(dialog.locator('details[open]')).toContainText('crochet antimacassar')
  await choose(page, 'Copy link')
  await expect(dialog.getByRole('status')).toHaveText('Link copied')
  const url = await page.evaluate(() => navigator.clipboard.readText())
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
  await choose(page, 'Enlarge Round 19 · Living Room')
  await expect(page.locator('dialog img')).toHaveAttribute('alt', 'Round 19 · Living Room')
  await page.keyboard.press('Escape')
  await sections.selectOption('Hong Kong street life')
  await page.getByRole('searchbox').fill('egg waffle')
  await expect(page.locator('dt').first()).toHaveText('Egg waffle 雞蛋仔')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320)
})

test('AI Process connects the opening prompts, reference sheets and review rounds', async ({ page }) => {
  await page.goto('/')
  await choose(page, 'Read the original prompts')
  await expect(page).toHaveURL(/page=AI\+Process/)
  await expect(page.locator('h1')).toHaveText('AI Process')
  await expect(page.locator('.exchange blockquote')).toHaveCount(8)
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
  await expect(page.locator('.exchange figure')).toHaveCount(8)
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
