# Hong Kong Film Noir production archive

To bring the site up to date, follow the [website update guide](../docs/WEBSITE.md). It covers the shared glossary checkpoint, turning filmmaker feedback into Side Quests, and checking which frames reach GitHub Pages.

Run the app from the repository root with Node 22.12 or later and npm.

```sh
npm ci
npm run dev
```

Open the local URL printed by Vite. Use **Explore evolution** on any of the ten generated hero shots to start with its earliest matching render. **Compare** opens on the Round 04 and Round 10 street corridor when you enter directly from the initial gallery.

## Inspect a shot

- Pick versions A and B independently. A can also hold the generated reference. The numbered timeline and arrow keys step through B. Shift-click or Shift plus an arrow changes A.
- Drag the wipe, zoom both images together and drag either zoomed image to pan. Select the source label under the thumbnails for the unobstructed image at original size.
- Press Play to advance through the available rounds. Each comparison has its own URL. Interior coverage starts at Round 03.
- In [**Timeline**](https://jacksondelahunt.com/hong-kong-film-noir/?page=Timeline), each bar shows how long one round took, including pauses. Times use the Sydney clock and ≈ marks estimates. Scroll or select a round to see its still, scores and notes. The chart shows three rounds at a time on phones.
- In **Side Quests**, follow the numbered thumbnails or use the arrows. Open an image to zoom, then use the arrow keys and Escape to return to the selected study. The sound galleries play individual recordings in place. Try the [walking map](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=motion) or the [boot measurements](https://jacksondelahunt.com/hong-kong-film-noir/?page=Side+Quests&quest=boots).
- Open either production note for the round journal, camera views, tests and related Side Quests. The early Hong Kong and Neon contact sheets are in **Before the first round**.
- The screening room pairs the silent full-length proofs with the approved Stern 2 stereo mix in the browser. The shorter studies stay silent. The **Audio** tab includes alternate mixes, auditions and field recordings.
- Open **Glossary** to browse by subject or search for a word, an alternate spelling or a detail you remember. Try `belt line`, `plum branch` or `diagonal weave`. Select the image control in a section to inspect the latest scored still for that view at full size. The URL preserves the search and section.
- Choose **View message** beneath a definition for a passage from the production conversation, a design brief or a review. Try [fillet](https://jacksondelahunt.com/hong-kong-film-noir/?page=Glossary&q=fillet) to compare the bumper, masonry and upholstery examples. The URL preserves the open example, search and section. [Grille](https://jacksondelahunt.com/hong-kong-film-noir/?page=Glossary&q=grille&example=Grille) shows how this works. The site loads the [reviewed excerpts](src/glossaryMessages.js) when a message is opened.
- Open **Taxonomy** or select any glossary headword to explore its classification. Expand subjects and groups, search by name or description, follow related terms and switch between the different uses of [Herringbone](https://jacksondelahunt.com/hong-kong-film-noir/?page=Taxonomy&term=Herringbone). The [classification data](src/taxonomyData.js) references the original entries by name.
- Open **AI Process** to follow fourteen exchanges between the filmmaker and the models. Expand the opening prompts, switch between references and Blender attempts, or jump to a reusable project brief.

## Sources and output

The [media indexer](media.mjs) stages files under `web/public/media` when you run the dev server or build. The generated folder is disposable. No Blender build, GPU allocation or remote media service is involved.

- The [generated references](../docs/references) and [round archive](../docs/rounds) work on a clean checkout. When native stills are missing, the app identifies crops from the 3 × 2 exterior and 2 × 2 interior contact sheets.
- Local production files in `opus_build/stills` add native frames, the Round 15 diagnostic pass, CPU previews and motion tests. FFmpeg on PATH extracts matching Round 20 frames from the 480p proof at commit `056b98e`. The later taxi revisions are outside this proof.
- Local files in `audio` add the finished mixes, audition exports and field recordings. The reference voice and raw audition subdirectories are excluded.
- The [round text](src/story.js) draws on the [history](../docs/HISTORY.md), [production reports](../docs/prs), render metrics and local production notes. Round 15 was a diagnostic pass. Compare follows the round journal. The Round 20 gallery preserves frames from the earlier 480p proof. The Round 08 numbers use the calibrated review.
- The [glossary](src/terms.js) covers production vocabulary from early studies through the Round 27 revisions. Glossary and Taxonomy use the [latest scored production still for each camera view](src/roundAssets.js). Some terms describe earlier tests or later refinements. Follow the [glossary guide](../docs/GLOSSARY.md) to review new sources and check compound descriptions such as `1960s HK bentwood show-wood club chair`.
- [AI Process](src/AIProcess.jsx) pairs excerpts from the production conversation with the [image prompts](../docs/references/hk_v2/PROMPTS.md) and archived frames. The [briefs](src/briefs.js) include the opening request, six shot descriptions with file instructions omitted, and a new template for readers.

`npm run build` creates a static site in `web/dist`. Use `npm run preview` to serve it. The full local output contains production audio and video. For a smaller build limited to the checked-in documentation media, run `ARCHIVE_DOCS_ONLY=1 npm run build`. Run `npm run media` again to restore the local media index.

## Tests

```sh
npx playwright install chromium
npm test
```

Playwright builds and serves the production app on loopback port `4188` (override with `ARCHIVE_PORT=<port>` to avoid port collisions in parallel worktrees). Run `ARCHIVE_DOCS_ONLY=1 npm test` with tracked images only, `ARCHIVE_MEDIA_ROOT=<production-checkout> npm test` from an isolated archive worktree to read local stills and audio without touching the active production checkout, or `ARCHIVE_PAGES=1 npm test` to build and test the GitHub Pages edition with its published media. Playback requires audio and video.

## GitHub Pages

[Open the production archive](https://jacksondelahunt.com/hong-kong-film-noir/). Changes to the app, archived Opus rounds or diagrams on `main` trigger the [Pages workflow](../.github/workflows/pages.yml). It can also be run manually.

After `npm ci`, use `npm run build:pages` followed by `npm run preview` to run the published edition. This build requires curl and tar. It uses the checked-in references, diagrams and render archive, motion clips from the original video releases and the [v0.12 supplemental media packs](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.12-production-archive). It preserves the original JPEG stills and uses 192 kbps MP3 copies of the local WAV recordings. Supporting sheets, measured joins and large working studies are published as [lighter copies with a link to each original](../docs/WEBSITE.md#check-both-media-paths). The local development build continues to use the original masters.

Adding a round to the [journal](src/story.js) updates the media index for both builds. Add its [Timeline highlight](src/roundHighlights.js) using the [Timeline guide](../docs/WEBSITE.md#update-the-timeline). Follow [Refresh current images](../docs/WEBSITE.md#refresh-current-images) to check current illustrations and preserve historical examples. Both builds include the [curated studies](studies.mjs) and the [latest tracked rounds](rounds.mjs). The [v0.14 collection](https://github.com/sabrehagen/hong-kong-film-noir/releases/tag/v0.14-side-quest-iterations) includes all 21 galleries with captions and checksums. Run `node scripts/check-studies.mjs` on a build to find duplicate images and flag close matches for inspection.

The [Pages indexer](pages.mjs) verifies each downloaded file against [the checksums and source paths](pages-sources.json), generates thumbnails and copies just the indexed files into `web/dist/media`. To cache downloads across builds, set `ARCHIVE_CACHE` to a local directory. For a new edition, update the release tag, the archive index and the list of verified sources together.
