import React from 'react'
import { ArrowUpRight, ChevronDown } from 'lucide-react'
import { glossaryMessages } from './glossaryMessages'

const sources = new Map()
for (const message of glossaryMessages) {
  for (const excerpt of message.excerpts) {
    for (const [term, phrase] of Object.entries(excerpt.terms)) {
      sources.set(term, { message, excerpt, phrase })
    }
  }
}

const roles = { user: 'User', assistant: 'Assistant', brief: 'Design brief', measurement: 'Test result' }

// These construction details are easier to see in the scene code.
const projectNotes = {
  Fillet: 'modules/taxi.py#L283-L305',
  'Cement fillet': 'modules/home.py#L172-L183',
  Bead: 'modules/interior.py#L650',
  'Glazing bead': 'modules/home.py#L450',
  'B-pillar': 'modules/taxi.py#L357',
  Vignette: 'post/grade.py#L243-L246',
}
const round22Notes = {
  Pile: 'modules/interior.py#L848-L893',
  'Knife-edge cushion': 'modules/interior.py#L783-L804',
  'Letter back': 'core/kit.py#L121-L132',
  'Rubber boot': 'modules/taxi.py#L721-L741',
  'Grille foot bar': 'modules/taxi.py#L864-L871',
}
const round23Notes = {
  'Class A surfacing': 'modules/taxi.py#L559-L581',
  'Pressed glass': 'modules/interior.py#L345-L376',
  Spandrel: 'modules/canopy.py#L217-L264',
  'Single-stroke lettering': 'core/art.py#L267-L285',
  'Flat fillet': 'modules/home.py#L450-L460',
  Quirk: 'modules/home.py#L450-L460',
  Ogee: 'modules/home.py#L450-L460',
  Midrib: 'modules/interior.py#L433-L453',
}
const round24Notes = {
  'Clay pot': 'modules/interior.py#L392-L394',
  'Huiwen 回紋': 'core/kit.py#L72-L116',
  'Trouser break': 'modules/body.py#L288-L307',
  'Welded seam': 'modules/people.py#L552-L569',
  Knop: 'modules/interior.py#L406-L421',
  'Surface of revolution': 'modules/interior.py#L406-L421',
  'Constrained Delaunay triangulation': 'modules/body.py#L288-L307',
  Planishing: 'core/mats.py#L1329-L1337',
  'Brake dust': 'core/mats.py#L1710-L1719',
  Louvres: 'modules/stalls.py#L463-L468',
}
const round25Notes = {
  Casement: 'modules/distance.py#L28-L72',
  'Pipe tee': 'modules/home.py#L352-L364',
  'Pipe clamp': 'modules/home.py#L365-L376',
  'Gondola shelving': 'core/kit.py#L816-L824',
  'Motor scooter': 'modules/vehicles.py#L222-L224',
  'Bib apron': 'modules/people.py#L1315-L1339',
  Daypack: 'modules/people.py#L775-L794',
  Clearcoat: 'core/mats.py#L1654-L1676',
  Guardrail: 'modules/ground.py#L449-L464',
}
const round26Notes = {
  'Ear handle': 'modules/interior.py#L1135-L1193',
  'Kick rail': 'core/mats.py#L589-L627',
  'Lattice girder': 'modules/canopy.py#L266-L284',
  'Truss chord': 'modules/canopy.py#L266-L284',
  'Cable gland': 'modules/canopy.py#L285-L299',
  'Cash coin': 'modules/canopy.py#L160-L171',
  'Fringe': 'modules/people.py#L303-L331',
  'Hair clumping': 'modules/people.py#L399-L427',
  'Hair curves': 'modules/people.py#L303-L347',
  'Hair whorl': 'modules/people.py#L399-L427',
  'Hairline': 'modules/people.py#L303-L347',
  'Nape': 'core/heads.py#L159-L184',
  'Sideburns': 'modules/people.py#L332-L350',
  'Lining': 'modules/people.py#L676-L706',
  'Tension fold': 'modules/people.py#L606-L648',
  'Umbrella shaft': 'modules/people.py#L1764-L1782',
  'Badge': 'modules/taxi.py#L1032-L1040',
  'Direction indicator': 'modules/taxi.py#L1008-L1031',
  'Reversing lamp': 'modules/taxi.py#L1008-L1031',
  'Light leak': 'modules/canopy.py#L285-L299',
  'Sessile drop': 'core/water.py#L57-L73',
  'Angle of incidence': 'core/mats.py#L1314-L1323',
  'Critical angle': 'core/water.py#L1-L13',
  'Fresnel lens': 'modules/taxi.py#L792-L813',
  'Prism': 'modules/taxi.py#L792-L813',
  'Total internal reflection': 'core/mats.py#L861-L868',
  'Reflectance': 'core/mats.py#L864-L868',
  'Back face': 'core/mats.py#L861-L868',
  'Winding order': 'core/water.py#L104-L112',
}
const round27Notes = {
  'Book block': 'modules/interior.py#L1260-L1289',
  'Bookmatching': 'modules/interior.py#L1128-L1137',
  'Brow ridge': 'modules/people.py#L68-L80',
  'Camera projection': 'modules/canopy.py#L496-L504',
  'Carton': 'modules/farside.py#L215-L232',
  'Chain stitch': 'modules/interior.py#L1080-L1096',
  'Cheekbone': 'modules/people.py#L68-L80',
  'Coffee table': 'modules/interior.py#L1113-L1138',
  'Coin striking': 'modules/canopy.py#L138-L155',
  'Convex mirror': 'modules/taxi.py#L860-L875',
  'Dog-ear': 'modules/interior.py#L1260-L1294',
  'Eye socket': 'modules/people.py#L68-L80',
  'French polishing': 'core/mats.py#L2499-L2505',
  'Grazing angle': 'core/mats.py#L1364-L1380',
  'Hanger rod': 'modules/canopy.py#L496-L507',
  'Hoop back': 'modules/interior.py#L1104-L1110',
  'Lace': 'modules/interior.py#L858-L874',
  'Nasolabial fold': 'modules/people.py#L75-L80',
  'Nose bridge': 'modules/people.py#L68-L80',
  'Paper stock': 'core/mats.py#L2623-L2634',
  'Paperback': 'modules/interior.py#L1260-L1294',
  'Ridge pole': 'modules/stalls.py#L474-L485',
  'Shelf facing': 'modules/farside.py#L222-L254',
  'Stubble': 'core/mats.py#L2028-L2042',
  'Swag': 'modules/people.py#L1799-L1806',
  'Terminal velocity': 'modules/atmos.py#L66-L78',
  'Warning dome': 'modules/ground.py#L71-L86',
  'Wood pore': 'core/mats.py#L2463-L2504',
}
const round28Notes = {
  'Parlour palm': 'modules/interior.py#L489-L495',
  'Speaker grille': 'modules/interior.py#L635-L646',
  'Tuning dial': 'modules/interior.py#L646-L662',
  'Valve radio': 'modules/interior.py#L599-L613',
  'Split air conditioner': 'core/kit.py#L692-L700',
  'Paving band': 'modules/ground.py#L305-L323',
  'Sternocleidomastoid': 'core/heads.py#L174-L194',
  'Trapezius': 'core/heads.py#L174-L204',
  'Arch of the foot': 'modules/body.py#L60-L70',
  'Shoe welt': 'modules/body.py#L60-L74',
  'Door pull': 'modules/taxi.py#L973-L982',
  'Angular velocity': 'core/gait.py#L209-L217',
  'Angular acceleration': 'core/world.py#L448-L454',
  'Ease-out': 'core/world.py#L448-L454',
  'Jerk': 'core/gait.py#L342-L350',
  'PCHIP': 'core/gait.py#L42-L52',
  'Metalness': 'core/mats.py#L1378-L1383',
  'Distance field': 'modules/body.py#L114-L132',
}
const build = 'https://github.com/sabrehagen/hong-kong-film-noir/blob/'
const date = new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeZone: 'UTC' })

function Passage({ text, phrase }) {
  const start = phrase ? text.indexOf(phrase) : -1
  if (start < 0) return text
  return (
    <>
      {text.slice(0, start)}
      <mark>{phrase}</mark>
      {text.slice(start + phrase.length)}
    </>
  )
}

export default function GlossaryMessage({ term }) {
  const { message, excerpt, phrase } = sources.get(term)
  const others = message.excerpts.filter((item) => item !== excerpt)
  const note = round28Notes[term] ?? round27Notes[term] ?? round26Notes[term] ?? round25Notes[term] ?? round24Notes[term] ?? round23Notes[term] ?? round22Notes[term] ?? projectNotes[term]
  const revision = round28Notes[term] ? 'bf3eab4'
    : round27Notes[term] ? '5ff5ee8'
    : round26Notes[term] ? 'c0b805d'
    : round25Notes[term] ? '4699b7b'
    : round24Notes[term] ? 'f8e6f61'
    : round23Notes[term] ? 'ce02037'
    : round22Notes[term] ? '1bca7ce' : '52b70a1'
  return (
    <div className="glossary-message">
      <small>{message.source ?? 'Production conversation'}</small>
      <h2>{term}</h2>
      <p className="message-byline">
        {roles[message.role]} ·{' '}
        <time dateTime={message.date}>{date.format(new Date(message.date))}</time>
        {' · '}<span>Message #{message.position}</span>
      </p>
      {!phrase && <p>This excerpt gives context for the term without naming it directly.</p>}
      <blockquote><Passage text={excerpt.text} phrase={phrase} /></blockquote>
      {note && (
        <a href={build + revision + '/opus_build/' + note}>See the detail in the scene code <ArrowUpRight size={14} /></a>
      )}
      {others.length > 0 && (
        <details>
          <summary>
            More from this message ({others.length}) <ChevronDown size={16} />
          </summary>
          {others.map((item) => <p key={item.text}>{item.text}</p>)}
        </details>
      )}
    </div>
  )
}
