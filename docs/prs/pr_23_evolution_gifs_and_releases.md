# Stage 23: Top-of-README Locked-Camera Evolution GIFs & H.264 GitHub Releases Backfill

## Summary
1. **Top-of-README Locked-Camera Hill-Climb Evolution GIFs (`scripts/generate_progression_gif.py`):**
   - Added **5 reproducible, locked-camera-framing animated GIFs** right at the top of `README.md` so visitors immediately see the exact same camera angle evolve programmatically round by round in Blender Cycles:
     - **Shot 01 (Doorway Reveal)** (`Opus-R0` → `Opus-R13`, `880×559`, `5.29 MB`)
     - **Shot 03 (Overhead Neon Canopy)** (`Opus-R0` → `Opus-R13`, `640×416`, `3.15 MB`)
     - **Shot 05 (Street Corridor & Hawker Stalls)** (`Opus-R0` → `Opus-R13`, `640×416`, `2.94 MB`)
     - **Shot 02 (Pavement & Boots Look-Down)** (`Opus-R0` → `Opus-R13`, `640×416`, `3.07 MB`)
     - **i01 (Apartment #408 Living Room)** (`Opus-R4` → `Opus-R13`, `640×416`, `2.11 MB`)
   - Tuned to a **blink-comparator cadence** (`1.4 s` anchor hold on the opening round, `0.70 s` per intermediate step so subtle lighting, reflection, and texture improvements pop clearly, and a `2.8 s` hold on the latest build before looping).
   - Built with `ffmpeg` per-frame 256-color palettes (`stats_mode=single`, `sierra2_4a` dithering) so every GIF stays sharp and strictly under GitHub's `10 MB` inline-image proxy cap (`2.11–5.29 MB`).

2. **GitHub Releases Video Distribution (`v0.1` → `v0.7`):**
   - Established **GitHub Releases** (2 GiB/file, unlimited public download bandwidth, keeping `git clone` fast without Git LFS quota caps) as the standard distribution channel for all rendered H.264 films and motion-QA clips.
   - Backfilled all **11 existing H.264 `.mp4` renders** (`5` full 60-second films + `6` motion-QA & walking preview clips) into **7 chronological pre-releases** tagged to their exact historical commits in `main`:
     - `v0.1-initial-neon-pov` (`1c44702`) — Initial Neon POV 60s 1080p H.264 (`250 MB`)
     - `v0.2-neon-v2-r12` (`3b42669`) — Neon Track v2-R12 60s 1080p H.264 (`394 MB`)
     - `v0.3-opus-r0-clean-sheet` (`d58afd9`) — Opus-R0 Clean-Sheet 60s 1080p H.264 (`646 MB`)
     - `v0.4-opus-r2-benchmark` (`d4d8091`) — Opus-R2 Doorway Motion (`15.5 MB`) + GPT-6.3-Astra Clean-Sheet Benchmark 60s 1080p H.264 (`94 MB`)
     - `v0.5-opus-r3-interior-motion` (`83cb758`) — Opus-R3 Doorway (`4.8 MB`) & Look-Down (`8.1 MB`) Motion QA Clips
     - `v0.6-opus-r4-motion-gate` (`a2da3e3`) — Opus-R4 Full 1,800-Frame 60s Motion Gate (`30 MB`) + Doorway (`5.4 MB`) & Look-Down (`8.4 MB`) Clips
     - `v0.7-opus-r10-walk-preview` (`828f21b`) — Opus-R10 6s Pedestrian Walking Preview (`6.9 MB`)
   - Added a **Rendered H.264 Videos (GitHub Releases)** table directly to `README.md`.

## Preview
![Shot 01 Doorway Reveal Evolution](https://raw.githubusercontent.com/sabrehagen/hong-kong-film-noir/main/docs/diagrams/evolution_01_doorway_reveal.gif)
