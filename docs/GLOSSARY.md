# Reproduce the film glossary

The [published Glossary](https://jacksondelahunt.com/hong-kong-film-noir/?page=Glossary) began with **379 terms in 17 sections** in [PR #39](https://github.com/sabrehagen/hong-kong-film-noir/pull/39). For identical wording, rebuild the saved edition. To extend it, follow the conversation review below. A fresh review involves judgement about which terms to include, how to group them and which synonyms to keep.

## Rebuild the first edition

Run these commands in Bash at the repository root with Node 22.12 or later, npm and a checkout containing [the original commit](https://github.com/sabrehagen/hong-kong-film-noir/commit/65435e820884bb07798a21ed50a1ea3e8e8a5b47). This builds a temporary copy from tracked files and leaves your checkout alone. The snapshot includes the Round 19 stills. You can do this without T3 access, Blender or local production media.

```bash
revision=65435e820884bb07798a21ed50a1ea3e8e8a5b47
snapshot=$(mktemp -d)
(
  set -euo pipefail
  git archive "$revision" package.json package-lock.json playwright.config.js \
    web docs/references docs/rounds docs/diagrams | tar -x -C "$snapshot"
  cd "$snapshot"
  npm ci
  npx playwright install chromium
  ARCHIVE_DOCS_ONLY=1 npm test -- --grep glossary
)
```

Both glossary tests should pass. To inspect the result, run `(cd "$snapshot" && npm run preview)` and append `?page=Glossary` to the printed URL. For a content-only comparison, run `git diff "$revision" -- web/src/terms.js` in the original checkout. The saved [terms.js](https://github.com/sabrehagen/hong-kong-film-noir/blob/65435e820884bb07798a21ed50a1ea3e8e8a5b47/web/src/terms.js) contains the definitions, aliases, image selections and further reading. Recover individual entries from there to preserve subsequent site changes.

## Repeat the conversation review

The source is [Recreate Neon City Blender Render](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/03a92a53-ae3a-40c6-88e1-7a5ab706e979). Access to the original T3 Code project is needed for this step. The first edition covers **848 user and assistant messages through position 9023 inclusive** on 30 December 2026. Positions also count other activity, so they skip numbers.

Start with this input to `t3_thread_read` in T3 Code.

```json
{
  "threadId": "03a92a53-ae3a-40c6-88e1-7a5ab706e979",
  "view": "messages",
  "afterPosition": -1,
  "limit": 100,
  "maxCharsPerItem": 20000
}
```

1. **Read in chronological order.** Pass each response’s `nextPosition` as the next `afterPosition`. A short page can still have more messages. If an item is cut off, request its `itemId` with `textOffset` set to `nextTextOffset` until complete. Count each user or assistant position once.
2. **Set the boundary.** For the first edition, ignore positions above 9023 even if the final page contains later work. For an update, start at `afterPosition: 9023` or the most recently recorded cutoff. Read until `hasMore` is false, then check for new messages again before publishing. Record the last position covered. That last pass originally surfaced the boot construction terms.
3. **Collect candidates by subject.** Read both the filmmaker’s corrections and the models’ replies. Keep a private working list of the phrase, message position, object or shot, proposed section and likely synonyms. Look for parts, materials, patterns, processes and defects a viewer might want to name. Omit job names, machine paths, scores and temporary implementation labels. Keep private messages and attachments out of the published data.
4. **Check the meaning in context.** Compare the passage with [scene modules](../opus_build/modules), [artwork and materials](../opus_build/core), [optical grading](../opus_build/post/grade.py), [round notes](HISTORY.md) and [Round 19 images](rounds/opus-r19). Search related forms, such as `boughs`, `belt line` and `lace-keeper`. Follow up on industry names suggested by the code or imagery. For example, [the interior builder](../opus_build/modules/interior.py) uses `ARRIS` for edge work.
5. **Verify unfamiliar vocabulary.** Use specialist references for the trade meaning. The section reading links in [terms.js](../web/src/terms.js) include CottonWorks for weaving, the Wallcoverings Association for pattern matching, the Blender manual for materials and the EBU for sound. Write a short definition in your own words, then give a detail the reader can find in the film. Distinguish an earlier study or planned revision from something visible in the selected still.

| Source position | What to look for | Published term | Search to try |
| ---: | --- | --- | --- |
| 7216 | Trouser fabric at the shin | Twill | `diagonal weave` |
| 8665 | Plum branches in the wallpaper repeat | Bough | `plum branch` |
| 8985 | Where the taxi’s A-pillar meets the window line | Beltline | `belt line` |
| 9023 | Webbing tab on the boot tongue | Lace keeper | `lace-keeper` |

## Assemble the entries and illustrations

Edit the exported `glossary` array in [web/src/terms.js](../web/src/terms.js). A section contains `title`, `shot`, `position`, `terms` and optionally `reading: [label, url]`. Each term is an array of a headword, definition and optional space-separated search aliases. Here is the original taxi entry.

```js
['Beltline', 'The line along the bottom of the side windows where glass meets bodywork. Follow the chrome strip just above the red taxi doors.', 'belt line waist trim waistline window sill']
```

Give each concept one home and alphabetise the headwords within that section. Use aliases for alternate spellings, regional names and likely descriptions. Keep distinct mechanisms separate, as with bloom, glare and halation. When the boot vocabulary grew, moving related terms out of Textiles & tailoring gave Footwear its own section.

The [page](../web/src/Glossary.jsx) receives Round 19 stills from [main.jsx](../web/src/main.jsx). `shot` is a **zero-based** index into [shots](../web/src/story.js). `position` sets the vertical crop of the heading image. Use this first-edition table to check the section order and framing.

| Section | Terms | Shot index and subject | Position |
| --- | ---: | --- | ---: |
| Interiors & furniture | 18 | 6 · Living Room | 46% |
| Timber & joinery | 26 | 7 · Kitchenette | 75% |
| Wallpaper & pattern | 21 | 8 · Hallway | 30% |
| Doors & glazing | 16 | 9 · Doorway Threshold | 45% |
| Exteriors & brickwork | 25 | 5 · Apartment Lookback | 93% |
| Paving & drainage | 18 | 1 · Pavement & Boots | 26% |
| Neon & signage | 21 | 2 · Neon Canopy | 72% |
| Textiles & tailoring | 15 | 6 · Living Room | 96% |
| Footwear | 18 | 1 · Pavement & Boots | 89% |
| Taxi bodywork | 27 | 3 · Street Panorama | 71% |
| Lighting | 28 | 6 · Living Room | 30% |
| Rain & atmosphere | 15 | 4 · Street Corridor | 43% |
| Camera & movement | 27 | 0 · Doorway Reveal | 65% |
| Optics & colour | 26 | 2 · Neon Canopy | 16% |
| Materials & surfaces | 29 | 7 · Kitchenette | 64% |
| Modelling & rendering | 29 | 5 · Apartment Lookback | 26% |
| Sound & voice | 20 | 4 · Street Corridor | 66% |

## Verify and publish an update

Run this check at the root of the working checkout. It reports each section and flags missing definitions, invalid shot indices and names that differ only by accents, spacing, case or punctuation. Compare the output with the table and account for any intentional changes.

```bash
node --input-type=module <<'NODE'
import assert from 'node:assert/strict'
import { glossary } from './web/src/terms.js'
import { shots } from './web/src/story.js'

const seen = new Set()
for (const { title, terms, shot, position } of glossary) {
  assert.ok(Number.isInteger(shot) && shots[shot], title)
  for (const [term, definition] of terms) {
    const key = term.normalize('NFD').toLowerCase().replace(/[^\p{L}\p{N}]/gu, '')
    assert.ok(key && definition.trim() && !seen.has(key), term)
    seen.add(key)
  }
  console.log(title, terms.length, shot, shots[shot], position)
}
console.log(glossary.length, 'sections,', seen.size, 'distinct terms')
NODE
```

- Run `npm ci` and `npx playwright install chromium` in a fresh checkout. Run `ARCHIVE_DOCS_ONLY=1 npm test -- --grep glossary` for the [glossary tests](../web/tests/archive.spec.js), or `npm test` for the entire archive. Playback needs local production media.
- Check the example searches above and `bergere` → **Bergère**. Filter to **Wallpaper & pattern**, search for `half-drop`, reload and check that both filters survive. Enlarge the Hallway still, close it, then try `twill` within that section and clear the empty result. Verify navigation, search and image framing at phone and desktop widths, including 320 and 1440 pixels.
- Review the diff, including any changed aliases or links. Open a PR with the source cutoff, counts and test results. Keep generated media out of the commit. After a website change merges into `main`, check the [Pages workflow](../.github/workflows/pages.yml) for that merge and repeat the searches on the [live page](https://jacksondelahunt.com/hong-kong-film-noir/?page=Glossary). See the [archive guide](../web/README.md) for the full publishing setup.
