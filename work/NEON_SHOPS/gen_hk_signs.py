"""Generate high-resolution authentic weathered Hong Kong signboard, Tong Lau mosaic tile,
and physical 3D shop interior/merchandise textures in assets/tex/hk_signs/.

Round 2 Upgrade:
  - Authentic HOLLOW / DOUBLE-OUTLINE GLASS NEON TUBING for all neon signs:
    morphological inner-stroke hollowing so dark weathered painted-steel backing shows
    INSIDE thick CJK characters, crisp bright tubular cores, dark unlit electrode
    bend-back gaps, glass standoff drop-shadows, and heavily weathered riveted steel
    backing plates (65-75% of sign face remains dark painted/rusted metal!).
  - Heavily weathered backlit acrylic lightboxes with strong internal horizontal
    fluorescent tube banding (±24%), heavy dark frame-lip vignette (30-40% darker
    at edges/corners), corner rust drips, and realistic dirty acrylic patina.
  - Physical 3D merchandising & interior textures (ZERO emissive wallpapers!):
      * pharmacy_box_atlas.png (4x4 = 16 distinct HK dispensary medicine carton designs)
      * cafe_tile_wall.png + cafe_menu_plaque_0/1.png (non-emissive tiles & framed plaques)
      * shop_window_poster.png (small promotional corner stickers/posters)
      * corrugated_shutter.png + corrugated_shutter_green.png
      * lobby_mailboxes.png, watch_repair_wall.png, kiosk_magazines.png
"""
import os
import json
import cv2
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "assets", "tex", "hk_signs")
os.makedirs(OUT_DIR, exist_ok=True)

FONT_SERIF_HK = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
FONT_SANS_HK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
HK_INDEX = 4  # Verified: index 4 = CJK HK Bold


def get_font(size, serif=True):
    path = FONT_SERIF_HK if serif else FONT_SANS_HK
    return ImageFont.truetype(path, max(8, int(size)), index=HK_INDEX)


def fbm_noise(h, w, scales=(8, 16, 32, 64), weights=(0.45, 0.28, 0.17, 0.10), seed=42):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    wsum = 0.0
    for sc, wt in zip(scales, weights):
        gh = max(2, h // sc)
        gw = max(2, w // sc)
        grid = rng.random((gh, gw), dtype=np.float32)
        im = Image.fromarray((grid * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * wt
        wsum += wt
    return acc / max(wsum, 1e-6)


def vertical_streaks(h, w, seed=101, strength=1.0):
    rng = np.random.default_rng(seed)
    # Broad organic rainwater runoff bands (never fine vertical pinstripes!)
    c1 = rng.random((1, max(4, w // 22)), dtype=np.float32)
    c2 = rng.random((1, max(4, w // 56)), dtype=np.float32)
    im1 = Image.fromarray((c1 * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    im2 = Image.fromarray((c2 * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    s = (np.asarray(im1, dtype=np.float32) * 0.45 + np.asarray(im2, dtype=np.float32) * 0.55) / 255.0
    n = fbm_noise(h, w, scales=(16, 48, 128), weights=(0.30, 0.40, 0.30), seed=seed + 7)
    y_grad = np.linspace(1.0, 0.25, h, dtype=np.float32)[:, None]
    streak = np.clip((s * 0.48 + n * 0.52) * y_grad * 1.35, 0.0, 1.0)
    streak = np.power(streak, 1.7) * strength
    return streak


# ---------------------------------------------------------------------------
# 1. WEATHERED TONG LAU 50mm MOSAIC TILE PBR SETS (CELADON + CREAM)
# ---------------------------------------------------------------------------
def gen_tonglau_tile_pbr(prefix, base_rgb, mortar_rgb, seed=11, size=1024):
    rng = np.random.default_rng(seed)
    tiles_n = 32
    tile_px = size // tiles_n
    grout_px = 3

    diff = np.zeros((size, size, 3), dtype=np.float32)
    rough = np.full((size, size), 0.78, dtype=np.float32)
    bump = np.full((size, size), 0.18, dtype=np.float32)

    diff[:, :, 0] = mortar_rgb[0]
    diff[:, :, 1] = mortar_rgb[1]
    diff[:, :, 2] = mortar_rgb[2]

    chip_mask = np.zeros((tiles_n, tiles_n), dtype=bool)
    for _ in range(14):
        cy = int(rng.integers(2, tiles_n - 2))
        cx = int(rng.integers(2, tiles_n - 2))
        rad = int(rng.integers(1, 3))
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                if 0 <= cy + dy < tiles_n and 0 <= cx + dx < tiles_n:
                    if rng.random() < 0.66:
                        chip_mask[cy + dy, cx + dx] = True

    base_arr = np.array(base_rgb, dtype=np.float32)
    for ty in range(tiles_n):
        for tx in range(tiles_n):
            y0 = ty * tile_px + grout_px // 2
            y1 = (ty + 1) * tile_px - (grout_px - grout_px // 2)
            x0 = tx * tile_px + grout_px // 2
            x1 = (tx + 1) * tile_px - (grout_px - grout_px // 2)
            if chip_mask[ty, tx]:
                if rng.random() < 0.35:
                    col = np.array([104, 72, 58], dtype=np.float32) + rng.uniform(-10, 10, 3)
                else:
                    col = np.array([92, 90, 84], dtype=np.float32) + rng.uniform(-12, 12, 3)
                diff[y0:y1, x0:x1] = np.clip(col, 0, 255)
                rough[y0:y1, x0:x1] = rng.uniform(0.75, 0.90)
                bump[y0:y1, x0:x1] = rng.uniform(0.12, 0.30)
            else:
                jitter = rng.uniform(-14, 14)
                tint = rng.uniform(-6, 6, 3)
                col = np.clip(base_arr + jitter + tint, 20, 240)
                diff[y0:y1, x0:x1] = col
                rough[y0:y1, x0:x1] = rng.uniform(0.26, 0.43)
                bump[y0:y1, x0:x1] = rng.uniform(0.76, 0.88)
                bump[y0:y0 + 1, x0:x1] *= 0.72
                bump[y1 - 1:y1, x0:x1] *= 0.72
                bump[y0:y1, x0:x0 + 1] *= 0.72
                bump[y0:y1, x1 - 1:x1] *= 0.72

    grime = fbm_noise(size, size, scales=(16, 48, 128), weights=(0.35, 0.40, 0.25), seed=seed + 100)
    streaks = vertical_streaks(size, size, seed=seed + 200, strength=2.15)
    rust_n = fbm_noise(size, size, scales=(20, 64), weights=(0.55, 0.45), seed=seed + 300)
    moss_n = fbm_noise(size, size, scales=(12, 36, 96), weights=(0.40, 0.35, 0.25), seed=seed + 400)
    rust_mask = np.clip((rust_n * streaks - 0.06) * 4.2, 0.0, 0.84)
    moss_mask = np.clip((moss_n * (0.48 + 0.88 * streaks) - 0.20) * 3.4, 0.0, 0.76)

    # Heavily soot- & rainwater-streaked weathered Kowloon plaster & mosaic (breaks up modular facades!)
    dark_factor = 1.0 - np.clip(grime * 0.38 + streaks * 0.68, 0.0, 0.84)
    diff *= dark_factor[:, :, None]

    moss_col = np.array([36, 44, 28], dtype=np.float32)
    diff = diff * (1.0 - moss_mask[:, :, None] * 0.78) + moss_col[None, None, :] * (moss_mask[:, :, None] * 0.78)

    rust_col = np.array([82, 42, 22], dtype=np.float32)
    diff = diff * (1.0 - rust_mask[:, :, None] * 0.88) + rust_col[None, None, :] * (rust_mask[:, :, None] * 0.88)

    rough = np.clip(rough + grime * 0.20 - streaks * 0.08 + rust_mask * 0.32 + moss_mask * 0.18, 0.16, 0.96)
    bump = np.clip(bump + (grime - 0.5) * 0.18, 0.0, 1.0)

    Image.fromarray(np.clip(diff, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{prefix}_diff.png"))
    Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{prefix}_rough.png"))
    Image.fromarray(np.clip(bump * 255, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{prefix}_bump.png"))
    print(f"  wrote {prefix}_diff/rough/bump.png")


# ---------------------------------------------------------------------------
# 2. PHYSICAL 3D INTERIOR & MERCHANDISING TEXTURES (ZERO EMISSIVE WALLPAPER!)
# ---------------------------------------------------------------------------
def gen_pharmacy_box_atlas():
    """4x4 grid (1024x1024) of 16 varied authentic HK dispensary medicine carton designs.
    Crisp bright white, clinical red, royal blue & emerald green HK pharmacy packaging
    (NEVER dark brown bookstore spines!).
    """
    sz = 1024
    cell = sz // 4
    img = Image.new("RGB", (sz, sz), (234, 236, 234))
    dr = ImageDraw.Draw(img)

    # 16 authentic vibrant HK dispensary OTC medicine carton specs: (bg, band, text_col, cjk, eng, has_cross)
    # Vivid reds, greens, yellows, oranges, crisp white-with-red-cross/stripes (NEVER pale tall bookshop spines!)
    specs = [
        ((212, 28, 24),   (246, 242, 232), (250, 246, 238), "枇杷膏", "SYRUP",    False),
        ((244, 244, 240), (206, 24, 22),   (186, 20, 18),   "必理痛", "PAIN",     True),
        ((22, 132, 66),   (246, 244, 234), (248, 248, 240), "保濟丸", "HERBAL",   False),
        ((240, 198, 38),  (186, 24, 20),   (156, 18, 16),   "萬金油", "BALM",     False),
        ((244, 246, 248), (24, 86, 178),   (20, 68, 148),   "幸福傷風", "COLD",    True),
        ((232, 112, 22),  (248, 244, 234), (250, 248, 242), "維他命", "VIT C",    False),
        ((198, 24, 28),   (242, 204, 62),  (250, 242, 212), "活絡油", "OIL",      False),
        ((244, 246, 242), (24, 140, 82),   (18, 108, 62),   "止痛貼", "PATCH",    True),
        ((28, 88, 178),   (244, 246, 248), (248, 250, 252), "感冒靈", "FLU",      False),
        ((238, 226, 186), (192, 28, 24),   (168, 22, 18),   "人參精", "GINSENG",  False),
        ((246, 246, 244), (210, 28, 24),   (186, 24, 20),   "胃仙U",  "GASTRIC",  True),
        ((22, 148, 122),  (246, 248, 244), (250, 252, 248), "喉糖",   "LOZENGE",  False),
        ((228, 44, 52),   (248, 244, 238), (250, 248, 242), "白鳳丸", "TONIC",    False),
        ((236, 244, 232), (28, 134, 64),   (20, 102, 48),   "藥膏",   "CREAM",    True),
        ((244, 208, 52),  (26, 82, 162),   (22, 64, 134),   "維B丸",  "VIT B",    False),
        ((178, 30, 24),   (238, 198, 72),  (248, 236, 188), "驅風油", "MEDICATED",False),
    ]
    f_cjk = get_font(48, serif=True)
    f_eng = get_font(24, serif=False)

    for idx, (bg, band, tcol, cjk, eng, has_cross) in enumerate(specs):
        r, c = idx // 4, idx % 4
        x0, y0 = c * cell, r * cell
        x1, y1 = x0 + cell, y0 + cell
        dr.rectangle([x0, y0, x1, y1], fill=bg)
        dr.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], outline=band, width=5)
        if has_cross:
            # Bold pharmaceutical header band + red/colored medical cross emblem
            dr.rectangle([x0 + 8, y0 + 10, x1 - 8, y0 + 62], fill=band)
            cx_m, cy_m = x0 + 46, y0 + 36
            dr.rectangle([cx_m - 16, cy_m - 5, cx_m + 16, cy_m + 5], fill=(250, 250, 248))
            dr.rectangle([cx_m - 5, cy_m - 16, cx_m + 5, cy_m + 16], fill=(250, 250, 248))
            dr.rectangle([x0 + 10, y1 - 46, x1 - 10, y1 - 10], fill=band)
        elif idx % 3 == 0:
            dr.rectangle([x0 + 8, y0 + 10, x1 - 8, y0 + 54], fill=band)
            dr.rectangle([x0 + 8, y1 - 46, x1 - 8, y1 - 10], fill=band)
        elif idx % 3 == 1:
            dr.rectangle([x0 + 8, y0 + 10, x1 - 8, y0 + 44], fill=band)
            dr.ellipse([x0 + cell // 2 - 22, y0 + 150, x0 + cell // 2 + 22, y0 + 194], fill=band)
        else:
            dr.rectangle([x0 + 10, y0 + 152, x1 - 10, y1 - 12], fill=band)
        _draw_text_centered(dr, cjk, f_cjk, x0 + cell * 0.5, y0 + cell * 0.44, tcol)
        eng_col = (250, 250, 248) if has_cross else (tcol if idx % 3 != 2 else bg)
        _draw_text_centered(dr, eng, f_eng, x0 + cell * 0.5, y0 + cell * 0.78 if has_cross else y0 + cell * 0.72, eng_col)

    arr = np.asarray(img, dtype=np.float32)
    n = fbm_noise(sz, sz, scales=(8, 24), seed=71)
    arr *= (0.94 + 0.08 * n[:, :, None])
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, "pharmacy_box_atlas.png"))
    print("  wrote pharmacy_box_atlas.png (crisp bright HK dispensary cartons)")


def gen_cafe_interior_textures():
    """Physical (non-emissive) warm HK Cha Chaan Teng wooden wainscot paneling + warm cream walls & menu plaques."""
    # 1. Warm aged cream upper wall + classic HK Cha Chaan Teng dark-teak wooden wainscot paneling (NO sterile green bathroom tile!)
    w, h = 1024, 512
    img = Image.new("RGB", (w, h), (206, 188, 152))
    dr = ImageDraw.Draw(img)
    # Subtle warm cream plaster/mirror-molding trim lines in upper dining wall
    for x in range(0, w, 128):
        dr.line([(x, 0), (x, int(h * 0.54))], fill=(154, 128, 92), width=3)
    dr.rectangle([0, 12, w, 24], fill=(116, 74, 42))
    # Warm vintage teak/walnut wooden wainscot paneling along lower dado (bottom ~46% of wall)
    dado_y = int(h * 0.54)
    dr.rectangle([0, dado_y, w, h], fill=(104, 62, 34))
    for x in range(0, w, 44):
        dr.line([(x, dado_y), (x, h)], fill=(64, 36, 18), width=3)
        dr.line([(x + 6, dado_y + 14), (x + 6, h - 14)], fill=(124, 78, 44), width=2)
    # Recessed wooden wainscot panels & warm carved chair rail molding
    for px in range(18, w - 32, 168):
        dr.rectangle([px, dado_y + 24, px + 132, h - 22], outline=(58, 32, 16), width=5)
        dr.rectangle([px + 8, dado_y + 32, px + 124, h - 30], outline=(130, 82, 46), width=2)
    dr.rectangle([0, dado_y - 12, w, dado_y + 8], fill=(74, 40, 20))
    dr.rectangle([0, dado_y - 14, w, dado_y - 10], fill=(156, 108, 56))
    arr = np.asarray(img, dtype=np.float32)
    grime = fbm_noise(h, w, scales=(16, 48, 96), seed=81)
    arr *= (0.82 + 0.22 * grime[:, :, None])
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, "cafe_tile_wall.png"))

    # 2. Framed traditional hand-lettered HK Cha Chaan Teng menu plaques (2 variants)
    plaque_sets = [
        ("cafe_menu_plaque_0.png", "飲品精選", [
            "絲襪奶茶  $20", "港式鴛鴦  $20", "凍檸檬茶  $22", "紅豆冰    $26",
            "滾水蛋    $18", "阿華田    $20", "好立克    $20", "鹹檸七    $24",
        ], (216, 206, 178), (156, 26, 22)),
        ("cafe_menu_plaque_1.png", "全日特餐", [
            "菠蘿油    $14", "鮮油多士  $16", "法蘭西多  $28", "沙嗲牛麵  $38",
            "餐蛋公仔麵 $36", "乾炒牛河  $54", "叉燒煎蛋飯 $50", "咖喱牛腩  $56",
        ], (222, 198, 96), (146, 24, 20)),
    ]
    for fname, title, items, bg, fg in plaque_sets:
        pw, ph = 512, 384
        im = Image.new("RGB", (pw, ph), bg)
        d = ImageDraw.Draw(im)
        d.rectangle([10, 10, pw - 10, ph - 10], outline=(82, 34, 24), width=5)
        d.rectangle([18, 18, pw - 18, 72], fill=fg)
        _draw_text_centered(d, title, get_font(34, serif=True), pw / 2, 45, (238, 228, 196))
        f_item = get_font(24, serif=False)
        for i, line in enumerate(items):
            col_i = i // 4
            row_i = i % 4
            ix = 30 + col_i * 238
            iy = 96 + row_i * 68
            d.text((ix, iy), line, font=f_item, fill=(36, 32, 28) if i % 2 else fg)
        arr = np.asarray(im, dtype=np.float32)
        n = fbm_noise(ph, pw, scales=(12, 36), seed=83)
        arr *= (0.84 + 0.18 * n[:, :, None])
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, fname))
    print("  wrote cafe_tile_wall.png & cafe_menu_plaque_0/1.png")


def gen_corridor_diverse_textures():
    """Corrugated shutters (2 weathered variants), lobby mailboxes, watch repair, posters, magazine rack."""
    # 1. Weathered galvanized grey corrugated shutter
    for fname, tint, seed in (
        ("corrugated_shutter.png", (1.02, 1.00, 0.96), 55),
        ("corrugated_shutter_green.png", (0.72, 0.88, 0.78), 59),
    ):
        w, h = 512, 512
        arr = np.zeros((h, w, 3), dtype=np.float32)
        y = np.arange(h, dtype=np.float32)[:, None]
        slat = 0.5 + 0.5 * np.sin(y * (2.0 * math.pi / 16.0))
        seam = ((y % 16.0) < 2.2).astype(np.float32)
        base = 72.0 + slat * 34.0 - seam * 38.0
        n = fbm_noise(h, w, scales=(12, 32, 96), seed=seed)
        st = vertical_streaks(h, w, seed=seed + 1, strength=0.82)
        bottom_grime = np.power(np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None], 2.2) * 0.50
        val = base * (0.74 + 0.36 * n) * (1.0 - st * 0.38 - bottom_grime)
        arr[:, :, 0] = val * tint[0]
        arr[:, :, 1] = val * tint[1]
        arr[:, :, 2] = val * tint[2]
        rust = np.clip((n - 0.50) * 3.0 * (bottom_grime * 2.2 + 0.18), 0.0, 0.75)
        arr[:, :, 0] = arr[:, :, 0] * (1 - rust) + 92 * rust
        arr[:, :, 1] = arr[:, :, 1] * (1 - rust) + 46 * rust
        arr[:, :, 2] = arr[:, :, 2] * (1 - rust) + 26 * rust
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, fname))

    # 2. Small HK pharmacy window promotional poster (opaque paper card)
    w, h = 384, 512
    im = Image.new("RGB", (w, h), (208, 182, 52))
    d = ImageDraw.Draw(im)
    d.rectangle([10, 10, w - 10, h - 10], outline=(168, 28, 22), width=8)
    d.rectangle([20, 20, w - 20, 130], fill=(168, 28, 22))
    _draw_text_centered(d, "特價優惠", get_font(56, serif=True), w / 2, 75, (238, 224, 150))
    _draw_text_centered(d, "正貨保證", get_font(48, serif=True), w / 2, 220, (24, 96, 52))
    _draw_text_centered(d, "中西成藥", get_font(44, serif=True), w / 2, 310, (152, 24, 22))
    _draw_text_centered(d, "SALE", get_font(52, serif=False), w / 2, 420, (32, 34, 36))
    im.save(os.path.join(OUT_DIR, "shop_window_poster.png"))

    # 3. Tong Lau lobby stainless steel mailbox bank
    w, h = 512, 512
    im = Image.new("RGB", (w, h), (138, 142, 140))
    d = ImageDraw.Draw(im)
    for r in range(6):
        for c in range(4):
            x0, y0 = 16 + c * 120, 20 + r * 78
            d.rectangle([x0, y0, x0 + 112, y0 + 70], fill=(158, 162, 160), outline=(52, 54, 54), width=3)
            d.rectangle([x0 + 14, y0 + 14, x0 + 98, y0 + 24], fill=(28, 30, 30))
            d.rectangle([x0 + 44, y0 + 38, x0 + 68, y0 + 52], fill=(210, 205, 190), outline=(70, 70, 70))
    im.save(os.path.join(OUT_DIR, "lobby_mailboxes.png"))

    # 4. Magazine / Newspaper rack texture (for single convenience store & kiosk)
    w, h = 512, 512
    im = Image.new("RGB", (w, h), (58, 60, 62))
    d = ImageDraw.Draw(im)
    rng = random.Random(91)
    pals = [(178, 34, 28), (36, 92, 156), (206, 174, 48), (212, 208, 198), (34, 128, 72), (168, 78, 34)]
    for r in range(4):
        y0 = 12 + r * 124
        d.rectangle([0, y0 + 104, w, y0 + 116], fill=(112, 116, 118))
        for c in range(5):
            x0 = 12 + c * 98
            bg = rng.choice(pals)
            acc = rng.choice(pals)
            d.rectangle([x0, y0, x0 + 84, y0 + 104], fill=bg, outline=(36, 38, 40), width=2)
            d.rectangle([x0 + 4, y0 + 6, x0 + 80, y0 + 28], fill=acc)
            d.rectangle([x0 + 8, y0 + 36, x0 + 76, y0 + 84], fill=(212, 208, 198))
    im.save(os.path.join(OUT_DIR, "kiosk_magazines.png"))
    print("  wrote shutter variants, window poster, lobby mailboxes, kiosk magazines")


# ---------------------------------------------------------------------------
# 3. AUTHENTIC HONG KONG SIGNBOARD TEXTURE ENGINE (HOLLOW NEON + BANDED LIGHTBOX)
# ---------------------------------------------------------------------------
def _draw_text_centered(draw, text, font, cx, cy, fill, stroke_width=0, stroke_fill=None):
    bb = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = cx - tw / 2 - bb[0]
    y = cy - th / 2 - bb[1]
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)


def _draw_spaced_horizontal(draw, text, font, x0, x1, cy, fill, stroke_width=0, stroke_fill=None):
    chars = list(text)
    if not chars:
        return
    if len(chars) == 1:
        _draw_text_centered(draw, text, font, (x0 + x1) / 2, cy, fill, stroke_width, stroke_fill)
        return
    widths = []
    for ch in chars:
        bb = draw.textbbox((0, 0), ch, font=font, stroke_width=stroke_width)
        widths.append(bb[2] - bb[0])
    total_w = sum(widths)
    avail = (x1 - x0) - total_w
    gap = avail / max(1, len(chars) - 1)
    if gap < 0:
        _draw_text_centered(draw, text, font, (x0 + x1) / 2, cy, fill, stroke_width, stroke_fill)
        return
    cx_cur = x0
    for ch, cw in zip(chars, widths):
        _draw_text_centered(draw, ch, font, cx_cur + cw / 2, cy, fill, stroke_width, stroke_fill)
        cx_cur += cw + gap


def _draw_vertical_cjk(draw, text, font, cx, y0, y1, fill, stroke_width=0, stroke_fill=None):
    chars = list(text)
    n = len(chars)
    if n == 0:
        return
    step = (y1 - y0) / n
    for i, ch in enumerate(chars):
        cy = y0 + (i + 0.5) * step
        _draw_text_centered(draw, ch, font, cx, cy, fill, stroke_width, stroke_fill)


def _fit_font_h(text, max_w, max_h, serif=True, min_sz=20):
    lo, hi = min_sz, int(max_h * 1.15)
    best = lo
    tmp = ImageDraw.Draw(Image.new("L", (4, 4)))
    while lo <= hi:
        mid = (lo + hi) // 2
        f = get_font(mid, serif=serif)
        bb = tmp.textbbox((0, 0), text, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= max_w and th <= max_h:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    return get_font(best, serif=serif)


def _fit_font_v(text, max_w, max_h, serif=True, min_sz=20):
    n = max(1, len(text))
    cell_h = max_h / n
    lo, hi = min_sz, int(min(max_w, cell_h) * 1.1)
    best = lo
    tmp = ImageDraw.Draw(Image.new("L", (4, 4)))
    while lo <= hi:
        mid = (lo + hi) // 2
        f = get_font(mid, serif=serif)
        ok = True
        for ch in text:
            bb = tmp.textbbox((0, 0), ch, font=f)
            if (bb[2] - bb[0]) > max_w or (bb[3] - bb[1]) > cell_h * 0.94:
                ok = False
                break
        if ok:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    return get_font(best, serif=serif)


def _apply_weathering_frame(arr_rgb, seed, grime_amt=0.44, rust_amt=0.58, edge_dark=0.38):
    """Adds authentic crusty dark corroded galvanized metal bezel, aged yellowed-sepia grime,
    soft dark corner/border vignette, and SHARP vertical rust-drip streaks from corroded top rivets!"""
    h, w, _ = arr_rgb.shape
    n = fbm_noise(h, w, scales=(10, 28, 84), seed=seed)
    n_fine = fbm_noise(h, w, scales=(4, 12, 32), seed=seed + 71)
    st = vertical_streaks(h, w, seed=seed + 13, strength=1.25)

    # Soft dark corner/border vignette + tight corroded bezel frame lip
    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    edge_y = np.power(np.abs(yy), 5.0)
    edge_x = np.power(np.abs(xx), 5.0)
    corner = np.clip((xx * xx + yy * yy) * 0.65 - 0.38, 0.0, 1.0)
    edge = np.clip(np.maximum(edge_y, edge_x) + corner * 0.55, 0.0, 1.0)

    # Mottled aged dirty water-stained grime & crisp damp vertical streaks (35-50% corner/border darkening — never pitch-black!)
    dark = 1.0 - np.clip(grime_amt * (0.28 * n + 0.42 * st + 0.14 * n_fine) + edge * (edge_dark * 0.85), 0.0, 0.54)
    out = arr_rgb * dark[:, :, None]

    # Aged dirty warm nicotine-sepia grime patina along wet acrylic & rusted bezels
    sepia_pat = np.clip((0.46 * n + 0.56 * st - 0.26) * 1.35, 0.0, 1.0) * min(0.42, grime_amt * 0.72)
    sepia_col = np.array([108.0, 86.0, 56.0], dtype=np.float32)
    out = out * (1.0 - sepia_pat[:, :, None] * 0.52) + sepia_col[None, None, :] * (sepia_pat[:, :, None] * 0.48)

    # Sharp crusty rust specks & peeling frame paint right along metal frame seam + narrow vertical streaks
    rust_zone = np.clip((edge * 1.28 + st * 0.52) * n * 2.05 - 0.30, 0.0, 1.0) * rust_amt
    rust_col = np.array([86.0, 38.0, 16.0], dtype=np.float32)
    out = out * (1.0 - rust_zone[:, :, None]) + rust_col[None, None, :] * rust_zone[:, :, None]

    # Peeling frame paint chips along all 4 corners + corroded border edges
    rng_ch = np.random.default_rng(seed + 409)
    chip_col = np.array([42.0, 24.0, 14.0], dtype=np.float32)
    for cy_c, cx_c in ((0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)):
        if rng_ch.random() < 0.88:
            rad_c = int(min(w, h) * rng_ch.uniform(0.042, 0.082))
            y0c, y1c = max(0, cy_c - rad_c), min(h, cy_c + rad_c)
            x0c, x1c = max(0, cx_c - rad_c), min(w, cx_c + rad_c)
            sub_y, sub_x = np.ogrid[y0c:y1c, x0c:x1c]
            dist = np.sqrt((sub_y - cy_c) ** 2 + (sub_x - cx_c) ** 2) / max(1.0, float(rad_c))
            chip_m = np.clip((1.0 - dist - 0.14 + (n[y0c:y1c, x0c:x1c] - 0.5) * 0.65) * 4.5, 0.0, 0.88)
            out[y0c:y1c, x0c:x1c, :] = (
                out[y0c:y1c, x0c:x1c, :] * (1.0 - chip_m[:, :, None])
                + chip_col[None, None, :] * chip_m[:, :, None]
            )

    # Thick crusty dark corroded galvanized steel bezel frame rim with metallic edge highlight
    bw = max(13, min(w, h) // 21)
    out[:bw, :, :] *= 0.14
    out[-bw:, :, :] *= 0.14
    out[:, :bw, :] *= 0.14
    out[:, -bw:, :] *= 0.14
    # Subtle oxidized galvanized steel inner lip ridge right inside bezel
    out[bw:bw + 3, bw:-bw, :] = out[bw:bw + 3, bw:-bw, :] * 0.45 + np.array([72.0, 54.0, 38.0], dtype=np.float32) * 0.55
    out[-bw - 3:-bw, bw:-bw, :] = out[-bw - 3:-bw, bw:-bw, :] * 0.45 + np.array([62.0, 44.0, 30.0], dtype=np.float32) * 0.55
    # Sharp tight corroded lip right inside the bezel
    crust = np.clip((edge * 1.52 - 0.40 + (n - 0.5) * 0.52) * 3.0, 0.0, 1.0) * min(0.95, rust_amt)
    crust_col = np.array([50.0, 19.0, 8.0], dtype=np.float32)
    out = out * (1.0 - crust[:, :, None] * 0.80) + crust_col[None, None, :] * (crust[:, :, None] * 0.80)

    # Corroded galvanized steel rivets along ALL 4 borders + SHARP dark vertical rainwater rust-drip streaks!
    n_bolts = max(6, w // 92)
    rust_drip_dark = np.array([54.0, 21.0, 8.0], dtype=np.float32)
    for bi in range(n_bolts):
        bx = int((bi + 0.5) * w / n_bolts)
        for by in (bw + 5, h - bw - 6):
            y0, y1 = max(0, by - 6), min(h, by + 7)
            x0, x1 = max(0, bx - 6), min(w, bx + 7)
            out[y0:y1, x0:x1, :] *= 0.14
            # Subtle raised corroded rivet center glint
            if 1 <= by < h - 1 and 1 <= bx < w - 1:
                out[by - 2:by + 2, bx - 2:bx + 2, :] = np.array([68.0, 48.0, 34.0], dtype=np.float32)
        drip_len = int(h * (0.42 + 0.48 * ((bi * 37 + seed) % 10) / 10.0))
        half_w = 5 + (bi % 3) * 2
        for dy in range(drip_len):
            yy_i = bw + 5 + dy
            if yy_i < h:
                t_d = dy / max(1.0, float(drip_len))
                fade = (1.0 - t_d) ** 0.85
                wob = int(round(math.sin(dy * 0.055 + bi * 2.3) * 2.2))
                cur_hw = max(1, int(half_w * (1.0 - 0.52 * t_d)))
                # Soft rust halo + sharp dark core rainwater streak
                hx0, hx1 = max(0, bx + wob - cur_hw - 3), min(w, bx + wob + cur_hw + 4)
                out[yy_i, hx0:hx1, :] = out[yy_i, hx0:hx1, :] * (1.0 - 0.34 * fade) + rust_col * (0.34 * fade)
                x0, x1 = max(0, bx + wob - cur_hw), min(w, bx + wob + cur_hw + 1)
                out[yy_i, x0:x1, :] = out[yy_i, x0:x1, :] * (1.0 - 0.86 * fade) + rust_drip_dark * (0.68 * fade)
    # Side vertical bezel rivets
    n_sbolts = max(3, h // 110)
    for si in range(n_sbolts):
        by = int((si + 0.5) * h / n_sbolts)
        for bx in (bw + 5, w - bw - 6):
            y0, y1 = max(0, by - 5), min(h, by + 6)
            x0, x1 = max(0, bx - 5), min(w, bx + 6)
            out[y0:y1, x0:x1, :] *= 0.16

    return np.clip(out, 0, 255)


def acrylic(
    base, seed, vertical=False, warm_white=False, grime_amt=0.58, rust_amt=0.80,
    dim_tube_idx=None, tint_rgb=None, top_streak_boost=1.0, corner_grime_boost=1.0, emit_scale=1.0,
):
    """Aged 40-year-old Mong Kok backlit acrylic sheet with per-sign color temperature & patina:
      - Varied fluorescent temperatures per sign via tint_rgb (warm aged ivory, cool yellowed-white,
        cool grey-white fluorescent, warm amber, etc. — kills uniform peach-orange look!)
      - Heavy rainwater streaks, corner grime & dark rust-brown corrosion bleeding inward from frame.
    """
    raw = np.asarray(base, dtype=np.float32)
    h, w = raw.shape[:2]
    aged = _apply_weathering_frame(
        raw, seed,
        grime_amt=0.28 if warm_white else max(0.46, grime_amt * 0.78),
        rust_amt=0.54 if warm_white else max(0.80, rust_amt),
        edge_dark=0.22 if warm_white else 0.46,
    )
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    min_dim = float(min(w, h))
    edge = np.minimum.reduce((xx, w - 1 - xx, yy, h - 1 - yy)) / min_dim
    top_d = yy / max(1.0, float(h))
    bot_d = (h - 1.0 - yy) / max(1.0, float(h))

    grains = fbm_noise(h, w, scales=(3, 8, 20, 48), weights=(0.24, 0.28, 0.28, 0.20), seed=seed + 27)
    blotch = fbm_noise(h, w, scales=(12, 32, 80), weights=(0.40, 0.38, 0.22), seed=seed + 91)
    stain = vertical_streaks(h, w, seed=seed + 12, strength=(0.85 if warm_white else 1.75 * top_streak_boost))

    # Crisp rusty corrosion & rainwater drip bleed inward from corroded steel bezel (16-24% border reach!)
    bleed_reach = 0.105 if warm_white else 0.195
    frame_bleed = np.clip((bleed_reach - edge) / bleed_reach + (grains - 0.50) * 0.76, 0.0, 1.0)
    frame_bleed = np.power(frame_bleed, 1.65)
    top_reach = 0.24 * min(1.35, top_streak_boost)
    top_bleed = np.clip((top_reach - top_d) / top_reach + (stain - 0.34) * 0.95 + (grains - 0.50) * 0.54, 0.0, 1.0)
    top_bleed = np.power(top_bleed, 1.70) * (0.42 if warm_white else min(0.92, 0.76 * top_streak_boost))
    bot_bleed = np.clip((0.16 - bot_d) / 0.16 + (grains - 0.48) * 0.65, 0.0, 1.0)
    bot_bleed = np.power(bot_bleed, 1.85) * (0.30 if warm_white else 0.62)
    rust_bleed = np.clip(np.maximum.reduce((frame_bleed * (0.48 if warm_white else 0.80), top_bleed, bot_bleed)), 0.0, 1.0)

    # Authentic 24-36% dingy corner grime vignette (keeps center & lettering bright crisp dirty ivory, darkens outer corners!)
    yn = (yy / max(1.0, float(h - 1))) * 2.0 - 1.0
    xn = (xx / max(1.0, float(w - 1))) * 2.0 - 1.0
    corner_vig = np.clip((xn * xn * 0.65 + yn * yn * 0.65) - 0.46, 0.0, 1.0)
    corner_vig = np.power(corner_vig, 1.45) * (0.18 if warm_white else min(0.46, 0.34 * corner_grime_boost))

    # Uneven horizontal fluorescent tube dimming (brighter center bands, subtle corner & ballast falloff!)
    axis = xx / max(1.0, float(w)) if vertical else yy / max(1.0, float(h))
    cross_axis = yy / max(1.0, float(h)) if vertical else xx / max(1.0, float(w))
    center_boost = 0.88 + 0.16 * np.exp(-((axis - 0.50) ** 2) / 0.16)
    tube_bands = (0.84 + 0.18 * np.sin(axis * 2.0 * math.pi * 2.0 - math.pi * 0.5)) * center_boost
    burnt_end = np.exp(-((cross_axis - (0.11 if seed % 2 == 0 else 0.89)) ** 2) / 0.045) * (0.20 if not warm_white else 0.08)
    tube_bands *= (1.0 - burnt_end)
    if dim_tube_idx is not None:
        tube_dim = np.exp(-((axis - (0.28 if dim_tube_idx == 0 else 0.72)) ** 2) / 0.048)
        tube_bands *= (1.0 - 0.24 * tube_dim)
    dirty_spots = np.clip((blotch - 0.54) * 2.4, 0.0, 1.0) * (0.14 if warm_white else 0.28)

    trans = np.clip((aged.mean(2) + 1.0) / (raw.mean(2) + 1.0), 0.0, 1.0)
    light = tube_bands * (1.0 - 0.18 * stain - dirty_spots * 0.36) + 0.06 * (grains - 0.5)
    light *= (1.0 - 0.28 * rust_bleed - 0.36 * corner_vig - 0.24 * np.maximum(0.0, 0.84 - trans))
    light = np.clip(light, 0.32 if warm_white else 0.26, 1.00) * emit_scale

    # Paint/ink transmission mask: dark calligraphy stays crisp & opaque; red ink glows deep crimson!
    lum = raw.mean(2)
    ink = np.clip((182.0 - lum) / 88.0, 0.0, 1.0)[..., None]
    if tint_rgb is not None:
        parchment_rgb = np.array(tint_rgb, dtype=np.float32)
    else:
        parchment_rgb = np.array([252.0, 246.0, 234.0], dtype=np.float32) if warm_white else np.array([254.0, 220.0, 148.0], dtype=np.float32)
    rust_stain_rgb = np.array([78.0, 38.0, 16.0], dtype=np.float32)
    dirty_corner_rgb = np.array([124.0, 96.0, 56.0], dtype=np.float32)
    soot_spot_rgb = np.array([106.0, 82.0, 50.0], dtype=np.float32)

    # Tight top/bottom rainwater grime water-stain gradient along corroded frame lips (keeps lettering bright & readable!)
    top_grime_g = np.power(np.clip((0.14 - top_d) / 0.14, 0.0, 1.0), 1.65) * (0.16 if warm_white else 0.34)
    bot_grime_g = np.power(np.clip((0.12 - bot_d) / 0.12, 0.0, 1.0), 1.70) * (0.14 if warm_white else 0.30)
    water_edge_g = np.clip((top_grime_g + bot_grime_g) * (0.55 + 0.45 * stain), 0.0, 0.52)

    # Crisp weathered off-white/ivory acrylic with rusted steel edge bleed & subtle grime blotches!
    acrylic_col = parchment_rgb[None, None, :] * (1.0 - rust_bleed[..., None] * 0.44) + rust_stain_rgb[None, None, :] * (rust_bleed[..., None] * 0.44)
    acrylic_col = acrylic_col * (1.0 - corner_vig[..., None] * 0.34) + dirty_corner_rgb[None, None, :] * (corner_vig[..., None] * 0.28)
    acrylic_col = acrylic_col * (1.0 - dirty_spots[..., None] * 0.28) + soot_spot_rgb[None, None, :] * (dirty_spots[..., None] * 0.24)
    acrylic_col = acrylic_col * (1.0 - water_edge_g[..., None] * 0.38) + soot_spot_rgb[None, None, :] * (water_edge_g[..., None] * 0.20)

    # Red ink transmits rich dark backlit crimson (~0.45), black ink stays crisp dark (~0.13)
    redness = np.clip((raw[:, :, 0] - np.maximum(raw[:, :, 1], raw[:, :, 2])) / 110.0, 0.0, 1.0)[..., None]
    ink_rgb = raw * (0.13 + 0.42 * redness)
    rgb = (1.0 - ink) * acrylic_col + ink * ink_rgb

    emit = rgb * light[..., None]
    emit[edge < 0.036] = 0.0

    # Aged diffuse face matches per-sign acrylic tint + crusty dark rust-brown frame bleed!
    diff = raw * 0.36 + aged * 0.64
    diff = diff * (1.0 - rust_bleed[..., None] * 0.64) + rust_stain_rgb[None, None, :] * (rust_bleed[..., None] * 0.64)
    diff *= (1.0 - corner_vig[..., None] * 0.34 - dirty_spots[..., None] * 0.28)
    return diff, emit


def write_contours(name, mask):
    # Coordinates relative to the sign centre, Y up. Preserve counters in the cast glyphs.
    a = np.asarray(mask)
    h,w = a.shape
    paths,_ = cv2.findContours((a>127).astype('uint8'),cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    outlines = []
    for path in paths:
        points = cv2.approxPolyDP(path, .96, True).reshape(-1,2)
        if len(points) >= 3:
            outlines.append([[round(x/w-.5,6),round(.5-y/h,6)] for x,y in points])
    with open(os.path.join(OUT_DIR,name+'.json'),'w') as f:
        json.dump(outlines,f)


def pharmacy_cards():
    for i,(label,price) in enumerate((("正貨","保證"),("花旗參","$88"),("涼茶","$12"),("特價","八折"),("藥油","$38"),("燕窩","$168"))):
        red,gold = (171,18,14),(255,215,106)
        if i%2:
            red,gold = gold,red
        im = Image.new("RGB",(300,360),red)
        dr = ImageDraw.Draw(im)
        dr.rectangle((9,9,290,350),outline=gold,width=5)
        _draw_text_centered(dr,label,get_font(78),150,85,gold)
        dr.rectangle((22,154,278,332),fill=gold)
        _draw_text_centered(dr,price,get_font(100,False),150,238,red)
        im.save(os.path.join(OUT_DIR,f"offer_{i}.png"))


def make_lightbox_sign(
    name, cjk, eng="", orientation="H",
    w=1024, h=384,
    bg_rgb=(228, 218, 194),
    cjk_rgb=(162, 22, 20),
    eng_rgb=(26, 38, 34),
    emit_rgb=(234, 224, 196),
    border_rgb=None,
    serif=True,
    grime=0.48,
    rust=0.44,
    bulb_bands=2,
    aged_yellow=0.0,
    dim_tube_idx=None,
    top_streak_boost=1.0,
    corner_grime_boost=1.0,
    emit_scale=0.84,
    seed=100,
):
    """Heavily weathered backlit acrylic lightbox sign:
      - Strong internal horizontal (or vertical) fluorescent tube banding (±24% modulation)
      - Heavy dark frame-lip vignette (30-40% darker around perimeter & corners)
      - Corner bolt rust drips & dirty aged acrylic patina (never clips flat white!)
    """
    base = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(base)

    pad = max(18, min(w, h) // 15)
    if border_rgb:
        dr.rectangle([pad // 2, pad // 2, w - pad // 2, h - pad // 2], outline=border_rgb, width=max(4, min(w, h) // 65))

    ink_mask = Image.new("L", (w, h), 0)
    mdr = ImageDraw.Draw(ink_mask)

    if orientation == "H":
        if eng:
            cjk_h = (h - 2 * pad) * 0.64
            eng_h = (h - 2 * pad) * 0.24
            f_cjk = _fit_font_h(cjk, (w - 2 * pad) * 0.90, cjk_h, serif=serif)
            f_eng = _fit_font_h(eng, (w - 2 * pad) * 0.88, eng_h, serif=False, min_sz=16)
            cy_cjk = pad + cjk_h * 0.50
            cy_eng = h - pad - eng_h * 0.45
            _draw_spaced_horizontal(dr, cjk, f_cjk, pad + w * 0.04, w - pad - w * 0.04, cy_cjk, cjk_rgb)
            _draw_spaced_horizontal(mdr, cjk, f_cjk, pad + w * 0.04, w - pad - w * 0.04, cy_cjk, 255)
            _draw_text_centered(dr, eng, f_eng, w / 2, cy_eng, eng_rgb)
            _draw_text_centered(mdr, eng, f_eng, w / 2, cy_eng, 235)
        else:
            f_cjk = _fit_font_h(cjk, (w - 2 * pad) * 0.88, (h - 2 * pad) * 0.82, serif=serif)
            _draw_spaced_horizontal(dr, cjk, f_cjk, pad + w * 0.05, w - pad - w * 0.05, h / 2, cjk_rgb)
            _draw_spaced_horizontal(mdr, cjk, f_cjk, pad + w * 0.05, w - pad - w * 0.05, h / 2, 255)
    else:
        if eng:
            lines = eng.split("\n")
            eng_zone = h * (0.20 if len(lines) == 1 else 0.27)
            cjk_y0, cjk_y1 = pad, h - pad - eng_zone
            f_cjk = _fit_font_v(cjk, (w - 2 * pad) * 0.86, cjk_y1 - cjk_y0, serif=serif)
            _draw_vertical_cjk(dr, cjk, f_cjk, w / 2, cjk_y0, cjk_y1, cjk_rgb)
            _draw_vertical_cjk(mdr, cjk, f_cjk, w / 2, cjk_y0, cjk_y1, 255)
            lh = eng_zone / len(lines)
            for idx, ln in enumerate(lines):
                f_eng = _fit_font_h(ln, (w - 2 * pad) * 0.90, lh * 0.82, serif=False, min_sz=16)
                cy = cjk_y1 + (idx + 0.5) * lh
                _draw_text_centered(dr, ln, f_eng, w / 2, cy, eng_rgb)
                _draw_text_centered(mdr, ln, f_eng, w / 2, cy, 235)
        else:
            f_cjk = _fit_font_v(cjk, (w - 2 * pad) * 0.86, (h - 2 * pad) * 0.92, serif=serif)
            _draw_vertical_cjk(dr, cjk, f_cjk, w / 2, pad, h - pad, cjk_rgb)
            _draw_vertical_cjk(mdr, cjk, f_cjk, w / 2, pad, h - pad, 255)

    diff_arr, emit_arr = acrylic(
        base, seed, vertical=(orientation == "V"), warm_white=False,
        grime_amt=max(0.50, grime), rust_amt=max(0.70, rust), dim_tube_idx=dim_tube_idx,
        tint_rgb=emit_rgb, top_streak_boost=top_streak_boost,
        corner_grime_boost=corner_grime_boost, emit_scale=emit_scale,
    )

    Image.fromarray(np.clip(diff_arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_diff.png"))
    Image.fromarray(np.clip(emit_arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_emit.png"))


def _hollow_neon_tubing(mask_im, tube_px=4, seed=200, punch_gaps=True):
    """Converts a solid bold glyph mask into AUTHENTIC HOLLOW / DOUBLE-OUTLINE GLASS NEON TUBING!
    Thick strokes become crisp double-outline perimeter tubes with DARK painted steel
    backing clearly visible INSIDE every thick character!
    Thin serifs/strokes remain crisp slender single tubes.
    Punches realistic 3-8 mm dark electrode separation gaps & black rubber boot sleeves
    at bends, corners, and stroke transitions!
    """
    w, h = mask_im.size
    m_bin = mask_im.point(lambda p: 255 if p > 110 else 0)

    # Erode by tube_px using iterative 3x3 MinFilter -> exact hollow interior cavity!
    eroded = m_bin
    steps = max(2, int(round(tube_px)))
    for _ in range(steps):
        eroded = eroded.filter(ImageFilter.MinFilter(size=3))

    # Hollow outline = outer mask minus eroded interior
    hollow = ImageChops.subtract(m_bin, eroded)
    hollow_arr = np.asarray(hollow, dtype=np.float32) / 255.0
    boot_arr = np.zeros((h, w), dtype=np.float32)

    # Punch authentic 3-8mm dark electrode separation / black rubber boot caps at tube bends & junctions
    if punch_gaps:
        ys, xs = np.nonzero(hollow_arr > 0.5)
        if len(xs) > 40:
            rng = random.Random(seed + 501)
            n_gaps = max(6, min(22, len(xs) // 1350))
            gap_r = max(4, int(tube_px * 1.25))
            gap_mask = Image.new("L", (w, h), 255)
            boot_mask = Image.new("L", (w, h), 0)
            gd = ImageDraw.Draw(gap_mask)
            bd = ImageDraw.Draw(boot_mask)
            chosen = []
            for _ in range(n_gaps * 3):
                if len(chosen) >= n_gaps:
                    break
                idx = rng.randrange(len(xs))
                gx, gy = int(xs[idx]), int(ys[idx])
                if any((gx - cx) ** 2 + (gy - cy) ** 2 < (gap_r * 5) ** 2 for cx, cy in chosen):
                    continue
                chosen.append((gx, gy))
                # Slightly elongated dark rubber electrode boot cap along random bend angle
                ang = rng.uniform(0.0, math.pi)
                dx = int(round(math.cos(ang) * gap_r * 0.9))
                dy = int(round(math.sin(ang) * gap_r * 0.9))
                gd.line([(gx - dx, gy - dy), (gx + dx, gy + dy)], fill=0, width=max(5, int(gap_r * 1.45)))
                bd.line([(gx - dx, gy - dy), (gx + dx, gy + dy)], fill=255, width=max(6, int(gap_r * 1.65)))
            gm = np.asarray(gap_mask.filter(ImageFilter.GaussianBlur(radius=0.9)), dtype=np.float32) / 255.0
            hollow_arr *= gm
            boot_arr = np.asarray(boot_mask.filter(ImageFilter.GaussianBlur(radius=1.0)), dtype=np.float32) / 255.0

    return Image.fromarray(np.clip(hollow_arr * 255, 0, 255).astype(np.uint8)), m_bin, boot_arr


def _thin_single_neon_tube(mask_im, erode_steps=1, seed=300):
    """Slims English lettering down to crisp slender bent glass neon tubing (no blocky fills!)."""
    m_bin = mask_im.point(lambda p: 255 if p > 110 else 0)
    # Try mild hollowing only if strokes are very wide, otherwise crisp thin single stroke
    er = m_bin
    for _ in range(max(1, erode_steps)):
        er = er.filter(ImageFilter.MinFilter(size=3))
    # If erosion leaves >= 25% of pixels, hollow it; else keep slimmed single tube!
    m_cnt = np.count_nonzero(np.asarray(m_bin) > 128)
    e_cnt = np.count_nonzero(np.asarray(er) > 128)
    if m_cnt > 0 and (e_cnt / m_cnt) > 0.28:
        out = ImageChops.subtract(m_bin, er)
    else:
        out = m_bin
    return out, m_bin


def make_neon_sign(
    name, cjk, eng="", orientation="H",
    w=1024, h=384,
    plate_rgb=(18, 24, 20),
    cjk_neon_rgb=(242, 34, 22),
    eng_neon_rgb=(24, 204, 96),
    border_neon_rgb=None,
    double_border=False,
    serif=True,
    seed=200,
):
    """Creates authentic dark weathered painted-metal Hong Kong neon signboard face:
      - <name>_diff.png: weathered rusted dark-enamel steel backing plate with riveted
        sheet seams, bolts, rain grime streaks, standoff drop-shadows under the glass
        letters, and subtle unlit painted electrode paths (65-75% stays dark metal!).
      - <name>_emit.png: TRUE HOLLOW / DOUBLE-OUTLINE GLASS NEON TUBING with bright
        narrow tubular plasma core, dark backing showing inside thick characters,
        unlit electrode bend-back gaps, and tight restrained halo spill!
    """
    # 1. Weathered dark painted enamel steel plate OR exposed dark rusted steel lattice/mesh backing
    plate = np.zeros((h, w, 3), dtype=np.float32)
    plate[:, :, 0] = plate_rgb[0] * 0.72
    plate[:, :, 1] = plate_rgb[1] * 0.72
    plate[:, :, 2] = plate_rgb[2] * 0.72
    if name in ("sign_seafood_hero", "sign_dragon_hero"):
        # Exposed DARK corroded ribbed/lattice steel backing (ZERO flat green paint/glow — ONLY neon tubes emit!)
        # Enhanced R7 corroded horizontal corrugated ribs, riveted panel seams & dark oxidized rust patina!
        yy_g, xx_g = np.mgrid[0:h, 0:w]
        grid_v = ((xx_g % 24) < 3).astype(np.float32)
        grid_h = ((yy_g % 18) < 4).astype(np.float32)
        corrug = 0.5 + 0.5 * np.sin(yy_g * (2.0 * math.pi / 18.0))
        brace_x = ((xx_g % (w // 5)) < 10).astype(np.float32)
        n_cor = fbm_noise(h, w, scales=(8, 24, 64), seed=seed + 61)
        st_cor = vertical_streaks(h, w, seed=seed + 62, strength=1.15)
        mesh_bar = np.clip(np.maximum(grid_v * 0.65, grid_h * 0.78) + brace_x * 0.95 + corrug * 0.35, 0.0, 1.0)
        rust_sf = np.clip((n_cor * 0.7 + st_cor * 0.5 - 0.36) * 2.4, 0.0, 1.0)
        plate[:, :, 0] = (7.0 + mesh_bar * 24.0) * (1.0 - 0.45 * rust_sf) + 42.0 * (0.45 * rust_sf)
        plate[:, :, 1] = (8.0 + mesh_bar * 21.0) * (1.0 - 0.45 * rust_sf) + 20.0 * (0.45 * rust_sf)
        plate[:, :, 2] = (7.5 + mesh_bar * 18.0) * (1.0 - 0.45 * rust_sf) + 11.0 * (0.45 * rust_sf)
    else:
        # Vertical & horizontal riveted sheet-metal seams
        for sx in range(w // 4, w, w // 4):
            plate[:, max(0, sx - 2):min(w, sx + 2), :] *= 0.45
        if h >= 512:
            for sy in range(h // 3, h, h // 3):
                plate[max(0, sy - 2):min(h, sy + 2), :, :] *= 0.45
    diff_arr = _apply_weathering_frame(plate, seed=seed, grime_amt=0.56, rust_amt=0.58, edge_dark=0.64)

    # 2. Render full glyph masks first
    cjk_raw = Image.new("L", (w, h), 0)
    eng_raw = Image.new("L", (w, h), 0)
    brd_mask = Image.new("L", (w, h), 0)
    dc = ImageDraw.Draw(cjk_raw)
    de = ImageDraw.Draw(eng_raw)
    db = ImageDraw.Draw(brd_mask)

    pad = max(28, min(w, h) // 10)

    # Segmented painted/inner-glow border line on backing with authentic 3-8mm electrode gaps & wire-tie clips!
    if border_neon_rgb is not None:
        m1 = max(14, min(w, h) // 24)
        bw1 = max(3, min(w, h) // 110)
        db.rectangle([m1, m1, w - m1, h - m1], outline=220, width=bw1)
        if double_border:
            m2 = m1 + max(13, min(w, h) // 25)
            db.rectangle([m2, m2, w - m2, h - m2], outline=190, width=max(2, bw1))
        # Dark electrode separation gaps at all 4 corner return bends + periodic tube joins & wire-tie clips
        gap_c = max(8, min(w, h) // 46)
        for cx_k, cy_k in ((m1, m1), (w - m1, m1), (w - m1, h - m1), (m1, h - m1)):
            db.ellipse([cx_k - gap_c, cy_k - gap_c, cx_k + gap_c, cy_k + gap_c], fill=0)
        # Periodic small dark wire-tie clips (~every 110px) and mid-span electrode breaks
        for gx in range(m1 + 115, w - m1 - 60, 115):
            clip_w = 10 if (gx // 115) % 3 == 0 else 4
            db.rectangle([gx - clip_w, m1 - 12, gx + clip_w, m1 + 12], fill=0)
            db.rectangle([gx - clip_w, h - m1 - 12, gx + clip_w, h - m1 + 12], fill=0)
        for gy in range(m1 + 115, h - m1 - 60, 115):
            clip_w = 10 if (gy // 115) % 3 == 0 else 4
            db.rectangle([m1 - 12, gy - clip_w, m1 + 12, gy + clip_w], fill=0)
            db.rectangle([w - m1 - 12, gy - clip_w, w - m1 + 12, gy + clip_w], fill=0)
        # Occasional dimmed/dead corner border segment on secondary signs
        rng_b = random.Random(seed + 9)
        if (seed % 4 == 2) and not name in ("sign_seafood_hero", "sign_dragon_hero"):
            db.rectangle([w - m1 - int(w * 0.28), m1 - 18, w - m1 + 18, m1 + int(h * 0.35)], fill=0)

    if orientation == "H":
        if eng:
            cjk_h = (h - 2 * pad) * 0.65
            eng_h = (h - 2 * pad) * 0.22
            f_cjk = _fit_font_h(cjk, (w - 2 * pad) * 0.88, cjk_h, serif=serif)
            f_eng = _fit_font_h(eng, (w - 2 * pad) * 0.86, eng_h, serif=False, min_sz=16)
            cy_cjk = pad + cjk_h * 0.48
            cy_eng = h - pad - eng_h * 0.40
            _draw_spaced_horizontal(dc, cjk, f_cjk, pad + w * 0.04, w - pad - w * 0.04, cy_cjk, 255)
            _draw_text_centered(de, eng, f_eng, w / 2, cy_eng, 255)
        else:
            f_cjk = _fit_font_h(cjk, (w - 2 * pad) * 0.86, (h - 2 * pad) * 0.80, serif=serif)
            _draw_spaced_horizontal(dc, cjk, f_cjk, pad + w * 0.05, w - pad - w * 0.05, h / 2, 255)
    else:
        if eng:
            lines = eng.split("\n")
            eng_zone = h * (0.19 if len(lines) == 1 else 0.25)
            cjk_y0, cjk_y1 = pad, h - pad - eng_zone
            f_cjk = _fit_font_v(cjk, (w - 2 * pad) * 0.82, cjk_y1 - cjk_y0, serif=serif)
            _draw_vertical_cjk(dc, cjk, f_cjk, w / 2, cjk_y0, cjk_y1, 255)
            lh = eng_zone / len(lines)
            for idx, ln in enumerate(lines):
                f_eng = _fit_font_h(ln, (w - 2 * pad) * 0.86, lh * 0.78, serif=False, min_sz=16)
                _draw_text_centered(de, ln, f_eng, w / 2, cjk_y1 + (idx + 0.5) * lh, 255)
        else:
            f_cjk = _fit_font_v(cjk, (w - 2 * pad) * 0.82, (h - 2 * pad) * 0.88, serif=serif)
            _draw_vertical_cjk(dc, cjk, f_cjk, w / 2, pad, h - pad, 255)

    if name in ("sign_seafood_hero", "sign_dragon_hero"):
        # Position the actual ink bounds, including descenders, before the tube filter.
        # Generous dark vertical gap between red CJK bottom (0.575) and emerald English top (0.675),
        # plus >= 60px pure dark margin above bottom green border tube (at y=0.963*h)!
        def band(mask, top, bottom):
            ink = mask.crop(mask.getbbox())
            strip = ink.resize((ink.width, round((bottom - top) * h)), Image.Resampling.LANCZOS)
            mask.paste(0, (0, 0, w, h))
            mask.paste(strip, ((w - strip.width) // 2, round(h * top)))
        band(cjk_raw, 0.115, 0.575)
        band(eng_raw, 0.675, 0.830)
        write_contours(name, cjk_raw)

    # 3. Build RICH FILLED BRUSH-STROKE GLASS NEON TUBING (Gold 03 — kills hollow serif double-outlines!)
    # Thick lush filled brush-stroke neon for CJK calligraphy with luminous centerline core & subtle electrode caps!
    tube_px = max(3, min(6, int(min(w, h) * 0.0105)))
    cjk_bin = cjk_raw.point(lambda p: 255 if p > 96 else 0)
    # Slightly plump brush-stroke weight (1-pass 3x3 MaxFilter on large signs) so strokes read as rich bent glass neon
    cjk_filled = cjk_bin.filter(ImageFilter.MaxFilter(size=3)) if min(w, h) >= 340 else cjk_bin
    boot_arr = np.zeros((h, w), dtype=np.float32)
    # Keep crisp slender English neon tubing (critical: JENEY LOBSTER SEAFOOD stays razor-sharp & unclipped!)
    eng_tube, eng_solid = _thin_single_neon_tube(eng_raw, erode_steps=max(2, tube_px - 1), seed=seed + 17)
    if name in ("sign_seafood_hero", "sign_dragon_hero"):
        # Use clean filled English glyph strokes (NOT hollow!) for ultra-legible JENEY LOBSTER SEAFOOD / GOLDEN DRAGON
        eng_tube = eng_raw.point(lambda p: 255 if p > 110 else 0)

    # Cast realistic standoff drop-shadow of glass tubes onto dark weathered steel backing!
    sh_dx, sh_dy = max(4, w // 180), max(5, h // 85)
    shad_c = ImageChops.offset(cjk_filled, sh_dx, sh_dy).filter(ImageFilter.GaussianBlur(radius=3.5))
    shad_arr = np.asarray(shad_c, dtype=np.float32) / 255.0
    diff_arr *= (1.0 - shad_arr[:, :, None] * 0.58)

    # Subtle unlit glass/painted backing trace directly under filled neon brush strokes
    tube_m = np.asarray(cjk_filled, dtype=np.float32) / 255.0
    diff_arr = diff_arr * (1.0 - tube_m[:, :, None] * 0.25) + np.array(cjk_neon_rgb, dtype=np.float32)[None, None, :] * (tube_m[:, :, None] * 0.24)

    # 4. Build rich FILLED brush-stroke glowing glass neon emission (hot centerline plasma core + rich internal spill!)
    def glass_brush_glow(stroke_im, rgb, halo_r=22, halo_amt=0.22):
        # Lush filled glass neon stroke body
        body = np.asarray(stroke_im.filter(ImageFilter.GaussianBlur(radius=1.15)), dtype=np.float32) / 255.0
        # Luminous hot plasma centerline core running down the middle of every thick brush stroke!
        core_im = stroke_im.filter(ImageFilter.MinFilter(size=3))
        if min(w, h) >= 420:
            core_im = core_im.filter(ImageFilter.MinFilter(size=3))
        core = np.asarray(core_im.filter(ImageFilter.GaussianBlur(radius=1.35)), dtype=np.float32) / 255.0
        # Rich luminous red/gold spill onto the dark corroded steel backing!
        halo_tight = np.asarray(stroke_im.filter(ImageFilter.GaussianBlur(radius=max(5, halo_r // 3))), dtype=np.float32) / 255.0
        halo_wide = np.asarray(stroke_im.filter(ImageFilter.GaussianBlur(radius=halo_r)), dtype=np.float32) / 255.0
        col = np.array(rgb, dtype=np.float32)[None, None, :]
        hot = np.clip(col * 0.78 + 255.0 * 0.22, 0, 255)
        out = (
            col * (body[:, :, None] * 1.00 + halo_tight[:, :, None] * (halo_amt * 0.95) + halo_wide[:, :, None] * halo_amt)
            + (hot - col) * (core[:, :, None] * 0.50)
        )
        return out

    emit = np.zeros((h, w, 3), dtype=np.float32)
    if name in ("sign_seafood_hero", "sign_dragon_hero"):
        # RICH FILLED BRUSH-STROKE RED NEON 海鮮酒家 + luminous red spill onto dark corrugated steel backing,
        # strictly masked above y=0.635*h so ZERO red spill touches emerald JENEY LOBSTER SEAFOOD!
        cjk_glow = glass_brush_glow(cjk_filled, cjk_neon_rgb, halo_r=24, halo_amt=0.22)
        yy_m = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        cjk_zone_mask = np.clip((0.640 - yy_m) / 0.045, 0.0, 1.0)
        emit += cjk_glow * cjk_zone_mask[:, :, None]
        if eng:
            # Razor-sharp emerald-green neon lettering for JENEY LOBSTER SEAFOOD (ZERO halo bleed below baseline!)
            eng_body = np.asarray(eng_tube.filter(ImageFilter.GaussianBlur(radius=0.55)), dtype=np.float32) / 255.0
            eng_core = np.asarray(eng_tube.filter(ImageFilter.MinFilter(size=3)).filter(ImageFilter.GaussianBlur(radius=0.45)), dtype=np.float32) / 255.0
            e_col = np.array(eng_neon_rgb, dtype=np.float32)[None, None, :]
            e_hot = np.clip(e_col * 0.72 + 255.0 * 0.28, 0, 255)
            emit += e_col * (eng_body[:, :, None] * 1.00) + (e_hot - e_col) * (eng_core[:, :, None] * 0.48)
        assert not emit[int(0.855 * h):].any(), "English below protected baseline"
        # Main border is real 3D bent glass neon tubing in build.py -> ZERO flat green border emission on backing!
    else:
        emit += glass_brush_glow(cjk_filled, cjk_neon_rgb, halo_r=max(14, min(w, h) // 20), halo_amt=0.18)
        if eng:
            emit += glass_brush_glow(eng_tube, eng_neon_rgb, halo_r=max(8, min(w, h) // 34), halo_amt=0.08)
        if border_neon_rgb is not None:
            emit += glass_brush_glow(brd_mask, border_neon_rgb, halo_r=max(8, min(w, h) // 32), halo_amt=0.06) * 0.42

    Image.fromarray(np.clip(diff_arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_diff.png"))
    Image.fromarray(np.clip(emit, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_emit.png"))


def make_pawn_emblem_plate(name="hk_pawn_ya_plate", size=768):
    """Generates authentic traditional Hong Kong pawnshop round-coin-with-square-hole ('方孔錢')
    and HOLLOW / DOUBLE-OUTLINE glass neon '押' centerpiece on dark weathered riveted steel backing!
    Includes crisp bent-glass square coin-hole border with dark electrode return-bend gaps.
    """
    mask_raw = Image.new("L", (size, size), 0)
    dm = ImageDraw.Draw(mask_raw)
    f = get_font(int(size * 0.48), serif=True)
    _draw_text_centered(dm, "押", f, size / 2, size / 2, 255)

    # Traditional Chinese coin SQUARE CENTER HOLE ('方孔') neon frame around '押'
    sq_mask = Image.new("L", (size, size), 0)
    dsq = ImageDraw.Draw(sq_mask)
    m_sq = int(size * 0.215)
    dsq.rounded_rectangle([m_sq, m_sq, size - m_sq, size - m_sq], radius=14, outline=255, width=10)
    # Dark electrode return-bend gaps at the 4 corners & mid-bottom of the square coin hole
    g_r = 12
    for gx, gy in ((m_sq, m_sq), (size - m_sq, m_sq), (size - m_sq, size - m_sq), (m_sq, size - m_sq), (size // 2, size - m_sq)):
        dsq.ellipse([gx - g_r, gy - g_r, gx + g_r, gy + g_r], fill=0)

    # Subtle radial coin rim relief groove
    rim_mask = Image.new("L", (size, size), 0)
    drim = ImageDraw.Draw(rim_mask)
    drim.ellipse([int(size * 0.055), int(size * 0.055), int(size * 0.945), int(size * 0.945)], outline=255, width=6)

    # Hollow double-outline glass neon tube for '押'
    tube_im, _, boot_arr = _hollow_neon_tubing(mask_raw, tube_px=6, seed=777, punch_gaps=True)
    body = np.asarray(tube_im.filter(ImageFilter.GaussianBlur(radius=1.0)), dtype=np.float32) / 255.0
    core = np.asarray(tube_im.filter(ImageFilter.MinFilter(size=3)).filter(ImageFilter.GaussianBlur(radius=0.7)), dtype=np.float32) / 255.0
    halo = np.asarray(tube_im.filter(ImageFilter.GaussianBlur(radius=20)), dtype=np.float32) / 255.0
    shad = np.asarray(ImageChops.offset(tube_im, 6, 8).filter(ImageFilter.GaussianBlur(radius=3.5)), dtype=np.float32) / 255.0

    sq_body = np.asarray(sq_mask.filter(ImageFilter.GaussianBlur(radius=1.0)), dtype=np.float32) / 255.0
    sq_core = np.asarray(sq_mask.filter(ImageFilter.MinFilter(size=3)).filter(ImageFilter.GaussianBlur(radius=0.6)), dtype=np.float32) / 255.0
    sq_halo = np.asarray(sq_mask.filter(ImageFilter.GaussianBlur(radius=14)), dtype=np.float32) / 255.0
    sq_shad = np.asarray(ImageChops.offset(sq_mask, 5, 6).filter(ImageFilter.GaussianBlur(radius=3.0)), dtype=np.float32) / 255.0
    rim_arr = np.asarray(rim_mask, dtype=np.float32) / 255.0

    # Variant 1: Jade hero pawn emblem (dark jade-enamel weathered steel plate + golden-cream '押' + ruby/jade square coin hole!)
    img_d = np.asarray(Image.new("RGB", (size, size), (14, 28, 20)), dtype=np.float32)
    diff = _apply_weathering_frame(img_d, seed=777, grime_amt=0.45, rust_amt=0.42, edge_dark=0.52)
    diff *= (1.0 - shad[:, :, None] * 0.55) * (1.0 - sq_shad[:, :, None] * 0.45) * (1.0 - boot_arr[:, :, None] * 0.72)
    diff *= (1.0 - rim_arr[:, :, None] * 0.35)
    col = np.array([255.0, 212.0, 122.0], dtype=np.float32)[None, None, :]
    sq_col = np.array([242.0, 46.0, 26.0], dtype=np.float32)[None, None, :]
    hot = np.array([255.0, 248.0, 224.0], dtype=np.float32)[None, None, :]
    emit = (
        col * (body[:, :, None] * 1.00 + halo[:, :, None] * 0.10)
        + (hot - col) * (core[:, :, None] * 0.65)
        + sq_col * (sq_body[:, :, None] * 0.88 + sq_halo[:, :, None] * 0.08)
        + (hot - sq_col) * (sq_core[:, :, None] * 0.38)
    )
    Image.fromarray(np.clip(diff, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_diff.png"))
    Image.fromarray(np.clip(emit, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_emit.png"))

    # Variant 2: Red corridor pawn emblem (dark crimson weathered steel plate + amber-gold '押' + jade square coin hole!)
    img_d2 = np.asarray(Image.new("RGB", (size, size), (64, 14, 12)), dtype=np.float32)
    diff2 = _apply_weathering_frame(img_d2, seed=778, grime_amt=0.45, rust_amt=0.45, edge_dark=0.52)
    diff2 *= (1.0 - shad[:, :, None] * 0.55) * (1.0 - sq_shad[:, :, None] * 0.45) * (1.0 - boot_arr[:, :, None] * 0.72)
    diff2 *= (1.0 - rim_arr[:, :, None] * 0.35)
    col2 = np.array([255.0, 182.0, 62.0], dtype=np.float32)[None, None, :]
    sq_col2 = np.array([24.0, 212.0, 96.0], dtype=np.float32)[None, None, :]
    emit2 = (
        col2 * (body[:, :, None] * 1.00 + halo[:, :, None] * 0.11)
        + (hot - col2) * (core[:, :, None] * 0.65)
        + sq_col2 * (sq_body[:, :, None] * 0.85 + sq_halo[:, :, None] * 0.07)
        + (hot - sq_col2) * (sq_core[:, :, None] * 0.35)
    )
    Image.fromarray(np.clip(diff2, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_red_diff.png"))
    Image.fromarray(np.clip(emit2, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_red_emit.png"))


def gen_alley_wall_stain():
    """Generates organic dark damp water-runoff / moss / algae wall stain texture for gritty Shot 04 alley."""
    w, h = 512, 512
    n1 = fbm_noise(h, w, scales=(8, 24, 64), seed=901)
    st = vertical_streaks(h, w, seed=905, strength=1.25)
    y_bot = np.power(np.linspace(0.15, 1.0, h, dtype=np.float32)[:, None], 1.6)
    base = np.zeros((h, w, 3), dtype=np.float32)
    # Dark damp concrete-algae brown-olive patina
    base[:, :, 0] = 34.0 + 26.0 * n1
    base[:, :, 1] = 38.0 + 24.0 * n1
    base[:, :, 2] = 30.0 + 18.0 * n1
    dark = 1.0 - np.clip(st * 0.55 + y_bot * 0.45, 0.0, 0.82)
    base *= dark[:, :, None]
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, "alley_wall_stain.png"))
    print("  wrote alley_wall_stain.png")


def make_kamwah_maroon_fascia(name="fascia_kamwah_cafe", w=1408, h=420):
    """Weathered matte/damp deep-burgundy canvas awning fascia (#4D1010, non-neon diffuse!)
    with woven canvas grain, awning panel stitch seams, rain runoff stains, and warm
    golden-yellow painted/softly-lit 金華茶餐廳 / KAM WAH CAFE lettering (matches Gold 01 & 04!)."""
    n = fbm_noise(h, w, scales=(8, 22, 64), seed=311)
    n_wrink = fbm_noise(h, w, scales=(4, 14, 38), seed=314)
    st = vertical_streaks(h, w, seed=312, strength=1.65)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # Authentic heavy coarse woven outdoor canvas texture + damp cloth crease shadows
    weave = 0.88 + 0.08 * np.sin(xx * 1.45) * np.sin(yy * 1.45) + 0.04 * np.sin(xx * 0.06 + yy * 0.015)

    base = np.zeros((h, w, 3), dtype=np.float32)
    # Deep weathered damp burgundy/maroon sloped canvas fabric (#4A1010) with rain blotches & grime
    base[:, :, 0] = 86.0 * weave
    base[:, :, 1] = 17.0 * weave
    base[:, :, 2] = 16.0 * weave
    # Heavy damp darkening along top valence, bottom drip hem, dirty water tide-mark & rain streaks
    y_norm = yy / max(1.0, float(h - 1))
    hem_dark = 0.34 * np.power(np.clip((y_norm - 0.72) / 0.28, 0.0, 1.0), 1.45) + 0.26 * np.power(np.clip((0.18 - y_norm) / 0.18, 0.0, 1.0), 1.4)
    water_blotch = np.clip((n - 0.45) * 2.2, 0.0, 1.0) * 0.28
    dark = 1.0 - np.clip(0.28 * n + 0.42 * st + hem_dark + water_blotch + 0.12 * (1.0 - n_wrink), 0.0, 0.74)
    base *= dark[:, :, None]
    # Vertical stitched awning canvas panel seams + pronounced ribbed canvas fold valleys & rainwater grime!
    rib_phase = np.sin(xx * (2.0 * math.pi * 6.0 / float(w)))
    fold_shade = 0.76 + 0.24 * np.power(0.5 + 0.5 * rib_phase, 0.75)
    base *= fold_shade[:, :, None]
    for sx in range(w // 6, w, w // 6):
        base[:, max(0, sx - 6):min(w, sx + 6), :] *= 0.50
        base[:, max(0, sx - 2):min(w, sx + 2), :] *= 0.58
    base[-18:, :, :] *= 0.42
    # Crisp antique-gold painted border trim framing 金華茶餐廳 / KAM WAH CAFE (Gold 01!)
    m_brd = Image.new("L", (w, h), 0)
    db_k = ImageDraw.Draw(m_brd)
    db_k.rectangle([22, 20, w - 22, h - 22], outline=210, width=5)
    brd_k = np.asarray(m_brd, dtype=np.float32) / 255.0

    # Warm antique golden-yellow painted lettering directly on damp weathered cloth awning
    m_cjk = Image.new("L", (w, h), 0)
    m_eng = Image.new("L", (w, h), 0)
    dc = ImageDraw.Draw(m_cjk)
    de = ImageDraw.Draw(m_eng)

    f_cjk = _fit_font_h("金華茶餐廳", w * 0.82, h * 0.50, serif=True)
    f_eng = _fit_font_h("KAM WAH CAFE", w * 0.58, h * 0.19, serif=False, min_sz=24)
    _draw_spaced_horizontal(dc, "金華茶餐廳", f_cjk, w * 0.09, w * 0.91, h * 0.44, 255)
    _draw_text_centered(de, "KAM WAH CAFE", f_eng, w * 0.50, h * 0.78, 255)

    cjk_a = np.asarray(m_cjk, dtype=np.float32) / 255.0
    eng_a = np.asarray(m_eng, dtype=np.float32) / 255.0
    txt_a = np.clip(cjk_a + eng_a + brd_k * 0.72, 0.0, 1.0)
    # Realistic flaking/weather wear & rain-drip darkening across painted gold letters
    txt_wear = 1.0 - np.clip(0.24 * st + 0.16 * (1.0 - n_wrink), 0.0, 0.40)

    gold_col = np.array([232.0, 184.0, 74.0], dtype=np.float32)[None, None, :]
    diff = base * (1.0 - txt_a[:, :, None]) + (gold_col * txt_wear[:, :, None]) * txt_a[:, :, None]

    # Subtle restrained painted-cloth spill illumination (NO plastic backlit glow!)
    emit = (gold_col * txt_wear[:, :, None]) * (cjk_a[:, :, None] * 0.40 + eng_a[:, :, None] * 0.34 + brd_k[:, :, None] * 0.18)

    Image.fromarray(np.clip(diff, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_diff.png"))
    Image.fromarray(np.clip(emit, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_emit.png"))
    print(f"  wrote {name} (weathered matte deep-burgundy #4D1010 canvas + warm gold lettering)")


def _draw_rx_badge(dr, mdr, cx, cy, box_sz, red_rgb, white_rgb):
    """Draws a crisp UNIFIED HK dispensary RED-AND-WHITE pharmacy cross badge with centered Rx!
    Solid bold crimson-red Greek cross (+) inside a bordered crisp white square (NEVER 4 floating squares!)."""
    hs = box_sz // 2
    x0, y0, x1, y1 = cx - hs, cy - hs, cx + hs, cy + hs
    bw_out = max(5, box_sz // 24)
    # Crisp bordered white square badge
    dr.rectangle([x0, y0, x1, y1], fill=white_rgb, outline=red_rgb, width=bw_out)
    mdr.rectangle([x0, y0, x1, y1], outline=245, width=bw_out)
    # Unified BOLD SOLID RED Greek pharmacy cross (+) spanning full interior of badge!
    arm_h = int(box_sz * 0.175)
    pad_in = bw_out + max(6, box_sz // 26)
    # Vertical bar of cross
    dr.rectangle([cx - arm_h, y0 + pad_in, cx + arm_h, y1 - pad_in], fill=red_rgb)
    mdr.rectangle([cx - arm_h, y0 + pad_in, cx + arm_h, y1 - pad_in], fill=245)
    # Horizontal bar of cross
    dr.rectangle([x0 + pad_in, cy - arm_h, x1 - pad_in, cy + arm_h], fill=red_rgb)
    mdr.rectangle([x0 + pad_in, cy - arm_h, x1 - pad_in, cy + arm_h], fill=245)
    # Crisp white center medallion inside the unified red cross carrying royal-blue 'Rx'
    c_in = int(box_sz * 0.155)
    dr.rectangle([cx - c_in, cy - c_in, cx + c_in, cy + c_in], fill=white_rgb, outline=red_rgb, width=max(3, box_sz // 40))
    mdr.rectangle([cx - c_in + 3, cy - c_in + 3, cx + c_in - 3, cy + c_in - 3], fill=0)
    f_rx = get_font(int(box_sz * 0.22), serif=True)
    _draw_text_centered(dr, "Rx", f_rx, cx, cy, (18, 48, 132))
    _draw_text_centered(mdr, "Rx", f_rx, cx, cy, 230)


def make_wingon_white_fascia(name="fascia_wingon_disp", w=1536, h=384):
    """BRIGHT WHITE backlit acrylic lightbox featuring bold vibrant RED 永安藥房,
    ROYAL BLUE WING ON DISPENSARY, unified RED-AND-WHITE Rx pharmacy cross badges on BOTH ends,
    and realistic Kowloon rain-streak weathering & aged aluminum frame grime!"""
    bg_col = (246, 244, 236)
    red_col = (196, 20, 18)
    blue_col = (18, 56, 152)

    base = Image.new("RGB", (w, h), bg_col)
    dr = ImageDraw.Draw(base)
    ink_mask = Image.new("L", (w, h), 0)
    mdr = ImageDraw.Draw(ink_mask)

    # Twin unified red-and-white Rx pharmacy cross badges on BOTH left and right ends!
    badge_sz = int(h * 0.62)
    _draw_rx_badge(dr, mdr, int(w * 0.088), h // 2, badge_sz, red_col, bg_col)
    _draw_rx_badge(dr, mdr, int(w * 0.912), h // 2, badge_sz, red_col, bg_col)

    # Bold vibrant RED 永安藥房 (center) + crisp ROYAL BLUE WING ON DISPENSARY below!
    x_l, x_r = int(w * 0.185), int(w * 0.815)
    f_cjk = _fit_font_h("永安藥房", (x_r - x_l) * 0.94, h * 0.56, serif=True)
    f_eng = _fit_font_h("WING ON DISPENSARY", (x_r - x_l) * 0.96, h * 0.22, serif=False, min_sz=22)
    _draw_spaced_horizontal(dr, "永安藥房", f_cjk, x_l, x_r, h * 0.40, red_col)
    _draw_spaced_horizontal(mdr, "永安藥房", f_cjk, x_l, x_r, h * 0.40, 245)
    _draw_text_centered(dr, "WING ON DISPENSARY", f_eng, w * 0.50, h * 0.78, blue_col)
    _draw_text_centered(mdr, "WING ON DISPENSARY", f_eng, w * 0.50, h * 0.78, 240)

    # Ground-floor pharmacy fascia: slightly brighter warm-white (4400K) with rusted frame grime!
    diff_arr, emit_arr = acrylic(base, 321, vertical=False, warm_white=True)
    Image.fromarray(np.clip(diff_arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_diff.png"))
    Image.fromarray(np.clip(emit_arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_emit.png"))
    print(f"  wrote {name} (weathered bright white backlit + unified red-white Rx badges)")


def make_wingon_v_cross(name="sign_wingon_v_cross", w=384, h=1152):
    """Heavily weathered vintage vertical dirty ivory-cream 永安藥房 lightbox with a CRISP UNIFIED
    RED-AND-WHITE pharmacy cross badge at bottom (bold solid red '+' cross inside bordered white square!)."""
    bg = (246, 224, 176)
    red = (158, 20, 16)
    base = Image.new("RGB", (w, h), bg)
    dr = ImageDraw.Draw(base)
    ink_m = Image.new("L", (w, h), 0)
    mdr = ImageDraw.Draw(ink_m)

    f_cjk = _fit_font_v("永安藥房", w * 0.72, h * 0.68, serif=True)
    _draw_vertical_cjk(dr, "永安藥房", f_cjk, w * 0.50, h * 0.05, h * 0.74, red)
    _draw_vertical_cjk(mdr, "永安藥房", f_cjk, w * 0.50, h * 0.05, h * 0.74, 245)

    # Crisp UNIFIED RED-AND-WHITE pharmacy cross badge at bottom (solid red '+' cross on bright white square!)
    cs = int(w * 0.58)
    cx, cy = w // 2, int(h * 0.865)
    hs = cs // 2
    bw_c = max(6, cs // 24)
    dr.rectangle([cx - hs, cy - hs, cx + hs, cy + hs], fill=(238, 230, 208), outline=red, width=bw_c)
    mdr.rectangle([cx - hs, cy - hs, cx + hs, cy + hs], outline=245, width=bw_c)
    arm_h = int(cs * 0.175)
    pad_c = bw_c + 12
    # Solid unified red '+' cross bars
    dr.rectangle([cx - arm_h, cy - hs + pad_c, cx + arm_h, cy + hs - pad_c], fill=red)
    dr.rectangle([cx - hs + pad_c, cy - arm_h, cx + hs - pad_c, cy + arm_h], fill=red)
    mdr.rectangle([cx - arm_h, cy - hs + pad_c, cx + arm_h, cy + hs - pad_c], fill=245)
    mdr.rectangle([cx - hs + pad_c, cy - arm_h, cx + hs - pad_c, cy + arm_h], fill=245)

    diff_arr, emit_arr = acrylic(
        base, 333, vertical=True, warm_white=False, grime_amt=0.62, rust_amt=0.88,
        tint_rgb=(254, 224, 158), top_streak_boost=1.55, corner_grime_boost=1.22, emit_scale=0.94,
    )
    Image.fromarray(np.clip(diff_arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_diff.png"))
    Image.fromarray(np.clip(emit_arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_emit.png"))
    print(f"  wrote {name} (brightly backlit vintage vertical Wing On + unified solid red pharmacy cross)")


def make_watches_clock_sign(name="sign_watches_clock", w=1024, h=420, dark_style=True):
    """Weathered dark bottle-green/black painted metal fascia with worn antique-gold 鐘錶 lettering
    (lower emissive!) and a detailed recessed antique sepia-cream clock face with crisp Roman numerals,
    railroad tick ring, aged glass patina & dark antique brass bezel!"""
    if dark_style:
        # Dark corroded metallic deep slate-emerald fascia + antique burnished gold lettering + vintage cream clock dial (Gold 03!)
        bg = (8, 22, 18)
        txt_col = (218, 172, 68)
        dial_bg = (206, 194, 158)
        dial_ink = (16, 14, 12)
    else:
        bg = (232, 224, 202)
        txt_col = (26, 24, 20)
        dial_bg = (224, 214, 186)
        dial_ink = (18, 16, 13)

    base = Image.new("RGB", (w, h), bg)
    dr = ImageDraw.Draw(base)
    emit_mask = Image.new("RGB", (w, h), (0, 0, 0))
    edr = ImageDraw.Draw(emit_mask)

    # Corroded riveted metallic border trim & subtle antique gold pin-stripe
    dr.rectangle([18, 18, w - 18, h - 18], outline=(156, 122, 48) if dark_style else (64, 58, 48), width=6)
    if dark_style:
        edr.rectangle([20, 20, w - 20, h - 20], outline=(112, 82, 28), width=3)

    # Left ~62%: Worn antique-gold 鐘錶 calligraphy (rich glowing gold neon/brass lettering matching Gold 03!)
    if dark_style:
        f_cjk = _fit_font_h("鐘錶", w * 0.52, h * 0.64, serif=True)
        _draw_spaced_horizontal(dr, "鐘錶", f_cjk, w * 0.06, w * 0.60, h * 0.50, txt_col)
        _draw_spaced_horizontal(edr, "鐘錶", f_cjk, w * 0.06, w * 0.60, h * 0.50, (206, 156, 54))
    else:
        f_cjk = _fit_font_h("鐘錶", w * 0.50, h * 0.54, serif=True)
        f_eng = _fit_font_h("WATCHES & CLOCKS", w * 0.52, h * 0.18, serif=False, min_sz=18)
        _draw_spaced_horizontal(dr, "鐘錶", f_cjk, w * 0.06, w * 0.58, h * 0.40, txt_col)
        _draw_text_centered(dr, "WATCHES & CLOCKS", f_eng, w * 0.32, h * 0.77, txt_col)

    # Right ~34%: HIGH-DETAIL Recessed Weathered Vintage Cream Analog Clock Face (Gold 03 proportions!)
    cx, cy = int(w * 0.79), h // 2
    r = int(min(w * 0.146, h * 0.355))

    # Multi-ring dark oxidized antique brass bezel (outer deep shadow recess, aged brass, inner shadow lip)
    dr.ellipse([cx - r - 19, cy - r - 19, cx + r + 19, cy + r + 19], fill=(10, 14, 11), outline=(6, 8, 6), width=6)
    dr.ellipse([cx - r - 13, cy - r - 13, cx + r + 13, cy + r + 13], fill=(142, 106, 40), outline=(44, 32, 14), width=5)
    dr.ellipse([cx - r - 5, cy - r - 5, cx + r + 5, cy + r + 5], fill=(22, 18, 10))
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=dial_bg, outline=dial_ink, width=5)
    # Recessed weathered vintage cream clock dial glow (restrained vintage parchment — NEVER a sterile white circle!)
    edr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(144, 130, 96))

    # Outer railroad minute-track rings + 60 crisp minute/hour ticks
    r_track_out = int(r * 0.94)
    r_track_in = int(r * 0.85)
    for d_cur, c_cur in ((dr, dial_ink), (edr, (24, 18, 12))):
        d_cur.ellipse([cx - r_track_out, cy - r_track_out, cx + r_track_out, cy + r_track_out], outline=c_cur, width=2)
        d_cur.ellipse([cx - r_track_in, cy - r_track_in, cx + r_track_in, cy + r_track_in], outline=c_cur, width=2)
        # Subtle inner decorative filigree ring
        r_fil = int(r * 0.44)
        d_cur.ellipse([cx - r_fil, cy - r_fil, cx + r_fil, cy + r_fil], outline=c_cur, width=1)

    for k in range(60):
        ang = math.radians(k * 6.0 - 90.0)
        is_hr = (k % 5 == 0)
        r0 = r * (0.81 if is_hr else 0.855)
        r1 = r * 0.94
        p0 = (cx + math.cos(ang) * r0, cy + math.sin(ang) * r0)
        p1 = (cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)
        w_t = 5 if (k % 15 == 0) else (4 if is_hr else 2)
        dr.line([p0, p1], fill=dial_ink, width=w_t)
        edr.line([p0, p1], fill=(20, 15, 10), width=w_t)

    # Crisp Serif Roman Numerals (XII, I..XI) positioned accurately around the vintage dial!
    romans = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    f_num = get_font(max(16, int(r * 0.185)), serif=True)
    r_num = r * 0.67
    for hi, lbl in enumerate(romans):
        ang = math.radians(hi * 30.0 - 90.0)
        nx_p = cx + math.cos(ang) * r_num
        ny_p = cy + math.sin(ang) * r_num
        _draw_text_centered(dr, lbl, f_num, nx_p, ny_p, dial_ink)
        _draw_text_centered(edr, lbl, f_num, nx_p, ny_p, (18, 14, 10))

    # Ornate Vintage Black Spade Clock Hands set to 10:10!
    def _draw_ornate_hand(draw_obj, deg, len_f, half_w, fill_c):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        px, py = -sa, ca
        L_tip = r * len_f
        L_tail = r * 0.18
        L_mid = L_tip * 0.62
        # Tapered diamond/spade silhouette polygon
        poly = [
            (cx - ca * L_tail - px * (half_w * 0.55), cy - sa * L_tail - py * (half_w * 0.55)),
            (cx - ca * L_tail + px * (half_w * 0.55), cy - sa * L_tail + py * (half_w * 0.55)),
            (cx + ca * L_mid + px * (half_w * 1.15),  cy + sa * L_mid + py * (half_w * 1.15)),
            (cx + ca * L_tip,                         cy + sa * L_tip),
            (cx + ca * L_mid - px * (half_w * 1.15),  cy + sa * L_mid - py * (half_w * 1.15)),
        ]
        draw_obj.polygon(poly, fill=fill_c)
        # Decorative spade bulb near 68% length
        bx, by = cx + ca * (L_tip * 0.68), cy + sa * (L_tip * 0.68)
        br_s = half_w * 1.45
        draw_obj.ellipse([bx - br_s, by - br_s, bx + br_s, by + br_s], fill=fill_c)

    for d_cur, c_cur in ((dr, dial_ink), (edr, (12, 9, 6))):
        _draw_ornate_hand(d_cur, -145.0, 0.56, 8.2, c_cur)  # Bold brass/black hour hand (10:10)
        _draw_ornate_hand(d_cur,  -30.0, 0.80, 6.2, c_cur)  # Bold brass/black minute hand (10:10)
        # Delicate antique brass second hand at ~25s (+60 deg)
        a_s = math.radians(60.0)
        d_cur.line([(cx - math.cos(a_s) * r * 0.18, cy - math.sin(a_s) * r * 0.18),
                    (cx + math.cos(a_s) * r * 0.74, cy + math.sin(a_s) * r * 0.74)], fill=(128, 92, 30) if d_cur is dr else (24, 18, 10), width=3)
        d_cur.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(154, 114, 42) if d_cur is dr else (18, 14, 10), outline=c_cur, width=3)

    # Stronger aged sepia-patina radial vignette & hairline glass scratches across vintage clock face!
    base_arr = np.asarray(base, dtype=np.float32)
    em_raw = np.asarray(emit_mask, dtype=np.float32)
    yy_c, xx_c = np.mgrid[0:h, 0:w].astype(np.float32)
    dist_c = np.sqrt((xx_c - cx) ** 2 + (yy_c - cy) ** 2) / max(1.0, float(r))
    in_dial = (dist_c <= 1.0).astype(np.float32)
    # Aged sepia ring darkening toward brass bezel + glass grime mottle
    sepia_vig = np.clip(np.power(np.clip(dist_c, 0.0, 1.0), 1.9) * 0.54, 0.0, 0.58) * in_dial
    n_dial = fbm_noise(h, w, scales=(8, 24, 64), seed=347)
    dial_grime = np.clip(sepia_vig + (0.24 * n_dial * in_dial), 0.0, 0.68)
    sepia_col = np.array([94.0, 68.0, 34.0], dtype=np.float32)[None, None, :]
    base_arr = base_arr * (1.0 - dial_grime[:, :, None] * 0.78) + sepia_col * (dial_grime[:, :, None] * 0.44)
    em_raw *= (1.0 - dial_grime[:, :, None] * 0.68)

    # Subtle diagonal hairline glass scratches across dial
    rng_sc = random.Random(348)
    sc_im = Image.new("L", (w, h), 0)
    sd = ImageDraw.Draw(sc_im)
    for _ in range(9):
        sx0 = cx + rng_sc.randint(-r, r)
        sy0 = cy + rng_sc.randint(-r, r)
        ang_s = rng_sc.uniform(0.0, math.pi)
        sl = rng_sc.randint(r // 3, int(r * 0.85))
        sd.line([(sx0, sy0), (sx0 + math.cos(ang_s) * sl, sy0 + math.sin(ang_s) * sl)], fill=160, width=1)
    sc_arr = (np.asarray(sc_im, dtype=np.float32) / 255.0) * in_dial
    base_arr *= (1.0 - 0.28 * sc_arr[:, :, None])
    em_raw *= (1.0 - 0.25 * sc_arr[:, :, None])

    diff_arr = _apply_weathering_frame(base_arr, seed=341 + (0 if dark_style else 7), grime_amt=0.62, rust_amt=0.66, edge_dark=0.68)
    if dark_style:
        em_arr = np.asarray(Image.fromarray(np.clip(em_raw, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), dtype=np.float32)
        st = vertical_streaks(h, w, seed=342, strength=0.82)
        em_arr *= (1.0 - 0.34 * st[:, :, None])
    else:
        st = vertical_streaks(h, w, seed=349, strength=0.90)
        diff_arr, em_arr = acrylic(base_arr, 348)
    bw = 13
    em_arr[:bw, :, :] = 0; em_arr[-bw:, :, :] = 0; em_arr[:, :bw, :] = 0; em_arr[:, -bw:, :] = 0

    Image.fromarray(np.clip(diff_arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_diff.png"))
    Image.fromarray(np.clip(em_arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{name}_emit.png"))
    print(f"  wrote {name} (high-detail vintage analog clock face w/ Roman numerals, ornate 10:10 hands, sepia vignette)")


def make_pawn_gold_coin_and_gourd(size=768):
    """Generates textures for the iconic Ref 03 Pawn Emblem:
      1) hk_pawn_gold_coin_diff / bump / emit: crisp hammered antique bronze-gold circular coin medallion
         with dimpled hammer relief, beveled square center coin hole ('方孔'), and embossed Chinese
         coin calligraphy ('萬利通寶') around the ring!
      2) hk_pawn_gourd_ya_diff / emit: dark weathered open-mesh backing with glowing red-orange hollow neon '押'
    """
    # 1. Crisp Hammered Antique Bronze-Gold Coin Medallion
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    nx = (xx / size) * 2.0 - 1.0
    ny = (yy / size) * 2.0 - 1.0
    rr = np.sqrt(nx * nx + ny * ny)

    # Multi-scale hammered metal dimple texture (deep dark-oxidized hammer dimples vs warm antique bronze-gold peaks!)
    n_ham_fine = fbm_noise(size, size, scales=(4, 8, 16), weights=(0.50, 0.34, 0.16), seed=781)
    n_ham_med = fbm_noise(size, size, scales=(10, 20, 42), weights=(0.50, 0.34, 0.16), seed=783)
    n_pat = fbm_noise(size, size, scales=(18, 48, 112), seed=782)
    # Deep hammered dimple cavities (0 = raised burnished peak, 1 = deep oxidized dark bronze dimple!)
    dimple = np.abs(n_ham_fine * 2.0 - 1.0) * 0.58 + np.abs(n_ham_med * 2.0 - 1.0) * 0.42
    dimple_sharp = np.power(np.clip(dimple * 1.18, 0.0, 1.0), 0.78)

    # Rich dark-gold hammered antique bronze base (Round 9: deeper dark oxidized bronze dimples so ZERO orange lollipop!):
    # Burnished ridges ~(0.52, 0.34, 0.09) linear (sRGB ~ 190, 154, 78)
    # Dark oxidized recessed hammer dimples ~(0.055, 0.032, 0.008) linear (sRGB ~ 44, 30, 11)
    peak_rgb = np.array([190.0, 152.0, 78.0], dtype=np.float32)[None, None, :]
    dimple_rgb = np.array([44.0, 30.0, 11.0], dtype=np.float32)[None, None, :]
    ridge_w = np.clip((1.0 - dimple_sharp) * (0.68 + 0.38 * n_pat), 0.0, 1.0)
    gold = dimple_rgb * (1.0 - ridge_w[:, :, None]) + peak_rgb * ridge_w[:, :, None]

    # Crisp raised outer medallion double rim + high-contrast deep hammered dimple relief
    bump = 0.22 + 0.48 * (1.0 - dimple_sharp)
    rim_outer = np.clip(1.0 - np.abs(rr - 0.90) / 0.048, 0.0, 1.0)
    rim_inner_m = np.clip(1.0 - np.abs(rr - 0.81) / 0.020, 0.0, 1.0)
    bump += rim_outer * 0.34 + rim_inner_m * 0.16

    # Embossed lower antique Chinese coin ('方孔錢') centered at (0.0, +0.28)
    cy_c = 0.28
    rc = np.sqrt(nx * nx + (ny - cy_c) ** 2)
    in_coin = (rc <= 0.39).astype(np.float32)
    coin_ring = np.clip(1.0 - np.abs(rc - 0.36) / 0.036, 0.0, 1.0)
    coin_groove = np.clip(1.0 - np.abs(rc - 0.31) / 0.016, 0.0, 1.0)

    # Beveled square center coin hole ('方孔') with raised inner bezel lip & deep dark beveled recess!
    sq_d = np.maximum(np.abs(nx), np.abs(ny - cy_c))
    sq_rim = np.clip(1.0 - np.abs(sq_d - 0.125) / 0.026, 0.0, 1.0)
    sq_bevel = np.clip((0.105 - sq_d) / 0.022, 0.0, 1.0)
    sq_hole = (sq_d < 0.088).astype(np.float32)

    # Embossed traditional Chinese coin calligraphy ('萬', '利', '通', '寶') around the square hole!
    cal_im = Image.new("L", (size, size), 0)
    cdr = ImageDraw.Draw(cal_im)
    f_coin = get_font(int(size * 0.068), serif=True)
    c_px = size * 0.5
    c_py = size * (0.5 + cy_c * 0.5)
    off_c = size * 0.118
    _draw_text_centered(cdr, "萬", f_coin, c_px, c_py - off_c, 255)
    _draw_text_centered(cdr, "利", f_coin, c_px, c_py + off_c, 255)
    _draw_text_centered(cdr, "通", f_coin, c_px + off_c, c_py, 255)
    _draw_text_centered(cdr, "寶", f_coin, c_px - off_c, c_py, 255)
    write_contours("pawn_relief",cal_im)
    cal_relief = np.asarray(cal_im.filter(ImageFilter.GaussianBlur(radius=1.0)), dtype=np.float32) / 255.0
    cal_edge = np.asarray(cal_im.filter(ImageFilter.GaussianBlur(radius=2.6)), dtype=np.float32) / 255.0

    # Combine crisp relief into height/bump map
    bump = np.clip(
        bump + coin_ring * 0.34 - coin_groove * 0.18 + sq_rim * 0.32 + cal_relief * 0.34 - sq_bevel * 0.48,
        0.0, 1.0,
    )

    # Deep dark oxidized antique bronze in grooves/recesses + burnished antique gold highlights on raised relief!
    gold *= (1.0 - coin_groove[:, :, None] * 0.62)
    gold *= (1.0 - np.clip(cal_edge - cal_relief, 0.0, 1.0)[:, :, None] * 0.65)
    gold *= (1.0 - sq_bevel[:, :, None] * 0.80)
    gold *= (1.0 - sq_hole[:, :, None] * 0.94)
    burnish = np.clip(rim_outer * 0.65 + coin_ring * 0.80 + sq_rim * 0.88 + cal_relief * 0.92, 0.0, 1.0)
    gold += np.array([42.0, 30.0, 10.0], dtype=np.float32)[None, None, :] * burnish[:, :, None]

    # Very subtle hammered-ridge antique bronze emission map (used at Emission Strength = 0.10 in build.py,
    # keeping recessed dimples & square center hole pitch-dark so the vivid red neon bat pops starkly!)
    em_mask = np.clip(np.power(ridge_w, 1.55) * 0.38 + burnish * 0.65, 0.0, 1.0) * (1.0 - sq_bevel * 0.90) * (1.0 - sq_hole)
    emit_c = np.zeros((size, size, 3), dtype=np.float32)
    emit_c[:, :, 0] = 176.0 * em_mask
    emit_c[:, :, 1] = 114.0 * em_mask
    emit_c[:, :, 2] = 32.0 * em_mask

    Image.fromarray(np.clip(gold, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, "hk_pawn_gold_coin_diff.png"))
    Image.fromarray(np.clip(bump * 255, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, "hk_pawn_gold_coin_bump.png"))
    Image.fromarray(np.clip(emit_c, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, "hk_pawn_gold_coin_emit.png"))

    # 2. Rich FILLED Brush-Stroke Red-Orange Glowing Neon '押' for inside Sculpted Green Gourd!
    mask_raw = Image.new("L", (size, size), 0)
    dm = ImageDraw.Draw(mask_raw)
    f = get_font(int(size * 0.65), serif=True)
    _draw_text_centered(dm, "押", f, size / 2, size * 0.54, 255)
    write_contours("pawn_ya", mask_raw)
    # Thick filled glowing brush-stroke neon (NOT hollow double outline!) with hot plasma centerline & rich red internal spill!
    ya_fill = mask_raw.point(lambda p: 255 if p > 96 else 0).filter(ImageFilter.MaxFilter(size=5))
    body = np.asarray(ya_fill.filter(ImageFilter.GaussianBlur(radius=1.4)), dtype=np.float32) / 255.0
    core_im = ya_fill.filter(ImageFilter.MinFilter(size=5)).filter(ImageFilter.MinFilter(size=3))
    core = np.asarray(core_im.filter(ImageFilter.GaussianBlur(radius=1.8)), dtype=np.float32) / 255.0
    halo_t = np.asarray(ya_fill.filter(ImageFilter.GaussianBlur(radius=10)), dtype=np.float32) / 255.0
    halo_w = np.asarray(ya_fill.filter(ImageFilter.GaussianBlur(radius=34)), dtype=np.float32) / 255.0

    # Dark rusted open-mesh backing
    yy_i, xx_i = np.mgrid[0:size, 0:size]
    mesh = (((xx_i % 22) < 3) | ((yy_i % 22) < 3)).astype(np.float32)
    diff_g = np.zeros((size, size, 3), dtype=np.float32)
    diff_g[:, :, 0] = 10.0 + mesh * 24.0
    diff_g[:, :, 1] = 16.0 + mesh * 18.0
    diff_g[:, :, 2] = 12.0 + mesh * 12.0

    red_neon = np.array([255.0, 34.0, 14.0], dtype=np.float32)[None, None, :]
    hot = np.array([255.0, 112.0, 64.0], dtype=np.float32)[None, None, :]
    emit_g = (
        red_neon * (body[:, :, None] * 1.00 + halo_t[:, :, None] * 0.28 + halo_w[:, :, None] * 0.24)
        + (hot - red_neon) * (core[:, :, None] * 0.48)
    )

    Image.fromarray(np.clip(diff_g, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, "hk_pawn_gourd_ya_diff.png"))
    Image.fromarray(np.clip(emit_g, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, "hk_pawn_gourd_ya_emit.png"))
    print("  wrote hk_pawn_gold_coin & hk_pawn_gourd_ya")


def main():
    print("Generating v2 Hill-Climb Round 6 HK Tong Lau plaster/tiles & aged sepia-parchment signs...")
    gen_tonglau_tile_pbr("hk_tonglau_tile", base_rgb=(132, 126, 114), mortar_rgb=(34, 34, 30), seed=11)
    gen_tonglau_tile_pbr("hk_tonglau_cream", base_rgb=(168, 148, 118), mortar_rgb=(40, 36, 30), seed=23)
    gen_pharmacy_box_atlas()
    pharmacy_cards()
    gen_cafe_interior_textures()
    gen_corridor_diverse_textures()
    make_pawn_emblem_plate()
    make_pawn_gold_coin_and_gourd()
    gen_alley_wall_stain()

    print("Generating authentic HERO shopfronts, CRIMSON NEON & WARM NICOTINE-IVORY LIGHTBOX textures...")
    RUBY = (252, 32, 14)
    JADE = (20, 214, 88)
    GOLD = (255, 178, 38)
    DAYLIGHT = (244, 232, 200)
    CREAM = (244, 218, 166)
    SEPIA_VINT = (232, 198, 140)
    WARM_W = (255, 218, 152)
    COBALT = (26, 54, 114)
    INK_RED = (148, 22, 18)
    INK_JADE = (18, 88, 44)
    INK_DARK = (24, 24, 22)

    # --- A. HERO GROUND-FLOOR SHOP FASCIAS ---
    make_kamwah_maroon_fascia("fascia_kamwah_cafe")
    make_lightbox_sign(
        "fascia_roast_meat", "燒味", "", "H", 768, 384,
        bg_rgb=(246, 222, 172), cjk_rgb=(156, 20, 16), eng_rgb=INK_DARK, emit_rgb=(255, 216, 142),
        serif=True, grime=0.40, rust=0.42, bulb_bands=2, emit_scale=0.94, seed=102,
    )
    make_wingon_white_fascia("fascia_wingon_disp")

    # Round 12 Warm Nicotine-Yellowed / Vintage Ivory Backlit Acrylic Lightboxes (~3300-3700 K)!
    # Rich internal warm fluorescent glow with dark rusted edge grime and vertical water-stain streaks.
    IVORY_CLEAN = (246, 224, 178)
    make_lightbox_sign(
        "sign_kamwah_vintage_lb", "金華茶餐廳", "KAM WAH CAFE", "H", 1408, 460,
        bg_rgb=(246, 220, 168), cjk_rgb=INK_RED, eng_rgb=INK_DARK, emit_rgb=(255, 214, 136),
        serif=True, grime=0.66, rust=0.90, bulb_bands=2, aged_yellow=0.28,
        top_streak_boost=1.55, corner_grime_boost=1.30, emit_scale=0.95, seed=301,
    )
    make_lightbox_sign(
        "sign_roast_v_lb", "燒味", "", "V", 420, 896,
        bg_rgb=(245, 218, 164), cjk_rgb=INK_RED, emit_rgb=(255, 210, 130),
        serif=True, grime=0.64, rust=0.88, bulb_bands=2, aged_yellow=0.30,
        top_streak_boost=1.45, corner_grime_boost=1.22, emit_scale=0.94, seed=302,
    )
    make_wingon_v_cross("sign_wingon_v_cross")
    make_lightbox_sign(
        "sign_bank_v_lb", "銀行", "", "V", 420, 960,
        bg_rgb=(242, 222, 178), cjk_rgb=INK_DARK, emit_rgb=(252, 222, 158),
        serif=True, grime=0.70, rust=0.88, bulb_bands=2, aged_yellow=0.22, dim_tube_idx=1,
        top_streak_boost=1.45, corner_grime_boost=1.35, emit_scale=0.92, seed=303,
    )
    make_lightbox_sign(
        "sign_mingwah_vint_h", "明華賓館", "", "H", 960, 420,
        bg_rgb=(244, 220, 172), cjk_rgb=INK_RED, emit_rgb=(254, 218, 150),
        serif=True, grime=0.68, rust=0.88, bulb_bands=2, aged_yellow=0.25,
        top_streak_boost=1.55, corner_grime_boost=1.32, emit_scale=0.93, seed=304,
    )
    make_lightbox_sign(
        "sign_bingsutt_vint_h", "冰室", "", "H", 768, 460,
        bg_rgb=(246, 222, 174), cjk_rgb=INK_DARK, emit_rgb=(255, 218, 146),
        serif=True, grime=0.64, rust=0.86, bulb_bands=2, aged_yellow=0.26, dim_tube_idx=0,
        top_streak_boost=1.35, corner_grime_boost=1.35, emit_scale=0.95, seed=305,
    )
    make_watches_clock_sign("sign_watches_clock", dark_style=True)
    make_watches_clock_sign("sign_watches_clock_light", dark_style=False)
    make_lightbox_sign(
        "sign_manlee_pawn_lb", "萬利大押", "MAN LEE PAWN SHOP", "H", 896, 460,
        bg_rgb=(244, 220, 170), cjk_rgb=(32, 24, 18), eng_rgb=(32, 26, 20), emit_rgb=(255, 214, 140),
        serif=True, grime=0.54, rust=0.76, bulb_bands=2, aged_yellow=0.26, emit_scale=0.92, seed=306,
    )
    make_neon_sign(
        "sign_kamwah_green_gold", "金華茶餐廳", "", "H", 1152, 420,
        plate_rgb=(16, 36, 22), cjk_neon_rgb=GOLD,
        border_neon_rgb=GOLD, serif=True, seed=307,
    )
    make_neon_sign(
        "sign_roast_red_neon", "燒味", "", "H", 768, 440,
        plate_rgb=(36, 12, 10), cjk_neon_rgb=RUBY,
        border_neon_rgb=RUBY, serif=True, seed=308,
    )
    make_lightbox_sign(
        "sign_chestnut_stall", "炒栗子", "", "H", 640, 320,
        bg_rgb=(246, 222, 172), cjk_rgb=INK_RED, emit_rgb=(255, 216, 142),
        serif=True, grime=0.28, rust=0.36, bulb_bands=2, emit_scale=0.94, seed=309,
    )

    make_lightbox_sign(
        "sign_wingon_blade", "永安藥房", "WING ON DISPENSARY", "H", 1152, 460,
        bg_rgb=(248, 232, 192), cjk_rgb=INK_RED, eng_rgb=INK_DARK, emit_rgb=(255, 228, 168),
        serif=True, grime=0.26, rust=0.44, bulb_bands=2, aged_yellow=0.14, emit_scale=0.96, seed=104,
    )
    make_lightbox_sign(
        "fascia_bakery", "榮華餅家", "BAKERY", "H", 1024, 320,
        bg_rgb=CREAM, cjk_rgb=INK_RED, eng_rgb=INK_RED, emit_rgb=(236, 220, 184),
        serif=True, grime=0.48, rust=0.42, bulb_bands=2, seed=105,
    )
    make_lightbox_sign(
        "fascia_herbs", "參茸藥材", "HERBAL MEDICINE", "H", 1024, 320,
        bg_rgb=(224, 226, 214), cjk_rgb=INK_JADE, eng_rgb=INK_DARK, emit_rgb=(228, 236, 222),
        serif=True, grime=0.50, rust=0.44, bulb_bands=2, seed=106,
    )
    make_lightbox_sign(
        "fascia_convenience", "便利店", "24H STORE", "H", 1024, 320,
        bg_rgb=(246, 238, 214), cjk_rgb=INK_JADE, eng_rgb=INK_RED, emit_rgb=(252, 234, 192),
        serif=False, grime=0.38, rust=0.30, bulb_bands=2, emit_scale=0.94, seed=107,
    )
    make_lightbox_sign(
        "fascia_watch_repair", "鐘錶維修", "WATCH REPAIR", "H", 1024, 320,
        bg_rgb=CREAM, cjk_rgb=INK_DARK, eng_rgb=INK_RED, emit_rgb=(254, 218, 148),
        serif=True, grime=0.54, rust=0.48, bulb_bands=2, emit_scale=0.92, seed=108,
    )
    make_lightbox_sign(
        "fascia_noodle_stall", "雲吞麵", "NOODLES & CONGEE", "H", 1024, 320,
        bg_rgb=(244, 218, 166), cjk_rgb=INK_RED, eng_rgb=INK_DARK, emit_rgb=(255, 214, 138),
        serif=True, grime=0.50, rust=0.44, bulb_bands=2, emit_scale=0.94, seed=109,
    )

    # --- B. HERO CANTILEVERED HOLLOW-TUBE NEON & WEATHERED LIGHTBOX SIGNS ---
    make_neon_sign(
        "sign_seafood_hero", "海鮮酒家", "JENEY LOBSTER SEAFOOD", "H", 1408, 460,
        plate_rgb=(14, 28, 18), cjk_neon_rgb=RUBY, eng_neon_rgb=JADE,
        border_neon_rgb=JADE, double_border=True, serif=True, seed=201,
    )
    make_neon_sign(
        "sign_dragon_hero", "金龍酒家", "GOLDEN DRAGON", "H", 1408, 460,
        plate_rgb=(14, 28, 18), cjk_neon_rgb=RUBY, eng_neon_rgb=JADE,
        border_neon_rgb=JADE, double_border=True, serif=True, seed=401,
    )
    make_neon_sign(
        "sign_kamwah_neon", "金華茶餐廳", "KAM WAH CAFE", "H", 1280, 420,
        plate_rgb=(46, 12, 12), cjk_neon_rgb=RUBY, eng_neon_rgb=WARM_W,
        border_neon_rgb=RUBY, double_border=False, serif=True, seed=202,
    )
    make_neon_sign(
        "sign_guesthouse_red", "賓館", "GUEST\nHOUSE", "V", 420, 1152,
        plate_rgb=(92, 16, 14), cjk_neon_rgb=(255, 226, 200), eng_neon_rgb=(255, 236, 216),
        border_neon_rgb=RUBY, double_border=False, serif=True, seed=203,
    )
    make_neon_sign(
        "sign_roast_neon", "燒味", "", "H", 768, 460,
        plate_rgb=(64, 16, 12), cjk_neon_rgb=GOLD,
        border_neon_rgb=RUBY, double_border=False, serif=True, seed=204,
    )
    make_neon_sign(
        "sign_watches_cobalt", "鐘錶", "WATCHES", "H", 896, 512,
        plate_rgb=COBALT, cjk_neon_rgb=GOLD, eng_neon_rgb=GOLD,
        border_neon_rgb=(220, 195, 110), serif=True, seed=205,
    )
    make_lightbox_sign(
        "sign_watches_cream_v", "鐘錶", "", "V", 384, 1024,
        bg_rgb=CREAM, cjk_rgb=INK_DARK, emit_rgb=(232, 226, 204),
        serif=True, grime=0.54, rust=0.48, bulb_bands=2, seed=206,
    )
    make_lightbox_sign(
        "sign_watches_white_h", "鐘錶", "WATCHES", "H", 896, 480,
        bg_rgb=(226, 226, 216), cjk_rgb=INK_DARK, eng_rgb=INK_DARK, emit_rgb=(232, 234, 224),
        serif=True, grime=0.52, rust=0.46, bulb_bands=2, seed=207,
    )
    make_neon_sign(
        "sign_bingsutt_gold", "冰室", "CAFE", "H", 960, 512,
        plate_rgb=(14, 32, 22), cjk_neon_rgb=GOLD, eng_neon_rgb=GOLD,
        border_neon_rgb=GOLD, serif=True, seed=208,
    )
    make_neon_sign(
        "sign_bingsutt_v", "冰室", "", "V", 400, 1024,
        plate_rgb=(18, 52, 32), cjk_neon_rgb=DAYLIGHT,
        border_neon_rgb=GOLD, serif=True, seed=209,
    )
    make_neon_sign(
        "sign_bingsutt_ruby", "冰室", "", "H", 768, 420,
        plate_rgb=(24, 16, 16), cjk_neon_rgb=RUBY,
        border_neon_rgb=JADE, serif=True, seed=210,
    )
    make_lightbox_sign(
        "sign_cafe_lightbox", "茶餐廳", "CAFE", "H", 1024, 480,
        bg_rgb=(220, 212, 188), cjk_rgb=INK_RED, eng_rgb=INK_JADE, emit_rgb=(232, 222, 194),
        serif=True, grime=0.58, rust=0.54, bulb_bands=2, seed=211,
    )
    make_lightbox_sign(
        "sign_dispensary_lb", "藥房", "DISPENSARY", "H", 896, 440,
        bg_rgb=(226, 224, 212), cjk_rgb=INK_RED, eng_rgb=INK_JADE, emit_rgb=(232, 234, 224),
        serif=True, grime=0.52, rust=0.46, bulb_bands=2, seed=212,
    )
    make_neon_sign(
        "sign_jaulau_v", "酒樓", "", "V", 480, 1152,
        plate_rgb=(78, 14, 12), cjk_neon_rgb=GOLD,
        border_neon_rgb=RUBY, double_border=True, serif=True, seed=213,
    )
    make_neon_sign(
        "sign_jaulau_h", "酒樓", "", "H", 832, 400,
        plate_rgb=(56, 14, 12), cjk_neon_rgb=GOLD,
        border_neon_rgb=GOLD, serif=True, seed=214,
    )
    make_neon_sign(
        "sign_mahjong_v", "麻雀", "", "V", 360, 896,
        plate_rgb=(14, 42, 24), cjk_neon_rgb=GOLD,
        border_neon_rgb=JADE, serif=True, seed=215,
    )
    make_neon_sign(
        "sign_mahjong_h", "麻雀", "", "H", 768, 384,
        plate_rgb=(12, 44, 26), cjk_neon_rgb=DAYLIGHT,
        border_neon_rgb=JADE, serif=True, seed=216,
    )
    make_lightbox_sign(
        "sign_bank_lb", "銀行", "", "H", 768, 384,
        bg_rgb=CREAM, cjk_rgb=INK_RED, emit_rgb=(232, 222, 196),
        serif=True, grime=0.56, rust=0.48, bulb_bands=2, seed=217,
    )
    make_neon_sign(
        "sign_bank_v", "銀行", "", "V", 384, 960,
        plate_rgb=(70, 16, 14), cjk_neon_rgb=RUBY,
        border_neon_rgb=GOLD, serif=True, seed=218,
    )
    make_neon_sign(
        "sign_goldshop", "金行", "", "H", 768, 384,
        plate_rgb=(36, 18, 12), cjk_neon_rgb=GOLD,
        border_neon_rgb=GOLD, serif=True, seed=219,
    )
    make_neon_sign(
        "sign_jewellery", "珠寶", "", "H", 768, 384,
        plate_rgb=(12, 36, 22), cjk_neon_rgb=DAYLIGHT,
        border_neon_rgb=JADE, serif=True, seed=220,
    )
    make_neon_sign(
        "sign_optical_blue", "眼鏡", "", "H", 704, 384,
        plate_rgb=COBALT, cjk_neon_rgb=DAYLIGHT,
        border_neon_rgb=(140, 178, 230), serif=True, seed=221,
    )
    make_lightbox_sign(
        "sign_optical_lb", "眼鏡", "", "H", 704, 384,
        bg_rgb=DAYLIGHT, cjk_rgb=INK_DARK, emit_rgb=(228, 232, 226),
        serif=True, grime=0.52, rust=0.44, bulb_bands=2, seed=222,
    )
    make_lightbox_sign(
        "sign_bakery_lb", "餅家", "", "H", 704, 384,
        bg_rgb=CREAM, cjk_rgb=INK_RED, emit_rgb=(234, 222, 190),
        serif=True, grime=0.52, rust=0.46, bulb_bands=2, seed=223,
    )
    make_neon_sign(
        "sign_bakery_gold", "餅家", "", "H", 704, 384,
        plate_rgb=(42, 18, 14), cjk_neon_rgb=GOLD,
        border_neon_rgb=GOLD, serif=True, seed=224,
    )
    make_lightbox_sign(
        "sign_hotel_lb", "酒店", "HOTEL", "H", 768, 440,
        bg_rgb=CREAM, cjk_rgb=INK_RED, eng_rgb=INK_DARK, emit_rgb=(232, 222, 194),
        serif=True, grime=0.54, rust=0.48, bulb_bands=2, seed=225,
    )
    make_neon_sign(
        "sign_hotel_v", "酒店", "", "V", 360, 896,
        plate_rgb=(66, 14, 12), cjk_neon_rgb=RUBY,
        border_neon_rgb=RUBY, serif=True, seed=226,
    )
    make_neon_sign(
        "sign_salon_red", "髮廊", "", "H", 704, 384,
        plate_rgb=(66, 16, 14), cjk_neon_rgb=WARM_W,
        border_neon_rgb=RUBY, serif=True, seed=227,
    )
    make_lightbox_sign(
        "sign_dept_v", "百貨", "", "V", 360, 896,
        bg_rgb=CREAM, cjk_rgb=INK_RED, emit_rgb=(232, 224, 196),
        serif=True, grime=0.54, rust=0.48, bulb_bands=2, seed=228,
    )
    make_neon_sign(
        "sign_dept_red_v", "百貨", "", "V", 360, 896,
        plate_rgb=(80, 16, 14), cjk_neon_rgb=WARM_W,
        border_neon_rgb=RUBY, serif=True, seed=229,
    )
    make_neon_sign(
        "sign_appliances", "電器", "", "H", 704, 384,
        plate_rgb=(14, 44, 26), cjk_neon_rgb=DAYLIGHT,
        border_neon_rgb=JADE, serif=False, seed=230,
    )
    make_lightbox_sign(
        "sign_fashion", "時裝", "", "H", 704, 384,
        bg_rgb=DAYLIGHT, cjk_rgb=INK_RED, emit_rgb=(232, 230, 222),
        serif=True, grime=0.50, rust=0.44, bulb_bands=2, seed=231,
    )
    make_neon_sign(
        "sign_congee", "粥麵", "", "H", 704, 384,
        plate_rgb=(46, 20, 12), cjk_neon_rgb=GOLD,
        border_neon_rgb=GOLD, serif=True, seed=232,
    )
    make_lightbox_sign(
        "sign_store", "士多", "", "H", 640, 384,
        bg_rgb=CREAM, cjk_rgb=INK_RED, emit_rgb=(232, 222, 194),
        serif=True, grime=0.54, rust=0.48, bulb_bands=2, seed=233,
    )
    make_neon_sign(
        "sign_mansion_v", "大廈", "", "V", 384, 960,
        plate_rgb=(66, 14, 14), cjk_neon_rgb=RUBY,
        border_neon_rgb=RUBY, serif=True, seed=234,
    )
    make_lightbox_sign(
        "sign_mansion_lb", "大廈", "", "H", 704, 384,
        bg_rgb=CREAM, cjk_rgb=INK_RED, emit_rgb=(226, 218, 194),
        serif=True, grime=0.58, rust=0.52, bulb_bands=2, seed=235,
    )
    make_lightbox_sign(
        "sign_hostel", "旅社", "", "H", 704, 384,
        bg_rgb=CREAM, cjk_rgb=INK_RED, emit_rgb=(230, 220, 194),
        serif=True, grime=0.52, rust=0.48, bulb_bands=2, seed=236,
    )
    make_lightbox_sign(
        "sign_footbath_v", "足浴", "", "V", 360, 896,
        bg_rgb=CREAM, cjk_rgb=INK_RED, emit_rgb=(232, 222, 188),
        serif=True, grime=0.54, rust=0.48, bulb_bands=2, seed=237,
    )
    make_neon_sign(
        "sign_karaoke", "KARAOKE", "", "H", 896, 360,
        plate_rgb=COBALT, cjk_neon_rgb=GOLD,
        border_neon_rgb=GOLD, serif=False, seed=238,
    )
    make_neon_sign(
        "sign_karaoke_zh", "卡拉OK", "", "H", 768, 360,
        plate_rgb=(74, 16, 14), cjk_neon_rgb=WARM_W,
        border_neon_rgb=RUBY, serif=False, seed=239,
    )
    make_neon_sign(
        "sign_pawn_text", "大押", "", "H", 704, 384,
        plate_rgb=(82, 16, 14), cjk_neon_rgb=GOLD,
        border_neon_rgb=RUBY, serif=True, seed=240,
    )
    make_lightbox_sign(
        "sign_guesthouse_white_v", "賓館", "GUEST\nHOUSE", "V", 400, 1080,
        bg_rgb=DAYLIGHT, cjk_rgb=INK_RED, eng_rgb=INK_DARK, emit_rgb=(234, 234, 226),
        serif=True, grime=0.50, rust=0.44, bulb_bands=2, seed=241,
    )
    make_lightbox_sign(
        "sign_mingwah_gh", "明華賓館", "MING WAH GUEST HOUSE", "H", 1024, 360,
        bg_rgb=CREAM, cjk_rgb=INK_RED, eng_rgb=INK_DARK, emit_rgb=(234, 224, 194),
        serif=True, grime=0.50, rust=0.44, bulb_bands=2, seed=242,
    )
    make_lightbox_sign(
        "sign_roast_lb_sm", "燒味", "", "H", 704, 384,
        bg_rgb=CREAM, cjk_rgb=INK_RED, emit_rgb=(234, 224, 196),
        serif=True, grime=0.52, rust=0.44, bulb_bands=2, seed=243,
    )
    make_neon_sign(
        "sign_barber_v", "理髮", "", "V", 340, 832,
        plate_rgb=(72, 18, 16), cjk_neon_rgb=WARM_W,
        border_neon_rgb=RUBY, serif=True, seed=244,
    )
    # --- C. ROUND 3 NEW KOWLOON RIGHT-CORRIDOR & ALLEY SIGNS + OPEN SHOPFRONT FASCIAS ---
    make_neon_sign(
        "sign_tcm_v", "中醫", "TCM", "V", 384, 960,
        plate_rgb=(16, 44, 28), cjk_neon_rgb=GOLD, eng_neon_rgb=DAYLIGHT,
        border_neon_rgb=JADE, serif=True, seed=245,
    )
    make_neon_sign(
        "sign_herbaltea", "涼茶", "HERBAL TEA", "H", 832, 420,
        plate_rgb=(14, 38, 22), cjk_neon_rgb=JADE, eng_neon_rgb=GOLD,
        border_neon_rgb=GOLD, serif=True, seed=246,
    )
    make_neon_sign(
        "sign_noodle_v", "雲吞麵", "", "V", 340, 896,
        plate_rgb=(68, 16, 12), cjk_neon_rgb=GOLD,
        border_neon_rgb=RUBY, serif=True, seed=247,
    )
    make_lightbox_sign(
        "sign_tailor_v", "洋服", "", "V", 340, 832,
        bg_rgb=CREAM, cjk_rgb=INK_DARK, emit_rgb=(228, 218, 184),
        serif=True, grime=0.58, rust=0.52, bulb_bands=2, aged_yellow=0.35, dim_tube_idx=0, seed=248,
    )
    make_lightbox_sign(
        "sign_clinic_v", "牙醫", "", "V", 340, 832,
        bg_rgb=DAYLIGHT, cjk_rgb=INK_JADE, emit_rgb=(224, 236, 226),
        serif=True, grime=0.50, rust=0.44, bulb_bands=2, aged_yellow=0.18, seed=249,
    )
    make_lightbox_sign(
        "fascia_bingsutt_r", "金龍冰室", "KAM LUNG CAFE", "H", 1152, 340,
        bg_rgb=(246, 224, 176), cjk_rgb=INK_RED, eng_rgb=INK_JADE, emit_rgb=(255, 220, 150),
        serif=True, grime=0.46, rust=0.42, bulb_bands=2, aged_yellow=0.22, emit_scale=0.94, seed=250,
    )
    make_lightbox_sign(
        "fascia_roast_r", "明記燒味", "MING KEE ROAST MEAT", "H", 1152, 340,
        bg_rgb=(246, 220, 170), cjk_rgb=INK_RED, eng_rgb=INK_DARK, emit_rgb=(255, 216, 144),
        serif=True, grime=0.48, rust=0.44, bulb_bands=2, aged_yellow=0.24, emit_scale=0.94, seed=251,
    )
    make_lightbox_sign(
        "fascia_teahouse_r", "鴻運茶餐廳", "LUCKY CAFE", "H", 1024, 320,
        bg_rgb=IVORY_CLEAN, cjk_rgb=INK_RED, eng_rgb=INK_DARK, emit_rgb=(254, 220, 152),
        serif=True, grime=0.52, rust=0.48, bulb_bands=2, aged_yellow=0.24, emit_scale=0.94, seed=252,
    )

    # --- D. ROUND 2 DISTINCT SHOT 05 CORRIDOR SIGNS (NO DUPLICATE 燒味!) & HALLWAY NOTICES ---
    make_neon_sign(
        "sign_herbs_neon", "藥材", "", "H", 768, 440,
        plate_rgb=(14, 34, 22), cjk_neon_rgb=GOLD,
        border_neon_rgb=JADE, serif=True, seed=351,
    )
    make_neon_sign(
        "sign_teahouse_neon", "茶室", "", "H", 768, 440,
        plate_rgb=(42, 16, 12), cjk_neon_rgb=WARM_W,
        border_neon_rgb=GOLD, serif=True, seed=352,
    )

    # Gritty aged HK tenement hallway notices (for 408 doorway interior in DOOR/build.py!)
    for nname, bg_c, bd_c, hd_c, title_s, lines_s, sd_n in (
        ("hall_notice_red", (152, 22, 18), (208, 164, 62), (236, 208, 118),
         "大廈管理通告", ["進出請隨手關門", "慎防盜竊・保持清潔", "四零八號業主立案法團"], 601),
        ("hall_notice_paper", (202, 186, 146), (72, 56, 42), (144, 24, 20),
         "屋宇維修通知", ["走廊嚴禁吸煙", "切勿堆放雜物", "管理處啟"], 602),
    ):
        nw, nh = 384, 512
        nim = Image.new("RGB", (nw, nh), bg_c)
        ndr = ImageDraw.Draw(nim)
        ndr.rectangle([12, 12, nw - 12, nh - 12], outline=bd_c, width=6)
        ndr.rectangle([22, 22, nw - 22, nh - 22], outline=bd_c, width=2)
        _draw_text_centered(ndr, title_s, get_font(44, serif=True), nw * 0.5, 92, hd_c)
        ndr.line([(36, 138), (nw - 36, 138)], fill=bd_c, width=3)
        f_ln = get_font(30, serif=True)
        for li, ltxt in enumerate(lines_s):
            _draw_text_centered(ndr, ltxt, f_ln, nw * 0.5, 205 + li * 82, hd_c if bg_c[0] < 170 else (38, 32, 26))
        narr = _apply_weathering_frame(np.asarray(nim, dtype=np.float32), seed=sd_n, grime_amt=0.45, rust_amt=0.35, edge_dark=0.48)
        Image.fromarray(np.clip(narr, 0, 255).astype(np.uint8)).save(os.path.join(OUT_DIR, f"{nname}.png"))

    files = sorted(os.listdir(OUT_DIR))
    print(f"DONE: Generated {len(files)} Round 2 texture files in {OUT_DIR}")


if __name__ == "__main__":
    main()
