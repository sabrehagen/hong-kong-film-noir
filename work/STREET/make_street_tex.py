"""Generate photorealistic 2048px Hong Kong Kowloon STREET textures into assets/tex/:
1. hk_ecopaver_{albedo,rough,bump}.png      — coarse speckled cool charcoal granite 200x100mm HK Eco-Paver blocks (1.6m x 1.6m)
2. hk_tactile_{albedo,rough,bump}.png       — gritty weathered mustard-yellow tactile tiles w/ muddy dome AO rings & chipped edges
3. hk_curb_stripe_v2_{diff,rough,bump}.png  — 45-deg diagonal chipped yellow/black hazard stripes over crumbled rough grey concrete
4. hk_drain_dsd_{albedo,rough,bump}.png     — dark wet rusted sand-cast iron nameplate w/ raised embossed '渠務署 DSD' lettering
5. hk_drain_leaf_{0,1,2}.png + _bump.png    — glossy dark wet curled olive & chestnut fallen leaves (RGBA + bump)
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX_DIR = os.path.join(ROOT, "assets", "tex")
os.makedirs(TEX_DIR, exist_ok=True)

FONT_SANS_HK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
HK_INDEX = 4  # Noto Sans CJK HK (Traditional Hong Kong forms)


def _load_font(path, size, index=HK_INDEX):
    try:
        return ImageFont.truetype(path, size, index=index)
    except Exception:
        return ImageFont.truetype(path, size, index=0)


def _fbm_tileable(h, w, freqs=(2, 4, 8, 16, 32, 64), seed=42, persistence=0.52):
    """Seamlessly tileable multi-octave value noise (periodic in X and Y)."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    yy = np.linspace(0, 1, h, endpoint=False, dtype=np.float32)
    xx = np.linspace(0, 1, w, endpoint=False, dtype=np.float32)
    for f in freqs:
        fh = max(2, int(round(f * (h / float(max(h, w))))))
        fw = max(2, int(round(f * (w / float(max(h, w))))))
        g = rng.random((fh, fw), dtype=np.float32)
        gy = yy * fh
        gx = xx * fw
        y0 = np.floor(gy).astype(np.int32) % fh
        x0 = np.floor(gx).astype(np.int32) % fw
        y1 = (y0 + 1) % fh
        x1 = (x0 + 1) % fw
        ty = (gy - np.floor(gy))[:, None]
        tx = (gx - np.floor(gx))[None, :]
        sy = ty * ty * (3.0 - 2.0 * ty)
        sx = tx * tx * (3.0 - 2.0 * tx)
        v00 = g[y0[:, None], x0[None, :]]
        v10 = g[y0[:, None], x1[None, :]]
        v01 = g[y1[:, None], x0[None, :]]
        v11 = g[y1[:, None], x1[None, :]]
        interp = (v00 * (1 - sx) + v10 * sx) * (1 - sy) + (v01 * (1 - sx) + v11 * sx) * sy
        acc += interp * amp
        norm += amp
        amp *= persistence
    return acc / norm


def _concrete_substrate(H, W, seed_base=500):
    """Coarse, heavily pitted, crumbling neutral weathered Hong Kong grey concrete substrate.
    Zero green/red color contamination — authentic wet grey aggregate concrete!
    Returns (rgb [H,W,3] float32, height [H,W] float32, n_macro, n_med, n_fine, grit).
    """
    n_macro = _fbm_tileable(H, W, freqs=(4, 8, 16), seed=seed_base + 1)
    n_med = _fbm_tileable(H, W, freqs=(16, 32, 64), seed=seed_base + 2)
    n_fine = _fbm_tileable(H, W, freqs=(64, 128, 256), seed=seed_base + 3)
    rng = np.random.default_rng(seed_base + 4)

    # Coarse crushed-stone mineral grit & sand/pebble flecks
    grit = rng.normal(0.0, 0.135, (H, W)).astype(np.float32)
    speck_light = (rng.random((H, W)).astype(np.float32) > 0.905).astype(np.float32) * rng.uniform(0.08, 0.22, (H, W)).astype(np.float32)
    speck_dark = (rng.random((H, W)).astype(np.float32) > 0.895).astype(np.float32) * rng.uniform(0.06, 0.17, (H, W)).astype(np.float32)

    # Heavy concrete pitting / spalling cavities
    pits = np.clip((0.33 - n_fine) * 4.2, 0.0, 1.0) * np.clip((0.52 - n_med) * 3.0, 0.0, 1.0)

    # Raw chipped weathered grey concrete (~0.24..0.46 sRGB — clearly readable grey concrete!)
    base_v = 0.28 + 0.13 * n_macro + 0.08 * (n_med - 0.5) + 0.07 * (n_fine - 0.5)
    base_v = np.clip(base_v * (1.0 + grit) + speck_light - speck_dark - 0.14 * pits, 0.04, 0.68)

    rgb = np.zeros((H, W, 3), dtype=np.float32)
    rgb[..., 0] = base_v * 1.01
    rgb[..., 1] = base_v * 0.99
    rgb[..., 2] = base_v * 0.94

    # High-relief concrete pitting & crushed aggregate height
    height = np.clip(
        0.54 + 0.18 * (n_med - 0.5) + 0.28 * (n_fine - 0.5) + 0.18 * grit + 0.22 * speck_light - 0.44 * pits,
        0.0, 1.0,
    )
    return rgb, height, n_macro, n_med, n_fine, grit


def make_hk_curb_stripe_v2():
    """2048x512 authentic 45-deg DIAGONAL chipped yellow-and-black hazard stripes over rough,
    heavily pitted, crumbling grey concrete (1:1 metric aspect ratio: 1.28m x 0.32m)!
    - Exact 45-degree diagonal `/` stripes running across top face & chamfer (4 pairs = 0.32m pitch).
    - ~34% flaked/crumbled paint along edges, bullnose & spalled chunks exposing raw grey concrete.
    - Dark rain grime along the bottom gutter seam and ZERO green/red diffuse tint!
    """
    W, H = 2048, 512
    conc_rgb, conc_h, n_macro, n_med, n_fine, grit = _concrete_substrate(H, W, seed_base=520)

    yy = np.linspace(0, 1, H, endpoint=False, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, W, endpoint=False, dtype=np.float32)[None, :]

    # Metric coordinates (1.28m along X, 0.32m along curb profile V = 1 - yy):
    # v=0 (yy=1) is sidewalk edge (y=4.50), v=0.56 (yy=0.44) is bullnose (y=4.68), v=1 (yy=0) is gutter bottom.
    # Going from sidewalk (v=0) toward road (v=0.56), `/` diagonal shifts +X by +dV -> (x_m - v_m) = const!
    x_m = xx * 1.28
    v_m = (1.0 - yy) * 0.32
    stripe_period = 0.32  # 16cm yellow + 16cm black, exact 4 cycles in 1.28m -> 100% seamless wrap!

    # Rough hand-painted roller edge wobble over coarse concrete
    edge_wobble = (n_med - 0.5) * 0.018 + (n_fine - 0.5) * 0.010 + grit * 0.004
    diag_coord = (x_m - v_m + edge_wobble) / stripe_period
    phase = np.mod(diag_coord, 1.0)
    # 52% yellow / 48% black diagonal bands with crisp concrete-textured edge
    is_yellow = np.clip((0.52 - phase) / 0.018, 0.0, 1.0) * np.clip(phase / 0.018, 0.0, 1.0)

    # Heavy organic chipping & crumbling along bullnose (yy ~ 0.38..0.58), back sidewalk edge (yy ~ 0.86..1.0),
    # and large spalled concrete chunks (like left end of curb next to storm drain in 02_hk_v2_pavement_shoes.png!)
    n_chip1 = _fbm_tileable(H, W, freqs=(4, 8, 16, 32), seed=531, persistence=0.58)
    n_chip2 = _fbm_tileable(H, W, freqs=(32, 64, 128, 256), seed=532, persistence=0.62)

    bullnose_wear = 0.28 * np.exp(-((yy - 0.48) / 0.13) ** 2) * (0.40 + 1.35 * n_macro)
    back_edge_wear = 0.24 * np.exp(-((yy - 0.93) / 0.09) ** 2) * (0.45 + 1.15 * n_med)
    gutter_wear = 0.26 * np.exp(-((yy - 0.08) / 0.11) ** 2) * (0.50 + 1.10 * n_med)
    pit_wear = np.clip((0.48 - conc_h) * 0.85, 0.0, 0.30)

    chip_field = (
        0.36 * n_chip1 + 0.36 * n_chip2 + 0.28 * n_fine
        - bullnose_wear - back_edge_wear - gutter_wear - pit_wear + 0.09 * grit
    )

    margin = np.broadcast_to(
        np.clip((yy - 0.02) / 0.03, 0, 1) * np.clip((0.97 - yy) / 0.03, 0, 1),
        (H, W),
    )
    valid_vals = chip_field[margin > 0.5]
    thresh = float(np.percentile(valid_vals, 34.0))  # ~34% heavily flaked/crumbled bare concrete!
    paint_bin = ((chip_field > thresh) & (margin > 0.5)).astype(np.float32)

    pm_img = Image.fromarray((paint_bin * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
    paint_f = np.clip((np.asarray(pm_img, dtype=np.float32) / 255.0 - 0.42) * 5.5, 0.0, 1.0)

    flaked_pct = 100.0 * float(np.mean(1.0 - paint_f[margin > 0.5]))
    print(f"  Curb 45-deg stripe v2 flaked paint area: {flaked_pct:.1f}%")

    # Authentic gritty weathered HK mustard-yellow curb paint (concrete grit poking through, harmonizes w/ #A68B38 tactile!)
    grime = (0.60 + 0.44 * n_med) * (0.84 + 0.30 * n_fine) * (1.0 + 0.36 * grit)
    yel = np.stack([
        np.clip(0.73 * grime, 0.05, 0.90),
        np.clip(0.57 * grime, 0.04, 0.74),
        np.clip(0.145 * grime, 0.015, 0.28),
    ], axis=-1)

    # Strictly neutral weathered charcoal-black curb paint (ZERO green/red diffuse tint!)
    bv = np.clip((0.055 + 0.045 * n_med + 0.025 * n_fine) * (1.0 + 0.42 * grit), 0.015, 0.18)
    blk = np.stack([bv, bv, bv], axis=-1)

    stripe_rgb = blk * (1.0 - is_yellow[..., None]) + yel * is_yellow[..., None]

    # Crumbling dark cracks/crevices where paint meets exposed concrete chunks
    paint_dil = np.asarray(
        Image.fromarray((paint_f * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)),
        dtype=np.float32,
    ) / 255.0
    chip_rim = np.clip(paint_dil - paint_f, 0.0, 1.0)

    # Dark rain grime along the bottom gutter seam (yy < 0.32) & faint dark grime along sidewalk seam (yy > 0.90)
    gutter_grime = 1.0 - 0.62 * np.clip((0.32 - yy) / 0.32, 0.0, 1.0) * (0.65 + 0.35 * n_med)
    sidewalk_grime = 1.0 - 0.38 * np.clip((yy - 0.88) / 0.12, 0.0, 1.0)

    rgb = (conc_rgb * (1.0 - paint_f[..., None]) + stripe_rgb * paint_f[..., None])
    rgb *= (1.0 - 0.35 * chip_rim[..., None])
    rgb *= (gutter_grime * sidewalk_grime)[..., None]

    # Roughness: drenched wet storm curb — wet painted stripes 0.16..0.30, rough wet exposed concrete 0.28..0.46
    rough = (0.28 + 0.18 * n_fine + 0.08 * np.abs(grit)) * (1.0 - paint_f) + (0.16 + 0.14 * n_med) * paint_f
    rough *= (0.76 + 0.24 * np.clip(yy / 0.35, 0.0, 1.0))
    rough = np.clip(rough, 0.14, 0.56)

    # Bump: heavy coarse pitted concrete everywhere + crisp paint-film thickness step (+0.18) & recessed spall!
    spall_drop = (1.0 - paint_f) * np.clip((0.52 - conc_h), 0.0, 0.5) * 0.45
    bump = np.clip(conc_h * 0.76 + 0.18 * paint_f - spall_drop - 0.15 * chip_rim, 0.0, 1.0)

    Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_curb_stripe_v2_diff.png"))
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_curb_stripe_v2_rough.png"))
    Image.fromarray(np.clip(bump * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_curb_stripe_v2_bump.png"))
    print("  Saved hk_curb_stripe_v2_{diff,rough,bump}.png (45-deg diagonal hazard stripes)")


def make_hk_drain_dsd():
    """2048x512 dark wet rusted sand-cast iron nameplate with RAISED 3D EMBOSSED '渠務署 DSD' lettering
    + raised cast perimeter border lip!
    Also used directly by work/STREET/build.py to geometrically emboss the 3D cast-iron nameplate mesh!
    Saves: hk_drain_dsd_albedo.png, hk_drain_dsd_rough.png, hk_drain_dsd_bump.png
    """
    W, H = 2048, 512
    n_macro = _fbm_tileable(H, W, freqs=(4, 8, 16), seed=611)
    n_med = _fbm_tileable(H, W, freqs=(16, 32, 64), seed=612)
    n_fine = _fbm_tileable(H, W, freqs=(64, 128, 256), seed=613)
    rng = np.random.default_rng(614)
    sand_pit = rng.normal(0.0, 0.08, (H, W)).astype(np.float32)

    # 1) Create raised embossed mask: outer cast border lip + bold Traditional HK '渠務署 DSD' lettering!
    mask_img = Image.new("L", (W, H), 0)
    mdraw = ImageDraw.Draw(mask_img)

    # Raised rectangular cast-iron inner bezel lip (matching 02_hk_v2_pavement_shoes.png!)
    pad_x, pad_y, bw = 44, 32, 28
    mdraw.rectangle([pad_x, pad_y, W - pad_x, H - pad_y], outline=255, width=bw)

    font_zh = _load_font(FONT_SANS_HK, 224)
    font_en = _load_font(FONT_SANS_HK, 204)
    text_zh = "渠務署"
    text_en = "DSD"

    # Measure each CJK character with explicit inter-character tracking so intricate strokes of '渠務署'
    # stay razor-sharp and never crowd or blur together!
    zh_track = 22
    zh_bbs = [mdraw.textbbox((0, 0), ch, font=font_zh) for ch in text_zh]
    zh_ws = [bb[2] - bb[0] for bb in zh_bbs]
    w_zh = sum(zh_ws) + zh_track * (len(text_zh) - 1)
    bb_en = mdraw.textbbox((0, 0), text_en, font=font_en)
    w_en = bb_en[2] - bb_en[0]
    gap = 104
    tot_w = w_zh + gap + w_en
    # Keep the leftmost strokes inside the frame on the foreshortened grate.
    sx = int(W * 0.59) - tot_w // 2
    sx = min(sx, W - pad_x - bw - 48 - tot_w)
    cy = H // 2

    cur_x = sx
    for ch, bb, cw in zip(text_zh, zh_bbs, zh_ws):
        # stroke_width=1 on NotoSansCJK-Bold keeps internal counters wide open and super legible!
        mdraw.text((cur_x - bb[0], cy - (bb[1] + bb[3]) // 2), ch, font=font_zh, fill=255, stroke_width=1, stroke_fill=255)
        cur_x += cw + zh_track
    mdraw.text((sx + w_zh + gap - bb_en[0], cy - (bb_en[1] + bb_en[3]) // 2), text_en, font=font_en, fill=255, stroke_width=2, stroke_fill=255)

    # Crisp sand-cast beveled relief profile (tighter blur preserves delicate CJK strokes in '渠務署'!)
    raw_m = np.asarray(mask_img, dtype=np.float32) / 255.0
    bev_tight = np.asarray(mask_img.filter(ImageFilter.GaussianBlur(1.8)), dtype=np.float32) / 255.0
    bev_wide = np.asarray(mask_img.filter(ImageFilter.GaussianBlur(5.5)), dtype=np.float32) / 255.0
    emboss_h = np.clip(0.68 * raw_m + 0.32 * np.clip(bev_tight * 1.40, 0.0, 1.0), 0.0, 1.0)
    # Tight pitch-dark soot/oxide AO fillet hugging the base of every raised iron letter & border!
    crevice_ao = np.clip(bev_wide * 1.55 - emboss_h * 1.25, 0.0, 1.0)

    # 2) Dark wet corroded CHARCOAL cast iron (neutral dark iron — ZERO copper/orange wash!)
    rust_m = np.clip((n_macro * 0.50 + n_med * 0.50 - 0.42) * 2.0, 0.0, 1.0)
    iron_pits = np.clip((0.40 - n_fine) * 3.8, 0.0, 1.0) * (0.45 + 0.55 * rust_m)
    rust_speck = np.clip((n_fine * 0.55 + (0.5 - sand_pit) * 0.45 - 0.56) * 2.8, 0.0, 1.0) * rust_m
    # Millimetre-scale corrosion continues across the raised cast lettering.
    cavities = np.clip((.415 - n_fine - .65 * sand_pit) * 8., 0., 1.) * (.5 + .5 * rust_m)
    rust_pop = np.maximum(cavities, np.maximum(iron_pits, rust_speck))

    # Deep dark corroded charcoal cast-iron plate background (sRGB ~0.22..0.26 -> linear ~0.042..0.055!)
    bg_rgb = np.zeros((H, W, 3), dtype=np.float32)
    bg_rgb[..., 0] = 0.242 + 0.016 * (n_fine - 0.5) + 0.008 * rust_m
    bg_rgb[..., 1] = 0.236 + 0.015 * (n_fine - 0.5) + 0.004 * rust_m
    bg_rgb[..., 2] = 0.228 + 0.014 * (n_fine - 0.5)
    bg_rgb = np.clip(bg_rgb * (1.0 + 0.65 * sand_pit[..., None]), 0.10, 0.30)

    # Very subtle dark corroded iron-oxide strictly inside deep pits (never copper/orange!)
    rust_col = np.zeros((H, W, 3), dtype=np.float32)
    rust_col[..., 0] = np.clip(0.18 + 0.03 * n_med, 0.09, 0.22)
    rust_col[..., 1] = np.clip(0.14 + 0.02 * n_med, 0.07, 0.17)
    rust_col[..., 2] = np.clip(0.11 + 0.02 * n_fine, 0.05, 0.14)
    bg_rgb = bg_rgb * (1.0 - 0.32 * rust_pop[..., None]) + rust_col * (0.32 * rust_pop[..., None])

    # Raised embossed '渠務署 DSD' & border top faces: dark wet worn cast-iron (sRGB ~0.30..0.34 -> linear ~0.075..0.092, NEVER bright silver!)
    top_v = np.clip((0.315 + 0.038 * n_med + 0.032 * (n_fine - 0.5)) * (1.0 + 0.28 * sand_pit), 0.24, 0.38)
    top_rgb = np.stack([top_v * 1.00, top_v * 0.985, top_v * 0.96], axis=-1)
    top_rgb = top_rgb * (1.0 - 0.38 * rust_pop[..., None]) + rust_col * (0.38 * rust_pop[..., None])

    rgb = bg_rgb * (1.0 - emboss_h[..., None]) + top_rgb * emboss_h[..., None]
    # Pitch-dark soot crevice fillet hugging every raised letter stroke for crisp readability!
    crevice_dark = np.array([0.040, 0.038, 0.036], dtype=np.float32)
    rgb = rgb * (1.0 - 0.80 * crevice_ao[..., None]) + crevice_dark[None, None, :] * (0.25 * crevice_ao[..., None])
    rgb = np.clip(rgb * (1.0 - .48 * cavities[..., None]), 0.03, 0.38)

    # 3) Roughness: corroded dark cast iron (0.48..0.64 pits vs 0.24..0.34 crisp specular raised letter tops!)
    rough_bg = 0.52 + 0.09 * n_fine + 0.07 * rust_pop + 0.06 * crevice_ao
    rough_top = 0.24 + 0.08 * n_med + 0.32 * cavities
    rough = rough_bg * (1.0 - emboss_h) + rough_top * emboss_h
    rough = np.clip(rough, 0.22, 0.68)

    # 4) Height / Bump map: sand-cast iron micro-pitting + super-crisp raised embossed lettering (+0.78!)
    bump = np.clip(
        0.16 + 0.78 * emboss_h + 0.09 * (n_fine - 0.5) + 0.16 * sand_pit - 0.16 * cavities - 0.11 * iron_pits - 0.06 * crevice_ao,
        0.0, 1.0,
    )

    Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_drain_dsd_albedo.png"))
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_drain_dsd_rough.png"))
    Image.fromarray(np.clip(bump * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_drain_dsd_bump.png"))
    print("  Saved hk_drain_dsd_{albedo,rough,bump}.png (heavy dark oxidized cast-iron '渠務署 DSD')")


def make_hk_tactile():
    """2048x2048 gritty weathered WET MUSTARD-OCHRE concrete HK tactile tile PBR maps (1 tile = 210x210mm, 3x3 domes):
    - Rain-darkened (~30% darker) worn dirty wet mustard-ochre concrete (ZERO bright neon yellow or burnt orange!).
    - Organic dark rainwater grime pooling around blister roots & chipped edges (irregular noise-broken silt, NOT stamped rings!).
    - Realistic wet concrete micro-pitting, chipped/crumbled edges & wet rain sheen.
    Saves: hk_tactile_albedo.png, hk_tactile_rough.png, hk_tactile_bump.png
    """
    S = 2048
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    # Blender UV: u = xx/S (0..1 left->right), v = 1 - yy/S (0=back edge meeting eco-pavers y=4.27, 1=front edge meeting curb y=4.48)
    u = xx / S
    v = 1.0 - (yy / S)

    n_macro = _fbm_tileable(S, S, freqs=(2, 4, 8), seed=901)
    n_med = _fbm_tileable(S, S, freqs=(8, 16, 32), seed=902)
    n_fine = _fbm_tileable(S, S, freqs=(32, 64, 128, 256), seed=903, persistence=0.58)
    n_micro = _fbm_tileable(S, S, freqs=(128, 256, 512), seed=904, persistence=0.62)
    rng = np.random.default_rng(202609)

    # Irregular rainwater silt in pits + organic dark grime pooling around the 3x3 blister roots!
    crevice_dirt = np.clip((.435 - n_fine)*6.8, 0., 1.) * np.clip((.55 - n_med)*3.8, 0., 1.)
    root_grime = np.zeros((S, S), dtype=np.float32)
    for bj in range(3):
        cy_b = (bj + 0.5) / 3.0
        for bi in range(3):
            cx_b = (bi + 0.5) / 3.0
            r_b = np.hypot(u - cx_b, v - cy_b) + (n_fine - 0.5) * 0.022 + (n_micro - 0.5) * 0.012
            # Soft rainwater silt halo right around blister base skirt (r ~ 0.072..0.125 in tile UV), broken by noise!
            ring_g = np.exp(-((r_b - 0.088) / 0.026) ** 2) * np.clip(0.35 + 1.15 * (0.62 - n_fine), 0.0, 1.0)
            root_grime = np.maximum(root_grime, ring_g)
    crevice_dirt = np.clip(np.maximum(crevice_dirt, root_grime * 0.78), 0.0, 1.0)

    # Heavy pitted wet concrete mineral aggregate grit & spall cavities
    grit = rng.normal(0.0, 0.125, (S, S)).astype(np.float32)
    speck_dark = (rng.random((S, S)).astype(np.float32) > 0.845).astype(np.float32) * rng.uniform(0.06, 0.18, (S, S)).astype(np.float32)
    speck_light = (rng.random((S, S)).astype(np.float32) > 0.920).astype(np.float32) * rng.uniform(0.03, 0.11, (S, S)).astype(np.float32)
    pits = np.clip((0.40 - n_micro) * 4.2, 0.0, 1.0) * np.clip((0.55 - n_fine) * 2.8, 0.0, 1.0)

    # Darkened (~30% linear drop) worn dirty wet MUSTARD-OCHRE concrete (sRGB ~0.55, 0.44, 0.165)
    mod = (0.86 + 0.24 * n_macro + 0.18 * (n_med - 0.5) + 0.14 * (n_fine - 0.5)) * (1.0 + grit)
    rgb = np.zeros((S, S, 3), dtype=np.float32)
    rgb[..., 0] = np.clip(0.548 * mod + speck_light - speck_dark - 0.12 * pits, 0.05, 0.68)
    rgb[..., 1] = np.clip(0.446 * mod + speck_light * 0.88 - speck_dark * 0.92 - 0.10 * pits, 0.04, 0.56)
    rgb[..., 2] = np.clip(0.168 * mod + speck_light * 0.65 - speck_dark * 0.58 - 0.05 * pits, 0.02, 0.28)

    mud_col = np.array([0.095, 0.078, 0.038], dtype=np.float32)
    rgb = rgb * (1.0 - 0.62 * crevice_dirt[..., None]) + mud_col[None, None, :] * (0.62 * crevice_dirt[..., None])

    # Uneven organic chipped/worn mortar border + dark rainwater grime along chipped edges
    d_edge = np.minimum(np.minimum(u, 1.0 - u), np.minimum(v, 1.0 - v))
    edge_wob = (n_med - 0.5) * 0.022 + (n_fine - 0.5) * 0.014 + (n_micro - 0.5) * 0.007
    d_edge_wob = d_edge + edge_wob
    seam_m = np.clip((0.020 - d_edge_wob) / 0.015, 0.0, 1.0) * (0.48 + 0.52 * n_fine)
    # Dark wet weathered concrete-mortar grime along chipped edges
    seam_col = np.stack([
        0.13 + 0.06 * n_fine,
        0.12 + 0.05 * n_fine,
        0.09 + 0.04 * n_fine,
    ], axis=-1)
    rgb = rgb * (1.0 - 0.68 * seam_m[..., None]) + seam_col * (0.68 * seam_m[..., None])

    # Broken edges and open pores large enough to survive mip filtering.
    pores = np.clip((.38 - n_fine) * 7., 0., 1.) * np.clip((.61 - n_micro) * 5., 0., 1.)
    spall = np.clip((.043 - d_edge_wob) * 36., 0., 1.) * np.clip((.45 - n_med) * 9., 0., 1.)
    rgb *= 1. - (.43 * pores + .36 * spall)[..., None]
    # Damp porous concrete below the surface film.
    rough = (
        0.29 + 0.21 * (n_fine - 0.5) + 0.06 * np.abs(grit) + 0.17 * pores + 0.09 * pits
        - 0.06 * crevice_dirt
    )
    rough = rough * (1.0 - seam_m) + (0.16 + 0.10 * n_micro) * seam_m
    rough = np.clip(rough, 0.12, 0.40)

    # Bump: heavy pitted concrete micro-bump + organic uneven chipped border drop!
    bump = np.clip(
        0.58 + 0.18 * (n_fine - 0.5) + 0.18 * (n_micro - 0.5) + 0.15 * grit + 0.12 * speck_light
        - 0.34 * pits - 0.30 * seam_m - 0.28 * pores - 0.35 * spall,
        0.0, 1.0,
    )

    Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_tactile_albedo.png"))
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_tactile_rough.png"))
    Image.fromarray(np.clip(bump * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_tactile_bump.png"))
    print("  Saved hk_tactile_{albedo,rough,bump}.png (darkened grimy wet mustard-ochre 3x3 tactile concrete)")


def make_hk_drain_leaves():
    """Generate 3 glossy, dark wet curled olive & chestnut/mahogany fallen leaves (RGBA + bump).
    Matches 02_hk_v2_pavement_shoes.png: realistic dark wet olive-green, deep mahogany-brown,
    and dark bronze-olive curled autumn leaves with crisp pinnate veins (ZERO bright orange!).
    Saves: hk_drain_leaf_{0,1,2}.png + hk_drain_leaf_{0,1,2}_bump.png
    """
    S = 512
    variants = [
        # (name, c_base, c_edge, c_vein, width_k, curve_amp, tip_skew, seed)
        ("hk_drain_leaf_0", (64, 38, 17), (30, 18, 8), (82, 52, 24), 0.32,  0.072,  0.04, 101),  # damp dark chestnut brown
        ("hk_drain_leaf_1", (56, 62, 24), (28, 32, 12), (76, 82, 34), 0.30, -0.062, -0.03, 202),  # damp dark olive green
        ("hk_drain_leaf_2", (48, 38, 18), (22, 18, 9), (68, 54, 25), 0.31,  0.055, -0.04, 303),  # damp dark bronze-umber
    ]
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u = (xx / (S - 1)) * 2.0 - 1.0
    v = yy / (S - 1)

    for name, c_base, c_edge, c_vein, width_k, curve_amp, tip_skew, seed in variants:
        n1 = _fbm_tileable(S, S, freqs=(4, 8, 16, 32), seed=seed)
        n2 = _fbm_tileable(S, S, freqs=(16, 32, 64, 128), seed=seed + 17)

        mid_x = curve_amp * np.sin(v * np.pi * 1.25) + tip_skew * ((1.0 - v) ** 2)
        t = np.clip((v - 0.06) / 0.79, 0.0, 1.0)
        side_asym = np.where(u >= mid_x, 1.04, 0.94)
        blade_env = width_k * (np.maximum(0.0, np.sin(np.pi * (t ** 0.85))) ** 1.05) * (1.0 + 0.14 * np.sin(t * np.pi * 1.6))
        serrate = 1.0 + 0.026 * np.sin(t * 58.0 + 1.2 * n1) + 0.050 * (n1 - 0.5)
        nibble = 1.0 - 0.12 * np.exp(-((t - 0.42) / 0.048) ** 2) * (u > mid_x) * (seed == 101)
        half_w = np.maximum(blade_env * serrate * side_asym * nibble, 1e-4)

        du = u - mid_x
        abs_du = np.abs(du)
        dist = abs_du / half_w

        stem_x = mid_x + 0.030 * ((np.maximum(0.0, v - 0.83) / 0.13) ** 1.6) * (1.0 if curve_amp >= 0 else -1.0)
        stem_w = 0.011 * (1.0 + 0.4 * np.maximum(0.0, v - 0.90) / 0.06)
        in_blade = (v >= 0.06) & (v <= 0.85) & (dist <= 1.0)
        in_stem = (v >= 0.82) & (v <= 0.97) & (np.abs(u - stem_x) <= stem_w)

        alpha_raw = np.where(in_blade | in_stem, 1.0, 0.0).astype(np.float32)
        a_img = Image.fromarray((alpha_raw * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
        alpha = np.clip((np.asarray(a_img, dtype=np.float32) / 255.0 - 0.25) * 2.5, 0.0, 1.0)

        rib_w = 0.008 + 0.014 * (t ** 1.2)
        midrib = np.exp(-((du) / rib_w) ** 2) * (v > 0.08) * (v < 0.96)
        vein_coord = t * 9.5 + (abs_du / np.maximum(width_k, 0.1)) * 2.4 + 0.25 * (abs_du / np.maximum(width_k, 0.1)) ** 2
        vein_wave = np.abs(np.sin(vein_coord * np.pi))
        lat_veins = np.exp(-((vein_wave) / 0.14) ** 2) * np.clip(1.0 - (dist ** 2.2), 0.0, 1.0) * (t > 0.05) * (t < 0.95)
        sub_veins = np.exp(-((np.abs(np.sin((t * 28.0 - abs_du * 18.0) * np.pi))) / 0.20) ** 2) * 0.26 * (1.0 - dist * 0.8)
        vein_h = np.clip(midrib * 0.95 + lat_veins * 0.55 + sub_veins * 0.22, 0.0, 1.0)

        edge_f = np.clip(dist ** 1.4, 0.0, 1.0)
        rgb = np.zeros((S, S, 3), dtype=np.float32)
        for ch in range(3):
            col = c_base[ch] * (1.0 - edge_f) + c_edge[ch] * edge_f
            rgb[..., ch] = col * (0.68 + 0.52 * n1) * (0.86 + 0.28 * n2)

        spots = np.clip((n1 * 0.65 + n2 * 0.35 - 0.56) * 3.8, 0.0, 1.0)
        rgb *= (1.0 - 0.50 * spots[..., None])

        for ch in range(3):
            rgb[..., ch] = rgb[..., ch] * (1.0 - 0.45 * vein_h) + c_vein[ch] * (0.55 * vein_h)

        stem_m = in_stem.astype(np.float32) * (1.0 - in_blade.astype(np.float32))
        rgb[..., 0] = rgb[..., 0] * (1.0 - stem_m) + 42.0 * stem_m
        rgb[..., 1] = rgb[..., 1] * (1.0 - stem_m) + 28.0 * stem_m
        rgb[..., 2] = rgb[..., 2] * (1.0 - stem_m) + 12.0 * stem_m

        rgba = np.zeros((S, S, 4), dtype=np.uint8)
        rgba[..., :3] = np.clip(.80 * rgb, 0, 255).astype(np.uint8)
        rgba[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
        Image.fromarray(rgba, mode="RGBA").save(os.path.join(TEX_DIR, f"{name}.png"))

        bump = np.clip(0.35 + 0.44 * vein_h + 0.14 * (n2 - 0.5) + 0.10 * (n1 - 0.5), 0.0, 1.0)
        Image.fromarray(np.clip(bump * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, f"{name}_bump.png"))

    print("  Saved hk_drain_leaf_{0,1,2}.png + _bump.png (dark wet olive/chestnut leaves)")


def make_hk_ecopaver():
    """2048px seamless PBR maps for coarse speckled cool charcoal granite Hong Kong 200x100mm Eco-Pavers:
    - Tileable 1.6m x 1.6m = 8 columns (200mm) x 16 rows (100mm) in staggered stretcher-bond rows!
    - Authentic coarse speckled cool charcoal granite concrete (crisp quartz/mica mineral salt-and-pepper grain,
      individual block tonal variation sRGB ~92..145, NEVER smooth flat brown!).
    - Noticeably recessed dark wet mossy mortar joints (5.5mm wide) + crisp beveled chamfer shoulders.
    - Chipped/spalled corners, hairline cracks, and scattered black trodden Mong Kok chewing-gum stains!
    Saves: hk_ecopaver_albedo.png, hk_ecopaver_rough.png, hk_ecopaver_bump.png
    """
    S = 2048
    NX, NY = 8, 16  # 1.6m x 1.6m tile -> exact 200mm x 100mm Eco-Paver blocks!
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    x = xx / S
    y = yy / S

    row_f = y * NY
    ry = np.floor(row_f).astype(np.int32) % NY
    fy = row_f - np.floor(row_f)

    stagger = (ry & 1).astype(np.float32) * 0.5
    col_f = x * NX + stagger
    rx = np.floor(col_f).astype(np.int32) % NX
    fx = col_f - np.floor(col_f)

    dx_mm = np.minimum(fx, 1.0 - fx) * 200.0
    dy_mm = np.minimum(fy, 1.0 - fy) * 100.0
    dist_mm = np.minimum(dx_mm, dy_mm)

    n_micro = _fbm_tileable(S, S, freqs=(64, 128, 256, 512), seed=811, persistence=0.62)
    n_fine = _fbm_tileable(S, S, freqs=(16, 32, 64, 128), seed=812, persistence=0.58)
    n_med = _fbm_tileable(S, S, freqs=(4, 8, 16, 32), seed=813, persistence=0.52)
    n_macro = _fbm_tileable(S, S, freqs=(2, 4, 8), seed=814, persistence=0.50)

    rng = np.random.default_rng(202604)

    # Strong per-brick tonal, warmth, settlement & roughness variation (tight dark rain-soaked range, zero pale pink blocks!)
    block_lum = rng.uniform(0.76, 1.18, (NY, NX)).astype(np.float32)
    block_warm = rng.uniform(-0.008, 0.010, (NY, NX)).astype(np.float32)
    block_h_jit = rng.uniform(-0.145, 0.145, (NY, NX)).astype(np.float32)
    block_tilt_x = rng.uniform(-0.105, 0.105, (NY, NX)).astype(np.float32)
    block_tilt_y = rng.uniform(-0.105, 0.105, (NY, NX)).astype(np.float32)
    block_r_jit = rng.uniform(-0.095, 0.095, (NY, NX)).astype(np.float32)

    # Wide, organically chipped recessed mossy damp mortar joints (~4.8mm wide, NO CAD-straight ruler lines!)
    edge_wobble = (n_micro - 0.5) * 2.40 + (n_fine - 0.5) * 1.95 + (n_med - 0.5) * 1.05
    r_crn = 5.2
    cx_m = np.maximum(0.0, r_crn - dx_mm)
    cy_m = np.maximum(0.0, r_crn - dy_mm)
    dist_round_mm = np.where((dx_mm < r_crn) & (dy_mm < r_crn), r_crn - np.hypot(cx_m, cy_m), dist_mm)
    edge_mm = dist_round_mm + edge_wobble

    joint_half_mm = 2.40  # ~4.8mm wide weathered mossy recessed HK Eco-Paver joint!
    block_mask = np.clip((edge_mm - joint_half_mm) / 1.35, 0.0, 1.0)
    chamfer = np.clip((edge_mm - joint_half_mm) / 6.2, 0.0, 1.0)
    chamfer = chamfer * chamfer * (3.0 - 2.0 * chamfer)

    # Chipped/spalled corners, chipped brick edges & organic jagged hairline cracks across ~30% of blocks
    chip_mask = np.zeros((S, S), dtype=np.float32)
    crack_mask = np.zeros((S, S), dtype=np.float32)
    all_blocks = [(by, bx) for by in range(NY) for bx in range(NX)]
    rng.shuffle(all_blocks)
    chip_blocks = all_blocks[:38]
    crack_blocks = all_blocks[10:34]

    c00 = np.hypot(fx * 200.0, fy * 100.0)
    c10 = np.hypot((1.0 - fx) * 200.0, fy * 100.0)
    c01 = np.hypot(fx * 200.0, (1.0 - fy) * 100.0)
    c11 = np.hypot((1.0 - fx) * 200.0, (1.0 - fy) * 100.0)
    corners_d = [c00, c10, c01, c11]

    for by, bx in chip_blocks:
        in_b = (ry == by) & (rx == bx)
        c_idx = int(rng.integers(0, 4))
        rad_mm = float(rng.uniform(14.0, 30.0))
        d_c = corners_d[c_idx] + (n_fine - 0.5) * 12.0 + (n_micro - 0.5) * 6.0
        spall = np.clip((rad_mm - d_c) / 3.2, 0.0, 1.0) * in_b
        chip_mask = np.maximum(chip_mask, spall)
        # Also occasional edge-bite chips along the long horizontal mortar edges
        if rng.random() < 0.45:
            ex_mm = float(rng.uniform(40.0, 160.0))
            ey_mm = 0.0 if rng.random() < 0.5 else 100.0
            d_e = np.hypot(fx * 200.0 - ex_mm, fy * 100.0 - ey_mm) + (n_fine - 0.5) * 10.0
            sp_e = np.clip((float(rng.uniform(10.0, 18.0)) - d_e) / 2.8, 0.0, 1.0) * in_b
            chip_mask = np.maximum(chip_mask, sp_e)

    for by, bx in crack_blocks:
        in_b = (ry == by) & (rx == bx)
        cx_b = float(rng.uniform(0.20, 0.80))
        cy_b = float(rng.choice([0.05, 0.95])) if rng.random() < 0.7 else float(rng.uniform(0.25, 0.75))
        ang = float(rng.uniform(0.55, 2.55))
        nx_c, ny_c = math.cos(ang), math.sin(ang)
        sx_mm = (fx - cx_b) * 200.0
        sy_mm = (fy - cy_b) * 100.0
        wiggle = (n_med - 0.5) * 34.0 + (n_fine - 0.5) * 18.0 + (n_micro - 0.5) * 6.5
        d_line = np.abs(sx_mm * nx_c + sy_mm * ny_c + wiggle)
        t_along = np.abs(-sx_mm * ny_c + sy_mm * nx_c)
        max_len = float(rng.uniform(44.0, 98.0))
        len_fade = np.clip((max_len - t_along) / 18.0, 0.0, 1.0)
        w_crk = 1.4 + 0.95 * n_fine
        crk = np.clip((w_crk - d_line) / 0.85, 0.0, 1.0) * len_fade * in_b
        crack_mask = np.maximum(crack_mask, crk)

    # COARSE PITTED SPECKLED DARK RAIN-SOAKED NEUTRAL CHARCOAL-GREY-BROWN CONCRETE (linear Value ~0.055..0.105!)
    n_pebble = _fbm_tileable(S, S, freqs=(128, 256, 512), seed=819, persistence=0.72)
    grit = rng.normal(0.0, 0.195, (S, S)).astype(np.float32)
    quartz = (rng.random((S, S)).astype(np.float32) > 0.795).astype(np.float32) * rng.uniform(0.05, 0.16, (S, S)).astype(np.float32)
    dark_speck = (rng.random((S, S)).astype(np.float32) > 0.760).astype(np.float32) * rng.uniform(0.06, 0.17, (S, S)).astype(np.float32)
    pits = np.clip((0.42 - n_micro) * 4.4, 0.0, 1.0) * np.clip((0.56 - n_fine) * 2.8, 0.0, 1.0)

    tex_v = 0.285 * (0.76 + 0.26 * n_fine + 0.20 * n_micro + 0.44 * (n_pebble - 0.5))
    tex_v *= block_lum[ry, rx]
    tex_v = np.clip(tex_v * (1.0 + grit) + quartz - dark_speck - 0.13 * pits, 0.05, 0.46)

    # Neutral charcoal-grey-brown concrete (warm-neutral stone, zero pale pink/blue cast!)
    brick_rgb = np.zeros((S, S, 3), dtype=np.float32)
    brick_rgb[..., 0] = np.clip(tex_v * 1.015 + block_warm[ry, rx] * 0.90, 0.04, 0.45)
    brick_rgb[..., 1] = np.clip(tex_v * 0.995 + block_warm[ry, rx] * 0.45, 0.04, 0.44)
    brick_rgb[..., 2] = np.clip(tex_v * 0.955 - block_warm[ry, rx] * 0.40, 0.035, 0.42)

    # Capillary wet-edge darkening along the recessed 4.8mm mortar shoulders
    damp_rim = np.clip((8.5 - dist_mm) / 6.0, 0.0, 1.0) * block_mask * (0.45 + 0.55 * n_fine)
    brick_rgb *= (1.0 - 0.22 * damp_rim[..., None])

    # Chipped/spalled corners expose darker raw aggregate
    chip_col = np.stack([
        np.clip(tex_v * 0.58 + grit * 0.16, 0.04, 0.44),
        np.clip(tex_v * 0.57 + grit * 0.16, 0.04, 0.43),
        np.clip(tex_v * 0.53 + grit * 0.16, 0.04, 0.40),
    ], axis=-1)
    brick_rgb = brick_rgb * (1.0 - 0.84 * chip_mask[..., None]) + chip_col * (0.84 * chip_mask[..., None])

    # Dark gritty hairline cracks
    crack_col = np.array([0.055, 0.054, 0.048], dtype=np.float32)
    brick_rgb = brick_rgb * (1.0 - 0.86 * crack_mask[..., None]) + crack_col[None, None, :] * (0.86 * crack_mask[..., None])

    # Dark oil blotches & urban wear stains scattered across blocks
    oil_blotch = np.zeros((S, S), dtype=np.float32)
    for _ in range(10):
        ox = float(rng.random())
        oy = float(rng.random())
        ddx = ((x - ox + 0.5) % 1.0 - 0.5) * 1600.0
        ddy = ((y - oy + 0.5) % 1.0 - 0.5) * 1600.0
        rad_o = float(rng.uniform(35.0, 95.0))
        d_o = np.hypot(ddx, ddy) / rad_o + (n_med - 0.5) * 1.15 + (n_fine - 0.5) * 0.90 + (n_micro - 0.5) * 0.40
        st = np.clip((1.0 - d_o) / 0.42, 0.0, 1.0) * float(rng.uniform(0.32, 0.58))
        oil_blotch = np.maximum(oil_blotch, st)
    grease = np.clip((n_macro * 0.60 + n_med * 0.40 - 0.52) * 2.8, 0.0, 1.0)
    brick_rgb *= (1.0 - 0.30 * grease[..., None])
    brick_rgb *= (1.0 - oil_blotch[..., None])
    brick_rgb *= (0.84 + 0.30 * n_med[..., None])

    # Prominent scattered squashed BLACK & dirty-WHITE chewing-gum stains + dark round oil drips!
    gum_mask = np.zeros((S, S), dtype=np.float32)
    gum_alpha = np.zeros((S, S), dtype=np.float32)
    wgum_alpha = np.zeros((S, S), dtype=np.float32)
    for gi in range(44):
        gx = float(rng.random())
        gy = float(rng.random())
        ddx = ((x - gx + 0.5) % 1.0 - 0.5) * 1600.0
        ddy = ((y - gy + 0.5) % 1.0 - 0.5) * 1600.0
        ang = float(rng.uniform(0.0, math.pi))
        ca, sa = math.cos(ang), math.sin(ang)
        is_white = gi >= 34
        rx_g = float(rng.uniform(8.0, 17.0) if is_white else rng.uniform(11.0, 26.0))
        ry_g = rx_g * float(rng.uniform(0.65, 1.28))
        u_g = (ddx * ca + ddy * sa) / rx_g
        v_g = (-ddx * sa + ddy * ca) / ry_g
        d_g = np.hypot(u_g, v_g) + (n_fine - 0.5) * 1.25 + (n_micro - 0.5) * 0.85
        spot = np.clip((0.95 - d_g) / 0.26, 0.0, 1.0)
        strength = float(rng.uniform(0.72, 0.96))
        gum_mask = np.maximum(gum_mask, spot)
        if is_white:
            wgum_alpha = np.maximum(wgum_alpha, spot * strength * 0.85)
        else:
            gum_alpha = np.maximum(gum_alpha, spot * strength)
    gum_mask *= block_mask
    gum_alpha *= block_mask
    wgum_alpha *= block_mask

    gum_col = np.stack([
        0.042 + 0.022 * n_micro,
        0.041 + 0.021 * n_micro,
        0.043 + 0.022 * n_micro,
    ], axis=-1)
    wgum_col = np.stack([
        0.34 + 0.06 * n_micro,
        0.33 + 0.06 * n_micro,
        0.29 + 0.05 * n_micro,
    ], axis=-1)
    brick_rgb = brick_rgb * (1.0 - gum_alpha[..., None]) + gum_col * gum_alpha[..., None]
    brick_rgb = brick_rgb * (1.0 - wgum_alpha[..., None]) + wgum_col * wgum_alpha[..., None]

    # Pitch-dark recessed rain-soaked mortar joints!
    moss_j = np.clip((n_med * 0.55 + n_fine * 0.45 - 0.34) * 2.2, 0.0, 1.0)
    jv = 0.068 + 0.038 * n_micro + 0.018 * np.maximum(grit, 0.0)
    joint_rgb = np.stack([
        jv * (0.96 - 0.10 * moss_j),
        jv * (0.98 + 0.12 * moss_j),
        jv * (0.88 - 0.12 * moss_j),
    ], axis=-1)

    rgb = joint_rgb * (1.0 - block_mask[..., None]) + brick_rgb * block_mask[..., None]

    # Patchy organic brick-to-brick roughness (0.08..0.44): varied coarse concrete stone vs wet mortar joints!
    chamf_edge = np.clip((7.5 - dist_mm) / 5.5, 0.0, 1.0) * block_mask
    brick_r = (
        0.265
        + 0.21 * (n_micro - 0.5)
        + 0.075 * (1.0 - n_med)
        + 0.060 * np.abs(grit)
        + 0.085 * pits
        + 0.075 * chip_mask
        + block_r_jit[ry, rx]
        - 0.045 * chamf_edge
        - 0.065 * grease
        - 0.075 * oil_blotch
    )
    brick_r = brick_r * (1.0 - gum_alpha) + 0.40 * gum_alpha
    brick_r = brick_r * (1.0 - wgum_alpha) + 0.42 * wgum_alpha
    brick_r = brick_r * (1.0 - crack_mask) + 0.34 * crack_mask
    joint_r = 0.045 + 0.045 * n_micro + 0.08 * moss_j
    rough = joint_r * (1.0 - block_mask) + brick_r * block_mask
    rough = np.clip(rough, 0.04, 0.46)

    # Deep relief bump map: wide recessed 4.8mm mossy joints, chipped edges, block settlement, pitted concrete!
    tilt = block_tilt_x[ry, rx] * (fx - 0.5) + block_tilt_y[ry, rx] * (fy - 0.5)
    paver_h = (
        0.48
        + 0.34 * chamfer
        + block_h_jit[ry, rx]
        + tilt
        + 0.18 * (n_micro - 0.5)
        + 0.30 * (n_pebble - 0.5)
        + 0.07 * (n_fine - 0.5)
        + 0.14 * grit
        + 0.14 * quartz
        - 0.46 * pits
        - 0.36 * chip_mask
        - 0.38 * crack_mask
        + 0.030 * gum_mask
    )
    joint_h = 0.02 + 0.10 * n_micro + 0.05 * np.abs(grit)
    bump = joint_h * (1.0 - block_mask) + paver_h * block_mask
    bump = np.clip(bump, 0.0, 1.0)

    Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_ecopaver_albedo.png"))
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_ecopaver_rough.png"))
    Image.fromarray(np.clip(bump * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_ecopaver_bump.png"))
    mean_srgb = rgb[block_mask > 0.8].mean(axis=0) * 255.0
    print(f"  Saved hk_ecopaver_{{albedo,rough,bump}}.png (mean block sRGB={mean_srgb[0]:.1f},{mean_srgb[1]:.1f},{mean_srgb[2]:.1f})")


def generate_all():
    make_hk_ecopaver()
    make_hk_tactile()
    make_hk_curb_stripe_v2()
    make_hk_drain_dsd()
    make_hk_drain_leaves()


if __name__ == "__main__":
    generate_all()
    print("Generated STREET textures in", TEX_DIR)
