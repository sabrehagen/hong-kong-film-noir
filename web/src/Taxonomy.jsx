import React, { useLayoutEffect, useMemo, useRef, useState } from 'react'
import {
  ArrowRight, ArrowUp, ArrowUpRight, ChevronRight, Maximize,
  MessageSquareQuote, Search, X,
} from 'lucide-react'
import { entries, normalise, sections, termCount } from './glossaryIndex'
import { branchCount, distinctCount, pathsFor, relatedTerms, searchTree, subjects } from './taxonomy'
import { media, shots } from './story'
import './taxonomy.css'

function Branch({ name, count, expanded, toggle, children }) {
  return (
    <li>
      <button className="tax-branch" aria-expanded={expanded} onClick={() => toggle(name)}>
        <ChevronRight size={16} />
        {name}
        <span aria-hidden="true">{count}</span>
      </button>
      {expanded && <ul>{children}</ul>}
    </li>
  )
}

function Tree({ tree, query, term, path, select }) {
  const list = useRef()
  const active = useRef()
  const keys = useMemo(() => tree.flatMap(({ subject, branches }) => [
    subject, ...branches.map((b) => b.label),
  ]), [tree])
  const [expanded, setExpanded] = useState(() => new Set(query ? keys : [path.subject, path.label]))

  useLayoutEffect(() => {
    setExpanded((prev) => prev.has(path.subject) && prev.has(path.label)
      ? prev
      : new Set([...prev, path.subject, path.label]))
  }, [term, path])

  const pathOpen = expanded.has(path.subject) && expanded.has(path.label)
  useLayoutEffect(() => {
    const row = active.current
    const box = list.current
    if (!row) return
    const top = row.getBoundingClientRect().top - box.getBoundingClientRect().top
    if (top < 0 || top + row.offsetHeight > box.clientHeight) {
      const subjectTop = row.closest('.tax-tree > li').getBoundingClientRect().top - box.getBoundingClientRect().top
      box.scrollTop += top + row.offsetHeight - subjectTop < box.clientHeight
        ? subjectTop
        : top - box.clientHeight / 2
    }
  }, [term, path, pathOpen])

  function toggle(name) {
    setExpanded((prev) => {
      const next = new Set(prev)
      if (next.has(name)) next.delete(name)
      else next.add(name)
      return next
    })
  }

  return (
    <>
      <div className="tax-controls">
        <span role="status">{query ? termCount(distinctCount(tree.flatMap((s) => s.branches))) : subjects.length + ' subjects'}</span>
        <button onClick={() => setExpanded(new Set(keys))} disabled={expanded.size === keys.length}>
          Expand all
        </button>
        <button onClick={() => setExpanded(new Set())} disabled={!expanded.size}>
          Collapse all
        </button>
      </div>
      <ul className="tax-tree" aria-label="Subjects and classifications" ref={list}>
        {tree.map(({ subject, branches }) => (
          <Branch key={subject} name={subject} count={distinctCount(branches)}
            expanded={expanded.has(subject)} toggle={toggle}>
            {branches.map(({ label, terms }) => (
              <Branch key={label} name={label} count={terms.length}
                expanded={expanded.has(label)} toggle={toggle}>
                {terms.map((name) => {
                  const current = name === term && label === path.label
                  return (
                    <li key={name}>
                      <button
                        ref={current ? active : null}
                        aria-current={current ? 'true' : undefined}
                        className="tax-leaf"
                        onClick={() => select(name, label, true)}
                      >
                        {name}
                        {current && <ArrowRight size={15} />}
                      </button>
                    </li>
                  )
                })}
              </Branch>
            ))}
          </Branch>
        ))}
      </ul>
    </>
  )
}

export default function Taxonomy({
  stills, enlarge, selected, group, search, filter, navigate, showExample, openGlossary,
}) {
  const query = normalise(search)
  const tree = useMemo(() => searchTree(query), [query])
  const first = tree[0]?.branches[0]
  const term = selected || (query ? first?.terms[0] : 'Denim')
  const paths = pathsFor(term)
  const activeGroup = group ?? (query ? first?.label : undefined)
  const path = paths?.find((b) => b.label === activeGroup) ?? paths?.[0]
  const section = sections.find((s) => s.title === path?.subject)
  const images = stills.map((s, i) => ({ ...s, title: 'Round 19 · ' + shots[i] }))
  const input = useRef()
  const browser = useRef()
  const detail = useRef()

  function clear() {
    filter('')
    input.current.focus()
  }

  function select(name, label, keepSearch = false) {
    navigate(name, label, keepSearch ? search : '')
    detail.current?.focus({ preventScroll: true })
    if (window.matchMedia('(max-width: 850px)').matches || detail.current?.getBoundingClientRect().top < 0) {
      detail.current?.scrollIntoView({ block: 'start' })
    }
  }

  return (
    <article className="taxonomy">
      <small>Field guide · {branchCount} groups · {termCount(entries.size)}</small>
      <h1>Taxonomy</h1>
      <p>Open a subject to explore its terms, then follow the connections between crafts.</p>
      <div className="tax-layout">
        <aside className="tax-browser" aria-label="Browse the taxonomy" ref={browser} tabIndex={-1}>
          <div className="term-search">
            <Search size={17} />
            <input
              ref={input}
              type="search"
              placeholder="Search terms and groups"
              aria-label="Search terms and groups"
              value={search}
              onChange={(e) => filter(e.target.value)}
            />
            {search && <button aria-label="Clear search" onClick={clear}><X size={16} /></button>}
          </div>
          {tree.length > 0 && (
            <Tree key={query} {...{ tree, query, term, path, select }} />
          )}
        </aside>
        {!tree.length ? (
          <div className="no-terms" role="status">
            <h2>No matching terms</h2>
            <p>Try another term or browse all subjects.</p>
            <button className="origin" onClick={clear}>Browse all subjects</button>
          </div>
        ) : (
          <section className="tax-entry" ref={detail} tabIndex={-1} aria-labelledby="tax-name">
            <div className="tax-image">
              <img src={media(images[section.shot].full)} alt="" style={{ objectPosition: 'center ' + section.position }} />
              <button onClick={() => enlarge(images, section.shot)}
                aria-label={'Enlarge ' + images[section.shot].title}>
                <Maximize size={15} />{images[section.shot].title}
              </button>
            </div>
            <div className="tax-path">
              {path.subject} <ChevronRight size={14} /> {path.label}
            </div>
            <h2 id="tax-name">{term}</h2>
            <p>{entries.get(term).definition}</p>
            <div className="tax-actions">
              <button onClick={() => showExample(term)} aria-haspopup="dialog">
                <MessageSquareQuote size={16} /> View message
              </button>
              <button onClick={() => openGlossary(term)}>
                Open in Glossary <ArrowUpRight size={15} />
              </button>
            </div>
            {paths.length > 1 && (
              <div className="tax-also">
                <h3>Also classified under</h3>
                {paths.filter((b) => b !== path).map((b) => (
                  <button key={b.label} onClick={() => select(term, b.label)}>
                    {b.subject} <ChevronRight size={14} /> {b.label}
                  </button>
                ))}
              </div>
            )}
            <h3>Related terms</h3>
            <div className="tax-related">
              {relatedTerms(term, path).map(({ term: name, branch }) => (
                <a
                  key={name}
                  href={'?' + new URLSearchParams({ page: 'Taxonomy', term: name, group: branch.label })}
                  onClick={(event) => {
                    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
                    event.preventDefault()
                    select(name, branch.label)
                  }}
                >
                  <span>{name}<span>{branch.label}</span></span>
                  <ArrowRight size={16} />
                </a>
              ))}
            </div>
            <button className="tax-back" onClick={() => {
              browser.current.focus({ preventScroll: true })
              browser.current.scrollIntoView({ block: 'start' })
            }}>
              <ArrowUp size={16} /> Back to the tree
            </button>
          </section>
        )}
      </div>
    </article>
  )
}
