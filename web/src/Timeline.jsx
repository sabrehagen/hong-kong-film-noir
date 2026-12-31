import React, { useLayoutEffect, useRef, useState } from 'react'
import { ArrowDown, ArrowUp, ArrowUpRight, ChevronDown, Columns2, Maximize } from 'lucide-react'
import { media, pad, shots } from './story'
import { isScored } from './roundAssets'
import { dateRange, roundDate, timeline, tracks } from './roundHighlights'
import './timeline.css'

const last = timeline.at(-1).r

function RoundChart({ active, jump, capacity }) {
  // Keep the playhead centred until the first or last round is in sight.
  const start = Math.max(0, Math.min(active - Math.floor(capacity / 2), timeline.length - capacity))
  const visible = timeline.slice(start, start + capacity)
  const days = []
  for (const entry of visible) {
    if (entry.date !== days.at(-1)?.date) days.push({ date: entry.date, count: 0 })
    days.at(-1).count++
  }
  return (
    <div className="round-chart" role="group" aria-label="Changes by round">
      <div className="chart-labels">
        <label>
          Round {pad(active)} <ChevronDown size={14} />
          <select aria-label="Jump to round" value={active} onChange={(event) => jump(+event.target.value)}>
            {timeline.map(({ r, title }) => (
              <option key={r} value={r}>Round {pad(r)} · {title}</option>
            ))}
          </select>
        </label>
        {tracks.map((track) => <span key={track} data-track={track}>{track}</span>)}
      </div>
      <div className="chart-grid" style={{ '--columns': visible.length }}>
        {days.map(({ date, count }) => (
          <time key={date} dateTime={date} style={{ gridColumn: 'span ' + count }}>
            {roundDate({ date })}
          </time>
        ))}
        {visible.map(({ r, title, changes }) => (
          <button
            key={r}
            type="button"
            aria-label={'Round ' + pad(r) + ' · ' + title}
            aria-current={active === r ? 'step' : undefined}
            aria-description={changes.join(', ')}
            title={'Round ' + pad(r) + ' · ' + title}
            onClick={() => jump(r)}
          >
            <b>{pad(r)}</b>
            {tracks.map((track) => (
              <span key={track} data-track={track}>
                {changes.includes(track) && (
                  <i
                    className={[
                      !timeline[r - 1]?.changes.includes(track) || r === start ? 'begins' : '',
                      !timeline[r + 1]?.changes.includes(track) || r === visible.at(-1).r ? 'ends' : '',
                    ].join(' ')}
                  />
                )}
              </span>
            ))}
          </button>
        ))}
      </div>
    </div>
  )
}

export default function Timeline({ active, onChange, find, read, compare, enlarge }) {
  const [capacity, setCapacity] = useState(3)
  const initial = useRef(active)
  const chart = useRef(null)
  const list = useRef(null)
  function jump(r) {
    const top = list.current.children[r].getBoundingClientRect().top
    window.scrollBy(0, top - chart.current.offsetHeight)
    onChange(r)
  }

  useLayoutEffect(() => {
    const rail = chart.current
    const entries = list.current.children
    function trackScroll() {
      const edge = rail.getBoundingClientRect().bottom
      const line = edge + Math.min(150, Math.max(0, window.innerHeight - edge) / 3)
      let current = 0
      for (const entry of entries) {
        if (entry.getBoundingClientRect().top > line) break
        current++
      }
      onChange(Math.max(0, current - 1))
    }
    // Leave just enough room below the last entry to align it under the chart.
    function measure() {
      rail.parentElement.style.setProperty('--last-height', entries[last].offsetHeight + 'px')
      const width = rail.clientWidth
      setCapacity(width < 640 ? 3 : Math.floor((width - 120) / 40))
    }
    measure()
    const observer = new ResizeObserver(() => {
      measure()
      trackScroll()
    })
    observer.observe(rail)
    observer.observe(entries[last])
    if (initial.current) {
      jump(initial.current)
      // Font loading can change the height of every preceding entry.
      document.fonts.ready.then(() => {
        if (!rail.isConnected || !entries[initial.current].hasAttribute('aria-current')) return
        measure()
        jump(initial.current)
      })
    }
    window.addEventListener('scroll', trackScroll, { passive: true })
    window.addEventListener('resize', trackScroll)
    return () => {
      observer.disconnect()
      window.removeEventListener('scroll', trackScroll)
      window.removeEventListener('resize', trackScroll)
    }
  }, [onChange])

  const images = timeline.flatMap(({ r, shot }) => {
    const still = find(r)?.shots[shot]
    return still ? [{ ...still, r, title: 'Round ' + pad(r) + ' · ' + shots[shot] }] : []
  })
  return (
    <article className="production-timeline">
      <div className="timeline-intro">
        <div>
          <small>{timeline.length} rounds <span>/</span> {dateRange}</small>
          <h1>Timeline</h1>
        </div>
        <button className="origin" onClick={() => jump(last)}>
          Latest round <ArrowDown size={16} />
        </button>
      </div>
      <div className="chart-dock" ref={chart}>
        <RoundChart {...{ active, jump, capacity }} />
      </div>
      <ol ref={list} className="round-log">
        {timeline.map((entry) => {
          const { r, shot, date, title, text, visual, technical } = entry
          const index = images.findIndex((image) => image.r === r)
          const image = images[index]
          const width = image?.source === 'Contact sheet crop' ? 960 : r < 3 ? 1440 : 1920
          return (
            <li key={r} aria-current={r === active ? 'step' : undefined}>
              <div className="round-stamp">
                <span>Round</span>
                <strong>{pad(r)}</strong>
                <time dateTime={date}>{roundDate(entry)}</time>
              </div>
              <div className="round-copy">
                <h2>{title}</h2>
                <p>{text}</p>
                <div className="round-marks" title="Panel scores out of 10">
                  {isScored(entry) ? (
                    <>
                      <span>Visual <b>{visual.toFixed(2)}</b> / 10</span>
                      <span>Technical <b>{technical.toFixed(2)}</b> / 10</span>
                    </>
                  ) : <span>Diagnostic · Unscored</span>}
                </div>
                <div className="round-links">
                  <button onClick={() => read(r)}>Round notes <ArrowUpRight size={15} /></button>
                  {image && (
                    <button onClick={() => compare(r, shot)}>
                      <Columns2 size={15} /> Compare shot
                    </button>
                  )}
                </div>
              </div>
              {image && (
                <button
                  className="round-still"
                  aria-label={'Enlarge ' + image.title}
                  onClick={() => enlarge(images, index)}
                >
                  <img
                    loading={r === active ? 'eager' : 'lazy'}
                    src={media(image.full)}
                    srcSet={media(image.thumb) + ' 460w, ' + media(image.full) + ' ' + width + 'w'}
                    sizes="(max-width: 760px) 100vw, (max-width: 1450px) 40vw, 580px"
                    width={width}
                    height={width * 9 / 16}
                    alt={shots[shot]}
                  />
                  <span>{shots[shot]} <Maximize size={14} /></span>
                </button>
              )}
            </li>
          )
        })}
      </ol>
      <button className="timeline-start" onClick={() => window.scrollTo(0, 0)}>
        Back to start <ArrowUp size={16} />
      </button>
    </article>
  )
}
