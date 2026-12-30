# Grow the film glossary

Start with the [current entries](../web/src/terms.js). Each new build, critique, research thread or sound session can introduce vocabulary for the [public glossary](https://jacksondelahunt.com/hong-kong-film-noir/?page=Glossary). Add terms and sections as the project grows.

## Request an update

Give a maintainer or coding agent this instruction, adding links to any new conversations or rounds.

> Follow `docs/GLOSSARY.md` to expand the website glossary. Resume from the recorded review positions, include the new sources I supplied and revisit open leads. Find specialist terms in both the filmmaking feedback and the technical replies. Check them against the project and reliable trade references. Add verified concepts, useful search aliases and new sections where needed. Preserve existing work. Test the changes, record where to resume for each source and report additions, corrections and unresolved candidates.

## Where to resume

The production conversation is [Recreate Neon City Blender Render](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/03a92a53-ae3a-40c6-88e1-7a5ab706e979). The `afterPosition` below is the last message covered by a completed glossary update. Use this input with `t3_thread_read` in T3 Code. Update the number here when you finish a pass.

```json
{
  "threadId": "03a92a53-ae3a-40c6-88e1-7a5ab706e979",
  "view": "messages",
  "afterPosition": 9023,
  "limit": 100,
  "maxCharsPerItem": 20000
}
```

- Read forward using each response’s `nextPosition` as the next `afterPosition`. For a clipped message, request the same `itemId` and pass `nextTextOffset` as `textOffset` until complete. Positions can skip numbers. Continue until `hasMore` is false.
- For each new thread, start at `-1` and keep a separate checkpoint under this heading. Positions belong to a single thread. Include relevant design, modelling, judging and audio discussions even when the main conversation only summarises them.
- Check new [round notes](HISTORY.md), [reports](reports/), [reference briefs](references/), [scene modules](../opus_build/modules) and [artwork and materials](../opus_build/core). With no thread access, review the available project files and record the rounds or commits covered. Leave unread thread positions unchanged.
- Return to older material when a new subject emerges. For example, the boot review revealed enough vocabulary to create **Footwear**. In a case like this, look back through clothing and pavement discussions for related terms.

### Open leads for the next pass

These examples come from messages after the saved position. Check their meaning before publishing. Remove resolved leads and keep uncertain ones with enough context to revisit.

| Position | Candidate | What to check |
| ---: | --- | --- |
| 9035–9051 | Power dome, grille header | Compare the raised bonnet and chrome trim with **Bonnet**, **Grille** and **Character line**. Decide which parts need a separate definition. |
| 9079 | Show wood, box-edge cushion, damask, welt piping | Check the chair brief against the upholstery and timber details. Consider whether a reader would search for the fabric, the seam or the frame. |
| 9079 | Bentwood, antimacassar | Both already have entries. Check whether the new chair study adds a useful example or search phrase. |

## Decide what belongs

1. **Collect phrases in context.** For each candidate note the source position or file, the object or shot, and what changed. Look for parts, materials, patterns, techniques and defects. A correction about a surface that looks too smooth can lead to a useful term even if the filmmaker never named it. Include lighting, optics, camera movement, sound and rendering alongside physical crafts.
2. **Search the whole glossary.** Check headwords, aliases and definitions across all sections. Try singulars, plurals, regional spellings, hyphens and plain descriptions. For example, `belt line` already finds **Beltline**, and `plum branch` finds **Bough**.
3. **Choose the smallest useful change.** Give a distinct concept its own entry. Add an alternate name or a reader’s likely search phrase to the existing entry. Improve a definition if later evidence clarifies it. Keep different mechanisms separate, as with bloom, glare and halation. Skip repeated mentions that add nothing.
4. **Verify the term and the example separately.** Check the trade meaning with a specialist source, such as the reading links in [terms.js](../web/src/terms.js). Check the project detail against the relevant scene code, reference or still. Label a proposal or an earlier study accurately. Keep private transcripts, machine paths and job labels out of the site.
5. **Write for a viewer.** Explain the term in plain language and give a concrete place to look or listen. For *twill*, point out the diagonal ribs bending around the trouser knees. Add a section when a group of related terms becomes easier to browse together. Keep existing section names stable where possible because filtered URLs use them.

## Edit the website

Work from the latest version of the exported `glossary` array in [web/src/terms.js](../web/src/terms.js). Alphabetise terms within each section. Each entry has a headword, a definition and optional space-separated aliases.

```js
['Beltline', 'The line along the bottom of the side windows where glass meets bodywork. Follow the chrome strip just above the red taxi doors.', 'belt line waist trim waistline window sill']
```

A section contains `title`, `terms`, `shot`, `position` and optionally `reading: [label, url]`. Choose a relevant [Round 19 still](rounds/opus-r19) using the zero-based `shot` index in [story.js](../web/src/story.js). The vertical crop is `position`, for example `'30%'`. The [Glossary page](../web/src/Glossary.jsx) builds the navigation, counts and search results directly from the data.

## Check the update and leave a starting point

Run this in Bash at the repository root before and after editing. Compare the two outputs and review `git diff origin/main -- web/src/terms.js` on the update branch. Check for lost entries or aliases, including cases where an addition and a deletion cancel out in the count.

```bash
node --input-type=module <<'NODE'
import assert from 'node:assert/strict'
import { glossary } from './web/src/terms.js'
import { shots } from './web/src/story.js'

const seen = new Set()
const sections = new Set()
for (const { title, terms, shot, position } of glossary) {
  assert.ok(title && !sections.has(title) && terms.length, title)
  sections.add(title)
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

- Add representative new searches to the [glossary tests](../web/tests/archive.spec.js). In a fresh checkout, run `npm ci` and `npx playwright install chromium`, then `ARCHIVE_DOCS_ONLY=1 npm test -- --grep glossary`. Use `npm test` for the complete archive suite.
- Try a new headword and an alias on desktop and mobile. Check that the right entry appears first, the section and search survive a reload, the still enlarges correctly and clearing an empty result restores all sections. Retest familiar searches such as `diagonal weave`, `belt line` and `plum branch`.
- Recheck each source for messages that arrived during editing. Record the last fully reviewed position for each thread in **Where to resume** in the same PR as the update. If a message needs further research, record it in **Open leads** before advancing past it. Leave the checkpoint at the last complete message if a read fails.
- In the PR, summarise source ranges, new headwords by section, alias and definition changes, before and after counts, outstanding leads and test results. After website changes merge, check the [Pages workflow](../.github/workflows/pages.yml) and try the new searches on the [live glossary](https://jacksondelahunt.com/hong-kong-film-noir/?page=Glossary).

<details>
<summary>Historical reference and recovery of the first edition</summary>

[PR #39](https://github.com/sabrehagen/hong-kong-film-noir/pull/39) published 379 terms in 17 sections. The review covered 848 user and assistant messages through position 9023 on 30 December 2026. Those figures describe that edition only.

To retrace how the first entries were selected, start a separate read at `afterPosition: -1` and stop at 9023. Leave the current review position above intact.

| Source position | What to look for | Published term | Search to try |
| ---: | --- | --- | --- |
| 7216 | Trouser fabric at the shin | Twill | `diagonal weave` |
| 8665 | Plum branches in the wallpaper repeat | Bough | `plum branch` |
| 8985 | Where the taxi’s A-pillar meets the window line | Beltline | `belt line` |
| 9023 | Webbing tab on the boot tongue | Lace keeper | `lace-keeper` |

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

</details>
