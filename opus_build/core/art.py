"""Stage 0 (host Python + PIL/cv2): sign artwork, decals, neon centrelines.

Writes assets/tex/*.png and assets/tex/signs.json. Deterministic: every sign
seeds its own weathering from its id.
"""
import concurrent.futures as cf, json, math, os, sys, zlib
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.paths import FONTS, TEX
from core.signs_data import ART_K, SIGNS, TUBE_D

FONT = {k: f"{FONTS}/{k}.{e}" for k, e in dict(kai="ttf", brush="ttf", latin="ttf", sans="otf", serif="otf", coin="otf").items()}
MISSING = {"brush": set("喱錶咖雞")}
SS = 2


_pool, _jobs = None, {}                                       # open only while this file paints (see the end); _jobs is {path: its encoder}


def encode(im, path):
    """Write artwork atomically: an interrupted run can never leave half a PNG."""
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        im.save(tmp, format="PNG", optimize=True)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def put(im, path):
    """Save a picture. zlib is nine tenths of this stage and runs outside the interpreter lock, so while the pool is open the encoding goes to a thread, with a
    copy of the picture as it is now: same encoder, same settings, same bytes. Without a pool (core/art_home.py) the file is there when put() returns."""
    if _pool is None:
        return encode(im, path)
    landed(path)                                              # the same name twice: the later picture wins, as it would in a row
    _jobs[path] = _pool.submit(encode, im.copy(), path)


def landed(*names):
    """Wait until these pictures (all of them, if none is named) are on disk; an encoder that failed raises here."""
    for p in names or list(_jobs):
        if p in _jobs:
            _jobs[p].result()


def noise(h, w, cells, rng, octaves=4, ay=1.0):
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        cy, cx = max(2, int(cells * 2**o * h / w * ay)), max(2, int(cells * 2**o))
        out += amp * cv2.resize(rng.random((cy, cx), np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
        tot += amp
        amp *= 0.55
    return np.clip(out / tot, 0, 1)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rows_mask(spec, r, ppm):
    """Coverage mask of one text row, at ppm pixels per metre."""
    W, H = int(spec["w"] * ppm), int(spec["h"] * ppm)
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    f = r["f"]
    cjk = any(ord(c) > 0x2E80 for c in r["t"])
    px = r["h"] * ppm * (1.08 if cjk else 1.42)
    cx, cy = W / 2 + r["x"] * ppm, H / 2 - r["y"] * ppm

    def put(ch, x, y):
        ft = ImageFont.truetype(FONT["kai" if ch in MISSING.get(f, ()) else f], int(px))
        b = d.textbbox((0, 0), ch, font=ft, anchor="mm")
        oy = -(b[1] + b[3]) / 2 if cjk else 0
        d.text((x - (b[0] + b[2]) / 2, y + oy), ch, font=ft, fill=255, anchor="mm")
    if cjk and r["adv"]:
        n = len(r["t"])
        for i, ch in enumerate(r["t"]):
            o = (i - (n - 1) / 2) * r["adv"] * ppm
            put(ch, cx if r["vert"] else cx + o, cy + o if r["vert"] else cy)
    else:
        ft = ImageFont.truetype(FONT[f], int(px if not cjk else r["h"] * ppm))
        tr = (r["adv"] or 0) * ppm
        ws = [d.textlength(c, font=ft) for c in r["t"]]
        x = cx - (sum(ws) + tr * (len(ws) - 1)) / 2
        b = d.textbbox((0, 0), r["t"], font=ft, anchor="ls")
        y = cy - (b[1] + b[3]) / 2
        for c, w in zip(r["t"], ws):
            d.text((x, y), c, font=ft, fill=255, anchor="ls")
            x += w + tr
    m = np.asarray(im)
    if f == "kai" and r["h"] > 0.1:                       # signwriter weight
        k = max(1, int(r["h"] * ppm * 0.028))
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, k + 1)))
    return m


BASES = {
    "ivory": (246, 226, 178), "ivory_worn": (226, 212, 176), "ivory_cool": (228, 230, 206), "white": (246, 248, 240),
    "maroon": (112, 14, 20), "paper": (240, 218, 166), "green_lit": (26, 120, 74), "board_red": (46, 7, 9),
    "board_crimson": (70, 8, 12), "board_dark": (27, 26, 28), "board_green": (10, 66, 44),
    "plate_w": (232, 232, 224), "plate_y": (240, 178, 20), "led_red": (196, 18, 16), "led_black": (12, 10, 9),
    "seats": (18, 104, 66), "fare": (232, 232, 220), "clear": (0, 0, 0)}


def draw_clock(img, c, r, dark=True):
    im = Image.fromarray(img.astype(np.uint8))
    d = ImageDraw.Draw(im)
    x, y = c
    d.ellipse([x - r, y - r, x + r, y + r], fill=(60, 44, 24))
    r2 = r * 0.92
    d.ellipse([x - r2, y - r2, x + r2, y + r2], fill=(214, 190, 134))
    for i in range(60):
        a = np.pi * i / 30
        s, w = (0.84, 3) if i % 5 == 0 else (0.87, 1)
        d.line([x + np.sin(a) * r * s, y - np.cos(a) * r * s, x + np.sin(a) * r * .9, y - np.cos(a) * r * .9], fill=(30, 24, 18), width=max(1, int(w * r / 60)))
    ft = ImageFont.truetype(FONT["serif"], max(8, int(r * .185)))
    for i, t in enumerate(("XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
        a = np.pi * i / 6
        d.text((x + np.sin(a) * r * .665, y - np.cos(a) * r * .665), t, font=ft, fill=(44, 26, 14), anchor="mm")
    for a, l, w in ((np.radians(305), .5, 6), (np.radians(50), .74, 4)):
        d.line([x, y, x + np.sin(a) * r * l, y - np.cos(a) * r * l], fill=(24, 18, 14), width=max(2, int(w * r / 60)))
    d.ellipse([x - r * .06, y - r * .06, x + r * .06, y + r * .06], fill=(24, 18, 14))
    return np.asarray(im).astype(np.float32)


def rx_badge(img, c, s, white=True):
    x0, y0 = int(c[0] - s / 2), int(c[1] - s / 2)
    q = int(s / 3)
    img[y0 - 3:y0 + 3 * q + 3, x0 - 3:x0 + 3 * q + 3] = (190, 20, 24)
    for i in range(3):
        for j in range(3):
            img[y0 + i * q:y0 + (i + 1) * q, x0 + j * q:x0 + (j + 1) * q] = (196, 22, 24) if (i + j) % 2 == 1 else (248, 248, 242)
    img[y0 + q:y0 + 2 * q, x0 + q:x0 + 2 * q] = (248, 248, 242)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    ink, cx, cy, w = (150, 16, 18), x0 + 1.5 * q, y0 + 1.5 * q, max(2, int(q * .075))
    d.text((cx - q * .10, cy - q * .04), "R", font=ImageFont.truetype(FONT["serif"], int(q * .80)), fill=ink, anchor="mm")
    for sx in (-1, 1):                                       # the crossed tail of the prescription mark
        d.line([cx + q * .24 - sx * q * .16, cy + q * .02, cx + q * .24 + sx * q * .16, cy + q * .38], fill=ink, width=w)
    return np.asarray(im).astype(np.float32)


TRAY = {"seafood": .018, "ngaap": .017}                     # signs whose letters float: how far the red acrylic tray reaches past the tube, in metres of the artwork (modules/canopy.py hangs them at .87 and .83 of that: 16 and 14 mm)


def tray(mm, p2, s, reach, slot=.008, least=.0015, up=4):
    """Outline of the tray behind a line of floating letters: the lit area `mm` grown by `reach`. Where two strokes face each other across less than twice that, each stops short of the middle
    and a slot of `slot` stays open between them: no counter closes and no two strokes grow together. It only measures the finished mask: no dice are thrown and nothing is painted."""
    hi = (cv2.resize(mm, None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC) > 118).astype(np.uint8)
    ppm = p2 * up
    d, lab = cv2.distanceTransformWithLabels(1 - hi, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    yy, xx = np.nonzero(hi)
    at = np.zeros((lab.max() + 1, 2), np.float32)
    at[lab[yy, xx]] = np.stack([xx, yy], 1)                   # the lit pixel each dark one is nearest to
    foot, mid = at[lab], np.zeros(hi.shape, bool)
    for ax in (0, 1):                                         # the middle line: neighbours whose nearest strokes lie on opposite sides of them
        a, b = np.moveaxis(foot, ax, 0), np.moveaxis(d, ax, 0)
        far = np.linalg.norm(a[1:] - a[:-1], axis=-1) > 1.65 * b[1:] + 1      # 2 between parallel strokes, 1.4 in the crook of a right angle: that one may fill
        np.moveaxis(mid, ax, 0)[1:] |= far & (b[1:] > .002 * ppm) & (b[1:] < 1.5 * reach * ppm)
    keep = cv2.distanceTransform(1 - mid.astype(np.uint8), cv2.DIST_L2, 5) if mid.any() else np.full(hi.shape, 1e9)
    out = ((d < least * ppm) | ((d < reach * ppm) & (keep > slot / 2 * ppm))).astype(np.uint8)
    out = (cv2.GaussianBlur(out * 255, (0, 0), .0012 * ppm) > 127).astype(np.uint8) | hi
    _, lab, stat, _ = cv2.connectedComponentsWithStats(1 - out, connectivity=4)
    out |= (stat[:, cv2.CC_STAT_AREA] < (.012 * ppm) ** 2)[lab].astype(np.uint8)      # a slot cut short is no hole: anything under a thumbnail is filled
    got, w = [], 4 * up + 1
    for c in cv2.findContours(out, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
        c = c[:, 0].astype(np.float64)
        if len(c) < 24 * up:
            continue
        pad = np.vstack([c[-w:], c, c[:w]])
        c = np.stack([np.convolve(pad[:, i], np.ones(w) / w, "same")[w:-w] for i in (0, 1)], 1)
        c = (c + .5) / up - .5                                # back to the pixels the tubes were traced on
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([c, c[:1]]), axis=0), axis=1))]
        t, cc = np.linspace(0, seg[-1], max(12, int(seg[-1] / p2 / .010)), endpoint=False), np.vstack([c, c[:1]])
        q = np.stack([np.interp(t, seg, cc[:, i]) for i in (0, 1)], 1)
        got.append(np.round(np.stack([q[:, 0] / p2 - s["w"] / 2, s["h"] / 2 - q[:, 1] / p2], 1), 4).tolist())
    return got


BENT_R, BENT_E = .0075, .0075                               # a line bent in single tubes: radius of the glass, and of the bend by which each end turns back into the case, in metres of the sign (15 mm glass, 13 where the hero hangs)


def belt(nodes, step=8):
    """The way of a string laid round pegs. A node is (x, y) or (x, y, radius): + goes round it to the left, - to the right."""
    C, s = [np.array(n[:2], float) for n in nodes], [n[2] if len(n) > 2 else 0.0 for n in nodes]
    way = []
    for i, (a, b) in enumerate(zip(C, C[1:])):
        D = b - a
        way.append(math.atan2(D[1], D[0]) - math.asin((s[i + 1] - s[i]) / np.hypot(*D)))      # the common tangent of two pegs
    P = [C[0]]
    for i, (a, b) in enumerate(zip(way, way[1:]), 1):
        if s[i] == 0:
            P.append(C[i]); continue
        while (b - a) * s[i] < -1e-9:
            b += math.copysign(2 * math.pi, s[i])
        P += [C[i] - s[i] * np.array((-math.sin(t), math.cos(t))) for t in np.linspace(a, b, max(2, int(abs(b - a) / math.radians(step)) + 1))]
    Q = [P[0]]
    for p in P[1:] + [C[-1]]:
        if np.hypot(*(p - Q[-1])) > 2e-4:
            Q.append(p)
    return np.array(Q)


def stopped(P, other, gap):
    """P, its end taken back until it stands `gap` clear of `other`, centre to centre."""
    along = lambda A: np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]
    def fine(A, d):
        L = along(A); t = np.linspace(0, L[-1], max(2, int(L[-1] / d)))
        return np.stack([np.interp(t, L, A[:, i]) for i in (0, 1)], 1)
    Q = fine(P, .0004)
    k = np.nonzero(np.linalg.norm(Q[:, None] - fine(other, .0008)[None], axis=-1).min(1) >= gap)[0].max() + 1
    return np.vstack([P[along(P) < along(Q)[k - 1] - 1e-3], Q[k - 1]])


def bent_letter(ch, w, h, r=BENT_R, e=BENT_E):
    """The lengths of glass a bender makes a capital from, one tube a stroke: centrelines in a box w x h. A free end stops `e` short of the edge, which its bend then fills; where one length runs up to another it
    turns back before they touch; a round letter is one length whose ends meet at its foot."""
    f, but, g = .012, 2 * r + e + .0010, r + e + .0006       # an easy right angle; from an end to the tube it runs up to; half of what lies between two ends that meet
    L = lambda *p: np.array(p, float)
    if ch == "J":
        return [belt([(w, h - e), (w / 2, w / 2, -w / 2), (0, .36 * h)])]
    if ch == "E":
        return [belt([(w - e, h), (f, h - f, f), (f, f, f), (w - e, 0)]), L((but, .5 * h), (.80 * w - e, .5 * h))]
    if ch == "F":
        return [belt([(w - e, h), (f, h - f, f), (0, e)]), L((but, .5 * h), (.84 * w - e, .5 * h))]
    if ch == "N":
        q = .0105
        return [belt([(0, e), (q, h - q, -q), (w - q, q, q), (w, h - e)])]
    if ch == "Y":
        y, q = .435 * h, .0125
        return [belt([(0, h - e), (w / 2, y + q, q), (w, h - e)]), L((w / 2, y - but), (w / 2, e))]
    if ch == "L":
        return [belt([(0, h - e), (f, f, f), (w - e, 0)])]
    if ch == "O":
        R = w / 2 - g - .0005
        return [belt([(w / 2 + g, 0), (w - R, R, R), (w - R, h - R, R), (R, h - R, R), (R, R, R), (w / 2 - g, 0)])]
    if ch == "D":
        R = .046
        return [belt([(.42 * w + g, 0), (w - R, R, R), (w - R, h - R, R), (f, h - f, f), (f, f, f), (.42 * w - g, 0)])]
    if ch == "B":
        y = .525 * h; Ru, Rl = (h - y) / 2, y / 2
        top = [(but, y), (.95 * w - Ru, h - Ru, Ru), (f, h - f, f)]
        return [stopped(belt([*top, (f, f, f), (w - Rl, Rl, Rl), (w - Rl, y)]), belt([*top, (0, .6 * h)]), but - .001)]
    if ch == "S":
        R, q = w / 2, .0300
        return [belt([(w, .685 * h), (R, h - R, R), (q, h - R - .010, q), (w - q, R + .010, -q), (R, R, -R), (0, .315 * h)])]
    if ch == "T":
        return [L((e, h), (w - e, h)), L((w / 2, h - but), (w / 2, e))]
    if ch == "R":
        y = .465 * h; R = (h - y) / 2
        bowl, a, b = belt([(0, e), (f, h - f, -f), (.97 * w - R, h - R, -R), (but, y)]), L(.44 * w, y), L(w, 0)
        return [bowl, stopped(np.array([b - (b - a) / np.hypot(*(b - a)) * e, a]), bowl, but)]
    if ch == "A":
        q, x, y = .012, .0082, .265 * h
        legs = belt([(0, 0), (w / 2 - x, h - q, -q), (w / 2 + x, h - q, -q), (w, 0)])
        for i, j in ((0, 1), (-1, -2)):
            legs[i] = legs[i] + (legs[j] - legs[i]) / np.hypot(*(legs[j] - legs[i])) * e
        x = np.interp(y, legs[:2, 1], legs[:2, 0]) + but * 1.02
        return [legs, L((x, y), (w - x, y))]
    raise ValueError(f"nobody has bent a {ch!r} yet")


def bent_line(s, r, ppm=3000):
    """Centrelines of a line of capitals in single tubes, in metres of the sign: every letter fills the very box its painted glyph would, so the line keeps its place, its length and its distance from the border."""
    m = rows_mask(s, r, ppm) > 127
    a = int(np.argmax(m.any(1)))
    n, _, st, _ = cv2.connectedComponentsWithStats(m[a:a + int(2 * r["h"] * ppm)].astype(np.uint8))
    text = r["t"].replace(" ", "")
    if n - 1 != len(text):
        raise ValueError(f"{r['t']!r}: {n - 1} glyphs in {r['f']!r}")
    out = []
    for ch, (x, y, w, h, _) in zip(text, sorted(st[1:].tolist())):
        x0, x1, y0, y1 = (x / ppm - s["w"] / 2) * ART_K[0], ((x + w) / ppm - s["w"] / 2) * ART_K[0], (s["h"] / 2 - (y + a + h) / ppm) * ART_K[1], (s["h"] / 2 - (y + a) / ppm) * ART_K[1]
        out += [(p + (x0 + BENT_R, y0 + BENT_R)).round(5).tolist() for p in bent_letter(ch, x1 - x0 - 2 * BENT_R, y1 - y0 - 2 * BENT_R)]
    return out


def spill(s, lines, W, H, ppm, up=.038):
    """What open glass `up` metres off a board throws on the enamel behind it, as a stroke map: .45 under a tube and never more, for what is over that is a letter (core/mats.py sign_board)."""
    def drawn(paths, k=4):
        im = np.zeros((H * k, W * k), np.uint8)
        for p in paths:
            cv2.polylines(im, [np.round(np.stack([p[:, 0] + s["w"] / 2, s["h"] / 2 - p[:, 1]], 1) * ppm * k * 16).astype(np.int32)], False, 255, 1, cv2.LINE_8, 4)
        return cv2.resize(im.astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_AREA)
    n = int(.25 * ppm)
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1] / ppm
    K = (up * up / (xx ** 2 + yy ** 2 + up * up) ** 2).astype(np.float32)      # a short length of tube over a flat board
    one = float(drawn([np.array(((-1, 0), (1, 0)), float)]).sum(0)[W // 2]) * float(K[:, n].sum())      # 1: right under one long straight tube
    f = cv2.filter2D(drawn([np.array(p) / ART_K for p in lines]), -1, K, borderType=cv2.BORDER_CONSTANT) / one
    return np.floor(np.where(f > .02, .03 + .42 * np.clip(f, 0, 1), 0) * 255) / 255


def make(name, s):
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    ppm = min(1800 / s["w"], 760.0) if s["w"] > 0.6 else 900 / s["w"]
    W, H = int(s["w"] * ppm), int(s["h"] * ppm)
    base = s["base"]
    img = np.empty((H, W, 3), np.float32)
    img[:] = BASES[base]
    lit = base in ("ivory", "ivory_worn", "ivory_cool", "white", "paper", "green_lit", "maroon")
    contours, trays, lines = [], [], []
    strokes = np.zeros((H, W), np.float32)
    alpha = np.zeros((H, W), np.float32) if base == "clear" else np.ones((H, W), np.float32)
    if base == "seats":
        yy, xx = np.mgrid[0:H, 0:W]
        e = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * .98) / (H * .96)) ** 2
        alpha = (e < 1).astype(np.float32)
        img[(e < .90) & (e > .82)] = 235
    if base == "fare":
        img[:int(H * .24)] = (20, 96, 62)
        for f in (.44, .67):
            img[int(H * f):int(H * f) + 3] = 40
    if base == "plate_w" or base == "plate_y":
        img[:4] = img[-4:] = 20
        img[:, :4] = img[:, -4:] = 20
    for r in s["rows"]:
        if r["bent"]:                                     # open glass in front of the board: the enamel under it is bare, and has only its light
            lines.append(dict(c=r["bent"], r=BENT_R, e=BENT_E, p=bent_line(s, r)))
            below = np.arange(H)[:, None] > (s["h"] / 2 - r["y"] - .20) * ppm      # not up among the letters over it
            strokes = np.maximum(strokes, np.where(below, spill(s, lines[-1]["p"], W, H, ppm), 0))
            continue
        m = rows_mask(s, r, ppm).astype(np.float32) / 255
        if m.max() < .5:                                  # the bundled fonts are subsets: a missing glyph must stop the build, not vanish
            raise ValueError(f"sign {name}: font {r['f']!r} draws nothing for {r['t']!r}")
        if lit and base != "maroon":                      # hand painted wobble and wear
            wear = smooth(0.30, 0.42, noise(H, W, 26, rng, 4))
            m = m * (0.80 + 0.20 * wear)
        col = np.array(r["c"], np.float32)
        img = img * (1 - m[..., None]) + col * m[..., None]
        if base == "clear":
            alpha = np.maximum(alpha, m)
        if r["neon"]:                                     # distance to the nearest tube, for the falloff across the letter (core/mats.py channel letters)
            hard = (m > .5).astype(np.uint8)
            dist = cv2.distanceTransform(hard, cv2.DIST_L2, 5) / ppm
            strokes = np.maximum(strokes, hard * np.clip(1 - dist / TUBE_D, .004, 1))      # 1 at the tube that runs round the rim, falling linearly with the distance to it
            p2 = 1400 / s["w"]
            mm = cv2.GaussianBlur(rows_mask(s, r, p2), (0, 0), 1.2)
            lit_ = (mm > 118).astype(np.uint8)
            cs = list(cv2.findContours(lit_, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0])
            for c in cs:
                c = c[:, 0].astype(np.float64)
                if len(c) < 24:
                    continue
                k = np.ones(5) / 5
                pad = np.vstack([c[-4:], c, c[:4]])
                c = np.stack([np.convolve(pad[:, i], k, "same")[4:-4] for i in (0, 1)], 1)
                seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([c, c[:1]]), axis=0), axis=1))]
                L = seg[-1] / p2
                step = 0.018 if r["h"] > .4 else 0.011
                n = max(8, int(L / step))
                t = np.linspace(0, seg[-1], n, endpoint=False)
                cc = np.vstack([c, c[:1]])
                pts = np.stack([np.interp(t, seg, cc[:, i]) for i in (0, 1)], 1)
                pts = np.stack([pts[:, 0] / p2 - s["w"] / 2, s["h"] / 2 - pts[:, 1] / p2], 1)
                contours.append(dict(c=r["neon"], r=0.0085 if r["h"] > .4 else 0.0045, p=np.round(pts, 4).tolist()))
            if name in TRAY:
                trays += tray(mm, p2, s, TRAY[name])
    if "cross" in s:
        x, y, z = s["cross"]
        cx, cy, q = W / 2 + x * ppm, H / 2 - y * ppm, z * ppm / 3
        for i in range(3):
            for j in range(3):
                if (i + j) % 2 == 1 or (i == 1 and j == 1):
                    a, b = int(cy + (i - 1.5) * q), int(cx + (j - 1.5) * q)
                    img[a:a + int(q), b:b + int(q)] = (196, 24, 22) if not (i == 1 and j == 1) else (240, 226, 190)
    if "rx" in s:
        for sg in (-1, 1):
            img = rx_badge(img, (W / 2 + sg * s["rx"][0] * ppm, H / 2), s["rx"][2] * ppm)
    if "clock" in s:
        x, y, r = s["clock"]
        img = draw_clock(img, (W / 2 + x * ppm, H / 2 - y * ppm), r * ppm)
    # ---- weathering -------------------------------------------------------
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ex, ey = np.minimum(xx, W - xx) / ppm, np.minimum(yy, H - yy) / ppm
    edge = np.minimum(ex, ey)
    if lit:
        w = {"white": 0.30, "ivory": 0.85, "ivory_cool": 0.85, "ivory_worn": 1.25, "paper": 1.15, "green_lit": .5, "maroon": .35}[base]
        streak = noise(H, W, 60, rng, 3, 0.04)                       # vertical drips
        blot = noise(H, W, 9, rng, 5)
        rust = smooth(.56, .80, streak * .6 + blot * .4) * np.exp(-ey / (.30 * s["h"])) + smooth(.63, .80, blot) * .5
        rim = np.exp(-edge / 0.028) * (0.35 + 1.0 * noise(H, W, 40, rng, 3))
        dirt = np.clip((rust * .75 + rim * .85) * w, 0, .92)[..., None]
        img = img * (1 - dirt) + np.array((104, 52, 20), np.float32) * dirt
        glow = 0.84 + 0.16 * np.cos((xx / ppm / 0.42) * 2 * np.pi) ** 2 * (.4 + .6 * smooth(0, .2, edge))
        fall = 0.70 + 0.30 * smooth(0, 0.22, edge)
        tint = 1 - (.10 * w * noise(H, W, 5, rng, 3))[..., None] * np.array((.3, .8, 1.6), np.float32)
        img = img * (glow * fall)[..., None] * tint
    elif base.startswith("board"):
        g = noise(H, W, 14, rng, 5) * .5 + noise(H, W, 50, rng, 3, .05) * .5
        img = img * (0.55 + 0.9 * g)[..., None]
        fr = (edge < 0.03)[..., None]
        img = np.where(fr, np.array((62, 40, 26), np.float32) * (0.4 + g[..., None]), img)
    elif base != "clear":
        g = noise(H, W, 10, rng, 5)
        img = img * (0.86 + 0.2 * g)[..., None]
    out = np.dstack([np.clip(img, 0, 255), np.clip(alpha, 0, 1) * 255]).astype(np.uint8)
    if base.startswith("board"):
        out[..., 3] = np.round(strokes * 255).astype(np.uint8)
    put(Image.fromarray(out if base in ("clear", "seats") or base.startswith("board") else out[..., :3]), f"{TEX}/sign_{name}.png")
    return dict(w=s["w"], h=s["h"], lit=lit, border=s.get("border"), tubes=contours, **(dict(tray=trays) if trays else {}), **(dict(bent=lines) if lines else {}))


def face():
    """Frontal skin map for street heads: 17 cm x 25 cm, z origin 1.8 cm under the chin."""
    S_, w, h = 3, 340, 500
    im = Image.new("RGB", (w * S_, h * S_), (176, 118, 84))
    X = lambda y: (y + .085) / .17 * w * S_
    Z = lambda z: (1 - (z + .02) / .25) * h * S_
    def blob(y, z, ry, rz, col, a, bl=9):
        nonlocal im
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).ellipse([X(y - ry), Z(z + rz), X(y + ry), Z(z - rz)], fill=int(255 * a))
        k = bl * S_ * 2 + 1
        m = Image.fromarray(cv2.GaussianBlur(np.asarray(m), (k, k), 0))
        im = Image.composite(Image.new("RGB", im.size, col), im, m)
    blob(0, .165, .055, .035, (204, 146, 108), .7, 16); blob(0, .012, .05, .022, (120, 74, 52), .75, 14)
    for s in (-1, 1):
        blob(s * .040, .078, .018, .020, (196, 108, 82), .55, 14); blob(s * .068, .09, .012, .07, (122, 76, 54), .7, 14)
        blob(s * .027, .114, .019, .011, (112, 66, 48), .65, 7); blob(s * .013, .098, .005, .022, (124, 76, 54), .55, 5)
        blob(s * .027, .111, .0125, .0050, (226, 214, 200), 1, 1); blob(s * .0265, .1115, .0056, .0056, (26, 16, 12), 1, 1)
        blob(s * .027, .1168, .0145, .0022, (30, 18, 14), 1, 1); blob(s * .028, .1300, .0170, .0030, (28, 19, 15), .92, 2)
        blob(s * .0075, .0705, .0040, .0024, (66, 32, 24), .9, 1)
    blob(0, .092, .006, .022, (214, 158, 118), .6, 5); blob(0, .064, .014, .005, (110, 62, 46), .6, 5)
    blob(0, .0455, .0205, .0050, (146, 62, 54), .9, 2); blob(0, .0462, .0200, .0012, (74, 26, 24), .9, 1); blob(0, .034, .014, .004, (118, 68, 50), .5, 4)
    put(im.resize((w, h), Image.LANCZOS), f"{TEX}/face.png")


def extras():
    rng = np.random.default_rng(7)
    # umbrella plaid (tiling)
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    for nm, base, bands in (("plaid_a", (84, 68, 60), [((206, 176, 138), .10, .06), ((206, 176, 138), .34, .02), ((24, 22, 26), .55, .16), ((168, 60, 44), .80, .025)]),
                            ("plaid_b", (30, 34, 74), [((160, 30, 36), .12, .10), ((210, 200, 180), .36, .015), ((14, 16, 34), .52, .20), ((160, 30, 36), .82, .05)])):
        im = np.ones((n, n, 3), np.float32) * base
        for c, p, w in bands:
            for ax in (x, y):
                m = (np.abs(ax - p) < w / 2).astype(np.float32)[..., None] * .55
                im = im * (1 - m) + np.array(c, np.float32) * m
        tw = ((np.arange(n)[:, None] + np.arange(n)[None]) % 6 < 3)[..., None]
        im *= np.where(tw, 1.0, .82)
        put(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)), f"{TEX}/{nm}.png")
    # goods atlas 16x8: medicine boxes, bottles, posters
    A = Image.new("RGB", (2048, 1024))
    d = ImageDraw.Draw(A)
    paper = [(232, 224, 200), (240, 236, 222), (222, 206, 166), (206, 40, 34), (150, 22, 24), (196, 146, 50), (22, 82, 58), (28, 52, 104), (238, 214, 120), (92, 54, 30)]
    ink = [(150, 20, 22), (24, 40, 80), (20, 70, 50), (40, 28, 20), (214, 170, 70), (244, 236, 214)]
    txt = "永安藥房利明華金海家大福記中"
    big, small = ImageFont.truetype(FONT["kai"], 40), ImageFont.truetype(FONT["kai"], 22)
    for i in range(16):
        for j in range(8):
            X, Y, kind = i * 128, j * 128, rng.integers(5)
            c, a = paper[rng.integers(10)], ink[rng.integers(6)]
            if sum(abs(p - q) for p, q in zip(c, a)) < 190:
                a = (244, 236, 214) if sum(c) < 380 else (60, 24, 20)
            if kind == 0:                                     # brown bottle with a paper label
                d.rectangle([X, Y, X + 127, Y + 127], fill=(16, 11, 8)); d.rounded_rectangle([X + 22, Y + 30, X + 106, Y + 126], 12, fill=(84, 40, 14))
                d.rectangle([X + 48, Y + 6, X + 80, Y + 32], fill=(210, 196, 160)); d.rectangle([X + 24, Y + 56, X + 104, Y + 112], fill=(236, 226, 198)); d.rectangle([X + 24, Y + 56, X + 104, Y + 64], fill=a)
                d.text((X + 64, Y + 88), txt[rng.integers(9)], font=big, fill=(120, 20, 20), anchor="mm")
            elif kind == 1:                                   # tin with a medallion
                d.rectangle([X, Y, X + 127, Y + 127], fill=c); d.rectangle([X, Y, X + 127, Y + 12], fill=(190, 150, 70)); d.rectangle([X, Y + 115, X + 127, Y + 127], fill=(190, 150, 70))
                d.ellipse([X + 30, Y + 26, X + 98, Y + 94], fill=(240, 228, 196), outline=a, width=4); d.text((X + 64, Y + 60), txt[rng.integers(9)], font=big, fill=a if sum(a) < 500 else (120, 20, 20), anchor="mm")
            else:                                             # carton: vertical title, band, small print
                d.rectangle([X, Y, X + 127, Y + 127], fill=c)
                if kind == 2: d.rectangle([X, Y + 88, X + 127, Y + 127], fill=a)
                elif kind == 3: d.rectangle([X, Y, X + 40, Y + 127], fill=a)
                else: d.rectangle([X + 5, Y + 5, X + 122, Y + 122], outline=a, width=4)
                for q in range(3):
                    d.text((X + (84 if kind == 3 else 64), Y + 22 + q * 28), txt[rng.integers(14)], font=small, fill=a, anchor="mm")
                for q in range(3):
                    d.line([X + 50, Y + 98 + q * 8, X + 92 + rng.integers(26), Y + 98 + q * 8], fill=(90, 80, 66), width=2)
            d.line([X, Y, X, Y + 127], fill=(20, 16, 12), width=2); d.line([X, Y + 127, X + 127, Y + 127], fill=(20, 16, 12), width=3)
    put(A, f"{TEX}/goods.png")
    # tower / tong-lau window map: lit fraction, warm + cool + dark
    for nm, nx, ny, lit in (("tower", 24, 64, .40), ("tower_b", 18, 60, .34)):
        W, H = nx * 32, ny * 32
        im = np.zeros((H, W, 3), np.float32); im[:] = (13, 12, 13)
        im *= (0.7 + 0.6 * noise(H, W, 8, rng, 5))[..., None]
        for j in range(ny):
            for i in range(nx):
                x0, y0 = i * 32 + 7, j * 32 + 7
                w, h = 18, 15
                on = rng.random() < lit
                c = np.array([(255, 186, 96), (255, 204, 124), (232, 226, 206), (255, 160, 66)][rng.integers(4)], np.float32) * rng.uniform(.35, 1.0) if on else np.array((9, 9, 11), np.float32)
                g = np.ones((h, w, 1), np.float32)
                if on:
                    g = (0.55 + .45 * noise(h, w, 3, rng, 2))[..., None]
                    if rng.random() < .5: g[:int(h * rng.uniform(.2, .6))] *= .45
                im[y0:y0 + h, x0:x0 + w] = c * g
                im[y0:y0 + h, x0 + w // 2] *= .3
        put(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)), f"{TEX}/{nm}.png")
    # curtain / shop interior glow used behind upper windows
    n = 512
    im = np.zeros((n, n, 3), np.float32)
    for i in range(4):
        for j in range(4):
            c = np.array([(255, 186, 96), (255, 206, 130), (236, 232, 206), (255, 160, 66)][rng.integers(4)], np.float32)
            t = np.linspace(0, 1, 128)[None, :, None]
            v = .55 + .45 * np.sin(t * np.pi * rng.integers(8, 15)) ** 2
            f = np.linspace(1, .45, 128)[:, None, None]
            im[j * 128:(j + 1) * 128, i * 128:(i + 1) * 128] = c * v * f * rng.uniform(.5, 1)
    put(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)), f"{TEX}/curtain.png")


def main():
    from core.signs_data import CARDS, CARD_SHEET, card
    os.makedirs(TEX, exist_ok=True)
    names = [n for q in CARDS for n in q]
    meta = {n: make(n, SIGNS[n]) for n in names}              # every sign seeds itself from its name, so the order is free: the cards go first, because their sheet takes one encoder 11 s, as long as all the rest takes sixteen
    sheet = Image.new("RGBA", CARD_SHEET, (0, 0, 0, 0))
    landed(*(f"{TEX}/sign_{n}.png" for n in names))           # the sheet is pasted from the finished files
    for n in names:
        u0, v0, u1, v1 = card(n)
        x0, y0, x1, y1 = round(u0 * CARD_SHEET[0]), round((1 - v1) * CARD_SHEET[1]), round(u1 * CARD_SHEET[0]), round((1 - v0) * CARD_SHEET[1])
        sheet.paste(Image.open(f"{TEX}/sign_{n}.png").convert("RGBA").resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    put(sheet, f"{TEX}/sign_cards.png")
    meta.update({k: make(k, v) for k, v in SIGNS.items() if k not in meta})
    extras()
    landed()                                                  # signs.json goes last: it never describes a picture that is not there
    meta = {k: meta[k] for k in SIGNS}
    json.dump(meta, open(f"{TEX}/signs.json.tmp", "w"), separators=(",", ":"))
    os.replace(f"{TEX}/signs.json.tmp", f"{TEX}/signs.json")
    print("signs", len(meta), "tubes", sum(len(m["tubes"]) for m in meta.values()))


if __name__ == "__main__":
    _pool = cf.ThreadPoolExecutor(min(16, os.cpu_count() or 8))
    try:
        main()
    finally:                                                  # a sign that cannot be painted stops the rest of the queue
        _pool.shutdown(cancel_futures=True)
