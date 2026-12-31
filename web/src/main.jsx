import React, { lazy, Suspense, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  Columns2,
  FolderOpen,
  Play,
  ArrowUpRight,
  ChevronRight,
  ChevronLeft,
  NotebookText,
  Film,
} from 'lucide-react'
import '@fontsource/bebas-neue/latin-400.css'
import '@fontsource/ibm-plex-mono/latin-500.css'
import '@fontsource-variable/dm-sans'
import '@fontsource-variable/newsreader'
import './style.css'
import Hero, { details } from './Hero'
import { currentAssets } from './roundAssets'
import Compare from './Compare'
import Timeline from './Timeline'
import { journalMonths, roundDate } from './roundHighlights'
import Glossary from './Glossary'
import { entries } from './glossaryIndex'
import Taxonomy from './Taxonomy'
import AIProcess from './AIProcess'
import { Gallery, Quest, Audio, FilmPlayer, Modal } from './Library'
import { chapters, quests, shots, pad, media } from './story'

const GlossaryMessage = lazy(() => import('./GlossaryMessage'))
const nav = ['Hero Shots', 'Compare', 'Timeline', 'Rounds', 'Side Quests', 'Audio', 'Glossary', 'Taxonomy', 'AI Process']
const query = new URLSearchParams(location.search)
// Old shared links use "Side quests" and "Hero shots".
const initialPage = nav.find((name) => name.toLowerCase() === query.get('page')?.toLowerCase())
function messageDialog(term) {
  return entries.has(term) ? { kind: 'message', term } : null
}
function App({ archive, latest }) {
  const { rounds, audio, movies } = archive
  const find = (r) => rounds.find((item) => item.r === r)
  const [page, setPage] = useState(
    initialPage ?? (query.has('shot') ? 'Compare' : 'Hero Shots'),
  )
  const [hero, setHero] = useState(shots[+query.get('hero') - 1] ? +query.get('hero') - 1 : 0)
  const [shot, setShot] = useState(shots[+query.get('shot') - 1] ? +query.get('shot') - 1 : 4)
  const [pair, setPair] = useState(() =>
    ['a', 'b'].map((key, i) => {
      const r = parseInt(query.get(key))
      return (r === -1 && i === 0) || find(r)?.shots[shot] ? r : [4, 10][i]
    }),
  )
  const [mode, setMode] = useState(
    ['Single', 'Split'].includes(query.get('view')) ? query.get('view') : 'Wipe',
  )
  const guide = page === 'Glossary' || page === 'Taxonomy'
  const [dialog, open] = useState(() => guide ? messageDialog(query.get('example')) : null)
  const [taxon, setTaxon] = useState(() => entries.has(query.get('term')) ? query.get('term') : undefined)
  const example = dialog?.kind === 'message' ? dialog.term : undefined
  const [quest, setQuest] = useState(quests.find((q) => q.id === query.get('quest')))
  const [chapter, setChapter] = useState(query.has('round') ? chapters[Number(query.get('round'))]?.r : undefined)
  const [group, setGroup] = useState(query.get('group'))
  const [search, setSearch] = useState(query.get('q') ?? '')
  useEffect(() => {
    const params = new URLSearchParams()
    if (page === 'Compare') {
      params.set('shot', shot + 1)
      params.set('a', pair[0])
      params.set('b', pair[1])
      params.set('view', mode)
    } else if (page === 'Hero Shots') {
      if (hero) params.set('hero', hero + 1)
    } else {
      params.set('page', page)
      if (quest) params.set('quest', quest.id)
      if (chapter != null) params.set('round', chapter)
      if (group) params.set('group', group)
      if (guide && search) params.set('q', search)
      if (guide && example) params.set('example', example)
      if (page === 'Taxonomy' && taxon) params.set('term', taxon)
    }
    history.replaceState(
      { page, hero, shot, pair, mode, chapter, quest: quest?.id, group, search, example, taxon },
      '',
      location.pathname + (params.size ? '?' + params : ''),
    )
  }, [page, hero, shot, pair, mode, chapter, quest, group, search, example, taxon, guide])
  useEffect(() => {
    function restore({ state }) {
      if (!state?.page) return
      setPage(state.page)
      setHero(state.hero)
      setShot(state.shot)
      setPair(state.pair)
      setMode(state.mode)
      setChapter(state.chapter)
      setQuest(quests.find((q) => q.id === state.quest))
      setGroup(state.group)
      setSearch(state.search ?? '')
      setTaxon(state.taxon)
      open(messageDialog(state.example))
    }
    window.addEventListener('popstate', restore)
    return () => window.removeEventListener('popstate', restore)
  }, [])
  function go(to, detail) {
    if (page !== to || quest || chapter != null || detail) history.pushState(history.state, '')
    setQuest(to === 'Side Quests' ? detail : undefined)
    setChapter(to === 'Rounds' || to === 'Timeline' ? detail : undefined)
    setGroup(to === 'Audio' ? detail : to === 'Taxonomy' ? detail?.group : undefined)
    setSearch(to === 'Glossary' || to === 'Taxonomy' ? detail?.search ?? '' : '')
    setTaxon(to === 'Taxonomy' ? detail?.term : undefined)
    setPage(to)
    open(null)
    if (page !== 'Taxonomy' || to !== 'Taxonomy' || !detail) window.scrollTo(0, 0)
  }
  const exploreTerm = (term, group, search) => go('Taxonomy', { term, group, search })
  const showExample = (term) => open(messageDialog(term))
  function compare(r, i) {
    const valid = rounds.filter((row) => row.shots[i])
    const j = valid.findIndex((row) => row.r === r)
    if (j < 0) return
    setPair([valid[j - 1]?.r ?? -1, r])
    setShot(i)
    setMode('Wipe')
    go('Compare')
  }
  function evolve(r) {
    setShot(hero)
    setPair([-1, r])
    setMode('Wipe')
    go('Compare')
  }
  const read = (r) => go('Rounds', r)
  const explore = (q) => go('Side Quests', q)
  const watch = (movie) => open({ movie, kind: 'film' })
  const enlarge = (items, index, onSelect) => open({ items, index, onSelect })
  const current = chapters[chapter]
  const row = find(chapter)
  const questCard = (q) => {
    const studies = archive.studies[q.id]
    const still = studies.find((study) => study.cover) ?? studies.at(-1)
    return (
      <button className={'quest-card ' + q.id} key={q.id} onClick={() => explore(q)}>
        <div className="cover">
          <img src={media(still.coverThumb ?? still.thumb)} alt="" />
        </div>
        <span>
          <small>
            {q.category}
            <span className="study-count">
              · {studies.length} {still.recording ? 'recordings' : 'studies'}
            </span>
          </small>
          <strong>{q.title}</strong>
        </span>
        <ChevronRight size={17} />
      </button>
    )
  }
  return (
    <>
      <header>
        <div className="wrap bar">
          <button className="brand" onClick={() => go('Hero Shots')}>
            <img src="./seal.svg" alt="香港黑夜" />
            <span>
              Hong Kong Film Noir<small>Production Archive</small>
            </span>
          </button>
          <nav>
            {nav.map((name) => (
              <button
                key={name}
                aria-current={page === name ? 'page' : undefined}
                onClick={() => go(name)}
              >
                {name}
              </button>
            ))}
          </nav>
          <button className="watch" onClick={() => watch(movies.find((m) => m.title === 'Full film'))}>
            <Play size={14} fill="currentColor" /> Watch film
          </button>
        </div>
      </header>
      <main className={page === 'Hero Shots' ? 'landing' : 'wrap'}>
        {page === 'Hero Shots' && (
          <Hero
            {...{ archive, find, enlarge, evolve }}
            latest={latest.stills[hero]}
            showProcess={() => go('AI Process')}
            active={hero}
            select={setHero}
            blocked={!!dialog}
          />
        )}
        {page === 'Compare' && (
          <div className="workspace">
            <Compare
              {...{ rounds, find, shot, setShot, enlarge, pair, setPair, mode, setMode }}
              refs={archive.refs}
              blocked={!!dialog}
            />
            <aside>
              <div className="section-head">
                <NotebookText size={17} />
                Production notes
              </div>
              {(mode === 'Single' ? [1] : [0, 1]).map((i) => {
                if (pair[i] === -1)
                  return (
                    <button
                      className="note side0"
                      key={i}
                      onClick={() => {
                        setHero(shot)
                        go('Hero Shots')
                      }}
                    >
                      <span className="note-top">
                        <b className="letter">A</b>Reference
                        <ArrowUpRight size={17} />
                      </span>
                      <h2>{shots[shot]}</h2>
                      <p>{details[shot]}</p>
                    </button>
                  )
                const n = chapters[pair[i]]
                return (
                  <button className={'note side' + i} key={i} onClick={() => read(n.r)}>
                    <span className="note-top">
                      <b className="letter">{'AB'[i]}</b>Round {pad(n.r)}
                      <time dateTime={n.date}>{roundDate(n, true)}</time>
                      <ArrowUpRight size={17} />
                    </span>
                    <h2>{n.title}</h2>
                    <p>{n.summary}</p>
                  </button>
                )
              })}
              <div className="section-head related">
                <FolderOpen size={17} />
                Side Quests
                <button className="link" onClick={() => explore()}>
                  View all <ArrowUpRight size={14} />
                </button>
              </div>
              <div className="quick">
                {[...quests]
                  .sort((a, b) => {
                    const weight = (q) =>
                      Number(q.rounds.includes(pair[1])) +
                      Number(mode !== 'Single' && q.rounds.includes(pair[0])) +
                      (q.shot === shot ? 0.5 : 0)
                    return weight(b) - weight(a)
                  })
                  .slice(0, 3)
                  .map(questCard)}
              </div>
            </aside>
          </div>
        )}
        {page === 'Timeline' && (
          <Timeline {...{ find, read, compare, enlarge }} active={chapter ?? 0} onChange={setChapter} />
        )}
        {page === 'Rounds' && !current && (
          <article>
            <small>Production journal · {journalMonths}</small>
            <h1>Rounds</h1>
            <p>
              One minute in Mong Kok, built in Blender. Follow the walk from a warm apartment to a
              rain-soaked street and back, one revision at a time.
            </p>
            <button className="origin" onClick={() => explore(quests.find((q) => q.id === 'gold'))}>
              <Film />
              Before Round 00 · Concepts and early builds <ArrowUpRight size={16} />
            </button>
            <div className="grid">
              {chapters.map((n) => (
                <button className="chapter" key={n.r} onClick={() => read(n.r)}>
                  {find(n.r) && <img loading="lazy" alt="" src={media(find(n.r).shots[n.shot].thumb)} />}
                  <small>
                    Round {pad(n.r)} · {roundDate(n)}{' '}
                    {n.r === 15 ? '· Diagnostic' : ''}
                  </small>
                  <h2>{n.title}</h2>
                  <p>{n.summary}</p>
                </button>
              ))}
            </div>
          </article>
        )}
        {page === 'Rounds' && current && (
          <article>
            <div className="step">
              <button onClick={() => read()}>
                <ChevronLeft />
                All rounds
              </button>
              <button onClick={() => read(chapter - 1)} disabled={!chapter}>
                <ChevronLeft />
                Previous
              </button>
              <button onClick={() => read(chapter + 1)} disabled={chapter === chapters.length - 1}>
                Next
                <ChevronRight />
              </button>
            </div>
            <div className="feature">
              {row && (
                <button onClick={() => compare(chapter, current.shot)}>
                  <img src={media(row.shots[current.shot].full)} alt={shots[current.shot]} />
                  <span className="watch">
                    <Columns2 size={16} />
                    Compare this shot
                  </span>
                </button>
              )}
              <div>
                <small>
                  Round {pad(chapter)} · {roundDate(current, true)}
                </small>
                <h1>{current.title}</h1>
                <p>{current.summary}</p>
                <p>{current.story}</p>
                {current.visual && (
                  <p className="score">
                    Visual {current.visual.toFixed(2)} / 10　 Technical {current.technical.toFixed(2)} /
                    10
                  </p>
                )}
                {current.checks && (
                  <div className="stats">
                    <span>Sealed at {current.checks.revision}</span>
                    <span>Blind A/B {current.checks.blind} ({current.checks.order})</span>
                    <span>Audit {current.checks.audit}</span>
                    <span>Executable owner locks {current.checks.locks}</span>
                    {current.checks.details?.map((detail) => <span key={detail}>{detail}</span>)}
                  </div>
                )}
                {row?.stats && (
                  <div className="stats">
                    {Object.entries(row.stats)
                      .filter(([, v]) => v != null)
                      .map(([k, v]) => (
                        <span key={k}>
                          {v.toLocaleString('en-US')} {k}
                        </span>
                      ))}
                  </div>
                )}
              </div>
            </div>
            <Gallery title="From the cutting room" items={row?.extras} enlarge={enlarge} />
            {row && (
              <>
                <h2>Camera views</h2>
                <div className="grid smallgrid">
                  {row.shots.map((s, i) => (
                    <button key={i} onClick={() => compare(chapter, i)}>
                      <img src={media(s.thumb)} alt="" />
                      {shots[i]} <Columns2 size={14} />
                    </button>
                  ))}
                </div>
              </>
            )}
            {!row && <p>This checkout has production notes only for this round.</p>}
            {movies.some((m) => m.r === chapter) && (
              <>
                <h2>Motion tests</h2>
                {movies
                  .filter((m) => m.r === chapter)
                  .map((m) => (
                    <button className="watch" key={m.file} onClick={() => watch(m)}>
                      <Play size={14} />
                      {m.title}
                    </button>
                  ))}
              </>
            )}
            <h2>Related Side Quests</h2>
            <div className="quick">
              {quests.filter((q) => q.rounds.includes(chapter)).map(questCard)}
            </div>
          </article>
        )}
        {page === 'Side Quests' && !quest && (
          <article>
            <small>Behind the scenes</small>
            <h1>Side Quests</h1>
            <p>
              Trace a single detail across rounds, from the shape of a wheel arch to the grain in a night
              exposure.
            </p>
            <div className="quest-grid">{quests.map(questCard)}</div>
          </article>
        )}
        {page === 'Side Quests' && quest && (
          <Quest
            {...{ quest, explore, archive, enlarge, watch }}
            audio={(category) => go('Audio', category)}
          />
        )}
        {page === 'Audio' && <Audio initialGroup={group} tracks={audio} wave={archive.wave} />}
        {page === 'AI Process' && <AIProcess {...{ archive, find, enlarge, read, explore }} sign={latest.sign} />}
        {page === 'Taxonomy' && (
          <Taxonomy
            images={latest.stills}
            selected={taxon}
            navigate={exploreTerm}
            filter={(value) => {
              setTaxon(undefined)
              setGroup(undefined)
              setSearch(value)
            }}
            openGlossary={(term) => go('Glossary', { search: term })}
            {...{ group, search, enlarge, showExample }}
          />
        )}
        {page === 'Glossary' && (
          <Glossary
            images={latest.stills}
            {...{ group, setGroup, search, setSearch, enlarge, showExample, exploreTerm }}
          />
        )}
      </main>
      {dialog && (
        <Modal close={() => open(null)} label={example && 'Message for ' + example}>
          {example ? (
            <Suspense fallback={<p className="glossary-message">Loading message…</p>}>
              <GlossaryMessage term={example} />
            </Suspense>
          ) : dialog.kind === 'film' ? (
            <FilmPlayer movie={dialog.movie} movies={movies} mix={audio.find((t) => t.approved)} />
          ) : (
            <Gallery enlarged items={dialog.items} start={dialog.index} onSelect={dialog.onSelect} />
          )}
        </Modal>
      )}
    </>
  )
}
const root = createRoot(document.querySelector('#root'))
fetch(media('archive.json'))
  .then((r) => r.json())
  .then((archive) => root.render(<App archive={archive} latest={currentAssets(archive.rounds)} />))
  .catch(() => root.render(<p>Archive unavailable. Run npm run media and refresh this page.</p>))
