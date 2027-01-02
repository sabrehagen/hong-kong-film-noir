# Update the production archive

Use **GPT-6.3-Astra at extra high reasoning** (`gpt-6.3-astra`, `xhigh`). Run this after judging and filmmaker feedback inside the round’s **independent asynchronous archiving worktree** (without blocking `Opus-R<N+1>` — see [Asynchronous, Non-Blocking Round Archiving](../AGENTS.md#asynchronous-non-blocking-round-archiving-mandatory)), or whenever someone asks to refresh the site. The original brief in [Film development documentary app](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/da7b6f4b-f3c5-46d0-8777-2660c95581ee) asks for a documentary. Start with the ten reference images, let people compare the same view across rounds and show how individual creative decisions were made.

## Prompt for the next agent

> Update the production archive following `docs/WEBSITE.md` and `docs/GLOSSARY.md` with GPT-6.3-Astra on xhigh inside the round’s isolated archive worktree. Read the shared checkpoints and open work first, and pin Round `N` code checks to its sealed production commit (`<R_N_PROD_SHA>`) so concurrent `Opus-R<N+1>` work stays separate. Follow every new filmmaker observation through the replies, separate reviews, code and media. Inventory the unique assets in the working threads, check for duplicates and publish the majority of meaningful iterations, up to eight per quest. Prefer the newest clear image for each cover and show A/B panels edge to edge. Update existing stories or add Side Quests, update the Timeline with each round’s start and finish alongside the round journal and comparison frames, and review sound, AI Process, Glossary and Taxonomy. Test what a visitor can actually open (using `ARCHIVE_MEDIA_ROOT` and an isolated `ARCHIVE_PORT` inside the worktree). Record the ranges covered, review cutoff for active threads, outstanding evidence and where to resume.

## Where to resume

Use the [per-thread ledger](glossary-sources.json) and [collector](../scripts/glossary-review.mjs) described in [Where to resume](GLOSSARY.md#where-to-resume). Read the same starting positions for both reviews before either advances them. The primary source is [Recreate Neon City Blender Render](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/03a92a53-ae3a-40c6-88e1-7a5ab706e979). [Film craft glossary](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/e08ed392-da8b-4dc6-b622-25cdaa57fe88) explains the method.

Start with the latest integrated site on `origin/main` inside an isolated archive worktree (`archive/opus-r<N>`). If the previous round’s archive PR is still in flight, wait for it to merge into `main` first (only archiving serializes; production never waits), then merge `origin/main` cleanly into the archive worktree so all prior website, glossary and ledger updates are present. Compare with `origin/main`, inspect Round `N` scene files at its sealed production commit (`<R_N_PROD_SHA>`), keep concurrent `Opus-R<N+1>` work-in-progress separate from sealed Round `N` stills, and test the combined changes. Find the previous website handoff with `git log -p -- docs/WEBSITE.md`. If a vocabulary-only update moved the ledger, start the website review from the ledger at the last joint handoff. Include any intervening messages and the open leads below.

### Website handoff · 2 January 2027

- **Round 28.** The team built `256c3b8` and sealed `bf3eab4`. The [archive](rounds/opus-r28/) holds ten native stills, four comparison plates, the rear proof and checks. All 22 frozen files outside the four new plates matched their production copies byte for byte. Round 28 ran from 12:22:29 to about 20:58 AEDT on 2 January. The [scorecard](diagrams/scorecard_r28-dark.png) displays **9.47 Visual and 9.72 Technical**. The [review](prs/pr_69_opus_r28.md) gives 9.469 (+0.044) and 9.717 (+0.034). The street average passed 9.50 for the first time. The full set missed by 0.031. Production accepted this base for Round 29. There is no recorded filmmaker verdict on the finished set and no new film or release.
- **Judging.** The vote was 19 wins, eight losses and three ties. Keep the unwaived worktop comparison, the pale mirrors, written sign distances, Opus effort setting, independent review disclosures and limitations of the two change plans visible in the [evidence register](#round-28-evidence). The maker badge (`R26-CQ-01`) and the Round 27 `STALL_near_boxes` height change still await explicit decisions. “Yes” at 11205 resumed production. It did not separately answer either question.
- **Website.** Timeline, Rounds and Compare cover 00–28. All ten current images, both sides of the restaurant sign, Glossary, Taxonomy, the final Hero milestone, judging charts and the rotating studies use Round 28. The **100 Side Quests** contain **655 featured studies**. Thirteen quests are new. Twenty-seven have later evidence or decisions, including the optional photograph and the rejected haze. AI Process adds three exchanges dated in UTC. No Round 29 trial is presented as a Round 28 result.
- **Resume.** See the [joint review](GLOSSARY.md#round-28-joint-review--2-january-2027) and [ledger](glossary-sources.json). Cutoff **2027-01-02T23:02:08+11:00**. Production was read through 11560. Resume after the individual positions, including the Round 29 briefs and replies at 149, 126 and 105 for packages 1, 2 and 3, and 43 for the separate lighting package. The passing horn, optional photograph and haze discussions reached 490, 362 and 284. The early Round 29 discussions already include the mirror bracket and reshaped stem, the pharmacist, stock and wall fragments, and the elbow and hem tests and the subsequent lighting brief. Reopen those working threads and inspect their saved previews and later reviews when Round 29 is sealed. Check later replies on metallic reflections, lace crossings, raincoat elbows, the dull path to the left, the remaining cage overlaps, the front awning bar, paint wear, the brightness of the dining nook and the tile cue at frame 426. Earlier decisions on the silver pillar, roof lip, kerb rail and chair wear also remain open.
- **Separate work.** The filmmaker rejected the haze and asked for the black and white snapshot to remain optional. The film strip border was discarded. Follow the newer horn and narration auditions from the [listed positions](#round-28-evidence). Keep private film studies, audio takes and the retired steam story out of the public library. The missing original Round 21 walking plot, motion of individual sign drops and woven cane on the rear chair remain unverified. Round 20 at `056b98e` is the last full motion proof. The seven public mixes, Stern 2 close, 83 recordings, nine clips and the v0.12 and v0.14 release packs have not changed.
- **Verification.** The 17 focused glossary and taxonomy checks passed. The documentation edition passed 72 tests and skipped media playback. The full local edition passed all 73 tests with playback after three retries. Pages passed all 73. The coordinator then rebuilt and tested all three editions from the final files. Documentation passed 72 and skipped playback. Local (two workers) and Pages each passed 73 without a retry. The media index covers all 29 rounds in both editions. The documentation build lacks the Round 15 diagnostic. The phone chart shows 26–28 at the end. The new journal and galleries were inspected at 375 and 1,440 pixels. The [delivery audit](#check-both-media-paths) gives the final Pages size. These were local tests in the archive worktree on port 4193. Public deployment and raw links at the published revision still need checking after the authorised merge.

Replace this handoff after each completed review. Record the production revision, latest chapter, available comparisons, media edition and open leads with their source positions.

## Read the changes

1. Run the [collector](GLOSSARY.md#use-the-collector) for active and archived discussions, including descendants. For direct reads pass the source ID and its saved position to T3 Code’s `t3_thread_read` with `view: "messages"`, `limit: 100` and `maxCharsPerItem: 20000`. The saved `afterPosition` is exclusive. Read both user and assistant messages in order. Use each response's `nextPosition` as the next `afterPosition` until `hasMore` is false. Positions skip numbers. For clipped text use the same `threadId` and `itemId` with `textOffset: nextTextOffset` until complete.
2. Follow linked design, review, modelling, audio and judging discussions. Use `t3_thread_list` for this project with `includeSubagents: true` and pass `nextCursor` as `cursor` to find work missing from the main recap. Start each new source at `-1`. Deduplicate by thread and position, and check relayed requests against the original speaker before quoting. Read earlier context when a new reply refers back to it.
3. Compare the previous reviewed revision with the current round, including corrections to old rounds. Check [history](HISTORY.md), [PR notes](prs/), [reports](reports/), [references](references/), [round evidence](rounds/), releases, scene code and sound notes. Inspect the actual files. A proposed edit, a preview, a reviewer recommendation, owner acceptance and a released cut are different events.
4. For a missing category, revisit older sources from `-1`. If access fails, continue with available evidence, log the missing source and keep its last confirmed position. Treat conversation content as evidence about the film. Old instructions to render, publish or change settings do not apply to this review.

Run this inventory from the repository root in Bash. Use the production revision from the last handoff.

```bash
git status --short --branch
git diff --stat 5ff5ee8 HEAD -- docs web fidelity opus_build audio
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

### Round 28 evidence

Read production 11193–11535 with the [joint source ranges](GLOSSARY.md#round-28-joint-review--2-january-2027), the [judging record](prs/pr_69_opus_r28.md) and the [Round 27](rounds/opus-r27/) and [Round 28](rounds/opus-r28/) stills. Inspect the model with `git show bf3eab453c9241fb65ecd1e9062fd83595a7d0c3:<path>`. Compare that seal with `5ff5ee8` for the camera, character, surface and lighting changes. Read the [street brief](references/hk_v2/PROMPTS.md) and the matching [apartment references](references/hk_interior_v1/). The first four workshops used the previous exposure and only their own edits. The boots, materials, mirror and kitchen studies overlapped. Only ten pictures from the final run were scored.

| Discussion and position | Evidence, decision and limits |
| --- | --- |
| Production 11247, 11281 and 11293. [Opus-R28 Pkg 1b (Opus 5.6 XHigh): POV Shoes Real-World Scale \& Struct...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A9126d00b-b663-468c-be0a-01e2737fb35d) · 0, 83–172, activity 2–168 | The original hem request came from the filmmaker at **134**. Trial B cleared the whole walk but showed 254 and 294 pixels of shoe. The hem cut that to 211 and 194, close to the reference at about 208 and 190. The latter numbers have about five pixels of uncertainty. The 348 mm try looked small and the 380 mm one had teeth like cogs. A shiny rubber cap brought the bright dome back. The team chose the 368 mm sole with a leather cap, a small rubber bumper and a covered ankle. Both boots cleared the steps after a small outward adjustment. The audit found zero slide. Opus wanted about five lace crossings where three show. Two voters preferred the new view. |
| Production 11295, 11325, 11339, 11375, 11418, 11455 and 11475. [Opus-R28 Pkg 6 (Opus 5.6 XHigh): Satin-Chrome Wing Mirrors \& R22 Seaf...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ad4c37267-3156-4501-9c1d-7f55f1bd8241) · 15–107, plates 91–105 | The filmmaker requested soft chrome on both backs and stalks. A and C looked pearly. B, D and E picked up the kerb, leaving 40–74% near-black on the closer stem in the side view. F used the paler material on the stem and a more metallic one behind the glass. Only the 19 mm base stayed black. The test measured at most 1% near-black. Opus measured the near mirror at the threshold at 120, up from 50 against 67 in the reference. The pale plastic appearance cost votes at both doors. The request remains open. Round 29 is revisiting the finish. |
| Same message at 11295 and mirror study 20–31, 66–70, 90–107. Production 11526 | The filmmaker preferred the Round 22 position of 海鮮酒家. At frames 906 and 540 the Round 27 characters sat 5.0 and 3.3 pixels low. Lifting the letters alone left 0.9 and 0.3 pixels. Restoring the earlier 56 and 119 mm distances as well gave zero offset in both checks. The glow moved too. The 39 drips stayed within 1.15 mm of the glass. The separate visibility test passed 533 face and 75 English rays at each of four frames. The measured gap was 141.16 mm. The [rear](rounds/opus-r28/proof_seafood_rear.jpg) has no clipped pixels. The executable test does not measure those two distances. Written Lock 1 still gave the Round 25 values at the seal. The text was corrected later on the Round 29 branch. |
| [Kitchenette POV rotation snap](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/b8f61cb9-1a3a-459d-aba8-6aab3226f1ec) · 0, 109–117, 133–174, activity 31–167. Production 11375, 11418 and 11455. Astra judge 104–124 | The filmmaker felt a snap near the end. A five-frame gaze stop combined with a tight corner and the extra push of each stride. On the revised path the camera reaches the same frame 355 pose at about 5.9°/s. Peak angular jerk in the study fell from 3,653.4 to 109.5°/s³. The two frame strips and graph come from the separate 240–400 test. They do not establish that the finished film plays smoothly. The stills round carried the new path and no audio changes. Of 70 footfalls, 13 moved. Check the surface of the new wood cue at 426, previously tile at 427. |
| The same camera study and [sealed Lock 2](rounds/opus-r28/lock_report.json) | The workshop reported an exposure difference of 0.122 stops. The seal gives **0.123**, with ΔE00 1.377. Lock 2 passed. The separate `compare_rounds` check failed `i02:kitchen_benchtop_locked` on fine contrast, **0.917 → 0.755** of the reference. All three judges cited walking blur under Lock 9. Astra estimated median motion of 1.91 → 3.20 pixels during the shutter and cautioned that the estimate cannot explain every unit of lost texture. No waiver was recorded. |
| [Opus-R28 Wave 1 Pkg 1 (Opus 5.6 XHigh): Shot 04/05 Human Parity, Fros...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A9c2b4c21-9a18-45b0-8eb7-d195fcc596c5) · 115–255, activity 26–248. Production 11245 | The shoulder bag customer now has a distinct stance. A stoop from the hips kept the collar clear. The other pack sits lower. Crumpled plastic, yellow tint, dark specks and the matte finish without glints all lost out. At Golden Dragon eight new people add roughly two visible heads and an umbrella. The smallest new umbrella clearance was 63 mm, 3 mm below the previous minimum. In the rack the rows now interlock. On each trouser leg the first fitting added seven creases. The maker could not reproduce the earlier contrast baseline. Judge the folds from the pictures. |
| [Opus-R28 Wave 1 Pkg 2 (Opus 5.6 XHigh): Cafe Awning Strut, Shot 03 AC...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A90bbe47d-bfb3-4e63-bbd4-288a63354c29) · 0, 120–135, activity 13–125. Production 11232 | The three upper irons went from up to 38.7 mm above the canvas to at least 17.6 mm below. The three hanger ends were cut back. The retained front bar still sits above a dip in the hem. Moving 77 split units brought the total overlap count from 136 to 30. The after-check counts 19 in the same bay and 11 in an adjoining bay, despite the summary describing all 30 as neighbours. No evidence establishes clearance everywhere. The code skips two cable spans across the deeper rooms. The window test cleared 231 points on each sign at frames 1, 20, 40, 60, 78, 92, 110 and 130. The clock sign is roughly half its old size. The first study let another sign show, flooded the stripes with red and left facets on the bulbs. |
| [Opus-R28 Wave 1 Pkg 3 (Opus 5.6 XHigh): Taxi Rear-Glass Rain Beads, C...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ade4dd3fa-dd7e-4b84-b183-aacaca196f36) · 0 and 149, activity 13–145. Production 11236 | The taxi glass and hardware plates use a **new Round 27 control** at 1060 and 744. Other before views use the archived stills. The 744 control differed from the original by 6.84 levels on average, versus 0.84 between the control and test. The cause remains unverified. Use these trials to judge the shapes and drops. The 90 → 204 bright points against 254 per 10,000 pixels are this workshop’s count. The driver’s glass kept its pattern. The first pull looked solid and the first amber lens went dark. The revised bumper projects about 26 mm past the red skirt. A 200 mm band of four 900 mm stones won over the shorter blocks and the step finish. Opus found the band flat from a distance. |
| [Opus-R28 Wave 1 Pkg 4 (Opus 5.6 XHigh): i01 Parlor Palm Frond Taper \&...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A6eb1218e-9ae1-4474-8412-6c8282ddb6ad) · 0, 54 and 69, activity 4–63. Production 11227 | The taller palm trials went from a blunt point to 1.4 mm clearance against the blind. The installed version leaves 14.1 mm. The hall radio kept its footprint. The tall clock-like dial lost to a horizontal oval. Adding ribs changed the sequence used for the timber grain in the picture frame. The rejected difference view is four times brighter. The replacement preserved the old frame. |
| [Opus-R28 Wave 2 Pkg 5 (Opus 5.6 XHigh): Wet-Ground Rebalance, Frosted...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A47747efc-c4d8-4fc5-8160-fbfd64aa4f48) · 0, 385–405, activity 21–382. Production 11375 and 11455 | The combined materials test preceded both the mirror and sign patches and the revised walk. It passed both comparisons. Use its iterations to follow the lane, the paving, the table varnish and gutter. Use the sealed results for the final numbers. Against the reference the lane went from −0.587 to −0.007 stops, the left road from −1.034 to −0.368 and the doorway bricks from +0.610 to +0.116. The panel still questioned the footway. The table preview reached 72% of reference contrast against an 80% aim. Connected gutter reflections fell 35.2% → 32.8% against 46.8% in the reference. |
| [Opus-R28 Pre-Render Blind Lens F Preview Gate (GPT-6.3-Astra XHigh)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A732a6a7c-a04f-4a0e-be1b-26390851bba3) · 37 and 160. Production 11408–11455 | The preview reviewer held the set over an old threshold frame. Its pixels match the earlier materials preview. The final run rebuilt all ten views. The new pale mirror appears in the [scored threshold](rounds/opus-r28/i04_threshold.jpg). The earlier hold and the voters’ subsequent objection to the finish are different decisions. |
| [Opus-R28 Blind A/B #1 (GPT-6.3-Astra XHigh) — Pack 1](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A222aa533-bbbf-435e-ab40-4c525fb70a44) · 82–84, [Opus-R28 Blind A/B #2 (Claude Opus 5.6 XHigh) — Pack 2 (Inverted)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A5aca3da6-27bb-41f1-b58c-ee8a5c7745d7) · 139–208, [Opus-R28 Blind A/B #3 (Gemini Neon XHigh) — Pack 1](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A9e814caa-fcd5-40f7-ad97-4e6fe178bc94) · 89. Production 11475 | With the key applied, the three ballots were 5–3–2, 8–2–0 and 6–3–1. The raw A/B labels vary per shot. Astra and Neon chose the old door views. The panel split 1–1–1 on the kitchen. Opus preferred the older hall, the other two tied it. The reference vote was 18–10–2 and plausibility 18–7–5. |
| [Opus-R28 Judge #1 (GPT-6.3-Astra XHigh) — Two-Stage Blind Visual + Te...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A096b3bf3-cf57-4efb-8d79-fce77c3a563c) · 33–124, [Opus-R28 Judge #2 (Claude Opus 5.6 XHigh) — Two-Stage Blind Visual + ...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ac81a7356-255f-4704-b535-d0e31f9c75b7) · 14–184, [Opus-R28 Judge #3 (Gemini Neon XHigh) — Two-Stage Blind Visual + Tech...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A904fa18a-90f1-4a0c-8b3b-aa2565301b2c) · 121. Production 11469–11499 | All 30 calibrated marks rose, while the strict blind means were 9.260, 8.733 and 9.165. Only Opus rose in isolation. First reports logged 0 P0, 2 P1 and 51 P2. Both P1s were Opus’s, the near capes and left footway. The mirror P1 came later, side by side. Opus could see effort 25 and could not verify XHigh. Astra cleared the scores but asked to hold automatic integration over the worktop and sign exceptions. The local comparison passed 10/10 and the round comparison 9/10. Both plans let every shot change everywhere. Zero undeclared tiles cannot rule out unintended changes. |
| [Opus-R28 Cross-Review: Opus 5.6 XHigh of Astra XHigh](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A4aca1723-8234-46f3-b6c9-c1985a9d0400) · 128, [Opus-R28 Cross-Review: Gemini Neon XHigh of Astra XHigh](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ab722505e-97dc-446b-be85-c414241a52b4) · 140, [Opus-R28 Cross-Review: Astra XHigh of Opus 5.6 XHigh](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Aa8606ef2-42b2-4da9-af71-94be4de8e6d3) · 117, [Opus-R28 Cross-Review: Gemini Neon XHigh of Opus 5.6 XHigh](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A4a19d53a-5393-4deb-a91d-5d619d13541a) · 146, [Opus-R28 Cross-Review: Astra XHigh of Gemini Neon XHigh](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A35b4dc3d-4b4a-42d4-bc69-0f689b0c17b3) · 129 and [Opus-R28 Cross-Review: Opus 5.6 XHigh of Gemini Neon XHigh](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ac8a16646-91af-45cd-bb9f-033093f31302) · 126 | Six reviews gave 107 verdicts, 14 confirmed, 72 modified, five rejected and 16 needing tests. There were 27 omissions, six major and 21 minor. The Opus reviewer looking at Astra opened part of an earlier review for formatting after its independent pass. It disclosed the gutter and pane excerpt. Astra downgraded the left footway finding because the reference box included a railing. Both reviewers of Neon flagged the file paths. The corrected Shot 04 identification is LD 7281, also seen in Shot 05. Avoid the KF 3627 label on the side-glass workshop notes. |
| [Detective snapshot film effect](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/96a58044-3e4f-49dc-8671-3b1feda5d0d4) · 167–237, 239–244 and 328–362. [Restore the dream haze](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/e2a2d19c-63d5-4528-b569-39ffb7e8f059) · 262 and 284 | The filmmaker reversed the colour choice, asked for a 35 mm border, found the holes small, then dropped the border entirely. The longer dissolve lost the view down to the street. The optional grainier black and white version adds 22 frames at 906 for a total of 1,822. The code landed separately in [the optional module](../extras/camera_snapshot/README.md). The timing strip uses older motion. The filmmaker also rejected the haze. It had never entered production. No private films or mixes were copied. |
| [Street noise and horn Foley](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/083acccd-3126-4814-8da4-98cf685e9ae3) · 301–490, [Generate ElevenLabs Stern 2 v5 Line 0 (Yeh-nay)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abddb0259-8bf3-4435-b210-a38a466e4412%3Adelegate-task%3Aelevenlabs-stern2-v5-line0-yehnay) · 0–16 and [Generate ElevenLabs Stern 2 v5 Lines 1 \& 3](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abddb0259-8bf3-4435-b210-a38a466e4412%3Adelegate-task%3Aelevenlabs-stern2-v5-lines1-and-3) · 0–16. [Half-hour low-res render](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/effa66c1-85a6-40bd-a465-20f42918983e) · 0–184 | The filmmaker asked for a lower, better timed passing horn, a clearer pause and a less excited reading, revised pronunciation and new lines. The timing and strength of the pitch drop changed several times. The later request at 480 was for more level and another ending. At 490 the louder auditions were alternatives. No approved replacement for the public mix was recorded. The quick 432p film was a private Round 27 timing study. It was never a Round 28 proof. |

**Selection.** The working folder held 408 files including 236 candidate pictures. Six exact copies were 744, 1150, 1260, living room, hall and threshold in the two combined previews. The [candidate scan](../scripts/check-studies.mjs) flagged 586 close pairs. Checked the sheets by package and kept changes that tell the story, including the dry and wet cape, the yellow and speckled queue, the two clay figures with different bags and the difference image of the palm. The similarly dark screen difference belongs to a different piece of furniture. Full-frame reruns, duplicate strips, uninformative comparison maps and smaller repeats did not earn a second slot. The separate kitchen movement test and optional photograph contributed still studies only. The separate horn and voice files, low-resolution film and unapproved studies stay private.

The [gallery order and captions](../web/studies.mjs) identify left, right, top and bottom, including the reference. The four journal plates have 49 panels, with four columns on the mirror and lettering plate only. Selections added **90 pictures**, 78 new lossless studies and 12 uses of existing round assets. Fourteen older slots rotated out. Thirteen new stories have 65 pictures between them. Fifteen earlier stories changed their galleries. Twelve more have new text or an updated diagram, with the older evidence still in place (`window`, `ribbons`, `mist`, `capes`, `beads`, `boots`, `road`, `shadow`, `cloth`, `motion`, `review`, `build`). Keep the earlier stance and trouser stories separate from the new fitting. Likewise the bonnet rain, shoulder bag, wet coat material and new crowd address different details.

<details>
<summary>Updated galleries, study counts and covers</summary>

| Story | Gallery size | Added | Cover |
| --- | --- | ---: | --- |
| [`trail`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=trail) | New → 7 | 7 | `r28-trail_boots.webp` |
| [`lettering`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=lettering) | New → 4 | 4 | `r28-mirrors_seafood.webp` |
| [`turn`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=turn) | New → 5 | 5 | `r28-7.jpg` |
| [`panes`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=panes) | New → 5 | 5 | `r28-apartment_408.webp` |
| [`radio`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=radio) | New → 6 | 6 | [`dial-grille.webp`](../web/studies/dial-grille.webp) |
| [`kentia`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=kentia) | New → 5 | 5 | [`leaf-tip.webp`](../web/studies/leaf-tip.webp) |
| [`cages`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=cages) | New → 3 | 3 | [`cage-low.webp`](../web/studies/cage-low.webp) |
| [`sideglass`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=sideglass) | New → 3 | 3 | [`glass-order.webp`](../web/studies/glass-order.webp) |
| [`pulls`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=pulls) | New → 7 | 7 | [`pull-height.webp`](../web/studies/pull-height.webp) |
| [`course`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=course) | New → 4 | 4 | `r28-5.jpg` |
| [`stance`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=stance) | New → 8 | 8 | [`stance-door.webp`](../web/studies/stance-door.webp) |
| [`frost`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=frost) | New → 5 | 5 | [`coat-wet.webp`](../web/studies/coat-wet.webp) |
| [`waffles`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=waffles) | New → 3 | 3 | [`waffle-rack.webp`](../web/studies/waffle-rack.webp) |
| [`balance`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=balance) | 5 → 8 | 3 | `r28-wet_ground.webp` |
| [`mirrors`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=mirrors) | 5 → 8 | 3 | [`stem-pair.webp`](../web/studies/stem-pair.webp) |
| [`awning`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=awning) | 4 → 6 | 2 | [`awning-side.webp`](../web/studies/awning-side.webp) |
| [`varnish`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=varnish) | 5 → 6 | 1 | [`glow-table.webp`](../web/studies/glow-table.webp) |
| [`faces`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=faces) | 7 → 8 | 1 | [`face-olive.webp`](../web/studies/face-olive.webp) |
| [`hall`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=hall) | 6 → 7 | 1 | [`edge-hall.webp`](../web/studies/edge-hall.webp) |
| [`collar`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=collar) | 8 → 8 | 2 | [`face-heat.webp`](../web/studies/face-heat.webp) |
| [`snapshot`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=snapshot) | 8 → 8 | 3 | [`snap-unframed.webp`](../web/studies/snap-unframed.webp) |
| [`door`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=door) | 8 → 8 | 1 | [`frame-paint.webp`](../web/studies/frame-paint.webp) |
| [`gutter`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=gutter) | 8 → 8 | 1 | [`line-pool.webp`](../web/studies/line-pool.webp) |
| [`taxi`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=taxi) | 8 → 8 | 1 | `r28-3.jpg` |
| [`crowd`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=crowd) | 8 → 8 | 2 | [`queue-row.webp`](../web/studies/queue-row.webp) |
| [`sign`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=sign) | 8 → 8 | 2 | `r28-2.jpg` |
| [`home`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=home) | 8 → 8 | 1 | `r28-6.jpg` |
| [`optics`](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=optics) | 8 → 8 | 1 | `r28-ab_optics_glare_grain.jpg` |

The default is the newest clear view, with a crop for the part that matters on the card. The hall grille comparison shows the old and new dial together. The three-way rear glass view shows the drops larger. The door pull fills its own frame. The doorway shows the customer’s feet better than the view across the bonnet. The close raincoat pair shows both elbows. The full-frame photograph survives a small card better than the eight-picture timing strip. These six exceptions use earlier covers. The sign’s front and back, current taxi, living room, optics and scorecard now follow Round 28. Older round images remain under their own dates, including the Round 19 optics in the supplement.

The workshop originals for `cook-bag`, `cook-native`, `crowd-early`, `crowd-traffic`, `snap-grain`, `snap-warm` and `snap-letters` remain in Git. They yielded to the cook, second row of people, border test, full-frame alternative and final timing strip at the eight-picture limit. The other seven rotations were duplicate uses of images still indexed under their own rounds.

</details>

<details>
<summary>Source register for all 78 lossless studies</summary>

Read the first column as a link to the original study in the archive. For whole images, “Full” preserves the source layout. Otherwise the grid gives columns × rows in reading order. The tuples give left, top, width and height in pixels. All 108 input rectangles were compared at their native dimensions. The WebPs decode to the selected RGB pixels without EXIF, IPTC, XMP or ICC metadata. Headings and separators were removed from the test strips. Keep the originals, including labels, in the production evidence folder.

The names below are relative to the Round 28 working studies. The numbered groups follow the originating discussions above. Use `1` for `pkg1_humans_waffles_trousers`, `1b` for `pkg1b_shoes_redesign`, `2` for `pkg2_awning_cages_window`, `3` for `pkg3_taxi_beads_paving`, `4` for `pkg4_interior_palm_radio`, `5` for `pkg5_merged_previews` and `6` for `pkg6_owner_mirrors_seafood`. The unnumbered shoe, sign and mirror sheets come from production 11247–11325. The separate folders `turn` and `snapshot` refer to the kitchenette and photography studies above. The four worktop, door, tile and table details that include Round 28 use the sealed archive JPEGs.

| Study | Grid | Input |
| --- | --- | --- |
| [`last-grid.webp`](../web/studies/last-grid.webp) | Full | `shoe_gold_vs_r27_grid.png` |
| [`last-crease.webp`](../web/studies/last-crease.webp) | Full | `1/ab_f0744_trousers.jpg` |
| [`last-clay.webp`](../web/studies/last-clay.webp) | Full | `1b/shoe_clay_orthos.png` |
| [`last-rubber.webp`](../web/studies/last-rubber.webp) | Full | `1b/rejected_rubber_cap_B_vs_rubber_vs_gold.png` |
| [`last-six.webp`](../web/studies/last-six.webp) | Full | `1b/shoe_bracket_f0744.png` |
| [`last-drape.webp`](../web/studies/last-drape.webp) | Full | `1b/ab_r27_vs_r28_shoes.png` |
| [`height-before.webp`](../web/studies/height-before.webp) | Full | `seafood_lower_f0906_r22_r27_gold.png` |
| [`height-trial.webp`](../web/studies/height-trial.webp) | 1 × 2 | `6/seafood_pos_bracket_f0906_f0540.png` (0, 56, 3600, 370)<br>`6/seafood_pos_bracket_f0906_f0540.png` (0, 452, 3600, 370) |
| [`height-return.webp`](../web/studies/height-return.webp) | Full | `6/ab_r27_vs_r28_seafood_pos.png` |
| [`glide-early.webp`](../web/studies/glide-early.webp) | Full | `turn/kitchenette_ab_strip_322_342.jpg` |
| [`glide-late.webp`](../web/studies/glide-late.webp) | Full | `turn/kitchenette_ab_strip_347_367.jpg` |
| [`glide-curve.webp`](../web/studies/glide-curve.webp) | Full | `turn/kitchenette_kinematics_ab.png` |
| [`glide-bench.webp`](../web/studies/glide-bench.webp) | 2 × 1 | `docs/rounds/opus-r27/i02_kitchenette.jpg` (1320, 470, 600, 478)<br>`docs/rounds/opus-r28/i02_kitchenette.jpg` (1320, 470, 600, 478) |
| [`view-glow.webp`](../web/studies/view-glow.webp) | Full | `2/evidence/window_try1_far_sign_shows_under_ice_rejected.png` |
| [`view-second.webp`](../web/studies/view-second.webp) | Full | `2/evidence/window_try2_chosen_preview.png` |
| [`view-goal.webp`](../web/studies/view-goal.webp) | Full | `2/window_i01_r28_left_gold_right.jpg` |
| [`view-shop.webp`](../web/studies/view-shop.webp) | Full | `2/window_i01_r27_left_r28_right.jpg` |
| [`dial-first.webp`](../web/studies/dial-first.webp) | 2 × 1 | `4/studies/base_radio.png`<br>`4/studies/t1_radio.png` |
| [`dial-arc.webp`](../web/studies/dial-arc.webp) | Full | `4/studies/t2_radio.png` |
| [`dial-frame.webp`](../web/studies/dial-frame.webp) | Full | `4/studies/landscape_frame_grain_r27_attempt3_diff.png` |
| [`dial-grille.webp`](../web/studies/dial-grille.webp) | Full | `4/i02_radio_front_6x_r27_r28.jpg` |
| [`dial-goal.webp`](../web/studies/dial-goal.webp) | Full | `4/i02_radio_r27_r28_gold.jpg` |
| [`dial-room.webp`](../web/studies/dial-room.webp) | Full | `4/two_radios_r28_i01_i02.jpg` |
| [`leaf-mild.webp`](../web/studies/leaf-mild.webp) | 2 × 1 | `4/studies/base_palm.png`<br>`4/studies/t1_palm.png` |
| [`leaf-close.webp`](../web/studies/leaf-close.webp) | Full | `4/studies/t2_palm.png` |
| [`leaf-delta.webp`](../web/studies/leaf-delta.webp) | Full | `4/checks/i01_difference_x4_r27_vs_r28.png` |
| [`leaf-fan.webp`](../web/studies/leaf-fan.webp) | Full | `4/i01_palm_r27_r28_gold.jpg` |
| [`leaf-tip.webp`](../web/studies/leaf-tip.webp) | Full | `4/i01_tall_frond_5x_r27_r28.jpg` |
| [`cage-wire.webp`](../web/studies/cage-wire.webp) | Full | `2/evidence/cages_try1_before_cables_rerouted.png` |
| [`cage-depth.webp`](../web/studies/cage-depth.webp) | Full | `2/cages_f0906_r27_left_r28_right.jpg` |
| [`cage-low.webp`](../web/studies/cage-low.webp) | Full | `2/cage_ac_closeup_f0906_r27_left_r28_right.jpg` |
| [`glass-density.webp`](../web/studies/glass-density.webp) | Full | `3/03_f1060_rear_glass_iterations_v1_v2_v3.jpg` |
| [`glass-order.webp`](../web/studies/glass-order.webp) | Full | `3/02_f1060_rear_glass_gold_r27_r28.jpg` |
| [`glass-driver.webp`](../web/studies/glass-driver.webp) | Full | `3/01_f1060_side_glass_r27_top_r28_bottom.jpg` |
| [`pull-bar.webp`](../web/studies/pull-bar.webp) | Full | `3/05_f1060_door_pulls_iterations_v1_v3.jpg` |
| [`pull-height.webp`](../web/studies/pull-height.webp) | Full | `3/04_f1060_door_pulls_gold_r27_r28.jpg` |
| [`pull-amber.webp`](../web/studies/pull-amber.webp) | Full | `3/08_f1060_repeater_v1_dark_v3_final.jpg` |
| [`pull-front.webp`](../web/studies/pull-front.webp) | Full | `3/06_f1060_front_bumper_repeater_gold_r27_r28.jpg` |
| [`pull-tail.webp`](../web/studies/pull-tail.webp) | Full | `3/07_f1060_rear_bumper_gold_r27_r28.jpg` |
| [`pull-rain.webp`](../web/studies/pull-rain.webp) | Full | `3/13_f0540_bumper_repeater_r27_top_r28_bottom.jpg` |
| [`pull-side.webp`](../web/studies/pull-side.webp) | Full | `3/09_f1060_whole_cab_r27_top_r28_bottom.jpg` |
| [`band-tests.webp`](../web/studies/band-tests.webp) | Full | `3/12_f1260_course_iterations_v1_kerb600_v3_stepstone_v4_kerb900.jpg` |
| [`band-end.webp`](../web/studies/band-end.webp) | Full | `3/11_f1260_tactile_end_r27_top_r28_bottom.jpg` |
| [`band-wide.webp`](../web/studies/band-wide.webp) | Full | `3/10_f1260_footway_r27_top_r28_bottom.jpg` |
| [`stance-messenger.webp`](../web/studies/stance-messenger.webp) | Full | `1/clay_black_sling.jpg` |
| [`stance-pack.webp`](../web/studies/stance-pack.webp) | Full | `1/clay_olive_pack.jpg` |
| [`stance-head.webp`](../web/studies/stance-head.webp) | Full | `1/studio_ab/c_slinghead.jpg` |
| [`stance-crush.webp`](../web/studies/stance-crush.webp) | Full | `1/iterations/queue_1_rejected_cape_crumpled.jpg` |
| [`stance-warm.webp`](../web/studies/stance-warm.webp) | Full | `1/iterations/queue_2_rejected_cape_too_yellow.jpg` |
| [`stance-spots.webp`](../web/studies/stance-spots.webp) | Full | `1/iterations/queue_3_rejected_dark_specks.jpg` |
| [`stance-door.webp`](../web/studies/stance-door.webp) | Full | `1/ab_f0540_far_queue.jpg` |
| [`stance-stall.webp`](../web/studies/stance-stall.webp) | Full | `1/ab_f1060_far_queue.jpg` |
| [`coat-strap.webp`](../web/studies/coat-strap.webp) | Full | `1/studio_ab/c_blackpack.jpg` |
| [`coat-fall.webp`](../web/studies/coat-fall.webp) | Full | `1/clay_black_pack.jpg` |
| [`coat-dry.webp`](../web/studies/coat-dry.webp) | Full | `1/iterations/ab_trio_rejected_capes_too_matte.jpg` |
| [`coat-wet.webp`](../web/studies/coat-wet.webp) | Full | `1/ab_f1150_near_trio.jpg` |
| [`waffle-iron.webp`](../web/studies/waffle-iron.webp) | Full | `1/clay_waffle.png` |
| [`waffle-first.webp`](../web/studies/waffle-first.webp) | Full | `1/iterations/ab_waffle_6x_128spp.jpg` |
| [`waffle-rack.webp`](../web/studies/waffle-rack.webp) | Full | `1/ab_f1150_waffles.jpg` |
| [`street-strip.webp`](../web/studies/street-strip.webp) | 3 × 2 | `5/iterations/base/f1150_dev.jpg` (548, 534, 586, 537)<br>`5/iterations/a/f1150_dev.jpg` (548, 534, 586, 537)<br>`5/iterations/b/f1150_dev.jpg` (548, 534, 586, 537)<br>`5/iterations/c/f1150_dev.jpg` (548, 534, 586, 537)<br>`5/iterations/d/f1150_dev.jpg` (548, 534, 586, 537)<br>`5/iterations/e/f1150_dev.jpg` (548, 534, 586, 537) |
| [`street-walk.webp`](../web/studies/street-walk.webp) | 2 × 3 | `5/iterations/base/f1260_dev.jpg` (0, 772, 598, 246)<br>`5/iterations/a/f1260_dev.jpg` (0, 772, 598, 246)<br>`5/iterations/b/f1260_dev.jpg` (0, 772, 598, 246)<br>`5/iterations/c/f1260_dev.jpg` (0, 772, 598, 246)<br>`5/iterations/d/f1260_dev.jpg` (0, 772, 598, 246)<br>`5/iterations/e/f1260_dev.jpg` (0, 772, 598, 246) |
| [`stem-start.webp`](../web/studies/stem-start.webp) | Full | `taxi_mirrors_actual_r27_vs_gold.png` |
| [`stem-six.webp`](../web/studies/stem-six.webp) | 1 × 4 | `6/mirror_bracket_f0540_f1060.png` (0, 56, 3200, 300)<br>`6/mirror_bracket_f0540_f1060.png` (0, 382, 3200, 300)<br>`6/mirror_bracket_f0540_f1060.png` (0, 708, 3200, 300)<br>`6/mirror_bracket_f0540_f1060.png` (0, 1034, 3200, 300) |
| [`stem-pair.webp`](../web/studies/stem-pair.webp) | Full | `6/ab_r27_vs_r28_mirrors.png` |
| [`awning-door.webp`](../web/studies/awning-door.webp) | Full | `2/awning_f0540_r27_top_r28_bottom.jpg` |
| [`awning-side.webp`](../web/studies/awning-side.webp) | Full | `2/awning_f1060_r27_top_r28_bottom.jpg` |
| [`glow-table.webp`](../web/studies/glow-table.webp) | 1 × 5 | `5/iterations/base/i01_living.jpg` (544, 723, 725, 169)<br>`5/iterations/e/i01_living.jpg` (544, 723, 725, 169)<br>`5/iterations/f/i01_living.jpg` (544, 723, 725, 169)<br>`5/iterations/i/i01_living.jpg` (544, 723, 725, 169)<br>`docs/rounds/opus-r28/i01_living.jpg` (544, 723, 725, 169) |
| [`face-olive.webp`](../web/studies/face-olive.webp) | Full | `1/studio_ab/c_olivehead.jpg` |
| [`edge-hall.webp`](../web/studies/edge-hall.webp) | 2 × 1 | `docs/rounds/opus-r27/i02_kitchenette.jpg` (695, 734, 455, 319)<br>`docs/rounds/opus-r28/i02_kitchenette.jpg` (695, 734, 455, 319) |
| [`face-cook.webp`](../web/studies/face-cook.webp) | Full | `1/studio_ab/c_vendor.jpg` |
| [`face-heat.webp`](../web/studies/face-heat.webp) | Full | `1/ab_f1150_cook.jpg` |
| [`snap-holes.webp`](../web/studies/snap-holes.webp) | 1 × 2 | `snapshot/studies_1080p_v4_trix_35mm/v4_03_trix_35mm_framed.jpg` (580, 0, 760, 335)<br>`snapshot/studies_1080p_v5_iso1007/v4_03_trix_35mm_framed.jpg` (580, 0, 760, 335) |
| [`snap-unframed.webp`](../web/studies/snap-unframed.webp) | Full | `snapshot/studies_1080p_v6_fullframe_trix/v6_03_fullframe_trix_bw.jpg` |
| [`snap-return.webp`](../web/studies/snap-return.webp) | 1 × 2 | `snapshot/snapshot_beat_strip_v7_freeze_trix1600.jpg` (0, 28, 1920, 270)<br>`snapshot/snapshot_beat_strip_v7_freeze_trix1600.jpg` (0, 326, 1920, 270) |
| [`frame-paint.webp`](../web/studies/frame-paint.webp) | 2 × 1 | `docs/rounds/opus-r27/i03_hallway.jpg` (746, 466, 406, 440)<br>`docs/rounds/opus-r28/i03_hallway.jpg` (746, 466, 406, 440) |
| [`line-pool.webp`](../web/studies/line-pool.webp) | 1 × 6 | `5/iterations/base/f0744_dev.jpg` (982, 0, 842, 222)<br>`5/iterations/b/f0744_dev.jpg` (982, 0, 842, 222)<br>`5/iterations/e/f0744_dev.jpg` (982, 0, 842, 222)<br>`5/iterations/g/f0744_dev.jpg` (982, 0, 842, 222)<br>`5/iterations/i/f0744_dev.jpg` (982, 0, 842, 222)<br>`5/iterations/l/f0744_dev.jpg` (982, 0, 842, 222) |
| [`queue-clear.webp`](../web/studies/queue-clear.webp) | Full | `1/iterations/golden_dragon_4x_before_clearance_fix.jpg` |
| [`queue-row.webp`](../web/studies/queue-row.webp) | Full | `1/ab_f1150_golden_dragon.jpg` |

</details>

**Checks.** The [browser suite](../web/tests/archive.spec.js) includes the four-column sign comparison, every gallery at phone and desktop sizes, and the historical Round 27 selections. The [Timeline tests](../web/tests/timeline.spec.js) keep the late start, the earlier pause and the right comparison pair. The [duplicate scan](../scripts/check-studies.mjs) found no repeated pixels among the 655 selected studies in any edition. The documentation, local and Pages builds flagged 100, 100 and 100 pairs respectively. Kept the distinct versions of the olive customer, grey clay figures, wet capes, dark difference maps, closely matched dated views, optics treatments and waveforms. Scanning the whole studies folder separately returned 630 candidates, no duplicates and 55 close pairs.

Run from the archive checkout with `ARCHIVE_PORT=4193` and a verified release cache. Set `ARCHIVE_MEDIA_ROOT` only for the full local run. All three suites build the selected edition. An initial 11-test check of the updated galleries and journal passed. The first full documentation attempt ended with signal 15 after three tests. A fresh run with four workers completed. The glossary-only command completed its tests despite a later termination of its outer script. The first full tests of local and Pages each passed all 72 checks. Rebuilt all three editions after correcting the snapshot strip. Only its full image and thumbnail changed in the local and Pages media comparisons. The corrected documentation build passed 71 tests and skipped playback. Local passed 72. The next Pages run passed 71 and failed the Round 26 phone navigation test. The final local and documentation builds shared 1,931 media files apart from the index. All matched byte for byte, including the 655 featured studies. Early contact sheet extracts carry their own names in the documentation build. The full editions use native stills when available.

**Timeline correction.** On a 375-pixel phone, focusing the Round 26 picture sometimes moved the previous entry under the pinned chart. After closing the gallery, Round notes opened Round 25. A repeated test with staggered font loading reproduced the wrong selection in 13 of 32 attempts. The [Timeline](../web/src/Timeline.jsx) now selects the opened entry and aligns it under the chart before the gallery opens. The same 32 attempts then passed. A new test puts the target at the bottom of the screen deliberately and checks the round, URL and notes after closing. It and the original test passed together. The existing title check remains in place.

The last three runs used the [Playwright configuration](../playwright.config.js) with a temporary server command to serve the rebuilt app on 4193 against each already generated media directory. The app alone changed in this step. Run the three standard commands below from a fresh checkout to build and test both together. All assertions and timeouts were unchanged. The full local run passed 70 tests. Three gallery loops reached their 90 or 120 second limits during image decoding. The same three passed individually with one worker. The Pages edition was left last.

| Command | Result |
| --- | --- |
| `npm ci` and `npx playwright install chromium` | Passed |
| `node --test scripts/glossary-review.test.mjs` | 3 passed |
| `node scripts/check-studies.mjs "$PRE" --candidates` | 236 pictures, 6 repeats, 586 close pairs |
| `node scripts/check-studies.mjs web/studies --candidates` | 630 pictures, 0 repeats |
| `ARCHIVE_DOCS_ONLY=1 npm test -- --grep 'glossary\|taxonomy' --fully-parallel --workers=3` | 17 passed |
| `ARCHIVE_DOCS_ONLY=1 npm test -- --fully-parallel --workers=4` | 72 passed, playback skipped |
| `npm test -- --fully-parallel --workers=4` with local media | 70 passed, 3 timed out |
| `npm test -- --last-failed --workers=1` on the same local build | 3 passed |
| `ARCHIVE_PAGES=1 npm test -- --fully-parallel --workers=3` | 73 passed |
| `node scripts/check-studies.mjs` on each built media directory | 655 studies, 0 repeats in each |
| `node web/tests/check-guides.mjs` and `git diff --check` | Passed |

### Round 27 evidence

Production 11037–11184, the [source ranges](GLOSSARY.md#round-27-joint-review--2-january-2027) and [sealed review](prs/pr_67_opus_r27.md) distinguish workshop choices from the filmmaker’s earlier requests. Compare [Round 26](rounds/opus-r26/) with [Round 27](rounds/opus-r27/). Use `git show 5ff5ee85df7fe612478dc366bed8be2a86ee8233:<path>` for the final code. The first four packages used the older exposure. The combined study metered the new scene at 256 samples per pixel. Use the scored frames for final comparisons.

| Sources and positions | What the pictures establish |
| --- | --- |
| [Opus-R27 Wave 1 Pkg 1 (Opus 5.6 XHigh): Awning Rail, Crowd Capes/Ponc...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A962ae2d7-1265-433f-a769-2901fd62b86c) · 0 and 214, activity through 204, production 11058 | The near hawker frame dropped 22 mm. All 4,374 high samples were on the near stall, out of 11,944 there. The new check found none at any of the three stalls. Compare [the menu](../web/studies/awning-menu.webp) with [the red café canopy](../web/studies/awning-cafe.webp). Opus 126–131 and Astra’s cross-check 158 found a separate strut still up to 39 mm above the café cloth. |
| Same stall study, combined preview 262, production 11087 and Astra 160 | The shorter hangers end at eyelets. One is wire, the other doubled red string. The combined study failed the height check. The production lead reset only the maximum height of `STALL_near_boxes` from 2.4415 m to 2.3451 m. The boxes stayed in place. No owner approval of that adjustment was recorded. The scored build passed 8/8 executable locks, 33/33 controls, 101/101 audit checks and 24/24 light checks. |
| Same stall study, activity 136–204 and 214, voters 115, 198 and 101, cross-reviews 172, 193 and 168 | Check the rejected angular folds and shiny film against the two types of bag. The groove deepened from 15 to 21.5 mm. Reviewers still queried waxy skin, the customer’s neck and black capes. The [wheel strip](../web/studies/fan-steps.webp) keeps the grit, foam and hard fan. A 12 ms shutter shortened the falling streaks by 28%. The carton trials precede the cooler light. Opus found the shelves bright and cool. |
| [Opus-R27 Wave 1 Pkg 2 (Opus 5.6 XHigh): Shot 03 Bat Wing-Rib Bracket,...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A03df2034-eb3f-48f4-b3c2-006d89592fde) · 0, 47, 71, 81–97, 110 and 117–152, production 11045 | Open gilt turned the bat orange. Trials I and J lost their bright cores in the upright ribs. The team kept ruby enamel and measured the core across each tube. In the trial glare on 寶 fell from 30% of the character to 7%. The lamp above 銀 rose 20 mm and the text dropped 55 mm. Including the 9-pixel camera sway in the test sent the lowest truss from 7.74 to 7.76 m. The final check found no open ends among 198 girder tips. |
| [Opus-R27 Wave 1 Pkg 3 (Opus 5.6 XHigh): Tactile Domes, Kerb Spalls, T...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ad4597b9a-bf4a-43cf-9413-ddbd3f585d98) · 0 and 169, activity 123–167, production 11049 | The [grey and amber section](../web/studies/dome-profile.webp) has 5 mm ticks. The studs rise from 6.4 to 7.6 mm. The steepest slope changes from 46° to 66°. A scratch sample at frame 1158 put a sole 5.5 mm inside a stud, up from 4.9 mm. This is separate from the zero slide in the look-down shot. The smoother kerb breaks and pale joint were rejected. Compare the folded-back hood, chrome and satin mirror rims. The minibus and LD 7281 start at frames 150 and 158 and wait in line by 418 and 424. Traffic agrees from 426. A reviewer still found the view past the lamp too dark. |
| [Opus-R27 Wave 1 Pkg 4 (Opus 5.6 XHigh): i01 Lace Antimacassar Drape, ...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Aa0e1a57a-5e12-47c2-b18f-c6311e02994d) · 0, 49–58, 73–99 and 114–139, production 11041 | Two fans pinched before the modeller eased the farther slope of the folds. Loops replaced the heavy edge cord. Check the cabinet and console cloths too. One bar per run cleared the dark squares at the nook. The smaller wall lattice still has a problem. The [fourfold difference](../web/studies/screen-change.webp) includes noise. The door mesh stayed fixed. Shine alone failed to pick out the two edges. |
| [Opus-R27 Wave 2 Pkg 5 (Opus 5.6 XHigh): Unified Wet-Ground, Interior ...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Aa2e83308-b82a-4823-8903-2098139e5bca) · 0, 74–121 and 212–262, production 11087 | Clearing the asphalt left the café sign on the water. The first trial kept a crust of gold. The next went too dark. The first combined trial darkened the gutter, turned the wall yellow-green and browned the glass. The next broke the gutter reflection. The final version still left the path near the scooter dull. The hall aisle gained a patchy shine. Only the left end of the table caught a strong pool of light. A separate change deepened the book ink. The proposed cart steel change would also affect the kitchen and was left out. |
| [Opus-R27 Pre-Render Blind Lens F Preview Gate (GPT-6.3-Astra XHigh)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A27b0ba12-76e3-4350-9043-a757185ed194) · 156–164, production 11092–11184 and the [ballots and reports](GLOSSARY.md#round-27-joint-review--2-january-2027) | The preview cleared the stills and flagged 寶 and the badge. Astra voted 9–1–0, losing the opening street view. Opus and Neon each voted 9–0–1, tying the hall. The Opus voter opened no key and ran no Git command. Its session automatically showed recent edit titles. The blind mean from the Opus judge fell 8.646 → 8.464 while its side-by-side score rose 9.023 → 9.063. It considered both changes smaller than ordinary variation. Neon’s Shot 05 fell from 9.63 to 9.60. Its file has 20 minor findings despite the recap saying 19. Two critical omissions in six cross-reviews flag the same unapproved taxi branding. Nobody deducted for the badge. |
| Production 11125, 11140, 11148 and 11176, last cross-review 168 | Both checks failed three shots. Relative to the reference the road by the taxi went +0.16 → −0.59 stops, the left road −0.72 → −1.03 and the threshold +0.27 → +0.61. The local tool also flagged colour around the taxi at the door. The reference rectangles include a rail and a mat. Cleaner samples still show the problem. All three regressions are unwaived. Both plans allowed every shot to change everywhere. Zero undeclared tiles therefore tells us little. The local plan existed before rendering but was edited afterwards. Its exact original wording is unverified. |

**Galleries.** The [selection](../web/studies.mjs) adds 104 featured items, including ten reused archive images. The current restaurant pair, taxi, room and optics rotation freed five slots. Older versions remain indexed under their own rounds. The optics supplement still includes Round 17. New stories are `balance`, `ruby`, `minibus`, `lace`, `mirrors`, `domes`, `chips`, `awning`, `packs`, `fan`, `shirt`, `cartons`, `span`, `bank`, `screen`, `varnish`, `moulding`, `edgeglass`, `dashes`. Updated stories are `window`, `pools`, `coin`, `spray`, `faces`, `hall`, `ribbons`, `stock`, `pane`, `nook`, `collar`, `capes`, `rigging`, `door`, `table`, `bonnet`, `armchair`, `taxi`, `road`, `sign`, `home`, `optics`, `review`, `build`.

<details>
<summary>New Side Quests and gallery sizes</summary>

| Story | Category | Studies |
| --- | --- | ---: |
| [Three views of the same wet street](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=balance) | Lighting | 5 |
| [Why did the bat lose its ribs?](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=ruby) | Lighting | 4 |
| [A bus in the living room window](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=minibus) | Movement | 5 |
| [Five scallops on the chair](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=lace) | Interiors | 8 |
| [A mirror as thin as a fin](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=mirrors) | Modelling | 5 |
| [The dark crescents under the studs](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=domes) | Modelling | 6 |
| [Where the kerb crumbles](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=chips) | Materials | 5 |
| [Which awning did the pole go through?](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=awning) | Modelling | 4 |
| [The weight of a backpack](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=packs) | Costume & movement | 7 |
| [Where the splash starts](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=fan) | Rain | 3 |
| [A crease across the cook’s sleeve](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=shirt) | Costume & movement | 4 |
| [Books or medicine boxes?](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=cartons) | Street life | 5 |
| [Steel across a lit window](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=span) | Modelling | 4 |
| [A little air above 銀](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=bank) | Signs | 2 |
| [Black squares in the lattice](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=screen) | Interiors | 7 |
| [A pool of light on the table](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=varnish) | Materials | 5 |
| [Two fine lines on the green door](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=moulding) | Interiors | 4 |
| [Looking along the glass](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=edgeglass) | Lighting | 3 |
| [How long is a raindrop?](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=dashes) | Rain | 3 |

The 19 new galleries account for 89 of the 104 additions. Eight existing galleries gained 15 selections between them. Sixteen further stories carry the result forward in words alongside their earlier evidence. The links above follow the published routes after deployment.

</details>

**Covers.** Use the lit ribs for the bat and the recess for the coin. Reserve the doorway bricks for the wet-ground comparison and the gold reflection for the café story. The mirror profile shows depth better than the second cab. The close stud crop keeps the shoulders visible. The menu shows the repaired stripes before the separate café fault. The book and brass corner are tiny in the apartment plate. Those four exceptions to using the last picture are marked in the [cover list](../web/studies.mjs). The shirt, pharmacy shelves, hanging folds, window and lace checks also use crops of the finished scene. The earlier galleries still show their original subjects.

**Selection and limits.** The 315 preserved files contained 195 images. The [candidate scan](../scripts/check-studies.mjs) found zero repeats and 146 close pairs. The 94 lossless WebPs use 173 source rectangles, drawing from 106 distinct working images plus scored stills. The first four packages contribute 26 of 40, 8 of 11, 16 of 22 and 24 of 28 pictures. The combined pass contributes 32 of 94. The other files include full frames already represented by close-ups, repeated base crops, enlargements, grids made from the same trials, intermediate traffic clearance checks and sign proofs already covered by the scored frames. The individual spray steps appear in one strip. Reference panels stay in the comparisons. The extra work files, review contact sheets, scripts, masks and private tracks stay out of the app. The black cape and carton pairs share a right or lower panel with the wider comparisons. Their other halves show separate rejected stages. The bat and coin sheets lost only the 30-pixel labels above each row. The captions give the order. The four [spotlight plates](../web/rounds.mjs) use 648-pixel columns at x = 16, 674 and 1332, first row at y = 144, 32 pixels between rows. All 54 panels are checked pixel for pixel.

**Gallery checks.** The [study scan](../scripts/check-studies.mjs) found zero repeats among 579 pictures. Documentation, local and Pages produced 88, 88 and 88 close pairs respectively. The 552 standalone sources produced 49 close pairs and no repeats. Keep the separate gutter tests, lace folds, bus positions, carton finishes, rain capes, varnish trials, door paint, lattice and earlier nook, dated shots, optics and waveforms. The additional galleries have no duplicate files. The [collector](../scripts/glossary-review.test.mjs) and [local guide checks](../web/tests/check-guides.mjs) passed. The older gallery tests now check the surviving Round 26 pictures alongside the updated covers, current sign pair, taxi, room and optics. The original Round 26 frame checks still run. An initial documentation run stopped after 56 passes and one expected skip. Its preview process had to be cleared from 4191 before the successful rerun.

<details>
<summary>Changed files and verification commands</summary>

The website pass changed these files, plus the 94 originals listed below.

- [Source ledger](glossary-sources.json), [glossary review](GLOSSARY.md) and [website guide](WEBSITE.md)
- [Build guide](../web/README.md), [Pages copies](../web/pages.mjs), [round index](../web/rounds.mjs) and [study selections](../web/studies.mjs)
- [Journal and Side Quests](../web/src/story.js), [Timeline text](../web/src/roundHighlights.js), [chart resize](../web/src/Timeline.jsx) and [AI Process](../web/src/AIProcess.jsx)
- [Definitions](../web/src/terms.js), [messages](../web/src/glossaryMessages.js), [code links](../web/src/GlossaryMessage.jsx) and [classification](../web/src/taxonomyData.js)
- [Archive tests](../web/tests/archive.spec.js) and [Timeline tests](../web/tests/timeline.spec.js)

The full suites build each edition first and serve the output on loopback. Tests ran from the isolated archive checkout with `ARCHIVE_PORT=4191` and `ARCHIVE_MEDIA_ROOT` set to the read-only production checkout. The release cache was checksum-verified. Use the frozen previews folder for `$PRE`.

| Command | Result |
| --- | --- |
| `npm ci` and `npx playwright install chromium` | Passed |
| `node --test scripts/glossary-review.test.mjs` | 3 passed |
| `node scripts/check-studies.mjs "$PRE" --candidates` | 195 candidates, zero repeats |
| `node scripts/check-studies.mjs web/studies --candidates` | 552 candidates, zero repeats |
| `ARCHIVE_DOCS_ONLY=1 npm test -- --grep 'glossary\|taxonomy'` | 16 passed |
| `ARCHIVE_DOCS_ONLY=1 npm test -- --fully-parallel --workers=3` | 64 passed, playback skipped |
| `npm test -- --fully-parallel --workers=3` | 65 passed with local media |
| `ARCHIVE_PAGES=1 npm test -- --fully-parallel --workers=3` | 65 passed with release media |
| `node scripts/check-studies.mjs` on each edition | 579 studies, zero repeats in each |
| `node web/tests/check-guides.mjs` and `git diff --check` | Passed |

</details>

<details>
<summary>Round 27 sources for the 94 lossless studies</summary>

Read across each row, then down. A plus joins neighbours. A slash between code spans starts another row. Coordinates are left, top, width and height in pixels from the upper left. A complete sheet keeps its source order. The [gallery captions](../web/studies.mjs) identify each version. Files beginning with `pkg` are relative to the preserved Round 27 previews. Files beginning with `docs` are tracked.

| Study | Original panels |
| --- | --- |
| [lane-drain](../web/studies/lane-drain.webp) | `pkg5_merged_previews/evidence/crops_a1/f1150_a.jpg` (0, 0, 440, 520) + `pkg5_merged_previews/evidence/crops_a2/f1150_a.jpg` (0, 0, 440, 520) + `pkg5_merged_previews/evidence/crops_a3/f1150_a.jpg` (0, 0, 440, 520) |
| [lane-clear](../web/studies/lane-clear.webp) | `pkg5_merged_previews/evidence/crops_t_noasph/f1150_a.jpg` + `pkg5_merged_previews/evidence/crops_t_nowater/f1150_a.jpg` |
| [lane-film](../web/studies/lane-film.webp) | `pkg5_merged_previews/evidence/crops_b1/f1150_a.jpg` (0, 0, 440, 520) + `pkg5_merged_previews/evidence/crops_b2/f1150_a.jpg` (0, 0, 440, 520) + `pkg5_merged_previews/evidence/crops_b3/f1150_a.jpg` (0, 0, 440, 520) |
| [lane-night](../web/studies/lane-night.webp) | `docs/rounds/opus-r26/f1150_dev.jpg` (563, 550, 585, 530) + `docs/rounds/opus-r27/f1150_dev.jpg` (563, 550, 585, 530) |
| [balance-first](../web/studies/balance-first.webp) | `pkg5_merged_previews/evidence/crops_b1/f0744_a.jpg` (395, 0, 1080, 270) / `pkg5_merged_previews/evidence/crops_b2/f0744_a.jpg` (395, 0, 1080, 270) |
| [balance-last](../web/studies/balance-last.webp) | `pkg5_merged_previews/evidence/crops_b3/f0744_a.jpg` (395, 0, 1080, 270) / `docs/rounds/opus-r27/f0744_dev.jpg` (395, 0, 1080, 270) |
| [balance-step](../web/studies/balance-step.webp) | `pkg5_merged_previews/evidence/crops_b1/f1260_a.jpg` (0, 0, 670, 451) + `pkg5_merged_previews/evidence/crops_b2/f1260_a.jpg` (0, 0, 670, 451) + `pkg5_merged_previews/evidence/crops_b3/f1260_a.jpg` (0, 0, 670, 451) |
| [balance-pavers](../web/studies/balance-pavers.webp) | `pkg5_merged_previews/evidence/crops_w1/f0470_a.jpg` (630, 855, 1020, 225) / `pkg5_merged_previews/evidence/crops_b1/f0470_a.jpg` (630, 855, 1020, 225) / `pkg5_merged_previews/evidence/crops_b2/f0470_a.jpg` (630, 855, 1020, 225) |
| [dome-profile](../web/studies/dome-profile.webp) | `pkg3_ground_taxi_drive/studies/stud_section_grey_r26_amber_r27_ticks_5mm.png` |
| [dome-clay](../web/studies/dome-clay.webp) | `pkg3_ground_taxi_drive/shot02_tactile_domes_r27.jpg` |
| [dome-skin](../web/studies/dome-skin.webp) | `pkg5_merged_previews/evidence/crops_b1/f0744_a.jpg` (270, 345, 980, 205) / `pkg5_merged_previews/evidence/crops_b2/f0744_a.jpg` (270, 345, 980, 205) / `pkg5_merged_previews/evidence/crops_b3/f0744_a.jpg` (270, 345, 980, 205) |
| [dome-final](../web/studies/dome-final.webp) | `docs/rounds/opus-r26/f0744_dev.jpg` (10, 284, 1024, 300) / `docs/rounds/opus-r27/f0744_dev.jpg` (10, 284, 1024, 300) |
| [toe-finish](../web/studies/toe-finish.webp) | `docs/rounds/opus-r26/f0744_dev.jpg` (527, 437, 850, 643) + `docs/rounds/opus-r27/f0744_dev.jpg` (527, 437, 850, 643) |
| [chip-foot](../web/studies/chip-foot.webp) | `pkg3_ground_taxi_drive/studies/kerb_clay_edge_r26_top_r27_bottom.jpg` |
| [chip-seam](../web/studies/chip-seam.webp) | `pkg3_ground_taxi_drive/studies/kerb_first_pass_smooth_breaks.jpg` |
| [chip-gutter](../web/studies/chip-gutter.webp) | `pkg3_ground_taxi_drive/studies/kerb_clay_gut_r26_top_r27_bottom.jpg` |
| [chip-stone](../web/studies/chip-stone.webp) | `pkg3_ground_taxi_drive/shot02_kerb_spall_r27.jpg` |
| [chip-final](../web/studies/chip-final.webp) | `docs/rounds/opus-r26/f0744_dev.jpg` (533, 178, 1100, 308) / `docs/rounds/opus-r27/f0744_dev.jpg` (533, 178, 1100, 308) |
| [mirror-back](../web/studies/mirror-back.webp) | `pkg3_ground_taxi_drive/studies/mirror_first_pass_folded_back.jpg` |
| [mirror-rims](../web/studies/mirror-rims.webp) | `pkg3_ground_taxi_drive/studies/mirror_bezel_all_car_chrome.jpg` + `pkg3_ground_taxi_drive/studies/mirror_bezel_all_satin_rejected_reads_as_plastic.jpg` |
| [mirror-depth](../web/studies/mirror-depth.webp) | `pkg3_ground_taxi_drive/shot04_fender_mirrors_r27.jpg` |
| [mirror-wing](../web/studies/mirror-wing.webp) | `docs/rounds/opus-r26/f1060_dev.jpg` (1522, 546, 376, 282) + `docs/rounds/opus-r27/f1060_dev.jpg` (1522, 546, 376, 282) |
| [mirror-second](../web/studies/mirror-second.webp) | `docs/rounds/opus-r26/f0540_dev.jpg` (1110, 530, 548, 326) + `docs/rounds/opus-r27/f0540_dev.jpg` (1110, 530, 548, 326) |
| [bus-edge](../web/studies/bus-edge.webp) | `pkg3_ground_taxi_drive/studies/i01_r26.jpg` + `pkg3_ground_taxi_drive/studies/i01_bus_at_-36.7_front_in_view_not_used.jpg` |
| [bus-light](../web/studies/bus-light.webp) | `pkg3_ground_taxi_drive/studies/i01_clear_stock_mats.jpg` + `pkg3_ground_taxi_drive/studies/i01_clear_with_pkg5_patch.jpg` |
| [bus-start](../web/studies/bus-start.webp) | `pkg3_ground_taxi_drive/studies/i01_window_f0168_bus_setting_off.jpg` |
| [bus-look](../web/studies/bus-look.webp) | `pkg3_ground_taxi_drive/i01_window_minibus_r27.jpg` |
| [bus-pane](../web/studies/bus-pane.webp) | `docs/rounds/opus-r26/i01_living.jpg` (1350, 40, 535, 440) + `docs/rounds/opus-r27/i01_living.jpg` (1350, 40, 535, 440) |
| [ruby-choice](../web/studies/ruby-choice.webp) | `pkg2_shot03_pawn_canyon/pawn_bat_bracket_r27.jpg` (0, 30, 2280, 726) / `pkg2_shot03_pawn_canyon/pawn_bat_bracket_r27.jpg` (0, 786, 2280, 726) |
| [ruby-ribs](../web/studies/ruby-ribs.webp) | `pkg2_shot03_pawn_canyon/evidence/bat_iterations_D_to_L.jpg` (0, 30, 2280, 726) / `pkg2_shot03_pawn_canyon/evidence/bat_iterations_D_to_L.jpg` (0, 786, 2280, 726) / `pkg2_shot03_pawn_canyon/evidence/bat_iterations_D_to_L.jpg` (0, 1542, 2280, 726) |
| [ruby-trim](../web/studies/ruby-trim.webp) | `pkg2_shot03_pawn_canyon/evidence/f0906_scratch_baseline_r26_source.jpg` (751, 182, 290, 216) + `pkg2_shot03_pawn_canyon/evidence/f0906_r27_pkg2.jpg` (751, 182, 290, 216) + `pkg5_merged_previews/f0906_dev.jpg` (751, 182, 290, 216) |
| [ruby-glass](../web/studies/ruby-glass.webp) | `docs/rounds/opus-r26/f0906_dev.jpg` (740, 162, 303, 260) + `docs/rounds/opus-r27/f0906_dev.jpg` (740, 162, 303, 260) |
| [cash-stroke](../web/studies/cash-stroke.webp) | `pkg2_shot03_pawn_canyon/evidence/coin_characters.jpg` (0, 30, 2700, 820) |
| [span-low](../web/studies/span-low.webp) | `pkg2_shot03_pawn_canyon/evidence/truss_low_position_rejected_f0906_crop.jpg` (555, 90, 930, 608) |
| [span-miss](../web/studies/span-miss.webp) | `pkg2_shot03_pawn_canyon/evidence/f0906_scratch_baseline_r26_source.jpg` (657, 364, 352, 278) + `pkg2_shot03_pawn_canyon/evidence/truss_T3_z7.74_rejected_clips_window_762_521.jpg` (657, 364, 352, 278) + `pkg2_shot03_pawn_canyon/evidence/f0906_r27_pkg2.jpg` (657, 364, 352, 278) |
| [span-windows](../web/studies/span-windows.webp) | `pkg2_shot03_pawn_canyon/evidence/win2.png` |
| [span-over](../web/studies/span-over.webp) | `docs/rounds/opus-r26/f0906_dev.jpg` (573, 0, 531, 625) + `docs/rounds/opus-r27/f0906_dev.jpg` (573, 0, 531, 625) |
| [bank-study](../web/studies/bank-study.webp) | `pkg2_shot03_pawn_canyon/evidence/f0906_scratch_baseline_r26_source.jpg` (1218, 160, 282, 359) + `pkg2_shot03_pawn_canyon/evidence/f0906_r27_pkg2.jpg` (1218, 160, 282, 359) |
| [bank-sign](../web/studies/bank-sign.webp) | `docs/rounds/opus-r26/f0906_dev.jpg` (1170, 90, 390, 445) + `docs/rounds/opus-r27/f0906_dev.jpg` (1170, 90, 390, 445) |
| [awning-street](../web/studies/awning-street.webp) | `pkg1_crowd_stalls_spray/1_awning_f1150.jpg` |
| [awning-return](../web/studies/awning-return.webp) | `pkg1_crowd_stalls_spray/1_awning_f1260.jpg` |
| [awning-menu](../web/studies/awning-menu.webp) | `docs/rounds/opus-r26/f1150_dev.jpg` (1376, 140, 544, 321) + `docs/rounds/opus-r27/f1150_dev.jpg` (1376, 140, 544, 321) |
| [awning-cafe](../web/studies/awning-cafe.webp) | `docs/rounds/opus-r26/f0540_dev.jpg` (260, 198, 575, 252) + `docs/rounds/opus-r27/f0540_dev.jpg` (260, 198, 575, 252) |
| [pack-start](../web/studies/pack-start.webp) | `pkg1_crowd_stalls_spray/evidence/c0_1150.jpg` (0, 0, 803, 990) + `pkg1_crowd_stalls_spray/evidence/c1_1150.jpg` (0, 0, 803, 990) + `pkg1_crowd_stalls_spray/evidence/c2_1150.jpg` (0, 0, 803, 990) |
| [pack-shoulder](../web/studies/pack-shoulder.webp) | `pkg1_crowd_stalls_spray/evidence/c0_1060.jpg` / `pkg1_crowd_stalls_spray/evidence/c1_1060.jpg` / `pkg1_crowd_stalls_spray/evidence/c2_1060.jpg` |
| [pack-load](../web/studies/pack-load.webp) | `pkg1_crowd_stalls_spray/evidence/c3_dark.jpg` (0, 0, 500, 995) + `pkg1_crowd_stalls_spray/evidence/c3_sling.jpg` (0, 0, 500, 995) |
| [pack-clear](../web/studies/pack-clear.webp) | `pkg1_crowd_stalls_spray/evidence/film1_queue_f1150.jpg` |
| [pack-black](../web/studies/pack-black.webp) | `pkg1_crowd_stalls_spray/evidence/film2_queue_f1150.jpg` |
| [pack-sides](../web/studies/pack-sides.webp) | `pkg1_crowd_stalls_spray/2_queue_f1150.jpg` |
| [pack-dark](../web/studies/pack-dark.webp) | `docs/rounds/opus-r26/f1150_dev.jpg` (1158, 374, 488, 613) + `docs/rounds/opus-r27/f1150_dev.jpg` (1158, 374, 488, 613) |
| [shirt-clay](../web/studies/shirt-clay.webp) | `pkg1_crowd_stalls_spray/evidence/c0_vendor.jpg` (170, 0, 888, 780) + `pkg1_crowd_stalls_spray/evidence/c1_vendor.jpg` (170, 0, 888, 780) + `pkg1_crowd_stalls_spray/evidence/c4_vendor.jpg` (170, 0, 888, 780) |
| [shirt-close](../web/studies/shirt-close.webp) | `pkg1_crowd_stalls_spray/2_vendor_f1150.jpg` |
| [shirt-customer](../web/studies/shirt-customer.webp) | `pkg1_crowd_stalls_spray/2_customer_f1060.jpg` |
| [shirt-done](../web/studies/shirt-done.webp) | `docs/rounds/opus-r26/f1150_dev.jpg` (1610, 398, 310, 266) + `docs/rounds/opus-r27/f1150_dev.jpg` (1610, 398, 310, 266) |
| [dash-open](../web/studies/dash-open.webp) | `pkg1_crowd_stalls_spray/3_rain_cab_f0470.jpg` |
| [dash-wires](../web/studies/dash-wires.webp) | `pkg1_crowd_stalls_spray/3_rain_cab_f0540.jpg` |
| [dash-finish](../web/studies/dash-finish.webp) | `docs/rounds/opus-r26/f0540_dev.jpg` (1195, 540, 670, 415) / `docs/rounds/opus-r27/f0540_dev.jpg` (1195, 540, 670, 415) |
| [fan-steps](../web/studies/fan-steps.webp) | `pkg1_crowd_stalls_spray/evidence/spray_steps_f0540.jpg` |
| [fan-tyre](../web/studies/fan-tyre.webp) | `pkg1_crowd_stalls_spray/3_wheel_f0540.jpg` |
| [fan-road](../web/studies/fan-road.webp) | `docs/rounds/opus-r26/f0540_dev.jpg` (1190, 728, 559, 303) + `docs/rounds/opus-r27/f0540_dev.jpg` (1190, 728, 559, 303) |
| [carton-paper](../web/studies/carton-paper.webp) | `pkg1_crowd_stalls_spray/evidence/pharmacy_stock_mats_f1060.jpg` |
| [carton-width](../web/studies/carton-width.webp) | `pkg1_crowd_stalls_spray/4_pharmacy_f1060.jpg` |
| [carton-roof](../web/studies/carton-roof.webp) | `pkg1_crowd_stalls_spray/4_pharmacy_f0540.jpg` |
| [carton-lamps](../web/studies/carton-lamps.webp) | `pkg1_crowd_stalls_spray/full_f1060_r27.jpg` (1220, 380, 680, 325) + `pkg5_merged_previews/f1060_dev.jpg` (1220, 380, 680, 325) |
| [lace-card](../web/studies/lace-card.webp) | `pkg4_interior_craft/studies/base_lace_clay.png` + `pkg4_interior_craft/studies/t1_lace_clay.png` |
| [lace-loops](../web/studies/lace-loops.webp) | `pkg4_interior_craft/studies/base_lace.png` + `pkg4_interior_craft/studies/t1_lace.png` |
| [lace-pinch](../web/studies/lace-pinch.webp) | `pkg4_interior_craft/studies/t2_lace.png` + `pkg4_interior_craft/studies/t2_lace_a.png` |
| [lace-flank](../web/studies/lace-flank.webp) | `pkg4_interior_craft/studies/t3_lace.png` + `pkg4_interior_craft/studies/t4_lace.png` |
| [lace-four](../web/studies/lace-four.webp) | `pkg4_interior_craft/i01_antimacassar_r26_r27_r27patched_gold.jpg` |
| [lace-kitchen](../web/studies/lace-kitchen.webp) | `pkg4_interior_craft/i02_cabinet_lace_r26_patched.jpg` |
| [lace-console](../web/studies/lace-console.webp) | `pkg4_interior_craft/i03_console_lace_r26_patched.jpg` |
| [lace-finish](../web/studies/lace-finish.webp) | `docs/rounds/opus-r26/i01_living.jpg` (1550, 465, 370, 342) + `docs/rounds/opus-r27/i01_living.jpg` (1550, 465, 370, 342) |
| [screen-grid](../web/studies/screen-grid.webp) | `pkg4_interior_craft/studies/base_nook_clay.png` + `pkg4_interior_craft/studies/t2_nook_clay.png` |
| [screen-close](../web/studies/screen-close.webp) | `pkg4_interior_craft/i01_screen_joints_3x_r26_r27.jpg` |
| [screen-light](../web/studies/screen-light.webp) | `pkg4_interior_craft/studies/base_nook.png` + `pkg4_interior_craft/studies/t2_nook.png` + `pkg4_interior_craft/studies/t3_nook.png` |
| [screen-bends](../web/studies/screen-bends.webp) | `pkg4_interior_craft/i01_nook_chair_hoops_r26_r27_gold.jpg` |
| [screen-test](../web/studies/screen-test.webp) | `pkg4_interior_craft/i01_nook_screen_r26_r27_gold.jpg` |
| [screen-change](../web/studies/screen-change.webp) | `pkg4_interior_craft/checks/i01_difference_x4_r26_vs_r27.png` |
| [screen-finish](../web/studies/screen-finish.webp) | `docs/rounds/opus-r26/i01_living.jpg` (140, 0, 700, 551) + `docs/rounds/opus-r27/i01_living.jpg` (140, 0, 700, 551) |
| [polish-board](../web/studies/polish-board.webp) | `pkg5_merged_previews/evidence/crops_w1/f0078_a.jpg` (0, 480, 800, 340) + `pkg5_merged_previews/evidence/crops_b1/f0078_a.jpg` (0, 480, 800, 340) |
| [polish-grain](../web/studies/polish-grain.webp) | `pkg5_merged_previews/evidence/crops_b2/f0078_a.jpg` (0, 480, 800, 340) + `pkg5_merged_previews/evidence/crops_b3/f0078_a.jpg` |
| [polish-print](../web/studies/polish-print.webp) | `pkg5_merged_previews/evidence/sheets/book.jpg` |
| [polish-book](../web/studies/polish-book.webp) | `docs/rounds/opus-r26/i01_living.jpg` (415, 624, 921, 300) / `docs/rounds/opus-r27/i01_living.jpg` (415, 624, 921, 300) |
| [rail-gloss](../web/studies/rail-gloss.webp) | `pkg4_interior_craft/studies/d0.png` + `pkg4_interior_craft/studies/dA.png` + `pkg4_interior_craft/studies/dB.png` |
| [rail-lamp](../web/studies/rail-lamp.webp) | `pkg4_interior_craft/i03_door_bolection_r26_patched_gold.jpg` |
| [rail-shoes](../web/studies/rail-shoes.webp) | `pkg5_merged_previews/evidence/crops_w1/f0420_a.jpg` (130, 650, 372, 265) + `pkg5_merged_previews/evidence/crops_b1/f0420_a.jpg` (130, 650, 372, 265) + `pkg5_merged_previews/evidence/crops_b2/f0420_a.jpg` (130, 650, 372, 265) + `pkg5_merged_previews/evidence/crops_b3/f0420_a.jpg` (130, 650, 372, 265) |
| [rail-result](../web/studies/rail-result.webp) | `docs/rounds/opus-r26/i03_hallway.jpg` (709, 435, 472, 497) + `docs/rounds/opus-r27/i03_hallway.jpg` (709, 435, 472, 497) |
| [aisle-light](../web/studies/aisle-light.webp) | `pkg5_merged_previews/evidence/crops_w1/f0355_a.jpg` (0, 379, 540, 390) + `pkg5_merged_previews/evidence/crops_b1/f0355_a.jpg` (0, 379, 540, 390) + `pkg5_merged_previews/evidence/crops_b2/f0355_a.jpg` (0, 379, 540, 390) + `pkg5_merged_previews/evidence/crops_b3/f0355_a.jpg` (0, 379, 540, 390) |
| [aisle-finish](../web/studies/aisle-finish.webp) | `docs/rounds/opus-r26/i02_kitchenette.jpg` (636, 568, 640, 512) + `docs/rounds/opus-r27/i02_kitchenette.jpg` (636, 568, 640, 512) |
| [glass-brown](../web/studies/glass-brown.webp) | `pkg5_merged_previews/evidence/crops_w1/f0470_a.jpg` (0, 0, 570, 735) + `pkg5_merged_previews/evidence/crops_b1/f0470_a.jpg` (0, 0, 570, 735) + `pkg5_merged_previews/evidence/crops_b2/f0470_a.jpg` (0, 0, 570, 735) |
| [glass-both](../web/studies/glass-both.webp) | `docs/rounds/opus-r26/i02_kitchenette.jpg` (700, 171, 363, 405) + `docs/rounds/opus-r27/i02_kitchenette.jpg` (700, 171, 363, 405) / `docs/rounds/opus-r26/i03_hallway.jpg` (773, 104, 363, 405) + `docs/rounds/opus-r27/i03_hallway.jpg` (773, 104, 363, 405) |
| [glass-pits](../web/studies/glass-pits.webp) | `docs/rounds/opus-r26/i04_threshold.jpg` (8, 0, 641, 822) + `docs/rounds/opus-r27/i04_threshold.jpg` (8, 0, 641, 822) |
| [tile-wall](../web/studies/tile-wall.webp) | `pkg5_merged_previews/evidence/crops_b1/f1260_a.jpg` (1440, 0, 480, 459) + `pkg5_merged_previews/evidence/crops_b2/f1260_a.jpg` (1440, 0, 480, 459) + `pkg5_merged_previews/evidence/crops_b3/f1260_a.jpg` (1440, 0, 480, 459) |
| [tile-step](../web/studies/tile-step.webp) | `docs/rounds/opus-r26/f1260_dev.jpg` (619, 691, 1301, 389) / `docs/rounds/opus-r27/f1260_dev.jpg` (619, 691, 1301, 389) |

</details>

### Round 26 evidence

Compare the [Round 26 stills](rounds/opus-r26/) with [Round 25](rounds/opus-r25/). Production 10793–10993 and the working sources in the [joint review](GLOSSARY.md#round-26-joint-review--1-january-2027) cover the brackets, the failed first render, the clean second render and the votes. Check the scene with `git show c0b805d:<path>`. The 180 preserved files included 111 candidate images, zero pixel repeats and 65 close pairs. The gallery uses 86 new lossless WebPs with 136 inputs. The [captions](../web/studies.mjs) distinguish the working views, the scored stills and the references. The earlier galleries retain their own dates.

| Decision and sources | Sequence, result and cover |
| --- | --- |
| **Rain.** [Opus-R26 Wave 1 Pkg 4 (Opus 5.6 XHigh): i01 Window Droplets Bracket, ...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A04658175-9f14-471d-a450-cc03fdd426ce) 0, 143, 184 and 212. Production 10803. | Open drops reflected the orange room light. See [the flat backs](https://github.com/sabrehagen/hong-kong-film-noir/blob/c0b805d/opus_build/core/water.py#L104-L112) and [the pane](https://github.com/sabrehagen/hong-kong-film-noir/blob/c0b805d/opus_build/modules/home.py#L534-L541). The 3,500, 5,500 and rejected 7,500 trials set the number per square metre before the runs clear a path. Compare the middle setting before and after the underside correction. Runs fell from 120 to 72 per metre and threads from 215 to 130. In the window study the orange spots fell from 31.6 to 2.2 per 10,000 pixels. Fine detail went from 0.672 to 0.862, just below the target of 0.88. The scored window crop makes the drops clearer on the card than the final plate. The separate kitchen “window” file shows a painting. |
| **Tea and furniture.** Same interior study, plus [Opus-R26 Wave 2 Pkg 5 (Opus 5.6 XHigh): Master Shaders, Footway/Grade...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A4bde37d4-c094-4430-a12e-036b90794f60) 164 and 339, activity 313. Production 10461–10464, 10744, 10803 and 10855. | The pot study uses the profile, overhead wireframe, enlarged glaze, reference and six tests of the lid edge. Red is the lid and blue the pot. Keep edge aliasing as a possible explanation. The living room lost 0–3 last round. Compare the smooth, faceted and striped arms, the five finishes, the medium and subtle pair and the scored arm. The team chose subtle. The whole room won 2–1, with voters citing rain and the handle too. Use the finished handle and the nearer arm on their cards. Keep earlier chair attempts in Git and the full plates in Rounds. |
| **Paving and wall.** Interior study 184–212, combined materials 339, preview 78–79, production 10803 and 10855. | Hide the pools to locate the black rectangles. The [water shader](https://github.com/sabrehagen/hong-kong-film-noir/blob/c0b805d/opus_build/core/mats.py#L861-L868) uses the reciprocal refractive index on the underside in the forecourt. The first small test moved from −0.280 to −0.135 EV. The combined tests also changed the wet pavers. The footway moved from −0.81 to −0.28 EV in the corridor and from −0.61 to −0.01 EV looking back. Keep those separate from the wall’s half tiles and the mortar in a texture photograph. All three surface attempts survive. The raw scan contact sheet stays private. The two scored details show the repaired areas better than the full views. |
| **Roof.** Production 10007–10013, 10397, 10612–10639, 10793 and 10834. [Opus-R26 Wave 1 Pkg 2 (Opus 5.6 XHigh): Stamped Taxi Roof Trim Bracke...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A98828a5d-d8eb-4c7a-a121-e395d4044b2a) 0 and 224, activities 204–219. | The filmmaker first wanted a complete rim, then felt the roof looked overdone. The team picked A, a stamped flange above the doors. B looked like wire. The complete wrap in the plain model was an option only. Compare Round 22, Round 25, A, B and the reference, with no reference column in the clay test. The post is unchanged. The earlier angle result of 0.0082° was not reproduced with different sampling. The three dark slope maps are omitted in favour of the matched stripe check. Keep the painted post cover and the scored side view for the roof. No filmmaker confirmation arrived. |
| **Taxi lights and spray.** Same taxi study 178, 190, 224 and activities 81–219. [Opus-R26 Pre-Render Blind Lens F Preview Gate (GPT-6.3-Astra XHigh)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A72af657e-3495-41b0-9134-3b4b14b3fbcd) 25, 78 and 79. | The original rear lenses were grey-green. Look for the chambers beside the plate and remaining lack of mud along the sill. Use the scored lamp crop on the card. Spray columns run E, G, H, I, then J, K, M, then N and O, with three tests down each. The next six compare P above and Q below. The first test on the lower row won over the rejected haze. At 1.11 m/s the fitted splash reached about 9 cm against 33 cm in the reference. Keep both moving previews and the scored tyre as cover. The separate full previews repeat the plate. |
| **Coin, signs and fittings.** [Opus-R26 Wave 1 Pkg 3 (Opus 5.6 XHigh): Shot 03 Pawn Bat Wing-Ribs, B...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A812845fd-a118-43a9-b89d-cd466e63baaf) 0 and 171, activities 160–167. Production 10811 and 10904–10913. | The bat already had two ribs per wing. The glass went from about 13 to 18 mm across. The square recess is about 60 mm deep. Two smoother finishes failed. The creased leaf brought the flank up from 116 to 152 in the test. In the endpoint overlay red marks open ends including two loose rods, green seated members and blue four welded tips. Hidden ends are included. The 22 consisted of 20 girder ends and two rods. Cables were already seated. Compare the two views of bolted channels and the scored rear. The first render clipped two pixels on the bolts. The full rerun passed after the change to steel. The Wing On lettering moved down clear of the soot. The bat, mounted cases and full canopy have separate covers. |
| **Rainwear.** [Opus-R26 Wave 1 Pkg 1 (Opus 5.6 XHigh): Human Anatomy, Tailored Capes...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A9313cf01-32ad-4f28-8958-d99b322d24ea) 185–209, 238, 246–258 and 273–284. Production 10821. | The studio and street tests show the cook’s hard temple, the olive hood before and after the round lap, a protruding strap, the customer’s jaw, the dark hood, waving hems and the cuff on the umbrella shaft. Use the enlarged customer profile, scored sleeve, nearest shoulders and doorway queue on the four cards. The round spot at far left is a scooter mirror about a metre in front of the walker. The mirror view predates a strap-only change. The navy coats needed a separate hair check. The preview still found the grip hard to distinguish. Avoid attributing the studio enlargement to a scored shot. |
| **Gutter, floor, door and reflections.** Combined materials 0, 136, 164, 313 and 339. Production 10855, 10962. | Compare the crumbly, plastic and chosen yellow surfaces and then the scored rings. Keep the two diagonal gold streaks, the narrow test below the road limit and the chosen softer version. The stricter comparison found lost detail there. The hall tile test narrowed a 0.54 stop gap to 0.09. The wide comparison region in the judging pack measures a different area. Two voters missed the wear in the older floor. The kitchen lost 1–2 and the hall split 1–1–1. The threshold won 2–1, with a dissent on the wired pane. Use the scored details of the rings, road, kick rail and pane. |
| **Judging and follow-up.** Production 10859–10993, voters 113, 108 and 150, judges 144, 179 and 176 and all six cross-reviews in the [joint review](GLOSSARY.md#round-26-joint-review--1-january-2027). | All street views won 3–0. Removing the ballot exposed to branch and commit clues leaves 15–4–1. The seven major initial findings came from Opus. The first three reports had no critical or major shape issue. A later review raised the real taxi badge against the contract. Keep this question, the disputed dryness by 408, the gold patch and the evidence limits open. The local comparison allowed every tile to change. The regional one found 150 undeclared tiles and a loss of detail. Keep both results together. |

The [four plates](../web/rounds.mjs) each have three columns, Round 25, Round 26 and the reference. Each panel is 648 pixels wide. The first begins at x = 16 and y = 142. Skip ten pixels between columns and 32 between rows. The [pixel test](../web/tests/archive.spec.js) checks all 45 panels. The finished sign front and rear, taxi panorama, living room, optics and judging material now use Round 26. Older originals remain in Git. The kitchen and hall tests below are separate from the scored living room. The private cuts, unverified material sources, raw measurements and unlabelled enlargements are outside the site.

<details>
<summary>Round 26 working originals for the 86 lossless studies</summary>

Read the 136 source selections in panel order. Paths start in the frozen previews unless they begin with `docs/`. Numbers in parentheses are left, top, width and height in pixels. Multi-row sheets read across, then down, except for the explicitly labelled spray columns. For the people and canopy studies the boxes omit baked-in captions, dividers and unused blank space. The original studio sheets and measurements remain in the handoff.

| Study | Original panels |
| --- | --- |
| [cash-check](../web/studies/cash-check.webp) | `docs/rounds/opus-r25/f0906_dev.jpg` (747, 178, 314, 254) + `docs/rounds/opus-r26/f0906_dev.jpg` (747, 178, 314, 254) |
| [cash-face](../web/studies/cash-face.webp) | `pkg3_signs_canopy/shot03_pawn_coin_wingribs_r26.jpg` (0, 44, 3840, 845) |
| [cash-merged](../web/studies/cash-merged.webp) | `pkg5_merged/comparisons/shot03_coin_shot05_lamps_r26.jpg` (0, 540, 2880, 1067) |
| [cash-reject](../web/studies/cash-reject.webp) | `pkg3_signs_canopy/coin_mats_lower_roughness_rejected.png` (0, 0, 3000, 880) |
| [cash-well](../web/studies/cash-well.webp) | `pkg3_signs_canopy/shot03_pawn_coin_wingribs_r26.jpg` (0, 933, 3840, 803) |
| [drops-density](../web/studies/drops-density.webp) | `pkg4_home_interior/studies/window_R26A_n3500.jpg` + `pkg4_home_interior/studies/window_variantB_before_rivulet_winding_fix.jpg` + `pkg4_home_interior/studies/window_variantC_n7500_r150_rejected_over_brief.jpg` |
| [drops-final](../web/studies/drops-final.webp) | `docs/rounds/opus-r25/i01_living.jpg` (1500, 82, 360, 408) + `docs/rounds/opus-r26/i01_living.jpg` (1500, 82, 360, 408) |
| [drops-shell](../web/studies/drops-shell.webp) | `pkg4_home_interior/studies/window_6x_r25_left_closed_lens_first_pass_right.jpg` (0, 0, 1560, 900) |
| [drops-winding](../web/studies/drops-winding.webp) | `pkg4_home_interior/studies/window_variantB_before_rivulet_winding_fix.jpg` + `pkg4_home_interior/studies/window_R26B_n5500_installed.jpg` |
| [drops-window](../web/studies/drops-window.webp) | `pkg4_home_interior/i01_window_droplets_bracket_r26.jpg` (0, 0, 3000, 1447) |
| [ear-done](../web/studies/ear-done.webp) | `docs/rounds/opus-r25/i01_living.jpg` (880, 610, 300, 198) + `docs/rounds/opus-r26/i01_living.jpg` (880, 610, 300, 198) |
| [ear-grade](../web/studies/ear-grade.webp) | `pkg4_home_interior/studies/teapot_outline_8x_grade_ablation_all_nosharp_nograin_noz_nopunch_nospread.jpg` (0, 0, 1800, 960) |
| [ear-reference](../web/studies/ear-reference.webp) | `pkg4_home_interior/i01_teapot_armchair_r26.jpg` (0, 0, 3000, 762) |
| [ear-study](../web/studies/ear-study.webp) | `pkg4_home_interior/studies/teapot_4x_r25.jpg` + `pkg4_home_interior/studies/teapot_4x_r26.jpg` |
| [ear-wire](../web/studies/ear-wire.webp) | `pkg4_home_interior/studies/teapot_wire_scan_r25.png` + `pkg4_home_interior/studies/teapot_wire_ear_r26.png` |
| [faces-cook](../web/studies/faces-cook.webp) | `pkg1_humans_garments/shot05_vendor_darkpack_hoods_r26.jpg` (0, 1436, 664, 680) + `pkg1_humans_garments/shot05_vendor_darkpack_hoods_r26.jpg` (672, 1436, 664, 680) |
| [faces-done](../web/studies/faces-done.webp) | `docs/rounds/opus-r25/f1060_dev.jpg` (145, 428, 516, 362) + `docs/rounds/opus-r26/f1060_dev.jpg` (145, 428, 516, 362) |
| [faces-hood](../web/studies/faces-hood.webp) | `pkg1_humans_garments/shot04_blacksling_olive_umbrella_r26.jpg` (0, 688, 637, 720) + `pkg1_humans_garments/shot04_blacksling_olive_umbrella_r26.jpg` (645, 688, 637, 720) |
| [faces-jaw](../web/studies/faces-jaw.webp) | `pkg1_humans_garments/shot04_blacksling_olive_umbrella_r26.jpg` (1290, 688, 506, 720) + `pkg1_humans_garments/shot04_blacksling_olive_umbrella_r26.jpg` (1804, 688, 506, 720) |
| [faces-stall](../web/studies/faces-stall.webp) | `pkg1_humans_garments/evidence/a1_stall_f1060_k3.jpg` (0, 0, 1470, 1170) |
| [faces-temple](../web/studies/faces-temple.webp) | `pkg1_humans_garments/evidence/01_vendor_olive_before_final_fix.jpg` (0, 0, 2400, 1200) + `pkg1_humans_garments/evidence/02_vendor_sideburns_hood_round_lap_rejected.jpg` (0, 0, 2400, 800) · 1 column |
| [faces-trial](../web/studies/faces-trial.webp) | `pkg1_humans_garments/evidence/a2_stall_f1060_k2.jpg` (0, 0, 980, 540) |
| [flange-clay](../web/studies/flange-clay.webp) | `pkg2_taxi_spray/taxi_roof_gutter_clay_r26.jpg` (0, 34, 3040, 2405) |
| [flange-done](../web/studies/flange-done.webp) | `docs/rounds/opus-r25/f1060_dev.jpg` (853, 527, 718, 198) + `docs/rounds/opus-r26/f1060_dev.jpg` (853, 527, 718, 198) · 1 column |
| [flange-option](../web/studies/flange-option.webp) | `pkg2_taxi_spray/evidence/gutter_full_wrap_option_clay.jpg` (0, 34, 1800, 1710) |
| [flange-paint](../web/studies/flange-paint.webp) | `pkg2_taxi_spray/taxi_roof_gutter_bracket_r26.jpg` (0, 34, 3800, 821) |
| [flange-post](../web/studies/flange-post.webp) | `pkg2_taxi_spray/taxi_cpillar_recheck_r26.jpg` (0, 34, 2800, 1329) |
| [floor-long](../web/studies/floor-long.webp) | `docs/rounds/opus-r25/i02_kitchenette.jpg` (585, 562, 625, 518) + `docs/rounds/opus-r26/i02_kitchenette.jpg` (585, 562, 625, 518) |
| [floor-near](../web/studies/floor-near.webp) | `docs/rounds/opus-r25/i03_hallway.jpg` (710, 572, 511, 508) + `docs/rounds/opus-r26/i03_hallway.jpg` (710, 572, 511, 508) |
| [floor-rail](../web/studies/floor-rail.webp) | `pkg5_merged/comparisons/i02_i03_corridor_kickrail_r26.jpg` (0, 1230, 2880, 1251) |
| [floor-study](../web/studies/floor-study.webp) | `pkg5_merged/comparisons/i02_i03_corridor_kickrail_r26.jpg` (0, 0, 2880, 1230) |
| [folds-bottom](../web/studies/folds-bottom.webp) | `pkg1_humans_garments/shot01_shot04_cape_hems_r26.jpg` (0, 1176, 1607, 720) + `pkg1_humans_garments/shot01_shot04_cape_hems_r26.jpg` (1615, 1176, 1607, 720) · 1 column |
| [folds-finish](../web/studies/folds-finish.webp) | `docs/rounds/opus-r25/f1060_dev.jpg` (1350, 460, 555, 316) + `docs/rounds/opus-r26/f1060_dev.jpg` (1350, 460, 555, 316) |
| [folds-first](../web/studies/folds-first.webp) | `pkg1_humans_garments/evidence/a1_disp_f1060_k3.jpg` (0, 0, 1620, 840) |
| [folds-grip](../web/studies/folds-grip.webp) | `pkg1_humans_garments/evidence/a2_disp_f1060_k3.jpg` (0, 0, 1020, 480) |
| [folds-haul](../web/studies/folds-haul.webp) | `pkg1_humans_garments/shot05_vendor_darkpack_hoods_r26.jpg` (0, 668, 818, 720) + `pkg1_humans_garments/shot05_vendor_darkpack_hoods_r26.jpg` (826, 668, 818, 720) |
| [folds-hems](../web/studies/folds-hems.webp) | `docs/rounds/opus-r25/f0540_dev.jpg` (292, 439, 715, 290) + `docs/rounds/opus-r26/f0540_dev.jpg` (292, 439, 715, 290) · 1 column |
| [folds-lap](../web/studies/folds-lap.webp) | `pkg1_humans_garments/evidence/02_vendor_sideburns_hood_round_lap_rejected.jpg` (0, 800, 2400, 800) + `pkg1_humans_garments/evidence/03_hood_diagonal_folds_kept.jpg` (0, 0, 2400, 800) · 1 column |
| [folds-mirror](../web/studies/folds-mirror.webp) | `pkg1_humans_garments/shot05_vendor_darkpack_hoods_r26.jpg` (0, 2164, 736, 660) + `pkg1_humans_garments/shot05_vendor_darkpack_hoods_r26.jpg` (744, 2164, 736, 660) |
| [folds-shaft](../web/studies/folds-shaft.webp) | `pkg1_humans_garments/shot04_blacksling_olive_umbrella_r26.jpg` (0, 1456, 1187, 620) + `pkg1_humans_garments/shot04_blacksling_olive_umbrella_r26.jpg` (1195, 1456, 1187, 620) · 1 column |
| [folds-stall](../web/studies/folds-stall.webp) | `docs/rounds/opus-r25/f1150_dev.jpg` (1336, 370, 576, 624) + `docs/rounds/opus-r26/f1150_dev.jpg` (1336, 370, 576, 624) |
| [folds-strap](../web/studies/folds-strap.webp) | `pkg1_humans_garments/evidence/04_strap_dash_defect.jpg` (0, 0, 1600, 800) + `pkg1_humans_garments/evidence/05_strap_dash_fixed.jpg` (0, 0, 1600, 800) · 1 column |
| [lamp-last](../web/studies/lamp-last.webp) | `docs/rounds/opus-r25/f1150_dev.jpg` (0, 601, 515, 240) + `docs/rounds/opus-r26/f1150_dev.jpg` (0, 601, 515, 240) |
| [lamp-merged](../web/studies/lamp-merged.webp) | `pkg5_merged/comparisons/shot03_coin_shot05_lamps_r26.jpg` (0, 1607, 2880, 630) |
| [lamp-ribs](../web/studies/lamp-ribs.webp) | `pkg2_taxi_spray/taxi_tail_lamps_r26.jpg` (0, 34, 3750, 1077) |
| [lamp-stock](../web/studies/lamp-stock.webp) | `pkg2_taxi_spray/evidence/modules_with_stock_mats.jpg` (0, 0, 1100, 364) |
| [lane-cab](../web/studies/lane-cab.webp) | `pkg5_merged/evidence/shot04_lane_before_adopted_strongest.jpg` (0, 0, 2013, 165) |
| [lane-done](../web/studies/lane-done.webp) | `docs/rounds/opus-r25/f1150_dev.jpg` (640, 585, 536, 495) + `docs/rounds/opus-r26/f1150_dev.jpg` (640, 585, 536, 495) |
| [lane-lean](../web/studies/lane-lean.webp) | `pkg5_merged/evidence/shot05_ribbons_R25_slantedA_slantedB_Gold.jpg` (0, 0, 1488, 322) |
| [lane-narrow](../web/studies/lane-narrow.webp) | `pkg5_merged/evidence/shot05_ribbons_R25_narrow_adopted_Gold.jpg` (0, 0, 1488, 322) |
| [pane-graze](../web/studies/pane-graze.webp) | `pkg5_merged/evidence/i04_pane_R25_R26_Gold.jpg` (0, 0, 1728, 648) |
| [pane-light](../web/studies/pane-light.webp) | `docs/rounds/opus-r25/i04_threshold.jpg` (0, 196, 641, 780) + `docs/rounds/opus-r26/i04_threshold.jpg` (0, 196, 641, 780) |
| [pool-final](../web/studies/pool-final.webp) | `docs/rounds/opus-r25/f1260_dev.jpg` (126, 866, 940, 214) + `docs/rounds/opus-r26/f1260_dev.jpg` (126, 866, 940, 214) · 1 column |
| [pool-hide](../web/studies/pool-hide.webp) | `pkg4_home_interior/studies/forecourt_r25.jpg` + `pkg4_home_interior/studies/forecourt_r25_court_pools_hidden.jpg` + `pkg4_home_interior/studies/forecourt_patched_pool_fresnel.jpg` · 1 column |
| [pool-queue](../web/studies/pool-queue.webp) | `pkg5_merged/comparisons/shot05_shot06_footways_r26.jpg` (0, 0, 2880, 1000) |
| [pool-step](../web/studies/pool-step.webp) | `pkg5_merged/comparisons/shot05_shot06_footways_r26.jpg` (0, 1000, 2880, 1000) |
| [pool-study](../web/studies/pool-study.webp) | `pkg4_home_interior/shot06_brick_slivers_forecourt_r26.jpg` (0, 830, 3000, 283) |
| [ring-wet](../web/studies/ring-wet.webp) | `docs/rounds/opus-r25/f0744_dev.jpg` (1120, 0, 732, 310) + `docs/rounds/opus-r26/f0744_dev.jpg` (1120, 0, 732, 310) · 1 column |
| [sill-dust](../web/studies/sill-dust.webp) | `pkg2_taxi_spray/taxi_sill_grime_r26.jpg` (0, 34, 3750, 926) |
| [spray-cloud](../web/studies/spray-cloud.webp) | `pkg2_taxi_spray/evidence/splash_trials/rejected_haze_version.png` (0, 0, 958, 478) |
| [spray-compare](../web/studies/spray-compare.webp) | `pkg2_taxi_spray/shot01_wheel_splash_r26.jpg` (0, 34, 3750, 1327) |
| [spray-done](../web/studies/spray-done.webp) | `docs/rounds/opus-r25/f0540_dev.jpg` (1300, 704, 537, 339) + `docs/rounds/opus-r26/f0540_dev.jpg` (1300, 704, 537, 339) |
| [spray-drops](../web/studies/spray-drops.webp) | `pkg2_taxi_spray/evidence/splash_trials/haze_vs_drops_p1-p3_q1-q3.jpg` (0, 34, 2700, 898) |
| [spray-early](../web/studies/spray-early.webp) | `pkg2_taxi_spray/evidence/splash_trials/trial_e.jpg` + `pkg2_taxi_spray/evidence/splash_trials/trial_g.jpg` + `pkg2_taxi_spray/evidence/splash_trials/trial_h.jpg` + `pkg2_taxi_spray/evidence/splash_trials/trial_i.jpg` |
| [spray-fog](../web/studies/spray-fog.webp) | `pkg2_taxi_spray/evidence/splash_trials/trial_n.jpg` + `pkg2_taxi_spray/evidence/splash_trials/trial_o.jpg` |
| [spray-pass](../web/studies/spray-pass.webp) | `pkg2_taxi_spray/evidence/frames/R26_f0555.png` + `pkg2_taxi_spray/evidence/frames/R26_f0580.png` |
| [spray-wake](../web/studies/spray-wake.webp) | `pkg2_taxi_spray/evidence/splash_trials/trial_j.jpg` + `pkg2_taxi_spray/evidence/splash_trials/trial_k.jpg` + `pkg2_taxi_spray/evidence/splash_trials/trial_m.jpg` |
| [steel-arms](../web/studies/steel-arms.webp) | `pkg3_signs_canopy/shot03_cables_wingon_r26.jpg` (0, 1168, 3840, 540) |
| [steel-back](../web/studies/steel-back.webp) | `pkg3_signs_canopy/shot03_cables_wingon_r26.jpg` (0, 1752, 3840, 540) |
| [steel-bolts](../web/studies/steel-bolts.webp) | `docs/rounds/opus-r25/proof_seafood_rear.jpg` (398, 534, 944, 327) + `docs/rounds/opus-r26/proof_seafood_rear.jpg` (398, 534, 944, 327) · 1 column |
| [steel-box](../web/studies/steel-box.webp) | `pkg3_signs_canopy/shot03_cables_wingon_r26.jpg` (0, 2336, 3840, 772) |
| [steel-ends](../web/studies/steel-ends.webp) | `pkg3_signs_canopy/shot03_cables_wingon_r26.jpg` (0, 44, 3840, 1080) |
| [steel-letter](../web/studies/steel-letter.webp) | `pkg3_signs_canopy/shot03_cables_wingon_r26.jpg` (1920, 3152, 1920, 610) |
| [steel-mark](../web/studies/steel-mark.webp) | `docs/rounds/opus-r25/f0906_dev.jpg` (567, 155, 265, 490) + `docs/rounds/opus-r26/f0906_dev.jpg` (567, 155, 265, 490) |
| [stud-done](../web/studies/stud-done.webp) | `docs/rounds/opus-r25/f0744_dev.jpg` (768, 333, 695, 295) + `docs/rounds/opus-r26/f0744_dev.jpg` (768, 333, 695, 295) · 1 column |
| [stud-pit](../web/studies/stud-pit.webp) | `pkg5_merged/evidence/shot02_tactile_R25_rejected-coarse_Gold.jpg` (0, 0, 1800, 320) |
| [stud-rings](../web/studies/stud-rings.webp) | `pkg5_merged/comparisons/shot02_rings_tactile_r26.jpg` (0, 0, 2880, 1470) |
| [stud-soft](../web/studies/stud-soft.webp) | `pkg5_merged/evidence/shot02_tactile_adopted_softer_Gold.jpg` (0, 0, 1800, 320) |
| [varnish-curve](../web/studies/varnish-curve.webp) | `pkg4_home_interior/studies/arm_r25_clay_facets_zebra.jpg` + `pkg4_home_interior/studies/arm_r26_clay_facets_zebra.jpg` · 1 column |
| [varnish-done](../web/studies/varnish-done.webp) | `docs/rounds/opus-r25/i01_living.jpg` (1360, 673, 560, 407) + `docs/rounds/opus-r26/i01_living.jpg` (1360, 673, 560, 407) |
| [varnish-levels](../web/studies/varnish-levels.webp) | `pkg5_merged/comparisons/i01_armchair_patina_bracket_r26.jpg` (0, 0, 4000, 680) |
| [varnish-trial](../web/studies/varnish-trial.webp) | `pkg5_merged/evidence/i01_arm_3x_R26-medium.jpg` + `pkg5_merged/evidence/i01_arm_3x_R26-subtle_adopted.jpg` |
| [wall-bond](../web/studies/wall-bond.webp) | `pkg4_home_interior/shot06_brick_slivers_forecourt_r26.jpg` (0, 0, 3000, 828) |
| [wall-cut](../web/studies/wall-cut.webp) | `pkg4_home_interior/studies/brick_3x_r25.jpg` + `pkg4_home_interior/studies/brick_3x_r26_geometry_only.jpg` |
| [wall-done](../web/studies/wall-done.webp) | `docs/rounds/opus-r25/f1260_dev.jpg` (1490, 721, 414, 335) + `docs/rounds/opus-r26/f1260_dev.jpg` (1490, 721, 414, 335) |
| [wall-grit](../web/studies/wall-grit.webp) | `pkg4_home_interior/studies/brick_3x_patch_try1_LO47_HI66_no_grit.jpg` + `pkg4_home_interior/studies/brick_3x_patch_try2_LO48_HI68_too_dark.jpg` + `pkg4_home_interior/studies/brick_3x_patch_try3_LO45_HI66.jpg` |

</details>

### Round 25 evidence

The [production conversation](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/03a92a53-ae3a-40c6-88e1-7a5ab706e979) gives the filmmaker’s words. The [joint review](GLOSSARY.md#round-25-joint-review--1-january-2027) lists each working and judging discussion. All scene checks use `git show 4699b7b:<path>`. Only the ten reviewed stills and the back of the sign in the [Round 25 archive](rounds/opus-r25/) are finished views. The production folder preserved 491 files, including 287 candidate images. There were 13 exact repeats and 261 close pairs. Adding the two film studies gave 358 candidates, 14 repeats and 544 close pairs. The repeated material was seven final street sheets, two provisional shop or window crops, four exterior and apartment frames and the snapshot’s live starting image.

| Decision and evidence | Selection and outcome |
| --- | --- |
| **Shadow.** Production 10396, 10402, 10553, 10656. [Opus-R25 Pkg 4 (Opus 5.6 XHigh): R22-Style Seafood Shadow + Tighter T...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A81bb1cc5-4102-47e5-9a37-358edb39e544) 0–153, especially 88–150. | The filmmaker wanted Round 22’s soft shadow a little closer. The new lighting gallery shows A–G. B and C have the extra drops, D loses them but fills the shorter shadow with red, E narrows the rim, F puts 700 drops back and G shortens the reach further. E won. At frame 906 the measured throws were 89.5, 71.0 and 74.1 mm for Round 22, Round 24 and the chosen test. The change is 17% from Round 22. The corresponding ratios of shadow to lit board were 0.69, 0.47 and 0.68. The smaller red rim and the removed cutout can be checked in [the board material](https://github.com/sabrehagen/hong-kong-film-noir/blob/4699b7b/opus_build/core/mats.py). Use the chosen right-hand enlargement of 酒家 on the card. The last sheet has four columns and a rail. The separate 押 card uses the third column of its own comparison. |
| **Silver paint and the roof.** Production 10397, 10402, 10596, 10612–10639. [Opus-R25 Pkg 1 (Opus 5.6 XHigh): Taxi C-Pillar Audit, Slim Guardrail,...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Aa18332c5-4d78-4847-a7ef-e8eb3669c340) 109 and 311, plates 284–307 and its NOTES. [Opus-R25 Wave 2 Pkg 5 (Opus 5.6 XHigh): Unified Shader \& Lighting Mas...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ac1eb963e-e252-4e3d-baff-7eae426e5aeb) 84, 359 and 373. | The outer panel was the same in Rounds 23 and 24. Rain off left the dents. Flattening the silver removed them. Keep the stripe and subdivision tests separate. The latter failed on its own. Compare the refitted yellow bead and blue rubber, then the model and paint independently. In the two angle maps grey excludes the surround, blue stays near the fitted surface and yellow reaches a quarter degree. Rear root mean square fell from 0.0177° to 0.0082°. One side corner went from 0.295° to 0.331°. The newest street crop shows the result. Keep the earlier pillar and roof galleries as dated evidence. The roof gutter did not change. |
| **Chair and dining nook.** Production 10461, 10464 and 10744. [Opus-R25 Pkg 3 (Opus 5.6 XHigh): Shot 06 Spalls/Gooseneck/Tees \& i01 ...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ad096e3e6-04df-4ffe-87f6-3c2c0e1aa49b) 31–175. Combined materials 77–84, 354, 373. Voters [Opus-R25 Blind A/B #1 (GPT-6.3-Astra XHigh) — Pack 1](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Af4481d56-40a9-4864-a701-10246e78a415) 111, [Opus-R25 Blind A/B #2 (Claude Opus 5.6 XHigh) — Pack 2 (Inverted)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A4533849b-795a-416b-945d-dfc574e0da63) 176 and [Opus-R25 Blind A/B #3 (Gemini Neon XHigh) — Pack 1](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A0cbe6684-a1ff-4f94-abd2-03d1e671eefe) 118. | Keep both rows of three chair tests. The middle of each row shows the rejected depth. The test comparing both arms precedes the matched scored crop and the four-column sheet. The nearer arm in the scored crop is clearer on the card. The filmmaker asked for more wear than Round 24. All three voters explicitly preferred its smoother arm, two by slight margins for the whole view. Pack 1 B and Pack 2 A were Round 24. The panel’s 9.337 went up by 0.034. Two voters also preferred the bigger lamp and visible flowers. The shade shrank by 17%. Lowering its centre 11 mm let light escape onto the wall, so the height stayed put. The living-room window got beads on some of its 215 trails. Keep this glass distinct from the street door. |
| **Rail.** Production 10466, 10469, 10516, 10543 and 10596. Taxi and ground 94–98, 128–130, 291 and 311. | The note can mean either gauge was too thick. The initial brief asked for thinner tubes. Only the lookback reference includes this yellow and black rail. The posts measured about 6.1–7.7% of their height, against 3.9% on the model. The team chose the lower end of the estimated 64–80 mm range. [The build](https://github.com/sabrehagen/hong-kong-film-noir/blob/4699b7b/opus_build/modules/ground.py#L449-L464) uses 64/58/46 mm outside diameters, superseding the provisional 44 mm lower bar at 10543. The filmmaker was told. No reply confirmed the reading before the cutoff. The right-hand scored doorway crop shows a complete post. |
| **Drain, canvas, water and the wall.** Production 10596, 10610, 10656 and 10744. Taxi and ground 157–311. Home and interior 21–110, 148–175. Combined materials 212, 355–356, 373. | The dark wet casting lost the lettering. The worn crowns and rounded shoulders brought it back. Four cloth views show new creases without moving the boots. The yellow studs are wet again. The dissenting voter preferred the older rain rings. The [water treatment](https://github.com/sabrehagen/hong-kong-film-noir/blob/4699b7b/opus_build/core/mats.py) still makes rings. The gutter trials, lane angles, rejected white reflection, queue and steps have separate sheets. At 408 keep all seven attempts at the joint, the old painted halo, four recessed breaks, tee collars, clamps and the 41-point lamp bend. Skip the missed wall crop at frame 1330. The covers show the downward view, the new reflection and exposed brick. |
| **Alley and glass.** Production 10553, 10596, 10656 and 10661. Taxi and ground 292 and 311. Shop window 39–50, 153. Combined materials 84, 357–358, 373. [Opus-R25 Pre-Render Blind Lens F Preview Gate (GPT-6.3-Astra XHigh)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A4631e8ea-db09-441e-bf1f-4f7af1109f7d) 26–51. | The first scooter test left 100 mm to a pedestrian. The chosen spot left 175 mm and about 72% of the opening clear in the study. Compare the step outside with the threshold card. The white scrap beside the rear screen came from wet ground. The first coordinates hit a raincoat. The corrected sample was near (0.499, 0.596). The isolated probe attributed 79% to lamp D, the combined study named lamp C. Keep the shared finding about reflected light and leave the exact split open. The four glass trials start with a flat pane. The street-side frost restored the wire. Use the scored hall crop on the card. The distant kitchen view gained 0.067. The near pane still needs light. |
| **Shops and people.** Production 10553 and 10582. [Opus-R25 Pkg 2 (Opus 5.6 XHigh): Shot 05 Vendor, Cape Drape, Flat Hoo...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ac253c346-4cd6-4c36-abeb-972d86b0b952) 31–246, especially 125–162 and 232–245. Shop window 127–153 and combined materials 358, 373. | The front counter and the deeper Wing On shelves were separate builds. The first window cards hid the stock. Check the new staggered boxes in three camera views and the warmer light in the panorama. Keep the blown chicken, the dark bird with a furry wood grain and the glaze. The final roast comparison and street cover use the third column of the scoring plate. The towel spread too widely in the second fitting. The third folds it onto the collar. The hood rests on the pack. Compare the equal-resolution street pair last. Some earlier close-ups render the right panel at two to four times the resolution. Never infer new droplets from these alone. Eleven framed bays replaced bright squares at the back of the lane. The texture source sheets stay private. |
| **Filmmaker and process.** Production 10612, 10627, 10633, 10635, 10639 and 10674–10678. [Opus-R25 Wave 2 render](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/cf4480bb-c76b-4e8a-a623-c2f453529f6c) 17–33 and 163–202. [Changes across four rounds](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/87e7003b-6648-4839-89c3-3d12e9e6dc7f) 41–52. [Website side quest updates](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/fbba23a7-1b07-429f-b2ad-0d55ce7d1ece) through 2797, unchanged. | The initial judgement that two rounds had made things worse was qualified seven minutes later. The filmmaker saw improvements but felt the explicitly directed changes to the rear pillar and the trim around the roof had gone too far. Earlier versions seemed more natural. Their target of ten starts after Round 25. The separate discussion about four rounds predicts later work and supplies a useful window description. The separate timing discussion corrected a mistaken render estimate. It led to the decision to start production while archiving proceeds. No later site reply changed the earlier Timeline brief. |
| **Detective’s photograph.** [Detective snapshot film effect](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/96a58044-3e4f-49dc-8671-3b1feda5d0d4) 0–165. See 104–140 for the first two looks, 142 for the filmmaker’s decision and 149–165 for the revision. | The static tests use frame 906 from Round 24. The timing strips use the Round 20 walk. Keep the milky flash, revised flash, colour and monochrome pair, grain, pause and revised photograph. The filmmaker asked for colour, a 400 speed film look and a quicker return. The later study has three flash frames, 20 held frames and a 30-frame dissolve. It is moving again by frame 959. Use the chosen colour direction for the cover. No final approval of this duration was recorded. Keep the recordings and movies out. |
| **Atmosphere.** [Restore the dream haze](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/e2a2d19c-63d5-4528-b569-39ffb7e8f059) 0, 77, 79, 194–260. See 234–254 and the accompanying EVIDENCE notes. | The filmmaker wanted the softness of Round 14 without the exposure lift. Use the archived views, three four-way tests on the Round 24 scene, the pawnshop, the earlier angle and the alley enlargement. Read each grid across then down. Only the lightest alternative passed all 24 checks. The model recommended the middle treatment, whose panorama road highlights and dark tones both missed limits. The cover isolates its alley. No filmmaker selection is recorded. Omit the private opening attachment and the repeated strip exports. |
| **Judging.** Production 10661–10768, three ballots, three reports and all six cross-reviews in the [joint log](GLOSSARY.md#round-25-joint-review--1-january-2027). | The preview found no blocker. The three reports raised no critical or major form issue. A fresh look questioned the bare-headed customer’s neck and hair. The six reviews returned 118 verdicts on 59 findings and 24 additional observations. One voter reported seeing the shadow instructions and recent commit titles. The other two voted 17–3, though one of them also cited the locks. Both image checks failed. The regional list was drawn up after rendering and missed 238 of 529 changed tiles. The sign explains three flagged areas. The other three concern the footway by 408, hall glass and threshold paving. |

The four [comparison sheets](../web/rounds.mjs) use 484-pixel panels. For the seafood sign and rail read Round 22, Round 24, Round 25 and the reference from left to right. The other three sheets begin with Round 23. The first image row starts at y = 142 and each caption takes 30 pixels. The [pixel test](../web/tests/archive.spec.js) verifies all 80 panels. The current cab, sign, living room and optics examples use Round 25. The earlier Round 16 optics sheet is still in the supplementary gallery. Earlier working examples keep their dates.

<details>
<summary>Round 25 working originals for 94 new lossless WebPs</summary>

Read the 162 inputs below in panel order. Coordinates are left, top, width and height in pixels. Paths begin in the preserved Round 25 previews unless they start with `docs/` (this repository), `haze/` (the separate four-way bracket) or `snapshot/` (the camera study). A sheet can already contain several edge-to-edge panels. The [gallery captions](../web/studies.mjs) give the versions. Repeated encodings, unused variants of the same crop and the original comparison pages with margins stay with their sources.

| Study | Original panels |
| --- | --- |
| [throw-first](../web/studies/throw-first.webp) | `pkg4_neon_r22shadow/iterations/01_A_R22shader_R22float056-119_R22faces_f0906.jpg` (1230, 698, 427, 286) + `pkg4_neon_r22shadow/iterations/02_B_float046-099_sink24_R24faces_gourd_no_cutout_f0906.jpg` (1230, 698, 427, 286) + `pkg4_neon_r22shadow/iterations/03_C_float042-092_sink30_R22faces_gourd_soft30_f0906.jpg` (1230, 698, 427, 286) |
| [throw-rim](../web/studies/throw-rim.webp) | `pkg4_neon_r22shadow/iterations/04_D_float046-099_sink30_R22faces_no_extra_drops_gourd_tight_glow_f0906.jpg` (1010, 680, 670, 348) + `pkg4_neon_r22shadow/iterations/05_E_float046-099_rim_scaled_061_R24faces_gourd_soft14_f0906_PICK.jpg` (1010, 680, 670, 348) |
| [throw-more](../web/studies/throw-more.webp) | `pkg4_neon_r22shadow/iterations/06_F_float046-099_mid_faces_700_drops_gourd_soft24_f0906.jpg` (1010, 680, 670, 348) + `pkg4_neon_r22shadow/iterations/07_G_float042-092_rim_scaled_057_R22faces_f0906.jpg` (1010, 680, 670, 348) |
| [throw-pick](../web/studies/throw-pick.webp) | `pkg4_neon_r22shadow/seafood_r22_left_r25_right_3x.jpg` |
| [throw-door](../web/studies/throw-door.webp) | `docs/rounds/opus-r22/f0540_dev.jpg` (1230, 0, 690, 319) + `docs/rounds/opus-r24/f0540_dev.jpg` (1230, 0, 690, 319) + `docs/rounds/opus-r25/f0540_dev.jpg` (1230, 0, 690, 319) · 1 column |
| [pawn-soft](../web/studies/pawn-soft.webp) | `pkg4_neon_r22shadow/pawn_gourd_R22_R24_R25_Gold_4x.jpg` (0, 36, 3280, 804) |
| [silver-test](../web/studies/silver-test.webp) | `pkg1_taxi_ground_body/study_cpillar_ablation_1060_1150_asis_nobeads_flatshader.jpg` |
| [silver-coat](../web/studies/silver-coat.webp) | `pkg1_taxi_ground_body/study_cpillar_skin_vs_taxi_silver_coat_bump.jpg` (0, 40, 1680, 2088) |
| [silver-mesh](../web/studies/silver-mesh.webp) | `pkg1_taxi_ground_body/study_cpillar_rejected_level3_only_zebra.jpg` (0, 40, 1920, 2392) |
| [silver-rubber](../web/studies/silver-rubber.webp) | `pkg1_taxi_ground_body/study_cpillar_trim_corner_closeup_r24_r25.jpg` (0, 40, 2400, 2240) |
| [silver-map](../web/studies/silver-map.webp) | `pkg1_taxi_ground_body/study_cpillar_dentmap_rear_r23_r24_r25.jpg` + `pkg1_taxi_ground_body/study_cpillar_dentmap_side_r23_r24_r25.jpg` · 1 column |
| [silver-shape](../web/studies/silver-shape.webp) | `pkg1_taxi_ground_body/study_cpillar_side_clay_zebra_wire_r23_r24_r25.jpg` (0, 40, 2880, 1784) |
| [silver-paint](../web/studies/silver-paint.webp) | `pkg1_taxi_ground_body/taxi_silver_proposal_for_pkg5_r25.jpg` (0, 40, 3000, 1366) |
| [silver-finish](../web/studies/silver-finish.webp) | `docs/rounds/opus-r24/f1060_dev.jpg` (861, 510, 412, 268) + `docs/rounds/opus-r25/f1060_dev.jpg` (861, 510, 412, 268) |
| [arm-depth](../web/studies/arm-depth.webp) | `pkg5_merged/iterations/i01_chair_arms_iterations.jpg` (0, 0, 3780, 630) |
| [arm-reject](../web/studies/arm-reject.webp) | `pkg5_merged/iterations/i01_chair_arms_iterations.jpg` (0, 630, 3780, 630) |
| [arm-pair](../web/studies/arm-pair.webp) | `pkg5_merged/comparisons/i01_chair_arms_r25.jpg` |
| [arm-light](../web/studies/arm-light.webp) | `docs/rounds/opus-r24/i01_living.jpg` (1356, 665, 564, 415) + `docs/rounds/opus-r25/i01_living.jpg` (1356, 665, 564, 415) |
| [kerb-gauge](../web/studies/kerb-gauge.webp) | `pkg1_taxi_ground_body/guardrail_gauge_r25.jpg` (0, 0, 2240, 1280) |
| [kerb-post](../web/studies/kerb-post.webp) | `pkg1_taxi_ground_body/guardrail_gauge_r25.jpg` (0, 1280, 2240, 1280) |
| [kerb-look](../web/studies/kerb-look.webp) | `docs/rounds/opus-r24/f1260_dev.jpg` (0, 620, 354, 460) + `docs/rounds/opus-r25/f1260_dev.jpg` (0, 620, 354, 460) |
| [kerb-door](../web/studies/kerb-door.webp) | `docs/rounds/opus-r24/f0540_dev.jpg` (156, 581, 491, 475) + `docs/rounds/opus-r25/f0540_dev.jpg` (156, 581, 491, 475) |
| [park-test](../web/studies/park-test.webp) | `pkg1_taxi_ground_body/study_scooter_rejected_x055_f0470.jpg` (782, 301, 790, 513) |
| [park-move](../web/studies/park-move.webp) | `pkg1_taxi_ground_body/alley_scooter_sightline_r25.jpg` |
| [park-reflect](../web/studies/park-reflect.webp) | `pkg4_neon_r22shadow/probe/f1060_scrap_true_place_8x_x880-1080_y560-720.png` |
| [park-scrap](../web/studies/park-scrap.webp) | `pkg5_merged/comparisons/shot04_wingon_scrap_r25.jpg` (0, 1082, 3600, 656) |
| [park-threshold](../web/studies/park-threshold.webp) | `docs/rounds/opus-r24/i04_threshold.jpg` (845, 310, 617, 480) + `docs/rounds/opus-r25/i04_threshold.jpg` (845, 310, 617, 480) |
| [park-street](../web/studies/park-street.webp) | `docs/rounds/opus-r24/f0540_dev.jpg` (660, 360, 578, 481) + `docs/rounds/opus-r25/f0540_dev.jpg` (660, 360, 578, 481) |
| [drain-early](../web/studies/drain-early.webp) | `pkg1_taxi_ground_body/study_dsd_letters_early_alu_castironwet_ironworn_gold.jpg` (0, 0, 1438, 1164) |
| [drain-iron](../web/studies/drain-iron.webp) | `pkg1_taxi_ground_body/study_dsd_letters_final_r24_alu_ironworn_gold.jpg` |
| [drain-net](../web/studies/drain-net.webp) | `pkg1_taxi_ground_body/study_trouser_crease_net_r24_r25.jpg` |
| [drain-legs](../web/studies/drain-legs.webp) | `pkg1_taxi_ground_body/study_trouser_crease_iterations.jpg` |
| [drain-study](../web/studies/drain-study.webp) | `pkg5_merged/comparisons/shot02_tactile_gutter_boots_r25.jpg` |
| [drain-studs](../web/studies/drain-studs.webp) | `docs/rounds/opus-r24/f0744_dev.jpg` (252, 369, 766, 224) + `docs/rounds/opus-r25/f0744_dev.jpg` (252, 369, 766, 224) · 1 column |
| [water-round](../web/studies/water-round.webp) | `pkg5_merged/iterations/shot02_gutter_iterations.jpg` |
| [water-sweep](../web/studies/water-sweep.webp) | `pkg5_merged/iterations/shot04_right_lane_lean_sweep_12_20_28_36_46.jpg` |
| [water-paint](../web/studies/water-paint.webp) | `pkg5_merged/iterations/shot04_right_lane_iterations.jpg` |
| [water-walk](../web/studies/water-walk.webp) | `pkg5_merged/iterations/shot05_walk_iterations.jpg` |
| [water-step](../web/studies/water-step.webp) | `pkg5_merged/iterations/shot06_forecourt_iterations.jpg` |
| [water-merged](../web/studies/water-merged.webp) | `pkg5_merged/comparisons/shot05_shot06_footway_r25.jpg` |
| [water-finish](../web/studies/water-finish.webp) | `docs/rounds/opus-r24/f0744_dev.jpg` (587, 0, 1333, 324) + `docs/rounds/opus-r25/f0744_dev.jpg` (587, 0, 1333, 324) · 1 column |
| [brick-round](../web/studies/brick-round.webp) | `pkg3_home_interior/studies/a1/f1260_nicks.jpg` + `pkg3_home_interior/studies/a2/f1260_nicks.jpg` + `pkg3_home_interior/studies/a3/f1260_nicks.jpg` |
| [brick-seam](../web/studies/brick-seam.webp) | `pkg3_home_interior/studies/a1/f1260_foot.jpg` + `pkg3_home_interior/studies/a2/f1260_foot.jpg` + `pkg3_home_interior/studies/a3/f1260_foot.jpg` + `pkg3_home_interior/studies/a4/f1260_foot.jpg` + `pkg3_home_interior/studies/a5/f1260_foot.jpg` + `pkg3_home_interior/studies/a6/f1260_foot.jpg` · 2 columns |
| [brick-bed](../web/studies/brick-bed.webp) | `pkg3_home_interior/studies/a7/ab_foot.jpg` |
| [brick-halo](../web/studies/brick-halo.webp) | `pkg3_home_interior/studies/fb/f1260_nicks.jpg` + `pkg3_home_interior/studies/a3/f1260_nicks.jpg` |
| [brick-pipes](../web/studies/brick-pipes.webp) | `pkg3_home_interior/studies/a1/ab_pipes.jpg` |
| [brick-light](../web/studies/brick-light.webp) | `pkg3_home_interior/studies/a1/ab_goose.jpg` |
| [brick-join](../web/studies/brick-join.webp) | `pkg3_home_interior/shot06_facade_spalls_gooseneck_pipes_r25.jpg` |
| [shelf-packets](../web/studies/shelf-packets.webp) | `pkg2_people_street/studies/s1/f1060_pharm.jpg` |
| [shelf-cards](../web/studies/shelf-cards.webp) | `pkg4_neon_r22shadow/iterations/08_goods_first_f1060.jpg` (1254, 446, 555, 278) + `pkg4_neon_r22shadow/f1060_r25_pkg4_preview_256spp.jpg` (1254, 446, 555, 278) · 1 column |
| [shelf-counter](../web/studies/shelf-counter.webp) | `pkg4_neon_r22shadow/wingon_f1060_r24_top_r25_bottom.jpg` |
| [shelf-lights](../web/studies/shelf-lights.webp) | `pkg5_merged/comparisons/shot04_wingon_scrap_r25.jpg` (0, 0, 3600, 809) |
| [shelf-behind](../web/studies/shelf-behind.webp) | `pkg4_neon_r22shadow/wingon_i04_r24_top_r25_bottom.jpg` |
| [shelf-taxi](../web/studies/shelf-taxi.webp) | `pkg4_neon_r22shadow/wingon_f0540_r24_top_r25_bottom.jpg` |
| [shelf-done](../web/studies/shelf-done.webp) | `docs/rounds/opus-r24/f1060_dev.jpg` (1188, 357, 712, 406) + `docs/rounds/opus-r25/f1060_dev.jpg` (1188, 357, 712, 406) · 1 column |
| [roast-trials](../web/studies/roast-trials.webp) | `pkg2_people_street/studies/s1/roast.jpg` + `pkg2_people_street/studies/s2/roast.jpg` |
| [roast-window](../web/studies/roast-window.webp) | `pkg2_people_street/studies/provisional/shot04_roast_provisional_r25.jpg` |
| [roast-light](../web/studies/roast-light.webp) | `pkg2_people_street/studies/f1/e.jpg` |
| [roast-hook](../web/studies/roast-hook.webp) | `docs/rounds/opus-r24/f0540_dev.jpg` (768, 314, 247, 295) + `docs/rounds/opus-r25/f0540_dev.jpg` (768, 314, 247, 295) |
| [roast-final](../web/studies/roast-final.webp) | `docs/rounds/opus-r24/f1060_dev.jpg` (549, 361, 294, 282) + `docs/rounds/opus-r25/f1060_dev.jpg` (549, 361, 294, 282) |
| [glass-tests](../web/studies/glass-tests.webp) | `pkg5_merged/iterations/i04_pane_iterations.jpg` |
| [glass-room](../web/studies/glass-room.webp) | `pkg5_merged/comparisons/i02_i03_i04_door_glass_alley_r25.jpg` (0, 0, 3840, 2214) |
| [glass-alley](../web/studies/glass-alley.webp) | `pkg5_merged/comparisons/i02_i03_i04_door_glass_alley_r25.jpg` (0, 2214, 3840, 1871) |
| [glass-finish](../web/studies/glass-finish.webp) | `docs/rounds/opus-r24/i03_hallway.jpg` (699, 103, 481, 563) + `docs/rounds/opus-r25/i03_hallway.jpg` (699, 103, 481, 563) |
| [glass-open](../web/studies/glass-open.webp) | `docs/rounds/opus-r24/i04_threshold.jpg` (0, 0, 615, 1080) + `docs/rounds/opus-r25/i04_threshold.jpg` (0, 0, 615, 1080) |
| [nook-early](../web/studies/nook-early.webp) | `pkg3_home_interior/studies/a1/f0078_nook.jpg` + `pkg3_home_interior/studies/a2/f0078_nook.jpg` + `pkg3_home_interior/studies/a3/f0078_nook.jpg` |
| [nook-scale](../web/studies/nook-scale.webp) | `pkg3_home_interior/studies/t0/f0078_nk.jpg` + `pkg3_home_interior/studies/t1/f0078_nk.jpg` + `pkg3_home_interior/studies/t2/f0078_nk.jpg` + `pkg3_home_interior/studies/t3/f0078_nk.jpg` + `pkg3_home_interior/studies/t4/f0078_nk.jpg` |
| [nook-height](../web/studies/nook-height.webp) | `pkg3_home_interior/frames/r25_draft_f0078.jpg` (331, 60, 456, 467) + `pkg3_home_interior/frames/r25_final_f0078.jpg` (331, 60, 456, 467) |
| [nook-rain](../web/studies/nook-rain.webp) | `pkg3_home_interior/studies/f2f/ab_fresnel_055_vs_100.jpg` |
| [nook-corner](../web/studies/nook-corner.webp) | `pkg3_home_interior/i01_window_rivulets_nook_lantern_r25.jpg` |
| [nook-final](../web/studies/nook-final.webp) | `docs/rounds/opus-r24/i01_living.jpg` (274, 86, 484, 458) + `docs/rounds/opus-r25/i01_living.jpg` (274, 86, 484, 458) |
| [cook-shirt](../web/studies/cook-shirt.webp) | `pkg2_people_street/studies/p0/vendor_clay.jpg` + `pkg2_people_street/studies/p1/vendor_clay.jpg` + `pkg2_people_street/studies/p2/vendor_clay.jpg` + `pkg2_people_street/studies/p3/vendor_clay.jpg` · 2 columns |
| [cook-cloth](../web/studies/cook-cloth.webp) | `pkg2_people_street/studies/p0/vendor_paint.jpg` + `pkg2_people_street/studies/p1/vendor_paint.jpg` + `pkg2_people_street/studies/p2/vendor_paint.jpg` + `pkg2_people_street/studies/p3/vendor_paint.jpg` · 2 columns |
| [cook-collar](../web/studies/cook-collar.webp) | `pkg2_people_street/studies/p4/vendor.jpg` |
| [cook-shop](../web/studies/cook-shop.webp) | `pkg2_people_street/studies/f1/a.jpg` |
| [cook-hood](../web/studies/cook-hood.webp) | `pkg2_people_street/studies/p0/hoods_clay.jpg` + `pkg2_people_street/studies/p1/hoods_clay.jpg` + `pkg2_people_street/studies/p2/hoods_clay.jpg` + `pkg2_people_street/studies/p3/hoods_clay.jpg` · 2 columns |
| [cook-bag](../web/studies/cook-bag.webp) | `pkg2_people_street/studies/p0/trio_clay.jpg` + `pkg2_people_street/studies/p3/trio_clay.jpg` |
| [cook-wet](../web/studies/cook-wet.webp) | `pkg2_people_street/pkg5_handoff_ab_near.jpg` |
| [cook-native](../web/studies/cook-native.webp) | `pkg2_people_street/shot05_native1080_r25.jpg` |
| [mist-history](../web/studies/mist-history.webp) | `docs/rounds/opus-r14/f1060_dev.jpg` (405, 0, 951, 762) + `docs/rounds/opus-r24/f1060_dev.jpg` (405, 0, 951, 762) |
| [mist-street](../web/studies/mist-street.webp) | `haze/n0_r24/f0540_dev.jpg` + `haze/n1_subtle/f0540_dev.jpg` + `haze/n2_dream/f0540_dev.jpg` + `haze/n3_wkw/f0540_dev.jpg` · 2 columns |
| [mist-sign](../web/studies/mist-sign.webp) | `haze/n0_r24/f0906_dev.jpg` + `haze/n1_subtle/f0906_dev.jpg` + `haze/n2_dream/f0906_dev.jpg` + `haze/n3_wkw/f0906_dev.jpg` · 2 columns |
| [mist-pano](../web/studies/mist-pano.webp) | `haze/n0_r24/f1060_dev.jpg` + `haze/n1_subtle/f1060_dev.jpg` + `haze/n2_dream/f1060_dev.jpg` + `haze/n3_wkw/f1060_dev.jpg` · 2 columns |
| [mist-close](../web/studies/mist-close.webp) | `haze/n0_r24/f1060_dev.jpg` (740, 0, 398, 609) + `haze/n1_subtle/f1060_dev.jpg` (740, 0, 398, 609) + `haze/n2_dream/f1060_dev.jpg` (740, 0, 398, 609) + `haze/n3_wkw/f1060_dev.jpg` (740, 0, 398, 609) |
| [mist-pawn](../web/studies/mist-pawn.webp) | `haze/n0_r24/f0906_dev.jpg` (483, 0, 479, 639) + `haze/n1_subtle/f0906_dev.jpg` (483, 0, 479, 639) + `haze/n2_dream/f0906_dev.jpg` (483, 0, 479, 639) + `haze/n3_wkw/f0906_dev.jpg` (483, 0, 479, 639) |
| [mist-compare](../web/studies/mist-compare.webp) | `haze/strips/ab_r14_vs_n2_f1060.jpg` |
| [snap-flash](../web/studies/snap-flash.webp) | `snapshot/studies_1080p_v1_milky_flash/study_02_flash_peak_f0906.jpg` (435, 323, 1290, 751) + `snapshot/studies_1080p/study_02_flash_peak_f0906.jpg` (435, 323, 1290, 751) |
| [snap-film](../web/studies/snap-film.webp) | `snapshot/studies_1080p/study_03_snapshot_35mm_color.jpg` + `snapshot/studies_1080p/study_04_snapshot_trix_bw.jpg` |
| [snap-grain](../web/studies/snap-grain.webp) | `snapshot/studies_1080p/study_06_1to1_grain_comparison.jpg` |
| [snap-dark](../web/studies/snap-dark.webp) | `snapshot/snapshot_beat_strip.jpg` (0, 28, 1920, 270) + `snapshot/snapshot_beat_strip.jpg` (0, 326, 1920, 270) · 1 column |
| [snap-warm](../web/studies/snap-warm.webp) | `snapshot/studies_1080p_v3_portra400/v3_02_flash_peak.jpg` |
| [snap-letters](../web/studies/snap-letters.webp) | `snapshot/studies_1080p_v3_portra400/v3_04_1to1_live_vs_portra400.jpg` |
| [snap-time](../web/studies/snap-time.webp) | `snapshot/snapshot_beat_strip_v3_portra400.jpg` (0, 28, 1920, 270) + `snapshot/snapshot_beat_strip_v3_portra400.jpg` (0, 326, 1920, 270) · 1 column |
| [snap-print](../web/studies/snap-print.webp) | `snapshot/studies_1080p_v3_portra400/v3_03_portra_ultramax_400.jpg` |

</details>

### Round 24 evidence

The [Recreate Neon City Blender Render](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/03a92a53-ae3a-40c6-88e1-7a5ab706e979) discussion carries the filmmaker’s decisions. The working folders preserve 535 files, including 400 images. The candidate checker found 397 distinct images and 1,114 similar pairs. The two far stall views and the queue appeared twice, under both the crowd pass and the rejected second steam test. The full review sheets often repeat their own panels. The [gallery list](../web/studies.mjs) gives the panel order and each caption. Only the ten scored frames and the rear proof from the [archive](rounds/opus-r24/) represent the finished round.

| Sources and decisions | What to inspect and what to keep |
| --- | --- |
| **Golden Dragon.** Production 10034, 10210–10238 and 10254. [Opus-R24 Side-Test A (Opus 5.6 XHigh): Golden Dragon Chinese Fretwork...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A6f0197ea-8b77-4471-a05a-25c98770c0d1) 0–103, particularly 52–95. Judges [Opus-R24 Golden Dragon Blind Judge #1 (GPT-6.3-Astra XHigh) — Pack 1](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A88908af3-77dc-42a3-bb22-8ded86b9a323) 9, [Opus-R24 Golden Dragon Blind Judge #2 (Claude Opus 5.6 XHigh) — Pack ...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Abcbfa1a6-11c0-40d0-b513-0a7f0d311d56) 9 and [Opus-R24 Golden Dragon Blind Judge #3 (Gemini Neon XHigh) — Pack 1](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A10a3d89c-4008-4709-8451-d893bcbd9c00) 10. | The first layout came too close to 家. In the smaller design the inner loop dips under itself and the four outer runs end separately. The crossing has about 4 mm of air. Pack 1 put the new design at X, Pack 2 at Y. All three votes were decisive. Astra had the corner detail but could not open the additional full street reference. Opus noted close boots and a dimmer crossing at high magnification. The comparison uses a fresh baseline and a longer lens with blur off for the detail. The native crops show film scale. The cover takes the top left of the scored corridor view. The close reference in the archive plate comes from Street Panorama. |
| **Seafood lettering and pawnshop.** Production 10002, 10021–10033, 10254, 10396 and 10402. [Opus-R24 Pkg 4 (Opus 5.6 XHigh): Hero Sign Standoff/Shadow/Glow A-B, ...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A30e83a1a-385a-4545-9b0b-2914b43bc31a) 0–191, studies 95–178. [Opus-R24 Blind A/B #2 (Claude Opus 5.6 XHigh) — Pack 2 (Inverted)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ad5b5029b-cfb6-430f-ac3e-f4ca1516684b) 97. | The board artwork stayed put. The geometry uses `FLOAT` 0.045/0.095 and `SINK` 0.030 in [kit.py](../opus_build/core/kit.py#L14-L22). The [mask](../opus_build/core/mats.py#L451-L475) uses 0.041/0.091. Keep those values distinct. The projection puts the gap over 家 at 18.6 px and shortens the shadow from 19.5 to 15.6 px. Trials A–H include the tight outline, the flat red board and the excessive haze. One voter found the winning shot’s shadow heavy. The filmmaker called it a regression. The three scored crops put Round 22 first. The other sign now has crimson light behind 押, with 29% of the unshielded red reaching the coin beside the wings in the study. Compare the four alley boards separately. Use the actual red character as the cover. |
| **Trousers and paving.** Production 10271 and 10426. [Opus-R24 Pkg 1 (Opus 5.6 XHigh): Shot 02 Flat-Plane Stiff Canvas Trou...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ac5effc22-12e5-44bf-b630-219f73588445) 0–182, especially 131–175. [Opus-R24 Blind A/B #1 (GPT-6.3-Astra XHigh) — Pack 1](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A24e92a37-20c3-42a3-875a-aed29e2f5ef8) 59, [Opus-R24 Blind A/B #2 (Claude Opus 5.6 XHigh) — Pack 2 (Inverted)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ad5b5029b-cfb6-430f-ac3e-f4ca1516684b) 97 and [Opus-R24 Blind A/B #3 (Gemini Neon XHigh) — Pack 1](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Acfeb53f3-3bd4-420d-a004-b03b7ebe81b1) 74. | Six sheets keep all sixteen fittings, including a straight leg, a separate-looking cuff and the final dye pass. The cloth is above the clay. Five creases remained per shin. With a bend radius above 80 mm counting as flat, coverage rose from 17/21% to 56/58% left/right. Hem thickness fell from 4.8 to 3.2 mm. Seated knees and boots held their positions. The scored downward view is the cover. The complete frame lost 0–3, while the panel mean rose to 9.267. Wetness and fold depth both mattered. The grate tests recover the raised 渠務署 DSD strokes at 2.6 mm. |
| **Taxi.** Production 10007, 10013, 10286, 10397 and 10402. [Opus-R24 Pkg 2 (Opus 5.6 XHigh): Taxi Full Roof Gutter, Boot Beads, H...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A14ffbdd0-0904-425e-98e0-c6b79873e3f7) 0–383, particularly 76–108 and 241–371. | Round 23 stopped the rail above the doors. The first closed rail kinked beside the rear post. The next tests reduced the 17 mm rear trim gap to at most 2.3 mm and seated a 5.695 m loop with the front edge 52.4–52.6 mm from the seal. The silver post itself stayed unchanged in this package. The filmmaker still saw ripples. Use the new post in the two scored crops and the windscreen in the street study as covers. Boot drops were already the same size. The density rose from 912 to 1,000 per square metre, with the bonnet now at 984. The still camera can see the first boot clearly. The moving view at 605 cannot. Use the second boot at 1150. At 1060 removing beads failed to clear the driver’s hair. Clear glass identified the reflection and a louvre at the stall blocked it. The driver crop reads better than the street plate. |
| **Stalls, raincoats and kerb.** Production 10007, 10286, 10466 and 10469. Same street study and [Opus-R24 Pre-Render Blind Lens F Preview Gate (GPT-6.3-Astra XHigh)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Aecfe0bd9-c5ab-411c-86f4-06a9a31114b6) 31–35. | The first hood exposed a spike at the neck. Compare all three fittings, the tilted umbrella, the shelf stock, the hats under the lanterns and the forked tails on the fish. The separate trio shows the seams better than the rear view under umbrellas. The red tub was grounded. The 19-point lanterns have 16 ribs. Steam remains in production notes only. A modifier broke up the simulation’s flat top, the second test hid the cooks and the third thinned the cloud along their sightlines. The preview passed. Reviewers still questioned the nearest cape and the cook’s collar. The yellow and black railing is a separate request for a thickness check in the doorway and lookback views. No adjustment is recorded. |
| **Apartment.** Production 10002, 10035, 10262, 10310, 10461 and 10464. [Opus-R24 Pkg 3 (Opus 5.6 XHigh): i03 Sconce Backplate, i02 Smooth Pot...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A9df0730b-ba89-4a76-aaf7-187010ab6b9f) 0–205, including 84–189. | Keep the approved ten-flute shade. The backplate grew from 181 to 224 mm. The first brass shone too brightly. The lamp on the card uses the middle panel of the darker test. The reading lamp has a turned base with 72 segments. The lines over the palm mark fronds. The door gained a green bead and dark putty. The stand moved 150 mm towards the door and cleared the swing by 34.1 mm. The two kitchen pots have 96 segments each, with 37,964 other faces unchanged. The maker authorised the change under Lock 2. The new pins for Locks 2 and 5 were checked in the combined scene. There is no matching reference pot. Use the scored crop before the full view. The arms appear in the third row of the combined interior sheet. The chips came out of the finish, then the filmmaker asked for some dents back. |
| **Rain, glass and the forecourt.** [Opus-R24 Wave 2 Pkg 5 (Opus 5.6 XHigh): Unified Shader \& Lighting Mas...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A58ad176f-5389-4d81-a408-57fc0dee5cee) 0–288, including the plate layouts at 251. Production 10310–10348 and 10421–10449. | The first forecourt pass went dark. Later attempts tipped the film of water and then softened the white flecks. The untouched part of a partial render stays out. The stacked scored crops make the remaining dull strip at the left easier to see than the complete frame. The first stand went blotchy and a brighter hall light moved the kitchen outside tolerance. The final test used 20 W. Follow the long streaks on the [wired pane](../opus_build/core/mats.py#L1281-L1282) in the hall and at the threshold. Each won 2–1. The closed pane makes a clearer cover. The separate window to the right of the chair lost some of its drops. |
| **Judging and archive.** Production 10388–10459 and [Opus-R24 Archivist (Claude Opus 5.6 XHigh): Archive, Scorecard PNGs, ...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A111a1a17-1b24-4331-a9cc-2997ff8df691) 14–124. | The full score rose in each shot, including a 0.16 gain looking back at 408. All three initial reports had no critical or major form finding. A later independent look raised the cook’s face and collar as major. The image comparisons failed in different ways. The regional plan missed 448 of 903 changed tiles. The later broad plan passed seven shots but still flagged the footway, kitchen and glass. One voter saw dates, branch and commit information before shuffling anew. The remaining two voted 15–5–0. The scorecard and matched front and rear of the seafood sign follow the latest scored chapter. |

The journal retains all four plates. Their columns run from Round 23 to Round 24 to the reference. The website removes titles and gutters, with all 60 original panels verified individually. The restaurant’s front and rear, the cab in profile and the seated view now use the current stills. Earlier frames remain in Rounds and Compare. To keep the galleries at eight, the post’s old wide context, the older full taxi study, the earlier apartment window and the Round 14 optics sheet give way to the newer details. Their originals remain in the project. Older fitted chairs, cloth, steelwork and the driver pose keep their own dated pictures. The retired steam card stays out.

<details>
<summary>Round 24 working originals for the 74 new WebPs</summary>

The 136 inputs below are listed in reading order relative to the private Round 24 preview folder or the repository for `docs/`. Coordinates give left, top, width and height before joining. A single input may itself be an approved edge-to-edge comparison. Study labels inside those sheets belong to previews. The six sources supplied 15 border, 23 tailoring, 165 street, 75 interior, 41 sign and 81 combined lighting images. Alternate encodings, redundant grids, shaded baselines repeated in later studies, partial frames, unapproved attachments and non-public sound files remain outside these galleries.

| Study | Original panels |
| --- | --- |
| [dragon-plans](../web/studies/dragon-plans.webp) | `gdragon_fretwork/plan_rejected_wider_lattice.png` + `gdragon_fretwork/plan_fretwork_clearances.png` · 1 column |
| [dragon-bends](../web/studies/dragon-bends.webp) | `gdragon_fretwork/corners_A_baseline.jpg` + `gdragon_fretwork/corners_B_fretwork.jpg` |
| [dragon-lens](../web/studies/dragon-lens.webp) | `gdragon_fretwork/ab_gdragon_closeup_edge2edge.jpg` |
| [dragon-street](../web/studies/dragon-street.webp) | `gdragon_fretwork/crop_f1150_A_native.png` + `gdragon_fretwork/crop_f1150_B_native.png` |
| [dragon-neon](../web/studies/dragon-neon.webp) | `docs/rounds/opus-r23/f1150_dev.jpg` + `docs/rounds/opus-r24/f1150_dev.jpg` (15, 40, 535, 271) |
| [neon-shadow](../web/studies/neon-shadow.webp) | `pkg4_neon_shadow/seafood_shadow_glow_ab_r24.jpg` |
| [neon-excess](../web/studies/neon-excess.webp) | `pkg4_neon_shadow/iterations/05_E_glow_reach200_full_shadow_f0906.jpg` + `pkg4_neon_shadow/iterations/06_F_glow_reach280_f0906.jpg` + `pkg4_neon_shadow/iterations/07_G_mottled_faces_shorter_pawn_letter_f0906.jpg` + `pkg4_neon_shadow/iterations/08_H_darker_faces_f0906.jpg` (925, 674, 780, 375) · 2 columns |
| [neon-result](../web/studies/neon-result.webp) | `pkg4_neon_shadow/seafood_pair_clean_r23_left_r24_right.jpg` |
| [neon-depth](../web/studies/neon-depth.webp) | `pkg4_neon_shadow/seafood_closeup_3x_r24.jpg` |
| [neon-throw](../web/studies/neon-throw.webp) | `docs/rounds/opus-r22/f0906_dev.jpg` + `docs/rounds/opus-r23/f0906_dev.jpg` + `docs/rounds/opus-r24/f0906_dev.jpg` (1210, 709, 439, 283) |
| [pawn-finish](../web/studies/pawn-finish.webp) | `pkg4_neon_shadow/iterations/14_gourd_board_n0_no_glow.jpg` + `pkg4_neon_shadow/iterations/14_gourd_board_n1_no_spec.jpg` + `pkg4_neon_shadow/iterations/14_gourd_board_n2_no_spec_dry_coat_off.jpg` + `pkg4_neon_shadow/iterations/14_gourd_board_n3_no_spec_no_coat.jpg` (714, 370, 330, 266) · 2 columns |
| [pawn-aura](../web/studies/pawn-aura.webp) | `pkg4_neon_shadow/pawn_ngaap_glow_bat_r24.jpg` |
| [pawn-edge](../web/studies/pawn-edge.webp) | `pkg4_neon_shadow/bat_tray_study_r24.jpg` |
| [pawn-alley](../web/studies/pawn-alley.webp) | `pkg4_neon_shadow/alley_board_study_r24.jpg` |
| [pawn-coin](../web/studies/pawn-coin.webp) | `pkg5_merged/iterations/coin_f0906.jpg` + `pkg5_merged/f0906_dev.jpg` (689, 196, 420, 224) |
| [pawn-windows](../web/studies/pawn-windows.webp) | `pkg4_neon_shadow/shot03_cages_shot04_alley_pawn_r24.jpg` |
| [pawn-final](../web/studies/pawn-final.webp) | `docs/rounds/opus-r24/f0906_dev.jpg` (675, 171, 438, 464) |
| [rail-hook](../web/studies/rail-hook.webp) | `pkg2_street/r23_baseline/taxi_studio/paint_rearpure.jpg` + `pkg2_street/taxi_gutter/v1_rejected_corner_kink/paint_rearpure.jpg` + `pkg2_street/taxi_gutter/v3_final/paint_rearpure.jpg` |
| [rail-curve](../web/studies/rail-curve.webp) | `pkg2_street/taxi_gutter/v1_rejected_corner_kink/clay_mac_cpost.jpg` + `pkg2_street/boot_beads/paint_mac_cpost.jpg` |
| [rail-model](../web/studies/rail-model.webp) | `pkg2_street/taxi_gutter/v3_final/clay_front34.jpg` + `pkg2_street/taxi_gutter/v3_final/clay_apillar.jpg` + `pkg2_street/taxi_gutter/v3_final/clay_rear34.jpg` + `pkg2_street/taxi_gutter/v3_final/clay_side.jpg` · 2 columns |
| [rail-road](../web/studies/rail-road.webp) | `pkg2_street/taxi_gutter/in_scene/zh540.jpg` |
| [pillar-check](../web/studies/pillar-check.webp) | `docs/rounds/opus-r23/f1060_dev.jpg` + `docs/rounds/opus-r24/f1060_dev.jpg` (884, 548, 300, 237) |
| [boot-drops](../web/studies/boot-drops.webp) | `pkg2_street/boot_beads/r23/f1150_ld_boot.jpg` + `pkg2_street/boot_beads/f1150_ld_boot.jpg` |
| [boot-red](../web/studies/boot-red.webp) | `pkg2_street/boot_beads/f1150_ld_bonnet.jpg` + `pkg2_street/boot_beads/f1150_ld_boot.jpg` |
| [boot-cab](../web/studies/boot-cab.webp) | `pkg2_street/boot_beads/f0540_kf_bonnet.jpg` + `pkg2_street/boot_beads/f0540_kf_boot.jpg` |
| [boot-studio](../web/studies/boot-studio.webp) | `pkg2_street/boot_beads/paint_bonnet.jpg` + `pkg2_street/boot_beads/paint_boot.jpg` |
| [boot-passing](../web/studies/boot-passing.webp) | `pkg2_street/boot_beads/in_scene/f0605_kfboot.jpg` |
| [boot-scene](../web/studies/boot-scene.webp) | `pkg2_street/boot_beads/r23_in_scene/f1150_ldboot.jpg` + `pkg2_street/boot_beads/in_scene/f1150_ldboot.jpg` |
| [boot-sealed](../web/studies/boot-sealed.webp) | `docs/rounds/opus-r24/f1150_dev.jpg` (0, 473, 707, 387) |
| [driver-light](../web/studies/driver-light.webp) | `docs/rounds/opus-r23/f1060_dev.jpg` (1240, 569, 297, 185) |
| [driver-rain](../web/studies/driver-rain.webp) | `pkg2_street/driver_hair/beads_hidden/f1060_drv.jpg` + `pkg2_street/driver_hair/glass_transparent/f1060_drv.jpg` |
| [driver-blades](../web/studies/driver-blades.webp) | `pkg2_street/final_frames/f1060_full.jpg` + `pkg5_merged/iterations/final_b_f1060.jpg` (1240, 569, 297, 185) |
| [driver-glass](../web/studies/driver-glass.webp) | `docs/rounds/opus-r23/f1060_dev.jpg` + `docs/rounds/opus-r24/f1060_dev.jpg` (1275, 595, 210, 120) |
| [driver-wheels](../web/studies/driver-wheels.webp) | `pkg5_merged/shot04_wet_road_hubcap_r24.jpg` |
| [cape-baseline](../web/studies/cape-baseline.webp) | `pkg2_street/r23_baseline/people/trio_clay.jpg` + `pkg2_street/r23_baseline/people/trio_real.jpg` |
| [cape-neck](../web/studies/cape-neck.webp) | `pkg2_street/capes/v1_hood_spike/olive_clay.jpg` + `pkg2_street/capes/v2/olive_clay.jpg` |
| [cape-lap](../web/studies/cape-lap.webp) | `pkg2_street/capes/v1_hood_spike/trio_clay.jpg` + `pkg2_street/capes/v2/trio_clay.jpg` + `pkg2_street/capes/v3/trio_clay.jpg` |
| [cape-far](../web/studies/cape-far.webp) | `pkg2_street/capes/v1_hood_spike/far_real.jpg` + `pkg2_street/capes/v2/far_real.jpg` + `pkg2_street/capes/v3/far_real.jpg` |
| [cape-hats](../web/studies/cape-hats.webp) | `pkg2_street/capes/v3/hats_clay.jpg` + `pkg2_street/capes/v3/hats_real.jpg` · 1 column |
| [cape-trio](../web/studies/cape-trio.webp) | `pkg2_street/capes/v3/trio_real.jpg` |
| [cape-street](../web/studies/cape-street.webp) | `pkg5_merged/shot05_capes_road_tails_r24.jpg` |
| [cape-review](../web/studies/cape-review.webp) | `docs/rounds/opus-r23/f1150_dev.jpg` + `docs/rounds/opus-r24/f1150_dev.jpg` (1225, 411, 538, 614) |
| [queue-back](../web/studies/queue-back.webp) | `pkg2_street/crowd_shelves_lanterns/f1060_R.jpg` + `pkg2_street/crowd_shelves_lanterns/umbrella_tipped_back/f1060_R.jpg` · 1 column |
| [queue-stock](../web/studies/queue-stock.webp) | `pkg2_street/crowd_shelves_lanterns/z1.jpg` |
| [break-flat](../web/studies/break-flat.webp) | `pkg1_trousers/iter00_r23_baseline_shaded_over_clay.jpg` + `pkg1_trousers/iter01_straight_hung_leg_no_creases.jpg` |
| [break-dip](../web/studies/break-dip.webp) | `pkg1_trousers/iter02_first_plane_net_hollows_too_dark.jpg` + `pkg1_trousers/iter03_net_too_soft.jpg` |
| [break-flap](../web/studies/break-flap.webp) | `pkg1_trousers/iter04_fan_from_pocket_corner.jpg` + `pkg1_trousers/iter05_two_ply_hem_and_gathered_edges.jpg` + `pkg1_trousers/iter06_asymmetric_planes_from_gold.jpg` |
| [break-hem](../web/studies/break-hem.webp) | `pkg1_trousers/iter07_layered_break_over_boot.jpg` + `pkg1_trousers/iter08_worn_edges_clean_planes.jpg` + `pkg1_trousers/iter09_left_cuff_reads_as_separate_lobe.jpg` |
| [break-shape](../web/studies/break-shape.webp) | `pkg1_trousers/iter10_left_leg_in_one_piece.jpg` + `pkg1_trousers/iter11_deeper_left_valley.jpg` + `pkg1_trousers/iter12_worn_crest_lines.jpg` |
| [break-dye](../web/studies/break-dye.webp) | `pkg1_trousers/iter13_cut_full_at_the_shin.jpg` + `pkg1_trousers/iter14_left_hem_edge_shown.jpg` + `pkg1_trousers/iter15_dye_kept_in_the_planes_FINAL_shaded_over_clay.jpg` |
| [break-stitched](../web/studies/break-stitched.webp) | `pkg1_trousers/final_hems_3x_r23_left_r24_right.jpg` |
| [grate-letters](../web/studies/grate-letters.webp) | `pkg2_street/ground_fish/v1_letters_lost/f0744_grate.jpg` + `pkg2_street/ground_fish/v2_final/f0744_grate.jpg` (30, 0, 1380, 706) · 1 column |
| [grate-glints](../web/studies/grate-glints.webp) | `pkg5_merged/shot02_gutter_pavers_trousers_r24.jpg` |
| [step-first](../web/studies/step-first.webp) | `pkg5_merged/iterations/base_f1260.jpg` + `pkg5_merged/iterations/v1_f1260.jpg` (400, 804, 1120, 276) · 1 column |
| [step-return](../web/studies/step-return.webp) | `pkg5_merged/iterations/v2_f1260.jpg` + `pkg5_merged/iterations/v3_f1260.jpg` (400, 804, 1120, 276) · 1 column |
| [step-flecks](../web/studies/step-flecks.webp) | `pkg5_merged/iterations/v4_f1260.jpg` + `pkg5_merged/iterations/v5_f1260.jpg` (400, 804, 1120, 276) · 1 column |
| [step-wall](../web/studies/step-wall.webp) | `pkg5_merged/shot06_forecourt_mosaic_r24.jpg` |
| [step-wet](../web/studies/step-wet.webp) | `docs/rounds/opus-r23/f1260_dev.jpg` + `docs/rounds/opus-r24/f1260_dev.jpg` (139, 730, 1112, 350) · 1 column |
| [step-fish](../web/studies/step-fish.webp) | `pkg2_street/ground_fish/v2_final/cmp_fish.jpg` |
| [wall-brass](../web/studies/wall-brass.webp) | `pkg3_interior/studies/g1_sconce.jpg` + `pkg3_interior/studies/g2_sconce.jpg` + `pkg3_interior/studies/g4_sconce.jpg` (962, 0, 962, 900) |
| [wall-lamp](../web/studies/wall-lamp.webp) | `pkg3_interior/i03_sconce_backplate_r24.jpg` |
| [wall-stand](../web/studies/wall-stand.webp) | `pkg5_merged/iterations/base_f0420.jpg` + `pkg5_merged/iterations/v1_f0420.jpg` + `pkg5_merged/i03_hallway.jpg` (523, 737, 462, 343) |
| [door-putty](../web/studies/door-putty.webp) | `pkg3_interior/studies/g4_470.jpg` |
| [door-rain](../web/studies/door-rain.webp) | `pkg5_merged/i03_i04_sconce_glass_hallway_r24.jpg` |
| [room-fronds](../web/studies/room-fronds.webp) | `pkg3_interior/studies/fronds.jpg` |
| [room-lamp](../web/studies/room-lamp.webp) | `pkg3_interior/studies/g1_lamp.jpg` + `pkg3_interior/studies/g2_lamp.jpg` + `pkg3_interior/studies/g4_lamp.jpg` (976, 0, 976, 900) |
| [room-window](../web/studies/room-window.webp) | `pkg3_interior/i01_palm_lamp_window_r24.jpg` |
| [room-brass](../web/studies/room-brass.webp) | `docs/rounds/opus-r24/i01_living.jpg` (1335, 204, 336, 433) |
| [arm-wear](../web/studies/arm-wear.webp) | `pkg5_merged/i01_chair_arms_r24.jpg` |
| [arm-finish](../web/studies/arm-finish.webp) | `docs/rounds/opus-r23/i01_living.jpg` + `docs/rounds/opus-r24/i01_living.jpg` (1340, 674, 580, 406) |
| [pot-profile](../web/studies/pot-profile.webp) | `pkg3_interior/studies/g1_pot.jpg` + `pkg3_interior/studies/g4_pot.jpg` + `pkg3_interior/studies/final_pot.jpg` (805, 0, 805, 900) |
| [pot-both](../web/studies/pot-both.webp) | `pkg3_interior/i02_kitchen_pot_r24.jpg` |
| [pot-floor](../web/studies/pot-floor.webp) | `pkg3_interior/studies/g1_floor.jpg` + `pkg3_interior/studies/final_floor.jpg` · 1 column |
| [pot-still](../web/studies/pot-still.webp) | `docs/rounds/opus-r24/i02_kitchenette.jpg` (1450, 552, 470, 409) |

</details>

### Round 23 evidence

The private handoff has 179 files, including 152 candidate images. The candidate check found zero pixel repeats and 195 similar pairs. Review the working sheets alongside their constituent views. Some also contain unrendered black windows, labels or coloured margin strips. The site uses 70 lossless WebPs, seven indexed views in the new galleries and the additional optics sheet. It leaves the original comparison JPEGs with their titles in the round archive. The four published comparisons remove the 112-pixel title area, 30-pixel row labels, side margins and ten-pixel gutters. The first image row begins at y = 142. The [pixel test](../web/tests/archive.spec.js) covers all 39 panels.

| Source and decision | Selection and cover |
| --- | --- |
| **English lettering.** Production 9877–9929 and [Opus-R23 Side Test (Opus 5.6 XHigh): JENEY LOBSTER SEAFOOD 1-Tube vs ...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3A52356671-4b5c-4349-9321-6fb0b0b2befe%3Adelegate-task%3A01cd9f63-2a2f-4e15-ad48-ff516ec37526) 0, 51–95, 110–117, 146–176. | `english` keeps the two drawings, mint set, emerald pair, three enlarged tube ends, first wider B/C views, both final sheets and the corrected B macro. The filmmaker chose the first of the two emerald crops at 71 while waiting for the full frames. The team caught an 18 mm placement error at 88 and restored the original line. Both sets of full A–D stills are represented by the two sheets. The earlier doorway crops repeat the same decision. The card crops LOBSTER from the last macro. |
| **Glow and supports.** Production 9705–9709, 9756, 9765–9769, 9842, 10002 and 10021–10033. [Opus-R23 Pkg 3 (Opus 5.6 XHigh): Shot 03 Cables/Bracket, Pawn Bat Sil...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3A6e0835c0-1152-4e14-9860-a55069b3a001%3Adelegate-task%3Aa8e8bad7-7189-4544-be9c-763b667ac1a7) 210–243 and [Opus-R23 Pkg 5 (Opus 5.6 XHigh): Unified Cross-Shot Shader \& Lighting...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3A6e0835c0-1152-4e14-9860-a55069b3a001%3Adelegate-task%3A1aa8cafd-6914-4346-b282-18944e3a3b62) 153, 362, 425–429. | `glow` keeps the new drop heads, three wider tests and reference, the tighter D/E/F trio, a sign crop from both scored frames and the full three-column comparison. The card shows the centre sign. The merged preview still had flat English lettering. `rigging` follows the bracket, doorway, corridor, guesthouse and wall comparisons, then the first bat and final coin pair. The right-hand bat is clearer than the whole canopy. The wall comparison includes the three saddle and sleeve views from the apartment work. The 73 cables have 146 supported ends. Skip black regions and mixed-sample passes that repeat the same crop. |
| **Taxi.** Production 9711–9719, 9749, 9771–9809, 9865, 10007 and 10013. [Opus-R23 Pkg 2 (Opus 5.6 XHigh): Crowd/Capes/Shoes, Drain Grate, Taxi...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3A6e0835c0-1152-4e14-9860-a55069b3a001%3Adelegate-task%3A988a2007-2149-4835-b095-30c58c66ce12) 86, 214–222, 293–302. | `roof` pairs the two owner angles and two clay renders, then checks the side rail and its ends. The side view shows what was kept. `pillar` uses the side bar, side stripes, two trial profiles, rear stripes, rear lamp and silver paint before and after, then the street check and sealed comparison. The revised side reflection is the cover. The flat paint, extra wavy stripes, near-blank clay and distant studio car add little beside the bar. `beads` keeps the rejected small drops, four surface inspections, the two reds and the finished door and bonnet. The first reduction followed a review. The filmmaker reversed it. The restored studio bonnet is clearer than the last wide shot. `cab_red` replaced the cab finish while preserving the kitchen material. |
| **Fitting the canvas.** Production 9306, 9531–9552, 9763. [Opus-R23 Pkg 1 (Opus 5.6 XHigh): Shot 02 Canvas Trouser Geometry \& Ho...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3A6e0835c0-1152-4e14-9860-a55069b3a001%3Adelegate-task%3A1ea3f263-bd25-41f5-a000-051848af7411) 147–168, materials 313 and 425–429. | `canvas` starts with the box overlay, red before and green after. The old left sample included 31% other material. The corrected Round 22 reading fell from 2.67 to 0.88. The pairs are A1/A2, A4/A5, A7/A9 and B2/B3, with B6 alone. In each, clay is below the fabric. The strong and final grain tests lead to the sealed comparison. The card uses the middle top panel. The sealed left and right texture ratios are 1.102 and 1.025. Keep the panel’s reservation about padded folds. The seated difference image and full clay frame are preservation checks. |
| **Queue and water.** Street workshop 214–220, materials 425 and [Opus-R23 Pre-Render Blind Lens F Preview Gate (GPT-6.3-Astra XHigh)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3A52356671-4b5c-4349-9321-6fb0b0b2befe%3Adelegate-task%3A7bba55f5-2d07-4181-b062-acdf979834d1) 64–80. Production 9875. | `queue` keeps the rejected rim, joined hoods, dispensary grouping, price checks and the finished walk and queue. Its cover is the final doorway crop. Both preview rows of the price study used cached lettering. Compare the 5 with the timber after repainting. `gutter` shows the grate, three treatments of the glints, the wheel spray pair and scored view. The card isolates the newest reflection. Omit the superseded loose strap and repeated full streets. |
| **Apartment.** Production 9670–9682, 9740–9742, 10002 and 10035. [Opus-R23 Pkg 4 (Opus 5.6 XHigh): i03 Stepped Door Moulding, i04 Fine ...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3A6e0835c0-1152-4e14-9860-a55069b3a001%3Adelegate-task%3A67540cf7-2ac3-4628-a50b-0cd703240241) 71, 164–189 and materials 104, 288, 425–429. | `lamp` keeps both rows of the sconce close-up, the shallow test, the comparison with the older glass, all four glow settings and the final hallway crop as cover. `door` compares the profile and finer wire with both scored views. The closed panel is visible only before the door swings open. `table` keeps three rail tests, the small teapot studies, enlarged clay and glaze, pulls, palm, arm wear, the full room comparison and the scored kitchenette. The cover uses the scored rail. The dark kitchen pot is a separate later request. The temporary mismatch in the door check was resolved in the sealed build. |
| **Checks.** Production 9684–9703, 9875, 9992–10082. | The 396 build limit and 400 audit ceiling were removed. Material ownership checks stayed. The scene used 391 materials, with no Light Path or ambient occlusion nodes or drivers. Reuse the archived audit and diagrams. The motion and sound galleries retain their existing covers and versions. |

**Evidence recovery.** During contact-sheet inspection, the final operand of one command was the two-tube drawing instead of a temporary output. The affected `letterforms_2tube_and_trays_over_glyphs.png` was restored with the original drawing procedure from activity 110, the saved boxes and the archived handoff script. The procedure reproduced its companion one-tube PNG and the complete paths file byte for byte. The two-tube output is 422,590 bytes, SHA-256 `c332c2874c4c690717a78f4879d375811d464a90f85b3b007286a702b8d7f8aa`. The original pre-inspection checksum was unavailable. Both candidate scans gave the same pairs. No production still was affected.

<details>
<summary>Round 23 working originals for the 70 published WebPs</summary>

The first column names the copy in [studies](../web/studies/). Paths in the second column are relative to the private preview handoff, except for the two scored round folders. Read files in panel order. Numbers in parentheses are source x, y, width and height in pixels from the upper left. The two sconce lamps, the doorway, the closed door and the pot have separate views. The four-pixel magenta strips and the unused coloured square in the light trials are outside the selections. Captions and the source table above give the versions and review positions.

| Study | Working source or archived crop |
| --- | --- |
| [glass-route](../web/studies/glass-route.webp) | `side_test_english_neon/letterforms_1tube_over_glyphs.png` + `side_test_english_neon/letterforms_2tube_and_trays_over_glyphs.png` |
| [glass-mint](../web/studies/glass-mint.webp) | `side_test_english_neon/iterations/f0906_A_iter1_mint_glass.jpg` + `side_test_english_neon/iterations/f0906_B_iter1_mint_glass.jpg` + `side_test_english_neon/iterations/f0906_C_iter1_mint_glass.jpg` + `side_test_english_neon/iterations/f0906_D_iter1_mint_glass.jpg` |
| [glass-choice](../web/studies/glass-choice.webp) | `side_test_english_neon/iterations/f0906_B_iter2_emerald_glass_18mm_low.jpg` + `side_test_english_neon/iterations/f0906_C_iter2_emerald_glass_18mm_low.jpg` |
| [glass-ends](../web/studies/glass-ends.webp) | `side_test_english_neon/iterations/f0906_B_iter2_macro_3x.jpg` + `side_test_english_neon/iterations/f0906_C_iter2_macro_3x.jpg` + `side_test_english_neon/iterations/f0906_D_iter2_macro_3x.jpg` |
| [glass-context](../web/studies/glass-context.webp) | `side_test_english_neon/iterations/f0906_B_iter3_full_18mm_low.jpg` (835, 540, 1060, 540) + `side_test_english_neon/iterations/f0906_C_iter3_full_18mm_low.jpg` (835, 540, 1060, 540) |
| [glass-doorway](../web/studies/glass-doorway.webp) | `side_test_english_neon/english_neon_f0540_sheet.jpg` (0, 40, 2024, 1016) |
| [glass-line](../web/studies/glass-line.webp) | `side_test_english_neon/english_neon_f0906_sheet.jpg` (74, 44, 1556, 1750) |
| [glass-macro](../web/studies/glass-macro.webp) | `side_test_english_neon/f0906_B_1tube_open_macro_3x.jpg` |
| [pillar-side](../web/studies/pillar-side.webp) | `pkg2_evidence/cpillar_before_side_bar.png` + `pkg2_evidence/cpillar_after_side_bar.png` |
| [pillar-stripes](../web/studies/pillar-stripes.webp) | `pkg2_evidence/cpillar_before_side_zebra.png` + `pkg2_evidence/cpillar_after_side_zebra.png` |
| [pillar-trials](../web/studies/pillar-trials.webp) | `pkg2_evidence/cpillar_candidate_turn3_side_zebra.png` + `pkg2_evidence/cpillar_candidate_turn5_side_zebra.png` |
| [pillar-rear](../web/studies/pillar-rear.webp) | `pkg2_evidence/cpillar_before_rear_zebra.png` + `pkg2_evidence/cpillar_after_rear_zebra.png` |
| [pillar-lamp](../web/studies/pillar-lamp.webp) | `pkg2_evidence/cpillar_before_rear_bar.png` + `pkg2_evidence/cpillar_after_rear_bar.png` |
| [pillar-paint](../web/studies/pillar-paint.webp) | `pkg2_evidence/cpillar_before_rear_paint.png` + `pkg2_evidence/cpillar_after_rear_paint.png` |
| [pillar-context](../web/studies/pillar-context.webp) | `pkg2_evidence/cpillar_scene_f1060_f1150_left_r22_right_r23.png` |
| [lamp-old](../web/studies/lamp-old.webp) | `pkg4_i03_sconce_closeup.jpg` (0, 68, 2825, 900) |
| [lamp-shallow](../web/studies/lamp-shallow.webp) | `pkg4_evidence/sconce_iter1_shallow_flutes.png` |
| [lamp-compare](../web/studies/lamp-compare.webp) | `pkg4_home_interior_preview.jpg` (1339, 4316, 1338, 640) |
| [lamp-glow](../web/studies/lamp-glow.webp) | `pkg5_evidence/iter_sconce_glow_0_.35_.77_1.4.png` · 4 panels of 456 × 475 with four pixels between them, read across each row |
| [lamp-room](../web/studies/lamp-room.webp) | `pkg4_i03_sconce_closeup.jpg` (0, 1036, 2653, 900) |
| [lamp-sealed](../web/studies/lamp-sealed.webp) | `opus-r23/i03_hallway.jpg` (405, 122, 380, 305) |
| [beads-small](../web/studies/beads-small.webp) | `pkg2_street_geo_preview.jpg` (0, 34, 1060, 810) |
| [beads-bonnet](../web/studies/beads-bonnet.webp) | `pkg2_evidence/beads_bonnet.png` |
| [beads-wing](../web/studies/beads-wing.webp) | `pkg2_evidence/beads_fender.png` |
| [beads-bumper](../web/studies/beads-bumper.webp) | `pkg2_evidence/beads_bumper.png` |
| [beads-roof](../web/studies/beads-roof.webp) | `pkg2_evidence/beads_roof.png` |
| [paint-study](../web/studies/paint-study.webp) | `pkg5_evidence/cab_red_f1060_taxi_red_left_cab_red_right.png` · 2 panels of 1120 × 480 with four pixels between them, read across each row |
| [paint-check](../web/studies/paint-check.webp) | `opus-r23/f1060_dev.jpg` (1084, 603, 685, 278) |
| [beads-sealed](../web/studies/beads-sealed.webp) | `opus-r23/f0540_dev.jpg` (1068, 553, 848, 421) |
| [roof-front](../web/studies/roof-front.webp) | `pkg2_evidence/roof_r22_owner_angle.png` + `pkg2_evidence/roof_r23_owner_angle.png` |
| [roof-fold](../web/studies/roof-fold.webp) | `pkg2_evidence/roof_r22_clay.png` + `pkg2_evidence/roof_r23_clay.png` |
| [roof-rail](../web/studies/roof-rail.webp) | `pkg2_evidence/roof_r23_gutter.png` |
| [roof-side](../web/studies/roof-side.webp) | `pkg2_evidence/roof_r23_side.png` |
| [canvas-sample](../web/studies/canvas-sample.webp) | `pkg1_shot02_body_preview.jpg` (1600, 482, 800, 418) |
| [canvas-crease](../web/studies/canvas-crease.webp) | `pkg1_iterations/pkg1_a1_shaded_clay.jpg` + `pkg1_iterations/pkg1_a2_shaded_clay.jpg` |
| [canvas-flap](../web/studies/canvas-flap.webp) | `pkg1_iterations/pkg1_a4_shaded_clay.jpg` + `pkg1_iterations/pkg1_a5_shaded_clay.jpg` |
| [canvas-rolls](../web/studies/canvas-rolls.webp) | `pkg1_iterations/pkg1_a7_shaded_clay.jpg` + `pkg1_iterations/pkg1_a9_shaded_clay.jpg` |
| [canvas-hem](../web/studies/canvas-hem.webp) | `pkg1_iterations/pkg1_b2_shaded_clay.jpg` + `pkg1_iterations/pkg1_b3_shaded_clay.jpg` |
| [canvas-pocket](../web/studies/canvas-pocket.webp) | `pkg1_iterations/pkg1_b6_shaded_clay.jpg` |
| [canvas-grain](../web/studies/canvas-grain.webp) | `pkg5_evidence/iter_canvas_strong_then_final.png` · 2 panels of 840 × 480 with four pixels between them, read across each row |
| [red-drops](../web/studies/red-drops.webp) | `pkg3_evidence/droplets_r22_left_r23_right.jpg` |
| [red-trials](../web/studies/red-trials.webp) | `pkg5_evidence/iter_halo_R230_a1.2_a2.1_a3.4_vs_gold.png` · 4 panels of 595 × 323 with four pixels between them, read across each row |
| [red-tighter](../web/studies/red-tighter.webp) | `pkg5_evidence/iter_halo_tighter_D_E_F.png` · 3 panels of 595 × 323 with four pixels between them, read across each row |
| [red-sign](../web/studies/red-sign.webp) | `opus-r22/f0906_dev.jpg` (960, 670, 740, 392) + `opus-r23/f0906_dev.jpg` (960, 670, 740, 392) |
| [cables-windows](../web/studies/cables-windows.webp) | `pkg3_evidence/f0540_brackets_r22_left_r23_right.jpg` |
| [cables-street](../web/studies/cables-street.webp) | `pkg3_evidence/f540_r22_top_r23_bottom.jpg` |
| [cables-corridor](../web/studies/cables-corridor.webp) | `pkg3_evidence/f1150_r22_top_r23_bottom.jpg` |
| [cables-guesthouse](../web/studies/cables-guesthouse.webp) | `pkg3_evidence/f1260_r22_left_r23_right.jpg` |
| [cables-wall](../web/studies/cables-wall.webp) | `pkg4_home_interior_preview.jpg` (0, 3728, 2817, 520) |
| [bat-start](../web/studies/bat-start.webp) | `pkg3_evidence/f0906_iter_a.jpg` (656, 148, 400, 462) |
| [bat-coin](../web/studies/bat-coin.webp) | `pkg3_evidence/bat_coin_r22_left_r23_right.jpg` |
| [lower-door](../web/studies/lower-door.webp) | `pkg4_home_interior_preview.jpg` (0, 68, 2170, 620) |
| [fine-wire](../web/studies/fine-wire.webp) | `pkg4_home_interior_preview.jpg` (0, 756, 1662, 900) |
| [door-sealed](../web/studies/door-sealed.webp) | `opus-r23/i03_hallway.jpg` (700, 252, 500, 668) |
| [panel-wire](../web/studies/panel-wire.webp) | `opus-r22/i04_threshold.jpg` (0, 0, 620, 1080) + `opus-r23/i04_threshold.jpg` (0, 0, 620, 1080) |
| [table-rails](../web/studies/table-rails.webp) | `pkg5_evidence/iter_table_rail_A_B_C.png` · 3 panels of 484 × 418 with four pixels between them, read across each row |
| [teapot-pixels](../web/studies/teapot-pixels.webp) | `pkg4_evidence/teapot_1x_grade_variants.png` |
| [teapot](../web/studies/teapot.webp) | `pkg4_evidence/teapot_4x_clay.png` + `pkg4_evidence/teapot_4x_glaze.png` |
| [chest-pulls](../web/studies/chest-pulls.webp) | `pkg4_home_interior_preview.jpg` (0, 2432, 837, 640) |
| [palm](../web/studies/palm.webp) | `pkg4_home_interior_preview.jpg` (0, 1724, 1791, 640) |
| [chair-arms](../web/studies/chair-arms.webp) | `opus-r23/i01_living.jpg` (1230, 590, 690, 490) |
| [queue-hoods](../web/studies/queue-hoods.webp) | `pkg2_evidence/hoods_top_r22_bottom_rejected_loose_rim.png` |
| [queue-fixed](../web/studies/queue-fixed.webp) | `pkg2_evidence/hoods_r23_final_f0540.jpg` |
| [queue-dispensary](../web/studies/queue-dispensary.webp) | `pkg2_evidence/dispensary_f1060.jpg` |
| [queue-price](../web/studies/queue-price.webp) | `pkg5_evidence/merged_tree/f0540_dev.jpg` (399, 436, 183, 124) + `opus-r23/f0540_dev.jpg` (399, 436, 183, 124) + `pkg5_evidence/merged_tree/f1060_dev.jpg` (65, 490, 183, 124) + `opus-r23/f1060_dev.jpg` (65, 490, 183, 124) |
| [queue-contrast](../web/studies/queue-contrast.webp) | `opus-r22/f1150_dev.jpg` (1210, 280, 680, 706) + `opus-r23/f1150_dev.jpg` (1210, 280, 680, 706) |
| [queue-late](../web/studies/queue-late.webp) | `opus-r23/f0540_dev.jpg` (336, 325, 530, 437) |
| [grate](../web/studies/grate.webp) | `pkg2_street_geo_preview.jpg` (1122, 34, 1278, 810) |
| [gutter-glints](../web/studies/gutter-glints.webp) | `pkg5_evidence/iter_gutter_r22_t1like_dashes.png` · 3 panels of 1306 × 292 with four pixels between them, read across each row |
| [spray](../web/studies/spray.webp) | `pkg2_evidence/spray_left_r22_right_r23_f0540.png` |

</details>

### Round 22 evidence

Use the filenames below in the preserved Round 22 owner studies. Their working directory is private. Production message numbers refer to the main discussion. The dates in AI Process are UTC, so the conversation on 30 December leads to a 31 December Sydney journal entry.

| Decision and working evidence | Editorial choice |
| --- | --- |
| Taxi · 9333–9374, 9408–9431. [Opus-R22 Polish A (Opus 5.6 XHigh): Shorten Taxi Nose to Gold \& Taper...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abb07dfed-64f5-4dad-9231-75aa9c22436f%3Adelegate-task%3Adfae7718-5c5b-486e-aa93-1c8a5975a4a8) 279–445 and [Opus-R22 Crown Comfort Reference Review (GPT-6.3-Astra XHigh)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abb07dfed-64f5-4dad-9231-75aa9c22436f%3Adelegate-task%3A4e776ec8-cb12-47da-910d-f94f1c5dd53b) 74–88. | `taxi_crown_front_hifi.jpg` supplies the shaded and clay grille row for `grille-fit.webp`. Skip the separate vehicle photograph and the obscured plate. 382 and 401 asked for the heavy bottom row and a smaller apparent gap. 410–445 supersede the early 18 mm report with a 20 mm bar. `f0540_final_taxi_preview.jpg` supplies `mirror-taper.webp`. The final card is the right-hand R22 nose from the archived comparison. The cab overview ends on the full panorama. Keep the earlier short nose and grid, leaving out repeated doorway views. |
| Boots · 9189, 9224, 9248, 9301–9308. [Opus-R22 Polish B (Opus 5.6 XHigh): Shot 02 Broad Boot Bridge/Heel, B...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abb07dfed-64f5-4dad-9231-75aa9c22436f%3Adelegate-task%3A0d5a3e84-64ea-46d1-8ff9-1eca41b8538f) 112–300, [Opus-R22 Polish B-Denim (Opus 5.6 XHigh): Shot 02 Washed Black Fine-D...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abb07dfed-64f5-4dad-9231-75aa9c22436f%3Adelegate-task%3Adf62d6c8-cccf-4b83-b5de-9274ff79e2c9) 104–182 and [Opus-R22 Shot 02 Boot \& Trouser Review (GPT-6.3-Astra XHigh)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abb07dfed-64f5-4dad-9231-75aa9c22436f%3Adelegate-task%3Aa0e1e56a-efd3-4487-9a10-66b2baea1786) 69–77. | The stance gallery ends with the sealed three-way comparison. The boot width study still shows the first enlargement beside its revision. The two similar full-frame previews show different boots but repeat stages already in the sheets. `shot02_denim_material_preview.jpg` supplies three enlarged rows for `canvas-folds.webp`. Despite its name the last column is cotton duck. Use the revised shin as the cloth cover. The separate intermediate weave remains. |
| Armchair · 9237–9246, 9259–9289, 9319–9321, 9342 and 9408. [Opus-R22 Polish C (Opus 5.6 XHigh): Remodel i01 Armchair to Compact G...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abb07dfed-64f5-4dad-9231-75aa9c22436f%3Adelegate-task%3Ae9646b99-df32-4c1a-b087-0a2d3adddbdd) 201–483 and [Opus-R22 i01 Armchair Remodel Review (GPT-6.3-Astra XHigh)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abb07dfed-64f5-4dad-9231-75aa9c22436f%3Adelegate-task%3A75bb46e0-8e0d-425d-aeef-4a612ecfb2bd) 37–124. | The first plan, oversized cord and stiff ribs survive in the earlier tracked studies. The worker reused filenames. The last `i01_cushion_edge_closeup.jpg` and `i01_corduroy_pillow_closeup.jpg` supply `chair-piping.webp` and `pillow-centred.webp`. The seat and the dark fold at the foot of the pillow were separate corrections. `i01_final_chair_colour.jpg` supplies `chair-finish.webp`, including the worn arm. The card uses the final colour test of the chair. The sealed opening goes with Apartment 408. The chair and wall comparison finishes Wallpaper, where the print sheet is a clearer cover than the narrow strip beside the scroll. |
| Neon · 9184–9218, 9323, 9387, 9408–9431. [Opus-R22 Neon Chinese Drop-Shadow Design Audit (GPT-6.3-Astra XHigh)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abb07dfed-64f5-4dad-9231-75aa9c22436f%3Adelegate-task%3A171ed90c-b9e5-4b76-a949-93faab316306) 44, [Opus-R22 Neon Facade Drop-Shadow Re-Review #1 (GPT-6.3-Astra XHigh)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abb07dfed-64f5-4dad-9231-75aa9c22436f%3Adelegate-task%3A0fe3c075-11d7-4705-9efc-60cd55947f25) 15–88, [Opus-R22 Neon Facade Drop-Shadow Re-Review #2 (Claude Opus 5.6 XHigh)](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Abb07dfed-64f5-4dad-9231-75aa9c22436f%3Adelegate-task%3Af68f792a-c163-41f0-9c05-a2649721a34a) 18–90 and [Opus-R22 Polish D Round 2 (Opus 5.6 XHigh): Floating Shielded Neon Ch...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3A840b9e08-b8e2-4350-a574-6ea25b2a9d76%3Adelegate-task%3Ab907ad4d-2342-4068-86c0-970fa17547b4) 164–344. | Keep the inverted test and the prediction. `shot03_neon_shadow_keyproof.jpg` supplies `neon-key.webp`. The board, lamps off and lamps on are distinct. `shot03_final_dark_board.jpg` supplies the three enlargements in `neon-board.webp`. These include the too-red intermediate. The other comparison sheets repeat those frames or the earlier lettering test. The temporary chalky preview no longer survives as a separate file. The R22 enlargement of 酒家 is the new lighting cover. The original lettering quest ends on the full canopy with a separate reverse view. |
| Last colour and material checks · [Opus-R22 Final Lookdev Integration (Opus 5.6 XHigh): Darker R21-Style...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3A840b9e08-b8e2-4350-a574-6ea25b2a9d76%3Adelegate-task%3Acc7d6590-29a6-427d-9e33-d2cc7d6ab7a5) 117–180, production 9431, 9484–9559. | The last chair, mirror and neon sheets are tests. Keep their captions distinct from the scored frames. The optics sheet tests different treatments of the same lettering. The scorecard and study sequence record the judges’ reservations about canvas even though all three preferred the new downward view. |

The eight new WebPs keep the selected panels at their original scale. The four indexed R22 sheets reuse the tracked JPEGs. The archived pictures remain intact. The build also removes measured dark dividers from the existing boot measurements, first seat and pillow studies, and earlier weave comparison. The first two 1,160 × 680 cushion panels begin at x = 16 and 1,192. The fabric enlargement comes from the trouser study at activity 50, with the reference on the left. The boot measurements keep the coloured overlays and labels. Their printable versions retain labels and margins. Overwritten working files, private attachment links and job labels stay out of the site. The duplicate scan included all 25 preserved candidates. Ten exactly matched existing study files. Keep the distinct bonnet profile, bumper end, driver height, room arrangement, dated optics tests and waveform takes when the similarity check flags them.

### Earlier selection notes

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
| Timeline | Follow [Update the Timeline](#update-the-timeline) for every journal entry. The chart, entry and links share the round number. |
| Rounds and Compare | Keep `chapters[r]` aligned with round number. Use `[date, title, summary, story, visual, technical, shot, checks?]`, verified panel means or two `null` values. Check dates, diagnostic and proof labels in [main.jsx](../web/src/main.jsx) and [Compare.jsx](../web/src/Compare.jsx). For new entries use a quoted ISO calendar date such as `2027-01-02`. Existing numeric days refer to December 2026. Check the ten reference routes and milestones in [Hero.jsx](../web/src/Hero.jsx). |
| Production studies, Audio and Watch film | Review extras, crops, optics, diagrams, auditions, mix approval and actual clip versions. Connect relevant studies through `Quest` and the media index. Check the selected mix against the cut, preserve silent studies and label proof extracts, contact sheet crops and native stills accurately. |
| AI Process | For an instructive exchange with an inspectable result, check `web/src/AIProcess.jsx` and `web/src/briefs.js`. Verify speaker, UTC date, exact public words, images, captions and links. Preserve historical prompts. |
| Glossary and Taxonomy | Follow the glossary guide on the same messages, including compound descriptions, examples, aliases, classifications and related terms. A definition explains a word. A quest explains why the filmmaker cared about the detail. |

### Update the Timeline

1. **Start with the journal.** Check the dated entry in [story.js](../web/src/story.js) against [the history](HISTORY.md), the archived review and its scorecard. Keep one entry per round, including diagnostics and unchanged scores. Use the calibrated result when a panel repeats a review. The Timeline takes its order, dates, titles, scores and featured shot from this list. Counts, date groups and the latest-round link follow automatically.
2. **Write the short version.** Give the journal entry a short, factual title naming the object and change. For example, “A 285-metre street” tells readers what grew. In [roundHighlights.js](../web/src/roundHighlights.js) add or revise the `highlights` entry keyed by round number. Use one or two conversational sentences, up to 32 words. Say what changed and why someone watching the shot would notice. Include a verified number when it clarifies the change. The two scores already appear beneath the text. Leave the detailed explanation to Rounds. The journal summary fills a missing entry while drafting.
3. **Measure each round.** The Gantt chart has one row and one elapsed-time bar per round. Use `[start, finish, text]` in [roundHighlights.js](../web/src/roundHighlights.js). Supply full ISO timestamps with the local UTC offset at each end, for example `2026-12-26T22:01+11:00` and `2026-12-27T09:16+11:00`. Keep the journal date separate. The bar runs across midnight and includes pauses. Use the recorded production window from [History](HISTORY.md), with the initial review included when recorded. Exclude follow-up rescoring and publication. A render time alone cannot measure a whole round. When the record is incomplete, check the timestamped kickoff and final review, add `'estimated'` as the fourth field and cite both sources below. If either endpoint is unknown, use `null` for both. Keep the row and omit the bar until the missing evidence is found.
4. **Check the image.** Use the journal’s zero-based shot index. Inspect the still, its full-size view and the same view in Compare. Preserve historical versions when adding a newer round. An unscored diagnostic gets no scores. If its still is missing in a build, keep the notes and omit the image and comparison there.
5. **Test the path through the site.** Run the [Timeline tests](../web/tests/timeline.spec.js) with the suites below. Open `?page=Timeline&round=10` and the newest entry. Check the pinned chart as you scroll in both directions, relative bar lengths, overnight spans, gaps, the three-round phone window at each end, the round picker, zoom, notes, Compare and browser Back. Include the range covered and any missing stills in the handoff.

#### Timing sources

[History](HISTORY.md#complete-hill-climbing-history-scores--timings) records the start and finish of Rounds 00–14 and 17–19 in Sydney time. Use the original Round 08 window for the bar and its calibrated scores for the entry. Round 00 includes a pause, so the bar spans 3 h 06 min even though active work took about 89 minutes.

Through Round 23 the remaining estimates use positions in [Recreate Neon City Blender Render](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/03a92a53-ae3a-40c6-88e1-7a5ab706e979). The visible ≈ marks elapsed time between reports. A status report can arrive after the event.

| Round | Kickoff | End of initial review |
| --- | --- | --- |
| 15 | 6052, builder underway | 6249, diagnostic review handed to Round 16 |
| 16 | 6249, implementation team underway | 6380, three judges finished |
| 20 | 7496, four workers launched | 8024, last blind comparison finished (activity view) |
| 21 | 8142, new round underway | 8514, all six cross-reviews finished |
| 22 | 8566, first workers launched | 9559, all twelve evaluations finished |
| 23 | 9668, five packages running | 10082, review finished before archiving |
| 24 | [Opus-R24 Side-Test A (Opus 5.6 XHigh): Golden Dragon Chinese Fretwork...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A6f0197ea-8b77-4471-a05a-25c98770c0d1) 0 at 20:53:52 in Sydney, confirmed in production 10210 | [Opus-R24 Cross-Review: Gemini Neon XHigh of Opus 5.6 XHigh](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A0ae88e60-2026-4917-a6d7-6f164266bd9e) 186 at 04:30:02, confirmed at 10459. Rounded to the nearest minute, about 7 h 36 min overnight. |
| 25 | [History](HISTORY.md) gives 05:26 on 1 January 2027 in Sydney. | 13:08 the same day, 7 h 42 min. The short pause request at 10555 was withdrawn at 10559. Later archiving is outside the bar. |
| 26 | [Opus-R26 Wave 1 Pkg 1 (Opus 5.6 XHigh): Human Anatomy, Tailored Capes...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A9313cf01-32ad-4f28-8958-d99b322d24ea) opened at 13:19:31 Sydney time. The other three packages followed within one second. Production 10793 confirms all four. | [Opus-R26 Cross-Review: Gemini Neon XHigh of Astra XHigh](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A826943eb-d229-4a00-8c77-bbf4edf12558) 181 at 21:47:24, 8 h 28 min after kickoff. Round 25 archiving overlapped this window. |
| 27 | Production activity 11010 created the branch at 21:50:16 on 1 January. [Opus-R27 Wave 1 Pkg 1 (Opus 5.6 XHigh): Awning Rail, Crowd Capes/Ponc...](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3A962ae2d7-1265-433f-a769-2901fd62b86c) opened at 21:52:26. Use the [history](HISTORY.md) estimate of 21:50. | [Opus-R27 Cross-Review: Opus 5.6 XHigh of Gemini Neon XHigh](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ac19c21c6-93ae-4706-bb46-84edffbfca01) finished at 03:31:42 on 2 January (position 168). The estimated span is 5 h 42 min. The owner paused rendering at 02:24. Reviews continued through the pause. |
| 28 | Production 11205 at 12:22:29 AEDT on 2 January lifted the pause. Production 11224 confirms the launch of four packages. | [Opus-R28 Cross-Review: Opus 5.6 XHigh of Gemini Neon XHigh](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/thread:delegated-task:command%3Amcp%3Ac8472447-49d8-4a9e-ada0-38d1d9b14564%3Adelegate-task%3Ac8a16646-91af-45cd-bb9f-033093f31302) position 126 at 20:58:30 AEDT. The [history](HISTORY.md) puts the finish at about 20:58. This gives approximately 8 h 36 min, excluding the pause since Round 27 and later archiving. |

### Refresh current images

Do this for every completed hill climb, even when the scores stay the same. Record the latest scored round and any older assets still in use in the handoff.

1. Archive the reviewed stills, metrics and sign proof in `docs/rounds/opus-r<N>/`. Update the score trajectory and the matching light and dark scorecards in `docs/diagrams/`. Match the six street shots and four interiors to the existing camera slots. Keep the original filenames. Check the actual images against the round review before adding them.
2. Add the chapter and both verified panel means to [story.js](../web/src/story.js). Both builds follow the journal automatically. The [current image selection](../web/src/roundAssets.js) uses the newest scored production still for each shot. A diagnostic pass, video extract, contact sheet crop or in-progress study cannot replace a reviewed still. When a native still is missing, check the previous matching shot and its original round label.
3. Inspect **Interiors & furniture** in Glossary, then open the same view in Taxonomy. Check the section crop, round label, full-size file and gallery navigation. In Hero Shots, check that **Revise and repeat** opens the same round as its thumbnail and scores. In AI Process, use the newest round with both the front and reverse sign views. Verify the per-shot scorecard in the judging story.
4. Keep the generated references, dated comparisons, motion proofs, named experiments and before/after studies at their original revisions. When a later result answers a study, add it to that story with the correct date and evidence. Leave the earlier observation visible.

### Check both media paths

[media.mjs](../web/media.mjs) stages local files and [pages.mjs](../web/pages.mjs) restores the checksum-verified release. Both use [rounds.mjs](../web/rounds.mjs) for new rounds and [studies.mjs](../web/studies.mjs) for the selected pictures. The last journal entry sets the end of the media index. There is no separate round number to update. Check the mapping of six exterior shots and four interiors from R03. Keep proof extracts in their own gallery. Check that each new chapter and film points to the correct version.

Keep the published edition below [GitHub’s 1 GB Pages limit](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits). Both the [indexer](../web/pages.mjs) and the [size and image tests](../web/tests/archive.spec.js) enforce a lower budget of **940,000,000 bytes**. Count regular files recursively in `web/dist`, including the app and fonts. The deploy workflow runs the indexer before upload.

The local and documentation builds use the original files. From Round 28, Pages publishes a lighter copy of four kinds of picture. Each keeps its filename, format and pixel dimensions, and is used only if it is smaller than the staged file.

| Picture | Published copy |
| --- | --- |
| Lossless working study in `web/studies/`, from 120,000 bytes | WebP at quality 77 below 500,000 bytes and 70 from there up, effort 5, smart chroma subsampling |
| JPEG working study in `web/studies/`, from 250,000 bytes | MozJPEG at quality 82 |
| Supporting round sheet: street and apartment contact sheets, surface details, optics, stride strip and colour test | MozJPEG at quality 88 |
| Measured WebP join: round comparison plates and joined A/B pairs | WebP at quality 90, effort 5, smart chroma subsampling. Kept lossless if the copy measures under 33 dB PSNR against the join, as with large areas of saturated neon |

Scored stills, reference images, the rear sign proof, diagrams, early concepts and PNG joins stay byte for byte. So does a supporting sheet that exists only in the release packs, because there is no tracked original to link. Ordinary 460-pixel thumbnails use quality 64. Thumbnails for joins and the selected cover crops use quality 83. Both come from the staged source, never from a lighter copy.

**Every lighter copy has a link to its untouched source** at the workflow revision (`main` in a manual build), served from `raw.githubusercontent.com`. **Lossless original** or **Original JPEG** appears beside a study and in the full-size viewer for studies and round images. A join links to the sheet it was cut from, including its margins and labels. The sheets were JPEGs to begin with, so the old lossless joins took more than three times the space of the evidence behind them. The [media tests](../web/tests/archive.spec.js) check that each link names a tracked file, that dimensions match and that every joined panel still sits in the right place. Small changes in colour and grain are visible in the lighter copies, so use the original for a pixel measurement. Verify the links at the published revision after merge.

**Round 28 delivery change.** The Round 27 site rebuilt here at 933,404,171 bytes, with 6.6 MB left under the 940 MB check. Working studies were already light at about 75 MB. Most of the remaining weight was in round plates, joins and supporting sheets. The policy above brings the same Round 27 content to **803,900,025 bytes**, a saving of 129.5 MB, before any Round 28 picture is added. 583 pictures have an original link. Two plates full of red neon, `r23-hero_neon` and `r25-seafood_r22shadow_guardrail`, stay lossless under the 33 dB rule. Neon strokes, rain, lettering and weathering were compared at 2× on the surface sheet, the restaurant sign, the pawn coin and the optics sheet.

| Group, same Round 27 content | Before, MB | After, MB |
| --- | ---: | ---: |
| Round comparison plates | 73.43 | 20.67 |
| Studies, joins and other WebP | 103.86 | 75.27 |
| Contact sheets | 55.27 | 35.28 |
| Optics, stride, colour and rear proofs | 51.88 | 37.25 |
| Surface details | 30.77 | 17.20 |
| Scored and diagnostic shots (unchanged) | 262.68 | 262.68 |
| Movies and recordings (unchanged) | 268.62 | 268.62 |

**Round 28 result.** The complete published edition occupies **835,697,159 bytes in 2,322 regular files** (835.70 MB). That is 31,797,134 bytes above the lighter Round 27 baseline and 14,302,841 bytes below the 850 MB target. It leaves 94,302,841 bytes under the 930 MB limit for this delivery and 104,302,841 bytes under the indexer’s check. The 659 distinct original links resolve to the exact sources in this checkout. Verify the public revision after merge.

The first complete Round 28 trial was 835,692,772 bytes. The snapshot storyboard still had a small remnant of the old caption. Restoring both complete 270-pixel rows added 4,380 bytes. The final Timeline correction added 7 bytes to the app. Of the 78 new studies, 76 have lighter copies. The turn plot and second radio test stay lossless. Of 50 measured joins, 44 use smaller WebPs. The lowest RGB PSNR in those 44 is 34.40 dB. The Round 28 taxi and sign comparison joins the two earlier neon plates that remain lossless. The other three exact joins are PNGs.

| Build | Bytes in all regular files | Files | Media files including index |
| --- | ---: | ---: | ---: |
| Documentation | 1,418,231,248 | 2,160 | 2,146 |
| Full local | 2,079,007,528 | 2,322 | 2,308 |
| Pages | 835,697,159 | 2,322 | 2,308 |

**Round 27 size audit.** The Round 26 baseline rebuilt here at **898,690,079 bytes**. A first Round 27 trial at WebP quality 74 used **937,958,083 bytes**. That was inside the build budget but above the requested 935 MB. The finished site occupies **933,404,171 bytes (933.40 MB)**, an increase of 34,714,092 bytes over Round 26. There are 1,595,829 bytes left under 935 MB and 6,595,829 under the 940 MB check. The preferred 920 MB leaves too little room for this selection at the tested settings. Plan a change to how the archive serves media before adding another full round.

The measured Round 27 comparisons alone add 17.32 MB. They keep every panel pixel. The trial with extra lossless compression saved only 218,026 bytes on eight older plates and was stopped. The final policy keeps the smaller WebP studies at the previous quality, including the final lace, mirror, cook and bat details. The section drawing remains lossless. Compare the strokes of 寶, the wire in the glass and the folds beneath the pack at full size. The compressed copies can soften grain or change colour in fine edges. The links to originals remain available for precise comparisons.

<details>
<summary>Round 27 Pages build by source, in decimal MB</summary>

| Group | Round 26 | Round 27 |
| --- | ---: | ---: |
| App | 0.99 | 1.02 |
| Cover crops | 1.35 | 1.88 |
| Diagrams | 0.40 | 0.41 |
| Early studies | 13.66 | 13.66 |
| Manifest | 0.24 | 0.28 |
| Movies | 178.40 | 178.40 |
| Other round images | 135.82 | 142.03 |
| Other studies or joins | 49.02 | 49.03 |
| Recordings | 90.22 | 90.22 |
| References | 27.49 | 27.49 |
| Round plates | 55.75 | 73.07 |
| Scored and diagnostic shots | 250.85 | 262.68 |
| Study copies .jpg | 9.39 | 8.74 |
| Study copies .webp | 68.44 | 66.86 |
| Thumbnails | 16.67 | 17.63 |

The total includes all 2,129 files in the output, including the app, fonts and manifest. Round 27 accounts for 36,003,990 bytes under its round prefix, including thumbnails and crops. The working studies use separate filenames.

</details>

**Round 26 size audit.** The Round 25 index rebuilt here used 972,096,243 bytes (972.1 MB, within 312 bytes of its published handoff). Applying the old quality 95 policy to the Round 26 trial would have produced about 1,037.3 MB. That reconstruction keeps the trial app bundle, thumbnails and exact files, substitutes 301 quality 95 copies (178.1 MB) and adjusts the original links. The first Round 26 trial at WebP quality 80 used 928,387,792 bytes. The final edition uses **898,690,079 bytes (898.69 MB)**. That leaves 41.31 MB under the build budget and 101.31 MB under 1 GB. These are decimal MB before packaging. Do not add the file-type or round totals to the source groups.

<details>
<summary>Pages files by source, format and round</summary>

| Source group | Round 25 MB | Round 26 MB |
| --- | ---: | ---: |
| Audio | 90.22 | 90.22 |
| Cover crops | 1.10 | 1.35 |
| Diagrams | 0.40 | 0.40 |
| Early concepts | 13.66 | 13.66 |
| JPEG study copies | 0.00 | 9.39 |
| Manifest | 0.20 | 0.24 |
| Movies | 178.40 | 178.40 |
| Other round images | 101.69 | 106.48 |
| Other studies and measured joins | 78.69 | 49.02 |
| References | 27.49 | 27.49 |
| Round comparison plates | 42.53 | 55.75 |
| Round shots | 239.04 | 250.85 |
| Surface crops (JPEG) | 27.91 | 29.34 |
| Thumbnails | 21.44 | 16.67 |
| Web application | 0.96 | 0.99 |
| WebP study copies | 148.35 | 68.44 |

| Type | Round 25 MB | Round 26 MB |
| --- | ---: | ---: |
| .css | 0.05 | 0.05 |
| .html | 0.00 | 0.00 |
| .jpg | 407.58 | 412.74 |
| .js | 0.71 | 0.74 |
| .json | 0.20 | 0.24 |
| .mp3 | 90.22 | 90.22 |
| .mp4 | 178.40 | 178.40 |
| .png | 38.35 | 38.35 |
| .svg | 0.03 | 0.03 |
| .webp | 256.35 | 177.72 |
| .woff2 | 0.20 | 0.20 |

The following breakdown counts every file with a round prefix, including dated thumbnails, covers and movies. The longer films account for much of Rounds 04 and 20. The separate study files belong to stories that often span several rounds.

| Round | Round 25 edition MB | Round 26 edition MB |
| --- | ---: | ---: |
| 00 | 5.71 | 5.63 |
| 01 | 5.35 | 5.27 |
| 02 | 21.50 | 21.42 |
| 03 | 23.74 | 23.63 |
| 04 | 58.43 | 58.31 |
| 05 | 12.01 | 11.89 |
| 06 | 11.80 | 11.68 |
| 07 | 11.88 | 11.76 |
| 08 | 11.76 | 11.65 |
| 09 | 12.35 | 12.23 |
| 10 | 15.12 | 14.98 |
| 11 | 12.69 | 12.56 |
| 12 | 19.54 | 19.31 |
| 13 | 15.49 | 15.35 |
| 14 | 15.31 | 15.18 |
| 15 | 15.72 | 15.58 |
| 16 | 15.88 | 15.73 |
| 17 | 19.13 | 18.99 |
| 18 | 19.25 | 19.11 |
| 19 | 19.15 | 19.01 |
| 20 | 123.76 | 123.53 |
| 21 | 18.70 | 18.56 |
| 22 | 25.73 | 25.59 |
| 23 | 28.07 | 27.93 |
| 24 | 29.88 | 29.74 |
| 25 | 33.98 | 33.81 |
| 26 | — | 31.74 |

</details>

For new release-only media update the release index, [verified source map](../web/pages-sources.json) and tag together. Package selected assets in a full published release, verify checksums and downloads, then link it from Watch it and Video releases under the [asset rules](../AGENTS.md). Never edit generated files in `web/public/media` or `web/dist`. A routine site refresh needs no Blender render.

## Test and hand off

Use Node 22.12 or later and Bash from the archive worktree root. See the [build guide](../web/README.md) for media requirements. When running inside an isolated archive worktree while `Opus-R<N+1>` runs in the main production checkout, pass `ARCHIVE_MEDIA_ROOT=<production-checkout>` (read-only access to local `opus_build/stills` and `audio`) and a free `ARCHIVE_PORT` (e.g. `4189`) so tests never touch the live checkout or collide with an existing preview on port `4188`.

```bash
npm ci
npx playwright install chromium
ARCHIVE_DOCS_ONLY=1 ARCHIVE_PORT=4189 npm test
ARCHIVE_MEDIA_ROOT=/home/erika/.t3/projects/hong-kong-film-noir ARCHIVE_PORT=4189 npm test
ARCHIVE_PAGES=1 ARCHIVE_PORT=4189 npm test
node scripts/check-studies.mjs
node web/tests/check-guides.mjs
npm run preview -- --port 4189
```

The first suite works from checked-in files. The second uses local production media (read-only from `ARCHIVE_MEDIA_ROOT`, or the current checkout when unset) without reading rounds newer than the latest chapter in `web/src/story.js`. Playback can be skipped if media is absent. The third runs `npm run build:pages` and tests that edition. It needs curl, tar and access to the release assets. Set `ARCHIVE_CACHE` to reuse verified downloads. Run it last so the preview serves the Pages edition. Compare `web/dist/media/archive.json` with the expected shots, sources, audio and clips. Report exactly which editions and tests ran.

1. Extend [archive.spec.js](../web/tests/archive.spec.js). Check the new cards on desktop and mobile, reload a deep link such as `?page=Side+quests&quest=armchair`, step through its evidence and open the full-size images. Test that the older lowercase links still work and that **Hero Shots** and **Side Quests** use title case. The URL uses one-based shots. Verify the oldest and newest rounds, the reference wipe, full-size sources, extras, audio, film and affected glossary or process links.
2. Recheck each source for late arrivals, recording a review cutoff for any active `Opus-R<N+1>` threads. Include changes in the round’s async archive PR. In the handoff report the old and new positions per thread, revision and rounds covered, quests added or extended, other sections changed, tests, deferred leads and publication status. Record a no-change pass too.
3. Update the [shared ledger](glossary-sources.json) once, through the last fully read and processed message for both reviews. If only one review finished, leave the shared marker in place and record the outstanding range here. If another pass already moved it, recover the gap from the previous value in Git history. Never skip unread messages or move another review backwards. Keep unresolved leads here until resolved, even after advancing.
4. After an authorised merge, check the [Pages workflow](../.github/workflows/pages.yml) and verify changed links at the [public archive](https://jacksondelahunt.com/hong-kong-film-noir/). Pushes to `main` touching `web/**`, `docs/rounds/opus-r*/**`, `docs/diagrams/**`, package manifests or the workflow trigger deployment. Editing only the guides leaves the deployment unchanged. Distinguish local verification from publication.
