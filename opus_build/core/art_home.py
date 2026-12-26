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
    """1.06 x 1.59 m repeat: slender vines climb the whole height without a break, throwing curling side sprays of small
    plum blossom; umber, dusty rose and olive inks on smooth aged cream."""
    W, H = 1600, 2400
    rng = np.random.default_rng(61)
    base = np.array((232, 214, 182), np.float32) * (.90 + .13 * noise(H, W, 5, rng, 5)[..., None])
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    wrap = [(ox, oy) for ox in (-W, 0, W) for oy in (-H, 0, H)]
    umber = (80, 54, 38)
    flowers, buds, leaves = [], [], []

    def stroke(P, w0, w1):
        n = len(P)
        for i in range(n - 1):
            w = w0 + (w1 - w0) * i / n
            for ox, oy in wrap:
                d.line([P[i][0] + ox, P[i][1] + oy, P[i + 1][0] + ox, P[i + 1][1] + oy], fill=umber, width=max(2, round(w))); d.ellipse([P[i][0] + ox - w / 2, P[i][1] + oy - w / 2, P[i][0] + ox + w / 2, P[i][1] + oy + w / 2], fill=umber)

    def spray(x, y, a, turn, n, w, depth):
        P = [(x, y)]
        for i in range(n):
            a += turn + rng.normal(0, .07)
            x, y = x + math.cos(a) * 15, y + math.sin(a) * 15
            P.append((x, y))
            if i > 2 and rng.random() < .20:
                leaves.append((x, y, a + rng.choice((-1, 1)) * rng.uniform(.6, 1.2), rng.uniform(26, 44)))
            if depth and i == n // 2:
                spray(x, y, a + rng.choice((-1, 1)) * .8, -turn * 1.2, int(n * .6), w * .75, 0)
            if i > 3 and rng.random() < .07:
                buds.append((x + rng.normal(0, 7), y + rng.normal(0, 7), rng.uniform(7, 11)))
        stroke(P, w, 2.5)
        flowers.append((x, y, rng.uniform(40, 58)))
        if rng.random() < .55:
            b = a + rng.choice((-1, 1)) * rng.uniform(.6, 1.3)
            L_ = rng.uniform(44, 66)
            x3, y3 = x + math.cos(b) * L_, y + math.sin(b) * L_
            stroke([(x + (x3 - x) * t, y + (y3 - y) * t - 9 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 6)], 2.6, 2.2)
            flowers.append((x3, y3, rng.uniform(30, 44)))
    for v, x0 in enumerate((150, 560, 930, 1350)):              # the climbing stems, closed on themselves over the repeat
        c = [(rng.uniform(.4, 1) * (70, 42, 20)[k - 1], rng.uniform(0, 6.28), k) for k in (1, 2, 3)]
        ys = np.linspace(0, H, 170)
        P = [(x0 + sum(A * math.sin(2 * math.pi * k * y / H + q) for A, q, k in c), y) for y in ys]
        stroke(P, 6.5, 6.5)
        s = 1 if v % 2 else -1
        for i in range(6 + 3 * v % 5, 170, 13):
            x, y = P[i]
            tx, ty = P[i - 1][0] - x, P[i - 1][1] - y
            a = math.atan2(ty, tx) + s * rng.uniform(.55, .95)
            spray(x, y, a, -s * rng.uniform(.035, .10), int(rng.integers(9, 17)), 4.6, rng.random() < .6)
            s = -s
            if rng.random() < .6:
                leaves.append((x, y, a + 2.4 * s, rng.uniform(30, 48)))
    for x, y, a, L in leaves:
        side = lambda s, ts: [(x + math.cos(a) * L * t - s * math.sin(a) * L * .25 * math.sin(math.pi * t) ** .8, y + math.sin(a) * L * t + s * math.cos(a) * L * .25 * math.sin(math.pi * t) ** .8) for t in ts]
        P = side(1, np.linspace(0, 1, 9)) + side(-1, np.linspace(1, 0, 9))
        c = ((98, 104, 62), (82, 88, 54), (120, 112, 66))[rng.integers(3)]
        for ox, oy in wrap:
            d.polygon([(p + ox, q + oy) for p, q in P], fill=c); d.line([(p + ox, q + oy) for p, q in P + P[:1]], fill=(72, 62, 42), width=2); d.line([x + ox, y + oy, x + ox + math.cos(a) * L * .92, y + oy + math.sin(a) * L * .92], fill=(74, 66, 44), width=2)
    for x, y, q in buds:
        for ox, oy in wrap:
            d.ellipse([x + ox - q, y + oy - q * 1.2, x + ox + q, y + oy + q], fill=(176, 74, 66), outline=(86, 36, 32), width=2)
    for x, y, q in flowers:
        a, col = rng.uniform(0, 6.28), [(188, 88, 78), (204, 116, 100), (166, 68, 62)][rng.integers(3)]
        for ox, oy in wrap:
            blossom(d, x + ox, y + oy, q, a, np.random.default_rng(int(x * 7 + y) % (1 << 31)), col, (98, 52, 44))
    a = np.asarray(im).astype(np.float32)
    worn = smooth(.55, .76, noise(H, W, 26, rng, 5))[..., None]              # where the print has rubbed thin
    a = a * (1 - .22 * worn) + base * .22 * worn
    st = smooth(.52, .80, noise(H, W, 4, rng, 6) * .6 + noise(H, W, 30, rng, 4, .05) * .4)[..., None]      # tea-coloured damp, drawn down by gravity
    a = a * (1 - .20 * st) + np.array((176, 134, 84), np.float32) * .20 * st
    for sx in (0, W // 2):                                                   # butt seams: a lit lip and a hair of shadow
        dx = (np.arange(W) - sx + W // 2) % W - W // 2
        a = a * (1 - .30 * np.exp(-((dx - 1) / 1.6) ** 2) + .10 * np.exp(-((dx + 4) / 3.0) ** 2) - .06 * np.exp(-np.abs(dx) / 26.0))[None, :, None]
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


def porcelain_b():
    """Ice-and-prunus: white blossom sprays reserved on a mottled, crackled cobalt ground, key fret between."""
    n = 1024
    rng = np.random.default_rng(17)
    g = noise(n, n, 10, rng, 5)[..., None]
    a = np.array((34, 58, 138), np.float32) * (.62 + .75 * g) + np.array((8, 12, 20), np.float32)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    P = rng.uniform(0, n, (150, 2)); T_ = np.concatenate([P + (i * n, j * n) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    sub = cv2.Subdiv2D((-2 * n, -2 * n, 6 * n, 6 * n)); sub.insert([(float(x), float(y)) for x, y in T_])
    for f_ in sub.getVoronoiFacetList([])[0]:
        d.line([tuple(p) for p in f_] + [tuple(f_[0])], fill=(122, 146, 196), width=3)
    for i in range(26):
        x, y, r = rng.uniform(0, n), rng.uniform(170, n - 60), rng.uniform(30, 58)
        for ox in (-n, 0, n):
            for q in range(5):
                t = q * 2 * math.pi / 5 + i
                X, Y = x + ox + math.cos(t) * r * .58, y + math.sin(t) * r * .58
                d.ellipse([X - r * .44, Y - r * .44, X + r * .44, Y + r * .44], fill=(226, 230, 226), outline=(48, 74, 150), width=3)
            d.ellipse([x + ox - r * .16, y - r * .16, x + ox + r * .16, y + r * .16], fill=(70, 98, 166))
    d.rectangle([0, 0, n, 120], fill=(224, 228, 222)); d.rectangle([0, 0, n, 10], fill=(30, 54, 134)); d.rectangle([0, 108, n, 120], fill=(30, 54, 134))
    for k in range(16):                                       # key fret
        x = k * 64
        d.line([(x + 4, 92), (x + 4, 28), (x + 50, 28), (x + 50, 74), (x + 24, 74), (x + 24, 50), (x + 36, 50)], fill=(36, 62, 142), width=7); d.line([(x + 4, 92), (x + 64, 92)], fill=(36, 62, 142), width=7)
    save(im.filter(ImageFilter.GaussianBlur(1.1)), "porcelain_b")


def porcelain_c():
    """Fine-line lotus scroll in thin, watery blue, double rings above and below."""
    n = 1024
    rng = np.random.default_rng(29)
    im = Image.new("RGB", (n, n), (224, 224, 212)); d = ImageDraw.Draw(im)
    for row, y0 in enumerate((210, 520, 830)):
        for c in range(4):
            cx, cy = (c + .5 * (row % 2)) * n / 4 + 64, y0
            for ox in (-n, 0, n):
                X, s_ = cx + ox, 1 if (c + row) % 2 else -1
                S_ = [(X + 104 * (1 - t / 34) * math.cos(t * .42 * s_), cy + 104 * (1 - t / 34) * math.sin(t * .42 * s_)) for t in range(30)]
                d.line(S_, fill=(74, 106, 160), width=7, joint="curve")
                for t in range(2, 28, 4):                      # curling leaves off the stem
                    x, y = S_[t]; a = t * .42 * s_ + 1.2
                    d.polygon([(x + math.cos(a) * L - math.sin(a) * w, y + math.sin(a) * L + math.cos(a) * w) for L, w in ((0, 0), (14, 8), (32, 5), (40, 0), (30, -4), (12, -5))], fill=(96, 128, 176))
                for q in range(9):                             # lotus head
                    a = -math.pi / 2 + (q - 4) * .34
                    d.polygon([(X + math.cos(a) * L - math.sin(a) * w, cy + 14 + math.sin(a) * L + math.cos(a) * w) for L, w in ((4, 0), (22, 8), (44, 0), (22, -8))], fill=(58, 90, 150), outline=(210, 216, 214))
    for y in (14, 34, n - 34, n - 14):
        d.line([(0, y), (n, y)], fill=(52, 82, 146), width=8)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32) * (.93 + .10 * noise(n, n, 7, rng, 5))[..., None]
    save(a, "porcelain_c")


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
    """Hand crochet in fine cotton: a filet net carrying a field of eight-petalled rosettes, finished at both ends with a deep
    fan edging and picots. White is thread; everything else is hole."""
    n, k = 2048, 2
    im = Image.new("L", (n * k, n * k), 0)
    d = ImageDraw.Draw(im)
    def arc(x, y, r, a0, a1, w):
        d.arc([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], a0, a1, fill=255, width=int(w * k))
    def line(P, w):
        d.line([(x * k, y * k) for x, y in P], fill=255, width=int(w * k), joint="curve")
    s, E = 256, 330
    for q in range(-n, 2 * n, 32):                            # the net, a twisted thread every four millimetres each way
        line([(q, 0), (q + n, n)], 3.4); line([(q, 0), (q - n, n)], 3.4)
    for i in range(8):
        for j in range(-1, 9):
            x, y = (i + .5) * s, (j + .5) * s
            d.ellipse([(x - 92) * k, (y - 92) * k, (x + 92) * k, (y + 92) * k], fill=0)      # each rosette is worked into its own opening
            arc(x, y, 92, 0, 360, 8); arc(x, y, 80, 0, 360, 4)
            for q in range(16):
                t = q * math.pi / 8
                line([(x + math.cos(t) * 62, y + math.sin(t) * 62), (x + math.cos(t) * 90, y + math.sin(t) * 90)], 3.6)
            for q in range(8):                                # petals: three rounds of trebles, a rib down the middle
                t = q * math.pi / 4
                for wd, ln in ((19, 1.0), (11, .80)):
                    line([(x + math.cos(t) * (18 + 46 * v) - math.sin(t) * wd * math.sin(math.pi * v) * sg, y + math.sin(t) * (18 + 46 * v) + math.cos(t) * wd * math.sin(math.pi * v) * sg) for sg, vs in ((1, np.linspace(0, ln, 10)), (-1, np.linspace(ln, 0, 10))) for v in vs], 5.5)
                line([(x + math.cos(t) * 14, y + math.sin(t) * 14), (x + math.cos(t) * 60, y + math.sin(t) * 60)], 3.0)
            arc(x, y, 17, 0, 360, 8)
    for yb, sg in ((n, -1), (0, 1)):                          # fan edging
        d.rectangle([0, (yb - E if sg < 0 else 0) * k, n * k, (yb if sg < 0 else E) * k], fill=0)
        y0 = yb + sg * E
        line([(0, y0), (n, y0)], 9); line([(0, y0 - sg * 14), (n, y0 - sg * 14)], 5)
        for i in range(-1, 9):
            x = (i + .5) * s
            a0, a1 = (0, 180) if sg < 0 else (180, 360)
            for r_, w in ((44, 7), (70, 4.5), (96, 7), (122, 5), (150, 9)):
                arc(x, y0, r_, a0, a1, w)
            for q in range(1, 24):
                t = math.radians(a0 + (a1 - a0) * q / 24)
                line([(x + math.cos(t) * 44, y0 + math.sin(t) * 44), (x + math.cos(t) * 150, y0 + math.sin(t) * 150)], 3.6 if q % 2 else 6)
            for q in range(13):                               # picots
                t = math.radians(a0 + (a1 - a0) * q / 12)
                arc(x + math.cos(t) * 163, y0 + math.sin(t) * 163, 13, 0, 360, 6)
    A = np.asarray(im.resize((n, n), Image.LANCZOS)).copy()
    rgb = np.empty((n, n, 4), np.uint8); rgb[..., :3] = (244, 237, 220); rgb[..., 3] = A
    put(Image.fromarray(rgb), f"{TEX}/home_lace.png")


def fabric():
    """Faded floral tapestry: small flowers and leaves packed edge to edge in old gold, olive and rust on umber, every
    motif shaded in stitched bands. RGB is the colour, the weave's relief goes to home_fabric_h.png."""
    n = 1536
    rng = np.random.default_rng(14)
    im, hm = Image.new("RGB", (n, n), (92, 68, 38)), Image.new("L", (n, n), 40)
    d, dh = ImageDraw.Draw(im), ImageDraw.Draw(hm)
    wrap = [(ox, oy) for ox in (-n, 0, n) for oy in (-n, 0, n)]
    cols = [(140, 110, 62), (122, 98, 55), (108, 95, 53), (150, 118, 70), (118, 78, 47), (98, 90, 52)]
    for i in range(2300):
        x, y, a, L = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, 6.28), rng.uniform(26, 62)
        c = np.array(cols[rng.integers(6)])
        for s, k in ((1.0, .74), (.72, 1.0), (.40, 1.18)):
            P = [(x + math.cos(a) * L * (t - .5) * s - math.sin(a) * L * .27 * math.sin(math.pi * t) * q * s, y + math.sin(a) * L * (t - .5) * s + math.cos(a) * L * .27 * math.sin(math.pi * t) * q * s) for q, ts in ((1, np.linspace(0, 1, 8)), (-1, np.linspace(1, 0, 8))) for t in ts]
            for ox, oy in wrap:
                d.polygon([(p + ox, q + oy) for p, q in P], fill=tuple(int(min(255, v * k)) for v in c)); dh.polygon([(p + ox, q + oy) for p, q in P], fill=int(110 + 90 * k * (1 - s * .4)))
    for i in range(120):                                       # five-petalled heads
        x, y, R, a = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(26, 48), rng.uniform(0, 6.28)
        c = np.array([(160, 124, 74), (136, 86, 54), (168, 138, 90)][rng.integers(3)])
        for ox, oy in wrap:
            for s, k in ((1.0, .70), (.78, 1.0), (.45, .82)):
                for q in range(6):
                    t = a + q * math.pi / 3
                    X, Y, e = x + ox + math.cos(t) * R * .58 * s, y + oy + math.sin(t) * R * .58 * s, R * .42 * s
                    d.ellipse([X - e, Y - e, X + e, Y + e], fill=tuple(int(v * k) for v in c)); dh.ellipse([X - e, Y - e, X + e, Y + e], fill=int(150 + 90 * (1 - s)))
            d.ellipse([x + ox - R * .2, y + oy - R * .2, x + ox + R * .2, y + oy + R * .2], fill=(96, 62, 30))
    yy, xx = np.mgrid[0:n, 0:n]
    rib, stitch = .5 + .5 * np.cos(xx * 2 * np.pi / 6), .5 + .5 * np.cos((xx + 2 * yy) * 2 * np.pi / 8)
    wear = noise(n, n, 5, rng, 5)
    a = np.asarray(im).astype(np.float32) * (.70 + .34 * rib + .26 * stitch)[..., None] * (.70 + .52 * wear)[..., None]
    save(a, "fabric")
    h = np.asarray(hm.filter(ImageFilter.GaussianBlur(1.0))).astype(np.float32) / 255
    save(np.repeat((np.clip(h * .62 + .20 * rib + .18 * stitch, 0, 1) * 255)[..., None], 3, 2), "fabric_h")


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
    porcelain(); porcelain_b(); porcelain_c(); rug(); lace(); fabric(); book_and_fu()
    print("home artwork 11")
