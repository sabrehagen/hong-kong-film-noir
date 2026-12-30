import React, { useRef } from 'react'
import { ArrowUpRight, ChevronDown, Maximize, MessageSquareQuote, Network, Search } from 'lucide-react'
import { glossary } from './terms'
import { count, findTerms, normalise, termCount } from './glossaryIndex'
import { shots, pad, media } from './story'
import './glossary.css'

export default function Glossary({ stills, enlarge, group, setGroup, search, setSearch, showExample, exploreTerm }) {
  const layout = useRef()
  const selected = glossary.find((section) => section.title === group)?.title
  const query = normalise(search)
  const matches = findTerms(query)
  const results = matches.filter(({ title, terms }) => terms.length && (!selected || selected === title))
  if (query) results.sort((a, b) => b.terms[0].rank - a.terms[0].rank)
  const filters = [['All terms', count(matches)], ...matches.map((s) => [s.title, s.terms.length])]
  const images = stills.map((s, i) => ({ ...s, title: 'Round 19 · ' + shots[i] }))

  function filter(title, value) {
    if (layout.current.getBoundingClientRect().top < 0) layout.current.scrollIntoView()
    setGroup(title === 'All terms' ? undefined : title)
    setSearch(value)
  }

  return (
    <article className="glossary">
      <small>Field guide · {glossary.length} sections · {count(glossary)} terms</small>
      <h1>Glossary</h1>
      <p>
        Explore the materials and techniques behind the film, from the plum wallpaper in 408 to
        the neon signs above Mong Kok. Select a term to see where it fits in the taxonomy.
      </p>
      <div className="glossary-layout" ref={layout}>
        <div className="glossary-tools">
          <label className="term-search">
            <Search size={18} />
            <input
              type="search"
              aria-label="Search terms and definitions"
              placeholder="Search the glossary"
              value={search}
              onChange={(e) => filter(selected, e.target.value)}
            />
          </label>
          <div className="term-groups" role="group" aria-label="Glossary sections">
            {filters.map(([title, total]) => (
              <button
                key={title}
                aria-pressed={title === (selected ?? 'All terms')}
                onClick={() => filter(title, search)}
              >
                {title}
                <span aria-hidden="true">{total}</span>
              </button>
            ))}
          </div>
          <label className="term-select">
            {selected ?? 'All terms'}
            <ChevronDown size={16} />
            <select
              aria-label="Glossary section"
              value={selected ?? 'All terms'}
              onChange={(e) => filter(e.target.value, search)}
            >
              {filters.map(([title, total]) => (
                <option value={title} key={title}>{title} ({total})</option>
              ))}
            </select>
          </label>
        </div>
        <div className="glossary-results">
          <div className="term-status" role="status">
            {termCount(count(results))} in {selected ?? 'all sections'}
          </div>
          {!results.length && (
            <div className="no-terms">
              <h2>No matching terms</h2>
              <p>Try a shorter search or look in another section.</p>
              <button className="origin" onClick={() => filter(null, '')}>Show all terms</button>
            </div>
          )}
          {results.map(({ title, terms, index, shot, position, reading }) => (
            <section key={title} aria-labelledby={'section-' + index}>
              <div className="term-heading">
                <img
                  src={media(images[shot].full)}
                  style={{ objectPosition: 'center ' + position }}
                  alt=""
                  loading="lazy"
                />
                <div>
                  <small>{pad(index + 1)}　/　{termCount(terms.length)}</small>
                  <h2 id={'section-' + index}>{title}</h2>
                </div>
                <button
                  aria-label={'Enlarge ' + images[shot].title}
                  onClick={() => enlarge(images, shot)}
                >
                  <span>{images[shot].title}</span>
                  <Maximize size={16} />
                </button>
              </div>
              <dl>
                {terms.map(({ term, definition }) => (
                  <div key={term}>
                    <dt>
                      <button
                        className="term-taxonomy"
                        aria-label={'Explore ' + term + ' in Taxonomy'}
                        onClick={() => exploreTerm(term)}
                      >
                        {term} <Network size={15} />
                      </button>
                    </dt>
                    <dd>
                      {definition}
                      <button
                        className="term-message"
                        aria-label={'View message for ' + term}
                        aria-haspopup="dialog"
                        onClick={() => showExample(term)}
                      >
                        <MessageSquareQuote size={15} /> View message
                      </button>
                    </dd>
                  </div>
                ))}
              </dl>
              {reading && (
                <a href={reading[1]}>{reading[0]} <ArrowUpRight size={15} /></a>
              )}
            </section>
          ))}
        </div>
      </div>
    </article>
  )
}
