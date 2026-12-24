"""Generate procedural photorealistic Hong Kong street textures for STREET_PROPS using PIL.
Produces:
- assets/tex/hk_taxi_door.png       (crisp white '的士 / TAXI' door stencil with clean alpha)
- assets/tex/hk_taxi_roof.png       (illuminated warm-white acrylic 'TAXI' roof light box)
- assets/tex/hk_plate_yellow.png    (iconic yellow HK rear license plate 'JW 7283')
- assets/tex/hk_plate_yellow_2.png  (variant yellow HK rear license plate 'KH 4916')
- assets/tex/hk_plate_yellow_3.png  (variant yellow HK rear license plate 'LM 8305')
- assets/tex/hk_plate_yellow_4.png  (variant yellow HK rear license plate 'KF 5109')
- assets/tex/hk_plate_yellow_bus.png (variant yellow HK rear bus plate 'KZ 6182')
- assets/tex/hk_plate_white.png     (iconic white HK front license plate 'JW 7283')
- assets/tex/hk_bus_led.png         (KMB/Citybus amber dot-matrix LED '296C' route display)
- assets/tex/hk_street_sign.png     (authentic HK bilingual street plaque '海華道 HOI WAH RD')
- assets/tex/hk_bus_stop.png        (authentic HK bus stop pole sign '巴士站 BUS STOP 34A')
- assets/tex/hk_newsstand.png       (colorful HK magazines & newspapers rack display)
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX_DIR = os.path.join(ROOT, "assets", "tex")
os.makedirs(TEX_DIR, exist_ok=True)

NOTO_SANS_HK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
NOTO_SERIF_HK = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
DEJAVU_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def load_hk_font(size, serif=False):
    path = NOTO_SERIF_HK if serif else NOTO_SANS_HK
    if os.path.isfile(path):
        return ImageFont.truetype(path, size, index=4)  # index 4 = Noto CJK HK
    return ImageFont.load_default()


def load_latin_bold(size):
    for p in (DEJAVU_BOLD, "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", NOTO_SANS_HK):
        if os.path.isfile(p):
            return ImageFont.truetype(p, size, index=0)
    return ImageFont.load_default()


def make_hk_taxi_door():
    """Crisp white '的士 / TAXI' HK door stencil on transparent background."""
    W, H = 512, 320
    img = Image.new("RGBA", (W, H), (242, 240, 236, 0))
    draw = ImageDraw.Draw(img)

    f_zh = load_hk_font(124, serif=False)
    f_en = load_latin_bold(94)

    # Top line: 的士
    zh_txt = "的士"
    bb_zh = draw.textbbox((0, 0), zh_txt, font=f_zh)
    zw = bb_zh[2] - bb_zh[0]
    zx = (W - zw) // 2 - bb_zh[0]
    zy = 22 - bb_zh[1]
    draw.text((zx, zy), zh_txt, font=f_zh, fill=(246, 244, 240, 255))

    # Bottom line: TAXI
    en_txt = "TAXI"
    bb_en = draw.textbbox((0, 0), en_txt, font=f_en)
    ew = bb_en[2] - bb_en[0]
    ex = (W - ew) // 2 - bb_en[0]
    ey = 180 - bb_en[1]
    draw.text((ex, ey), en_txt, font=f_en, fill=(246, 244, 240, 255))

    # Very subtle wear/rain speckle in alpha only (keep crisp and readable!)
    rng = random.Random(101)
    px = img.load()
    for _ in range(320):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        r, g, b, a = px[x, y]
        if a > 40:
            px[x, y] = (r, g, b, max(165, a - rng.randint(15, 55)))

    out = os.path.join(TEX_DIR, "hk_taxi_door.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_taxi_roof():
    """Single clean translucent warm-white acrylic HK TAXI roof sign face (centered crimson TAXI, no heavy frame)."""
    W, H = 512, 192
    img = Image.new("RGB", (W, H), (236, 230, 214))
    draw = ImageDraw.Draw(img)

    # Subtle internal warm-white fluorescent tube vignette (warmer ivory center, gentle soft edge roll-off)
    for y in range(H):
        vy = abs((y / (H - 1)) * 2.0 - 1.0)
        for x in range(0, W, 4):
            vx = abs((x / (W - 1)) * 2.0 - 1.0)
            fall = max(0.76, 1.0 - 0.14 * (vx * vx) - 0.18 * (vy * vy))
            c = (int(240 * fall), int(233 * fall), int(214 * fall))
            draw.line([(x, y), (x + 3, y)], fill=c)

    # Subtle weathered seam along very bottom gasket edge only (no heavy black outer box)
    for y in range(H - 12, H):
        t = (y - (H - 12)) / 12.0
        c = (int(210 - 90 * t), int(202 - 88 * t), int(186 - 84 * t))
        draw.line([(0, y), (W - 1, y)], fill=c)

    # Single bold centered HK crimson-red TAXI lettering
    f = load_latin_bold(116)
    txt = "TAXI"
    bb = draw.textbbox((0, 0), txt, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = (W - tw) // 2 - bb[0]
    ty = (H - th) // 2 - bb[1] - 4
    draw.text((tx, ty), txt, font=f, fill=(182, 16, 18))

    out = os.path.join(TEX_DIR, "hk_taxi_roof.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_plate_yellow(filename, top_txt, bot_txt, seed=7):
    """Authentic Hong Kong yellow reflective two-line rear license plate (e.g. JW / 7283)."""
    W, H = 512, 320
    rng = random.Random(seed)
    img = Image.new("RGB", (W, H), (232, 180, 22))
    draw = ImageDraw.Draw(img)

    # Slight vertical gradient & road grime near bottom
    for y in range(H):
        v = y / (H - 1)
        dirt = 1.0 - 0.14 * (v ** 2.2) - 0.05 * ((1.0 - v) ** 3)
        r = int(236 * dirt)
        g = int(184 * dirt)
        b = int(24 * dirt)
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    # Subtle outer metallic frame bezel
    draw.rounded_rectangle([6, 6, W - 7, H - 7], radius=16, outline=(36, 32, 22), width=10)
    draw.rounded_rectangle([18, 18, W - 19, H - 19], radius=10, outline=(185, 142, 18), width=3)

    # Two-line bold black HK plate characters
    f_top = load_latin_bold(126)
    f_bot = load_latin_bold(128)

    bb1 = draw.textbbox((0, 0), top_txt, font=f_top)
    x1 = (W - (bb1[2] - bb1[0])) // 2 - bb1[0]
    y1 = 26 - bb1[1]
    draw.text((x1, y1), top_txt, font=f_top, fill=(18, 18, 18))

    bb2 = draw.textbbox((0, 0), bot_txt, font=f_bot)
    x2 = (W - (bb2[2] - bb2[0])) // 2 - bb2[0]
    y2 = 166 - bb2[1]
    draw.text((x2, y2), bot_txt, font=f_bot, fill=(18, 18, 18))

    # Two mounting screw caps
    for sx in (68, W - 68):
        draw.ellipse([sx - 9, 44 - 9, sx + 9, 44 + 9], fill=(165, 130, 24), outline=(45, 38, 22), width=2)

    # Subtle realistic rain grime wash along bottom & fine dust grain (no polka dots!)
    grime = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grime)
    for y in range(int(H * 0.65), H):
        a = int(58 * ((y - H * 0.65) / (H * 0.35)) ** 1.8)
        gd.line([(10, y), (W - 10, y)], fill=(32, 26, 16, a))
    for _ in range(90):
        px = rng.randint(14, W - 14)
        py = rng.randint(14, H - 14)
        gd.point((px, py), fill=(48, 38, 22, rng.randint(45, 95)))
    grime = grime.filter(ImageFilter.GaussianBlur(1.2))
    img = Image.alpha_composite(img.convert("RGBA"), grime).convert("RGB")

    out = os.path.join(TEX_DIR, filename)
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_plate_white(filename="hk_plate_white.png", txt="JW 7283"):
    """Authentic Hong Kong white reflective single-line front license plate."""
    W, H = 512, 144
    img = Image.new("RGB", (W, H), (234, 234, 228))
    draw = ImageDraw.Draw(img)

    for y in range(H):
        v = y / (H - 1)
        dirt = 1.0 - 0.12 * (v ** 2.0)
        c = int(236 * dirt)
        draw.line([(0, y), (W, y)], fill=(c, c, c - 4))

    draw.rounded_rectangle([5, 5, W - 6, H - 6], radius=12, outline=(32, 34, 36), width=8)
    f = load_latin_bold(86)
    bb = draw.textbbox((0, 0), txt, font=f)
    tx = (W - (bb[2] - bb[0])) // 2 - bb[0]
    ty = (H - (bb[3] - bb[1])) // 2 - bb[1]
    draw.text((tx, ty), txt, font=f, fill=(16, 17, 19))

    out = os.path.join(TEX_DIR, filename)
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_bus_led():
    """Glowing amber dot-matrix LED bus route box ('296C') for KMB double-decker."""
    W, H = 512, 192
    img = Image.new("RGB", (W, H), (8, 8, 10))
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)

    f = load_latin_bold(126)
    txt = "296C"
    bb = md.textbbox((0, 0), txt, font=f)
    tx = (W - (bb[2] - bb[0])) // 2 - bb[0]
    ty = (H - (bb[3] - bb[1])) // 2 - bb[1]
    md.text((tx, ty), txt, font=f, fill=255)

    # Rasterize onto crisp LED dot-matrix grid
    draw = ImageDraw.Draw(img)
    mpx = mask.load()
    step = 7
    for y in range(4, H - 4, step):
        for x in range(4, W - 4, step):
            v = mpx[x, y]
            if v > 96:
                draw.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 192, 34))
            else:
                draw.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(22, 18, 14))

    # Subtle LED bloom
    glow = img.filter(ImageFilter.GaussianBlur(2.6))
    img = Image.blend(img, glow, 0.35)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, W - 1, H - 1], outline=(28, 28, 30), width=10)

    out = os.path.join(TEX_DIR, "hk_bus_led.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_street_sign():
    """Authentic Hong Kong bilingual street name plaque (fictional Kowloon street)."""
    W, H = 512, 256
    img = Image.new("RGB", (W, H), (228, 226, 218))
    draw = ImageDraw.Draw(img)

    # Subtle weathered metal rain stains
    rng = random.Random(55)
    for y in range(H):
        v = y / (H - 1)
        g = int(230 - 18 * v)
        draw.line([(0, y), (W, y)], fill=(g, g - 2, g - 8))

    # Classic HK dark-green / black border frame
    draw.rectangle([8, 8, W - 9, H - 9], outline=(18, 52, 34), width=12)
    draw.rectangle([24, 24, W - 25, H - 25], outline=(38, 72, 52), width=3)

    f_zh = load_hk_font(94, serif=False)
    f_en = load_latin_bold(52)

    zh = "海 華 道"
    bb1 = draw.textbbox((0, 0), zh, font=f_zh)
    draw.text(((W - (bb1[2] - bb1[0])) // 2 - bb1[0], 34 - bb1[1]), zh, font=f_zh, fill=(16, 28, 22))

    en = "HOI WAH RD"
    bb2 = draw.textbbox((0, 0), en, font=f_en)
    draw.text(((W - (bb2[2] - bb2[0])) // 2 - bb2[0], 158 - bb2[1]), en, font=f_en, fill=(16, 28, 22))

    # Subtle rust/grime streaks near top bolts
    for sx in (54, W - 54):
        draw.ellipse([sx - 6, 36 - 6, sx + 6, 36 + 6], fill=(75, 62, 48))
        for dy in range(42, 110, 2):
            a = max(0, 1.0 - (dy - 42) / 68.0)
            c = (int(215 - 85 * a), int(208 - 95 * a), int(195 - 105 * a))
            draw.line([(sx - 2, dy), (sx + 2, dy)], fill=c)

    out = os.path.join(TEX_DIR, "hk_street_sign.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_bus_stop():
    """Authentic Hong Kong bus stop pole flag ('巴士站 / BUS STOP / 34A')."""
    W, H = 256, 384
    img = Image.new("RGB", (W, H), (225, 222, 214))
    draw = ImageDraw.Draw(img)

    # Top crimson-red HK bus header
    draw.rectangle([0, 0, W, 138], fill=(178, 26, 26))
    f_zh = load_hk_font(54, serif=False)
    f_en = load_latin_bold(30)
    f_num = load_latin_bold(82)

    zh = "巴士站"
    bb1 = draw.textbbox((0, 0), zh, font=f_zh)
    draw.text(((W - (bb1[2] - bb1[0])) // 2 - bb1[0], 18 - bb1[1]), zh, font=f_zh, fill=(246, 244, 240))

    en = "BUS STOP"
    bb2 = draw.textbbox((0, 0), en, font=f_en)
    draw.text(((W - (bb2[2] - bb2[0])) // 2 - bb2[0], 88 - bb2[1]), en, font=f_en, fill=(246, 244, 240))

    # Route box
    draw.rounded_rectangle([24, 166, W - 24, 294], radius=12, fill=(242, 240, 232), outline=(35, 38, 40), width=5)
    num = "34A"
    bb3 = draw.textbbox((0, 0), num, font=f_num)
    draw.text(((W - (bb3[2] - bb3[0])) // 2 - bb3[0], 190 - bb3[1]), num, font=f_num, fill=(20, 22, 25))

    # Dark footer bar
    draw.rectangle([0, 326, W, H], fill=(24, 58, 38))
    draw.rectangle([4, 4, W - 5, H - 5], outline=(35, 35, 35), width=6)

    out = os.path.join(TEX_DIR, "hk_bus_stop.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_newsstand():
    """Colorful Hong Kong street magazines, tabloids & newspaper covers for convenience store wire rack."""
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (30, 32, 36))
    draw = ImageDraw.Draw(img)
    rng = random.Random(2024)

    palettes = [
        ((210, 32, 36), (248, 224, 52), (242, 242, 238)),
        ((22, 118, 195), (248, 248, 244), (245, 192, 42)),
        ((242, 240, 232), (200, 28, 34), (25, 28, 34)),
        ((240, 145, 24), (25, 25, 30), (246, 244, 238)),
        ((28, 148, 86), (246, 244, 238), (242, 212, 48)),
        ((185, 38, 112), (248, 246, 242), (35, 38, 46)),
    ]
    cols, rows = 4, 3
    cw, rh = W // cols, H // rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * cw + 6, r * rh + 6
            x1, y1 = (c + 1) * cw - 6, (r + 1) * rh - 6
            bg, hdr, acc = palettes[(r * 4 + c) % len(palettes)]
            draw.rectangle([x0, y0, x1, y1], fill=bg, outline=(18, 18, 20), width=2)
            # Masthead banner
            draw.rectangle([x0 + 4, y0 + 4, x1 - 4, y0 + 34], fill=hdr)
            # Photo block + headline bars (abstract print blocks, no real brands/faces)
            draw.rectangle([x0 + 8, y0 + 42, x1 - 8, y0 + 104], fill=(rng.randint(55, 155), rng.randint(55, 155), rng.randint(55, 155)))
            draw.rectangle([x0 + 8, y0 + 112, x1 - 24, y0 + 124], fill=acc)
            draw.rectangle([x0 + 8, y0 + 130, x1 - 14, y0 + 140], fill=(232, 230, 224))
            draw.rectangle([x0 + 8, y0 + 144, x1 - 36, y0 + 152], fill=(210, 208, 202))

    out = os.path.join(TEX_DIR, "hk_newsstand.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_bus_windows():
    """Photorealistic softly lit night interior of a Hong Kong double-decker bus window:
    subtle warm ceiling strip light, dark passenger seat-back silhouettes, vertical stanchion poles,
    and muted night glass reflection tint."""
    W, H = 512, 256
    img = Image.new("RGB", (W, H), (22, 24, 28))
    draw = ImageDraw.Draw(img)

    # Soft dim interior cabin gradient (warmer near top ceiling fluorescent strip, darker lower down)
    for y in range(H):
        v = y / (H - 1)
        if v < 0.16:
            # Top fluorescent batten band
            t = 1.0 - abs(v - 0.08) / 0.10
            t = max(0.0, t)
            r = int(95 + 125 * t)
            g = int(85 + 115 * t)
            b = int(62 + 88 * t)
        else:
            fall = max(0.0, 1.0 - (v - 0.16) / 0.84)
            r = int(28 + 78 * (fall ** 1.3))
            g = int(26 + 68 * (fall ** 1.3))
            b = int(22 + 46 * (fall ** 1.3))
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    # Vertical stainless grab poles
    for px in (72, 184, 296, 412):
        draw.rectangle([px - 2, 12, px + 2, H - 1], fill=(38, 40, 44))

    # Row of dark passenger seat-back silhouettes across lower half
    for sx in range(18, W - 20, 62):
        draw.rounded_rectangle([sx, int(H * 0.48), sx + 44, H - 4], radius=10, fill=(18, 16, 18))
        # Subtle shoulder highlight from ceiling lamp
        draw.rounded_rectangle([sx + 6, int(H * 0.49), sx + 38, int(H * 0.54)], radius=4, fill=(44, 38, 34))

    # Soft blur so cabin feels recessed behind wet glass
    img = img.filter(ImageFilter.GaussianBlur(1.8))
    # Dark outer rubber window gasket border
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, W - 1, H - 1], outline=(10, 11, 13), width=8)

    out = os.path.join(TEX_DIR, "hk_bus_windows.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_bin_sticker():
    """Torn weathered HK litter bin sticker / old adhesive residue patch (256x256 RGBA)."""
    W, H = 256, 256
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    rng = random.Random(712)

    # Torn/peeling off-white rectangular sticker base with jagged missing corners
    poly = [
        (26, 38), (94, 30), (168, 35), (222, 48),
        (228, 118), (218, 198), (195, 224),
        (134, 218), (78, 228), (32, 212), (22, 134),
    ]
    draw.polygon(poly, fill=(196, 188, 174, 215))

    # Faded dark-grey/blue printed horizontal instruction bars & tiny icon box
    draw.rectangle([48, 56, 196, 76], fill=(64, 72, 78, 165))
    draw.rectangle([48, 92, 118, 152], outline=(78, 72, 68, 150), width=4)
    draw.rectangle([130, 96, 200, 108], fill=(95, 88, 82, 135))
    draw.rectangle([130, 118, 192, 128], fill=(95, 88, 82, 125))
    draw.rectangle([130, 138, 184, 148], fill=(95, 88, 82, 120))
    draw.rectangle([48, 170, 174, 184], fill=(138, 62, 34, 125))

    # Scrape marks & rain scuffs eating into alpha so it looks authentically weathered
    px = img.load()
    for _ in range(28):
        sx = rng.randint(18, W - 18)
        sy = rng.randint(24, H - 24)
        rx = rng.randint(8, 34)
        ry = rng.randint(4, 18)
        for y in range(max(0, sy - ry), min(H, sy + ry)):
            for x in range(max(0, sx - rx), min(W, sx + rx)):
                d = ((x - sx) / rx) ** 2 + ((y - sy) / ry) ** 2
                if d < 1.0:
                    r, g, b, a = px[x, y]
                    if a > 0:
                        px[x, y] = (int(r * 0.78), int(g * 0.74), int(b * 0.68), int(a * (0.25 + 0.65 * d)))

    img = img.filter(ImageFilter.GaussianBlur(0.6))
    out = os.path.join(TEX_DIR, "hk_bin_sticker.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_taxi_fare():
    """Authentic white-and-black/green HK Taxi Fare Table sticker (512x320 RGBA):
    收費表 FARE / 起錶 $27.0 / 其後每200米 $1.9 / 每分鐘等候 $1.3"""
    W, H = 512, 320
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer cream-white vinyl sticker with crisp dark green-black border
    draw.rounded_rectangle([6, 6, W - 7, H - 7], radius=14, fill=(236, 232, 222, 255), outline=(20, 44, 28, 255), width=7)
    # Header bar
    draw.rounded_rectangle([14, 14, W - 15, 86], radius=8, fill=(22, 72, 42, 255))
    f_hdr_zh = load_hk_font(44, serif=False)
    f_hdr_en = load_latin_bold(38)
    draw.text((48, 22), "收費表", font=f_hdr_zh, fill=(246, 244, 238, 255))
    draw.text((292, 28), "FARE", font=f_hdr_en, fill=(246, 244, 238, 255))

    # 3 crisp rows
    f_row_zh = load_hk_font(38, serif=False)
    f_price = load_latin_bold(42)
    rows = [
        ("起錶", "$27.0"),
        ("其後每200米", "$1.9"),
        ("每分鐘等候", "$1.3"),
    ]
    y_starts = [104, 174, 244]
    for idx, ((label, price), ry) in enumerate(zip(rows, y_starts)):
        if idx > 0:
            draw.line([(20, ry - 10), (W - 20, ry - 10)], fill=(65, 72, 68, 220), width=3)
        draw.text((30, ry), label, font=f_row_zh, fill=(22, 24, 26, 255))
        bb = draw.textbbox((0, 0), price, font=f_price)
        pw = bb[2] - bb[0]
        draw.text((W - 30 - pw - bb[0], ry + 2), price, font=f_price, fill=(18, 20, 22, 255))

    # Subtle lower-edge road-spray weathering
    rng = random.Random(303)
    grime = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grime)
    for y in range(int(H * 0.68), H - 8):
        a = int(42 * max(0.0, (y - H * 0.68) / (H * 0.32)) ** 1.6)
        gd.line([(12, y), (W - 12, y)], fill=(45, 36, 28, a))
    for _ in range(110):
        px = rng.randint(14, W - 14)
        py = rng.randint(14, H - 14)
        gd.point((px, py), fill=(58, 46, 36, rng.randint(35, 85)))
    img = Image.alpha_composite(img, grime)

    out = os.path.join(TEX_DIR, "hk_taxi_fare.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_taxi_5seats():
    """Iconic HK green-and-white pill/oval '5 SEATS' sticker (256x256 RGBA)."""
    W, H = 256, 256
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer white border oval/pill + rich HK transport green interior
    draw.ellipse([12, 18, W - 13, H - 19], fill=(242, 240, 234, 255))
    draw.ellipse([22, 28, W - 23, H - 29], fill=(18, 92, 48, 255))
    draw.ellipse([28, 34, W - 29, H - 35], outline=(235, 234, 226, 210), width=3)

    f_num = load_latin_bold(108)
    f_txt = load_latin_bold(42)

    bb1 = draw.textbbox((0, 0), "5", font=f_num)
    x1 = (W - (bb1[2] - bb1[0])) // 2 - bb1[0]
    y1 = 52 - bb1[1]
    draw.text((x1, y1), "5", font=f_num, fill=(246, 245, 240, 255))

    bb2 = draw.textbbox((0, 0), "SEATS", font=f_txt)
    x2 = (W - (bb2[2] - bb2[0])) // 2 - bb2[0]
    y2 = 160 - bb2[1]
    draw.text((x2, y2), "SEATS", font=f_txt, fill=(246, 245, 240, 255))

    out = os.path.join(TEX_DIR, "hk_taxi_5seats.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_taxi_forhire():
    """Crisp high-contrast backlit crimson-red 'FOR HIRE / 空車' illuminated LED flag (512x256 RGB)."""
    W, H = 512, 256
    img = Image.new("RGB", (W, H), (148, 10, 12))
    draw = ImageDraw.Draw(img)

    # Deep saturated crimson backlit glow so white lettering reads razor-sharp without bloom washout
    for y in range(H):
        vy = abs((y / (H - 1)) * 2.0 - 1.0)
        for x in range(0, W, 4):
            vx = abs((x / (W - 1)) * 2.0 - 1.0)
            fall = max(0.40, 1.0 - 0.24 * (vx * vx) - 0.28 * (vy * vy))
            c = (int(196 * fall), int(14 * fall), int(14 * fall))
            draw.line([(x, y), (x + 3, y)], fill=c)

    # Crisp dark outer plastic housing bezel + subtle inner highlight border
    draw.rectangle([0, 0, W - 1, H - 1], outline=(18, 8, 8), width=14)
    draw.rectangle([18, 18, W - 19, H - 19], outline=(245, 118, 108), width=4)

    f_en = load_latin_bold(68)
    f_zh = load_hk_font(104, serif=False)

    t1 = "FOR HIRE"
    bb1 = draw.textbbox((0, 0), t1, font=f_en)
    x1 = (W - (bb1[2] - bb1[0])) // 2 - bb1[0]
    y1 = 30 - bb1[1]
    draw.text((x1 + 2, y1 + 2), t1, font=f_en, fill=(75, 4, 4))
    draw.text((x1, y1), t1, font=f_en, fill=(255, 250, 246))

    t2 = "空車"
    bb2 = draw.textbbox((0, 0), t2, font=f_zh)
    x2 = (W - (bb2[2] - bb2[0])) // 2 - bb2[0]
    y2 = 114 - bb2[1]
    draw.text((x2 + 2, y2 + 2), t2, font=f_zh, fill=(75, 4, 4))
    draw.text((x2, y2), t2, font=f_zh, fill=(255, 252, 248))

    out = os.path.join(TEX_DIR, "hk_taxi_forhire.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_taxi_badges():
    """Crisp metallic-silver rear trunk badges ('TOYOTA', 'CROWN COMFORT', 'YXS10') on transparent alpha."""
    specs = [
        ("hk_taxi_badge_toyota.png", 384, 96, "TOYOTA", 66),
        ("hk_taxi_badge_crown.png", 512, 96, "CROWN COMFORT", 48),
        ("hk_taxi_badge_yxs10.png", 256, 80, "YXS10", 54),
    ]
    for fn, W, H, txt, sz in specs:
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        f = load_latin_bold(sz)
        bb = draw.textbbox((0, 0), txt, font=f)
        tx = (W - (bb[2] - bb[0])) // 2 - bb[0]
        ty = (H - (bb[3] - bb[1])) // 2 - bb[1]
        # Crisp dark bevel drop shadow + bright stamped metallic-silver chrome letters
        draw.text((tx + 3, ty + 3), txt, font=f, fill=(14, 14, 18, 210))
        draw.text((tx + 1, ty + 1), txt, font=f, fill=(40, 42, 48, 190))
        draw.text((tx, ty), txt, font=f, fill=(246, 248, 252, 255))
        out = os.path.join(TEX_DIR, fn)
        img.save(out, "PNG")
        print("WROTE", out)


def make_hk_hawker_menu():
    """Ultra-crisp warm aged-cream backlit HK street-food menu board (768x768 RGB):
    咖喱魚蛋 $15 / 燒賣 $15 / 雞蛋仔 $25 with subtle kitchen steam/grease weathering."""
    W, H = 768, 768
    img = Image.new("RGB", (W, H), (232, 208, 162))
    draw = ImageDraw.Draw(img)
    rng = random.Random(808)

    # Warm aged-ivory backlit acrylic vignette (rich warm cream, never clipped white!)
    for y in range(H):
        vy = abs((y / (H - 1)) * 2.0 - 1.0)
        for x in range(0, W, 4):
            vx = abs((x / (W - 1)) * 2.0 - 1.0)
            fall = max(0.70, 1.0 - 0.14 * (vx * vx) - 0.16 * (vy * vy))
            r = int(238 * fall)
            g = int(214 * fall)
            b = int(166 * fall)
            draw.line([(x, y), (x + 3, y)], fill=(r, g, b))

    # Brush lettering on yellowed paper. Vary baseline, angle and pressure per glyph.
    draw.rectangle([0, 0, W-1, H-1], outline=(74, 48, 27), width=9)
    f_zh = load_hk_font(144, serif=True)
    f_pr = load_hk_font(146, serif=True)
    for row, (dish, price) in enumerate((("咖喱魚蛋", "$15"), ("燒賣", "$15"), ("雞蛋仔", "$25"))):
        for word, x0, advance, font in ((dish, 85, 114, f_zh), (price, 535, 87, f_pr)):
            for i, ch in enumerate(word):
                mask = Image.new("L", (210, 210))
                ImageDraw.Draw(mask).text((105,105), ch, anchor="mm", font=font, fill=255,
                                          stroke_width=rng.choice((0, 1, 1, 2)))
                mask = mask.transform(mask.size, Image.Transform.AFFINE, (1,.09,-9,0,1,0), Image.Resampling.BICUBIC)
                mask = mask.rotate(rng.uniform(-5,5), resample=Image.Resampling.BICUBIC)
                mask = mask.resize((155, rng.randint(237,252)), Image.Resampling.LANCZOS)
                img.paste((35,25,17), (x0+i*advance-77, 13+row*238+rng.randint(-6,6)), mask)

    # Authentic kitchen steam/grease, rain-edge & corner weathering (heavier grime at corners/bottom, crisp readable text!)
    stain = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stain)
    for y in range(int(H * 0.70), H - 12):
        a = int(52 * max(0.0, (y - H * 0.70) / (H * 0.30)) ** 1.55)
        sd.line([(14, y), (W - 14, y)], fill=(86, 58, 28, a))
    # Subtle damp darkened corner grime blooms (authentic outdoor street-stall poster/acrylic wear)
    for cx_c, cy_c in ((26, 26), (W - 26, 26), (26, H - 26), (W - 26, H - 26)):
        for rad_c, a_c in ((128, 28), (82, 38), (44, 48)):
            sd.ellipse([cx_c - rad_c, cy_c - rad_c, cx_c + rad_c, cy_c + rad_c], fill=(78, 52, 26, a_c))
    # Subtle vertical rain-water tea drip streaks near top edge
    for _ in range(36):
        dx_s = rng.randint(18, W - 18)
        dh_s = rng.randint(28, 125)
        sd.line([(dx_s, 10), (dx_s + rng.randint(-3, 3), 10 + dh_s)], fill=(96, 66, 32, rng.randint(18, 42)), width=rng.randint(2, 5))
    for _ in range(280):
        sx = rng.randint(14, W - 14)
        sy = rng.randint(14, H - 14)
        rr = rng.randint(10, 46)
        near_edge = (sx < 120 or sx > W - 120 or sy < 120 or sy > H - 120)
        a_st = rng.randint(16, 36) if near_edge else rng.randint(5, 16)
        sd.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], fill=(104, 72, 36, a_st))
    stain = stain.filter(ImageFilter.GaussianBlur(7.5))
    img = Image.alpha_composite(img.convert("RGBA"), stain).convert("RGB")

    out = os.path.join(TEX_DIR, "hk_hawker_menu.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_hawker_chestnut():
    """Glowing warm backlit horizontal plaque '炒栗子' (512x256 RGB) matching Refs 05 & 06."""
    W, H = 512, 256
    img = Image.new("RGB", (W, H), (248, 220, 152))
    draw = ImageDraw.Draw(img)

    for y in range(H):
        vy = abs((y / (H - 1)) * 2.0 - 1.0)
        for x in range(0, W, 4):
            vx = abs((x / (W - 1)) * 2.0 - 1.0)
            fall = max(0.72, 1.0 - 0.14 * (vx * vx) - 0.16 * (vy * vy))
            draw.line([(x, y), (x + 3, y)], fill=(int(252 * fall), int(222 * fall), int(148 * fall)))

    draw.rectangle([0, 0, W - 1, H - 1], outline=(52, 24, 16), width=14)
    draw.rectangle([18, 18, W - 19, H - 19], outline=(182, 28, 18), width=6)

    f_zh = load_hk_font(132, serif=True)
    txt = "炒栗子"
    bb = draw.textbbox((0, 0), txt, font=f_zh)
    cx = (W - (bb[2] - bb[0])) // 2 - bb[0]
    cy = (H - (bb[3] - bb[1])) // 2 - bb[1]
    draw.text((cx, cy), txt, font=f_zh, fill=(176, 22, 16))

    out = os.path.join(TEX_DIR, "hk_hawker_chestnut.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_taxi_spray():
    """High-res arcing backlit tire water-splash fan texture (1024x512 RGBA).
    Dense frothy origin at bottom-left tire contact patch, arcing upward & backward in feathery translucent mist
    and fine ballistic water-spray ribbons/filaments — ZERO floating white confetti dots!"""
    W, H = 1024, 512
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    rng = random.Random(4249)

    # 1. Dense frothy backlit mist veil arcing upward & backward from bottom-left contact patch (u=0.05, v=0.92)
    for _ in range(320):
        u = rng.random() ** 1.25  # denser near tire contact patch, tapering smoothly along wake
        arc_h = 0.68 * math.sin(min(1.0, u * 1.04) * math.pi * 0.86) + 0.16 * u
        v_spread = rng.random() ** 1.30
        cx = int((0.05 + 0.87 * u) * W)
        cy = int((0.93 - arc_h * v_spread * 0.80) * H)
        rx = int(rng.uniform(34, 110) * (0.50 + 0.65 * u))
        ry = int(rng.uniform(14, 44) * (0.48 + 0.55 * u))
        fade = (1.0 - 0.55 * u) * (1.0 - 0.30 * v_spread)
        a = int(min(225, rng.uniform(52, 118) * fade))
        shade = rng.randint(196, 242)
        draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(shade, min(255, shade + 6), min(255, shade + 12), a))

    # Extra low frothy contact-patch wake hugging the wet road immediately behind the rolling tire
    for _ in range(140):
        u = rng.random() ** 1.55
        cx = int((0.04 + 0.68 * u) * W)
        cy = int((0.94 - rng.uniform(0.0, 0.22) * (0.4 + 0.6 * u)) * H)
        rx = int(rng.uniform(28, 78) * (0.6 + 0.5 * u))
        ry = int(rng.uniform(10, 26))
        a = int(min(235, rng.uniform(75, 148) * (1.0 - 0.62 * u)))
        shade = rng.randint(210, 248)
        draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(shade, min(255, shade + 4), 255, a))

    img = img.filter(ImageFilter.GaussianBlur(11.0))

    # 2. Crisp glistening ballistic arcing water-spray filaments & feathery sheet streaks (ZERO confetti dots!)
    streaks = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(streaks)
    for _ in range(780):
        u0 = rng.random() ** 1.40
        launch_ang = rng.uniform(0.08, 0.60)
        t0 = u0 * 0.78
        dt = rng.uniform(0.06, 0.22) * (1.0 - 0.28 * u0)
        t1 = min(0.95, t0 + dt)
        g_arc = rng.uniform(0.52, 0.92)
        y_base = 0.94 - rng.uniform(0.0, 0.08)
        pts = []
        for s in range(6):
            ts = t0 + (t1 - t0) * (s / 5.0)
            xs = int((0.04 + 0.91 * ts) * W)
            ys = int((y_base - (launch_ang * 1.48 * ts - 0.5 * g_arc * ts * ts)) * H)
            pts.append((xs, ys))
        fade = max(0.10, (1.0 - 0.68 * t0) * (1.0 - 0.28 * launch_ang))
        a = int(min(245, rng.uniform(115, 228) * fade))
        c_val = rng.randint(212, 250)
        w_line = rng.choice((1, 1, 2, 2, 3))
        dd.line(pts, fill=(c_val, min(255, c_val + 4), min(255, c_val + 10), a), width=w_line)

    # Subtle secondary darker wet-spray depth ribbons for photorealistic volume contrast (matches Gold 01!)
    for _ in range(200):
        u0 = rng.random() ** 1.4
        t0 = u0 * 0.72
        dt = rng.uniform(0.06, 0.17)
        launch_ang = rng.uniform(0.06, 0.44)
        g_arc = rng.uniform(0.55, 0.85)
        pts = []
        for s in range(5):
            ts = t0 + dt * (s / 4.0)
            xs = int((0.05 + 0.89 * ts) * W)
            ys = int((0.94 - (launch_ang * 1.38 * ts - 0.5 * g_arc * ts * ts)) * H)
            pts.append((xs, ys))
        a = int(rng.uniform(46, 98) * (1.0 - 0.62 * t0))
        dd.line(pts, fill=(108, 118, 130, a), width=rng.choice((2, 3)))

    streaks = streaks.filter(ImageFilter.GaussianBlur(1.1))
    img = Image.alpha_composite(img, streaks)

    # 3. Smooth 0-alpha feathered fade along all 4 border margins so ZERO rectangular card edges ever appear!
    px = img.load()
    for y in range(H):
        fy = min(1.0, min(y / 58.0, (H - 1 - y) / 28.0))
        for x in range(W):
            fx = min(1.0, min(x / 42.0, (W - 1 - x) / 88.0))
            m = fx * fy
            if m < 1.0:
                r, g, b, a = px[x, y]
                px[x, y] = (r, g, b, int(a * m * m))

    out = os.path.join(TEX_DIR, "hk_taxi_spray.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_tarp_stripe():
    """Saturated weathered dark bottle-green (#0E4426) & dirty warm-cream (#DFD2AE) striped canvas awning (512x512 RGB)."""
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (223, 210, 174))  # #DFD2AE dirty warm-cream canvas
    draw = ImageDraw.Draw(img)
    rng = random.Random(909)

    stripe_w = 64
    for x0 in range(0, W, stripe_w * 2):
        # Rich unmistakable weathered dark bottle-green (#0E4426) stripe
        draw.rectangle([x0, 0, x0 + stripe_w - 1, H - 1], fill=(14, 68, 38))
        # Subtle darker woven canvas selvedge seam along stripe boundary
        draw.line([(x0, 0), (x0, H - 1)], fill=(8, 40, 22), width=2)
        draw.line([(x0 + stripe_w - 1, 0), (x0 + stripe_w - 1, H - 1)], fill=(8, 40, 22), width=2)

    # Vertical rain runoff streaks along valance/eave edges (uniform sepia-darkening, ZERO rainbow RGB jitter!)
    for _ in range(210):
        x = rng.randrange(W)
        y = rng.choice((0, H - 1))
        br, bg, bb = img.getpixel((x, y))
        fac = rng.uniform(0.66, 0.92)
        draw.line(
            (x, y, x + rng.randint(-2, 2), y + (1 if y == 0 else -1) * rng.randint(8, 96)),
            fill=(int(br * fac), int(bg * fac * 0.97), int(bb * fac * 0.91)),
            width=rng.randint(1, 4),
        )

    # Heavy canvas warp/weft micro-weave texture
    px = img.load()
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            r, g, b = px[x, y]
            w_mod = 0.92 if ((x // 2 + y // 2) % 2 == 0) else 1.03
            px[x, y] = (min(255, int(r * w_mod)), min(255, int(g * w_mod)), min(255, int(b * w_mod)))

    # Organic rain-soot grime mottling (preserves rich dark bottle-green & dirty warm-cream contrast!)
    grime = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grime)
    for _ in range(420):
        gx = rng.randint(0, W - 1)
        gy = rng.randint(0, H - 1)
        rx = rng.randint(10, 40)
        ry = rng.randint(18, 72)
        gd.ellipse([gx - rx, gy - ry, gx + rx, gy + ry], fill=(22, 20, 14, rng.randint(10, 28)))
    grime = grime.filter(ImageFilter.GaussianBlur(6.0))
    img = Image.alpha_composite(img.convert("RGBA"), grime).convert("RGB")

    out = os.path.join(TEX_DIR, "hk_tarp_stripe.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_foam_box_textures():
    """Heavily distressed wet-market EPS foam seafood box stencils ('海鮮', '鮮蝦', '龍蝦', '東星斑'):
    muted damp polystyrene Value 0.52-0.72 (NOT bright showroom white!), heavy wet bottom-edge grime,
    dirty brownish-grey water stains, scuffed corners & worn amber packing tape."""
    specs = [
        ("hk_foam_box_label.png",   "海鮮",   (22, 48, 86),  True,  111),
        ("hk_foam_box_shrimp.png",  "鮮蝦",   (132, 28, 22), False, 222),
        ("hk_foam_box_lobster.png", "龍蝦",   (132, 28, 22), False, 333),
        ("hk_foam_box_garoupa.png", "東星斑", (124, 26, 20), False, 444),
    ]
    W, H = 512, 256
    for fn, label, ink_col, draw_fish, seed in specs:
        rng = random.Random(seed)
        img = Image.new("RGB", (W, H), (168, 160, 146))
        draw = ImageDraw.Draw(img)

        # Weathered damp EPS polystyrene base (Value ~0.55..0.68 sRGB, heavier wet darkening at bottom & top rim)
        for y in range(H):
            v = y / (H - 1)
            shade = 1.0 - 0.36 * (v ** 1.65) - 0.16 * ((1.0 - v) ** 2.0)
            c = (int(176 * shade), int(168 * shade), int(154 * shade))
            draw.line([(0, y), (W, y)], fill=c)

        # Fine EPS foam bead grain texture
        px = img.load()
        for y in range(0, H, 2):
            for x in range(0, W, 2):
                d = rng.randint(-10, 8)
                r, g, b = px[x, y]
                c2 = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)))
                px[x, y] = c2
                if x + 1 < W:
                    px[x + 1, y] = c2
                if y + 1 < H:
                    px[x, y + 1] = c2

        # Recessed molded foam side panel groove & dark wet lid seam line
        draw.rectangle([14, 16, W - 15, H - 17], outline=(128, 120, 108), width=4)
        draw.line([(0, 48), (W, 48)], fill=(78, 70, 60), width=6)
        draw.line([(0, 53), (W, 53)], fill=(116, 108, 96), width=2)

        # Crisp slightly worn Cantonese stencil text
        f_sz = 92 if len(label) <= 2 else 78
        f_zh = load_hk_font(f_sz, serif=False)
        bb = draw.textbbox((0, 0), label, font=f_zh)
        tx = (W - (bb[2] - bb[0])) // 2 - bb[0]
        ty = (128 if not draw_fish else 112) - (bb[3] - bb[1]) // 2 - bb[1]
        draw.text((tx, ty), label, font=f_zh, fill=ink_col)

        if draw_fish:
            # Simple stylized blue seafood fish silhouette underneath '海鮮'
            fy = 194
            draw.ellipse([W // 2 - 54, fy - 20, W // 2 + 40, fy + 20], outline=ink_col, width=5)
            draw.polygon([(W // 2 + 36, fy), (W // 2 + 64, fy - 18), (W // 2 + 64, fy + 18)], outline=ink_col, fill=ink_col)
            draw.ellipse([W // 2 - 36, fy - 5, W // 2 - 28, fy + 3], fill=ink_col)

        # Worn, soiled amber/ochre packing tape strips across lid seam + side edge wrap!
        tape = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        td = ImageDraw.Draw(tape)
        for tx0, th_t in ((76, 138), (W - 124, 130)):
            td.rectangle([tx0 - 3, 0, tx0 + 43, th_t + 3], fill=(56, 40, 16, 135))
            td.rectangle([tx0, 0, tx0 + 40, th_t], fill=(176, 126, 34, 200))
            td.rectangle([tx0 + 8, 0, tx0 + 20, th_t - 4], fill=(204, 162, 68, 65))
            for fx in range(tx0, tx0 + 40, 3):
                td.line([(fx, th_t - 3), (fx + 1, th_t + rng.randint(0, 7))], fill=(142, 98, 26, 155), width=2)
        td.rectangle([0, 34, 150, 60], fill=(172, 122, 32, 175))
        td.rectangle([W - 142, 34, W, 60], fill=(172, 122, 32, 175))
        tape = tape.filter(ImageFilter.GaussianBlur(0.9))
        img = Image.alpha_composite(img.convert("RGBA"), tape)

        # Heavy wet-market damp grime, dirty brownish-grey water stains & scuffed corners!
        soot = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(soot)
        # Organic mottled brownish-grey damp blotches across mid-walls (kills pristine clean foam look!)
        for _ in range(42):
            bx = rng.randint(12, W - 12)
            by = rng.randint(18, H - 18)
            rx = rng.randint(18, 64)
            ry = rng.randint(12, 42)
            sd.ellipse([bx - rx, by - ry, bx + rx, by + ry], fill=(64, 52, 38, rng.randint(18, 46)))
        # Heavy damp capillary grime rising from crate bottom (bottom 45%)
        wave_a = rng.uniform(0.0, 6.28)
        wave_b = rng.uniform(0.0, 6.28)
        for x in range(0, W, 2):
            u = x / max(1, W - 1)
            edge_boost = 44.0 * (abs(2.0 * u - 1.0) ** 1.8)
            wick_h = int(72 + 28 * math.sin(u * 9.5 + wave_a) + 18 * math.cos(u * 21.0 + wave_b) + edge_boost)
            for y in range(max(0, H - wick_h), H):
                t = (y - (H - wick_h)) / max(1, wick_h)
                a_w = int(205 * (t ** 1.35))
                sd.line([(x, y), (x + 1, y)], fill=(34, 27, 19, a_w))
        # Dirty vertical fish-melt water runoff streaks dripping down from lid seam
        for _ in range(74):
            sx = rng.randint(6, W - 6)
            sh = rng.randint(36, 175)
            sw = rng.randint(2, 9)
            a_st = rng.randint(32, 74)
            for dy in range(sh):
                a_cur = int(a_st * (1.0 - dy / sh))
                sd.line([(sx, 44 + dy), (sx + sw, 44 + dy)], fill=(44, 35, 25, a_cur))
        # Continuous darkened grime band along lid seam groove & heavily scuffed outer corner edges
        for y in range(36, 62):
            a_s = int(112 * (1.0 - abs(y - 49) / 13.0))
            sd.line([(0, y), (W, y)], fill=(38, 30, 22, a_s))
        for x in range(0, 44):
            a_e = int(115 * (1.0 - x / 44.0) ** 1.4)
            sd.line([(x, 0), (x, H)], fill=(40, 32, 23, a_e))
            sd.line([(W - 1 - x, 0), (W - 1 - x, H)], fill=(40, 32, 23, a_e))
        # Irregular chipped/scuffed foam edge wear along rim & corners
        for _ in range(44):
            side = rng.choice(("top", "bot", "left", "right"))
            if side == "top":
                cx, cy, rx, ry = rng.randint(10, W - 10), rng.randint(0, 7), rng.randint(6, 20), rng.randint(2, 6)
            elif side == "bot":
                cx, cy, rx, ry = rng.randint(10, W - 10), rng.randint(H - 8, H - 1), rng.randint(8, 22), rng.randint(3, 7)
            elif side == "left":
                cx, cy, rx, ry = rng.randint(0, 7), rng.randint(10, H - 10), rng.randint(2, 6), rng.randint(6, 20)
            else:
                cx, cy, rx, ry = rng.randint(W - 8, W - 1), rng.randint(10, H - 10), rng.randint(2, 6), rng.randint(6, 20)
            sd.rectangle([cx - rx, cy - ry, cx + rx, cy + ry], fill=(36, 28, 21, rng.randint(85, 145)))
        soot = soot.filter(ImageFilter.GaussianBlur(3.4))
        img = Image.alpha_composite(img, soot).convert("RGB")

        out = os.path.join(TEX_DIR, fn)
        img.save(out, "PNG")
        print("WROTE", out)


def make_hk_minibus_route():
    """Glowing amber-gold HK Red Minibus route box '旺角 小巴' (512x160 RGB)."""
    W, H = 512, 160
    img = Image.new("RGB", (W, H), (14, 12, 10))
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, W - 1, H - 1], outline=(38, 22, 18), width=10)
    draw.rectangle([12, 12, W - 13, H - 13], fill=(18, 14, 10))

    f_zh = load_hk_font(86, serif=False)
    txt = "旺角 小巴"
    bb = draw.textbbox((0, 0), txt, font=f_zh)
    tx = (W - (bb[2] - bb[0])) // 2 - bb[0]
    ty = (H - (bb[3] - bb[1])) // 2 - bb[1]
    draw.text((tx, ty), txt, font=f_zh, fill=(255, 198, 48))

    glow = img.filter(ImageFilter.GaussianBlur(2.5))
    img = Image.blend(img, glow, 0.30)
    out = os.path.join(TEX_DIR, "hk_minibus_route.png")
    img.save(out, "PNG")
    print("WROTE", out)


def make_hk_minibus_stencil():
    """Crisp dark crimson HK minibus rear/side lettering '公共小巴 PUBLIC LIGHT BUS 16 SEATS' (1024x160 RGBA)."""
    W, H = 1024, 160
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    f_zh = load_hk_font(80, serif=False)
    f_en = load_latin_bold(41)
    col = (146, 12, 12, 255)

    zh = "公共小巴"
    en = "PUBLIC LIGHT BUS 16 SEATS"
    bb1 = draw.textbbox((0, 0), zh, font=f_zh)
    bb2 = draw.textbbox((0, 0), en, font=f_en)
    gap = 22
    tot_w = (bb1[2] - bb1[0]) + gap + (bb2[2] - bb2[0])
    x0 = max(12, (W - tot_w) // 2)
    draw.text((x0 - bb1[0], (H - (bb1[3] - bb1[1])) // 2 - bb1[1]), zh, font=f_zh, fill=col)
    draw.text((x0 + (bb1[2] - bb1[0]) + gap - bb2[0], (H - (bb2[3] - bb2[1])) // 2 - bb2[1] + 5), en, font=f_en, fill=col)

    out = os.path.join(TEX_DIR, "hk_minibus_stencil.png")
    img.save(out, "PNG")
    print("WROTE", out)


if __name__ == "__main__":
    make_hk_taxi_door()
    make_hk_taxi_roof()
    make_hk_taxi_fare()
    make_hk_taxi_5seats()
    make_hk_taxi_forhire()
    make_hk_taxi_badges()
    make_hk_plate_yellow("hk_plate_yellow.png", "JW", "7283", seed=7)
    make_hk_plate_yellow("hk_plate_yellow_ld.png", "LD", "7281", seed=23)
    make_hk_plate_yellow("hk_plate_yellow_2.png", "KH", "4916", seed=19)
    make_hk_plate_yellow("hk_plate_yellow_3.png", "LM", "8305", seed=31)
    make_hk_plate_yellow("hk_plate_yellow_4.png", "KF", "5109", seed=43)
    make_hk_plate_yellow("hk_plate_yellow_bus.png", "KZ", "6182", seed=57)
    make_hk_plate_yellow("hk_plate_yellow_minibus.png", "MT", "4426", seed=61)
    make_hk_plate_yellow("hk_plate_yellow_scooter.png", "VB", "3167", seed=73)
    make_hk_plate_white("hk_plate_white.png", "KF 3627")
    make_hk_hawker_menu()
    make_hk_hawker_chestnut()
    make_hk_taxi_spray()
    make_hk_tarp_stripe()
    make_hk_foam_box_textures()
    make_hk_minibus_route()
    make_hk_minibus_stencil()
    make_hk_bus_led()
    make_hk_bus_windows()
    make_hk_bin_sticker()
    make_hk_street_sign()
    make_hk_bus_stop()
    make_hk_newsstand()
