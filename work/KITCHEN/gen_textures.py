"""Generate procedural PBR textures for KITCHEN and PROPS into assets/tex/.
Run with system python3 (which has Pillow):
    python3 work/KITCHEN/gen_textures.py
All textures are 100% original procedural art (zero logos, brands, faces, or readable real addresses).
"""
import os
import math
import random
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX_DIR = os.path.join(ROOT, "assets", "tex")
os.makedirs(TEX_DIR, exist_ok=True)


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(v)))


def gen_kitchen_tile():
    """1024x1024 diagonal vintage cream & charcoal ceramic checkerboard floor tile."""
    N = 1024
    col = Image.new("RGB", (N, N), (218, 210, 192))
    rgh = Image.new("L", (N, N), 95)
    bmp = Image.new("L", (N, N), 220)
    rng = random.Random(42)

    # Diagonal 4x4 repeating checkerboard (period = N, tile diagonal = N/4 = 256px)
    # Using rotated coordinates u = (x + y), v = (x - y) mod period
    # Period in (x+y) for 4 diagonal repeats across N=1024: tile_span = N / 4 = 256
    # Because (x+N, y) shifts u by +N = 4*256 (even!) and v by +N = 4*256 (even!), it tiles seamlessly!
    span = 128  # half-period -> 8 diagonal tiles across 1024px (~0.16m tiles at 1.28m UV repeat)
    grout = 5

    # Pre-generate per-tile color & roughness jitter
    tile_var = {}
    for ti in range(-16, 32):
        for tj in range(-16, 32):
            # wrap indices mod 8 for seamless tiling
            k = (ti % 8, tj % 8)
            if k not in tile_var:
                tile_var[k] = (
                    rng.randint(-8, 8),
                    rng.randint(-7, 7),
                    rng.randint(-6, 6),
                    rng.randint(-14, 14),
                )

    cpx = col.load()
    rpx = rgh.load()
    bpx = bmp.load()

    for y in range(N):
        for x in range(N):
            u = x + y
            v = x - y
            ti = u // span
            tj = v // span
            fu = u % span
            fv = v % span
            du = min(fu, span - 1 - fu)
            dv = min(fv, span - 1 - fv)
            edge = min(du, dv)

            # subtle speckle noise
            n = ((x * 374761393 + y * 668265263) ^ (x * 1274126177)) & 255
            sn = (n / 255.0 - 0.5)

            if edge < grout:
                # Warm dark gray grout slightly recessed
                g = 62 + int(sn * 14)
                cpx[x, y] = (clamp(g + 4), clamp(g + 2), clamp(g - 3))
                rpx[x, y] = clamp(215 + int(sn * 20))
                bpx[x, y] = clamp(40 + edge * 18)
            else:
                is_dark = ((ti + tj) & 1) == 1
                dr, dg, db, drgh = tile_var[(ti % 8, tj % 8)]
                # Subtle micro-scuff & vintage patina near edges
                edge_wear = max(0.0, 1.0 - (edge - grout) / 10.0)
                if is_dark:
                    base = (36 + dr, 35 + dg, 34 + db)
                    r_val = 78 + drgh + int(edge_wear * 24)
                else:
                    base = (212 + dr, 203 + dg, 182 + db)
                    r_val = 82 + drgh + int(edge_wear * 22)
                # Subtle mottling
                m = int(math.sin(x * 0.045) * math.cos(y * 0.041) * 5 + sn * 9)
                cpx[x, y] = (
                    clamp(base[0] + m - edge_wear * 12),
                    clamp(base[1] + m - edge_wear * 12),
                    clamp(base[2] + m - edge_wear * 10),
                )
                rpx[x, y] = clamp(r_val + int(sn * 16))
                bevel_b = 180 + min(45, (edge - grout) * 9)
                bpx[x, y] = clamp(bevel_b + int(sn * 6))

    # Slight soft wear pass on roughness
    rgh = rgh.filter(ImageFilter.GaussianBlur(radius=0.8))
    bmp = bmp.filter(ImageFilter.GaussianBlur(radius=1.0))

    col.save(os.path.join(TEX_DIR, "kitchen_tile.png"))
    rgh.save(os.path.join(TEX_DIR, "kitchen_tile_rough.png"))
    bmp.save(os.path.join(TEX_DIR, "kitchen_tile_bump.png"))


def gen_subway_tile():
    """1024x1024 glossy off-white/warm-ivory subway tile backsplash (2:1 running bond)."""
    W, H = 1024, 1024
    col = Image.new("RGB", (W, H), (225, 220, 208))
    rgh = Image.new("L", (W, H), 48)
    bmp = Image.new("L", (W, H), 230)
    rng = random.Random(101)

    rows = 12
    cols = 6
    rh = H / rows
    cw = W / cols
    grout = 4.0

    tile_var = {}
    for r in range(rows):
        for c in range(cols + 1):
            tile_var[(r, c % cols)] = (
                rng.randint(-7, 7),
                rng.randint(-6, 6),
                rng.randint(-6, 6),
                rng.randint(-10, 12),
            )

    cpx, rpx, bpx = col.load(), rgh.load(), bmp.load()
    for y in range(H):
        r = int(y / rh)
        fy = y - r * rh
        dy = min(fy, rh - fy)
        x_off = (cw * 0.5) if (r & 1) else 0.0
        for x in range(W):
            xs = (x + x_off) % W
            c = int(xs / cw)
            fx = xs - c * cw
            dx = min(fx, cw - fx)
            edge = min(dx, dy)

            n = ((x * 2654435761 ^ y * 2246822519) >> 8) & 255
            sn = n / 255.0 - 0.5

            if edge < grout:
                g = 112 + int(sn * 16)
                cpx[x, y] = (clamp(g + 4), clamp(g + 1), clamp(g - 4))
                rpx[x, y] = clamp(220 + int(sn * 18))
                bpx[x, y] = clamp(30 + int(edge / grout * 70))
            else:
                dr, dg, db, drgh = tile_var[(r % rows, c % cols)]
                # Ceramic glaze slight pillowed bevel
                bevel = min(1.0, (edge - grout) / 8.0)
                wave = math.sin(fx * 0.07 + r) * math.cos(fy * 0.09 + c) * 3.0
                cpx[x, y] = (
                    clamp(228 + dr + wave + sn * 5 - (1 - bevel) * 14),
                    clamp(222 + dg + wave + sn * 5 - (1 - bevel) * 14),
                    clamp(208 + db + wave + sn * 4 - (1 - bevel) * 12),
                )
                rpx[x, y] = clamp(42 + drgh + int(sn * 10) + int((1 - bevel) * 28))
                bpx[x, y] = clamp(150 + int(bevel * 90 + wave * 2))

    bmp = bmp.filter(ImageFilter.GaussianBlur(radius=1.1))
    col.save(os.path.join(TEX_DIR, "subway_tile.png"))
    rgh.save(os.path.join(TEX_DIR, "subway_tile_rough.png"))
    bmp.save(os.path.join(TEX_DIR, "subway_tile_bump.png"))


def gen_butcher_block():
    """1024x1024 worn warm oak/maple butcher-block countertop texture."""
    W, H = 1024, 1024
    col = Image.new("RGB", (W, H))
    rgh = Image.new("L", (W, H))
    rng = random.Random(202)
    slats = 16
    sh = H // slats

    slat_tones = []
    for s in range(slats):
        slat_tones.append((
            rng.randint(135, 178),
            rng.randint(92, 126),
            rng.randint(54, 78),
            rng.uniform(0.0, 6.28),
            rng.uniform(0.015, 0.032),
            rng.randint(85, 130),
        ))

    cpx, rpx = col.load(), rgh.load()
    for y in range(H):
        s = min(slats - 1, y // sh)
        fy = y - s * sh
        r0, g0, b0, ph, freq, rgh0 = slat_tones[s]
        seam = min(fy, sh - 1 - fy)
        for x in range(W):
            # Wood grain running along X
            grain = (
                math.sin(x * freq + ph + math.sin(fy * 0.22) * 2.2) * 10
                + math.sin(fy * 0.65 + math.sin(x * 0.012 + ph) * 3.0) * 7
            )
            n = ((x * 73856093 ^ y * 19349663) >> 4) & 255
            sn = (n / 255.0 - 0.5) * 8
            # Slight center wear sheen & subtle darkening
            wear = math.exp(-((x - W * 0.5) ** 2) / (W * W * 0.18)) * 0.22
            seam_dark = 0.72 if seam == 0 else (0.88 if seam == 1 else 1.0)
            cpx[x, y] = (
                clamp((r0 + grain + sn) * seam_dark * (1.0 - wear * 0.14)),
                clamp((g0 + grain * 0.78 + sn) * seam_dark * (1.0 - wear * 0.16)),
                clamp((b0 + grain * 0.52 + sn) * seam_dark * (1.0 - wear * 0.18)),
            )
            rpx[x, y] = clamp(rgh0 - int(wear * 35) + int(grain * 1.2 + sn))

    col.save(os.path.join(TEX_DIR, "butcher_block.png"))
    rgh.save(os.path.join(TEX_DIR, "butcher_block_rough.png"))


def gen_mug_floral():
    """1024x512 hand-painted dark navy/charcoal botanical pattern on warm stoneware ceramic."""
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (222, 214, 198))
    draw = ImageDraw.Draw(img)
    rng = random.Random(303)

    # Subtle ceramic speckle
    px = img.load()
    for y in range(H):
        for x in range(W):
            n = ((x * 374761393 ^ y * 668265263) >> 6) & 255
            d = int((n / 255.0 - 0.5) * 10)
            # slightly warmer near bottom/rim
            rim = 1.0 if 24 < y < H - 24 else 0.92
            px[x, y] = (clamp((222 + d) * rim), clamp((214 + d) * rim), clamp((198 + d) * rim))

    # Subtle hand-painted rim line
    draw.rectangle([0, 0, W, 12], fill=(64, 58, 52))
    draw.rectangle([0, H - 14, W, H], fill=(176, 164, 146))

    # Hand-painted indigo/slate floral clusters around the cylinder
    ink = (36, 48, 62)
    ink_soft = (58, 72, 86)
    accent = (108, 92, 68)

    for cx in range(85, W, 170):
        cy = 260 + rng.randint(-35, 35)
        # Curved stem
        pts = []
        for t in range(12):
            u = t / 11.0
            sx = cx + math.sin(u * 3.1) * 28
            sy = cy + 120 - u * 230
            pts.append((sx, sy))
        draw.line(pts, fill=ink_soft, width=5)

        # Leaves along stem
        for i in (2, 4, 6, 8):
            lx, ly = pts[i]
            side = -1 if i % 4 == 0 else 1
            for ang in (-0.4, 0.0, 0.35):
                dx = side * math.cos(ang) * 34
                dy = -math.sin(ang) * 26 - 10
                leaf = [
                    (lx, ly),
                    (lx + dx * 0.5 - dy * 0.25, ly + dy * 0.5 + dx * 0.2),
                    (lx + dx, ly + dy),
                    (lx + dx * 0.5 + dy * 0.25, ly + dy * 0.5 - dx * 0.2),
                ]
                draw.polygon(leaf, fill=ink)

        # 5-petal folk flower blossom at top & mid
        for bx, by, rad in [(pts[-1][0], pts[-1][1], 24), (cx - 48, cy + 45, 19), (cx + 52, cy - 30, 17)]:
            for p in range(5):
                a = p * (2 * math.pi / 5.0) + 0.3
                px0 = bx + math.cos(a) * rad * 0.72
                py0 = by + math.sin(a) * rad * 0.72
                draw.ellipse([px0 - rad * 0.52, py0 - rad * 0.52, px0 + rad * 0.52, py0 + rad * 0.52], fill=ink)
            draw.ellipse([bx - rad * 0.32, by - rad * 0.32, bx + rad * 0.32, by + rad * 0.32], fill=(215, 206, 188))
            draw.ellipse([bx - rad * 0.16, by - rad * 0.16, bx + rad * 0.16, by + rad * 0.16], fill=accent)

        # Small scattered berries/dots
        for _ in range(7):
            dx = cx + rng.randint(-75, 75)
            dy = cy + rng.randint(-120, 120)
            r = rng.randint(4, 8)
            draw.ellipse([dx - r, dy - r, dx + r, dy + r], fill=ink_soft)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    img.save(os.path.join(TEX_DIR, "mug_floral.png"))


def gen_book_covers():
    """Generate two worn cloth-bound vintage hardcover book covers (burgundy & aged cream)."""
    for fname, base, border, emboss, seed in [
        ("book_cover_red.png", (118, 34, 38), (82, 22, 25), (188, 152, 92), 401),
        ("book_cover_cream.png", (196, 184, 156), (148, 136, 112), (96, 84, 68), 402),
    ]:
        W, H = 512, 512
        img = Image.new("RGB", (W, H), base)
        px = img.load()
        for y in range(H):
            for x in range(W):
                # Linen cloth weave + edge wear vignette
                weave = ((x & 1) * 5 - (y & 1) * 4)
                n = ((x * 1664525 ^ y * 1013904223) >> 8) & 255
                sn = int((n / 255.0 - 0.5) * 14)
                ex = min(x, W - 1 - x) / 36.0
                ey = min(y, H - 1 - y) / 36.0
                vig = 0.84 + 0.16 * min(1.0, min(ex, ey))
                px[x, y] = (
                    clamp((base[0] + weave + sn) * vig),
                    clamp((base[1] + weave + sn) * vig),
                    clamp((base[2] + weave + sn) * vig),
                )
        d = ImageDraw.Draw(img)
        # Double vintage decorative frame & subtle emblem (no readable text/logos)
        d.rectangle([28, 28, W - 28, H - 28], outline=border, width=5)
        d.rectangle([42, 42, W - 42, H - 42], outline=emboss, width=2)
        # Abstract geometric ornament bands (suggesting classic book design without real words)
        d.rectangle([108, 124, W - 108, 134], fill=emboss)
        d.rectangle([148, 152, W - 148, 158], fill=emboss)
        # Center diamond/sunburst medallion
        cx, cy = W // 2, 290
        d.polygon([(cx, cy - 52), (cx + 42, cy), (cx, cy + 52), (cx - 42, cy)], outline=emboss, width=3)
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], outline=emboss, width=2)
        d.rectangle([136, H - 96, W - 136, H - 91], fill=emboss)
        img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
        img.save(os.path.join(TEX_DIR, fname))


def gen_dish_towel_plaid():
    """512x512 woven cream/charcoal/muted-rust linen plaid kitchen dish towel."""
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (210, 200, 182))
    px = img.load()
    for y in range(H):
        for x in range(W):
            # Linen basket weave
            w = 7 if ((x // 2 + y // 2) & 1) else -7
            r, g, b = 208 + w, 198 + w, 178 + w
            # Charcoal broad stripes (period 128)
            mx, my = x % 128, y % 128
            in_x_dark = (18 <= mx <= 32) or (38 <= mx <= 44)
            in_y_dark = (18 <= my <= 32) or (38 <= my <= 44)
            in_x_rust = (88 <= mx <= 94)
            in_y_rust = (88 <= my <= 94)
            if in_x_dark:
                r, g, b = int(r * 0.42), int(g * 0.44), int(b * 0.46)
            if in_y_dark:
                r, g, b = int(r * 0.45), int(g * 0.47), int(b * 0.50)
            if in_x_rust or in_y_rust:
                r = int(r * 0.85 + 32)
                g = int(g * 0.55)
                b = int(b * 0.45)
            n = ((x * 2654435761 ^ y * 1597334677) >> 10) & 255
            sn = int((n / 255.0 - 0.5) * 10)
            px[x, y] = (clamp(r + sn), clamp(g + sn), clamp(b + sn))
    img.save(os.path.join(TEX_DIR, "dish_towel_plaid.png"))


def gen_framed_art():
    """Original misty mountain & pine ink-wash painting + secondary botanical study (no faces/logos)."""
    # 1. Misty ink-wash mountain & pine landscape (matching 01_apartment_night.png)
    W, H = 768, 1024
    img = Image.new("RGB", (W, H), (214, 204, 182))
    px = img.load()
    for y in range(H):
        grad = 1.0 - 0.08 * (y / H)
        for x in range(W):
            n = ((x * 1103515245 ^ y * 1234567) >> 7) & 255
            sn = (n / 255.0 - 0.5) * 10
            # aged paper tone
            px[x, y] = (
                clamp((216 + sn) * grad),
                clamp((206 + sn) * grad),
                clamp((184 + sn) * grad),
            )

    # Paint layered soft ink mountain ridges
    layers = [
        (0.36, 0.14, 1.3, (162, 155, 142), 18),
        (0.50, 0.17, 2.2, (124, 118, 108), 10),
        (0.64, 0.13, 3.4, (84, 80, 74), 5),
        (0.79, 0.08, 4.7, (50, 48, 44), 2),
    ]
    for base_y, amp, phase, color, blur_r in layers:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        pts = [(0, H)]
        for x in range(0, W + 8, 8):
            nx = x / W
            ridge = (
                math.sin(nx * math.pi * 1.4 + phase) * amp
                + math.sin(nx * math.pi * 3.7 + phase * 1.7) * (amp * 0.35)
                + math.cos(nx * math.pi * 7.3 + phase) * (amp * 0.12)
            )
            yy = int((base_y - ridge) * H)
            pts.append((x, yy))
        pts.append((W, H))
        d.polygon(pts, fill=(*color, 215))
        # Misty soft bottom fade
        layer = layer.filter(ImageFilter.GaussianBlur(radius=blur_r))
        img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")

    # Foreground pine tree silhouettes on lower left & right
    tree_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(tree_layer)
    rng = random.Random(505)
    for tx, ty, th in [(185, 860, 260), (240, 890, 210), (130, 895, 185), (560, 880, 175), (610, 900, 145)]:
        td.line([(tx, ty), (tx + rng.randint(-6, 6), ty - th)], fill=(38, 36, 34, 235), width=7)
        for k in range(7):
            u = k / 6.0
            by = ty - th * (0.28 + 0.68 * u)
            bw = th * (0.28 * (1.0 - 0.68 * u))
            for _ in range(3):
                ox = rng.uniform(-bw * 0.45, bw * 0.45)
                oy = rng.uniform(-8, 8)
                td.ellipse(
                    [tx + ox - bw * 0.55, by + oy - 14, tx + ox + bw * 0.55, by + oy + 14],
                    fill=(42, 40, 36, 200),
                )
    tree_layer = tree_layer.filter(ImageFilter.GaussianBlur(radius=1.5))
    img = Image.alpha_composite(img.convert("RGBA"), tree_layer).convert("RGB")

    # Subtle red artist seal stamp in lower right (tiny geometric square)
    d = ImageDraw.Draw(img)
    d.rectangle([W - 95, H - 105, W - 68, H - 78], fill=(154, 48, 42))
    d.rectangle([W - 90, H - 100, W - 73, H - 83], outline=(214, 204, 182), width=2)
    img.save(os.path.join(TEX_DIR, "framed_ink_landscape.png"))

    # 2. Secondary botanical ink study for dining wall
    img2 = Image.new("RGB", (W, H), (220, 212, 196))
    d2 = ImageDraw.Draw(img2)
    # Graceful curved botanical stem & leaves
    stem = [(W * 0.44 + math.sin(i * 0.25) * 45, H * 0.86 - i * 38) for i in range(18)]
    d2.line(stem, fill=(52, 54, 48), width=6)
    for idx in range(3, 16, 2):
        sx, sy = stem[idx]
        side = -1 if idx % 4 == 1 else 1
        d2.ellipse([sx + side * 10 - 68, sy - 26, sx + side * 10 + 68, sy + 26], fill=(64, 72, 60))
    img2 = img2.filter(ImageFilter.GaussianBlur(radius=1.0))
    img2.save(os.path.join(TEX_DIR, "framed_botanical.png"))


def gen_coir_mat():
    """1024x512 coarse woven brown coconut-fiber doormat + bump."""
    W, H = 1024, 512
    col = Image.new("RGB", (W, H))
    bmp = Image.new("L", (W, H))
    cpx, bpx = col.load(), bmp.load()
    for y in range(H):
        for x in range(W):
            # Coarse braided fiber weave
            cell_x = (x // 6) & 1
            cell_y = (y // 6) & 1
            fiber = math.sin(x * 1.15) * 14 if (cell_x ^ cell_y) else math.sin(y * 1.15) * 14
            n = ((x * 2654435761 ^ y * 2246822519) >> 5) & 255
            sn = (n / 255.0 - 0.5) * 38
            # Subtle dark wear center & stitched border
            bx = min(x, W - 1 - x)
            by = min(y, H - 1 - y)
            border = 0.72 if min(bx, by) < 28 else 1.0
            center_wear = 1.0 - 0.18 * math.exp(-(((x - W * 0.5) / (W * 0.35)) ** 2 + ((y - H * 0.5) / (H * 0.35)) ** 2))
            k = border * center_wear
            cpx[x, y] = (
                clamp((104 + fiber + sn) * k),
                clamp((74 + fiber * 0.75 + sn * 0.75) * k),
                clamp((46 + fiber * 0.5 + sn * 0.5) * k),
            )
            bpx[x, y] = clamp(128 + fiber * 3.5 + sn * 2.5)
    bmp = bmp.filter(ImageFilter.GaussianBlur(radius=0.6))
    col.save(os.path.join(TEX_DIR, "coir_mat.png"))
    bmp.save(os.path.join(TEX_DIR, "coir_mat_bump.png"))


def gen_paper_ephemera():
    """Generate abstract fridge postcard/note texture and mail envelope texture (no readable text)."""
    # Fridge abstract sunset/geometric postcard
    W, H = 512, 512
    im = Image.new("RGB", (W, H), (232, 224, 206))
    d = ImageDraw.Draw(im)
    d.rectangle([18, 18, W - 18, H - 18], fill=(214, 168, 118))
    d.ellipse([150, 90, 360, 300], fill=(196, 88, 62))
    d.polygon([(18, 360), (190, 220), (350, 330), (494, 250), (494, 494), (18, 494)], fill=(54, 68, 82))
    d.rectangle([18, 18, W - 18, H - 18], outline=(232, 224, 206), width=16)
    im.save(os.path.join(TEX_DIR, "fridge_notes.png"))

    # Mail envelope (aged cream paper with abstract wavy lines & colored stamp block)
    W2, H2 = 512, 256
    env = Image.new("RGB", (W2, H2), (222, 213, 194))
    px = env.load()
    for y in range(H2):
        for x in range(W2):
            n = ((x * 73856093 ^ y * 83492791) >> 7) & 255
            sn = int((n / 255.0 - 0.5) * 10)
            px[x, y] = (clamp(222 + sn), clamp(213 + sn), clamp(194 + sn))
    de = ImageDraw.Draw(env)
    de.rectangle([4, 4, W2 - 5, H2 - 5], outline=(182, 172, 154), width=3)
    # Vintage stamp block upper right
    de.rectangle([W2 - 74, 22, W2 - 24, 78], fill=(162, 68, 58), outline=(235, 228, 214), width=3)
    # Subtle abstract wavy postmark & illegible address strokes
    for yy in (118, 138, 158):
        de.line([(165, yy), (345 - (yy - 118), yy + 2)], fill=(94, 92, 88), width=4)
    for yy in (32, 44):
        de.line([(28, yy), (120, yy)], fill=(125, 120, 112), width=3)
    env = env.filter(ImageFilter.GaussianBlur(radius=0.6))
    env.save(os.path.join(TEX_DIR, "mail_envelope.png"))


def main():
    gen_kitchen_tile()
    gen_subway_tile()
    gen_butcher_block()
    gen_mug_floral()
    gen_book_covers()
    gen_dish_towel_plaid()
    gen_framed_art()
    gen_coir_mat()
    gen_paper_ephemera()
    print(f"Generated textures in {TEX_DIR}:", sorted(os.listdir(TEX_DIR)))


if __name__ == "__main__":
    main()
