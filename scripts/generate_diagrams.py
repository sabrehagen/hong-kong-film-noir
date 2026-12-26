#!/usr/bin/env python3
"""Generate publication-grade HiDPI architecture PNG diagrams for README.md.

Renders at 2x supersampling (4800px wide) with exact TrueType glyph metrics and
downsamples with LANCZOS to 2400px wide for crisp rendering on GitHub Mobile,
Desktop, Dark Mode, and Light Mode without any JS/viewscreen dependency.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "diagrams"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# 2x supersampling scale factor
S = 2

FONT_SANS_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# Hong Kong Film Noir high-contrast slate palette (crisp on both Light & Dark GitHub themes)
BG = "#0B0F17"
PANEL = "#121926"
CARD = "#172030"
CARD_ALT = "#1A2538"
BORDER = "#2A3950"
BORDER_SUB = "#202D40"
TEXT = "#F1F5F9"
MUTED = "#94A3B8"
SUBTEXT = "#CBD5E1"

CRIMSON = "#E63950"
CRIMSON_BG = "#2A121B"
AMBER = "#F5A623"
AMBER_BG = "#2A2010"
CYAN = "#38BDF8"
CYAN_BG = "#0E2436"
EMERALD = "#22C55E"
EMERALD_BG = "#10281B"
VIOLET = "#A78BFA"
VIOLET_BG = "#201836"
SLATE_PILL = "#243247"

_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    key = (path, size * S)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(path, size * S)
    return _FONT_CACHE[key]


def px(v: float) -> int:
    return int(round(v * S))


def new_canvas(w: int, h: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (w * S, h * S), BG)
    draw = ImageDraw.Draw(img)
    # Subtle outer frame so diagram has a clean crisp edge on GitHub Dark & Light pages
    draw.rounded_rectangle(
        [px(4), px(4), px(w - 4), px(h - 4)],
        radius=px(18),
        fill=BG,
        outline="#233044",
        width=px(2),
    )
    return img, draw


def save_hi_dpi(img: Image.Image, path: Path) -> None:
    w, h = img.size
    out = img.resize((w // S, h // S), Image.Resampling.LANCZOS)
    out.save(path, format="PNG", optimize=True)
    size_kb = os.path.getsize(path) / 1024
    print(f"Wrote {path} ({out.size[0]}x{out.size[1]}, {size_kb:.1f} KB)")


def text_size(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont) -> tuple[float, float]:
    l, t, r, b = draw.textbbox((0, 0), text, font=fnt)
    return (r - l) / S, (b - t) / S


def draw_text(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    text: str,
    fnt: ImageFont.FreeTypeFont,
    fill: str = TEXT,
    anchor: str = "la",
) -> None:
    draw.text((px(x), px(y)), text, font=fnt, fill=fill, anchor=anchor)


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_w: float) -> list[str]:
    words = text.split(" ")
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        cw, _ = text_size(draw, cand, fnt)
        if cw <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_pill(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    label: str,
    bg: str,
    fg: str,
    border: str | None = None,
    mono: bool = False,
    size: int = 15,
    pad_x: float = 12,
    pad_y: float = 5,
) -> float:
    fnt = font(FONT_MONO_BOLD if mono else FONT_SANS_BOLD, size)
    tw, th = text_size(draw, label, fnt)
    pw = tw + pad_x * 2
    ph = th + pad_y * 2 + 2
    draw.rounded_rectangle(
        [px(x), px(y), px(x + pw), px(y + ph)],
        radius=px(ph / 2),
        fill=bg,
        outline=border or bg,
        width=px(1.5),
    )
    draw_text(draw, x + pw / 2, y + ph / 2, label, fnt, fill=fg, anchor="mm")
    return pw


def draw_header(
    draw: ImageDraw.ImageDraw,
    w: int,
    title: str,
    subtitle: str,
    pills: list[tuple[str, str, str]],
) -> float:
    # Subtle top gradient band
    draw.rounded_rectangle(
        [px(24), px(22), px(w - 24), px(124)],
        radius=px(14),
        fill=PANEL,
        outline=BORDER,
        width=px(1.5),
    )
    # Left Kowloon crimson + amber neon accent bar
    draw.rounded_rectangle([px(24), px(22), px(33), px(73)], radius=px(4), fill=CRIMSON)
    draw.rounded_rectangle([px(24), px(73), px(33), px(124)], radius=px(4), fill=AMBER)

    draw_text(draw, 54, 42, title, font(FONT_SANS_BOLD, 30), fill=TEXT, anchor="la")
    draw_text(draw, 54, 84, subtitle, font(FONT_SANS_REG, 17), fill=MUTED, anchor="la")

    # Right-aligned pills
    rx = w - 44
    for label, bg, fg in reversed(pills):
        fnt = font(FONT_SANS_BOLD, 15)
        tw, th = text_size(draw, label, fnt)
        pw = tw + 26
        ph = th + 12
        rx -= pw
        draw.rounded_rectangle(
            [px(rx), px(52), px(rx + pw), px(52 + ph)],
            radius=px(ph / 2),
            fill=bg,
            outline=fg,
            width=px(1.5),
        )
        draw_text(draw, rx + pw / 2, 52 + ph / 2, label, fnt, fill=fg, anchor="mm")
        rx -= 12
    return 146


def draw_layer_band(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    w: float,
    h: float,
    badge: str,
    title: str,
    accent: str,
    accent_bg: str,
    right_note: str = "",
) -> None:
    draw.rounded_rectangle(
        [px(x), px(y), px(x + w), px(y + h)],
        radius=px(14),
        fill=PANEL,
        outline=BORDER,
        width=px(1.5),
    )
    # Left accent stripe
    draw.rounded_rectangle([px(x), px(y + 12), px(x + 6), px(y + h - 12)], radius=px(3), fill=accent)
    bw = draw_pill(draw, x + 20, y + 14, badge, accent_bg, accent, border=accent, mono=True, size=14, pad_x=11, pad_y=4)
    draw_text(draw, x + 20 + bw + 14, y + 29, title, font(FONT_SANS_BOLD, 20), fill=TEXT, anchor="lm")
    if right_note:
        draw_text(draw, x + w - 22, y + 29, right_note, font(FONT_MONO_REG, 14), fill=MUTED, anchor="rm")


def draw_card(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    accent: str,
    files: list[str],
    bullets: list[str],
    tag: str = "",
    tag_bg: str = SLATE_PILL,
    tag_fg: str = SUBTEXT,
    fill: str = CARD,
) -> None:
    draw.rounded_rectangle(
        [px(x), px(y), px(x + w), px(y + h)],
        radius=px(11),
        fill=fill,
        outline=BORDER_SUB,
        width=px(1.5),
    )
    # Subtle top bar
    draw.rounded_rectangle([px(x + 12), px(y), px(x + w - 12), px(y + 3.5)], radius=px(2), fill=accent)

    draw_text(draw, x + 16, y + 16, title, font(FONT_SANS_BOLD, 17), fill=TEXT, anchor="la")
    if tag:
        fnt_t = font(FONT_MONO_BOLD, 12)
        tw, th = text_size(draw, tag, fnt_t)
        pw, ph = tw + 16, th + 8
        draw.rounded_rectangle(
            [px(x + w - 14 - pw), px(y + 13), px(x + w - 14), px(y + 13 + ph)],
            radius=px(6),
            fill=tag_bg,
            outline=tag_fg,
            width=px(1),
        )
        draw_text(draw, x + w - 14 - pw / 2, y + 13 + ph / 2, tag, fnt_t, fill=tag_fg, anchor="mm")

    cy = y + 46
    # Draw monospace file pills wrapped neatly across rows
    if files:
        fx = x + 16
        fnt_f = font(FONT_MONO_BOLD, 13)
        for fl in files:
            tw, th = text_size(draw, fl, fnt_f)
            pw = tw + 14
            ph = th + 7
            if fx + pw > x + w - 14 and fx > x + 16:
                fx = x + 16
                cy += ph + 6
            draw.rounded_rectangle(
                [px(fx), px(cy), px(fx + pw), px(cy + ph)],
                radius=px(5),
                fill="#0F1726",
                outline="#2D3E57",
                width=px(1),
            )
            draw_text(draw, fx + pw / 2, cy + ph / 2, fl, fnt_f, fill=accent, anchor="mm")
            fx += pw + 7
        cy += 31

    fnt_b = font(FONT_SANS_REG, 14)
    for b in bullets:
        wrapped = wrap_lines(draw, b, fnt_b, w - 34)
        for idx, ln in enumerate(wrapped):
            prefix = "• " if idx == 0 else "  "
            draw_text(draw, x + 16, cy, prefix + ln, fnt_b, fill=SUBTEXT, anchor="la")
            cy += 19.5
        cy += 3


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    pts: list[tuple[float, float]],
    color: str = MUTED,
    width: float = 2.6,
    head: float = 10,
    dashed: bool = False,
    label: str = "",
    label_pos: tuple[float, float] | None = None,
    label_bg: str = BG,
) -> None:
    if len(pts) < 2:
        return
    # Draw segments
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        if i == len(pts) - 2:
            # Shorten final segment slightly for crisp arrowhead
            dx, dy = x2 - x1, y2 - y1
            dist = math.hypot(dx, dy)
            if dist > head:
                x2s = x2 - dx / dist * (head * 0.75)
                y2s = y2 - dy / dist * (head * 0.75)
            else:
                x2s, y2s = x2, y2
        else:
            x2s, y2s = x2, y2

        if dashed:
            dx, dy = x2s - x1, y2s - y1
            dist = math.hypot(dx, dy)
            dash_len, gap = 8.0, 6.0
            n = max(1, int(dist / (dash_len + gap)))
            for k in range(n + 1):
                t0 = (k * (dash_len + gap)) / max(dist, 1e-6)
                t1 = min(1.0, (k * (dash_len + gap) + dash_len) / max(dist, 1e-6))
                if t0 < 1.0:
                    draw.line(
                        [px(x1 + dx * t0), px(y1 + dy * t0), px(x1 + dx * t1), px(y1 + dy * t1)],
                        fill=color,
                        width=px(width),
                    )
        else:
            draw.line([px(x1), px(y1), px(x2s), px(y2s)], fill=color, width=px(width))

    # Arrowhead at last segment
    x1, y1 = pts[-2]
    x2, y2 = pts[-1]
    ang = math.atan2(y2 - y1, x2 - x1)
    a1 = ang + math.radians(150)
    a2 = ang - math.radians(150)
    poly = [
        (px(x2), px(y2)),
        (px(x2 + head * math.cos(a1)), px(y2 + head * math.sin(a1))),
        (px(x2 + head * math.cos(a2)), px(y2 + head * math.sin(a2))),
    ]
    draw.polygon(poly, fill=color)

    if label:
        lx, ly = label_pos or ((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2)
        fnt_l = font(FONT_SANS_BOLD, 13)
        tw, th = text_size(draw, label, fnt_l)
        pw, ph = tw + 14, th + 8
        draw.rounded_rectangle(
            [px(lx - pw / 2), px(ly - ph / 2), px(lx + pw / 2), px(ly + ph / 2)],
            radius=px(6),
            fill=label_bg,
            outline=color,
            width=px(1.2),
        )
        draw_text(draw, lx, ly, label, fnt_l, fill=color, anchor="mm")


# ==============================================================================
# DIAGRAM 1: Deterministic 6-Layer Python-to-Film Engineering Pipeline
# ==============================================================================
def build_engineering_pipeline() -> None:
    W, H = 2400, 1860
    img, draw = new_canvas(W, H)

    y = draw_header(
        draw,
        W,
        "HONG KONG FILM NOIR — DETERMINISTIC PYTHON-TO-FILM PIPELINE",
        "Blender 5.3.1 Cycles (upgraded from 5.2.6 LTS)  ·  47 Python Modules + 4 Bash Orchestrators (12,988 LOC)  ·  Zero Manual GUI Edits",
        [
            ("1,800 Frames @ 30fps", CYAN_BG, CYAN),
            ("82 Automated Checks", EMERALD_BG, EMERALD),
            ("Dual RTX 4090 OptiX", CRIMSON_BG, CRIMSON),
        ],
    )

    M = 28  # outer margin
    BW = W - 2 * M

    # --- LAYER 1 ---
    l1_y, l1_h = y, 250
    draw_layer_band(
        draw, M, l1_y, BW, l1_h,
        "LAYER 1", "Shared Contracts, Pure-NumPy Kinematics & Stage 0 Procedural 2D Art",
        CYAN, CYAN_BG,
        "opus_build/core/  ·  Host Python (PIL / cv2 / NumPy)  ·  No Blender GUI",
    )
    cw4 = (BW - 40 - 3 * 18) / 4
    cy1 = l1_y + 56
    ch1 = 178
    draw_card(
        draw, M + 20, cy1, cw4, ch1,
        "Contracts & AST Provenance", CYAN,
        ["core/world.py", "core/paths.py", "core/signs_data.py", "core/vendor.py", "core/manifest.py"],
        ["Single source of truth for street coords & 1,800f shots", "Transitive AST import-closure + SHA-256 locks"],
        tag="576 LOC",
    )
    draw_card(
        draw, M + 20 + (cw4 + 18), cy1, cw4, ch1,
        "Pure-NumPy Kinematics & Mesh", CYAN,
        ["core/gait.py", "core/drive.py", "core/geo.py", "core/kit.py", "core/nt.py"],
        ["VO-stabilized POV gait, 12 blinks, 0.000 mm slide", "C2 vehicle axles & vectorized mesh/node builders"],
        tag="1,377 LOC",
    )
    draw_card(
        draw, M + 20 + 2 * (cw4 + 18), cy1, cw4, ch1,
        "Asset & Physics Prep", CYAN,
        ["core/heads.py", "core/cloth.py", "core/plumes.py", "core/props.py"],
        ["CC0 MakeHuman heads & cloth-draped PVC ponchos", "ASWF OpenVDB steam plumes & Poly Haven scans"],
        tag="357 LOC",
    )
    draw_card(
        draw, M + 20 + 3 * (cw4 + 18), cy1, cw4, ch1,
        "Stage 0 Parallel 2D Artwork", AMBER,
        ["core/art.py", "core/art_home.py"],
        ["Parallel host paint: neon stroke JSONs & signage", "#408 plum wallpaper, ink scroll → assets/tex/*"],
        tag="789 LOC", tag_bg=AMBER_BG, tag_fg=AMBER,
    )

    # Arrows L1 -> L2
    draw_arrow(draw, [(M + 20 + cw4 * 0.5, l1_y + l1_h), (M + 20 + cw4 * 0.5, l1_y + l1_h + 40)], CYAN)
    draw_arrow(draw, [(M + 20 + cw4 * 1.5 + 18, l1_y + l1_h), (M + 20 + cw4 * 1.5 + 18, l1_y + l1_h + 40)], CYAN, label="world + gait + tex", label_pos=(M + 20 + cw4 * 1.5 + 18, l1_y + l1_h + 18))
    draw_arrow(draw, [(M + 20 + cw4 * 3.5 + 3 * 18, l1_y + l1_h), (M + 20 + cw4 * 3.5 + 3 * 18, l1_y + l1_h + 40)], AMBER, label="PNG paint + JSON strokes", label_pos=(M + 20 + cw4 * 3.5 + 3 * 18 - 10, l1_y + l1_h + 18))

    # --- LAYER 2 ---
    l2_y, l2_h = l1_y + l1_h + 42, 198
    draw_layer_band(
        draw, M, l2_y, BW, l2_h,
        "LAYER 2", "Centralized PBR Material Library & Physical Light Rig",
        AMBER, AMBER_BG,
        "Single source of shaders & lights  ·  Zero raytraced AO  ·  Zero drivers",
    )
    cw2_l = (BW - 40 - 18) * 0.60
    cw2_r = (BW - 40 - 18) * 0.40
    cy2 = l2_y + 56
    ch2 = 126
    draw_card(
        draw, M + 20, cy2, cw2_l, ch2,
        "Shared PBR Material Library  →  publish/lib_materials.blend (Zstd)", AMBER,
        ["core/mats.py (1,907 LOC)", "lib_materials.blend"],
        [
            "Every film shader defined once: wet asphalt film, crimson neon reflections, 4K twill, rosewood lacquer, wired glass",
            "Geometry modules link shaders by name only — editing core/mats.py triggers ZERO geometry rebuilds",
        ],
        tag="STAGE 1A", tag_bg=AMBER_BG, tag_fg=AMBER,
    )
    draw_card(
        draw, M + 20 + cw2_l + 18, cy2, cw2_r, ch2,
        "Centralized Camera, World & Light Rig", AMBER,
        ["core/rig.py (152 LOC)"],
        [
            "Sole light source in the film: ≤ 50 physical lights, ≤ 6 diffuse-only fills",
            "EYE POV camera + night haze world; zero per-shot light animation",
        ],
        tag="ATTACHED AT L4", tag_bg=AMBER_BG, tag_fg=AMBER,
    )

    # Arrows L2 -> L3 (orthogonal fan from lib_materials.blend to all 4 builder groups)
    mat_mid = M + 20 + cw2_l * 0.5
    bus_y = l2_y + l2_h + 20
    draw.line([px(mat_mid), px(l2_y + l2_h), px(mat_mid), px(bus_y)], fill=AMBER, width=px(2.6))
    xs_l3 = [M + 20 + idx * (cw4 + 18) + cw4 * 0.5 for idx in range(4)]
    draw.line([px(xs_l3[0]), px(bus_y), px(xs_l3[3]), px(bus_y)], fill=AMBER, width=px(2.6))
    for idx, cx in enumerate(xs_l3):
        lbl = "linked by name (lib_materials.blend)" if idx == 1 else ""
        draw_arrow(draw, [(cx, bus_y), (cx, l2_y + l2_h + 40)], AMBER, label=lbl, label_pos=(mat_mid + 200, bus_y))

    # --- LAYER 3 ---
    l3_y, l3_h = l2_y + l2_h + 42, 260
    draw_layer_band(
        draw, M, l3_y, BW, l3_h,
        "LAYER 3", "Parallel Headless Blender Module Builders  (render/build.py · 6 Workers · 12 Zstd Libraries)",
        CRIMSON, CRIMSON_BG,
        "opus_build/modules/ (14 files, 5,127 LOC)  ·  Dirty-only rebuilds under fcntl locks",
    )
    cy3 = l3_y + 56
    ch3 = 188
    draw_card(
        draw, M + 20, cy3, cw4, ch3,
        "Architecture & Urban Canyon (6 libs)", CRIMSON,
        ["home.py", "interior.py", "ground.py", "farside.py", "nearside.py", "distance.py"],
        ["#408 heritage hall + green wired door + 10° front", "GN Eco-Pavers, DSD drains & 285 m street canyon"],
        tag="2,090 LOC", tag_bg=CRIMSON_BG, tag_fg=CRIMSON,
    )
    draw_card(
        draw, M + 20 + (cw4 + 18), cy3, cw4, ch3,
        "Neon Canopy & Street Craft (2 libs)", CRIMSON,
        ["canopy.py", "stalls.py"],
        ["Plumb JENEY LOBSTER SEAFOOD crimson neon", "Hawker carts, sagging PVC tarps, warm bulbs & pots"],
        tag="698 LOC", tag_bg=CRIMSON_BG, tag_fg=CRIMSON,
    )
    draw_card(
        draw, M + 20 + 2 * (cw4 + 18), cy3, cw4, ch3,
        "Subdivision Street Traffic (1 lib)", CRIMSON,
        ["vehicles.py", "taxi.py (610)", "buses.py (314)"],
        ["Subdiv Toyota Crown Comfort YXS10 + droplet fan", "Red-top light bus, KMB double-decker & scooters"],
        tag="1,068 LOC", tag_bg=CRIMSON_BG, tag_fg=CRIMSON,
    )
    draw_card(
        draw, M + 20 + 3 * (cw4 + 18), cy3, cw4, ch3,
        "Cast, POV Body & Atmosphere (3 libs)", CRIMSON,
        ["people.py", "body.py", "atmos.py"],
        ["Poncho crowd, separated queues & working hawker", "POV stitched boots/trousers ONLY + OpenVDB steam"],
        tag="1,251 LOC", tag_bg=CRIMSON_BG, tag_fg=CRIMSON,
    )

    # Arrows L3 -> L4
    for idx in range(4):
        cx = M + 20 + idx * (cw4 + 18) + cw4 * 0.5
        lbl = "12 atomic //mod_*.blend Zstd libraries" if idx == 1 else ""
        draw_arrow(draw, [(cx, l3_y + l3_h), (cx, l3_y + l3_h + 40)], CRIMSON, label=lbl, label_pos=(cx + 80, l3_y + l3_h + 18))

    # --- LAYER 4 ---
    l4_y, l4_h = l3_y + l3_h + 42, 186
    # Dashed right-margin rail from core/rig.py (Layer 2) straight into Layer 4!
    draw_arrow(
        draw,
        [(W - M, l2_y + l2_h * 0.5), (W - 12, l2_y + l2_h * 0.5), (W - 12, l4_y + 38), (W - M, l4_y + 38)],
        AMBER, width=2.2, dashed=True,
    )
    draw_layer_band(
        draw, M, l4_y, BW, l4_h,
        "LAYER 4", "Library-Linked Master Assembly & Transitive AST Provenance",
        VIOLET, VIOLET_BG,
        "Assembles in ~1.3s  ·  Single immutable scene opened by both GPU renders and CPU audit",
    )
    cy4 = l4_y + 56
    ch4 = 114
    draw_card(
        draw, M + 20, cy4, (BW - 40 - 18) * 0.62, ch4,
        "Master Scene Assembly  →  publish/master.blend", VIOLET,
        ["render/assemble.py (94 LOC)", "publish/master.blend"],
        [
            "Links 12 relative //mod_*.blend + lib_materials.blend + core/rig.py (camera, world, lights)",
            "Cycles OptiX, 128 spp adaptive 0.008, Blackman-Harris 1.0px, GPU OIDN ACCURATE, 16-bit Multilayer EXR",
        ],
        tag="STAGE 2", tag_bg=VIOLET_BG, tag_fg=VIOLET,
    )
    draw_card(
        draw, M + 20 + (BW - 40 - 18) * 0.62 + 18, cy4, (BW - 40 - 18) * 0.38, ch4,
        "Immutable Round Provenance Ledger", VIOLET,
        ["core/manifest.py", "publish/manifest.json"],
        [
            "Records AST-closure digests, fonts, CC0 assets, library hashes & RENDER config",
            "Stamps every EXR so stale caches are never silently reused across rounds",
        ],
        tag="SHA-256", tag_bg=VIOLET_BG, tag_fg=VIOLET,
    )

    # Arrows L4 -> L5 (3 parallel concurrent tracks!)
    cw3 = (BW - 40 - 2 * 18) / 3
    for idx, (col, lbl) in enumerate([
        (CRIMSON, "Parallel Track A: GPU Stills"),
        (AMBER, "Parallel Track B: Metering & Proofs"),
        (EMERALD, "Parallel Track C: Concurrent CPU Audit"),
    ]):
        cx = M + 20 + idx * (cw3 + 18) + cw3 * 0.5
        draw_arrow(draw, [(cx, l4_y + l4_h), (cx, l4_y + l4_h + 44)], col, label=lbl, label_pos=(cx, l4_y + l4_h + 20))

    # --- LAYER 5 ---
    l5_y, l5_h = l4_y + l4_h + 46, 250
    draw_layer_band(
        draw, M, l5_y, BW, l5_h,
        "LAYER 5", "Overlapped Dual-RTX-4090 GPU Rendering & Concurrent 1,800-Frame Audit  (render/final.sh)",
        CRIMSON, CRIMSON_BG,
        "Tracks A, B & C overlap simultaneously on master.blend  ·  ~4-6 min total in --fast mode",
    )
    cy5 = l5_y + 56
    ch5 = 178
    draw_card(
        draw, M + 20, cy5, cw3, ch5,
        "Track A: Dual-4090 OptiX Hero Stills", CRIMSON,
        ["render/shoot.sh", "render/shoot.py", "render/vram.sh"],
        [
            "Dynamic lock-free GPU queue across 2x RTX 4090 (48 GB each)",
            "Renders 10x 1920x1080 @ 128 spp EXRs (6 Ext + 4 #408 Int)",
            "Skips unchanged EXRs whose master + RENDER_CODE stamp matches",
        ],
        tag="STAGE 3A", tag_bg=CRIMSON_BG, tag_fg=CRIMSON,
    )
    draw_card(
        draw, M + 20 + (cw3 + 18), cy5, cw3, ch5,
        "Track B: Metering, Rear Steel & Bounce Proofs", AMBER,
        ["render/meter.sh", "render/meter.py", "proof_rear.py", "bounce.py"],
        [
            "4-worker dual-GPU pre-metering → smooth post/exposure.json",
            "proof_rear.py: verifies opaque corroded steel behind hero neon",
            "bounce.py: dual-endpoint < 0.12 stop light-continuity check",
        ],
        tag="STAGE 3B", tag_bg=AMBER_BG, tag_fg=AMBER,
    )
    draw_card(
        draw, M + 20 + 2 * (cw3 + 18), cy5, cw3, ch5,
        "Track C: Concurrent 82-Check CPU Audit", EMERALD,
        ["checks/audit.py (522)", "checks/sweep.py (345)"],
        [
            "Shader AO=0, drivers=0, Z-fighting=0, full OIIO texture decode",
            "Stride-1 1,800f BVH sweep: 0 collisions, 0.000 mm boot slide",
            "No-hands proof + 533/533 hero neon rays clear; waits on .ready",
        ],
        tag="82/82 GATE", tag_bg=EMERALD_BG, tag_fg=EMERALD,
    )

    # Arrows L5 -> L6 (clean orthogonal elbows!)
    cx0 = M + 20 + cw3 * 0.5
    cx1 = M + 20 + (cw3 + 18) + cw3 * 0.5
    cx2 = M + 20 + 2 * (cw3 + 18) + cw3 * 0.5
    mid56 = l5_y + l5_h + 22
    draw_arrow(draw, [(cx0 - 60, l5_y + l5_h), (cx0 - 60, l5_y + l5_h + 44)], CYAN, label="16-bit Linear EXRs", label_pos=(cx0 - 60, mid56))
    draw_arrow(
        draw,
        [(cx1 - 90, l5_y + l5_h), (cx1 - 90, mid56), (cx0 + 190, mid56), (cx0 + 190, l5_y + l5_h + 44)],
        AMBER, label="exposure.json", label_pos=((cx1 - 90 + cx0 + 190) / 2, mid56),
    )
    draw_arrow(draw, [(cx1 + 70, l5_y + l5_h), (cx1 + 70, l5_y + l5_h + 44)], EMERALD, label="bounce.json + proofs", label_pos=(cx1 + 70, mid56))
    draw_arrow(draw, [(cx2, l5_y + l5_h), (cx2, l5_y + l5_h + 44)], EMERALD, label="metrics.json + PASS/FAIL", label_pos=(cx2, mid56))

    # --- LAYER 6 ---
    l6_y, l6_h = l5_y + l5_h + 46, 250
    draw_layer_band(
        draw, M, l6_y, BW, l6_h,
        "LAYER 6", "Linear OIIO Grading, Visual QA Artifacts, --gate Motion Proof & Spatial Noir Audio",
        EMERALD, EMERALD_BG,
        "Stage 4 & 5 outputs  ·  Feeds 3-Family Blind Judges & Final 60s Film Master",
    )
    cy6 = l6_y + 56
    ch6 = 178
    draw_card(
        draw, M + 20, cy6, cw3, ch6,
        "Linear Filmic Grade & 1:1 DSLR Crops", CYAN,
        ["post/grade.py (250)", "checks/report.py", "checks/crops.py"],
        [
            "8-way parallel OpenImageIO grade + zero-NaN EXR validation",
            "Outputs 10 graded JPGs, exterior/interior contact sheets",
            "Native-grid 1:1 100%-zoom surface crops + photometrics.json",
        ],
        tag="STAGE 4", tag_bg=CYAN_BG, tag_fg=CYAN,
    )
    draw_card(
        draw, M + 20 + (cw3 + 18), cy6, cw3, ch6,
        "--gate 1,800f Motion QA & Manifest Record", EMERALD,
        ["checks/motion.py (102)", "checks/record.py (24)"],
        [
            "Release --gate mode renders 1,800f @ 48 spp + doorway/lookdown",
            "Verifies < 2% temporal flicker & 12 physiological blink dips",
            "Stamps immutable SHA-256 proof + audit status into manifest.json",
        ],
        tag="STAGE 5", tag_bg=EMERALD_BG, tag_fg=EMERALD,
    )
    draw_card(
        draw, M + 20 + 2 * (cw3 + 18), cy6, cw3, ch6,
        "Spatial Film Noir Audio Mastering", VIOLET,
        ["core/timeline.py", "audio/build_noir_audio.py (685)"],
        [
            "Exports exact beats, door swing & footstep frames to JSON",
            "Kokoro ONNX VO (Hungarian Jeney) + 36 CC0/PD HK field tracks",
            "Two-pass ffmpeg EBU R128 master (-16.0 LUFS / -1.5 dBTP)",
        ],
        tag="48kHz STEREO", tag_bg=VIOLET_BG, tag_fg=VIOLET,
    )

    # Footer caption
    draw_text(
        draw, W / 2, H - 24,
        "github.com/sabrehagen/hong-kong-film-noir  ·  Generated deterministically by scripts/generate_diagrams.py",
        font(FONT_MONO_REG, 14), fill=MUTED, anchor="mm",
    )

    save_hi_dpi(img, OUT_DIR / "engineering_pipeline.png")


# ==============================================================================
# DIAGRAM 2: Multi-Model Hill-Climbing, Calibrated Blind Judging & PR Loop
# ==============================================================================
def build_hillclimb_judge_loop() -> None:
    W, H = 2400, 1450
    img, draw = new_canvas(W, H)

    y = draw_header(
        draw,
        W,
        "MULTI-MODEL HILL-CLIMBING & CALIBRATED 3-FAMILY BLIND JUDGING LOOP",
        "Dedicated Builder vs. Strictly Blind Maximum-Tier 3-Family Panel  ·  Dual-Axis ≥ 9.50/10 Gate  ·  Auto-Merged PR per Round",
        [
            ("R8 Calib: -1.06 Vis / -0.86 Tech", CRIMSON_BG, CRIMSON),
            ("Opus-R10: 8.08 / 9.18", AMBER_BG, AMBER),
            ("Release Gate ≥ 9.50", EMERALD_BG, EMERALD),
        ],
    )

    c1x, c1w = 28, 446
    c2x, c2w = 548, 502
    c3x, c3w = 1152, 588
    c4x, c4w = 1848, 508

    def col_head(x: float, w: float, num: str, label: str, accent: str, bg: str) -> None:
        draw.rounded_rectangle([px(x), px(y), px(x + w), px(y + 46)], radius=px(10), fill=PANEL, outline=BORDER, width=px(1.5))
        bw = draw_pill(draw, x + 12, y + 9, num, bg, accent, border=accent, mono=True, size=13, pad_x=10, pad_y=3)
        draw_text(draw, x + 12 + bw + 10, y + 23, label, font(FONT_SANS_BOLD, 17), fill=TEXT, anchor="lm")

    col_head(c1x, c1w, "INPUTS", "Ground Truth & Reviews", CYAN, CYAN_BG)
    col_head(c2x, c2w, "BUILD", "Dedicated Engineer & Gate", AMBER, AMBER_BG)
    col_head(c3x, c3w, "AUDIT", "Strictly Blind 3-Family Judges", CRIMSON, CRIMSON_BG)
    col_head(c4x, c4w, "SHIP", "Dual-Axis Gate & PR Artifact", EMERALD, EMERALD_BG)

    top_y = y + 66

    # --- COL 1: 3 input cards ---
    draw_card(
        draw, c1x, top_y, c1w, 224,
        "Gold Visual References", CYAN,
        ["hk_v2 (6 Ext)", "hk_interior_v1 (4 #408)"],
        [
            "Generated by GPT-6.3-Astra before geometry",
            "Stylistic & wet-optics benchmarks (not cutouts)",
            "Locks Eco-Pavers, Crown Comfort, #408 hall & neon",
        ],
        tag="LOCKED", tag_bg=CYAN_BG, tag_fg=CYAN,
    )
    draw_card(
        draw, c1x, top_y + 248, c1w, 240,
        "Human-Eye & Systemic Audits", AMBER,
        ["24/24 Verified (0 Disagree)", "Blueprints A/B"],
        [
            "Direct human-eye inspection catches CG tells",
            "Expanded into Classes 1-5 whole-scene sweeps",
            "Paired with Astra (high) Photorealism Blueprints",
        ],
        tag="HUMAN LOOP", tag_bg=AMBER_BG, tag_fg=AMBER,
    )
    draw_card(
        draw, c1x, top_y + 512, c1w, 224,
        "Open-Source Ecosystem Scout", VIOLET,
        ["OpenDRT v1.0.0", "Camera Shakify", "CC0 / VDB"],
        [
            "Benchmarks OpenDRT Umbra vs AgX Punchy via OCIO",
            "Audits CC0 Poly Haven, AmbientCG & ASWF VDBs",
            "Replaces bespoke hacks with proven OSS tools",
        ],
        tag="ECOSYSTEM", tag_bg=VIOLET_BG, tag_fg=VIOLET,
    )

    # --- COL 2: Spec -> Builder -> Automated Gate ---
    draw_card(
        draw, c2x, top_y, c2w, 186,
        "1. Unified Round Engineering Spec", CYAN,
        ["Ranked Visual Deficits", "Axis B Fixes"],
        [
            "Synthesizes judge findings, pixel proof & human-eye notes",
            "Prioritizes highest-leverage shader, geometry & lighting fixes",
        ],
        tag="SPEC", tag_bg=CYAN_BG, tag_fg=CYAN,
    )
    draw_card(
        draw, c2x, top_y + 244, c2w, 212,
        "2. Builder: Claude Opus 5.6 (xhigh)", AMBER,
        ["opus_build/{core,modules,render,post,checks}"],
        [
            "Single dedicated builder owns all Python scene code",
            "Clean-sheet modular architecture (beat 12-rd Neon 3-0)",
            "Never grades itself alone; edits verified deterministically",
        ],
        tag="~63% TIME", tag_bg=AMBER_BG, tag_fg=AMBER,
    )
    draw_card(
        draw, c2x, top_y + 514, c2w, 222,
        "3. Automated Gate: final.sh --fast", EMERALD,
        ["10x 1080p @ 128 spp", "1:1 Crops", "82/82 Checks"],
        [
            "~4-6 min on dual RTX 4090s + concurrent 1,800f BVH sweep",
            "Blocks judges on any collision, AO node, driver or NaN EXR",
            "Generates contact sheets, surface_crops_1to1 & rear proof",
        ],
        tag="~4% TIME", tag_bg=EMERALD_BG, tag_fg=EMERALD,
    )

    # Arrows Col 1 -> Col 2 (Spec)
    draw_arrow(draw, [(c1x + c1w, top_y + 82), (c2x, top_y + 82)], CYAN)
    draw_arrow(draw, [(c1x + c1w, top_y + 368), (c1x + c1w + 22, top_y + 368), (c1x + c1w + 22, top_y + 116), (c2x, top_y + 116)], AMBER)
    draw_arrow(draw, [(c1x + c1w, top_y + 624), (c1x + c1w + 36, top_y + 624), (c1x + c1w + 36, top_y + 150), (c2x, top_y + 150)], VIOLET)

    # Arrows inside Col 2
    draw_arrow(draw, [(c2x + c2w / 2, top_y + 186), (c2x + c2w / 2, top_y + 244)], AMBER)
    draw_arrow(draw, [(c2x + c2w / 2, top_y + 456), (c2x + c2w / 2, top_y + 514)], EMERALD)
    # Audit FAIL self-loop (right edge of Col 2 -> Builder)
    draw_arrow(
        draw,
        [(c2x + c2w - 40, top_y + 514), (c2x + c2w - 40, top_y + 456)],
        CRIMSON, dashed=True, label="Audit FAIL → Fix", label_pos=(c2x + c2w - 115, top_y + 485),
    )

    # --- COL 3: Calibration Banner + 3 Blind Top-Tier Judge Cards ---
    draw.rounded_rectangle(
        [px(c3x), px(top_y), px(c3x + c3w), px(top_y + 736)],
        radius=px(13),
        fill=PANEL,
        outline=CRIMSON,
        width=px(1.8),
    )
    draw.rounded_rectangle(
        [px(c3x + 16), px(top_y + 16), px(c3x + c3w - 16), px(top_y + 126)],
        radius=px(10),
        fill=CRIMSON_BG,
        outline=CRIMSON,
        width=px(1.4),
    )
    draw_text(draw, c3x + 28, top_y + 30, "R8 CALIBRATION DISCOVERY: PERMANENT TOP-TIER PANEL", font(FONT_SANS_BOLD, 15), fill=CRIMSON, anchor="la")
    draw_text(draw, c3x + 28, top_y + 58, "Lower tiers inflated R8 by +1.06 Vis / +0.86 Tech (3-0 PASS → 3-0 FAIL).", font(FONT_SANS_REG, 13.2), fill=TEXT, anchor="la")
    draw_text(draw, c3x + 28, top_y + 84, "All 3 families run strictly read-only & blind to siblings at max tier.", font(FONT_SANS_REG, 13.2), fill=SUBTEXT, anchor="la")

    jy = top_y + 146
    jh = 178
    draw_card(
        draw, c3x + 16, jy, c3w - 32, jh,
        "Blind Judge 1: GPT-6.3-Astra (high)", CRIMSON,
        ["10x 1080p Stills", "1:1 Surface Crops", "Source Code"],
        [
            "Strict DSLR-at-100%-zoom photorealism & specular optics critic",
            "R8 Calib: 7.87 / 8.90   →   Opus-R10: 8.15 Vis / 9.25 Tech",
        ],
        tag="FAMILY 1", tag_bg=CRIMSON_BG, tag_fg=CRIMSON, fill=CARD_ALT,
    )
    draw_card(
        draw, c3x + 16, jy + jh + 18, c3w - 32, jh,
        "Blind Judge 2: Claude Opus 5.6 (xhigh)", CRIMSON,
        ["10x 1080p Stills", "proof_seafood_rear", "audit.py"],
        [
            "Deep Blender Cycles shader, provenance & geometry hygiene auditor",
            "R8 Calib: 7.80 / 8.80   →   Opus-R10: 8.10 Vis / 9.20 Tech",
        ],
        tag="FAMILY 2", tag_bg=CRIMSON_BG, tag_fg=CRIMSON, fill=CARD_ALT,
    )
    draw_card(
        draw, c3x + 16, jy + 2 * (jh + 18), c3w - 32, jh,
        "Blind Judge 3: Gemini Neon (XHigh)", CRIMSON,
        ["10x 1080p Stills", "photometrics.json", "manifest.json"],
        [
            "Harsh raw-pixel shadow/chroma verifier & temporal continuity critic",
            "R8 Calib: 7.51 / 8.65   →   Opus-R10: 7.98 Vis / 9.10 Tech",
        ],
        tag="FAMILY 3", tag_bg=CRIMSON_BG, tag_fg=CRIMSON, fill=CARD_ALT,
    )

    # Arrows Col 2 (Auto Gate) -> Col 3 (3 Judges) centered cleanly in 102px gutter
    g23 = (c2x + c2w + c3x) / 2
    draw_arrow(
        draw,
        [(c2x + c2w, top_y + 625), (g23, top_y + 625), (g23, jy + jh + 18 + jh / 2), (c3x, jy + jh + 18 + jh / 2)],
        EMERALD, label="82/82 PASS", label_pos=(g23, top_y + 520),
    )

    # --- COL 4: Dual-Axis Decision Gate -> --gate -> Auto-Merged PR ---
    gx, gy, gw, gh = c4x, top_y, c4w, 226
    draw.rounded_rectangle(
        [px(gx), px(gy), px(gx + gw), px(gy + gh)],
        radius=px(14),
        fill=CARD_ALT,
        outline=AMBER,
        width=px(2.4),
    )
    draw_pill(draw, gx + 18, gy + 16, "DUAL-AXIS RELEASE GATE", AMBER_BG, AMBER, border=AMBER, mono=True, size=14)
    draw_text(draw, gx + 20, gy + 66, "Axis A (DSLR 1:1 Visual)   ≥ 9.50 / 10", font(FONT_SANS_BOLD, 18), fill=TEXT, anchor="la")
    draw_text(draw, gx + 20, gy + 98, "AND  Axis B (Blender Tech) ≥ 9.50 / 10", font(FONT_SANS_BOLD, 18), fill=TEXT, anchor="la")
    draw_text(draw, gx + 20, gy + 138, "Calibrated Top-Tier Progress:", font(FONT_SANS_BOLD, 14), fill=MUTED, anchor="la")
    draw_text(draw, gx + 20, gy + 164, "R8: 7.73/8.78 → R9: 7.93/8.97 → R10: 8.08/9.18", font(FONT_MONO_BOLD, 13), fill=AMBER, anchor="la")
    draw_text(draw, gx + 20, gy + 190, "Every round is archived as a permanent GitHub PR", font(FONT_SANS_REG, 13.5), fill=SUBTEXT, anchor="la")

    # Arrows Col 3 -> Col 4 Decision centered cleanly in 108px gutter
    g34 = (c3x + c3w + c4x) / 2
    draw_arrow(
        draw,
        [(c3x + c3w, jy + jh + 18 + jh / 2), (g34, jy + jh + 18 + jh / 2), (g34, gy + gh / 2), (gx, gy + gh / 2)],
        CRIMSON, label="3-Judge Mean", label_pos=(g34, top_y + 250),
    )

    # PASS Path: Release --gate -> Auto-Merged PR
    draw_card(
        draw, c4x, top_y + 292, c4w, 198,
        "Release Verification: final.sh --gate", EMERALD,
        ["1,800f @ 48 spp", "checks/motion.py", "build_noir_audio.py"],
        [
            "Verifies < 2% temporal flicker & 12 natural blink dips across 60s",
            "Cuts film_motion.mp4, doorway_motion.mp4 & lookdown_motion.mp4",
            "Muxes 1080p film with -16 LUFS spatial Film Noir soundtrack",
        ],
        tag="PASS ≥ 9.50", tag_bg=EMERALD_BG, tag_fg=EMERALD,
    )
    draw_card(
        draw, c4x, top_y + 540, c4w, 196,
        "Auto-Merged GitHub PR Artifact", CYAN,
        ["scripts/create_round_pr.sh", "PR #1 → PR #16+"],
        [
            "Opens public PR under sabrehagen with timings, judge tiers,",
            "calibrated scorecards, recommendations & embedded raw stills",
            "Auto-merges into main & deletes branch for clean linear history",
        ],
        tag="EVERY ROUND", tag_bg=CYAN_BG, tag_fg=CYAN,
    )
    draw_arrow(draw, [(c4x + c4w / 2, gy + gh), (c4x + c4w / 2, top_y + 292)], EMERALD, label="PASS (≥ 9.50)", label_pos=(c4x + c4w / 2 + 86, gy + gh + 32))
    draw_arrow(draw, [(c4x + c4w / 2, top_y + 490), (c4x + c4w / 2, top_y + 540)], CYAN)

    # --- FAIL Feedback Loop sweeping cleanly around the bottom rail back to Unified Spec ---
    loop_y = top_y + 790
    gutter_x = c2x - 20
    draw_arrow(
        draw,
        [
            (gx + gw, gy + 113),
            (W - 20, gy + 113),
            (W - 20, loop_y),
            (gutter_x, loop_y),
            (gutter_x, top_y + 42),
            (c2x, top_y + 42),
        ],
        CRIMSON, width=3.0,
        label="FAIL (< 9.50)  →  Next Round: Synthesize Ranked Visual & Axis B Deficits + Open PR Snapshot",
        label_pos=(W / 2 + 120, loop_y),
        label_bg=CRIMSON_BG,
    )

    # --- Bottom Timing Breakdown Strip (Where Time Goes in a ~145 min --fast Round) ---
    by, bh = loop_y + 46, 178
    draw.rounded_rectangle([px(28), px(by), px(W - 28), px(by + bh)], radius=px(14), fill=PANEL, outline=BORDER, width=px(1.5))
    draw_text(draw, 52, by + 22, "WHERE WALL-CLOCK TIME GOES IN A MODERN --fast ROUND (~135-160 MIN TOTAL)", font(FONT_SANS_BOLD, 18), fill=TEXT, anchor="la")
    draw_text(draw, W - 52, by + 24, "GPU rendering is NOT the bottleneck (~4% of round time)", font(FONT_MONO_BOLD, 14), fill=EMERALD, anchor="ra")

    bar_x, bar_y, bar_w, bar_h = 52, by + 62, W - 104, 48
    segs = [
        (0.63, AMBER, "#0B0F17", "63%  Claude Opus 5.6 (xhigh) Deep Reasoning & ~20-File Edits (~90 min)"),
        (0.20, VIOLET, "#0B0F17", "20%  Internal WIP Tests (~28 min)"),
        (0.13, CRIMSON, TEXT, "13%  3-Judge Blind (~21m)"),
        (0.04, EMERALD, "#0B0F17", "4%"),
    ]
    sx = bar_x
    for idx, (frac, col, fg, txt) in enumerate(segs):
        sw = bar_w * frac
        draw.rounded_rectangle(
            [px(sx + 2), px(bar_y), px(sx + sw - 2), px(bar_y + bar_h)],
            radius=px(8),
            fill=col,
        )
        draw_text(draw, sx + sw / 2, bar_y + bar_h / 2, txt, font(FONT_SANS_BOLD, 14), fill=fg, anchor="mm")
        sx += sw

    # Legend note below bar
    draw_text(
        draw, 52, by + 130,
        "4% = Dual RTX 4090 final.sh --fast (~5 min: build + assemble + 10x 1080p @ 128 spp + OIIO grade + 1,800f BVH audit)   ·   13% = Parallel 3-family top-tier blind panel (governed by Gemini Neon XHigh)",
        font(FONT_SANS_REG, 14.5), fill=SUBTEXT, anchor="la",
    )

    draw_text(
        draw, W / 2, H - 24,
        "github.com/sabrehagen/hong-kong-film-noir  ·  Generated deterministically by scripts/generate_diagrams.py",
        font(FONT_MONO_REG, 14), fill=MUTED, anchor="mm",
    )

    save_hi_dpi(img, OUT_DIR / "hillclimb_judge_loop.png")


# ==============================================================================
# DIAGRAM 3: Incremental AST-Closure Provenance & Selective Rebuild Matrix
# ==============================================================================
def build_ast_incremental_cache() -> None:
    W, H = 2400, 960
    img, draw = new_canvas(W, H)

    y = draw_header(
        draw,
        W,
        "INCREMENTAL AST-CLOSURE PROVENANCE & SELECTIVE REBUILD MATRIX",
        "Why Linked .blend Libraries + core/manifest.py AST Import-Closure Deliver 18x Faster Look-Dev Iteration",
        [
            ("ast.parse() Closure", VIOLET_BG, VIOLET),
            ("0 Stale Caches", EMERALD_BG, EMERALD),
            ("6 Parallel Workers", CYAN_BG, CYAN),
        ],
    )

    # 4 horizontal rows showing Edit -> Rebuilt Stages -> Skipped Stages -> Typical Time
    M = 28
    row_h = 158
    gap = 20
    rows = [
        (
            "SCENARIO 1: Grading / Exposure Tweak",
            ["post/grade.py", "post/exposure.json"],
            ["Filmic tone curve, exposure schedule, or blink dip tweak"],
            EMERALD, EMERALD_BG,
            "Re-grades cached 16-bit EXRs only (8-way OIIO)",
            "Skips Stage 0 art, ALL 13 .blend libraries, master.blend & Cycles GPU rays",
            "~3 sec",
        ),
        (
            "SCENARIO 2: Shader or 2D Artwork Edit",
            ["core/mats.py", "core/art.py", "core/art_home.py"],
            ["PBR roughness/wet film, neon paint, or #408 wallpaper"],
            CYAN, CYAN_BG,
            "Rebuilds lib_materials.blend + master.blend → GPU render",
            "Skips ALL 12 geometry mod_*.blend builds (AST closure stops at core/mats.py!)",
            "~18 sec + render",
        ),
        (
            "SCENARIO 3: Single Scene Module Edit",
            ["modules/interior.py", "modules/taxi.py"],
            ["Geometry, subdiv mesh, or prop edits in one module"],
            AMBER, AMBER_BG,
            "Rebuilds ONLY dirty mod_*.blend (+ AST importers) + master",
            "Skips all unaffected scene modules & unchanged EXR stamps",
            "~35 sec + render",
        ),
        (
            "SCENARIO 4: Shared Contract Edit",
            ["core/world.py", "core/geo.py", "core/kit.py"],
            ["Street layout, mesh kernel, or shared street-kit change"],
            CRIMSON, CRIMSON_BG,
            "SHARED_SRC invalidates all 12 mod_*.blend in parallel (6 workers)",
            "Full deterministic clean rebuild + 10x 1080p stills + 1,800f BVH audit",
            "~4-6 min (--fast)",
        ),
    ]

    c1x, c1w = M, 540
    c2x, c2w = M + 590, 700
    c3x, c3w = M + 1340, 740
    c4x, c4w = M + 2110, W - M - (M + 2110)

    # Column labels
    for x, w, title in [
        (c1x, c1w, "1. DEVELOPER / BUILDER EDIT"),
        (c2x, c2w, "2. WHAT core/manifest.py REBUILDS"),
        (c3x, c3w, "3. WHAT IS AUTOMATICALLY SKIPPED (PROVEN FRESH)"),
        (c4x, c4w, "4. TURNAROUND"),
    ]:
        draw_text(draw, x + 8, y + 10, title, font(FONT_MONO_BOLD, 14), fill=MUTED, anchor="la")

    ry = y + 38
    for title, files, sub_b, acc, acc_bg, rebuilt, skipped, dur in rows:
        # Row container
        draw.rounded_rectangle([px(M), px(ry), px(W - M), px(ry + row_h)], radius=px(12), fill=PANEL, outline=BORDER, width=px(1.5))
        draw.rounded_rectangle([px(M), px(ry + 12), px(M + 6), px(ry + row_h - 12)], radius=px(3), fill=acc)

        # Col 1: Edit card
        draw_card(draw, c1x + 16, ry + 14, c1w - 24, row_h - 28, title, acc, files, sub_b, fill=CARD)

        # Arrow 1 -> 2
        draw_arrow(draw, [(c1x + c1w - 4, ry + row_h / 2), (c2x, ry + row_h / 2)], acc)

        # Col 2: Rebuilt box
        draw.rounded_rectangle([px(c2x), px(ry + 18), px(c2x + c2w), px(ry + row_h - 18)], radius=px(10), fill=CARD_ALT, outline=acc, width=px(1.5))
        draw_pill(draw, c2x + 16, ry + 30, "EXECUTED", acc_bg, acc, border=acc, mono=True, size=12, pad_x=10, pad_y=3)
        for idx, ln in enumerate(wrap_lines(draw, rebuilt, font(FONT_SANS_BOLD, 16), c2w - 32)):
            draw_text(draw, c2x + 16, ry + 68 + idx * 24, ln, font(FONT_SANS_BOLD, 16), fill=TEXT, anchor="la")

        # Arrow 2 -> 3
        draw_arrow(draw, [(c2x + c2w, ry + row_h / 2), (c3x, ry + row_h / 2)], MUTED, dashed=True)

        # Col 3: Skipped box
        draw.rounded_rectangle([px(c3x), px(ry + 18), px(c3x + c3w), px(ry + row_h - 18)], radius=px(10), fill="#0F1624", outline=BORDER_SUB, width=px(1.4))
        draw_pill(draw, c3x + 16, ry + 30, "CACHED / SKIPPED", SLATE_PILL, SUBTEXT, mono=True, size=12, pad_x=10, pad_y=3)
        for idx, ln in enumerate(wrap_lines(draw, skipped, font(FONT_SANS_REG, 15.5), c3w - 32)):
            draw_text(draw, c3x + 16, ry + 68 + idx * 24, ln, font(FONT_SANS_REG, 15.5), fill=SUBTEXT, anchor="la")

        # Col 4: Duration badge
        draw.rounded_rectangle([px(c4x), px(ry + 34), px(W - M - 14), px(ry + row_h - 34)], radius=px(12), fill=acc_bg, outline=acc, width=px(1.8))
        draw_text(draw, (c4x + W - M - 14) / 2, ry + row_h / 2, dur, font(FONT_MONO_BOLD, 18), fill=acc, anchor="mm")

        ry += row_h + gap

    draw_text(
        draw, W / 2, H - 24,
        "github.com/sabrehagen/hong-kong-film-noir  ·  Generated deterministically by scripts/generate_diagrams.py",
        font(FONT_MONO_REG, 14), fill=MUTED, anchor="mm",
    )

    save_hi_dpi(img, OUT_DIR / "ast_cache_matrix.png")


if __name__ == "__main__":
    build_engineering_pipeline()
    build_hillclimb_judge_loop()
    build_ast_incremental_cache()
