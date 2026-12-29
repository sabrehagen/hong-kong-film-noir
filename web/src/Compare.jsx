import React, { useState, useEffect, useRef } from 'react'
import {
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronsLeftRight,
  Columns2,
  Square,
  Maximize,
  Minimize,
  Minus,
  Plus,
  Play,
  Pause,
  ScanLine,
  Image,
} from 'lucide-react'
import { shots, pad, media } from './story'
import { Strip } from './Hero'

export default function Compare({
  rounds,
  find,
  shot,
  setShot,
  pair,
  setPair,
  mode,
  setMode,
  refs,
  blocked,
  enlarge,
}) {
  const [playing, play] = useState(false)
  const [wipe, setWipe] = useState(50)
  const [large, expand] = useState(false)
  const [zoom, scale] = useState(1)
  const [offset, move] = useState([0, 0])
  const drag = useRef(null)
  const board = useRef(null)
  const ticks = useRef(null)
  useEffect(() => {
    const track = ticks.current
    const active = track.querySelector('[aria-pressed="true"]')
    if (active && track.scrollWidth > track.clientWidth)
      track.scrollLeft = active.offsetLeft - (track.clientWidth - active.clientWidth) / 2
  }, [pair, shot, large])
  const valid = rounds.filter((row) => row.shots[shot]).map((row) => row.r)
  const single = mode === 'Single',
    split = mode === 'Split'
  const images = pair.map((r) =>
    r === -1 ? { ...refs[shot], source: 'Generated reference' } : find(r).shots[shot],
  )
  function change(i, r) {
    play(false)
    if (r !== undefined) setPair(pair.map((n, j) => (i === j ? r : n)))
  }
  function step(i, d) {
    change(i, valid[valid.indexOf(pair[i]) + d])
  }
  function chooseShot(i) {
    setPair(pair.map((r, j) => (r === -1 || find(r).shots[i] ? r : j === 0 ? -1 : 3)))
    setShot(i)
    reset()
  }
  function reset() {
    scale(1)
    move([0, 0])
  }
  function zoomTo(n) {
    scale(n)
    move(offset.map((v) => Math.max((1 - n) * 50, Math.min((n - 1) * 50, v))))
  }
  useEffect(() => {
    if (!playing || blocked) return
    const timer = setTimeout(() => {
      const next = valid[valid.indexOf(pair[1]) + 1]
      setPair([pair[0], next ?? valid[0]])
      if (next === valid.at(-1)) play(false)
    }, 1250)
    return () => clearTimeout(timer)
  }, [playing, blocked, pair, shot])
  useEffect(() => {
    const key = (e) => {
      if (
        blocked ||
        ['SELECT', 'INPUT'].includes(e.target.tagName) ||
        e.altKey ||
        e.ctrlKey ||
        e.metaKey
      )
        return
      if (e.key === 'Escape') expand(false)
      if (['ArrowLeft', 'ArrowRight'].includes(e.key)) {
        e.preventDefault()
        step(e.shiftKey && !single ? 0 : 1, e.key === 'ArrowLeft' ? -1 : 1)
      }
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  })
  useEffect(() => {
    if (!large) return
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = ''
    }
  }, [large])
  function pointer(e) {
    const { left, width, height } = board.current.getBoundingClientRect()
    if (drag.current === 'wipe') setWipe(Math.min(100, Math.max(0, (100 * (e.clientX - left)) / width)))
    else if (drag.current) {
      const { x, y, start } = drag.current,
        max = 50 * (zoom - 1)
      move(
        [
          (((e.clientX - x) * 100) / width) * (split ? 2 : 1),
          (((e.clientY - y) * 100) / height) * (split ? 2 : 1),
        ].map((delta, i) => Math.max(-max, Math.min(max, start[i] + delta))),
      )
    }
  }
  function begin(e) {
    if (e.target.closest('.tool,.selector')) return
    if (!single && !split && (zoom === 1 || e.target.closest('.divider'))) drag.current = 'wipe'
    else if (zoom > 1) drag.current = { x: e.clientX, y: e.clientY, start: offset }
    else return
    e.currentTarget.setPointerCapture(e.pointerId)
    pointer(e)
  }
  const preview =
    find(pair[1]).shots.length === 10
      ? find(pair[1]).shots
      : [...find(pair[1]).shots, ...find(3).shots.slice(6)]
  return (
    <div className={'studio' + (large ? ' expanded' : '')}>
      <div className="studio-heading">
        <label className="shot-select">
          <small>Shot {pad(shot + 1)}</small>
          <h1>{shots[shot]}</h1>
          <ChevronDown size={17} />
          <select aria-label="Select shot" value={shot} onChange={(e) => chooseShot(+e.target.value)}>
            {shots.map((s, i) => (
              <option value={i} key={s}>
                {s}
              </option>
            ))}
          </select>
        </label>
        <div className="modes">
          {[
            ['Wipe', ScanLine],
            ['Split', Columns2],
            ['Single', Square],
          ].map(([name, Icon]) => (
            <button key={name} onClick={() => setMode(name)} aria-pressed={name === mode}>
              <Icon size={15} />
              {name}
            </button>
          ))}
        </div>
      </div>
      <div
        className={'board ' + mode + (zoom > 1 ? ' zoomed' : '')}
        ref={board}
        style={{ '--wipe': wipe + '%' }}
        onPointerDown={begin}
        onPointerMove={pointer}
        onLostPointerCapture={() => (drag.current = null)}
      >
        {images.map((s, i) =>
          single && i === 0 ? null : (
            <div key={i} className={'layer side' + i}>
              <img
                draggable={false}
                src={media(s.full)}
                alt={shots[shot] + ' · ' + (pair[i] < 0 ? 'Reference' : 'Round ' + pair[i])}
                style={{
                  transform: 'translate(' + offset[0] + '%,' + offset[1] + '%) scale(' + zoom + ')',
                }}
              />
            </div>
          ),
        )}
        {mode === 'Wipe' && (
          <div className="divider" style={{ left: wipe + '%' }}>
            <span>
              <ChevronsLeftRight size={22} />
            </span>
            <input
              aria-label="Wipe position"
              type="range"
              min="0"
              max="100"
              value={wipe}
              onChange={(e) => setWipe(+e.target.value)}
            />
          </div>
        )}
        {pair.map((r, i) =>
          single && i === 0 ? null : (
            <div key={i} className={'selector side' + i}>
              <button
                aria-label={'Previous round ' + 'AB'[i]}
                disabled={valid.indexOf(r) <= 0}
                onClick={() => step(i, -1)}
              >
                <ChevronLeft size={16} />
              </button>
              <label>
                <b className="letter">{'AB'[i]}</b>
                {r === -1 ? 'Reference' : 'Round ' + pad(r)}
                <ChevronDown size={14} />
                <select
                  value={r}
                  aria-label={'Version ' + 'AB'[i]}
                  onChange={(e) => change(i, +e.target.value)}
                >
                  {!i && <option value={-1}>Hero reference</option>}
                  {valid.map((n) => (
                    <option key={n} value={n}>
                      Round {pad(n)}
                      {n === 20 ? ' · 480p proof' : ''}
                    </option>
                  ))}
                </select>
              </label>
              <button
                aria-label={'Next round ' + 'AB'[i]}
                disabled={r === valid.at(-1)}
                onClick={() => step(i, 1)}
              >
                <ChevronRight size={16} />
              </button>
            </div>
          ),
        )}
        <div className="tool">
          <button aria-label="Zoom out" disabled={zoom === 1} onClick={() => zoomTo(zoom - 0.5)}>
            <Minus size={15} />
          </button>
          <button aria-label="Reset zoom" onClick={reset}>
            {zoom === 1 ? 'Fit' : zoom + '×'}
          </button>
          <button aria-label="Zoom in" disabled={zoom >= 6} onClick={() => zoomTo(zoom + 0.5)}>
            <Plus size={15} />
          </button>
          <button aria-label={large ? 'Exit fullscreen' : 'Fullscreen'} onClick={() => expand(!large)}>
            {large ? <Minimize size={17} /> : <Maximize size={17} />}
          </button>
        </div>
      </div>
      <div className="timeline">
        <button
          title={playing ? 'Pause' : 'Play rounds'}
          aria-label={playing ? 'Pause' : 'Play rounds'}
          onClick={() => play(!playing)}
        >
          {playing ? <Pause size={15} /> : <Play fill="currentColor" size={14} />}
        </button>
        <div ref={ticks} className="ticks">
          {valid.map((n) => (
            <button
              key={n}
              aria-label={'Show Round ' + n}
              aria-pressed={n === pair[1]}
              title={'Round ' + pad(n) + ' · Shift-click to set A'}
              className={pair[1] === n ? 'side1' : !single && pair[0] === n ? 'side0' : ''}
              onClick={(e) => change(e.shiftKey && !single ? 0 : 1, n)}
            >
              {pad(n)}
            </button>
          ))}
        </div>
      </div>
      {!large && (
        <>
          <Strip images={preview} active={shot} select={chooseShot} />
          <div className="source-line">
            {images.map((s, i) =>
              single && !i ? null : (
                <button
                  className={'side' + i}
                  key={i}
                  title="Inspect original image"
                  onClick={() =>
                    enlarge(
                      images.map((image, j) => ({
                        ...image,
                        title:
                          shots[shot] +
                          ' · ' +
                          (pair[j] === -1 ? 'Hero reference' : 'Round ' + pad(pair[j])),
                      })),
                      i,
                    )
                  }
                >
                  {'AB'[i]} · {s.source}
                  {s.frame ? ' · F' + String(s.frame).padStart(4, '0') : ''}
                  <Maximize size={12} />
                </button>
              ),
            )}
          </div>
          <div className="hints">
            {shot > 5 ? 'Apartment views start at Round 03. ' : ''}
            {!single && (
              <button onClick={() => change(0, pair[0] === -1 ? 4 : -1)}>
                <Image size={14} />
                {pair[0] === -1 ? 'Set A to Round 04' : 'Pin hero reference'}
              </button>
            )}
            <span>← → Step B {!single && ' · Shift + ← → Step A'}</span>
          </div>
        </>
      )}
    </div>
  )
}
