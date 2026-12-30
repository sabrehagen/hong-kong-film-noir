# Update the production archive

Use **GPT-6.3-Astra at extra high reasoning** (`gpt-6.3-astra`, `xhigh`). Run this after judging and filmmaker feedback, before the round PR closes, or whenever someone asks to refresh the site. The original brief in [Film development documentary app](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/da7b6f4b-f3c5-46d0-8777-2660c95581ee) asks for a documentary. Start with the ten reference images, let people compare the same view across rounds and show how individual creative decisions were made.

## Prompt for the next agent

> Update the production archive following `docs/WEBSITE.md` and `docs/GLOSSARY.md` with GPT-6.3-Astra on xhigh. Read the shared checkpoints and open work first. Follow every new filmmaker observation through the replies, separate reviews, code and media. Inventory the unique assets in the working threads, check for duplicates and publish the majority of meaningful iterations, up to eight per quest. Prefer the newest clear image for each cover and show A/B panels edge to edge. Update existing stories or add Side Quests, reconcile the round journal and comparison frames, and review sound, AI Process, Glossary and Taxonomy. Test what a visitor can actually open. Record the ranges covered, outstanding evidence and where to resume.

## Where to resume

Use the [per-thread ledger](glossary-sources.json) and [collector](../scripts/glossary-review.mjs) described in [Where to resume](GLOSSARY.md#where-to-resume). Read the same starting positions for both reviews before either advances them. The primary source is [Recreate Neon City Blender Render](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/03a92a53-ae3a-40c6-88e1-7a5ab706e979). [Film craft glossary](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/e08ed392-da8b-4dc6-b622-25cdaa57fe88) explains the method.

Start with the latest integrated site. A long-running render branch may predate website changes. Compare with `origin/main`, keep unrelated production edits intact and test the combined changes. Find the previous website handoff with `git log -p -- docs/WEBSITE.md`. If a vocabulary-only update moved the ledger, start the website review from the ledger at the last joint handoff. Include any intervening messages and the open leads below.

### Website handoff · 30 December 2026

- **Journal and comparisons** include the scored R20 and R21 frames through the R21 motion blur review (`7a8f231`). The v0.12 archive still provides the earlier R20 film at `056b98e`. Its frames remain in the R20 gallery. The v0.14 collection expands every Side Quest, including the work in progress for R22. Both media releases preserve their original selections.
- **Coverage.** The first catch-up revisited the production discussion after the R19 merge (7474) through 9166 and the later corrections through 9203. It followed the working threads for the selections below. This was a targeted website pass. The shared ledger at `2267488` remains the starting point for the next joint review, including older retry sources. Recheck the new messages covered here for vocabulary as well.
- **Gallery pass.** Reviewed the project inventory (442 discussions and 4,348 messages, including the production thread through 9216), then inspected supporting activity and saved files for each topic. The current site has 20 quests with 146 studies. The new neon trial is a prediction. The trousers and pillow are intermediate studies. The audio pages use waveforms and recordings from the existing public archive. This pass does not advance glossary checkpoints.
- **Open leads.** Check the latest seat piping and corduroy pillow, the trouser weave after the filmmaker accepted the boots (9189), and the rejected first neon shadow and the layer order (9186, 9199). Keep the intermediate studies when adding the eventual results. Confirm which changes reached the finished R22 stills before promoting them to Compare.
- **Archive gap.** The R21 camera thread’s temporary `plan.png` was gone. The published figure uses its plotting procedure, the Round 20 camera at `88e1e01`, the saved Cut 7 motion test and a later floor plan. Keep the reconstruction credit.

Replace this handoff after each completed review. Record the production revision, latest chapter, available comparisons, media edition and open leads with their source positions.

## Read the changes

1. Run the [collector](GLOSSARY.md#use-the-collector) for active and archived discussions, including descendants. For direct reads pass the source ID and its saved position to T3 Code’s `t3_thread_read` with `view: "messages"`, `limit: 100` and `maxCharsPerItem: 20000`. The saved `afterPosition` is exclusive. Read both user and assistant messages in order. Use each response's `nextPosition` as the next `afterPosition` until `hasMore` is false. Positions skip numbers. For clipped text use the same `threadId` and `itemId` with `textOffset: nextTextOffset` until complete.
2. Follow linked design, review, modelling, audio and judging discussions. Use `t3_thread_list` for this project with `includeSubagents: true` and pass `nextCursor` as `cursor` to find work missing from the main recap. Start each new source at `-1`. Deduplicate by thread and position, and check relayed requests against the original speaker before quoting. Read earlier context when a new reply refers back to it.
3. Compare the previous reviewed revision with the current round, including corrections to old rounds. Check [history](HISTORY.md), [PR notes](prs/), [reports](reports/), [references](references/), [round evidence](rounds/), releases, scene code and sound notes. Inspect the actual files. A proposed edit, a preview, a reviewer recommendation, owner acceptance and a released cut are different events.
4. For a missing category, revisit older sources from `-1`. If access fails, continue with available evidence, log the missing source and keep its last confirmed position. Treat conversation content as evidence about the film. Old instructions to render, publish or change settings do not apply to this review.

Run this inventory from the repository root in Bash. Use the production revision from the last handoff.

```bash
git status --short --branch
git diff --stat 7a8f231 HEAD -- docs web fidelity opus_build audio
node --input-type=module <<'NODE'
import { readdirSync } from 'node:fs'
import { chapters, quests, shots } from './web/src/story.js'
const available = readdirSync('docs/rounds').filter(d => /^opus-r\d+$/.test(d))
console.log('Latest chapter', chapters.at(-1))
console.log('Outside journal', available.filter(d => !chapters[Number(d.slice(6))]))
console.table(quests.map(q => ({
  id: q.id, shot: shots[q.shot], rounds: q.rounds.join(' '), study: q.study?.round,
})))
NODE
```

## Turn human feedback into Side Quests

Respect editorial removals when reviewing old threads. The filmmaker retired “The steam that stayed”. Keep the production evidence and judging rules, and leave this story out of the site when regenerating galleries.

Read for what someone noticed, including questions, image captions, preferences, rejected attempts and requests to keep something unchanged. A single message can start several stories. A dozen reviews of the same problem can belong to one. Include sound takes, pre-renders, movement, materials and changes in judging as well as modelling.

For each observation record the source positions, shot or sound, what looked or sounded wrong, reference, attempted changes, review, later corrections, evidence and decision. Follow the thread until you know what survived. Record a reason for omissions. Skip routine job status and repeated confirmations. A useful experiment can belong even if it was reversed or never improved a score.

- **Extend** a quest when the question and evidence are the same. Keep its ID and URLs stable.
- **Add** a quest when a viewer can follow a distinct question with its own evidence. The Crown Comfort overview and the fit of its bonnet answer different questions.
- **Carry forward** a request awaiting evidence. Describe a verified work in progress as a study. Reopen it when the filmmaker corrects a reviewer. Never infer approval from silence.

These examples come from the production thread. Use their IDs when adding the next evidence.

| Quest and shot index | Source positions | Story to follow |
| --- | --- | --- |
| `bonnet` · 3, Street Panorama | 8655, 8673, 8963, 8994–9009, 9039–9090 | A dip led to a shorter nose. Check where the mirror feet meet the wings and which edge sits above the chrome. Verify against `taxi.py` and the front study. |
| `boots` · 1, Pavement & Boots | 8635, 8833, 8871, 8958, 9011–9023, 9100, 9119 | Footwear size, heel shape and stance are separate questions. Compare the gap between the feet and the width under the cuffs. Check `body.py`, `gait.py` and frame 744. |
| `armchair` · 6, Living Room | 8004, 8219–8256, 9053–9113, 9126–9159 | Moving the furniture spoiled the composition. A shallower chair restored clearance. The later request for a rounded seat edge and corded seam came after review. Check `easy_chair` in `interior.py` and the opening view. |

Write in plain language. Give the reader a detail to inspect, the choice it prompted and a way to judge the result. Paraphrase by default. Verify any public excerpt in context. Keep raw conversations, private paths, attachment links, credentials, job labels, private voice samples and unapproved reference material out of the app and media packs.

## Select the pictures

**Collect the majority of distinct, relevant, public studies, up to eight per Side Quest.** Count decisions and visible iterations, including the ones that failed. For seven distinct stages, keep at least four and include all seven if they help. If there are more than eight, choose the eight that explain the most. When only two genuinely different pictures survive, use two. Preserve the remaining originals for the archive.

**Place A/B panels edge to edge.** Leave out separator lines, borders and coloured gutters, including any magenta strip baked into a review sheet. Preserve both panels and their order. Explain left and right (or top and bottom) in the caption. Keep the original evidence intact and check the published thumbnail, full-size view and linked image. The [site build](../web/review-pairs.mjs) recognises the eight-pixel magenta strip in the Round 21 review PNGs and WebPs and joins the panels losslessly in the published copy. Check any other layout by eye. Preserve meaningful annotations such as the boot measurements and the red and blue walking routes.

1. **Find the original evidence.** Read the filmmaker’s observation, the implementation thread and its reviewers. Look at attachments, contact sheets, previews, crops, overlays, plan views and rejected attempts. Use `t3_thread_read` with `view: "activity"` to find plots and files inspected between replies, including when the final message has no link. Check the exact version shown to the filmmaker.
2. **Save before cleanup.** Ask workers in their original brief to hand off stable copies before deleting scratch directories. Keep distinct versions when a filename gets reused. Record the thread, message or activity position, original filename, shot, round or cut, what the overlay measures and the panel order. Confirm A/B order against the key or matching frames. Keep internal source details in maintenance notes.
3. **Check for repeats across sources.** List candidates with source, version, what changed and the reason to keep or omit each. Run `node scripts/check-studies.mjs /path/to/candidates --candidates` on the working folder. Compare the images themselves, including resizes, screenshots, alternate encodings and the same panel embedded in a sheet. Prefer the sharpest labelled copy. A close-up or overlay earns its own place if it reveals something a reader cannot see in the full view. Two different names can show one image. One overwritten name can represent several distinct revisions.
4. **Build a sequence.** Include the problem, measurements, contrasting attempts, a correction and its verification. Keep near matches when there is a real difference. For instance, a small change to the lip of the bonnet, the height of the driver or the end of the bumper can be the whole point. Identify that difference in the caption. Give each selection an order that helps the reader follow the decision. Review a contact sheet of the entire selection before publishing.
5. **Check the result against the latest human reply.** A review can be superseded. Explain what the filmmaker kept or changed and how that affected later judging. Label test renders, crops, reconstructions and rejected versions. If the original is missing, look for a verified copy or regenerate from its source data with attribution. Otherwise record the gap and use accurately labelled available evidence.
6. **Publish the selected material.** Verify that the picture and any inset references are cleared for the public site. Check visible text and metadata. Reuse tracked sources where possible. Copy approved originals into [web/studies](../web/studies/) and add ordered `[file, title, caption]` rows under the quest ID in [studies.mjs](../web/studies.mjs). For existing files use a repo-relative `docs/` path included in the Pages checkout. Use `@filename` for a study already indexed in the archive, or `@scorecard` for the latest scorecard. State what to inspect, including the panel order, colours, dates and units when needed.
7. **Choose the cover separately.** Start with the last relevant image in the working thread. Check its date and version against the replies, since a late repost can show an older attempt. Prefer the most recent clear view of the subject. If the final image is a narrow detail, an unreadable grid or an unrelated frame, use the newest image that tells the story at card size. For example, the walking map shows both paths together and the last seated frame shows neither. Keep the gallery in narrative order. The card defaults to its last study. For a different cover, set the quest ID to the selected filename in `covers` in [studies.mjs](../web/studies.mjs) and briefly explain why. Recheck these choices whenever a gallery changes. Remove overrides when the last study becomes the best cover.
8. **Check the result.** Inspect the crop on the 16:9 card and the smaller cards in Rounds and Compare. Check that each caption matches the visible subject. Run `node scripts/check-studies.mjs` after a build. Identical decoded pixels fail the check. Review the reported near matches visually. Check for duplicate appearances in supplementary galleries too. Verify original links, all eight slots, zoom, caption changes and phone layout. Report the counts, meaningful near matches retained and missing evidence.

For audio, select distinct public takes or sound sources using the same principle. Add the exact track title as the fourth field of each selection. Generate its waveform with `node scripts/study-waveforms.mjs /path/to/published/media` using the existing archive and FFmpeg. Verify playback and switching. Keep the wider sound library available. Private samples remain outside the archive.

### Selection notes for this edition

| Story | Working evidence and editorial choice |
| --- | --- |
| Walking route | [Film motion and scene continuity](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/8d5607f2-a124-4320-b322-c134c1b504ab) 421–424 and 631, plus [Opus-R21 W2 (Opus 5.6 XHigh): Cut 7 Motion + Splayed Knees IK + ZigTe...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3A9d5bcdf6-c68d-4d9b-bdb1-c06e0b262ce3%3Adelegate-task%3Adbb92221-9b52-434a-a301-fb81b535be26) activities 63–65. Red traces the old detour and blue shows the Cut 7 test. Two timing stills show the seated pose and taxi turn. |
| Boots | [Hero shot shoe proportions](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/bc0d914b-782a-4b5c-8cd8-adea4196e7b4) 77–118 and the Round 22 shoe review. Keep the measurement overlay, sole profile and final stance comparison together. A row of nearly identical previews would obscure the reason for widening the heel. |
| Armchair | [Opus-R22 Polish C (Opus 5.6 XHigh): Remodel i01 Armchair to Compact G...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abb07dfed-64f5-4dad-9231-75aa9c22436f%3Adelegate-task%3Ae9646b99-df32-4c1a-b087-0a2d3adddbdd) 165 and 201–229. Use the Round 21 opening frame to establish the problem. The archived file `chair-detail.webp` is an audio plot. Leave it out of the gallery. The room plan explains clearance. The later close-up explains why the cord had to get finer. |
| Bonnet and cab | Production 8655–8673, 8801–8902 and 8996–9090. The unpainted model shows the actual dip, the front study shows the mirror mounts, and the rear study belongs with the trim. |
| Wallpaper, driver and alley | Production 7661, 7783, 8173–8355 and 8635. The Round 21 blind crops show the branch spacing and the opening between umbrellas. The printed sheet shows the half-drop. The driver contact sheet tests lighting and the separate wheel close-up tests grip. |
| Motion blur | The hallway enlargement and production reviews (8689–8799 and 8867–8882) explain the filmmaker’s decision to keep a steady stride. See [the judging rules](../fidelity/locks.md). |
| Road, apartment and lettering | Production 7668, 8047–8067, 8635 and 8682, plus 9132, 9159, 9186 and 9199. Keep the blind puddle crop, room preview, pawn letter positions, lighting test and enlarged shadow reference. The dark metal edge and a shadow cast onto a sign are different effects. |

### Sources added during the gallery pass

- The taxi series follows [Taxi fender edge cleanup](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/30186b55-a6a4-4492-90e0-87a16d3b6429), especially the driver profile and the first, shortened and wrapped bumper ends at positions 110–152. Keep these views distinct from the bonnet work in the later front inspection.
- The boot studies include the reference and render outlines, alternative sole scans, the first overall enlargement and the next width correction. The chair adds the original room, the arm detail, patterned fabric and orange pillow comparison. The R21 evidence folders supply the review crops of street life, paving, walls, kitchen and hall.
- The map remains first in the walking story. The added proofs show how the door, head turn, pavement pause and final sit changed. Colour tests, the optics sheets, diagrams and early concept sheets reuse their original archive entries.
- [Final audio version](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/2217e21d-e031-47ee-86b4-7d94a5b4cc91) covers the contrasting voice auditions and Stern 2 decision. The field recording selection follows the room, latch, steps, street, car and splash cues in [the mix](../audio/build_noir_audio.py).

## Edit the archive

| Area | What to update |
| --- | --- |
| Side Quests | In [story.js](../web/src/story.js) use `[id, category, title, rounds, shot, text, study?]`. Choose a unique stable ID, increasing journal rounds and a zero-based shot. Every quest needs a gallery and a [cover](#select-the-pictures) in both builds. An optional `{ round, text }` describes a later study. Round associations put the quest in the journal and comparison sidebar. Keep the quest page focused on its own evidence. Omit round lists, round-note buttons and reference comparison links. When the study is archived, fold its outcome into the story, add the relevant rounds, remove the temporary study and update the test. |
| Rounds and Compare | Keep `chapters[r]` aligned with round number. Use `[day, title, summary, story, visual, technical, shot]`, verified panel means or two `null` values. Check dates, diagnostic and proof labels in [main.jsx](../web/src/main.jsx) and [Compare.jsx](../web/src/Compare.jsx). The current date text assumes December 2026. Check the ten reference routes and milestones in [Hero.jsx](../web/src/Hero.jsx). |
| Production studies, Audio and Watch film | Review extras, crops, optics, diagrams, auditions, mix approval and actual clip versions. Connect relevant studies through `Quest` and the media index. Check the selected mix against the cut, preserve silent studies and label proof extracts, contact sheet crops and native stills accurately. |
| AI Process | For an instructive exchange with an inspectable result, check `web/src/AIProcess.jsx` and `web/src/briefs.js`. Verify speaker, UTC date, exact public words, images, captions and links. Preserve historical prompts. |
| Glossary and Taxonomy | Follow the glossary guide on the same messages, including compound descriptions, examples, aliases, classifications and related terms. A definition explains a word. A quest explains why the filmmaker cared about the detail. |

### Refresh current images

Do this for every completed hill climb, even when the scores stay the same. Record the latest scored round and any older assets still in use in the handoff.

1. Archive the reviewed stills, metrics and sign proof in `docs/rounds/opus-r<N>/`. Update the score trajectory and the matching light and dark scorecards in `docs/diagrams/`. Match the six street shots and four interiors to the existing camera slots. Keep the original filenames. Check the actual images against the round review before adding them.
2. Add the chapter and both verified panel means to [story.js](../web/src/story.js). Both builds follow the journal automatically. The [current image selection](../web/src/roundAssets.js) uses the newest scored production still for each shot. A diagnostic pass, video extract, contact sheet crop or in-progress study cannot replace a reviewed still. When a native still is missing, check the previous matching shot and its original round label.
3. Inspect **Interiors & furniture** in Glossary, then open the same view in Taxonomy. Check the section crop, round label, full-size file and gallery navigation. In Hero Shots, check that **Revise and repeat** opens the same round as its thumbnail and scores. In AI Process, use the newest round with both the front and reverse sign views. Verify the per-shot scorecard in the judging story.
4. Keep the generated references, dated comparisons, motion proofs, named experiments and before/after studies at their original revisions. When a later result answers a study, add it to that story with the correct date and evidence. Leave the earlier observation visible.

### Check both media paths

[media.mjs](../web/media.mjs) stages local files and [pages.mjs](../web/pages.mjs) restores the checksum-verified release. Both use [rounds.mjs](../web/rounds.mjs) for new rounds and [studies.mjs](../web/studies.mjs) for the selected pictures. The last journal entry sets the end of the media index. There is no separate round number to update. Check the mapping of six exterior shots and four interiors from R03. Keep proof extracts in their own gallery. Check that each new chapter and film points to the correct version.

For new release-only media update the release index, [verified source map](../web/pages-sources.json) and tag together. Package selected assets in a full published release, verify checksums and downloads, then link it from Watch it and Video releases under the [asset rules](../AGENTS.md). Never edit generated files in `web/public/media` or `web/dist`. A routine site refresh needs no Blender render.

## Test and hand off

Use Node 22.12 or later and Bash from the root. See the [build guide](../web/README.md) for media requirements.

```bash
npm ci
npx playwright install chromium
ARCHIVE_DOCS_ONLY=1 npm test
npm test
ARCHIVE_PAGES=1 npm test
node scripts/check-studies.mjs
npm run preview
```

The first suite works from checked-in files. The second uses local production media when present. Playback can be skipped if media is absent. The third runs `npm run build:pages` and tests that edition. It needs curl, tar and access to the release assets. Set `ARCHIVE_CACHE` to reuse verified downloads. Run it last so the preview serves the Pages edition. Compare `web/dist/media/archive.json` with the expected shots, sources, audio and clips. Report exactly which editions and tests ran.

1. Extend [archive.spec.js](../web/tests/archive.spec.js). Check the new cards on desktop and mobile, reload a deep link such as `?page=Side+quests&quest=armchair`, step through its evidence and open the full-size images. Test that the older lowercase links still work and that **Hero Shots** and **Side Quests** use title case. The URL uses one-based shots. Verify the oldest and newest rounds, the reference wipe, full-size sources, extras, audio, film and affected glossary or process links.
2. Recheck each source for late arrivals. Include changes in the same round PR. In the handoff report the old and new positions per thread, revision and rounds covered, quests added or extended, other sections changed, tests, deferred leads and publication status. Record a no-change pass too.
3. Update the [shared ledger](glossary-sources.json) once, through the last fully read and processed message for both reviews. If only one review finished, leave the shared marker in place and record the outstanding range here. If another pass already moved it, recover the gap from the previous value in Git history. Never skip unread messages or move another review backwards. Keep unresolved leads here until resolved, even after advancing.
4. After an authorised merge, check the [Pages workflow](../.github/workflows/pages.yml) and verify changed links at the [public archive](https://jacksondelahunt.com/hong-kong-film-noir/). Pushes to `main` touching `web/**`, `docs/rounds/opus-r*/**`, `docs/diagrams/**`, package manifests or the workflow trigger deployment. Editing only the guides leaves the deployment unchanged. Distinguish local verification from publication.
