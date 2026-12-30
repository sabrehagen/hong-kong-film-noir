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
const build = 'https://github.com/sabrehagen/hong-kong-film-noir/blob/52b70a1/opus_build/'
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
      {projectNotes[term] && (
        <a href={build + projectNotes[term]}>See the detail in the scene code <ArrowUpRight size={14} /></a>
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
