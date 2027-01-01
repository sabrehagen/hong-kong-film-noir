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
  const note = round25Notes[term] ?? round24Notes[term] ?? round23Notes[term] ?? round22Notes[term] ?? projectNotes[term]
  const revision = round25Notes[term] ? '4699b7b'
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
