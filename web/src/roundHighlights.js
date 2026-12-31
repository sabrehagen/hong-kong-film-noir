import { chapters } from './story.js'

// A bar marks a featured change in that round, not hours spent on a task.
// Dates, scores, titles and the choice of shot belong to the round journal.
export const tracks = ['Street', 'Taxi', 'Apartment', 'Motion', 'Sound']
const highlights = {
  0: [['Street'], 'One camera, six views of Mong Kok. The team drew 44 signs to give the street its first landmarks.'],
  1: [['Street'], 'The paving looked too bright for a wet night. A thin layer of water cut its brightness by more than half.'],
  2: [['Street', 'Motion', 'Sound'], 'The umbrellas began to move. The team replaced synthetic rain with a mix drawn from 36 recordings, including footsteps and passing cars.'],
  3: [['Apartment', 'Motion', 'Sound'], 'Four new views took the walk inside apartment 408. The detective blinked, got up and walked to the door, with footsteps timed to match.'],
  4: [['Taxi', 'Motion'], 'The cab got a curved body, a roof light and a driver. A closer look at the paving changed how the judges scored every surface.'],
  5: [['Street', 'Apartment'], 'The street now ran for 285 metres. Up close, you could pick out the weave of the trousers and the grain of the furniture.'],
  6: [['Apartment', 'Taxi'], 'A narrower hallway drew the eye to the green door. Outside, a light inside the cab separated it from the street.'],
  7: [['Taxi', 'Motion'], 'The taxi turned towards the doorway. Now you could see the grille and the side panels together, with spray fanning out behind.'],
  8: [['Street', 'Apartment'], 'A second panel spotted washed-out signs and missing shadows in the hall. The same pictures scored 7.73 instead of 8.78.'],
  9: [['Street'], 'Too much green was washing out the red tubes. Dialling it back gave the seafood sign its crimson glow.'],
  10: [['Street', 'Apartment'], 'The seafood sign lit up the road. Its red reflection spread from 1.5% to 13.9% of the wet ground in this view.'],
  11: [['Apartment', 'Sound'], 'A vase and a place to eat made the flat feel lived in. The team timed the voiceover around the door opening 14.4 seconds in.'],
  12: [['Street', 'Motion'], 'The steam above the stall began to curl as the detective walked past. Spray now followed the spinning wheels.'],
  13: [['Street', 'Apartment', 'Taxi'], 'Look back at 408 and you can see bricks through the broken plaster. Every cab got a driver, too.'],
  14: [['Street', 'Taxi'], 'Rain began to bead on the letters, windows and taxi panels. A slimmer green border gave the red characters room to breathe.'],
  15: [['Taxi', 'Apartment'], 'The cab got square headlights and wet cherry paint. Two of 99 checks failed, giving the team a starting point for repairs.'],
  16: [['Taxi', 'Street'], 'The wheel arches finally wrapped all the way round the tyres. Water joined up along the kerb, and all 101 checks passed.'],
  17: [['Street', 'Sound'], 'The English name lit up in green under the Chinese characters. The sound team used this cut to mix the detective’s voice.'],
  18: [['Street', 'Apartment'], 'A patch of light picked out the broken plaster beside 408. For the first time, the visual score reached 9 out of 10.'],
  19: [['Apartment', 'Motion'], 'Four pieces of scenery used to move when you looked away. Now the same hall, steps and rail worked in both directions.'],
  20: [['Street', 'Motion'], 'Gaps opened in the queue and rain splashed on the doorstep. All 10 views scored at least 9 for the first time.'],
  21: [['Motion', 'Taxi'], 'The detective stopped slowing down for the camera. The wallpaper blurred, the door stayed sharp, and the filmmaker kept the steady stride.'],
  22: [['Street', 'Taxi', 'Apartment'], 'Raising the red letters let them cast a shadow on the wet sign. The new images won 29 of 30 votes.'],
  23: [['Street', 'Taxi', 'Apartment'], 'It took 28 pieces of green glass to spell out the restaurant name. In the hall, you could see the bulb through the fluted shade.'],
}

export const timeline = chapters.map((chapter) => {
  const [changes, text] = highlights[chapter.r] ?? [[], chapter.summary]
  return { ...chapter, changes, text }
})

const dates = (options) => new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', ...options })
const short = dates({ day: 'numeric', month: 'short' })
const full = dates({ day: 'numeric', month: 'short', year: 'numeric' })
export const roundDate = (chapter, year = false) => (year ? full : short).format(new Date(chapter.date))
const start = new Date(chapters[0].date)
const end = new Date(chapters.at(-1).date)
export const dateRange = full.formatRange(start, end)
export const journalMonths = dates({ month: 'long', year: 'numeric' }).formatRange(start, end)
