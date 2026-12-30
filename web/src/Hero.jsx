import React, { useEffect, useRef } from 'react'
import { ArrowLeft, ArrowRight, Maximize, Columns2, Aperture } from 'lucide-react'
import { chapters, shots, pad, media } from './story'

export function Strip({ images, active, select }) {
  const ref = useRef()
  useEffect(() => {
    const strip = ref.current,
      tile = strip.children[active]
    if (strip.scrollWidth > strip.clientWidth)
      strip.scrollLeft = tile.offsetLeft - (strip.clientWidth - tile.clientWidth) / 2
  }, [active])
  return (
    <div className="strip" ref={ref}>
      {shots.map((name, i) => (
        <button
          key={name}
          onClick={() => select(i)}
          aria-label={name}
          title={name}
          aria-pressed={active === i}
        >
          <img src={media(images[i].thumb)} alt="" />
          <span>{pad(i + 1)}</span>
        </button>
      ))}
    </div>
  )
}
export const details = [
  'Follow the taxi’s front wing and the steam under the striped awning. Both had to hold up as the door opened.',
  'Look for broken reflections on the kerb and the weight of wet cloth where the trousers meet the boots.',
  'Trace the dark spaces between the glowing glass tubes and the brackets holding them above the street.',
  'Watch the outline of the taxi, from its chrome wing mirrors to the curve of each wheel arch.',
  'Follow the red streaks in the asphalt. They break over the high spots and collect in shallow pools.',
  'Look past the chipped mosaic at the door of 408. The hallway has to make sense from both sides.',
  'Compare the warmth of the lampshade with the light it throws across the carved wood and tea set.',
  'Look for small glints along the stone counter and the brass hardware beneath the overhead light.',
  'Watch the diffused red and green light through the pebbled, wired glass at the end of the hall.',
  'Compare the light from the wet street with the narrow band of warm light inside the doorway.',
]
export default function Hero({ archive, active, select, enlarge, blocked, evolve, find, latest, showProcess }) {
  const step = (d) => select((active + d + 10) % 10)
  useEffect(() => {
    function key(e) {
      if (blocked || e.altKey || e.metaKey || e.ctrlKey) return
      if (e.key === 'ArrowLeft') step(-1)
      if (e.key === 'ArrowRight') step(1)
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  })
  const first = active < 6 ? 0 : 3
  const { visual, technical } = chapters[latest.r]
  const refs = archive.refs.map((s, i) => ({ ...s, title: shots[i] + ' · Generated reference' }))
  return (
    <>
      <section className="hero">
        <img
          key={active}
          className="hero-art"
          src={media(refs[active].full)}
          fetchPriority="high"
          alt={shots[active] + ' reference'}
        />
        <div className="hero-body wrap">
          <div className="hero-caption">
            <small>
              <i />
              Hero Shot {pad(active + 1)} <b>/</b> {active < 6 ? 'Exterior' : 'Interior'}
            </small>
            <h1>{shots[active]}</h1>
            <p>
              Ten AI-generated hero shots guided a one-minute walk through Mong Kok. Each hill-climbing
              round used these references to find and fix details that still looked artificial in
              Blender.
            </p>
            <div className="actions">
              <button className="primary" onClick={() => evolve(first)}>
                Explore evolution <ArrowRight size={18} />
              </button>
              <button className="full-ref" onClick={() => enlarge(refs, active)}>
                <Maximize size={16} /> View full image
              </button>
            </div>
          </div>
          <div className="pager">
            <span>{pad(active + 1)}</span>
            <i>
              <b style={{ width: (active + 1) * 10 + '%' }} />
            </i>
            10
            <button aria-label="Previous hero shot" onClick={() => step(-1)}>
              <ArrowLeft />
            </button>
            <button aria-label="Next hero shot" onClick={() => step(1)}>
              <ArrowRight />
            </button>
          </div>
        </div>
      </section>
      <div className="wrap reference-strip">
        <Strip images={refs} active={active} select={select} />
      </div>
      <article className="wrap process">
        <small>
          <Aperture size={17} />
          The process
        </small>
        <h1>How the hill climb worked</h1>
        <p>
          GPT-6.3-Astra generated six street views and, by Round 03, four apartment interiors. Claude
          Opus wrote the Blender scene in Python. Independent AI reviewers and human close-ups identified
          what still looked artificial. Those observations became the brief for the next round. The aim
          was photographic realism, even when the framing changed.
        </p>
        <button className="origin" onClick={showProcess}>
          Read the original prompts <ArrowRight size={16} />
        </button>
        <div className="grid">
          {[
            [first, 'Build the shot', details[active]],
            [
              8,
              'Inspect the same view',
              'Reviewers checked the Blender render against the reference at full size. In Round 08, stricter judges rescored the same images from 8.78 to 7.73. The work hadn’t changed, but the standard had.',
            ],
            [
              latest.r,
              'Revise and repeat',
              `The builder changed the models, materials and lighting, then rendered again. In Round ${pad(latest.r)} the panel rated visual realism ${visual.toFixed(2)} and technical quality ${technical.toFixed(2)} out of 10. Both had a target of 9.50.`,
            ],
          ].map(([r, title, body]) => (
            <button key={r} onClick={() => evolve(r)} className="chapter">
              <img loading="lazy" src={media(find(r).shots[active].thumb)} alt="" />
              <small>
                Round {pad(r)} <Columns2 size={15} />
              </small>
              <h2>{title}</h2>
              <p>{body}</p>
            </button>
          ))}
        </div>
      </article>
    </>
  )
}
