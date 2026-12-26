"""Generate custom 2048px Hong Kong Kowloon PBR & sign textures for FACADE and STREET into assets/tex/.
Re-runnable via system python3 (Pillow + numpy).
"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX_DIR = os.path.join(ROOT, "assets", "tex")
os.makedirs(TEX_DIR, exist_ok=True)

FONT_SERIF_HK = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
FONT_SANS_HK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
HK_INDEX = 4  # Noto Serif/Sans CJK HK (Traditional Hong Kong forms)


def _load_font(path, size, index=HK_INDEX):
    try:
        return ImageFont.truetype(path, size, index=index)
    except Exception:
        return ImageFont.truetype(path, size, index=0)


def _fbm_tileable(h, w, freqs=(2, 4, 8, 16, 32, 64), seed=42):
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
        amp *= 0.52
    return acc / norm


def _fbm(h, w, scales=(4, 8, 16, 32, 64), seed=42):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    for s in scales:
        gh, gw = max(2, h // s), max(2, w // s)
        g = rng.random((gh, gw), dtype=np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * amp
        norm += amp
        amp *= 0.52
    return acc / norm


def make_hk_facade_tile():
    """ULTRA-CRISP 2048px 2cm x 2cm (20mm) grimy olive-jade (#486054) HK ceramic mosaic tile PBR maps!
    Tileable 0.90m x 0.90m patch (45 x 45 square tiles of exact 20mm x 20mm each = 45.5px/tile):
    - Crisp recessed gritty dark-grey grout lines (~2.4mm joints) for unmistakable micro-mosaic definition!
    - Individual micro-tile tonal variation (+/-14% luma, subtle seafoam/celadon/pale-cream-grey tiles)
    - Glazed wet ceramic tile roughness 0.22..0.38 vs gritty matte dark-grey grout 0.80..0.94
    - Strong ceramic pillow bevel & deep grout relief height map!
    """
    S = 2048
    N = 45  # 45 x 20mm = 0.90m exact square repeat (2cm x 2cm micro-mosaic!)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u = xx / S * N
    v = yy / S * N
    ti = np.floor(u).astype(np.int32) % N
    tj = np.floor(v).astype(np.int32) % N
    fu = u - np.floor(u)
    fv = v - np.floor(v)

    rng = np.random.default_rng(4084)
    # Rich individual micro-tile tonal & hue variation (authentic HK 2cm x 2cm olive-jade ceramic mosaic!)
    tile_bright = 0.68 + 0.62 * rng.random((N, N)).astype(np.float32)
    tile_tone = rng.random((N, N)).astype(np.float32)
    tile_hue = rng.normal(0.0, 0.024, (N, N)).astype(np.float32)
    # ~10% pale weathered cream-sage replacement mosaic chips + ~13% darker damp olive tiles + ~12% deep celadon-jade accents
    is_patch_tile = (rng.random((N, N)) < 0.10).astype(np.float32)
    is_aged_tile = (rng.random((N, N)) < 0.13).astype(np.float32)
    is_jade_tile = (rng.random((N, N)) < 0.12).astype(np.float32)

    n_patch = _fbm_tileable(S, S, freqs=(2, 4, 8), seed=108)
    n_grime = _fbm_tileable(S, S, freqs=(4, 8, 16, 32, 64), seed=208)
    n_fine = _fbm_tileable(S, S, freqs=(32, 64, 128, 256), seed=209)
    n_streak_h = _fbm_tileable(S // 4, S, freqs=(8, 16, 32, 64), seed=308)
    n_streak = np.asarray(
        Image.fromarray((n_streak_h * 255).astype(np.uint8)).resize((S, S), Image.BILINEAR),
        dtype=np.float32,
    ) / 255.0

    # Crisp recessed gritty dark-grey 2.4mm grout joint between every 20mm x 20mm ceramic tile!
    grout_w = 0.064
    dist_edge = np.minimum(np.minimum(fu, 1.0 - fu), np.minimum(fv, 1.0 - fv))
    edge_j = dist_edge + (n_fine - 0.5) * 0.011
    tile_mask = np.clip((edge_j - grout_w) / 0.018, 0.0, 1.0)
    # Crisp ceramic square pillow bevel
    bevel = np.clip((dist_edge - grout_w) / 0.095, 0.0, 1.0)
    bevel = np.sqrt(bevel)

    # Richly varied weathered olive-jade glazed ceramic mosaic (#466052 base)
    # + muted dirty sage-grey, deeper damp emerald-jade & aged grime-stained replacement mosaic chips!
    seafoam = np.array([70, 98, 82], dtype=np.float32) / 255.0
    sage_lt = np.array([0.295, 0.345, 0.282], dtype=np.float32)
    jade_dk = np.array([0.165, 0.270, 0.215], dtype=np.float32)
    patch_cream = np.array([0.410, 0.398, 0.332], dtype=np.float32)

    patch_val = np.clip((n_patch - 0.34) * 1.50, 0.0, 1.0)
    per_tile_mix = np.clip(0.58 * tile_tone[tj, ti] + 0.30 * patch_val, 0.0, 1.0)

    tile_rgb = seafoam[None, None, :] * (1.0 - per_tile_mix[..., None]) + sage_lt[None, None, :] * per_tile_mix[..., None]
    jd_m = is_jade_tile[tj, ti, None]
    tile_rgb = tile_rgb * (1.0 - 0.58 * jd_m) + jade_dk[None, None, :] * (0.58 * jd_m)
    pt_m = is_patch_tile[tj, ti, None]
    tile_rgb = tile_rgb * (1.0 - 0.68 * pt_m) + patch_cream[None, None, :] * (0.68 * pt_m)
    tile_rgb *= (tile_bright[tj, ti] - 0.22 * is_aged_tile[tj, ti])[..., None]
    tile_rgb[..., 0] = np.clip(tile_rgb[..., 0] + tile_hue[tj, ti] * 1.15, 0.07, 0.72)
    tile_rgb[..., 1] = np.clip(tile_rgb[..., 1] - tile_hue[tj, ti] * 0.45, 0.09, 0.76)
    tile_rgb[..., 2] = np.clip(tile_rgb[..., 2] + tile_hue[tj, ti] * 0.55, 0.07, 0.70)
    # Weathered grime & rainwater mottle across ceramic glaze (preserves crisp 2cm square grid!)
    tile_rgb *= (0.78 + 0.28 * n_grime[..., None])

    # Deeply discolored gritty dark recessed grout (#0E1210) — unmistakably weathered micro-mosaic grid!
    grit = 0.65 + 0.48 * n_fine
    mortar_rgb = np.zeros((S, S, 3), dtype=np.float32)
    mortar_rgb[..., 0] = 0.048 * grit
    mortar_rgb[..., 1] = 0.062 * grit
    mortar_rgb[..., 2] = 0.052 * grit

    rgb = mortar_rgb * (1.0 - tile_mask[..., None]) + tile_rgb * tile_mask[..., None]

    # Pronounced vertical rainwater & dark moss/algae grime streaks (reinforced by targeted world-space runoff in FACADE/build.py!)
    streak_dark = np.clip((n_streak - 0.32) * 2.35, 0.0, 1.0)
    rgb[..., 0] *= (1.0 - 0.72 * streak_dark)
    rgb[..., 1] *= (1.0 - 0.56 * streak_dark)
    rgb[..., 2] *= (1.0 - 0.74 * streak_dark)

    # Roughness: wet glistening glazed ceramic tiles 0.10..0.24 catching crisp amber/crimson neon spill vs matte dark grout 0.82..0.95
    tile_r = np.clip(0.10 + 0.11 * n_grime + 0.04 * (1.0 - np.clip(tile_bright[tj, ti] - 0.75, 0.0, 0.45) / 0.45) - 0.03 * streak_dark, 0.09, 0.25)
    grout_r = np.clip(0.82 + 0.13 * n_fine, 0.80, 0.95)
    rough = grout_r * (1.0 - tile_mask) + tile_r * tile_mask

    # Strong recessed grout & crisp ceramic pillow bump map!
    bump = (0.08 + 0.07 * n_fine) * (1.0 - tile_mask) + (0.76 + 0.22 * bevel) * tile_mask
    bump = np.clip(bump, 0.0, 1.0)

    Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_facade_tile_diff.png"))
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_facade_tile_rough.png"))
    Image.fromarray(np.clip(bump * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_facade_tile_bump.png"))


def make_hk_herringbone():
    """2048px seamless 45-degree red-brown & charcoal HK pedestrian herringbone paving brick PBR maps.
    Exact periodic 2:1 brick herringbone tiling: N=8 -> 1.131m x 1.131m tileable patch (200mm x 100mm bricks).
    Matches 02_hk_pavement_shoes.png: weathered terracotta red-brown & dark charcoal bricks, deep dark joints.
    """
    S = 2048
    N = 8  # multiple of 4 for exact 45-deg seamless periodicity!
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    x = xx / S
    y = yy / S

    # 45-degree rotated coordinates
    u = N * (x + y)
    v = N * (x - y)
    i = np.floor(u).astype(np.int32)
    j = np.floor(v).astype(np.int32)
    fu = u - i
    fv = v - j

    # Exact herringbone 2:1 tiling: m = (i + j) % 4
    # m==0: left half of H-brick (i, j)      -> local (lx, ly) in [0..2, 0..1] = (fu, fv)
    # m==1: right half of H-brick (i-1, j)   -> local = (fu + 1, fv)
    # m==2: bottom half of V-brick (i, j)    -> local (lx, ly) in [0..1, 0..2] = (fu, fv)
    # m==3: top half of V-brick (i, j-1)     -> local = (fu, fv + 1)
    m = (i + j) & 3
    is_h = (m < 2)
    bx = np.where(m == 1, i - 1, i)
    by = np.where(m == 3, j - 1, j)

    # Local coordinates normalized along brick width (0..1) and brick length (0..2)
    loc_len = np.where(m == 0, fu, np.where(m == 1, fu + 1.0, np.where(m == 2, fv, fv + 1.0)))
    loc_wid = np.where(is_h, fv, fu)

    # Distance to nearest brick edge in unit-square units (0..0.5)
    d_len = np.minimum(loc_len, 2.0 - loc_len)
    d_wid = np.minimum(loc_wid, 1.0 - loc_wid)
    dist_edge = np.minimum(d_len, d_wid)

    # Tileable micro-aggregate & wear noise
    n_fine = _fbm_tileable(S, S, freqs=(16, 32, 64, 128, 256), seed=701)
    n_med = _fbm_tileable(S, S, freqs=(4, 8, 16, 32), seed=702)
    n_macro = _fbm_tileable(S, S, freqs=(2, 4, 8), seed=703)

    # Deterministic periodic hash of brick ID (periodic modulo 2*N = 16 in both bx and by!)
    P = 2 * N
    bxi = np.mod(bx, P)
    byi = np.mod(by, P)
    rng = np.random.default_rng(2004)
    brick_rand = rng.random((P, P)).astype(np.float32)
    brick_var = rng.random((P, P)).astype(np.float32)
    brick_tilt = rng.uniform(0.92, 1.06, (P, P)).astype(np.float32)

    # Authentic HK herringbone pattern (02_hk_pavement_shoes.png):
    # Rich mottled mix of ~52% weathered terracotta red-brown & ~48% dark charcoal-slate bricks!
    # Slight directional clustering (H bricks slightly more terracotta, V slightly more charcoal, mixed organically)
    h_bias = np.where(is_h, 0.14, -0.14)
    is_red = ((brick_rand[bxi, byi] + h_bias) > 0.48).astype(np.float32)

    # Recessed dark damp grout joints (approx 5-7mm joint + chamfered brick shoulder)
    joint_w = 0.048
    edge_j = dist_edge + (n_fine - 0.5) * 0.018
    brick_mask = np.clip((edge_j - joint_w) / 0.028, 0.0, 1.0)
    chamfer = np.clip((edge_j - joint_w) / 0.085, 0.0, 1.0)
    chamfer = chamfer * chamfer * (3.0 - 2.0 * chamfer)

    # Colors (calibrated for wet night pavement — readable dark terracotta & deep charcoal, never bright orange!)
    bv = brick_var[bxi, byi]
    red_rgb = np.zeros((S, S, 3), dtype=np.float32)
    red_rgb[..., 0] = (0.31 + 0.12 * bv) * (0.78 + 0.40 * n_fine)
    red_rgb[..., 1] = (0.145 + 0.055 * bv) * (0.78 + 0.40 * n_fine)
    red_rgb[..., 2] = (0.115 + 0.040 * bv) * (0.78 + 0.40 * n_fine)

    char_rgb = np.zeros((S, S, 3), dtype=np.float32)
    cv = (0.115 + 0.065 * bv) * (0.76 + 0.44 * n_fine)
    char_rgb[..., 0] = cv * 1.03
    char_rgb[..., 1] = cv * 1.00
    char_rgb[..., 2] = cv * 1.04

    brick_rgb = char_rgb * (1.0 - is_red[..., None]) + red_rgb * is_red[..., None]
    # Add crisp high-frequency porous concrete aggregate grit (essential for close-up shoe view!)
    grit = rng.normal(0.0, 0.065, (S, S)).astype(np.float32)
    pebble = (rng.random((S, S)).astype(np.float32) > 0.965).astype(np.float32) * 0.14
    brick_rgb = np.clip(brick_rgb * (1.0 + grit[..., None]) + pebble[..., None], 0.0, 1.0)
    # Macro damp mottling & foot-traffic wear darkening
    brick_rgb *= (0.74 + 0.34 * n_macro[..., None]) * brick_tilt[bxi, byi, None]

    # Deep dark damp sand/silt joints
    joint_rgb = np.zeros((S, S, 3), dtype=np.float32)
    jv = 0.032 + 0.028 * n_fine
    joint_rgb[..., 0] = jv * 1.05
    joint_rgb[..., 1] = jv * 0.98
    joint_rgb[..., 2] = jv * 0.92

    rgb = joint_rgb * (1.0 - brick_mask[..., None]) + brick_rgb * brick_mask[..., None]

    # Roughness: concrete pavers 0.36..0.56 (further modulated into 0.04..0.16 in wet puddle zones in shader!),
    # damp joints slightly darker/wetter (0.28..0.48)
    brick_r = 0.34 + 0.22 * n_fine + 0.10 * np.abs(grit) + 0.08 * (1.0 - n_med)
    joint_r = 0.26 + 0.20 * n_fine
    rough = joint_r * (1.0 - brick_mask) + brick_r * brick_mask
    rough = np.clip(rough, 0.14, 0.80)

    # Bump/height: deep recessed joints (~0.08), chamfered brick edges, pitted stone top (~0.72..0.95)
    bump = (0.06 + 0.08 * n_fine) * (1.0 - brick_mask) + (
        0.54 + 0.28 * chamfer + 0.12 * n_fine + 0.06 * grit + 0.04 * (brick_tilt[bxi, byi] - 0.99)
    ) * brick_mask
    bump = np.clip(bump, 0.0, 1.0)

    Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_herringbone_diff.png"))
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_herringbone_rough.png"))
    Image.fromarray(np.clip(bump * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_herringbone_bump.png"))


def make_hk_curb_stripe():
    """2048x512 alternating black & golden-yellow chipped HK curb paint over wet dark concrete.
    Matches 02_hk_pavement_shoes.png: crisp repeating black/yellow stripes with chipped edges & bare wet stone.
    """
    W, H = 2048, 512
    n1 = _fbm_tileable(H, W, freqs=(4, 8, 16, 32, 64, 128), seed=511)
    n2 = _fbm_tileable(H, W, freqs=(8, 16, 32, 64, 128), seed=512)

    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, W, dtype=np.float32)[None, :]

    # Wet dark concrete substrate
    conc = np.zeros((H, W, 3), dtype=np.float32)
    cv = 0.14 + 0.13 * n1 + 0.06 * (n2 - 0.5)
    conc[..., 0] = cv * 1.00
    conc[..., 1] = cv * 0.97
    conc[..., 2] = cv * 0.92

    # 6 alternating stripes across the 2048px width (3 black + 3 golden-yellow -> each stripe ~0.38m at uv scale)
    phase = (xx * 6.0) % 2.0
    # Slight hand-painted imperfect edge
    edge_wobble = (n2 - 0.5) * 0.035
    is_yellow = ((phase + edge_wobble) < 1.0).astype(np.float32)

    # Paint coverage mask: wraps over top & front face (yy = 0.04..0.92), organically flaked & speckled!
    n_hi = _fbm_tileable(H, W, freqs=(32, 64, 128, 256), seed=513)
    rng_c = np.random.default_rng(514)
    grit_c = rng_c.normal(0.0, 0.08, (H, W)).astype(np.float32)
    conc = np.clip(conc * (1.0 + grit_c[..., None]), 0.02, 0.65)
    band = np.clip((yy - 0.03) / 0.06, 0, 1) * np.clip((0.95 - yy) / 0.07, 0, 1)
    # Organic multi-scale paint chipping concentrated along bullnose (yy ~ 0.44..0.56) & scattered spots
    nose_wear = 0.22 * np.exp(-((yy - 0.48) / 0.11) ** 2) * (0.4 + 1.1 * n1)
    chip_val = n1 * 0.28 + n2 * 0.34 + n_hi * 0.38 - nose_wear + 0.12 * grit_c
    paint_raw = (chip_val * band) > 0.29
    pm_img = Image.fromarray((paint_raw.astype(np.float32) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
    paint_f = np.clip((np.asarray(pm_img, dtype=np.float32) / 255.0 - 0.38) * 3.5, 0.0, 1.0)

    # Golden-yellow HK road curb paint (#D8A018 darkened slightly for wet realism)
    yel = np.zeros((H, W, 3), dtype=np.float32)
    grime = 0.68 + 0.34 * n2
    yel[..., 0] = np.clip(0.78 * grime, 0, 1)
    yel[..., 1] = np.clip(0.55 * grime, 0, 1)
    yel[..., 2] = np.clip(0.06 * grime, 0, 1)

    # Deep weathered asphalt-black HK curb paint
    blk = np.zeros((H, W, 3), dtype=np.float32)
    bv = 0.035 + 0.035 * n2
    blk[..., 0] = bv
    blk[..., 1] = bv * 1.02
    blk[..., 2] = bv * 1.06

    stripe_rgb = blk * (1.0 - is_yellow[..., None]) + yel * is_yellow[..., None]
    gutter_grime = 1.0 - 0.42 * np.clip((yy - 0.72) / 0.28, 0, 1)
    rgb = (conc * (1.0 - paint_f[..., None]) + stripe_rgb * paint_f[..., None]) * gutter_grime[..., None]

    # Subtle concrete hairline cracks
    img = Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(img)
    rng = random.Random(88)
    for _ in range(20):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H // 2)
        for _step in range(rng.randint(6, 16)):
            nx = x + rng.randint(-10, 10)
            ny = y + rng.randint(6, 18)
            draw.line((x, y, nx, ny), fill=(16, 15, 14), width=rng.choice([1, 2]))
            x, y = nx, ny
    img.save(os.path.join(TEX_DIR, "hk_curb_stripe_diff.png"))

    # Roughness: wet bare concrete (0.14..0.38), painted yellow/black satin (0.18..0.38)
    rough = (0.16 + 0.22 * n2) * (1.0 - paint_f) + (0.20 + 0.18 * n1) * paint_f
    rough *= (0.55 + 0.45 * (1.0 - np.clip((yy - 0.62) / 0.38, 0, 1)))
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(
        os.path.join(TEX_DIR, "hk_curb_stripe_rough.png")
    )


def make_hk_dsd_kerb():
    """2048x512 embossed weathered concrete kerb stone with crisp incised '渠務署 DSD' text.
    Saves assets/tex/hk_dsd_kerb.png (diffuse) and assets/tex/hk_dsd_kerb_bump.png (incised height).
    Top face maps V in [0.0..0.46], bullnose [0.46..0.58], front gutter face [0.58..1.0].
    """
    W, H = 2048, 512
    n1 = _fbm(H, W, scales=(96, 48, 24, 12, 6, 3), seed=601)
    n2 = _fbm(H, W, scales=(48, 24, 12, 6, 3), seed=602)

    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]

    # Weathered warm-grey damp Hong Kong concrete kerb
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    base_v = 0.24 + 0.15 * n1 + 0.07 * (n2 - 0.5)
    rgb[..., 0] = base_v * 1.02
    rgb[..., 1] = base_v * 0.96
    rgb[..., 2] = base_v * 0.86
    # Darken gutter base & add subtle moss/grime along edges
    rgb *= (1.0 - 0.42 * np.clip((yy - 0.62) / 0.38, 0, 1))[..., None]

    # Incised '渠務署 DSD' mask right on the top flat face (V in 0.08..0.40, i.e., pixel y ~ 40..205!)
    # Note: in Blender UVs, v=0 is bottom of image (pixel y=H-1), v=1 is top of image (pixel y=0).
    # We map kerb top face to v=0.55..0.98 (pixel y=10..230) so text sits cleanly in the upper half of the image!
    mask_img = Image.new("L", (W, H), 0)
    mdraw = ImageDraw.Draw(mask_img)

    font_zh = _load_font(FONT_SANS_HK, 122)
    font_en = _load_font(FONT_SANS_HK, 114)
    text_zh = "渠務署"
    text_en = "DSD"

    bb_zh = mdraw.textbbox((0, 0), text_zh, font=font_zh)
    bb_en = mdraw.textbbox((0, 0), text_en, font=font_en)
    w_zh = bb_zh[2] - bb_zh[0]
    w_en = bb_en[2] - bb_en[0]
    gap = 95
    tot_w = w_zh + gap + w_en
    sx = (W - tot_w) // 2
    cy_top = int(H * 0.24)  # top face band (v = 0.54..0.98 -> y = 10..235)

    # Subtle recessed rectangular tablet frame around the incised lettering
    pad_x, pad_y = 65, 36
    mdraw.rectangle(
        (sx - pad_x, cy_top - 78, sx + tot_w + pad_x, cy_top + 78),
        outline=110, width=8,
    )
    mdraw.text((sx - bb_zh[0], cy_top - (bb_zh[1] + bb_zh[3]) // 2), text_zh, font=font_zh, fill=255)
    mdraw.text((sx + w_zh + gap - bb_en[0], cy_top - (bb_en[1] + bb_en[3]) // 2), text_en, font=font_en, fill=255)

    # Slight blur for crisp bevelled concrete stamp edges
    incised_blur = np.asarray(mask_img.filter(ImageFilter.GaussianBlur(1.8)), dtype=np.float32) / 255.0
    incised_sharp = np.asarray(mask_img, dtype=np.float32) / 255.0

    # Darken inside incised grooves (trapped damp silt & shadow) and slightly lighten top rim bevel
    rgb *= (1.0 - 0.68 * incised_sharp[..., None])
    rim = np.clip(incised_blur - incised_sharp, 0.0, 1.0)
    rgb = np.clip(rgb + 0.14 * rim[..., None], 0.0, 1.0)

    # Height/bump map: stone micro-grain (~0.72) minus deep incised lettering (~0.08)
    bump = np.clip(0.68 + 0.22 * n2 - 0.58 * incised_blur, 0.0, 1.0)

    Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_dsd_kerb.png"))
    Image.fromarray(np.clip(bump * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_dsd_kerb_bump.png"))


def make_hk_signs():
    """Crisp PIL neon & acrylic lightbox sign textures for our own Tong Lau building:
    1) 明華賓館 / MING WAH GUEST HOUSE (dark burgundy weathered steel + vivid ruby-red #E52B21 neon lettering)
    2) 冰室 / CAFE (weathered cream backlit acrylic lightbox + jade-green calligraphy)
    3) 鐘錶 (vertical dark steel box + golden-yellow #FFB438 neon calligraphy)
    """
    # --- 1. 明華賓館 / MING WAH GUEST HOUSE (2048 x 768) ---
    # Authentic HOLLOW/OUTLINED ruby-red glass neon tubing on deeply weathered dark-burgundy/rusted steel box!
    W, H = 2048, 768
    n1 = _fbm(H, W, scales=(96, 48, 24, 12, 6), seed=811)
    n2 = _fbm(H, W, scales=(32, 16, 8, 4), seed=812)
    n_drip_h = _fbm(H // 4, W, scales=(16, 8, 4), seed=813)
    n_drip = np.asarray(
        Image.fromarray((n_drip_h * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR),
        dtype=np.float32,
    ) / 255.0
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = xx / W, yy / H

    # Deeply weathered dark burgundy painted sheet metal with heavy rust, peeling streaks & vertical rain stains
    bg = np.zeros((H, W, 3), dtype=np.float32)
    bg[..., 0] = 0.11 + 0.06 * n1
    bg[..., 1] = 0.024 + 0.020 * n1
    bg[..., 2] = 0.022 + 0.018 * n1
    # Heavy rusted perimeter, top-lip corrosion drips & riveted panel seam lines
    edge_d = np.minimum(np.minimum(u, 1.0 - u) * 2.6, np.minimum(v, 1.0 - v))
    rust_m = np.clip((0.20 - edge_d) * 4.5 + (n2 - 0.48) * 1.9 + (0.28 - v) * 1.4 * n_drip, 0.0, 1.0)
    bg[..., 0] = bg[..., 0] * (1 - 0.62 * rust_m) + 0.22 * (0.62 * rust_m)
    bg[..., 1] = bg[..., 1] * (1 - 0.62 * rust_m) + 0.075 * (0.62 * rust_m)
    bg[..., 2] = bg[..., 2] * (1 - 0.62 * rust_m) + 0.032 * (0.62 * rust_m)
    # Dark vertical rain grime streaks dripping down the metal panel
    bg *= (0.76 + 0.28 * (1.0 - np.clip((n_drip - 0.52) * 2.2, 0, 1)))[..., None]
    # Subtle sheet-metal vertical panel seams
    for seam_u in (0.26, 0.50, 0.74):
        seam = np.exp(-((u - seam_u) / 0.0022) ** 2)
        bg *= (1.0 - 0.48 * seam)[..., None]

    # Render crisp HK calligraphy (明華賓館) & English subtitle (MING WAH GUEST HOUSE)
    m_zh = Image.new("L", (W, H), 0)
    dzh = ImageDraw.Draw(m_zh)
    f_zh = _load_font(FONT_SERIF_HK, 358)
    chars = ["明", "華", "賓", "館"]
    xs_c = [int(W * (0.145 + i * 0.236)) for i in range(4)]
    for ch, cx in zip(chars, xs_c):
        bb = dzh.textbbox((0, 0), ch, font=f_zh)
        cw, ch_h = bb[2] - bb[0], bb[3] - bb[1]
        dzh.text((cx - cw // 2 - bb[0], int(H * 0.36) - ch_h // 2 - bb[1]), ch, font=f_zh, fill=255)

    import cv2, json
    contours,_ = cv2.findContours((np.asarray(m_zh)>127).astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    with open(os.path.join(TEX_DIR,"hk_sign_mingwah_paths.json"),"w") as fp:
        json.dump([[[round(x/W,6), round(1-y/H,6)] for x,y in cv2.approxPolyDP(c,1.1,True).reshape(-1,2)]
                   for c in contours if cv2.contourArea(c)>8],fp)

    m_en = Image.new("L", (W, H), 0)
    den = ImageDraw.Draw(m_en)
    f_en = _load_font(FONT_SANS_HK, 122)
    en_txt = "MING WAH GUEST HOUSE"
    bb = den.textbbox((0, 0), en_txt, font=f_en)
    ew, eh = bb[2] - bb[0], bb[3] - bb[1]
    den.text(((W - ew) // 2 - bb[0], int(H * 0.79) - eh // 2 - bb[1]), en_txt, font=f_en, fill=255)

    # AUTHENTIC HOLLOW DOUBLE-OUTLINE NEON TUBING for 明華賓館!
    # Outer dilated edge minus deep eroded interior -> crisp glowing neon tube contour with DARK metal visible inside strokes!
    zh_outer = np.asarray(m_zh.filter(ImageFilter.MaxFilter(5)), dtype=np.float32) / 255.0
    zh_inner = np.asarray(m_zh.filter(ImageFilter.MinFilter(15)), dtype=np.float32) / 255.0
    # Soften slightly so tube looks round and glass-like
    zh_ring_raw = np.clip(zh_outer - zh_inner, 0.0, 1.0)
    zh_ring_img = Image.fromarray((zh_ring_raw * 255).astype(np.uint8))
    zh_ring = np.asarray(zh_ring_img.filter(ImageFilter.GaussianBlur(1.4)), dtype=np.float32) / 255.0
    # Hot narrow inner filament centerline along the hollow tube outline!
    zh_core_outer = np.asarray(m_zh.filter(ImageFilter.MaxFilter(3)), dtype=np.float32) / 255.0
    zh_core_inner = np.asarray(m_zh.filter(ImageFilter.MinFilter(9)), dtype=np.float32) / 255.0
    zh_hot = np.clip(zh_core_outer - zh_core_inner, 0.0, 1.0)
    zh_hot = np.asarray(Image.fromarray((zh_hot * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)), dtype=np.float32) / 255.0

    # Thin crisp single-tube neon for MING WAH GUEST HOUSE
    en_arr = np.asarray(m_en, dtype=np.float32) / 255.0
    en_erode = np.asarray(m_en.filter(ImageFilter.MinFilter(5)), dtype=np.float32) / 255.0
    en_tube = np.clip(en_arr * 0.85, 0.0, 1.0)

    # Realistic tubular neon glow spill onto the dark weathered burgundy metal backplate
    tube_src = np.clip(zh_ring + en_tube, 0.0, 1.0)
    halo_s = np.asarray(Image.fromarray((tube_src * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12)), dtype=np.float32) / 255.0
    halo_w = np.asarray(Image.fromarray((tube_src * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(36)), dtype=np.float32) / 255.0

    # Diffuse plate (weathered burgundy metal + painted glass tube backing + slight dark shadow behind tubes)
    diff = bg.copy()
    # Keep dark burgundy inside hollow strokes so outline pops dramatically!
    diff[..., 0] = np.clip(diff[..., 0] + 0.42 * tube_src + 0.14 * halo_s, 0, 1)
    diff[..., 1] = np.clip(diff[..., 1] + 0.07 * tube_src + 0.02 * halo_s, 0, 1)
    diff[..., 2] = np.clip(diff[..., 2] + 0.05 * tube_src + 0.015 * halo_s, 0, 1)

    # Emission map: razor-sharp DEEP RUBY CRIMSON (1.0, 0.05, 0.03) hollow neon brush strokes — ZERO pink-white center blowout!
    emit = np.zeros((H, W, 3), dtype=np.float32)
    emit[..., 0] = np.clip(1.00 * zh_ring + 0.90 * en_tube + 0.22 * halo_s + 0.05 * halo_w, 0, 1)
    emit[..., 1] = np.clip(0.050 * zh_ring + 0.54 * en_tube + 0.010 * halo_s, 0, 1)
    emit[..., 2] = np.clip(0.030 * zh_ring + 0.27 * en_tube + 0.006 * halo_s, 0, 1)
    # Keep centerline deep saturated crimson (never add green/blue white-hot blowout!)
    hot = np.clip(zh_hot * 0.40 + en_erode * 0.28, 0.0, 1.0)
    emit[..., 0] = np.clip(emit[..., 0] + 0.15 * hot, 0, 1)
    emit[..., 1] = np.clip(emit[..., 1] + 0.035 * hot, 0, 1)
    emit[..., 2] = np.clip(emit[..., 2] + 0.020 * hot, 0, 1)

    Image.fromarray(np.clip(diff * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_sign_mingwah_diff.png"))
    Image.fromarray(np.clip(emit * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_sign_mingwah_emit.png"))

    # --- 2. 冰室 / CAFE (1024 x 640 weathered cream backlit acrylic lightbox + jade-green lettering) ---
    W, H = 1024, 640
    n1 = _fbm(H, W, scales=(64, 32, 16, 8, 4), seed=821)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = xx / W, yy / H

    # Aged cream acrylic (#E8E2C8) with dark grime at frame lip & uneven internal fluorescent tube banding!
    vign = np.clip(np.minimum(u, 1 - u) * 8.5, 0.28, 1.0) * np.clip(np.minimum(v, 1 - v) * 6.5, 0.25, 1.0)
    # 2 internal horizontal fluorescent tubes behind acrylic
    lamp_band = 0.72 + 0.28 * (np.exp(-((v - 0.32) / 0.16) ** 2) + np.exp(-((v - 0.68) / 0.16) ** 2))
    lamp_band = np.clip(lamp_band, 0.55, 1.05)

    # Grime/water stains dripping from top lip
    top_grime = np.clip((0.18 - v) * 4.5 + (n1 - 0.5) * 0.9, 0.0, 1.0) * 0.45
    acrylic = np.zeros((H, W, 3), dtype=np.float32)
    acrylic[..., 0] = 0.88 * (0.82 + 0.18 * n1) * (1.0 - top_grime)
    acrylic[..., 1] = 0.85 * (0.82 + 0.18 * n1) * (1.0 - top_grime)
    acrylic[..., 2] = 0.72 * (0.82 + 0.18 * n1) * (1.0 - top_grime)

    m_txt = Image.new("L", (W, H), 0)
    dtxt = ImageDraw.Draw(m_txt)
    f_c1 = _load_font(FONT_SERIF_HK, 290)
    f_c2 = _load_font(FONT_SANS_HK, 128)
    for ch, cx in zip(["冰", "室"], [int(W * 0.30), int(W * 0.70)]):
        bb = dtxt.textbbox((0, 0), ch, font=f_c1)
        dtxt.text((cx - (bb[2] - bb[0]) // 2 - bb[0], int(H * 0.36) - (bb[3] - bb[1]) // 2 - bb[1]), ch, font=f_c1, fill=255)
    bb = dtxt.textbbox((0, 0), "CAFE", font=f_c2)
    dtxt.text(((W - (bb[2] - bb[0])) // 2 - bb[0], int(H * 0.79) - (bb[3] - bb[1]) // 2 - bb[1]), "CAFE", font=f_c2, fill=255)
    t_arr = np.asarray(m_txt, dtype=np.float32) / 255.0

    # Deep jade-green opaque printed lettering on backlit cream acrylic (like 06_hk_own_entrance_lookback.png!)
    jade_col = np.array([0.04, 0.30, 0.14], dtype=np.float32)
    diff = acrylic * (1.0 - t_arr[..., None]) + jade_col[None, None, :] * t_arr[..., None]
    # Backlit emission: cream acrylic glows warmly, opaque green lettering blocks ~80% of backlight!
    emit = acrylic * (vign * lamp_band)[..., None] * (1.0 - 0.84 * t_arr[..., None])
    emit += np.array([0.02, 0.16, 0.08], dtype=np.float32)[None, None, :] * t_arr[..., None] * 0.55

    Image.fromarray(np.clip(diff * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_sign_cafe_diff.png"))
    Image.fromarray(np.clip(emit * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_sign_cafe_emit.png"))

    # --- 3. 鐘錶 (512 x 1024 vertical dark steel box + golden-yellow #FFB438 neon calligraphy) ---
    W, H = 512, 1024
    n1 = _fbm(H, W, scales=(64, 32, 16, 8), seed=831)
    bg = np.zeros((H, W, 3), dtype=np.float32)
    bg[..., 0] = 0.055 + 0.04 * n1
    bg[..., 1] = 0.050 + 0.035 * n1
    bg[..., 2] = 0.045 + 0.03 * n1

    m_w = Image.new("L", (W, H), 0)
    dw = ImageDraw.Draw(m_w)
    f_w = _load_font(FONT_SERIF_HK, 310)
    for ch, cy in zip(["鐘", "錶"], [int(H * 0.28), int(H * 0.72)]):
        bb = dw.textbbox((0, 0), ch, font=f_w)
        dw.text(((W - (bb[2] - bb[0])) // 2 - bb[0], cy - (bb[3] - bb[1]) // 2 - bb[1]), ch, font=f_w, fill=255)
    w_arr = np.asarray(m_w, dtype=np.float32) / 255.0
    w_erode = np.asarray(m_w.filter(ImageFilter.MinFilter(7)), dtype=np.float32) / 255.0
    w_halo = np.asarray(m_w.filter(ImageFilter.GaussianBlur(16)), dtype=np.float32) / 255.0

    diff = bg.copy()
    diff[..., 0] = np.clip(diff[..., 0] + 0.75 * w_arr, 0, 1)
    diff[..., 1] = np.clip(diff[..., 1] + 0.54 * w_arr, 0, 1)
    diff[..., 2] = np.clip(diff[..., 2] + 0.14 * w_arr, 0, 1)

    emit = np.zeros((H, W, 3), dtype=np.float32)
    emit[..., 0] = np.clip(1.00 * w_arr + 0.45 * w_halo + 0.20 * w_erode, 0, 1)
    emit[..., 1] = np.clip(0.68 * w_arr + 0.26 * w_halo + 0.25 * w_erode, 0, 1)
    emit[..., 2] = np.clip(0.18 * w_arr + 0.05 * w_halo + 0.25 * w_erode, 0, 1)

    Image.fromarray(np.clip(diff * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_sign_watches_diff.png"))
    Image.fromarray(np.clip(emit * 255, 0, 255).astype(np.uint8)).save(os.path.join(TEX_DIR, "hk_sign_watches_emit.png"))


def make_wet_leaves():
    """Generate 3 distinct soggy autumn leaf albedo + alpha textures."""
    S = 512
    variants = [
        ("wet_leaf_0", (132, 62, 26), (68, 30, 12), 0.34, 11),
        ("wet_leaf_1", (102, 54, 24), (50, 24, 11), 0.30, 22),
        ("wet_leaf_2", (118, 96, 34), (60, 48, 18), 0.28, 33),
    ]
    for name, c_mid, c_edge, width_k, seed in variants:
        noise = _fbm(S, S, scales=(64, 32, 16, 8, 4), seed=seed)
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
        u = (xx / (S - 1)) * 2.0 - 1.0
        v = yy / (S - 1)

        t = np.clip((v - 0.08) / 0.78, 0.0, 1.0)
        profile = width_k * np.sin(np.pi * (t ** 0.78)) * (1.0 + 0.14 * np.sin(t * np.pi * 2.0))
        serrate = 1.0 + 0.045 * np.sin(t * 28.0) + 0.06 * (noise - 0.5)
        half_w = profile * serrate
        mid_x = 0.04 * np.sin(v * np.pi * 1.4)
        dist = np.abs(u - mid_x) / np.maximum(half_w, 1e-4)
        in_blade = (v >= 0.08) & (v <= 0.86) & (dist <= 1.0)
        in_stem = (v > 0.84) & (v <= 0.96) & (np.abs(u - mid_x) < 0.018)
        alpha = np.where(in_blade | in_stem, 1.0, 0.0).astype(np.float32)

        rgb = np.zeros((S, S, 3), dtype=np.float32)
        edge_f = np.clip(dist ** 1.6, 0.0, 1.0)
        for ch in range(3):
            col = c_mid[ch] * (1.0 - edge_f) + c_edge[ch] * edge_f
            rgb[..., ch] = col * (0.72 + 0.55 * noise)

        spots = np.clip((noise - 0.62) * 4.0, 0.0, 1.0)
        rgb *= (1.0 - 0.45 * spots[..., None])

        rib = np.exp(-((u - mid_x) / 0.012) ** 2) * (v > 0.10) * (v < 0.94)
        vein_phase = np.sin((v * 22.0 - np.abs(u - mid_x) * 16.0))
        veins = np.clip((vein_phase - 0.82) * 5.0, 0.0, 1.0) * (1.0 - edge_f) * 0.35
        rgb[..., 0] = np.clip(rgb[..., 0] * (1.0 - 0.25 * veins) + 22 * rib, 0, 255)
        rgb[..., 1] = np.clip(rgb[..., 1] * (1.0 - 0.25 * veins) + 14 * rib, 0, 255)
        rgb[..., 2] = np.clip(rgb[..., 2] * (1.0 - 0.25 * veins) + 6 * rib, 0, 255)

        a_img = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))
        a_arr = np.clip((np.asarray(a_img, dtype=np.float32) / 255.0 - 0.25) * 2.2, 0, 1)

        rgba = np.zeros((S, S, 4), dtype=np.uint8)
        rgba[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
        rgba[..., 3] = np.clip(a_arr * 255, 0, 255).astype(np.uint8)
        Image.fromarray(rgba, mode="RGBA").save(os.path.join(TEX_DIR, f"{name}.png"))


def make_facade_windows():
    """Warm & cool-fluorescent HK Tong Lau upper apartment window interiors."""
    for variant in range(3):
        W, H = 512, 768
        rng = random.Random(500 + variant)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        u = xx / W
        v = yy / H

        cx = 0.45 + 0.12 * (variant - 1)
        cy = 0.52
        dist = np.sqrt(((u - cx) * 1.1) ** 2 + ((v - cy) * 0.9) ** 2)
        glow = np.clip(1.15 - dist * 0.85, 0.14, 1.0) ** 1.3

        curtain = 0.82 + 0.18 * np.sin(u * 2 * math.pi * (9 + variant * 2) + 0.5 * np.sin(v * 6.0))
        drape = np.where((u < 0.14) | (u > 0.86), 0.38, 1.0)
        if variant == 2:
            slats = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(v * 2 * math.pi * 26.0))
            curtain *= slats

        intensity = glow * curtain * drape
        rgb = np.zeros((H, W, 3), dtype=np.float32)
        # Mix warm HK tungsten & pale cool-warm residential tube light
        tints = [(1.0, 0.68, 0.32), (0.94, 0.86, 0.70), (0.96, 0.62, 0.28)]
        tint = tints[variant]
        for ch in range(3):
            rgb[..., ch] = intensity * tint[ch] * 255.0

        img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
        draw = ImageDraw.Draw(img)

        if variant in (0, 1):
            for px in (int(W * 0.26), int(W * 0.72)) if variant == 0 else (int(W * 0.58),):
                draw.polygon([(px - 26, H - 15), (px + 26, H - 15), (px + 34, H - 90), (px - 34, H - 90)], fill=(22, 16, 12))
                for _ in range(12):
                    ang = rng.uniform(-1.3, 1.3)
                    ln = rng.uniform(50, 140)
                    lx = px + int(math.sin(ang) * ln)
                    ly = H - 88 - int(math.cos(ang) * ln)
                    draw.line((px, H - 86, lx, ly), fill=(24, 18, 12), width=4)
                    rx, ry = rng.randint(12, 22), rng.randint(6, 12)
                    draw.ellipse((lx - rx, ly - ry, lx + rx, ly + ry), fill=(26, 18, 12))
        if variant == 1:
            # Ceiling fluorescent tube bar near top of room
            draw.rectangle((int(W * 0.18), int(H * 0.14), int(W * 0.82), int(H * 0.19)), fill=(255, 250, 232))

        img = img.filter(ImageFilter.GaussianBlur(1.5))
        img.save(os.path.join(TEX_DIR, f"facade_win_warm_{variant}.png"))


def make_street_flyer():
    """Weathered rain-soaked Hong Kong Tong Lau wall notices (2 variants) with Traditional Chinese lettering & grime."""
    # Variant 1: Classic HK building management / locksmith red-header notice
    W, H = 384, 512
    n = _fbm(H, W, scales=(48, 24, 12, 6), seed=909)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    edge_damp = np.clip(np.minimum(np.minimum(xx / W, 1 - xx / W), np.minimum(yy / H, 1 - yy / H)) * 9.0, 0.55, 1.0)
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    rgb[..., 0] = (142 + 34 * n) * edge_damp
    rgb[..., 1] = (134 + 32 * n) * edge_damp
    rgb[..., 2] = (114 + 26 * n) * edge_damp
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(img)
    f_hdr = _load_font(FONT_SANS_HK, 46)
    f_body = _load_font(FONT_SANS_HK, 26)
    draw.rectangle((18, 22, W - 18, 108), fill=(128, 30, 24))
    draw.text((48, 36), "大廈通告", font=f_hdr, fill=(215, 206, 186))
    draw.text((34, 134), "請保持走廊清潔", font=f_body, fill=(38, 35, 32))
    draw.text((34, 178), "切勿亂拋垃圾", font=f_body, fill=(46, 42, 38))
    draw.line((28, 232, W - 28, 232), fill=(85, 78, 70), width=3)
    draw.text((34, 254), "緊急維修電話", font=f_body, fill=(116, 36, 28))
    draw.text((34, 296), "2384-6910", font=f_body, fill=(42, 38, 34))
    # Tear-off phone tabs at bottom
    for x in range(18, W - 18, 42):
        draw.line((x, H - 72, x, H), fill=(72, 66, 58), width=2)
    img.save(os.path.join(TEX_DIR, "facade_flyer.png"))

    # Variant 2: Yellowed rain-stained plumbing / drain repair sticker (for wall & downspout)
    n2 = _fbm(H, W, scales=(48, 24, 12, 6), seed=915)
    rgb2 = np.zeros((H, W, 3), dtype=np.float32)
    rgb2[..., 0] = (158 + 30 * n2) * edge_damp
    rgb2[..., 1] = (146 + 26 * n2) * edge_damp
    rgb2[..., 2] = (96 + 20 * n2) * edge_damp
    img2 = Image.fromarray(np.clip(rgb2, 0, 255).astype(np.uint8))
    d2 = ImageDraw.Draw(img2)
    d2.rectangle((16, 16, W - 16, H - 16), outline=(44, 52, 74), width=6)
    d2.text((48, 44), "專業通渠", font=f_hdr, fill=(34, 42, 78))
    d2.text((48, 122), "24小時上門", font=f_body, fill=(138, 36, 28))
    d2.text((48, 178), "水電冷氣維修", font=f_body, fill=(38, 36, 34))
    d2.rectangle((36, 246, W - 36, 316), fill=(38, 46, 76))
    d2.text((58, 260), "9412-0835", font=f_hdr, fill=(218, 206, 152))
    img2.save(os.path.join(TEX_DIR, "facade_notice_2.png"))


if __name__ == "__main__":
    make_hk_facade_tile()
    make_hk_herringbone()
    make_hk_curb_stripe()
    make_hk_dsd_kerb()
    make_hk_signs()
    make_wet_leaves()
    make_facade_windows()
    make_street_flyer()
    print("Generated HK Kowloon textures in", TEX_DIR)
