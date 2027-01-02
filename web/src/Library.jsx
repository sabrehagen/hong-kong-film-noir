import React, { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import {
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  Play,
  X,
  AudioLines,
  ZoomIn,
  ZoomOut,
} from 'lucide-react'
import { shots, pad, media, releases } from './story'
import './studies.css'

export function Modal({ close, label, children }) {
  const ref = useRef()
  // Close before React detaches the dialog so the browser restores keyboard focus.
  useLayoutEffect(() => {
    const dialog = ref.current
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return (
    <dialog
      aria-label={label}
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close()
      }}
    >
      <div>
        <button className="close" aria-label="Close" onClick={close}>
          <X />
        </button>
        {children}
      </div>
    </dialog>
  )
}
// The published edition lightens large sheets and links each to its source.
function Original({ item }) {
  if (!item.original) return null
  const label = item.original.endsWith('.jpg') ? 'Original JPEG' : 'Lossless original'
  return (
    <a className="original" href={item.original} target="_blank" rel="noreferrer" aria-label={label}>
      <span>{label}</span> <ArrowUpRight size={16} />
    </a>
  )
}
export function Gallery({ items, title, enlarge, enlarged, start = 0, onSelect }) {
  const [index, set] = useState(start)
  const [native, zoom] = useState(false)
  function step(dir) {
    const next = (index + dir + items.length) % items.length
    set(next)
    onSelect?.(next)
    zoom(false)
  }
  useEffect(() => {
    if (!enlarged) return
    function key(e) {
      if (e.key === 'ArrowLeft') step(-1)
      if (e.key === 'ArrowRight') step(1)
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  })
  if (!items?.length) return null
  if (enlarged)
    return (
      <div className="lightbox">
        <div key={index} className={native ? 'native' : ''}>
          <img src={media(items[index].full)} alt={items[index].caption || items[index].title} onClick={() => zoom(!native)} />
        </div>
        <footer>
          <button onClick={() => step(-1)} aria-label="Previous image">
            <ChevronLeft />
          </button>
          <span>{index + 1} / {items.length}　{items[index].title}</span>
          <button aria-label="Next image" onClick={() => step(1)}>
            <ChevronRight />
          </button>
          <button aria-label="Toggle original size" onClick={() => zoom(!native)}>
            {native ? <ZoomOut /> : <ZoomIn />}
          </button>
          <Original item={items[index]} />
        </footer>
      </div>
    )
  return (
    <>
      <h2>{title}</h2>
      <div className="grid smallgrid">
        {items.map((s, i) => (
          <button key={s.full} onClick={() => enlarge(items, i)}>
            <img loading="lazy" src={media(s.thumb)} alt="" />
            {s.title} <ZoomIn size={14} />
          </button>
        ))}
      </div>
    </>
  )
}

function StudyViewer({ items, enlarge }) {
  const [index, select] = useState(0)
  const item = items[index]
  const step = (n) => select((index + n + items.length) % items.length)
  return (
    <figure className="study-viewer">
      <button
        className="study-image"
        onClick={() => enlarge(items, index, select)}
        aria-label={'Enlarge ' + item.title}
      >
        <img src={media(item.full)} alt={item.title} />
        <ZoomIn size={20} />
      </button>
      <figcaption>
        <div className="study-controls">
          <small>{item.recording ? 'Recording' : 'Study'} · {pad(index + 1)} / {pad(items.length)}</small>
          {items.length > 1 && (
            <>
              <button aria-label="Previous study" onClick={() => step(-1)}><ChevronLeft /></button>
              <button aria-label="Next study" onClick={() => step(1)}><ChevronRight /></button>
            </>
          )}
        </div>
        <div aria-live="polite">
          <h2>{item.title}</h2>
          <p>{item.caption}</p>
        </div>
        {item.audio && <audio key={item.audio} aria-label={item.title} controls preload="metadata" src={media(item.audio)} />}
        {item.recording && !item.audio && <p className="audio-note">Playback is available in the full archive.</p>}
        {items.length > 1 && (
          <div className="study-strip" role="group" aria-label="Choose a study">
            {items.map((s, i) => (
              <button
                key={s.full}
                aria-pressed={index === i}
                aria-label={s.title}
                title={s.title}
                onClick={() => select(i)}
              >
                <img src={media(s.thumb)} alt="" />
                <span>{pad(i + 1)}</span>
              </button>
            ))}
          </div>
        )}
        <a href={media(item.full)} target="_blank" rel="noreferrer">
          {item.recording ? 'Open waveform' : 'Open full size'} <ArrowUpRight size={16} />
        </a>
        <Original item={item} />
      </figcaption>
    </figure>
  )
}

export function Quest({ quest, explore, archive, enlarge, watch, audio }) {
  const { id, title, category, text, study } = quest
  const images = archive.studies[id]
  const featured = new Set(images?.map((s) => s.full))
  const match = {
    tests: /CPU|Colour|stride/,
    cloth: /Surface/,
    optics: /Optics/,
  }[id]
  const extras = match
    ? archive.rounds.flatMap((row) =>
        row.extras
          .filter((e) => !featured.has(e.full) && match.test(e.title))
          .map((e) => ({ ...e, title: 'R' + pad(row.r) + ' · ' + e.title })),
      )
    : []
  return (
    <article>
      <div className="step">
        <button onClick={() => explore()}>
          <ChevronLeft />
          All Side Quests
        </button>
      </div>
      <small>{category}</small>
      <h1>{title}</h1>
      <p>{text}</p>
      {images && <StudyViewer key={id} items={images} enlarge={enlarge} />}
      {study && (
        <>
          <h2>Round {pad(study.round)} study</h2>
          <p>{study.text}</p>
        </>
      )}
      {id === 'voice' && (
        <button className="primary" onClick={() => audio('ElevenLabs')}>
          <AudioLines />
          Listen to the takes
        </button>
      )}
      {id === 'field' && (
        <button className="primary" onClick={() => audio('Field recordings')}>
          <AudioLines />
          Hear the recordings
        </button>
      )}
      {id === 'motion' && (
        <div className="clips">
          {archive.movies.map((m) => (
            <button key={m.file} className="watch" onClick={() => watch(m)}>
              <Play size={14} />R{pad(m.r)} · {m.title}
            </button>
          ))}
          <a href={releases + '/tag/v0.10-walking-motion-cut7-reference'} target="_blank" rel="noreferrer">
            Cut 7 motion study <ArrowUpRight size={16} />
          </a>
          <a href={releases} target="_blank" rel="noreferrer">
            All published tests <ArrowUpRight size={16} />
          </a>
        </div>
      )}
      {id === 'gold' && (
        <>
          <h2>From the first walk to Mong Kok</h2>
          <p>
            The first 1,800 frames showed an anonymous neon city. Seven rounds of Hong Kong studies added
            a canopy of signs and dirt in the road. The team then generated a more specific set of
            targets, with grey concrete pavers, black trail boots, fender mirrors and hawkers under
            striped tarps.
          </p>
          <p>
            During twelve Neon rounds the builders corrected the sign, added ripples, lost some wet
            reflections and brought them back. In Round 10 they reduced the scene from 20,990 objects to
            2,327. The final Neon build became the benchmark for a fresh start in Opus Round 00.
          </p>
          <Gallery title="Other early studies and Neon builds" items={archive.history.filter((s) => !featured.has(s.full))} enlarge={enlarge} />
          <Gallery
            title="The ten references"
            items={archive.refs.map((s, i) => ({ ...s, title: shots[i] }))}
            enlarge={enlarge}
          />
        </>
      )}
      {extras.length > 0 && (
        <details className="study-archive">
          <summary>More production studies ({extras.length})</summary>
          <Gallery title="From the archive" items={extras} enlarge={enlarge} />
        </details>
      )}
    </article>
  )
}

function Wave({ peaks }) {
  if (!peaks) return <AudioLines />
  return (
    <svg className="wave" viewBox="0 0 160 70" preserveAspectRatio="none" aria-hidden="true">
      {peaks.map((h, i) => (
        <path
          key={i}
          d={'M' + (2 * i + 1) + ' ' + (35 - h) + 'v' + 2 * h}
          stroke="currentColor"
          strokeWidth="1.15"
        />
      ))}
    </svg>
  )
}

export function Audio({ tracks, wave, initialGroup }) {
  const first = tracks.find((t) => t.group === initialGroup) ?? tracks[0]
  const [track, setTrack] = useState(first)
  const [group, filter] = useState(first?.group)
  const player = useRef()
  const [error, setError] = useState(false)
  function choose(t) {
    const a = player.current
    const time = a.currentTime
    setError(false)
    if (track !== t) {
      // Commit the new URL before playing, while we still have the user gesture.
      flushSync(() => setTrack(t))
      if (t.group === 'Mixes' && track.group === 'Mixes' && time < 60) a.currentTime = time
    }
    a.play().catch((err) => {
      if (err.name !== 'AbortError') setError(true)
    })
  }
  return (
    <article>
      <small>Sound archive</small>
      <h1>Voice & sound</h1>
      <p>
        The detective needed to sound tired and matter-of-fact. The team chose Stern 2 after listening to
        the line “Everybody on this block”. Hear the other auditions, compare the stereo mixes or isolate
        the street recordings.
      </p>
      {!track ? (
        <p>
          This checkout contains the production notes only. The audio masters and auditions are local to
          the production workspace.
        </p>
      ) : (
        <>
          <div className="deck">
            {track.approved ? <Wave peaks={wave} /> : <AudioLines size={42} color="var(--red)" />}
            <div>
              <small>
                {track.group}
                {track.approved ? ' · Approved' : ''}
              </small>
              <h2>{track.title}</h2>
            </div>
            <audio
              ref={player}
              preload="metadata"
              controls
              src={media(track.file)}
              onError={() => setError(true)}
            />
          </div>
          {error && (
            <p role="alert">
              This browser couldn’t play the recording.{' '}
              <a href={media(track.file)}>Open the original audio</a>
            </p>
          )}
          <div className="tabs">
            {[...new Set(tracks.map((t) => t.group))].map((g) => (
              <button aria-pressed={group === g} key={g} onClick={() => filter(g)}>
                {g}
              </button>
            ))}
          </div>
          {group === 'Mixes' && <p>Switch mixes to hear the same moment in another take.</p>}
          <div className="tracks">
            {tracks
              .filter((t) => t.group === group)
              .map((t) => (
                <button key={t.file} aria-pressed={track === t} onClick={() => choose(t)}>
                  {track === t ? <AudioLines /> : <Play size={17} />}
                  {t.title}
                  {t.approved && <small>Approved</small>}
                </button>
              ))}
          </div>
        </>
      )}
    </article>
  )
}

export function FilmPlayer({ movie, movies, mix }) {
  const [clip, set] = useState(movie || movies[0])
  const video = useRef(),
    sound = useRef()
  const [error, fail] = useState(false)
  const scored = clip?.title === 'Full film' && !!mix
  function sync() {
    const v = video.current,
      a = sound.current
    if (!v || !a) return
    if (Math.abs(a.currentTime - v.currentTime) > 0.12) a.currentTime = v.currentTime
    a.muted = v.muted
    a.volume = v.volume
    a.playbackRate = v.playbackRate
    if (!v.paused && !v.seeking && v.readyState >= 3 && a.paused)
      a.play().catch((e) => {
        if (e.name !== 'AbortError') fail(true)
      })
  }
  function hush() {
    sound.current?.pause()
  }
  return (
    <div className="movie">
      <small>Screening room · Motion proofs</small>
      {clip && (
        <>
          <video
            ref={video}
            key={clip.file}
            src={media(clip.file)}
            controls
            autoPlay
            playsInline
            onError={() => fail(true)}
            onPlaying={sync}
            onPause={hush}
            onSeeking={hush}
            onWaiting={hush}
            onSeeked={sync}
            onTimeUpdate={sync}
            onVolumeChange={sync}
            onRateChange={sync}
          />
          {scored && (
            <audio key={clip.file} ref={sound} src={media(mix.file)} onError={() => fail(true)} />
          )}
          <p>
            Round {pad(clip.r)} · {clip.title}{' '}
            {scored ? ' · Paired with the approved Stern 2 mix' : ' · Silent motion study'}
          </p>
          {error && (
            <p>
              Playback unavailable. <a href={media(clip.file)}>Open the original proof</a>
            </p>
          )}
          <div className="clips">
            {movies.map((m) => (
              <button
                key={m.file}
                aria-pressed={m === clip}
                onClick={() => {
                  fail(false)
                  set(m)
                }}
              >
                R{pad(m.r)} · {m.title}
              </button>
            ))}
          </div>
        </>
      )}
      <a href={releases} target="_blank" rel="noreferrer">
        Browse published films and previews <ArrowUpRight size={15} />
      </a>
    </div>
  )
}
