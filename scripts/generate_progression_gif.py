#!/usr/bin/env python3
"""Generate locked-camera-framing animated hill-climbing progression GIFs for README.md.

Every GIF holds the exact same scene and camera angle steady while stepping chronologically
through each hill-climbing round (0.70 s per frame, 1.4 s start / 2.8 s hold on the latest round):

  1. docs/diagrams/evolution_01_doorway_reveal.gif   (Shot 01: Doorway Reveal, Opus-R0 -> R28)
  2. docs/diagrams/evolution_03_overhead_canopy.gif  (Shot 03: Overhead Neon Canopy, Opus-R0 -> R28)
  3. docs/diagrams/evolution_05_street_corridor.gif  (Shot 05: Street Corridor & Hawker Stalls, Opus-R0 -> R28)
  4. docs/diagrams/evolution_02_pavement_boots.gif   (Shot 02: Pavement & Boots Look-Down, Opus-R0 -> R28)
  5. docs/diagrams/evolution_i01_living_room.gif     (i01: Apartment #408 Living Room, Opus-R4 -> R28)

100% self-contained: reads directly from the archived contact sheets and native hero stills
under docs/rounds/, using ffmpeg per-frame 256-color palettes to keep every GIF crisp and
under 6 MB for GitHub's camo inline-image proxy.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ROUNDS = ROOT / "docs" / "rounds"
OUT = ROOT / "docs" / "diagrams"

BAR_BG = (14, 19, 29)
CARD_BORDER = (34, 44, 62)
RED = (217, 43, 75)
GOLD = (242, 184, 75)
EMERALD = (42, 196, 138)
SLATE = (156, 170, 190)
WHITE = (244, 247, 252)
PILL_BG = (25, 34, 52)

START_HOLD_SEC = 1.4
FRAME_SEC = 0.70
FINAL_HOLD_SEC = 2.8

# (dir_name, round_label, engine, ext_note, int_note, ext_score, int_score, accent)
OPUS_ROUNDS = [
    ("opus-r0", "Opus-R0", "Blender 5.2.6", "Clean-sheet Python baseline", None, "Vis 7.32 · Tech 9.03", None, GOLD),
    ("opus-r1", "Opus-R1", "Blender 5.2.6", "Wet bitumen shaders · 0 collisions", None, "Vis 7.60 · Tech 9.38", None, GOLD),
    ("opus-r2", "Opus-R2", "Blender 5.2.6", "3-0 benchmark win · Film Noir audio", None, "Vis 7.94 · Tech 9.43", None, GOLD),
    ("opus-r3", "Opus-R3", "Blender 5.2.6", "1080p 128 spp · 0.000 mm boot lock", "First #408 Oriental build", "Vis 7.99 · Tech 9.60", "Int 7.61 · Tech 9.60", GOLD),
    ("opus-r4", "Opus-R4", "Blender 5.2.6", "Subdiv Crown Comfort · 1,800f proof", "Locked #408 camera · 1:1 rubric reset", "Vis 7.66* · Tech 9.55", "Int 7.45* · Tech 9.55", GOLD),
    ("opus-r5", "Opus-R5", "Blender 5.2.6", "285 m canyon · OpenVDB steam · 4K twill", "4K wood grain · warm lamp fill", "Vis 8.08 · Tech 9.67", "Int 7.91 · Tech 9.67", GOLD),
    ("opus-r6", "Opus-R6", "Blender 5.2.6", "Wet stroke-breaking road · narrow hall", "Narrow foyer · porcelain & fretwork", "Vis 8.41 · Tech 9.61", "Int 8.38 · Tech 9.61", GOLD),
    ("opus-r7", "Opus-R7", "Blender 5.2.6", "3/4 taxi spray · stained HK facades", "Cream plum wallpaper · warm wood", "Vis 8.63 · Tech 9.60", "Int 8.58 · Tech 9.60", GOLD),
    ("opus-r8", "Opus-R8 (Calib.)", "Blender 5.2.6", "Top-Tier 3-family blind calibration", "Top-Tier 3-family blind calibration", "Blind 7.73 · Tech 8.78", "Int 7.56 · Tech 8.78", RED),
    ("opus-r9", "Opus-R9", "Blender 5.2.6", "Crimson channel neon · stitched boots", "Shadow rescue · richer wainscoting", "Blind 7.93 · Tech 8.97", "Int 7.80 · Tech 8.97", RED),
    ("opus-r10", "Opus-R10", "Blender 5.2.6", "Crimson road streaks · glass sconces", "Glass sconces · branching plum paper", "Blind 8.08 · Tech 9.18", "Int 7.99 · Tech 9.18", RED),
    ("opus-r11", "Opus-R11", "Blender 5.3.1", "Native Blender 5.3.1 · Camera Shakify", "Native 5.3.1 · dining nook & vase", "Blind 8.10 · Tech 9.25", "Int 8.11 · Tech 9.25", EMERALD),
    ("opus-r12", "Opus-R12", "Blender 5.3.1", "Displaced 4K asphalt · Mantaflow steam", "Glowing amber nook globe · wired glass", "Blind 8.23 · Tech 9.31", "Int 8.28 · Tech 9.31", EMERALD),
    ("opus-r13", "Opus-R13", "Blender 5.3.1", "Taxi drivers · watertight brick · lace", "Raised knees · oxblood lacquer · scrolls & lace", "Blind 8.37 · Tech 9.39", "Int 8.39 · Tech 9.39", EMERALD),
    ("opus-r14", "Opus-R14", "Blender 5.3.1", "Slim dirty green neon · wet lettering · rolled glass", "Rolled wired door glass · window raindrops · clean lace", "Blind 8.54 · Tech 9.42", "Int 8.58 · Tech 9.42", EMERALD),
    ("opus-r16", "Opus-R16", "Blender 5.3.1", "Cherry taxi · struck coin · gutter mirrors · 101/101", "Ink scrolls · porcelain · connected lattice · wider wire", "Blind 8.83 · Tech 9.49", "Int 8.82 · Tech 9.49", EMERALD),
    ("opus-r17", "Opus-R17", "Blender 5.3.1", "Green JENEY neon · 4:4:4 · Shot 05 basins · 102/102", "Edge door wear · paperback · tarnished brass · 0.12 honest", "Blind 8.94 · Tech 9.55", "Int 8.91 · Tech 9.55", EMERALD),
    ("opus-r18", "Opus-R18", "Blender 5.3.1", "0 P0s · spall closed · wet ribbons · 390/400", "768 spp · satin brass · 1.15 mm wire", "Blind 9.00 · Tech 9.47", "Int 8.95 · Tech 9.47", EMERALD),
    ("opus-r19", "Opus-R19", "Blender 5.3.1", "Static #408 · 0 HALL_* · 0 P0s · 380 mats", "Static #408 · real-street glass · 0 P0s", "Blind 9.04 · Tech 9.57", "Int 8.99 · Tech 9.57", EMERALD),
    ("opus-r20", "Opus-R20", "Blender 5.3.1", "10/10 ≥ 9.00 · 1,800f motion · wrap bumpers", "10/10 ≥ 9.00 · i04 +0.12 · smooth door glass", "Blind 9.10 · Tech 9.60", "Int 9.05 · Tech 9.60", EMERALD),
    ("opus-r21", "Opus-R21", "Blender 5.3.1", "Ext 9.15 high · Driver 9.43 · Cut 7 · ZigTech · TX3x2", "Cut 7 splayed knees · connected paper + grime · 99/99", "Blind 9.10 · Tech 9.59", "Int 9.02 · Tech 9.59", EMERALD),
    ("opus-r22", "Opus-R22", "Blender 5.3.1", "Crown nose · trail boots · neon shadows · 102/102", "Bentwood chair · corduroy pillow · 102/102", "Blind 9.16 · Tech 9.66", "Int 9.12 · Tech 9.66", EMERALD),
    ("opus-r23", "Opus-R23", "Blender 5.3.1", "Bent-glass neon · canvas · taxi roof · 101/101", "Frosted sconce · stepped door · damask · 101/101", "Blind 9.24 · Tech 9.66", "Int 9.19 · Tech 9.66", EMERALD),
    ("opus-r24", "Opus-R24", "Blender 5.3.1", "Neon fretwork · wet forecourt · steam · 101/101", "Aged-brass sconce · turned lamp · 101/101", "Blind 9.30 · Tech 9.62", "Int 9.26 · Tech 9.62", EMERALD),
    ("opus-r25", "Opus-R25", "Blender 5.3.1", "Soft sign shadow · smooth pillar · open alley · 101/101", "Worn chair arms · small lantern · 101/101", "Blind 9.35 · Tech 9.68", "Int 9.30 · Tech 9.68", EMERALD),
    ("opus-r26", "Opus-R26", "Blender 5.3.1", "Wet brick · stamped taxi roof · gilt coin · 101/101", "Real raindrops on glass · satin chair arms · 101/101", "Blind 9.39 · Tech 9.71", "Int 9.33 · Tech 9.71", EMERALD),
    ("opus-r27", "Opus-R27", "Blender 5.3.1", "Darker wet road · red bat · crumbled kerb · 101/101", "Clear window · warm table · hallway sheen · 101/101", "Blind 9.42 · Tech 9.68", "Int 9.38 · Tech 9.68", EMERALD),
    ("opus-r28", "Opus-R28 (Latest)", "Blender 5.3.1", "New boots · R22 sign lettering · even road · 101/101", "Whole window signs · louvred hall radio · 101/101", "Blind 9.47 · Tech 9.72", "Int 9.42 · Tech 9.72", EMERALD),
]


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        ["Lato-Heavy.ttf", "Lato-Bold.ttf", "DejaVuSans-Bold.ttf"]
        if bold
        else ["Lato-Regular.ttf", "DejaVuSans.ttf"]
    )
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def load_scene_frame(round_dir: Path, sheet_name: str, grid_cols: int, grid_rows: int, tile_index: int, native_name: str | None = None) -> Image.Image:
    if native_name:
        native = round_dir / native_name
        if native.exists():
            return Image.open(native).convert("RGB")
    sheet = Image.open(round_dir / sheet_name).convert("RGB")
    w, h = sheet.size
    tw, th = w // grid_cols, h // grid_rows
    r, c = divmod(tile_index, grid_cols)
    return sheet.crop((c * tw, r * th, (c + 1) * tw, (r + 1) * th))


def draw_hud(
    canvas: Image.Image,
    scene_title: str,
    idx: int,
    total: int,
    round_label: str,
    engine: str,
    note: str,
    score: str,
    accent: tuple[int, int, int],
    hud_h: int,
    compact: bool,
) -> None:
    w = canvas.width
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, w, hud_h], fill=BAR_BG)

    pad = 14 if compact else 18
    f_top = load_font(11 if compact else 12, bold=True)
    f_main = load_font(16 if compact else 19, bold=True)
    f_sub = load_font(11 if compact else 13, bold=False)
    f_pill = load_font(11 if compact else 13, bold=True)

    # Small red film emblem
    ew, eh = (24, 16) if compact else (28, 18)
    ey = 10 if compact else 12
    d.rounded_rectangle([pad, ey, pad + ew, ey + eh], radius=3, fill=RED)
    for sx in range(pad + 3, pad + ew - 3, 6):
        d.rectangle([sx, ey + 2, sx + 2, ey + 4], fill=WHITE)
        d.rectangle([sx, ey + eh - 5, sx + 2, ey + eh - 3], fill=WHITE)

    tx = pad + ew + 8
    top_txt = f"{scene_title.upper()}   ·   {idx:02d}/{total:02d}"
    d.text((tx, ey + 2), top_txt, fill=SLATE, font=f_top)

    # Engine pill beside top line
    ex = tx + int(f_top.getlength(top_txt)) + 10
    eng_col = EMERALD if "5.3.1" in engine else SLATE
    eng_w = int(f_top.getlength(engine)) + 12
    d.rounded_rectangle([ex, ey, ex + eng_w, ey + 17], radius=4, fill=PILL_BG, outline=eng_col, width=1)
    d.text((ex + 6, ey + 2), engine, fill=eng_col, font=f_top)

    # Second row: bold round name + short milestone note
    y2 = 30 if compact else 34
    d.text((tx, y2), round_label, fill=WHITE, font=f_main)
    nx = tx + int(f_main.getlength(round_label)) + 10

    # Right score badge (measure first so note never overlaps it)
    sc_w = int(f_pill.getlength(score)) + (16 if compact else 20)
    sx0 = w - pad - sc_w
    sy0 = 14 if compact else 16
    sy1 = sy0 + (24 if compact else 28)
    d.rounded_rectangle([sx0, sy0, w - pad, sy1], radius=6, fill=PILL_BG, outline=accent, width=2)
    d.text((sx0 + (8 if compact else 10), sy0 + (5 if compact else 6)), score, fill=accent, font=f_pill)

    # Draw note only if it fits cleanly before the score badge
    avail = sx0 - nx - 10
    if avail > 90:
        shown = f"·  {note}"
        while len(shown) > 12 and f_sub.getlength(shown) > avail:
            shown = shown[:-2] + "…"
        d.text((nx, y2 + (4 if compact else 5)), shown, fill=SLATE, font=f_sub)

    # Progress bar along bottom of HUD
    d.rectangle([0, hud_h - 4, w, hud_h], fill=CARD_BORDER)
    fill_w = max(10, round(w * (idx / total)))
    d.rectangle([0, hud_h - 4, fill_w, hud_h], fill=accent)


MAX_GIF_BYTES = 5_850_000  # strictly < 5.9 MB decimal & < 5.58 MiB for GitHub camo proxy


def encode_gif(frames_meta: list[tuple[Path, float]], out_path: Path) -> None:
    presets = [
        (256, "sierra2_4a"),
        (192, "sierra2_4a"),
        (160, "sierra2_4a"),
        (256, "bayer:bayer_scale=5"),
        (192, "bayer:bayer_scale=5"),
        (160, "bayer:bayer_scale=5"),
        (144, "bayer:bayer_scale=5"),
        (128, "bayer:bayer_scale=5"),
        (112, "bayer:bayer_scale=5"),
        (96, "bayer:bayer_scale=5"),
    ]
    with tempfile.TemporaryDirectory() as td:
        concat = Path(td) / "frames.txt"
        lines = []
        for fp, dur in frames_meta:
            lines.append(f"file '{fp.as_posix()}'")
            lines.append(f"duration {dur:.3f}")
        lines.append(f"file '{frames_meta[-1][0].as_posix()}'")
        concat.write_text("\n".join(lines) + "\n", encoding="utf-8")

        for max_colors, dither in presets:
            cmd = [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat),
                "-vf",
                f"split[s0][s1];[s0]palettegen=max_colors={max_colors}:stats_mode=single:reserve_transparent=0[p];[s1][p]paletteuse=new=1:dither={dither}",
                "-loop",
                "0",
                str(out_path),
            ]
            subprocess.run(cmd, check=True)
            if out_path.stat().st_size <= MAX_GIF_BYTES:
                print(f"{out_path.name}: {max_colors} colours, {dither}")
                return
        raise RuntimeError(f"{out_path.name}: no preset stays under {MAX_GIF_BYTES} bytes ({out_path.stat().st_size})")


def build_scene_gif(
    out_name: str,
    scene_title: str,
    start_idx: int,
    sheet_name: str,
    grid_cols: int,
    grid_rows: int,
    tile_index: int,
    native_name: str,
    is_interior: bool,
    img_w: int,
    img_h: int,
    compact: bool,
) -> Path:
    hud_h = 56 if compact else 64
    out_gif = OUT / out_name
    stages = OPUS_ROUNDS[start_idx:]
    total = len(stages)

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        frames_meta = []
        for i, (rdir, rlabel, engine, ext_note, int_note, ext_sc, int_sc, accent) in enumerate(stages, 1):
            frame = load_scene_frame(ROUNDS / rdir, sheet_name, grid_cols, grid_rows, tile_index, native_name)
            frame = frame.resize((img_w, img_h), Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", (img_w, img_h + hud_h), BAR_BG)
            score = int_sc if (is_interior and int_sc) else ext_sc
            note = int_note if (is_interior and int_note) else ext_note
            draw_hud(canvas, scene_title, i, total, rlabel, engine, note, score, accent, hud_h, compact)
            canvas.paste(frame, (0, hud_h))
            fp = td_path / f"f_{i:02d}.png"
            canvas.save(fp, optimize=True)
            if i == 1:
                dur = START_HOLD_SEC
            elif i == total:
                dur = FINAL_HOLD_SEC
            else:
                dur = FRAME_SEC
            frames_meta.append((fp, dur))
        encode_gif(frames_meta, out_gif)
    return out_gif


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    specs = [
        # Flagship full-width Hero GIFs (embedded at width=880 in README.md; kept < 6 MB for camo proxy,
        # 720 px wide since R25: twenty-five rounds at 800 px only fit with 96 colours or fewer)
        ("evolution_01_doorway_reveal.gif", "Shot 01 · Doorway Reveal", 0, "contact_sheet.jpg", 3, 2, 0, "f0540_dev.jpg", False, 720, 405, False),
        ("evolution_05_street_corridor.gif", "Shot 05 · Street Corridor & Hawkers", 0, "contact_sheet.jpg", 3, 2, 4, "f1150_dev.jpg", False, 720, 405, False),
        # Gallery Major Scenes Grid (all locked identical camera framing)
        ("evolution_03_overhead_canopy.gif", "Shot 03 · Overhead Neon Canopy", 0, "contact_sheet.jpg", 3, 2, 2, "f0906_dev.jpg", False, 640, 360, True),
        ("evolution_02_pavement_boots.gif", "Shot 02 · Pavement & Boots Look-Down", 0, "contact_sheet.jpg", 3, 2, 1, "f0744_dev.jpg", False, 640, 360, True),
        ("evolution_i01_living_room.gif", "i01 · Apartment #408 Living Room", 4, "interior_contact_sheet.jpg", 2, 2, 0, "i01_living.jpg", True, 640, 360, True),
    ]
    total_mb = 0.0
    for spec in specs:
        p = build_scene_gif(*spec)
        sz_mb = p.stat().st_size / (1024 * 1024)
        total_mb += sz_mb
        im = Image.open(p)
        durs = []
        for idx in range(im.n_frames):
            im.seek(idx)
            durs.append(im.info.get("duration", 0))
        print(f"Wrote {str(p.relative_to(ROOT)):48s} | {im.size[0]}x{im.size[1]} | {im.n_frames:2d} frames | {sz_mb:5.2f} MB | durs={durs}")
    print(f"Total size across {len(specs)} GIFs: {total_mb:.2f} MB")


if __name__ == "__main__":
    main()
