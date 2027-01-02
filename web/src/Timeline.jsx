import React, { useLayoutEffect, useRef, useState } from 'react'
import { ArrowDown, ArrowUp, ArrowUpRight, ChevronDown, Columns2, Maximize } from 'lucide-react'
import { media, pad, shots } from './story'
import { isScored } from './roundAssets'
import { dateRange, roundDate, tickLabel, timeline } from './roundHighlights'
import './timeline.css'

const last = timeline.at(-1).r

function RoundChart({ active, jump, capacity }) {
  const first = Math.max(0, Math.min(active - Math.floor(capacity / 2), timeline.length - capacity))
  const visible = timeline.slice(first, first + capacity)
  const periods = visible.map((entry) => entry.period).filter(Boolean)
  // Round out the axis to whole hours. Keep each bar on its recorded minute.
  const hour = 3600000
  const origin = Math.floor(Math.min(...periods.map((p) => p.from)) / hour) * hour
  const span = Math.max(...periods.map((p) => p.to)) - origin
  const end = origin + Math.ceil(span / (4 * hour)) * 4 * hour
  const percent = (time) => 100 * time / (end - origin) + '%'

  return (
    <div className="round-chart" role="group" aria-label="Round durations in Sydney time">
      <div className="chart-heading">
        <label>
          Round {pad(active)} <ChevronDown size={14} />
          <select aria-label="Jump to round" value={active} onChange={(event) => jump(+event.target.value)}>
            {timeline.map(({ r, title }) => (
              <option key={r} value={r}>Round {pad(r)} · {title}</option>
            ))}
          </select>
        </label>
        {periods.length > 0 ? (
          <div className="chart-axis">
            <span>{tickLabel(origin)}</span>
            {[1, 2, 3].map((tick) => (
              <span key={tick} style={{ left: tick * 25 + '%' }}>
                {tickLabel(origin + (end - origin) * tick / 4)}
              </span>
            ))}
            <span>{tickLabel(end)}</span>
          </div>
        ) : <span>Times unavailable</span>}
        <span>Elapsed</span>
      </div>
      <div className="chart-grid">
        {visible.map(({ r, title, period }) => (
          <button
            key={r}
            aria-label={'Round ' + pad(r) + ' · ' + title}
            aria-current={active === r ? 'step' : undefined}
            aria-description={period ? period.range + ', ' + period.duration : 'Time unavailable'}
            title={title + (period ? ' · ' + period.range : '')}
            onClick={() => jump(r)}
          >
            <span className="chart-name"><b>{pad(r)}</b><span>{title}</span></span>
            <span className="chart-time">
              {period && (
                <i style={{ left: percent(period.from - origin), width: percent(period.to - period.from) }} />
              )}
            </span>
            <span className="chart-duration">{period?.duration ?? '—'}</span>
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
    let width = rail.clientWidth
    function trackScroll() {
      // A width change reflows the preceding entries. The old scroll offset
      // can now belong to a different round. Let the resize observer realign it.
      if (rail.clientWidth !== width) return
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
      rail.parentElement.style.setProperty('--rail', rail.offsetHeight + 'px')
      setCapacity(rail.clientWidth < 720 || window.innerHeight < 600 ? 3 : 5)
    }
    measure()
    const observer = new ResizeObserver(() => {
      measure()
      if (rail.clientWidth !== width) {
        width = rail.clientWidth
        const selected = Array.from(entries).findIndex((row) => row.hasAttribute('aria-current'))
        if (selected > 0) return jump(selected)
      }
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
    window.addEventListener('resize', measure)
    return () => {
      observer.disconnect()
      window.removeEventListener('scroll', trackScroll)
      window.removeEventListener('resize', measure)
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
          <p>Sydney time, including breaks. ≈ means estimated.</p>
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
                {entry.period && (
                  <div className="round-range">{entry.period.range} · {entry.period.duration}</div>
                )}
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
                  onClick={() => {
                    // Focusing a still near the bottom can scroll the previous
                    // round under the chart. Keep the opened round selected.
                    jump(r)
                    enlarge(images, index)
                  }}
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
