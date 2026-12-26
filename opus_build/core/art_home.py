"""Interior artwork for #408 (host Python): plum-blossom wallpaper, ink-wash
scrolls, porcelain, rug, lace, upholstery, novel cover and the fu plaque.
Everything is painted procedurally with fixed seeds."""
import math, os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.art import FONT, noise, put, smooth
from core.paths import TEX

save = lambda im, n: put((im if isinstance(im, Image.Image) else Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))), f"{TEX}/home_{n}.png")


def blossom(d, x, y, r, a, rng, col, dark):
    """Five-petal plum flower, block printed: notched petals, pale rims washing into a deep heart, veins, stamens."""
    q = rng.uniform(.90, 1.08, 5)
    tilt, sq = rng.uniform(0, 6.28), rng.uniform(.72, 1.0)     # each flower faces its own way

    def at(t, k):
        u, v = math.cos(t + a) * k, math.sin(t + a) * k
        c, s = math.cos(tilt), math.sin(tilt)
        u, v = u * c + v * s, (-u * s + v * c) * sq
        return x + r * (u * c - v * s), y + r * (u * s + v * c)

    def petal(n, s):
        P = [at(n * 2 * math.pi / 5, .06)]
        for e in np.linspace(-.60, .60, 25):
            k = (1 - abs(e / .62) ** 3.2) ** .5 * (1 - .13 * math.exp(-(e / .085) ** 2))      # round shoulders, a nick at the tip
            P.append(at(n * 2 * math.pi / 5 + e * (.55 + .45 * s), max(.10, s * q[n] * k)))
        return P
    mixc = lambda w: tuple(int(v * (1 - w) + p * w) for v, p in zip(col, (244, 222, 200)))
    lw = max(1, round(r * .035))
    for n in (0, 2, 4, 1, 3):
        P = petal(n, 1.0)
        d.polygon(P, fill=mixc(.62)); d.line(P + P[:1], fill=dark, width=lw, joint="curve")
        for s, w in ((.86, .46), (.70, .26), (.52, .06)):
            d.polygon(petal(n, s), fill=mixc(w))
        d.polygon(petal(n, .34), fill=tuple(int(v * .78) for v in col))
        for e in (-.30, -.12, .12, .30):
            d.line([at(n * 2 * math.pi / 5 + e * .5, .28), at(n * 2 * math.pi / 5 + e, .78)], fill=tuple(int(v * .80) for v in col), width=max(1, round(r * .018)))
    for n in range(13):
        t, l = n * .4833, rng.uniform(.30, .50)
        x1, y1 = at(t, l)
        d.line([x, y, x1, y1], fill=(120, 62, 48), width=max(1, round(r * .022)))
        d.ellipse([x1 - r * .034, y1 - r * .034, x1 + r * .034, y1 + r * .034], fill=(214, 170, 92))
    d.ellipse([x - r * .09, y - r * .09, x + r * .09, y + r * .09], fill=(150, 150, 84), outline=dark)


def wallpaper():
    """1.06 x 1.59 m repeat: two 53 cm drops, aged ivory ground."""
    W, H = 1600, 2400
    rng = np.random.default_rng(31)
    im = Image.new("RGB", (W, H), (0, 0, 0))
    g = noise(H, W, 7, rng, 5)[..., None]
    f = noise(H, W, 220, rng, 2, .12)[..., None]
    base = np.array((218, 194, 160), np.float32) * (.80 + .28 * g) * (.94 + .12 * f)      # damp sepia-cream linen
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    wrap = [(ox, oy) for ox in (-W, 0, W) for oy in (-H, 0, H)]
    flowers, leaves = [], []

    def branch(x, y, a, w, n, depth):
        for i in range(n):
            a += rng.normal(0, .20) + (.10 if rng.random() < .1 else 0) * rng.choice((-1, 1)) * 5
            a += .06 * (-math.pi / 2 - a)
            L = 26 * rng.uniform(.7, 1.3)
            x2, y2 = x + math.cos(a) * L, y + math.sin(a) * L
            ww = max(2, w * (1 - i / n * .75))
            c = (58, 42, 30) if depth < 2 else (76, 57, 40)
            for ox, oy in wrap:
                d.line([x + ox, y + oy, x2 + ox, y2 + oy], fill=c, width=int(ww))
                d.ellipse([x2 + ox - ww / 2, y2 + oy - ww / 2, x2 + ox + ww / 2, y2 + oy + ww / 2], fill=c)
                if ww > 5:
                    d.line([x + ox - ww * .2, y + oy, x2 + ox - ww * .2, y2 + oy], fill=(48, 34, 25), width=int(ww * .35))
            x, y = x2, y2
            if depth < 3 and rng.random() < (.20 if depth else .34):
                branch(x, y, a + rng.choice((-1, 1)) * rng.uniform(.5, 1.1), ww * .55, int(n * rng.uniform(.35, .6)), depth + 1)
            if depth and rng.random() < .046:
                flowers.append((x + rng.normal(0, 8), y + rng.normal(0, 8), rng.uniform(44, 78) * (1.15 if depth == 1 else .85)))
            if rng.random() < .11:
                leaves.append((x, y, a + rng.choice((-1, 1)) * rng.uniform(.6, 1.3), rng.uniform(34, 66)))
    for x, y, a in ((180, 2350, -1.5), (700, 1500, -1.75), (1080, 2300, -1.4), (1480, 1250, -1.7), (420, 760, -1.45), (1180, 560, -1.6)):
        branch(x, y, a, 19, 34, 0)
    for x, y, a, L in leaves:
        P = []
        for t in np.linspace(0, 1, 9):
            P.append((x + math.cos(a) * L * t - math.sin(a) * L * .24 * math.sin(math.pi * t), y + math.sin(a) * L * t + math.cos(a) * L * .24 * math.sin(math.pi * t)))
        for t in np.linspace(1, 0, 9):
            P.append((x + math.cos(a) * L * t + math.sin(a) * L * .24 * math.sin(math.pi * t), y + math.sin(a) * L * t - math.cos(a) * L * .24 * math.sin(math.pi * t)))
        c = tuple(int(v * rng.uniform(.80, 1.15)) for v in (66, 72, 46))
        for ox, oy in wrap:
            d.polygon([(p + ox, q + oy) for p, q in P], fill=c)
            d.line([x + ox, y + oy, x + ox + math.cos(a) * L, y + oy + math.sin(a) * L], fill=(82, 82, 50), width=2)
    for x, y, r in flowers:
        a, col = rng.uniform(0, 6.28), [(196, 122, 108), (212, 158, 140), (182, 100, 90), (220, 178, 156)][rng.integers(4)]
        for ox, oy in wrap:
            blossom(d, x + ox, y + oy, r, a, np.random.default_rng(int(x * 7 + y) % (1 << 31)), col, (98, 48, 42))
    a = np.asarray(im).astype(np.float32)
    st = smooth(.50, .78, noise(H, W, 5, rng, 6))[..., None]                 # tea-coloured patina and fading
    a = a * (1 - .30 * st) + np.array((120, 84, 44), np.float32) * .30 * st
    a = a * .94 + base * .06                                                 # block print sunk into the paper
    fib = noise(H, W, 420, rng, 2, .5)[..., None] - .5                       # linen weave
    a = a * (1 + .30 * fib)
    for sx in (0, W // 2):                                                   # butt seams, slightly lifted and grimed
        dx = np.abs((np.arange(W) - sx + W // 2) % W - W // 2)[None, :, None]
        a = a * (1 - .55 * np.exp(-(dx / 2.2) ** 2) - .10 * np.exp(-dx / 16.0))
    save(a, "wallpaper")


def shanshui(name, W, H, seed, text):
    """Ink-wash landscape: receding ridges in mist, pines, water, colophon, seal."""
    rng = np.random.default_rng(seed)
    p = np.array((206, 184, 140), np.float32)[None, None] * (.90 + .14 * noise(H, W, 6, rng, 5)[..., None])
    ink = np.zeros((H, W), np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    tex = noise(H, W, 34, rng, 5, .55)
    for k, (base, amp, dark, cx, sp) in enumerate(((.44, .16, .20, .74, .30), (.50, .30, .42, .52, .16), (.58, .22, .62, .28, .13), (.70, .10, .60, .80, .20))):
        u = np.linspace(0, 1, W)
        r1 = np.interp(u, np.linspace(0, 1, 26), rng.random(26)) * .35 + np.interp(u, np.linspace(0, 1, 90), rng.random(90)) * .13
        ridge = base - amp * (np.exp(-np.abs((u - cx) / sp) ** 1.7) * (.62 + r1) + .30 * np.exp(-np.abs((u - cx - .22) / sp) ** 2)) - .02 * r1
        top = (ridge * H)[None]
        dep = (yy - top) / H
        body = (dep > 0) * np.exp(-np.maximum(dep, 0) / (.05 + .05 * k)) * dark
        cr = np.clip((tex - .47) * 5, 0, 1) * (dep > 0) * np.exp(-np.maximum(dep, 0) / .16) * dark
        ink = np.maximum(ink * np.where(dep > 0, np.clip(1 - .75 * np.exp(-np.maximum(dep, 0) / .30), 0, 1), 1), np.maximum(body * .8, cr))
    im = np.asarray(Image.fromarray(np.uint8(np.clip(ink, 0, 1) * 255)))
    L = Image.fromarray(im)
    d = ImageDraw.Draw(L)
    for i in range(int(26 * W / H) + 16):                                    # pine groves on the banks
        side = rng.random() < .6
        x = rng.uniform(.02, .40) * W if side else rng.uniform(.62, .98) * W
        y, s = rng.uniform(.68, .90) * H, rng.uniform(.03, .075) * H
        d.line([x, y, x + rng.normal(0, s * .2), y - s], fill=215, width=max(2, int(s * .10)))
        for q in range(26):
            a, b = x + rng.normal(0, s * .42), y - s * rng.uniform(.45, 1.35)
            k = s * rng.uniform(.07, .17)
            d.ellipse([a - k * 1.7, b - k * .7, a + k * 1.7, b + k * .7], fill=int(rng.uniform(130, 235)))
    for i in range(46):                                                      # water strokes
        y = rng.uniform(.80, .97) * H
        x = rng.uniform(.05, .8) * W
        d.line([x, y, x + rng.uniform(.04, .22) * W, y + rng.normal(0, 2)], fill=int(rng.uniform(40, 110)), width=2)
    x, y = .56 * W, .865 * H                                                 # a sampan
    d.polygon([(x - .05 * W, y), (x + .05 * W, y - .004 * H), (x + .035 * W, y + .012 * H), (x - .035 * W, y + .012 * H)], fill=210)
    k = cv2.GaussianBlur(np.asarray(L).astype(np.float32) / 255, (0, 0), 1.3) * .85 + cv2.GaussianBlur(np.asarray(L).astype(np.float32) / 255, (0, 0), 7) * .25
    a = p * (1 - np.clip(k, 0, 1)[..., None] * .86) + np.array((34, 28, 22), np.float32) * np.clip(k, 0, 1)[..., None] * .86
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    sz = int(min(W, H) * .040)
    ft = ImageFont.truetype(FONT["kai"], sz)
    x0 = .90 * W if name == "scroll" else .10 * W
    for c, col in enumerate(text):
        for r, ch in enumerate(col):
            d.text((x0 - c * sz * 1.35, .07 * H + r * sz * 1.12 + c * sz), ch, font=ft, fill=(42, 32, 24), anchor="mm")
    q = sz * 1.1
    d.rectangle([x0 - q * .5, .07 * H + len(text[0]) * sz * 1.12, x0 + q * .5, .07 * H + len(text[0]) * sz * 1.12 + q], fill=(164, 36, 28))
    save(im, name)


def porcelain():
    """Tiling cobalt scroll-and-blossom on glaze white."""
    n = 1024
    rng = np.random.default_rng(5)
    im = Image.new("RGB", (n, n), (222, 226, 220))
    d = ImageDraw.Draw(im)
    wrap = [(a, b) for a in (-n, 0, n) for b in (-n, 0, n)]
    for i in range(15):
        x, y, a = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, 6.28)
        k = rng.choice((-1, 1)) * rng.uniform(.05, .10)
        P = [(x, y)]
        for q in range(46):
            a += k + rng.normal(0, .06)
            x, y = x + math.cos(a) * 11, y + math.sin(a) * 11
            P.append((x, y))
            if q % 5 == 2:
                b, L = a + rng.choice((-1, 1)) * 1.1, rng.uniform(26, 48)
                pts = [(x + math.cos(b) * L * t - math.sin(b) * L * .3 * math.sin(math.pi * t) * s, y + math.sin(b) * L * t + math.cos(b) * L * .3 * math.sin(math.pi * t) * s) for s, ts in ((1, np.linspace(0, 1, 7)), (-1, np.linspace(1, 0, 7))) for t in ts]
                c = (int(rng.uniform(28, 74)), int(rng.uniform(58, 104)), int(rng.uniform(140, 176)))
                for ox, oy in wrap:
                    d.polygon([(p + ox, r + oy) for p, r in pts], fill=c)
        for ox, oy in wrap:
            d.line([(p + ox, r + oy) for p, r in P], fill=(30, 60, 138), width=6, joint="curve")
    for i in range(11):
        x, y, r = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(44, 80)
        for ox, oy in wrap:
            for q in range(8):
                t = q * math.pi / 4
                X, Y = x + ox + math.cos(t) * r * .6, y + oy + math.sin(t) * r * .6
                d.ellipse([X - r * .36, Y - r * .36, X + r * .36, Y + r * .36], fill=(66, 104, 172), outline=(20, 42, 112), width=4)
            d.ellipse([x + ox - r * .3, y + oy - r * .3, x + ox + r * .3, y + oy + r * .3], fill=(206, 214, 222), outline=(20, 42, 112), width=5)
    save(im.filter(ImageFilter.GaussianBlur(1.2)), "porcelain")


def rug():
    W, H = 1400, 960
    rng = np.random.default_rng(9)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ex = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy))
    a = np.empty((H, W, 3), np.float32); a[:] = (108, 22, 26)
    q = noise(H // 2, W // 2, 16, rng, 4)
    sym = np.block([[q, q[:, ::-1]], [q[::-1], q[::-1, ::-1]]])
    for lo, hi, c in ((.44, .47, (196, 160, 104)), (.52, .545, (34, 34, 62)), (.60, .63, (206, 172, 118)), (.36, .385, (70, 84, 72))):
        a[(sym > lo) & (sym < hi)] = c
    for lo, hi, c in ((0, 16, (52, 14, 18)), (16, 30, (190, 156, 104)), (30, 118, (40, 32, 52)), (118, 128, (196, 160, 104)), (128, 156, (92, 20, 24)), (156, 164, (196, 160, 104))):
        a[(ex >= lo) & (ex < hi)] = c
    mk = (ex >= 34) & (ex < 114)
    pt = np.cos(xx / 11) * np.cos(yy / 11) + .45 * np.cos((xx + yy) / 23)
    a[mk & (pt > .42)] = (170, 58, 44); a[mk & (pt < -.55)] = (190, 156, 104)
    cx, cy = (xx - W / 2) / (W * .24), (yy - H / 2) / (H * .30)
    m = np.abs(cx) + np.abs(cy)
    a[(m < 1)] = (44, 36, 58); a[(m < 1) & (sym > .5)] = (184, 146, 92); a[(m > .94) & (m < 1.02)] = (206, 172, 118)
    a *= (.72 + .4 * noise(H, W, 8, rng, 5))[..., None] * np.where((np.arange(H) % 5 < 3)[:, None, None], 1, .86)
    save(a, "rug")


def lace():
    n = 900
    im = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(im)
    s = 90
    for i in range(-1, 11):
        for j in range(-1, 11):
            x, y = i * s + s / 2, j * s + s / 2
            for r, w in ((44, 7), (30, 4)):
                d.ellipse([x - r, y - r, x + r, y + r], outline=255, width=w)
            for q in range(8):
                t = q * math.pi / 4
                d.line([x, y, x + math.cos(t) * 44, y + math.sin(t) * 44], fill=255, width=4)
                d.ellipse([x + math.cos(t) * 24 - 8, y + math.sin(t) * 24 - 8, x + math.cos(t) * 24 + 8, y + math.sin(t) * 24 + 8], fill=255)
            d.ellipse([x + s / 2 - 13, y + s / 2 - 13, x + s / 2 + 13, y + s / 2 + 13], outline=255, width=6)
    A = np.asarray(im).copy()
    yy, xx = np.mgrid[0:n, 0:n]
    A[yy > n - 46 + 44 * np.abs(np.sin(xx * math.pi / s))] = 0                # scalloped hem
    rgb = np.empty((n, n, 4), np.uint8); rgb[..., :3] = (226, 212, 182); rgb[..., 3] = A
    put(Image.fromarray(rgb), f"{TEX}/home_lace.png")


def fabric():
    n = 1024
    rng = np.random.default_rng(14)
    im = Image.new("RGB", (n, n), (146, 116, 58))
    d = ImageDraw.Draw(im)
    for i in range(330):
        x, y, a, L = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, 6.28), rng.uniform(40, 86)
        c = [(122, 98, 50), (168, 138, 76), (128, 94, 46), (116, 104, 56)][rng.integers(4)]
        pts = [(x + math.cos(a) * L * t - math.sin(a) * L * .30 * math.sin(math.pi * t) * s, y + math.sin(a) * L * t + math.cos(a) * L * .30 * math.sin(math.pi * t) * s) for s, ts in ((1, np.linspace(0, 1, 7)), (-1, np.linspace(1, 0, 7))) for t in ts]
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                d.polygon([(p + ox, q + oy) for p, q in pts], fill=c)
    a = np.asarray(im).astype(np.float32) * np.where(((np.arange(n)[:, None] + np.arange(n)[None]) % 8 < 4)[..., None], 1, .86)
    save(a, "fabric")


def book_and_fu():
    rng = np.random.default_rng(3)
    W, H = 640, 900
    a = np.array((204, 172, 114), np.float32)[None, None] * (.82 + .24 * noise(H, W, 7, rng, 5)[..., None])
    land = np.asarray(Image.open(f"{TEX}/home_landscape.png").convert("RGB").resize((W - 70, 520))).astype(np.float32)
    a[320:840, 35:W - 35] = land * .9
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    ft = ImageFont.truetype(FONT["kai"], 128)
    for i, ch in enumerate("金庸小說"):
        d.text((W / 2 + (i - 1.5) * 136, 170), ch, font=ft, fill=(168, 30, 22), anchor="mm")
    d.rectangle([18, 18, W - 18, H - 18], outline=(120, 50, 30), width=5)
    save(im, "book")
    n = 900
    g = noise(n, n, 9, rng, 5)
    a = np.array((150, 16, 18), np.float32)[None, None] * (.74 + .4 * g[..., None])
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    gold = (212, 160, 62)
    for q, w in ((24, 7), (44, 3)):                                          # drawn square, hung as a diamond
        d.rectangle([q, q, n - q, n - q], outline=gold, width=w)
    for cx, cy in ((95, 95), (n - 95, 95), (95, n - 95), (n - 95, n - 95)):
        for r in (40, 26, 12):
            d.arc([cx - r, cy - r, cx + r, cy + r], 0, 300, fill=gold, width=5)
    t = Image.new("L", (n, n), 0)
    ImageDraw.Draw(t).text((n / 2, n / 2), "福", font=ImageFont.truetype(FONT["kai"], 560), fill=255, anchor="mm")
    t = t.rotate(45, resample=Image.BICUBIC)
    im.paste(Image.new("RGB", (n, n), gold), (0, 0), t)
    save(im, "fu")


if __name__ == "__main__":
    wallpaper()
    shanshui("scroll", 900, 1700, 21, ["江山如畫雨過", "煙波萬里", "丙寅年香港"])
    shanshui("landscape", 1500, 900, 8, ["松間明月石上", "清流"])
    porcelain(); rug(); lace(); fabric(); book_and_fu()
    print("home artwork 9")
