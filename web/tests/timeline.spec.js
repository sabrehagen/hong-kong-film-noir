import { test, expect } from '@playwright/test'
import { chapters, pad, shots } from '../src/story.js'
import { timeline, tracks } from '../src/roundHighlights.js'

const last = chapters.at(-1).r
const current = (page) => page.locator('.round-log li[aria-current="step"]')
const roundPicker = (page) => page.getByLabel('Jump to round', { exact: true })
const chart = (page) => page.locator('.chart-grid')

test('Timeline covers every journal entry, including the diagnostic pass', async ({ page, request }) => {
  const { rounds } = await (await request.get('/media/archive.json')).json()
  await page.goto('/')
  await page.getByRole('button', { name: 'Timeline', exact: true }).click()
  await expect(page.locator('h1')).toHaveText('Timeline')
  await expect(page.locator('.round-log li')).toHaveCount(chapters.length)
  await expect(roundPicker(page).locator('option')).toHaveCount(chapters.length)
  await expect(page.locator('.chart-labels span')).toHaveText(tracks)
  for (const { r, title, text, date, changes, shot, visual, technical } of timeline) {
    const row = page.locator('.round-log li').nth(r)
    await expect(row.locator('h2')).toHaveText(title)
    await expect(row.locator('time')).toHaveAttribute('datetime', date)
    await expect(row.locator('p')).toHaveText(text)
    expect(text.split(/\s+/).length, title).toBeLessThanOrEqual(32)
    expect(changes.length, title).toBeGreaterThan(0)
    for (const track of changes) expect(tracks).toContain(track)
    const marks = row.locator('.round-marks')
    if (visual == null) await expect(marks).toHaveText('Diagnostic · Unscored')
    else await expect(marks.locator('b')).toHaveText([visual.toFixed(2), technical.toFixed(2)])
    const image = rounds.find((item) => item.r === r)?.shots[shot]
    if (image) {
      await expect(row.locator('img')).toHaveAttribute('src', './media/' + image.full)
      await expect(row.locator('img')).toHaveAttribute('alt', shots[shot])
    } else {
      expect(r).toBe(15)
      await expect(row.locator('img')).toHaveCount(0)
      await expect(row.getByText('Compare shot')).toHaveCount(0)
    }
  }
})

test('chart jumps, round notes, zoom and comparison keep the right round and shot', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/?page=Timeline')
  const button = chart(page).getByRole('button', { name: 'Round 10 · ' + chapters[10].title })
  await button.click()
  await expect(button).toHaveAttribute('aria-current', 'step')
  await expect(current(page).locator('h2')).toHaveText(chapters[10].title)
  await expect(page).toHaveURL(/page=Timeline&round=10$/)
  await current(page).locator('.round-still').click()
  await expect(page.locator('dialog img')).toHaveAttribute('alt', 'Round 10 · Street Corridor')
  await page.keyboard.press('ArrowRight')
  await expect(page.locator('dialog img')).toHaveAttribute('alt', 'Round 11 · Living Room')
  await page.keyboard.press('Escape')
  await current(page).getByText('Round notes').click()
  await expect(page.locator('h1')).toHaveText(chapters[10].title)
  await page.goBack()
  await expect(button).toHaveAttribute('aria-current', 'step')
  await expect(current(page).locator('h2')).toBeInViewport()
  await current(page).getByText('Compare shot').click()
  await expect(page.getByLabel('Version A')).toHaveValue('9')
  await expect(page.getByLabel('Version B')).toHaveValue('10')
  await expect(page).toHaveURL(/shot=5&/)
})

test('the phone chart follows scrolling and keeps a three-round window at both ends', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto('/?page=Timeline&round=10')
  const numbers = chart(page).locator('b')
  await expect(numbers).toHaveText(['09', '10', '11'])
  await expect(current(page).locator('h2')).toBeInViewport()
  const dock = page.locator('.chart-dock')
  const atTop = async () => Math.round((await dock.boundingBox()).y)
  await expect.poll(atTop).toBe(0)
  await page.evaluate(() => document.fonts.ready)
  // The section boundary can land between pixels. Keep the full round label below the chart.
  await expect.poll(async () => {
    const { height } = await dock.boundingBox()
    const stamp = await current(page).locator('.round-stamp').boundingBox()
    return stamp.y >= height && stamp.y < height + 32
  }).toBe(true)
  const height = (await current(page).boundingBox()).height
  await page.mouse.wheel(0, height)
  await expect(numbers).toHaveText(['10', '11', '12'])
  await expect(page).toHaveURL(/page=Timeline&round=11$/)
  await expect.poll(atTop).toBe(0)
  await page.reload()
  await expect(current(page).locator('h2')).toHaveText(chapters[11].title)
  await roundPicker(page).selectOption('0')
  await expect(numbers).toHaveText(['00', '01', '02'])
  await page.getByRole('button', { name: 'Latest round' }).click()
  await expect(numbers).toHaveText([pad(last - 2), pad(last - 1), pad(last)])
  await expect(roundPicker(page)).toHaveValue(String(last))
  await expect(current(page).locator('h2')).toBeInViewport()
  await page.getByRole('button', { name: 'Back to start' }).click()
  await expect(page.locator('h1')).toBeInViewport()
  await expect(roundPicker(page)).toHaveValue('0')
  for (const width of [320, 390, 768, 1121, 1281]) {
    await page.setViewportSize({ width, height: 812 })
    await expect(page.getByRole('button', { name: 'Timeline', exact: true })).toBeInViewport({ ratio: 1 })
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
  }
})
