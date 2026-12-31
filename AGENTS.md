# Hong Kong Film Noir — Repository Instructions (`AGENTS.md`)

## Glossary review after every hill-climbing round (Async Archiving)

After judging and filmmaker feedback for each hill-climbing round, run the [glossary review](docs/GLOSSARY.md) with **GPT-6.3-Astra at extra high reasoning** (`gpt-6.3-astra`, `xhigh`) inside the round's **independent asynchronous archiving pipeline** (see [Asynchronous, Non-Blocking Round Archiving](#asynchronous-non-blocking-round-archiving-mandatory) below). Do this for every round — including rounds with no score improvement or rejected/held code — without waiting for a separate glossary request and **without blocking the next round (`Opus-R<N+1>`)**.

- Inventory **all project threads and descendants** with `t3_thread_list` (`includeSubagents: true`, active and archived, all pages). Include forks, nested and read-only subagents, earlier attempts and parallel work. Use the [collector](scripts/glossary-review.mjs) and [per-thread ledger](docs/glossary-sources.json) to read every new message, including design briefs and reviews. Start new and retry sources at `-1`. Reread all histories from `-1` when the method changes or a missed category surfaces. Inspect scene comments and docstrings at the round's sealed production commit (`git show <R_N_PROD_SHA>:...`), not a live `Opus-R<N+1>` working tree. Repeat discovery before finishing, recording a review cutoff for any active `Opus-R<N+1>` threads.
- Review compound descriptions and open leads. Add verified terms, aliases and examples to the website. Classify each term in the [taxonomy](web/src/taxonomyData.js) and check its related terms. Prefer the earliest message that shows the term’s meaning in context. Preserve a clearer existing example over a routine status update.
- Test the changes inside the isolated archive worktree and include them with the updated ledger in the round's async archive PR. Report coverage and gaps even when no terms were added. Only advance through messages actually reviewed. If a source is unavailable, record the gap for the next pass and keep its last confirmed position.

## GPU Priority & Zero-Contention Policy (Mandatory)

Rendering in this repository has **unconditional owner authorization** to use **both RTX 4090 GPUs (`0,1`) immediately** and evict any competing GPU workloads for the duration of the render.

- **Never wait for permission** when GPUs are busy with local LLMs or other jobs.
- **Never fall back to a single GPU** when the second card can be cleared.
- **Never create or leave `opus_build/publish/.gpu_hold`** unless the owner explicitly asks for a GPU hold in the current turn (if a stale `.gpu_hold` exists from an earlier session without an active owner hold, confirm/remove it before rendering).
- **Never use plain `llmctl unload`** — without a reservation, background traffic immediately reloads models back onto the cards.

### 1. Force-Reserve & Evict Gateway LLMs (`llmctl`)

Always reserve both GPUs (`0,1`) with `--force` (`drain_timeout_seconds=0`) so `enigma-labs-gateway` immediately evicts loaded models (`huihui-qwen4-35b-a3b-256k`, `muse-glimmer-*`, `llama-server-*`, etc.), blocks auto-reload while rendering, and automatically restores them on release:

```bash
# Preferred wrapper for ad-hoc GPU commands outside final.sh / shoot.sh (use --nest to stack cleanly over RAM-headroom reservations)
llmctl gpu run --force --nest --reason "blender-hk" --gpus 0,1 --ttl 14400 -- <command...>

# Manual reserve & release for multi-step GPU sessions
llmctl gpu reserve --force --nest --reason "blender-hk" --gpus 0,1 --ttl 14400
# ... run GPU stages ...
llmctl gpu release <reservation-id>
```

- `opus_build/render/final.sh` and `opus_build/render/shoot.sh` automatically call `claim` / `unclaim` via `opus_build/render/vram.sh` (`VRAM_TTL=3600` for `--fast`, `21600` for `--gate`). `vram.sh` passes `--force --nest` so `claim()` never hangs on the 30-second model drain and cleanly stacks over any active RAM-headroom reservation without `HTTP 409`.

### 2. Clear Stale or Blocking Gateway Reservations (`HTTP 409`)

If `llmctl gpu reserve` returns `HTTP 409` (already reserved):

1. Inspect `llmctl gpu status --json`.
2. If an existing reservation is stale (the owning `final.sh`/`blender` PID is dead) or belongs to a competing job that should yield to this render, release it first (`llmctl gpu release <id>` or `llmctl gpu release --all`) and immediately re-run `llmctl gpu reserve --force --gpus 0,1 ...`.
3. Never release a reservation held by an **active** render of the current round in this repo.

### 3. Evict Non-Gateway / Unmanaged GPU Workloads

`llmctl` only controls models managed by `enigma-labs-gateway`. After acquiring the reservation, verify both cards have at least `14,336 MiB` free:

```bash
nvidia-smi --query-gpu=index,memory.used,memory.free --format=csv,noheader
nvidia-smi --query-compute-apps=gpu_uuid,pid,process_name,used_memory --format=csv,noheader
```

If either GPU still has `< 14,336 MiB` free because of unmanaged workloads (e.g., standalone `vllm`, `llama-server`, `basalt`, `resolve`, or another repository's `blender` render):

1. Identify the competing PID(s) and confirm they are not part of an active render for this repository.
2. Evict them cleanly (`kill -TERM <pid>`, wait 3–5 s, then `kill -KILL <pid>` if VRAM is still held) until both GPUs report `>= 14,336 MiB` free.
3. **Protected processes — NEVER kill:** `t3`, desktop/display servers (`Xorg`, `Xwayland`, `gnome-shell`, `kwin`, Wayland compositors), or `llm_gateway.server` (`enigma-labs-gateway`) itself.

### 4. Release GPUs Immediately After GPU Stages Finish

Always release the `llmctl` reservation as soon as rendering finishes (before CPU grading, reporting, or judging) so evicted local LLMs restore in the background. `opus_build/render/final.sh` handles this automatically right after GPU stages and via its `EXIT` trap.

---

## Core Project Invariants

- **Build & render entry point:** `opus_build/render/final.sh <round> [--cpu | --fast | --gate]` (never edit `.blend` files by hand; default to `--fast` per the `--gate` policy below).
- **Mandatory rules & locks:** Follow `CONTRACT.md` (first-person `EYE` camera only, zero POV hands/sleeves/handles, plumb unobstructed `海鮮酒家 / JENEY LOBSTER SEAFOOD` sign) and all 8 owner locks in `fidelity/locks.md`.
- **Git identity:** Never override git author or committer identity with `-c user.email`, `--author`, or environment variables; always commit with the identity configured in git config.
- **Use `bash`, NEVER interactive `zsh` (Mandatory):** Always run shell commands and scripts under **`bash`** (e.g., `bash -c '...'` or `#!/usr/bin/env bash`), **NEVER** interactive `zsh`, so agents never trigger personal `zsh` shell aliases.
- **Shell alias trap (`command cmp` — NEVER bare `cmp`):** In this host's `zsh` shell environment, bare `cmp` is aliased to `git commit` + `git push`. Even inside `bash`, **NEVER** invoke bare `cmp` to compare files — always use **`command cmp`** (or `/usr/bin/cmp`, `sha256sum`, or Python).

---

## Save evidence for the website during production

Every agent working on a visual or sound decision must preserve the useful evidence **before cleaning up scratch files or replacing an earlier attempt**. Save each materially different iteration under a distinct name, including measurements, overlays, reference comparisons, intermediate and rejected attempts, and the final check. Pass the originals to the archivist before files are reused. Record the source thread, position, version, what each panel or colour means and any publication limits. For Side Quest A/B comparisons, place the panels edge to edge without a divider. Use the caption to identify A on the left and B on the right, or the top and bottom for a stacked pair. Keep private or unverified material out of public folders. See [how to select pictures](docs/WEBSITE.md#select-the-pictures).

## Update the production website after every round (Async Archiving)

After judging and filmmaker feedback for each hill-climbing round, use **GPT-6.3-Astra with extra high reasoning** (`gpt-6.3-astra`, `xhigh`) to follow the [website update guide](docs/WEBSITE.md) inside the round's **independent asynchronous archiving worktree**. Run it alongside the glossary and taxonomy review, even when scores are unchanged, **without blocking `Opus-R<N+1>`**. Use the same guide for an on-demand site refresh.

- Read the [shared checkpoints](docs/glossary-sources.json) and [glossary procedure](docs/GLOSSARY.md#where-to-resume) before changing them. Include the [website catch-up and open work](docs/WEBSITE.md#where-to-resume), later replies and relevant separate threads. A glossary-only pass can leave stories outstanding.
- Trace each human observation through the experiments, reviews and subsequent corrections. Update **Side Quests**, round notes, comparisons and affected media or process pages. Keep unconfirmed studies and concurrent `Opus-R<N+1>` work-in-progress distinct from sealed Round `N` renders.
- For each new or revised quest, open the originating threads and their working and review threads. Collect the majority of distinct, relevant, publishable iterations, up to eight featured studies per quest. Check image content for repeats across threads, including renamed, resized and re-encoded versions. Keep subtle but meaningful changes and explain what changed. **Publish the sequence with the story** using [the picture guide](docs/WEBSITE.md#select-the-pictures). Show the filmmaker’s decision even when it reverses an automated review. Document missing evidence and follow it up.
- Choose the **Side Quest cover** separately from the gallery order. Prefer the latest relevant image in the thread. If an earlier view makes the decision clearer at thumbnail size, choose it and record why. Revisit the choice on each update and respect the filmmaker’s editorial removals.
- Update the [**Timeline**](docs/WEBSITE.md#update-the-timeline) with the journal. Give each round a short factual title and a brief, conversational account of what changed. Plot one bar per round from its start to its finish, label estimates and preserve pauses. Verify its own dated still, scores, links and the three-round phone view in both builds.
- Refresh **current illustrations** with the latest scored hill-climb result for each matching shot. Archive the stills, metrics, rear sign proof and scorecard, then add the verified scores to the round journal. Check Glossary and Taxonomy headers, full-size views, the final Hero milestone, both sides of the restaurant sign and the judging diagrams in local and Pages builds. Keep historical examples, dated tests and reference images tied to their own versions. See [how the site chooses current images](docs/WEBSITE.md#refresh-current-images).
- Test both the stories and their links in the isolated archive worktree (using `ARCHIVE_MEDIA_ROOT=<production-checkout>` and an isolated `ARCHIVE_PORT` so local tests never touch the active production checkout or collide with port `4188`). Include the update, source ranges, remaining work and test results in the round's async archive PR. Advance the shared position only through completed reviews. Preserve any gaps and any unreviewed `Opus-R<N+1>` tail for the next pass.

---

## Asynchronous, Non-Blocking Round Archiving (Mandatory)

Round archiving — sealing `docs/rounds/opus-r<N>/`, generating spotlights/scorecards/diagrams/GIFs, updating `fidelity/ledger.jsonl` and engineering docs, running the `GPT-6.3-Astra XHigh` glossary/taxonomy/website pass, running the `GPT-6.3-Astra High` `README.md`/PR body pass, opening/merging the round PR, and publishing any GitHub Releases — **MUST run independently and asynchronously**. It **MUST NEVER** delay or block starting the next hill-climbing round (`Opus-R<N+1>`).

### 1. Immediate Production Handoff (Zero Wait for `Opus-R<N+1>`)

As soon as Round `N` judging, blind A/B, and cross-review finish (and any owner acceptance decision/directives are logged):

1. **Seal Round `N` production commits:** Commit all Round `N` production files (`opus_build/**`, `fidelity/{locks.md,locks.json,lock_pins.json,pairs.json}`, metered `opus_build/post/exposure.json`, and `audio/**` if changed) cleanly on `opus-r<N>` at an immutable SHA `<R_N_PROD_SHA>`, keeping the branch ref intact (and pushed to `origin` when practical).
2. **Freeze round-scoped local artifacts:** Keep `<PROD_ROOT>/opus_build/stills/r<N>/`, `<PROD_ROOT>/fidelity/rounds/r<N>/`, and preserved working studies (e.g., `<scratch>/r<N>_previews/`) strictly read-only until Round `N`'s archive PR merges into `main`.
3. **Dispatch independent async archiving immediately:** While the production checkout HEAD is at `<R_N_PROD_SHA>`, launch an asynchronous **Round `N` Archive Coordinator** in an **isolated git worktree** (`delegate_task` with `mode: "async"`, `isolation: "worktree"` — explicitly authorized in its brief to invoke the required `GPT-6.3-Astra XHigh` glossary/website subagent and `GPT-6.3-Astra High` `README.md`/PR-body subagent with `isolation: "shared"` inside its own isolated archive worktree). Supply a self-contained handoff brief with:
   - Round number `N`, `<R_N_PROD_SHA>`, base commit SHA, acceptance status (`accepted` vs `rejected/held`), and `<PROD_ROOT>` (`ARCHIVE_MEDIA_ROOT`).
   - Exact read-only paths to `opus_build/stills/r<N>/`, `fidelity/rounds/r<N>/`, and preserved working studies (`<scratch>/r<N>_previews/`).
   - Verified 3-family calibrated scores, blind A/B tallies, cross-review stats, human escapes / owner directives, round kickoff/finish timestamps, main-thread review cutoff position, and whether any non-git media/binary assets need a GitHub Release.
4. **Launch `Opus-R<N+1>` immediately:** Without waiting for archiving, glossary/website updates, or PR merge, branch `opus-r<N+1>` directly from `<R_N_PROD_SHA>` (if Round `N` was accepted; otherwise from the last accepted production commit) in `<PROD_ROOT>` and immediately start `Opus-R<N+1>` Wave 1 and GPU work.

### 2. Strict Disjoint Ownership & Zero Contention

Concurrent production and async archiving never conflict because their file sets and hardware resources are strictly disjoint:

- **Production (`opus-r<N+1>` in `<PROD_ROOT>`):**
  - Owns the dual RTX 4090 GPUs, `opus_build/publish/`, and `.final.lock`.
  - Edits **only** production files (`opus_build/**`, `fidelity/{pairs.json,locks.md,locks.json,lock_pins.json,simulation_baseline.json}`, `audio/**`) and writes local outputs **only** to `r<N+1>` paths (`opus_build/stills/r<N+1>/`, `fidelity/rounds/r<N+1>/`, `<scratch>/r<N+1>_previews/`).
  - **Never** edits `docs/**`, `web/**`, `README.md`, `fidelity/ledger.jsonl`, or `scripts/generate_{diagrams,progression_gif}.py` during a production round, and **never** modifies or deletes `r<N>`'s stills, judging outputs, or preserved studies before Round `N`'s archive PR merges.
- **Async Archiving (`archive/opus-r<N>` in an isolated git worktree):**
  - **100% CPU/docs/web only:** **Never** reserves GPUs (`llmctl`), invokes Blender, or writes to `<PROD_ROOT>`.
  - Reads `<PROD_ROOT>/opus_build/stills/r<N>/`, `<PROD_ROOT>/fidelity/rounds/r<N>/`, and `<scratch>/r<N>_previews/` **strictly read-only**, and inspects Round `N` source code strictly at `<R_N_PROD_SHA>` (`git show <R_N_PROD_SHA>:...`).
  - Edits **only** archive/docs/web files (`docs/**`, `web/**`, `README.md`, `fidelity/ledger.jsonl`, `scripts/generate_{diagrams,progression_gif}.py`).
  - Runs website builds and Playwright suites inside the archive worktree using `ARCHIVE_MEDIA_ROOT=<PROD_ROOT>` (for the full local build) and an isolated `ARCHIVE_PORT` (e.g. `4189+`) so it never collides with port `4188` or the production checkout.

### 3. FIFO Archive Serialization & Zero-Conflict Branch Topology

- **Serialize only archive PRs — never production:** Cumulative archive files (`fidelity/ledger.jsonl`, `docs/HISTORY.md`, `docs/GLOSSARY.md`, `docs/WEBSITE.md`, `docs/glossary-sources.json`, `docs/diagrams/`, `web/**`, `README.md`) must advance chronologically. If Round `N-1`'s archive PR is still running or open when Round `N` finishes judging, **`Opus-R<N+1>` production still starts immediately**, while Round `N`'s Archive Coordinator waits for Round `N-1`'s archive PR to merge into `main` before syncing `origin/main` and running its archive/glossary/website edits.
- **Archive branch setup & true merge commits:**
  - Fetch `origin/main` inside the archive worktree once any prior archive PR has merged.
  - If Round `N` was **accepted**: create `archive/opus-r<N>` from `<R_N_PROD_SHA>` and run `git merge origin/main`. Because `<R_N_PROD_SHA>` only changed production files and `origin/main` only advanced with prior archive/docs/web commits, the merge is conflict-free and `pr/opus-r<N>` delivers one complete, auditable round PR (Round `N` code diff + sealed archive + scorecard + glossary/website + `README.md` + Astra High PR body).
  - If Round `N` was **rejected / held**: create `archive/opus-r<N>` directly from `origin/main` (keeping rejected `opus_build/` commits out of `main`) and still archive the round's stills, scores, `accepted: false` ledger record, glossary, website, and PR notes.
  - **Always merge round archive PRs with a true merge commit (`--merge`, NEVER `--squash` or `--rebase`)** so `<R_N_PROD_SHA>` remains a true Git ancestor of `main` and Round `N+1`'s archive branch merges `origin/main` with zero conflicts. `scripts/create_round_pr.sh --auto-merge` enforces `--merge` and handles linked worktrees safely without locking local `main`.

---

## Render Mode & `--gate` Execution Policy (Mandatory)

- **Default to `--fast` for hill-climbing rounds:** Standard visual hill-climbing iterations (`Opus-R21+`) MUST run `opus_build/render/final.sh <round> --fast` (10 native 1080p hero stills + overlapped CPU metering + 24-slice 1,800-frame CPU geometry/collision audit).
- **NEVER blindly auto-trigger `--gate` on Technical `≥ 9.50`:** Do **not** run `opus_build/render/final.sh <round> --gate` (1,800-frame full-film motion proof, ~7–11 h GPU cost) merely because Axis B Technical clears `≥ 9.50`, because judges note that `--gate` is pending or stale since an earlier round, or because a subsequent `--fast` commit changed the scene digest relative to the last `--gate` pass.
- **Strict `--gate` trigger criteria:** Run `final.sh <round> --gate` **only** when one of the following is true:
  1. **Release-candidate sign-off:** **Both** calibrated 3-family panel means (**Visual ≥ 9.50 AND Technical ≥ 9.50**) have cleared the release bar and the round is performing final release-candidate verification, **or**
  2. **Explicit owner request:** The owner explicitly asks for a `--gate` run in the current turn.
- **Judge briefing & scoring hygiene:** When briefing judges on `--fast` rounds while Visual is `< 9.50`, explicitly note that `--fast` is owner-directed to keep iteration rounds fast (~4.5–5.5 h) and that a skipped/older `--gate` proof must **not** be treated as an automatic trigger to run `--gate` on the next round.

---

## Pull Request, Scorecard Graphic & GitHub Release Policy (Mandatory)

Every hill-climbing round PR (`Opus-R<N>`) and every PR that adds a binary, video, audio, or render asset MUST follow these rules without exception:

### 1. Hill-Climbing Dashboard Scorecard Graphic (PR + `README.md`)

- **Generate the latest theme-aware dashboard PNGs:** Produce `docs/diagrams/scorecard_r<N>-dark.png`, `docs/diagrams/scorecard_r<N>-light.png`, and `docs/diagrams/scorecard_r<N>.html` matching the R16–R18 dashboard layout (4 KPI cards, Calibrated 3-Family Panel Trajectory chart through `R<N>`, and Per-Shot 3-Family Panel Breakdown with progress bars).
- **Always embed in the PR:** Every hill-climbing PR description MUST include the `<picture>` scorecard graphic near the top of the PR body alongside the full Visual Inspection Gallery (exterior & interior contact sheets, **front** views `f0906_dev.jpg` / `f0540_dev.jpg` and rear opacity proof `proof_seafood_rear.jpg` of `海鮮酒家 / JENEY LOBSTER SEAFOOD`, round-specific spotlights, 1:1 surface crops, and Optics A/B). Verify `HTTP 200` on every raw GitHub image URL before or immediately after opening the PR.
- **Always update `README.md`:** In the same PR, update the `<picture>` scorecard block near the top of `README.md` to reference the latest `docs/diagrams/scorecard_r<N>-dark.png` and `docs/diagrams/scorecard_r<N>-light.png` (along with the hero still and its brief plain caption, round count, judge score table, and Watch It release table — strictly following the `README.md` Editorial & Tone Policy below).

### 2. Full Published GitHub Releases for Added Assets (Never Pre-Release or Draft)

- **Release every added binary / media / render asset:** Whenever a round or PR produces or adds a non-git binary or media asset (full 60 s films, `--gate` 1,800-frame motion proof clips such as `film_motion.mp4` / `doorway_motion.mp4` / `lookdown_motion.mp4`, preview/motion test videos, rendered audio/voiceover packs, or large binary scene assets), create a GitHub Release attaching those assets during the PR merge flow or immediately post-PR.
- **MUST be a full published release:** **NEVER** create releases as pre-releases or drafts (`draft: false`, `prerelease: false`, `make_latest: "true"` in the GitHub API; never pass `--prerelease` or `--draft` to `gh release create`, and pass `--latest`). Pre-releases are hidden from the repository's main Releases badge and `/releases/latest`.
- **Post-publish verification & docs sync:** After creating the release, confirm via the GitHub Releases API that `draft == false`, `prerelease == false`, all asset download URLs are live, and the release is linked in both `README.md` (`## Watch it`) and `docs/HISTORY.md` (`## Video releases`).

### 3. `README.md` Editorial & Tone Policy (Mandatory)

`README.md` is a **high-level, conversational front page for general human readers** — NOT an engineering changelog or AI telemetry dump. Every agent (including round Archivists) editing `README.md` MUST obey these rules:

- **Plain, brief, conversational prose:** Write short, natural sentences anyone can read effortlessly. Keep explanatory bullet points to a crisp bold lead-in followed by **one plain conversational sentence** (never multi-clause technical paragraphs).
- **NEVER add verbose round summaries or inline jargon dumps to `README.md`:** Do **not** add `"As of Opus-R<N> (...)"` narrative paragraphs, and do **not** stuff commit SHAs, sample counts (`768 spp`), environment/worker flags (`BUILD_WORKERS=12`, `exposure_metered_on = CPU`), internal function/file names (`policy_digest()`, `presharp_micro.json`, `patches.py`), raw gate measurements (`road 540 = 16.28`, `door glass 90/76/...`), object/material tallies, or per-round changelogs into `README.md` prose, captions, or existing bullets.
- **Keep existing explanatory sections clean across rounds:** When archiving a new round, update **only** the hero image (keeping its caption to one short plain line like `Frame 540 of 1,800 from the latest round (R<N>), looking out from the doorway of apartment 408.`), the `<picture>` scorecard graphic, the round count, the compact judge score table, and the Watch It release table (if a release was published). Never bolt round-specific metrics onto `"A few decisions shape everything else:"` or other overview bullets.
- **Put detailed engineering metrics in the right files:** Full round summaries, commit SHAs, audit/gate tables, per-shot notes, and code-level changelogs belong in `docs/HISTORY.md`, `docs/ARCHITECTURE.md`, `docs/prs/`, and the GitHub PR description — never `README.md`.

### 4. Round Archivist & PR Body Authorship (Mandatory)

- **Run archiving asynchronously in an isolated worktree:** The Round `N` Archive Coordinator executes all archiving stages (sealed stills/scorecards/diagrams/GIFs/ledger, `GPT-6.3-Astra XHigh` glossary/website pass, `GPT-6.3-Astra High` `README.md`/PR body pass, and PR creation/merge) inside an isolated git worktree (`archive/opus-r<N>`) so `Opus-R<N+1>` starts immediately without waiting.
- **Write every PR body with `GPT-6.3-Astra` on `high`:** When archiving a hill-climbing round (`Opus-R<N>`) or preparing a round pull request, the Archive Coordinator MUST delegate drafting the PR body (both the GitHub PR description and its archived copy in `docs/prs/`) — as well as any human-facing `README.md` prose edits — to a **`GPT-6.3-Astra` subagent on `high` reasoning effort** (`providerInstanceId: "codex"`, `model: "gpt-6.3-astra"`, `options: {"reasoningEffort": "high"}`, using `isolation: "shared"` inside the Archive Coordinator's isolated worktree).
- **Brief Astra High with tone + required assets:** Supply the verified round scores, visual gallery image URLs (pinned to the immutable archive commit SHA), and concise bullet facts, and instruct Astra High to write clear, conversational, human-readable prose (no bloated AI jargon walls) while embedding the mandatory `<picture>` scorecard graphic, full Visual Inspection Gallery (all raw GitHub URLs verified `HTTP 200`), judge/Blind A-B summary table, and verification highlights.

---

## Repository Skills

Shared project skills are version-controlled directly in this repository under **`.agents/skills/`** (and symlinked at **`.claude/skills/`** for Claude Code auto-discovery; `CLAUDE.md` imports this file via `@AGENTS.md`):

- **`visual-project-kickoff`:** [`.agents/skills/visual-project-kickoff/SKILL.md`](.agents/skills/visual-project-kickoff/SKILL.md) — Structured 4-round kickoff interview, deterministic project scaffolder (`scripts/init_project.py` generating `CONTRACT.md`, `core/world.py`, `fidelity/locks.{md,json}`, `fidelity/{fidelity.yaml,pairs.json,ledger.jsonl}`, and `docs/references/GOLD_BRIEF.md`), and Step 2 `GPT-6.3-Astra` Gold Reference handoff straight into `visual-hill-climb`.
- **`visual-hill-climb`:** [`.agents/skills/visual-hill-climb/SKILL.md`](.agents/skills/visual-hill-climb/SKILL.md) — Mandatory dual-lens (`Lens F` telemetry-free Form & Real-World Plausibility + `Lens P` Photometry) evaluation, digest-cached hero-asset and preview gates, adversarial cross-review, preservation-contracted implementation, and fail-closed regression scripts (`scripts/{fidelity_pack,validate_findings,compare_rounds,structure_probe,pattern_probe}.py`).
- **Always load the repository copy:** When running or updating hill-climbing rounds, judges, cross-reviewers, and implementers should use the skill definitions and scripts in `.agents/skills/` (and keep machine-local symlinks under `~/.agents/skills/` pointing to this repository copy once checked out on `main` or a branch descended from it).
