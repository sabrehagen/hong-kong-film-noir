"""Interior artwork for #408 (host Python): plum-blossom wallpaper, ink-wash
scrolls, porcelain, rug, lace, upholstery, novel cover and the fu plaque. The landscapes and the lace are
open-access museum photographs (core/fetch.py MUSEUM); the rest is painted procedurally with fixed seeds."""
import math, os, sys
import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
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


PAPER = (2.12, 2.65)                                         # the sheet, metres (core/mats.py lays it out with this): four drops wide, three repeats of the block high
DROPS, REPEATS = 4, 3                                         # one printed block: .53 m, the width of a drop, by .88 m
BOUGH = .42                                                   # where across the block the old bough stands: in i01 one climbs to either side of the scroll, and the one between them behind it


def wallpaper(seed=9):
    """Block-printed plum blossom on tea-stained cream, as it came off the roll: one block, a drop wide and .88 m high, printed over and over up the paper, and every other drop hung half a repeat lower (a half drop), so
    that the eye finds the same bough again and again up the wall and across it. On the block stands one knuckled old bough, as heavy as it always was, that leaves at the head just where it comes in at the foot; from its
    elbows a long limb arches out to either side, twigs from the limbs, and on the twigs large single blossoms, buds and leaves. Nothing floats: every stroke starts on another one, and what passes the edge of a drop goes
    on in the next. Three quarters of the sheet is calm bare paper. Only the print repeats: the paper under it, and forty years of rubbing, damp and tea-coloured runs over it, are those of the whole sheet."""
    W, H = 2800, 3500
    TW, TH = W // DROPS, H / REPEATS
    age, rng = np.random.default_rng(77), np.random.default_rng(seed)      # what happened to the sheet; what was cut into the block
    base = np.array((226, 203, 164), np.float32) * (.86 + .17 * noise(H, W, 5, age, 6)[..., None])
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    prints = [(i * TW, round((j + i % 2 / 2) * TH)) for i in range(-1, DROPS + 1) for j in range(-2, REPEATS + 1)]      # where the block comes down: whole pixels, so that one print is the other to the last grain
    flowers, buds, leaves, drawn = [], [], [], []
    SIZE = dict(twig=((24, 34), (34, 45)), tip=((27, 38), (38, 49)), elbow=((30, 42), (42, 52)))      # radius of a blossom when it is set, and when it is open
    STALK = (26, 38), (30, 44)                                # the same for its stalk: only those on the side of a twig have one

    def apart(x, y):
        """The short way round, from any print of the block to the nearest other one."""
        i = np.round(x / TW)
        y = y - i * TH / 2
        return x - i * TW, y - np.round(y / TH) * TH

    def on(P, r=0):
        """The prints of a stroke that show on the sheet."""
        (x0, y0), (x1, y1) = np.min(P, 0) - r, np.max(P, 0) + r
        return [(ox, oy) for ox, oy in prints if x1 + ox > 0 and x0 + ox < W and y1 + oy > 0 and y0 + oy < H]

    def brush(P, w0, w1, dark, light, endless=False):
        """One loaded stroke: a rough dark edge, the paler belly of the wood on its lit side, a dry streak here and there. `endless`: it leaves the head of the block as wide as it came in at the foot."""
        P = np.array(P); n = len(P)
        nx = np.gradient(P, axis=0); nx = np.stack([-nx[:, 1], nx[:, 0]], 1); nx /= np.maximum(np.linalg.norm(nx, axis=1, keepdims=True), 1e-6)
        knobs = rng.normal(0, 1, len(np.arange(0, n + 6, 5)))
        if endless:
            w = (w0 + (w1 - w0) * (.5 - .5 * np.cos(np.linspace(0, 2 * math.pi, n)))) * (1 + .18 * np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(knobs)), np.append(knobs[:-1], knobs[0])))
        else:
            w = (w0 + (w1 - w0) * np.linspace(0, 1, n) ** .8) * (1 + .16 * np.interp(np.arange(n), np.arange(0, n + 6, 5), knobs))
        bark = [(i, P[i] + nx[i] * w[i] * rng.uniform(-.4, .4), rng.uniform(.4, 1.1)) for i in range(2, n - 2, 3) if rng.random() < .5] if w0 > 6.2 else []      # short dry marks across the grain; twigs are smooth
        for o in on(P, 40):
            q = P + o
            for i in range(n - 1):
                r_ = w[i] / 2
                d.line([*q[i], *q[i + 1]], fill=dark, width=max(2, round(w[i]))); d.ellipse([q[i][0] - r_, q[i][1] - r_, q[i][0] + r_, q[i][1] + r_], fill=dark)
            if w0 > 5:
                for i in range(n - 1):
                    a, b = q[i] - nx[i] * w[i] * .16, q[i + 1] - nx[i + 1] * w[i + 1] * .16
                    d.line([*a, *b], fill=light, width=max(1, round(w[i] * .42)))
            for i, a, k in bark:
                d.line([*(a + o), *(a + o + (q[i + 1] - q[i]) * k)], fill=dark, width=1)

    def leaf(x, y, a, L):
        leaves.append((x, y, a, L))

    def clear(P):
        """How far a stroke keeps from all the wood drawn before it, in every print; the stretch where it springs from its bough does not count."""
        d = np.asarray(P)[14:, None] - np.concatenate(drawn)[None, ::3]
        return float(np.hypot(*apart(d[..., 0], d[..., 1])).min()) if len(d) else 0.0

    def bloom(x, y, a, kind):
        """A flower, if there is room for one, otherwise a bud. The room is measured as it is set, half open: how large the flowers are never decides where the wood goes. spread() opens them."""
        lerp = lambda q, t: q[0] + (q[1] - q[0]) * t
        t = rng.random(); s = rng.random() if kind == "twig" else None
        (r, R), (l, L) = (lerp(q, t) for q in SIZE[kind]), ((lerp(q, s) for q in STALK) if s is not None else (0, 0))
        u, v = x + math.cos(a) * l, y + math.sin(a) * l
        if all(math.hypot(*apart(u - q[0], v - q[1])) > (r + q[2]) * 1.22 for q in flowers):
            if l:
                brush([(x + (u - x) * t, y + (v - y) * t) for t in np.linspace(0, 1, 5)], 3.8, 2.8, (96, 70, 52), (138, 106, 80))
            flowers.append((u, v, r, x + math.cos(a) * L, y + math.sin(a) * L, R))
        else:
            buds.append((x + math.cos(a) * 8, y + math.sin(a) * 8, rng.uniform(8, 12), a))

    def spread():
        """The blossoms open to their full size and shoulder each other aside until all have room: petals are read one by one, never as a pink patch. None leaves its twig, and none moves the wood."""
        P, R = np.array([q[3:5] for q in flowers]), np.array([q[5] for q in flowers])
        P0, own = P.copy(), np.eye(len(P), dtype=bool)
        gap = lambda: (lambda d: (d, np.hypot(d[..., 0], d[..., 1]) + 1e3 * own))(np.stack(apart(*np.moveaxis(P[:, None] - P[None], -1, 0)), -1))
        for _ in range(200):
            d, D = gap()
            P += (d / D[..., None] * np.maximum((R[:, None] + R) * 1.10 - D, 0)[..., None]).sum(1) * .3
            m = P - P0
            P = P0 + m * np.minimum(1, .72 * R / np.maximum(np.hypot(*m.T), 1e-6))[:, None]      # the end of the stalk stays under the petals
        R *= np.minimum(1, (gap()[1] / ((R[:, None] + R) * 1.04)).min(1))
        flowers[:] = [(*p, r) for p, r in zip(P.tolist(), R.tolist())]

    def path(x, y, a, L, side, home):
        """Where a limb or a twig goes: straight for a few centimetres, a kink at every bud, and always back towards the light."""
        P, knots, done = [(x, y)], [], 0.0
        while done < L:
            seg = rng.uniform(46, 92) * (1 if L > 260 else .66)
            k, b_ = max(3, int(seg / 9)), rng.normal(0, .012)
            for _ in range(k):
                a += b_
                x, y = x + math.cos(a) * seg / k, y + math.sin(a) * seg / k
                P.append((x, y))
            done += seg
            knots.append((x, y, a, side))
            a += side * rng.uniform(.16, .44); side = -side
            a += (home - a) * .17
        return P, knots

    def grow(x, y, a, L, w, side, depth, room):
        """A limb (depth 1) or a twig (0) out of the wood at (x, y): of a dozen ways it could go the one that keeps furthest from everything else, or none if all of them crowd."""
        home = -math.pi / 2 + side * (.42 if depth else .20)
        P, knots = max((path(x, y, a + rng.normal(0, .16), L * rng.uniform(.80, 1.08), rng.choice((-1, 1)), home) for _ in range(12)), key=lambda q: clear(q[0]) + .10 * len(q[0]))
        if clear(P) < room:
            return False
        drawn.append(np.array(P))
        for q, (u, v, b, s_) in enumerate(knots[:-1]):
            if depth and q and rng.random() < .56:
                grow(u, v, b + s_ * rng.uniform(.55, .95), rng.uniform(110, 210) * (1.12 - .5 * q / len(knots)), w * .50, s_, 0, 58)
            elif rng.random() < .42:
                bloom(u, v, b + s_ * rng.uniform(.8, 1.3), "twig")
            elif rng.random() < .5:
                buds.append((u + math.cos(b + s_) * 11, v + math.sin(b + s_) * 11, rng.uniform(8, 13), b + s_ * .7))
            if rng.random() < .36:
                leaf(u, v, b - s_ * rng.uniform(.5, 1.0), rng.uniform(34, 62))
        brush(P, w, max(2.2, w * .34), (92, 67, 50), (136, 104, 78))
        u, v, b, _ = knots[-1]
        bloom(u, v, b, "tip")
        return True

    def climb(x0, sway, turns, n):
        """The old bough from the foot of the block to its head, arriving over the very spot where it started: n hard elbows (left and right by turns, so an even number of them), long uneasy reaches between them, all of
        it hung on one slow sway."""
        ys = (np.arange(n) + rng.uniform(-.20, .20, n)) / n
        at = lambda t: x0 + sway * math.sin(2 * math.pi * (t + turns)) + sway * .30 * math.sin(2 * math.pi * (2 * t + 1.7 * turns))
        xs = np.array([at(t) + (-1) ** i * rng.uniform(18, 40) for i, t in enumerate(ys)])
        t = np.linspace(ys[0], ys[0] + 1, 121)
        x = np.interp(t, np.append(ys, ys[0] + 1), np.append(xs, xs[0])) + 2.6 * np.interp(np.linspace(0, 1, 121), np.linspace(0, 1, 25), (lambda q: np.append(q, q[0]))(rng.normal(0, 1, 24)))
        x = np.convolve(np.concatenate([x[-5:-1], x, x[1:5]]), np.array((1, 2, 3, 4, 5, 4, 3, 2, 1)) / 25, "valid")      # an elbow is hard, but it is wood and not wire
        P = np.stack([x, TH * (1 - t)], -1)
        drawn.append(P)
        return P, [(t_, (-1) ** i) for i, t_ in enumerate(ys)]

    bough, elbows = climb(BOUGH * TW, 74, .08, 6)
    for (t, side), kind in zip(elbows, ("limb", "limb", "twig", "elbow", "twig", "twig")):      # a long limb to either side, low on the block; over them short twigs, and one blossom straight on the old wood
        x, y = bough[int(np.argmin(np.abs(bough[:, 1] - TH * (1 - t))))]      # on the wood itself, at the outside of the bend
        if kind == "limb":
            grow(x, y, -math.pi / 2 + side * rng.uniform(.70, 1.0), rng.uniform(400, 520), 11.0, side, 1, 84)
        elif kind == "twig":
            grow(x, y, -math.pi / 2 + side * rng.uniform(.6, 1.0), rng.uniform(130, 220), 6.6, side, 0, 60)
        else:
            bloom(x, y, -math.pi / 2 + side * 1.1, "elbow")
    spread()
    brush(bough, 20, 15.5, (78, 56, 42), (128, 98, 74), True)
    for x, y, a, L in leaves:
        c = ((104, 106, 66), (88, 94, 58), (128, 118, 72), (122, 96, 62))[rng.integers(4)]
        bow = rng.uniform(-.22, .22)
        ax = lambda t: (x + math.cos(a + bow * t) * L * t, y + math.sin(a + bow * t) * L * t)
        def rimp(s, ts, k=.25):
            return [(ax(t)[0] - s * math.sin(a + bow * t) * L * k * math.sin(math.pi * t ** .85) ** .9, ax(t)[1] + s * math.cos(a + bow * t) * L * k * math.sin(math.pi * t ** .85) ** .9) for t in ts]
        P = rimp(1, np.linspace(0, 1, 13)) + rimp(-1, np.linspace(1, 0, 13))
        half = rimp(1, np.linspace(0, 1, 13)) + [ax(t) for t in np.linspace(1, 0, 7)]
        pale = tuple(int(v * .62 + p * .38) for v, p in zip(c, (226, 203, 164)))
        for ox, oy in on(P, 4):
            o = lambda Q: [(p + ox, q + oy) for p, q in Q]
            d.polygon(o(P), fill=c); d.polygon(o(half), fill=pale); d.line(o(P + P[:1]), fill=(66, 60, 40), width=2); d.line(o([ax(t) for t in np.linspace(0, .95, 6)]), fill=(70, 64, 42), width=2)
    for x, y, q, a in buds:
        ca, sa = math.cos(a), math.sin(a)
        E = lambda k0, k1, off=0.0: [(x + ca * (q * 1.25 * k0 * math.cos(t) + off) - sa * q * .82 * k1 * math.sin(t), y + sa * (q * 1.25 * k0 * math.cos(t) + off) + ca * q * .82 * k1 * math.sin(t)) for t in np.linspace(0, 6.28, 18)]
        for ox, oy in on([(x, y)], 30):
            o = lambda Q: [(p + ox, q_ + oy) for p, q_ in Q]
            d.polygon(o(E(1, 1)), fill=(172, 78, 70), outline=(92, 42, 36)); d.polygon(o(E(.55, .5, q * .35)), fill=(214, 138, 122)); d.polygon(o(E(.42, .75, -q * .85)), fill=(96, 74, 50))
    for x, y, q in flowers:
        a, col = rng.uniform(0, 6.28), [(198, 118, 104), (212, 146, 129), (185, 101, 89), (217, 164, 143)][rng.integers(4)]
        for ox, oy in on([(x, y)], 90):
            blossom(d, x + ox, y + oy, q, a, np.random.default_rng(int(x * 7 + y) % (1 << 31)), col, (104, 54, 46))
    a = cv2.GaussianBlur(np.asarray(im).astype(np.float32), (0, 0), .9)
    grain = noise(H, W, 260, age, 3)[..., None]              # pigment settling into the tooth of the paper
    ink = np.clip(np.abs(a - base).sum(-1, keepdims=True) / 150, 0, 1)
    a = a * (1 - ink * .30 * (grain - .35)) + base * np.clip(ink * .30 * (grain - .35), -.3, .3)
    worn = smooth(.52, .74, noise(H, W, 22, age, 6))[..., None]              # where the print has rubbed thin
    a = a * (1 - .34 * worn) + base * .34 * worn
    st = smooth(.48, .80, noise(H, W, 4, age, 6) * .55 + noise(H, W, 34, age, 5, .05) * .45)[..., None]      # tea-coloured damp, drawn down by gravity
    a = a * (1 - .34 * st) + np.array((166, 120, 70), np.float32) * .34 * st
    for sx in range(0, W, TW):                                               # butt seams: a lit lip and a hair of shadow
        dx = (np.arange(W) - sx + W // 2) % W - W // 2
        a = a * (1 - .28 * np.exp(-((dx - 1) / 1.6) ** 2) + .10 * np.exp(-((dx + 4) / 3.0) ** 2) - .06 * np.exp(-np.abs(dx) / 26.0))[None, :, None]
    save(a, "wallpaper")


MUSEUM = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/assets/cc0_r12/museum"      # core/fetch.py: open-access scans, locked by checksum


def shanshui(name, W, H, seed, text):
    """Ink-wash landscape: receding ridges in mist, pines, water, colophon, seal. The owner chose these two by eye: do not touch a stroke."""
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


def painting(name, box, W, H, seed):
    """A real ink landscape (Qing, Cleveland Museum of Art, CC0): cut out of its photograph along the paper (box in fractions of it), then given fifty years over a
    stove: the sheet browns from the edges in, a little damp has bloomed at the foot. Every brush stroke is the painter's own."""
    rng = np.random.default_rng(seed)
    im = Image.open(f"{MUSEUM}/{name}.jpg").convert("RGB")
    w, h = im.size
    a = np.asarray(im.crop([round(q * s) for q, s in zip(box, (w, h, w, h))]).resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    e = np.minimum(np.minimum(x / W, 1 - x / W) * W, np.minimum(y / H, 1 - y / H) * H) / min(W, H)
    age = np.clip(.42 + .50 * np.exp(-e / .07) + .30 * (noise(H, W, 5, rng, 5) - .5) + .22 * np.clip(y / H - .82, 0, 1) / .18 * noise(H, W, 9, rng, 4), 0, 1)[..., None]
    a = np.clip(a * 1.04, 0, 1) ** 1.12                      # ink a little deeper than the studio lamps showed it
    save(a * (np.array((.95, .915, .830)) * (1 - age) + np.array((.84, .745, .585)) * age) * 255, name)


def full_petal(x, y, a, r, w, nick=.10, n=17):
    """One broad petal rooted at (x, y), opening in direction a: narrow claw, round shoulders, a soft nick at the lip."""
    t = np.linspace(-1, 1, n)
    k = r * (1 - np.abs(t) ** 3.4) ** .45 * (1 - nick * np.exp(-(t / .22) ** 2))
    return [(x, y)] + [(x + math.cos(a + w * i) * j, y + math.sin(a + w * i) * j) for i, j in zip(t, k)]


def blade(x, y, a, L, w, bow=.0, n=9):
    """A pointed leaf from its stalk at (x, y): outline, and its midrib."""
    t = np.linspace(0, 1, n)
    cx, cy = x + np.cumsum(np.cos(a + bow * t)) * L / n, y + np.cumsum(np.sin(a + bow * t)) * L / n
    k = L * w * np.sin(math.pi * t ** .80) ** .9
    nx, ny = -np.sin(a + bow * t) * k, np.cos(a + bow * t) * k
    return list(zip(cx + nx, cy + ny)) + list(zip(cx - nx, cy - ny))[::-1], list(zip(cx, cy))[:-1]


def porcelain():
    """Peony scroll in underglaze cobalt, packed close on an old grey-white glaze: full-blown heads with washed petals, a running stem that curls round each,
    pointed leaves. Tiles both ways. The top and bottom edge of the picture fall on a collar, a rim or a lid's edge (core/mats.py lays three repeats to the
    metre up the profile of a piece), the lotus lappets on its foot; both are ringed."""
    n, K = 1024, 2
    rng = np.random.default_rng(5)
    im = Image.new("RGB", (n * K, n * K), (186, 188, 180)); d = ImageDraw.Draw(im)
    deep, line, mid, wash, pale = (26, 44, 100), (34, 56, 116), (62, 90, 148), (104, 130, 172), (150, 164, 184)
    wrap = [(i * n, j * n) for i in (-1, 0, 1) for j in (-1, 0, 1)]

    def run(P, c, w):
        for ox, oy in wrap:
            d.line([((u + ox) * K, (v + oy) * K) for u, v in P], fill=c, width=max(1, round(w * K)), joint="curve")

    def poly(P, fill, out=None, w=0):
        for ox, oy in wrap:
            d.polygon([((u + ox) * K, (v + oy) * K) for u, v in P], fill=fill)
        if out:
            run(P + P[:1], out, w)
    heads = []
    for top, low, r0, r1, want in ((92, 624, 52, 82, 18), (92, 624, 28, 44, 22), (826, 934, 30, 40, 26)):      # eighteen great heads and four small ones over the body, four on the band below the foot, which is what a lid shows; none on another
        for _ in range(9000):
            x, y, r = rng.uniform(0, n), rng.uniform(top, low), rng.uniform(r0, r1)
            if len(heads) < want and all(math.hypot((x - u + n / 2) % n - n / 2, y - v) > (r + q) * 1.06 for u, v, q in heads):
                heads.append((x, y, r))
    leaves = []
    for i in range(34):                                       # stems: round one head in a wide curl, off to the next, leaves on both sides
        hx, hy, r = heads[i % len(heads)]
        a, turn = rng.uniform(0, 6.28), rng.choice((-1, 1))
        x, y = hx + math.cos(a) * r * 1.10, hy + math.sin(a) * r * 1.10
        a += turn * math.pi / 2
        P = [(x, y)]
        for q in range(46):
            a += turn * (10 / (r * 1.12) if q < 16 else -.085 if q < 34 else -.20) + rng.normal(0, .03)
            x, y = x + math.cos(a) * 10, y + math.sin(a) * 10
            P.append((x, y))
            if q % 4 == 2:
                leaves.append((x, y, a + rng.choice((-1, 1)) * rng.uniform(.7, 1.2), rng.uniform(26, 50)))
        run(P, line, 5.0)
        run([(u + 1.2, v + 1.2) for u, v in P], mid, 1.6)
    full = np.zeros((n, n), np.uint8)
    for x, y, r in heads:
        for ox, oy in wrap:
            cv2.circle(full, (int(x + ox), int(y + oy)), int(r * 1.25), 255, -1)
    for x, y, a, L in leaves:
        for ox, oy in wrap:
            cv2.circle(full, (int(x + ox + math.cos(a) * L / 2), int(y + oy + math.sin(a) * L / 2)), int(L * .55), 255, -1)
    for _ in range(4000):                                     # where glaze still shows wide and bare: a loose spray and a bud
        x, y = rng.uniform(0, n), rng.uniform(60, n - 60)
        if full[int(y), int(x)]:
            continue
        a, L = rng.uniform(0, 6.28), rng.uniform(26, 40)
        run([(x - math.cos(a) * L * .8, y - math.sin(a) * L * .8), (x, y), (x + math.cos(a + .3) * L * .8, y + math.sin(a + .3) * L * .8)], line, 3.5)
        leaves += [(x + math.cos(a) * L * q, y + math.sin(a) * L * q, a + e, L) for q, e in ((-.6, 1.0), (-.3, -1.0), (.1, .9), (.3, -.9), (.7, .25))]
        for ox, oy in wrap:
            cv2.circle(full, (int(x + ox), int(y + oy)), int(L * 1.5), 255, -1)
    for x, y, a, L in leaves:
        P, rib = blade(x, y, a, L, .24, rng.uniform(-.5, .5))
        poly(P, (line, mid, mid, wash)[rng.integers(4)], deep, 2); run(rib, pale if rng.random() < .5 else deep, 1.6)
    for x, y, r in heads:
        a = rng.uniform(0, 6.28)
        for i in range(5):                                    # the leaves it sits on
            P, rib = blade(x + math.cos(a + i * 1.257) * r * .8, y + math.sin(a + i * 1.257) * r * .8, a + i * 1.257 + rng.uniform(-.3, .3), r * .62, .27)
            poly(P, line, deep, 2); run(rib, wash, 1.8)
        for m, far, w, turn, lip, heart in ((8, 1.0, .47, .0, wash, mid), (7, .76, .50, .4, pale, mid), (5, .52, .62, .9, wash, line)):      # three rings of petals: pale lips, the wash running dark into the heart
            for i in range(m):
                t = a + turn + i * 2 * math.pi / m + rng.uniform(-.06, .06)
                k = r * far * rng.uniform(.93, 1.05)
                poly(full_petal(x, y, t, k, w), lip, deep, 2.2)
                poly(full_petal(x, y, t, k * .74, w * .72), heart)
                for e in (-.45, 0, .45):
                    run([(x + math.cos(t + e * w) * k * q, y + math.sin(t + e * w) * k * q) for q in (.60, .86)], deep, 1.3)
        poly([(x + math.cos(q) * r * .17, y + math.sin(q) * r * .17) for q in np.linspace(0, 6.28, 20)], line, deep, 1.5)
        for i in range(6):
            t = i * 1.047
            u, v = x + math.cos(t) * r * .10, y + math.sin(t) * r * .10
            poly([(u + r * .034 * math.cos(q), v + r * .034 * math.sin(q)) for q in np.linspace(0, 6.28, 9)], (206, 206, 194))
    glaze = (186, 188, 180)
    bar = lambda y0, y1, c: d.rectangle([0, y0 * K, n * K, y1 * K], fill=c)
    bar(0, 44, glaze); bar(n - 66, n, glaze)                  # collar: a running key pattern between double rings, across the seam of the tile
    for y in (-5, 38, 50 - 4, n - 62, n - 54):
        bar(y, y + 5, line)
    for i in range(16):
        x = i * 64
        for oy in (0, n):
            d.line([((x + u) * K, (oy + v) * K) for u, v in ((2, 26), (2, -38), (50, -38), (50, 12), (20, 12), (20, -16), (34, -16))], fill=line, width=7 * K, joint="curve")
            d.line([((x + u) * K, (oy + v) * K) for u, v in ((2, 26), (66, 26))], fill=line, width=7 * K)
    y0, y1 = round(n * .650), round(n * .785)                 # foot: a row of lotus lappets
    bar(y0 - 14, y1 + 14, glaze)
    for y in (y0 - 14, y0 - 4, y1 + 2, y1 + 11):
        bar(y, y + 5, line)
    for i in range(16):
        x, hw, h = (i + .5) * 64, 29, y1 - y0 - 6
        lap = lambda k: [(x + e * hw * k, y1 - 2 - h * (1 - k) * .12 - h * k * q) for e, q in ((-1, 0), (-1, .52), (-.86, .72), (-.52, .86), (-.18, .94), (0, 1.0), (.18, .94), (.52, .86), (.86, .72), (1, .52), (1, 0))]      # square-shouldered, with a point: the petal of a lotus standing up
        for k, c in ((1.0, line), (.82, glaze), (.62, mid)):
            d.polygon([(u * K, v * K) for u, v in lap(k)], fill=c)
        for e in (-.30, 0, .30):
            d.line([((x + e * hw) * K, (y1 - 14) * K), ((x + e * hw * .4) * K, (y1 - h * .46) * K)], fill=glaze, width=3 * K)
    a = np.asarray(im.resize((n, n), Image.LANCZOS)).astype(np.float32)
    ink = np.clip((186 - a[..., 0]) / 150, 0, 1)
    lap_ = lambda q, s_: cv2.GaussianBlur(np.tile(q, (3, 3)), (0, 0), s_)[n:2 * n, n:2 * n]
    pool = np.tile(cv2.resize(rng.random((64, 64), np.float32), (n, n), interpolation=cv2.INTER_LINEAR), (1, 1))      # cobalt heaped and piled where the brush was full
    a *= 1 - (.26 * (pool - .4) * ink)[..., None]
    a -= lap_(ink, 7)[..., None] * (15, 10, 1)               # and bled a little into the glaze over it
    save(cv2.GaussianBlur(np.pad(a, ((8, 8), (8, 8), (0, 0)), mode="wrap"), (0, 0), .8)[8:-8, 8:-8], "porcelain")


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
    """Hand-knotted Persian carpet: plain madder edge, two narrow guards of leaves, a broad camel border with palmettes on a meandering stem, turned at every corner,
    and a madder field strewn with flower sprays, one quarter of it drawn and mirrored. Drawn large, then tied: one colour to a knot, 2.9 mm apart."""
    KW, KH, K = 700, 512, 6                                   # knots; strokes are drawn six to a knot
    W, H = KW * K, KH * K
    rng = np.random.default_rng(9)
    madder, camel, navy, rose, cream, moss, ink = (104, 24, 28), (170, 142, 104), (32, 34, 54), (158, 64, 52), (206, 180, 136), (74, 80, 60), (38, 20, 22)
    im = Image.new("RGB", (W, H), madder); d = ImageDraw.Draw(im)
    U = K / 2.93e-3                                           # strokes per metre

    def flower(x, y, r, a, cols, petals=8):
        for k, dp, c in zip((1.0, .84, .60, .34, .15), (.20, .22, .24, .22, .0), cols):
            t = np.linspace(0, 2 * math.pi, 72, endpoint=False)
            q = r * k * (1 - dp + dp * np.abs(np.cos(petals * t / 2)) ** .6)
            d.polygon([(x + math.cos(a + i) * j, y + math.sin(a + i) * j) for i, j in zip(t, q)], fill=c)

    def palmette(x, y, r, a, cols):
        """The fan-shaped flower of the main border, opening in direction a."""
        for k, c in zip((1.0, .86, .62, .38), cols):
            P = []
            for t in np.linspace(-2.45, 2.45, 61):
                q = r * k * (.62 + .38 * math.cos(t * .62)) * (.84 + .16 * abs(math.cos(t * 3.2)) ** .6)
                P.append((x + math.cos(a + t) * q, y + math.sin(a + t) * q))
            d.polygon(P + [(x - math.cos(a) * r * .50 * k, y - math.sin(a) * r * .50 * k)], fill=c)
        for t in np.linspace(-1.5, 1.5, 7):
            d.line([(x + math.cos(a + t) * r * q, y + math.sin(a + t) * r * q) for q in (.42, .72)], fill=cols[0], width=K)

    def leaf(x, y, a, L, w, c, out=ink, bow=.6):
        P, rib = blade(x, y, a, L, w, bow)
        d.polygon(P, fill=c); d.line(P + P[:1], fill=out, width=K, joint="curve"); d.line(rib, fill=out, width=max(2, K // 2))

    # --- bands, from the edge in: each is painted over all that lies inside it
    m_ = lambda q: int(q * U)
    edge, g0, b0, b1, g1 = m_(.050), m_(.086), m_(.094), m_(.262), m_(.298)
    for e, c in ((0, madder), (edge - m_(.004), cream), (edge, navy), (g0, cream), (g0 + m_(.004), ink), (b0, camel), (b1, ink), (b1 + m_(.003), cream), (b1 + m_(.007), navy), (g1, cream), (g1 + m_(.004), madder)):
        d.rectangle([e, e, W - 1 - e, H - 1 - e], fill=c)

    def side(k):
        """Run along border k: s from corner to corner, t inwards from the edge -> picture coordinates; and the turn of a direction."""
        return ((lambda s_, t: (s_, t)), (lambda a: a), W) if k == 0 else ((lambda s_, t: (W - t, s_)), (lambda a: a + math.pi / 2), H) if k == 1 else ((lambda s_, t: (W - s_, H - t)), (lambda a: a + math.pi), W) if k == 2 else ((lambda s_, t: (t, H - s_)), (lambda a: a - math.pi / 2), H)
    for k in range(4):
        at, turn, L = side(k)
        for e0, e1, step in ((edge, g0, .042), (b1 + m_(.007), g1, .040)):      # guards: a stem of paired leaves, a bud between
            t, s0, s1 = (e0 + e1) / 2, (e0 + e1) / 2, L - (e0 + e1) / 2
            n = round((s1 - s0) / (step * U)); st = (s1 - s0) / n
            for i in range(n):
                s_, up = s0 + (i + .5) * st, 1 if i % 2 else -1
                leaf(*at(s_ - st * .42, t - up * (e1 - e0) * .18), turn(up * .42), st * .80, .24, (cream, rose, cream, camel)[i % 4], navy, -up * .9)
                flower(*at(s_ + st * .45, t + up * (e1 - e0) * .10), (e1 - e0) * .13, 0, (rose, cream, rose, navy, cream), 5)
        t, amp, s0, s1 = (b0 + b1) / 2, (b1 - b0) * .20, (b0 + b1) / 2, L - (b0 + b1) / 2      # main border
        s0, s1 = s0 + m_(.045), s1 - m_(.045)
        n = 2 * round((s1 - s0) / (.168 * U) / 2); st = (s1 - s0) / n
        wave = lambda s_: t + amp * math.sin((s_ - s0) / st * math.pi)
        d.line([at(s_, wave(s_)) for s_ in np.linspace(s0, s1, 40 * n)], fill=navy, width=2 * K, joint="curve")
        for i in range(n):
            s_, up = s0 + (i + .5) * st, 1 if i % 2 == 0 else -1
            for q, a_, L_, c in ((-.44, 1.0, .34, navy), (-.40, -1.2, .30, moss), (.42, 2.1, .34, navy), (.40, -1.9, .30, moss), (-.30, 2.4, .26, rose), (.30, .7, .26, rose), (-.24, -2.6, .34, navy), (.24, -.5, .34, navy), (-.14, 1.35, .33, moss), (.14, 1.8, .33, camel)):      # leaves off the stem
                leaf(*at(s_ + q * st, wave(s_ + q * st)), turn(a_ * up), L_ * st, .27, c, ink, 1.0 * up)
            palmette(*at(s_, t + up * (b1 - b0) * .13), (b1 - b0) * .34, turn(-up * math.pi / 2), (navy, rose, cream, navy) if i % 2 == 0 else (ink, moss, rose, cream))
            flower(*at(s_, t - up * (b1 - b0) * .33), (b1 - b0) * .105, .3, (navy, cream, rose, navy, cream), 6)
            flower(*at(s_ + st * .5, t + (b1 - b0) * .30), (b1 - b0) * .085, 0, (ink, rose, cream, navy, cream), 5); flower(*at(s_ + st * .5, t - (b1 - b0) * .30), (b1 - b0) * .085, 0, (ink, rose, cream, navy, cream), 5)
        flower(*at((b0 + b1) / 2, t), (b1 - b0) * .36, .39, (navy, rose, cream, navy, rose), 8)      # where two sides meet
    # --- field: one quarter, then its mirror images
    e, whole = g1 + m_(.010), im
    im = Image.new("RGB", (W, H), madder); d = ImageDraw.Draw(im)      # on a sheet of its own: nothing strays into the guards
    qw, qh = W // 2 - e, H // 2 - e
    spots = []
    for i in range(6):
        for j in range(5):
            spots.append((e + (i + (.5 if j % 2 else 0)) * qw / 5, e + j * qh / 4 + m_(.028) * (j == 0), (i + j) % 3))
    for i, (x, y, kind) in enumerate(spots):
        x, y, a = x + rng.normal(0, .006) * U, y + rng.normal(0, .006) * U, rng.uniform(0, 6.28)
        if x < e + m_(.020):
            continue
        if kind == 0:                                         # a spray: rosette, six leaves, two buds on stalks
            r = m_(.032)
            for q in range(6):
                leaf(x + math.cos(a + q * 1.047) * r * .8, y + math.sin(a + q * 1.047) * r * .8, a + q * 1.047 + .5, r * 1.05, .22, (navy, moss, cream)[q % 3], cream if q % 3 < 2 else ink)
            flower(x, y, r, a, (cream, navy, rose, cream, navy))
        elif kind == 1:                                       # a palmette with curling leaves
            r = m_(.036)
            for q in (-1, 1):
                leaf(x, y, a + q * 1.9, r * 1.7, .16, camel, ink, q * 1.6); leaf(x, y, a + q * 2.6, r * 1.3, .18, navy, cream, -q * 1.2)
            palmette(x, y, r, a, (cream, navy, camel, rose))
        else:                                                 # a sprig
            for q in range(5):
                leaf(x + math.cos(a) * m_(.012) * (q - 2), y + math.sin(a) * m_(.012) * (q - 2), a + (1 if q % 2 else -1) * .95, m_(.030), .20, (cream, camel, rose)[q % 3], ink)
            flower(x + math.cos(a) * m_(.036), y + math.sin(a) * m_(.036), m_(.013), a, (cream, rose, cream, navy, cream), 5)
    for _ in range(90):                                       # and small stuff between
        x, y = rng.uniform(e + m_(.012), W / 2), rng.uniform(e + m_(.012), H / 2)
        if min(math.hypot(x - u, y - v) for u, v, _k in spots) > m_(.052):
            leaf(x, y, rng.uniform(0, 6.28), m_(.018), .22, (cream, camel, navy)[rng.integers(3)], ink) if rng.random() < .6 else flower(x, y, m_(.008), 0, (cream, rose, cream, navy, cream), 5)
    e = g1 + m_(.004)
    whole.paste(im.crop((e, e, W - e, H - e)), (e, e))
    a = np.asarray(whole.resize((KW, KH), Image.BOX)).astype(np.float32)
    f0 = math.ceil((g1 + m_(.006)) / K)
    q = a[f0:KH // 2, f0:KW // 2]; a[f0:KH // 2, KW - KW // 2:KW - f0] = q[:, ::-1]; a[KH - KH // 2:KH - f0, f0:KW - f0] = a[f0:KH // 2, f0:KW - f0][::-1]
    a *= rng.normal(1, .055, (KH, KW, 1)).astype(np.float32)  # every knot its own bit of wool
    a *= (.90 + .20 * np.interp(np.arange(KH), np.linspace(0, KH, 34), rng.random(34)))[:, None, None]      # abrash: the dye lots change from row to row
    a = np.repeat(np.repeat(a, 3, 0), 3, 1)
    H3, W3 = a.shape[:2]
    a *= (.76 + .36 * noise(H3, W3, 8, rng, 5))[..., None] * np.where(np.arange(H3) % 3 == 2, .84, 1)[:, None, None] * np.where(np.arange(W3) % 3 == 2, .93, 1)[None, :, None]      # wear, and the furrow between rows of knots
    save(cv2.GaussianBlur(a, (0, 0), .7), "rug")


def lace():
    """Hand-made lace, photographed on black (Cleveland Museum of Art 1919.732, CC0): what is lit is thread, what is dark is hole. Straight heading at the top, scalloped
    hem at the foot. The thread keeps its own light and shade; its brightness is also its height."""
    n = 2048
    im = Image.open(f"{MUSEUM}/lace.jpg").convert("RGB")
    w, h = im.size
    a = np.asarray(im.crop((round(.070 * w), round(.048 * h), round(.925 * w), round(.975 * h))).resize((n, n), Image.LANCZOS)).astype(np.float32) / 255
    l = a @ np.array((.3, .59, .11), np.float32)
    A = np.clip((l - .22) / .24, 0, 1); A = A * A * (3 - 2 * A)
    grey_ = cv2.GaussianBlur(l * A, (0, 0), 40) / np.maximum(cv2.GaussianBlur(A, (0, 0), 40), 1e-3)
    rgb = np.clip(np.array((.93, .885, .79), np.float32) * np.clip(l / np.maximum(grey_, .1), .35, 1.35)[..., None], 0, 1)
    put(Image.fromarray((np.dstack([rgb, A]) * 255).astype(np.uint8)), f"{TEX}/home_lace.png")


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
    """Cover of the paperback: title in vermilion over an ink landscape printed straight on the paper, its blacks as black as the press could make them. The top twentieth of
    the picture is not cover but the cut edge of the pages (modules/interior.py novel lays it round the block)."""
    rng = np.random.default_rng(3)
    W, H, T = 1280, 1800, 96
    a = np.array((204, 172, 114), np.float32)[None, None] * (.84 + .22 * noise(H, W, 7, rng, 5)[..., None])
    src = np.asarray(Image.open(f"{TEX}/home_landscape.png").convert("L")).astype(np.float32)
    h, w = src.shape
    src = src[int(.02 * h):int(.93 * h), int(.0 * w):int(.95 * w)]      # without the collector's seals
    pw, ph = W - 84, 1050
    l = cv2.resize(src, (pw, ph), interpolation=cv2.INTER_AREA)
    paper = cv2.GaussianBlur(cv2.resize(cv2.medianBlur(cv2.resize(l, (240, 210), interpolation=cv2.INTER_AREA).astype(np.uint8), 61), (pw, ph)).astype(np.float32), (0, 0), 40)
    paper = np.maximum(paper, np.percentile(l, 82))
    k = np.clip((paper - 17 - l) / 96, 0, 1)
    k = np.clip(k + 1.3 * (k - cv2.GaussianBlur(k, (0, 0), 2.2)), 0, 1) ** .72      # line block: the washes hold, the strokes bite
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    k *= 1 - smooth(.56, .63, xx / pw) * (1 - smooth(.27, .33, yy / ph))      # the poem is not printed
    k *= np.clip(np.minimum(np.minimum(yy, ph - yy), np.minimum(xx, pw - xx)) / 26, 0, 1)
    k = k[..., None] * .94
    y0 = H - 60 - ph
    a[y0:y0 + ph, 42:42 + pw] = a[y0:y0 + ph, 42:42 + pw] * (1 - k) + np.array((36, 34, 28), np.float32) * k
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    ft = ImageFont.truetype(FONT["kai"], 262)
    for i, ch in enumerate("金庸小說"):
        d.text((W / 2 + (i - 1.5) * 282, T + 270), ch, font=ft, fill=(160, 28, 20), stroke_width=4, stroke_fill=(160, 28, 20), anchor="mm")
    d.rectangle([34, T + 34, W - 34, H - 34], outline=(120, 50, 30), width=8)
    a = np.asarray(im).astype(np.float32)
    e = np.array((236, 212, 164), np.float32) * (.90 + .14 * noise(T, W, 30, rng, 4)[..., None]) * np.interp(np.arange(T), np.arange(0, T + 3, 3), rng.uniform(.70, 1.06, T // 3 + 1))[:, None, None]      # page upon page, cream gone brown at the lips
    a[:T] = e
    a = a + .55 * (a - cv2.GaussianBlur(a, (0, 0), 1.6)) * (np.arange(H) >= T)[:, None, None]
    save(a, "book")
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
    ImageDraw.Draw(t).text((n / 2, n / 2), "福", font=ImageFont.truetype(FONT["kai"], 690), fill=255, stroke_width=12, anchor="mm")
    t = t.rotate(45, resample=Image.BICUBIC)
    x0, y0, x1, y1 = t.getbbox()                             # the ink centred, not the em square: it stays inside the inner line
    t = ImageChops.offset(t, n // 2 - (x0 + x1) // 2, n // 2 - (y0 + y1) // 2)
    im.paste(Image.new("RGB", (n, n), gold), (0, 0), t)
    save(im, "fu")


if __name__ == "__main__":
    wallpaper()
    shanshui("scroll", 900, 1700, 21, ["江山如畫雨過", "煙波萬里", "丙寅年香港"])      # chosen by the owner: ink wash in the living room and the nook, the museum scan in the kitchenette
    shanshui("landscape_nook", 1500, 900, 8, ["松間明月石上", "清流"])
    painting("landscape", (.020, .024, .980, .972), 2100, 1470, 8)
    porcelain(); porcelain_b(); porcelain_c(); rug(); lace(); fabric(); book_and_fu()
    print("home artwork 14")
