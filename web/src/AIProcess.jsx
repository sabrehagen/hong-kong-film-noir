import React, { useRef, useState } from 'react'
import { ArrowDown, ArrowUpRight, ChevronDown, Copy, Maximize } from 'lucide-react'
import { media, pad, quests, shots } from './story'
import { opening, firstViews, starter } from './briefs'
import './ai-process.css'

const repository = 'https://github.com/sabrehagen/hong-kong-film-noir/blob/main/'

function Prompt({ label, text }) {
  return (
    <details>
      <summary>{label} <ChevronDown size={16} /></summary>
      <p>{text}</p>
    </details>
  )
}

function Exchange({ number, when, title, quote, children, views, enlarge }) {
  const [active, select] = useState(0)
  const [label, view, caption] = views[active]
  const frames = Array.isArray(view) ? view : [view]
  return (
    <section className="exchange" aria-labelledby={'exchange-' + number}>
      <div>
        <small><b>{pad(number)}</b> {when}</small>
        <h2 id={'exchange-' + number}>{title}</h2>
        <blockquote>“{quote}”</blockquote>
      </div>
      <figure>
        <div className="process-views" role="group" aria-label={title + ' images'}>
          {views.map(([name], i) => (
            <button key={name} aria-pressed={i === active} onClick={() => select(i)}>
              {name}
            </button>
          ))}
        </div>
        <div className={frames.length > 1 ? 'process-sheet' : 'process-still'}>
          {frames.map((frame, i) => (
            <button
              key={frame.full}
              aria-label={'Enlarge ' + frame.title}
              onClick={() => enlarge(frames, i)}
            >
              <img
                src={media(frames.length > 1 ? frame.thumb : frame.full)}
                alt={frame.title}
                loading="lazy"
              />
              <Maximize size={16} />
            </button>
          ))}
        </div>
        <figcaption aria-live="polite">{label} · {caption}</figcaption>
      </figure>
      <div>{children}</div>
    </section>
  )
}

function StarterBrief({ heading }) {
  const [message, setMessage] = useState('')
  async function copy() {
    try {
      await navigator.clipboard.writeText(starter)
      setMessage('Copied')
    } catch {
      setMessage('Select the text above to copy it.')
    }
  }
  return (
    <div className="starter-brief">
      <small>For your next project</small>
      <h2 ref={heading} tabIndex={-1}>A brief you can reuse</h2>
      <p>
        This template puts the review steps we learned along the way into the opening request.
        Replace the bracketed details with your own.
      </p>
      <div>
        <p>{starter}</p>
        <button className="watch" onClick={copy}><Copy size={15} /> Copy brief</button>
        <span role="status">{message}</span>
      </div>
    </div>
  )
}

export default function AIProcess({ archive, find, enlarge, read, explore, sign }) {
  const brief = useRef()
  function jumpToBrief() {
    brief.current.focus({ preventScroll: true })
    brief.current.scrollIntoView({ block: 'start' })
  }
  const early = (title) => archive.history.find((item) => item.title === title)
  const gold = archive.refs.map((s, i) => ({ ...s, title: 'Gold reference · ' + shots[i] }))
  const frame = (r, i) => ({ ...find(r).shots[i], title: 'Round ' + pad(r) + ' · ' + shots[i] })
  const extra = (r, title) => find(r).extras.find((s) => s.title === title)
  const quest = (id) => explore(quests.find((q) => q.id === id))

  return (
    <article className="ai-process">
      <small>Production log · 23 Dec 2026 – 2 Jan 2027 · UTC</small>
      <h1>AI Process</h1>
      <div className="process-intro">
        <p>
          The first prompt asked for a neon city. The first film convinced its maker to start
          again in Hong Kong. Each exchange opens with the filmmaker’s own words. Switch
          between the images to see how the models responded.
        </p>
        <button className="origin" onClick={jumpToBrief}>
          Jump to the reusable brief <ArrowDown size={16} />
        </button>
      </div>

      <Exchange
        number={1}
        when="23 Dec · 01:03"
        title="Six views before the first render"
        quote="Your goal is to recreate the final render locally on this machine using blender, but change the script to be at night leaving an apartment out into a neon lit city."
        views={[
          ['Concept', early('Original concept'), 'Six images set the route from armchair to street.'],
          ['First film', early('Initial POV'), 'Frames from the first complete minute in Blender.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          The starting point was a{' '}
          <a href="https://github.com/RezAIT00/agent-demos/tree/main/prompts/backyard-pov">
            backyard demo
          </a>. The lead model turned it into a{' '}
          <a href={repository + 'CONTRACT.md'}>production contract</a>. One eye-level camera
          would make the entire 60-second walk at 30 frames a second. No hands or sleeves
          could enter the frame.
        </p>
        <p>
          The filmmaker wanted reference images worth 9/10. The lead model spotted steps
          going the wrong way in GPT-6.3-Astra’s first set. Astra revised the steps and
          matched the door and window from both sides. The lead model approved the new set,
          noting the “shared chipped green wired-glass door” of number 408. The team then
          built and rendered all 1,800 frames.
        </p>
        <Prompt label="The opening prompt" text={opening} />
        <Prompt label="The six original shot descriptions sent to Astra" text={firstViews} />
      </Exchange>

      <Exchange
        number={2}
        when="23 Dec · 05:26"
        title="The street gets an address"
        quote="The street scene lacked authenticity. Can you just get Astra 6.3 on high to recreate a contact sheet for the street scene? We want to re-render it. We want it to look like downtown Hong Kong."
        views={[
          ['Hong Kong', early('Hong Kong concept'), 'The first Hong Kong reference sheet.'],
          ['Pass 1', early('Hong Kong v1 · R1'), 'The first Blender attempt at the new street.'],
          ['Pass 7', early('Hong Kong v1 · R7'), 'Look at the road surface and the density of signs.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          Four minutes later the filmmaker asked to see the sheet before another full render.
          The lead model replied, “I will not start the full re-render until you review and approve
          the contact sheet.”
        </p>
        <p>
          Astra traded the anonymous pink and blue glow for projecting Chinese signs, steel
          trusses and tiled tenements. The team began <em>hill climbing</em>. They rendered the
          same six views, asked Astra what still looked wrong and revised the Blender scene.
          Seven passes later, one more look at the pavement changed the brief again.
        </p>
        <a className="process-link" href={repository + 'docs/references/hk_v1/BLENDER_NOTES.md'}>
          Read the first Hong Kong build notes <ArrowUpRight size={15} />
        </a>
      </Exchange>

      <Exchange
        number={3}
        when="23 Dec · 22:07"
        title="What does a busy street look like?"
        quote="Also the footpath in the last contact sheet looks too smooth."
        views={[
          ['Pavement', gold[1], 'Grey blocks, tactile studs and a drain stamped 渠務署 DSD.'],
          ['Hawkers', gold[4], 'Food carts and queues fill the formerly empty footpath.'],
          ['Taxi', gold[3], 'The front wings carry the mirrors.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          The lead model proposed “rough, uneven, gritty grey Hong Kong concrete interlocking
          street pavers” and named the signs of wear, down to gum and grease. The filmmaker
          had also asked where the street vendors were. Astra’s new brief gave a hawker a
          striped tarp, a queue of customers and a menu with prices.
        </p>
        <p>
          Every view shared a photographic brief. Repeating the taxi and stall descriptions
          kept them recognisable across angles. When a spare mirror appeared on the boot,
          Astra edited that photograph locally, preserving the crowd and rain.
        </p>
        <a className="process-link" href={repository + 'docs/references/hk_v2/PROMPTS.md'}>
          Read all six image prompts and both corrections <ArrowUpRight size={15} />
        </a>
      </Exchange>

      <Exchange
        number={4}
        when="23 Dec · 23:11"
        title="The night the references became Gold"
        quote="Stop the render, you haven't done a good enough job recreating the reference images in the blender scene."
        views={[
          ['Gold sheet', gold.slice(0, 6), 'Open any of the six approved targets.'],
          ['Neon 01', early('Neon v2 · R1'), 'First revision after the stop. Check the doorway and taxi.'],
          ['Neon 12', early('Neon v2 · R12'), 'The final version of this Blender build.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          At 22:37 the filmmaker had approved the render with one change to the restaurant
          name. Thirty-four minutes later, they stopped it, attached the busy Mong Kok sheet
          again and wrote, “the attached contact sheet is the reference”. Gemini Neon was to
          judge the match against a target of 9.5/10.
        </p>
        <p>
          That decision gave “Gold” its meaning here. The six pictures stayed fixed while the
          Blender scene changed. Neon scored the doorway 4.5/10. The first review read
          “Camera too far back behind blurry brown jamb” and “missing hawker steam, rain
          &amp; crowd”. The taxi was side-on when it should have been approaching the door.
        </p>
      </Exchange>

      <Exchange
        number={5}
        when="24 Dec · 01:30"
        title="One restaurant, one sign"
        quote="Why is Jeney Lobster Seafood sign on both sides of the road, it doesn't make sense. The business would only be on one side of the road."
        views={[
          ['Reference', gold[2], 'The original restaurant lettering above the street.'],
          ...(sign ? [
            ['Front', sign.front, 'The green border frames the new name.'],
            ['Reverse', sign.rear, 'The steel back blocks the lettering.'],
          ] : []),
        ]}
        enlarge={enlarge}
      >
        <p>
          The new name was a personal Easter egg. A literal match to the original picture
          would have erased it. The team recorded the exception and made the sign a physical
          object, upright on the far side of the street.
        </p>
        <p>
          Rays cast from the camera checked that nothing covered the lettering. A reverse
          view checked that the letters could never glow through the back. The next reviewer
          could tell an intentional difference from a mistake.
        </p>
        <button className="process-link" onClick={() => quest('sign')}>
          Follow the sign through the rounds <ArrowUpRight size={15} />
        </button>
      </Exchange>

      <Exchange
        number={6}
        when="24 Dec · 12:12–22:35"
        title="A second build tests the first"
        quote="Have a subagent opus 5.6 on xhigh recreate the blender scene from scratch and compare the rankings with the judges to introduce a new point of comparison."
        views={[
          ['Neon 12', early('Neon v2 · R12'), 'The existing build after twelve revisions.'],
          ['Opus 02', extra(2, 'Street contact sheet'), 'The independent build after two revisions.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          A concern about the wet street led to a second opinion from Astra. The filmmaker
          then asked GPT-6.3-Astra, Claude Opus 5.6 and Gemini Neon to judge two things separately.
          Did the picture look real? Could the underlying Blender scene hold up for the whole
          walk? Each had a target of 9.5/10.
        </p>
        <p>
          Opus got two rounds to challenge the existing build. All three judges preferred
          its version. It scored 7.94 for the picture and 9.43 for the build, against Neon’s
          7.39 and 9.25. That won Opus the job of building the next round. Both targets still
          lay ahead.
        </p>
        <button className="process-link" onClick={() => read(2)}>
          Open Round 02 <ArrowUpRight size={15} />
        </button>
      </Exchange>

      <Exchange
        number={7}
        when="25 Dec · 03:49"
        title="Design the room from the street"
        quote="I've reviewed intermediate renders. In the inside scenes the house doesn't look very convincing."
        views={[
          ['Outside', gold[5], 'The entrance and lit window established from the street.'],
          ['Inside', gold[9], 'The same door seen from the hall.'],
          ['Room', gold[6], 'Plum wallpaper, timber panelling and a seated viewpoint.'],
          ['Blender', frame(3, 6), 'Round 03 brought the apartment into the review.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          The filmmaker asked for patterned wallpaper and traditional timber finishes.
          The lead model specified “traditional dark rosewood/teak timber finishes, fretwork
          screens” and sent Astra two exterior pictures to guide the new interior views. The
          green door, window blinds and lamp had to belong to the building already visible
          from across the road. When the kitchen switched sides, an adjoining view guided
          the correction.
        </p>
        <p>
          Four new views brought the review to ten. Watching the walk also brought back the
          blinks and seated knees from the original demo. A complaint about the sound led
          to field recordings and a detective narrating his investigation.
        </p>
        <button className="process-link" onClick={() => quest('voice')}>
          Hear the detective auditions <ArrowUpRight size={15} />
        </button>
      </Exchange>

      <Exchange
        number={8}
        when="25–26 Dec · Rounds 04–08"
        title="The judges take the test"
        quote="Are you able to detect other surfaces that are overly smooth yourself? Or must I tell you these?"
        views={[
          ['Close-ups', extra(8, 'Surface details at 1:1'), 'Open at original size to inspect the surfaces.'],
          ['Round 08', frame(8, 2), 'Look at the colour inside the red neon strokes.'],
          ['Gold', gold[2], 'The target kept more crimson in the lettering.'],
          ['Hide a layer', archive.studies.ribbons.find((s) => s.full.endsWith('lane-clear.webp')), 'Round 27 trial. Asphalt hidden on the left, water hidden on the right.'],
          ['Street vote', frame(27, 4), 'All three voters preferred this street. The road beside the taxi came out too dark.'],
          ['Four checks', archive.studies.balance.find((s) => s.full === 'r27-wet_ground.webp'), 'Round 26, Round 27 and the reference from left to right. Compare the road in the first row with the paving in the second.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          Pavers, a door and a tabletop looked too evenly polished. The team added close-ups
          at original size and a check for missing texture across the scene. Then the filmmaker
          asked whether giving the judges more reasoning time would change their verdict.
        </p>
        <p>
          The team kept Round 08 fixed and repeated the reviews independently at higher
          reasoning settings. The visual mean fell from 8.78 to 7.73 and the technical mean
          from 9.64 to 8.78. Reviewers found washed-out red neon and lost detail in the dark
          hall. The same pictures had exposed a weakness in the review itself.
        </p>
        <p>
          In Round 27 the team traced a patch of yellow to the water above the asphalt.
          Breaking up the reflection won the street vote. Both image checks still failed
          the two views along the road and the view through the open door. The plans
          allowed changes across every picture, so a count of zero changes outside the
          plan told the team very little.
        </p>
        <button className="process-link" onClick={() => quest('balance')}>
          Inspect the wet ground <ArrowUpRight size={15} />
        </button>
        <button className="process-link" onClick={() => quest('review')}>
          See what the scores missed <ArrowUpRight size={15} />
        </button>
      </Exchange>
      <Exchange
        number={9}
        when="30 Dec · 15:28–16:34"
        title="Where the red belongs"
        quote="can you compare the neon sign to round twenty one's version? now it looks like it has a whole lot of red in the sign back behind the characters, and I don't like that. i liked the darker sign from before"
        views={[
          ['Round 21', frame(21, 2), 'Look at the dark gaps between the characters.'],
          ['Light test', archive.studies.shadow.find((s) => s.full.endsWith('neon-key.webp')), 'Original board, then the raised letters with the new light off and on, from left to right.'],
          ['Round 22', frame(22, 2), 'The shadow falls across the wet board below the red strokes.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          A reviewer approved a dark strip along the edge of each character. The filmmaker
          saw the layers in reverse. In the reference the letter itself was red and the
          dark shape fell on the board behind it.
        </p>
        <p>
          Raising the letters and lighting them from above gave them a real shadow.
          It also left too much red on the sign. Once the team darkened the enamel,
          the filmmaker asked for “the littlest bit of red glow” back on the characters.
        </p>
        <button className="process-link" onClick={() => quest('shadow')}>
          Inspect the shadow tests <ArrowUpRight size={15} />
        </button>
      </Exchange>
      <Exchange
        number={10}
        when="31 Dec · 04:22–04:57"
        title="Reading the green line"
        quote="can you run a side test on the Jeney Lobster Seafood text and see if it looks better using neon bulbs, either 1 bulb or 2 bulb composing each character"
        views={[
          ['B and C', archive.studies.english.find((s) => s.full.endsWith('glass-choice.webp')), 'One tube per stroke on the left, two on the right.'],
          ['Doorway test', archive.studies.english.find((s) => s.full.endsWith('glass-doorway.webp')), 'Original and single tube above, double tube and double tube on trays below.'],
          ['Round 23', frame(23, 2), 'The approved green line under 海鮮酒家 in the scored frame.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          The filmmaker wanted to see both options in the street. While the wider views
          were still rendering, the second set of close-ups settled it.
          “the first one is the best, go with that”
        </p>
        <p>
          The first of that pair was B. A check against the original lettering caught
          an 18 mm slip. The team lifted the glass back into place and checked that all
          28 lengths followed the approved drawing.
        </p>
        <button className="process-link" onClick={() => quest('english')}>
          Follow the glass tests <ArrowUpRight size={15} />
        </button>
      </Exchange>
      <Exchange
        number={11}
        when="31 Dec · 06:55–10:30"
        title="A vote on four corners"
        quote="In the next round, can you have the golden dragon sign's green neon lights remodeled to match this reference from the gold hero image? If the judges unanimously vote it better than incorporate it into the scene."
        views={[
          ['The test', archive.studies.dragon.find((s) => s.full.endsWith('dragon-lens.webp')), 'The old rounded border on the left and square loops on the right.'],
          ['Reference', gold[3], 'The corner detail came from the view across the street. Look high on the right.'],
          ['Round 24', frame(24, 4), 'Follow the green border above the taxi on the left.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          The team showed the same two designs to three judges. One saw them in reverse
          order. All three picked the square corners, even at street scale. One judge
          noticed the upper bend came close to 家 in the enlargement.
        </p>
        <button className="process-link" onClick={() => quest('dragon')}>
          Inspect the four corners <ArrowUpRight size={15} />
        </button>
      </Exchange>
      <Exchange
        number={12}
        when="31 Dec · 15:46"
        title="When the filmmaker disagreed"
        quote="The chinese drop shadow work in the last round was a regression to my human eye. R22 was better."
        views={[
          ['Three shadows', archive.studies.shadow.find((s) => s.full.endsWith('neon-throw.webp')), 'Rounds 22, 23 and 24 from left to right. Look under 家.'],
          ['Round 22', frame(22, 2), 'The filmmaker preferred the natural shadow on the wet board.'],
          ['Round 24', frame(24, 2), 'The shorter shadow now has a hard edge.'],
          ['Round 25', frame(25, 2), 'A narrower glow leaves room for the softer shadow under 家.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          The whole view won all three votes. One voter still found the shadow heavy.
          The filmmaker wanted to go back two rounds and try just a little less distance
          between the light and its shadow. In Round 25 the shadow reached 74 mm across
          the board, about 15 mm less than in Round 22.
        </p>
        <button className="process-link" onClick={() => quest('shadow')}>
          Compare the three shadows <ArrowUpRight size={15} />
        </button>
      </Exchange>
      <Exchange
        number={13}
        when="31 Dec · 17:40"
        title="When smoother went too far"
        quote="I feel like the chair arms need more dents like last round, this round they got too smooth. Fix that next round."
        views={[
          ['The first swing', archive.studies.wear.find((s) => s.full.endsWith('arm-finish.webp')), 'Round 23 on the left and Round 24 on the right. Follow the bend.'],
          ['The second try', archive.studies.wear.find((s) => s.full.endsWith('arm-reject.webp')), 'The deep pits in the middle test broke up the highlight.'],
          ['The vote', archive.studies.wear.find((s) => s.full.endsWith('arm-light.webp')), 'Round 24 left, Round 25 right. All three voters preferred the left.'],
          ['Round 25', frame(25, 6), 'The score for the room went up even as it lost the comparison.'],
          ['Two finishes', archive.studies.wear.find((s) => s.full.endsWith('varnish-trial.webp')), 'Medium wear left, subtle wear right. The deeper nicks look like pinholes.'],
          ['Round 26', frame(26, 6), 'Follow the warm line along the chair arm nearest the lamp.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          The team rejected two deeper finishes and kept a few shallow dents in the lacquer.
          The filmmaker wanted signs of use. The voters liked the way light ran in a clean
          line along the older arm. They also weighed the lamp and flowers across the room.
        </p>
        <p>
          In Round 26 the team let a warmer colour show through along the edge.
          The room won two votes to one this time. The drops on the glass and
          the curve of the teapot handle also helped sway the vote.
        </p>
        <button className="process-link" onClick={() => quest('wear')}>
          Inspect both arms <ArrowUpRight size={15} />
        </button>
      </Exchange>
      <Exchange
        number={14}
        when="31 Dec · 20:46–21:03"
        title="How far should a fix go?"
        quote="I think I might have jumped in too soon saying the last two rounds were detrimental, I see they made improvements, but certain previously worked issues now seem overcooked, e.g. the c pillar structure. And the wire around the roof of the car."
        views={[
          ['The roof', archive.studies.roof.find((s) => s.full.endsWith('rail-model.webp')), 'Round 24 carried the bright strip all the way around the roof.'],
          ['The pillar', archive.studies.silver.find((s) => s.full.endsWith('silver-paint.webp')), 'From left to right, Round 24, revised metal, then revised paint.'],
          ['Round 25', frame(25, 3), 'The pillar is smoother. The trim around the roof stayed as it was.'],
          ['Roof trials', archive.studies.roof.find((s) => s.full.endsWith('flange-paint.webp')), 'Round 22, Round 25, a low lip, a narrow bead and the reference from left to right.'],
          ['Round 26', frame(26, 3), 'Follow the dark line over the doors. The silver post kept its shape.'],
          ['Mirror trials', archive.studies.mirrors.find((s) => s.full.endsWith('mirror-rims.webp')), 'Chrome on the left and satin on the right. The team kept satin only along the ridge.'],
          ['Round 27', frame(27, 3), 'The deeper wing mirror sits on the same foot. The roof lip and silver pillar are unchanged.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          At first the filmmaker thought the last two rounds had made the film worse.
          Looking again, they narrowed the criticism to details they had directed closely.
          Earlier versions looked more natural. The team proposed showing subtle, medium
          and strong changes side by side. In Round 26 they tried two new roof edges
          against the old ones. The lower lip won in the workshop. It follows the side
          windows and leaves the front and rear glass clear. The filmmaker’s verdict is still open.
        </p>
        <p>
          The filmmaker wanted Round 25 to finish, then raised the aim to a perfect ten.
          The release test stayed at 9.50 on both scores. Round 27 tried a similar
          comparison on the wing mirror. A satin rim looked like white plastic, so
          the team kept just a hairline of it. That was a workshop decision.
        </p>
        <p>
          The three judges gave the pictures 9.425 and the build 9.683. Two voted
          to release. The team kept the work and held the film.
        </p>
        <button className="process-link" onClick={() => quest('mirrors')}>
          Look along the mirror rim <ArrowUpRight size={15} />
        </button>
        <button className="process-link" onClick={() => quest('silver')}>
          Follow the silver paint tests <ArrowUpRight size={15} />
        </button>
        <button className="process-link" onClick={() => quest('roof')}>
          Compare the roof edges <ArrowUpRight size={15} />
        </button>
      </Exchange>
      <Exchange
        number={15}
        when="2 Jan · 04:06–05:28"
        title="What makes a boot look small?"
        quote="The shoes are too small still and look too rounded not like actual shoes"
        views={[
          ['Round 27', frame(27, 1), 'The highlight curves across a broad toe.'],
          ['Six fittings', archive.studies.trail.find((s) => s.full.endsWith('last-six.webp')), 'From left, Round 27, three sizes, the middle size with lower hems and the reference.'],
          ['Round 28', frame(28, 1), 'Look at the amount of lacing that shows on the right foot.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          A longer sole helped. The trouble was how much of it you could see. During
          the fitting the filmmaker asked for the fabric to fall across the arch.
          The modeller kept the middle size and brought the right hem forward over
          100 pixels of shoe. The ankle stayed hidden and the toe still looked longer.
        </p>
        <button className="process-link" onClick={() => quest('trail')}>
          Compare the fittings <ArrowUpRight size={15} />
        </button>
      </Exchange>
      <Exchange
        number={16}
        when="2 Jan · 05:58"
        title="One note, two different results"
        quote="The wing mirror stalks and backs on the car should be chromed and not too shiny, only the base where it meets the car should be black. The Chinese characters on the seafood sign were positioned better in round 22."
        views={[
          ['Four versions', archive.studies.lettering.at(-1), 'Left to right, Round 22, Round 27, Round 28 and the reference. Look above and below the green line.'],
          ['Six finishes', archive.studies.mirrors.find((s) => s.full.endsWith('stem-six.webp')), 'Round 27, six trials and the reference. The team chose the second from the right.'],
          ['Doorway', frame(28, 9), 'The new mirror sits just below the windscreen.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          The lettering matched Round 22 in both views. The mirror test measured how
          much of the stalk went black. Almost none did. But two voters looking at
          the car saw pale grey plastic. The doorway lost by two votes to one.
          The finish went back for another pass.
        </p>
        <button className="process-link" onClick={() => quest('lettering')}>
          Check the letter height <ArrowUpRight size={15} />
        </button>
        <button className="process-link" onClick={() => quest('mirrors')}>
          Compare the finishes <ArrowUpRight size={15} />
        </button>
      </Exchange>
      <Exchange
        number={17}
        when="2 Jan · 06:27"
        title="A pause in the middle of a step"
        quote="The motion of the movement as the pov rotates around the kitchenette is too sharp at the end, it kind of snaps"
        views={[
          ['Movement test', archive.studies.turn.find((s) => s.full.endsWith('glide-late.webp')), 'Old path above, revised path below. Follow the kettle from left to right.'],
          ['Speed', archive.studies.turn.find((s) => s.full.endsWith('glide-curve.webp')), 'At top right the red line stops and rises again. The new green line slows gradually.'],
          ['Worktop', archive.studies.turn.find((s) => s.full.endsWith('glide-bench.webp')), 'Round 27 left, Round 28 right. Look at the small flecks in the stone.'],
        ]}
        enlarge={enlarge}
      >
        <p>
          Holding the gaze made a crisp still. It also made the turn stop and
          restart. The revised camera passes through the same mark without stopping.
          The kitchen passed its colour check, but the stone lost fine detail.
          All three judges pointed to walking blur. Astra cautioned that it might
          explain only part of the loss. The comparison failed and has no waiver.
        </p>
        <button className="process-link" onClick={() => quest('turn')}>
          Follow the turn <ArrowUpRight size={15} />
        </button>
      </Exchange>
      <StarterBrief heading={brief} />
    </article>
  )
}
