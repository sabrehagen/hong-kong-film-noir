import { chapters } from './story.js'

// Use the recorded production windows in docs/HISTORY.md. The estimates below
// use timestamped production reports (see docs/WEBSITE.md). Include the UTC
// offset on each endpoint so overnight rounds work in every visitor's timezone.
const highlights = {
  0: [
    '2026-12-25T09:35+11:00', '2026-12-25T12:41+11:00',
    'One camera, six views of Mong Kok. The team drew 44 signs to give the street its first landmarks.',
  ],
  1: [
    '2026-12-25T12:41+11:00', '2026-12-25T13:46+11:00',
    'The paving looked too bright for a wet night. A thin layer of water cut its brightness by more than half.',
  ],
  2: [
    '2026-12-25T13:46+11:00', '2026-12-25T16:05+11:00',
    'The umbrellas began to move. The team replaced synthetic rain with a mix drawn from 36 recordings, including footsteps and passing cars.',
  ],
  3: [
    '2026-12-25T16:05+11:00', '2026-12-25T20:32+11:00',
    'Four new views took the walk inside apartment 408. The detective blinked, got up and walked to the door, with footsteps timed to match.',
  ],
  4: [
    '2026-12-25T20:32+11:00', '2026-12-26T02:05+11:00',
    'The cab got a curved body, a roof light and a driver. A closer look at the paving changed how the judges scored every surface.',
  ],
  5: [
    '2026-12-26T02:05+11:00', '2026-12-26T04:55+11:00',
    'The street now ran for 285 metres. Up close, you could pick out the weave of the trousers and the grain of the furniture.',
  ],
  6: [
    '2026-12-26T04:55+11:00', '2026-12-26T06:47+11:00',
    'A narrower hallway drew the eye to the green door. Outside, a light inside the cab separated it from the street.',
  ],
  7: [
    '2026-12-26T06:47+11:00', '2026-12-26T08:50+11:00',
    'The taxi turned towards the doorway. Now you could see the grille and the side panels together, with spray fanning out behind.',
  ],
  8: [
    '2026-12-26T08:50+11:00', '2026-12-26T11:30+11:00',
    'A second panel spotted washed-out signs and missing shadows in the hall. The same pictures scored 7.73 instead of 8.78.',
  ],
  9: [
    '2026-12-26T11:30+11:00', '2026-12-26T14:25+11:00',
    'Too much green was washing out the red tubes. Dialling it back gave the seafood sign its crimson glow.',
  ],
  10: [
    '2026-12-26T14:25+11:00', '2026-12-26T16:48+11:00',
    'The seafood sign lit up the road. Its red reflection spread from 1.5% to 13.9% of the wet ground in this view.',
  ],
  11: [
    '2026-12-26T17:24+11:00', '2026-12-26T20:20+11:00',
    'A vase and a place to eat made the flat feel lived in. The team timed the voiceover around the door opening 14.4 seconds in.',
  ],
  12: [
    '2026-12-26T22:01+11:00', '2026-12-27T09:16+11:00',
    'The steam above the stall began to curl as the detective walked past. Spray now followed the spinning wheels.',
  ],
  13: [
    '2026-12-27T09:16+11:00', '2026-12-27T14:51+11:00',
    'Look back at 408 and you can see bricks through the broken plaster. Every cab got a driver, too.',
  ],
  14: [
    '2026-12-27T14:51+11:00', '2026-12-27T22:37+11:00',
    'Rain began to bead on the letters, windows and taxi panels. A slimmer green border gave the red characters room to breathe.',
  ],
  15: [
    '2026-12-27T23:24+11:00', '2026-12-28T12:18+11:00',
    'The cab got square headlights and wet cherry paint. Two of 99 checks failed, giving the team a starting point for repairs.', 'estimated',
  ],
  16: [
    '2026-12-28T12:18+11:00', '2026-12-28T17:12+11:00',
    'The wheel arches finally wrapped all the way round the tyres. Water joined up along the kerb, and all 101 checks passed.', 'estimated',
  ],
  17: [
    '2026-12-28T20:54+11:00', '2026-12-28T23:31+11:00',
    'The English name lit up in green under the Chinese characters. The sound team used this cut to mix the detective’s voice.',
  ],
  18: [
    '2026-12-29T04:12+11:00', '2026-12-29T07:09+11:00',
    'A patch of light picked out the broken plaster beside 408. For the first time, the visual score reached 9 out of 10.',
  ],
  19: [
    '2026-12-29T07:36+11:00', '2026-12-29T12:06+11:00',
    'Four pieces of scenery used to move when you looked away. Now the same hall, steps and rail worked in both directions.',
  ],
  20: [
    '2026-12-29T12:37+11:00', '2026-12-30T05:26+11:00',
    'Gaps opened in the queue and rain splashed on the doorstep. All 10 views scored at least 9 for the first time.', 'estimated',
  ],
  21: [
    '2026-12-30T05:49+11:00', '2026-12-30T10:57+11:00',
    'The detective stopped slowing down for the camera. The wallpaper blurred, the door stayed sharp, and the filmmaker kept the steady stride.', 'estimated',
  ],
  22: [
    '2026-12-30T11:17+11:00', '2026-12-31T05:56+11:00',
    'Raising the red letters let them cast a shadow on the wet sign. The new images won 29 of 30 votes.', 'estimated',
  ],
  23: [
    '2026-12-31T11:18+11:00', '2026-12-31T18:53+11:00',
    'It took 28 pieces of green glass to spell out the restaurant name. In the hall, you could see the bulb through the fluted shade.', 'estimated',
  ],
  24: [
    '2026-12-31T20:54+11:00', '2027-01-01T04:30+11:00',
    'Follow the green tubes around Golden Dragon. A loop dips behind itself at every corner. All three judges chose the new border in a separate test.', 'estimated',
  ],
  25: [
    '2027-01-01T05:26+11:00', '2027-01-01T13:08+11:00',
    'Look below 家. The soft shadow from Round 22 is back, just a little closer to the letter. Raindrops catch the light along its edge.',
  ],
  26: [
    '2027-01-01T13:19:31+11:00', '2027-01-01T21:47:24+11:00',
    'The drops on the window caught the orange light inside 408. Giving each one a flat back let the street show through again.',
  ],
  27: [
    '2027-01-01T21:50+11:00', '2027-01-02T03:31:42+11:00',
    'The café sign used to leave a solid yellow patch beside the taxi. Breaking it into streaks brought back the wet shine but left the road too dark.', 'estimated',
  ],
  28: [
    '2027-01-02T12:22:29+11:00', '2027-01-02T20:58:30+11:00',
    'The detective gained 46 mm of sole. Letting the trousers fall over the arch kept the longer boots from taking over the view.', 'estimated',
  ],
}

const clock = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Australia/Sydney', hour: '2-digit', minute: '2-digit',
})
const day = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Australia/Sydney', day: 'numeric', month: 'short',
})
export const tickLabel = (ms) => day.format(ms) + ' ' + clock.format(ms)

function period(start, finish, estimate) {
  if (!start || !finish) return null
  const from = Date.parse(start)
  const to = Date.parse(finish)
  if (!(to > from)) throw new Error('Invalid round dates ' + start + ' – ' + finish)
  const minutes = Math.round((to - from) / 60000)
  const hours = Math.floor(minutes / 60)
  const duration = (hours ? hours + 'h ' : '') + minutes % 60 + 'm'
  const range = tickLabel(from) + ' – ' + (day.format(from) === day.format(to) ? clock.format(to) : tickLabel(to))
  return { from, to, range, duration: (estimate ? '≈ ' : '') + duration }
}

export const timeline = chapters.map((chapter) => {
  const [start, finish, text, estimate] = highlights[chapter.r] ?? []
  return { ...chapter, text: text ?? chapter.summary, period: period(start, finish, estimate) }
})

const dates = (options) => new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', ...options })
const short = dates({ day: 'numeric', month: 'short' })
const full = dates({ day: 'numeric', month: 'short', year: 'numeric' })
export const roundDate = (chapter, year = false) => (year ? full : short).format(new Date(chapter.date))
const start = new Date(chapters[0].date)
const end = new Date(chapters.at(-1).date)
export const dateRange = full.formatRange(start, end)
export const journalMonths = dates({ month: 'long', year: 'numeric' }).formatRange(start, end)
