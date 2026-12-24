"""Generate crisp custom textures for LIVING via PIL/numpy:
- assets/tex/living_rug.png (1024x1024): deep crimson/navy/gold vintage Persian rug
- assets/tex/wall_art_ink.png (1024x1280): moody monochrome ink-wash mountain & pine landscape
- assets/tex/lamp_ceramic.png (512x512): warm vintage hand-painted botanical ceramic glaze
"""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX_DIR = os.path.join(ROOT, "assets", "tex")
os.makedirs(TEX_DIR, exist_ok=True)


def make_rug():
    N = 1024
    # Deep crimson woven base
    crimson = (96, 22, 22)
    crimson_dark = (64, 14, 15)
    navy = (22, 32, 54)
    gold = (176, 134, 68)
    cream = (196, 178, 142)
    sage = (58, 76, 58)
    rust = (138, 56, 30)

    img = Image.new("RGB", (N, N), crimson)
    dr = ImageDraw.Draw(img)

    # Multi-band outer borders
    borders = [
        (0, navy),
        (14, gold),
        (22, crimson_dark),
        (36, cream),
        (42, navy),
        (110, cream),
        (116, crimson_dark),
        (134, gold),
        (142, navy),
        (158, crimson),
    ]
    for inset, col in borders:
        dr.rectangle([inset, inset, N - 1 - inset, N - 1 - inset], fill=col)

    # Repeating geometric floral motifs in main navy border (inset 42..110, center=76)
    step = 48
    for pos in range(76, N - 76 + 1, step):
        for cx, cy in [(pos, 76), (pos, N - 76), (76, pos), (N - 76, pos)]:
            # Diamond medallion
            r = 20
            dr.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=crimson, outline=gold)
            r2 = 10
            dr.polygon([(cx, cy - r2), (cx + r2, cy), (cx, cy + r2), (cx - r2, cy)], fill=gold)
            dr.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=cream)
            # Small sage leaves flanking
            for dx, dy in [(-18, -14), (18, -14), (-18, 14), (18, 14)]:
                dr.ellipse([cx + dx - 4, cy + dy - 4, cx + dx + 4, cy + dy + 4], fill=sage)

    # Inner guard stripe beads (inset 125)
    for pos in range(126, N - 126, 20):
        for cx, cy in [(pos, 125), (pos, N - 125), (125, pos), (N - 125, pos)]:
            dr.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=gold)

    # Corner spandrels inside crimson field (158..N-158)
    f0, f1 = 158, N - 158
    sp = 150
    corners = [
        [(f0, f0), (f0 + sp, f0), (f0, f0 + sp)],
        [(f1, f0), (f1 - sp, f0), (f1, f0 + sp)],
        [(f0, f1), (f0 + sp, f1), (f0, f1 - sp)],
        [(f1, f1), (f1 - sp, f1), (f1, f1 - sp)],
    ]
    for poly in corners:
        dr.polygon(poly, fill=navy, outline=gold)
        # Inner gold accent triangle
        cx = sum(p[0] for p in poly) / 3
        cy = sum(p[1] for p in poly) / 3
        inner = [(p[0] * 0.65 + cx * 0.35, p[1] * 0.65 + cy * 0.35) for p in poly]
        dr.polygon(inner, fill=rust, outline=cream)

    # Delicate vine trellis across the crimson field
    cx0, cy0 = N // 2, N // 2
    for gx in range(f0 + 48, f1 - 40, 64):
        for gy in range(f0 + 48, f1 - 40, 64):
            dr.polygon([(gx, gy - 14), (gx + 14, gy), (gx, gy + 14), (gx - 14, gy)], outline=crimson_dark)
            dr.ellipse([gx - 7, gy - 7, gx + 7, gy + 7], fill=rust, outline=gold)
            dr.ellipse([gx - 3, gy - 3, gx + 3, gy + 3], fill=cream)
            for ang in range(0, 360, 90):
                rx = gx + int(16 * math.cos(math.radians(ang)))
                ry = gy + int(16 * math.sin(math.radians(ang)))
                dr.ellipse([rx - 3, ry - 3, rx + 3, ry + 3], fill=sage)

    # Central ornate scalloped Persian medallion
    def draw_star(rx, ry, npts, col, out=None, rot=0.0, pinch=0.72):
        pts = []
        for i in range(npts * 2):
            a = rot + i * math.pi / npts
            k = 1.0 if i % 2 == 0 else pinch
            pts.append((cx0 + rx * k * math.cos(a), cy0 + ry * k * math.sin(a)))
        dr.polygon(pts, fill=col, outline=out)

    # Pendant finials top & bottom of medallion
    for sign in (-1, 1):
        py = cy0 + sign * 218
        dr.polygon([(cx0, py + sign * 42), (cx0 + 28, py), (cx0, py - sign * 30), (cx0 - 28, py)], fill=navy, outline=gold)
        dr.polygon([(cx0, py + sign * 20), (cx0 + 13, py), (cx0, py - sign * 15), (cx0 - 13, py)], fill=gold)

    draw_star(195, 225, 12, navy, gold, pinch=0.84)
    draw_star(165, 190, 12, gold, cream, rot=math.pi / 12, pinch=0.80)
    draw_star(138, 160, 8, crimson_dark, gold, pinch=0.78)
    draw_star(95, 110, 8, navy, cream, rot=math.pi / 8, pinch=0.75)
    draw_star(56, 65, 8, gold, crimson_dark, pinch=0.72)
    dr.ellipse([cx0 - 24, cy0 - 24, cx0 + 24, cy0 + 24], fill=cream, outline=navy)
    dr.ellipse([cx0 - 10, cy0 - 10, cx0 + 10, cy0 + 10], fill=crimson)

    # Soften sharp vector edges slightly then add woven wool grain + vintage wear patina
    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    arr = np.array(img, dtype=np.float32)

    rng = np.random.default_rng(42)
    yy, xx = np.mgrid[0:N, 0:N]
    # Warp/weft woven yarn structure
    warp = 0.94 + 0.06 * np.sin(xx * math.pi * 0.5)
    weft = 0.93 + 0.07 * np.sin(yy * math.pi * 0.66)
    grain = rng.normal(1.0, 0.055, (N, N, 1)).astype(np.float32)
    # Subtle vintage fading/foot-traffic wear patches
    wear = (
        0.5
        + 0.25 * np.sin(xx * 0.008 + 0.6) * np.cos(yy * 0.009 - 0.4)
        + 0.25 * np.sin((xx + yy) * 0.006 + 1.5)
    )
    wear = np.clip(wear, 0.0, 1.0)[..., None]

    # Blend minimal worn patina and wool weave while keeping rich deep crimson/navy/gold saturation
    arr = arr * warp[..., None] * weft[..., None] * grain
    fade_col = np.array([76.0, 56.0, 44.0], dtype=np.float32)
    arr = arr * (1.0 - 0.10 * wear) + fade_col * (0.10 * wear)
    # Enhance contrast slightly so deep crimson & antique gold pop under warm night lighting
    arr = np.clip((arr - 18.0) * 1.12, 0, 255).astype(np.uint8)

    out_p = os.path.join(TEX_DIR, "living_rug.png")
    Image.fromarray(arr).save(out_p)
    print(f"Wrote {out_p}")


def make_throw_blanket():
    N = 512
    yy, xx = np.mgrid[0:N, 0:N]
    # Warm vintage woven plaid/tartan throw (deep rust, oatmeal cream, charcoal-olive, muted burgundy)
    base = np.ones((N, N, 3), dtype=np.float32) * np.array([62.0, 54.0, 44.0])
    # Horizontal & vertical woven stripe bands
    def stripe_mask(coord, period, start, width):
        m = coord % period
        return ((m >= start) & (m < start + width)).astype(np.float32)[..., None]

    rust = np.array([124.0, 44.0, 28.0])
    cream = np.array([178.0, 158.0, 126.0])
    navy = np.array([28.0, 34.0, 42.0])
    gold = np.array([154.0, 114.0, 56.0])

    for coord in (xx, yy):
        base = base * (1.0 - 0.55 * stripe_mask(coord, 128, 12, 26)) + rust * (0.55 * stripe_mask(coord, 128, 12, 26))
        base = base * (1.0 - 0.45 * stripe_mask(coord, 128, 44, 8)) + cream * (0.45 * stripe_mask(coord, 128, 44, 8))
        base = base * (1.0 - 0.50 * stripe_mask(coord, 128, 68, 22)) + navy * (0.50 * stripe_mask(coord, 128, 68, 22))
        base = base * (1.0 - 0.40 * stripe_mask(coord, 128, 98, 6)) + gold * (0.40 * stripe_mask(coord, 128, 98, 6))

    # Herringbone / twill wool knit texture
    twill = 0.88 + 0.12 * np.sin((xx + yy) * 0.95) * np.cos((xx - yy) * 0.45)
    rng = np.random.default_rng(91)
    fuzz = rng.normal(1.0, 0.06, (N, N, 1)).astype(np.float32)
    arr = np.clip(base * twill[..., None] * fuzz, 0, 255).astype(np.uint8)
    out_p = os.path.join(TEX_DIR, "throw_blanket.png")
    Image.fromarray(arr).save(out_p)
    print(f"Wrote {out_p}")


def make_wall_art():
    W, H = 1024, 1280
    # Warm off-white gallery mat + aged cream rice paper interior
    mat_col = np.array([218, 210, 196], dtype=np.float32)
    paper_col = np.array([204, 193, 174], dtype=np.float32)

    arr = np.ones((H, W, 3), dtype=np.float32) * mat_col
    m_x, m_y = 118, 145
    arr[m_y:H - m_y, m_x:W - m_x] = paper_col

    # Fine mulberry paper fiber texture
    rng = np.random.default_rng(108)
    noise = rng.normal(0.0, 4.5, (H, W, 1)).astype(np.float32)
    arr += noise

    # Work on inner art canvas in grayscale ink-wash density (0=paper, 1=deep sumi ink)
    aw, ah = W - 2 * m_x, H - 2 * m_y
    yy, xx = np.mgrid[0:ah, 0:aw]
    u = xx / float(aw)
    v = yy / float(ah)  # 0=top, 1=bottom

    ink = np.zeros((ah, aw), dtype=np.float32)

    # Distant misty mountain ridge 1 (upper)
    ridge1 = 0.44 - 0.16 * np.exp(-((u - 0.42) / 0.22) ** 2) - 0.10 * np.exp(-((u - 0.72) / 0.25) ** 2) + 0.025 * np.sin(u * 19.0)
    m1 = np.clip((v - ridge1) * 18.0, 0.0, 1.0) * np.exp(-np.maximum(0.0, v - ridge1) * 4.8)
    ink = np.maximum(ink, 0.34 * m1)

    # Midground mountain ridge 2 (darker, right-leaning)
    ridge2 = 0.58 - 0.18 * np.exp(-((u - 0.68) / 0.26) ** 2) - 0.09 * np.exp(-((u - 0.22) / 0.24) ** 2) + 0.02 * np.sin(u * 27.0 + 1.2)
    m2 = np.clip((v - ridge2) * 24.0, 0.0, 1.0) * np.exp(-np.maximum(0.0, v - ridge2) * 3.8)
    ink = np.maximum(ink, 0.58 * m2)

    # Foreground rocky bluff & mist valley
    ridge3 = 0.77 - 0.11 * np.exp(-((u - 0.30) / 0.28) ** 2) - 0.07 * np.exp(-((u - 0.85) / 0.22) ** 2) + 0.018 * np.cos(u * 35.0)
    m3 = np.clip((v - ridge3) * 30.0, 0.0, 1.0) * np.exp(-np.maximum(0.0, v - ridge3) * 1.4)
    ink = np.maximum(ink, 0.78 * m3)

    # Soft watercolor wash cloudiness
    wash = 0.85 + 0.15 * np.sin(u * 9.0 + v * 6.0) * np.cos(u * 13.0 - v * 8.0)
    ink *= wash

    # Convert to PIL to paint expressive ink pine silhouettes & branches
    ink_img = Image.fromarray(np.clip(ink * 255, 0, 255).astype(np.uint8))
    ink_img = ink_img.filter(ImageFilter.GaussianBlur(radius=3.0))
    dr = ImageDraw.Draw(ink_img)

    def paint_pine(bx, by, height, lean, tone):
        tx = bx + lean
        ty = by - height
        dr.line([(bx, by), (tx, ty)], fill=tone, width=max(3, int(height * 0.032)))
        steps = 8
        for i in range(steps):
            f = 0.25 + 0.72 * (i / float(steps))
            px = bx + lean * f
            py = by - height * f
            span = height * (0.36 * (1.15 - f))
            for sgn in (-1, 1):
                ex = px + sgn * span
                ey = py + span * 0.25
                dr.line([(px, py), (ex, ey)], fill=tone, width=2)
                for k in range(5):
                    kx = px + sgn * span * (0.3 + 0.7 * k / 4.0)
                    ky = py + span * 0.25 * (0.3 + 0.7 * k / 4.0)
                    rx = int(span * 0.22)
                    ry = int(span * 0.10) + 3
                    dr.ellipse([kx - rx, ky - ry, kx + rx, ky + ry], fill=tone)

    paint_pine(aw * 0.24, ah * 0.78, ah * 0.26, -18, 225)
    paint_pine(aw * 0.36, ah * 0.82, ah * 0.20, 14, 210)
    paint_pine(aw * 0.78, ah * 0.83, ah * 0.17, -10, 195)

    # Subtle mist band across lower middle
    ink_final = np.array(ink_img.filter(ImageFilter.GaussianBlur(radius=1.2)), dtype=np.float32) / 255.0
    mist = np.exp(-((v - 0.66) / 0.08) ** 2) * 0.45
    ink_final = np.clip(ink_final * (1.0 - mist), 0.0, 1.0)

    # Apply dark charcoal-sepia ink onto paper
    ink_rgb = np.array([34.0, 32.0, 30.0], dtype=np.float32)
    region = arr[m_y:H - m_y, m_x:W - m_x]
    arr[m_y:H - m_y, m_x:W - m_x] = region * (1.0 - ink_final[..., None]) + ink_rgb * ink_final[..., None]

    # Subtle recessed bevel line around inner mat window
    arr[m_y - 2:m_y, m_x - 2:W - m_x + 2] *= 0.72
    arr[H - m_y:H - m_y + 2, m_x - 2:W - m_x + 2] *= 0.85
    arr[m_y:H - m_y, m_x - 2:m_x] *= 0.76
    arr[m_y:H - m_y, W - m_x:W - m_x + 2] *= 0.84

    out_p = os.path.join(TEX_DIR, "wall_art_ink.png")
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(out_p)
    print(f"Wrote {out_p}")


def make_lamp_ceramic():
    N = 512
    # Warm stoneware cream base with subtle vertical glaze banding & botanical motif
    yy, xx = np.mgrid[0:N, 0:N]
    v = yy / float(N)
    base = np.zeros((N, N, 3), dtype=np.float32)
    base[..., 0] = 178 - 30 * np.abs(v - 0.5)
    base[..., 1] = 152 - 28 * np.abs(v - 0.5)
    base[..., 2] = 112 - 24 * np.abs(v - 0.5)

    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    # Decorative dark olive/brown glaze bands top & bottom
    for y0, y1, col in [(24, 40, (68, 52, 36)), (46, 54, (118, 62, 38)), (N - 58, N - 48, (118, 62, 38)), (N - 42, N - 24, (68, 52, 36))]:
        dr.rectangle([0, y0, N, y1], fill=col)

    # Painted vintage botanical stems & leaves around belly
    for i in range(6):
        cx = int((i + 0.5) * N / 6.0)
        dr.line([(cx, 120), (cx + 12, 260), (cx - 8, 390)], fill=(62, 68, 46), width=5)
        for ky, dx, col in [(165, -24, (132, 66, 40)), (195, 28, (72, 82, 54)), (245, -30, (72, 82, 54)), (285, 26, (148, 92, 46)), (335, -22, (72, 82, 54))]:
            dr.ellipse([cx + dx - 18, ky - 11, cx + dx + 18, ky + 11], fill=col)
            dr.line([(cx, ky), (cx + dx, ky)], fill=(62, 68, 46), width=3)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
    arr = np.array(img, dtype=np.float32)
    rng = np.random.default_rng(77)
    arr += rng.normal(0.0, 5.0, (N, N, 1))
    out_p = os.path.join(TEX_DIR, "lamp_ceramic.png")
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(out_p)
    print(f"Wrote {out_p}")


if __name__ == "__main__":
    make_rug()
    make_throw_blanket()
    make_wall_art()
    make_lamp_ceramic()
