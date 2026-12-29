## Summary

<!-- Describe what changed in this round / PR. -->

## Hill-Climbing Scorecard Graphic (Required for Round PRs)

<!-- Replace r<N> and <BRANCH_OR_SHA> with the latest round scorecard PNGs generated in docs/diagrams/. -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/diagrams/scorecard_r<N>-dark.png">
  <img src="https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/diagrams/scorecard_r<N>-light.png" alt="Opus-R<N> calibrated 3-family judge scorecard" width="840">
</picture>

## Visual Inspection Gallery (Required for Round PRs)

- [ ] Exterior & interior contact sheets embedded (`contact_sheet.jpg`, `interior_contact_sheet.jpg`)
- [ ] **Front** views (`f0906_dev.jpg`, `f0540_dev.jpg`) + rear opacity proof (`proof_seafood_rear.jpg`) of `海鮮酒家 / JENEY LOBSTER SEAFOOD` embedded
- [ ] Round-specific spotlights, 1:1 surface crops (`surface_crops_1to1.jpg`), and Optics A/B (`ab_optics_glare_grain.jpg`) embedded
- [ ] All embedded raw GitHub image URLs verified `HTTP 200`

## Mandatory Checklist (`AGENTS.md`)

- [ ] Latest theme-aware scorecard PNGs (`docs/diagrams/scorecard_r<N>-{dark,light}.png` + `.html`) generated, embedded in this PR, and updated near the top of `README.md`
- [ ] All 8 User Locks (`fidelity/locks.md`) and 24 photometric gates (`opus_build/checks/report.py`) verified passing
- [ ] Every newly added binary / video / audio / render asset has a **full published GitHub Release** created during merge or immediately post-PR (`draft: false`, `prerelease: false`, `make_latest: true` — **never** pre-release or draft) and is linked in `README.md` & `docs/HISTORY.md`
