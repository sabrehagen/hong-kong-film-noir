# Grow the film glossary

Start with the [current entries](../web/src/terms.js). Each new build, critique, research thread or sound session can introduce vocabulary for the [public glossary](https://jacksondelahunt.com/hong-kong-film-noir/?page=Glossary). Add terms and sections as the project grows.

## At the end of every hill-climbing round

Use **GPT-6.3-Astra with extra high reasoning** (model `gpt-6.3-astra`, reasoning effort `xhigh`) for extraction, checking examples and updating the glossary. Run the review after the judges and filmmaker have contributed their feedback and before closing the round. The [repository instructions](../AGENTS.md) make this part of every round.

1. Start at the last confirmed position below. Process every new user and assistant message, including corrections, comparisons, image descriptions and wrap-up notes. Review new discussions separately and revisit open leads.
2. Check each phrase against [the entries](../web/src/terms.js), [the message excerpts](../web/src/glossaryMessages.js) and [the taxonomy](../web/src/taxonomyData.js). Search earlier messages when a newly recognised term may have appeared before. Keep the earliest useful example even when a newer message repeats the word.
3. Test the update and recheck for late arrivals. In the round PR record the old and new positions per source, terms and examples added or improved, tests and remaining leads. If there are no additions, still record the range covered and advance through the last reviewed message. If there are no new messages, keep the existing number.

## Request an update

Give a maintainer or coding agent this instruction, adding links to any new conversations or rounds.

> Follow `docs/GLOSSARY.md` with GPT-6.3-Astra at extra high reasoning. Include new sources and revisit open leads. Read both the filmmaker’s feedback and the technical replies. Break each compound description into its parts, including the object type, period and place. Check earlier messages for related vocabulary. Add verified concepts, search aliases and sections where needed. Include the earliest clear message excerpt for each term. Test the changes, record where to resume and report additions, corrections and unresolved candidates.

## Where to resume

The production conversation is [Recreate Neon City Blender Render](t3-thread://v2/2231f02a-3db4-48ce-ae10-9dfa58fcc713/03a92a53-ae3a-40c6-88e1-7a5ab706e979). The `afterPosition` below is the last message covered by a completed glossary update. Use this input with `t3_thread_read` in T3 Code. Update the number here when you finish a pass.

```json
{
  "threadId": "03a92a53-ae3a-40c6-88e1-7a5ab706e979",
  "view": "messages",
  "afterPosition": 9119,
  "limit": 100,
  "maxCharsPerItem": 20000
}
```

- **Choose the scope.** For routine additions, resume from the saved position. When the extraction method changes or a missed category comes to light, rerun it from `afterPosition: -1` across the earlier messages too. Keep the saved position in place until the review is complete.
- Read forward using each response’s `nextPosition` as the next `afterPosition`. For a clipped message, request the same `itemId` and pass `nextTextOffset` as `textOffset` until complete. Positions can skip numbers. Continue until `hasMore` is false. Count each user or assistant message once by source and position.
- For each new thread, start at `-1` and keep a separate checkpoint under this heading. Positions belong to a single thread. Include relevant design, modelling, judging and audio discussions even when the main conversation only summarises them.
- Check new [round notes](HISTORY.md), [reports](reports/), [reference briefs](references/), [scene modules](../opus_build/modules) and [artwork and materials](../opus_build/core). With no thread access, review the available project files and record the rounds or commits covered. Leave unread thread positions unchanged.
- Return to older material when a new subject emerges. For example, the boot review revealed enough vocabulary to create **Footwear**. In a case like this, look back through clothing and pavement discussions for related terms.

### Open leads

All previously listed chair and taxi leads have been reviewed. Add unresolved terms here with their source position, the detail to verify and the most likely existing entry.

## Unpack the whole description

Read each passage twice. First collect complete descriptions, including captions, lists, signs, rejected designs and comparisons with earlier builds. Then read each description from the object back through its modifiers. Keep multiword trade terms together. A match for one word does not cover the whole phrase.

For example, the chair description at position 9079 yields several different questions.

| Part of the brief | What a reader might ask | How to cover it |
| --- | --- | --- |
| Club armchair | What kind of seat is it? | Explain **Club chair** and make both forms searchable. |
| 1960s HK | Which period and place guide the design? | Explain the setting in **1960s Hong Kong interiors**. Distinguish the film’s interpretation from a historical attribution. |
| Bentwood | How did the arms get their curves? | Revisit the existing **Bentwood** entry for the new use. |
| Show-wood | Which part of the frame stays visible? | Define **Show wood** independently of the bending technique. |
| Box-edge damask cushions with welt piping | How is the cushion shaped, patterned and finished? | Split the construction, fabric and seam trim into three entries. |

Check each part against the right source. The [club chair definition](https://www.dictionary.com/browse/club-chair?q=club+chair) describes the conventional form. The brief adapts it to a smaller space. Compare [show wood](https://vitrinelinguistique.oqlf.gouv.qc.ca/fiche-gdt/fiche/2097098/a-bois-apparent), [damask](https://vitrinelinguistique.oqlf.gouv.qc.ca/fiche-gdt/fiche/8395273/damas) and [boxed cushion construction](https://www.woodcraft.com/blogs/cabinetry-furniture-making/making-box-cushions) with the separate frame, fabric and trim decisions. The [1962 Choi Hung Estate furniture plan](https://www.mplus.org.hk/en/collection/objects/furniture-layout-plan-six-and-four-person-flats-choi-hung-estate-19581964-clear-water-bay-road-wong-tai-sin-hong-kong-ca71-2-1-3-12/) gives period context. It does not identify the chair in the film.

Use the same questions across trades. Look for the type of object or shot, period and region, named parts, material, construction, pattern, finish, wear, movement and the technique used to depict or record it. Read neighbouring sentences for contrasts. Keep rare terms even if they occur only once.

Before writing, make a working list with one row per concept. Record the source position, original phrase, candidate, evidence and decision (new entry, existing entry, alias, correction, open question or omission with reason). Check both the phrase and its parts across the whole source, including hyphenated and spaced variants, local names, Chinese characters and abbreviations. Review the remaining unmatched words in context for details the first read missed.

## Decide what belongs

1. **Collect phrases in context.** For each candidate note the source position or file, the object or shot, and what changed. Look for parts, materials, patterns, techniques and defects. A correction about a surface that looks too smooth can lead to a useful term even if the filmmaker never named it. Include lighting, optics, camera movement, sound and rendering alongside physical crafts.
2. **Search the whole glossary.** Check headwords, aliases and definitions across all sections. Try singulars, plurals, regional spellings, hyphens and plain descriptions. For example, `belt line` already finds **Beltline**, and `plum branch` finds **Bough**.
3. **Choose the smallest useful change.** Give a distinct concept its own entry. Add an alternate name or a reader’s likely search phrase to the existing entry. Improve a definition if later evidence clarifies it. Keep different mechanisms separate, as with bloom, glare and halation. Skip repeated mentions that add nothing.
4. **Verify the term and the example separately.** Check the trade meaning with a specialist source, such as the reading links in [terms.js](../web/src/terms.js). Check the project detail against the relevant scene code, reference or still. Label a proposal or an earlier study accurately. Keep private transcripts, machine paths and job labels out of the site.
5. **Write for a viewer.** Explain the term in plain language and give a concrete place to look or listen. For *twill*, point out the diagonal ribs bending around the trouser knees. Add a section when a group of related terms becomes easier to browse together. Keep existing section names stable where possible because filtered URLs use them.

## Choose a message readers can learn from

Read matches in chronological order. Choose the first passage that identifies the right object and gives a useful detail about its appearance, function, construction, problem or proposed change. Skip task assignments, lists with no distinguishing detail, scores alone and bare confirmations. A single clear sentence can be enough.

- **Grille** first appears in a list of taxi features. The [example from message 4184](https://jacksondelahunt.com/hong-kong-film-noir/?page=Glossary&q=grille&example=Grille) says “crisp chrome grille slats”. It identifies both the material and the structure.
- **Grain** needs a timber example in the joinery section. An earlier mention of film grain belongs to a different sense.
- **Club chair** appears as “club armchair”. Preserve the original wording. A single passage can show how several terms fit together. Highlight the appropriate words for each entry, including local spellings and Chinese text.
- **Glazing bead** names a detail identified in the door code. If the conversation describes the subject without naming the detail, mark it as related context and link the specific project note where available. Never put a new phrase in a speaker’s mouth. If no relevant passage exists, keep an open lead instead of manufacturing a quotation.

For a main-thread position `p`, use `t3_thread_read` with `afterPosition: p - 1` and `limit: 1` to verify the original message and confirm its position. For a lead in another discussion, use that thread’s own history and identify the source separately. Use only relevant public excerpts. Omit private paths, attachment links, credentials, internal instructions and unrelated conversation. Keep the speaker’s words, simplify markup and whitespace, and use `[…]` for internal omissions.

## Edit the website

Work from the latest version of the exported `glossary` array in [web/src/terms.js](../web/src/terms.js). Alphabetise terms within each section. Each entry has a headword, a definition and optional space-separated aliases.

```js
['Beltline', 'The line along the bottom of the side windows where glass meets bodywork. Follow the chrome strip just above the red taxi doors.', 'belt line waist trim waistline window sill']
```

A section contains `title`, `terms`, `shot`, `position` and optionally `reading: [label, url]`. Choose a relevant [Round 19 still](rounds/opus-r19) using the zero-based `shot` index in [story.js](../web/src/story.js). The vertical crop is `position`, for example `'30%'`. The [Glossary page](../web/src/Glossary.jsx) builds the navigation, counts and search results directly from the data.

In [glossaryMessages.js](../web/src/glossaryMessages.js), group excerpts by source message. Store its numeric thread position, UTC date, role (`user` or `assistant`) and excerpts. Reuse an existing passage where possible. In each excerpt, `terms` maps the exact headword to a literal span of `text` to highlight. Use `null` for related context only. Keep one primary example per term. Update its mapping when renaming a headword. The public site serves these excerpts directly, so readers need no T3 account.

For example, the records for the chair description include `"Club chair": "club armchair"` and `"Show wood": "show-wood"` in the same passage. Check the [chair message](https://jacksondelahunt.com/hong-kong-film-noir/?page=Glossary&q=club+chair&example=Club+chair) to see the difference between a glossary headword and the highlighted words.

## Classify each term and connect it to others

The [Taxonomy page](https://jacksondelahunt.com/hong-kong-film-noir/?page=Taxonomy) uses the same entries, messages and stills as the glossary. In [taxonomyData.js](../web/src/taxonomyData.js), edit names and relationships only.

1. Put each headword in at least one group under its original glossary section in `classifications`. Use the exact spelling, including accents and Chinese characters. Keep group labels unique because URLs use them to reopen a branch. The first group under the original section is the default path.
2. Cross-list a term in other relevant groups. For example, **Herringbone** belongs under **Flooring**, **Weave structures** and **Paving patterns & blocks**. Explain each use in the single definition. If a name changes, update its message and every classification and connection.
3. In `connections`, link the first name in a row to each following name. Links work in both directions. Choose connections that explain how something is made, what it does or where it appears. The page fills short lists from the selected group.
4. Test the words readers actually encounter. In message 1014, “true indigo denim & draped cuffs” connects a dye, a fabric, the way it hangs and a garment component. The [Denim page](https://jacksondelahunt.com/hong-kong-film-noir/?page=Taxonomy&term=Denim) also connects the fibre **Cotton** and the weave **Twill**. Compare the [CottonWorks denim](https://cottonworks.com/encyclopedia-item/denim/) and [herringbone](https://cottonworks.com/encyclopedia-item/herringbone/) entries. Search for `draped` and `cuffs` as well as the headwords.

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

- Add representative new searches to the [glossary and taxonomy tests](../web/tests/archive.spec.js). In a fresh checkout, run `npm ci` and `npx playwright install chromium`, then `ARCHIVE_DOCS_ONLY=1 npm test -- --grep 'glossary|taxonomy'`. Use `npm test` for the complete archive suite.
- Open the headword from Glossary, inspect the active branch in Taxonomy and follow a related term. For a cross-listed term, switch branches and confirm its definition and message stay the same.
- Open **View message** and check the wording, highlight, author role, date and position against the conversation. Reload the page, then close the message and confirm the original search and section remain. Verify that unrelated material never appears in the published file.
- Try a complete phrase such as `1960s HK bentwood show-wood club chair`, then search for each component on its own. Check the first result, including alternate forms such as `club armchair`. On desktop and mobile check that the section and search survive a reload, the still enlarges correctly and clearing an empty result restores all sections. Retest familiar searches such as `diagonal weave`, `belt line` and `plum branch`.
- Recheck each source for messages that arrived during editing. Record the last fully reviewed position for each thread in **Where to resume** in the same PR as the update. If a message needs further research, record it in **Open leads** before advancing past it. Leave the checkpoint at the last complete message if a read fails.
- In the PR, summarise source ranges, new headwords by section, alias and definition changes, before and after counts, outstanding leads and test results. After website changes merge, check the [Pages workflow](../.github/workflows/pages.yml) and try the new searches on the [live glossary](https://jacksondelahunt.com/hong-kong-film-noir/?page=Glossary).

### Message examples and follow-up on 30 December 2026

The first example review covered positions 0–9090. The next three messages (9100, 9107 and 9113) added **Washed cotton**, **Backrest crest** and **Seat deck**, bringing the glossary to 594 headwords. They also supplied a clearer passage for **Upholstery** and another search phrase for **Toe bumper**. Check the trade meanings against [CottonWorks on garment finishing](https://cottonworks.com/learning-hub/finishing/garment-finishing/), [the Philadelphia Museum of Art on a crest rail](https://www.philamuseum.org/objects/66500) and [the upholstery glossary on seat decks](https://www.oneforvictory.com/knowledge).

Message 9119 revisited **Cuff**, **Twill**, **Toe bumper**, **Toe-out** and **Outsole**. Their existing examples already show those details in context, so that review advanced the checkpoint without adding another entry.

### Full review on 30 December 2026

The review covered 857 messages from position 0 through 9090, including the 848 messages in the first edition. It added 212 headwords and expanded search aliases on 37 existing entries. **Seating & upholstery** and **Hong Kong street life** brought the total to 591 terms in 19 sections.

| Positions | Examples recovered from compound descriptions |
| --- | --- |
| 504, 1118 | Café and roast-meat signs, menu items, taxi markings and interlocking paving. Compare the [street briefs](references/hk_v2/PROMPTS.md) with [Hong Kong’s local foods](https://www.hkengage.gov.hk/index.php/en/essentials/living/hong-kong-must-try-foods). |
| 849, 1778, 1966 | Lime mortar, mortar beds, terracotta and umbrella ribs. The brick, its surface and the joints around it have separate names. |
| 3616, 4525 | Octagonal tiles, the room divider, plum blossom and diamond-wire glass. The square-key pattern is also searchable under **Meander**. |
| 4659, 4975 | Heel strike, counter-rotation, motion retargeting, close miking and baritone. A description of a performance can include both voice quality and recording technique. |
| 5647, 5661, 6304 | Tube pitch, phosphor, mottling and chroma subsampling. The sign itself and the way an image reproduces it call for different explanations. |
| 7783, 9023 | [Shirt construction](https://www.seamwork.com/sewing-tutorials/topstitching), woven shirting, sleeve compression folds, cross-lacing and mesh uppers. |
| 9035–9090 | The chair example above and the taxi’s power dome, grille header, stamped lip, mirror stalk, rake and gasket. The final fit check also supplied **Proud** and **Daylight gap**. |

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
