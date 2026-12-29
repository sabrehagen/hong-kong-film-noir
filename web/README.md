# Hong Kong Film Noir production archive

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
- Open either production note for the round journal, camera views, tests and related side quests. The early Hong Kong and Neon contact sheets are in **Before the first round**.
- The screening room pairs the silent full-length proofs with the approved Stern 2 stereo mix in the browser. The shorter studies stay silent. The **Audio** tab includes alternate mixes, auditions and field recordings.

## Sources and output

The [media indexer](media.mjs) stages files under `web/public/media` when you run the dev server or build. The generated folder is disposable. No Blender build, GPU allocation or remote media service is involved.

- The [generated references](../docs/references) and [round archive](../docs/rounds) work on a clean checkout. When native stills are missing, the app identifies crops from the 3 × 2 exterior and 2 × 2 interior contact sheets.
- Local production files in `opus_build/stills` add native frames, the Round 15 diagnostic pass, CPU previews and motion tests. FFmpeg on PATH extracts matching Round 20 frames from the 480p proof at commit `056b98e`. The later taxi revisions are outside this proof.
- Local files in `audio` add the finished mixes, audition exports and field recordings. The reference voice and raw audition subdirectories are excluded.
- The [round text](src/story.js) draws on the [history](../docs/HISTORY.md), [production reports](../docs/prs), render metrics and local production notes. Rounds 15 and 20 have no final panel scores. The Round 08 numbers use the calibrated review.

`npm run build` creates a static site in `web/dist`. Use `npm run preview` to serve it. The full local output contains production audio and video. For a smaller build limited to the checked-in documentation media, run `ARCHIVE_DOCS_ONLY=1 npm run build`. Run `npm run media` again to restore the local media index.

## Tests

```sh
npx playwright install chromium
npm test
```

Playwright builds and serves the production app on loopback port 4188. The playback test requires the local media.

## GitHub Pages

[Open the production archive](https://jacksondelahunt.com/hong-kong-film-noir/). Changes to the web app on `main` trigger the [Pages workflow](../.github/workflows/pages.yml). It builds the frontend, verifies and extracts the published media snapshot, then deploys only `web/dist`. The workflow can also be run manually.

For the exact published collection, run the following after `npm ci` from the repository root. This stages the snapshot in the build output and leaves local source media alone.

```sh
npm run build:app
gh release download v0.12-production-archive --pattern production-archive-media.tar.gz --dir /tmp
echo 'cbee096c6e77117d43179f95ef160fbec7f69cfaaed81c07bec49162cdc010ce  /tmp/production-archive-media.tar.gz' | sha256sum --check
tar -xzf /tmp/production-archive-media.tar.gz -C web/dist
npm run preview
```

To update the collection, rebuild and inspect the media locally. Package only the generated `media` directory with `tar -C web/public -czf /tmp/production-archive-media.tar.gz media`. Publish it with a new release tag and update the tag and SHA-256 digest in the workflow and these instructions.
